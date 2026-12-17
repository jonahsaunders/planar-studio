"""Five-board budget and fixed-current winding comparison. Offline, standard library only."""
from collections import Counter, defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import argparse
import csv
import io
import json
import math

HERE = Path(__file__).resolve().parent
R1, R2, S4, S6 = [HERE.parent / name for name in
                  ('PlasmaBridge-R1', 'PlasmaBridge-R2', 'PA300ONE-S4', 'PA300ONE-S6')]
N = 5
ALLOW = D('1.03')
# JLCPCB Standard assembly panel calculator, USD per five panels, 2026-12-16.
PANELS = {'R1 2/2': D('621.18'), 'R2 2/2': D('502.27'),
          'R2 2/1': D('436.70'), 'R2 1/1': D('354.50')}
BASE = PANELS['R2 2/2']


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def usd(amount):
    return str(amount.quantize(D('.01'), rounding=ROUND_HALF_UP))


def render(table):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=table[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(table)
    return out.getvalue()


def budget():
    for name in ['population.csv', 'pins.csv', 'assembly/SMT-BOM-HOLD.csv',
                 'assembly/SMT-CPL-HOLD.csv', 'assembly/secondary-assembly-HOLD.csv']:
        assert rows(R1 / 'review' / name) == rows(R2 / 'review' / name), name
    pop = rows(R2 / 'review/population.csv')
    pins = Counter(r['Pin'].split('.')[0] for r in rows(R2 / 'review/pins.csv'))
    by_ref = {r['Reference']: r for r in pop}
    assert len(pop) == len(by_ref) == 381
    counts = Counter(r['Process'] for r in pop)
    assert (counts['SMT'], counts['THT'], counts['Custom magnetic']) == (290, 21, 6)
    joints = sum(pins[k] for k, r in by_ref.items() if r['Process'] == 'THT')
    assert joints == 52
    bom = rows(R2 / 'review/assembly/SMT-BOM-HOLD.csv')
    feeders = {r['LCSC Part #'] or (r['MPN'], r['Comment'], r['Footprint']) for r in bom}
    assert len(feeders) == 83 and sum(int(r['Qty']) for r in bom) == 290
    service = json.loads((R2 / 'review/assembly-estimate.json').read_text(encoding='utf-8'))
    assert BASE == D(service['usd']['rail_panel'])
    smt = D(service['five_board_subtotal']) - BASE
    manual = D('3.58') + N * joints * D('.0164')
    qa = N * (D(18) + D(6))

    # Read the historical text table without importing or executing S4 scripts.
    source = (S4 / 'tools/jlcpcb_cost.py').read_text(encoding='utf-8')
    entries = source.split('CATALOG="""')[1].split('"""')[0].splitlines()
    catalog = {code: (pn, int(stock), int(minimum), int(tier), D(price))
               for code, pn, stock, minimum, tier, price in (s.split() for s in entries)}
    old = {r['Reference']: r for r in rows(S4 / 'review/cost-ledger.csv') if r['Board'] == 'S4'}
    prices = {r['ID']: r for r in rows(R2 / 'tools/prices.csv')}
    groups = defaultdict(list)
    for ref, r in by_ref.items():
        process, code, pn = r['Process'], r['Candidate code'], r['MPN']
        if process in ('SMT', 'THT', 'Custom magnetic'):
            groups[process, code, pn, '' if code else r['Value']].append(ref)

    parts = []
    totals, placements, statuses = Counter(), Counter(), Counter()
    reserve = D(0)
    for (process, code, pn, value), refs in sorted(groups.items()):
        need = N * len(refs)
        unit = minimum = stock = tier = ''
        basis = 'project allowance'
        extra = D(0)
        if process == 'Custom magnetic':
            assert len(refs) == 1 and old[refs[0]]['Value'] == value
            unit = D(old[refs[0]]['Extended USD'])
            cost = unit * need
            kind = 'S4 fitted magnetics'
            basis = 'includes sourcing and fitting'
        elif code in catalog and catalog[code][0] == pn:
            kind = 'S4 catalog'
            _, stock, minimum, tier, unit = catalog[code]
            buy = max(need, minimum)
            assert buy >= tier, code
            cost = max(buy, ALLOW * need) * unit
            basis = 'preorder' if tier == 0 else ('short' if stock < need else 'listed')
            statuses[basis] += 1
            if basis != 'listed':
                fallback = sum(D(old[r]['Part USD']) for r in refs) * N * ALLOW
                extra = max(D(0), fallback - cost)
        elif code in prices or code == 'C160354' or pn == 'EEH-ZU1E471P':
            kind = 'distributor'
            if code == 'C160354':
                minimum, tier, unit, basis = 5, 5, D('.3104'), 'LCSC J120'
            elif pn == 'EEH-ZU1E471P':
                minimum, tier, unit, basis = 1, 10, D('1.996'), 'DigiKey capacitor'
                assert 10 <= need < 50
            else:
                row = prices[code]
                minimum, basis = int(row['Multiple']), 'R2 header prices'
                breaks = [s.split('=') for s in row['Qty=USD'].split('|')]
                tier, unit = max((int(t), D(p)) for t, p in breaks if int(t) <= need)
            buy = ((need + minimum - 1) // minimum) * minimum
            cost = max(buy, ALLOW * need) * unit
        else:
            kind = 'S4 proxy'
            rates = {D(old[r]['Part USD']) for r in refs}
            assert len(rates) == 1, refs
            unit = rates.pop()
            cost = (unit * ALLOW + D('.12')) * need
            if any(old[r]['MPN'] != pn for r in refs):
                basis = 'changed part or earlier specification'
        parts.append(dict(process=process, refs=' '.join(refs), code=code, mpn=pn,
                          value=value, qty_five=need, source=kind, status=basis,
                          snapshot_stock=stock, minimum=minimum, price_break=tier,
                          unit_usd=unit, five_usd=cost, reserve_usd=extra))
        placements[kind] += len(refs)
        totals[kind] += cost
        reserve += extra
    assert sum(placements.values()) == 317 and placements['S4 catalog'] == 250
    magnets = totals['S4 fitted magnetics']
    materials = sum(totals.values()) - magnets
    kits = sum((D('12') - D(old[r]['Part USD'])) * ALLOW * N for r in ['T321', 'T341', 'T361'])
    print('Groups by S4 status', dict(statuses))
    print('Placements per board', dict(placements))
    print('Lot inputs', {k: str(v) for k, v in totals.items()})
    lots = []
    for name, panel in PANELS.items():
        regular = panel + smt + manual + materials
        complete = regular + magnets + qa
        plan = complete + reserve + kits
        lots.append(dict(revision_outer_inner_oz=name, panels=usd(panel), top_service=usd(smt),
                         tht_labor=usd(manual), parts=usd(materials), regular_pcba=usd(regular),
                         fitted_magnetics=usd(magnets), qa=usd(qa), complete=usd(complete),
                         each=usd(complete / N), sourcing_reserve=usd(reserve), kit_extra=usd(kits),
                         planning=usd(plan), planning_each=usd(plan / N),
                         delta_vs_R2_2_2=usd(panel - BASE)))
    return {'parts.csv': parts, 'lots.csv': lots}


STACKS = [(70, 70), (70, 61), (70, 35), (70, 30), (35, 35), (35, 30)]


def wide_tracks():
    """Read just the straight winding strokes from the saved KiCad 10 file."""
    board = (R2 / 'PlasmaBridge_R2.kicad_pcb').read_text(encoding='utf-8')
    stack = board.split('\n\t\t(stackup\n', 1)[1].split('\n\t\t)', 1)[0]
    for layer in ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu']:
        body = stack.split(f'(layer "{layer}"', 1)[1].split('\n\t\t\t)', 1)[0]
        assert '(thickness 0.07)' in body, layer
    specs = {
        'SW_A': ('F.Cu', 8, 565.325), 'SW_B': ('In1.Cu', 8, 565.325),
        'SEC_A': ('B.Cu', 2.25, 2096.061), 'SEC_B': ('In2.Cu', 2.25, 2075.475),
        'T2': ('F.Cu', 2.7, 836.510)
    }
    lengths = Counter()
    edges = defaultdict(list)

    def stroke(name, body):
        layer, width, _ = specs[name]
        if f'(layer "{layer}")' not in body or f'(width {width})' not in body:
            return
        xy = [tuple(map(float, body.split('(' + key + ' ', 1)[1].split(')', 1)[0].split()))
              for key in ['start', 'end']]
        edges[name].append(xy)
        lengths[name] += math.dist(*xy)

    for block in board.split('\n\t(segment\n')[1:]:
        line = block.split('\n\t)', 1)[0]
        net = line.split('(net "', 1)[-1].split('"', 1)[0].lstrip('/')
        if net in specs and net != 'T2':
            stroke(net, line)
    t2 = board.split('\n\t(footprint "Shot:T2_Planar"', 1)[1].split('\n\t)', 1)[0]
    for block in t2.split('\n\t\t(fp_line\n')[1:]:
        stroke('T2', block.split('\n\t\t)', 1)[0])
    for name, (_, _, check) in specs.items():
        assert abs(lengths[name] - check) < .001, (name, lengths[name])
        graph = defaultdict(list)
        for a, b in edges[name]:
            graph[a].append(b)
            graph[b].append(a)
        ends = [k for k, v in graph.items() if len(v) == 1]
        assert len(ends) == 2 and max(map(len, graph.values())) == 2
        previous, current = None, ends[0]
        for _ in edges[name]:
            following, = [v for v in graph[current] if v != previous]
            previous, current = current, following
        assert current == ends[1]

    result = []
    for outer, inner in STACKS:
        mohm = {k: 17.24 * lengths[k] / w / (inner if layer.startswith('In') else outer)
                for k, (layer, w, _) in specs.items()}
        result.append(dict(outer_um=outer, inner_um=inner,
                           T1_8mm_mohm=round(mohm['SW_A'] + mohm['SW_B'], 4),
                           T1_2p25mm_mohm=round(mohm['SEC_A'] + mohm['SEC_B'], 4),
                           T2_2p7mm_mohm=round(mohm['T2'], 4)))
    return {'tracks.csv': result}


def copper():
    for filename in ('planars.csv', 'planars.json'):
        assert ((S6 / 'magnetics' / filename).read_text(encoding='utf-8-sig') ==
                (R2 / 'magnetics' / filename).read_text(encoding='utf-8-sig'))
    saved = json.loads((R2 / 'magnetics/planars.json').read_text(encoding='utf-8'))
    segments = rows(R2 / 'magnetics/planars.csv')
    assert len(segments) == 630
    squares = defaultdict(Counter)
    for s in segments:
        length = math.hypot(float(s['X2']) - float(s['X1']), float(s['Y2']) - float(s['Y1']))
        squares[s['Ref'], s['Winding']][s['Layer']] += length / float(s['Width'])
    currents = defaultdict(list)
    for r in rows(S6 / 'simulation/aux-corners.csv'):
        ref = r['ref']
        ip, isec = float(r['pri_RMS_A']), float(r['sec_RMS_A'])
        currents[ref].append((ip, isec))
        original = ip**2 * saved[ref]['P']['copper_20C_ohm'] + isec**2 * saved[ref]['S']['copper_20C_ohm']
        assert abs(original - float(r['DC_copper_floor_W'])) < 0.000004, ref
    assert set(saved) == set(currents) == {'T321', 'T341', 'T361'}
    assert all(len(v) == 128 for v in currents.values())
    summary = []
    for outer, inner in STACKS:
        thickness = {'F.Cu': outer, 'B.Cu': outer, 'In1.Cu': inner, 'In2.Cu': inner}
        for ref in sorted(saved):
            ohm = {}
            for role in 'PSA':
                layers = squares[ref, role]
                assert len(layers) == 2
                values = [.01724 * count / thickness[layer] for layer, count in layers.items()]
                paths = saved[ref][role]['parallel_paths']
                assert paths == (2 if (ref, role) == ('T321', 'S') else 1)
                ohm[role] = sum(values) if paths == 1 else 1 / sum(1 / v for v in values)
                if (outer, inner) == (70, 70):
                    assert abs(ohm[role] - saved[ref][role]['copper_20C_ohm']) < .0000051, (ref, role)
            losses = [ip**2 * ohm['P'] + isec**2 * ohm['S'] for ip, isec in currents[ref]]
            summary.append(dict(outer_um=outer, inner_um=inner, ref=ref, cases=len(losses),
                                primary_ohm=round(ohm['P'], 7), secondary_ohm=round(ohm['S'], 7),
                                bias_ohm=round(ohm['A'], 7), min_PS_W=round(min(losses), 6),
                                max_PS_W=round(max(losses), 6)))
    return {'copper.csv': summary}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Regenerate only the four CSVs beside this script')
    args = parser.parse_args()
    results = {**budget(), **copper(), **wide_tracks()}
    for name, table in results.items():
        data = render(table)
        if args.write:
            (HERE / name).write_bytes(data.encode('utf-8'))
        elif data != (HERE / name).read_text(encoding='utf-8'):
            raise SystemExit(f'{name} differs from calculated results')
    print(render(results['lots.csv']))
    print(render(results['copper.csv']))
