import {OZ_MM} from './coil.js';
import {compute,defaults} from '../ws/inductor.js';

// Source data and assumptions in examples/validation/README.md.
// Table 12, Mathematics 13(3), 348, DOI 10.3390/math13030348 (CC BY 4.0).
// N, major and minor external dimensions, track, gap (mm), measured L (µH).
const oval=[
  [8,20,10,0.3,0.25,0.895],
  [10,20,10,0.25,0.2,1.309],
  [12,20,10,0.2,0.15,2.02],
  [16,20,10,0.2,0.1,2.699],
  [7,30,15,0.5,0.5,0.95],
  [9,30,15,0.4,0.35,1.573],
  [12,30,15,0.3,0.3,2.378],
  [15,30,15,0.25,0.2,4.102],
  [8,40,20,0.8,0.3,1.662],
  [10,40,20,0.6,0.3,2.416],
  [12,40,20,0.5,0.3,3.135],
  [16,40,20,0.4,0.2,5.368],
  [7,60,30,1.1,0.8,1.986],
  [9,60,30,0.9,0.6,3.092],
  [12,60,30,0.7,0.4,5.604],
  [15,60,30,0.5,0.4,8.363],
  [8,80,40,1.4,0.9,3.158],
  [10,80,40,1.2,0.6,4.986],
  [12,80,40,0.8,0.75,6.805],
  [16,80,40,0.8,0.4,10.688],
];
// Q3D column for the same geometries in the study's final comparison table.
// These are external simulations. Keep them separate from bench measurements.
const q3d=[.773,1.159,1.820,2.610,.833,1.421,2.227,3.870,1.492,2.249,2.973,5.229,1.756,2.805,5.088,7.741,2.864,4.553,6.369,10.461];
export function published(){
  /** @type {{id:string,source:string,geometry:Record<string,string|number>,measured:{uH:number,ohm?:number,pF?:number,MHz?:number},assumptions:string}[]} */
  const tests=oval.map(([turns,major,minor,traceW,traceS,L],i)=>({
    id:'Oval '+(i+1),source:'https://doi.org/10.3390/math13030348',
    geometry:{shape:'racetrack',layers:1,turns,dOuter:major-traceW,aspect:(minor-traceW)/(major-traceW),
      traceW,traceS,cornerR:(minor-traceW)/2,boardT:1.51,copperOz:.035/OZ_MM,epsR:4.4,freq:10000},
    measured:{uH:L},assumptions:'Stadium approximation with centerline dimensions. Artwork and leads unavailable.'}));
  // Tables 1–2, Sensors 23(1), 290, DOI 10.3390/s23010290.
  tests.push({id:'Square sensor',source:'https://doi.org/10.3390/s23010290',
    geometry:{shape:'polygon',sides:4,layers:1,turns:6.5,dOuter:(20-.4)*Math.SQRT2,traceW:.4,traceS:.4,fillet:0,
      copperOz:.017/OZ_MM,epsR:4.4,freq:1e6,boardT:1.6},
    measured:{uH:1,ohm:.95,pF:1.6,MHz:130},
    assumptions:'Outer width and pitch reconstruction. Published inner width is inconsistent with this pitch and turn count. Board thickness assumed. Excluded from aggregate.'});
  return tests;
}

export function benchmarkCoils(progress = (_update) =>{}){
  const records=published();
  const rows=records.map((q,i)=>{
    const c={...defaults(),...q.geometry},r=compute(c,{}),a=r.analysis;
    const predicted={uH:a.L*1e6,ohm:a.Rac,pF:a.Ctot*1e12,MHz:a.srf/1e6};
    const delta=100*(predicted.uH/q.measured.uH-1);
    const turns=r.coil.spiral.turnsUsed;
    progress({done:i+1,total:records.length});
    const external=q3d[i];
    return {...q,turns,predicted,delta,q3d:external,
      vsQ3D:external?100*(predicted.uH/external-1):null,included:q.geometry.shape==='racetrack'&&turns===c.turns};
  });
  const errors=rows.filter(q=>q.included).map(q=>Math.abs(q.delta)).sort((a,b)=>a-b);
  const n=errors.length;
  const bias=rows.filter(q=>q.included).reduce((x,q)=>x+q.delta,0)/n;
  const deviations=rows.filter(q=>q.included).map(q=>Math.abs(q.vsQ3D)).sort((a,b)=>a-b);
  const medianVsQ3D=(deviations[(n-1)>>1]+deviations[n>>1])/2;
  return {rows,n,bias,medianVsQ3D,median:n?(errors[(n-1)>>1]+errors[n>>1])/2:null,maximum:errors.at(-1)};
}
