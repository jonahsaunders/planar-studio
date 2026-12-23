/* Grid router for the low-voltage nets of PlasmaBridge R5. 4 signal layers, 0.1 mm grid, rip-up and retry.
   input (stdin): see route.py. output: "S net layer w x0 y0 x1 y1" and "V net x y" lines */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define NL 4
#define G 0.1f
static int NX,NY,NC;
typedef unsigned char u8;
#define ID(l,x,y) ((l)*NC+(y)*NX+(x))
typedef struct{int net,mask,kind;float x,y,hx,hy,a;float px[24],py[24];int np;}Obs; /* kind 0 rot rect,1 disc,2 capsule(x,y)-(hx,hy) r=a,3 polygon, 4 via-only keepout (own SMD pad) */
typedef struct{int l;float x,y;}Term;
typedef struct{float w,clr;int dom,plane,nt,prio;Term t[64];char name[16];}Net;
typedef struct{int net,l;float w,x0,y0,x1,y1;}Seg; typedef struct{int net;float x,y;}Via;
static Obs*ob;static int no;static Net*nt;static int nn;static Seg*sg;static int ns;static Via*vi;static int nv;
static u8*hard,*vhard;static float*stat,*soft,*vsoft,*hist,*vhist;static u8*dom[8];static float*g;static int*from;static u8*closed;
static const float VR=0.3f;static int*al;
static float dseg(float px,float py,float x0,float y0,float x1,float y1){float dx=x1-x0,dy=y1-y0,l=dx*dx+dy*dy,t=l>0?((px-x0)*dx+(py-y0)*dy)/l:0;t=t<0?0:t>1?1:t;dx=x0+t*dx-px;dy=y0+t*dy-py;return sqrtf(dx*dx+dy*dy);}
static float dobs(Obs*o,float x,float y){
 if(o->kind==1){float dx=x-o->x,dy=y-o->y;return sqrtf(dx*dx+dy*dy)-o->hx;}
 if(o->kind==2)return dseg(x,y,o->x,o->y,o->hx,o->hy)-o->a;
 if(o->kind==3){float d=1e9;int in=0;for(int i=0,j=o->np-1;i<o->np;j=i++){float e=dseg(x,y,o->px[i],o->py[i],o->px[j],o->py[j]);if(e<d)d=e;if((o->py[i]>y)!=(o->py[j]>y)&&x<(o->px[j]-o->px[i])*(y-o->py[i])/(o->py[j]-o->py[i])+o->px[i])in=!in;}return in?-d:d;}
 float dx=x-o->x,dy=y-o->y,c=cosf(o->a),s=sinf(o->a);float u=fabsf(dx*c-dy*s)-o->hx,v=fabsf(dx*s+dy*c)-o->hy;float a=u>0?u:0,b=v>0?v:0;return (u>0||v>0)?sqrtf(a*a+b*b):(u>v?u:v);}
static void bbox(Obs*o,float r,int*x0,int*y0,int*x1,int*y1){float a,b,c,d;
 if(o->kind==1){a=o->x-o->hx;c=o->x+o->hx;b=o->y-o->hx;d=o->y+o->hx;}
 else if(o->kind==2){a=fminf(o->x,o->hx)-o->a;c=fmaxf(o->x,o->hx)+o->a;b=fminf(o->y,o->hy)-o->a;d=fmaxf(o->y,o->hy)+o->a;}
 else if(o->kind==3){a=b=1e9;c=d=-1e9;for(int i=0;i<o->np;i++){a=fminf(a,o->px[i]);c=fmaxf(c,o->px[i]);b=fminf(b,o->py[i]);d=fmaxf(d,o->py[i]);}}
 else{float R=sqrtf(o->hx*o->hx+o->hy*o->hy);a=o->x-R;c=o->x+R;b=o->y-R;d=o->y+R;}
 *x0=(int)((a-r)/G)-1;*x1=(int)((c+r)/G)+2;*y0=(int)((b-r)/G)-1;*y1=(int)((d+r)/G)+2;if(*x0<0)*x0=0;if(*y0<0)*y0=0;if(*x1>=NX)*x1=NX-1;if(*y1>=NY)*y1=NY-1;}
static int ban=0;
static void prep(int n){Net*N=&nt[n];float hw=N->w/2;memset(hard,0,NL*NC);memset(stat,0,4*NL*NC);memset(vhard,0,NC);memset(soft,0,sizeof(float)*NL*NC);memset(vsoft,0,sizeof(float)*NC);
 u8*D=dom[N->dom];
 if(ban)for(int i=0;i<NC;i++)hard[NC+i]=hard[2*NC+i]=1;      /* inner layers stay solid planes */
 for(int i=0;i<NC;i++){float d=D[i]*0.05f;if(d<hw+0.05f)for(int l=0;l<NL;l++)hard[l*NC+i]=1;if(d<VR+0.05f)vhard[i]=1;}
 for(int k=0;k<no;k++){Obs*o=&ob[k];int soften=0,tonly=0;Obs qq=*o;if(o->kind==5||o->kind==6){soften=o->kind==5;tonly=1;qq.kind=3;}int own=o->net>=0&&o->net==al[n];if(own&&o->kind!=4)continue;if(o->kind==4&&!own)continue;
  float r=o->kind==4?VR+0.06f:N->clr+hw,rv=o->kind==4?VR+0.06f:N->clr+VR;float R=r>rv?r:rv;int x0,y0,x1,y1;Obs q=qq;if(o->kind==4)q.kind=0;bbox(&q,R,&x0,&y0,&x1,&y1);
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float d=dobs(&q,x*G,y*G);if(d<R){if(o->kind!=4&&d<r)for(int l=0;l<NL;l++)if(o->mask>>l&1){if(soften)stat[ID(l,x,y)]=4;else hard[ID(l,x,y)]=1;}if(d<rv&&!tonly)vhard[y*NX+x]=1;}}}
 for(int k=0;k<ns;k++){Seg*s=&sg[k];if(al[s->net]==al[n])continue;Obs q={0};q.kind=2;q.x=s->x0;q.y=s->y0;q.hx=s->x1;q.hy=s->y1;q.a=s->w/2;float c=fmaxf(N->clr,nt[s->net].clr),r=c+hw,rv=c+VR;int x0,y0,x1,y1;bbox(&q,fmaxf(r,rv),&x0,&y0,&x1,&y1);
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float d=dobs(&q,x*G,y*G);if(d<r)soft[ID(s->l,x,y)]=1;if(d<rv)vsoft[y*NX+x]=1;}}
 for(int k=0;k<nv;k++){Via*v=&vi[k];if(al[v->net]==al[n])continue;Obs q={0};q.kind=1;q.x=v->x;q.y=v->y;q.hx=VR;float c=fmaxf(N->clr,nt[v->net].clr),r=c+hw,rv=c+VR;int x0,y0,x1,y1;bbox(&q,fmaxf(r,rv),&x0,&y0,&x1,&y1);
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float d=dobs(&q,x*G,y*G);if(d<r)for(int l=0;l<NL;l++)soft[ID(l,x,y)]=1;if(d<rv)vsoft[y*NX+x]=1;}}
 for(int k=0;k<nv;k++)if(al[vi[k].net]==al[n]){int cx=(int)(vi[k].x/G+.5f),cy=(int)(vi[k].y/G+.5f);for(int y=cy-6;y<=cy+6;y++)for(int x=cx-6;x<=cx+6;x++)if(x>=0&&y>=0&&x<NX&&y<NY&&(x!=cx||y!=cy)&&hypotf(x-cx,y-cy)*G<0.56f)vhard[y*NX+x]=1;}
}
/* heap */
typedef struct{float f;int i;}HN;static HN*hp;static int hn,hc;
static void push(float f,int i){if(hn==hc){hc*=2;hp=realloc(hp,hc*sizeof(HN));}int k=hn++;while(k){int p=(k-1)/2;if(hp[p].f<=f)break;hp[k]=hp[p];k=p;}hp[k].f=f;hp[k].i=i;}
static HN pop(void){HN r=hp[0],l=hp[--hn];int k=0;for(;;){int c=2*k+1;if(c>=hn)break;if(c+1<hn&&hp[c+1].f<hp[c].f)c++;if(hp[c].f>=l.f)break;hp[k]=hp[c];k=c;}hp[k]=l;return r;}
static int*src;static int nsrc;static u8*tgt;
static float PF;
static int search(int n,int*path,int*plen,float tx0,float ty0,float tx1,float ty1){
 Net*N=&nt[n];int plane=N->plane;hn=0;static int*touch;static int ntouch;if(!touch)touch=malloc(sizeof(int)*NL*NC);
 for(int i=0;i<ntouch;i++){g[touch[i]]=1e30f;closed[touch[i]]=0;}ntouch=0;
 #define H(x,y) (plane?0:({float ax=(x)<tx0?tx0-(x):(x)>tx1?(x)-tx1:0,ay=(y)<ty0?ty0-(y):(y)>ty1?(y)-ty1:0;float mn=ax<ay?ax:ay,mx=ax<ay?ay:ax;(mx+0.414f*mn);}))
 for(int i=0;i<nsrc;i++){int s=src[i];if(g[s]>0){if(g[s]>1e29f)touch[ntouch++]=s;g[s]=0;from[s]=-1;int c=s%NC;push(H(c%NX,c/NX),s);}}
 static const int DX[8]={1,-1,0,0,1,1,-1,-1},DY[8]={0,0,1,-1,1,-1,1,-1};
 while(hn){HN t=pop();int i=t.i;if(closed[i])continue;closed[i]=1;int l=i/NC,c=i%NC,x=c%NX,y=c/NX;
  if((plane&&from[i]!=-1&&0)||(!plane&&tgt[i])){int k=0,j=i;while(j!=-1){path[k++]=j;j=from[j];}*plen=k;return 1;}
  if(plane&&!vhard[c]&&vsoft[c]*PF<50){/* drop a via here */ int k=0,j=i;while(j!=-1){path[k++]=j;j=from[j];}*plen=k;return 2;}
  float g0=g[i];int pf=from[i];int pd=-1;if(pf>=0&&pf/NC==l){int q=pf%NC;int ddx=x-q%NX,ddy=y-q/NX;for(int d=0;d<8;d++)if(DX[d]==ddx&&DY[d]==ddy)pd=d;}
  for(int d=0;d<8;d++){int X=x+DX[d],Y=y+DY[d];if(X<1||Y<1||X>=NX-1||Y>=NY-1)continue;int j=ID(l,X,Y);if(closed[j])continue;if(hard[j]&&!tgt[j])continue;
   float w=(d<4?1:1.414f);float cs=w*((l==0||l==3)?1.0f:1.08f)+ (pd>=0&&pd!=d?0.6f:0)+w*(soft[j]*PF+hist[j]+stat[j]);
   float ng=g0+cs;if(ng<g[j]-1e-4f){if(g[j]>1e29f)touch[ntouch++]=j;g[j]=ng;from[j]=i;push(ng+H(X,Y),j);}}
  if(!vhard[c]&&!plane)for(int m=0;m<NL;m++)if(m!=l){int j=ID(m,x,y);if(closed[j]||hard[j])continue;float ng=g0+14+vsoft[c]*PF*3+vhist[c];if(ng<g[j]-1e-4f){if(g[j]>1e29f)touch[ntouch++]=j;g[j]=ng;from[j]=i;push(ng+H(x,y),j);}}
 }return 0;}
static void rip(int n){int k=0;for(int i=0;i<ns;i++)if(sg[i].net!=n)sg[k++]=sg[i];ns=k;k=0;for(int i=0;i<nv;i++)if(vi[i].net!=n)vi[k++]=vi[i];nv=k;}
static int route(int n){Net*N=&nt[n];prep(n);int ok=1;static int*path;if(!path)path=malloc(sizeof(int)*NL*NC);
 int left=N->nt;u8 done[64]={0};nsrc=0;
 #define CELL(t) ID((t).l<0?0:(t).l,(int)((t).x/G+.5f),(int)((t).y/G+.5f))
 #define ADDSRC(t) do{if((t).l<0){for(int q=0;q<NL;q++)src[nsrc++]=ID(q,(int)((t).x/G+.5f),(int)((t).y/G+.5f));}else src[nsrc++]=CELL(t);}while(0)
 if(N->plane){for(int k=0;k<N->nt;k++){nsrc=0;ADDSRC(N->t[k]);int pl;int r=search(n,path,&pl,0,0,0,0);if(!r){ok=0;fprintf(stderr,"plane fail %s %.2f %.2f\n",N->name,N->t[k].x,N->t[k].y);continue;}
   int c=path[0]%NC;vi[nv++]=(Via){n,(c%NX)*G,(c/NX)*G};
   for(int q=0;q+1<pl;q++){int a=path[q],b=path[q+1];sg[ns++]=(Seg){n,a/NC,N->w,(a%NC%NX)*G,(a%NC/NX)*G,(b%NC%NX)*G,(b%NC/NX)*G};}
   int e=path[pl-1];sg[ns++]=(Seg){n,e/NC,N->w,(e%NC%NX)*G,(e%NC/NX)*G,N->t[k].x,N->t[k].y};
   for(int y=(int)((c/NX))-6;y<=c/NX+6;y++)for(int x=c%NX-6;x<=c%NX+6;x++)if(x>0&&y>0&&x<NX&&y<NY&&hypotf(x-c%NX,y-c/NX)*G<0.56f)vhard[y*NX+x]=1;}
  return ok;}
 done[0]=1;left--;ADDSRC(N->t[0]);
 while(left>0){memset(tgt,0,NL*NC);float a=1e9,b=1e9,c=-1e9,d=-1e9;
  for(int k=0;k<N->nt;k++)if(!done[k]){Term*t=&N->t[k];if(t->l<0)for(int q=0;q<NL;q++)tgt[ID(q,(int)(t->x/G+.5f),(int)(t->y/G+.5f))]=1;else tgt[CELL(*t)]=1;float x=t->x/G,y=t->y/G;a=fminf(a,x-1);c=fmaxf(c,x+1);b=fminf(b,y-1);d=fmaxf(d,y+1);}
  int pl;int r=search(n,path,&pl,a,b,c,d);if(!r){fprintf(stderr,"fail %s left %d\n",N->name,left);ok=0;break;}
  int e=path[0];for(int k=0;k<N->nt;k++)if(!done[k]){Term*t=&N->t[k];int cc=ID(0,(int)(t->x/G+.5f),(int)(t->y/G+.5f));if(cc==e%NC&&(t->l<0||t->l==e/NC)){done[k]=1;left--;ADDSRC(*t);if(t->l>=0||1)sg[ns++]=(Seg){n,e/NC,N->w,(e%NC%NX)*G,(e%NC/NX)*G,t->x,t->y};}}
  int f=path[pl-1];for(int k=0;k<N->nt;k++){Term*t=&N->t[k];int cc=ID(0,(int)(t->x/G+.5f),(int)(t->y/G+.5f));if(cc==f%NC&&hypotf((f%NC%NX)*G-t->x,(f%NC/NX)*G-t->y)>1e-4)sg[ns++]=(Seg){n,f/NC,N->w,(f%NC%NX)*G,(f%NC/NX)*G,t->x,t->y};}
  for(int q=0;q<pl;q++){src[nsrc++]=path[q];if(q+1<pl){int A=path[q],B=path[q+1];if(A/NC!=B/NC){vi[nv++]=(Via){n,(A%NC%NX)*G,(A%NC/NX)*G};for(int m=0;m<NL;m++)src[nsrc++]=ID(m,A%NC%NX,A%NC/NX);
     int cx=A%NC%NX,cy=A%NC/NX;for(int y=cy-6;y<=cy+6;y++)for(int x=cx-6;x<=cx+6;x++)if((x!=cx||y!=cy)&&hypotf(x-cx,y-cy)*G<0.56f)vhard[y*NX+x]=1;}
    else sg[ns++]=(Seg){n,A/NC,N->w,(A%NC%NX)*G,(A%NC/NX)*G,(B%NC%NX)*G,(B%NC/NX)*G};}}
 }return ok;}
static int conflicts(int n,u8*hit){int c=0;float cn=nt[n].clr;
 for(int i=0;i<ns;i++)if(sg[i].net==n){Seg*s=&sg[i];for(int j=0;j<ns;j++){Seg*t=&sg[j];if(al[t->net]==al[n]||t->l!=s->l||hit[t->net])continue;float C=fmaxf(cn,nt[t->net].clr)+(s->w+t->w)/2-0.012f;if(fminf(t->x0,t->x1)-C>fmaxf(s->x0,s->x1)||fmaxf(t->x0,t->x1)+C<fminf(s->x0,s->x1)||fminf(t->y0,t->y1)-C>fmaxf(s->y0,s->y1)||fmaxf(t->y0,t->y1)+C<fminf(s->y0,s->y1))continue;
   float d=fminf(fminf(dseg(s->x0,s->y0,t->x0,t->y0,t->x1,t->y1),dseg(s->x1,s->y1,t->x0,t->y0,t->x1,t->y1)),fminf(dseg(t->x0,t->y0,s->x0,s->y0,s->x1,s->y1),dseg(t->x1,t->y1,s->x0,s->y0,s->x1,s->y1)));
   if(d<C){hit[t->net]=1;c++;int x=(int)(s->x0/G+.5f),y=(int)(s->y0/G+.5f);for(int Y=y-2;Y<=y+2;Y++)for(int X=x-2;X<=x+2;X++)if(X>=0&&Y>=0&&X<NX&&Y<NY)hist[ID(s->l,X,Y)]+=0.5f;}}
  for(int j=0;j<nv;j++)if(al[vi[j].net]!=al[n]&&!hit[vi[j].net]&&dseg(vi[j].x,vi[j].y,s->x0,s->y0,s->x1,s->y1)<fmaxf(cn,nt[vi[j].net].clr)+VR+s->w/2-0.012f){hit[vi[j].net]=1;c++;}}
 for(int i=0;i<nv;i++)if(vi[i].net==n){for(int j=0;j<ns;j++)if(al[sg[j].net]!=al[n]&&!hit[sg[j].net]&&dseg(vi[i].x,vi[i].y,sg[j].x0,sg[j].y0,sg[j].x1,sg[j].y1)<fmaxf(cn,nt[sg[j].net].clr)+VR+sg[j].w/2-0.012f){hit[sg[j].net]=1;c++;int x=(int)(vi[i].x/G+.5f),y=(int)(vi[i].y/G+.5f);vhist[y*NX+x]+=3;}
  for(int j=0;j<nv;j++)if(al[vi[j].net]!=al[n]&&!hit[vi[j].net]&&hypotf(vi[i].x-vi[j].x,vi[i].y-vi[j].y)<fmaxf(cn,nt[vi[j].net].clr)+2*VR-0.012f){hit[vi[j].net]=1;c++;}}
 return c;}
int main(int ac,char**av){int maxit=ac>1?atoi(av[1]):2000;ban=ac>2?atoi(av[2]):0;int nd;float W,H;if(scanf("%f %f %d",&W,&H,&nd)!=3)return 1;NX=(int)(W/G)+1;NY=(int)(H/G)+1;NC=NX*NY;
 for(int k=0;k<nd;k++){dom[k]=calloc(NC,1);int np;scanf("%d",&np);Obs o={0};o.kind=3;o.np=np;for(int i=0;i<np;i++)scanf("%f %f",&o.px[i],&o.py[i]);for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){float d=-dobs(&o,x*G,y*G);dom[k][y*NX+x]=d<=0?0:d>12?240:(u8)(d/0.05f);}}
 scanf("%d",&nn);nt=calloc(nn,sizeof(Net));for(int i=0;i<nn;i++){Net*N=&nt[i];scanf("%15s %f %f %d %d %d",N->name,&N->w,&N->clr,&N->dom,&N->plane,&N->nt);for(int k=0;k<N->nt;k++)scanf("%d %f %f",&N->t[k].l,&N->t[k].x,&N->t[k].y);}
 scanf("%d",&no);ob=calloc(no,sizeof(Obs));for(int i=0;i<no;i++){Obs*o=&ob[i];scanf("%d %d %d",&o->net,&o->mask,&o->kind);if(o->kind==3||o->kind==5||o->kind==6){scanf("%d",&o->np);for(int k=0;k<o->np;k++)scanf("%f %f",&o->px[k],&o->py[k]);}else scanf("%f %f %f %f %f",&o->x,&o->y,&o->hx,&o->hy,&o->a);}
 al=malloc(4*nn);for(int i=0;i<nn;i++)scanf("%d",&al[i]);
 stat=calloc(NL*NC,4);hard=malloc(NL*NC);vhard=malloc(NC);soft=malloc(4*NL*NC);vsoft=malloc(4*NC);hist=calloc(NL*NC,4);vhist=calloc(NC,4);g=malloc(4*NL*NC);from=malloc(4*NL*NC);closed=calloc(NL*NC,1);tgt=calloc(NL*NC,1);src=malloc(4*4000000);hc=1<<20;hp=malloc(hc*sizeof(HN));sg=malloc(sizeof(Seg)*2000000);vi=malloc(sizeof(Via)*20000);
 for(int i=0;i<NL*NC;i++)g[i]=1e30f;
 int*Q=malloc(4*1000000),qh=0,qt=0;u8*inq=calloc(nn,1);int*cnt=calloc(nn,4);for(int i=0;i<nn;i++){Q[qt++]=i;inq[i]=1;}int it=0,failed=0;
 while(qh<qt&&it<maxit){int n=Q[qh++];inq[n]=0;rip(n);cnt[n]++;PF=3.0f+2.0f*cnt[n];if(PF>60)PF=60;int r=route(n);if(!r){failed++;}
  u8*hit=calloc(nn,1);conflicts(n,hit);for(int k=0;k<nn;k++)if(hit[k]){rip(k);if(!inq[k]){Q[qt++]=k;inq[k]=1;}}free(hit);it++;if(it%50==0){fprintf(stderr,"it %d queue %d\n",it,qt-qh);}}
 fprintf(stderr,"iterations %d queue left %d failures %d\n",it,qt-qh,failed);for(;qh<qt;qh++)fprintf(stderr,"open %s\n",nt[Q[qh]].name);
 for(int i=0;i<ns;i++)printf("S %d %d %g %.3f %.3f %.3f %.3f\n",sg[i].net,sg[i].l,sg[i].w,sg[i].x0,sg[i].y0,sg[i].x1,sg[i].y1);for(int i=0;i<nv;i++)printf("V %d %.3f %.3f\n",vi[i].net,vi[i].x,vi[i].y);return 0;}
