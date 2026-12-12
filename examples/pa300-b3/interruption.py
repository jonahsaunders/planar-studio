"""Short-circuit screen for L1 only. Excludes capacitor discharge and fault current in cables."""
import csv
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/"pa300-b2-review"))
from limits import GRID, N, period, short


def simulate():
    rows=[]
    # Use a lossless, continuously driven secondary as a separate high-slope scenario.
    # Neither the B2 duty nor the active load regulator is assumed to survive a fault.
    for volts in (100,150,200,250,300,335):
        for vin,l,c,h,heat in GRID:
            duty,state,ron=period(vin,l,c,h,heat,volts**2/300,300)
            fixed=short(vin,l,ron,duty,state[0,0])
            peak=max(state[:,0])
            slope=vin*N/(l*1000)  # A per microsecond, if L1 maintains the specified inductance
            rows.append([volts,vin,l,c,h,heat,duty,peak,fixed,(4-peak)/slope,
                         *(peak+slope*t for t in (.5,1,2,4,8))])
    with (BASE/"interruption.csv").open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow("initial_load_V vin L1_mH Chead_nF Lhead_mH hot_x duty initial_peak_A fixed_4A_us continuous_4A_us A_0p5us A_1us A_2us A_4us A_8us".split())
        writer.writerows([[f"{v:.9g}" for v in row] for row in rows])
    print(len(rows),"points, shortest fixed and continuous times to 4 A (us)",
          min(r[8] for r in rows),min(r[9] for r in rows))
    for i in range(10,15):
        print("max A, cases reaching 4 A",max(r[i] for r in rows),sum(r[i]>=4 for r in rows))


if __name__=="__main__":
    simulate()
