/* PlasmaBridge R5 switching simulator: full-circuit nodal analysis, backward Euler, Newton on every diode.
   gcc -O3 -march=native -ffast-math pbsim.c -lm -o pbsim ;  ./pbsim key=value ...   */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define NMAX 230
#define EMAX 420
typedef enum{R_,C_,L_,D_,S_,V_,XF_}Ty;
typedef struct{Ty t;int a,b,c,d,br;double v,v2,st,i,Is,nVt,Rs,Cj,Vj,M,vd,e,pk,rms,vmx;char nm[12];int on;}El;
static El E[EMAX];static int ne=0,nn=1,nb=0;static char NN[NMAX][12]={"0"};
static double A[NMAX][NMAX],B[NMAX],X[NMAX];static double dt=10e-9;
static int N(const char*s){for(int i=0;i<nn;i++)if(!strcmp(NN[i],s))return i;strcpy(NN[nn],s);return nn++;}
static El*add(Ty t,const char*nm,const char*a,const char*b,double v){El*e=&E[ne++];memset(e,0,sizeof*e);e->t=t;strncpy(e->nm,nm,11);e->a=N(a);e->b=N(b);e->v=v;return e;}
#define R(n,a,b,v) add(R_,n,a,b,v)
static El*C(const char*n,const char*a,const char*b,double v,double ic){El*e=add(C_,n,a,b,v);e->st=ic;return e;}
static El*L(const char*n,const char*a,const char*b,double v,double ic){El*e=add(L_,n,a,b,v);e->st=ic;return e;}
static El*D(const char*n,const char*a,const char*b,double Is,double nn_,double Rs,double Cj,double Vj,double M){El*e=add(D_,n,a,b,0);e->Is=Is;e->nVt=nn_*0.02585;e->Rs=Rs;e->Cj=Cj;e->Vj=Vj;e->M=M;return e;}
static El*S(const char*n,const char*a,const char*b,double ron){return add(S_,n,a,b,ron);}
static double cj(El*e,double v){double x=v/e->Vj;return x>0.4?e->Cj*pow(0.6,-e->M):e->Cj*pow(1-x,-e->M);}
static int nz;static void solve(int n){ /* LU, partial pivot, skipping zeros */
 for(int k=1;k<n;k++){int p=k;double m=fabs(A[k][k]);if(m<1e-9)for(int i=k+1;i<n;i++)if(fabs(A[i][k])>m){m=fabs(A[i][k]);p=i;}
  if(p!=k){for(int j=k;j<n;j++){double t=A[k][j];A[k][j]=A[p][j];A[p][j]=t;}double t=B[k];B[k]=B[p];B[p]=t;}
  static int idx[NMAX];int q=0;for(int j=k+1;j<n;j++)if(A[k][j]!=0)idx[q++]=j;double iv=1/A[k][k];
  for(int i=k+1;i<n;i++)if(A[i][k]!=0){double f=A[i][k]*iv;for(int z=0;z<q;z++)A[i][idx[z]]-=f*A[k][idx[z]];B[i]-=f*B[k];}}
 for(int k=n-1;k>0;k--){double s=B[k];for(int j=k+1;j<n;j++)s-=A[k][j]*X[j];X[k]=s/A[k][k];}X[0]=0;}
static double P(int c,char**v,const char*k,double d){size_t l=strlen(k);for(int i=1;i<c;i++)if(!strncmp(v[i],k,l)&&v[i][l]=='=')return atof(v[i]+l+1);return d;}
static const char*Ps(int c,char**v,const char*k){size_t l=strlen(k);for(int i=1;i<c;i++)if(!strncmp(v[i],k,l)&&v[i][l]=='=')return v[i]+l+1;return 0;}
static double Lroll(double i,double k){double H=13.66*fabs(i);return k?1/(1+pow(H/50,1.8)):1;}
int main(int c,char**v){
 double Vin=P(c,v,"Vin",120),fo=P(c,v,"fosc",220e3),Np=P(c,v,"Np",8),Ns=P(c,v,"Ns",48),n=Ns/Np,Lm=P(c,v,"Lm",120e-6),Llk=P(c,v,"Llk",.25e-6),Cw=P(c,v,"Cw",60e-12);
 double Lc=P(c,v,"L",220e-6);int nL=P(c,v,"nL",3);double Rb=P(c,v,"Rb",5.0),Iset=P(c,v,"Iset",1),Cx=P(c,v,"Cx",4.7e-9),Rx=P(c,v,"Rx",470);
 int Nl=P(c,v,"Nlad",12);double Cl=P(c,v,"Clad",3e-9),Cs=P(c,v,"Cs",220e-12),Ro=P(c,v,"Ro",10e3),Co=P(c,v,"Cout",100e-12),Ccl=P(c,v,"Ccl",22e-9),Rcl=P(c,v,"Rcl",220e3),ramp=P(c,v,"ramp",.3);
 double Rl=P(c,v,"Rl",0),T=P(c,v,"tstop",400e-6),tm=P(c,v,"tm",T*.75),Rds=P(c,v,"Rds",.045),Rsn=P(c,v,"Rsn",330),Csn=P(c,v,"Csn",47e-12),xc=P(c,v,"xc",0),pre=P(c,v,"pre",0),tdly=P(c,v,"tdly",120e-9);
 double tfire=P(c,v,"tfire",0);int gap=P(c,v,"gap",0),str=P(c,v,"str",0),roll=P(c,v,"roll",1);double Vbd=P(c,v,"Vbd",6000),Vc=P(c,v,"Vc",370),dg=P(c,v,"d",.1),tau=P(c,v,"tau",20e-6),Itr=P(c,v,"Itr",.5),ttr=P(c,v,"ttr",20e-6),Dgap=P(c,v,"darc",-1);
 double toff_relay=P(c,v,"trel",1e9),tstep=P(c,v,"tstepR",1e9),Rl2=P(c,v,"Rl2",Rl),cR=P(c,v,"Rea",1e3),cC=P(c,v,"Cea",2.2e-9),ten=P(c,v,"ten",0),Larc=P(c,v,"Lcab",1e-6),Vz=P(c,v,"Vz",0);dt=P(c,v,"dt",10e-9);
 const char*wf=Ps(c,v,"w");int dec=P(c,v,"dec",5);FILE*f=wf?fopen(wf,"w"):0;double ts=1/fo;
 char a[12],b[12];int pr=P(c,v,"pairs",0);static float PM[NMAX][NMAX];   /* pairs=1: resistor chains node by node, and the peak voltage between every two nodes */
 El*VI=add(V_,"VIN","vs","0",Vin);VI->br=nb++;R("RSRC","vs","bus",.02);C("CB","bus","0",20e-6,Vin);
 El*s1=S("Q1","bus","l1",Rds),*s2=S("Q2","l1","0",Rds),*s3=S("Q3","bus","l2",Rds),*s4=S("Q4","l2","0",Rds);
 D("BD1","l1","bus",1e-11,1.2,.02,400e-12,.7,.5);D("BD2","0","l1",1e-11,1.2,.02,400e-12,.7,.5);D("BD3","l2","bus",1e-11,1.2,.02,400e-12,.7,.5);D("BD4","0","l2",1e-11,1.2,.02,400e-12,.7,.5);
 R("RSNP","l1","sn",22);C("CSNP","sn","l2",P(c,v,"Csp",220e-12),0);
 El*lk=L("LLK","l1","p1",Llk,0);R("RP","p1","p2",P(c,v,"Rpri",.08));El*lm=L("LM","p2","l2",Lm,0);
 El*xf=add(XF_,"T1","a0","b",n);xf->c=N("p2");xf->d=N("l2");xf->br=nb++;R("RS","a0","a",P(c,v,"Rsec",.8));C("CW","a","b",Cw,0);{double cps=P(c,v,"Cps",0);if(cps>0){C("CPS1","p2","a",cps/2,0);C("CPS2","l2","b",cps/2,0);}}if(Csn>0){R("RSNS","a","ss",Rsn);C("CSNS","ss","b",Csn,0);}
 double q=195e-12*P(c,v,"kCj",.6);
 D("DA","a","rp",2e-15,2.2,.16,q,2,.45);D("DB","b","rp",2e-15,2.2,.16,q,2,.45);D("DC","rn","a",2e-15,2.2,.16,q,2,.45);D("DD","rn","b",2e-15,2.2,.16,q,2,.45);
 D("DCL","rp","cc",1e-9,1.9,.3,18e-12,.6,.35);C("CCL","cc","rn",Ccl,P(c,v,"vcc0",0));R("RCL","cc",P(c,v,"clx",0)?"x":"rn",Rcl);
 El*Lp=L("LP","rp","x1",Lc*nL,0);R("RLP","x1","x",.06*nL);El*Ln=L("LN","sg","n1",Lc*nL,0);R("RLN","n1","rn",.06*nL);
 C("CPLP","rp","x",4e-12,0);
 if(Cx>0){C("CX","x","cx",Cx,xc);R("RX","cx","om",Rx);}R("RXB","x","om",P(c,v,"Rxb",480e3));if(P(c,v,"Cxd",1e-9)>0)C("CXD","x","om",P(c,v,"Cxd",1e-9),xc);
 if(str){strcpy(a,"x");for(int i=0;i<8;i++){if(i==7)strcpy(b,"out");else sprintf(b,"y%d",i);char m[12];sprintf(m,"DS%d",i);D(m,a,b,4.9e-10,2,.042,72e-12,.6,.4);if(!pr){sprintf(m,"RB%d",i);R(m,a,b,20e6);}else{char p1[12],p2[12];snprintf(p1,12,"b%d_1",i+1);snprintf(p2,12,"b%d_2",i+1);R("RBa",a,p1,10e6);R("RBb",p1,p2,10e6);R("RBc",p2,b,10e6);}strcpy(a,b);}}
 else{D("DSTR","x","out",4.9e-10,16,.336,9e-12,4.8,.4);E[ne-1].st=E[ne-1].vd=-pre+xc;R("RBS","x","out",160e6);}
 if(!pr)R("RHV","out","om",200e6);else{char p[12]="out",q[12];for(int i=1;i<=24;i++){if(i==24)strcpy(q,"sg");else snprintf(q,12,"hd%d",i);R("RHD",p,q,10e6);strcpy(p,q);}}C("COUT","out","om",Co,pre);El*sh=R("RSH","om","sg",.05);R("RG","sg","0",1e6);C("CY","sg","0",P(c,v,"Cy",2.2e-9),0);
 double sd=P(c,v,"sd",2);El*sk=0,*sk2=0;if(Nl>0){double vs=pre/Nl;sk=S("K1","a","k",.1);C("CK","a","k",2e-12,0);if(P(c,v,"Cref",470e-12)>0){sk2=S("K2","b","kb",.1);R("RREF","kb","kc",510);C("CREF","kc","om",P(c,v,"Cref",470e-12),0);}C("CS","k","l0",Cs,0);R("RLI","l0","u0",510);strcpy(a,"u0");strcpy(b,"om");
  for(int i=0;i<Nl;i++){char m[12],nd[12],nu[12];sprintf(m,"DLA%d",i);D(m,b,a,1e-9,1.9*sd,.3*sd,18e-12/sd,.6*sd,.35);if(i==Nl-1)strcpy(nd,"lo");else sprintf(nd,"d%d",i);sprintf(m,"DLB%d",i);D(m,a,nd,1e-9,1.9*sd,.3*sd,18e-12/sd,.6*sd,.35);
   sprintf(m,"CLD%d",i);C(m,nd,b,Cl,vs);if(i<Nl-1){sprintf(nu,"u%d",i+1);sprintf(m,"CLA%d",i);C(m,nu,a,Cl,vs);strcpy(a,nu);}strcpy(b,nd);}
  if(!pr)R("ROUT","lo","out",Ro);else{char p[12]="lo",q[12];for(int i=1;i<=10;i++){if(i==10)strcpy(q,"out");else snprintf(q,12,"ro%d",i);R("ROUT",p,q,Ro/10);strcpy(p,q);}}}
 El*lcab=0,*load=0;int cab=(gap||Rl>0||Vz>0);if(cab){lcab=L("LCAB","out","g",Larc,0);if(gap){load=add(S_,"GAP","g","gm",1);load->on=0;El*z=add(V_,"VCATH","gm","om",Vc);z->br=nb++;}else if(Vz>0){R("RL","g","gm",Rl);El*z=add(V_,"VZ","gm","om",Vz);z->br=nb++;}else load=R("RL","g","om",Rl);}
 /* branch numbering for L, V, XF */
 int nl=0;for(int i=0;i<ne;i++)if(E[i].t==L_)E[i].br=nb++;int n0=nn,n1=nn+nb;if(n1>=NMAX){puts("too big");return 1;}
 for(int i=0;i<ne;i++){E[i].vd=0;if(E[i].t==C_)E[i].e=0;}
 double tcs=P(c,v,"tcs",200e-9),lim0=P(c,v,"lim0",1.186),lim1=P(c,v,"lim1",1.044);double t=0,cs=0,sa=0,vcf=0,comp=0,ea=0;int latch=0,ph=0;double Dfix=P(c,v,"Dfix",0);double toffcmd=-1;long k=0,K=(long)(T/dt);int ga=0,gb=0;
 double sis=0,th=0,tarc=-1,tbd=-1;int gst=0;long nm=0;double mI=0,mI2=0,mVo=0,mPi=0,Imx=-1e9,Imn=1e9,Vrm=0,Ipk=0,mCC=0,vom=0,Vxm=0,Vom_pre=0;double Pw[EMAX]={0};int nbd=0,next=0;double Bmx=0;double tlast=0;double q0=0;double PL=0,onT=0;
 int vm=P(c,v,"vmax",0);static double nmx[NMAX],nmn[NMAX];
 for(k=0;k<K;k++){t=k*dt;
  long kp=lround(ts/dt);double tc=(k%kp)*dt;int newc=k%kp==0;
  if(newc){ph^=1;latch=1;toffcmd=-1;}
  double ip=lk->i;cs+=(fabs(ip)/100*Rb-cs)*dt/tcs;
  double shv=20*(X[N("om")]-X[N("sg")]);sa+=(shv-sa)*dt/1e-6;
  double lim=lim0+lim1*Iset;double iref=t<ten?0:Iset;
  /* error amp: inverting node virtual at iref, integrator + zero, 1 MHz GBW neglected inside 30 us loop */
  double ie=(sa-iref)/10e3;vcf+=(-ie)*dt/cC;double ct=iref+vcf-ie*cR;if(ct>lim+.2){vcf-=(ct-lim-.2);ct=lim+.2;}if(ct<.05){vcf+=.05-ct;ct=.05;}comp=ct;
  double thr=(comp<lim?comp:lim)-.5;
  if(latch&&toffcmd<0&&tc>150e-9&&3*(cs+ramp*tc/ts)>thr)toffcmd=t+tdly;
  if(latch&&toffcmd>=0&&t>=toffcmd)latch=0;
  if(Dfix>0)latch=tc<Dfix*ts-1e-12;
  int en=latch&&(Dfix>0||tc>200e-9)&&tc<ts-60e-9&&t>=ten;ga=en&&ph;gb=en&&!ph;if(Dfix<=0&&3*(ramp*0.03)>thr)ga=gb=0;
  s1->on=s4->on=ga;s2->on=s3->on=gb;if(sk)sk->on=t<toff_relay;if(sk2)sk2->on=t<toff_relay;
  if(ga||gb)onT+=(t>tm)*dt;
  double r_load=Rl;if(!gap&&load&&t>tstep)load->v=Rl2;
  Lp->v=Lc*nL*Lroll(Lp->i,roll);Ln->v=Lc*nL*Lroll(Ln->i,roll);
  /* gap */
  double vg=0;if(gap){vg=X[N("g")]-X[N("om")];if(gst==0&&(vg>Vbd||(tfire>0&&!nbd&&t>=tfire))){gst=1;sis=2e-3;th=0;nbd++;if(tbd<0)tbd=t;}
   if(gst){double ig=lcab->i;if(ig<0)ig=0;sis+=(ig-sis)*dt/tau;if(gst==1){if(ig>=Itr)th+=dt;else th-=.2*dt;if(th<0)th=0;if(th>ttr){gst=2;tarc=t;tlast=t;}}
    if(sis<1.2e-3||(gst==2&&sis<.02)){gst=0;next++;}
    double g=sis<1e-4?1e-4:sis;double Ec=300*pow(g/.5,-.417);double dd=(gst==2&&Dgap>0)?Dgap:dg;load->on=1;load->v=Ec*dd/g;for(int i=0;i<ne;i++)if(!strcmp(E[i].nm,"VCATH"))E[i].v=gst==2?20:Vc;if(gst==0)load->on=0;}
   else load->on=0;
   if(!load->on||vg<0)for(int i=0;i<ne;i++)if(!strcmp(E[i].nm,"VCATH"))E[i].v=0;}
  /* Newton */
  for(int it=0;it<60;it++){for(int i=0;i<n1;i++){memset(A[i],0,sizeof(double)*n1);B[i]=0;A[i][i]=i<n0?1e-11:0;}
   for(int i=0;i<ne;i++){El*e=&E[i];int p=e->a,m=e->b;double g=0,I=0;switch(e->t){
     case R_:g=1/e->v;break;
     case S_:g=e->on?1/e->v:(e->nm[0]=='G'?1e-10:1e-7);if(e->nm[0]=='K'&&!e->on)g=1e-10;break;
     case C_:g=e->v/dt;I=-g*e->st;break;
     case D_:{double vd=e->vd,ex,x=vd/e->nVt;if(x>38){ex=exp(38)*(1+x-38);}else ex=exp(x);double id=e->Is*((x>38?ex:ex)-1),gd=e->Is*(x>38?exp(38):ex)/e->nVt+1e-10;double cc=cj(e,e->st);double ic=cc/dt*(vd-e->st);double gg=gd+cc/dt,ii=id+ic; /* junction with series Rs: eliminate */
        double den=1+gg*e->Rs;g=gg/den;I=(ii-gg*vd)/den;break;}
     case V_:{int r=n0+e->br;A[p][r]+=1;A[m][r]-=1;A[r][p]+=1;A[r][m]-=1;B[r]+=e->v;continue;}
     case L_:{int r=n0+e->br;A[p][r]+=1;A[m][r]-=1;A[r][p]+=1;A[r][m]-=1;A[r][r]-=e->v/dt;B[r]-=e->v/dt*e->i;continue;}
     case XF_:{int r=n0+e->br;/* v(a)-v(b)=n*(v(c)-v(d)); primary draws n*i */A[p][r]+=1;A[m][r]-=1;A[e->c][r]-=e->v;A[e->d][r]+=e->v;A[r][p]+=1;A[r][m]-=1;A[r][e->c]-=e->v;A[r][e->d]+=e->v;continue;}}
     A[p][p]+=g;A[m][m]+=g;A[p][m]-=g;A[m][p]-=g;B[p]-=I;B[m]+=I;}
   for(int j=0;j<n1;j++)A[0][j]=0;A[0][0]=1;B[0]=0;solve(n1);
   double er=0;for(int i=0;i<ne;i++)if(E[i].t==D_){El*e=&E[i];double vv=X[e->a]-X[e->b];double vd=e->vd,x=vd/e->nVt;double id=e->Is*((x>38?exp(38)*(1+x-38):exp(x))-1),gd=e->Is*(x>38?exp(38):exp(x))/e->nVt+1e-10,cc=cj(e,e->st);double gg=gd+cc/dt,ii=id+cc/dt*(vd-e->st);double cur=(ii-gg*vd+gg*vv)/(1+gg*e->Rs);double nv=vv-cur*e->Rs;double vcr=e->nVt*log(e->nVt/(1.414*e->Is));
      if(nv>vcr&&fabs(nv-vd)>2*e->nVt){if(vd>0){double ar=1+(nv-vd)/e->nVt;nv=ar>0?vd+e->nVt*log(ar):vcr;}else nv=e->nVt*log(nv/e->nVt);}
      double de=fabs(nv-vd);if(de>er)er=de;e->vd=nv;e->e=cur;}
   if(er<2e-3)break;if(it==59)q0++;}
  /* update + power */
  int ms=t>=tm;for(int i=0;i<ne;i++){El*e=&E[i];double vv=X[e->a]-X[e->b],cu=0;switch(e->t){case R_:cu=vv/e->v;break;case S_:cu=e->on?vv/e->v:0;break;case C_:cu=e->v/dt*(vv-e->st);e->st=vv;break;case D_:cu=e->e;e->st=e->vd;break;case V_:case L_:cu=X[n0+e->br];e->i=cu;break;case XF_:cu=X[n0+e->br];break;}
   if(fabs(vv)>e->vmx)e->vmx=fabs(vv);if(ms){Pw[i]+=vv*cu;if(fabs(cu)>e->pk)e->pk=fabs(cu);e->rms+=cu*cu;}}
  if(k%(int)(ts/dt)==0&&0)puts("");double io=Lp->i,vo=X[N("out")]-X[N("om")],vr=X[N("rp")]-X[N("rn")],vx=X[N("x")]-X[N("om")];
  if(vo>vom)vom=vo;if(vx>Vxm)Vxm=vx;if(vr>Vrm)Vrm=vr;if(fabs(lk->i)>Ipk)Ipk=fabs(lk->i);double Bf=lm->i*Lm/(Np*225e-6);if(fabs(Bf)>Bmx)Bmx=fabs(Bf);
  if(ms){nm++;mI+=io;mI2+=io*io;mVo+=vo;mPi+=-VI->i*Vin;if(io>Imx)Imx=io;if(io<Imn)Imn=io;mCC+=X[N("cc")]-X[N("rn")];if(cab)PL+=vo*lcab->i;}
  if(pr)for(int i=0;i<nn;i++)for(int j=0;j<i;j++){float q=fabs(X[i]-X[j]);if(q>PM[i][j])PM[i][j]=q;}
  if(vm)for(int i=1;i<nn;i++){double q=X[i]-X[N("sg")];if(q>nmx[i])nmx[i]=q;if(q<nmn[i])nmn[i]=q;}
  if(f&&k%dec==0)fprintf(f,"%.4g %.5g %.5g %.5g %.5g %.5g %.5g %.5g %d\n",t*1e6,vo,vx,io,cab?lcab->i:0,vr,lk->i,comp,gst);
 }
 if(f)fclose(f);double q1=1.0/nm;
 printf("Vo=%.4g Io=%.4g Ipp=%.3g Imin=%.3g Pin=%.4g Pout=%.4g eff=%.4g Vrect_pk=%.4g Vclamp=%.4g Ipri_pk=%.3g Ipri_rms=%.3g D=%.3g Bpk=%.3g Vx_max=%.4g Vout_max=%.5g gap=%d nbd=%d next=%d tbd_us=%.4g tarc_us=%.4g nonconv=%g\n",mVo*q1,mI*q1,Imx-Imn,Imn,mPi*q1,PL*q1,PL/mPi,Vrm,mCC*q1,Ipk,sqrt(lk->rms*q1),onT/(nm*dt),Bmx,Vxm,vom,gst,nbd,next,tbd*1e6,tarc*1e6,q0);
 if(P(c,v,"loss",0)){double sum=0,src=0;for(int i=0;i<ne;i++){if(E[i].t==V_&&!strcmp(E[i].nm,"VIN"))src=-Pw[i]*q1;else if(E[i].t!=XF_)sum+=Pw[i]*q1;}printf("  balance: source %.3f W, sum of all other elements %.3f W, error %.3f %%\n",src,sum,100*(src-sum)/src);for(int i=0;i<ne;i++)if(fabs(Pw[i]*q1)>.02)printf("  %-7s %8.3f W  Ipk %.3g A  Irms %.3g A  Vmax %.4g V\n",E[i].nm,Pw[i]*q1,E[i].pk,sqrt(E[i].rms*q1),E[i].vmx);}
 if(pr)for(int i=0;i<nn;i++)for(int j=0;j<i;j++)printf("PAIR %s %s %.0f\n",NN[i],NN[j],PM[i][j]);
 if(vm){for(int i=1;i<nn;i++)printf("  node %-6s %8.0f %8.0f V to SGND\n",NN[i],nmn[i],nmx[i]);for(int i=0;i<ne;i++)printf("  %-7s Vmax %.4g V\n",E[i].nm,E[i].vmx);}
 return 0;}
