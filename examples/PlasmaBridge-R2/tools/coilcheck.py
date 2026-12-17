"""Read winding topology from the actual board. Plate every transition and project
plated copper onto every layer. Board coordinates in mm from the upper left.
Screens are geometric only and do not constitute insulation or thermal approval.
"""
from planecheck import *
from itertools import combinations
b=k.LoadBoard(str(ROOT/'PlasmaBridge_R2.kicad_pcb'))
zs=list(zones(b))
data={};errors=[];ledger=[]
def need(ok,msg):
    if not ok:errors.append(msg)
def winding(r,targets):
    f=b.FindFootprintByReference(r);origin=xy(f.GetPosition())
    pads={int(p.GetNumber()):p for p in f.Pads()}
    graph=collections.defaultdict(list);strokes=[]
    twin=(r=='T321')
    if twin:
        def branch(layer):
            return sorted(seg(q) for q in f.GraphicalItems() if q.GetLayer()==layer)
        # Identical segment directions, widths and XY endpoints on both layers
        # prove polarity and path equality before reducing them in parallel.
        assert branch(k.In2_Cu)==branch(k.B_Cu) and branch(k.B_Cu)
        assert all(pads[i].IsOnLayer(l) for l in (k.B_Cu,k.In2_Cu) for i in (5,6))
    for g in f.GraphicalItems():
        if g.GetLayer() not in layers:continue
        a,c,w=seg(g);l=g.GetLayer()
        if twin and l==k.In2_Cu:continue
        for x,y in [(a,c),(c,a)]:graph[(x,l)].append((y,l,w))
        strokes.append(g)
    holes={xy(p.GetPosition()):n for n,p in pads.items()}
    for a,n in holes.items():
        ls=[l for l in layers if (a,l) in graph]
        assert len(ls)==1+(n>=7),(r,n,ls)
        if len(ls)==2:
            for i,j in [ls,ls[::-1]]:graph[(a,i)].append((a,j,0))
    metal=[];seen=0;result={}
    for role,i,j,N in [('P',1,2,targets[0]),('A',3,4,4),('S',5,6,targets[1])]:
        a=xy(pads[i].GetPosition());target=xy(pads[j].GetPosition())
        cur=next(k for k in graph if k[0]==a)
        prev=None;path=[a];length=R=0;slot=[];phase=0
        while cur[0]!=target:
            (c,l)=cur
            candidates=[t for t in graph[cur] if t[:2]!=prev]
            assert len(candidates)==1,(r,role,cur,candidates)
            d,ll,w=candidates[0];prev=cur;cur=d,ll
            if ll!=l:
                slot.append(holes[c]);continue
            s=c,d,w
            seglen=math.dist(c,d);length+=seglen;R+=.01724*seglen/1000/(.07*2*w)
            metal.append((role,l,s));path.append(d);seen+=1
            ledger.append((r,role,b.GetLayerName(l),*c,*d,2*w))
            assert seen<=len(strokes)
        assert len(graph[cur])==1
        for x,y in zip(path,path[1:]+path[:1]):
            u,v=sub(x,origin),sub(y,origin)
            phase+=math.atan2(cross(u,v),sum(a*b for a,b in zip(u,v)))
        turns=phase/math.tau
        need(abs(turns+N)<1.e-5,(r,role,'polarity/turns',turns))
        assert slot==({'P':[7],'A':[8],'S':[9] if N==3 else []}[role])
        parallel=2 if twin and role=='S' else 1
        result[role]=dict(parallel_paths=parallel,signed_turns=round(turns,4),transition=slot,mm=round(length,2),copper_20C_ohm=round(R/parallel,5))
    assert seen==len(strokes)
    if twin:
        for a,l,s in metal[:]:
            if a!='S':continue
            assert l==k.B_Cu
            metal.append(('S',k.In2_Cu,s))
            u,v,w=s
            ledger.append((r,'S','In2.Cu',*u,*v,2*w))
        seen=len(metal)
    # Only permit the intentional connection at each winding terminal. This
    # also catches same-net copper reaching across several turns on its way out.
    for t in b.GetTracks():
        if isinstance(t,k.PCB_VIA):continue
        s=seg(t);sb=box(s)
        if not near(sb,(origin[0]-45,origin[1]-17,origin[0]+45,origin[1]+17)):continue
        for role,ll,v in metal:
            if ll!=t.GetLayer() or not near(sb,box(v),.24):continue
            if any(p in holes and pads[holes[p]].GetNetname()==t.GetNetname() for p in set(v[:2])&set(s[:2])):continue
            need(delta(s,v)>=.24-1e-6,(r,'lead touching turn',t.GetNetname(),s,v))
    for n,p in pads.items():
        a=xy(p.GetPosition())
        for l in layers:metal.append(({1:'P',2:'P',3:'A',4:'A',5:'S',6:'S',7:'P',8:'A',9:'S'}[n],l,(a,a,mm(p.GetSize().x)/2)))
    minima={};pairs={}
    def check(name,s,t):
        d=delta(s,t)
        if d<minima.get(name,100):
            minima[name]=round(d,5);pairs[name]=s,t
    for (ii,(a,l,s)),(jj,(w,ll,t)) in combinations(enumerate(metal),2):
        if l!=ll:continue
        if a==w and set(s[:2])&set(t[:2]):continue
        # A single bevel shorter than the stroke width joins two orthogonal
        # legs. Their endcaps overlap within the bend by construction.
        if a==w and jj==ii+2 and jj<seen and s[1]==metal[ii+1][2][0] and t[0]==metal[ii+1][2][1]:
            u,v=sub(s[1],s[0]),sub(t[1],t[0])
            if abs(u[0]*v[0]+u[1]*v[1])<1.e-7:continue
        role='same_winding' if a==w else 'barrier' if 'S' in (a,w) else 'primary_to_bias'
        check(role,s,t)
    # Through-holes, tracks and pours in the other electrical domain.
    outside=[]
    def domain(n):
        if n.startswith(('/AUX','/FX')):return 'P'
        if n.startswith(('/ISO','/PRI_GND','/P_12V','/BIAS','/VHOT','/CASE','/SHOT_BUS','/KICK','/P_CAP')):return 'S'
    for t in b.GetTracks():
        dom=domain(t.GetNetname())
        if not dom:continue
        if isinstance(t,k.PCB_VIA):
            x=xy(t.GetPosition());outside.append((dom,None,(x,x,mm(t.GetWidth(k.F_Cu))/2)))
        else:outside.append((dom,t.GetLayer(),seg(t)))
    for ff in b.GetFootprints():
        if ff.GetReference()==r:continue
        for pad in ff.Pads():
            dom=domain(pad.GetNetname())
            if not dom:continue
            x=xy(pad.GetPosition());radius=math.hypot(*xy(pad.GetSize()))/2
            for l in layers:
                if pad.IsOnLayer(l):outside.append((dom,l,(x,x,radius)))
    bounds=(origin[0]-45,origin[1]-17,origin[0]+45,origin[1]+17)
    outside=[(d,l,s) for d,l,s in outside if near(bounds,box(s),12)]
    for role,l,s in metal:
        for d,ll,t in outside:
            if (role=='S')==(d=='S') or ll not in (None,l):continue
            if near(box(s),box(t),12):check('other_copper',s,t)
        for z,zb,e in zs:
            dom=domain(z.GetNetname())
            if not dom or not z.IsOnLayer(l) or (dom=='S')==(role=='S') or not near(zb,box(s),14):continue
            v=dist(s,z,e)
            if v<minima.get('other_pours',100):minima['other_pours']=round(v,5);pairs['other_pours']=s,z.GetNetname()
    for test,limit in [('same_winding',.24),('primary_to_bias',2),('barrier',8),('other_copper',8),('other_pours',8)]:
        if minima.get(test,100)<limit:errors.append((r,test,minima[test],pairs[test]))
    result['nominal_clearance_mm']=minima
    result['effective_AL_nH_per_turn2']=round(300000/targets[0]**2,2)
    data[r]=result
for ref,targets in [('T321',(16,1)),('T341',(16,3)),('T361',(18,3))]:winding(ref,targets)
print({k:[*[v[a]['signed_turns'] for a in 'PAS'],v['nominal_clearance_mm']] for k,v in data.items()})
for m in errors:print(m)
assert not errors
out=ROOT/'magnetics'
(out/'planars.json').write_text(json.dumps(data,indent=2)+'\n')
with (out/'planars.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow('Ref Winding Layer X1 Y1 X2 Y2 Width'.split());w.writerows(ledger)
