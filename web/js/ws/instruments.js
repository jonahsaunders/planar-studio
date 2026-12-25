import { wireless, currentPickup, positionPickup, transmission, heater, matchDimension } from '../engine/instruments.js';
import { bounds } from '../engine/artwork.js';
import { colourFor } from './common.js';
import { num, el } from '../ui/controls.js';

const field=(key,label,value,min,max,step=.01,unit='')=>({key,label,value,min,max,step,unit,type:'number'});
const pick=(key,label,items)=>({key,label,type:'select',value:Object.keys(items)[0],
  options:Object.entries(items).map(([value,label])=>({value,label}))});
const length=field('length','Run length',48,2,500,.1,'mm');
const diameter=field('dOuter','Outside diameter',36,5,200,.1,'mm');
const turns=field('turns','Turns',7,1,100,1);
/** @type {Record<string,[string,string,typeof heater|typeof transmission|typeof currentPickup|typeof positionPickup|typeof wireless,Array<ReturnType<typeof field>|ReturnType<typeof pick>>]>} */
const families={
  wireless:['Wireless power','TX1',wireless,[diameter,turns,field('rxDiameter','Receiver diameter',30,5,200,.1,'mm'),
    field('rxTurns','Receiver turns',6,1,100,1),field('offset','Lateral offset',0,-200,200,.1,'mm'),
    field('separation','Center-plane separation',6,.1,200,.1,'mm'),field('drive','Source RMS',2,.001,100,.1,'V'),
    field('load','Load',10,.01,1e4,.1,'Ω')]],
  current:['Current sensing','CT1',currentPickup,[pick('pickup','Rogowski configuration',{single:'Full winding',differential:'Differential pair'}),
    diameter,field('bore','Inner via diameter circle',20,1,180,.1,'mm'),{...turns,value:24},
    field('viaDrill','Via drill',.3,.1,2),field('viaPad','Via diameter',.65,.2,3),
    field('current','Primary RMS',1,.001,1e4,.1,'A')]],
  position:['Position sensing','PS1',positionPickup,[pick('motion','Encoder geometry',{rotary:'Rotary',linear:'Linear',annular:'Haptic Dial C ring'}),
    field('pitch','Radius or pitch',18,2,250,.1,'mm'),field('loopRadius','Pickup radius',6,1,80,.1,'mm'),
    field('targetRadius','Target radius',7,.1,100,.1,'mm'),field('lift','Target clearance',2,.01,100,.1,'mm'),
    {...field('position','Offset',0,-375,375,.1,'mm'),when:c=>c.motion==='linear'},
    {...field('angle','Angle',30,0,360,1,'°'),when:c=>c.motion!=='linear'}]],
  transmission:['Transmission lines','TL1',transmission,[pick('line','Construction',{microstrip:'Microstrip',stripline:'Stripline',cpw:'Coplanar waveguide',pair:'Differential microstrip'}),
    length,field('impedance','Target impedance',50,5,500,.5,'Ω')]],
  heater:['PCB heater','HT1',heater,[length,field('rows','Straight runs',30,2,300,1),field('drive','Applied voltage',1,.001,100,.1,'V'),
    field('targetR','Resistance target',3,.01,1000,.1,'Ω')]]
};
export function registerWorkspace(registry,plugin){
  if (!/^[a-z][a-z0-9_-]*$/.test(plugin.id)||plugin.id in registry || !plugin.title ||
      ['defaults','compute','rail','layerList','handles','status','tiles','charts','notes','spec'].some(k=>typeof plugin[k]!=='function'))
    throw new Error('Incomplete or duplicate workspace.');
  registry[plugin.id]=plugin;
}
export const instruments={};
for(const [id,[title,prefix,solve,fields]] of Object.entries(families)){
  const settings=[field('traceW','Trace width',id==='transmission'?2.9:.35,.05,20,.01,'mm'),
    field('traceS','Gap',.35,.05,25,.01,'mm'),field('boardT','Board thickness',1.6,.05,20,.01,'mm'),
    field('copperOz','Copper weight',1,.1,10,.1,'oz'),field('tempC','Copper temperature',25,-50,200,1,'°C')];
  if(id==='transmission')settings.push(field('epsR','Relative permittivity',4.3,1,30));
  if(!['heater','position'].includes(id))settings.push(field('freq','Frequency',id==='transmission'?1e9:150000,1,1e11,1,'Hz'));
  const specs=[...fields,...settings];
  registerWorkspace(instruments,{
    id,title,prefix,
    defaults:()=>({tolerance:.004,...Object.fromEntries(specs.map(f=>[f.key,f.value]))}),
    rail(panel,api) {
      const actions=['heater','transmission'].includes(id)?[{type:'row',buttons:[{
        label:id==='heater'?'Solve run length':'Match impedance',
        onClick:()=>{try{api.setMany(matchDimension(id,api.config(),api.boardContext?.()));}catch(err){api.toast(err.message,'warn');}}
      }]}]:[];
      const visible=list=>id==='position'?list.map(f=>['motion','angle','position'].includes(f.key)?f:
        {...f,when:c=>c.motion!=='annular'}):list;
      panel.group({key:'instrument',title,open:true,fields:[...visible(fields),...actions]});
      panel.group({key:'construction',title:'Copper and stack',open:true,fields:visible(settings)});
    },
    compute(c,env={},opt={}){
      for(const f of specs) {
        const x=c[f.key];
        if('options' in f?!f.options.some(o=>o.value===x):(!Number.isFinite(x)||x<f.min||x>f.max||f.step===1&&f.key!=='freq'&&!Number.isInteger(x)))
          throw new Error('Check '+f.label+' and its range.');
      }
      const r=solve===wireless?wireless(c,env,opt):solve(c,env);
      r.art.meta.name=env.name||prefix;
      return {...r,bounds:bounds(r.art)};
    },
    layerList:(_,r)=>[...new Set([...r.art.tracks,...r.art.pads].map(q=>q.layer))].map(name=>[name,colourFor(name)]),
    handles(c,r,api){
      if(id==='position' && c.motion==='annular')return [];
      const key=fields.some(f=>f.key==='length')?'length':id==='position'?'loopRadius':'dOuter';
      const v=c[key],base=key==='loopRadius'?(c.motion==='linear'?1.5*c.pitch:c.pitch):0, scale=key==='loopRadius'?1:2;
      const spec=fields.find(f=>f.key===key);
      if(!spec||!('min' in spec))return [];
      return [{id:key,x:base+v/scale,y:0,cursor:'ew-resize',hint:spec.label+' '+num(v,2)+' mm',
        drag:x=>api.set(key,Math.min(spec.max,Math.max(spec.min,+((x-base)*scale).toFixed(2))))}];
    },
    status:(_,r)=>({algo:title,summary:r.metrics?.slice(0,2).map(([k,v,u])=>k+' '+num(v,3)+' '+u).join(' · ')||title}),
    tiles:(_,r)=>r.metrics.slice(0,4).map(([k,v,u])=>({k,v:num(v,4),u})),
    spec:(_,r)=>[{title,rows:r.metrics.map(([k,v,u])=>[k,num(v,5)+' '+u]),note:r.model}],
    notes:(_,r)=>[{level:'info',text:r.note},...(r.warning?[{level:'warn',text:r.warning}]:[])],
    charts:(_,r)=>r.chart?[{id:'response',title:r.chart.y.label,spec:r.chart}]:[],
    preview(c,r) {
      if(!r.efficiencyMap)return null;
      const canvas=el('canvas',{width:210,height:210,class:'loss-map',role:'img','aria-label':'Link efficiency across receiver offsets'});
      const ctx=canvas.getContext('2d');
      r.efficiencyMap.forEach((row,i)=>row.forEach((v,j)=>{ctx.fillStyle='hsl('+(220-1.9*v)+' 80% '+(18+.45*v)+'%)';ctx.fillRect(10*j,10*i,10,10);}));
      return el('div',{class:'side-section'},el('h3',{text:'Alignment · approximate efficiency'}),canvas,
        el('p',{class:'hint',text:'XY ±'+num(c.dOuter/Math.SQRT2,2)+' mm · blue 0% to orange 100%. Radially interpolated from the X sweep.'}));
    },
  });
}
