#!/usr/bin/env python3
"""T1 insulation, turn by turn: puts a voltage on every point of every winding track and compares neighbours on the same layer,
on the next layer, at the vias and at the core. Peak voltages come from sim/ (unloaded strike, 125 V in)."""
import json,math,os
from collections import defaultdict
H=os.path.dirname(os.path.abspath(__file__));A=json.load(open(H+'/../magnetics/T1-artwork.json'))
VS,VPS,VP=1610.,1490.,146.                       # across the secondary, secondary to primary, across the primary
LAY=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'];DIEL=[.3555,.30,.325,.30,.3555]      # JLC062022-7628
GLASS=['7628+1080+1080','core','1080+7628+1080','core','1080+1080+7628']
tr={}
for w,V in(('P',VP),('S',VS)):
    T=sorted((t for t in A['tracks'] if t['winding']==w),key=lambda t:t['section']);tot=[sum(math.dist(a,b) for a,b in zip(t['pts'],t['pts'][1:])) for t in T];n=len(T)
    for k,t in enumerate(T):         # equal turns per layer, so each layer carries 1/n; voltage follows length inside a layer
        s=0;P=[]
        for i,p in enumerate(t['pts']):
            if i: s+=math.dist(t['pts'][i-1],p)
            P.append((p[0],p[1],V*(k+s/tot[k])/n,s))
        # resample at 0.4 mm
        Q=[]
        for a,b in zip(P,P[1:]):
            m=max(1,int(math.dist(a[:2],b[:2])/.4))
            Q+=[tuple(a[j]+(b[j]-a[j])*q/m for j in range(4)) for q in range(m)]
        tr[t['layer']]=(w,t['width'],Q+[P[-1]])
def grid(Q,c=2.0):
    g=defaultdict(list)
    for p in Q: g[(int(p[0]//c),int(p[1]//c))].append(p)
    return g
def near(g,p,c=2.0):
    i,j=int(p[0]//c),int(p[1]//c)
    return (q for a in(-1,0,1) for b in(-1,0,1) for q in g.get((i+a,j+b),()))
B1=lambda v:.1 if v<=100 else .2 if v<=300 else .25 if v<=500 else .25+.0025*(v-500)
B4=lambda v:.13 if v<=100 else .4 if v<=300 else .8 if v<=500 else .8+.00305*(v-500)
print(f'Peak voltages used: {VS:.0f} V across the secondary, {VPS:.0f} V secondary to primary.')
print('\nTurn to turn, same layer')
for l in LAY:
    w,wd,Q=tr[l];g=grid(Q,wd+2);best=(9,0)
    for p in Q[::2]:
        for q in near(g,p,wd+2):
            if abs(p[3]-q[3])>4*wd+8:
                d=math.dist(p[:2],q[:2])-wd
                if d<best[0]: best=(d,abs(p[2]-q[2]))
    print(f'  {l:7} {best[0]:.2f} mm at {best[1]:3.0f} V, IPC-2221B asks {(B4 if l in("F.Cu","B.Cu") else B1)(best[1]):.2f} mm')
print('\nLayer to layer')
for i in range(5):
    (w1,a,Q1),(w2,b,Q2)=tr[LAY[i]],tr[LAY[i+1]];t=DIEL[i]
    if w1!=w2: v=VPS
    else:
        g=grid(Q2);v=0
        for p in Q1:
            for q in near(g,p):
                if math.dist(p[:2],q[:2])<(a+b)/2: v=max(v,abs(p[2]-q[2]))
    print(f'  {LAY[i]:7}{LAY[i+1]:7} {w1}-{w2}  {v:5.0f} V over {t:.3f} mm of {GLASS[i]:16} {v/1000/t:4.1f} kV/mm')
print('\nSecondary transition vias to the ferrite')
sl=[[(p[0],p[1]) for p in o['pts']] for o in A['outline'][1:]]
for v in A['vias']:
    if not v['net'].endswith('SEC') or abs(v['y'])>25: continue
    d=min(math.dist((v['x'],v['y']),(max(min(x for x,_ in s),min(max(x for x,_ in s),v['x'])),max(min(y for _,y in s),min(max(y for _,y in s),v['y'])))) for s in sl)-v['diameter']/2+.3
    print(f'  {d:.2f} mm at up to 1344 V, coated limit {B4(1344-0):.2f} mm')
