#!/usr/bin/env python3
"""Second opinion on pbsim: the same power stage at a fixed duty in ngspice, compared waveform figure by figure."""
import subprocess,sys,re
from final import F
def pb(D,Rl,dt,**k):
    d=dict(F);d.update(Dfix=D,Rl=Rl,Nlad=0,trel=0,xc=250,vcc0=1000,tstop=2200e-6,tm=2000e-6,dt=dt,loss=1,roll=0);d.update(k)
    o=subprocess.run(['./pbsim']+[f'{a}={b}' for a,b in d.items()],capture_output=True,text=True).stdout
    r={x.split('=')[0]:float(x.split('=')[1]) for x in o.split('\n')[0].split() if '=' in x};r['bal']=re.search(r'error (\S+)',o)[1];return r
def ng(D,Rl):
    f=F;ts=1/f['fosc'];on=D*ts;n=f['Ns']/f['Np'];tr=5e-9
    d=f"""* PlasmaBridge R5 power stage, fixed duty
.options method=gear maxord=2 reltol=2e-3 abstol=1e-7 vntol=1e-4 chgtol=1e-13 itl4=100 itl1=500 gmin=1e-10 rshunt=1e10
VIN vs 0 120
RSRC vs bus .02
CB bus 0 20u ic=120
VGA ga 0 PULSE(0 5 0 {tr} {tr} {on-tr} {2*ts})
VGB gb 0 PULSE(0 5 {ts} {tr} {tr} {on-tr} {2*ts})
S1 bus l1 ga 0 SM
S4 l2 0 ga 0 SM
S2 l1 0 gb 0 SM
S3 bus l2 gb 0 SM
.model SM SW(RON={f['Rds']} ROFF=1e7 VT=2.5 VH=0.5)
.model BD D(IS=1e-11 N=1.2 RS=.02 CJO=400p VJ=.7 M=.5)
DB1 l1 bus BD
DB2 0 l1 BD
DB3 l2 bus BD
DB4 0 l2 BD
RSNP l1 sn 22
CSNP sn l2 {f['Csp']}
LLK l1 p1 {f['Llk']}
RP p1 p2 {f['Rpri']}
LM p2 l2 {f['Lm']}
ET a0 b p2 l2 {n}
VSN a0 a0x 0
FT p2 l2 VSN {n}
RS a0x a {f['Rsec']}
CW a b {f['Cw']}
CPS1 p2 a {f['Cps']/2}
CPS2 l2 b {f['Cps']/2}
.model SIC D(IS=2e-15 N=2.2 RS=.16 CJO=117p VJ=2 M=.45)
DA a rp SIC
DB b rp SIC
DC rn a SIC
DD rn b SIC
.model UF D(IS=1e-9 N=1.9 RS=.3 CJO=18p VJ=.6 M=.35)
DCL rp cc UF
CCL cc rn {f['Ccl']} ic=1000
RCL cc x {f['Rcl']}
LP rp x1 660u
RLP x1 x .18
LN sg n1 660u
RLN n1 rn .18
CPLP rp x 4p
CX x cx {f['Cx']} ic=250
RX cx om {f['Rx']}
RXB x om {f['Rxb']}
CXD x om {f['Cxd']} ic=250
.model STR D(IS=4.9e-10 N=16 RS=.336 CJO=9p VJ=4.8 M=.4)
DSTR x out STR
RBS x out 160meg
RHV out om 200meg
COUT out om 100p
RSH om sg .05
RG sg 0 1meg
CY sg 0 2.2n
LCAB out g 1u
RL g om {Rl}
.tran 5n 2.2m 2m 5n uic
.control
run
let vo=v(out)-v(om)
let vr=v(rp)-v(rn)
let ps=120*vin#branch*(-1)
meas tran Vo avg vo from=2.0m to=2.2m
meas tran Io avg i(LP) from=2.0m to=2.2m
meas tran Imx max i(LP) from=2.0m to=2.2m
meas tran Imn min i(LP) from=2.0m to=2.2m
meas tran Vrp max vr from=2.0m to=2.2m
meas tran Prms rms i(LLK) from=2.0m to=2.2m
meas tran Pin avg ps from=2.0m to=2.2m
let vc=v(cc)-v(rn)
meas tran Vcl avg vc from=2.0m to=2.2m
.endc
.end
"""
    open('/tmp/x.cir','w').write(d);o=subprocess.run(['ngspice','-b','/tmp/x.cir'],capture_output=True,text=True);t=o.stdout+o.stderr
    r={m[1].lower():float(m[2]) for m in re.finditer(r'^(\w+)\s*=\s*([-\d.eE+]+)',t,re.M)}
    if 'vo' not in r: print(t[-1500:]);return None
    return r
if __name__=='__main__':
    for D,Rl in((.45,271),(.18,33.3),(.45,163)):
        a=pb(D,Rl,1.25e-9);b=ng(D,Rl)
        if not b: continue
        e=a['Vo']**2/Rl/a['Pin'];g=b['vo']**2/Rl/b['pin']
        print(f"D {D} load {Rl} ohm, pbsim energy balance error {a['bal']} %")
        for nm,x,y in(('output V',a['Vo'],b['vo']),('choke current A',a['Io'],b['io']),('choke ripple A pp',a['Ipp'],b['imx']-b['imn']),('rectifier peak V',a['Vrect_pk'],b['vrp']),('clamp V',a['Vclamp'],b['vcl']),('primary A rms',a['Ipri_rms'],b['prms']),('input W',a['Pin'],b['pin']),('efficiency %',100*e,100*g)): print(f"   {nm:20s} pbsim {x:9.4g}   ngspice {y:9.4g}   {100*(x-y)/y:+.2f} %")
