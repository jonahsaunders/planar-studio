// Import the Planar Studio coil engine from this checkout.
import {buildCoil, toFilaments, inductanceOf, discretisationCorrection, mutualOf, viaResistance, RHO_CU20, OZ_MM} from '../../../web/js/engine/coil.js';
const pitchX=5.85, mouth=2.35, T=1.6, w=.95, gap=.32, F=(T-OZ_MM)/2, b=-F, lead=.68, ppt=88;
function make(dOuter,turns=2) {
 const cfg={shape:'circle',dOuter,dInner:1,traceW:w,traceS:gap,turns,layers:2,copperOz:1,boardT:T,epsR:4.4,ppt,connection:'series',tempC:20,freq:2200000,current:.75,cExtra:0,viaDrill:.35,viaPad:.85,padSize:1.4,padDrill:.8,arrayEnabled:false}
 return [cfg,buildCoil(cfg)];
}
// Unit is mm. Path is a single continuous conductor from upper to lower left.
function route(ds,signs=[1,-1,1,-1],h=lead,swap=false,a=4.0) {
 const cfgs=[],path=[[-12.5,lead,F]], x=pitchX;
 for(let i=0;i<4;i++){
  const q=.96; const X=[-1,1,1,-1][i]*x,Y=i<2?1:-1,d=ds[i];
  const [cfg,c]=make(d);cfgs.push(cfg);
  if(i==0)path.push([X,lead,F]);
  if(i==1){if(swap)path.push([-x,q,b],[-a,q,b],[-a,q,F],[-a+h+q,-h,F],[a-h-q,-h,F],[a,q,F],[a,q,b],[x,q,b]);else path.push([-x,h,b],[x,h,b]);}
  if(i==3){if(swap)path.push([x,-q,b],[a,-q,b],[a-h-q,h,b],[-a+h+q,h,b],[-a,-q,b],[-x,-q,b]);else path.push([x,-h,b],[-x,-h,b]);}
  for(let j=0;j<2;j++){
   const lyr=c.layers[j];for(let [u,v] of lyr.pts){
    path.push([X+Y*signs[i]*v,Y*(mouth+d/2-u),lyr.z*(i%2?-1:1)]);
   }
  }
 }
 path.push([-x,-lead,F],[-12.5,-lead,F])
 return {path,cfgs};
}
function ordinary(d){
 const [cfg,c]=make(d,4);
 const path=[[-12.5,lead,F],[-d/2-1,lead,F],[-d/2-1,0,F]];
 for(let l of c.layers)for(let [u,v] of l.pts)path.push([-u,-v,l.z]);
 path.push([-d/2-1,0,b],[-d/2-1,-lead,b],[-11.7,-lead,b],[-11.7,-lead,F],[-12.5,-lead,F]);
 return {path,cfgs:[cfg]}
}
function L(path,step=.32) {
 const f=toFilaments([path],step,12500);
 const corr=discretisationCorrection(step/1000,w/1000,OZ_MM/1000);
 return inductanceOf(f,w/1000,OZ_MM/1000,corr)*1e9;
}
function loop(x,y,z,r=2,n=100) {
 const p=[];for(let i=0;i<=n;i++){let a=2*Math.PI*i/n;p.push([x+r*Math.cos(a),y+r*Math.sin(a),F+z]);}
 return toFilaments([p],.15,600)
}
function getM(path,ds=.29){
 const f=toFilaments([path],ds,9000);
 return (x,y,z=5)=>mutualOf(f,loop(x,y,z),0)*1e12;
}
function summarize(obj) {
 const {path,cfgs}=obj,M=getM(path), f=toFilaments([path],.35,6000);
 let vias=0;for(let i=1;i<path.length;i++)if(path[i][2]*path[i-1][2]<0)vias++;
 const len=f.totalLen*1e3-vias*2*F;
 const rdc=RHO_CU20*len*1e6/(w*OZ_MM)+vias*viaResistance(cfgs[0])*1e3;
 const mm=[M(0,0),M(1,0),M(-1,0),M(0,1),M(0,-1),M(1,1),M(-1,1),M(-1,-1),M(1,-1)];
 return {L:L(path),mm,max:Math.max(...mm.map(Math.abs)),rdc,len,vias};
}
export {route,ordinary,L,getM,loop,summarize,F,w,T,gap,OZ_MM};



