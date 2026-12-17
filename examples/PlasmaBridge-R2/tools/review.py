"""Regenerate engineering evidence with KiCad 10 and the matching pcbnew Python."""
import csv, json, re, sys, subprocess, tempfile, zipfile
from pathlib import Path
from collections import defaultdict, Counter
import xml.etree.ElementTree as ET
from convert_position import convert_positions
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1]
BOARDS=[(".",390,370,4)]
def require(test,why):
    if not test:raise ValueError(why)
def cli(*args):
    p=subprocess.run(["kicad-cli",*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(str(args)+"\n"+p.stdout.decode(errors="replace"))
def readcsv(f):
    with f.open(encoding="utf-8-sig",newline="") as src:return list(csv.DictReader(src))
def table(f,header,body):
    with f.open("w",encoding="utf-8",newline="") as dst:
        w=csv.writer(dst,lineterminator="\n")
        w.writerow(header.split("|"));w.writerows(body)
def getfield(fp,n):return fp.GetFieldText(n) if fp.HasField(n) else ''
def refkey(ref):
    m=re.fullmatch(r'([A-Z]+)(\d+)',ref)
    return m[1],int(m[2])
def population(idx,board,review,tmp,h):
    cat={r['MPN']:r for r in readcsv(ROOT/'tools/catalog.csv')}
    positions=readcsv(tmp/'raw.csv')
    origins={r["Ref"]:r for r in positions}
    require(len(origins)==len(positions),'duplicate position')
    parts={f.GetReference():f for f in board.GetFootprints()}
    require(len(parts)==len(list(board.GetFootprints())),'duplicate reference')
    require({r for r,f in parts.items() if f.IsDNP()}==({'J7','R31','R32','R33','R34','R201','R211'} if idx==1 else set()),'DNP changed')
    detail=[];groups=defaultdict(list);cpl=[];unknown=[];fit=set()
    for r in sorted(parts,key=refkey):
        f=parts[r];value=f.GetValue();mpn=getfield(f,'MPN');fp=f.GetFPIDAsString()
        require(f.GetLayer()==k.F_Cu,r+' wrong side')
        if f.IsDNP():process="DNP"
        elif r.startswith(('FID','H','TP')):process="Tooling / chassis / test"
        elif idx==1 and r in ('T1','L1','T2','T321','T341','T361'):process="Custom magnetic"
        elif r.startswith('J') and r not in ('J8','J118','J120','J121','J122') and 'Connector_JST:' not in fp and not (idx==1 and r=='J3'):process="Interface land"
        elif f.GetAttributes() & k.FP_THROUGH_HOLE:process="THT"
        else:process="SMT"
        x,y=k.ToMM(f.GetPosition());y=h-y
        angle=round(f.GetOrientationDegrees()%360,4)
        desc=cat.get(mpn,{})
        code=desc.get('ID','')
        if process in ('SMT','THT'):require(getfield(f,'LCSC')==code,'catalog conflict '+r)
        if process in ('THT','SMT'):
            require(mpn and mpn!='Harness land',r+' no MPN')
            if r in origins:
                e=origins[r]
                require(abs(float(e['PosX'])-x)<.0001 and abs(float(e['PosY'])-y)<.0001 and e['Side'].lower() in ('front','top') and abs(float(e['Rot'])%360-angle)<.001,r+' position')
            else:require(process=='THT' and idx==1 and r in {'C35','C36',*('R'+str(j) for j in range(41,47))},'missing centroid '+r)
            if process=='THT':
                coords=[k.ToMM(p.GetPosition()) for p in f.Pads() if p.GetNumber()]
                x=sum(i for i,j in coords)/len(coords);y=h-sum(j for i,j in coords)/len(coords)
                method='lead centre estimate'
            else:method='footprint origin'
            fit.add(r);groups[value,fp,mpn,code,process].append(r)
            cpl.append([r,f'{x:.5f}',f'{y:.5f}',angle,'top'])
            if not code:unknown.append(r)
        else:
            code='';mpn='';method='excluded'
        detail.append([r,process,value,mpn,code,fp,round(x,5),round(y,5),angle,method,'HOLD'])
    rows=[[v,','.join(refs),f,c,m,len(refs),pr,'HOLD'] for (v,f,m,c,pr),refs in groups.items()]
    table(review/'BOM-HOLD.csv','Comment|Designator|Footprint|LCSC Part #|MPN|Qty|Process|Status',rows)
    table(tmp/'places.csv','Ref|PosX|PosY|Rot|Side',cpl)
    convert_positions(tmp/'places.csv',review/'CPL-HOLD.csv')
    table(review/'population.csv','Reference|Process|Value|MPN|Candidate code|Footprint|X mm|Y mm|Angle deg|Position basis|Status',detail)
    places=readcsv(review/'CPL-HOLD.csv')
    require(len(places)==len(fit) and {p['Designator'] for p in places}==fit=={i for row in readcsv(review/'BOM-HOLD.csv') for i in row['Designator'].split(',')},'CPL / BOM mismatch')
    print(idx,'population',len(detail),'placements',len(fit),'unmatched',unknown,flush=True)
    return {'footprints':len(parts),'placements':len(fit),'groups':len(groups),'unmatched':unknown,'process':dict(Counter(r[1] for r in detail))}
def netcheck(idx,board,folder,tmp):
    root=ET.parse(tmp/'nets.xml')
    ns={}
    for c in root.findall('components/comp'):
        r=c.get('ref');f=board.FindFootprintByReference(r)
        if not f:continue
        fields={e.get('name'):e.text or '' for e in c.findall('fields/field')}
        if f.HasField('MPN') and f.GetFieldText('MPN') not in ('','Harness land') and not f.IsDNP():
            for key in ['MPN','LCSC']:
                require(getfield(f,key)==fields.get(key,''),(r,key,getfield(f,key),fields.get(key,'')))
    for n in root.findall('nets/net'):
        for p in n.findall('node'):
            key=p.get('ref')+'.'+p.get('pin')
            require(key not in ns,key)
            ns[key]=n.get('name').removeprefix('/')
    for f in board.GetFootprints():
        for p in f.Pads():
            if not p.GetNumber() or not p.GetNetname():continue
            key=f.GetReference()+'.'+p.GetNumber()
            require(ns.get(key)==p.GetNetname().removeprefix('/'),(key,ns.get(key),p.GetNetname()))
    for r,spec in json.loads((folder/'additions.json').read_text()).items():
        for i,net in enumerate(spec['nets'],1):require(ns[r+'.'+str(i)]==net,(r,i))
    if idx==1:
        require(ns['U4.43']=='ADC_I' and ns['U4.40']=='ADC_V','ADC assignment')
        require(ns['U8.2']==ns['J4.3']=='EXT_EN' and ns['U8.4']=='PERMIT','enable receiver')
    return ns
def review_board(idx):
    name,w,h,layers=BOARDS[idx-1]
    folder=ROOT/name
    pcb,=folder.glob('*.kicad_pcb');sch=pcb.with_suffix('.kicad_sch')
    review=folder/'review';review.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);fab=tmp/'cam';fab.mkdir()
        cli('sch','erc','--exit-code-violations','-o',review/'erc.rpt',sch)
        cli('pcb','drc','--schematic-parity','--refill-zones','--exit-code-violations','-o',review/'drc.rpt',pcb)
        cli('sch','export','netlist','--format','kicadxml','-o',tmp/'nets.xml',sch)
        cli('pcb','export','pos','--exclude-dnp','--format','csv','--units','mm','--use-drill-file-origin','-o',tmp/'raw.csv',pcb)
        b=k.LoadBoard(str(pcb))
        require(b.GetCopperLayerCount()==layers and all(z.IsFilled() for z in b.Zones()),'layers or fills')
        box=b.GetBoardEdgesBoundingBox()
        require(abs(k.ToMM(box.GetWidth())-w)<.2 and abs(k.ToMM(box.GetHeight())-h)<.2,'outline')
        ns=netcheck(idx,b,folder,tmp)
        result=population(idx,b,review,tmp,h)
        result['schematic_pins']=len(ns)
        table(review/'pins.csv','Pin|Net',sorted(ns.items()))
        stack='F.Cu,'+('In1.Cu,In2.Cu,' if layers==4 else '')+'B.Cu,F.Paste,B.Paste,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'
        cli('pcb','export','gerbers','--layers',stack,'--use-drill-file-origin','--subtract-soldermask','--precision','6','--no-protel-ext','--check-zones','-o',str(fab)+'/',pcb)
        cli('pcb','export','drill','--format','excellon','--drill-origin','plot','--excellon-separate-th','--excellon-units','mm','-o',str(fab)+'/',pcb)
        gerbers=list(fab.glob('*.gbr'));drills=list(fab.glob('*.drl'))
        require(len(gerbers)==layers+7 and len(drills)==2 and all('M02*' in g.read_text(encoding='utf8') for g in gerbers),'CAM file set')
        for side in 'FB':
            paste=next(fab.glob('*-'+side+'_Paste.gbr')).read_text(encoding='utf8')
            flashes=len(re.findall(r'D03\*',paste))
            result[side+'_paste_flashes']=flashes
            require((flashes>0)==(side=='F'),'paste side')
            if idx==1 and side=='F':require(flashes==865,('paste count',flashes))
        with zipfile.ZipFile(review/'CAM-HOLD.zip','w',zipfile.ZIP_DEFLATED) as z:
            for path in sorted(fab.iterdir()):z.write(path,path.name)
        cli('sch','export','pdf','-o',review/'schematic.pdf',sch)
        (review/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
        print(name,result)
if __name__=='__main__':
    for idx in map(int,sys.argv[1:] or [1]): review_board(idx)
