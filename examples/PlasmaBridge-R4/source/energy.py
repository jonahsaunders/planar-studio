"""Offline R4 capacitor-bank audit. No drive generation or hardware interface."""
from itertools import product
import json

import numpy as np
from parts import ROOT, rows, require, save

HZ, LIMIT, N = 130000, 300, 520
REVIEW = ROOT / 'review'
CHAINS = {
    'bleed A': (41, 'BL_A1 BL_A2'),
    'bleed B': (44, 'BL_B1 BL_B2'),
    'sense A': (101, 'A1 A2 A3 A4 A5 SENSE_A'),
    'sense B': (108, 'B1 B2 B3 B4 B5 SENSE_B'),
}


def paths(nets, pop, out):
    """Verify actual passive paths before using DC equivalents as sensitivity cases."""
    bank = ('/OUT_P', '/SEC_GND')
    def pair(ref):
        return tuple(nets[(ref,str(i))] for i in (1,2))
    for ref in ('C35','C36'):
        require(pair(ref) == bank and pop[ref]['Value'] == '2u2 630V', f'{ref} bank drift')
    branches = {}
    for name, (first, middle) in CHAINS.items():
        chain = [bank[0], *['/'+n for n in middle.split()], bank[1]]
        entries = {}
        for i, ends in enumerate(zip(chain,chain[1:])):
            ref = 'R'+str(first+i)
            value = pop[ref]['Value']
            require(pair(ref) == ends and value in ('330k', '43k', '2k'), f'{ref} path or value')
            entries[ref] = 1000 * int(value[:-1])
        branches[name] = entries
    sums = {k: sum(b.values()) for k,b in branches.items()}
    require(list(sums.values()) == [990000,990000,260000,260000], 'Bank network changed')
    def parallel(r):
        return 1 / sum(1/x for x in r.values())
    fault_rows = []
    for name, members in branches.items():
        for ref, ohm in members.items():
            for mode in ('open','short'):
                r = sums.copy()
                if mode == 'open':
                    del r[name]
                else:
                    r[name] -= ohm
                fault_rows.append(dict(branch=name, ref=ref, fault=mode, shunt_ohm=round(parallel(r),3),
                                       sense_path_affected=int('sense' in name), status='HOLD'))
    save(out/'resistor-faults.csv',fault_rows)
    return sums, parallel(sums)


def grid(data):
    columns = ('bank','vin','ohm','Lseries_mH','delay_cycles','bank_initial_V')
    actual = [(r['bank'], *(float(r[k]) for k in columns[1:])) for r in data]
    want = [(b,v,r,l,d,u) for b, volts in [('high',[180,230,300]),('low',[100,120,140])]
            for v,r,l,d,u in product([115,125],[34,68,100,270,300,375],
                                     [6.14656,7.6832,9.21984],[0,4,16],volts)]
    require(len(actual) == 648 and all(a[0]==b[0] and
            np.allclose(a[1:],b[1:],atol=1e-10,rtol=0) and int(data[i]['source_row'])==i%324+2
            for i,(a,b) in enumerate(zip(actual,want))), 'Incomplete or reordered 648-case matrix')


def solve(r, inductance, initial, cap, shunt):
    """Integrate load, lead and shunt losses independently and close energy at every edge."""
    a, b = 1/(shunt*cap), (r+0.8)/inductance
    disc = np.sqrt(((a-b)/2)**2 - 1/(inductance*cap) + 0j)
    require(np.all(abs(disc) > 1e-6), 'Repeated poles outside this screen')
    s, z = -(a+b)/2 + disc, -(a+b)/2 - disc
    t = np.arange(N+1)[:,None] / HZ
    f, g = np.exp(s*t), np.exp(z*t)
    amp = initial/(inductance*(s-z))
    # i=A(exp(st)-exp(zt)), v=L(di/dt+b*i)
    u, w = inductance*amp*(s+b), -inductance*amp*(z+b)
    current, voltage = (amp*(f-g)).real, (u*f+w*g).real
    def integral(x):
        return np.expm1(x*t)/x
    ss, sz, zz = integral(2*s), integral(s+z), integral(2*z)
    i2 = (amp**2*(ss-2*sz+zz)).real
    v2 = (u*u*ss+2*u*w*sz+w*w*zz).real
    energies = {'load':r*i2, 'lead':0.8*i2, 'shunt':v2/shunt,
                'capacitor':cap*voltage**2/2, 'series_L':inductance*current**2/2}
    err = float(np.abs(sum(energies.values()) - cap*initial**2/2).max())
    require(err < 1e-10, 'Passive energy balance did not close')
    watts = np.diff(energies['load'],axis=0)*HZ
    require(np.isfinite(watts).all() and watts.min() > -1e-6, 'Invalid cycle power')
    return watts, energies, err


def convergence(r, lh, v0, expected):
    """Separate right-end sampling error from allowing negative filter current within a step."""
    lf, c, shunt = 0.0022, 4.4e-6, 495000
    # Exact solution with filter disconnected versus the inherited split clamp.
    # Taylor evaluation matches envelope.py on the bounded R4 timestep.
    results = []
    for n in [8,16,32,64,128,256,512]:
        dt = 1/(HZ*n)
        m = np.array([[-.27/lf, -1/lf, 0], [1/c, -1/(c*shunt), -1/c],
                      [0, 1/lh, -(r+.8)/lh]])*dt
        free = m.copy()
        free[0,:] = 0
        def advance(a):
            eye = x = np.eye(3)
            for j in range(18,0,-1):
                x = eye + (a@x)/j
            return x
        peaks = []
        for matrix in (advance(free),advance(m)):
            x = np.array([0.,v0,0.])
            peak = 0.
            for _ in range(40):  # first pulse, including the archived maximum at bin 26
                acc = 0.
                for _ in range(n):
                    x = matrix@x
                    x[0] = max(0.,x[0])
                    acc += r*x[2]**2/n
                peak = max(peak,acc)
            peaks.append(float(peak))
        if n in expected:
            require(abs(peaks[1]-expected[n]) < 1e-5, f'Clamp replay differs at {n}')
        results.append(dict(samples=n, disconnected_W=round(peaks[0],7),
                            split_clamp_W=round(peaks[1],7), above_limit=bool(peaks[1]>LIMIT)))
    return results


def analyze(nets, pop, out):
    branches, dc = paths(nets,pop,out)
    data = rows(REVIEW/'bank-comparison.csv')
    grid(data)
    def col(key):
        values = np.array([float(row[key]) for row in data])
        require(np.isfinite(values).all(), key+' contains invalid data')
        return values
    r, v0, base = col('ohm'), col('bank_initial_V'), col('Lseries_mH')*1e-3
    active, off, coarse = col('normal_128_W'), col('zero_drive_128_W'), col('zero_drive_max_cycle_W')
    t2 = json.loads((REVIEW/'checks.json').read_text())['magnetics']['T2']
    nominal = t2['primary_estimate_uH']
    lh = base * nominal/3.2
    cap = 4.4e-6
    watts, energies, _ = solve(r,lh,v0,cap,495000)
    peak, edge = watts.max(axis=0), watts.argmax(axis=0)+1
    saved = rows(REVIEW/'passive-check.csv')
    require(len(saved)==len(data) and all((a['bank'],a['source_row'])==(b['bank'],b['source_row'])
            and abs(peak[i]-float(b['max_cycle_W'])) < .000006 and
            int(b['peak_bin_1_based']) == edge[i] for i,(a,b) in enumerate(zip(data,saved))),
            'Passive archive mismatch')
    require(np.array_equal(peak>LIMIT, off>LIMIT), 'Refined and exact classifications differ')
    changed = np.where((coarse>LIMIT)!=(peak>LIMIT))[0]
    require(len(changed)==6 and len(set(zip(r[changed],lh[changed],v0[changed])))==1,
            'Unexpected coarse sensitivity')
    i = changed[0]
    curve = convergence(r[i],lh[i],v0[i],{8:coarse[i],128:off[i]})
    save(out/'convergence.csv',curve)
    groups = []
    for name, mask in [('high',np.arange(len(data))<324),('low',np.arange(len(data))>=324)]:
        groups.append(dict(bank=name, rows=int(mask.sum()), driven=int((active[mask]>LIMIT).sum()),
                           stored=int((peak[mask]>LIMIT).sum()),
                           driven_only=int(((active[mask]>LIMIT)&(peak[mask]<=LIMIT)).sum()),
                           peak_W=round(float(peak[mask].max()),5)))
    # Sensitivity only. Never credit sense networks as independent discharge paths.
    screens = []
    for label, resistance, caps, scales in [
        ('bleeders',495000,[.95,1,1.05],[*t2['sensitivity_uH'],nominal]),
        ('plus sense DC',dc,[1],[nominal]),('one bleed string open',990000,[1],[nominal]),
        ('both bleed strings open',float('inf'),[1],[nominal])]:
        for mult, scale in product(caps,sorted(scales)):
            power, _, _ = solve(r,base*scale/3.2,v0,cap*mult,resistance)
            top = power.max(axis=0)
            screens.append(dict(network=label,C_uF=round(cap*mult*1e6,3),T2_uH=scale,
                                high_over=int((top[:324]>LIMIT).sum()),low_over=int((top[324:]>LIMIT).sum()),
                                peak_W=round(float(top.max()),5), cases=len(data)))
    save(out/'corners.csv',screens)
    ledger = []
    for j, case in enumerate(data):
        end = edge[j]
        reason = ('stored' if peak[j]>LIMIT else 'driven only' if active[j]>LIMIT else 'below ceiling')
        ledger.append(dict(bank=case['bank'],row=case['source_row'],classification=reason,
                           initial_mJ=round(float(500*cap*v0[j]**2),6),peak_bin=int(end),
                           peak_W=round(float(peak[j]),6),driven_W=active[j],zero_W=off[j],
                           **{k+'_mJ':round(float(a[end,j]*1000),7) for k,a in energies.items()}))
    save(out/'energy.csv',ledger)
    worst = int(peak.argmax())
    save(out/'cycles.csv',[dict(bin=j+1,end_us=round(1e6*(j+1)/HZ,5),
                                worst_W=round(float(watts[j,worst]),6),
                                marginal_W=round(float(watts[j,i]),6)) for j in range(N)])
    return dict(groups=groups, branch_ohm=branches, shunt_with_sense_ohm=round(dc,4),
                energy_balance_tolerance_J=1e-10, corners=len(screens),
                changed_rows=[int(data[k]['source_row']) for k in changed],
                marginal_W=round(float(peak[i]),6), worst_row=int(data[worst]['source_row']),
                driven_only=[int(data[k]['source_row']) for k in np.where((active>LIMIT)&(peak<=LIMIT))[0]])
