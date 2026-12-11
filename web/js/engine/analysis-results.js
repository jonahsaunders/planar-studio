import {fastHenry,patchDimensions} from './simulation.js';
import {physicsSignature} from './transformer-project.js';
import {parseMeasurement} from './measurements.js';
export function stamp(c,board){
  const s=physicsSignature({...c,stack:c.fabricationProfile?.stack||board?.copperLayers||c.physicalStack||[],
    physicalStack:undefined,tools:undefined,measurement:undefined,measurementRecords:undefined,
    activeMeasurementId:undefined,measurementFit:undefined});
  let h=2166136261;
  for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);
  return 'R-'+(h>>>0).toString(16).padStart(8,'0');
}
export function solverPayload(solver,c,r,setting){
  if(solver==='FastHenry')return {solver,geometry:fastHenry(c,r),conductivity:.001/r.analysis.rho,frequency:c.freq,filaments:setting};
  if(solver==='FEMM')return {solver,radius:c.dOuter/2,turns:r.coil.spiral.turnsUsed,width:c.traceW,gap:c.traceS,half:r.analysis.tCu/2,mesh:setting};
  if(solver==='openEMS')return {solver,dimensions:patchDimensions(c,r),steps:setting};
  throw Error('Choose a solver.');
}

export function parseResult(solver,text,filename='result.csv'){
  if(!text||text.length>1000000)throw Error('Choose a result below 1 MB.');
  if(solver==='FEMM'){
    const L=Number(text.trim());
    if(!(L>0&&Number.isFinite(L)))throw Error('Supply the flux linkage per ampere in henries.');
    return {L};
  }
  if(solver==='FastHenry'){
    let frequency,rows=[];
    for(const line of text.trim().split(/\r?\n/)){
      const header=line.match(/frequency\s*=?\s*([\d.eE+-]+)/i);
      if(header){
        frequency=+header[1];
        if(!/\b1\s*x\s*1\s*$/i.test(line))throw Error('Choose a one-port Zc.mat.');
      }else if(line.trim()&&frequency>0){
        const pair=line.trim().match(/^([+\d.eE-]+)\s*([+-]?)\s*([\d.eE+-]+)\s*[ij]$/i);
        if(!pair)throw Error('Invalid complex matrix entry.');
        const re=+pair[1],im=(pair[2]==='-'?-1:1)*Number(pair[3]);
        if(!Number.isFinite(re+im+frequency))throw Error('Invalid solver values.');
        rows.push({f:frequency,re,im,L:im/(2*Math.PI*frequency),mag:Math.hypot(re,im)});
        frequency=null;
      }
    }
    if(!rows.length||frequency)throw Error('Expected FastHenry Zc.mat with a frequency and 1 × 1 matrix.');
    return {rows:rows.sort((a,b)=>a.f-b.f)};
  }
  const {rows}=parseMeasurement(text,filename);
  if(rows.some(v=>!Number.isFinite(v.s11db)))throw Error('Expected frequency and S11.');
  return {rows,minimum:rows.reduce((a,b)=>a.s11db<b.s11db?a:b)};
}
