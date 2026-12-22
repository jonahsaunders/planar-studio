"""R4D sensitivity and fault review. Numerical experiment, no target code or hardware."""
import argparse
import ctypes
from dataclasses import dataclass, replace
from itertools import product
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from parts import ROOT,require,save,rows
from energy import grid,solve as analytical
from sense_energy import B,G

OUT=ROOT/'R4D/review'
MATRIX=rows(ROOT/'review/bank-comparison.csv')
grid(MATRIX)
INPUT=np.array([[float(r[k]) for k in ('vin','ohm','Lseries_mH','delay_cycles','bank_initial_V')] for r in MATRIX])
COLS='peak_W rolling_W bus_max_V bus_min_V C35_max_V C35_min_V L1_A load_A settled_W trip_cycle peak_cycle initial_mJ source_mJ load_mJ damping_mJ D8_mJ D206_mJ other_mJ remaining_mJ residual_uJ resistor_peak_W resistor_peak_V D206_A D8_A C35_A C36_A crest_W'.split()
PORT='flyback_mJ dump_mJ dump_peak_W flyback_A open_V break_A final_V final_bank_V final_A'.split()
EVENTS=('detect_us trigger break_us stop_us divert_us after_detect_mJ after_break_mJ '
        'store_dump_mJ store_peak_W store_action_us final_L1_A').split()
TRACE='cycle time_us bus_V C35_V L1_A load_A cycle_W source_mJ load_mJ damping_mJ D8_mJ D206_mJ remaining_mJ other_mJ residual_uJ'.split()
MODES=['normal','off','lost','stuck','late']
TRANSFER='history_W bypass_us path_mJ land_bleed_mJ limiter_peak_W'.split()


@dataclass(frozen=True)
class Bank:
    name:str='R4D'
    direct:float=.22
    damped:float=1.
    parallel:float=220/3
    lf:float=2.2
    primary:float=3.18
    diode:float=1.5
    mode:str='normal'
    delay:int=0
    initial:float=0
    preload:float=0
    conductance:float=G-1/990000
    injection:float=B
    trip:float=325
    d8:float=1.
    bleed:float=1/990000


DESIGN=Bank()
BASE=Bank('R4S',direct=4.4,damped=0,conductance=G)


class Solver:
    def __init__(self,work):
        lib=work/'bank.so'
        subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-Wall','-Werror','-shared','-fPIC',
                        Path(__file__).with_name('damped_solver.cpp'),'-o',lib],check=True)
        dll=ctypes.CDLL(str(lib))
        self.fn=dll.solve
        self.guarded=dll.guarded_solve
        self.fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p]
        self.fn.restype=ctypes.c_int
        self.guarded.argtypes=self.fn.argtypes
        self.guarded.restype=self.fn.restype
        self.transfer=dll.transfer_solve
        self.transfer.argtypes=self.fn.argtypes
        self.transfer.restype=self.fn.restype

    def run(self,c,samples,inputs=INPUT,trace=None,port=None,detector=None,*,store_dump=None,stuck_cycle=None,transfer=None):
        params=np.array([c.direct,c.damped,c.parallel,c.lf,c.primary,c.diode,MODES.index(c.mode),
                c.delay,c.initial,c.preload,c.conductance,c.injection,c.trip,c.d8,c.bleed,*(port or (5000,5000,5000,0,1.5))],dtype=float)
        require(params.shape==(20,) and np.isfinite(params).all() and (params[15:]>=0).all()
                and max(params[15:18])<=5000 and (port is None or trace is None or detector is not None),'Bad port options')
        fn=self.fn
        columns=COLS+PORT if port else COLS
        require(detector is not None or (store_dump is None and stuck_cycle is None),'Missing detector')
        require(stuck_cycle is None or (type(stuck_cycle) is int and 0<=stuck_cycle<520
                and c.mode=='normal'),'Invalid stuck-drive injection')
        if detector is not None:
            d=np.asarray(detector,dtype=float)
            require(port is not None and d.shape==(6,) and np.isfinite(d).all() and
                    min(d[:4])>0 and d[4] in (0,1,2) and d[5]>=0,'Bad detector')
            dump=np.asarray((0,0) if store_dump is None else store_dump,dtype=float)
            require(dump.shape==(2,) and np.isfinite(dump).all() and min(dump)>=0 and
                    dump[1]<=5000 and (store_dump is None or (dump[0]>0 and c.damped>0)),
                    'Invalid BANK_D discharge')
            params=np.concatenate([params,d,dump,[-1 if stuck_cycle is None else stuck_cycle]])
            fn=self.guarded
            columns=columns+EVENTS
        if transfer is not None:
            extra=np.asarray(transfer,dtype=float)
            require(detector is not None and extra.shape==(3,) and np.isfinite(extra).all()
                    and min(extra)>=0 and extra[2]<=5000,'Invalid transfer adapter')
            params=np.concatenate([params,extra])
            fn=self.transfer
            columns=columns+TRANSFER
        inputs=np.ascontiguousarray(inputs,dtype=float)
        require(inputs.shape[1:]==(5,) and len(inputs)>0 and samples in range(8,513)
                and np.isfinite(inputs).all(),'Bad input grid')
        if trace is not None:
            require(trace.shape==(520,17 if detector is not None else 15) and trace.flags.c_contiguous and trace.dtype==np.float64 and
                    len(inputs)==1,'Trace format')
        out=np.empty((len(inputs),max(len(COLS+PORT),len(columns))))
        for row,dest in zip(inputs,out):
            code=fn(row.ctypes.data,params.ctypes.data,samples,dest.ctypes.data,
                         trace.ctypes.data if trace is not None else None)
            require(code==0,'KCL or state error '+str(code)+' '+c.name)
        require(np.isfinite(out).all(),'Non-finite output')
        a=dict(zip(columns,out.T))
        a['settled']=((abs(a['settled_W']-230)<11.5)&(a['trip_cycle']<0)).astype(int)
        return a


def compact(c,a,samples):
    return dict(scenario=c.name,steps=samples,rows=len(a['peak_W']),
       over_300=int(sum(a['peak_W']>300)),rolling_over_300=int(sum(a['rolling_W']>300)),
       above_325=int(sum(a['bus_max_V']>325)),negative=int(sum(a['bus_min_V']<0)),
       trips=int(sum(a['trip_cycle']>=0)),settled=int(a['settled'].sum()),
       **{k:round(float((min if 'min' in k else max)(a[k])),6) for k in COLS if k not in
          ('settled_W','trip_cycle','peak_cycle')})


def write_grid(path,a):
    save(path,[dict(case=i+1,**{k:r[k] for k in ['bank','source_row','vin','ohm','Lseries_mH',
        'delay_cycles','bank_initial_V']},**{k:round(float(v[i]),6) for k,v in a.items()})
        for i,r in enumerate(MATRIX)])


def challenges():
    return [
        BASE,replace(BASE,name='R4S off',mode='off'),DESIGN,replace(DESIGN,name='off',mode='off'),
        replace(DESIGN,name='early comparison',trip=310.854678),
        replace(DESIGN,name='extra four cycles',delay=4),
        replace(DESIGN,name='lost feedback',mode='lost'),
        replace(DESIGN,name='stuck source',mode='stuck'),
        replace(DESIGN,name='four cycles after detection',mode='late'),
        replace(DESIGN,name='D206 open',diode=1e6),
        replace(DESIGN,name='D206 or R short',direct=1.22,damped=0,conductance=G),
        replace(DESIGN,name='one R open',parallel=110),
        replace(DESIGN,name='two R open',parallel=220),
        replace(DESIGN,name='all R open',parallel=1e12),
        replace(DESIGN,name='C35 open',damped=0,conductance=G),
        replace(DESIGN,name='C36 open proxy',direct=.01),
        replace(DESIGN,name='L1 preloaded off',mode='off',initial=3),
        replace(DESIGN,name='both preloaded off',mode='off',initial=3,preload=230),
        replace(DESIGN,name='aux loss proxy',mode='off',initial=3,injection=0),
        replace(DESIGN,name='D206 open L1 preloaded off',mode='off',initial=3,diode=1e6),
        replace(DESIGN,name='D8 open off',mode='off',d8=1e6)]


def trial(out,work):
    engine=Solver(work)
    unique=np.unique(INPUT[:,[1,2,4]],axis=0)
    require(len(unique)==108,'State grid')
    off_inputs=np.array([[125,r,l,0,v] for r,l,v in unique])
    interruption=[]
    for design,initial,pre in product((BASE,DESIGN),(0,1.5,3),(0,230)):
        c=replace(design,mode='off',initial=initial,preload=pre)
        a=engine.run(c,128,off_inputs)
        interruption.append(dict(L1_initial_A=initial,preload_W=pre,**compact(c,a,128)))
    save(out/'interruption.csv',interruption)
    results=[]
    extremes=[]
    compare=[]
    for c in challenges():
        n=128 if c.name in ('R4S','R4S off','R4D','off','both preloaded off') else 48
        a=engine.run(c,n)
        rec=compact(c,a,n)
        print(c.name,*[rec[k] for k in ('peak_W','rolling_W','bus_max_V','bus_min_V','over_300',
              'above_325','settled','residual_uJ')],flush=True)
        results.append(rec)
        if c.name in ('R4D','off','R4S','R4S off','both preloaded off'):
            coarse=engine.run(c,32)
            compare.append(dict(scenario=c.name,
                  **{k:round(float(max(abs(a[k]-coarse[k]))),7) for k in ['peak_W','rolling_W','bus_max_V','bus_min_V']},
                  changed_class=int(sum((a['peak_W']>300)!=(coarse['peak_W']>300)))))
        if c.name in ('R4D','off','both preloaded off'):
            tag={'R4D':'normal','off':'off','both preloaded off':'preloaded'}[c.name]
            write_grid(out/(tag+'-cases.csv'),a)
            idx=int(a['peak_W'].argmax())
            waveform=np.zeros((520,15))
            engine.run(c,n,INPUT[idx:idx+1],waveform)
            save(out/(tag+'-trace.csv'),[dict(case=idx+1,**dict(zip(TRACE,np.round(row,7)))) for row in waveform])
        for k in ('peak_W','bus_max_V','D206_A','D8_A','damping_mJ','resistor_peak_W','residual_uJ'):
            idx=int(a[k].argmax())
            extremes.append(dict(scenario=c.name,metric=k,case=idx+1,
                **{key:round(float(values[idx]),6) for key,values in a.items()}))
    save(out/'transfer-summary.csv',results)
    save(out/'transfer-extremes.csv',extremes)
    save(out/'resolution.csv',compare)
    save(out/'scenarios.csv',[vars(c) for c in challenges()])
    # No initial filter current or drive. Compare every old case with the
    # independent closed-form, unidirectional-source-free series RLC calculation.
    original=replace(BASE,mode='off',conductance=1/495000,injection=0)
    # Compare first peaks. The exact control has no clamp and is unsuitable after reversal.
    old=engine.run(original,128)
    exact,_,_=analytical(INPUT[:,1],INPUT[:,2]*1e-3*3.18/3.2,INPUT[:,4],4.4e-6,495000)
    diff=abs(exact.max(axis=0)-old['peak_W'])
    require(np.array_equal(old['peak_W']>300,exact.max(axis=0)>300),'Passive comparison')
    stats={'maximum_first_peak_error_W':float(diff.max()),'rows':len(diff),
            'above_300':int(sum(old['peak_W']>300))}
    print(stats,flush=True)
    # All input combinations at each endpoint, with an independent early trip screen.
    corners=[]
    for a,b,r,l,t,vf in product((.95,1.05),(.95,1.05),(.97,1.03),(1.98,2.42),(2.876,3.543),(.8,1.7)):
        c=Bank('endpoint',.22*a,b,r*220/3,l,t,vf,trip=310.854678)
        result=compact(c,engine.run(c,24),24)
        corners.append(dict(case=len(corners)+1,C36_uF=c.direct,C35_uF=b,parallel_ohm=round(c.parallel,6),
                L1_mH=l,T2_uH=t,D206_V=vf,**result))
    save(out/'corners.csv',corners)
    critical=[]
    for key in ('peak_W','rolling_W','bus_max_V','bus_min_V','D206_A','damping_mJ','settled'):
        row=(min if key in ('bus_min_V','settled') else max)(corners,key=lambda x:x[key])
        if row['case'] in [r['case'] for r in critical]:
            continue
        c=Bank('refined',row['C36_uF'],row['C35_uF'],row['parallel_ohm'],row['L1_mH'],
               row['T2_uH'],row['D206_V'],trip=310.854678)
        critical.append(dict(case=row['case'],**compact(c,engine.run(c,128),128)))
    save(out/'refined.csv',critical)
    audit=dict(control=stats,hold=True,nominal_cases=sum(r['rows'] for r in corners),
               **{k:sum(r[k] for r in corners) for k in ['over_300','rolling_over_300','above_325','negative','trips','settled']},
               **{k:(min if 'min' in k else max)(r[k] for r in corners)
                  for k in ['peak_W','rolling_W','bus_max_V','bus_min_V','D206_A','damping_mJ','residual_uJ']})
    (out/'endpoints.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(audit)


def verify(method,folder=OUT):
    cli=argparse.ArgumentParser()
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory() as d:
        work=Path(d)
        out=work/'results'
        out.mkdir()
        method(out,work)
        for p in out.iterdir():
            if args.write:
                folder.mkdir(exist_ok=True,parents=True)
                (folder/p.name).write_bytes(p.read_bytes())
            else:
                require(p.read_bytes()==(folder/p.name).read_bytes(),'Stale '+p.name)


if __name__=='__main__':
    verify(trial)
