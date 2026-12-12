// From this directory run node study.mjs against the sibling Planar Studio source tree.
import fs from 'node:fs';
import {route,ordinary,L,getM,summarize,F,w,gap,T,OZ_MM} from './model.mjs'
const write=(file,x)=>fs.writeFileSync(file,JSON.stringify(x,null,2)+'\n');
const d=[10,10,10,10];
const A=route(d),B=route(d,undefined,.82,true),S=ordinary(14.44), H=route(d, [1,-1,-1,1],.82,true)
const f=2.2e6,v=3.3,vin=5,I=.75,D=v/vin
const u=[-0.5,-.375,-.25,-.125,0,.125,.25,.375,.5], heights=[4.5,4.75,5,5.25,5.5]
let rows=['type,dx_mm,dy_mm,z_from_front_copper_mm,M_pH'],results={}
function closed(path,ext=0){
 const end=path.at(-1),beg=path[0];
 return ext?[...path,[end[0]-ext,end[1],F],[beg[0]-ext,beg[1],F],beg]:[...path,beg];
}
function scan(path,id=null,ext=0,ds=.22,offset=.4,steps=u,zz=heights){
 let m=getM(closed(path,ext),ds),max=0,worst,range=[];
 for(let z of zz) for(let dx of steps)for(let dy of steps){
   let value=m(dx+offset,dy,z);
   if(id)rows.push([id,dx,dy,z,value.toFixed(4)].join(','));
   if(Math.abs(value)>max){max=Math.abs(value);worst={dx,dy,z,value}}
   range.push(value);
 }
 return {M0_pH:m(offset,0,5),max_pH:max,worst,Mmin:Math.min(...range),Mmax:Math.max(...range)}
}
for(let [id,o] of Object.entries({S,A,B,H})){
 const p=o.path, r=summarize(o), nH=L(p,.18), pp=v*(1-D)/(nH*1e-9*f),ripRms=pp/Math.sqrt(12),M=scan(p,id);
 const i1rms=pp*Math.sin(Math.PI*D)/(Math.SQRT2*Math.PI**2*D*(1-D));
 const Pcu=(I*I+ripRms**2)*r.rdc;
 results[id]={L_nH:nH,Lcheck_nH:L(p,.10),Lclosed_nH:L(closed(p),.18),trace_mm:r.len,vias:r.vias,R20_mOhm:r.rdc,dIpp:pp,Ipk:I+pp/2,Imin:I-pp/2,Pcu_mW:Pcu,Pcu60_Rac2_mW:r.rdc*(1+.00393*40)*(I*I+2*ripRms**2),i1rms,...M,uV1rmsMax:M.max_pH*1e-6*2*Math.PI*f*i1rms,return3:scan(p,null,3).max_pH,check:scan(p,null,0,.105,.4,[-.5,0,.5]).max_pH}
 if(id!='H')write(id+'.json',{id,w,gap,boardT:T,thickness:OZ_MM,...o})
}
write('results.json',results);
write('Lobe.json',{kind:'inductor',name:'Four-lobe buck | one 2+2 turn lobe',version:'2.0.0',schemaVersion:2,config:{...B.cfgs[0],_schemaVersion:2},summary:'Use study.mjs to connect all four lobes. Auto leads excluded from array.',results:[]})
fs.writeFileSync('pickup.csv',rows.join('\n')+'\n')
let tune=['offset_x_mm,cross_half_height_mm,max_abs_M_pH'];
for(let offset of [0,.2,.4,.6])for(let h of [.55,.6,.65,.68,.70,.72,.74,.76,.78,.80,.81,.82,.83,.85,.9]){
 let s=scan(route(d,undefined,h,true).path,null,0,.27,offset,[-.5,0,.5],[4.5,5,5.5])
 tune.push([offset,h,s.max_pH.toFixed(3)].join(','));
}
fs.writeFileSync('tuning.csv',tune.join('\n')+'\n')
console.log(results)



