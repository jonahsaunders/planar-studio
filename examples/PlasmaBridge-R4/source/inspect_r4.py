"""Read-only review of the configured Backplane project. Use KiCad 10's Python."""
import json
import math
import subprocess
from itertools import combinations, product
import xml.etree.ElementTree as ET

from kistack.convert_position import convert_positions
from parts import ROOT, BOM, DNP, require, rows, save, index

# Independent pin order expectations. Numbered contacts only, never mechanical tabs.
PORTS = {
    'J8': 'FB_I DGND FB_V', 'J106': 'PILOT_SEND', 'J107': 'PILOT_IN',
    'J108': 'EXT_EN', 'J110': 'SOURCE_OK',
    'J118': 'VHOT I_OK I_OK COOL_OK COOL_OK MON_OK',
    'J120': 'VHOT STOP_OK VHOT ARM_IN',
    'J121': 'COIL_N P_12V PRI_GND',
    'J122': 'H_5V H_RET H_SEND H_TEMP H_TEMP H_FLOW H_FLOW H_SENSE',
    'J201': 'SHOT_BUS', 'J202': 'PRI_GND',
}
BARRIERS = {
    'J7': 'SEC_A SEC_B', 'R201': 'SHOT_BUS CHG_MID', 'R211': 'DRV_OUT Q_GATE',
    **{f'R{31+i}': f'B_{leg} IN_{leg}' for i, leg in enumerate(('AH', 'AL', 'BH', 'BL'))}
}
PROBES = {
    'U108': {1: 'P_A', 2: 'P_B', 4: 'P_GOOD', 5: 'P_LOOP', 6: 'SENSE_OK',
             8: 'READY', 9: 'SENSE_OK', 10: 'P_RAIL', 12: 'EXT_OK', 13: 'STOP_OK'},
    'U109': {1: 'READY', 3: 'ARM', 5: 'EN_LATCH', 9: 'SRC_LATCH', 11: 'ARM', 13: 'READY'},
    'U113': {2: 'ARM_IN', 4: 'ARM'}, 'U115': {3: 'EXT_OK', 4: 'MON_OK'},
    'U116': {4: 'H_SENSE'}, 'U117': {3: 'H_SENSE'}, 'U106': {2: 'PILOT_IN', 4: 'LOOP_OK'},
    'Q101': {1: 'K_GATE', 2: 'PRI_GND', 3: 'COIL_N'}, 'D101': {1: 'P_12V', 2: 'COIL_N'},
    'U203': {1: 'EXT_EN', 2: 'SOURCE_OK', 4: 'HW_OK'},
    'U107': {3: 'UNDER_A', 4: 'UNDER_B', 5: 'S_GOOD', 6: 'LOOP_OK',
             11: 'P_LOOP', 12: 'P_GOOD', 13: 'P_B', 14: 'P_A'},
    'U101': {1: 'UNDER_A', 4: 'SENSE_A'}, 'U102': {1: 'UNDER_B', 4: 'SENSE_B'},
    'R53': {1: 'FB_I'}, 'R54': {1: 'FB_V'}, 'L1': {1: 'RECT_P', 2: 'OUT_P'},
    'J5': {1: 'OUT_P'}, 'J6': {1: 'SEC_GND'}
}


def project():
    cfg = json.loads((ROOT / '.backplane.json').read_text())
    for k, ext in [('project', 'pro'), ('schematic', 'sch'), ('pcb', 'pcb')]:
        require(cfg[k] == 'PlasmaBridge_R4.kicad_' + ext and (ROOT / cfg[k]).is_file(),
                f'Backplane {k} selection changed')
    for name in ('drc', 'erc'):
        require(cfg[name] == f'review/backplane/{name}.json', f'Backplane {name} target')
    return cfg


def check_report(data, src):
    require(data['source'] == src and not data['ignored_checks'] and
            set(data['included_severities']) == {'error', 'warning', 'exclusion'}, 'Report scope')
    if src.endswith('_pcb'):
        for key in ('violations', 'unconnected_items', 'schematic_parity'):
            require(data[key] == [], f'{key} in {src}: {data[key][:1]}')
    else:
        require(data['sheets'] and all(s['violations'] == [] for s in data['sheets']), 'ERC violations')


def native(cfg, work, out):
    def run(path, *args):
        subprocess.run(['kicad-cli', *args, '-o', str(path)], cwd=ROOT, check=True)
    for name, mode, flags in [('erc', 'sch', []), ('drc', 'pcb', ['--schematic-parity']),
                              ('drc-refill', 'pcb', ['--schematic-parity', '--refill-zones'])]:
        src = cfg['pcb' if mode == 'pcb' else 'schematic']
        path = out / (name + '.json')
        run(path, mode, name[:3], src, '--format', 'json', '--severity-all', *flags)
        check_report(json.loads(path.read_text()), src)
    run(work/'net.xml', 'sch', 'export', 'netlist', cfg['schematic'], '--format', 'kicadxml')
    for name, opts in [('all', []), ('smd', ['--smd-only'])]:
        run(work/f'{name}.csv', 'pcb', 'export', 'pos', cfg['pcb'], '--format', 'csv',
            '--units', 'mm', '--use-drill-file-origin', '--exclude-dnp', *opts)
    convert_positions(work/'all.csv', work/'converted.csv')


def placements(pop, work):
    want = {k for k, r in pop.items() if r['Process'] == 'SMT'}
    raw = index(rows(work/'converted.csv'), 'Designator')
    narrow = index(rows(work/'smd.csv'), 'Ref')
    cpl = index(rows(BOM/'SMT-CPL-HOLD.csv'), 'Designator')
    require(want == cpl.keys() and want <= raw.keys() and not raw.keys() & DNP, 'CPL coverage')
    require(want - narrow.keys() <= {'U4'} and narrow.keys() <= want, 'SMT-only export drift')
    listed = set()
    for line in rows(BOM/'SMT-BOM-HOLD.csv'):
        refs = line['Designator'].split(',')
        require(int(line['Qty']) == len(refs) and line['Status'] == 'HOLD', 'SMT count or status')
        for ref in refs:
            require(ref in want and ref not in listed, f'Unexpected SMT reference {ref}')
            listed.add(ref)
            r = pop[ref]
            require(r['Footprint'] == line['Footprint'] and r['Value'] == line['Comment'] and
                    r['Candidate code'] == line['LCSC Part #'] and
                    ('' if ref == 'R367' else r['MPN']) == line['MPN'], f'SMT BOM drift at {ref}')
    require(listed == want, 'SMT BOM omissions')
    for ref in sorted(want):
        for record in (raw[ref], cpl[ref]):
            r = pop[ref]
            require(record['Layer'] == 'T' and all(
                abs(float(record[a]) - float(r[b])) <= 0.00001
                for a, b in [('Mid X', 'X mm'), ('Mid Y', 'Y mm')]) and
                abs(math.remainder(float(record['Rotation']) - float(r['Angle deg']), 360)) <= 1e-5,
                f'Position, side or rotation mismatch: {ref}')
    return dict(checked=len(want), smd_only_omissions=sorted(want - narrow.keys()))


def pad_side(dx, dy):
    # KiStack pin_sides.py adapted for saved-board coordinates. No largest-pad heuristic.
    if max(abs(dx), abs(dy)) < 1e-6:
        return 'centre'
    if abs(dx) >= abs(dy):
        return 'right' if dx > 0 else 'left'
    return 'bottom' if dy > 0 else 'top'


def thermal(k, fp, out):
    x, y = k.ToMM(fp.GetPosition())
    pins, holes = [], []
    for pad in fp.Pads():
        n = pad.GetNumber()
        if not n:
            continue
        px, py = k.ToMM(pad.GetPosition())
        size = k.ToMM(pad.GetDrillSize())
        if size[0]:
            require(n == '61' and pad.GetAttribute() == k.PAD_ATTRIB_PTH and
                    size == (0.3, 0.3) and pad.GetNetname() == '/DGND', 'U4 bore mismatch')
            holes.append((round(px-x, 5), round(py-y, 5)))
        else:
            if n == '61':
                require(pad.GetNetname() == '/DGND' and k.ToMM(pad.GetSize()) == (3.4, 3.4),
                        'U4 exposed pad')
            pins.append(dict(pin=n, side=pad_side(px-x, py-y), net=pad.GetNetname(), x_mm=px, y_mm=py))
    require(sorted(holes) == sorted(product((-1.25, 0, 1.25), repeat=2)), 'U4 drill grid')
    require(sorted(int(a['pin']) for a in pins) == list(range(1, 62)), 'U4 pin set')
    save(out/'U4-pins.csv', sorted(pins, key=lambda p: (p['side'], p['x_mm'], p['y_mm'])))
    return [list(p) for p in sorted(holes)]


def check_cad(cfg, pop, work, out):
    import pcbnew as k
    board = k.LoadBoard(str(ROOT/cfg['pcb']))
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    xml = ET.parse(work/'net.xml')
    symbols = {c.get('ref'): c for c in xml.findall('components/comp')}
    require(len(list(board.GetFootprints())) == len(pop) and fps.keys() == pop.keys() and
            symbols.keys() == pop.keys() - {'FID1','FID2','FID3'}, 'PCB/schematic population')
    require({r for r, f in fps.items() if f.IsDNP()} == DNP ==
            {r for r, c in symbols.items() if c.find('property[@name="dnp"]') is not None},
            'DNP mismatch on board or schematic')
    for ref, c in symbols.items():
        r = pop[ref]
        if r['Process'] in ('SMT', 'THT', 'Finished choke', 'Magnetic subassembly'):
            require(c.findtext('fields/field[@name="MPN"]', '') == r['MPN'] ==
                    fps[ref].GetFieldText('MPN') and
                    c.findtext('fields/field[@name="LCSC"]', '') == r['Candidate code'] and
                    c.findtext('footprint') == r['Footprint'] == fps[ref].GetFPIDAsString() and
                    c.findtext('value') == r['Value'] == fps[ref].GetValue() and
                    c.findtext('fields/field[@name="Core qty"]', '') == r['Core_halves'],
                    f'Symbol, board or population mismatch at {ref}')
    nets = {(n.get('ref'), n.get('pin')): net.get('name') for net in xml.findall('nets/net')
            for n in net.findall('node')}
    def contact(ref, number, name):
        pin = str(number)
        pads = [p for p in fps[ref].Pads() if p.GetNumber() == pin]
        require(len(pads) == 1 and pads[0].GetNetname() == nets.get((ref, pin)) == '/'+name,
                f'Pin contract changed: {ref}.{pin} expected {name}')
        return k.ToMM(pads[0].GetPosition())

    for ref, contract in PROBES.items():
        for pin, net in contract.items():
            contact(ref, pin, net)
    pins, faults = [], []
    for ref, names in {**PORTS, **BARRIERS}.items():
        named = list(enumerate(names.split(), 1))
        require(len([p for p in fps[ref].Pads() if p.GetNumber()]) == len(named), ref+' contacts')
        for n, name in named:
            px, py = contact(ref, n, name)
            peers = sorted(f'{r}.{p}' for (r,p), net in nets.items() if net == '/'+name and (r,p)!=(ref,str(n)))
            pins.append(dict(ref=ref, pin=n, net=name, x_mm=px, y_mm=py,
                             same_net=' '.join(peers), status='DNP' if ref in DNP else 'HOLD'))
            if ref in PORTS:
                faults.append(dict(ref=ref, contacts=str(n), nets=name, fault='open',
                                   disposition='External response and latency unverified'))
        if ref in PORTS:
            for (i,a),(j,b) in combinations(named,2):
                faults.append(dict(ref=ref, contacts=f'{i}-{j}', nets=f'{a} {b}', fault='short',
                                   disposition=('Same net on board' if a == b else
                                                'Distinct nets joined, response unverified')))
    save(out/'contacts.csv', pins)
    save(out/'contact-faults.csv', faults)
    holes = thermal(k, fps['U4'], out)
    summary = dict(pcb=len(fps), symbols=len(symbols), dnp=sorted(DNP),
                   U4_pth_offsets_mm=holes, port_pins=len(pins)-2*len(DNP),
                   opens=sum(r['fault']=='open' for r in faults),
                   shorts=sum(r['fault']=='short' for r in faults),
                   already_common=sum(r['disposition']=='Same net on board' for r in faults))
    return summary, nets
