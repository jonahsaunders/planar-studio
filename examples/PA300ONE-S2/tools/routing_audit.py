"""Re-measure S1 and S2 from the saved, refilled KiCad 10 databases. No fabrication outputs."""
import math, collections, json, csv, hashlib
from pathlib import Path
import pcbnew as k
from review import ROOT, table, readcsv, require

out = ROOT/'review'
old = ROOT.parent/'PA300ONE-S1'
mm = k.ToMM
def indexed(board):
    return {f.GetReference():f for f in board.GetFootprints()}

def audit(folder, rev):
    source = folder/('PA300ONE_'+rev+'.kicad_pcb')
    b = k.LoadBoard(str(source))
    lengths, vias, geometry = (collections.Counter() for _ in range(3))
    layers = {l:[z.GetFilledPolysList(l) for z in b.Zones() if z.GetNetname()=='/PRI_GND' and z.GetLayer()==l]
              for l in (k.In1_Cu,k.In2_Cu)}
    stats = collections.defaultdict(lambda:[0,0,0])
    curves = []
    angles = 0
    widths = []
    for t in b.GetTracks():
        n = t.GetNetname().lstrip('/')
        if isinstance(t,k.PCB_VIA):
            vias[n]+=1
            continue
        u,v = mm(t.GetStart()),mm(t.GetEnd())
        layer = t.GetLayer()
        w = mm(t.GetWidth())
        widths.append(w)
        length = math.dist(u,v)
        require(abs(length-mm(t.GetLength()))<.000005,'unexpected arc or length')
        x,y = (abs(a-b) for a,b in zip(u,v))
        angles += (min(x,y,abs(x-y))>.000002)
        geometry[n,layer,w,*sorted((u,v))]+=1
        lengths[n]+=length
        curves.append((n,b.GetLayerName(layer),w,u,v))
        if n not in 'P_REQ P_DIFF FIRE_LINE EXT_EN SOURCE_OK EDGE_OK HW_OK FIRE_CMD LO_A LO_B GL_A GL_B'.split():continue
        # Centerline sampling, no field solution. Inner traces only use the other internal layer.
        near = k.In1_Cu if layer in (k.F_Cu,k.In2_Cu) else k.In2_Cu
        far = k.In2_Cu if near==k.In1_Cu else k.In1_Cu
        count = max(1,math.ceil(length/.1))
        for i in range(count):
            p=k.VECTOR2I(*[round(1e6*(a+(c-a)*(i+.5)/count)) for a,c in zip(u,v)])
            covered = lambda l:any(z.Contains(p) for z in layers[l])
            index = 0 if covered(near) else (1 if layer in (k.F_Cu,k.B_Cu) and covered(far) else 2)
            stats[n][index]+=length/count
    pads, smaller, rings = [],[],[]
    for r,f in indexed(b).items():
        for p in f.Pads():
            if not p.IsOnLayer(k.F_Cu): continue
            x,y = mm(p.GetPosition())
            a,h = mm(p.GetSize())
            dx,dy = mm(p.GetDrillSize())
            name = r+'.'+p.GetNumber()
            pads.append((name,x,y,a,h,p.GetOrientationDegrees(),dx,dy))
            if p.GetAttribute()==k.PAD_ATTRIB_SMD and min(a,h)<.25:
                smaller.append([name,a,h,x,y])
            if p.GetAttribute()==k.PAD_ATTRIB_PTH:
                rings.append((min(a-dx,h-dy)*.5,name))
    # Test centerlines, independent of Edge.Cuts stroke width. Includes internal cutouts.
    edges = sorted((tuple(d.GetStart()),tuple(d.GetEnd())) for d in b.GetDrawings() if d.GetLayer()==k.Edge_Cuts)
    pts = [pt for e in edges for pt in e]
    dims = [mm(max(p[i] for p in pts)-min(p[i] for p in pts)) for i in range(2)]
    metrics = dict(profile_mm=dims,thickness_mm=mm(b.GetDesignSettings().GetBoardThickness()),
                   copper_layers=b.GetCopperLayerCount(),tracks=len(curves),vias=sum(vias.values()),
                   duplicate_segments=sum(geometry.values())-len(geometry),non_octilinear_segments=angles,
                   tht_min_nominal_ring_mm=round(min(rings)[0],5),min_track_mm=min(widths),
                   smd_pads_below_025_mm=len(smaller),board_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    return b,metrics,lengths,vias,stats,smaller,edges,curves,pads

def compare():
    prev,pm,p,vp,cp,_,ep,_,_=audit(old,'S1')
    curr,cm,c,vc,cc,small,ec,_,_=audit(ROOT,'S2')
    require(ep==ec and cm['profile_mm']==[484,410],'mechanical profile changed')
    require((out/'pins.csv').read_bytes()==(old/'review/pins.csv').read_bytes(),'pin assignment drift')
    require((ROOT/'PA300ONE_S2.kicad_dru').read_bytes()==(old/'PA300ONE_S1.kicad_dru').read_bytes(),'rule drift')
    def fit(d):
        return {r['Reference']:(r['Process'],r['MPN'],r['Value'],r['Footprint']) for r in readcsv(d/'review/population.csv')}
    require(fit(ROOT)==fit(old),'part or population changed')
    a,b=indexed(prev),indexed(curr)
    moved=sorted(r for r in a if a[r].GetPosition()!=b[r].GetPosition())
    require(all(r[0] not in 'HJTL' and not r.startswith('FID') for r in moved),'fixed part moved')
    require(cm['non_octilinear_segments']==cm['duplicate_segments']==0,'angle or duplicate')
    require(vc-vp==collections.Counter(PRI_GND=9,VHOT=2) and vp-vc==collections.Counter(P_REQ=4,B_AH=2),'via delta')
    require({x[0] for x in small}=={'U4.'+str(j) for j in range(1,61)},'supplier screening list changed')
    groups={'Request to C204':'P_REQ P_DIFF','Receiver to driver':'FIRE_CMD FIRE_LINE',
            'Pulse gate including pull-down':'DRV_OUT Q_GATE','Local qualifications':'EDGE_OK HW_OK',
            'Enable and source status':'EXT_EN SOURCE_OK','Bridge high gates':'HO_A GH_A HO_B GH_B',
            'Bridge low gates':'LO_A GL_A LO_B GL_B','Bridge bus':'LINK_P','Pulse feed':'KICK',
            'Pulse capacitor including bleed and suppressor':'P_CAP'}
    def row(label,nets):
        get=lambda d:sum(d[x] for x in nets.split())
        return [label,nets,round(get(p),3),round(get(c),3),round(get(c)-get(p),3),get(vp),get(vc)]
    detail=[row(n,n) for n in sorted(set(c)|set(p))]
    header='Group|Nets|S1 mm|S2 mm|Change mm|S1 vias|S2 vias'
    table(out/'route-nets.csv',header,detail)
    summary=[row(*pair) for pair in groups.items()]
    table(out/'routes.csv',header,summary)
    require(all(x[4]<0 for x in summary),'length regression')
    coverage = [[rev,n,*[round(i,4) for i in stat[n]]] for rev,stat in [('S1',cp),('S2',cc)] for n in sorted(stat)]
    table(out/'return-samples.csv','Rev|Net|Nearest inner PRI_GND mm|Farther inner PRI_GND mm|No inner PRI_GND mm',coverage)
    require(all(cc[n][2]<.001 for n in ('P_REQ','P_DIFF','FIRE_LINE')),'return sample gap')
    table(out/'smd-review.csv','Pad|Size A mm|Size B mm|KiCad X mm|KiCad Y mm',sorted(small))
    gaps=[r for r in readcsv(out/'BOM-HOLD.csv') if not r['LCSC Part #']]
    table(out/'sourcing-gaps.csv','MPN|References|Quantity|Process',[[r['MPN'],r['Designator'],r['Qty'],r['Process']] for r in gaps])
    report={'S1':pm,'S2':cm,'moved_references':moved,'unmatched_groups':len(gaps),'unmatched_placements':sum(int(r['Qty']) for r in gaps),
            'decision':'HOLD','length_basis':'Track sum excluding vias, pad lengths, pours and winding graphics. Branches count once per stored segment.'}
    (out/'routing.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
if __name__=='__main__': compare()
