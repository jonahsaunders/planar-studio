"""Ideal logic and DC checks for the unpowered R4G review. No target interface."""
from itertools import product
import json
from parts import ROOT, require, save, rows
from guard import INPUTS, step as old_step
from inspect_r4 import PROBES

NODES=INPUTS+['SENSE_OK','SENSE_B_OK','READY','READY_B','EN_LATCH','SRC_LATCH',
              'QUAL_A','QUAL_B','BUF0','BUF1']


def pin_contract(nets):
    table={r:dict(v) for r,v in PROBES.items()}
    table['U109'].update({2:'VHOT',4:'VHOT',10:'VHOT',12:'VHOT',13:'READY_B'})
    table.update({
        'U110':{1:'QUAL_A',2:'QUAL_B',3:'PRI_GND',4:'BUF0',5:'VHOT'},
        'U111':{1:'QUAL_B',2:'QUAL_A',3:'PRI_GND',4:'BUF1',5:'VHOT'},
        'U118':{1:'P_A',2:'P_B',4:'P_GOOD',5:'P_LOOP',6:'SENSE_B_OK',7:'PRI_GND',
                8:'READY_B',9:'SENSE_B_OK',10:'P_RAIL',12:'EXT_OK',13:'STOP_OK',14:'VHOT'},
        'U119':{1:'EN_LATCH',2:'READY',3:'PRI_GND',4:'QUAL_A',5:'VHOT'},
        'U120':{1:'SRC_LATCH',2:'READY_B',3:'PRI_GND',4:'QUAL_B',5:'VHOT'},
        'R124':{1:'BUF0',2:'EXT_EN'},'R125':{1:'BUF1',2:'SOURCE_OK'},
        'R131':{1:'READY',2:'PRI_GND'},'R147':{1:'READY_B',2:'PRI_GND'},
        'U8':{2:'EXT_EN',4:'PERMIT'},'R134':{1:'SOURCE_OK',2:'K_GATE'},
        'U4':{4:'P_AH',5:'P_AL',7:'P_BH',8:'P_BL',9:'TEST_N',27:'SHOT_REQ',40:'ADC_V',43:'ADC_I'},
        'R205':{1:'SHOT_REQ',2:'DGND'},'U201':{3:'SHOT_REQ',14:'P_REQ'},
        'U7':{1:'TEST_N',4:'TEST_N',10:'TEST_N',13:'TEST_N',2:'P_AH',5:'P_AL',9:'P_BH',12:'P_BL'},
        'R39':{1:'VLOGIC',2:'TEST_N'},'SW3':{1:'DGND',2:'TEST_N'},
        'R326':{1:'FX1_REF',2:'FX1_VS'},'R327':{1:'FX1_VS',2:'AUX_RET'},
        'U321':{6:'FX1_VS'},'U112':{3:'VHOT',2:'P_RAIL',1:'PRI_GND'},
        'R53':{1:'FB_I',2:'ADC_I'},'R54':{1:'FB_V',2:'ADC_V'}})
    for i,n in enumerate(('QUAL_A','QUAL_B','QUAL_B','QUAL_A'),148):
        table['R'+str(i)]={1:n,2:'PRI_GND'}
    for i in (125,126,127):
        table['C'+str(i)]={1:'VHOT',2:'PRI_GND'}
    for r in ('U1','U2'):
        table[r]={4:'PERMIT'}
    for i,n in enumerate(('P_AH','P_AL','P_BH','P_BL'),35):
        table['R'+str(i)]={1:n,2:'DGND'}
    for ref,pins in table.items():
        for pin,net in pins.items():
            require(nets[ref,str(pin)]=='/'+net,f'Pin conflict {ref}.{pin}: expected {net}')
    return sum(map(len,table.values()))


def step(inputs,prior,edge,forced=None):
    """Evaluate the pin-checked settled Boolean network. Each half has a distinct clear."""
    forced=forced or {}
    require(forced.keys()<=set(NODES) and len(inputs)==7 and len(prior)==2,'Invalid challenge')
    v={}
    def drive(name,value):
        v[name]=bool(forced.get(name,value))
        return v[name]
    for n,b in zip(INPUTS,inputs):
        drive(n,b)
    q=[]
    for i,(sense,ready,latch,qual) in enumerate([
            ('SENSE_OK','READY','EN_LATCH','QUAL_A'),('SENSE_B_OK','READY_B','SRC_LATCH','QUAL_B')]):
        ok=drive(sense,all(v[n] for n in INPUTS[:4]))
        armable=drive(ready,ok and all(v[n] for n in INPUTS[4:]))
        q.append(drive(latch,armable and (prior[i] or edge)))
        drive(qual,q[i] and armable)
    return tuple(q),tuple(drive(n,v['QUAL_A'] and v['QUAL_B']) for n in ('BUF0','BUF1'))


def logic(out):
    both=(True,True)
    off=(False,False)
    transitions=0
    for seq in product((False,True),repeat=11):
        inputs,prior,old,new=seq[:7],seq[7:9],seq[9],seq[10]
        q,y=step(inputs,prior,new and not old)
        expected=off if not all(inputs) else both if new>old else prior
        require(q==expected and y==(all(expected),)*2,'Ideal transition')
        transitions+=1
    demands=[]
    common=INPUTS+['SENSE_OK','READY','BUF0','BUF1']
    for demand in INPUTS:
        low=[n!=demand for n in INPUTS]
        for forced in [None,*NODES]:
            for bit in ([False,True] if forced else [False]):
                fault={forced:bit} if forced else {}
                q,y=step(low,both,False,fault)
                qr,yr=step([True]*7,q,False,fault)
                _,after=step([True]*7,qr,False)
                prev=None
                if bit and forced in common:
                    prev=sum(old_step(low,both,False,forced)[1])
                demands.append(dict(demand=demand,net=forced or 'control',forced=int(bit) if forced else '',
                    BUF0=int(y[0]),BUF1=int(y[1]),high_on_recovery=sum(yr),after_fault_removed=sum(after),
                    baseline_same_fault_high=prev if prev is not None else '',status='RESIDUAL' if any(y) else 'low'))
    save(out/'guard-faults.csv',demands)
    subset=[d for d in demands if d['baseline_same_fault_high']!='']
    require(len(subset)==77 and sum(d['baseline_same_fault_high']==2 for d in subset)==18,
            'Lost legacy comparison')
    def high(d):
        return d['BUF0']+d['BUF1']
    internal=[d for d in demands if d['net'] in NODES[7:-2]]
    require(all(not high(d) and not d['high_on_recovery'] and not d['after_fault_removed']
                for d in internal),'Local demand or recovery failure')
    require(all(high(d)==2 if d['forced']==1 and d['net']==d['demand'] else
                high(d)==1 if d['forced']==1 and d['net'] in ('BUF0','BUF1') else
                high(d)==0 for d in demands),'Unexpected residual')
    # Independent output paths still share the same observations. Preserve these counterexamples.
    return dict(ideal_transitions=transitions,challenges=len(demands)-7,controls=7,
                comparable=len(subset),both_high_before=18,both_high_after=sum(high(d)==2 for d in subset),
                single_high_after=sum(high(d)==1 for d in subset),
                local_challenges=len(internal),local_residual=0,shared_input_residual=7,
                ready_high_both_before=7,ready_high_both_after=0)


def rail(out):
    """DC proxy using the existing T321 equation. No dynamic or qualification credit."""
    coil=json.loads((ROOT/'magnetics/planars.json').read_text())['T321']
    turns=tuple(abs(coil[k]['signed_turns']) for k in 'PSA')
    require(turns==(16,1,4),'T321 turn counts')
    data=[]
    for case,lower,tol in [('R4',15,.01),('tight only',15,.001),('R4G',14.7,.001),('R4G thermal',14.7,.001)]:
        for vi,vs,vf,hi,lo in product((115,125),(4.02,4.10),(.35,.85),(-1,1),(-1,1)):
            drift=25e-6*75 if case=='R4G thermal' else 0
            top=68*(1+hi*tol)*(1+hi*drift)
            bot=lower*(1+lo*tol)*(1+lo*drift)
            vo=vs*(1+top/bot)*turns[1]/turns[2]-vf
            current=1000*(vi*turns[2]/turns[0]-.325)/top
            data.append(dict(model=case,vin=vi,vs=vs,vf=vf,upper_sign=hi,lower_sign=lo,
                    upper_kohm=round(top,7),lower_kohm=round(bot,7),VHOT_V=round(vo,6),
                    above_4V71_mV=round(1000*(vo-4.71),2),below_5V5_mV=round(1000*(5.5-vo),2),
                    VS_start_uA=round(current,3)))
    save(out/'VHOT-corners.csv',data)
    results={}
    for case in dict.fromkeys(r['model'] for r in data):
        group=[r for r in data if r['model']==case]
        v=[r['VHOT_V'] for r in group]
        results[case]=dict(min_V=min(v),max_V=max(v),min_start_proxy_uA=min(r['VS_start_uA'] for r in group),
                    below_4V65=sum(x<4.65 for x in v),below_4V71=sum(x<4.71 for x in v),above_5V5=sum(x>5.5 for x in v))
    require((results['R4']['min_V'],results['R4']['max_V'])==(4.620782,5.415539),'S4 replay mismatch')
    ref=ROOT.parent/'PA300ONE-S4/simulation/aux-corners.csv'
    if ref.is_file():
        old=[float(r['cv_screen_V']) for r in rows(ref) if r['ref']=='T321']
        require(sorted(old)==sorted([r['VHOT_V'] for r in data if r['model']=='R4' and
                                  r['upper_sign']==-r['lower_sign']]*8),'S4 T321 replay')
    return results
