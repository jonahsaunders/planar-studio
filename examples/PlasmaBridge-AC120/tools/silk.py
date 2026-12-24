"""Silkscreen: reference designators placed clear of pads and each other, connector and block labels, voltage marks."""
import math
from sx import one,find,Q
LABELS=[('PLASMABRIDGE AC120',138.0,3.6,1.1),('REV B  2026-12  4 LAYER  1.6 MM',137.6,5.6,0.7),('120 V AC IN',9.6,83.0,0.9),('L TOP, PE, N BOTTOM',10.2,85.2,0.7),
 ('120 V DC OUT  3 A',170.0,117.0,0.9),('+ TOP   - BOTTOM',170.0,118.8,0.8),('MAINS SIDE',98.6,125.0,0.9),('OUTPUT SIDE',118.6,117.0,0.9),('T10A H 250V',31.6,83.4,0.7),
 ('E-STOP',119.2,127.0,0.8),('FAN 12V',129.8,127.0,0.8),('VOLTS',146.8,77.2,0.7),('AMPS',146.8,84.6,0.7),('BUS LIVE',81.0,115.2,0.8),('OUT LIVE',138.0,98.6,0.8),('HEATSINK SIDE',35,126.6,0.8),
 ('T1 6:8  TDK B66291 ELP43 + I43 N87',111,49.4,0.8)]
def draw(b):
    from place import W,H
    boxes=[]        # occupied (x0,y0,x1,y1)
    for p in b.pads:
        r=math.radians(p['a']);c,s=abs(math.cos(r)),abs(math.sin(r));hx=(p['sx']*c+p['sy']*s)/2+.12;hy=(p['sx']*s+p['sy']*c)/2+.12
        if any('Cu' in l or 'Mask' in l for l in p['layers']): boxes.append((p['x']-hx,p['y']-hy,p['x']+hx,p['y']+hy))
    from place import TX,TY
    boxes+=[(TX-14,TY-21.7,TX+14,TY+21.7)]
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
    for t,x,y,s_ in LABELS: lab(t,x,y,s_)
    # isolation barriers, dashed
    def dash(*P,on=1.6,off=1.0):
        for p,q in zip(P,P[1:]):
            L=math.dist(p,q);t=0
            while t<L:
                u=min(L,t+on);b.line(S,0.2,(p[0]+(q[0]-p[0])*t/L,p[1]+(q[1]-p[1])*t/L),(p[0]+(q[0]-p[0])*u/L,p[1]+(q[1]-p[1])*u/L));t+=on+off
    dash((108,51.2),(108,66.6));dash((108,107.6),(108,109.0));dash((108,115.2),(108,127.4))
    # warning triangle with a bolt
    x,y=82.0,122.6;b.line(S,0.3,(x,y-3),(x+3.4,y+2.8),(x-3.4,y+2.8),(x,y-3));b.line(S,0.35,(x+.5,y-1.2),(x-.7,y+.7),(x+.5,y+.7),(x-.4,y+2.2));labels.append((x-3.6,y-3.2,x+3.6,y+3))
    def hit(r,skip=None):
        if r[0]<.6 or r[1]<.6 or r[2]>W-.6 or r[3]>H-.6: return True
        for q in boxes+labels:
            if r[0]<q[2] and r[2]>q[0] and r[1]<q[3] and r[3]>q[1]: return True
        for k,q in body.items():
            if k!=skip and k!='T1' and r[0]<q[2]+.1 and r[2]>q[0]-.1 and r[1]<q[3]+.1 and r[3]>q[1]-.1: return True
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
            if 'CP_Radial' in str(f[1]): C=[(cx+sx*q,cy+sy*q,0) for q in(5.0,4.2,3.2) for sx in(-1,) for sy in(-1,1)] if fa==0 else [(cx+q*sx,cy-1.9,0) for q in(2.6,) for sx in(-1,1)]
            if str(f[1]).split(':')[-1][:4] in('Pote','JST_'): C=[(cx-3*k,B[1]-1.0,0) for k in(0,1,-1)]
            for g in(0.2,0.5,0.9,1.4):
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
