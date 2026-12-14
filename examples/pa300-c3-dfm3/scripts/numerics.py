"""Double precision matrix exponential and root finding for small linear systems."""
import numpy as np
import math

def expm(m):
    n = len(m)
    a = np.asarray(m, dtype=float)
    # Diagonal similarity scaling reduces imbalance between volts and amps.
    scale = np.ones(n)
    for _ in range(6):
        row = np.linalg.norm(a, axis=1)
        col = np.linalg.norm(a, axis=0)
        s = np.ones(n)
        use = (row > 0) & (col > 0)
        s[use] = np.exp2(np.round(.5*np.log2(row[use]/col[use])))
        a = a*s[None,:]/s[:,None]
        scale *= s
    steps = max(0,math.ceil(math.log2(max(1.,np.linalg.norm(a,1)*2))))
    a /= 2**steps
    power = total = np.eye(n)
    for k in range(1,30):
        power = power @ a / k
        total = total + power
        if np.linalg.norm(power,1) < 2e-17:
            break
    for _ in range(steps):
        total = total @ total
    return total*scale[:,None]/scale[None,:]

def root(f, a, b, xtol=2e-12, **kwargs):
    fa,fb=f(a),f(b)
    if fa*fb>0: raise ValueError((fa,fb))
    for _ in range(200):
        c=(a+b)/2
        if fa==0: return a
        if fb==0: return b
        if b-a<=xtol or c in (a,b): return c
        fc=f(c)
        if fa*fc>0: a,fa=c,fc
        else: b,fb=c,fc
    raise ArithmeticError

def integrate(rhs, bounds, state, events, **kw):
    from types import SimpleNamespace
    def step(t,x,h):
        k=rhs(t,x)
        l=rhs(t+h/2,x+h*np.array(k)/2)
        m=rhs(t+h/2,x+h*np.array(l)/2)
        r=rhs(t+h,x+h*np.array(m))
        return x+h/6*(np.array(k)+2*np.array(l)+2*np.array(m)+np.array(r))
    t,stop=bounds
    x=state
    ts,states,zeros=[t],[state],[]
    while t<stop:
        dt=min(0.05e-6,stop-t)
        y=step(t,x,dt)
        if events(t+dt,y)<=0:
            dt=root(lambda h: events(t+h,step(t,x,h)),0,dt,xtol=1e-16)
            y=step(t,x,dt)
            zeros.append(t+dt)
        t+=dt
        ts.append(t)
        states.append(y)
        x=y
        if zeros: break
    return SimpleNamespace(t=np.array(ts), y=np.array(states).T, t_events=[zeros], success=True)
