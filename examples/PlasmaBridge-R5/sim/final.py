import subprocess
# Board values. T1 from magnetics/T1-study.json (6:32); 60 nH added for the bridge and T1 leads. X7R parts at their bias.
F=dict(Np=6,Ns=32,Lm=76e-6,Llk=.17e-6,Rpri=.074,Rsec=1.28,Cps=110e-12,fosc=220e3,Rb=5,tdly=300e-9,Nlad=6,Cs=6e-9,Cref=6e-9,Clad=5e-9,Ccl=2e-9,clx=1,Rcl=500e3,Cx=5e-9,Cxd=2e-9,Rx=1530,Rxb=501e3,Csn=0,Csp=1e-12,Cw=95e-12,Rds=.04,tcs=200e-9,lim0=1.594,lim1=.935)
def args(**k):
    d=dict(F);d.update(k);return ['./pbsim']+[f'{a}={b}' for a,b in d.items()]
def run(**k):
    r=subprocess.run(args(**k),capture_output=True,text=True).stdout; L=r.split('\n')
    d={x.split('=')[0]:float(x.split('=')[1]) for x in L[0].split() if '=' in x}; d['raw']=L[1:]; return d
