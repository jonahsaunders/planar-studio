"""PA300FULL static integration and fault screen. Never interfaces with live hardware."""
from pathlib import Path
import csv, math, itertools, json
ROOT=Path(__file__).resolve().parents[1]
def rows(path):
    with path.open(encoding='utf8',newline='') as src:return list(csv.DictReader(src))
def require(test,reason):
    if not test:raise ValueError(reason)
def check_harness(pins):
    covered=set();domains={};assigned={}
    for row in rows(ROOT/'interfaces.csv'):
        for endpoint in row['CAD endpoints'].split():
            ref,name=endpoint.split('=')
            require(pins.get(ref)==name,(ref,pins.get(ref),name))
            require(ref not in covered,'repeated endpoint '+ref)
            covered.add(ref)
            key=(ref[0],name)
            require(domains.setdefault(key,row['Domain'])==row['Domain'],'domain bridge')
            assigned[ref]=row['Signal']
    expected={pin for pin in pins if pin[2]=='J'}-{'M.J3.A8','M.J3.B8','M.J7.1','M.J7.2'}
    require(expected==covered,expected^covered)
    for a,b in [('M.J4.3','G.J8.1'),('G.J19.1','H.J1.1'),('G.J19.2','H.J1.2'),
                ('G.J6.1','H.J3.1'),('G.J7.1','H.J3.4'),('M.J5.1','G.J1.1'),('M.J5.1','G.J2.1'),
                ('M.J6.1','G.J3.1'),('M.J4.2','G.J9.1')]:
        require(assigned[a]==assigned[b],(a,b))
    require(assigned['M.J4.4']=='P15' and assigned['G.J21.2']=='P12','separate gate and coil rails')
    return len(covered)

def same(pins,refs,value):
    for ref in refs.split():require(pins[ref]==value,(ref,pins[ref],value))
def electrical(p):
    for net,refs in {
      'ADC_I':'M.U4.43 M.R53.2 M.R55.1 M.C38.1','ADC_V':'M.U4.40 M.R54.2 M.R56.1 M.C39.1',
      'DGND':'M.J8.2 M.R55.2 M.C38.2 M.R56.2 M.C39.2','FB_I':'M.J8.1 M.R53.1','FB_V':'M.J8.3 M.R54.1',
      'EXT_EN':'M.U8.2 M.J4.3','PERMIT':'M.U8.4 M.U1.4 M.U2.4 M.U3.10 G.J8.1 G.R24.2',
      'SOURCE_OK':'G.R25.2 G.R34.1 G.J10.1','K_GATE':'G.R34.2 G.R35.1 G.Q1.1',
      'COIL_N':'G.Q1.3 G.D1.2 G.J21.1','P_12V':'G.D1.1 G.J21.2',
      'P_RET':'G.Q1.2 G.R35.2 G.R28.2 G.R29.2 G.R30.2','EXT_OK':'G.R29.1 G.U8.12 G.J19.2',
      'H_VALID':'H.U1.2 H.Q1.1 H.R2.1','H_A':'H.R1.2 H.U2.1','H_READY':'H.J2.8 H.R1.1',
      'H_K':'H.U2.2 H.Q1.3 H.D1.1','H_RET':'H.U1.1 H.Q1.2 H.J2.2 H.R2.2',
      'P_COL':'H.U2.4 H.J1.1','P_EMIT':'H.U2.3 H.J1.2'}.items():same(p,refs,net)

# Evaluate both actual guard latch chains using KiCad pin names, including settled
# reset, previous arm and previous latch states. There is no time-domain credit.
checks='under_a under_b s_rail pilot p_rail stop current cooling protection h_rail temperature flow head'.split()
def step(p,v,arm,old,q):
    d=dict(zip(checks,v))
    head=all(d[k] for k in ('h_rail','temperature','flow','head'))
    ext=head and all(d[k] for k in ('current','cooling','protection'))
    s=dict(UNDER_A=d['under_a'],UNDER_B=d['under_b'],S_GOOD=d['s_rail'],LOOP_OK=d['pilot'],
           P_RAIL=d['p_rail'],STOP_OK=d['stop'],EXT_OK=ext,P_5V=1,ARM_IN=arm)
    def key(u,k):return p[f'G.U{u}.{k}']
    def get(u,k):return s[key(u,k)]
    for i in range(4):s[key(7,14-i)]=get(7,3+i) and get(7,10)
    for out,inputs in [(6,[1,2,4,5]),(8,[9,10,12,13])]:s[key(8,out)]=all(get(8,k) for k in inputs)
    s[key(13,4)]=get(13,2)
    bits=[]
    for prev,(clr,dat,clk,pre,y) in zip(q,[(1,2,3,4,5),(13,12,11,10,9)]):
        require(get(9,pre),'preset')
        bit=get(9,clr) and (get(9,dat) if get(9,clk) and not old else prev)
        bits.append(bit);s[key(9,y)]=bit
    for u in [10,11]:
        s[key(u,4)]=get(u,1) and get(u,2)
        s[p[f'G.R{u+14}.2']]=s[p[f'G.R{u+14}.1']]
    return tuple(bits),(s['PERMIT'],s['SOURCE_OK'])
def main():
    pins={};counts={};missing=[]
    for code,board in zip('MGH',['01-Main','02-Guard','03-Head']):
        d=ROOT/board/'review'
        pins.update({code+'.'+r['Pin']:r['Net'] for r in rows(d/'pins.csv')})
        stat=json.loads((d/'summary.json').read_text())
        counts[code]=stat['placements']
        for r in rows(d/'BOM-HOLD.csv'):
            if not r['LCSC Part #']:missing.append([code,r['MPN'],r['Qty'],r['Designator'],r['Footprint']])
    with (ROOT/'sourcing-gaps.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['Board','MPN','Qty','References','Footprint']);w.writerows(missing)
    coverage=check_harness(pins);electrical(pins)
    negative=0
    for a,b in [('H.J1.1','H.J1.2'),('M.J8.1','M.J8.3'),('G.J6.1','G.J7.1'),
                ('M.J4.1','M.J4.4'),('M.J4.2','M.J8.2'),('G.J21.1','G.J21.2'),('M.J4.4','G.J21.2')]:
        try:check_harness({**pins,a:pins[b],b:pins[a]})
        except ValueError:negative+=1
        else:raise ValueError('undetected swap '+a)
    n=0
    for v in itertools.product((0,1),repeat=len(checks)):
        for a,b,x,y in itertools.product((0,1),repeat=4):
            expected=tuple(all(v) and (s or (a and not b)) for s in (x,y))
            require(step(pins,v,a,b,(x,y))==(expected,expected),(v,a,b,x,y))
            n+=1
    good=[1]*len(checks)
    for i in range(len(checks)):
        bad=good.copy();bad[i]=0
        q=(0,0);old=0
        for v,a,want in [(good,0,0),(good,1,1),(bad,1,0),(good,1,0),(good,0,0),(good,1,1)]:
            q,cmd=step(pins,v,a,old,q)
            require(cmd==(want,want),checks[i]);old=a
    # Preserve failing controls. A stuck return or a welded actuator is indistinguishable
    # from healthy inputs to the combinational logic.
    _,ok=step(pins,good,1,0,(0,0))
    require(ok==(1,1),'bypass control')
    period=1/130000
    z=375.5*period/.001875
    ratio=375/34*(-math.expm1(-2*z))/(2*z)
    require(ratio*300>1000,'lost load-step counterexample')
    result=dict(status='ENGINEERING HOLD',placements=counts,unmatched_placements=sum(int(r[2]) for r in missing),
        pins=len(pins),connector_pins_checked=coverage,rejected_pin_swaps=negative,settled_states=n,
        held_arm_sequences=len(checks),undetected_controls=['bypassed pilot','head ready transistor short','welded power path'],
        assumed_34_to_375_ohm_first_cycle_W=round(ratio*300,3),bank_at_340V_J=round(.5*4.4e-6*340**2,5),
        dc_current_at_115V_80pct_eff_A=round(300/.80/115,3),adc_gain=round(100/101,6),
        adc_nominal_pole_Hz=round(1/(2*math.pi*(1e3*100/101)*1e-9)))
    print(json.dumps(result,indent=2))
    (ROOT/'screen.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
