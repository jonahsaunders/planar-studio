import * as m from '../../../web/js/engine/coil.js';
import fs from 'node:fs';
const cfg={shape:'circle',turns:4,dOuter:20,dInner:5,traceW:0.85,traceS:0.25,layers:2,connection:'series',ppt:144,boardT:1.6,epsR:4.4,copperOz:1,viaDrill:.35,viaPad:.75,padSize:1,padDrill:0,freq:2.4e6,current:.5,tempC:25,cExtra:0};

const coil=m.buildCoil(cfg), a=m.analyse(cfg,coil,{segmentLengthMM:.25});
const [top,bot]=coil.layers, z=top.z, A=[...coil.leads[0].pts.slice().reverse(),...top.pts].map(([x,y])=>[x,y,z]), B=[...bot.pts,...coil.leads[1].pts].map(([x,y])=>[x,y,-z]);
const path=[...A,...B];const f=cfg.freq,w=f*Math.PI*2;
const fil=(pts,h=.35)=>m.toFilaments([pts],h,8000);
let P=fil(path,.25), mutual=(p,q)=>m.mutualOf(p,q,0);
const circle=(x,y,zz,rx,ry,n=160)=>Array.from({length:n+1},(_,i)=>[x+rx*Math.cos(i*2*Math.PI/n),y+ry*Math.sin(i*2*Math.PI/n),zz]);
const mkprobe=(x,y,h)=>{let v=fil(circle(x,y,z+h,2,2,64),.22);return {x,y,h,v,m1:mutual(P,v)}};
const probes=[];for(let x of [-26,-25,-24])for(let y of [-3,0,3])for(let h of [.25,0.75,1.5])probes.push(mkprobe(x,y,h));
const log=t=>20*Math.log10(t);

const core={cfg,L:a.L,Rdc:a.Rdc,Rac:a.Rac,srf:a.srf,A,B};
const scan=Array.from({length:53},(_,j)=>mkprobe(-32+j*.25,0,.75));
const side=Array.from({length:36},(_,j)=>mkprobe(25*Math.cos(Math.PI*j/18),25*Math.sin(Math.PI*j/18),.75));
const all=[...probes,...scan,...side];
const obs=all.map(({x,y,h,m1})=>({x,y,h,m1}));
function solve(left,right=13.5,b=13.5,N=7,width=2,step=.24){
 const rx=(right+left)/2,cx=(right-left)/2;
 const ring=circle(cx,0,-z,rx,b,256);
 const strip=Array.from({length:N},(_,j)=>{
   const off=((j+.5)/N-.5)*width, t=.0348/1000, ws=width/N/1000;
   const G=fil(circle(cx,0,-z,rx+off,b+off,256),step);
   const L=m.inductanceOf(G,ws,t,m.discretisationCorrection(step*.001,ws,t));
   const M=mutual(P,G);
   const R=G.totalLen/(ws*t)*1.724e-8*1.01965;
   const V=all.map(({v})=>mutual(G,v));
   return {G,L,M,R,V};
 });
 return {left,right,b,N,width,ring,L:strip.map(({G,L},j)=>strip.map(({G:H},k)=>k===j?L:mutual(G,H))),strip:strip.map(({G,...r})=>r)};
}
const cases=[];
for(let left=13.5;left<19.1;left+=.25)cases.push(solve(left));
for(let rad of [12.875,13,13.25,14,14.5,15,15.5])cases.push(solve(rad,rad,rad));
for(let N of [1,3,11])for(let l of [13.5,16.75,17,17.25,17.5])cases.push(solve(l,13.5,13.5,N,2,N===11?.13:.24));
// Match copper area at constant radius using the perimeter ratio of C to B.
const length=r=>r.slice(1).reduce((sum,p,i)=>sum+Math.hypot(p[0]-r[i][0],p[1]-r[i][1]),0);
const matched=2*length(cases[13].ring)/length(cases[0].ring);
cases.push(solve(13.5,13.5,13.5,7,matched));
// Sensitivity only. Approximate the low-side current path through the output
// capacitor, return plane and low-side FET. The plane is a narrow filament here.
const X=B.at(-1)[0];
const returnPath=[[X,.625,z],[12.62,.625,z],[15.47,3.475,z],[16.25,3.475,z],
  [16.25,6.425,z],[16.25,7.75,z],[16.25,7.75,-z],[15.45,-3.38,-z],[15.45,-3.38,z],
  [15.45,-2.1,z],[15.975,-2.1,z],[16.95,-1.125,z],[17.5375,-1.125,z],
  [17.5375,-.625,z],A[0]];
P=fil([...path,...returnPath],.25);
let closed={returnPath, L:m.inductanceOf(P,.00085,.0000348,m.discretisationCorrection(.00025,.00085,.0000348)),
 m1:all.map(q=>mutual(P,q.v)),cases:[solve(13.5),solve(16.75)]};
fs.writeFileSync('study.json',JSON.stringify({core,obs,cases,closed}));
console.log('Winding solved',a.L,a.Rdc,a.srf,cases.length);
