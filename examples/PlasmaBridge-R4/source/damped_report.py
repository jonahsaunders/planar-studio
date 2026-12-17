"""Generate the standalone R4D review and blank unpowered bank inspection record."""
from base64 import b64encode
import json
from damped_board import DATA,OUT,AT
from damped_study import verify
from parts import rows,save,index,require
from sense_report import chart,table


def read(name):
    return rows(OUT/(name+'.csv'))


def inspection(out):
    instructions={
      'C35':'Larger 11 mm envelope, 1u mark. Reject a 220 nF part or former 2.2 uF bank part.',
      'C36':'Smaller 6 mm envelope, 220n mark. Reject a 1 uF part or former 2.2 uF bank part.',
      'D206':'Cathode band at K and square pad 1. Opposite direction to D8. Verify lead formation.',
      'D8':'Relocated 2 mm. Check band at upper K and body clearance to C36.',
      'R44':'Pad 1 now on BANK_D. Verify the second bleed chain against revision-specific net data.'}
    part_map={ref:r['MPN'] for r in read('R4D-partfinder-HOLD') for ref in r['Reference'].split(',')}
    design=[]
    for ref in ('C35','C36','R156','R157','R158','D206','D8','R44'):
        x,y,rot=AT.get(ref,(323.7,204.3125,-90))
        check=instructions.get(ref,'220 ohm PR01. Check lead bends, coating and spacing between bodies.')
        if ref in DATA:
            require(part_map[ref]==DATA[ref][1],'Inspection MPN '+ref)
        design.append(dict(revision='R4D',reference=ref,expected_MPN=part_map[ref],origin_X_mm=x,
                origin_Y_from_top_mm=y,angle_deg=rot,inspection=check))
    items=[]
    for number in range(1,6):
        for r in design:
            items.append(dict(slot=number,**r,board_serial='',lot='',observed_part='',photo='',reviewer='',
                         result='OPEN',release='HOLD'))
    save(out/'bank-inspection.csv',items)
    return table(['Position','Exact part','Unpowered review'],[
        [r['reference'],r['expected_MPN'],r['inspection']] for r in design])


def report(out,work):
    assembly=inspection(out)
    summary=json.loads((OUT/'summary.json').read_text())
    dc=json.loads((OUT/'endpoints.json').read_text())
    coverage=json.loads((OUT/'coverage.json').read_text())['tally']
    results=read('transfer-summary')
    lookup=index(results,'scenario')
    def scenario_table(lines):
        return table(['Case','Peak W','Over 300 W','Above 325 V','Below 0 V','Settled'],[
                [r['scenario'],f"{float(r['peak_W']):.2f}",r['over_300'],r['above_325'],r['negative'],r['settled']]
                for r in lines])
    cases=scenario_table(results)
    wrong=scenario_table(read('misloads'))
    inventory=table(['Part number','Five boards','Review request'],
              [[r['MPN'],r['Need'],r['Review']] for r in read('priority-queries')])
    spec=table(['Study','Peak W per resistor','Energy per resistor','4 ms mean per resistor'],[
              [r['scenario'],f"{float(r['peak_each_W']):.1f} W",f"{float(r['integrated_each_mJ']):.2f} mJ",
               f"{float(r['mean_over_4ms_each_W']):.2f} W"] for r in read('part-stress')])
    traces=[]
    for name in ('normal','preloaded'):
        points=read(name+'-trace')
        traces.append(chart([(float(r['time_us']),{'W':float(r['cycle_W'])}) for r in points if float(r['time_us'])<=600],
                [('W','Case '+points[0]['case']+' • 130 kHz cycle average, W','#006e62' if name=='normal' else '#b24725')],
                [0,100,200,300,400,500,600],[0,100,200,300,400,500],300))
    groups=[read(name+'-cases') for name in ('normal','off','preloaded')]
    require(all(len(g)==648 for g in groups),'Missing cases')
    series=[]
    for a,b,c in zip(*groups):
        require(a['case']==b['case']==c['case'],'Mismatched model rows')
        series.append([float(a[k]) for k in ('vin','ohm','Lseries_mH','delay_cycles','bank_initial_V')]+
                      [[round(float(r[k]),3) for k in ('peak_W','rolling_W','bus_max_V','bus_min_V','damping_mJ')] for r in (a,b,c)])
    require(dc['settled']==41472 and lookup['both preloaded off']['over_300']=='96' and
            lookup['R4D']['settled']=='648','Revisit summary')
    image=b64encode((OUT/'bank.png').read_bytes()).decode()
    markup=f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PlasmaBridge R4D · Output bank review</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;color:#112f37;background:#f3f6f6;font:16px/1.52 system-ui,sans-serif}}
main,header>div{{max-width:1180px;margin:auto;padding:34px 40px}}header{{background:#0b2b34;color:#f5f9fa}}
header p{{color:#c8dede;max-width:83ch}}h1,h2,h3,p,figure{{margin:0}}h1{{font:620 clamp(36px,5vw,64px)/1.1 system-ui;letter-spacing:-.045em;margin:29px 0 14px}}
h2{{font-size:27px;line-height:1.23;letter-spacing:-.025em;margin-bottom:14px}}h3{{font-size:18px;margin-bottom:9px}}
a{{color:inherit;text-underline-offset:4px}}nav,.top,.legend,.choose{{display:flex;align-items:center;flex-wrap:wrap;gap:18px}}
.top{{justify-content:space-between}}nav,.top,small{{font:650 12px/1.5 ui-monospace,monospace;text-transform:uppercase;letter-spacing:.08em}}
nav{{margin-top:24px}}.top{{color:#8fe0c7}}.tag{{color:#532009;background:#ffcb97;padding:7px 13px;border-radius:5px}}
p{{margin-bottom:14px}}small{{display:block;color:#006451;margin:0 0 12px}}
section{{margin-bottom:28px}}.split,.stats{{display:grid;grid-template-columns:1fr 1fr;gap:24px}}.split>*{{min-width:0}}
.stats{{grid-template-columns:repeat(4,1fr);border-bottom:1px solid #c8d3d5;padding-bottom:24px;font-size:14px}}.stats b{{display:block;color:#12554f;font-size:32px;line-height:1.3;letter-spacing:-.025em}}
.box,figure{{background:#fff;border-radius:10px;border:1px solid #dbe3e4;overflow:hidden}}.box{{padding:25px}}
.alert{{padding:14px 16px;border-left:4px solid #c25b2b;background:#fff0de;color:#693211;margin:15px 0}}
img{{width:100%;display:block}}figcaption,footer,.legend{{font-size:13px;color:#49646b}}figcaption{{padding:12px 15px}}
svg{{display:block;width:100%}}svg text{{font:17px system-ui;fill:#43585e}}.legend{{justify-content:center;font-weight:600;margin:0 0 15px}}
details{{border-top:1px solid #dbe3e4;margin-top:14px}}summary{{cursor:pointer;font-weight:650;color:#006858;padding:14px 0}}
.scroll{{overflow:auto}}table{{border-collapse:collapse;font-size:14px;width:100%;font-variant-numeric:tabular-nums}}th,td{{border-bottom:1px solid #dfe6e6;padding:9px;text-align:left;vertical-align:top}}th{{background:#edf3f3}}tr:hover{{background:#f5faf7}}
label,button,input{{font:inherit}}input,button{{border-radius:5px;border:1px solid #a4bbbd;background:#fff;padding:6px 9px;color:#14393a}}button{{cursor:pointer}}#inputs{{color:#006859;margin-top:14px}}td.bad{{color:#a32812;font-weight:bold}}footer{{overflow-wrap:anywhere}}
@media(max-width:800px){{.split{{grid-template-columns:1fr}}.stats{{grid-template-columns:1fr 1fr}}main,header>div{{padding:18px}}.box{{padding:15px}}}}
@media print{{body{{background:white;font-size:11pt}}header{{background:white;color:#102d36}}header p,.top{{color:inherit}}nav,.choose{{display:none}}.scroll{{overflow:visible}}tr,svg,figure{{break-inside:avoid}}}}
</style></head>
<body><header><div><div class="top"><span>Planar Studio / Power electronics / 17 Dec 2026</span><span class="tag">Engineering hold</span></div>
<h1>PlasmaBridge R4D</h1>
<p>The split output bank reduced the worst nominal cycle average to 269.2 W. Several faults still exceed 300 W. This candidate has no verified independent interruption or discharge system. Do not order, fabricate, assemble, program or energize.</p>
<nav><a href="#change">01 Design</a><a href="#result">02 Energy</a><a href="#compare">03 Cases</a><a href="#fit">04 Assembly</a><a href="#supply">05 Sourcing</a></nav></div></header>
<main><section class="stats"><div><b>54.9 mJ</b>Stored at 300 V, down from 198 mJ</div><div><b>648 / 648</b>Nominal cases settled</div><div><b>16 / 108</b>Distinct preloaded cases above 300 W</div><div><b>0</b>KiCad ERC and DRC findings</div></section>
<section class="split" id="change"><div><small>01 / Board revision</small><h2>Two capacitor nodes, each with a bleed path</h2>
<p>C36 remains across the output. C35 charges through D206 and returns energy through R156, R157 and R158. The two earlier bleed chains now serve separate capacitor nodes. The Renco choke remains unchanged.</p>
<p>The board adds four through-hole positions. Two new 15 mm capacitor patterns replace the earlier 27.5 mm pair. D8 moved 2 mm. The approved scope is design review only.</p>
<div class="alert"><b>Same pitch, different values.</b> Swapping C35 and C36 produced 36 modeled over-limit cases. The board now marks 1u and 220n. The K mark on D206 identifies its cathode.</div></div>
<figure><img src="data:image/png;base64,{image}" alt="KiCad view of the new damping network beside the output choke">
<figcaption>KiCad view of the actual R4D layout with simplified component envelopes. The board is unbuilt.</figcaption></figure></section>
<section class="box" id="result"><small>02 / Energy balance</small><h2>Nominal improvement leaves faults to resolve</h2>
<p>The same model found 112 over-limit R4S cases and zero R4D cases in 648 normal transfers. At 64 endpoint combinations, all {dc['settled']:,} R4D cases settled. The largest rolling cycle average was {dc['rolling_W']:.2f} W. Peak voltage reached {dc['bus_max_V']:.2f} V. This is a 4 ms resistive-load model.</p>
<div class="split"><div><h3>Worst nominal case, first 600 µs</h3>{traces[0]}</div><div><h3>Worst preloaded case, first 600 µs</h3>{traces[1]}</div></div>
<p>Each graph shows its own worst case. The dashed comparison is 300 W. Preloaded cases start with energy in both inductors and no incoming source. The second peak reaches 402.32 W.</p>
<div class="alert"><b>Release blocked.</b> A persistent source, delayed cutoff, a shorted damping element or a missing main capacitor can exceed the limits. Negative voltages flag reverse conduction. Real clamp stress and source removal require independent validation.</div>
<p>The independent ngspice replay agreed on all 216 power classifications. With drive absent, 16 of 108 preloaded states exceeded the ceiling, compared with 28 in R4S. They appear six times each in the 648-row replay. The earlier sensor challenge with 0.2 pF direct coupling still has two rail excursions.</p>
<details><summary>All 21 scenarios, 648 cases each</summary>{cases}</details>
<details><summary>Resistor stress and thermal review</summary><p>These figures assume equal sharing and a single transient. A 4 ms mean of 1.61 W per resistor in the worst nominal case requires pulse and repetition review. No operating cadence is approved.</p>{spec}</details></section>
<section class="box" id="compare"><small>03 / Offline data explorer</small><h2>Compare the same starting case</h2>
<div class="choose"><label>Case number &nbsp;<input id="case" type="number" min="1" max="648" value="33"></label>
<button data-case="33">Highest nominal power</button><button data-case="30">Highest preloaded power</button>
<button data-case="9">Highest nominal resistor energy</button></div>
<p id="inputs" aria-live="polite"></p><div class="scroll"><table><thead><tr><th>R4D conditions</th><th>Peak W</th><th>Rolling W</th><th>Bus high V</th><th>Bus low V</th><th>Resistor network mJ</th></tr></thead><tbody id="values"></tbody></table></div>
<noscript>Enable JavaScript to inspect individual saved cases. All summary tables and charts remain available above.</noscript>
<p style="margin-top:14px">The preloaded row assumes 3 A in L1 and the initial load current corresponding to 230 W. No new simulation or hardware control occurs here.</p></section>
<section class="box" id="fit"><small>04 / Inspection scope</small><h2>400 footprints and seven retained inhibits</h2>
<p>Keep J7, R31–R34, R201 and R211 empty. The CAD comparison matched 1,818 IPC records across 202 named nets and 305 top SMT positions. The local STEP comparison found a minimum modeled gap of 1.0 mm. This does not establish electrical spacing, thermal performance or lead-forming tolerance.</p>
<details open><summary>Bank assembly inspection</summary>{assembly}</details><details><summary>Capacitor placement errors</summary>{wrong}</details>
<p class="alert">Reject the native FIT-HOLD stencil. It retains all 913 top-side openings. A selective comparison counted 126. No fabrication package has been released.</p></section>
<section class="box" id="supply"><small>05 / Five-board inquiry</small><h2>101 component groups and 11 service lines</h2>
<p>Historical counts cover {coverage['covered']} groups. {coverage['short']} were short and {coverage['unknown']} lacked an exact observation. Confirm U4 stepping separately. All 112 lines need current quotes. No supplier has received an order.</p>
<details><summary>All 19 priority lines</summary>{inventory}</details></section>
<footer>R4D / KiCad 10.0.8 / ngspice 44.2 / Simulation and design evidence only<br>PCB SHA-256 &nbsp; {summary['sha256']['PlasmaBridge_R4D.kicad_pcb']}</footer></main>
<script id="cases" type="application/json">{json.dumps(series,separators=(',',':'))}</script>
'''
    markup+='''<script>
const data=JSON.parse(document.getElementById("cases").textContent);
const field=document.getElementById("case");
function show() {
  const n=Number(field.value);
  const target=document.getElementById("values");
  const caption=document.getElementById("inputs");
  target.replaceChildren();
  if(!Number.isInteger(n)||n<1||n>data.length){caption.textContent="Select a case from 1 through 648.";return;}
  const [vin,r,l,delay,bank,...results]=data[n-1];
  caption.textContent=[vin+" V input",r+" Ω",l.toFixed(4)+" mH series input",delay+" cycles delay",bank+" V initial bank"].join("  /  ");
  results.forEach((values,index)=>{
    const line=target.insertRow();
    line.insertCell().textContent=["Nominal","Drive absent","Preloaded, drive absent"][index];
    values.forEach((v,k)=>{
      const cell=line.insertCell();cell.textContent=v.toFixed(2);
      if((k<2&&v>300)||(k===2&&v>325)||(k===3&&v<0))cell.className="bad";
    });
  });
}
field.addEventListener("input",show);
document.querySelectorAll("[data-case]").forEach(b=>b.addEventListener("click",()=>{field.value=b.dataset.case;show();}));
show();
</script></body></html>
'''
    (out/'index.html').write_text(markup)


if __name__=='__main__':
    verify(report)
