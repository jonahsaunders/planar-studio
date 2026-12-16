"""Explore alternate capacitance and secondary ratio without changing the board record."""
from sweep import *
e=Engine()
rows=[]
for n,cap in itertools.product([40,44,48,48.5,49,49.25,49.5,50,52,56],[1,1.5,2.2,3.3]):
    tests=[]
    for v,lp,k,c,pct in itertools.product((115,125),(2.56,3.84),(.86,.98),(30,300),(.95,1.05)):
        r,_=run(e,v=v,lp=lp,k=k,c=c,cap=cap*pct,n=n,step=4)
        tests.append(r)
    lo=min(r['peak_V'] for r in tests)
    hi=max(r['peak_V'] for r in tests)
    rows.append(dict(turn_ratio=n,C_uF=cap,corners=len(tests),min_V=round(lo,1),max_V=round(hi,1),worst_A=round(max(r['switch_A'] for r in tests),2),min_V_margin=round(min(lo-6000,10000-hi),1)))
save('options.csv',rows)
print(sorted(rows,key=lambda r:-r['min_V_margin'])[:4])
