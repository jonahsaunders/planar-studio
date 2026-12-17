"""Unpowered FIT-HOLD audit. Temporary plots are discarded, including the rejected full stencil."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

import pcbnew as k
from cam_review import LAYERS, artwork, normalized, pt
from fit_variant import NAME, KEEP, PROTECTED, ACTIVE
from kistack.convert_position import convert_positions
from parts import ROOT, DNP, require, rows, index, population, save

DEST = ROOT/'review/fit'
PCB = ROOT/'PlasmaBridge_R4.kicad_pcb'
SCH = ROOT/'PlasmaBridge_R4.kicad_sch'
PASTE = ('F.Paste','B.Paste')


def command(*args):
    subprocess.run(['kicad-cli',*args],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)


def plot(pcb, folder, layers):
    folder.mkdir()
    command('pcb','export','gerbers','--no-protel-ext','--check-zones','--layers',','.join(layers),
            '--variant',NAME,'-o',str(folder)+'/',pcb)
    return {layer:next(folder.glob('*-'+layer.replace('.','_')+'.gbr')).read_text() for layer in layers}


def flashes(text):
    """Match KiCad X2 flashes by ref, coordinates and actual aperture, resolving macro IDs."""
    centers=artwork(text)[0]
    macros=dict(re.findall(r'%AM(\w+)\*(.*?)\*%',text,re.S))
    tools={n:(macros.get(shape,shape),args) for n,shape,args in
           re.findall(r'%ADD(\d+)([a-zA-Z]\w*?)(,.*?)?\*%',text)}
    result=Counter()
    ref=tool=None
    for line in text.splitlines():
        if line.startswith('%TO.C,'):
            ref=line[6:-2]
        elif line.startswith('%TD'):
            ref=None
        elif m:=re.fullmatch(r'D(\d+)\*',line):
            tool=tools[m[1]]
        elif m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line):
            require(ref and tool,'Missing ref or aperture')
            result[ref,(int(m[1]),-int(m[2])),tool]+=1
        elif line.startswith(('X','Y','G36','G37','%LPC','%SR','%LM','%LR','%LS')):
            raise ValueError('Unexpected paste geometry '+line)
    require(Counter((r,p) for r,p,t in result.elements())==centers,'Paste decode')
    return result


def check_paste(full, filtered, expected):
    wanted=Counter({k:v for k,v in full.items() if k[0] in KEEP})
    require(filtered==wanted,'Selective stencil aperture, position or population mismatch')
    require(Counter((r,p) for r,p,t in filtered.elements())==expected,'Pad center mismatch')
    counts=Counter(r for r,p,t in filtered.elements())
    require(counts.keys()==KEEP and counts['U4']==64 and counts['J3']==16,'Fit stencil coverage')
    return counts


def check_board(fps):
    require(len(fps)==381,'Footprint count mismatch')
    require({r for r,f in fps.items() if f.IsDNP()}==DNP==
            {r for r,f in fps.items() if f.GetDNPForVariant('RFQ-HOLD')},'Baseline inhibit mismatch')
    dnp={r for r,f in fps.items() if f.GetDNPForVariant(NAME)}
    require(len(dnp)==368 and DNP|PROTECTED<=dnp and
            fps.keys()-dnp==KEEP|{'FID1','FID2','FID3'},'FIT population mismatch')


def stencil(board, fps, work):
    raw=plot(PCB,work/'native',LAYERS)
    cam=json.loads((ROOT/'review/purchase/summary.json').read_text())['cam']
    for layer,text in raw.items():
        require(sha256(normalized(text).encode()).hexdigest()==cam['normalized_layer_sha256'][layer],
                'Review plot change on '+layer)
    full=flashes(raw['F.Paste'])
    require(len({r for r,p,t in full})==290 and full.total()==865 and not flashes(raw['B.Paste']),
            'Recheck native stencil behavior')
    expected=Counter()
    for r,f in fps.items():
        for pad in f.Pads():
            if r in KEEP:
                if pad.IsOnLayer(k.F_Paste):
                    expected[r,pt(pad.GetPosition())]+=1
                continue
            if pad.IsOnLayer(k.F_Paste) or pad.IsOnLayer(k.B_Paste):
                layers=pad.GetLayerSet()
                for layer in (k.F_Paste,k.B_Paste):
                    layers.RemoveLayer(layer)
                pad.SetLayerSet(layers)
    copy=work/PCB.name
    shutil.copy2(PCB.with_suffix('.kicad_pro'),copy.with_suffix('.kicad_pro'))
    k.SaveBoard(str(copy),board)
    study=plot(copy,work/'limited',PASTE)
    require(not flashes(study['B.Paste']),'Back apertures')
    filtered=flashes(study['F.Paste'])
    counts=check_paste(full,filtered,expected)
    return counts,dict(native='REJECT full front paste',native_refs=290,native_flashes=full.total(),
                       retained=filtered.total(),removed=full.total()-filtered.total(),back=0,
                       by_ref=dict(sorted(counts.items())))


def check_fields(ref,b,pop,pos,quote):
    require(not b['DNP'] and pop['Process']=='SMT' and b['MPN']==pop['MPN']==quote['MPN']
            and b['Footprint']==pop['Footprint'] and b['Value']==pop['Value'] and
            b['LCSC']==quote['LCSC Part #']==('C495548' if ref=='J122' else pop['Candidate code']),
            'Component mismatch '+ref)
    require(pos['Layer']=='T' and float(pos['Mid X'])==float(pop['X mm'])
            and float(pos['Mid Y'])==float(pop['Y mm'])
            and float(pos['Rotation'])%360==float(pop['Angle deg'])%360,'Placement mismatch '+ref)


def run(work,out):
    board=k.LoadBoard(str(PCB))
    fps={f.GetReference():f for f in board.GetFootprints()}
    check_board(fps)
    command('sch','export','bom','--fields','Reference,Value,MPN,LCSC,Footprint,DNP',
            '--exclude-dnp','--variant',NAME,'-o',work/'bom.csv',SCH)
    command('pcb','export','pos','--format','csv','--units','mm','--use-drill-file-origin',
            '--exclude-dnp','--variant',NAME,'-o',work/'pos.csv',PCB)
    convert_positions(work/'pos.csv',work/'converted.csv')
    bom=index(rows(work/'bom.csv'))
    pos=index(rows(work/'converted.csv'),'Designator')
    require(bom.keys()==pos.keys()==KEEP,'Native BOM/position disagreement')
    pop=population()
    quotes=[q for q in rows(ROOT/'review/purchase/quote-bom-HOLD.csv') if KEEP.intersection(q['Reference'].split(','))]
    lookup={r:q for q in quotes for r in q['Reference'].split(',')}
    require(len(quotes)==8 and lookup.keys()==KEEP and sum(int(q['Qty']) for q in quotes)==10,'Fit BOM drift')
    counts,summary=stencil(board,fps,work)
    keep=[]
    for ref,b in bom.items():
        p=pop[ref]
        check_fields(ref,b,p,pos[ref],lookup[ref])
        keep.append(dict(Reference=ref,Part=b['MPN'],Candidate=b['LCSC'],Top_X_mm=p['X mm'],
                         Y_from_bottom_mm=p['Y mm'],Rotation_deg=p['Angle deg'],Apertures=counts[ref],
                         Status='FIT-HOLD only'))
    save(out/'positions-HOLD.csv',keep)
    save(out/'parts-HOLD.csv',[dict(References=q['Reference'],MPN=q['MPN'],Candidate=q['LCSC Part #'],
              Qty=q['Qty'],Supplier_review=q['Reference_link'],Status='HOLD') for q in quotes])
    omit=[dict(Reference=r,Process=p['Process'],Reason='Original inhibit' if r in DNP else 'Fit omission',
               Status='DNP') for r,p in pop.items() if r not in KEEP and (r in DNP or p['Process'] in ACTIVE)]
    require(len(omit)==314,'Wrong omissions')
    save(out/'omit.csv',omit)
    result=dict(status='HOLD - no fabrication, assembly, programming or power',variant=NAME,
                native_inputs={f.name:sha256(f.read_bytes()).hexdigest() for f in (PCB,SCH)},
                parts=len(quotes),placements=len(pos),component_DNP=len(omit),unchanged_native_layers=len(LAYERS),
                stencil=summary)
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as d:
        out=Path(d)/'result'
        out.mkdir()
        run(Path(d),out)
        if args.write:
            DEST.mkdir(parents=True,exist_ok=True)
        for file in out.iterdir():
            saved=DEST/file.name
            if args.write:
                shutil.copyfile(file,saved)
            else:
                require(file.read_bytes()==saved.read_bytes(),'Stale fit review '+file.name)
