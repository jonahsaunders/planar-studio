"""Build an offline, self-contained review, with no scripts or external assets."""
from html import escape
from base64 import b64encode
import json
from parts import rows,require
from protect_board import OUT
from damped_study import verify


def trial(out,work):
    def read(file):
        return rows(OUT/(file+'.csv'))
    def data(file):
        return json.loads((OUT/(file+'.json')).read_text())
    def table(head,body):
        line=lambda row,tag:'<tr>'+''.join('<'+tag+'>'+str(value)+'</'+tag+'>' for value in row)+'</tr>'
        return '<div class="scroll"><table><thead>'+line(head,'th')+'</thead><tbody>'+''.join(line(row,'td') for row in body)+'</tbody></table></div>'
    def link(url,label):
        return '<a href="'+escape(url,quote=True)+'">'+escape(label)+'</a>'
    summary=data('summary')
    host=data('host')
    timing=data('sense-delay')
    rows108=read('shutdown')[15:18]
    require([r['scenario'] for r in rows108]==['R4D','break only','three actions'],'Dashboard scenarios')
    compare=table(['Preloaded · 108 cases','Peak cycle','Over 300 W','Bus peak','Below 0 V'],
        [[label,round(float(r['peak_W']),2),r['over_300'],round(float(r['bus_max_V']),2),r['negative']]
         for label,r in zip(['R4D · source off','Open load at 4 µs','Open load + absorb at 4 µs'],rows108)])
    deadlines=read('redundancy')[1::2]
    choices=[]
    panels=[]
    for j,r in enumerate(deadlines):
        t=r['break_us']
        choices.append(f'<input type="radio" name="delay" id="d{j}"'+(' checked' if not j else '')+f'><label for="d{j}">{t} µs</label>')
        panels.append(f'''<article class="d{j}"><div><b>{float(r["rolling_W"]):.1f} W</b>moving cycle peak</div>
        <div><b>{float(r["bus_max_V"]):.1f} V</b>bus peak</div>
        <div><b>{r["above_4A"]} / 648</b>L1 above 4 A</div>
        <div><b>{r["rolling_over_300"]} / 648</b>above 300 W</div></article>''')
    rails=table(['Revision','Rail','Minimum','Maximum','Outside ±5%'],
          [[r['revision'],r['ref'],f"{float(r['low_V']):.3f} V",f"{float(r['high_V']):.3f} V",r['outside_target_5pct']+' / 256'] for r in read('rails')])
    links=table(['Ordering code','Need','Archive','Gap','Additional source'],
          [[link(r['confirm'],r['ordering_code']),r['need'],r['archive'],r['short'],
          link(r['additional_source'],'DigiKey Marketplace' if r['part']=='ES1J' else 'Mouser')] for r in read('shortages')])
    issues=['Stored energy','Reactor and equipment','Protection and sensing','Magnetics and rails','Controller','Manufacturing','Physical evidence']
    evidence=read('evidence')
    items=''
    for i,label in enumerate(issues,39):
        subset=[r for r in evidence if r['ID'].startswith(str(i)+'-')]
        items+=f'<details><summary>#{i} &nbsp; {label}<small>{len(subset)} open</small></summary>'
        items+=''.join('<p><b>'+escape(r['owner'])+' · '+escape(r['subject'])+'</b><br>'+escape(r['required'])+'</p>' for r in subset)
        items+=link('https://github.com/jonahsaunders/planar-studio/issues/'+str(i),'Issue '+str(i))+'</details>'
    photo=b64encode((OUT/'port.png').read_bytes()).decode()
    text=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PlasmaBridge R4P · Engineering hold</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f4ef;color:#18302f;font:16px/1.52 system-ui,sans-serif}}
main,header{{max-width:1120px;margin:auto;padding:24px}}header,nav,section,.hero,article{{display:flex;gap:18px;align-items:center;justify-content:space-between}}
nav{{justify-content:flex-start;flex-wrap:wrap;font-size:14px}}a{{color:#07645d;text-underline-offset:3px}}
header b,h4,small{{letter-spacing:.09em;font-size:12px;text-transform:uppercase}}header span{{color:#922c0a;background:#ffdfc5;border-radius:4px;padding:7px 11px;font-weight:700}}
.hero{{background:#112f28;color:#f6faf6;overflow:hidden;border-radius:16px;gap:0;margin:24px 0}}
.hero>div{{padding:32px;width:52%}}img{{width:48%;display:block}}h1{{font-size:clamp(30px,4vw,52px);letter-spacing:-.045em;line-height:1.05;margin:.3em 0}}
h2{{font-size:26px;letter-spacing:-.035em;line-height:1.15;margin:10px 0 20px}}h4{{color:#11726a;margin:0 0 10px}}
.hero h4{{color:#9de3c2}}.hero strong{{color:#ffd2a3}}section{{align-items:stretch;margin-bottom:18px;flex-wrap:wrap}}
section>div{{flex:1 1 340px;min-width:0;border-radius:14px;background:white;border:1px solid #dde5df;padding:24px}}
.scroll{{overflow-x:auto}}table{{font-size:14px;font-variant-numeric:tabular-nums;border-collapse:collapse;width:100%}}th,td{{text-align:right;padding:10px;border-bottom:1px solid #dfe4de;white-space:nowrap}}
th{{color:#536961;background:#f4f8f4}}th:first-child,td:first-child{{text-align:left}}p{{max-width:78ch}}p:last-child{{margin-bottom:0}}
input{{position:absolute;opacity:0;width:1px}}label{{display:inline-block;background:#e7efeb;color:#245951;border-radius:5px;padding:9px 16px;margin:3px 5px 4px 0;font-weight:bold;cursor:pointer}}
input:checked+label{{color:white;background:#116c5f}}input:focus-visible+label{{outline:3px solid #bf7b00}}
article{{display:none;padding:20px 0;flex-wrap:wrap;font-size:14px;color:#4c5e5a}}article b{{display:block;font-size:26px;color:#193f36}}
#d0:checked~.d0,#d1:checked~.d1,#d2:checked~.d2,#d3:checked~.d3{{display:flex}}.d2 div:nth-child(3) b,.d3 div:nth-child(n+3) b{{color:#992d1e}}
aside{{background:#fff0de;color:#72340c;padding:16px;border-left:4px solid #de8e4b;margin:16px 0}}
details{{padding:14px 0;border-top:1px solid #dae4dd}}summary{{font-weight:bold;cursor:pointer}}small{{float:right;color:#8e3a14}}
footer{{font-size:13px;color:#56665e;padding:10px}}@media(max-width:740px){{main,header{{padding:12px}}.hero{{flex-direction:column}}.hero>div,img{{width:100%}}section>div,.hero>div{{padding:17px}}header span{{font-size:12px}}small{{display:none}}}}
</style>
<header><b>PlasmaBridge &nbsp; / &nbsp; R4P &nbsp; · &nbsp; 17 Dec 2026</b><span>Engineering hold</span></header>
<main><nav><a href="#energy">Shutdown</a><a href="#electronics">Sense and power</a><a href="#build">Build review</a><a href="#review">Open evidence</a></nav>
<div class="hero"><div><h4>01 &nbsp; / &nbsp; Output boundary</h4><h1>The load path is open.</h1>
<p>J123 remains on the bank. J124 and J5 share a separate positive net. D207 and D208 provide a modeled return path for positive load current. The return is shared.</p>
<p><strong>No approved interrupter or reactor. Keep all seven inhibits empty. No order, build, programming or power.</strong></p></div>
<img src="data:image/png;base64,{photo}" alt="KiCad view of the two return diodes, J124 and J5 above L1, with J123 to its right"></div>
<section id="energy"><div><h4>02 &nbsp; / &nbsp; Stored energy</h4><h2>What happens after the source stops</h2>
<p>These comparisons start with 3 A in L1 and 230 W of load history. The final two rows assume external interruption. The third also assumes an external energy sink.</p>
{compare}<p>Watts are the highest aligned cycle average. Opening alone can leave the bank charged. Peak and minimum values can occur in different cases.</p></div></section>
<section><div><h4>Persistent command &nbsp; / &nbsp; choose a modeled delay</h4>
<h2>How quickly must the external system respond?</h2>
<p>Each selection changes the assumed time from fault to all three actions. One complete external channel is unavailable. The remaining channel is idealized.</p>
{''.join(choices)}{''.join(panels)}
<aside>Upstream sensing alone takes up to {timing['slow_us']:.2f} µs in a separate voltage-step model. No measured delay, independent trip circuit or interruption rating is available.</aside>
<p>Six microseconds left the modeled counts at zero. At eight, 18 rows crossed 4 A. At twelve, 12 rows exceeded 300 W. These are sensitivity results. A real response time is unproven.</p></div></section>
<section id="electronics"><div><h4>03 &nbsp; / &nbsp; Signal integrity</h4><h2>Fewer rail excursions, slower response</h2>
<p>C211 and C212 changed from 1 to 1.5 nF. At 0.2 pF direct coupling, rail excursions fell from 2 to 0 in 18 challenges. Eleven crossings still occurred with the bank below 310 V. At 0.30 pF two rail excursions returned.</p>
<p>The upper delay estimate increased from 3.21 to 4.80 µs. Both channels still observe the same upstream node.</p></div>
<div><h4>04 &nbsp; / &nbsp; Rail estimates</h4><h2>R366 now uses a 0.1% part</h2>{rails}
<p>The ±5% column is a comparison against nominal targets. T321 stays within the inherited 4.71–5.5 V screen. All three rails need measured dynamic evidence.</p></div></section>
<section id="build"><div><h4>05 &nbsp; / &nbsp; CAD and controller</h4><h2>Checks completed offline</h2>
<p>KiCad checked {summary['layout']['footprints']} footprints and {summary['population']['nodes']:,} pins. ERC, DRC, zone refill and parity reported zero violations. IPC comparison matched {summary['ipc']['matched_records']:,} records.</p>
<p>The controller replay covers {host['S6']['fault_cases']} earlier cases and {host['R4P_faults']} new cases. The observer has no hardware outputs.</p>
<aside>Reject the full 913-opening paste pattern for FIT-HOLD. The separate unpowered fit study selects 126 openings.</aside></div>
<div><h4>06 &nbsp; / &nbsp; Sourcing</h4><h2>Three shortages in the archive</h2>{links}<p>Five boards would require 1,715 pieces. Indexed listings are unconfirmed. There are 16 additional groups with unknown archive coverage and no accepted quotes.</p></div></section>
<section id="review"><div><h4>07 &nbsp; / &nbsp; Independent decisions</h4><h2>{len(evidence)} open records across seven issues</h2>{items}</div></section>
<footer>R4P · Numerical models and an unbuilt CAD design only. Supply, safe operation and sustained plasma remain unverified.</footer></main></html>"""
    (out/'index.html').write_text(text+'\n')


if __name__=='__main__':
    verify(trial,OUT)
