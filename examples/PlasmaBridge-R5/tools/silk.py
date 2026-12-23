"""Silkscreen: reference designators placed clear of pads and each other, connector and block labels, voltage marks."""
import math
from sx import one,find,Q
def draw(b):
    from place import W,H
    boxes=[]        # occupied (x0,y0,x1,y1)
    for p in b.pads:
        r=math.radians(p['a']);c,s=abs(math.cos(r)),abs(math.sin(r));hx=(p['sx']*c+p['sy']*s)/2+.12;hy=(p['sx']*s+p['sy']*c)/2+.12
        if any('Cu' in l or 'Mask' in l for l in p['layers']): boxes.append((p['x']-hx,p['y']-hy,p['x']+hx,p['y']+hy))
    T1=[(77.8,14.6,121.0,60.6)]
    boxes+=T1
    from board import rot
    body={}
    for ref,f in b.fps.items():
        at=one(f,'at');x,y=at[1],at[2];a=at[3] if len(at)>3 else 0;P=[]
        for e in f:
            if isinstance(e,list) and e[0] in('fp_line','fp_rect','fp_circle','fp_poly') and str((one(e,'layer') or ['',''])[1])=='F.CrtYd':
                for k in('start','end'):
                    q=one(e,k)
                    if q: P.append(rot(float(q[1]),float(q[2]),a))
                if e[0]=='fp_circle':
                    c0=one(e,'center');r=math.hypot(float(one(e,'end')[1])-float(c0[1]),float(one(e,'end')[2])-float(c0[2]));P+=[(-r,-r),(r,r)]
        if P: body[ref]=(x+min(p[0] for p in P),y+min(p[1] for p in P),x+max(p[0] for p in P),y+max(p[1] for p in P))
    labels=[]
    def lab(t,x,y,s=1.0,just=None,a=0):
        b.text(t,x,y,s,just=just,a=a);w=len(t)*s*0.9;x0=x if just=='left' else x-w if just=='right' else x-w/2;labels.append((x0,y-s*.7,x0+w,y+s*.7) if not a else (x-s*.7,y-w/2,x+s*.7,y+w/2))
    S='F.SilkS'
    lab('PLASMABRIDGE R5',98,4.4,2.2);lab('120 V DC IN    285 V 1 A ARC    6 kV STRIKE',98,7.9,1.0);lab('REV C   2026-12   6 LAYER   2.0 MM   2 OZ',98,10.1,0.9)
    lab('T1  6:32   TDK B66291G + B66291K',99.4,62.4,1.0)
    lab('+',2.0,16.0,1.4);lab('-',2.0,10.9,1.4)
    lab('HV OUT 7.6 kV',240,55.6,1.3);lab('ARC RETURN',242,21.0,1.2)
    for t,x,y,s_ in(('RECTIFIER',157,13.8,1.1),('OUTPUT CHOKES',199.6,3.8,1.1),('OUTPUT DIVIDER',186,79.4,1.0),('BLOCKING STRING',189,113.6,1.1),('STRIKE LADDER',184,150.7,1.0),('CONTROL',58,99.6,1.1),('DIGITAL',101.4,99.6,1.0),('ISOLATED LINK',122,117.2,0.8),
        ('E-STOP',39.8,143.2,0.8),('FAN 12 V',50.8,143.2,0.8),('ENABLE',61.8,143.2,0.8),('Y  Z  A  B  G  G',119.9,143.6,0.8),('BOOT',101.8,143.6,0.8),('RESET',101.4,108.0,0.8),('NYLON SCREW',240.5,150.9,0.8),('PRIMARY',57,8,1.1),('120 V TO 12 V SUPPLY',14.6,95.6,0.9)): lab(t,x,y,s_)
    for i,t in enumerate(('ARC','STRIKE','FAULT')): lab(t,102.3,120.6-1.9*i,0.7,just='left')
    # isolation barriers, dashed
    def dash(*P,on=1.6,off=1.0):
        for p,q in zip(P,P[1:]):
            L=math.dist(p,q);t=0
            while t<L:
                u=min(L,t+on);b.line(S,0.2,(p[0]+(q[0]-p[0])*t/L,p[1]+(q[1]-p[1])*t/L),(p[0]+(q[0]-p[0])*u/L,p[1]+(q[1]-p[1])*u/L));t+=on+off
    dash((52.75,53.0),(52.75,78.6),(27.4,78.6));dash((116.3,122.6),(116.3,133))
    # warning triangle with a bolt
    x,y=221.5,57.2;b.line(S,0.3,(x,y-3),(x+3.4,y+2.8),(x-3.4,y+2.8),(x,y-3));b.line(S,0.35,(x+.5,y-1.2),(x-.7,y+.7),(x+.5,y+.7),(x-.4,y+2.2));labels.append((x-3.6,y-3.2,x+3.6,y+3))
    def hit(r,skip=None):
        if r[0]<.6 or r[1]<.6 or r[2]>W-.6 or r[3]>H-.6: return True
        for q in boxes+labels:
            if r[0]<q[2] and r[2]>q[0] and r[1]<q[3] and r[3]>q[1]: return True
        for k,q in body.items():
            if k!=skip and k!='T1' and r[0]<q[2]-.15 and r[2]>q[0]+.15 and r[1]<q[3]-.15 and r[3]>q[1]+.15: return True
        return False
    hid=[]
    small=sorted(b.fps,key=lambda r:(body[r][2]-body[r][0])*(body[r][3]-body[r][1]) if r in body else 0)
    for ref in small:
        f=b.fps[ref];pr=[p for p in find(f,'property') if p[1]=='Reference'][0];at=one(f,'at');fx,fy=at[1],at[2];fa=at[3] if len(at)>3 else 0
        ft=one(one(pr,'effects'),'font');sz=one(ft,'size');th=one(ft,'thickness')
        one(pr,'effects')[:]=[e for e in one(pr,'effects') if not(isinstance(e,list) and e[0]=='justify')]
        if ref[0]=='H' : one(pr,'layer')[1]=Q('F.Fab');continue
        B=body.get(ref,(fx-1,fy-1,fx+1,fy+1));cx,cy=(B[0]+B[2])/2,(B[1]+B[3])/2;big=(B[2]-B[0])*(B[3]-B[1])>45 and 'TO-252' not in str(f[1]) and 'SOIC' not in str(f[1]);best=None
        for s in((1.2,1.0,0.8) if big else (0.8,0.7)):
            w=len(ref)*s*0.86+.1;h=s*1.05
            C=[(cx+dx,cy+dy,0) for dy in(0,2,-2,4,-4,6,-6) for dx in(0,3,-3,6,-6)] if big else []
            for g in(0.05,0.35,0.8,1.3):
                for o in(0,.6,-.6,1.2,-1.2,1.8,-1.8):
                    C+=[(cx+o,B[1]-h/2-g,0),(cx+o,B[3]+h/2+g,0),(B[0]-w/2-g,cy+o,0),(B[2]+w/2+g,cy+o,0),(B[0]-h/2-g,cy+o,90),(B[2]+h/2+g,cy+o,90),(cx+o,B[1]-w/2-g,90),(cx+o,B[3]+w/2+g,90)]
            for x,y,a in C:
                r=(x-w/2,y-h/2,x+w/2,y+h/2) if a==0 else (x-h/2,y-w/2,x+h/2,y+w/2)
                if not hit(r,ref): best=(x,y,a,s,r);break
            if best: break
        if not best: one(pr,'layer')[1]=Q('F.Fab');hid.append(ref);continue
        x,y,a,s,r=best;labels.append(r);dx,dy=x-fx,y-fy;t=math.radians(fa);lx,ly=dx*math.cos(t)-dy*math.sin(t),dx*math.sin(t)+dy*math.cos(t)
        q=one(pr,'at');q[1],q[2],q[3]=round(lx,3),round(ly,3),a;sz[1]=sz[2]=s;th[1]=round(s*.15,3)
    if hid: print('no room for reference on silk:',' '.join(hid))
