"""Host-only monitor for recorded inhibited-controller samples. No GPIO, firmware or power states."""
import argparse
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from guard_board import DEST
from parts import save,require

COMMANDS=('P_AH','P_AL','P_BH','P_BL','SHOT_REQ')
QUIET=(0,)*5
PINS={'P_AH':(4,2),'P_AL':(5,3),'P_BH':(7,4),'P_BL':(8,5),
      'SHOT_REQ':(27,16),'TEST_N':(9,6),'ADC_V':(40,26),'ADC_I':(43,29)}
OUT=DEST/'review'


@dataclass(frozen=True)
class Frame:
    sequence: int
    commands: tuple=QUIET
    test_n: int=1
    rail_ok: bool=True
    voltage_valid: bool=True
    current_valid: bool=True
    config_verified: bool=True
    acknowledge: bool=False


class Observer:
    """There is deliberately no enable transition. Validity flags come from a test fixture."""
    def __init__(self):
        self.state='WAIT'
        self.last=None
        self.cause=''

    def record(self,f):
        fresh=(f is not None and type(f.sequence) is int and f.sequence>=0 and
               (self.last is None or f.sequence==self.last+1))
        if f is not None and type(f.sequence) is int and f.sequence>=0:
            # Never allow a replayed or skipped frame to move a trusted counter backwards.
            if self.last is None or f.sequence>self.last:
                self.last=f.sequence
        cause=''
        if not fresh:
            cause='missing or nonconsecutive sample'
        elif type(f.commands) is not tuple or len(f.commands)!=5 or any(type(b) is not int or b!=0 for b in f.commands):
            cause='command active or unknown'
        elif type(f.test_n) is not int or f.test_n!=1:
            cause='test buffer enabled or unknown'
        elif not all(x is True for x in (f.rail_ok,f.voltage_valid,f.current_valid,f.config_verified)):
            cause='invalid observation'
        elif type(f.acknowledge) is not bool:
            cause='invalid acknowledgement'
        if cause:
            if not self.cause:
                self.cause=cause
            self.state='LATCHED'
        elif self.state=='LATCHED':
            if f.acknowledge:
                self.state='WAIT'
                self.cause=''
        elif not f.acknowledge:
            self.state='OBSERVING'
        return self.state


def replay(out):
    evidence=[]
    for command in product((0,1),repeat=5):
        for test_n in (0,1):
            m=Observer()
            state=m.record(Frame(0,command,test_n))
            require((state=='OBSERVING')==(command==QUIET and test_n==1),'Startup mask')
            evidence.append(dict(pattern=''.join(map(str,command)),test_n=test_n,state=state,reason=m.cause))
    save(out/'host-startup.csv',evidence)
    faults={'missing':None,'stale':Frame(1),'gap':Frame(3),'test pressed':Frame(2,test_n=0),
            'unknown command':Frame(2,commands=(0,None,0,0,0)),
            'voltage':Frame(2,voltage_valid=False),'current':Frame(2,current_valid=False),
            'rail':Frame(2,rail_ok=False),'config':Frame(2,config_verified=False)}
    for i,key in enumerate(COMMANDS):
        faults[key]=Frame(2,commands=tuple(int(j==i) for j in range(5)))
    logs=[]
    for k,bad in faults.items():
        m=Observer()
        for f in (Frame(0),Frame(1),bad):
            m.record(f)
        require(m.state=='LATCHED','Missed fault '+k)
        reason=m.cause
        start=m.last+1
        actions=(Frame(start),Frame(start+1,rail_ok=False,acknowledge=True),
                 Frame(start+2,acknowledge=True),Frame(start+3,acknowledge=True),Frame(start+4))
        trace=[m.record(f) for f in actions]
        require(trace==['LATCHED','LATCHED','WAIT','WAIT','OBSERVING'],'Uncommanded recovery')
        logs.append(dict(fault=k,reason=reason,restored=trace[0],invalid_ack=trace[1],ack=trace[2],
                         held_ack=trace[3],released=trace[4]))
    save(out/'host-faults.csv',logs)
    save(out/'controller-map.csv',[dict(Net=n,U4_pad=p,GPIO=g,Role='observe only' if n in COMMANDS else
         {'TEST_N':'active low buffer enable','ADC_V':'ADC0','ADC_I':'ADC3'}[n]) for n,(p,g) in PINS.items()])
    # Input-current sensitivity only. The pull-up may not be represented by a linear source.
    checks=[]
    for resistance in (10000,1000):
        for microamps in (0,10,50,100,120,150):
            v=(microamps+10)*resistance*1.01/1e6
            checks.append(dict(R205_ohms=resistance,hypothetical_GPIO_uA=microamps,
                        isolator_allowance_uA=10,DC_node_V=round(v,6),above_0p99V=int(v>.99),
                        nominal_load_at_3p3V_mA=3300/resistance))
    save(out/'request-bias.csv',checks)
    print('64 input masks and',len(logs),'host fault sequences. No hardware I/O.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as d:
        folder=Path(d)
        replay(folder)
        for f in folder.iterdir():
            if args.write:
                (OUT/f.name).write_bytes(f.read_bytes())
            else:
                require(f.read_bytes()==(OUT/f.name).read_bytes(),'Stale '+f.name)
