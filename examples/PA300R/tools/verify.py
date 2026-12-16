"""PA300R design review, offline only. No instrument I/O or controller firmware."""
from pathlib import Path
import csv, json, itertools, sys, math, tempfile, subprocess
from collections import Counter
import xml.etree.ElementTree as ET
HOME=Path(__file__).resolve().parents[1]
BOARD=HOME/'01-Interface'
E=BOARD/'review'

def check(ok,why):
    if not ok:raise ValueError(why)

def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))

def cad(export=False,render=False):
    # Reuse the checked PA300FULL Gerber/X2 drill inspection and KiStack position converter.
    sys.path.insert(0,str(HOME.parent/'PA300FULL'/'tools'))
    import review as r, cam_check as cam
    r.ROOT=cam.ROOT=HOME
    spec=('01-Interface',100,72,4)
    r.BOARDS.append(spec)
    if export:r.review_board(len(r.BOARDS))
    sch=BOARD/'PA300R.kicad_sch'
    pcb=BOARD/'PA300R.kicad_pcb'
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        r.cli('sch','erc','--exit-code-violations','-o',tmp/'erc.txt',sch)
        r.cli('pcb','drc','--refill-zones','--schematic-parity','--exit-code-violations','-o',tmp/'drc.txt',pcb)
        r.cli('sch','export','netlist','--format','kicadxml','-o',tmp/'nets.xml',sch)
        b=r.k.LoadBoard(str(pcb))
        live=r.netcheck(4,b,BOARD,tmp)
        check(live==pin_map(),'stale pin map')
        assembled={x['Reference']:x for x in rows(E/'population.csv')}
        for f in b.GetFootprints():
            x=assembled[f.GetReference()]
            check(x['Value']==f.GetValue() and x['Footprint']==f.GetFPIDAsString(),x)
            if x['Process'] in ['THT','SMT']:
                check(x['MPN']==f.GetFieldText('MPN') and not f.IsDNP(),x)
        check(b.GetCopperLayerCount()==4 and len(list(b.Zones()))==14,'stack or ground rails')
        check(all(z.IsFilled() for z in b.Zones()),'refill all zones')
        for c in ET.parse(tmp/'nets.xml').findall('components/comp'):
            ref=c.get('ref')
            check(assembled[ref]['Value']==c.findtext('value'),ref)
    if render:
        for view,w,h,z in [('top',2048,1550,1.24),('angle',2320,1530,1.03),('back',1350,1020,1.24)]:
            args=['pcb','render','--width',w,'--height',h,'--zoom',z,'--quality','high',
                  '--background','opaque','--use-board-stackup-colors']
            if view=='back':args.extend(['--side','bottom'])
            if view=='angle':args.extend(['--rotate','-34,0,-12','--floor','--perspective',
                                         '--light-top',.66,'--light-side',.48,'--light-camera',.31])
            r.cli(*args,'-o',E/(view+'.jpg'),pcb)
    return cam.artwork(*spec)

def pin_map():
    return {r['Pin']:r['Net'] for r in rows(E/'pins.csv')}

def contract(p):
    expected={'J1':'V5 GND','J2':'REF25 VREQ IREQ GND','J3':'VPROG IPROG GND GND VMON IMON',
      'J4':'VADC GND IADC','U1':'V5 REF25 GND','U2':'VD VFB VC GND IC IFB ID V5',
      'U3':'VR VR VS GND IS IR IR V5','R21':'V5 LED','D1':'GND LED'}
    for j,ch in enumerate('VI'):
        paths=['REQ MID','MID C','C GND','D FB','FB GND','D PROG','PROG GND','MON S','S GND','R ADC']
        for i,path in enumerate(paths):
            k=1+7*j+i if i<7 else 15+3*j+i-7
            expected['R'+str(k)]=' '.join(ch+x if x!='GND' else x for x in path.split())
    for i,n in enumerate(['V5','V5','REF25','V5','V5','VS','IS'],1):expected['C'+str(i)]=n+' GND'
    want={key+'.'+str(i):v for key,ns in expected.items() for i,v in enumerate(ns.split(),1)}
    check(p==want,'pin assignment differs from contract')

def assembly():
    fit={x['Reference']:x for x in rows(E/'population.csv') if x['Process'] in ('THT','SMT')}
    codes={x['MPN']:x['ID'] for x in rows(HOME/'tools/catalog.csv')}
    bom=rows(E/'BOM-HOLD.csv')
    ids=[]
    for group in bom:
        refs=group['Designator'].split(',')
        check(int(group['Qty'])==len(refs),'BOM count')
        for ref in refs:
            x=fit[ref]
            check(group['MPN']==x['MPN'] and group['Footprint']==x['Footprint'],ref)
            check(group['LCSC Part #']==codes[x['MPN']]==x['Candidate code'] and codes[x['MPN']].startswith('C'),ref)
        ids+=refs
    places=rows(E/'CPL-HOLD.csv')
    check(Counter(ids)==Counter(x['Designator'] for x in places)==Counter(fit.keys()),'allocation')
    for loc in places:
        f=fit[loc['Designator']]
        check(loc['Layer']=='T' and all(abs(float(loc[k])-float(f[i]))<.0001 for k,i in
              [('Mid X','X mm'),('Mid Y','Y mm'),('Rotation','Angle deg')]),'placement')
    check(fit['U1']['MPN']=='REF3125AIDBZR' and all(fit[u]['MPN']=='TLV9002IDR' for u in ('U2','U3')),'IC substitution')
    return fit

def command(rs,ref,vos):
    a,b,c,d,e,f,g=rs
    return (ref*c/(a+b+c)+vos)*(1+d/e)/(1+f/g+f/1e6)

def screen():
    pins=pin_map()
    contract(pins)
    mutations=0
    for a,b in itertools.combinations([p for p in pins if p.startswith('J')],2):
        if pins[a]==pins[b]:continue
        try:contract({**pins,a:pins[b],b:pins[a]})
        except ValueError:mutations+=1
        else:raise ValueError('missed mutation')
    fit=assembly()
    def ohms(i):
        s=fit['R'+str(i)]['Value']
        return float(s.replace('k','.'))*1000 if 'k' in s else float(s)
    v=[ohms(i) for i in range(1,22)]
    check(v==[1000,560,10000,10000,10000,100,100000,10000,4700,10000,10000,10000,100,100000,
              100000,100000,100,100000,100000,100,1000],'resistors')
    check(all(fit[k]['Value']=='1n' for k in ['C6','C7']),'monitor capacitors')
    analysis={}
    for ch,rs,fs in [('V',v[:7],300),('I',v[7:14],2.5)]:
        # Screening assumptions only. Independent ±1% R, ±0.5% reference and ±3 mV input offset.
        corners=[command([x*(1+.01*z) for x,z in zip(rs,err)],2.5*(1+.005*err[7]),err[8]*.003)
                 for err in itertools.product([-1,1],repeat=9)]
        nom=command(rs,2.5,0)
        check(min(corners)>0 and max(corners)<4.75,'insufficient nominal headroom')
        # Add a hypothetical ±1% full scale transfer error in addition to card errors.
        analysis[ch]={'nominal_card_V':round(nom,6),'card_span_V':[round(min(corners),6),round(max(corners),6)],
          'corner_count':len(corners),'equivalent_limit':nom*fs/5,
          'screen_upper':(max(corners)/5+.01)*fs}
    V,I=[analysis[ch]['equivalent_limit'] for ch in 'VI']
    worst=math.prod(analysis[ch]['screen_upper'] for ch in 'VI')
    check(worst<300,'review command range')
    # 100 ohm source impedance, high impedance data capture. No dynamic or power-safety claims.
    R1,R2=v[14:16]
    cross=V/I
    pole=1/(2*math.pi*((R1+100)*R2/(R1+100+R2))*1e-9)
    check(.99*(R1+R2)>=100000,'monitor DC input loading')
    with (HOME/'load-study.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Case','R ohm','V needed for 300 W','A needed for 300 W','Source nameplate only covers point',
                    'Ideal R0 V','Ideal R0 A','Ideal R0 W','Limiting mode'])
        for model,R in [('Legacy synthetic',34),('KSC Figure 6',68),('Maximum nominal product',cross),
                        ('KSC Figure 6',270),('Legacy synthetic',300),('Legacy synthetic',375)]:
            vr=math.sqrt(300*R);ir=vr/R;vol=min(V,I*R);cur=vol/R
            w.writerow([model,round(R,3),round(vr,3),round(ir,4),vr<=300 and ir<=2.5,round(vol,3),
                        round(cur,4),round(vol*cur,3),'CC' if R<cross else 'CV' if R>cross else 'crossover'])
    # Negative control: a missing feedback connection can saturate an output.
    # Never give these two command channels independent safety credit.
    fault=300*I
    check(fault>300,'lost fault example')
    return {'release':'HOLD','operating_load':'no hardware, resistive calculations only','pins':len(pins),
            'distinct_connector_swaps_rejected':mutations,'candidate_placements':len(fit),
            'catalog_numbers':len({x['Candidate code'] for x in fit.values()}),'limit_model':analysis,
            'nominal_product_W':round(V*I,3),'assumed_corner_product_W':round(worst,3),
            'voltage_request_stuck_full_scale_W':round(fault,3),
            'monitor_DC_load_nominal_ohm':R1+R2,'monitor_pole_Hz':round(pole,2),
            'monitor_fraction':round(R2/(100+R1+R2),7),'spark_stage_present':False,
            'live_interface_qualified':False}

if __name__=='__main__':
    if '--model-only' in sys.argv:print(json.dumps(screen(),indent=2))
    else:
        result={'CAM':cad('--export' in sys.argv,'--views' in sys.argv),**screen()}
        data=json.dumps(result,indent=2)+'\n'
        (HOME/'checks.json').write_text(data,encoding='utf8',newline='\n')
        print(data)
