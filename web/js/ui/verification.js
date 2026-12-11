import {el,num,noteList} from './controls.js';
import {checks} from '../engine/limits.js';
import {boundsCopper} from '../engine/artwork.js';
import {stackConfig} from '../engine/stack.js';
import {stamp} from '../engine/analysis-results.js';
import {requirementStatus} from '../engine/guided.js';
import {runSearch} from './search.js';

const hint=text=>el('p',{class:'hint',text});
const button=(text,onClick)=>el('button',{type:'button',class:'btn small',text,onClick});
const format=x=>Number.isFinite(x)?Number(x.toPrecision(4)).toString():'—';

export function verification(host,r,notes,buttons,showField,compare){
  const {kind}=host,c=host.config(),env=host.env(),board=env.board;
  const revision=stamp(c,board),isCoil=kind==='inductor';
  const box=boundsCopper(r.art),span=Math.max(box.w,box.h);
  const saved=c.studio?.goal||{},limits=c.studio?.search||{};
  const fields={},body=el('div',{class:'verification'});
  const panel=el('details',{class:'verify-settings'},el('summary',{text:'Requirements'}));
  const form=el('div',{class:'tools-form'});
  const table=el('table',{class:'review-limits'});
  const status=el('p',{role:'status',class:'hint'}),output=el('div',{class:'verify-output'});
  const controls=el('div',{class:'actions'});
  let job=null,study;
  const stop=()=>{job?.terminate();job=null;};
  const current=()=>revision===stamp(host.config(),host.env().board)&&host.config()===c;
  const {close,box:dialog}=host.modal('Verify design',body,buttons,stop);
  dialog.classList.add('verify-dialog');
  function read(report=true){
    const values={target:0,limit:0,maxError:5,minQ:1,srfMargin:3,minYield:0,maxRise:0,maxCost:0};
    for(const [k,input] of Object.entries(fields)){
      if(!input.checkValidity()||input.value===''){if(report)input.reportValidity();throw Error('Check the requirements.');}
      values[k]=Number(input.value);
    }
    const {target,limit,...options}=values;
    const goal={target,limit,current:c.current,freq:c.freq};
    return {goal,search:{...limits,...options},spec:{...options,limit,targetL:target*1e-6,errorPct:options.maxError}};
  }
  function render(){
    table.replaceChildren(el('thead',{},el('tr',{},['Requirement','Target','Estimate','Status'].map(text=>el('th',{text})))));
    const rows=el('tbody');table.append(rows);
    const add=(title,target,value,ok,fn,help)=>{
      const state=ok===null?'Review':ok?'Pass':'Fail';
      const name=fn?button(title,fn):el('span',{text:title});
      rows.append(el('tr',{},el('th',{scope:'row'},name,ok===false&&help?hint(help):null),
        el('td',{text:target}),el('td',{text:value}),el('td',{class:'verdict '+state.toLowerCase(),text:state})));
    };
    if(isCoil){
      const {spec}=read(false);
      const missed=notes.some(n=>n.level==='error');
      for(const q of checks(c,r.analysis,spec,span,!missed)){
        const target=q.label==='Inductance'?format(q.bound)+' '+q.unit+' '+q.rule:q.rule+' '+format(q.bound)+' '+q.unit;
        const geometry=q.label==='Winding geometry';
        add(q.label,geometry?'Routable':target,geometry?(q.pass?'Clear':'Check'):format(q.actual)+' '+q.unit,q.pass,()=>{
          close();showField(q.field,q.help);
        },q.help);
      }
      if(!c.obstacleEnabled)add('Estimated yield',spec.minYield?'≥ '+spec.minYield+'%':'Report',
        study?num(100*study.yield,1)+'%':'Run study',study&&spec.minYield?study.yield*100>=spec.minYield:null,
        runStudy,'Inspect which limits fail across sampled process variations.');
      const m=c.studio?.measuredSRF;
      if(m)add('Measured margin','≥ '+spec.srfMargin+'×',m.revision===revision?format(m.hz/c.freq)+'×':'Stale',
        m.revision===revision?m.hz/c.freq>=spec.srfMargin:null,()=>{close();host.simulate();});
      if(saved.freq && (saved.freq!==c.freq||saved.current!==c.current))
        add('Operating point','Saved','Changed',false,()=>{close();showField('freq','Review the requested frequency and current.');});
    }else{
      for(const [ok,text] of requirementStatus(kind,c,r))add(text,'Saved goal',ok?'Met':'Missed',ok);
      for(const t of host.ws.tiles(c,r))add(t.k,'—',[t.v,t.u].filter(Boolean).join(' '),null);
    }
    for(const record of (c.studio?.results||[]).slice(-3).reverse()){
      const {solver,data}=record,valid=record.revision===revision;
      const sample=solver==='FastHenry'?data?.rows?.[0]:data;
      const value=solver==='openEMS'?format(data?.minimum?.f/1e6)+' MHz · '+format(data?.minimum?.s11db)+' dB'
        :solver==='Distributed'?(data?.srf?format(data.srf/1e6)+' MHz':'No crossing')
        :format(sample?.L*1e6)+' µH'+(sample?.f?' at '+format(sample.f)+' Hz':'');
      add(solver,valid?'Current inputs':'Stale',valid?value:'Previous design',null,()=>{close();host.simulate();});
    }
    add('Fabrication',c.fabricationProfile?.name||'Board DRC',notes.some(n=>n.level==='error')?'Blocked':'Review',
      notes.some(n=>n.level==='error')?false:null,()=>{close();host.manufacture();});
  }
  function runStudy(){
    stop();output.replaceChildren();
    try{
      const {spec}=read(),t=c.tools?.tolerance||{},p=c.fabricationProfile||{};
      const ranges=Object.fromEntries(Object.entries({etch:.025,thickness:5,copper:10,er:5}).map(([k,v])=>[k,t[k]??p[k]??v]));
      const worker=job=new Worker(new URL('../study-worker.js',import.meta.url),{type:'module'});
      worker.onerror=()=>{stop();status.textContent='Unable to start the study.';};
      worker.onmessage=({data})=>{
        if(job!==worker)return;
        if(data.progress){status.textContent='Sampling '+data.progress.done+' / '+data.progress.total;return;}
        stop();
        if(data.error||!current()){status.textContent=data.error||'Design changed. Reopen verification.';return;}
        study=data.result;render();
        status.textContent=study.passed+' of '+study.samples+' pass · 95% Wilson interval '+study.interval.map(x=>num(100*x,1)+'%').join(' – ')+'. Sampling uncertainty only.';
        output.append(hint('Misses can overlap. Invalid samples '+study.invalid+'. '+Object.entries(study.failures).map(([name,n])=>name+' '+n).join(' · ')));
      };
      worker.postMessage({task:'tolerance',args:{kind,cfg:stackConfig(c,board),
        opt:{...spec,samples:t.samples||50,seed:t.seed||42,correlation:t.correlation||0,ranges}}});
    }catch(e){status.textContent=e.message;}
  }
  function improve(){
    stop();output.replaceChildren();
    try{
      const {goal,search}=read();
      job=runSearch({kind,cfg:c,settings:goal,env,options:{...search,trials:search.trials||5,objective:search.objective||'error'}},data=>{
        job=null;
        const best=data.result?.candidates[0];
        if(!best||!current()){status.textContent=data.error||data.result?.rejected[0]||'Check the requirements or relax a limit.';return;}
        status.textContent='Best feasible candidate · '+best.description;
        output.append(button('Compare alternative',()=>{close();compare(best,goal,search);}));
      },(n,total)=>status.textContent='Checking candidates '+n+' / '+total);
    }catch(e){status.textContent=e.message;}
  }
  body.append(el('strong',{text:host.name()+' · '+revision}),hint(host.ws.status(c,r).summary));
  if(isCoil){
    const defs=[['target','Inductance (µH)',saved.target||Number((r.analysis.L*1e6).toPrecision(6)),.000001],
      ['maxError','Tolerance (%)',limits.maxError||5,.01,100],['minQ','Minimum Q',limits.minQ||1,.01],
      ['srfMargin','Minimum SRF ratio',limits.srfMargin||3,1],['limit','Maximum span (mm)',saved.limit||Math.ceil(span),2,2000],
      ['maxRise','Maximum rise (K)',limits.maxRise||0,0],['maxCost','Maximum loss (W)',limits.maxCost||0,0],
      ['minYield','Minimum yield (%)',limits.minYield||0,0,100]];
    for(const [k,label,value,min,max] of defs){
      const input=fields[k]=el('input',{type:'number',min,max,required:true,step:'any',value,'aria-label':label});
      input.oninput=()=>{stop();study=null;output.replaceChildren();status.textContent='';try{render();}catch(e){status.textContent=e.message;}};
      form.append(el('label',{class:'tools-field'},label,input));
    }
    panel.append(form,hint('Zero disables rise, loss and yield limits. Saving uses the current frequency and RMS current.'),
      button('Save requirements',()=>{
        try{
          const {goal,search}=read();
          if(!current())throw Error('Reopen verification to save the current design.');
          close();host.replace({...c,studio:{...c.studio,goal,search,family:kind}},'Set design requirements');
        }catch(e){status.textContent=e.message;}
      }));
    if(!saved.target)body.append(hint('The starting target is the current prediction. Set your required inductance before judging a pass.'));
    body.append(panel);
    if(!c.obstacleEnabled)controls.append(button('Run yield study',runStudy),button('Find alternative',improve));
    controls.append(button('Measurements',()=>{close();host.tools('measurements');}));
  }
  body.append(table,controls,status,output,noteList(notes),hint('Modeled estimates. Inspect the destination and run final DRC in KiCad.'));
  try{render();}catch(e){status.textContent=e.message;}
}
