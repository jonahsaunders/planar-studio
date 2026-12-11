import { el, num, specTable } from './controls.js';
import { impedanceResiduals, lossMap } from '../engine/evidence.js';

export function impedancePlots(body,config,result,data,chart,exportReport) {
  const rows=impedanceResiduals(config,result.analysis,data);
  if(rows.length<2) return;
  const errors=[];
  for(const [label,key,error,unit] of [['Resistance','ResistanceOhm','errorR','Ω'],
      ['Reactance','ReactanceOhm','errorX','Ω'],['Phase','PhaseDeg','errorPhaseDeg','°']]) {
    const measured=key[0].toLowerCase()+key.slice(1);
    chart(body,rows.map(row=>row.frequencyHz),[
      {name:'Current model',values:rows.map(row=>row['model'+key])},
      {name:'Measured',values:rows.map(row=>row[measured]),dash:[4,3]},
    ],unit,true,label+' at measured frequencies');
    const rms=Math.sqrt(rows.reduce((sum,row)=>sum+row[error]**2,0)/rows.length);
    errors.push([label+' RMS error',num(rms,5)+' '+unit]);
  }
  body.append(specTable(errors));
  exportReport(body,'complex-impedance',{rows});
}

export function heatPanel(host,body,exportReport) {
  const result=host.result(), map=lossMap(result);
  const canvas=el('canvas',{width:map.n,height:map.n, class:'loss-map',role:'img',
    'aria-label':'Winding loss per grid cell across all copper layers'});
  const ctx=canvas.getContext('2d');
  map.watts.forEach((value,i)=>{
    const fraction=Math.sqrt(value/(map.maxCellWatts||1));
    ctx.fillStyle=`hsl(${224-201*fraction} 86% ${9+58*fraction}%)`;
    ctx.fillRect(i%map.n,Math.floor(i/map.n),1,1);
  });
  body.append(el('h3',{text:'Projected copper loss'}),canvas,
    el('div',{class:'loss-scale'},'0',el('span'),num(map.maxCellWatts*1000,3)+' mW / cell'),
    specTable([['Square cell',num(map.stepMm,3)+' mm'],['Total loss',num(map.totalWatts,4)+' W'],
      ['Via share',num(map.viaWatts,5)+' W'],['Estimated trace rise',num(result.analysis.rise,2)+' K']]),
    el('p',{class:'hint',text:'All layers projected together. Color uses a square-root scale. Power is weighted by trace length / width and shared equally among modeled vias. Assumes uniform copper, equal parallel currents and no local crowding. The trace-rise estimate is separate. This map excludes spreading, airflow and nearby sources.'}));
  exportReport(body,'copper-loss',map);
}
