"""Inhibited fixture record checker. No hardware interfaces and no enable state."""
from dataclasses import dataclass,replace
from itertools import product
import json
from math import isfinite
import sys
import xml.etree.ElementTree as ET
import subprocess
from damped_study import verify
from protect_board import SCH,OUT
from guard_host import COMMANDS,PINS,QUIET
from parts import require,save,rows
from legacy_s6 import exercise


@dataclass(frozen=True)
class Frame:
    seq:int
    us:int
    sample_us:int
    counter_a:int
    counter_b:int
    commands:tuple=QUIET
    test_n:int=1
    reset:bool=False
    arm:bool=False
    bank_v:float=0.
    store_v:float=0.
    port_v:float=0.
    current_a:float=0.
    source_open:bool=True
    port_open:bool=True
    dump_verified:bool=True
    rails_ok:bool=True
    channel_a:bool=True
    channel_b:bool=True
    flow_ok:bool=True
    thermal_ok:bool=True
    door_ok:bool=True
    stop_ok:bool=True
    heartbeat:bool=True
    dnp_verified:bool=True
    config_verified:bool=True


CLOCK=('seq','us','sample_us','counter_a','counter_b')
VALUES=('bank_v','store_v','port_v','current_a')
FLAGS=tuple(k for k in Frame.__annotations__ if k not in CLOCK+VALUES+('commands','test_n','reset','arm'))


def sample(i,**kw):
    return replace(Frame(i,i*50,i*50,i,i),**kw)


class Observer:
    """All thresholds are synthetic zero-output fixture checks, never touch or discharge criteria."""
    def __init__(self):
        self.last=None
        self.state='WAIT'
        self.first=''
        self.low=0
        self.ack=True

    def validate(self,f):
        if type(f) is not Frame or any(type(getattr(f,k)) is not int or not 0<=getattr(f,k)<2**63 for k in CLOCK):
            return 'metadata'
        prev=self.last
        if prev and any(getattr(f,k)<=getattr(prev,k) for k in CLOCK):
            return 'nonmonotonic data'
        self.last=f
        if prev and (any(getattr(f,k)!=getattr(prev,k)+1 for k in ('seq','counter_a','counter_b'))
                    or f.us-prev.us>100):
            return 'gap or timeout'
        if not 0<=f.us-f.sample_us<=50:
            return 'sample age'
        if type(f.commands) is not tuple or len(f.commands)!=5 or any(type(c) is not int or c!=0 for c in f.commands):
            return 'command'
        if type(f.test_n) is not int or f.test_n!=1:
            return 'test enable'
        if type(f.reset) is not bool or f.arm is not False:
            return 'operator input'
        for key in FLAGS:
            if getattr(f,key) is not True:
                return key
        for k in VALUES:
            v=getattr(f,k)
            if type(v) not in (int,float) or not -1<=v<=1 or not isfinite(v) or abs(v)>(.01 if k=='current_a' else .1):
                return k
        return ''

    def record(self,f):
        fault=self.validate(f)
        if fault:
            self.state='LATCHED'
            self.first=self.first or fault
            self.low=0
            self.ack=True
        else:
            if self.state=='LATCHED':
                if f.reset and not self.ack and self.low>=2:
                    self.state='WAIT'
                    self.first=''
            elif not f.reset:
                self.state='OBSERVING'
            self.low=0 if f.reset else self.low+1
            self.ack=f.reset
        return self.state


PORTS={
 'J118':('VHOT I_OK I_OK COOL_OK COOL_OK MON_OK','primary','Shared contacts may mask a failed monitor'),
 'J120':('VHOT STOP_OK VHOT ARM_IN','primary','A short to the supply can mimic a closed contact'),
 'J121':('COIL_N P_12V PRI_GND','primary','Coil state cannot prove contact position'),
 'J122':('H_5V H_RET H_SEND H_TEMP H_TEMP H_FLOW H_FLOW H_SENSE','head','A cross-short may bypass more than one interlock'),
 'J1':('LINK_P','primary','Stored link energy after upstream loss'),
 'J2':('PRI_GND','primary','Return potential and bonding unverified'),
 'J201':('SHOT_BUS','primary','Off-board branch protection missing'),
 'J202':('PRI_GND','primary','Shared return despite separate branch'),
 'J123':('OUT_P','secondary','Both comparators observe upstream only'),
 'J124':('LOAD_P','secondary','No proof of interruption or downstream voltage'),
 'J5':('LOAD_P','secondary','Load stored energy or external backfeed'),
 'J6':('SEC_GND','secondary','Shared return prevents galvanic separation')}


def trial(out,work,*,sheet=SCH):
    require(sys.flags.optimize==0,'S6 replay needs Python assertions enabled')
    history=exercise()
    require(history==dict(fault_cases=108,held_arm_inhibited=True,no_automatic_retry=True,
          manual_reset_qualified=True,charge_timeout=True,transfer_loss_latched=True,run_loss_latched=True,
          actuation='host only'),'Legacy S6 regression')
    xml=work/'pins.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,sheet],check=True)
    nodes={(p.get('ref'),p.get('pin')):n.get('name') for n in ET.parse(xml).findall('nets/net') for p in n}
    mapping=[]
    for ref,(names,domain,risk) in PORTS.items():
        for pin,net in enumerate(names.split(),1):
            require(nodes[ref,str(pin)]=='/'+net,'Port drift')
            connected=sorted(a+'.'+b for (a,b),v in nodes.items() if v=='/'+net and a!=ref)
            mapping.append(dict(ref=ref,pin=pin,net=net,domain=domain,other_nodes=' '.join(connected) or 'same connector only',
                               fault=risk,open_or_unknown='No permission',stuck_or_short='Independent feedback required',status='HOLD'))
    save(out/'external-pins.csv',mapping)
    gpio=[]
    for net,(pin,io) in PINS.items():
        require(nodes['U4',str(pin)]=='/'+net,'GPIO drift')
        gpio.append(dict(ref='U4',pad=pin,gpio=io,net=net,domain='DGND',
                    fixture='quiet low' if net in COMMANDS else ('high only' if net=='TEST_N' else 'calibrated zero required'),
                    on_error='LATCHED',mode='observe only'))
    save(out/'controller-io.csv',gpio)
    bad={'missing':None,'replayed':sample(1),'gap':sample(3),'negative time':sample(2,us=-1),
         'stalled clock':sample(2,us=50),'timeout':sample(2,us=151,sample_us=150),
         'future sample':sample(2,sample_us=101),'stale':sample(2,us=150,sample_us=99),
         'A frozen':sample(2,counter_a=1),'B frozen':sample(2,counter_b=1),
         'arm held':sample(2,arm=True),'unknown reset':sample(2,reset=1),'unknown test':sample(2,test_n=True),
         'invalid command':sample(2,commands=(0,0,0,0,None))}
    for cmd,en in product(product((0,1),repeat=5),(0,1)):
        if cmd!=QUIET or en!=1:
            bad[''.join(map(str,cmd))+' test_n '+str(en)]=sample(2,commands=cmd,test_n=en)
    for k in FLAGS:
        for v in (None,False,1):
            bad[k+' '+str(v)]=sample(2,**{k:v})
    for k in VALUES:
        for v in (-1,1,None,True,float('nan'),float('inf'),-float('inf')):
            bad[k+' '+str(v)]=sample(2,**{k:v})
    logs=[]
    for name,frame in bad.items():
        m=Observer()
        for x in [sample(0),sample(1),frame]:
            m.record(x)
        require(m.state=='LATCHED','Missed '+name)
        first=m.first
        after=[m.record(sample(j,reset=ack)) for j,ack in enumerate([True,True,False,True,False,False,True,True,False],4)]
        require(after==['LATCHED']*6+['WAIT','WAIT','OBSERVING'],'Reset sequence '+name)
        logs.append(dict(fault=name,cause=first,held_reset=after[1],early_edge=after[3],
                         qualified_edge=after[6],held=after[7],release=after[8]))
    save(out/'fault-replay.csv',logs)
    (out/'host.json').write_text(json.dumps({'S6':history,sheet.parent.name+'_faults':len(logs),'actuation':False,
          'status':'HOLD','fixture':'synthetic, no target'},indent=2)+'\n')
    print('108 S6 cases and',len(logs),'inhibited replay cases')


if __name__=='__main__':
    verify(trial,OUT)
