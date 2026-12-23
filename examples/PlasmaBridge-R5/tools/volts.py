"""Peak voltage between any two nets, from pairwise maxima recorded in the simulator through strike, breakdown, arc and arc loss (sim/run_pairs.py).
sustained: milliseconds or more. surge: microseconds, as the gap breaks down."""
import json,re,copper,functools
o=json.load(open(copper.T+'/../sim/pairs.json'));follow=json.load(open(copper.T+'/../sim/follow.json'));SC={}
for k,d in o.items():
    SC[k]={}
    for q,x in d.items(): a,b=q.split();SC[k][(a,b)]=SC[k][(b,a)]=x
NODES={k:{q for t in d for q in t} for k,d in SC.items()}
def p(d,a,b):
    if a==b: return 0.
    n=NODES[next(k for k in SC if SC[k] is d)];return d.get((a,b),0.) if (a in n or a in('0','sg','om')) and (b in n or b in('0','sg','om')) else None
S=lambda i:'om' if i==0 else 'lo' if i==6 else f'd{i-1}'
Y=lambda i:'x' if i==0 else 'out' if i==8 else f'y{i-1}'
PRI={'+120V':'bus','IN_P':'bus','VFUSE':'bus','PGND':'0','LX1':'l1','LX2':'l2','XF_P1':'p2','+12V_DRV':'0','GL1':'0','GL2':'0','OL1':'0','OL2':'0'}
for a in('GH','OH','BST','BR'):
    for k in '12': PRI[a+k]='l'+k
D1={'RECT_P':'rp','RECT_N':'rn','SEC_A':'a','SEC_B':'b','VCLAMP':'cc','VX':'x','HV_OUT':'out','OUT_RTN':'om','KA':'k','KB':'kb','LI':'l0','KR':'kc','XR0':'cx'}
def rep(n):
    """net -> (A,B,flo,fhi): V = A+(B-A)f"""
    if n in PRI: return (PRI[n],)*2+(0,0)
    if n in D1: return (D1[n],)*2+(0,0)
    if n=='T1P': return('p2','l2',0,1)
    if n=='T1S' or n.startswith('nc:T1.S'): return('a','b',0,1)
    if n.startswith('nc:T1.P'): return('p2','l2',0,1)
    m=re.fullmatch(r'([A-Z]+)(\d+)(?:_(\d))?',n)
    if m:
        a,k,j=m[1],int(m[2]),m[3]
        if a=='S' and k<=6: return (S(k),)*2+(0,0)
        if a=='Y': return (Y(k),)*2+(0,0)
        if a=='RO': return (f'ro{k}',)*2+(0,0)
        if a=='U' and k<6: return (f'u{k}',)*2+(0,0)
        if a=='LA': return(S(k),f'u{k}',.3,.7)
        if a=='LB': return(f'u{k}',S(k+1),.3,.7)
        if a=='M' and k<5: return {1:('a','rp'),2:('b','rp'),3:('a','rn'),4:('b','rn')}[k]+(.35,.65)
        if a=='M' and k==5: return('rp','cc',.35,.65)
        if a=='LP': return('rp','x',k/3,k/3)
        if a=='LN': return('rn','sg',k/3,k/3)
        if a=='VC': return('cc','x',k/5,k/5)
        if a=='VB': return('x','sg',k/5,k/5)
        if a=='XR': return('cx','om',k/3,k/3)
        if a=='B' and j: return(f'b{k}_{j}',)*2+(0,0)
        if a=='HD': return(f'hd{k}',)*2+(0,0)
    if n=='CLM': return('cc','rn',.45,.55)
    if n=='CXM': return('x','om',.45,.55)
    return('sg','sg',0,0)
VPK=max(d.get(('out','sg'),0) for d in SC.values())
def pair(d,a,b):
    A,B=rep(a),rep(b)
    if A[:2]==B[:2] and A[0]!=A[1]: v=p(d,A[0],A[1]);return 0 if v is None else v*max(abs(A[2]-B[3]),abs(A[3]-B[2]))
    v=0
    for fa in A[2:]:
        for fb in B[2:]:
            q=[(1-fa)*(1-fb),(1-fa)*fb,fa*(1-fb),fa*fb];pr=[(A[0],B[0]),(A[0],B[1]),(A[1],B[0]),(A[1],B[1])];z=[p(d,*t) if g>0 else 0 for g,t in zip(q,pr)]
            if None not in z: v=max(v,sum(g*t for g,t in zip(q,z)))
    return v
V0=lambda n:SC['open strike'].get((n,'sg'),0)
def snap(n):   # just after the gap breaks down: HV_OUT and the string at zero, ladder still charged
    m=re.fullmatch(r'([A-Z]+)(\d+)(?:_(\d))?',n)
    if n=='HV_OUT' or (m and m[1] in('Y','B')): return [0]
    if n=='VX': return [0,1370]
    if m and m[1]=='HD':
        k=int(m[2]);return [V0(f'hd{k}')-sum(f*V0('out' if q=='HV_OUT' else Y(int(q[1:]))) for q,f in follow[n].items())] if k<24 else [0]
    if m and m[1]=='RO': return [V0('lo')*(1-int(m[2])/10)]
    if m and m[1]=='S': return [V0(S(int(m[2])))]
    if m and m[1]=='U': return [V0(S(int(m[2]))),V0(S(int(m[2])+1))]
    if m and m[1] in('LA','LB'): return [V0(S(int(m[2]))),V0(S(int(m[2])+1))]
    if rep(n)[0]=='sg' or n in PRI: return [0]
@functools.lru_cache(None)
def dv2(a,b):
    """(sustained V, scenario, microsecond V)"""
    s,w=max((pair(d,a,b),k) for k,d in SC.items() if k[:5]!='spark');t=max(pair(d,a,b) for k,d in SC.items() if k[:5]=='spark') if a[:2]!='HD' and b[:2]!='HD' else 0
    x,y=snap(a),snap(b)
    if x and y: t=max(t,max(abs(i-j) for i in x for j in y))
    return s,w,t
def dv(a,b): s,w,t=dv2(a,b);return max(s,t),w
