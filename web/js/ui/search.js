import {el,num} from './controls.js';
import {tunable,rankDesigns} from '../engine/guided.js';
const cache=new Map();

export function searchOptions(kind,c,dirty) {
  const saved=c.studio?.search||{};
  const box=el('details',{class:'search-options'},el('summary',{text:'Search settings'}));
  const control=(label,choices,key)=>{
    const s=el('select',{'aria-label':label},choices.map(([value,text])=>el('option',{value,text})));
    if(choices.some(([v])=>String(v)===String(saved[key])))s.value=saved[key];
    box.append(el('label',{class:'tools-field'},label,s));return s;
  };
  const effort=control('Trials',[[5,'Quick · 5'],[24,'Adaptive · 24'],[80,'Adaptive · 80']],'trials');
  const objective=control('Prioritize',[['error','Target accuracy'],['area','Area'],['cost','Secondary metric'],
    ['material','Copper volume'],['price','Fabrication cost'],...(kind==='inductor'?[['yield','Estimated yield']]:[])],'objective');
  const limits={};
  for(const [key,name] of [['maxCost',({filter:'Max insertion loss (dB)',antenna:c.family==='nfc'?'Max DC resistance (Ω)':'Max feed error (Ω)'})[kind]||'Max winding loss (W)'],
    ['maxError','Max target deviation (%)'],...(kind==='inductor'?[['maxRise','Max trace rise (K)'],['srfMargin','Min resonance ratio (default 3)'],['minQ','Min Q (default 1)'],['minYield','Min estimated yield (%)']]:[])]){
    const input=limits[key]=el('input',{type:'number',min:0,step:'any',placeholder:'Optional',value:saved[key]||'','aria-label':name});
    box.append(el('label',{class:'tools-field'},name,input));
  }
  const rates=el('details',{},el('summary',{text:'Fabrication rates'}));
  rates.append(el('p',{class:'hint',text:'Use one currency. Estimate uses copper bounding area. Add panel, shipping and tax costs separately.'}));
  for(const [key,name] of [['batch','Batch size (default 10)'],['setup','Setup per batch'],['areaRate','Base per cm²'],['layerRate','Per extra layer per cm²'],['viaRate','Per via']]){
    const input=limits[key]=el('input',{type:'number',min:0,step:'any',value:saved[key]||'','aria-label':name});
    rates.append(el('label',{class:'tools-field'},name,input));
  }
  box.append(rates);
  const locks=new Map();
  box.append(el('p',{class:'hint',text:'Hold these parameters fixed'}));
  for(const k of tunable[kind]){
    if(kind==='antenna'&&((k==='lengthScale')===(c.family==='nfc')))continue;
    const field=el('input',{type:'checkbox',checked:!!saved.locks?.includes(k)});
    locks.set(k,field);
    box.append(el('label',{},field,' '+({traceS:'Gap',traceW:'Trace width',dOuter:'Outer diameter',zRes:'Resonator impedance'}[k]||k.replace(/([A-Z])/g,' $1'))));
  }
  box.addEventListener('input',dirty);box.addEventListener('change',dirty);
  return {box,read:()=>({trials:+effort.value,objective:objective.value,
    ...Object.fromEntries(Object.entries(limits).map(([k,v])=>[k,v.valueAsNumber||(k==='batch'?10:0)])),
    locks:[...locks].filter(([,v])=>v.checked).map(([k])=>k)})};
}
export function runSearch(args,done,progress){
  const key=JSON.stringify(args),options=args.options;
  const lanes=options.trials>5?2:1,pool=[],results=[],counts=[0,0];
  let stopped=false;
  const terminate=()=>{stopped=true;pool.forEach(w=>w.terminate());};
  const fail=message=>{if(!stopped){terminate();done({error:message});}};
  if(cache.has(key)){
    queueMicrotask(()=>{if(!stopped)done(cache.get(key));});
    return {terminate};
  }
  for(let lane=0;lane<lanes;lane++){
    const worker=new Worker(new URL('../study-worker.js',import.meta.url),{type:'module'});
    pool.push(worker);
    worker.onerror=()=>fail('The design worker could not start.');
    worker.onmessage=({data})=>{
      if(stopped)return;
      if(data.error)return fail(data.error);
      if(data.progress){counts[lane]=data.progress.done;progress(counts[0]+counts[1],options.trials);return;}
      results[lane]=data.result;
      if(results.filter(Boolean).length!==lanes)return;
      const unique=new Map(results.flatMap(q=>q.candidates).map(p=>[JSON.stringify(p.patch),p]));
      const msg={result:{candidates:rankDesigns([...unique.values()],options.objective),rejected:[...new Set(results.flatMap(q=>q.rejected))]}};
      if(cache.size>=6)cache.delete(cache.keys().next().value);
      if(key.length<100000)cache.set(key,msg);
      terminate();done(msg);
    };
    worker.postMessage({task:'guided',args:{...args,options:{...options,lane,lanes,adaptive:lanes>1,budget:options.trials/lanes}}});
  }
  return {terminate};
}

export function scatter(items,cards){
  const plot=el('div',{class:'pareto',role:'group','aria-label':'Error horizontally, secondary metric vertically. Select an option.'});
  const range=key=>{
    const vals=items.map(p=>p[key]),low=Math.min(...vals),high=Math.max(...vals);
    return p=>high===low?.5:(p[key]-low)/(high-low);
  };
  const x=range('error'),y=range('cost');
  items.forEach((p,i)=>{
    const title='Option '+(i+1)+' · '+num(p.error*100,2)+'% · '+p.label+' '+num(p.cost,3);
    plot.append(el('button',{type:'button',title,'aria-label':title,class:p.pareto?'frontier':'',
      style:'left:'+(5+90*x(p))+'%;bottom:'+(9+82*y(p))+'%',onClick:()=>{
        const card=cards.querySelectorAll('article')[i];card.scrollIntoView({block:'nearest'});card.querySelector('button').focus();
      }}));
  });
  return el('div',{},el('p',{class:'hint',text:'↑ '+items[0].label}),plot,el('p',{class:'hint',text:'Target error (%) →   ·   Select a point to inspect'}));
}
