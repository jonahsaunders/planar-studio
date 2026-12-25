"""Compare all six finished Gerber coordinate sets to the checked artwork."""
from collections import Counter
from dimensions import WIDTH,BACK,FRONT
from pathlib import Path
from parts import pos,models,boards,pinmap
import json,csv,zipfile,re,math
d=json.load(open('build/checked.json'))
def pair(x,y):return round(1e6*(WIDTH/2+x)),round(1e6*(y-FRONT))
def gerber(t):
    assert '%FSLAX46Y46*%' in t and '%MOMM*%' in t
    sizes={int(k):float(s) for k,s in re.findall(r'%ADD(\d+)C,([0-9.]+)\*%',t)}
    strokes=Counter();pads=Counter();region=False;size=None;prev=None
    # Match by X2 net, since the regulator stubs share winding widths.
    # Also check every stroke entering the motor area regardless of its net.
    winding=False
    boundary=24.5e6
    for line in t.splitlines():
        if line.startswith('%TO.N,'):winding=line=='%TO.N,/WINDING*%'
        if line.startswith('%TD'):winding=False
        if m:=re.fullmatch(r'D(\d+)\*',line):size=sizes.get(int(m[1]))
        if line=="G36*":region=True
        if line=="G37*":region=False
        if m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',line):
            p=(int(m[1]),int(m[2]))
            if region:assert p[1]<boundary
            elif m[3]=='1' and (max(prev[1],p[1])>=boundary or winding):
                assert size in (.30,.32)
                strokes[tuple(sorted((prev,p)))]+=1
            if m[3]=='3' and (p[1]>=boundary or size==.7):pads[p,size]+=1
            prev=p
    return strokes,pads
summary={}
for project in ['Stator','Encoder']:
    with zipfile.ZipFile('order/'+project+'-Gerbers.zip') as z:
        assert z.testzip() is None
        def drills(kind):
            txt=z.read(project+'-'+kind+'.drl').decode()
            assert 'METRIC' in txt
            sizes=dict(re.findall(r'^T(\d+)C([\d.]+)',txt,re.M))
            points=Counter()
            for line in txt.splitlines():
                if re.fullmatch(r'T\d+',line):diameter=float(sizes[line[1:]])
                if m:=re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)',line):
                    points[(round(float(m[1]),3),round(float(m[2]),3)),diameter]+=1
            return points
        drill=drills('PTH');holes=drills('NPTH')
        r=40 if project=='Stator' else 16
        cx,cy=(20,20) if project=='Encoder' else (WIDTH/2,-FRONT)
        mounts=Counter(((cx+a*r,cy+b*r),3.2) for a in (-1,1) for b in (-1,1))
        if project=='Stator':
            mounts.update(((x,5.6),.65) for x in (65.11,70.89))
            edge=z.read('Stator-Edge_Cuts.gm1').decode()
            xy=[(int(x)/1e6,int(y)/1e6) for x,y in re.findall(r'(?m)^X(-?\d+)Y(-?\d+)',edge)]
            assert [min(x for x,y in xy),max(x for x,y in xy)]==[cx-WIDTH/2,cx+WIDTH/2]
            assert [min(y for x,y in xy),max(y for x,y in xy)]==[cy+FRONT,cy+BACK]
        assert holes==mounts,(holes,mounts)
        summary[project]={'plated':sum(drill.values()),'unplated':sum(holes.values())}
        if project=='Encoder':
            assert sum(drill.values())==10
            # Unlike a simple centroid, the pad bounds also work for the
            # three-pad SOT-23. Check pin 1 orientation on both active parts.
            gtl=z.read('Encoder-F_Cu.gtl').decode()
            centers={}
            selected=None
            for line in gtl.splitlines():
                if line.startswith('%TO.P,'):selected=line.split(',')[1]
                if selected and (m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line)):
                    centers.setdefault(selected,[]).append((int(m[1])/1e6,int(m[2])/1e6))
                    selected=None
            placements=list(csv.DictReader(open('order/Encoder-CPL.csv')))
            assert len(placements)==5
            for row in placements:
                ref=row['Designator']
                x,y=float(row['Mid X']),float(row['Mid Y'])
                xs,ys=zip(*centers[ref])
                assert abs((max(xs)+min(xs))/2-x)<1e-5
                assert abs((max(ys)+min(ys))/2-y)<1e-5
                if ref.startswith('U'):assert xs[0]<x and ys[0]>y
            for pin in centers['J1']:assert drill[pin,1.0]==1
            summary[project]['verified_CPL_centers']=len(placements)
            continue
        # Gerber attributes give the pad centre for every fitted part.
        centers=set();ref=None
        for line in z.read("Stator-F_Cu.gtl").decode().splitlines():
            if line.startswith("%TO.P,"):ref=line.split(",")[1]
            if line.startswith("%TD"):ref=None
            if ref and (m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line)):
                centers.add((ref,(int(m[1]),int(m[2]))))
        lands=json.load(open("build/lands.json"))
        assert all((r,pair(x,y)) in centers for r,num,x,y,w,h in lands)
        bom=list(csv.DictReader(open('order/Stator-BOM.csv')))
        cpl=list(csv.DictReader(open('order/Stator-CPL.csv')))
        assert len(bom)==len(cpl)==len(models)==37
        assert set(models)=={r['Designator'] for r in cpl}=={r['Designator'] for r in bom}
        for row in bom:assert row['LCSC Part #']==boards['Stator'][row['Designator']][3]
        for row in cpl:
            x,y,a=pos[row['Designator']]
            assert pair(x,-y)==tuple(round(1e6*float(row[key])) for key in ('Mid X','Mid Y'))
            assert (float(row['Rotation'])-a)%360==0 and row['Layer']=='T'
        summary[project]['verified_CPL_centers']=len(cpl)
        # Only mounting holes and test points may open the winding-area mask.
        openings=Counter((pair(x-cx,y-cy),size) for ((x,y),size),count in holes.items() for _ in range(count) if y>=24.5)
        for i in range(3):openings[pair(0,-36.033018-2.6*i),2.0]+=1
        for side,ext in [('F','gts'),('B','gbs')]:
            traces,flashes=gerber(z.read(f'Stator-{side}_Mask.{ext}').decode())
            assert not traces and flashes==openings
        summary[project]['outline_mm']=[WIDTH,BACK-FRONT]
        summary[project]['winding_area_mask_openings_per_side']=sum(openings.values())
        pads=Counter()
        for p in d['pads']+d['vias']:
            n=p.get('number','')
            if n.endswith('.1'):continue # F.Cu to F.Cu, no layer change
            pads[pair(p['x'],p['y']),2 if n in ('A','B','C') else .7]+=1
        aa=Counter({k:v for k,v in drill.items() if k[0][1]>=24.5 or k[1]==.3});bb=Counter(((round(x/1e6,3),round(y/1e6,3)),1 if s==2 else .3) for (x,y),s in pads)
        assert aa==bb
        for layer,ext in zip(d['cfg']['physicalStack'],['gtl','g1','g2','g3','g4','gbl']):
            name=layer['name']
            path=next(s for s in z.namelist() if s.endswith('.'+ext))
            lines,flashes=gerber(z.read(path).decode())
            expected=Counter()
            for t in d['tracks']:
                if t['layer']==name:
                    pts=[pair(*p) for p in t['pts']]
                    expected.update(tuple(sorted((a,b))) for a,b in zip(pts,pts[1:]) if a!=b)
            if name=='F.Cu':
                feeds=[[(0,-36.033018),(-1.2,-36.033018),(-3.5,-38.333018),(-3.5,-44.175)],
                       [(0,-38.633018),(1.2,-38.633018),(3.5,-40.933018),(3.5,-44.175)],
                       [(0,-41.233018),(0,-44.175)]]
                # No other F.Cu winding trace reaches the feed corridor.
                assert not any(abs(x)<4 and y<-35 for t in d['tracks'] if t['layer']==name for x,y in t['pts'])
                for i,path in enumerate(feeds,1):
                    assert ('R'+str(i),pair(*path[-1])) in centers
                    pts=[pair(*p) for p in path]
                    expected.update(tuple(sorted((a,b))) for a,b in zip(pts,pts[1:]))
                summary[project]['verified_phase_feeds']=len(feeds)
            assert lines==expected,(name,len(lines),len(expected),list((lines-expected).items())[:1])
            assert flashes==pads,(name,len(flashes),len(pads))
            summary[project][name]=sum(lines.values())
for name in ['Encoder','Stator']:
    cfg=json.load(open(name.lower()+'/.backplane.json'))
    assert all((Path(name.lower())/p).is_file() for p in cfg.values())
    for cat in ['drc','erc']:
        rpt=json.load(open('review/'+name+'-'+cat+'.json'))
        for field in ['violations','unconnected_items','schematic_parity']:
            assert not rpt.get(field)
        assert not any(s['violations'] for s in rpt.get('sheets',[]))
assert all(Path(p).is_file() for p in json.load(open('.backplane.json')).values())
print(summary)
Path('review/gerbers.json').write_text(json.dumps(summary,indent=2)+'\n')
