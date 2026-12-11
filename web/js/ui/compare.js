import {el,num} from './controls.js';
import {LineChart,legendFor} from './charts.js';
import {lossMap} from '../engine/evidence.js';
import {plateRise} from '../engine/thermal.js';
import {interpolate} from '../engine/measurements.js';

export function comparisonPlots(container,pair){
  const dispose=[];
  const charts=pair.map(item=>item.charts);
  for(const {id,spec,title} of charts[0]){
    const other=charts[1].find(q=>q.id===id)?.spec;
    if(!other||!spec.x?.values||!other.x?.values||other.y?.label!==spec.y?.label)continue;
    const traces=[spec,other];
    if(traces.some(q=>q.x.values.length<2||!q.series?.[0]?.values))continue;
    const valid=traces.map(q=>q.x.values.filter((v,i)=>Number.isFinite(q.series[0].values[i])));
    if(valid.some(xs=>xs.length<2))continue;
    const lo=Math.max(...valid.map(xs=>xs[0])),hi=Math.min(...valid.map(xs=>xs.at(-1)));
    if(hi<=lo||lo<=0)continue;
    const x=Array.from({length:161},(_,i)=>lo*(hi/lo)**(i/161));
    const series=traces.map((q,i)=>({name:(i?'New · ':'Pinned · ')+q.series[0].name,
      values:x.map(f=>interpolate(q.x.values,q.series[0].values,f)),dash:i?[5,3]:undefined}));
    if(!series.every(s=>s.values.every(Number.isFinite)))continue;
    const canvas=el('canvas',{class:'chart tools-chart',role:'img','aria-label':title||id});
    const legend=el('div',{class:'chart-legend'});
    container.append(el('h3',{text:title||id}),canvas,legend);
    const plot=new LineChart(canvas,{x:{...spec.x,values:x},y:spec.y,series,directLabels:false});
    plot.draw();legendFor(series,legend);dispose.push(()=>plot.destroy());
  }
  if(pair.every(q=>q.thermal)){
    const maps=pair.map(q=>q.thermal),max=Math.max(...maps.map(m=>m.maxRiseK),1e-6);
    const canvas=el('canvas',{width:300,height:300,role:'img','aria-label':'Thermal overlay of both revisions, equal physical scale'});
    const ctx=canvas.getContext('2d'),slider=el('input',{type:'range',min:0,max:100,value:50,'aria-label':'Thermal comparison split'});
    const span=Math.max(...maps.map(m=>m.n*m.stepMm));
    const draw=()=>{
      ctx.clearRect(0,0,300,300);
      maps.forEach((m,i)=>{
        const cell=300*m.stepMm/span,offset=(300-cell*m.n)/2;
        ctx.save();ctx.beginPath();ctx.rect(i?slider.value*3:0,0,i?300-slider.value*3:slider.value*3,300);ctx.clip();
        m.riseK.forEach((v,k)=>{
          const t=Math.max(0,Math.min(1,v/max));
          ctx.fillStyle='hsl('+(220-215*t)+' 78% '+(28+30*t)+'%)';
          ctx.fillRect(offset+(k%m.n)*cell,offset+Math.floor(k/m.n)*cell,cell+1,cell+1);
        });
        ctx.restore();
      });
      ctx.fillStyle='white';ctx.fillRect(slider.value*3-1,0,2,300);
    };
    slider.oninput=draw;draw();
    container.append(el('h3',{text:'Temperature rise · shared scale'}),
      el('p',{class:'hint',text:'Pinned '+num(maps[0].maxRiseK,2)+' K peak · New '+num(maps[1].maxRiseK,2)+' K peak. Centered copper bounds. Blue 0 to red '+num(max,2)+' K. Uniform plate, 5 W/m·K, 20 W/m²·K cooling.'}),
      el('div',{class:'thermal-overlay'},canvas,slider));
  }
  return ()=>dispose.forEach(fn=>fn());
}

export function thermalPreview(c,r){
  if(!Number.isFinite(r.analysis?.Ploss)||!c.boardT)return null;
  try{return plateRise(lossMap(r,40),{thicknessMm:c.boardT,conductivity:5,cooling:20});}
  catch{return null;}
}
