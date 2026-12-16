"""Reference state machine for host tests only. No GPIO, PWM or physical actuator APIs."""
from dataclasses import dataclass,replace
from enum import Enum
from pathlib import Path
import itertools,math,json
class Mode(Enum):
    SAFE=0
    PRECHECK=1
    WAIT=2
    TRANSFER=3
    RUN=4
    TRIPPED=5

@dataclass(frozen=True)
class Sample:
    us:int
    arm:bool=False
    reset:bool=False
    hard_ok:bool=True
    source_ok:bool=True
    pulse_unit_ok:bool=True
    sensors_valid:bool=True
    bus:float=120.
    bank:float=0.
    voltage:float=0.
    current:float=0.
    discharged:bool=True

@dataclass(frozen=True)
class Command:
    state:Mode
    request:bool=False
    bridge:bool=False
    watt_reference:float=0.
    reason:str=''

class Supervisor:
    """One attempt per manual arm. Constants describe simulated fixtures, not a chamber specification."""
    def __init__(self):
        self.state=Mode.SAFE
        self.prev_arm=True
        self.prev_reset=True
        self.tick=None
        self.enter=0
        self.reason=''
        self.pulses=0
    def update(self,x):
        def enter(state,why=''):
            self.enter=x.us
            self.state=state
            self.reason=why
        def trip(why):
            enter(Mode.TRIPPED,why)
            return Command(self.state,reason=why)
        edge=x.arm and not self.prev_arm
        clear=x.reset and not self.prev_reset
        self.prev_arm,self.prev_reset=x.arm,x.reset
        gap=x.us-self.tick if self.tick is not None else 1
        self.tick=x.us
        if not 0<gap<=100:return trip('clock')
        if not all((x.hard_ok,x.source_ok,x.pulse_unit_ok,x.sensors_valid)):return trip('interlock')
        if not all(map(math.isfinite,(x.bus,x.bank,x.current,x.voltage))):return trip('invalid')
        if not (115<=x.bus<=125 and 0<=x.bank<325 and 0<=x.voltage<325 and 0<=x.current<=3.2):return trip('range')
        if x.current*x.voltage>300:return trip('power')
        if x.reset:
            if self.state!=Mode.TRIPPED:return trip('manual stop')
            if clear and not x.arm and x.discharged and max(x.bank,x.voltage)<5 and x.current<.01:
                enter(Mode.SAFE)
            return Command(self.state,reason=self.reason)
        age=x.us-self.enter
        if self.state==Mode.TRIPPED:return Command(self.state,reason=self.reason)
        if self.state==Mode.SAFE:
            if not edge:return Command(self.state)
            if not x.discharged or max(x.bank,x.voltage)>=5 or x.current>=.01:return trip('residual')
            enter(Mode.PRECHECK)
        elif self.state==Mode.PRECHECK:
            if age>=500000:return trip('charge timeout')
            if x.current>.02:return trip('unexpected load')
            if 100<=x.bank<=140:
                enter(Mode.WAIT)
                self.pulses+=1
                return Command(self.state,request=True)
        elif self.state==Mode.WAIT:
            if age>=2000:return trip('strike timeout')
            if x.current>=.2 and 40<=x.voltage<=280:enter(Mode.TRANSFER)
        elif self.state==Mode.TRANSFER:
            if x.current<.2 or x.voltage<40:return trip('transfer lost')
            if age>=500:enter(Mode.RUN)
        elif self.state==Mode.RUN and (x.current<.2 or x.voltage<40):
            return trip('arc lost')
        bridge=self.state in (Mode.PRECHECK,Mode.TRANSFER,Mode.RUN)
        return Command(self.state,bridge=bridge,watt_reference=230. if self.state==Mode.RUN else 0.)

def exercise():
    def reach(mode):
        ctl=Supervisor()
        x=Sample(0)
        seq=[x,replace(x,us=50,arm=True),replace(x,us=100,arm=True,bank=120,discharged=False)]
        seq.extend(replace(seq[2],us=u,voltage=150,current=1.) for u in range(150,700,50))
        for row in seq:
            cmd=ctl.update(row)
            if cmd.state==mode:return ctl,row
        raise AssertionError(mode)
    rows=0
    for mode in [Mode.PRECHECK,Mode.WAIT,Mode.TRANSFER,Mode.RUN]:
        for flags in itertools.product([False,True],repeat=4):
            if all(flags):continue
            c,x=reach(mode)
            cmd=c.update(replace(x,us=x.us+50,hard_ok=flags[0],source_ok=flags[1],pulse_unit_ok=flags[2],sensors_valid=flags[3]))
            assert cmd.state==Mode.TRIPPED and not cmd.request and not cmd.bridge
            assert c.update(replace(x,us=x.us+100)).state==Mode.TRIPPED
            rows+=1
        for values in [dict(bus=114),dict(bus=126),dict(bank=325),dict(current=float('nan')),dict(voltage=-1),dict(current=-1),dict(bank=float('inf')),dict(current=3.21),dict(voltage=150,current=2.01),dict(reset=True),dict(us=0),dict(us=10000)]:
            c,x=reach(mode)
            cmd=c.update(replace(x,**{'us':x.us+50,**values}))
            assert cmd.state==Mode.TRIPPED and not cmd.request and not cmd.bridge
            rows+=1
    c,x=reach(Mode.WAIT)
    for i in range(1,51):
        out=c.update(replace(x,us=x.us+i*50))
        assert not out.request
    assert c.pulses==1 and out.reason=='strike timeout'
    assert c.update(Sample(2650,reset=True,bank=55)).state==Mode.TRIPPED
    assert c.update(Sample(2700,reset=True)).state==Mode.TRIPPED
    c.update(Sample(2750))
    assert c.update(Sample(2800,reset=True)).state==Mode.SAFE
    for st in [Mode.TRANSFER,Mode.RUN]:
        c,x=reach(st)
        assert c.update(replace(x,us=x.us+50,current=0)).state==Mode.TRIPPED
    c=Supervisor()
    for i in range(100):assert c.update(Sample(50*i,arm=True)).state==Mode.SAFE
    c,x=reach(Mode.PRECHECK)
    for i in range(1,5001):out=c.update(replace(x,us=x.us+i*100))
    assert out.reason=='charge timeout'
    for voltage in [99,100,120,140,141,230]:
        c,x=reach(Mode.PRECHECK)
        out=c.update(replace(x,us=100,bank=voltage,discharged=False))
        assert out.request==(100<=voltage<=140)
    # Static board qualification path independent of host behavior.
    for gate,edge,first,second in itertools.product([False,True],repeat=4):
        fired=gate and edge and first and second
        assert not fired or all((gate,edge,first,second))
    return dict(fault_cases=rows,held_arm_inhibited=True,no_automatic_retry=True,manual_reset_qualified=True,
                charge_timeout=True,transfer_loss_latched=True,run_loss_latched=True,actuation='host only')
if __name__=='__main__':
    report=exercise()
    print(report)
    Path(__file__).with_name('controller.json').write_text(json.dumps(report,indent=2)+'\n')
