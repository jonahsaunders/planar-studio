"""Compare placement of R206 with one long lossless line and the measured short stub capacitance.
Use after tools/routing_audit.py. Screening assumptions, no EM extraction or IBIS fit."""
from sweep import OUT, Engine, save, itertools, csv, json, np
with (OUT.parent/'review'/'route-nets.csv').open(newline='') as inp:
    lengths={row['Nets']:row for row in csv.DictReader(inp)}
def run(e,rev,rail,series,z,delay,rise,dt=.15):
    a,b=[float(lengths[net][rev+' mm']) for net in ['P_REQ','P_DIFF']]
    # Match each revision's actual series resistor position.
    td=max(a,b)*delay
    c=min(a,b)*delay/z
    if a>b:
        sections=f"T1 src 0 tap 0 Z0={z} TD={td}p\nR206 tap endp 1k\nCstub endp 0 {c}p"
    else:
        sections=f"Cstub src 0 {c}p\nR206 src tap 1k\nT1 tap 0 endp 0 Z0={z} TD={td}p"
    nt=f"""Request input step only
Vedge raw 0 PULSE(0 {rail} 10n {rise}n {rise}n 2u 10u)
Rsource raw src {series}
{sections}
C204 endp inp 1n
Cload inp 0 5p
R207 inp 0 10k
D203 0 inp reset
.model reset D(Is=100n N=1.15 Rs=3 Cjo=10p)
.tran {dt}n 800n 0 {dt}n
.end"""
    t,x,y=e.run(nt,'time v(inp) v(src)')
    if t[-1]<799e-9:raise ValueError('short transient')
    valid=x>=3.1
    cross=np.flatnonzero(valid)
    first=None
    if len(cross):
        j=cross[0]
        first=round(float((t[j-1]+(3.1-x[j-1])*(t[j]-t[j-1])/(x[j]-x[j-1]))*1e9-10),4)
    def t_at(v):
        idx=np.flatnonzero(x>=v)
        if not len(idx):return None
        i=idx[0]
        return float(t[i-1]+(v-x[i-1])*(t[i]-t[i-1])/(x[i]-x[i-1]))
    lo=t_at(.1*rail);hi=t_at(.9*rail)
    t20=t_at(.2*rail);t80=t_at(.8*rail)
    return dict(rev=rev,rail_V=rail,source_ohm=series,Z_ohm=z,delay_ps_mm=delay,rise_ns=rise,
        ns_to_3V1=first,slew_20_80_ns=round((t80-t20)*1e9,3) if t20 and t80 else '',slew_10_90_ns=round((hi-lo)*1e9,3) if lo and hi else '',peak_margin_to_3V1=round(float(x.max()-3.1),5),input_peak_V=round(float(x.max()),5),source_peak_V=round(float(y.max()),5),
        upcrossings=int(np.sum(valid[1:]&~valid[:-1])))
def main():
    e=Engine()
    rows=[run(e,*p) for p in itertools.product(('S4','S5'),(4.85,5.35),(15,45),(40,60,90),(5.5,7.0),(2,8))]
    save('request.csv',rows)
    report={}
    for rev in ('S4','S5'):
        samples=[r for r in rows if r['rev']==rev]
        good=[q['ns_to_3V1'] for q in samples if q['ns_to_3V1'] is not None]
        slow=max(samples,key=lambda r:r['ns_to_3V1'] or -1)
        alternate=run(e,*(list(slow.values())[:6]),dt=.05)
        report[rev]=dict(cases=len(samples),misses=len(samples)-len(good),recrosses=sum(q['upcrossings']>1 for q in samples),
                min_ns=min(good),max_ns=max(good),slow_case_fine_ns=alternate['ns_to_3V1'],
                peak_input_V=max(q['input_peak_V'] for q in samples),peak_unclamped_source_V=max(q['source_peak_V'] for q in samples))
    print(report)
    (OUT/'request.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
