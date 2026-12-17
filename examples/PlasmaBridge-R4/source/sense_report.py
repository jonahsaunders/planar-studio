"""Produce a portable evidence review from the independent R4S checks."""
import argparse
from base64 import b64encode
from html import escape
import json
from parts import ROOT,rows,require,index

OUT=ROOT/'R4S/review'


def chart(data,series,x,y,limit=None):
    # Coordinates in the same units as the source columns.
    def X(v):return 52+682*(v-x[0])/(x[-1]-x[0])
    def Y(v):return 222-198*(v-y[0])/(y[-1]-y[0])
    svg=['<svg viewBox="0 0 756 263" role="img" aria-label="'+escape(' and '.join(n for k,n,h in series))+'">']
    for yy in y:
        line=Y(yy)
        svg.append(f'<path d="M52 {line}H734" stroke="#dbe2e6"/><text x="40" y="{line+5}" text-anchor="end">{yy}</text>')
    for xx in x:
        svg.append(f'<text x="{X(xx)}" y="248" text-anchor="middle">{xx}</text>')
    if limit:
        svg.append(f'<path d="M52 {Y(limit)}H734" stroke="#be442d" stroke-width="2" stroke-dasharray="5 5"/>')
    for key,desc,color in series:
        line=' '.join(f'{X(t):.2f},{Y(r[key]):.2f}' for t,r in data)
        svg.append(f'<polyline fill="none" stroke="{color}" points="{line}" stroke-width="2.2" stroke-linejoin="round"/>')
        if len(data)<100:
            for t,r in data:
                svg.append(f'<circle cx="{X(t)}" cy="{Y(r[key])}" r="4" fill="{color}"><title>{desc} • {t:g} µs • {r[key]:.2f} W</title></circle>')
    legend=''.join(f'<span style="color:{color}">● {desc}</span>' for _,desc,color in series)
    return ''.join(svg)+f'</svg><div class="legend">{legend}</div>'


def table(head,body):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+escape(c)+'</th>' for c in head)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+escape(str(c))+'</td>' for c in row)+'</tr>' for row in body)+'</tbody></table></div>'


def report():
    def read(p):return rows(OUT/(p+'.csv'))
    def obj(p):return json.loads((OUT/(p+'.json')).read_text())
    summary=obj('summary')
    cover=obj('coverage')['tally']
    dc=obj('monitor')['dc']
    sweep=read('sense-summary')
    s=index(sweep,'scenario')
    energy=read('isolation-summary')
    freq=[(int(r['wait_us']),{'P':float(r['peak_W'])}) for r in energy if r['source']=='persistent' and r['layout']=='R4S']
    load=chart(freq,[('P','Peak complete-cycle average','#087563')],[0,4,8,12,16,20,24,28,32],[200,250,300,350,400,450],300)
    trace=[(float(r['time_us']),{k:float(r[k]) for k in ('clamp_V','pin_V')}) for r in read('clamp-trace')]
    wave=chart(trace,[('clamp_V','Raw divider','#798ba3'),('pin_V','Comparator input','#006f60')],
               [0,3,6,9,12,15,18,21],[-1,0,1,2,3,4,5,6],2.5)
    inv=index(obj('coverage')['lines'],'mpn')
    supply=table(['Part','Need','Archive','Quote review'],[
        [r['MPN'],r['Need'],inv[r['MPN'].upper()]['coverage'],r['Review']] for r in read('priority-queries')])
    results=table(['Challenge','Cases','Outside rails','At or above 2.5 V','Minimum','Maximum'],
        [[r['scenario'],r['cases'],r['rail_violations'],r['crossings'],f"{float(r['minimum_V']):.3f} V",
           f"{float(r['maximum_V']):.3f} V"] for r in sweep])
    power=table(['Delay','Over 300 W','Peak','L1 peak','Bank bound'],
        [[r['wait_us']+' µs',r['above_300']+' / 648',f"{float(r['peak_W']):.1f} W",
          f"{float(r['peak_L1_A']):.2f} A",f"{float(r['voltage_bound_V']):.1f} V"]
         for r in energy if r['source']=='persistent' and r['layout']=='R4S'])
    contacts=table(['Port','Challenge','Demand','Outcome'],[[r['connector'],r['challenge'],r['demand'],
                r['classification']] for r in read('contact-demands')])
    image=b64encode((OUT/'monitor.png').read_bytes()).decode()
    pop=summary['population']
    require(s['R4S']['rail_violations']=='0' and s['direct 0.2 pF']['rail_violations']=='2' and
            pop['RFQ_groups']==98 and len(freq)==12,'Revisit conclusions')
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PlasmaBridge R4S · Engineering review</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f5f4;color:#172e36;font:16px/1.52 system-ui,sans-serif}}
header{{background:#102d36;color:white}}main,header>div{{max-width:1160px;padding:36px 40px;margin:auto}}
h1,h2,h3,p,figure{{margin:0}}h1{{font:600 clamp(36px,5vw,64px)/1.05 system-ui;letter-spacing:-.045em;margin:30px 0 15px}}
h2{{font-size:28px;letter-spacing:-.03em;line-height:1.23;margin-bottom:14px}}h3{{font-size:19px;margin-bottom:8px}}
p{{max-width:79ch;margin-bottom:14px}}header p{{color:#deeeed}}.top,.legend,nav{{display:flex;gap:18px;align-items:center;flex-wrap:wrap}}
.top{{justify-content:space-between}}.tag,small,nav{{font:bold 12px/1.4 ui-monospace,monospace;letter-spacing:.07em;text-transform:uppercase}}
.tag{{color:#88e5c5}}small{{color:#047862;display:block;margin-bottom:10px}}
b.stop{{background:#ffca91;color:#41260e;font-size:13px;border-radius:4px;padding:7px 14px}}
nav{{margin-top:26px}}a{{color:inherit;text-underline-offset:4px}}.grid,.stats{{display:grid;grid-template-columns:1fr 1fr;gap:24px}}
.stats{{grid-template-columns:repeat(4,1fr);margin:0 0 34px;gap:0;border-bottom:1px solid #c9d5d7;padding:0 0 26px}}
.stats div{{padding:0 16px 0 0;font-size:14px}}.stats strong{{display:block;font:600 32px/1.35 system-ui;font-variant-numeric:tabular-nums}}
section{{margin-bottom:34px}}.panel{{padding:24px;border:1px solid #d6dfdf;border-radius:10px;background:white;min-width:0}}
figure{{background:white;border:1px solid #d6dfdf;border-radius:10px;overflow:hidden}}img{{width:100%;display:block}}
figcaption,footer,.legend{{font-size:13px;color:#496067}}figcaption{{padding:12px 18px}}.warn{{background:#fff0de;padding:16px 18px;border-left:4px solid #b54928;margin:16px 0;color:#68341e}}
svg{{display:block;width:100%;height:auto}}svg text{{font:17px system-ui;fill:#43585e}}.legend{{justify-content:center;font-weight:600;margin:0 0 18px}}
details{{margin-top:14px;border-top:1px solid #d6dfdf}}summary{{cursor:pointer;padding:14px 0;color:#006859;font-weight:700}}.scroll{{overflow-x:auto}}
table{{border-collapse:collapse;font-size:14px;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:9px 10px;text-align:left;vertical-align:top;border-bottom:1px solid #e1e8e8}}th{{background:#e9efef}}tr:hover{{background:#f0f8f4}}
li{{margin-bottom:10px}}footer{{padding:15px 0;overflow-wrap:anywhere}}
@media(max-width:830px){{.grid{{grid-template-columns:1fr}}.stats{{grid-template-columns:1fr 1fr;gap:18px}}main,header>div{{padding:22px}}.panel{{padding:15px}}}}
@media print{{body{{background:white;font-size:11pt}}header{{color:#102d36;background:white}}header p,.tag{{color:#102d36}}nav{{display:none}}.panel,figure,svg,tr{{break-inside:avoid}}.scroll{{overflow:visible}}}}
</style>
<header><div><div class="top"><span class="tag">Planar Studio &nbsp; / &nbsp; Design review &nbsp; / &nbsp; 17 Dec 2026</span><b class="stop">ENGINEERING HOLD</b></div>
<h1>PlasmaBridge R4S</h1>
<p>Both overvoltage inputs now have local filters. The revised board still needs independent interruption, validated fault coverage and a defined load. Keep all seven inhibits open. Do not order, fabricate, assemble, program or energize.</p>
<nav><a href="#layout">01 Layout</a><a href="#sense">02 Sensing</a><a href="#stop">03 Shutdown</a><a href="#build">04 Build</a><a href="#supply">05 Sourcing</a></nav></div></header>
<main><div class="stats"><div><strong>0</strong>KiCad findings</div><div><strong>0 / 42</strong>Pin rail excursions in replay</div>
<div><strong>25 / 42</strong>Cases reaching 2.5 V</div><div><strong>109</strong>Unpriced inquiry lines</div></div>
<section class="grid" id="layout"><div><small>01 &nbsp; Board revision</small><h2>Two shorter input paths</h2>
<p>R152 and R153 separate the clamped dividers from U101 and U102. C211 and C212 move next to the comparators and change to 1 nF. R154 and R155 bias each filtered input toward a trip if the series resistor opens.</p>
<p>Four resistors added, two capacitors moved and 390 previous footprint locations retained. The layout preserves the clearance rules, zone boundaries and five printed winding patterns checked against the earlier design.</p>
<div class="warn">A broken upper divider can still hide an overvoltage on one channel. A series open can take 34.34 µs to reach the trip point in the 230 V model.</div>
<p>Open the R4S subfolder in Backplane. Keep the project libraries in their original relative locations.</p></div>
<figure><img alt="KiCad view of U102 above U101 with the revised series resistors and input capacitor pads" src="data:image/png;base64,{image}">
<figcaption>KiCad copper and land view. Some component bodies are absent. Physical fit remains open.</figcaption></figure></section>
<section class="panel" id="sense"><small>02 &nbsp; ngspice and DC corner checks</small><h2>Rail excursions fell from 12 to zero in the matched replay</h2>
<div class="grid"><div><h3>Voltage at the two nodes over 21 µs</h3>{wave}
<p>320 V model, positive polarity and 1 pF raw coupling. The dashed line marks 2.5 V. This case begins above threshold.</p></div>
<div><p>The 42 revised inputs range from 1.095 to 3.520 V. In 11 cases starting at 230 or 300 V the pin still reaches 2.5 V. At 320 V all 14 already start above the revised nominal trip point.</p>
<p>Across 512 DC endpoints the calculated trip range is {dc['R4S']['min_V']:.2f}–{dc['R4S']['max_V']:.2f} V. For a 300 to 340 V step, passive delay reaches {dc['R4S']['slow_us']:.2f} µs, up from {dc['R4G']['slow_us']:.2f} µs. No logic or hardware release time is included.</p>
<div class="warn">Two of 18 direct 0.2 pF cases exceeded a supply rail. Capacitor opens and series shorts also failed. The coupling and diode models need physical validation.</div></div></div>
<details><summary>Compare all 250 modeled challenges</summary>{results}</details></section>
<section class="panel" id="stop"><small>03 &nbsp; Energy and external contacts</small><h2>Removing drive leaves a charged bank</h2>
<div class="grid"><div><h3>Power in W against assumed delay in µs</h3>{load}<p>The dashed line marks the 300 W comparison. The model assumes perfect opening at both source and load, with current continuity. These devices are absent from R4S.</p></div>
<div><p>Persistent source before opening, 648 starting states per delay. A 12 µs delay produced five over-limit cases. The 32 µs result reached 440 W. Even immediate separation leaves up to 207.9 mJ on the bank side.</p>
<p>With drive already gone and the load still connected, the parent stress study reached 826 W. A pilot-coil command cannot prove energy isolation.</p>
<div class="warn">13 of 41 contact challenges left high outputs. Five more lacked a physical observation. Measure actual opening, residual energy and restart lockout before release.</div></div></div>
<details><summary>Review assumed interruption delays</summary>{power}</details>
<details><summary>Review the four connector paths</summary>{contacts}</details></section>
<section class="grid" id="build"><div class="panel"><small>04 &nbsp; Fabrication review</small><h2>396 footprints on four layers</h2>
<p>ERC, saved and refilled DRC, schematic parity and unconnected checks were clean. The CAD comparison matched 1,810 IPC records on 201 named nets. Nine U4 bores need fill review. Confirm 67 mask webs and all 15 cutouts with the fabricator.</p>
<div class="warn">Reject the native fit-only stencil. It retains 913 front openings where the ten-position study needs 126. No released CAM is included.</div></div>
<div class="panel"><small>Release evidence still required</small><ol>
<li>Agreed load and fixture limits, independent interruption and verified discharge.</li>
<li>Measured coupling, clamp current, trip latency and failure response on approved test equipment.</li>
<li>Qualified magnetics, high-voltage insulation, thermal behavior and controller fault handling.</li>
<li>Signed fabrication, assembly, test and supplier reviews for the same revision.</li></ol>
<p>Keep J7, R31–R34, R201 and R211 empty. Never connect mains.</p></div></section>
<section class="panel" id="supply"><small>05 &nbsp; GitHubPartFinder · five boards</small><h2>98 part groups and 11 service lines</h2>
<p>{pop['placements']} SMT placements per board. The saved stock observations cover {cover['covered']} groups by count, leave {cover['short']} short and {cover['unknown']} without a match. Confirm U4 stepping separately. All quantities need fresh quotes. No order or stock reservation has been made.</p>
<details open><summary>Review the {cover['priority']} priority lines</summary>{supply}</details></section>
<footer>KiCad 10.0.8 &nbsp; / &nbsp; ngspice 44.2 &nbsp; / &nbsp; Simulated and CAD evidence only<br>R4S board SHA-256 &nbsp; {summary['input_sha256']['PlasmaBridge_R4S.kicad_pcb']}</footer></main></html>
"""


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    result=report()
    path=OUT/'index.html'
    if args.write:
        path.write_text(result)
    else:
        require(result==path.read_text(),'Stale R4S report')
