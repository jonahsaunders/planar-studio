"""Review KiCad 10 PlasmaBridge R2 X2 flashes and Excellon hits against CAD, using the common lower-left datum."""
import csv,json,re,zipfile
from collections import Counter,defaultdict
from pathlib import Path
import pcbnew as k
from review import ROOT,BOARDS,readcsv,require,table
def parse_drills(text):
    tools={};tool=None;hits=Counter()
    for line in text.splitlines():
        if line.startswith('T'):
            if 'C' in line:
                code,diam=line.split('C');tools[code]=int(round(float(diam)*1e6))
            else:tool=tools[line]
        if line.startswith('X'):
            x,y=map(float,line[1:].split('Y'))
            hits[round(x*1e6),round(y*1e6),tool]+=1
    return hits
def outlines(text):
    graph=defaultdict(list)
    for x,y,d in re.findall(r'X(-?\d+)Y(-?\d+)D0([12])\*',text):
        q=(int(x),int(y))
        if d=='1':
            graph[cur].append(q);graph[q].append(cur)
        cur=q
    require(graph and all(len(v)==2 for v in graph.values()),'open or branching profile')
    unvisited=set(graph);loops=0
    while unvisited:
        stack=[unvisited.pop()];loops+=1
        while stack:
            pt=stack.pop()
            for n in graph[pt]:
                if n in unvisited:stack.append(n);unvisited.remove(n)
    return loops
def artwork(name,w,h,layer_count):
    folder=ROOT/name
    out=folder/'review'
    board=k.LoadBoard(str(next(folder.glob('*.kicad_pcb'))))
    with zipfile.ZipFile(out/'CAM-HOLD.zip') as z:
        require(z.testzip() is None,'bad ZIP')
        def get(suffix):
            path,=[s for s in z.namelist() if s.endswith('-'+suffix)]
            return z.read(path).decode('utf8').replace('\r','')
        loops=outlines(get('Edge_Cuts.gbr'))
        require(loops==(16 if name=='.' else 1),'wrong outline count')
        gerber=Counter()
        for line in get('F_Paste.gbr').splitlines():
            if line.startswith('%TO.C,'):ref=line[6:].split('*')[0]
            if line.endswith('D03*'):
                x,y=map(int,line[1:-4].split('Y'));gerber[ref,x,y]+=1
        require('D03*' not in get('B_Paste.gbr'),'bottom stencil')
        if name=='.':
            # Check plotted copper at the six signal holes independently of pad-stack settings.
            flashes={layer:Counter(re.findall(r'X(-?\d+)Y(-?\d+)D03\*',get(layer+'_Cu.gbr'))) for layer in ('F','In1','In2','B')}
            rings=[]
            for ref in ('J4','J108','J110','J114','J115','J116'):
                pin='3' if ref=='J4' else '1'
                pad=board.FindFootprintByReference(ref).FindPadByNumber(pin)
                x,y=pad.GetPosition()
                xy=(str(x),str(h*1000000-y))
                counts=[f[xy] for f in flashes.values()]
                require(counts==[1,0,0,1],(ref,pin,counts))
                rings.append([ref+'.'+pin,x/1e6,h-y/1e6,*counts])
            table(out/'signal-annuli.csv','Pin|X mm|Y mm|F|In1|In2|B',rings)
        holes={t:parse_drills(get(t+'.drl')) for t in ['PTH','NPTH']}
    expected=Counter();cad={'PTH':Counter(),'NPTH':Counter()};fill=[]
    for f in board.GetFootprints():
        for p in f.Pads():
            x,y=p.GetPosition();y=h*1000000-y
            if p.IsOnLayer(k.F_Paste):
                require(not f.IsDNP(),'paste on DNP '+f.GetReference())
                expected[f.GetReference(),x,y]+=1
            dia=p.GetDrillSize().x
            if dia:
                require(dia==p.GetDrillSize().y,'unexpected slot')
                kind='NPTH' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else 'PTH'
                cad[kind][x,y,dia]+=1
                if name=='.' and f.GetReference()=='U4' and p.GetNumber()=='61':
                    fill.append(['HOLD','U4.61',x/1e6,y/1e6,dia/1e6,'Review local epoxy fill and cap'])
    for t in board.GetTracks():
        if isinstance(t,k.PCB_VIA):
            x,y=t.GetPosition()
            cad['PTH'][x,h*1000000-y,t.GetDrillValue()]+=1
    require(gerber==expected,('stencil mismatch',list((expected-gerber).items())[:3],list((gerber-expected).items())[:3]))
    for knd in holes:
        # Excellon here is metric to 0.001 mm. At ties either adjacent micron is valid.
        pending=holes[knd].copy()
        for x,y,d in cad[knd].elements():
            candidates=[key for key in pending if pending[key] and key[2]==d and abs(key[0]-x)<=500 and abs(key[1]-y)<=500]
            require(len(candidates)==1,(knd,x,y,d,candidates))
            pending[candidates[0]]-=1
        require(not pending.total(),'extra drill hits')
    if name=='.':
        require(len(fill)==9,'U4 fill locations')
        table(out/'U4-selective-fill.csv','Status|Ref|X mm|Y mm|Drill mm|Proposal',sorted(fill))
    return dict(profile_loops=loops,paste_flashes=gerber.total(),PTH=holes['PTH'].total(),NPTH=holes['NPTH'].total())
if __name__=='__main__':
    result={x[0]:artwork(*x) for x in BOARDS}
    print(result)
    (ROOT/'cam.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
