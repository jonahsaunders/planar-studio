"""Independent passive model check. No hardware interfaces, no switching or control."""
from pathlib import Path
import csv,json
import numpy as np
base=Path(__file__).resolve().parent.parent
review=base/'review'
with (review/'bank-comparison.csv').open(encoding='utf8') as f: cases=list(csv.DictReader(f))
def col(key):return np.array([float(a[key]) for a in cases])
assert len(cases)==648
r=col('ohm')
C=4.4e-6
L=col('Lseries_mH')*1e-3*3.18/3.2
V0=col('bank_initial_V')
# Independent analytic solution for capacitor + bleeder and series R,L at zero source.
# It omits the rectifier/filter path entirely. The first pulse of a positive bank
# dominates before polarity reversal. This checks the stored-energy hypothesis.
a=1/(495000*C)
b=(r+.8)/L
disc=np.sqrt(((a-b)/2)**2-1/(L*C)+0j)
s1=-(a+b)/2+disc
s2=-(a+b)/2-disc
assert np.min(abs(s1-s2))>0
def integral(z,time):return np.expm1(z*time)/z
t=(np.arange(521)/130000)[:,None]
energy=r*(V0/(L*(s1-s2)))**2*(integral(2*s1,t)-2*integral(s1+s2,t)+integral(2*s2,t))
assert np.max(abs(energy.imag))<1e-8
assert np.all(energy.real[-1]<=C*V0**2/2+1e-10)
P=np.diff(energy.real,axis=0)*130000
p=P.max(axis=0)
ref=col('zero_drive_max_cycle_W')
nom=col('normal_max_cycle_W')
hi=col('normal_128_W')
hi_off=col('zero_drive_128_W')
assert np.isfinite(p).all()
report={'description':'Independent passive linear discharge screen. Exact per-period integral. L1 and the command path omitted. No plasma or hardware model.',
        'series_L_scale':3.18/3.2,'bank_capacitance_F':C,'cycles':520,'bin_hz':130000,'groups':{}}
for name,s in [('high',slice(0,324)),('low',slice(324,648))]:
    report['groups'][name]=dict(input_rows=len(r[s]),nominal_over=int(sum(nom[s]>300)),disabled_over=int(sum(ref[s]>300)),nominal_128_over=int(sum(hi[s]>300)),disabled_128_over=int(sum(hi_off[s]>300)),both_128_over=int(sum((hi[s]>300)&(hi_off[s]>300))),disagreements_128_vs_analytic=int(sum((hi_off[s]>300)!=(p[s]>300))),max_abs_peak_difference_128_W=round(float(np.max(abs(p[s]-hi_off[s]))),3),analytic_over=int(sum(p[s]>300)),analytic_max_cycle_W=round(p[s].max().item(),3),nominal_and_disabled_over=int(sum((nom[s]>300)&(ref[s]>300))),classification_disagreements=int(sum((ref[s]>300)!=(p[s]>300))),max_abs_peak_difference_W=round(float(np.max(abs(p[s]-ref[s]))),3))
with (review/'passive-check.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['bank','source_row','max_cycle_W','peak_bin_1_based','first_bin_over_300W_1_based','over_300W'])
    for i,row in enumerate(cases):
        w.writerow([row['bank'],row['source_row'],round(float(p[i]),5),int(P[:,i].argmax())+1,int((P[:,i]>300).argmax())+1 if p[i]>300 else '',int(p[i]>300)])
(review/'passive-check.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print(report)
