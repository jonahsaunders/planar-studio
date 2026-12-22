"""Silkscreen: reference designators placed clear of pads and each other, connector and block labels, voltage marks."""
import math
from sx import one,find,Q
def draw(b):
    from place import W,H
    boxes=[]        # occupied (x0,y0,x1,y1)
    for p in b.pads:
        r=math.radians(p['a']);c,s=abs(math.cos(r)),abs(math.sin(r));hx=(p['sx']*c+p['sy']*s)/2+.12;hy=(p['sx']*s+p['sy']*c)/2+.12
        if any('Cu' in l or 'Mask' in l for l in p['layers']): boxes.append((p['x']-hx,p['y']-hy,p['x']+hx,p['y']+hy))
    T1=[(73.4,17,118.6,25),(73.4,34.9,118.6,45.1),(73.4,55,118.6,63)]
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
    lab('PlasmaBridge R5',96,3.2,2.0);lab('120 V dc in, 285 V 1 A arc, 6 kV strike',96,6.4,1.1);lab('JLC PCBA, core fitted after assembly',96,8.6,0.9)
    lab('T1  8:44  2x TDK E43/10/28 half, N87',96,29.5,1.2) if 0 else None
    lab('T1 CORE: TDK B66291G + B66291K, N87 or N97',96,65.0,0.9)
    lab('+120V',13.6,15.9,0.9) if 0 else None
    lab('+',3.6,13.0+3,1.6);lab('-',3.6,10.9,1.6)
    lab('HV OUT 7 kV',238.5,52.4,1.5);lab('RETURN',240,21.0,1.3)
    lab('DANGER HIGH VOLTAGE',222,29.5,1.6) if 0 else lab('DANGER HIGH VOLTAGE',196,115.9,1.8)
    lab('NYLON STANDOFF',236,154.2-1.2,0.9) if 0 else lab('NYLON SCREW',240,154.6,0.8)
    lab('ESTOP',45.2,147.4,0.8);lab('FAN 12V',57.8,147.4,0.8);lab('ENABLE',100.6,154.9,0.7) if 0 else lab('ENABLE',98.6,148.1,0.8);lab('RS-422: Y Z A B G G',119.2,147.6,0.8)
    lab('PRIMARY',45,8,1.2);lab('ISOLATION',43,78.6,0.9) if 0 else None
    lab('STRIKE LADDER',206,119.3,1.1);lab('BLOCKING STRING',199,78.4,1.0) if 0 else None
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
        B=body.get(ref,(fx-1,fy-1,fx+1,fy+1));cx,cy=(B[0]+B[2])/2,(B[1]+B[3])/2;big=(B[2]-B[0])*(B[3]-B[1])>45;best=None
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
