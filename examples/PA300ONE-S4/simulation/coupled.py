"""Offline sensitivity tests. Linear series inductance and latched resistive gap proxy.
Hand off bank voltage and signed secondary current only at 21 us. No qualification credit."""
from shot import Engine,run,OUT
from sweep import save
from transfer import plant
import math,numpy as np,json,itertools
def bridge(bus,current,r,vin,latency,cmd,loss,lh):
    # Magnitudes in SI. The measured current used by the loop is deliberately delayed.
    M=plant(vin,r,lh,1/(130000*8))
    state=np.array([0.,bus,current,0.]);measure=[];avg=[];flag='';integral=0.
    goal=min(3.,math.sqrt(cmd/r));peak=0.;vmax=bus
    for j in range(520):
        i,v,u,_=state
        measure.append((i,v,u))
        ib,b,a=measure[max(0,j-latency)]
        if not flag:
            if max(a*r,b)>=325 or b<0 or ib>4 or a>3.2 or a*a*r>300:flag='threshold'
            if j==loss:flag='independent inhibit'
        if j<4 or flag:state[3]=0
        else:
            delta=goal*(r+.8)-b
            integral=np.clip(integral+.00005*delta,-.5,.5)
            ref=np.clip(goal+.025*delta+integral,0,3)
            state[3]=np.clip(b+.4*ib+85*(ref-ib),0,vin*3.5*.87)
        acc=0.
        for _ in range(8):
            state=M@state;state[0]=max(0,state[0])
            acc+=state[2]**2*r/8;peak=max(peak,state[2]**2*r);vmax=max(vmax,state[1])
        avg.append(acc)
    return flag or 'none',max(avg),peak,sum(avg[-65:])/65,vmax,max(avg[loss:]) if loss>=0 else 0.
def main():
    rows=[];e=Engine()
    for v,r,c,bl in itertools.product([115,125],[34,100,270,375],[60,300,500],[5000,6000]):
        data,w=run(e,v=v,bus=120,c=c,bl=bl,arc=r,step=2)
        # Sgap uses a 1-ohm on resistance. Check actual event by threshold crossing.
        hit=data['peak_V']>=.995*bl
        bus=float(w[2][-1]);cur=-float(w[6][-1])
        for lat,cmd,loss in itertools.product([0,2,8],[230,300],[-1,250]):
            item=dict(input_V=v,load_ohm=r,harness_pF=c,breakdown_V=bl,proxy_hit=int(hit),peak_V=data['peak_V'],end_bank_V=round(bus,4),end_secondary_A=round(cur,5),sensor_delay_cycles=lat,test_target_W=cmd,force_inhibit_at_cycle=loss)
            vals=bridge(bus,cur,r,v,lat,cmd,loss,49**2*3.2e-6) if hit else ('no transfer',0.,0.,0.,bus,0.)
            item.update(zip(['stop','peak_cycle_W','peak_instant_W','final_W','max_bank_V','peak_after_inhibit_W'],[vals[0]]+[round(float(q),4) for q in vals[1:]]))
            rows.append(item)
    save('coupled.csv',rows)
    def stat(sub):
        return dict(attempts=len(sub),no_transfer=sum(r['proxy_hit']==0 for r in sub),above_ceiling=sum(r['peak_cycle_W']>300 for r in sub),settled=sum(r['stop']=='none' and abs(r['final_W']/r['test_target_W']-1)<.05 for r in sub),max_cycle_W=max(r['peak_cycle_W'] for r in sub))
    report={f'{cmd}W_delay_{lat}':stat([r for r in rows if r['sensor_delay_cycles']==lat and r['test_target_W']==cmd and r['force_inhibit_at_cycle']<0]) for cmd in [230,300] for lat in [0,2,8]}
    report['forced_stop_rows']=sum(r['force_inhibit_at_cycle']>=0 for r in rows)
    report['forced_stop_reached']=sum(r['stop']=='independent inhibit' for r in rows)
    report['residual_peak_W']=max(r['peak_after_inhibit_W'] for r in rows if r['stop']=='independent inhibit')
    assert len(rows)==576
    (OUT/'coupled.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
if __name__=='__main__':main()
