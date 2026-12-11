import {el,num,specTable} from './controls.js';

export function objects(art,view){
  if(!art)return [];
  return ['vias','pads','tracks','arcs'].flatMap(key=>art[key].filter(item=>
    (!item.layer||view.layerVisible.get(item.layer)!==false) && (key!=='vias'||view.show.vias)));
}

export function hit(items,x,y,scale){
  // Point to closest copper edge in world space. Cycle coincident items with arrows.
  let best=5/scale,chosen=null;
  for(const item of items){
    let d=Infinity;
    if(item.pts||item.start){
      const path=item.pts||[item.start,item.mid,item.end];
      for(let i=1;i<path.length;i++){
        const [ax,ay]=path[i-1], dx=path[i][0]-ax, dy=path[i][1]-ay;
        const t=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy||1)));
        d=Math.min(d,Math.hypot(ax+t*dx-x,ay+t*dy-y)-item.width/2);
      }
    }else if(item.w&&item.h)d=Math.max(Math.abs(x-item.x)-item.w/2,Math.abs(y-item.y)-item.h/2);
    else d=Math.hypot(x-item.x,y-item.y)-(item.size||item.diameter||item.drill||0)/2;
    d=Math.max(0,d);
    if(d<best){chosen=item;best=d;}
  }
  return chosen;
}

export function inspect(view,side,item,focus,layer=false){
  side.querySelector('.object-inspector')?.remove();
  view.selection=null;view.draw();
  if(!item)return;
  const isVia=view.art.vias.includes(item),kind=layer?'Layer':isVia?'Via':item.pts?'Trace':item.start?'Arc':'Pad';
  const selected=layer?[...view.art.tracks,...view.art.arcs,...view.art.pads].filter(t=>t.layer===item.layer):[item];
  view.selection=selected;
  const rows=[['Layer',item.layer||'Through board'],layer&&['Objects',selected.length],
    !layer&&item.net&&['Net',item.net],!layer&&item.width&&['Width',num(item.width,3)+' mm'],
    !layer&&item.drill&&['Drill',num(item.drill,3)+' mm'],
    !layer&&item.w&&['Pad',num(item.w,3)+' × '+num(item.h,3)+' mm'],
    !layer&&item.x!=null&&['Position',num(item.x,2)+', '+num(item.y,2)+' mm']];
  const length=selected.reduce((total,p)=>total+(p.pts||[]).reduce((sum,[x,y],i,pts)=>
    i?sum+Math.hypot(x-pts[i-1][0],y-pts[i-1][1]):sum,0),0);
  if(length)rows.push(['Trace length',num(length,2)+' mm']);
  const btn=(text,onClick)=>el('button',{class:'btn small',type:'button',text,onClick});
  const group=el('section',{class:'object-inspector',role:'region','aria-label':'Selection'},
    el('div',{class:'selection-head'},el('strong',{text:kind}),btn('Clear',()=>{inspect(view,side,null);view.canvas.focus();})),
    specTable(rows),el('div',{class:'actions'},
      !layer&&item.layer?btn('Select layer',()=>inspect(view,side,item,focus,true)):null,
      btn('Parameters',()=>focus(layer?'layers':isVia?'viaDrill':item.width?'traceW':'padSize'))));
  side.prepend(group);side.scrollTop=0;
}
