"""Exploratory, single-event model. No stimulus for physical hardware."""
from engine import Engine
import numpy as np
from pathlib import Path
import itertools,csv,json,math
OUT=Path(__file__).resolve().parent
def net(v=120,lp=3.2,n=49,k=.94,c=100,cap=3.3,rd=.25,step=2,bus=230,ton=9,on=True,arc=0,inter=8,rs=0.6,bl=0,charging=True,fly=True,leak=45,snub=True,snL=12,snC=10,pkg=5,**kw):
    # Initial condition after a long idle. 20k charge path, 660k static discharge.
    vi=v*(660/680) if charging else 0
    return f"""PA300ONE S1 / series pulse injection / design review only
.options reltol=0.0002 abstol=1n gmin=1e-12 method=gear maxord=2
Vcharge rail 0 {v}
R201 rail tap {'10k' if charging else '1T'}
R202 tap d 10k
R203 d half 330k
R204 half 0 330k
C201 d ct {cap}u ic={vi}
Lesr ct cl {leak}n
Resr cl p {rd-0.1}
{'D201 p 0 fast' if fly else '* reset open'}
.model fast D(Is=10n Rs=.055 N=1.45 Cjo=160p Tt=18n)
Rw pr p 0.10
Lpri 0 pr {lp}u ic=0
Lsec hot inner {lp*n*n}u ic=0
K2 Lpri Lsec {k}
Rs inner bank {rs}
Cbank bank 0 4.4u ic={bus}
Rbleed bank 0 495k
D8 0 bank TV
.model TV D(BV=391 IBV=5m Rs=3.3 Cjo=1n)
Cstray hot 0 {c}p ic={bus}
Cwind hot p {inter}p ic={bus}
Rair hot 0 100Meg
Vtrigger gate 0 PULSE(0 {12 if on else 0} 1u 90n 90n {ton}u 100u)
Lpackage d die {pkg}n
Bq die src I=V(die,src)*(.00000001+0.5*(1+tanh((v(gate)-6)/.52))/.040)
Lsource src pad {pkg}n
Ltrace pad 0 {28-pkg}n
Coss die src 1.8n ic={vi}
{(f'R212 d rc1 2.2'+chr(10)+f'Lsn rc1 rc2 {snL}n'+chr(10)+f'C210 rc2 pad {snC}n ic={vi}') if snub else '* snubber omitted'}
Dbody src die fast
D202 0 d protection
.model protection D(BV=172 IBV=1m Rs=1.8 Cjo=500p)
{('Sgap hot contact hot 0 swarc'+chr(10)+'Rgap contact 0 '+str(arc)+chr(10)+'.model swarc SW(Ron=1 Roff=1e11 Vt='+str((bl-20)/2)+' Vh='+str((bl+20)/2)+')') if arc else ''}
.ic v(die)={vi} v(d)={vi} v(ct)=0 v(pr)=0 v(bank)={bus} v(hot)={bus} v(inner)={bus}
.tran {step}n 21u 0 {step}n uic
.end
"""
def run(lib,**cfg):
    t,h,b,d,j,coil,sec,q,vg=lib.run(net(**cfg),'time v(hot) v(bank) v(die) lpackage#branch lpri#branch lsec#branch v(src) v(gate)')
    assert t[-1]>=20.99e-6 and all(np.isfinite(x).all() for x in (t,h,b,d,j,coil,sec,q))
    peak=np.max(h)
    n=cfg.get('n',49)
    lp=cfg.get('lp',3.2)
    mag=lp*1e-6*(coil+cfg.get('k',.94)*n*sec)/(4*538e-6)
    metrics=dict(peak_V=peak,low_V=h.min(),primary_A=np.max(abs(coil)),switch_A=np.max(abs(j)),vds_V=np.max(d-q),bank_max_V=b.max(),bank_min_V=b.min(),swing_T=np.max(abs(mag)),hot_us_above_6k=np.sum(np.diff(t)[h[1:]>6000])*1e6,sec_A=np.max(abs(sec)),peak_us=t[h.argmax()]*1e6)
    return {a:round(float(b),6) for a,b in metrics.items()},(t,h,b,d,j,coil,sec,q,vg)
if __name__=='__main__':
    lib=Engine()
    print(lib.version)
    for cfg in [dict(on=False),{},dict(c=200),dict(c=30),dict(k=.88),dict(arc=100,bl=5000)]:
        print(cfg,run(lib,**cfg)[0])
