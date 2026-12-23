#!/usr/bin/env python3
"""Hands the low-voltage nets to route.c and stores the result in routes.json."""
import json,math,subprocess,sys,os
sys.argv.append('--bare')
import pcb
from pcb import b,INV,IN,DOM,POUR,NM,H,W
from sx import one
LY=['F.Cu','In2.Cu','In3.Cu','B.Cu'];LM={l:i for i,l in enumerate(LY)}
def dom_of(n):
    pr={'PGND','+12V_DRV','GH1','GH2','GL1','GL2','OH1','OH2','OL1','OL2','BST1','BST2','BR1','BR2','LX1','LX2'}
    iso={'GND_ISO','+5V_ISO','RS_A','RS_B','RS_Y','RS_Z'}
    return 0 if n in pr else 2 if n in iso else 1
PLN=('SGND','PGND','GND_ISO','+3V3#')
SKIP={'+120V','IN_P','VFUSE','XF_P1','OUT_RTN','SH_P','SH_N'}
WID={'+12V':0.6,'+12V_SAFE':0.5,'+12V_DRV':0.5,'+5V':0.5,'+3V3':0.4,'VSYS':0.6,'+5V_ISO':0.4,'FAN_N':0.6,'K_DRV':0.4,'GH1':0.5,'GH2':0.5,'GL1':0.5,'GL2':0.5,'OH1':0.5,'OH2':0.5,'OL1':0.5,'OL2':0.5,'BST1':0.5,'BST2':0.5,'BR1':0.4,'BR2':0.4,'LX1':0.5,'LX2':0.5,'SGND':0.4,'PGND':0.5,'GND_ISO':0.4}
import parts
MCU={n for n,p in parts.NET.items() if any(q.startswith('U6.') for q in p)}-{'SGND'}
for n in MCU: WID[n]=0.2
WID.update({'VBUS':0.4,'UD_P':0.2,'UD_N':0.2,'CC1':0.2,'CC2':0.2,'BOOT':0.2,'XTO':0.2})
from shapely.geometry import Point,Polygon
P=[Polygon(DOM[k]) for k in('PRI','SEC','ISO')]
nets={}
for p in b.pads:
    if p['net'] not in INV: continue
    n=INV[p['net']]
    if n in SKIP: continue
    d=dom_of(n)
    if not P[d].buffer(0.3).contains(Point(p['x'],p['y'])): continue
    thru=p['kind']=='thru_hole'
    if n in PLN and thru: continue
    if (p['ref'],p['num']) in(('U6','57'),('U6','19')) or p['ref']=='J8' and n=='SGND': continue
    if n in('LX1','LX2') and p['ref'] in('T1','T2'): continue
    if n in('LX1','LX2') and p['ref'].startswith('Q') and p['num']!='5': continue
    if n in('LX1','LX2') and p['ref'] in('Q1','Q3'): continue
    if p['ref'].startswith('Q') and n=='PGND' : continue
    if n in('LX1','LX2') and p['ref'] in('Q2','Q4') and any(t[3]==p['ref'] for t in nets.get(n,[])): continue
    if n=='+3V3' and pcb.FX0<p['x']<pcb.FX1 and pcb.FY0<p['y']<134: n='+3V3#'      # drops straight to the 3.3 V plane
    nets.setdefault(n,[]).append((-1 if thru else 0,p['x'],p['y'],p['ref'],p['num']))
for net,l,x,y in pcb.EXTRA: nets[INV.get(net,net)].append((-1 if l is None else LM[l],x,y,'x',''))
order=sorted([n for n in nets if len(nets[n])>1 or n in PLN],key=lambda n:(n in PLN,-WID.get(n,0.25),len(nets[n])))
idx={n:i for i,n in enumerate(order)}
nid=lambda net: idx.get(INV.get(net),-1) if net else -1
out=[f'{W} {H} 3']
for k in('PRI','SEC','ISO'): out.append(f'{len(DOM[k])} '+' '.join(f'{x} {y}' for x,y in DOM[k]))
out.append(str(len(order)))
for i,n in enumerate(order):
    pl=n in PLN;ts=nets[n]
    if len(ts)>60: # C side holds 64 terminals: split planes into chunks
        pass
    out.append((n[:15],))
N2=[];chunks=[]
for n in order:
    ts=nets[n];pl=int(n in PLN)
    for k in range(0,len(ts),1 if pl else 1000):
        t=ts[k:k+1] if pl else ts
        chunks.append((n,pl,t))
cid={}
for i,(n,_,_) in enumerate(chunks): cid.setdefault(n.rstrip('#'),i)
out=out[:4]+[str(len(chunks))]
for n,pl,t in chunks: out.append(f"{n[:15]} {(0.2 if n=='+3V3#' else WID.get(n,0.25))} {0.35 if dom_of(n)==0 else 0.199} {dom_of(n)} {pl} {len(t)} "+' '.join(f'{l} {x:.4f} {y:.4f}' for l,x,y,*_ in t))
obs=[]
G={}
def O(net,mask,kind,*v):
    n=INV.get(net) if net else None
    if n in cid:
        for i,(m,_,_) in enumerate(chunks):
            if m.rstrip('#')==n: G.setdefault(n,[]).append(i)
        G[n]=sorted(set(G[n]))
    obs.append((n,mask,kind,v))
for p in b.pads:
    th=p['kind'] in('thru_hole','np_thru_hole');m=15 if th else 1
    if not th and not any(l in('F.Cu','*.Cu') for l in p['layers']): continue
    if p['shape']=='custom': p['sx'],p['sy']=3.2,1.6
    if p['ref']=='U6': p['sx']-=.008;p['sy']-=.008      # lets a 0.2 mm track leave between 0.4 mm pitch pads
    if p['kind']=='np_thru_hole': p['sx']+=.12;p['sy']+=.12
    if p['shape']=='circle': O(p['net'],m,1,p['x'],p['y'],p['sx']/2,0,0)
    else: O(p['net'],m,0,p['x'],p['y'],p['sx']/2,p['sy']/2,math.radians(p['a']))
    if not th and p['net']: O(p['net'],0,4,p['x'],p['y'],p['sx']/2,p['sy']/2,math.radians(p['a']))
for it in b.items:
    if it[0]=='segment':
        l=str(one(it,'layer')[1])
        if l in LM: s,e=one(it,'start'),one(it,'end');O(str(one(it,'net')[1]),1<<LM[l],2,s[1],s[2],e[1],e[2],one(it,'width')[1]/2)
    if it[0]=='via': a=one(it,'at');O(str(one(it,'net')[1]),15,1,a[1],a[2],one(it,'size')[1]/2+.004,0,0)
for net,l,pts in POUR:
    if l in LM: O(IN.get(net,net),1<<LM[l],5 if l=='F.Cu' and net in('LX1','LX2','+120V') else 3,*pts)
O(IN['+120V'],2,6,*pcb.P120)
for x0,y0,x1,y1 in((66,14,138,63),): O(None,15,3,(x0,y0),(x1,y0),(x1,y1),(x0,y1))
lines=[]
for n,m,k,v in obs:
    ids=[-1]
    if n in cid: ids=[i for i,(q,_,_) in enumerate(chunks) if q.rstrip('#')==n]
    # same-net chunks must not block each other: give the obstacle the net's first id and compare through alias
    body=(f'{len(v)} '+' '.join(f'{x:.4f} {y:.4f}' for x,y in v)) if k in(3,5,6) else ' '.join(f'{x:.5f}' for x in v)
    lines.append((ids,m,k,body))
flat=[]
al={}
for i,(q,_,_) in enumerate(chunks): al[i]=cid[q.rstrip('#')]
for ids,m,k,body in lines: flat.append(f'{al.get(ids[0],-1) if ids[0]>=0 else -1} {m} {k} {body}')
out.append(str(len(flat)));out+=flat;out.append(' '.join(str(al[i]) for i in range(len(chunks))))
open('/tmp/r5_route.in','w').write('\n'.join(out)+'\n')
subprocess.run(['gcc','-O3','-march=native','-ffast-math','-w','-o','/tmp/r5_route',pcb.HERE+'/route.c','-lm'],check=True)
r=subprocess.run(['timeout','400','/tmp/r5_route',os.environ.get('IT','1500'),os.environ.get('BAN','1')],stdin=open('/tmp/r5_route.in'),capture_output=True,text=True)
print(r.stderr[-3000:])
S={};V=[]
for ln in r.stdout.splitlines():
    f=ln.split()
    if f[0]=='V': V.append([IN[chunks[int(f[1])][0].rstrip('#')],float(f[2]),float(f[3]),0.6,0.3])
    else: S.setdefault((IN[chunks[int(f[1])][0].rstrip('#')],LY[int(f[2])],float(f[3])),[]).append(tuple(map(float,f[4:])))
seg=[]
for (net,l,w),L in S.items():
    # merge collinear unit steps
    L=[x for x in L if math.hypot(x[2]-x[0],x[3]-x[1])>1e-4];ends={}
    for i,s in enumerate(L):
        for p in((s[0],s[1]),(s[2],s[3])): ends.setdefault((round(p[0],3),round(p[1],3)),[]).append(i)
    used=[False]*len(L)
    d=lambda s:(round((s[2]-s[0])/math.hypot(s[2]-s[0],s[3]-s[1]),3),round((s[3]-s[1])/math.hypot(s[2]-s[0],s[3]-s[1]),3))
    for i in range(len(L)):
        if used[i]: continue
        used[i]=True;a=(L[i][0],L[i][1]);z=(L[i][2],L[i][3]);dr=d(L[i])
        for end in(0,1):
            while True:
                q=z if end else a;c=ends[(round(q[0],3),round(q[1],3))]
                c=[k for k in c if not used[k] and (d(L[k])==dr or d(L[k])==(-dr[0],-dr[1]) or d(L[k])==(-dr[0]+0.0,-dr[1]+0.0))]
                if not c: break
                k=c[0];used[k]=True;s=L[k];o=(s[2],s[3]) if math.dist((s[0],s[1]),q)<1e-3 else (s[0],s[1])
                if end: z=o
                else: a=o
        seg.append([net,l,w,list(a),list(z)])
json.dump(dict(seg=seg,via=V),open(pcb.HERE+'/routes.json','w'))
print(len(seg),'segments',len(V),'vias')
