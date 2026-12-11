import {el,num,specTable} from './controls.js';
import {LineChart,legendFor} from './charts.js';
export const button=(text,onClick,primary=false)=>el('button',{type:'button',class:'btn'+(primary?' primary':''),text,onClick});
export const hint=text=>el('p',{class:'hint',text});
export const heading=text=>el('h3',{text});
export const row=(...nodes)=>el('div',{class:'actions'},...nodes);
export const section=(...nodes)=>el('div',{class:'studio-section'},...nodes);
export function fields(parent,specs) {
  const form=el('div',{class:'studio-form'}),inputs={};
  for(const [key,label,value,min,max] of specs){
    const input=Array.isArray(value)?el('select',{'aria-label':label},value.map(text=>el('option',{text,value:text}))):
      el('input',{type:typeof value==='number'?'number':'text',value,min,max,step:'any','aria-label':label});
    form.append(el('label',{},label,input));inputs[key]=input;
  }
  parent.append(form);
  return {inputs,form,read:()=>Object.fromEntries(Object.entries(inputs).map(([k,n])=>{
    if(n.type!=='number')return [k,n.value.trim()];
    if(!Number.isFinite(n.valueAsNumber)||!n.checkValidity())throw Error('Check '+n.getAttribute('aria-label')+'.');
    return [k,n.valueAsNumber];
  }))};
}
export function inspector(host,title){
  const charts=[],cleanups=[],body=section(),status=el('div',{role:'status',class:'hint'});
  const modal=host.modal(title,section(body,status),[{label:'Done',onClick:close=>close()}],()=>{
    charts.forEach(c=>c.destroy());cleanups.forEach(fn=>fn());
  });
  modal.box.classList.add('studio-modal');
  const chart=(parent,x,label,series,markers=[])=>{
    const canvas=el('canvas',{class:'chart tools-chart',role:'img','aria-label':label}),legend=el('div',{class:'chart-legend'});
    parent.append(canvas,legend);
    const plot=new LineChart(canvas,{x:{values:x,label:'Hz',log:true},y:{label},series,markers});
    legendFor(series,legend);plot.draw();charts.push(plot);
  };
  function act(label,fn,primary=false){
    const b=button(label,async()=>{
      b.disabled=true;status.textContent='';
      try{await fn();}catch(e){status.textContent=e.message;host.toast(e.message,'warn');}finally{b.disabled=false;}
    },primary);
    return b;
  }
  return {...modal,act,body,chart,cleanups,status};
}
export {el,num,specTable};
