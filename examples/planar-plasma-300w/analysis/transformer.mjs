// Direct use of Planar Studio physics on actual routed centerlines. Input is the A0-independent B2 layout.
import {acResistance,sheetModel,windingCapacitance,coreLossAt} from './engine/transformer-physics.js';
import {OZ_MM,RHO_CU20,ALPHA_CU} from './engine/coil.js';
import {readFileSync,writeFileSync} from 'node:fs';
const data=f=>new URL(f,import.meta.url);
const geom=JSON.parse(readFileSync(data('winding.json')));
function evaluate(hz,temp=100){
const c={lossModel:'ac',coreMaterial:'N87',coreLossModel:'n87-fit',coreTemperature:100, copperOz:2, freq:hz, tempC:temp,traceS:1.25,capacitanceModel:'estimate',dielectricEr:4.2};
const z={F:0.035,In1:.345,In2:1.655,B:1.965};
const rho=RHO_CU20*(1+ALPHA_CU*(temp-20));
const windings=['SW','SEC'].map((name,i)=>{
 const sections=['A','B'].map(key=>{
 const g=geom[name+'_'+key], pts=g.points;
 const length=pts.slice(1).reduce((a,[x,y],j)=>a+Math.hypot(x-pts[j][0],y-pts[j][1])/1000,0);
 return {length,layer:g.layer,width:g.width,turns:g.turns,z:z[g.layer]};
 });
 const turns=sections.reduce((a,s)=>a+s.turns,0);
 const length=sections.reduce((a,s)=>a+s.length,0);
 const rfoil=rho*length/(sections[0].width*1e-3*c.copperOz*OZ_MM*1e-3);
 // Mid-turn strap plus one current-carrying barrel segment. Conservative full 2 mm length, 18 um assumed average wall.
 const rlink=rho*((i?12:7.6)/(i?2.4:3.4)/(.0696e-3)+.002/(Math.PI*(i?1.2:1.75)*1e-3*18e-6));
 return {name,sections,turns,length,rfoil,rlink,resistance:rfoil+rlink};
});
const sheet=sheetModel(c,windings);
const ac=acResistance(c,windings,sheet);
const v=[1,-1/3.5];
const quad=(M,v)=>v.reduce((sum,x,i)=>sum+x*v.reduce((sub,y,j)=>sub+y*M[i][j],0),0);
const cap=windingCapacitance(c,windings);
const b=125*.90/(4*hz*4*538e-6);
const peakMinArea=125*.90/(4*hz*4*524.5e-6);
const iron=coreLossAt(c,b,79410e-9);
return {hz,temp,windings,Lm_H:8200e-9*16,Lsigma_H:quad(sheet.matrix,v),Cps_F:cap.value,acR:ac.matrix,skin_m:ac.skinDepth,B_T:b,Bsmall_T:peakMinArea,iron_W:iron.watts,Cu_10p5_3_W:quad(ac.matrix,[10.5,-3]),Cu_5p5_1p57_W:quad(ac.matrix,[5.5,-1.57]),RpriAC_ohm:quad(ac.matrix,v)};
}
const results=[60000,100000,115000,130000,150000,200000].map(x=>evaluate(x));
for (const s of results)console.log(s.hz,s.B_T,s.iron_W,s.Cu_10p5_3_W);
console.log(JSON.stringify(results[3]));
writeFileSync(data('magnetics.json'),JSON.stringify(results,null,2));
