import {el,num} from './controls.js';
import {sceneViewer} from './scene.js';
import {boundsCopper} from '../engine/artwork.js';
import {instruments} from '../ws/instruments.js';

const $=s=>document.querySelector(s);
const button=(text,onClick)=>el('button',{type:'button',class:'btn small',text,onClick});
const modes=['Layout','3D','Section','Fields','Thermal'];
export function desktop(host) {
  const viewer=sceneViewer($('#stage')),picker=$('#more-ws'),views=$('.view-switch'),root=$('#app');
  let active='Layout',previous,panels;
  const extras=$('#extras'),more=$('#more-actions');
  function toggle(open){
    extras.classList.toggle('open',open);more.setAttribute('aria-expanded',String(open));
    if(open)extras.querySelector('button:not(:disabled)')?.focus();
  }
  more.onclick=()=>toggle(!extras.classList.contains('open'));
  document.addEventListener('click',e=>{if(!more.contains(e.target))toggle(false);});
  document.addEventListener('focusin',e=>{if(!extras.contains(e.target)&&e.target!==more)toggle(false);});
  function focusCanvas(){
    if(!panels){
      panels={rail:root.dataset.rail,side:root.dataset.side};
      for(const key in panels)if(root.dataset[key]==='on')$('#t-'+key).click();
      $('#focus-layout').textContent='Restore panels';
      $('#view').focus();
    }else{
      for(const key in panels)if(root.dataset[key]!==panels[key])$('#t-'+key).click();
      panels=null;$('#focus-layout').textContent='Focus canvas';
    }
  }
  $('#focus-layout').onclick=focusCanvas;
  document.addEventListener('keydown',e=>{
    if(document.querySelector('[aria-modal=true]'))return;
    if(e.key==='Escape'&&extras.classList.contains('open')){toggle(false);more.focus();return;}
    if(e.target instanceof window.Element&&e.target.matches('input,select,textarea'))return;
    if((e.shiftKey&&e.key==='F')||(panels&&e.key==='Escape')){
      e.preventDefault();focusCanvas();
    }
  });
  for(const [id,w] of Object.entries(instruments))picker.append(el('option',{value:id,text:w.title}));
  picker.onchange=()=>{if(picker.value)host.change(picker.value);else picker.value=instruments[host.kind()]?host.kind():'';};
  function mode(name){
    active=name;
    if(host.kind()==='transformer'&&name!=='Layout')host.windings();
    viewer.show(name);
    for(const b of views.children)b.setAttribute('aria-pressed',String(b.textContent===name));
  }
  for(const name of modes)views.append(button(name,()=>mode(name)));
  mode(active);
  for(const side of ['rail','side']){
    const grip=el('div',{role:'separator',class:'studio-grip '+side+'-grip',tabindex:0,'aria-orientation':'vertical',
      'aria-label':'Resize '+(side==='rail'?'parameters':'analysis'),'aria-valuemin':250,'aria-valuemax':550});
    const resize=w=>{
      w=Math.round(Math.max(250,Math.min(w,550,window.innerWidth*.35)));
      root.style.setProperty('--'+side+'-w',w+'px');
      grip.setAttribute('aria-valuenow',String(w));
      try{localStorage.setItem('studio.width.'+side,String(w));}catch{}
    };
    try{const w=+localStorage.getItem('studio.width.'+side);if(w&&innerWidth>1150)resize(w);}catch{}
    grip.setAttribute('aria-valuenow',String($('#'+side).offsetWidth||300));
    grip.onpointerdown=e=>grip.setPointerCapture(e.pointerId);
    grip.onpointermove=e=>{if(grip.hasPointerCapture(e.pointerId))resize(side==='rail'?e.clientX:window.innerWidth-e.clientX);};
    grip.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){
      e.preventDefault();resize($('#'+side).offsetWidth+((side==='rail')===(e.key==='ArrowRight')?12:-12));
    }};
    root.append(grip);
  }
  const tabs=[...document.querySelectorAll('.topbar [role=tab]')].filter(t=>t instanceof window.HTMLButtonElement);
  for(const [i,b] of tabs.entries())b.addEventListener('keydown',e=>{
    const offset={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:tabs.length-1}[e.key];
    if(offset==null||e.metaKey||e.altKey||e.ctrlKey)return;
    e.preventDefault();
    const next=tabs[(offset+tabs.length)%tabs.length];next.click();next.focus();
  });
  function palette(){
    const input=el('input',{type:'search',class:'textin',placeholder:'Search workspaces and commands','aria-label':'Search commands'}),list=el('div',{class:'command-results'});
    const actions=[
      ...Object.entries(host.workspaces).map(([id,w])=>['Open '+w.title,()=>host.change(id)]),
      ...modes.filter((_,i)=>!views.children[i].disabled).map(m=>['View '+m,()=>mode(m)]),
      ...Object.entries(host.actions),['Verify design',()=>[...document.querySelectorAll('.workflow button')].filter(t=>t instanceof window.HTMLButtonElement).find(b=>b.textContent==='Verify')?.click()],['Focus or restore canvas',focusCanvas],['Recover drafts',()=>$('#drafts').click()],
      ...['projects','btn-starters','btn-export','btn-place','btn-tools','simulation','review','btn-theme','t-side','t-rail'].map(id=>{
        const el=$('#'+id);return [el.textContent.trim()||el.title,()=>el.click()];
      }),
    ];
    const {close}=host.modal('Commands',el('div',{class:'commands'},input,list),[]);
    function render(){
      list.replaceChildren();
      for(const [label,run] of actions)if(label.toLowerCase().includes(input.value.toLowerCase()))
        list.append(button(label,()=>{close();run();}));
      if(!list.children.length)list.textContent='No matching commands.';
    }
    input.oninput=render;
    input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();list.querySelector('button')?.click();}if(e.key==='ArrowDown')list.querySelector('button')?.focus();};
    list.onkeydown=e=>{if(e.key==='ArrowDown')e.target.nextElementSibling?.focus();if(e.key==='ArrowUp')(e.target.previousElementSibling||input).focus();};
    render();input.focus();
  }
  $('#commands').onclick=palette;
  document.addEventListener('keydown',e=>{
    if(document.querySelector('[aria-modal=true]'))return;
    if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();e.stopImmediatePropagation();palette();}
  },true);
  $('#projects').onclick=host.projects;
  $('#simulation').onclick=host.simulation;
  $('#review').onclick=host.review;
  return {
    workspace(){
      const id=host.kind();
      picker.value=instruments[id]?id:'';
      for(const [i,b] of tabs.entries())b.tabIndex=(b.dataset.ws===id||(!i&&instruments[id]))?0:-1;
      picker.classList.toggle('selected',!!instruments[id]);
      for(const b of views.children){
        b.disabled=(b.textContent==='Thermal'||b.textContent==='Fields')&&!['inductor','wireless','heater'].includes(id);
        b.title=b.disabled?'Available for inductors, wireless TX and heaters':'Show '+b.textContent;
      }
      if(previous!==id){viewer.clear();previous=id;mode('Layout');}
      else if([...views.children].some(b=>b.disabled&&b.textContent===active))mode('Layout');
    },
    clear:viewer.clear,
    update:viewer.update,
  };
}

export function thumbnail(art) {
  const node=el('canvas',{width:360,height:176,'aria-label':'Copper preview',role:'img'});
  const ctx=node.getContext('2d'),b=boundsCopper(art),k=Math.min(330/b.w,156/b.h);
  ctx.translate(180,88);ctx.scale(k,-k);ctx.translate(-b.cx,-b.cy);
  ctx.lineCap=ctx.lineJoin='round';
  for(const p of art.pads){
    ctx.fillStyle=p.role==='ground'?'#207b9555':'#e99343';ctx.fillRect(p.x-p.w/2,p.y-p.h/2,p.w,p.h);
  }
  for(const t of art.tracks){
    ctx.beginPath();ctx.lineWidth=t.width;ctx.strokeStyle=t.layer==='F.Cu'?'#ec924a':'#4d9eee';
    t.pts.forEach(([x,y])=>ctx.lineTo(x,y));ctx.stroke();
  }
  return node;
}
