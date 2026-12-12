"""Passive loop screening model. Run with Python 3 and NumPy in this folder."""
import numpy as np, json, csv, math
data=json.load(open('study.json'))
cases=data['cases']
p=data['core']; Lp=p['L']; M1=np.array([o['m1'] for o in data['obs']])
def solve(g,f=2.4e6,kR=1.12,kM=1.,vin=5.,vo=1.8,iload=.5):
    w=2*np.pi*f
    if g:
        ss=g['strip']
        M=kM*np.array([s['M'] for s in ss])
        V=np.array([s['V'] for s in ss])
        R=np.diag([s['R']*kR for s in ss])
        L=np.array(g['L'])
        i=np.linalg.solve(R+1j*w*L,-1j*w*M)
        Z=1j*w*(Lp+M@i)
        H=M1+i@V
        assert abs(Z.real-(i.conj().T@R@i).real)<1e-8 and Z.imag>0
    else:
        i=np.zeros(1); Z=1j*w*Lp; H=M1
    l=Z.imag/w;d=vo/vin
    ripple=vo*(1-d)/(l*f)
    rms1=np.sqrt(2)*vin*np.sin(np.pi*d)/np.pi/abs(Z+p['Rac'])
    v=np.abs(H)*w*rms1
    v0=np.abs(M1)*w*np.sqrt(2)*vin*np.sin(np.pi*d)/np.pi/abs(1j*w*Lp+p['Rac'])
    db=20*np.log10(v/v0)
    return dict(L_nH=l*1e9,Rref_mOhm=Z.real*1e3,Ipp_A=ripple,peak_A=iload+ripple/2,Ig_rms1_A=abs(i.sum())*rms1,Ploss_guard1_mW=1e3*Z.real*rms1**2,Ploss_primary_mW=1e3*(p['Rdc']*iload**2+p['Rac']*ripple**2/12),center_uVrms=1e6*v[13],center_dB=db[13],worst_dB=max(db[:27]),strongest_dB=min(db[:27]),max_az_dB=max(db[80:]),db=db,uv=1e6*v)
def out(name,rows):
    with open(name+'.csv','w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
def flatten(g,r):
    d={k:g[k] if g else 0 for k in ('left','right','b','width','N')}
    return {**d,**{k:round(v,6) for k,v in r.items() if k not in ['db','uv']}}
rows=[flatten(g,solve(g)) for g in [None]+cases]
out('sweep',rows)

if __name__=='__main__':
    abc={'A':None,'B':cases[0],'C':cases[13],'B_area':cases[-1]}
    assert cases[13]['left']==16.75
    nom={key:solve(case) for key,case in abc.items()}
    for name,r in nom.items():print(name,flatten(abc[name],r))
    grid=[]
    for j,o in enumerate(data['obs']):
        grid.append({'group':'target' if j<27 else 'xcut' if j<80 else 'azimuth',**o,**{key+'_uVrms':r['uv'][j] for key,r in nom.items()},**{key+'_dB':r['db'][j] for key,r in nom.items()}})
    out('probe',grid)
    corners=[]
    for f in [2.0e6,2.4e6,2.8e6]:
        for kr in [1,1.12,1.7]:
            for km in [.90,1.,1.10]:
                for variant in ['B','C']:
                    g=abc[variant]
                    r=solve(g,f,kr,km)
                    corners.append(dict(id=variant,Hz=f,Rfactor=kr,Mfactor=km,**flatten(g,r)))
    out('corners',corners)
    for v in ['B','C']:
        subset=[r for r in corners if r['id']==v]
        for k0 in ['worst_dB','Ploss_guard1_mW','L_nH','peak_A']:
            print(v,k0,min(r[k0] for r in subset),max(r[k0] for r in subset))
    print('worst pointwise advantage vs B, dB',min(nom['B']['db'][:27]-nom['C']['db'][:27]))
    print('center versus near edge',[(row['x'],row['C_dB']) for row in grid if row['group']=='xcut' and row['x'] in [-32,-30,-27,-25,-24,-22,-20]])

    robust=[]
    for case in cases[:23]:
        worst=max(solve(case,f,r,m)['worst_dB'] for f in (2e6,2.4e6,2.8e6) for r in (1,1.12,1.7) for m in (.9,1,1.1))
        robust.append({'left_mm':case['left'],'stress_worst_dB':worst})
    out('robust',robust)
    print('Selected by worst sample across all corners',min(robust,key=lambda q:q['stress_worst_dB']))
    # Low-side closure is an alternative approximation, not a change to the main model.
    Lp=data['closed']['L'];M1=np.array(data['closed']['m1'])
    alt=[flatten(g,solve(g)) for g in [None]+data['closed']['cases']]
    out('return-path',alt)
    print('approximate return current path',[(a['L_nH'],a['worst_dB']) for a in alt])
