"""Build an offline PA300 schematic and board cross-reference. KiCad 10.
The schematic, KiCad XML and physical board must agree before export.
"""
import argparse
import base64
from collections import defaultdict
import gzip
import hashlib
import json
from math import cos, radians, sin
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew

ROOT = Path(__file__).resolve().parent
PROJECTS = [('pa300-c3-dfm3', 'PA300'), ('pa300-guard', 'PA300_Guard')]


def parse(path):
    # Only the internal KiCad 10 schematic grammar used in these two sheets.
    stack = [[]]
    for t in re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', path.read_text(encoding='utf8')):
        if t == '(':
            child = []
            stack[-1].append(child)
            stack.append(child)
        elif t == ')':
            stack.pop()
        else:
            stack[-1].append(t[1:-1] if t.startswith('"') else t)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError(path)
    return stack[0][0]


def many(node, tag):
    return [x for x in node if isinstance(x, list) and x[0] == tag]


def first(node, tag):
    return many(node, tag)[0]


def pt(x, y):
    return round(float(x), 5), round(float(y), 5)


def coord(node, tag):
    return pt(*first(node, tag)[1:3])


def plot(path):
    # Use SVG as an image, with no scripts, network access or external fonts.
    raw = path.read_text(encoding='utf8')
    raw = re.sub('<title>.*?</title>', '', raw[raw.index('<svg'):], count=1)
    dims = list(map(float, ET.fromstring(raw).attrib['viewBox'].split()))
    if dims[:2] != [0, 0]:
        raise ValueError('Unexpected image origin')
    return [dims[2:], base64.b64encode(gzip.compress(raw.encode(), mtime=0)).decode('ascii')]


def graph(sheet, nets):
    parent = {}

    def root(node):
        if parent.setdefault(node, node) != node:
            parent[node] = root(parent[node])
        return parent[node]

    wires = []
    for wire in many(sheet, 'wire'):
        a, b = [pt(*v[1:]) for v in many(first(wire, 'pts'), 'xy')]
        parent[root(b)] = root(a)
        wires.append((a, b))
    names = defaultdict(set)
    for label in many(sheet, 'label'):
        names[root(coord(label, 'at'))].add(label[1])
    lib = {s[1]: s for s in many(first(sheet, 'lib_symbols'), 'symbol')}
    parts = {}
    for instance in many(sheet, 'symbol'):
        fields = {x[1]: x for x in many(instance, 'property')}
        ref = fields['Reference'][2]
        x, y = coord(instance, 'at')
        if ref.startswith('#PWR'):
            names[root((x, y))].add(fields['Value'][2])
        if ref.startswith('#'):
            continue
        if many(instance, 'mirror'):
            raise ValueError('Unexpected mirror on '+ref)
        angle = radians(float(first(instance, 'at')[3]))
        pins = {}
        for unit in many(lib[first(instance, 'lib_id')[1]], 'symbol'):
            for pin in many(unit, 'pin'):
                n = first(pin, 'number')[1]
                a, b = coord(pin, 'at')
                pos = pt(x+a*cos(angle)-b*sin(angle), y-a*sin(angle)-b*cos(angle))
                net = nets[ref, n]
                if not net.startswith('unconnected-'):
                    names[root(pos)].add(net)
                pins[n] = [first(pin, 'name')[1], net, *pos]
        parts[ref] = dict(x=x, y=y, tag=coord(fields['Reference'], 'at'), val=fields['Value'][2],
                          pins=pins, dnp=first(instance, 'dnp')[1]=='yes')
    if {(r,n) for r,p in parts.items() for n in p['pins']} != set(nets):
        raise ValueError('Pin count or number changed')
    if any(len(group) != 1 for group in names.values()):
        raise ValueError('Wire connects incompatible names')
    by_net = defaultdict(list)
    for a,b in wires:
        group = names[root(a)]
        if len(group) != 1:
            raise ValueError(('unnamed segment',a,b))
        by_net[next(iter(group))].append([*a,*b])
    return parts, by_net


def extract(folder, stem, temp):
    base = ROOT.parent/folder/'hardware'/stem
    sch = base.with_suffix('.kicad_sch')
    pcb = base.with_suffix('.kicad_pcb')
    temp.mkdir()
    def cli(*args):
        run(['kicad-cli', *args], check=True)
    cli('sch','erc','--exit-code-violations','-o',temp/'erc.rpt',sch)
    cli('pcb','drc','--exit-code-violations','--schematic-parity','--refill-zones',
        '--all-track-errors','-o',temp/'drc.rpt',pcb)
    cli('sch','export','netlist','--format','kicadxml','-o',temp/'net.xml',sch)
    cli('sch','export','svg','--draw-hop-over','-o',temp,sch)
    cli('pcb','export','svg','--layers','F.Silkscreen,F.Mask,Edge.Cuts','--page-size-mode','2',
        '--exclude-drawing-sheet','--mode-single','-o',temp/'board.svg',pcb)
    tree = ET.parse(temp/'net.xml')
    nets = {(n.get('ref'), n.get('pin')):net.get('name').removeprefix('/')
            for net in tree.findall('./nets/net') for n in net.findall('node')}
    sheet = parse(sch)
    parts, wires = graph(sheet, nets)
    board = pcbnew.LoadBoard(str(pcb))
    seen = set()
    def mm(p):
        return pt(p.x/1e6, p.y/1e6)
    for fp in board.GetFootprints():
        r = fp.GetReference()
        if r not in parts:
            if not (r.startswith('FID') or (stem=='PA300_Guard' and r.startswith('H'))):
                raise ValueError('No matching schematic part for '+r)
            continue
        part = parts[r]
        part['pos'] = mm(fp.GetPosition())
        part['angle'] = fp.GetOrientationDegrees()
        part['pads'] = []
        if bool(fp.IsDNP()) != part['dnp']:
            raise ValueError('DNP mismatch on '+r)
        for pad in fp.Pads():
            n = pad.GetNumber()
            if not n:
                continue
            if pad.GetNetname().removeprefix('/') != nets[r,n]:
                raise ValueError(('PCB net mismatch',r,n))
            seen.add((r,n))
            part['pads'].append([n,*mm(pad.GetPosition())])
    if seen != set(nets):
        raise ValueError(('Pad coverage',set(nets)-seen))
    sections = []
    for box in many(sheet, 'rectangle'):
        x,y = coord(box,'start')
        u,v = coord(box,'end')
        title, = [t[1] for t in many(sheet,'text') if re.match(r'^\d\d\s',t[1])
                  and x<coord(t,'at')[0]<u and y<coord(t,'at')[1]<v]
        section = int(title[:2])
        group = [r for r,p in parts.items() if x<p['x']<u and y<p['y']<v]
        for r in group:
            if 'section' in parts[r]:
                raise ValueError('Overlapping panels at '+r)
            parts[r]['section'] = section
        sections.append([section,title[2:].strip(),[x,y,u-x,v-y],len(group)])
    if not all('section' in p for p in parts.values()):
        raise ValueError('Unassigned part')
    sections.sort()
    expected = (130,372,10) if stem=='PA300' else (84,211,6)
    if folder == 'pa300-dfm4':
        expected = (137,404,10)
    if (len(parts),len(nets),len(sections)) != expected:
        raise ValueError('Unexpected project inventory')
    print(stem,len(parts),'parts,',len(nets),'pins,',sum(map(len,wires.values())),'wire segments')
    return dict(parts=parts, sections=sections, wires=wires, drawing=plot(temp/(stem+'.svg')),
                board=plot(temp/'board.svg'), sha=hashlib.sha256(sch.read_bytes().replace(b'\r\n',b'\n')).hexdigest())


if __name__ == '__main__':
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument('--check', action='store_true', help='verify the saved interactive maps without writing')
    options.add_argument('--dfm4', action='store_true', help='use the revised input and connector')
    args = options.parse_args()
    destination = ROOT/'PA300-explorer.html'
    if args.dfm4:
        PROJECTS[0] = ('pa300-dfm4', 'PA300')
        destination = ROOT.parent/'pa300-dfm4'/'PA300-DFM4.html'
    with TemporaryDirectory() as directory:
        data = [extract(name, stem, Path(directory)/stem) for name,stem in PROJECTS]
    if args.check:
        source = destination.read_text(encoding='utf8')
        saved = json.loads(source.split('const boards = ',1)[1].split(';\n',1)[0])
        if len(saved)!=len(data):
            raise ValueError('Missing project')
        for i,(existing,fresh) in enumerate(zip(saved,data)):
            fresh = json.loads(json.dumps(fresh))
            for bundle in (existing,fresh):
                for part in bundle['parts'].values():
                    part['pads'].sort()
            # Exported SVG rendering differs across operating systems. Compare
            # the actual project, all pin positions, net segments and PCB pads.
            for field in ('sha','parts','sections','wires'):
                if existing[field]!=fresh[field]:
                    raise ValueError(f'Stale map {i} / {field}. Rebuild the offline viewer.')
        print('Both interactive maps match the KiCad source.')
        raise SystemExit(0)
    tpl = (ROOT/'viewer.template.html').read_text(encoding='utf8')
    payload = json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    if args.dfm4:
        tpl = tpl.replace('C3 DFM3B','C3 DFM4C')
    destination.write_text(tpl.replace('/*DATA*/null',payload),encoding='utf8',newline='\n')
