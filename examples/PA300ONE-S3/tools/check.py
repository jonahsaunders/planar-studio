"""Review S3 with KiCad's Python. Run review.py and cam_check.py first."""
import itertools, json, math, re, sys, zipfile
from collections import Counter
from pathlib import Path
import pcbnew as k
from review import ROOT, require, readcsv, table
OUT=ROOT/'review'
LEGACY=ROOT.parent/'PA300FULL'
sys.path.append(str(LEGACY/'tools'))
from system_check import step, checks

def pins(folder):
    return {r['Pin']:r['Net'] for r in readcsv(folder/'review/pins.csv')}

def compare(n):
    power=pins(LEGACY/'01-Main')
    guard=pins(LEGACY/'02-GuardMonitor')
    wanted={key:('SEC_GND' if v=='RECT_N' else v) for key,v in power.items()}
    changes={'HV_A':'OUT_P','HV_B':'OUT_P','S_RET':'SEC_GND','P_RET':'PRI_GND','P_5V':'VHOT','PERMIT':'EXT_EN'}
    logic={}
    for key,v in guard.items():
        ref,pin=key.split('.')
        a,i=re.fullmatch(r'([A-Z]+)([0-9]+)',ref).groups()
        new=a+str(int(i)+100)
        newkey=new+'.'+pin
        require(newkey not in wanted,newkey)
        wanted[newkey]=changes.get(v,v.replace('('+ref+'-','('+new+'-'))
        # Use the old port names only at the input of the existing logic model.
        raw=n[newkey]
        logic['G.'+key]={'EXT_EN':'PERMIT','VHOT':'P_5V','PRI_GND':'P_RET','SEC_GND':'S_RET'}.get(raw,raw)
    changes={'J122.3':'H_SEND','J122.8':'H_SENSE','Q102.2':'H_QA','R136.1':'H_5V','R138.1':'H_5V'}
    wanted.update(changes)
    window={'U116':'H_BELOW H_RET H_HIGH H_SENSE H_5V','U117':'H_ABOVE H_RET H_SENSE H_LOW H_5V',
        'Q103':'H_BELOW H_QB H_QA','Q104':'H_ABOVE H_RET H_QB','C123':'H_5V H_RET','C124':'H_5V H_RET',
        'R139':'H_5V H_SEND','R140':'H_SENSE H_MID','R141':'H_MID H_RET','R142':'H_5V H_HIGH',
        'R143':'H_HIGH H_LOW','R144':'H_LOW H_RET','R145':'H_BELOW H_RET','R146':'H_ABOVE H_RET'}
    for item,seq in window.items():
        for ix,net in enumerate(seq.split(),1):wanted[item+'.'+str(ix)]=net
    for i,rail in enumerate(['VHOT','BIAS','P_12V'],1):
        wanted[f'J{i+8}.1']='AUX'+str(i)
        wanted[f'C{i+50}.1']=rail
        wanted[f'C{i+50}.2']='PRI_GND'
    wanted['J12.1']='AUX_RET'
    wanted['U4.27']='SHOT_REQ'
    specs=json.loads((ROOT/'additions.json').read_text())
    for ref,spec in specs.items():
        if ref=='T2' or re.fullmatch(r'[A-Z][23][0-9]{2}',ref):
            for pin,net in enumerate(spec['nets'],1):wanted[ref+'.'+str(pin)]=net
    paths={'SHOT_REQ':'U4.27 U201.3 R205.1','P_REQ':'U201.14 R206.1','P_DIFF':'R206.2 C204.1',
        'EDGE_IN':'C204.2 D203.1 U202.2 R207.1','EDGE_OK':'U202.4 U204.1','EXT_EN':'U203.1 J108.1',
        'SOURCE_OK':'J110.1 U203.2','HW_OK':'U203.4 U204.2','FIRE_CMD':'U204.4 R208.1',
        'FIRE_LINE':'R208.2 R209.1 U205.3','DRV_OUT':'U205.5 R211.1','Q_GATE':'R211.2 R210.1 Q201.1',
        'SHOT_BUS':'J201.1 R201.1','CHG_MID':'R201.2 R202.1','P_CAP':'R202.2 R203.1 Q201.2 C201.1 D202.1 R212.1',
        'KICK':'T2.2 C201.2 D201.2','SNUB':'R212.2 C210.1','PRI_GND':'Q201.3 T2.1 D201.1 D202.2 C210.2 J202.1 U205.2 U205.4 R204.2',
        'SENSE_A':'U101.4 R107.1 D204.3 C211.1','SENSE_B':'U102.4 R114.1 D205.3 C212.1',
        'S_5V':'D204.2 D205.2','SEC_GND':'D204.1 D205.1 C211.2 C212.2'}
    for value,keys in paths.items():require(all(n[q]==value for q in keys.split()),value)
    require({x for x,v in n.items() if v=='KICK'}==set(paths['KICK'].split()),'unexpected primary path')
    require(wanted==n,('pin changes',sorted(set(wanted.items())^set(n.items()))[:10]))
    require(len(n)==970 and len({n[k] for k in ('J2.1','J12.1','J6.1','J8.2','J122.2','H1.1','H5.1')})==7,'return or pin count')
    require(n['R124.2']==n['U8.2']==n['J4.3']==n['J108.1']!=n['U8.4'],'enable request')
    require(n['J5.1']==n['J101.1']==n['J102.1'] and n['J6.1']==n['J103.1']==n['J105.1'],'bank taps')
    require(n['U115.4']==n['J118.6'] and n['U115.3']==n['U108.12'],'H contact transfer')
    return logic,dict(main=len(power),monitor=len(guard),revised_monitor_pins=len(changes),aux=151,window=36,pulse_and_sense=103,total=len(n))

def latches(p):
    count=0
    for v in itertools.product((0,1),repeat=len(checks)):
        for a,old,x,y in itertools.product((0,1),repeat=4):
            want=tuple(all(v) and (bit or (a and not old)) for bit in (x,y))
            require(step(p,v,a,old,(x,y))==(want,want),'settled interlock')
            count+=1
    good=[1]*len(checks)
    for i,name in enumerate(checks):
        bad=good.copy()
        bad[i]=0
        state=(0,0)
        old=0
        for v,a,w in [(good,0,0),(good,1,1),(bad,1,0),(good,1,0),(good,0,0),(good,1,1)]:
            state,cmd=step(p,v,a,old,state)
            require(cmd==(w,w),name)
            old=a
    return dict(settled_states=count,held_arm_sequences=len(checks))

def contacts(n):
    # Each remote dry switch has its own 1k series end resistor.
    # Compare the earlier continuity-only path with the S0 window.
    population={r['Reference']:r['Value'] for r in readcsv(OUT/'population.csv')}
    require([population['R'+str(i)] for i in range(139,147)]==['1k','2k','2k','10k','2k','10k','10k','10k'],'window values')
    # Supply-normalized, independent +/-1% resistor corners, 0..50 ohm total extra loop resistance.
    # +/-10 mV is a screening allocation for each threshold at the assumed minimum 4.5 V rail.
    windows=[]
    for a,b,c in itertools.product([.99,1.01],repeat=3):
        den=10*a+2*b+10*c
        windows.append((10*c/den,(10*c+2*b)/den))
    e=.010/4.5
    lo_min=min(x for x,y in windows)-e
    lo_max=max(x for x,y in windows)+e
    hi_min=min(y for x,y in windows)-e
    hi_max=max(y for x,y in windows)+e
    def band(count):
        return 3960/(3960+1010*(1+count)+50),4040/(4040+990*(count+1))
    vmin,vmax=band(3)
    require(0<lo_min<=lo_max<vmin<vmax<hi_min<=hi_max<band(2)[0],'window margin')
    pairs=[(3,4),(5,6),(7,8)]
    name=lambda i:n['J122.'+str(i)]
    def passes(removed,extra):
        edges=[pair for i,pair in enumerate(pairs) if i!=removed]+extra
        seen={'H_SEND'}
        for _ in edges:
            for a,b in edges:
                if {name(a),name(b)} & seen:seen.update([name(a),name(b)])
        return 'H_SENSE' in seen
    require(passes(None,[]) and not any(passes(i,[]) for i in range(3)),'nominal contact string')
    rows=[]
    for a,b in itertools.combinations(range(3,9),2):
        lost=[s for i,s in enumerate(['temperature','flow','healthy']) if passes(i,[(a,b)])]
        # After a zero-ohm bridge, every contact between its two nodes is out of circuit.
        order=['H_SEND','H_TEMP','H_FLOW','H_SENSE']
        count=3-abs(order.index(name(a))-order.index(name(b)))
        possible=sum(1 for _ in lost if band(count)[0]<=hi_max and band(count)[1]>=lo_min)
        rows.append((a,b,name(a),name(b),len(lost),' + '.join(lost),possible))
    table(OUT/'contact-shorts.csv','J122 pin A|J122 pin B|Net A|Net B|Continuity only count|Continuity only masked contact|Window count',rows)
    require(rows[4][4]==3,'review full bypass')
    require(not any(row[6] for row in rows),'short undetected')
    return dict(pairs=len(rows),open_with_short_cases=3*len(rows),continuity_only_masking_pairs=sum(row[4]>0 for row in rows),
                window_masking_pairs=sum(row[6]>0 for row in rows),healthy_range=[round(vmin,5),round(vmax,5)],
                guaranteed_band=[round(lo_max,5),round(hi_min,5)],highest_possible_threshold=round(hi_max,5),
                minimum_one_bypass=round(band(2)[0],5))

if __name__=='__main__':
    n=pins(ROOT)
    logic,pininfo=compare(n)
    report=dict(decision='HOLD',pins=pininfo,latches=latches(logic),contacts=contacts(n))
    b=k.LoadBoard(str(ROOT/'PA300ONE_S3.kicad_pcb'))
    # Finished perimeter follows the center of the Edge.Cuts pen, not its outside ink.
    points=[k.ToMM(z) for d in b.GetDrawings() if d.GetLayer()==k.Edge_Cuts for z in (d.GetStart(),d.GetEnd())]
    w,h=[max(col)-min(col) for col in zip(*points)]
    assert w*h<=148830 and abs(w-390)<.01 and abs(h-350)<.01
    fe=readcsv(ROOT/'fences.csv')
    assert len(fe)==182
    spans=readcsv(ROOT/'edge-map.csv')
    assert len(spans)==6 and len([d for d in b.GetDrawings() if d.GetLayer()==k.User_1])==6
    for x in spans:
        rail=x['Rail'];y=350-float(x['Y mm']);a,c=float(x['X1 mm']),float(x['X2 mm'])
        for layer in [k.F_Cu,k.B_Cu]:
            assert any(t.GetLayer()==layer and t.GetNetname()=='/'+rail and not isinstance(t,k.PCB_VIA) and abs(k.ToMM(t.GetWidth())-3.4)<.01 and k.ToMM(t.GetStart().x)==a and k.ToMM(t.GetEnd().x)==c and abs(k.ToMM(t.GetStart().y)-y)<1.71 for t in b.GetTracks())
        for layer in [k.F_Mask,k.B_Mask]:
            assert any(d.GetLayer()==layer and k.ToMM(d.GetStart().x)==a and k.ToMM(d.GetEnd().x)==c and abs(k.ToMM(d.GetStart().y)-y)<1.56 for d in b.GetDrawings())
    p2=pins(ROOT.parent/'PA300ONE-S2')
    rows=[]
    for key in sorted(p2.keys()|n.keys()):
        action='unchanged'
        if key.startswith('PS'):
            assert key not in n
            action='removed module'
        elif key not in p2:
            action='new flyback'
        else:require(p2[key]==n[key],key)
        rows.append([key,p2.get(key,''),n.get(key,''),action])
    table(OUT/'pin-change.csv','Pin|S2|S3|Disposition',rows)
    report['pin_changes']=dict(Counter(r[-1] for r in rows))
    assert report['pin_changes']=={'unchanged':829,'removed module':18,'new flyback':141}
    report['geometry']=dict(width_mm=w,height_mm=h,area_mm2=w*h,reduction_percent=100*(1-w*h/198440),fence_vias=len(fe),spans=len(spans))
    print(report)
    (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
