"""Generate the offline engineering review using CAD dimensions and the measured plot counts."""
from argparse import ArgumentParser
from base64 import b64encode
from html import escape
import json
import math
from pathlib import Path

import pcbnew as k
from fit_review import DEST, PCB
from parts import ROOT, rows, require, save

BANK=ROOT/'review/bank-study'
WIT=ROOT/'witness'


def rect_distance(x,y,cx,cy,side,r):
    dx=abs(x-cx)-side/2+r
    dy=abs(y-cy)-side/2+r
    return math.hypot(max(dx,0),max(dy,0))+min(0,max(dx,dy))-r


def exposed(board):
    fp,=[f for f in board.GetFootprints() if f.GetReference()=='U4']
    holes,windows,ep=[],[],[]
    for p in fp.Pads():
        x,y=k.ToMM(p.GetPosition()-fp.GetPosition())
        if p.GetDrillSize().x:
            require(p.GetNumber()=='61' and p.GetDrillSize().x==300000,'EP drill')
            holes.append((x,y))
        elif not p.GetNumber() or p.GetNumber()=='61':
            require(p.GetShape()==k.PAD_SHAPE_ROUNDRECT and p.GetSize().x==p.GetSize().y,'Expected square')
            bucket=windows if p.IsOnLayer(k.F_Paste) else ep
            bucket.append((x,y,p.GetSize().x/1e6,p.GetRoundRectCornerRadius()/1e6))
    require(len(windows)==4 and len(ep)==1 and len(holes)==9,'EP stack changed')
    def area(rects):
        return sum(s*s-(4-math.pi)*r*r for x,y,s,r in rects)
    stats=[]
    for x,y in sorted(holes):
        gap=min(rect_distance(x,y,*w) for w in windows)-.15
        kind='full' if gap<=-.3 else 'partial' if gap<0 else 'clear'
        stats.append(dict(x_from_U4_mm=x,y_down_from_U4_mm=y,opening_relation=kind,
                          nominal_gap_mm=round(gap,5),status='HOLD - same fill review for all nine'))
    return windows,ep,stats,area(windows)/area(ep)*100


def detail(windows,ep,stats):
    s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" aria-label="U4 exposed pad in plan view. Four paste windows superposed with nine drill projections.">'
    def pt(x): return 200+100*x
    for x,y,a,r in ep+windows:
        color='#e2bf82' if a>2 else '#285d68'
        s+=f'<rect x="{pt(x-a/2)}" y="{pt(y-a/2)}" width="{100*a}" height="{100*a}" rx="{100*r}" fill="{color}"/>'
    for row in stats:
        cx,cy=pt(row['x_from_U4_mm']),pt(row['y_down_from_U4_mm'])
        kind=row['opening_relation']
        color={'full':'#ff8457','partial':'#ffcc9a','clear':'#f9fbf4'}[kind]
        s+=f'<circle cx="{cx}" cy="{cy}" r="15" fill="{color}" stroke="#1b2836" stroke-width="1.5"><title>{kind}</title></circle>'
    return s+'</svg>'


def curve():
    data=rows(BANK/'cycles.csv')
    require(len(data)==520 and {r['source_row'] for r in data}=={'4'},'Peak case moved')
    s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 272" role="img" aria-label="Original and paired cycle power on the original worst case. First 100 cycles.">'
    for v in (0,150,300,450,600,750):
        y=235-v*.28
        color='#b24128' if v==300 else '#d7e0e0'
        s+=f'<path d="M52 {y}H755" stroke="{color}" stroke-dasharray="5 3"/><text x="43" y="{y+5}" font-size="14" text-anchor="end" fill="#37505d">{v}</text>'
    for j in (1,20,40,60,80,100):
        s+=f'<text x="{52+(j-1)*7.1}" y="258" text-anchor="middle" font-size="14" fill="#37505d">{j}</text>'
    for name,color in [('default_W','#c44a28'),('paired_W','#057679')]:
        line=' '.join(f'{52+j*7.1:.1f},{235-float(r[name])*.28:.2f}' for j,r in enumerate(data[:100]))
        s+=f'<polyline points="{line}" stroke="{color}" stroke-width="3.5" stroke-linejoin="round" fill="none"/>'
    return s+'</svg>'


def report(embedded=False):
    panel=k.LoadBoard(str(WIT/'R4-Witness-HOLD.kicad_pcb'))
    main=k.LoadBoard(str(PCB))
    geometry=exposed(main)
    require(geometry==exposed(panel),'U4 witness and board differ')
    windows,ep,stats,coverage=geometry
    require([sum(r['opening_relation']==k for r in stats) for k in ('full','partial','clear')]==[4,4,1],
            'Review overlap changed')
    summary=json.loads((BANK/'summary.json').read_text())
    fit=json.loads((DEST/'summary.json').read_text())
    mech=json.loads((DEST/'mechanics.json').read_text())
    def table(data,cols):
        head=''.join('<th>'+escape(k)+'</th>' for k in cols.values())
        body=''.join('<tr>'+''.join('<td>'+escape(str(r[k]))+'</td>' for k in cols)+'</tr>' for r in data)
        return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    def picture(path):
        if embedded:
            return 'data:image/png;base64,'+b64encode(path.read_bytes()).decode()
        return 'assembly.png' if path.parent==DEST else '../../witness/assembly.png'
    values=dict(witness=picture(WIT/'assembly.png'),board=picture(DEST/'assembly.png'),drills=detail(windows,ep,stats),
        profile=curve(),coverage=f'{coverage:.2f}',flashes=fit['stencil']['retained'],extra=fit['stencil']['removed'],
        gap=f"{mech['min_sensitivity_mm']:.2f}",peak=f"{summary['peak_corner_W']:.2f}",
        misses=summary['corner_rows']-summary['settled'],
        faults=table(rows(BANK/'faults.csv'),dict(name='Scenario',peak_W='Max W',peak_V='Max V',
                    above_300W='Over 300 W',above_325V='Over 325 V',negative_V='Below 0 V',settled='Settled')),
        fitlist=table(rows(DEST/'positions-HOLD.csv'),dict(Reference='Ref',Part='MPN',Candidate='Candidate',Apertures='Openings')),
        clearances=table(rows(DEST/'clearances.csv'),dict(Ref='Core',Pole='Leg',Static_mm='Centered, mm',
                                                         Shift_and_profile_mm='Shifted, mm')))
    text=Path(__file__).with_name('fit.html.in').read_text()
    for key,value in values.items():
        require('@@'+key+'@@' in text,key)
        text=text.replace('@@'+key+'@@',str(value))
    require('@@' not in text,'Unexpanded template field')
    return text,stats


if __name__=='__main__':
    from tempfile import TemporaryDirectory
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--standalone',type=Path)
    args=parser.parse_args()
    text,data=report()
    with TemporaryDirectory() as tmp:
        path=Path(tmp)
        (path/'index.html').write_text(text)
        save(path/'U4-overlap.csv',data)
        for file in path.iterdir():
            target=DEST/file.name
            if args.write:
                target.write_bytes(file.read_bytes())
            else:
                require(target.read_bytes()==file.read_bytes(),'Stale fit report '+file.name)
    if args.standalone:
        require(not args.standalone.exists() and not args.standalone.resolve().is_relative_to(ROOT),'Use a new external file')
        args.standalone.write_text(report(True)[0])
