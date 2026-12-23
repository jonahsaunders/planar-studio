from final import *
def core(Bpk,Ve=11500,f=1e5,k=None): # N87 100C approx: 375 kW/m3 at 100 kHz 200 mT, beta 2.6
    return 375e3*(Bpk/.2)**2.6*(f/1e5)**1.5*Ve*1e-9
def choke(dI,I,n=6,f=2e5): # Kool Mu/sendust 125u  P[mW/cm3]=~ 45*B[kG]^2*f[kHz]^1.46/ (scaled) , Ve .96 cm3
    H=13.66*I; L=220e-6/(1+(H/50)**1.8); B=L*dI/2/(45*23.2e-6)
    P=91.6*(B*10)**2.2*(f/1e3)**1.63/ 10  # mW/cm3, Magnetics Kool Mu fit /10 for unit check
    return B,n*P*.96e-3
for lab,k in {'300W 285V 1.05A':dict(Rl=271,Iset=1.052),'300W 100V 3A':dict(Rl=33.3,Iset=3),'150W 285V .53A':dict(Rl=540,Iset=.53),'500W 285V 1.75A':dict(Rl=163,Iset=1.75),'NASA 270R 1.05A 110Vin':dict(Rl=271,Iset=1.052,Vin=110),'130Vin':dict(Rl=271,Iset=1.052,Vin=130)}.items():
    d=run(**k,Nlad=0,trel=0,tstop=1200e-6,tm=1100e-6,dt=1.25e-9,loss=1,str=1,xc=300,vcc0=1000)
    Bs=120*d['D']/(2*110e3)/(2*F['Np']*225e-6)
    P={l.split()[0]:float(l.split()[1]) for l in d['raw'] if ' W ' in l}
    d2=sum(P.get(x,0) for x in('DA','DB','DC','DD'));fets=sum(P.get('Q%d'%i,0) for i in(1,2,3,4));bd=sum(P.get('BD%d'%i,0) for i in(1,2,3,4))
    print(f"{lab}: Vo {d['Vo']:.0f} I {d['Io']:.3f} pp {d['Ipp']:.2f} min {d['Imin']:.2f} Pout {d['Pout']:.1f} eff {d['eff']:.4f} D {d['D']:.2f} Vrpk {d['Vrect_pk']:.0f} Ipk {d['Ipri_pk']:.0f} rms {d['Ipri_rms']:.2f} Bpk {d['Bpk']:.2f}| SiC {d2:.1f} string {sum(v for q,v in P.items() if q[:2]=='DS'):.1f} FET {fets:.1f} BD {bd:.1f} RP {P['RP']:.1f} RS {P['RS']:.1f} RCL {P.get('RCL',0):.1f} RX {P.get('RX',0):.1f} RXB {P.get('RXB',0):.1f} LLK {P['LLK']:.1f} DCL {P.get('DCL',0):.1f} RSNS {P.get('RSNS',0):.1f} choke {choke(d['Ipp'],d['Io'])[0]:.3f}T xfmr {core(Bs,f=1.1e5):.2f}W")
