import { el, num, specTable } from './controls.js';
import { plateRise } from '../engine/thermal.js';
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

function heatCanvas(n,values,peak,label,sqrt=false) {
  const canvas=el('canvas',{width:n,height:n, class:'loss-map',role:'img',
    'aria-label':label});
  const ctx=canvas.getContext('2d');
  values.forEach((value,i)=>{
    const ratio=Math.max(0,value/(peak||1));
    const fraction=sqrt?Math.sqrt(ratio):ratio;
    ctx.fillStyle=`hsl(${224-201*fraction} 86% ${9+58*fraction}%)`;
    ctx.fillRect(i%n,Math.floor(i/n),1,1);
  });
  return canvas;
}

export function heatPanel(host,body,exportReport) {
  const result=host.result(), map=lossMap(result);
  const canvas=heatCanvas(map.n,map.watts,map.maxCellWatts,'Winding loss per grid cell across all copper layers',true);
  body.append(el('h3',{text:'Projected copper loss'}),canvas,
    el('div',{class:'loss-scale'},'0',el('span'),num(map.maxCellWatts*1000,3)+' mW / cell'),
    specTable([['Square cell',num(map.stepMm,3)+' mm'],['Total loss',num(map.totalWatts,4)+' W'],
      ['Via share',num(map.viaWatts,5)+' W'],['Estimated trace rise',num(result.analysis.rise,2)+' K']]),
    el('p',{class:'hint',text:'All layers projected together. Color uses a square-root scale. Power is weighted by trace length / width and shared equally among modeled vias. Assumes uniform copper, equal parallel currents and no local crowding. The trace-rise estimate is separate. This map excludes spreading, airflow and nearby sources.'}));
  exportReport(body,'copper-loss',map);

  const output=el('div',{role:'status'});
  const fields=el('div',{class:'tools-form'});
  const input=label=>{
    const box=el('input',{type:'number',min:0,step:'any','aria-label':label});
    box.addEventListener('input',()=>output.replaceChildren());
    fields.append(el('label',{class:'tools-field'},label,box));
    return box;
  };
  const k=input('In-plane conductivity (W/m·K)'), h=input('Combined face cooling (W/m²·K)');
  const thicknessMm=host.config().boardT;
  const estimate=()=>{
    output.replaceChildren();
    try {
      const plate=plateRise(map,{thicknessMm,conductivity:k.valueAsNumber,cooling:h.valueAsNumber});
      output.append(heatCanvas(map.n,plate.riseK,plate.maxRiseK,'Estimated steady temperature rise over ambient'),
        el('div',{class:'loss-scale'},'0',el('span'),num(plate.maxRiseK,3)+' K'),
        specTable([['Mean rise',num(plate.meanRiseK,3)+' K'],['Peak rise',num(plate.maxRiseK,3)+' K'],
          ['Heat removed',num(plate.removedW,5)+' W']]));
      exportReport(output,'thermal-plate',{plate,source:map});
    } catch(error) { output.textContent=error.message; }
  };
  body.append(el('h3',{text:'Steady temperature rise'}),
    el('p',{class:'hint',text:'Exploratory uniform plate, '+num(map.n*map.stepMm,2)+' mm square and '+num(thicknessMm,3)+' mm thick. Uses a fixed heat source, insulated edges and a linear color scale. Enter the effective in-plane conductivity and the sum of the two surface heat transfer coefficients. Excludes leads, mounts, local copper detail and temperature feedback. Verify against hardware.'}),
    fields,el('button',{class:'btn',type:'button',text:'Estimate rise',onClick:estimate}),output);
}
