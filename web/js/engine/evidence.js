// @ts-check
import { sweep } from './coil.js';
import { hasStaleFit, measurementSignature } from './measurement-records.js';
import { boundsCopper } from './artwork.js';

export function modelEvidence(kind,c,r,effective=c) {
  const labels = {
    inductor:'Numerical inductance · analytical loss and resonance',
    filter:'Circuit model · synthesized geometry',
    antenna:r.model || 'Analytical sizing estimate',
    transformer:r.model || 'Winding and load model',
    motor:'Estimated performance · specified field and drive assumptions',
  };
  const lines = [labels[kind] || r.model || 'Analytical estimate'];
  if (r.extractedResponse) lines.push('External extraction available for comparison');
  if (c.measurementFit) lines.push(hasStaleFit(c,effective) ? 'Calibration out of date' : 'Fitted model inputs');
  if (c.calibration) lines.push('Transformer calibration record attached · check revision in Verify');
  if (c.measurement) {
    const record=c.measurementRecords?.find(q=>q.id===c.activeMeasurementId);
    lines.push(!record?.signature ? 'Measurement · configuration unknown'
      : record.signature===measurementSignature(effective) ? 'Measurement · matching configuration'
      : 'Measurement · different configuration');
  }
  return lines;
}

const phase = p => Math.atan2(p.zIm,p.zRe)*180/Math.PI;
/** @param {{rows:import('../../../types/engineering').SweepPoint[]}} data */
export function impedanceResiduals(config,analysis,data) {
  const result = [];
  for(const p of data.rows) {
    if(!Number.isFinite(p.zRe) || !Number.isFinite(p.zIm)) continue;
    const [m]=sweep(config,analysis,p.f,p.f,2);
    const angle=phase(p),modelAngle=phase(m);
    result.push({frequencyHz:p.f, resistanceOhm:p.zRe, modelResistanceOhm:m.zRe,
      reactanceOhm:p.zIm, modelReactanceOhm:m.zIm,
      phaseDeg:angle, modelPhaseDeg:modelAngle,
      errorR:m.zRe-p.zRe, errorX:m.zIm-p.zIm, errorPhaseDeg:((modelAngle-angle+540)%360)-180});
  }
  return result;
}

// Integrate power along each centerline. Include the modeled via fraction and
// bin layers in projection. This is the heat source, before thermal diffusion.
/**
 * @param {import('../../../types/engineering').LossInput} r
 * @returns {import('../../../types/engineering').Grid}
 */
export function lossMap(r,n=56) {
  const a=r.analysis, box=boundsCopper(r.art);
  if (!Number.isInteger(n)||n<2||n>256||!Number.isFinite(a?.Ploss)||!(box.w>0&&box.h>0))
    throw new Error('Choose a solved inductor and a 2–256 cell grid.');
  const step=Math.max(box.w,box.h)/n;
  const x0=box.x0-(n*step-box.w)/2, yTop=box.y1+(n*step-box.h)/2;
  const grid=new Float64Array(n*n);
  const add=(x,y,value)=>{
    const index=v=>Math.max(0,Math.min(n-1,Math.floor(v/step)));
    grid[index(yTop-y)*n+index(x-x0)] += value;
  };
  let total=0;
  const parts=[];
  for(const t of r.art.tracks) for(let i=1;i<t.pts.length;i++){
    const [x,y]=t.pts[i-1], dx=t.pts[i][0]-x,dy=t.pts[i][1]-y;
    const length=Math.hypot(dx,dy), weight=length/t.width;
    if(!length) continue;
    parts.push({x,y,dx,dy,weight,steps:Math.ceil(3*length/step)});
    total+=weight;
  }
  if(!(total>0)) throw new Error('The winding has no trace length.');
  const vias=r.art.vias;
  const viaWatts=vias.length && a.Rdc>0 ? a.Ploss*Math.min(1,a.viaR/a.Rdc) : 0;
  for(const {x,y,dx,dy,weight,steps} of parts) {
    const watts=(a.Ploss-viaWatts)*weight/(total*steps);
    for(let j=0;j<steps;j++) add(x+dx*(j+.5)/steps,y+dy*(j+.5)/steps,watts);
  }
  for(const v of vias) add(v.x,v.y,viaWatts/vias.length);
  const watts=Array.from(grid);
  return {watts, stepMm:step, n, x0, yTop, viaWatts,
    totalWatts:a.Ploss, maxCellWatts:watts.reduce((m,x)=>Math.max(m,x),0)};
}
