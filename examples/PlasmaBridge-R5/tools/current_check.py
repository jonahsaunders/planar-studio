"""Current flow in the real copper: each net rastered on six layers, plated holes join the layers, solved for the load current.
Reports drop, loss, the densest 0.7 mm of copper and the busiest via, then the temperature rise. Needs pyamg. About 1 minute."""
import math,sys,json
import numpy as np,scipy.sparse as sp,pyamg
from shapely import contains_xy,prepare
from shapely.ops import unary_union
import copper
G=copper.load(sys.argv[1]) if len(sys.argv)>1 else copper.load()
W,H=254,152;TCU=[70e-6,60e-6,60e-6,60e-6,60e-6,70e-6];DIEL=[.3555,.30,.325,.30,.3555];PLATE=20e-6;T=70;RHO=1.724e-8*(1+.00393*(T-20))
HT=.5;PM=np.zeros((6,int(H/HT),int(W/HT)))
def solve(net,cases,h=.1,wt=None):
    """cases: list of (weight, {pin or (ref,pin): amps}); returns drop and hot spots"""
    gs=[unary_union([g for l,n,g,k,r in G['cu'] if n==net and l==i]) for i in range(6)]
    allg=unary_union([g for g in gs if not g.is_empty]);x0,y0,x1,y1=allg.bounds;x0-=h;y0-=h
    nx=int((x1-x0)/h)+2;ny=int((y1-y0)/h)+2;xs=x0+h*(np.arange(nx)+.5);ys=y0+h*(np.arange(ny)+.5);X,Y=np.meshgrid(xs,ys)
    M=np.zeros((6,ny,nx),bool)
    for i,g in enumerate(gs):
        if not g.is_empty: prepare(g);M[i]=contains_xy(g,X,Y)
    idx=-np.ones(M.shape,int);idx[M]=np.arange(M.sum());n=M.sum();I=[];J=[];Q=[]
    def add(a,b,g): I.append(a);J.append(b);Q.append(np.broadcast_to(g,a.shape))
    for i in range(6):
        g=TCU[i]/RHO
        m=M[i,:,:-1]&M[i,:,1:];add(idx[i,:,:-1][m],idx[i,:,1:][m],g);m=M[i,:-1]&M[i,1:];add(idx[i,:-1][m],idx[i,1:][m],g)
    br=[]
    hol=[(x,y,dr) for m,x,y,dz,dr in G['vias'] if m==net]+[(p[6],p[7],np.mean(p[5])) for p in G['pads'] if p[2]==net and p[5]]
    for x,y,dr in hol:
        r2=(X-x)**2+(Y-y)**2;ix=int((x-x0)/h);iy=int((y-y0)/h);k=int(dr/2/h)+2;sl=(slice(max(0,iy-k),iy+k+1),slice(max(0,ix-k),ix+k+1));near=r2[sl]<=(dr/2+h*.5)**2
        for i in range(5):
            m=near&M[i][sl]&M[i+1][sl]
            if m.any():
                a,b=idx[i][sl][m],idx[i+1][sl][m];gt=math.pi*dr*1e-3*PLATE/(RHO*DIEL[i]*1e-3);add(a,b,gt/len(a));br.append((x,y,dr,i,a,b,gt/len(a)))
    terms={};rep=np.arange(n)
    for w,c in cases:
        for t in c: terms.setdefault(t,None)
    for t in terms:
        ref,pin=t.split('.');pg=[p for p in G['pads'] if p[0]==ref and p[1]==pin and p[2]==net];assert pg,(net,t)
        a=[]
        for p in pg:
            prepare(p[4]);m2=contains_xy(p[4],X,Y);a+=[idx[i][m2&M[i]] for i in p[3]]
        a=np.concatenate(a);r=rep[a].min();old=np.unique(rep[a]);rep[np.isin(rep,old)]=r;terms[t]=r
    for t in terms: terms[t]=rep[terms[t]]
    un,inv=np.unique(rep,return_inverse=True);nt=len(un);I=[inv[q] for q in I];J=[inv[q] for q in J];terms={t:inv[v] for t,v in terms.items()}
    I_,J_,Q_=map(np.concatenate,(I,J,Q));A=sp.coo_matrix((np.r_[Q_,Q_,-Q_,-Q_],(np.r_[I_,J_,I_,J_],np.r_[I_,J_,J_,I_])),(nt,nt)).tocsr();A.eliminate_zeros()
    lab=sp.csgraph.connected_components(A)[1];main=lab[list(terms.values())];assert len(set(main))==1,(net,'terminals not joined',main)
    keep=np.where(lab==main[0])[0];ref=terms[list(cases[0][1])[0]] # a sink
    A=A+sp.diags(np.where(np.arange(nt)==ref,1e4,0));B=A[keep][:,keep].tocsr();ml=None;dg=1/np.sqrt(B.diagonal());DS=sp.diags(dg);BS=(DS@B@DS).tocsr();ml=pyamg.ruge_stuben_solver(BS,max_coarse=400)
    out=[];P2=0
    for w,c in cases:
        b=np.zeros(nt)
        for t,i in c.items(): b[terms[t]]+=i
        assert abs(sum(c.values()))<1e-6
        v=np.zeros(nt);bs=dg*b[keep];y=ml.solve(bs,tol=1e-10,accel='cg',maxiter=300);res=np.linalg.norm(bs-BS@y)/np.linalg.norm(bs)
        if res>1e-6:
            y=ml.solve(bs,x0=y,tol=1e-10,accel='cg',maxiter=3000);res=np.linalg.norm(bs-BS@y)/np.linalg.norm(bs)
        assert res<1e-5,(net,res);v[keep]=dg*y;Wt=sum(i*v[terms[t]] for t,i in c.items());V=np.zeros(M.shape);V[M]=v[inv]
        K=np.zeros(M.shape);Pd=0
        for i in range(6):
            g=TCU[i]/RHO;jx=np.zeros((ny,nx+1));jy=np.zeros((ny+1,nx));m=M[i,:,:-1]&M[i,:,1:];jx[:,1:-1][m]=((V[i,:,:-1]-V[i,:,1:])*g/(h*1e-3)*1e-3)[m];m=M[i,:-1]&M[i,1:];jy[1:-1][m]=((V[i,:-1]-V[i,1:])*g/(h*1e-3)*1e-3)[m]   # A/mm
            Jx=(jx[:,1:]+jx[:,:-1])/2;Jy=(jy[1:]+jy[:-1])/2;K[i]=np.hypot(Jx,Jy);p=(K[i]*1e3)**2*RHO/TCU[i]*(h*1e-3)**2;Pd+=p.sum()
            iy=np.clip((ys/HT).astype(int),0,PM.shape[1]-1);ixx=np.clip((xs/HT).astype(int),0,PM.shape[2]-1)
            np.add.at(PM[i],(iy[:,None].repeat(nx,1)[M[i]],ixx[None].repeat(ny,0)[M[i]]),w*p[M[i]])
        dv=max(v[t] for t in terms.values())-min(v[t] for t in terms.values());P2+=w*Wt
        # smooth K over 0.7 mm (inside copper) to remove corner singularities
        from scipy.ndimage import uniform_filter
        q=max(1,int(.7/h));hot=[]
        for i in range(6):
            if not M[i].any(): continue
            s=uniform_filter(K[i]*M[i],q)/np.maximum(uniform_filter(M[i].astype(float),q),.35);s[~M[i]]=0;j=np.unravel_index(s.argmax(),s.shape);hot.append((round(float(s.max()),2),i+1,round(float(xs[j[1]]),1),round(float(ys[j[0]]),1)))
        bi=[(abs(float((v[inv[a]]-v[inv[b_]]).sum()*g)),round(x,1),round(y,1),dr,i) for x,y,dr,i,a,b_,g in br];bi.sort(reverse=True)
        out.append((dv,Pd,sorted(hot,reverse=True)[:2],bi[:2]))
    dv,Pd,hot,bi=max(out,key=lambda o:o[2][0][0])
    I0=max(sum(i for i in c.values() if i>0) for w,c in cases)
    J=hot[0][0]/(TCU[hot[0][1]-1]*1e3)
    print(f"{net:9s} {I0:5.2f} A  drop {max(o[0] for o in out)*1e3:7.2f} mV  loss {P2:6.3f} W  peak {hot[0][0]:5.2f} A/mm = {J:5.1f} A/mm2 on layer {hot[0][1]} at ({hot[0][2]},{hot[0][3]})  busiest via {bi[0][0] if bi else 0:.2f} A"+(f" d{bi[0][3]:.2f} at ({bi[0][1]},{bi[0][2]})" if bi else ''),flush=True)
    return dict(net=net,I=I0,dv=max(o[0] for o in out),P=P2,K=hot[0],via=bi[0] if bi else None)
# worst operating point: 500 W at 3 A from 110 V. sim: 5.3 A dc in, 9.75 A primary rms, 1.84 A secondary rms; ngspice reads up to 18 % more rms
def heat():
    """temperature rise from copper loss alone; both faces lose heat to air, 10 W/m2K still, 35 with the fan (assumed)"""
    from scipy.sparse.linalg import spsolve as sl_solve
    P0=PM.sum(0);ny,nx=P0.shape;X,Y=np.meshgrid((np.arange(nx)+.5)*HT,(np.arange(ny)+.5)*HT);kt=np.full((ny,nx),.35*1.8e-3);tw={}
    for l in range(6):
        u=unary_union([g for i,n,g,k,r in G['cu'] if i==l]);prepare(u);kt+=contains_xy(u,X,Y)*385*(70e-6 if l in(0,5) else 60e-6)
        w=[g for i,n,g,k,r in G['cu'] if i==l and k=='t1']
        if w: w=unary_union(w);prepare(w);tw[l]=contains_xy(w,X,Y)
    sl_=np.zeros((ny,nx),bool)
    for x0,y0,x1,y1 in((84.8,33,114,42),(84.8,54.5,114,59.9),(84.8,15.2,114,20.4)): sl_|=(X>x0)&(X<x1)&(Y>y0)&(Y<y1)
    kt[sl_]=1e-9
    def T(P,h):
        idx=np.arange(nx*ny).reshape(ny,nx);gx=2*kt[:,1:]*kt[:,:-1]/(kt[:,1:]+kt[:,:-1]);gy=2*kt[1:]*kt[:-1]/(kt[1:]+kt[:-1])
        I=np.r_[idx[:,1:].ravel(),idx[1:].ravel()];J=np.r_[idx[:,:-1].ravel(),idx[:-1].ravel()];g=np.r_[gx.ravel(),gy.ravel()]
        A=sp.coo_matrix((np.r_[g,g,-g,-g],(np.r_[I,J,I,J],np.r_[I,J,J,I])),(nx*ny,)*2).tocsc()+sp.diags(np.full(nx*ny,2*h*(HT*1e-3)**2))
        return sl_solve(A.tocsc(),P.ravel()).reshape(ny,nx)
    def tr(Pp,Ps):
        P=np.zeros((ny,nx))
        for l,m in tw.items(): q=(Pp/2 if l in(0,5) else Ps/4);P+=m*q/m.sum()
        return P
    t1=(X>60)&(X<140)&(Y>8)&(Y<67)
    print('copper loss outside T1 %.2f W'%P0.sum())
    for h,n in((10,'still air'),(35,'fan')):
        a=T(P0,h);j=np.unravel_index(a.argmax(),a.shape);print(f'{n:9s} traces alone, 500 W 3 A corner: hottest +{a.max():.1f} C at ({X[j]:.0f},{Y[j]:.0f})')
        for nm,ip,is_ in(('300 W 285 V 1.05 A',6.1,1.2),('500 W 285 V 1.75 A',8.9,1.68),('300 W 100 V 3 A',9.0,1.7),('500 W 167 V 3 A',11.5,2.17)):
            Pp=ip**2*.064*1.2;Ps=is_**2*1.087*1.2;b=T(P0*(ip/11.5)**2+tr(Pp,Ps),h);print(f'    with T1 copper {nm}: primary {Pp:.1f} W, secondary {Ps:.1f} W, T1 area +{b[t1].max():.0f} C, elsewhere +{b[~t1].max():.0f} C')
P=11.5;D=5.5;R=[]
def s(*a,**k): R.append(solve(*a,**k))
def one(net,i,a,b,**k): s(net,[(1,{a:i,b:-i})],**k)
if __name__=='__main__':
    one('IN_P',D,'J1.1','F1.1');one('VFUSE',D,'F1.2','RT1.1')
    s('+120V',[(.5,{'RT1.2':D,'C10.1':3,'C11.1':3,'Q1.5':-P}),(.5,{'RT1.2':D,'C10.1':3,'C11.1':3,'Q3.5':-P})],h=.15)
    s('PGND',[(.5,{'J1.2':-D,'C10.2':-3,'C11.2':-3,'Q4.1':P/3,'Q4.2':P/3,'Q4.3':P/3}),(.5,{'J1.2':-D,'C10.2':-3,'C11.2':-3,'Q2.1':P/3,'Q2.2':P/3,'Q2.3':P/3})],h=.2)
    for n,qh,ql,o in(('LX1','Q1','Q2','T2.8'),('LX2','Q3','Q4','T1.2')): s(n,[(.5,{**{f'{qh}.{k}':P/3 for k in(1,2,3)},o:-P}),(.5,{o:P,ql+'.5':-P})])
    one('XF_P1',P,'T2.7','T1.1')
    X=2.2;s('SEC_A',[(.5,{'T1.3':X,'D4.2':-X}),(.5,{'T1.3':X,'D9.1':-X})]);s('SEC_B',[(.5,{'T1.4':X,'D6.2':-X}),(.5,{'T1.4':X,'D11.1':-X})])
    Y=2.1
    for n,a,b_ in(('M1','D4','D5'),('M2','D6','D7'),('M3','D8','D9'),('M4','D10','D11')): one(n,Y,a+'.1',b_+'.2')
    C=3.05;s('RECT_P',[(.5,{'D5.1':C,'L1.1':-C}),(.5,{'D7.1':C,'L1.1':-C})]);s('RECT_N',[(.5,{'L4.1':C,'D8.2':-C}),(.5,{'L4.1':C,'D10.2':-C})])
    for k in(1,2): one(f'LP{k}',C,f'L{k}.2',f'L{k+1}.1');one(f'LN{k}',C,f'L{k+3}.2',f'L{k+4}.1')
    one('VX',C,'L3.2','D46.2')
    for k in range(1,8): one(f'Y{k}',C,f'D{45+k}.1',f'D{46+k}.2')
    one('HV_OUT',C,'D53.1','J2.1');one('OUT_RTN',C,'J3.1','R88.1');one('SGND',C,'R88.2','L6.2',h=.2)
    print('--- supplies, at the limit of what feeds them')
    s('+12V',[(1,{'PS1.6':1.67,'J6.1':-1.0,'PS3.1':-.4,'J4.1':-.12,'PS2.2':-.15})]);one('FAN_N',1.0,'J6.2','Q9.3');one('+12V_SAFE',.12,'J4.2','K1.A1');one('K_DRV',.06,'K1.A2','Q8.3')
    s('+5V',[(1,{'PS3.3':.5,'U7.2':-.05,'U7.6':-.1,'U7.8':-.1,'D40.2':-.25})]);one('VSYS',.4,'D40.1','U9.1');one('VBUS',.5,'J8.A4','D54.2');one('+3V3',.4,'U9.5','U6.49',h=.2);one('+12V_DRV',.1,'PS2.4','U1.11')
    one('+5V_ISO',.1,'U7.12','U7.19')
    print('--- strike and clamp, rms while striking')
    one('KA',.18,'K1.14','C37.1');one('KB',.18,'K1.24','C39.1');one('LI',.18,'C37.2','R27.1');one('U0',.18,'R27.2','C42.1');one('KR',.18,'C39.2','R28.1');one('S6',.05,'C51.2','R29.1');one('VCLAMP',.1,'D13.1','C28.1')
    heat()
