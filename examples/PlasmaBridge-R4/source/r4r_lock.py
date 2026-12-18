"""Dual observation and series permit fixture. Offline signal-level exclusion tests."""
import numpy as np
from parts import save,require
from damped_study import verify
from r4r_spice import Engine,OUT,PERIOD

# Both series permissions must be true before transfer. Each side has
# its own slow qualification and a fast latched stop with no automatic retry.
SCENARIOS = ('normal','preload','no history','bad reset','no drop proof','feedback loss','aux loss',
             'overpower','short pulse','A stale','B stale','A welded','B welded',
             'A stuck at start','B stuck at start','both stale','both welded','late')
FAULT_US = 70.
WAIT_US = 8*PERIOD*1e6


def fixture(scenario):
    require(scenario in SCENARIOS,'Unknown exclusion test')
    d = ['R4R independent exclusion model - signal domain only, 10 mV per W',
         '.options method=gear reltol=1e-6', 'Vone one 0 1']
    for tag in 'AB':
        delay = 5. if scenario=='late' else 4.
        failed = scenario in (tag+' stale','both stale',tag+' stuck at start')
        welded = scenario in (tag+' welded','both welded')
        early = scenario in ('preload','A stuck at start','B stuck at start')
        invalid = scenario in ('no history','bad reset','no drop proof')
        loss = scenario in ('feedback loss','aux loss')
        watts = '3' if early else 'PWL(0 2.3 70u 2.3 70.01u 2.8 80u 2.8 80.01u 2.3)'
        if scenario=='short pulse':
            watts='PWL(0 2.3 70u 2.3 70.01u 2.8 70.1u 2.8 70.11u 2.3)'
        if scenario=='normal' or failed or invalid or loss:
            watts = '2.3'
        valid = '0' if invalid else 'PWL(0 1 70u 1 70.01u 0 73u 0 73.01u 1)' if loss else '1'
        d.extend([
            f'Vp{tag} p{tag} 0 {watts}',f'Vproof{tag} ok{tag} 0 {valid}',
            f'Bfault{tag} one mem{tag} I=v(one,mem{tag})*.5*(1+tanh(max(v(p{tag})-2.595,.5-v(ok{tag}))/.0002))',
            f'Cmem{tag} mem{tag} 0 3n ic=0',f'Rmem{tag} mem{tag} 0 1e10',
            f'Bbuf{tag} src{tag} 0 V=v(mem{tag})',
            f'Tprop{tag} src{tag} 0 stop{tag} 0 Z0=50 TD={delay}u IC=0,0,0,0',
            f'Rterm{tag} stop{tag} 0 50',
            f'Rqual{tag} ok{tag} q{tag} {WAIT_US*1e3/np.log(2):.12g}',
            f'Cqual{tag} q{tag} 0 1n ic=0',
            (f'Vweld{tag} pass{tag} 0 1' if welded else
             f'Bpass{tag} pass{tag} 0 V=(v(q{tag})>.5)*(v(stop{tag})<.5)')])
    d.extend(['Bseries permit 0 V=v(passA)*v(passB)','.tran 10n 90u 0 10n uic','.end'])
    return '\n'.join(d)+'\n'


def trial(out,work):
    engine=Engine()
    table=[]
    for case in SCENARIOS:
        deck=fixture(case)
        t,a,b,p=engine.run(deck,'time v(passa) v(passb) v(permit)')
        t=t*1e6
        require(t[-1]>89.99 and np.isfinite(t+a+b+p).all(),'Truncated '+case)
        active=np.flatnonzero(p>.5)
        first=float(t[active[0]]) if len(active) else None
        lost=np.flatnonzero((p<.5)&(t>=FAULT_US))
        latency=float(t[lost[0]]-FAULT_US) if first is not None and len(lost) else None
        if case=='both welded':
            require(first is not None and first<.01,'Both welds must defeat the dwell')
        elif first is not None:
            require(WAIT_US-.01<=first<WAIT_US+.05,'Dwell '+case)
        if latency is not None:
            require(max(p[lost[0]:])<.5,'Unexpected restart '+case)
        excluded=case in ('preload','no history','bad reset','no drop proof','A stuck at start','B stuck at start')
        control=case in ('both stale','both welded','late')
        if excluded:
            require(first is None,'Invalid admission '+case)
        elif case=='normal':
            require(first is not None and latency is None,'Nominal permission')
        elif control:
            require(first is not None and (latency is None or latency>4.5),'Adverse control lost')
        else:
            require(first is not None and latency is not None and 4<=latency<=4.5,'Fault delay '+case)
        table.append(dict(scenario=case,control=int(control),blocked_before_start=int(first is None),
            first_permit_us='' if first is None else round(first,6),
            time_to_block_us='' if latency is None else round(latency,6),permitted_at_end=int(p[-1]>.5)))
        if case in ('preload','A welded'):
            (out/('deny.cir' if case=='preload' else 'single-contact.cir')).write_text(deck)
    save(out/'admission.csv',table)
    print(len(table),'interlock fixtures, including three adverse controls')


if __name__=='__main__':
    verify(trial,OUT)
