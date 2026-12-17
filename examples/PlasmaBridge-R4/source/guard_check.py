"""R4G electrical, manufacturing and supply review. Temporary CAM never leaves the work directory."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew as k
from parts import ROOT, require, population, rows, save, DNP, index
from guard_board import NAME,OLD,DEST,CHANGED,NEW,SUBS,NEW_NETS,ROUTES,rules
from inspect_r4 import check_report, BARRIERS
from fit_variant import KEEP, ACTIVE
from fit_review import plot,flashes,check_paste,PASTE
from kistack.convert_position import convert_positions
import guard_logic
import cam_review
import purchase

OUT=DEST/'review'
PCB=DEST/(NAME+'.kicad_pcb')
SCH=DEST/(NAME+'.kicad_sch')
CHECKS=('erc','drc','drc-refill')


def native(work,out,pcb=PCB,sheet=SCH):
    for mode in CHECKS:
        sch=mode=='erc'
        path=out/(mode+'.json')
        flags=[] if sch else ['--schematic-parity']
        if mode.endswith('refill'):
            flags.append('--refill-zones')
        source=sheet if sch else pcb
        subprocess.run(['kicad-cli','sch' if sch else 'pcb',mode[:3],source,
                        '--format','json','--severity-all','--exit-code-violations',*flags,'-o',path],
                       cwd=source.parent,check=True)
        check_report(json.loads(path.read_text()),source.name)


def contract(work):
    def net(file):
        tmp=work/(file.stem+'.xml')
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',tmp,file],check=True)
        xml=ET.parse(tmp)
        return {(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('nets/net') for p in n}
    old,new=net(ROOT/(OLD+'.kicad_sch')),net(SCH)
    expected=dict(old)
    for r,changes in CHANGED.items():
        for pin,n in changes.items():
            expected[r,pin]='/'+n
    for r,(_,_,_,pins) in NEW.items():
        for i,n in enumerate(pins.split(),1):
            expected[r,str(i)]='/'+n if n!='-' else f'unconnected-({r}-NC-Pad{i})'
    require(new==expected,'Unexpected schematic ECO')
    for r,names in BARRIERS.items():
        require(all(new[r,str(i)]=='/'+n for i,n in enumerate(names.split(),1)),'Inhibit altered '+r)
    return new


def track(t):
    via=isinstance(t,k.PCB_VIA)
    return (t.GetNetname(), 'via' if via else t.GetLayerName()[0],
            tuple(round(v/1e6,5) for v in (*cam_review.pt(t.GetStart()),*cam_review.pt(t.GetEnd()))),
            (t.GetWidth(k.F_Cu) if via else t.GetWidth())/1e6,t.GetDrillValue()/1e6 if via else 0.)


def layout(board,nets,out):
    baseline=k.LoadBoard(str(ROOT/(OLD+'.kicad_pcb')))
    before=Counter(track(t) for t in baseline.GetTracks())
    after=Counter(track(t) for t in board.GetTracks())
    removed,added=before-after,after-before
    require(removed==Counter({t:n for t,n in before.items() if t[0] in ('/READY','/EN_LATCH','/SRC_LATCH')})
            and removed.total()==36,'Unexpected removed copper')
    desired=Counter()
    for n,layer,data in json.loads(ROUTES.read_text()):
        via=layer=='via'
        desired['/'+n,layer,tuple(data*2 if via else data),.85 if via else
                .32 if n in ('VHOT','PRI_GND') else .24,.4 if via else 0]+=1
    require(added==desired and all(n==1 for n in after.values()),'Unreviewed or repeated track')
    fps={f.GetReference():f for f in board.GetFootprints()}
    original={f.GetReference():f for f in baseline.GetFootprints()}
    require(len(fps)==len(board.GetFootprints())==392 and fps.keys()==original.keys()|NEW.keys(),'Footprint set')
    for ref,f in fps.items():
        ref0=NEW[ref][0] if ref in NEW else ref
        old=original[ref0]
        expected=NEW[ref][1] if ref in NEW else k.ToMM(old.GetPosition())
        require(f.GetFPIDAsString()==old.GetFPIDAsString() and k.ToMM(f.GetPosition())==expected and
                f.GetOrientationDegrees()==old.GetOrientationDegrees(),'Footprint moved '+ref)
        for pad in f.Pads():
            if pad.GetNumber():
                require(pad.GetNetname()==nets.get((ref,pad.GetNumber()),''),'Pad mismatch '+ref+pad.GetNumber())
    require({r for r,f in fps.items() if f.IsDNP()}==DNP,'PCB inhibit set')
    require({r for r,f in fps.items() if not f.GetDNPForVariant('FIT-HOLD')}==KEEP|{'FID1','FID2','FID3'},
            'Fit population drift')
    def zones(b):
        return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),z.Outline().Format()) for z in b.Zones())
    require(zones(board)==zones(baseline),'Zone boundary changed')
    require(PCB.with_suffix('.kicad_dru').read_text()==rules((ROOT/(OLD+'.kicad_dru')).read_text()),'Rule drift')
    results=[]
    for node in ('READY','READY_B','SENSE_B_OK','QUAL_A','QUAL_B','EN_LATCH','SRC_LATCH',
                 'P_A','P_B','P_LOOP','P_GOOD','P_RAIL','EXT_OK','STOP_OK','VHOT','PRI_GND'):
        segments=[(layer,xy) for n,layer,xy,w,d in added.elements() if n=='/'+node]
        length=sum(math.dist(p[:2],p[2:]) for l,p in segments)
        results.append(dict(net=node,length_added_mm=round(length,3),
                       tracks=sum(l!='via' for l,p in segments),vias=sum(l=='via' for l,p in segments)))
    save(out/'trace-changes.csv',results)
    return dict(added_tracks=sum(r['tracks'] for r in results),added_vias=sum(r['vias'] for r in results),
                removed_items=removed.total(),changed_existing_pins=sum(map(len,CHANGED.values())),
                new_parts=len(NEW),unchanged_footprint_locations=len(original))


def ipcrecords(text):
    """Read only KiCad 10 CUST 0 records. Keep repeated pads and expand long names."""
    lines=text.splitlines()
    require('P  UNITS CUST 0' in text and lines[-1].strip()=='999','Unexpected IPC-D-356 export')
    names={l[8:13]:l[14:].strip() for l in lines if l.startswith('P  NNAME')}
    hits=Counter()
    for line in lines:
        if line.startswith(('P  ','999')):
            continue
        require(line[:3] in ('317','327','367'),'Unsupported IPC record')
        name=line[3:17].strip()
        name=names.get(name,name)
        ref=line[20:26].strip()
        pin=line[27:31].strip()
        m=re.search(r'A(\d\d)X([+-]\d+)Y([+-]\d+)',line)
        require(m and m[1] in ('00','01'),'IPC access code')
        hits[ref,pin,name,int(m[2]),int(m[3]),line[:3]]+=1
    return hits


def ipc(board,text,out):
    seen=ipcrecords(text)
    def units(v):return round(v/2540)
    def point(pos):return (units(pos.x),units(370000000-pos.y))
    expected=Counter()
    for t in board.GetTracks():
        if isinstance(t,k.PCB_VIA):
            expected['VIA','',t.GetNetname(),*point(t.GetPosition()),'317']+=1
    for f in board.GetFootprints():
        for p in f.Pads():
            if not p.IsOnLayer(k.F_Cu):
                continue
            tag='367' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else '317' if p.GetDrillSize().x else '327'
            expected[f.GetReference(),p.GetNumber(),p.GetNetname() or 'N/C',*point(p.GetPosition()),tag]+=1
    require(seen==expected,f'IPC mismatch {list((expected-seen))[:3]} vs {list((seen-expected))[:3]}')
    by_net=defaultdict(list)
    for r,p,n,x,y,tag in seen.elements():
        if r!='VIA' and n.startswith('/'):
            by_net[n].append((r,p,x,y,tag))
    sites=[]
    for name,group in sorted(by_net.items()):
        points=sorted(set((x,y) for r,p,x,y,t in group))
        pair=max(((v,u) for v in points for u in points),key=lambda x:math.dist(*x))
        def label(point):
            return ' '.join(sorted(r+'.'+p for r,p,x,y,t in group if (x,y)==point))
        sites.append(dict(net=name,land_centers=len(points),first=label(pair[0]),second=label(pair[1]),
            spacing_mm=round(math.dist(*pair)*.00254,3),
            review='Single site' if len(points)==1 else 'Bare-board pair only',status='HOLD'))
    save(out/'bare-board-access.csv',sites)
    return dict(matched_records=seen.total(),named_nets=len(sites),
                single_site=sum(r['land_centers']==1 for r in sites))


def ledger(work,out,pcb=PCB,sheet=SCH,added=None,moved=None,fields=None,extra=None,rev='R4G',retired=()):
    changes={**NEW,**(added or {})}
    subs={**SUBS,**(fields or {})}
    extra=extra or {}
    label=rev[-1]+'-'
    count=len(added or {})
    pop=population()
    for r,(src,(x,y),_,_) in changes.items():
        pop[r]={**pop[src],'Reference':r,'X mm':str(x),'Y mm':str(370-y)}
    for r,(x,y) in (moved or {}).items():
        pop[r].update({'X mm':str(x),'Y mm':str(370-y)})
    smt_added=sum(pop[r]['Process']=='SMT' for r in (added or {}))
    cfg={'pcb':str(pcb),'schematic':str(sheet)}
    active,pins=purchase.native(cfg,work,pop,promoted={'R367','D1','D2'})
    actual=index(rows(work/'bombase.csv'))
    for ref,p in pop.items():
        if p['Process'] not in ACTIVE:
            continue
        r=actual[ref]
        values={'MPN':p['MPN'],'LCSC':p['Candidate code'],'Value':p['Value'],'Footprint':p['Footprint']}
        values.update(subs.get(ref,{}))
        require(all(r[k]==v for k,v in values.items()),'BOM drift '+ref)
    convert_positions(work/'posquote.csv',work/'positions.csv')
    pos=index(rows(work/'positions.csv'),'Designator')
    placement=[]
    groups=defaultdict(list)
    def natural(name):
        return re.match('[A-Z]+',name)[0],int(re.search(r'\d+',name)[0])
    archive=index(rows(ROOT/'review/purchase/quote-bom-HOLD.csv'),'MPN')
    for old in retired:
        require(old in archive and all(v['MPN']!=old for v in active.values()),'Active retired part '+old)
        del archive[old]
    sources={'RT0805BRD0768KL':'https://www.digikey.com/en/products/detail/yageo/RT0805BRD0768KL/1076014',
             'RT0805BRD0714K7L':'https://www.digikey.com/en/products/detail/yageo/RT0805BRD0714K7L/1075606'}
    for pn,(maker,code,link,review) in extra.items():
        require(pn not in archive,'Unexpected duplicate '+pn)
        archive[pn]={'Manufacturer':maker,'LCSC Part #':code,'Reference_link':link,'Review':review}
    for ref in sorted(active,key=natural):
        p=pop[ref]
        q=active[ref]
        pn=q['MPN']
        require(pn in archive or pn in sources,'Unreviewed identifier '+pn)
        maker=q['Manufacturer'] or archive[pn]['Manufacturer']
        if pn in archive:
            require(maker==archive[pn]['Manufacturer'] and q['LCSC']==archive[pn]['LCSC Part #'],
                    'Manufacturer or code mismatch '+ref)
        key=(p['Process'],maker,pn,q['LCSC'])
        groups[key].append(ref)
        if p['Process']=='SMT':
            c=pos[ref]
            require(c['Layer']=='T' and abs(float(c['Mid X'])-float(p['X mm']))<1e-5 and
                    abs(float(c['Mid Y'])-float(p['Y mm']))<1e-5 and
                    abs(math.remainder(float(c['Rotation'])-float(p['Angle deg']),360))<1e-5,ref+' position')
            placement.append(dict(Ref=ref,MPN=q['MPN'],Footprint=q['Footprint'],X_mm=c['Mid X'],
                    Y_from_bottom_mm=c['Mid Y'],angle=c['Rotation'],layer=c['Layer'],status=rev+' RFQ ONLY - HOLD'))
    require(len(placement)==301+smt_added and len(active)==328+count,rev+' fit count')
    save(out/f'{rev}-placement-review.csv',placement)
    basket=[]
    forms=[]
    for_review=[]
    for (process,maker,part,code),refs in groups.items():
        qty=len(refs)*(2 if process=='Magnetic subassembly' else 1)
        require(part and not part.startswith('HOLD'),'No MPN for '+str(refs))
        old=archive.get(part,{})
        link=sources.get(part,old.get('Reference_link',''))
        note=old.get('Review','') or 'Confirm manufacturer, grade, reel and latest stock'
        if part in sources:
            note='Direct quote for 0.1% 25 ppm/K divider. No alternate assigned'
        if part=='RP2350A':
            note='Confirm A4 stepping or submit errata disposition and lot evidence. No substitution'
        if part=='0805W8F1001T5E':
            note='Includes the revised R205. Recheck drive current and startup low'
        if part=='RT0805BRD0722KL':
            note='Verify T361 behavior before approving 22k in '+rev
        forms.append(dict(ID=label+refs[0],Description=maker+' '+part,Need=qty*5,Unit='piece',Review=note,
                     Supplier='',Quote_ID='',Quoted_quantity='',Unit_USD='',One_time_USD='',
                     Lead_days='',Valid_until='',Status='HOLD'))
        stock=old.get('Observed_stock','')
        check='Recheck' if not stock or int(stock)<qty*5 or part=='RP2350A' else 'Prior observation only'
        if check=='Recheck':
            for_review.append(dict(Refs=','.join(refs),MPN=part,Need=qty*5,Archived_count=stock,
                                   Review=note,Source=link,Status='HOLD'))
        basket.append(dict(Reference=','.join(refs),MPN=part,**{'LCSC Part #':code},Maker=maker,
                Qty=qty,Need_five=qty*5,Process=process,Source=link,Review=check,Status='RFQ ONLY - HOLD'))
    require(len(index(basket,'MPN'))==96+len(extra)-len(retired) and sum(r['Need_five'] for r in basket)==1665+count*5,'Recheck order scope')
    save(out/f'{rev}-partfinder-HOLD.csv',basket)
    save(out/'priority-queries.csv',for_review)
    for service in rows(ROOT/'review/purchase/vendor-response.csv')[95:]:
        forms.append({**service,'ID':label+service['ID']})
    require(len(index(forms,'ID'))==107+len(extra)-len(retired),'Missing service or inquiry')
    save(out/'vendor-response.csv',forms)
    save(out/'change-list.csv',[dict(Reference=r,Source=changes[r][0] if r in changes else 'Field change',
            Value=actual[r]['Value'],MPN=actual[r]['MPN'],Listing=actual[r]['LCSC'],Status='HOLD')
            for r in sorted(changes.keys()|subs.keys(),key=natural)])
    return pop,dict(placements=len(placement),active=len(active),nodes=pins,
                    RFQ_groups=len(groups),priority_queries=len(for_review),five_units=sum(r['Need_five'] for r in basket),
                    groups_without_code=sum(not r['LCSC Part #'] for r in basket))


def fit_stencil(work,pcb=PCB,total=905):
    board=k.LoadBoard(str(pcb))
    all_paste=plot(pcb,work/'fit-native',PASTE)
    full=flashes(all_paste['F.Paste'])
    require(full.total()==total and not flashes(all_paste['B.Paste']),'Revisit native FIT-HOLD behavior')
    expected=Counter()
    for f in board.GetFootprints():
        for p in f.Pads():
            if f.GetReference() in KEEP:
                if p.IsOnLayer(k.F_Paste):
                    expected[f.GetReference(),cam_review.pt(p.GetPosition())]+=1
            elif p.IsOnLayer(k.F_Paste):
                layers=p.GetLayerSet()
                layers.RemoveLayer(k.F_Paste)
                p.SetLayerSet(layers)
    scratch=work/pcb.name
    k.SaveBoard(str(scratch),board)
    selected=plot(scratch,work/'fit-limited',PASTE)
    counts=check_paste(full,flashes(selected['F.Paste']),expected)
    require(not flashes(selected['B.Paste']) and counts.total()==126,'FIT-HOLD paste drift')
    return dict(native=full.total(),selected=counts.total(),unwanted=full.total()-counts.total())


def inspection(board,out):
    sites=[]
    for ref in sorted(BARRIERS):
        f=board.FindFootprintByReference(ref)
        require(f.IsDNP() and f.GetDNPForVariant('RFQ-HOLD') and f.GetDNPForVariant('FIT-HOLD'),ref+' inhibit')
        for p in sorted(f.Pads(),key=lambda p:p.GetNumber()):
            x,y=k.ToMM(p.GetPosition())
            require(not p.IsOnLayer(k.F_Paste) and not p.IsOnLayer(k.B_Paste),ref+' paste')
            sites.append(dict(Ref=ref,Pad=p.GetNumber(),Net=p.GetNetname(),X_mm=x,Y_from_top_mm=y,
                Requirement='No paste, no component, no bridge',Sample='',Image='',Reviewer='',Status='OPEN'))
    require(len(sites)==14,'Inhibit pads')
    save(out/'inhibit-inspection.csv',sites)


def checks(work,out):
    board=k.LoadBoard(str(PCB))
    nets=contract(work)
    summary={'status':'ENGINEERING HOLD','input_sha256':{p.name:sha256(p.read_bytes()).hexdigest()
            for p in [PCB,SCH,PCB.with_suffix('.kicad_dru'),PCB.with_suffix('.kicad_pro'),ROUTES]},
            'guard_pins':guard_logic.pin_contract(nets),'layout':layout(board,nets,out),
            'logic':guard_logic.logic(out),'rail':guard_logic.rail(out)}
    pop,summary['population']=ledger(work,out)
    subprocess.run(['kicad-cli','pcb','export','ipcd356','-o',work/'audit.ipc',PCB],check=True)
    summary['ipc']=ipc(board,(work/'audit.ipc').read_text(),out)
    summary['cam']=cam_review.audit(str(PCB),work,out,pop)
    summary['fit_paste']=fit_stencil(work)
    inspection(board,out)
    base=json.loads((ROOT/'review/purchase/summary.json').read_text())['cam']
    for key in ('cutouts','windings','front_mask'):
        require(summary['cam'][key]==base[key],'R4 CAM changed '+key)
    require(rows(out/'selective-fill.csv')==rows(ROOT/'review/purchase/selective-fill.csv'),'U4 bore locations')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary['population'],summary['ipc'],summary['layout'])


def verify(folder,base=OUT):
    for path in folder.iterdir():
        saved=base/path.name
        if path.stem in CHECKS:
            def stable(p):
                obj=json.loads(p.read_text())
                obj.pop('date',None)
                return obj
            require(stable(saved)==stable(path),'Stale check '+path.name)
        else:
            require(path.read_bytes()==saved.read_bytes(),'Stale evidence '+path.name)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as folder:
        work=Path(folder)
        out=work/'review'
        out.mkdir()
        checks(work,out)
        native(work,out)
        if args.write:
            OUT.mkdir(exist_ok=True)
            for p in out.iterdir():
                shutil.copyfile(p,OUT/p.name)
        else:
            verify(out)
