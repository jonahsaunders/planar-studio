"""Self-contained, read-only plot of saved ngspice transitions."""
import argparse
import base64
import json
import math
from parts import rows,require
from r4n_board import OUT

MODES=('Bank protection','+ Terminal monitor','+ Ideal absorber')
COLORS=('#a43825','#8850b1','#036955')
LABELS={'extinction':'Extinction','restrike':'Restrike','flash':'Flash','open':'Open','conducting':'Conducting','short':'Short'}
EVENTS={'extinction':'The load stops conducting at 12 µs. Current in the series inductor continues into the terminal capacitance.',
        'restrike':'The load opens at 12 µs and conducts again at 15 µs. A second conduction event can hide a brief voltage spike.',
        'flash':'A short pulse ends near 2.85 µs. The voltage can rise after the pulse ends.',
        'open':'The channel never conducts. A charged, open terminal can draw very little current.',
        'conducting':'The model imposes a conducting branch from 2 µs. The current and voltage change together.',
        'short':'The low-resistance branch begins at 2 µs. The series inductance limits the initial rise in current.'}


def figure(group):
    vals=[p[3] for g in group for p in g['points']]
    step=250 if max(vals)>700 else 100
    lo=step*math.floor(min(0,min(vals))/step)
    hi=step*math.ceil(max(350,max(vals))/step)
    x=lambda t:66+7.45*t
    y=lambda v:288-265*(v-lo)/(hi-lo)
    lines=['<svg viewBox="0 0 1000 338" role="img" aria-label="Terminal voltage versus time in microseconds">']
    for v in range(lo,hi+1,step):
        lines.append(f'<path d="M66 {y(v):.1f}H960" stroke="#dae0df"/><text text-anchor="end" x="54" y="{y(v)+5:.1f}">{v}</text>')
    for t in range(0,121,20):
        lines.append(f'<path d="M{x(t)} 22V288" stroke="#dae0df"/><text x="{x(t)}" y="316" text-anchor="middle">{t}</text>')
    lines.append(f'<path d="M66 {y(325):.2f}H960" stroke="#434b55" stroke-dasharray="4 5"/>')
    for i,g in enumerate(group):
        path=' '.join(f'{x(p[0]):.2f},{y(p[3]):.2f}' for p in g['points'])
        dash=['','stroke-dasharray="8 4"',''][i]
        lines.append(f'<polyline class="line m{i}" points="{path}" fill="none" stroke="{COLORS[i]}" stroke-width="{[3.7,3,2][i]}" {dash}/>')
    return ''.join(lines)+'</svg>'


def build():
    traces=json.loads((OUT/'fixture-traces.json').read_text())
    controls=[]
    panels=[]
    for key,title in LABELS.items():
        group=[g for g in traces if g['row']['scenario']==key]
        require([(g['row']['terminal_monitor'],g['row']['absorber']) for g in group]==[(0,0),(1,0),(1,1)],key)
        controls.append(f'<label for="s{key}">{title}</label>')
        values=[]
        for i,g in enumerate(group):
            r=g['row']
            trigger=f"{r['break_us']:.2f} µs" if r['break_us']!='' else 'No trip'
            values.append(f'''<tr><th style="color:{COLORS[i]}">{MODES[i]}</th><td>{r['terminal_max_V']:.1f} V</td>
<td>{r['max_bank_V']:.1f} V</td><td>{trigger}</td><td>{r['residual_terminal_V']:.1f} V</td></tr>''')
        panels.append(f'''<section id="p{key}"><h2>{title}</h2><p>{EVENTS[key]}</p>
<div class="axis"><span>Terminal voltage (V)</span><span>Dashed horizontal line at 325 V</span></div>
{figure(group)}<div class="axis"><span>Time (µs)</span><span>Initial bank 230 V &nbsp; · &nbsp; 500 pF</span></div>
<div class="scroll"><table><thead><tr><th>Model</th><th>Terminal peak</th><th>Bank peak</th><th>Break</th><th>Terminal at 120 µs</th></tr></thead>
<tbody>{''.join(values)}</tbody></table></div></section>''')
    inputs=''.join(f'<input type="radio" id="s{k}" name="scene" aria-label="{v}" '+('checked' if k=='extinction' else '')+'>' for k,v in LABELS.items())
    rules=''.join(f'#s{k}:checked~#p{k}{{display:block}} #s{k}:checked~nav label[for=s{k}]{{background:#153e3b;color:white}} #s{k}:focus-visible~nav label[for=s{k}]{{outline:3px solid #ba681d}}' for k in LABELS)
    boxes=''.join(f'<input type="checkbox" id="c{i}" checked aria-label="{label}">' for i,label in enumerate(MODES))
    toggles=''.join(f'<label style="color:{COLORS[i]}" for="c{i}">{label}</label>' for i,label in enumerate(MODES))
    rules+=''.join(f'#c{i}:not(:checked)~section .m{i}{{display:none}} #c{i}:not(:checked)~aside label[for=c{i}]{{opacity:.55;text-decoration:line-through}} #c{i}:focus-visible~aside label[for=c{i}]{{outline:3px solid #ba681d}}' for i in range(3))
    img=base64.b64encode((OUT/'bank.png').read_bytes()).decode()
    tails=rows(OUT/'tail.csv')
    def remaining(d,brake=0):
        return sum(float(r['tail_terminal_V'])>.1 for r in tails if int(r['load_discharge'])==d and int(r['brake'])==brake)
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>PlasmaBridge R4N · Load transients</title><style>
*{box-sizing:border-box}body{background:#eef1ec;color:#182e31;font:16px/1.48 system-ui,sans-serif;margin:0}main{max-width:1070px;margin:auto;padding:24px}
header{display:flex;align-items:center;justify-content:space-between;font-weight:700;letter-spacing:1px;gap:12px;font-size:13px}strong{color:#8b311b;background:#ffebd6;padding:6px 10px;border-radius:5px}h1{font-size:clamp(31px,5vw,52px);line-height:1.1;letter-spacing:-1.5px;margin:26px 0 8px}
h2{font-size:23px;margin:12px 0 4px}p{margin:6px 0 16px;max-width:82ch}article,footer{border:1px solid #d9dfd6;border-radius:14px;background:white;padding:20px;margin:15px 0}article{position:relative}input{position:absolute;opacity:0;width:1px;height:1px}
nav,aside,.axis{display:flex;gap:8px;flex-wrap:wrap}label{cursor:pointer;padding:8px 12px;border-radius:7px;font-weight:650;font-size:14px}nav label{background:#edf1f0}aside{margin:14px 0 8px;border-block:1px solid #dce3dd;padding:5px 0}aside label:before{content:"● ";font-size:15px}section{display:none}
.axis{justify-content:space-between;font-size:13px;color:#516164}svg{display:block;width:100%;font:16px system-ui;fill:#526264}.scroll{overflow-x:auto}table{font-variant-numeric:tabular-nums;width:100%;border-collapse:collapse;font-size:14px;margin-top:10px;white-space:nowrap}td,th{padding:10px 8px;border-bottom:1px solid #dce3dd;text-align:right}th:first-child{text-align:left}
footer{display:grid;grid-template-columns:1.1fr 1fr;gap:22px}img{width:100%;border-radius:8px}small{display:block;color:#4f6162;font-size:14px}
@media(max-width:680px){main,article,footer{padding:12px}footer{display:block}label{font-size:13px;padding:6px 8px}.axis{font-size:12px}svg{font-size:22px}}
'''+rules+'''</style><main><header>PLASMABRIDGE &nbsp; / &nbsp; R4N<strong>ENGINEERING HOLD</strong></header>
<h1>What happens when the load opens?</h1>
<p>Explore recorded ngspice simulations. The load changes are imposed. These traces cannot establish a plasma strike or qualify the supply. Keep all hardware disconnected and unpowered.</p>
<article>'''+inputs+boxes+'<nav>'+''.join(controls)+'</nav><small>Select an event. Toggle the colored traces to compare overlapping results.</small><aside>'+toggles+'</aside>'+''.join(panels)+'''</article>
<footer><div><h2>What the board changes</h2><p>D209 adds a second charging path on the left of R156. Either diode alone cleared the simulated open-diode voltage fault. Both paths share the same bank.</p>
<img alt="KiCad rendering of D209, damping resistors and D206" src="data:image/png;base64,'''+img+'''"><small>KiCad rendering with partial component models</small></div>
<div><h2>What remains outside the board</h2><p>The modeled load break, independent trip, absorber and discharge paths are external. The 4 µs delay failed in 144 of 648 full-preload cases. A modeled 1 µs load break avoided cycle-average power violations. Instantaneous power still crossed 300 W.</p>
<h2>Residual charge</h2><p>In a separate 4 ms stop test, '''+str(remaining(0))+''' of 36 simulations retained more than 0.1 V at the terminal with the absorber alone. With an additional simulated terminal discharge, '''+str(remaining(1))+''' of 36 did. Adding switched series damping left '''+str(remaining(1,1))+''' of 36 above that mark. This is a numerical comparison only.</p></div></footer>
<small>Offline replay · 120 µs plots from the zero initial filter current cases · 325 V applied as a provisional terminal screen · No data leaves this file.</small></main></html>
'''


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    target=OUT/'index.html'
    if parser.parse_args().write:
        target.write_text(build())
    else:
        require(target.read_text()==build(),'Stale replay')
