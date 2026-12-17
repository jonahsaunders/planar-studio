"""Check saved filled copper and centerlines. No hardware I/O. Coordinates are from the upper left."""
import csv,json,math,hashlib
from collections import defaultdict,Counter
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parents[1]
out=root/'review'
F,B,I,J=k.F_Cu,k.B_Cu,k.In1_Cu,k.In2_Cu
def write(name,header,rows):
    with (out/name).open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split('|'));w.writerows(rows)
def xy(v):return tuple(round(x,6) for x in k.ToMM(v))
def rnd(x):return round(x,4)
def distance(a,b):return math.dist(a,b)
groups={
    'PRI_GND':'P_REQ P_DIFF EXT_EN SOURCE_OK PERMIT FIRE_LINE FIRE_CMD EDGE_OK EDGE_IN HW_OK GL_A GL_B LO_A LO_B Q_GATE DRV_OUT STOP_OK EXT_OK MON_OK ARM_IN I_OK COOL_OK SENSE_OK HI_A HI_B LI_A LI_B',
    'DGND':'SHOT_REQ USB_DM USB_DP DM DP XIN XOUT XTAL2 QSPI_SCLK SWCLK ADC_I ADC_V FB_I FB_V',
    'SEC_GND':'SENSE_A SENSE_B REF_A REF_B UNDER_A UNDER_B LOOP_OK S_GOOD PILOT_IN',
    'H_RET':'H_TEMP H_FLOW H_SENSE H_SEND H_BELOW H_ABOVE H_HIGH H_LOW',
    'AUX_RET':' '.join('FX%d_%s'%(i,q) for i in (1,2,3) for q in ('CS','VS','DRV','GATE','SH','REF'))}
ref={n:r for r,nets in groups.items() for n in nets.split()}
watch=['SOURCE_OK','EXT_EN','PERMIT']
proxy=Counter();areas=[];totals={};drills={};gaps=[];signals=[];transitions=[];rows=[];screens={};detailed=[]
def merged(pieces):
    # Longest joined length for a continuous run. At a branch the sum of that connected
    # cluster conservatively bounds any simple path. Deliberately stop at layer changes.
    lengths=[]
    pending=list(pieces)
    while pending:
        l,a,b,d=pending.pop();pts={a,b}
        again=True
        while again:
            again=False
            for j in range(len(pending)-1,-1,-1):
                ll,x,y,z=pending[j]
                if ll==l and (x in pts or y in pts):
                    d+=z;pts.update((x,y));pending.pop(j);again=True
        lengths.append(d)
    return max(lengths,default=0)
for revision,folder in [('R2',root)]:
    file=folder/('PlasmaBridge_'+revision+'.kicad_pcb')
    b=k.LoadBoard(str(file))
    assert all(z.IsFilled() for z in b.Zones())
    zones=defaultdict(list);vias=defaultdict(list);holes=defaultdict(list);lengths=Counter()
    for z in b.Zones():
        l=z.GetLayer()
        if l in (I,J):zones[l,z.GetNetname().lstrip('/')].append(z.GetFilledPolysList(l))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetDrillSize().x:
                holes[p.GetNetname().lstrip('/')].append((xy(p.GetPosition()),f.GetReference()+'.'+p.GetNumber(),max(xy(p.GetSize()))/2))
    for t in b.GetTracks():
        if isinstance(t,k.PCB_VIA):
            n=t.GetNetname().lstrip('/')
            vias[n].append(xy(t.GetStart()));holes[n].append((xy(t.GetStart()),'via',k.ToMM(t.GetWidth(F))/2))
    coverage=defaultdict(lambda:[0.,0.,0.]);clusters=defaultdict(list);other=Counter()
    for t in b.GetTracks():
        if isinstance(t,k.PCB_VIA):continue
        n=t.GetNetname().lstrip('/');a,c=xy(t.GetStart()),xy(t.GetEnd());d=distance(a,c)
        lengths[n]+=d
        if n not in ref:continue
        r=ref[n];l=t.GetLayer();near=I if l in (F,J) else J;far=I if near==J else J
        m=max(1,math.ceil(d/.1))
        def at(u):return tuple(round(x+(y-x)*u/m,6) for x,y in zip(a,c))
        codes=[]
        for u in range(m):
            pos=k.VECTOR2I(*[round(v*1e6) for v in at(u+.5)])
            check=lambda layer:any(z.Contains(pos) for z in zones[layer,r])
            code=0 if check(near) else 1 if l in (F,B) and check(far) else 2
            coverage[n][code]+=d/m;codes.append(code)
            if code<2:proxy[revision,n]+=(1.31 if l in (I,J) else (.31 if code==0 else 1.62))*d/m
        start=0
        for end in range(1,m+1):
            if end<m and codes[end]==codes[start]:continue
            code=codes[start];p,q=at(start),at(end);span=d*(end-start)/m
            if n in watch+['P_DIFF','P_REQ','FIRE_LINE','FIRE_CMD']:
                signals.append([revision,n,b.GetLayerName(l),code,*p,*q])
            if code:
                if code==2:clusters[n].append((l,p,q,span))
                # Compare BOTH endpoints to the same aperture, including at most
                # 0.60 mm radial clearance and one half-sample for endpoint quantization.
                matches=[(max(distance(p,z),distance(q,z))-radius,tag,z) for z,tag,radius in holes[n]]
                residual,tag,z=min(matches,default=(1000,'none',(0,0)))
                cause='farther plane only' if code==1 else (f'{tag} at {z}' if residual<=.65 else 'review void')
                if cause=='review void':other[n]+=span
                gaps.append([revision,n,r,b.GetLayerName(l),code,rnd(span),*p,*q,cause])
            start=end
    for n,(a,f,g) in sorted(coverage.items()):
        areas.append([revision,n,ref[n],rnd(proxy[revision,n]),rnd(g)])
        rows.append([revision,n,ref[n],*[rnd(v) for v in (a,f,g,merged(clusters[n]),other[n])]])
        for p in vias[n]:
            d,z=min(((distance(z,p),z) for z in vias[ref[n]]),default=(None,None))
            transitions.append([revision,n,*p,ref[n],rnd(d) if z else '',*(z or ('',''))])
    drills[revision]=vias;totals[revision]=lengths
    screens[revision]=dict(pcb_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),neither_mm=rnd(sum(coverage[n][2] for n in watch)),unclassified_mm=rnd(sum(other[n] for n in watch)),via_count=sum(map(len,vias.values())))
    if revision=='R2':
        assert all(len(vias[n])==0 for n in ['P_REQ','P_DIFF','FIRE_CMD','FIRE_LINE'])
        assert all(coverage[n][2]==0 for n in ['P_REQ','P_DIFF','FIRE_CMD','FIRE_LINE'])
        assert len(b.GetFootprints())==381
        for item in csv.DictReader((root/'fences.csv').open()):
            assert (round(float(item['X mm']),6),round(370-float(item['Y mm']),6)) in vias[item['Net']],item
        for n in ['HO_A','GH_A','HO_B','GH_B']:
            driver='U1' if n[-1]=='A' else 'U2'
            fet='Q1' if n[-1]=='A' else 'Q3'
            for rr,pin in [(driver,'11'),(fet,'3')]:
                pad=b.FindFootprintByReference(rr).FindPadByNumber(pin)
                assert pad.GetNetname()=='/SW_'+n[-1]
                detailed.append([n,rnd(lengths[n]),len(vias[n]),rr+'.'+pin,pad.GetNetname(),*xy(pad.GetPosition())])
prior=list(csv.reader((root/'baseline'/'R1-coverage.csv').open()))
rows=[r for r in prior if r[0]=='R1']+rows
expected={r[1]:r for r in rows if r[0]=='R1'}
now={r[1]:r for r in rows if r[0]=='R2'}
assert set(expected)==set(now)
for tag,data in [('R1',expected),('R2',now)]:
    obj=screens.setdefault(tag,{})
    obj.update(nets=len(data),no_reference_mm=rnd(sum(float(r[5]) for r in data.values())),far_only_mm=rnd(sum(float(r[4]) for r in data.values())),priority_mm=rnd(sum(float(data[n][5]) for n in watch)))
assert screens['R2']['no_reference_mm']==screens['R1']['no_reference_mm']
assert screens['R2']['priority_mm']<=screens['R1']['priority_mm']+.001
assert all([float(v) for v in expected[n][3:]]==now[n][3:] for n in now)
write('reference-change.csv','Signal|Original neither mm|Revision neither mm|Original farther mm|Revision farther mm',[[n,expected[n][5],now[n][5],expected[n][4],now[n][4]] for n in sorted(now) if any(abs(float(expected[n][i])-now[n][i])>.0002 for i in (4,5))])
screens['objective_met']=screens['R2']['neither_mm']<10 and screens['R2']['unclassified_mm']==0
print(screens)
(out/'routing.json').write_text(json.dumps(screens,indent=2)+'\n')
write('route-nets.csv','Nets|R2 mm|R2 vias',[[n,*[rnd(totals[s][n]) for s in totals],*[len(drills[s][n]) for s in totals]] for n in sorted(set.union(*[set(t) for t in totals.values()]))])
write('area-proxy.csv','Revision|Net|Reference|Covered length times plane separation mm2|Unmodeled length mm',areas)
write('coverage.csv','Board|Net|Reference|Nearest mm|Farther only mm|Neither mm|Max joined neither mm|Review void mm',rows)
write('exceptions.csv','Board|Net|Reference|Layer|Code|Length mm|X1|Y1|X2|Y2|Candidate cause',gaps)
write('signal-geometry.csv','Board|Net|Layer|Code|X1|Y1|X2|Y2',signals)
write('transitions.csv','Board|Net|X|Y|Reference|Nearest return via mm|Return X|Return Y',transitions)
write('floating.csv','Net|Length mm|Vias|Return pin|Switch node|X|Y',detailed)
