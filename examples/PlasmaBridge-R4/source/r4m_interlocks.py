"""Read the Backplane project afresh. Failure-injection observer, no output state or device APIs."""
from dataclasses import dataclass,replace
from hashlib import sha256
from itertools import combinations
import json
from math import isfinite
from pathlib import Path
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from parts import ROOT,DNP,rows,save,require,index
from protect_host import PORTS
from r4m_energy import OUT,verify

BOARD=ROOT/'R4M'
EXTRA={
    'J9':('AUX1','auxiliary','Loss of guard rail'),
    'J10':('AUX2','auxiliary','Loss of isolated supply'),
    'J11':('AUX3','auxiliary','Loss of coil supply'),
    'J12':('AUX_RET','auxiliary','Shared auxiliary return failure'),
    'J8':('FB_I DGND FB_V','controller','Control feedback cannot supply independent protection'),
    'J106':('PILOT_SEND','primary','Short can mimic pilot continuity'),
    'J107':('PILOT_IN','primary','Short can mimic pilot continuity'),
    'J110':('SOURCE_OK','primary','Stuck contact can mask source loss'),
    'J101':('OUT_P','secondary','Upstream measurement only'),
    'J102':('OUT_P','secondary','Upstream measurement only'),
    'J103':('SEC_GND','secondary','Shared reference'),
    'J104':('S_5V','secondary','Common sensing supply'),
    'J105':('SEC_GND','secondary','Common sensing return')}
LOOPS={
 'J118':'Separate current, cooling and monitor feedback',
 'J120':'Supervised stop channels and edge-qualified arm distinct from reset',
 'J121':'Force-guided contact feedback and independent current decay, including D101',
 'J122':'Independent head temperature and flow instruments with line supervision'}


def audit(out,work,board=BOARD):
    revision=board.name
    require(revision in ('R4M','R4Q'),'Unsupported project')
    q=revision=='R4Q'
    basename='PlasmaBridge_'+revision+'.kicad_'
    config=json.loads((board/'.backplane.json').read_text())
    require(config==dict(project=basename+'pro',schematic=basename+'sch',
            pcb=basename+'pcb',drc='review/drc.json',erc='review/erc.json'),'Project changed')
    hashes=json.loads((board/'review/summary.json').read_text())['sha256']
    for k in ('project','schematic','pcb'):
        p=config[k]
        require(sha256((board/p).read_bytes()).hexdigest()==hashes[p],p)
    net=work/'net.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',net,
                    board/config['schematic']],check=True)
    xml=ET.parse(net)
    nodes={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('nets/net') for p in n}
    require(len(nodes)==(1074 if q else 1066) and {c.get('ref') for c in xml.findall('components/comp')
         if c.find('property[@name="dnp"]') is not None}==DNP,'Electrical configuration')
    require({k for k,v in nodes.items() if v=='/LOAD_P'}==
            {('J124','1'),('J5','1'),('D207','1'),('D208','1')}|
            ({('R159','1'),('R160','1'),('R161','1')} if q else set()),'Load boundary changed')
    raw=work/'all.csv'
    subprocess.run(['kicad-cli','pcb','export','pos','--units','mm','--format','csv','--use-drill-file-origin',
          '--exclude-dnp','--variant','RFQ-HOLD','-o',raw,board/config['pcb']],check=True)
    default=ROOT/'source/kistack/convert_position.py'
    tool=Path(os.environ.get('KISTACK_CONVERTER',default)).resolve()
    require(tool.read_bytes()==default.read_bytes(),'Unreviewed converter revision')
    subprocess.run([sys.executable,'-B',tool,raw,work/'parts.csv'],check=True)
    positions=index(rows(work/'parts.csv'),'Designator')
    smt=index(rows(board/'review'/(revision+'-placement-review.csv')),'Ref')
    require(len(smt)==(308 if q else 305) and not (DNP & positions.keys()),'Placement scope')
    for ref,x in smt.items():
        v=positions[ref]
        require(x['layer']==v['Layer'] and all(float(x[a])==float(v[b]) for a,b in
               [('X_mm','Mid X'),('Y_from_bottom_mm','Mid Y'),('angle','Rotation')]),ref)
    pins=[]
    for ref,(names,domain,exposure) in {**PORTS,**EXTRA}.items():
        for i,name in enumerate(names.split(),1):
            require(nodes[(ref,str(i))]=='/'+name,ref+str(i))
            pins.append(dict(ref=ref,pin=i,net=name,domain=domain,risk=exposure,
                       independent_check=LOOPS.get(ref,'Separate feed status and terminal measurement'),
                       status='UNVERIFIED'))
    save(out/'interfaces.csv',pins)
    return len(pins)


@dataclass(frozen=True)
class Reading:
    out:float=0.
    store:float=0.
    downstream:float=0.
    amps:float=0.
    valid:bool=True
    isolated:bool=True
    discharged:bool=True
    # No implicit freshness. Both acquisition records must name their own source
    # and advance independently of the observer tick.
    channel:str=''
    sequence:int=-1
    sample_tick:int=-1


SUPERVISION={
 'main':'J1 J2', 'shot':'J201 J202','aux1':'J9','aux2':'J10','aux3':'J11','aux_return':'J12',
 'measurement_power':'J104','control_feedback':'J8','heartbeat':'controller timeout',
 'communications':'lost link','pilot':'J106 J107','source_feedback':'J110','current':'J118.2/3',
 'cooling':'J118.4/5','module':'J118.6','stop':'J120.2','coil_release':'J121 D101',
 'temperature':'J122.4/5','flow':'J122.6/7','head_return':'J122.2',
 'contact_a':'weld A','contact_b':'weld B','dump_a':'open A','dump_b':'open B',
 'door':'enclosure','common_supply':'both observers','common_return':'both references',
 'independent_a':'A self-test','independent_b':'B self-test'}
GOOD=dict.fromkeys(SUPERVISION,True)


class Lockout:
    """Synthetic samples only. Reset acknowledges an inhibited condition, never enables drive."""
    def __init__(self):
        self.state='LATCHED'
        self.low=0
        self.last=-1
        self.sequence={'A':-1,'B':-1}

    def observe(self,tick,a,b,signals,reset=False,arm=False):
        def quiet(x,source):
            return (type(x) is Reading and x.channel==source and
                type(x.sample_tick) is int and x.sample_tick==tick and
                type(x.sequence) is int and x.sequence==self.sequence[source]+1 and
                x.valid is True and x.isolated is True and
                x.discharged is True and all(type(v) in (int,float) and isfinite(v) and abs(v)<=bound
                for v,bound in [(x.out,.1),(x.store,.1),(x.downstream,.1),(x.amps,.01)]))
        good=(type(tick) is int and tick==self.last+1 and type(signals) is dict and
              signals.keys()==GOOD.keys() and all(v is True for v in signals.values()) and
              type(reset) is bool and arm is False and quiet(a,'A') and quiet(b,'B') and
              all(abs(getattr(a,k)-getattr(b,k))<=limit for k,limit in
                  [('out',.05),('store',.05),('downstream',.05),('amps',.005)]))
        if type(tick) is int and tick>self.last:
            self.last=tick
            for source,x in [('A',a),('B',b)]:
                if (type(x) is Reading and x.channel==source and type(x.sequence) is int and
                        x.sequence>self.sequence[source] and type(x.sample_tick) is int and x.sample_tick==tick):
                    self.sequence[source]=x.sequence
        if not good:
            self.state='LATCHED'
            self.low=0
        elif reset:
            if self.low>=2 and self.state=='LATCHED':
                self.state='ACKNOWLEDGED'
            self.low=0
        else:
            self.low+=1
            if self.state=='ACKNOWLEDGED':
                self.state='INHIBITED'
        return self.state


def replay(out):
    q=Reading()
    def exercise(**bad):
        lock=Lockout()
        def feed(i,**opts):
            # In this original fault suite the transport remains healthy.
            a=replace(opts.pop('a',q),channel='A',sequence=i,sample_tick=i)
            b=replace(opts.pop('b',q),channel='B',sequence=i,sample_tick=i)
            return lock.observe(**dict(dict(tick=i,a=a,b=b,signals=GOOD),**opts))
        require([feed(0),feed(1),feed(2,reset=True),feed(3)]==
                ['LATCHED','LATCHED','ACKNOWLEDGED','INHIBITED'],'Start lock')
        states=[feed(4,**bad),feed(5,reset=True),feed(6,reset=True),feed(7),
                feed(8,reset=True),feed(9),feed(10),feed(11,reset=True),feed(12)]
        require(states==['LATCHED']*7+['ACKNOWLEDGED','INHIBITED'],'Unsafe reset '+str(bad))
        return states
    history=[]
    def case(fault,mode,**bad):
        a=exercise(**bad)
        history.append(dict(fault=fault,mode=mode,result=a[0],held=a[2],premature=a[4],reset=a[7],
                       release=a[8],hardware='No actuation. Requires independent fault detection'))
    for key,ref in SUPERVISION.items():
        for v in (None,False,1):
            case(ref,key+'='+str(v),signals={**GOOD,key:v})
    for side in ('a','b'):
        for field in ('out','store','downstream','amps'):
            for v in (310,-1,None,float('nan'),float('inf')):
                case('meter '+side,field+'='+str(v),**{side:replace(q,**{field:v})})
        for field in ('valid','isolated','discharged'):
            case('meter '+side,field,**{side:replace(q,**{field:False})})
        case('meter '+side,'stuck zero, peer charged',**{'a' if side=='b' else 'b':Reading(store=300)})
    case('reset','arm coincident',reset=True,arm=True)
    case('reset','malformed',reset=1)
    case('watchdog','replayed tick',tick=3)
    case('telemetry','missing flags',signals={})
    save(out/'lockout.csv',history)
    # Distinguish an observed opening from a short that can simulate a healthy contact.
    wiring=[]
    for ref,diagnostic in LOOPS.items():
        nets=PORTS[ref][0].split()
        for i,net in enumerate(nets,1):
            wiring.append(dict(ref=ref,first=i,second='',nets=net,fault='open',
                   effect='Loss or ambiguous feedback',required=diagnostic,coverage='External proof required'))
        for (i,a),(j,b) in combinations(enumerate(nets,1),2):
            wiring.append(dict(ref=ref,first=i,second=j,nets=a+' / '+b,fault='short',
                 effect='Same net, no electrical change' if a==b else 'Bypass or cross-feed possible',
                 required=diagnostic,coverage='Same net' if a==b else 'External proof required'))
    save(out/'wiring.csv',wiring)
    return len(history),len(wiring)


def trial(out,work):
    print('Verified pins',audit(out,work),'Synthetic lockout and harness cases',replay(out))


if __name__=='__main__':
    verify(trial,OUT)
