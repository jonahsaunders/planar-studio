"""R4-specific comparison of temporary KiCad 10 CAM exports to the configured board."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
import re
import subprocess

import pcbnew as k
from parts import ROOT, require, save, DNP
from quote_variant import NAME

CU = ('F.Cu','In1.Cu','In2.Cu','B.Cu')
LAYERS = (*CU,'F.Mask','B.Mask','F.Paste','B.Paste','Edge.Cuts','F.Silkscreen','B.Silkscreen')
MAG = ('T1','T2','T321','T341','T361')


def export(pcb, work, variant):
    work.mkdir()
    extra = ['--variant', NAME] if variant else []
    subprocess.run(['kicad-cli','pcb','export','gerbers','--no-protel-ext','--check-zones',
                    '--layers',','.join(LAYERS),*extra,'-o',str(work)+'/',pcb],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    if not variant:
        subprocess.run(['kicad-cli','pcb','export','drill','--excellon-separate-th',
                        '--drill-origin','absolute','-o',str(work)+'/',pcb],
                       cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    return {name: next(work.glob('*-'+name.replace('.','_')+'.gbr')).read_text()
            for name in LAYERS}


def normalized(text):
    # Ignore wall-clock time only. Keep aperture definitions, coordinates and X2 attributes.
    return re.sub(r'(?m)^(?:%TF.CreationDate,|G04 Created by KiCad ).*$', '', text)


def pt(v):
    return v.x, v.y


def seg(a,b):
    return tuple(sorted([a,b]))


def artwork(text):
    require('%FSLAX46Y46*%' in text and '%MOMM*%' in text and text.rstrip().endswith('M02*'),
            'Unexpected Gerber format')
    tools = {d:round(float(size)*1e6) for d,size in re.findall(r'%ADD(\d+)C,([\d.]+)\*%',text)}
    ref = tool = prev = None
    region = False
    flashes, wind, edge = Counter(),Counter(),Counter()
    profile = '%TF.FileFunction,Profile,NP*%' in text
    stencil = 'FileFunction,Paste,' in text or 'SolderPaste,' in text or 'Soldermask,' in text
    for line in text.splitlines():
        if line.startswith('%TO.C,'):
            ref = line[6:-2]
        elif line.startswith('%TD'):
            ref = None
        elif line=='G36*':
            require(not (stencil or profile),'Unexpected region')
            region = True
        elif line=='G37*':
            region = False
        elif m := re.fullmatch(r'D(\d+)\*',line):
            tool = m[1]
        elif m := re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',line):
            point = (int(m[1]),-int(m[2]))
            if m[3]=='3':
                flashes[ref,point]+=1
            if m[3]=='1' and not region:
                if profile:
                    edge[seg(prev,point)]+=1
                elif ref in MAG:
                    wind[ref,seg(prev,point),tools[tool]]+=1
                elif stencil:
                    raise ValueError('Unexpected stroke on paste or mask')
            prev = point
        elif (stencil or profile) and line.startswith(('X','Y','G02','G03')):
            raise ValueError('Unsupported Gerber instruction '+line)
    return flashes,wind,edge


def drills(text):
    require('METRIC' in text and 'absolute / metric / decimal' in text and text.rstrip().endswith('M30'),
            'Unexpected Excellon format')
    tools, hits = {},Counter()
    kind = tool = None
    for line in text.splitlines():
        if line.startswith('; #@! TA.AperFunction,'):
            kind = line.split(',')[-1]
        elif m := re.fullmatch(r'T(\d+)C([\d.]+)',line):
            tools[m[1]] = (kind,round(float(m[2])*1000))
        elif m := re.fullmatch(r'T(\d+)',line):
            tool = tools[m[1]]
        elif m := re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)',line):
            hits[(*tool,round(float(m[1])*1000),-round(float(m[2])*1000))]+=1
        elif line.startswith(('X','Y','G00','T')) or 'G85' in line:
            raise ValueError('Unsupported drill instruction '+line)
    return hits


def verify_drills(board, work, out):
    actual = {}
    for tag in ('PTH','NPTH'):
        actual[tag]=drills(next(work.glob('*-'+tag+'.drl')).read_text())
    wanted = {'PTH':Counter(),'NPTH':Counter()}
    rows, rings = [], []
    def hole(tag, kind, pos, diam, ref):
        x,y = pt(pos)
        hit = (kind,round(diam/1000),round(x/1000),round(y/1000))
        # Excellon output has 1 µm resolution. Permit either rounding at exact half steps.
        if hit not in actual[tag]:
            matches=[h for h in actual[tag] if h[:2]==hit[:2] and
                     abs(h[2]*1000-x)<=500 and abs(h[3]*1000-y)<=500]
            require(len(matches)==1,f'Unmatched drill {hit} at {ref}')
            hit=matches[0]
        wanted[tag][hit]+=1
        if ref=='U4':
            rows.append(dict(ref='U4.61',x_mm=x/1e6,y_mm=y/1e6,drill_mm=diam/1e6,
                             request='Review selective fill and copper cap',status='HOLD'))
    for t in board.GetTracks():
        if isinstance(t,k.PCB_VIA):
            hole('PTH','ViaDrill',t.GetPosition(),t.GetDrillValue(),'via')
    for f in board.GetFootprints():
        for p in f.Pads():
            d = p.GetDrillSize()
            if not d.x:
                continue
            require(d.x==d.y, 'Slot requires separate review')
            tag='NPTH' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else 'PTH'
            hole(tag,'ComponentDrill',p.GetPosition(),d.x,f.GetReference())
            if tag=='PTH':
                rings.append((min(pt(p.GetSize()))-d.x)/2e6)
    require(actual==wanted and len(rows)==9 and min(rings)>=.254,'Drill parity or ring floor')
    save(out/'selective-fill.csv',sorted(rows,key=lambda a:(a['y_mm'],a['x_mm'])))
    counts=Counter((tag,kind,d) for tag,hits in actual.items() for kind,d,x,y in hits.elements())
    save(out/'drills.csv',[dict(plating=tag,feature=kind,drill_mm=d/1000,hits=n)
                          for (tag,kind,d),n in sorted(counts.items())])
    return dict(PTH=sum(actual['PTH'].values()), NPTH=sum(actual['NPTH'].values()),
                vias=sum(n for (tag,kind,d),n in counts.items() if kind=='ViaDrill'),
                ordinary_030_vias=counts['PTH','ViaDrill',300],U4_fill_review=len(rows),
                min_component_ring_mm=min(rings))


def mask_review(board, out):
    # Filter by the bounding boxes first. Resolve close corners using each pad polygon.
    pads, shared, tight, unique = [], [], [], set()
    def poly(p):
        shape=k.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(shape,k.F_Cu,0,50)
        return shape
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(k.F_Mask):
                a=p.GetBoundingBox()
                pads.append((p,f.GetReference(),a,p.GetSolderMaskExpansion(k.F_Mask)))
    for i,(p,ref,a,m) in enumerate(pads):
        for q,ref2,b,n in pads[i+1:]:
            dx=max(0,a.GetLeft()-b.GetRight(),b.GetLeft()-a.GetRight())
            dy=max(0,a.GetTop()-b.GetBottom(),b.GetTop()-a.GetBottom())
            if math.hypot(dx,dy)>200002+m+n:
                continue
            if pt(p.GetPosition())==pt(q.GetPosition()):
                require(ref==ref2=='J3' and p.GetNetname()==q.GetNetname(), 'Unexpected shared land')
                shared.append([p.GetNumber(),q.GetNumber()])
                continue
            u,v=poly(p),poly(q)
            require(not u.Collide(v,200000+m+n),f'Front mask below 0.20 mm: {ref} {ref2}')
            if u.Collide(v,200001+m+n):
                pair=seg(pt(p.GetPosition()),pt(q.GetPosition()))
                if pair in unique:
                    continue
                unique.add(pair)
                tight.append(dict(ref=ref,pin=p.GetNumber(),other=ref2,other_pin=q.GetNumber(),
                                  nominal_mm=0.20,status='Confirm with fabricator'))
    require(len(shared)==4 and len(tight)>0,'Mask exceptions changed')
    save(out/'mask-limit.csv',sorted(tight,key=lambda r: (r['ref'],r['pin'],r['other_pin'])))
    return dict(shared_J3=sorted(shared), at_020=dict(Counter(r['ref'] for r in tight)))


def outlines(edges, out):
    adj=defaultdict(set)
    for a,b in edges.elements():
        adj[a].add(b)
        adj[b].add(a)
    require(all(len(n)==2 for n in adj.values()),'Open or branching profile')
    boxes=[]
    while adj:
        stack=[next(iter(adj))]
        pts=[]
        while stack:
            p=stack.pop()
            if p in adj:
                pts.append(p)
                stack.extend(adj.pop(p))
        x,y=zip(*pts)
        boxes.append((min(x),min(y),max(x),max(y)))
    require(len(boxes)==16 and min(boxes)==(0,0,390000000,370000000),'Profile mismatch')
    save(out/'profile.csv',[dict(kind='Internal cutout' if i else 'Perimeter',
                                  left_mm=x/1e6,top_mm=y/1e6,width_mm=(u-x)/1e6,height_mm=(v-y)/1e6)
                            for i,(x,y,u,v) in enumerate(sorted(boxes))])
    return len(boxes)-1


def audit(pcb, work, out, pop):
    board=k.LoadBoard(str(ROOT/pcb))
    target=work/'default'
    base=export(pcb,target,False)
    quote=export(pcb,work/'quote',True)
    for layer in LAYERS:
        require(normalized(base[layer])==normalized(quote[layer]),'Variant changed artwork '+layer)
    job=json.loads(next(target.glob('*.gbrjob')).read_text())
    spec=job['GeneralSpecs']
    stack=job['MaterialStackup']
    require(spec['LayerNumber']==4 and spec['BoardThickness']==2 and spec['Finish']=='ENIG'
            and [v['Thickness'] for v in stack if v['Type']=='Copper']==[.07]*4 and
            all(v['Color']=='Green' for v in stack if v['Type']=='SolderMask'),'Stack mismatch')
    counts={}
    fps=list(board.GetFootprints())
    for layer in ('F.Paste','B.Paste','F.Mask','B.Mask'):
        lid=board.GetLayerID(layer)
        expected=Counter((f.GetReference(),pt(p.GetPosition())) for f in fps
                         for p in f.Pads() if p.IsOnLayer(lid))
        actual=artwork(base[layer])[0]
        require(expected==actual, f'{layer} flash mismatch, missing {list((expected-actual))[:2]}')
        counts[layer]=sum(actual.values())
        if layer=='F.Paste':
            refs={ref for ref,_ in actual}
            require(refs=={ref for ref,r in pop.items() if r['Process']=='SMT'}
                    and not refs&DNP, 'Stencil population')
            require(sum(n for (ref,xy),n in actual.items() if ref=='U4')==64,'U4 apertures')
    require(counts['B.Paste']==0,'Back stencil changed')
    drawings=[(f.GetReference(),d) for f in fps for d in f.GraphicalItems()]
    winding=Counter()
    for layer in CU:
        expected=Counter((r,seg(pt(d.GetStart()),pt(d.GetEnd())),d.GetWidth())
                         for r,d in drawings if d.GetLayer()==board.GetLayerID(layer))
        actual=artwork(base[layer])[1]
        require(expected==actual,f'{layer} winding mismatch {len(expected)} vs {len(actual)}')
        winding.update(r for r,_,_ in actual.elements())
    require(sum(winding.values())==668,'Unexpected winding count')
    profile=artwork(base['Edge.Cuts'])[2]
    wanted=Counter(seg(pt(d.GetStart()),pt(d.GetEnd())) for d in list(board.GetDrawings())+
                   [d for _,d in drawings] if d.GetLayer()==k.Edge_Cuts)
    require(wanted==profile,'Profile stroke mismatch')
    return dict(normalized_layer_sha256={layer:sha256(normalized(text).encode()).hexdigest()
                                         for layer,text in base.items()},
                cutouts=outlines(profile,out),job_extents_mm=spec['Size'],flashes=counts,
                windings=dict(sorted(winding.items())),holes=verify_drills(board,target,out),
                front_mask=mask_review(board,out))
