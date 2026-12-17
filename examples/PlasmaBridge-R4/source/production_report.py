"""Produce the offline R4G engineering review from revision-specific evidence."""
import argparse
from base64 import b64encode
from html import escape
from pathlib import Path
import json
from guard_board import DEST
from parts import require,rows

OUT=DEST/'review'


def table(records,cols):
    head=''.join('<th>'+escape(name)+'</th>' for name in cols.values())
    body=''.join('<tr>'+''.join('<td>'+escape(str(row[k]))+'</td>' for k in cols)+'</tr>' for row in records)
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def matrix():
    faults=rows(OUT/'guard-faults.csv')
    demands=list(dict.fromkeys(r['demand'] for r in faults))
    high={(r['demand'],r['net']):r for r in faults if r['forced']=='1'}
    nodes=list(dict.fromkeys(r['net'] for r in high.values()))
    require(len(high)==119,'Guard scope changed')
    s='<div class="scroll"><table class="matrix"><thead><tr><th>Stuck high</th>'
    s+=''.join('<th>'+n+'</th>' for n in demands)+'</tr></thead><tbody>'
    for n in nodes:
        s+='<tr><th>'+n+'</th>'
        for d in demands:
            r=high[d,n]
            count=int(r['BUF0'])+int(r['BUF1'])
            value=['Low','One high','Both high'][count]
            s+=f'<td class="c{count}" title="{d} low with {n} stuck high">{value}</td>'
        s+='</tr>'
    return s+'</tbody></table></div>'


def bars(summary):
    s='<svg viewBox="0 0 740 200" role="img" aria-label="Modeled supply extrema in volts. R4G narrows the interval inside the two comparison lines.">'
    x=lambda value:140+(value-4.5)*513
    for j,(key,r) in enumerate(summary.items()):
        y=43+j*40
        a,b=x(r['min_V']),x(r['max_V'])
        color='#bd4f32' if j<2 else '#08756a'
        s+=f'<text x="5" y="{y+5}">{key}</text><rect x="{a}" y="{y-8}" width="{b-a}" height="16" rx="4" fill="{color}"/>'
        s+=f'<text text-anchor="end" x="{a-7}" y="{y+5}">{r["min_V"]:.3f}</text>'
        s+=f'<text x="{b+7}" y="{y+5}">{r["max_V"]:.3f}</text>'
    for v in (4.71,5.5):
        s+=f'<path d="M{x(v)} 24V185" stroke="#203244" stroke-dasharray="4,4"/><text x="{x(v)}" y="16" text-anchor="middle">{v} V</text>'
    return s+'</svg>'


def render(embed):
    s=json.loads((OUT/'summary.json').read_text())
    events=rows(OUT/'interruption-summary.csv')
    require(s['logic']['both_high_after']==7 and s['cam']['flashes']['F.Paste']==905 and
            s['population']['priority_queries']==14 and len(events)==12,'Update report scope')
    picture='guard.png' if not embed else 'data:image/png;base64,'+b64encode((OUT/'guard.png').read_bytes()).decode()
    data=dict(picture=picture,matrix=matrix(),bars=bars(s['rail']),
        changes=table(rows(OUT/'change-list.csv'),dict(Reference='Ref',Value='Value',MPN='Part number',Listing='Candidate code')),
        power=table(events,dict(model='Model',filter_A='Initial L1, A',preloaded='Load preloaded',cases='Cases',
                    over_300='Over 300 W',peak_W='Max W',reversals='Reversals')),
        procurement=table(rows(OUT/'priority-queries.csv'),dict(Refs='Position',MPN='Part number',Need='Five-board qty',Review='Review action')),
        pins=table(rows(OUT/'inhibit-inspection.csv'),dict(Ref='Ref',Pad='Pad',Net='Net',X_mm='X, mm',Y_from_top_mm='Y from top, mm',Status='Inspection')),
        hash=s['input_sha256']['PlasmaBridge_R4G.kicad_pcb'])
    text=Path(__file__).with_name('production.html.in').read_text()
    for k,v in data.items():
        text=text.replace('@@'+k+'@@',v)
    require('@@' not in text,'Missing template data')
    return text


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--standalone',type=Path)
    args=parser.parse_args()
    report=OUT/'index.html'
    text=render(False)
    if args.write:
        report.write_text(text)
    else:
        require(text==report.read_text(),'Stale R4G report')
    if args.standalone:
        require(not args.standalone.exists() and not args.standalone.resolve().is_relative_to(DEST.parent),
                'Use a new external path')
        args.standalone.write_text(render(True))
