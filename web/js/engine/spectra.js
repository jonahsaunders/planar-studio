// Experimental AC model. Complex numbers are [real, imaginary].
import {buildCoil, analyse, skinDepth, MU0, sweep} from './coil.js';
const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i));
/** @param {number[]} left @param {number[]} right */
const add=([a,b],[c,d])=>[a+c,b+d];
/** @param {number[]} left */
const neg=([x,y])=>[-x,-y];
/** @param {number[]} left @param {number[]} right */
const mul=([a,b],[c,d])=>[a*c-b*d,a*d+b*c];
/** @param {number[]} left */
const inv=([x,y])=>[x/(x*x+y*y),-y/(x*x+y*y)];
const tau=Math.PI*2;
const zeros=n=>seq(n,()=>seq(n+1,()=>[0,0]));
function solve(m) {
  const n=m.length;
  for(let i=0;i<n;i++){
    let best=i;
    for(let j=i+1;j<n;j++)if(Math.hypot(...m[j][i])>Math.hypot(...m[best][i]))best=j;
    [m[i],m[best]]=[m[best],m[i]];
    const scale=inv(m[i][i]);
    for(let k=i;k<=n;k++)m[i][k]=mul(m[i][k],scale);
    for(let j=0;j<n;j++)if(i!==j){
      const a=neg(m[j][i]);
      for(let k=i;k<=n;k++)m[j][k]=add(m[j][k],mul(a,m[i][k]));
    }
  }
  return m.map(row=>row[n]);
}

// Local straight sections of up to three adjacent turns. Constrain the total
// current in each strip to 1 A, allowing redistribution between filaments.
export function redistribution(c,a,f,n=6){
  const groups=a.turns>=3?3:1,cells=n*2,N=groups*cells;
  const w=c.traceW*.001/n,t=a.tCu*.001/2,dc=a.rho/(w*t);
  const points=seq(N,i=>[Math.floor(i/cells)*a.pitch*.001+i%n*w,Math.floor(i/n)%2*t]);
  const m=zeros(N+groups);
  for(let i=0;i<N;i++){
    const g=N+Math.floor(i/cells);
    m[i][g]=[-1,0];m[g][i]=[1,0];m[g][N+groups]=[1,0];
    for(let j=0;j<N;j++){
      const r=i===j?.2235*(w+t):Math.hypot(points[i][0]-points[j][0],points[i][1]-points[j][1]);
      m[i][j]=[i===j?dc:0,-f*MU0*Math.log(r)];
    }
  }
  const mid=groups===3?cells:0;
  const current=solve(m).slice(mid,mid+cells).map(z=>Math.hypot(...z));
  return {ratio:Math.max(1,cells*current.reduce((s,x)=>s+x*x,0)),current};
}

// Preserve the original low-frequency capacitance energy under a linear
// voltage profile. A nonlocal branch spans several series sections.
export function network(c,a,f,opt={}) {
  const n=opt.sections||10;
  if(!Number.isInteger(n)||n<3||n>40)throw Error('Choose 3–40 sections.');
  const w=f*tau, R=redistribution(c,a,f,opt.strips||5);
  const d=skinDepth(f,a.rho),plating=(opt.plating??25)*1e-6;
  const via=a.viaR*25e-6/plating*(1+(plating/(2*d))**4)**.25;
  const terminal=(opt.contactMilliOhm||0)*.002;
  const resistance=(a.Rdc-a.viaR)*R.ratio+via+terminal;
  const shortL=(opt.shortNH||100)*1e-9,shortR=(opt.shortMilliOhm||20)*.001;
  const reflected=mul([(w*(opt.coupling||0))**2*a.L*shortL,0],inv([shortR,w*shortL]));
  const z=add([resistance,w*a.L],reflected);
  const node=zeros(n);node[n-1][n]=[1,0];
  function branch(i,j,y){
    node[i][i]=add(node[i][i],y);
    if(j<0)return;
    node[j][j]=add(node[j][j],y);
    node[i][j]=add(node[i][j],neg(y));node[j][i]=add(node[j][i],neg(y));
  }
  const erInf=opt.erInf||c.epsR,x=f/(opt.relaxMHz*1e6||1e9);
  if(erInf>c.epsR)throw Error('High-frequency permittivity must be at most the static value.');
  const de=c.epsR-erInf,er=erInf+de/(1+x*x),loss=de*x/(1+x*x)+er*(opt.tanD||0);
  const cap=(p,air=0)=>[w*p*loss/(c.epsR+air),w*p*(er+air)/(c.epsR+air)];
  const plane=(opt.planeGap>0?8.8541878128e-12*c.epsR*a.lenTotal*c.traceW/opt.planeGap:0);
  for(let i=0;i<n;i++){
    branch(i,i-1,mul([n,0],inv(z)));
    branch(i,-1,cap(plane/n));
    branch(i,i-1,cap(a.Cturn*n,1));
  }
  const span=Math.ceil(n/2);
  for(let i=span-1;i<n;i++)branch(i,i-span,cap(a.Cinter*(n/span)**2/(n-span+1)));
  branch(n-1,-1,[0,w*c.cExtra*1e-12]);
  const [re,im]=solve(node)[n-1];
  if(!Number.isFinite(re+im)||re<0)throw Error('The distributed model did not converge.');
  return {f,re,im,mag:Math.hypot(re,im),resistance,via,terminal,reflected:reflected[0],er,ratio:R.ratio,profile:R.current};
}

export function resonanceMargin(predictedHz,operatingHz,measuredHz=null){
  const modeled=predictedHz/operatingHz,measured=measuredHz>0?measuredHz/operatingHz:null;
  return {modeled,measured,passes:Math.min(modeled,measured??Infinity)>=3};
}

export function spectrum(c,opt={},progress = (_update) =>{}){
  if(c.layers>1&&c.connection!=='series')throw Error('Choose a series winding for the distributed network.');
  if(!(c.freq>0&&c.traceW>0&&c.epsR>=1))throw Error('Check frequency, width and dielectric.');
  const coil=buildCoil(c),a=analyse(c,coil),history=[];
  let previous=null;
  for(const [length,cap] of [[.8,800],[.4,1600],[.2,3200],[.1,6400]]){
    const L=analyse(c,coil,{segmentCap:cap,segmentLengthMM:length}).L;
    const change=previous?Math.abs(L/previous-1):null;
    history.push({length,cap,L,change});
    if(history.length>2 && change<.002 && history.at(-2).change<.002)break;
    previous=L;
  }
  const refined={...a,L:history.at(-1).L},at=network(c,refined,c.freq,opt);
  const fine=network(c,refined,c.freq,{...opt,sections:20,strips:9});
  const ref=sweep(c,a,Math.min(c.freq/10,a.srf/20),Math.max(c.freq*3,a.srf*2),81);
  const curve=ref.map((v,i)=>{
    if(i%8===0)progress({done:i,total:ref.length});
    const z=network(c,refined,v.f,opt);
    return {f:v.f,mag:z.mag,reference:v.Z,re:z.re,im:z.im};
  });
  const i=curve.findIndex((p,i)=>i>0&&p.im<=0&&curve[i-1].im>0);
  const srf=i>0?curve[i-1].f+(curve[i].f-curve[i-1].f)*curve[i-1].im/(curve[i-1].im-curve[i].im):null;
  return {at,fine,history,curve,srf,relativeChange:Math.abs(fine.mag/at.mag-1),
    converged:history.slice(-2).every(q=>q.change!==null&&q.change<.002),options:opt};
}
