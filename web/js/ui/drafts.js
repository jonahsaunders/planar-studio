import {el} from './controls.js';
import {api} from '../bridge.js';

// Each open window owns a distinct draft. Serialize updates so that a late
// autosave cannot recreate a draft that has already been saved explicitly.
export function recovery({app,modal,toast,restore,portable}){
  const session=crypto.randomUUID(),pending=new Map(),last=new Map();
  let writes=Promise.resolve(),warned=false;
  const write=(key,entry)=>{
    writes=writes.then(()=>api.updateDraft(key,entry)).catch(err=>{
      last.delete(key);
      if(!warned){warned=true;toast('Recovery storage unavailable. Save a copy. '+err.message,'warn');}
    });
    return writes;
  };
  function flush(){
    for(const [key,t] of pending){clearTimeout(t.timer);write(key,t.entry);}
    pending.clear();
  }
  function update(){
    const kind=app.ws;
    if(!app.dirtyWorkspaces.has(kind))return;
    const key=session+'.'+app.designIds[kind];
    const data=JSON.stringify({kind,name:app.names[kind],config:portable()});
    if(last.get(key)===data)return;
    last.set(key,data);
    const entry={...JSON.parse(data),date:new Date().toISOString()};
    clearTimeout(pending.get(key)?.timer);
    pending.set(key,{entry,timer:setTimeout(()=>{pending.delete(key);write(key,entry);},700)});
  }
  function saved(id){
    const key=session+'.'+id;
    clearTimeout(pending.get(key)?.timer);pending.delete(key);last.delete(key);
    write(key,null);
  }
  async function open(){
    flush();await writes;
    try{
      const entries=Object.entries(await api.drafts()).sort((a,b)=>b[1].date.localeCompare(a[1].date));
      const body=el('div',{class:'studio-section'},el('p',{text:entries.length?'Open a separate copy. Your saved projects stay unchanged.':'No drafts available.'}));
      const {close}=modal('Recover drafts',body,[{label:'Done',onClick:done=>done()}]);
      for(const [id,entry] of entries){
        const row=el('article',{class:'review-group'},el('strong',{text:entry.name+' · '+entry.kind}),
          el('p',{class:'hint',text:new Date(entry.date).toLocaleString()}),
          el('button',{type:'button',class:'btn small',text:'Open copy',onClick:()=>{
            try{if(restore(entry))close();}catch(e){toast(e.message,'warn');}
          }}),
          el('button',{type:'button',class:'btn small',text:'Discard draft',onClick:async()=>{
            if(!window.confirm('Discard the recovery copy of '+entry.name+'?'))return;
            await api.updateDraft(id,null);row.remove();
          }}));
        body.append(row);
      }
    }catch(e){toast(e.message,'warn');}
  }
  document.getElementById('drafts').onclick=open;
  api.drafts().then(entries=>{
    if(Object.keys(entries).length)toast('Unsaved drafts are available. Open Recover drafts in the command menu.','info',{ms:7500});
  }).catch(()=>{});
  window.addEventListener('pagehide',flush);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)flush();});
  return {update,saved,open};
}
