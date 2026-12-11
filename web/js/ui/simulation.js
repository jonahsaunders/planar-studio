import {stackConfig} from '../engine/stack.js';
import {inspector,section,heading,hint,row,fields,el,num,specTable} from './inspector.js';
import {call,STANDALONE,saveFile} from '../bridge.js';
import {stamp,solverPayload,parseResult} from '../engine/analysis-results.js';
import {measurementValues} from '../engine/measurements.js';
import {measurementSignature} from '../engine/measurement-records.js';
import {sweep} from '../engine/coil.js';
import {resonanceMargin} from '../engine/spectra.js';

function stripProfile(currents){
  const n=currents.length/2,peak=Math.max(...currents);
  const grid=el('div',{class:'strip-profile',role:'img','aria-label':'Current magnitude in each cell across the trace, amperes for 1 A total excitation'});
  grid.style.gridTemplateColumns='repeat('+n+',1fr)';
  for(const value of currents){
    const level=value/peak;
    const cell=el('span',{text:num(value,3)});
    cell.style.background='hsl('+(211-186*level)+' 70% '+(92-22*level)+'%)';
    grid.append(cell);
  }
  return section(heading('Current across the trace'),grid,
    hint('Amperes per filament for 1 A excitation at the design frequency. The two rows span the copper thickness. Magnitudes omit phase and may sum to more than 1 A.'));
}

export function simulations(host){
  const {kind,c,r,board}=host,revision=stamp(c,board);
  const {body,status,chart,act,cleanups,close}=inspector(host,'Simulation');
  const log=el('pre',{class:'hint',role:'status'}),result=section(),records=c.studio?.results||[];
  const spec={FastHenry:['Filaments per axis',3,1,9],FEMM:['Mesh spacing (mm)',.015,.0005,1],openEMS:['Maximum steps',60000,1000,250000]};
  const available=[];
  if(kind==='inductor'&&(c.layers===1||c.connection==='series')){
    available.push('FastHenry');
    if(c.layers===1&&c.shape==='circle'&&Number.isInteger(r.coil.spiral.turnsUsed)&&!c.obstacleEnabled)available.push('FEMM');
  }
  if(kind==='antenna'&&c.family==='patch')available.push('openEMS');
  const detect=el('div',{class:'hint',text:STANDALONE?'Offline demo · export inputs or import results':'Checking local solvers…'});
  const installed={};
  if(!STANDALONE)call('solver.detect').then(data=>{
    Object.assign(installed,data);detect.textContent=Object.entries(data).map(([k,v])=>k+(v?' available':' unavailable')).join('   ·   ');
  }).catch(e=>detect.textContent=e.message);
  body.append(row(heading(revision),detect));
  let worker,job,timer,disposed=false,started=0;
  function cancel(){
    worker?.terminate();worker=null;clearTimeout(timer);
    if(job)call('solver.poll',{id:job,cancel:true}).catch(()=>{});
    job=null;
  }
  cleanups.push(()=>{disposed=true;cancel();});
  const busy=el('progress',{hidden:true,'aria-label':'Solver progress'});
  function finish(){busy.hidden=true;cancel();}
  function show(record){
    const {solver,data}=record,valid=record.revision===revision;
    result.replaceChildren(heading(solver+' · '+record.revision+(valid?'':' · previous design')));
    if(!valid)result.append(hint('Geometry, board or model inputs differ. Current-model overlays are hidden.'));
    const plots=section();
    if(solver==='Distributed'){
      const s=data;
      const series=[{name:'Lumped model',values:s.curve.map(p=>p.reference)},{name:'Distributed model',values:s.curve.map(p=>p.mag)}];
      const x=s.curve.map(p=>p.f);
      const active=c.measurementRecords?.find(q=>q.id===c.activeMeasurementId);
      if(valid&&c.measurement?.rows?.some(p=>Number.isFinite(p.Z))){
        if(active?.signature===measurementSignature(stackConfig(c,host.board)))series.push({name:'Measured',values:measurementValues(c.measurement,'Z',x),dash:[4,3]});
        else result.append(hint('Measurement belongs to another or unknown configuration. Check the measurement record before comparing.'));
      }
      result.append(specTable([['Series AC resistance',num(s.at.resistance,5)+' Ω'],['Via share',num(s.at.via,5)+' Ω'],
        ['Reflected resistance',num(s.at.reflected,5)+' Ω'],['Local AC / DC ratio',num(s.at.ratio,4)],
        ['Terminal R + jX',num(s.at.re,3)+' + j'+num(s.at.im,3)+' Ω'],['Effective dielectric εr',num(s.at.er,3)],
        ['First sampled crossing',s.srf?num(s.srf/1e6,3)+' MHz':'Outside sweep'],
        ['Inductance refinement',s.converged?'Two changes below 0.2%':'Unresolved at last step'],
        ['Fine / coarse |Z| difference',num(100*s.relativeChange,3)+'%']]),
        hint('Grid and section differences measure numerical sensitivity. Physical model error may be larger.'),plots,
        ...(s.at.profile?[stripProfile(s.at.profile)]:[]),
        specTable(s.history.map(p=>['Target '+p.length+' mm · cap '+p.cap,num(p.L*1e6,5)+' µH'])));
      chart(plots,x,'|Z| Ω',series);
    }else if(solver==='FEMM'){
      result.append(specTable([['Flux linkage / A',num(data.L*1e6,5)+' µH'],...(valid?[['Current model',num(r.analysis.L*1e6,5)+' µH']]:[])]));
    }else if(solver==='FastHenry'){
      const q=data.rows[0];
      result.append(specTable([['First sample',q.f+' Hz'],['FastHenry R',num(q.re,6)+' Ω'],['FastHenry L',num(q.L*1e6,5)+' µH'],
        ...(valid?[['Modeled L',num(r.analysis.L*1e6,5)+' µH'],['Modeled series R',num(sweep(c,r.analysis,q.f,q.f,2)[0].R,6)+' Ω']]:[])]));
      if(data.rows.length>1){
        const x=data.rows.map(p=>p.f);
        result.append(plots);chart(plots,x,'|Z| Ω',[{name:solver,values:data.rows.map(p=>p.mag)},
          ...(valid?[{name:'Circuit',values:x.map(f=>sweep(c,r.analysis,f,f,2)[0].Z)}]:[])]);
      }
    }else{
      result.append(specTable([['Minimum S11',num(data.minimum.s11db,2)+' dB'],['Frequency',num(data.minimum.f/1e6,2)+' MHz'],
        ...(valid?[['Analytical resonance',num(r.analysis.resonance/1e6,2)+' MHz']]:[])]),plots);
      chart(plots,data.rows.map(q=>q.f),'S11 dB',[{name:solver,values:data.rows.map(q=>q.s11db)}],
        valid?[{x:r.analysis.resonance,label:'Analytical'}]:[]);
    }
    result.append(hint(record.source+' · '+record.date),row(act('Export record',()=>saveFile('study-'+record.revision+'.json',JSON.stringify(record,null,2),'application/json')),
      act('Keep with design',()=>{
        if(stamp(host.current(),host.boardNow())!==revision)throw Error('Design changed during the run. Export the record before reopening.');
        close();host.update({results:[...records.filter(v=>v.date!==record.date),record].slice(-10)});
        host.toast('Study attached. Save the design to keep the result.','info');
      },true)));
    result.scrollIntoView?.({block:'nearest'});
  }
  function save(solver,data,source,settings){
    finish();log.textContent='Calculation complete.';
    show({solver,data,source,settings,revision,date:new Date().toISOString()});
  }
  if(kind==='inductor'){
    body.append(heading('Distributed impedance'),hint('Experimental local strip model, series sections and capacitance network. A filled plane can add shunt capacitance. Model nearby closed copper as an equivalent passive loop. Enter zero coupling or gap to omit those effects.'));
    const options=fields(body,[
      ['erInf','High-frequency εr',c.epsR,1,c.epsR],['relaxMHz','Relaxation (MHz)',1000,.001,1e6],
      ['tanD','Loss tangent',0,0,.5],['planeGap','Plane gap (mm)',0,0,100],['plating','Barrel plating (µm)',25,1,200],
      ['contactMilliOhm','Each contact (mΩ)',0,0,10000],['coupling','Passive loop k',0,0,.99],
      ['shortNH','Loop L (nH)',100,.001,1e7],['shortMilliOhm','Loop R (mΩ)',20,.001,1e7]]);
    body.append(row(act('Run impedance sweep',()=>{
      if(c.obstacleEnabled)throw Error('Use a regular spiral for this model. Contour spacing varies around obstacles.');
      const opt=options.read();cancel();
      worker=new Worker(new URL('../study-worker.js',import.meta.url),{type:'module'});
      busy.hidden=false;log.textContent='Refining inductance mesh…';
      worker.onmessage=({data})=>{
        if(data.progress){busy.max=data.progress.total;busy.value=data.progress.done;log.textContent='Solving distributed network…';return;}
        if(data.error){finish();log.textContent=data.error;return;}
        save('Distributed',data.result,'Internal model',opt);
      };
      worker.onerror=()=>{finish();log.textContent='Could not run this study.';};
      worker.postMessage({task:'spectrum',args:{cfg:stackConfig(c,host.board),opt}});
    },true)));
    body.append(el('details',{class:'review-group'},el('summary',{text:'Published comparisons and model limits'}),
      hint('In the Olivo study, the three reconstructed square coils overpredicted self-resonance by 2.17–70.57%. At 25 MHz, TxB gives 3.42× predicted and 2.82× measured. Three examples from one study cannot establish an uncertainty interval for another design.'),
      hint('The benchmark below compares inductance with 20 published oval coils at 10 kHz and one square sensor at 1 MHz. The ovals use approximate stadium geometry. Truncated windings and the square sensor are excluded from the aggregate.'),
      act('Run published comparison',()=>{
        cancel();busy.hidden=false;log.textContent='Reconstructing published geometries…';
        worker=new Worker(new URL('../study-worker.js',import.meta.url),{type:'module'});
        worker.onmessage=({data})=>{
          if(data.progress){busy.max=data.progress.total;busy.value=data.progress.done;return;}
          finish();
          if(data.error){log.textContent=data.error;return;}
          const {rows,n,median,maximum,bias,medianVsQ3D}=data.result;
          log.textContent=n+' complete oval windings · median absolute L error '+num(median,2)+'% · maximum '+num(maximum,2)+'%';
          result.replaceChildren(heading('Measured and modeled inductance'),hint('Mean signed error '+num(bias,2)+'%. Median absolute difference from the paper’s Q3D simulations '+num(medianVsQ3D,2)+'%. Reconstruction, solver and fixture differences are unresolved. No fitted offset is applied.'),
            hint('Each row gives measured → predicted µH and signed error.'),
            specTable(rows.map(q=>[q.id+(q.included?'':' · excluded'),num(q.measured.uH,3)+' → '+num(q.predicted.uH,3)+' · '+num(q.delta,1)+'%'])),
            act('Export comparison',()=>saveFile('published-comparison.json',JSON.stringify(data.result,null,2),'application/json')));
          result.scrollIntoView?.({block:'nearest'});
        };
        worker.onerror=()=>{finish();log.textContent='Comparison failed.';};
        worker.postMessage({task:'published',args:{}});
      })));
    const ref=fields(body,[['measured','Measured self-resonance (MHz)','']]);
    body.append(row(act('Check measured margin',()=>{
      const f=Number(ref.read().measured)*1e6;
      if(!(f>0&&Number.isFinite(f)))throw Error('Enter a measured frequency.');
      const m=resonanceMargin(r.analysis.srf,c.freq,f);
      log.textContent='Model '+num(m.modeled,2)+'× · measured '+num(m.measured,2)+'× · '+(m.passes?'both meet':'below')+' 3× threshold.';
      result.replaceChildren(act('Attach measured resonance',()=>{close();host.update({measuredSRF:{revision,hz:f}});}));
    })));
  }
  if(available.length){
    body.append(heading('External solver'),hint('Run installed tools locally. Closing the panel cancels an active run. Use Export to review approximations in the project ZIP.'));
    const controls=fields(body,[['solver','Solver',available]]),tuning=section();
    let setting;
    const configure=()=>{tuning.replaceChildren();setting=fields(tuning,[['value',...spec[controls.read().solver]]]);};
    controls.inputs.solver.onchange=configure;configure();body.append(tuning);
    const run=act('Run locally',async()=>{
      const solver=controls.read().solver,value=setting.read().value;
      if(!installed[solver])throw Error('Install '+solver+' locally or import its results.');
      if(job||worker)throw Error('Stop the active run first.');
      const payload=solverPayload(solver,c,r,value);
      const {id}=await call('solver.run',payload);
      job=id;if(disposed){cancel();return;}
      busy.hidden=false;busy.removeAttribute('value');started=Date.now();
      async function poll(){
        try{
          const res=await call('solver.poll',{id});
          if(job!==id)return;
          log.textContent=solver+' · '+Math.floor((Date.now()-started)/1000)+' s\n'+res.log;
          if(res.state==='running')timer=setTimeout(poll,750);
          else if(res.state==='completed')save(solver,parseResult(solver,res.output),'Local solver',{value});
          else finish();
        }catch(e){finish();log.textContent=e.message;}
      }
      poll();
    });
    const file=el('input',{type:'file','aria-label':'Import solver output'});
    file.onchange=async()=>{
      const f=file.files[0];if(!f)return;
      try{
        if(job||worker)throw Error('Stop the active run first.');
        const solver=controls.read().solver;
        const data=parseResult(solver,await f.text(),f.name);
        if(window.confirm('Associate this imported result with '+revision+'? Check the geometry and solver settings first.'))
          save(solver,data,'Imported '+f.name,{});
      }catch(e){log.textContent=e.message;}
    };
    body.append(row(run,act('Export solver files',()=>{close();host.exportFiles();})),hint('Import Zc.mat, FEMM inductance in H, or openEMS S11 CSV / Touchstone.'),file);
  }else body.append(hint('Local solver projects support single-layer and series inductors and the edge-fed patch. Use Design tools for this workspace.'));
  body.append(row(busy,act('Stop',()=>{finish();log.textContent='Stopped.';})),log,result);
  if(records.length)body.append(heading('Saved studies'),...records.slice().reverse().map(v=>act(v.solver+' · '+v.revision+' · '+v.date,()=>show(v))));
}
