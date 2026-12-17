"""Settled connector demand, window and monitor fault checks. No hardware I/O."""
import argparse
from itertools import product
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from guard_logic import step,INPUTS
from inspect_r4 import PORTS
from parts import require,save
from sense_check import getnet,SCH,OUT
from sense_study import dc


def contract(nets):
    table={r:PORTS[r] for r in ('J118','J120','J121','J122')}
    table.update({
        'R128':'STOP_OK PRI_GND','R129':'EXT_OK PRI_GND','R130':'ARM_IN PRI_GND',
        'R134':'SOURCE_OK K_GATE','R135':'K_GATE PRI_GND','D101':'P_12V COIL_N',
        'Q101':'K_GATE PRI_GND COIL_N','R136':'H_5V H_A','R137':'H_VALID H_RET',
        'R139':'H_5V H_SEND','R140':'H_SENSE H_MID','R141':'H_MID H_RET',
        'R142':'H_5V H_HIGH','R143':'H_HIGH H_LOW','R144':'H_LOW H_RET',
        'U114':'H_RET H_VALID H_5V','U115':'H_A H_K EXT_OK MON_OK',
        'U116':'H_BELOW H_RET H_HIGH H_SENSE H_5V','U117':'H_ABOVE H_RET H_SENSE H_LOW H_5V',
        'Q102':'H_VALID H_QA H_K','Q103':'H_BELOW H_QB H_QA','Q104':'H_ABOVE H_RET H_QB'})
    for ref,names in table.items():
        for pin,net in enumerate(names.split(),1):
            require(nets[ref,str(pin)]=='/'+net,'Contact mismatch '+ref+'.'+str(pin))


def window(count):
    # Collapse series groups with the same sign. Include +/-6 mV input comparison uncertainty.
    low=[]
    high=[]
    for signs in product((-1,1),repeat=7):
        a,b,c,d,e,f,g=signs
        rail=5+g*.25
        top=1000*(1+a*.0175)+count*1000*(1+b*.0175)
        bot=4000*(1+c*.002875)
        upper,mid,lower=10000*(1+d*.0175),2000*(1+e*.002875),10000*(1+f*.0175)
        sense=rail*bot/(top+bot)
        low.append(sense-rail*lower/(upper+mid+lower))
        high.append(rail*(lower+mid)/(upper+mid+lower)-sense)
    valid=min(low)>.006 and min(high)>.006
    out=max(low)<-.006 or max(high)<-.006
    return dict(total_series_elements=count,cases=len(low),low_margin_mV=round(min(low)*1000-6,4),
                high_margin_mV=round(min(high)*1000-6,4),best_high_margin_mV=round(max(high)*1000+6,4),
                classification='inside' if valid else 'outside' if out else 'ambiguous')


def demands(out):
    result=[]
    def add(port,fault,name,drop=None,prior=True,edge=False,observed=True):
        signals=[n!=drop for n in INPUTS]
        q,y=step(signals,(prior,prior),edge)
        _,later=step([True]*7,q,False)
        action='UNOBSERVED' if not observed else 'RESIDUAL' if any(y) else 'LOW IN MODEL'
        result.append(dict(connector=port,challenge=fault,demand=name,
                    observed_low=drop or '',prior_latched=int(prior),edge=int(edge),
                    high_outputs=sum(y),high_on_recovery=sum(later),classification=action,status='HOLD'))
    for port,channels in [('J118',('current','cooling','protection')),('J122',('temperature','flow','module healthy'))]:
        for name in channels:
            add(port,'normal opening',name,'EXT_OK')
            add(port,'series conductor open',name,'EXT_OK')
            add(port,'contact welded',name)
            if port=='J122':
                # In a short across the entire monitored contact pair one series element is lost.
                require(window(2)['classification']=='outside','Uncertain pair short')
                add(port,'one full pair short',name,'EXT_OK')
                add(port,'series element short and contact opened',name,'EXT_OK')
            else:
                add(port,'full pair short',name)
    add('J122','H rail invalid with valid primary supply','rail loss','EXT_OK')
    add('J122','U115 output short','any H chain demand')
    add('J118','common status observation high','fault loop opening')
    add('J120','stop contact opens','stop','STOP_OK')
    add('J120','stop conductor open','stop','STOP_OK')
    add('J120','welded stop contact','stop')
    add('J120','arm conductor open','no arm',prior=False)
    add('J120','unrequested rising edge while ready','no arm',prior=False,edge=True)
    add('J120','held arm when valid conditions return','restore',prior=False)
    for fault in ('coil conductor open','pilot power lost','pilot contacts welded','Q101 drain-source short',
                  'unknown D101 release delay'):
        add('J121',fault,'independent source opening','STOP_OK',observed=False)
    save(out/'contact-demands.csv',result)
    return result


def monitors(out):
    # Negative feedback is absent here. These are steady resistive limits on one path only.
    table=[]
    for v in (0,230,300,325,340):
        rth=2000*258000/260000
        v0=v/130
        def equilibrium(start,r):
            return start+(5-start)*r/(150000+r)
        pin=equilibrium(v0,rth+2200)
        # A broken series leg leaves only the pull and C. The remote divider no longer drives the input.
        t=150000*1e-9*math.log((5-pin)/2.5) if pin<2.5 else 0
        for fault,u in [('healthy',pin),('upper string open',equilibrium(0,4200)),
                       ('bottom short',equilibrium(0,2200)),('bias open',v0),
                       ('series short',equilibrium(v0,rth)),('clean capacitor short',0),
                       ('series open after settling',5)]:
            table.append(dict(initial_bank_V=v,challenge=fault,initial_pin_V=round(pin,6),
                 settled_pin_V=round(u,6),requests_trip=int(u>=2.5),miss_at_or_above_ceiling=int(u<2.5 and v>=325),
                 open_to_trip_us=round(t*1e6,4) if fault.startswith('series open') else '',status='HOLD'))
    save(out/'monitor-faults.csv',table)
    return table


def review(work,out):
    contract(getnet(work,SCH))
    groups=[window(n) for n in range(5)]
    require(groups[3]['classification']=='inside','H window nominal')
    save(out/'contact-window.csv',groups)
    records=demands(out)
    faults=monitors(out)
    print(len(records),'challenges,',sum(r['classification']=='RESIDUAL' for r in records),'residuals,',
          sum(r['classification']=='UNOBSERVED' for r in records),'unobserved.')
    print(len(faults),'monitor fault states. Nominal threshold',
          round(dc(258000,2000,2200,150000,5,2.5,0,0,0),4),'V. HOLD.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory() as d:
        folder=Path(d)
        out=folder/'review'
        out.mkdir()
        review(folder,out)
        for p in out.iterdir():
            if args.write:
                (OUT/p.name).write_bytes(p.read_bytes())
            else:
                require(p.read_bytes()==(OUT/p.name).read_bytes(),'Stale '+p.name)
