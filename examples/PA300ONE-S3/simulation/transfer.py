"""Cold resistive load handoff stress. No gaseous breakdown or flight prediction."""
from pathlib import Path
import csv,json,itertools,math
import numpy as np
from scipy.linalg import expm
from sweep import save,OUT
def plant(vin,load,lh,step):
    # Envelope model. i_filter, bank voltage, i_series, constant rectifier voltage.
    lf=.0022
    cb=4.4e-6
    M=np.array([[-.4/lf,-1/lf,0,1/lf],[1/cb,-1/(495e3*cb),-1/cb,0],[0,1/lh,-(load+.8)/lh,0],[0,0,0,0]])
    return expm(M*step)
def handoff(vin,r,lh,delay,pre,rate=8,pref=230.):
    # At the event boundary replace the gap by a resistor. No automatic restrike.
    ts=1/130000
    h=ts/rate
    m=plant(vin,r,lh,h)
    state=np.array([0.,float(pre),0.,0.])
    trip=''
    target_i=min(3.0,math.sqrt(pref/r))
    maxp=0.;maxi=0.;maxv=pre;last=[];maxavg=0.
    bank_loop=0.
    peak_bus=0.
    trace=[]
    for j in range(520):
        i,b,u,_=state
        if not trip and (b>325 or i>4 or u>3.2 or u*u*r>300 or b<0):
            trip='bank' if b>325 or b<0 else ('current' if max(i/4,u/3.2)>1 else 'power')
        # Simulation benchmark assumes a known resistor, perfect current measurement
        # and an averaged unipolar secondary source. No switching or gate timing credit.
        if j<delay or trip:
            state[3]=0
        else:
            bcmd=target_i*(r+.8)
            delta=bcmd-b
            bank_loop=max(-.5,min(.5,bank_loop+.00005*delta))
            iref=max(0,min(3.,target_i+.025*delta+bank_loop))
            state[3]=max(0,min(vin*3.5*.87,b+.4*i+85*(iref-i)))
        cycle=0
        for _ in range(rate):
            state=m@state
            if state[0]<0:state[0]=0.  # block reverse rectifier current at the sample boundary
            i,b,u,_=state
            p=u*u*r
            cycle+=p
            maxi=max(maxi,u)
            maxv=max(maxv,b)
            peak_bus=max(peak_bus,i)
            maxp=max(maxp,p)
        maxavg=max(maxavg,cycle/rate)
        if j>=455:last.append(cycle/rate)
        trace.append([(j+1)*ts*1000,b,i,u,p,state[3],trip])
    r0=dict(vin=vin,ohm=r,Lseries_mH=lh*1000,delay_cycles=delay,bank_initial_V=pre,
            peak_W=round(maxp,3),peak_period_W=round(maxavg,3),peak_load_A=round(maxi,4),peak_bank_V=round(maxv,2),
            peak_filter_A=round(peak_bus,3),final_mean_W=round(sum(last)/len(last),3),trip=trip or 'none')
    return r0,trace
def main():
    results=[]
    lnom=3.2e-6*49**2
    for cfg in itertools.product((115,125),(34,68,100,270,300,375),(lnom*.8,lnom,lnom*1.2),(0,4,16),(180,230,300)):
        results.append(handoff(*cfg)[0])
    save('transfer.csv',results)
    for ohm in [34,100,270]:
        m,points=handoff(120,ohm,lnom,4,230)
        with (OUT/f'transfer-{ohm}.csv').open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('ms bank_V filter_A load_A watts averaged_drive_V trip'.split())
            w.writerows(points)
    peak=max(results,key=lambda r:r['peak_period_W'])
    fine,_=handoff(peak['vin'],peak['ohm'],peak['Lseries_mH']/1000,peak['delay_cycles'],peak['bank_initial_V'],32)
    report=dict(cases=len(results),target_W=230,periods_over_300W=sum(r['peak_period_W']>300 for r in results),
                tripped=sum(r['trip']!='none' for r in results),settled_within_5pct_without_trip=sum(abs(r['final_mean_W']-230)<11.5 and r['trip']=='none' for r in results),
                worst=peak,worst_refined_W=fine['peak_period_W'])
    challenge=[]
    for cfg in itertools.product((115,125),(34,68,100,270,300,375),(lnom*.8,lnom,lnom*1.2),(0,4,16),(100,120,140)):
        challenge.append(handoff(*cfg)[0])
    save('transfer-low.csv',challenge)
    report['limited_initial_bank']=dict(cases=len(challenge), trips=sum(r['trip']!='none' for r in challenge),
        maximum_cycle_W=max(r['peak_period_W'] for r in challenge),
        settled_within_5pct_without_trip=sum(abs(r['final_mean_W']-230)<11.5 and r['trip']=='none' for r in challenge))
    print(report)
    (OUT/'transfer.json').write_text(json.dumps(report,indent=2,default=lambda v:v.item())+'\n')
if __name__=='__main__':main()
