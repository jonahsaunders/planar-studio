"""Offline small-signal B3 compensation study. No hardware or PWM output."""
from pathlib import Path
from itertools import product
import csv
import numpy as np
from scipy.linalg import expm

BASE = Path(__file__).resolve().parent
TS = 1/130000
SCENARIOS = [(0,0),*product((.5,1,2,5,10), repeat=2),(20,20),(30,30),(50,50),(100,100)]
PLANT = list(product((.8,1.,1.2),(.9,1.,1.1),(.75,1.,1.25),(50e-6,200e-6,.001),(3,8,16,25,40)))


def half_steps(plant, sensor):
    a,b = sensor
    m = np.zeros((len(plant),7,7))
    for mat,(lc,cb,lh,lag,neg) in zip(m,plant):
        l,c,h = .0022*lc,47e-9*cb,.0015*lh
        mat[0,[0,1,6]] = [-1.6/l,-1/l,1/l]
        mat[1,:3] = [1/c,-1/(50000*c),-1/c]
        mat[2,1:4] = [1/h,-12.5/h,(12+neg)/h]
        mat[3,2:4] = [1/lag,-1/lag]
        if a:
            mat[4,[0,4]] = [1e6/a,-1e6/a]
            mat[5,[2,5]] = [1e6/b,-1e6/b]
    return expm(m*TS/2)


def delayed(z, sensor, delay):
    # Delay queue stores past source commands. Split half-period updates at mid-sample.
    d = int(np.ceil(delay))
    g = np.zeros((len(z),7+d,7+d))
    g[:,6,6] = 1
    g[:,-1,6] = 1
    for j in range(7,6+d):
        g[:,j,j+1] = 1
    h, v = z[:,:6,:6], z[:,:6,6]
    g[:,:6,:6] = h@h
    if sensor[0] == 0:
        g[:,4:6,:] = 0
    g[:,:6,7] = (h@v[:,:,None])[:,:,0]
    g[:,:6,7+int(d!=delay)] += v
    return g


def radii(g,sensor,gains):
    kp,ki,ko = gains
    u,v = (4,5) if sensor[0] else (0,2)
    a = g.copy()
    a[:,6,u] = -ki*TS
    a[:,-1,u] = -kp
    a[:,-1,v] = -ko
    return abs(np.linalg.eigvals(a)).max(1)

def compensate(g, sensor, gains, factor):
    # First-order inverse of the two sensor poles using a backward difference.
    # Last two coordinates hold previous sensor samples.
    if not sensor[0] or factor == 0:
        return radii(g,sensor,gains)
    kp,ki,ko = gains
    n = g.shape[1]
    a = np.zeros((len(g),n+2,n+2))
    a[:,:n,:n] = g
    for i,(u,k,tau) in enumerate([(4,kp,sensor[0]),(5,ko,sensor[1])]):
        lead = factor[i] * tau*1e-6/TS
        a[:,n+i,u] = 1
        a[:,n-1,u] = -k*(1+lead)
        a[:,n-1,n+i] = k*lead
        if i==0:
            a[:,6,u] = -ki*TS*(1+lead)
            a[:,6,n+i] = ki*TS*lead
    return abs(np.linalg.eigvals(a)).max(1)

def study():
    nominal = (21,120000,30)
    # Include opposite sensor calibration errors, independently down to -20% or up to +20%.
    factors = [(.8,.8),*product((.64,.96), repeat=2)]
    with (BASE.parent/"planar-plasma-300w"/"analysis"/"sensors.csv").open() as file:
        original = list(csv.DictReader(file))
    rows = []
    for sensors in SCENARIOS:
        z = half_steps(PLANT,sensors)
        for delay in (1,1.5,2,2.5,3):
            g = delayed(z,sensors,delay)
            old = radii(g,sensors,(25,150000,27))
            b2 = original[len(rows)]
            if int((old<1).sum()) != int(b2["stable"]) or abs(max(old)-float(b2["max_rho"]))>1e-8:
                raise ArithmeticError("B2 baseline mismatch")
            spectra = np.stack([compensate(g,sensors,nominal,x) for x in factors])
            rows.append([*sensors,delay,len(old),int((old>=1).sum()),int((spectra[0]>=1).sum()),
                         float(spectra[0].max()),int((spectra[1:]>=1).sum()),float(spectra[1:].max()),
                         1+2*.8*max(sensors)*1e-6/TS])
    with (BASE/"control.csv").open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(["IL_us","electrode_us","latency","cases","B2_unstable","B3_unstable","B3_rho",
                    "unstable_at_four_error_corners","worst_error_rho","nyquist_sensor_gain"])
        w.writerows(rows)
    print("Plant cases, B2 and B3 unstable, error-corner unstable",*[sum(r[i] for r in rows) for i in [3,4,5,7]])
    print("Worst B3 spectral radius nominal and with calibration error",max(r[6] for r in rows),max(r[8] for r in rows))


if __name__ == "__main__":
    study()
