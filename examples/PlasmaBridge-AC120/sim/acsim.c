/* PlasmaBridge AC120 switching model. Peak-current-mode full bridge, 6:8 transformer with leakage and magnetizing current,
   four-diode rectifier, RCD clamp, saturating choke, opto-coupled voltage and current loops, and the overvoltage trip.
   cc -O3 -march=native -ffast-math acsim.c -lm -o acsim ; ./acsim key=value ... */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define P(n,v) {#n,&n,v}
static double Vac,Io,Rl,Rl2,tstep,tend,dt,Vset,Iset,CTR,Cb,Np,Ns,Lk,Lm,Cs,Cj,L0,Isat,Co,Resr,Rp,Rs,Rdson,fosc,dead,Rb,Cv,Rfv,Cfv,Cfi,Rclamp,Cclamp,Vovp,fault,tfault,wave,Rline,Pcp,Cload,Vdc,sat,seed,Rsn,Csn,tref,Rth,Voff,Gcs;
static struct{const char*n;double*p;double v;}K[]={P(Vac,120),P(Rl,40),P(Rl2,0),P(tstep,.1),P(tend,.18),P(dt,3e-9),P(Vset,120),P(Iset,3.2),P(CTR,1.6),P(Cb,1410e-6),P(Np,6),P(Ns,8),P(Lk,.96e-6),P(Lm,76.7e-6),
 P(Cs,60e-12),P(Cj,90e-12),P(L0,220e-6),P(Isat,7.0),P(Co,200e-6),P(Resr,.25),P(Rp,.22),P(Rs,.40),P(Rdson,.15),P(fosc,213e3),P(dead,330e-9),P(Rb,5),P(Rfv,47e3),P(Cfv,2.2e-9),P(Cfi,47e-9),P(Rclamp,200e3),P(Cclamp,3e-9),
 P(Vovp,123.2),P(fault,0),P(tfault,1),P(wave,0),P(Rline,.55),P(Pcp,0),P(Cload,0),P(Vdc,0),P(Rsn,255),P(Csn,100e-12),P(tref,.03),P(Rth,5),P(Voff,.5),P(Gcs,2.75)};
int main(int c,char**a){
 int N=sizeof K/sizeof*K;for(int i=0;i<N;i++)*K[i].p=K[i].v;
 for(int j=1;j<c;j++){char*e=strchr(a[j],'=');if(!e)continue;*e=0;int k=0;for(int i=0;i<N;i++)if(!strcmp(K[i].n,a[j])){*K[i].p=atof(e+1);k=1;}if(!k){fprintf(stderr,"no %s\n",a[j]);return 1;}}
 double n=Ns/Np,vb=Vdc>0?Vdc:Vac*M_SQRT2-2,ip=0,im=0,vs=0,vr=0,iL=0,vc=0,vo=0,vcl=0,vsn=0,sPs=0,vcs=0,v1=0,xv=0,xi=0,cv=0,ci=0,vfb=0,imon=0,vol=0;
 double T=1/fosc,tc=0;int side=0,on=0,phase=0,shdn=0;double ton=0;
 double kv=1/50.5,pk_vo=0,mn_vo=1e9,pk_ip=0,pk_iL=0,pk_vr=0,pk_vs=0,pk_im=0,sIo=0,sVo=0,sIin=0,sIin2=0,sIp2=0,sIs2=0,sIac2=0,sPin=0,sPcl=0,sd=0,mnb=1e9,mxb=0,sCb2=0,rip_mx=0,rip_mn=1e9;long ns=0,cnt=0;double t_trip=-1,win=tend-1./60,sPd=0,sVset=0;double vfl=0,onT=0;
 double vpk_after=0;
 for(double t=0;t<tend;t+=dt,ns++){
  /* line and bus */
  double iac=0;if(Vdc<=0){double v=fabs(Vac*M_SQRT2*sin(2*M_PI*60*t))-1.9;iac=v>vb?(v-vb)/Rline:0;}
  double vbr=0,ib=0;
  /* oscillator */
  tc+=dt;if(tc>=T){tc-=T;side=!side;phase=1;ton=0;on=!shdn;if(on){}}
  if(on){ton+=dt;double lim=(v1-Voff)/Gcs;if(lim<0)lim=0;
   if((ton>250e-9&&vcs>=lim)||tc>T-dead||(lim<=0.004))on=0;}
  if(on){vbr=side?vb:-vb;vbr-=2*Rdson*ip;ib=side?ip:-ip;}
  else if(fabs(ip)>1e-3){vbr=ip>0?-(vb+1.4):(vb+1.4);ib=-fabs(ip);}
  double vp=vs/n;
  double dip=(vbr-vp-Rp*ip)/Lk;
  if(!on&&fabs(ip)<=1e-3){ip=0;dip=0;}
  double ip0=ip;ip+=dip*dt;if(!on&&ip0*ip<0)ip=0;
  im+=vp/Lm*dt;
  double is=(ip-im)/n;                      /* into the secondary node */
  /* secondary and rectifier nodes: two series-diode branches, forward (dr) and reverse (df), implicit step with the diode states iterated */
  double gs=Csn>0?1/(Rsn+dt/Csn):0,Rd=.25,A=(Cs+Cj)/dt,B=Cj/dt,x=vs,y=vr,sg=vs>=0?1:-1;int dr,df,dc;double ir=0,ifw=0,icl=0;
  for(int it=0;it<6;it++){dr=(sg*x-1.8-y)>0;df=(-sg*x-1.8-y)>0;dc=(y-vcl-1.2)>0;
   double g=1/Rd,a11=A+(dr?g:0)+(df?g:0),a12=(dr?-sg*g:0)+(df?sg*g:0),b1=A*vs+is+(dr?sg*1.8*g:0)-(df?sg*1.8*g:0);
   double a21=(dr?-sg*g:0)+(df?sg*g:0),a22=B+gs+(dr?g:0)+(df?g:0)+(dc?1/3.:0),b2=B*vr-iL+gs*vsn-(dr?1.8*g:0)-(df?1.8*g:0)+(dc?(vcl+1.2)/3:0);
   double D=a11*a22-a12*a21;double nx=(b1*a22-a12*b2)/D,ny=(a11*b2-a21*b1)/D;int same=fabs(nx-x)<1e-6&&fabs(ny-y)<1e-6;x=nx;y=ny;sg=x>=0?1:-1;if(same)break;}
  vs=x;vr=y;if(sg*x-1.8-y>0)ir=(sg*x-1.8-y)/Rd;if(-sg*x-1.8-y>0)ifw=(-sg*x-1.8-y)/Rd;if(y-vcl-1.2>0)icl=(y-vcl-1.2)/3;
  double isn=(y-vsn)*gs;vsn+=Csn>0?isn/Csn*dt:0;
  vcl+=(icl-(vcl-vo)/Rclamp)/Cclamp*dt;
  double L=L0/(1+(iL/Isat)*(iL/Isat)*.6);double vR=(iL+(vcl-vo)/Rclamp);
  /* output: capacitor with ESR, load, optional constant-power converter behind 5 R */
  double r=(Rl2>0&&t>tstep)?Rl2:Rl;double g=1/r+1/50000.;double icp=0;
  if(Pcp>0&&vol>40)icp=Pcp/(vol<60?60:vol);
  double ild=(Cload>0)?(vo-vol)/Rth:0;
  if(t<tstep)icp=0;if(Cload>0)vol+=(ild-icp)/Cload*dt;
  vo=(vc+Resr*(vR-ild))/(1+Resr*g);double ic=vR-vo*g-ild;vc+=ic/Co*dt;
  iL+=(vr-vo-.09*iL)/L*dt;if(iL<0)iL=0;
  if(Vdc<=0)vb+=(iac-ib)/Cb*dt;
  /* sensing and loops, op amps on 5 V */
  vcs+=(fabs(ip)/100*Rb-vcs)*dt/200e-9;
  imon+=(.4*iL-imon)*dt/.6e-6;
  vfb=vo*kv;if(fault==1&&t>tfault)vfb=0;   /* open voltage feedback */
  double vst=tref>0?Vset*(1-exp(-t/tref)):Vset;double ev=vst*kv-vfb,ei=.4*Iset-imon;
  double iv=ev/12e3,ii=ei/10e3;               /* into the summing node through 10k + 2k source */
  xv+=iv/Cfv*dt;xi+=ii/Cfi*dt;double tv=1.0+xv+iv*Rfv,ti=1.0+xi+ii*1e3;
  if(tv>3.5){tv=3.5;if(ev>0)xv=2.5-iv*Rfv;}if(tv<.5){tv=.5;if(ev<0)xv=-.5-iv*Rfv;}
  if(ti>3.5){ti=3.5;if(ei>0)xi=2.5-ii*1e3;}if(ti<.5){ti=.5;if(ei<0)xi=-.5-ii*1e3;}
  cv+=(tv-cv)*dt/2.5e-6;ci+=(ti-ci)*dt/2.5e-6;
  double vn=(12-2.5)*.56/4.16+2.5,m=(cv<ci?cv:ci)+.6;if(m<vn)vn=m;
  double iled=(vn-2.45)/560;if(iled<0)iled=0;
  double tgt=CTR*iled*1000;if(tgt>2.45)tgt=2.45;if(shdn)tgt=0;
  v1+=(tgt-v1)*dt/4e-6;
  if(vo>Vovp&&!shdn){t_trip=t;shdn=1;}
  /* measurements */
  if(fabs(ip)>pk_ip)pk_ip=fabs(ip);if(iL>pk_iL)pk_iL=iL;if(vr>pk_vr)pk_vr=vr;if(fabs(vs)>pk_vs)pk_vs=fabs(vs);if(vo>pk_vo)pk_vo=vo;if(t>tstep&&vo<mn_vo)mn_vo=vo;if(t>tstep&&vo>vpk_after)vpk_after=vo;
  if(t>win){cnt++;sPs+=isn*isn*Rsn;sVo+=vo;sIo+=vo*g+ild;sIin+=ib;sIp2+=ip*ip;sIs2+=is*is;sIac2+=iac*iac;sPin+=Vdc>0?vb*ib:iac*(vb+1.9+Rline*iac);sPcl+=(vcl-vo)*(vcl-vo)/Rclamp;if(vb<mnb)mnb=vb;if(vb>mxb)mxb=vb;sCb2+=(iac-ib)*(iac-ib);if(fabs(im)>pk_im)pk_im=fabs(im);onT+=on;if(vo>rip_mx)rip_mx=vo;if(vo<rip_mn)rip_mn=vo;}
  if(wave>0&&t>=tend-wave&&ns%5==0)printf("%.4f %.2f %.3f %.3f %.2f %.2f %.3f %.3f\n",(t-(tend-wave))*1e6,vb,ip,im,vs,vr,iL,vo);
  if(wave<0&&ns%5000==0)printf("%.4f %.2f %.3f %.3f %.3f %.3f %.3f %.3f\n",t*1e3,vb,vo,iL,v1,cv,ci,vol);
 }
 double d=cnt;
 fprintf(wave?stderr:stdout,"Vo %.2f (max %.2f, min after step %.2f, ripple %.2f) Io %.3f Pin %.0f eff %.3f | bus %.0f-%.0f Iac_rms %.2f Icap %.2f | Ip_pk %.1f rms %.2f Is_rms %.2f im_pk %.2f iL_pk %.2f duty %.2f | rect_pk %.0f clamp %.0f V %.2f W | snub %.2f W | trip %.3f ms\n",
  sVo/d,pk_vo,mn_vo,rip_mx-rip_mn,sIo/d,sPin/d,sVo/d*sIo/d/(sPin/d),mnb,mxb,sqrt(sIac2/d),sqrt(sCb2/d),pk_ip,sqrt(sIp2/d),sqrt(sIs2/d),pk_im,pk_iL,onT/d,pk_vr,vcl,sPcl/d,sPs/d,t_trip*1e3);
}
