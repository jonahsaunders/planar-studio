import {comparisonPlots,thermalPreview} from './compare.js';
import {verification} from './verification.js';
import { el, num, noteList } from './controls.js';
import { boundsCopper, artwork } from '../engine/artwork.js';
import {runSearch,searchOptions,scatter} from './search.js';
import { requirements } from '../engine/guided.js';
import { fabricationFindings } from '../engine/fabrication.js';
import {snapshot,restore} from '../engine/revisions.js';
import { Viewport } from './canvas.js';

const pins = new Map(), drafts = new Map(), modes = new Set();
const action = (text, onClick, primary = false) =>
  el('button', { type:'button', class:'btn small' + (primary ? ' primary' : ''), text, onClick });
const note = text => el('p', { class:'hint', text });

function capture(host) {
  const r = host.solve();
  const box = boundsCopper(r.art);
  return {
    name:host.name(), art:r.art,charts:host.ws.charts(host.config(),r),
    thermal:host.kind==='inductor'?thermalPreview(host.config(),r):null,
    values: new Map([
      ['Copper span', `${num(box.w,2)} × ${num(box.h,2)} mm`],
      ['Vias / pads', `${r.art.vias.length} / ${r.art.pads.length}`],
      ['Copper layers', [...new Set([...r.art.tracks,...r.art.pads].map(t=>t.layer))].join(', ')],
      ...host.ws.tiles(host.config(),r).map(t=>[t.k,[t.v,t.u].filter(Boolean).join(' ')]),
    ]),
  };
}

function compare(host, before, after, apply) {
  const colors = [['Pinned','#4c9aff'],['New','#f09b52']];
  const canvas = el('canvas', { class:'revision-canvas', 'aria-label':'Copper overlay at a shared origin' });
  const table = el('table', {class:'revision-table'},
    el('thead',{},el('tr',{},['Quantity',before.name,after.name].map(text=>el('th',{text})))));
  for (const key of new Set([...before.values.keys(),...after.values.keys()])) {
    const a = before.values.get(key) ?? '—', b = after.values.get(key) ?? '—';
    table.append(el('tr',{class:a===b?'':'delta'},el('th',{text:key}),el('td',{text:a}),el('td',{text:b})));
  }
  const over = artwork();
  for (const [index,snapshot] of [before,after].entries()) {
    for (const key of ['tracks','arcs','pads','vias']) {
      for (const item of snapshot.art[key]) over[key].push({...item,layer:colors[index][0]});
    }
  }
  let view;
  const legend = el('div',{class:'workflow-row'});
  for (const [i,[layer]] of colors.entries()) {
    const check = el('input',{type:'checkbox',checked:true});
    check.addEventListener('change',()=> {
      const visible = [...legend.querySelectorAll('input')].map(x=>x.checked);
      const shown = {...over};
      for (const key of ['tracks','arcs','pads','vias'])
        shown[key] = over[key].filter(item=>visible[item.layer === 'Pinned' ? 0 : 1]);
      view.setArtwork(shown,colors);
    });
    legend.append(el('label',{class:i?'after':'before'},check,layer));
  }
  const buttons = [{label:'Close',onClick:close=>close()}];
  if (apply) buttons.push({label:'Apply candidate',variant:'primary',onClick:close=>{close();apply();}});
  const plots=el('div',{class:'comparison-plots'});
  let dispose;
  const {box} = host.modal('Compare revisions',el('div',{},legend,canvas,table,plots),buttons,()=>{view?.destroy();dispose?.();});
  dispose=comparisonPlots(plots,[before,after]);
  box.classList.add('revision-modal');
  view = new Viewport(canvas);
  view.setArtwork(over,colors);
  view.fit(boundsCopper(over));
}

function manageRevisions(host){
  const c=host.config(),list=c.studio?.revisions||[],board=host.env().board;
  const name=el('input',{class:'textin','aria-label':'Revision name',maxlength:70,placeholder:'Revision name'});
  const body=el('div',{class:'studio-section'},note('Save the design to keep these revisions. Restoring keeps attached measurements and simulation history. Use Undo to go back.'),
    el('label',{class:'tools-field'},'Revision name',name));
  const status=el('p',{role:'status',class:'hint'});
  const safe=fn=>()=>{try{fn();}catch(e){status.textContent=e.message;}};
  const save=()=>{const entry=snapshot(name.value,c,board);
    if(list.some(q=>q.name===entry.name))throw Error('Choose a different name.');
    host.solve();close();host.replace({...c,studio:{...c.studio,revisions:[entry,...list]}},'Keep revision');
    host.toast('Revision added. Save the design to keep it.','info');
  };
  for(const entry of list){
    const changed=JSON.stringify(entry.board?.copperLayers||[])!==JSON.stringify(board?.copperLayers||[]);
    const show=()=>{
      const before=capture({...host,name:()=>entry.name,config:()=>entry.config,
        solve:()=>host.ws.compute(entry.config,{...host.env(),board:entry.board})});
      const now=capture(host);close();compare(host,before,now);
    };
    const revert=()=>{
      const next=restore(entry,c);
      const stack=next.fabricationProfile?.stack;
      host.ws.compute(next,{...host.env(),board:stack?{copperLayers:stack,layerCount:stack.length}:host.liveBoard()});
      close();host.replace(next,'Restore '+entry.name);
    };
    body.append(el('article',{class:'review-group'},el('strong',{text:entry.name}),
      note(entry.revision+' · '+new Date(entry.date).toLocaleString()),
      changed?note('Different stack. Comparison uses the saved stack. Restore rechecks the active board or saved process profile.'):null,
      el('div',{class:'actions'},action('Compare with current',safe(show)),action('Restore',safe(revert)),
        action('Remove',safe(()=>{close();host.replace({...c,studio:{...c.studio,revisions:list.filter(q=>q!==entry)}},'Remove revision');})))));
  }
  const timeline=el('details',{class:'parameter-history'},el('summary',{text:'Parameter history'}));
  const past=host.history().past;
  for(let i=past.length-1;i>=0;i--){
    const {state,label}=past[i],next=past[i+1]?.state||c;
    const keys=Object.keys(next).filter(k=>['string','number','boolean'].includes(typeof state[k])&&state[k]!==next[k]&&typeof state[k]===typeof next[k]);
    if(!keys.length)continue;
    const group=el('article',{class:'review-group'},el('strong',{text:label}));
    for(const key of keys){
      const a=state[key],b=next[key],field=el('input',{type:'number',step:'any',value:a,'aria-label':'Earlier '+key});
      group.append(el('div',{class:'actions'},el('span',{text:key+' · '+String(a).slice(0,35)+' → '+String(b).slice(0,35)}),
        typeof a==='number'?field:null,
        action('Reapply '+key,safe(()=>{
          const value=typeof a==='number'?field.valueAsNumber:a;
          if(typeof a==='number'&&!Number.isFinite(value))throw Error('Enter a number.');
          const updated={...c,[key]:value};
          host.ws.compute(updated,host.env());
          close();host.replace(updated,'Reapply '+key);
        }))));
    }
    group.append(action('Restore prior step',safe(()=>{
      const prior={...state,studio:{...state.studio,revisions:list,results:c.studio?.results}};
      host.ws.compute(prior,host.env());close();host.replace(prior,'Restore prior step');
    })));
    timeline.append(group);
  }
  if(timeline.children.length===1)timeline.append(note('Changes to individual parameters appear here during this session.'));
  body.append(timeline,status);
  const {close}=host.modal('Design revisions',body,[{label:'Done',onClick:close=>close()},{label:'Keep revision',variant:'primary',onClick:safe(save)}]);
  name.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();safe(save)();}};
  name.focus();
}

export function workflow(panel, host) {
  const {kind} = host;
  const node = el('section',{class:'workflow', 'aria-label':'Design workflow'});
  const settings = el('div',{class:'workflow-inputs'});
  const status = el('div',{class:'hint',role:'status'});
  const cards = el('div',{class:'workflow-options'});
  let job,options;
  const stop = () => { job?.terminate(); job = null; };
  const dirty = () => { stop(); cards.replaceChildren(); status.textContent = ''; };
  const basic = action('Guided',()=>change(true)), advanced = action('Expert',()=>change(false));
  const undo = action('Undo',host.undo), redo = action('Redo',host.redo);
  const pin = action('Pin revision',()=>{
    try { pins.set(kind,capture(host)); diff.disabled=false; host.toast('Pinned the current design for comparison in this session.','info'); }
    catch (e) { host.toast(e.message,'warn'); }
  });
  const diff = action('Compare',()=>{
    try { compare(host,pins.get(kind),capture(host)); } catch (e) { host.toast(e.message,'warn'); }
  });
  diff.disabled = !pins.has(kind);
  const inputs = new Map();
  function change(simple) {
    dirty();
    if (simple) modes.add(kind); else modes.delete(kind);
    panel.host.dataset.mode = simple?'basic':'advanced';
    basic.setAttribute('aria-pressed',String(simple));
    advanced.setAttribute('aria-pressed',String(!simple));
    settings.hidden = !simple;
    if (!simple) return;
    const c = host.config(), specs = requirements(kind,c);
    settings.replaceChildren(); inputs.clear();
    if (!specs.length) {
      settings.append(note('Use Expert for this construction. Its dedicated controls and design tools retain the current layout.'));
      return;
    }
    const saved = {...c.studio?.goal,...drafts.get(host.id())};
    settings.append(el('h3',{text:'1 · Requirements'}));
    for (const [key,label,initial] of specs) {
      const input=el('input',{type:'number',step:'any',min:0,value:saved[key] ?? initial,'aria-label':label});
      inputs.set(key,input);
      input.addEventListener('input',()=>{dirty();saved[key]=input.value;drafts.set(host.id(),saved);});
      settings.append(el('label',{class:'tools-field'},label,input));
    }
    options=searchOptions(kind,c,dirty);
    settings.append(options.box,action('2 · Generate candidates',generate,true),status,cards);
  }
  const apply = (candidate,goal,search) => {
    pins.set(kind,capture(host));
    change(false);drafts.delete(host.id());
    if (kind==='transformer') host.windings();
    const c=host.config();
    host.apply({...candidate.patch,studio:{...c.studio,goal,search,family:c.family||c.motorFamily||kind}});
    host.toast('Candidate applied. Refine the design or compare it with the pinned original.','info');
  };
  function generate() {
    dirty();
    const config = host.config(), env=host.env();
    const signature = JSON.stringify([config,env.board?.copperLayers]);
    const settings = Object.fromEntries([...inputs].map(([k,v])=>[k,v.valueAsNumber]));
    const search=options.read();
    status.textContent = 'Evaluating candidates…';
    cards.append(action('Cancel search',dirty));
    const worker=job=runSearch({kind,cfg:config,settings,env,options:search},data=>{
      if(worker!==job)return;
      dirty();
      if (data.error) { status.textContent=data.error; return; }
      const {candidates,rejected} = data.result;
      status.textContent = candidates.length
        ? '3 · Compare. ★ marks options where improving one metric would worsen another among these trials.'
        : 'No candidate fits. '+rejected.join(' ');
      if (kind==='filter') cards.append(note('Edge error uses the −3 dB cutoff or the largest edge deviation as a percentage of target bandwidth. Compare insertion loss, return loss and area.'));
      if (kind==='motor') cards.append(note('Imposed peak current. Check the requested speed and voltage in Motor sizing before building.'));
      const valid = () => {
        if (JSON.stringify([host.config(),host.env().board?.copperLayers]) === signature) return true;
        dirty(); status.textContent='Design or stack changed. Generate again.'; return false;
      };
      if(candidates.length>1)cards.append(scatter(candidates,cards));
      if(candidates.length&&rejected.length)cards.append(el('details',{},el('summary',{text:'Excluded options'}),...rejected.map(note)));
      if(search.objective==='yield')cards.append(note('12 repeatable samples across all specified coil limits. 95% Wilson interval. Rerun finalists in Design tools → Tolerances.'));
      for (const [index,p] of candidates.entries()) {
        const measure = (kind==='filter'?'Edge error ':'Error ')+num(100*p.error,2)+'%';
        const metric = num(p.cost,4);
        const choose = () => { if (valid()) apply(p,settings,search); };
        cards.append(el('article',{},
          el('strong',{text:`${p.pareto?'★ ':''}Option ${index+1} · ${measure}`}),
          ...(p.interval?[note('Estimated yield '+num(p.yield*100,1)+'% · '+p.interval.map(x=>num(x*100,1)+'%').join('–'))]:[]),
          ...(p.price?[note('Estimated fabrication cost per board · '+num(p.price,3))]:[]),note('Copper volume ≈ '+num(p.material,3)+' mm³'),note(p.description),note(`${p.label} ${metric} · ${num(p.width,1)} × ${num(p.height,1)} mm · ${p.primitives} items`),
          action('Overlay',()=>{
            if (!valid()) return;
            try {
              const preview={...host,config:()=>({...config,...p.patch}),name:()=>'Option '+(index+1),solve:()=>host.ws.compute({...config,...p.patch},env)};
              compare(host,capture(host),capture(preview),choose);
            } catch(e) { status.textContent=e.message; }
          }), action('Apply & refine',choose)));
      }
    },(n,total)=>{if(total>5)status.textContent='Evaluating candidates… '+n+' / '+total;});
  }
  function verify() {
    try {
      const r = host.solve(), c=host.config();
      const notes = [...host.ws.notes(c,r), ...fabricationFindings(r.art,c.fabricationProfile).map(text=>({level:'warn',text}))];
      const reason=r.art.meta.routingError || r.art.meta.placementError;
      if (reason) notes.unshift({level:'error',text:reason});

      const buttons=[{label:'Close',onClick:close=>close()},
        {label:'Export files',onClick:close=>{close();host.exportFiles();}}];
      if (host.canPlace() && !reason) buttons.push({label:'Review placement',variant:'primary',onClick:close=>{close();host.place();}});
      verification(host,r,notes,buttons,(field,help)=>{change(false);host.reveal(field,help);},(best,goal,search)=>{
        const next={...c,...best.patch};
        const preview={...host,config:()=>next,name:()=>'Alternative',solve:()=>host.ws.compute(next,host.env())};
        compare(host,capture(host),capture(preview),()=>apply(best,goal,search));
      });
    } catch(e) {host.toast(e.message,'warn');}
  }
  const guided=['inductor','motor','filter','antenna','transformer'].includes(kind);
  node.append(el('div',{class:'workflow-row'},...(guided?[basic,advanced]:[]),...(kind==='transformer'?[]:[undo,redo])),
    settings,el('div',{class:'workflow-row'},pin,diff,action('Verify',verify)),
    el('button',{type:'button',class:'btn small',id:'design-revisions',text:'Revisions'+(host.config().studio?.revisions?.length?' · '+host.config().studio.revisions.length:''),onClick:()=>manageRevisions(host)}));
  panel.host.prepend(node);
  change(modes.has(kind));
  panel.fields.set('_workflow',{node,set(){
    undo.disabled=!host.history().past.length;redo.disabled=!host.history().future.length;
  }});
  return stop;
}
