"""S6 scene and mechanical screening from KiCad 10 embedded VRML. Requires NumPy.
From S6 run kicad-cli pcb export vrml --units mm --no-dnp -o board.wrl PA300ONE_S6.kicad_pcb
then python tools/assembly_scene.py board.wrl. Source assembly and models stay read only.
"""
import re,sys,math,json,csv,struct,hashlib
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parents[1]
out=base/'review/assembly'
out.mkdir(exist_ok=True)
def table(name,head,body):
    with (out/name).open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split('|'))
        w.writerows(body)
def positions():
    file=base/'PA300ONE_S6.kicad_pcb'
    ref={}
    for f in file.read_text(encoding='utf8').split('\n\t(footprint ')[1:]:
        f=f.split('\n\t)\n',1)[0]
        r=f.split('(property "Reference" "')[1].split('"')[0]
        xy=tuple(map(float,f.split('(at ')[1].split(')')[0].split()[:2]))
        model=f.split('(model "')[1].split('"')[0].split('/')[-1] if '(model "' in f else ''
        assert r not in ref
        ref[r]=(xy,model)
    return ref
with (base/'review/population.csv').open(encoding='utf-8-sig') as handle:
    population={r['Reference']:r for r in csv.DictReader(handle)}
refs=positions()
lookup={p:r for r,(p,model) in refs.items() if model}
assert len(refs)==len(population)==381
s=Path(sys.argv[1]).read_text(encoding='utf8')
# Read the subset produced by the KiCad 10 embedded exporter. Translation, scale
# and Z rotations are checked so incompatible future exports fail visibly.
nodes={}; stack=[]; colors={}; shapes={}
events=list(re.finditer(r'^(?:DEF TXFM_(\d+) Transform|USE TXFM_(\d+)|DEF SHAPE_(\d+) Shape|(\] \}))',s,re.M))
assert len(events)>500
def triple(block,name):
    return np.fromstring(block.split(name+' ',1)[1].split('\n')[0],sep=' ')
for i,m in enumerate(events):
    start,use,shape,end=m.groups()
    if end:
        stack.pop()
        continue
    if use:
        nodes[stack[-1]][2].append(int(use))
        continue
    t=s[m.start():events[i+1].start()]
    if start:
        n=int(start)
        if stack:nodes[stack[-1]][2].append(n)
        a,b,z,angle=triple(t,'  rotation')
        assert a==b==0 and abs(z)==1
        rot=round(z*angle/(np.pi/2))%4
        assert abs(math.sin(z*angle-rot*np.pi/2))<1e-6
        scale=triple(t,'  scale')
        assert np.allclose(scale,2.54 if n==1 else 1)
        off=triple(t,'  translation')*2.54
        nodes[n]=(off,rot,[],[])
        stack.append(n)
    elif shape:
        key=int(re.search(r'appearance (?:DEF|USE) APP_(\d+)',t)[1])
        if 'diffuseColor' in t:colors[key]=triple(t,'diffuseColor').tolist()
        assert key in colors
        def array(label,dtype=np.float32):
            return np.fromstring(t.split(label+' [')[1].split(']')[0].replace(',',' '),sep=' ',dtype=dtype)
        v=array('point').reshape(-1,3)*2.54
        normal=array('vector').reshape(-1,3)
        triangles=array('coordIndex',np.int32).reshape(-1,4)
        assert len(v)==len(normal) and (triangles[:,-1]==-1).all()
        idx=triangles[:,:3]
        assert idx.min()>=0 and idx.max()<len(v)
        shapes[int(shape)]=(key,v,normal,idx)
        nodes[stack[-1]][3].append(int(shape))
assert not stack and len(shapes)==s.count('coordIndex')
def rotate(v,n):
    x,y,z=v.T
    return np.stack([(x,-y,-x,y)[n],(y,x,-y,-x)[n],z],axis=1)
def gather(n):
    offset,rotation,children,pieces=nodes[n]
    for piece in pieces:yield shapes[piece]
    for c in children:
        for key,v,normal,idx in gather(c):
            off,rot=nodes[c][:2]
            yield key,rotate(v,rot)+off,rotate(normal,rot),idx
instances={};board=[]
for n in nodes[1][2]:
    xyz,rot,sub,parts=nodes[n]
    if np.allclose(xyz,0):
        board.append(n);continue
    x,y,z=xyz
    near=min(lookup,key=lambda p:math.dist((x+195,185-y),p))
    assert math.dist((x+195,185-y),near)<.002,(n,xyz,near)
    r=lookup[near]
    assert r not in instances and population[r]['Process']!='DNP'
    instances[r]=n
assert len(instances)>=317
bounds={}; breaks=[];inventory=[]
for r,(xy,model) in refs.items():
    proc=population[r]['Process']
    entry=[r,proc,model]
    if r not in instances:
        assert proc not in ['SMT','THT','Custom magnetic'],r
        inventory.append(entry+['excluded' if proc=='DNP' else 'land only']+['']*6)
        continue
    n=instances[r];off,rot=nodes[n][:2]
    verts=np.concatenate([v for k,v,norm,idx in gather(n)])
    v=rotate(verts,rot)+off
    v=v*[1,-1,1]+[195,185,-1]
    low,high=v.min(0),v.max(0)
    bounds[r]=(low,high)
    kind='project envelope' if model in ('IRFP4868.step','EELP102.step','PL43.wrl','Choke.step') or model.endswith('.wrl') or 'envelope' in model else 'model'
    inventory.append(entry+[kind]+[round(float(a),4) for a in [*low,*high]])
    if min(*low[:2],390-high[0],370-high[1])<-.02:breaks.append(r)
table('model-inventory.csv','Ref|Process|File|Representation|Left mm|Top mm|Min Z mm|Right mm|Bottom mm|Max Z mm',sorted(inventory))
pairs=[];close=[]
for r in sorted(bounds):
    low,high=bounds[r]
    for q,(lo,hi) in bounds.items():
        if q<=r:continue
        overlaps=np.minimum(high,hi)-np.maximum(low,lo)
        if min(overlaps)>.01:pairs.append([r,q,*np.round(overlaps,4)])
        elif np.linalg.norm(np.maximum(0,-overlaps))<.50:
            close.append([r,q,round(float(np.linalg.norm(np.maximum(0,-overlaps))),4)])
table('envelope-overlaps.csv','Ref A|Ref B|X overlap mm|Y overlap mm|Z overlap mm',pairs)
table('near-neighbors.csv','Ref A|Ref B|3D box gap mm',close)
metrics=dict(model_instances=len(instances),board_layers=len(board),by_process=dict(Counter(population[r]['Process'] for r in instances)),beyond_rectangle=breaks,overlapping_boxes=len(pairs),near_neighbor_pairs=len(close),highest=sorted(((round(float(hi[2]),3),r) for r,(lo,hi) in bounds.items()),reverse=True)[:12],lowest=sorted(((round(float(lo[2]),3),r) for r,(lo,hi) in bounds.items()))[:10])
print(metrics)
for n in board:
    print('board',n,[(k,len(v),np.round(v.min(0),2).tolist(),np.round(v.max(0),2).tolist()) for k,v,norm,idx in gather(n)][:3])
print('pairs',pairs[:12])
(out/'scene.json').write_text(json.dumps(metrics,indent=2)+'\n')

# Shape-preserving, SI-metre glTF. Keep component roots by reference and
# reuse identical local meshes. This intentionally does not export copper CAD.
def glb():
    buf=bytearray()
    doc={'asset':{'version':'2.0','generator':'PA300ONE S6 / KiCad 10 mesh review','copyright':'KiCad libraries and project models. See NOTICE.md.'},
         'nodes':[], 'scenes':[{'name':'S6   /   ENGINEERING HOLD','nodes':[]}], 'scene':0,
         'materials':[],'meshes':[],'accessors':[],'bufferViews':[]}
    materials={};meshes={}
    last=max(colors)
    def material(k):
        if k in materials:return materials[k]
        col=colors[k]
        # The embedded export uses black FR4 and mask. Separate them in the viewer.
        if k in [last-3,last-2]:col=[.091,.116,.135]
        if k==last-6:col=[.118,.136,.142]
        if k==last-5:col=[.94,.73,.31]
        materials[k]=len(doc['materials'])
        doc['materials'].append({'doubleSided':True,'pbrMetallicRoughness':{
            'baseColorFactor':[round(max(.001,c**2.2),6) for c in col]+[1.0],
            'metallicFactor':.5 if k==last-5 else .035,'roughnessFactor':.53 if k==last-5 else .78}})
        return materials[k]
    def access(a,kind):
        buf.extend(b'\0'*(-len(buf)%4))
        pos=len(buf);buf.extend(a.tobytes())
        view={'buffer':0,'byteOffset':pos,'byteLength':len(buf)-pos,'target':34963 if kind=='I' else 34962}
        q={'bufferView':len(doc['bufferViews']),'count':len(a),'type':'SCALAR' if kind=='I' else 'VEC3',
           'componentType':{'float32':5126,'uint32':5125,'uint16':5123}[a.dtype.name]}
        if kind=='V':
            q['min']=a.min(0).tolist();q['max']=a.max(0).tolist()
        doc['bufferViews'].append(view)
        doc['accessors'].append(q)
        return len(doc['accessors'])-1
    def add(name,n):
        off,rot,sub,parts=nodes[n]
        cache=(tuple(sub),tuple(parts))
        if cache not in meshes:
            groups=defaultdict(list)
            for k,v,norm,idx in gather(n):groups[k].append((v,norm,idx))
            primitives=[]
            for k,parts in groups.items():
                start=0;ii=[]
                for v,norm,idx in parts:
                    ii.append(idx+start);start+=len(v)
                v=np.concatenate([p[0] for p in parts])[:,[0,2,1]].astype('<f4')
                v*=np.array([.001,.001,-.001],np.float32)
                normal=np.concatenate([p[1] for p in parts])[:,[0,2,1]].astype('<f4')
                normal[:,2]*=-1
                mag=np.linalg.norm(normal,axis=1)
                normal[mag<1.e-6]=[0,1,0]
                normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1.e-9)
                indices=np.concatenate(ii).ravel().astype('<u2' if start<65535 else '<u4')
                att={'POSITION':access(v,'V'),'NORMAL':access(normal,'N')}
                primitives.append({'attributes':att,'indices':access(indices,'I'),'material':material(k)})
            meshes[cache]=len(doc['meshes'])
            doc['meshes'].append({'name':refs[name][1] if name in refs else name,'primitives':primitives})
        x,y,z=off
        node={'name':name,'translation':[x*.001,z*.001,-y*.001],'mesh':meshes[cache],
              'rotation':[0,math.sin(rot*math.pi/4),0,math.cos(rot*math.pi/4)]}
        if name in population:
            node['extras']={'value':population[name]['Value'],'process':population[name]['Process'],'status':'HOLD'}
        doc['scenes'][0]['nodes'].append(len(doc['nodes']))
        doc['nodes'].append(node)
    assert len(board)==8
    for n,title in zip(board,['PCB laminate','Top metal','Top paste','Top mask','Bottom metal','Bottom mask','Top legend','Bottom legend']):
        add(title,n)
    for r,n in sorted(instances.items()):add(r,n)
    buf.extend(b'\0'*(-len(buf)%4))
    doc['buffers']=[{'byteLength':len(buf)}]
    raw=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf8')
    raw+=b' '*(-len(raw)%4)
    file=out/'PA300ONE-S6.glb'
    with file.open('wb') as handle:
        handle.write(struct.pack('<4sIIII',b'glTF',2,len(raw)+len(buf)+28,len(raw),0x4E4F534A))
        handle.write(raw);handle.write(struct.pack('<II',len(buf),0x004E4942));handle.write(buf)
    data=file.read_bytes()
    magic,ver,sz,num,chunk=struct.unpack_from('<4sIIII',data)
    assert magic==b'glTF' and ver==2 and sz==len(data)
    parsed=json.loads(data[20:20+num])
    assert len(parsed['nodes'])==len(instances)+len(board)
    assert all(view['byteOffset']%4==0 and view['byteOffset']+view['byteLength']<=len(buf) for view in parsed['bufferViews'])
    print('GLB',len(data),len(parsed['nodes']),len(parsed['meshes']))
glb()

# Intersect each mesh with interior planes of the two-mm board. Compare
# cross-section boundaries with Excellon circles and the routed CAM profile.
def fit_screen():
    from matplotlib.path import Path as Polygon
    import zipfile
    with zipfile.ZipFile(base/'review/CAM-HOLD.zip') as z:
        def text(ext):return z.read('PA300ONE_S6-'+ext).decode().replace('\r','')
        profile=text('Edge_Cuts.gbr')
        drills=[]
        for which in ['PTH','NPTH']:
            sizes={}
            for l in text(which+'.drl').splitlines():
                if l.startswith('T') and 'C' in l:
                    tool,dia=l.split('C')
                    sizes[tool]=float(dia)
                elif l.startswith('T'):diam=sizes[l]
                elif l.startswith('X'):
                    x,y=map(float,l[1:].split('Y'))
                    drills.append((x,370-y,diam/2))
    assert len(drills)==856
    circles=np.array(drills)
    graph=defaultdict(list)
    for x,y,mode in re.findall(r'X(-?\d+)Y(-?\d+)D0([12])\*',profile):
        pt=(int(x)/1e6,370-int(y)/1e6)
        if mode=='1':
            graph[cur].append(pt);graph[pt].append(cur)
        cur=pt
    todo=set(graph);loops=[]
    while todo:
        start=min(todo);walk=[];pt=start
        while pt in todo:
            todo.remove(pt);walk.append(pt)
            a,b=graph[pt]
            pt=b if a in walk else a
        loops.append(np.array(walk))
    assert len(loops)==16
    openings=loops[1:]
    def section(r,depth):
        n=instances[r];off,rot=nodes[n][:2]
        parts=[]
        for k,v,norm,idx in gather(n):
            verts=(rotate(v,rot)+off)*[1,-1,1]+[195,185,-1]
            if not (verts[:,2].min()<depth<verts[:,2].max()):continue
            tri=verts[idx]
            a=tri[:,:];d=np.roll(a,1,axis=1)
            take=(a[:,:,2]<depth)!=(d[:,:,2]<depth)
            a=a[take];d=d[take]
            pts=a+(d-a)*((depth-a[:,2:])/(d-a)[:,2:])
            # Sample the slice boundary every 0.05 mm including both vertices.
            for u,v in pts[:,:2].reshape(-1,2,2):
                parts.append(np.linspace(u,v,max(2,int(np.linalg.norm(u-v)/.05)+2)))
        if not parts:return None
        return np.concatenate(parts)
    def slot_gap(v,q):
        delta=q-np.roll(q,1,axis=0)
        w=v[:,None,:]-q[None,:,:]
        t=np.clip(-(w*delta).sum(axis=2)/(delta**2).sum(axis=1),0,1)
        d=np.linalg.norm(w+t[:,:,None]*delta,axis=2).min(axis=1)
        return np.where(Polygon(q).contains_points(v),d,-d)
    checks=[]
    for r in sorted(instances):
        lo,hi=bounds[r]
        if lo[2]>=0:continue
        relevant=[q for q in openings if np.all(q.max(0)>=lo[:2]) and np.all(q.min(0)<=hi[:2])]
        candidate=circles[((circles[:,:2]>=lo[:2]-2)&(circles[:,:2]<=hi[:2]+2)).all(1)]
        for z in [-.25,-1.,-1.75]:
            points=section(r,z)
            if points is None:continue
            gap=np.full(len(points),-1000.)
            for q in relevant:gap=np.maximum(gap,slot_gap(points,q))
            for x,y,rad in candidate:gap=np.maximum(gap,rad-np.linalg.norm(points-[x,y],axis=1))
            minimum=float(gap.min());px,py=points[gap.argmin()]
            checks.append([r,z,len(points),round(minimum,4),round(float(px),4),round(float(py),4),'intrusion' if minimum<-.005 else 'nominal'])
    table('board-fit.csv','Reference|Z relative to top mm|Boundary samples|Min modeled gap mm|Worst X top mm|Worst Y top mm|Screen',checks)
    missing=sorted(r for r in instances if population[r]['Process']=='THT' and not any(t[0]==r for t in checks))
    print('No THT section',missing)
    print('Model intrusions',sorted({r[0] for r in checks if r[-1]=='intrusion'}))
    print('Core fit',[r[:4] for r in checks if r[0].startswith('T') and r[1]==-1.])
fit_screen()

import zipfile
glb_file=out/'PA300ONE-S6.glb'
with zipfile.ZipFile(glb_file.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    z.write(glb_file,glb_file.name)
    z.write(base/'NOTICE.md','NOTICE.md')
