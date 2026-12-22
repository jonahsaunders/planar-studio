import subprocess
F=dict(fosc=220e3,Rb=5,tdly=300e-9,Ns=44,Nlad=6,Cs=540e-12,Cref=540e-12,Clad=2.5e-9,Ccl=10e-9,clx=1,Rcl=500e3,Cx=6e-9,Cxd=2e-9,Rx=1530,Rxb=501e3,Csn=0,Csp=1e-12,Cw=95e-12,Rpri=.10,Rsec=2.4,Llk=.28e-6,Lm=125e-6,Rds=.04)
def args(**k):
    d=dict(F);d.update(k);return ['./pbsim']+[f'{a}={b}' for a,b in d.items()]
def run(**k):
    r=subprocess.run(args(**k),capture_output=True,text=True).stdout; L=r.split('\n')
    d={x.split('=')[0]:float(x.split('=')[1]) for x in L[0].split() if '=' in x}; d['raw']=L[1:]; return d
