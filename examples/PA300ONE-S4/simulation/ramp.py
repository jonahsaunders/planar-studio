"""Averaged offline comparison only. No live drive, hardware sample or protection changes."""
import csv, math
import numpy as np
from transfer import plant
from sweep import save,OUT
def trial(row,watts,delay,drift,limited,start):
    ohm=float(row['load_ohm'])
    vin=float(row['input_V'])
    state=np.array([0.,float(row['end_bank_V']),float(row['end_secondary_A']),0.])
    lh=49**2*3.2e-6
    A=plant(vin,ohm*(1+drift),lh*(1-drift),1/(130000*8))
    model=plant(vin,ohm,lh,1/130000)
    data=[];peak=0.;period=0.;last=[];flag=''
    # Fixed fixture resistor and two measured states plus modeled series current.
    goal=min(3.,math.sqrt(min(watts,limited)/ohm),323/(ohm+.8))
    # Start partway toward the bank's load line so the 34-ohm case does not begin with an
    # artificial zero-current command into a charged resonant load.
    initial=start*min(goal,state[1]/(ohm+.8))
    for j in range(1040):
        data.append(state.copy())
        x=data[max(j-delay,0)].copy()
        if not flag and (x[1]>=325 or x[1]<0 or x[0]>4 or x[2]>3.2 or x[2]**2*ohm*(1+drift)>300 or x[2]*ohm*(1+drift)>=325):
            flag='trip'
        # Reconstruct delayed states using only past averaged commands.
        for k in range(max(j-delay,0),j):
            x[3]=data[k][3];x=model@x;x[0]=max(0,x[0])
        i,b,u,_=x
        ramp=min(1,max(0,(j-4)/510))
        cmd=initial+(goal-initial)*ramp*ramp*(3-2*ramp)
        ref=cmd*(ohm+.8)
        demand=b+.40*i+110*(cmd+ref/495000-i)+1.55*(ref-b)
        state[3]=0 if flag or j<4 else min(max(demand,0.),vin*3.5*.87)
        data[j][3]=state[3]
        avg=0
        for _ in range(8):
            state=A@state;state[0]=max(0,state[0])
            p=state[2]**2*ohm*(1+drift)
            peak=max(peak,p);avg+=p/8
        period=max(period,avg)
        if j>=975:last.append(avg)
    return dict(goal_A=round(goal,5),final_W=round(float(np.mean(last)),4),peak_W=round(float(peak),4),
                peak_cycle_W=round(float(period),4),stop=flag or 'none')
def main(start,filename):
    with (OUT/'coupled.csv').open() as f:seeds=[r for r in csv.DictReader(f) if r['force_inhibit_at_cycle']=='-1' and r['test_target_W']=='230' and r['sensor_delay_cycles']=='0']
    cases=[]
    for row in seeds:
        for watts,delay,drift,cap in [(230,8,0,299),(300,0,0,299),(300,8,0,299),(300,8,-.08,299),(300,8,.08,299),(300,8,.08,275),(300,8,-.08,275),(300,8,0,295),(300,8,-.08,295),(300,8,.08,295)]:
            info=trial(row,watts,delay,drift,cap,start) if row['proxy_hit']=='1' else dict(goal_A=0,final_W=0,peak_W=0,peak_cycle_W=0,stop='no transfer')
            cases.append(dict(**{k:row[k] for k in list(row)[:5]},requested_W=watts,cap_W=cap,delay_cycles=delay,plant_error=drift,**info))
    assert len(cases)==480
    save(filename,cases)
    for k in sorted(set((r['requested_W'],r['delay_cycles'],r['plant_error'],r['cap_W']) for r in cases)):
        g=[r for r in cases if (r['requested_W'],r['delay_cycles'],r['plant_error'],r['cap_W'])==k]
        print(k,len(g),sum(r['peak_cycle_W']>300 for r in g),sum(r['stop']=='none' and r['final_W']>=.95*k[0] for r in g),max(r['peak_cycle_W'] for r in g))
if __name__=='__main__':
    for a,name in [(0.,'ramp-zero-start.csv'),(1.,'ramp-full-start.csv'),(.45,'ramp.csv')]:
        print('Start fraction',a);main(a,name)
