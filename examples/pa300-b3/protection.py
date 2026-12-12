"""PA300 B3 offline design constraints. No hardware interface, control or arc model."""
import csv
from itertools import product
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

HERE = Path(__file__).resolve().parent
B2 = HERE.parent / "planar-plasma-300w" / "analysis"
FS = 130000


def read(name):
    with (B2/name).open() as f:
        return list(csv.DictReader(f))


def save(name,keys,rows):
    with (HERE/(name+".csv")).open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(keys.split())
        w.writerows([[f"{x:.9g}" for x in row] for row in rows])


def bootstrap():
    # Rail is specified at the driver pins. The effective capacitance is swept
    # separately from its catalog value. Negative HS excursion can overcharge HB.
    rows=[]
    for v,q,c,rd,other,t,vf in product((14.55,15,15.45),(180,270,350,400),(.35,.6,1,1.1),
                                       (2.09,2.31),(.2,1.5),(1,2,3.5),(.7,1.7)):
        r=rd+other
        recharge=math.exp(-t/(r*c))
        lost=(q*1e-9+(.00032+v/1e4)*.5/FS)/(c*1e-6)
        top=v-vf
        low=top-lost/(1-recharge)
        first=top*(1-math.exp(-20/(r*c)))
        # First-order charge from zero. Per-pulse resistor energy and steady recharge loss.
        surge=top/r
        energy=.5*c*top**2*rd/r
        heat=.5*c*1e-6*(top-low)**2*(1-recharge**2)*rd/r*FS
        rows.append([v,q,c,rd,other,t,vf,first,low,top+1.5,surge,energy,heat])
    save("bias","rail_V Q_nC Ceff_uF Rboot R_extra refresh_us Vf_V first_20us_V minimum_V upper_rail_V surge_A surge_uJ Rboot_W",rows)
    print("Bias",len(rows),"min initial/min steady/max upper, peak current/energy/heat",
          *[op(r[j] for r in rows) for j,op in enumerate((min,min,max,max,max,max),7)])


def damping():
    # B2 source-fed incremental model plus a series R-L-C branch. Both capacitors
    # start at source equilibrium. The two currents need independent states.
    mag=next(r for r in json.loads((B2/"magnetics.json").read_text()) if r["hz"]==FS)
    rows=[]
    for x in read("driven-ringing.csv"):
        q={k:float(v) for k,v in x.items()}
        leak=q["leakX"]*mag["Lsigma_H"]*3.5**2
        c=q["pF"]*1e-12
        for snub,ohm,lead in product((135,165),(142.5,157.5),(20,100)):
            ls=lead*1e-9
            m=np.array([[-q["Rseries"]/leak,-1/leak,0,0],
                        [1/c,0,-1/c,0],[0,1/ls,-ohm/ls,-1/ls],[0,0,1/(snub*1e-12),0]])
            lam,z=np.linalg.eig(m)
            a=np.linalg.solve(z,[q["Ipri"]/3.5,0,0,0])
            if lam.real.max()>=0:
                raise ArithmeticError("Unstable passive model")
            # Time grids nested to check peak sampling at 0.5 and 0.25 ns.
            v=((z[1]*a)@np.exp(np.outer(lam,np.arange(0,1.5e-6,.25e-9)))).real+437.5
            rows.append([q[k] for k in ("leakX","pF","Ipri","Rseries","peak_V")]+
                        [snub,ohm,lead,v.max(),v.max()-v[::2].max()])
    save("damping","leak_x pF Ipri Rseries undamped_V snub_pF R lead_nH peak_V refinement_V",rows)
    print("Damping",len(rows),max(r[-2] for r in rows),max(r[-1] for r in rows))


def diversion(paired=False):
    # Check the first current zero after interruption only. Positive electrode
    # diverted to its floating local return. No ionization or ignition waveform.
    rows=[]
    for x in read("gap-opening.csv"):
        v,i,c,l=[float(x[k]) for k in ("initial_V","initial_A","gap_pF","head_mH")]
        for stray,limit in product((20,100,500),(450,600)):
            def rhs(t,y):
                source,bus,current,gap,dump,energy=y
                di=(-.35*source-bus-1e6*min(source,0))/.0022
                # Sensitivity only. Model a second independent energy path at the head inlet.
                active = paired and t>=.25e-6
                upstream = max(0,bus-325)/2 if active else 0
                dv=(max(source,0)-current-bus/50000-max(0,bus-428.1)/2.601-upstream)/47e-9
                dj=(bus-gap-.5*current)/(.001*l)
                de=(current-max(0,dump))/(c*1e-12)
                # A stiff reverse branch avoids a discontinuous derivative at zero.
                # Only positive current is counted in the node and energy balances.
                dx=(gap-limit-5*dump-1e6*min(dump,0))/(stray*1e-9)
                return [di,dv,dj,de,dx,max(0,dump)*(limit+5*max(0,dump))]
            def jac(t,y):
                source,bus,current,gap,dump,_=y
                j=np.zeros((6,6))
                j[0,:2]=[-(.35+1e6*(source<0))/.0022,-1/.0022]
                j[1,:3]=[float(source>0)/47e-9,(-1/50000-float(bus>428.1)/2.601-float(paired and t>=.25e-6 and bus>325)/2)/47e-9,-1/47e-9]
                j[2,1:4]=np.array([1,-.5,-1])/(.001*l)
                j[3,[2,4]]=np.array([1,-float(dump>0)])/(c*1e-12)
                j[4,3:5]=np.array([1,-5-1e6*(dump<0)])/(stray*1e-9)
                j[5,4]=limit+10*dump if dump>0 else 0
                return j
            def stop(t,y):
                return y[2]
            stop.terminal=True
            stop.direction=-1
            sol=solve_ivp(rhs,[0,150e-6],[i,v,i,v-.5*i,0,0],method="BDF",jac=jac,
                          rtol=1e-7,atol=1e-10,events=stop,max_step=200e-9)
            if not sol.success or not sol.t_events[0].size:
                raise ArithmeticError((x,stray,limit))
            if max(sol.y[4]) < .01 or sol.y[5,-1] <= 0:
                raise ArithmeticError('Diversion did not conduct')
            rows.append([v,i,c,l,stray,limit,float(x["gap_at_stop"]),max(sol.y[3]),
                         max(sol.y[1]),max(sol.y[4]),sol.y[5,-1]*1e3,sol.t[-1]*1e6,
                         np.trapezoid(sol.y[1]*np.maximum(0,sol.y[1]-325)/2*(sol.t>=.25e-6),sol.t)*1e3 if paired else 0])
            if len(rows)%12==0:
                print(len(rows),"interruption cases",flush=True)
    save("paired" if paired else "diversion","initial_V initial_A gap_pF head_mH stray_nH knee_V B2_stop_V gap_peak_V bus_peak_V dump_peak_A dump_mJ zero_us inlet_mJ",rows)
    print("First interruption",len(rows),*[max(r[k] for r in rows) for k in range(7,13)])


def cooling():
    # Equal thermal loading and a separate heat path for a hypothetical damping unit.
    rows=[]
    for h,rr in product(read("heat.csv"),read("recovery.csv")):
        p=float(h["FET_W"])+float(rr["recovery_W"])
        old=float(h["Tj_C"])+float(rr["recovery_W"])*(float(h["plate_K_W"])+1.45/4)
        candidate=40+(p+12)*.08+p/4*1.0
        # 20 percent local imbalance changes only the hottest individual device term.
        uneven=40+(p+12)*.08+1.2*p/4
        rows.append([float(h[k]) for k in ("I_A","overlap_ns","Eoss_uJ","plate_K_W")]+
                    [float(rr["hard_events"]),float(rr["nC"]),p,old,candidate,uneven])
    save("cooling","A overlap_ns Eoss_uJ B2_plate_K_W events nC FET_W B2_Tj_C B3_Tj_C uneven_Tj_C",rows)
    print("Thermal",len(rows),*[max(r[k] for r in rows) for k in range(7,10)])


if __name__=="__main__":
    bootstrap()
    damping()
    cooling()
    diversion()
    diversion(True)
