"""C3 loss of head. Energy, finite film ESL, failure and decay screens.
The high-voltage release stays blocked. Requires SciPy and the B3 example.
"""
import csv
from itertools import product
from math import exp, log, sqrt
from pathlib import Path
import sys

import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "pa300-b3"))
import disconnect

def rows(name):
    with (ROOT/"checks"/(name+".csv")).open() as f:
        return [{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]

def save(name, columns, data):
    with (ROOT/"checks"/(name+".csv")).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns.split())
        for r in data:
            if len(r)!=len(columns.split()) or not np.isfinite(r).all():
                raise ArithmeticError(r)
            w.writerow([f"{v:.11g}" for v in r])

def bulk():
    # SAME old D8-only cases and integration, plus minimum initial-tolerance
    # capacitance. No credit for bleeders. Does not include connection ESL.
    source = [r for r in rows("../../pa300-b3/disconnect") if r["dump_us"]<0]
    if len(source)!=96:
        raise ValueError("Incomplete reference")
    out = []
    for r,n in product(source,(1,2)):
        v,i,l,c,k,t = (r[x] for x in ("initial_V","initial_A","L1_mH","residual_nF","knee_V","drive_us"))
        cn = c + n*2090
        got = disconnect.transient(v,i,l,cn,k,t,-1)
        # Bound work entering before shutoff using di/dt <= Vs/L.
        work = 437.5*t*1e-6*(i+437.5*t*1e-6/(2*l*1e-3))
        ceiling = sqrt(v*v + (l*1e-3*i*i + 2*work)/(cn*1e-9))
        if got[7]>ceiling+1e-4 or got[11]!=0:
            raise ArithmeticError((got,ceiling))
        out.append([v,i,l,c,k,t,n,r["peak_V"],got[7],got[8],got[10],got[-1],ceiling])
    save("bulk","initial_V initial_A L1_mH stray_nF knee_V drive_us films C2_V C3_V peak_A zero_us balance_nJ bound_V",out)
    for n in (1,2):
        sub=[x for x in out if x[6]==n]
        print("Bulk",n,len(sub),max(x[8] for x in sub),max(x[-1] for x in sub),flush=True)

def modes(matrix, y0, source):
    dc = np.linalg.solve(matrix,-source)
    lam, vec = np.linalg.eig(matrix)
    if max(lam.real)>=0:
        raise ArithmeticError(lam)
    weights = vec * np.linalg.solve(vec,y0-dc)
    def at(t):
        return dc + (weights @ np.exp(lam*t)).real
    def upper(start, end, index):
        # Maximum of slow terms sampled on a grid plus an interpolation
        # error bound. Bound the fast oscillatory pair at the LEFT edge
        # of each cell by its exponentially decaying absolute envelope.
        high = abs(lam.imag)>1e6
        if high.sum()!=2:
            raise ArithmeticError(lam)
        grid = np.linspace(start,end,1001)
        dt = grid[1]-grid[0]
        slow = lam[~high]
        a = weights[index,~high]
        y = dc[index] + (a@np.exp(np.outer(slow,grid))).real
        err = sum(abs(a*slow**2))*dt**2/8
        fast = abs(weights[index,high]) @ np.exp(np.outer(lam[high].real,grid[:-1]))
        return max(np.maximum(y[:-1],y[1:])+err+fast)
    return at,upper

def edge(v,i,l_mh,c_nf,n,esl_nh,drive_us,ic=0):
    # A local stray capacitor remains at the connector. The film bank
    # sits behind the combined inductance of leads and board. D8 omitted.
    # State [choke A, terminal V, film A, film V]. A simultaneous load
    # opening leaves capacitive voltages and inductor currents continuous.
    l,c,ls,cf = l_mh*1e-3,c_nf*1e-9,esl_nh*1e-9,n*2090e-9
    rs = .030/n
    a = np.array([[-.21/l,-1/l,0,0],[1/c,-1/(c*495000),-1/c,0],
                  [0,1/ls,-rs/ls,-1/ls],[0,0,1/cf,0]])
    x = np.array([i,v,ic,v-rs*ic])
    high, lower, imax, error = v,v,i,0
    # Audit early samples as well as an analytic upper bound on both peaks.
    # A measured peak above 340 disqualifies even if the rest of the model
    # is invalid. An upper bound above 340 alone is inconclusive.
    def segment(a,x,src,stop,cut=False):
        nonlocal high,lower,imax,error
        at,up = modes(a,x,src)
        if cut:
            stop=brentq(lambda t:at(t)[0],0,stop,xtol=1e-16)
        j = len(x)-3
        high=max(high,up(0,stop,j))
        if not j==0:
            imax=max(imax,up(0,stop,0))
        t=np.linspace(0,min(stop,2*np.pi*sqrt(ls*c)),257)
        lower=max(lower,*(at(u)[j] for u in t),at(stop)[j])
        # Cross-check each segment with a matrix exponential.
        m=np.zeros((len(x)+1,len(x)+1))
        m[:-1,:-1],m[:-1,-1]=a,src
        ref=(expm(m*stop)@np.r_[x,1])[:-1]
        error=max(error,max(abs(ref-at(stop))))
        return at(stop),stop
    if drive_us:
        x,_=segment(a,x,np.array([437.5/l,0,0,0]),drive_us*1e-6)
    x,dt=segment(a,x,np.zeros(4),180e-6,True)
    # Rectifiers block reverse choke current. Continue with the residual
    # LC network for another 25 us instead of ending at the first zero.
    segment(a[1:,1:],x[1:],np.zeros(3),25e-6)
    if lower>high+1e-6 or error>1e-4:
        raise ArithmeticError((lower,high,error))
    return [v,i,l_mh,c_nf,n,esl_nh,drive_us,ic,lower,high,imax,drive_us+1e6*dt,error]

def fast():
    data=[]
    conditions = [(0,103,3.12,0),(0,336,.9,0)]
    records = rows("limited")+rows("spread")+rows("extended")
    if max(x["cycles"] for x in records)!=360:
        raise ValueError("Need tuned long runs")
    for load in (34,300,375):
        sub=[x for x in records if x["ohm"]==load]
        # Pair extrema even if they were observed at different times.
        conditions.append((load,max(x["board_V"] for x in sub),
                           max(x["L1_peak_A"] for x in sub),-max(x["film_peak_A"] for x in sub)))
    for (load,v,i,ic),l,c,n,esl,t in product(conditions,(1.76,2.64),(.5,5,47,100),(1,2),(15,50,100),(0,2,5,10)):
        data.append([load,*edge(v,i,l,c,n,esl,t,ic)])
    save("edge","load_ohm initial_V initial_A L1_mH stray_nF films loop_nH drive_us film_initial_A sample_V bound_V bound_A zero_us check_error",data)
    for old,t in product((True,False),(0,2,5,10)):
        sub=[x for x in data if (x[0]==0)==old and x[7]==t]
        print("Legacy" if old else "Limited",t,len(sub),sum(r[9]>340 for r in sub),
              sum(r[10]>340 for r in sub),max(r[9] for r in sub),max(r[10] for r in sub),
              max(r[11] for r in sub),flush=True)

def decay():
    data=[]
    for cn,k,paths,v in product((4180,4620),(.99,1.01),(1,2),(320,340)):
        r=990000*k/paths
        tau=r*cn*1e-9
        data.append([v,cn,paths,r,tau,tau*log(10),tau*log(100),.5*cn*1e-6*v*v,v*v/r])
    save("decay","initial_V bank_nF paths equivalent_ohm tau_s tenth_s hundredth_s stored_mJ initial_W",data)

if __name__=="__main__":
    bulk()
    fast()
    decay()
