import {transformerMode} from './transformer-config.js';
import {CORE_CATALOG} from './transformer-cores.js';
import { boundsCopper } from './artwork.js';
import { OZ_MM, toFilaments } from './coil.js';
import { fieldAt } from './magnetics.js';
import { windingPolys } from './magnetics.js';
import { lossMap } from './evidence.js';
import { plateRise } from './thermal.js';

export const geometryVersion=1;
export function geometry(c,r,board) {
  const a=r.art,b=boundsCopper(a);
  const names=[...new Set(['F.Cu',...(board?.copperLayers||[]).map(q=>q.name).filter(Boolean),...a.arcs.map(q=>q.layer),...(a.meta.boardLayers||[]),...a.tracks.map(t=>t.layer),...a.pads.map(p=>p.layer),'B.Cu'])];
  const rank=n=>n==='F.Cu'?0:n==='B.Cu'?99:parseInt(n.slice(2),10);
  names.sort((a,b)=>rank(a)-rank(b));
  const t=c.subT&&a.meta.kind==='filter'?c.subT:(c.copperOz||1)*OZ_MM, thickness=c.boardT||1.6;
  const stack=board?.copperLayers||[];
  const layers=names.map((name,i)=>{
    const physical=stack.find(l=>l.name===name);
    const z=physical && Number.isFinite(physical.centerHeightMm)
      ? thickness/2-physical.centerHeightMm : (thickness-t)*(.5-i/(names.length-1));
    return {name,z,t:physical?.thicknessMm||t};
  });
  const layer=name=>layers.find(l=>l.name===name)||layers[0];
  const tracks=[...a.tracks,...a.arcs.map(arc=>({...arc,pts:arcPath(arc)}))];
  const assembly=r.receiver?{x:c.offset,z:c.separation,receiver:geometry(c,{art:r.receiver},board)}:undefined;
  return {version:geometryVersion,assembly,bounds:b,layers,thickness,tracks:tracks.map(q=>({...q,...layer(q.layer)})),
    vias:a.vias,pads:a.pads.map(q=>({...q,...layer(q.layer)})),outline:a.outline};
}

function arcPath({start:a,mid:m,end:b}) {
  const [x,y]=a,u=m[0]-x,v=m[1]-y,p=b[0]-x,q=b[1]-y;
  const det=2*(u*q-v*p);
  if(Math.abs(det)<1e-10)return [a,m,b];
  const cx=x+((u*u+v*v)*q-(p*p+q*q)*v)/det,cy=y+((p*p+q*q)*u-(u*u+v*v)*p)/det;
  const angle=t=>Math.atan2(t[1]-cy,t[0]-cx),r=Math.hypot(x-cx,y-cy),t=angle(a);
  let sweep=angle(b)-t;
  if(sweep*det<0)sweep+=Math.sign(det)*2*Math.PI;
  return Array.from({length:33},(_,i)=>[cx+r*Math.cos(t+sweep*i/32),cy+r*Math.sin(t+sweep*i/32)]);
}

// Triangles carry object space position, lit RGB, trace distance and rotor membership.
export function mesh(g,c,kind) {
  if(g.assembly){
    const {receiver,x,z}=g.assembly,a=mesh({...g,assembly:null},c,'tx'),b=mesh(receiver,c,'rx');
    for(let k=0;k<b.vertices.length;k+=8){b.vertices[k]+=x;b.vertices[k+2]+=z;}
    const vertices=new Float32Array(a.vertices.length+b.vertices.length);
    const first=a.solids*8,second=b.solids*8;
    vertices.set(a.vertices.subarray(0,first));
    vertices.set(b.vertices.subarray(0,second),first);
    vertices.set(a.vertices.subarray(first),first+second);
    vertices.set(b.vertices.subarray(second),a.vertices.length+second);
    const x0=Math.min(g.bounds.x0,x+receiver.bounds.x0),x1=Math.max(g.bounds.x1,x+receiver.bounds.x1);
    return {vertices,solids:a.solids+b.solids,bounds:{cx:(x0+x1)/2,cy:0,w:x1-x0,h:Math.max(g.bounds.h,receiver.bounds.h),cz:z/2,depth:z+g.thickness}};
  }
  const vertices=[],b=g.bounds,cu=[.97,.57,.26],gold=[1,.79,.38],core=[.35,.39,.46];
  const tri=(a,b,c,color,k=1,s=0,rot=0)=>{for(const p of [a,b,c])vertices.push(...p,color[0]*k,color[1]*k,color[2]*k,s,rot);};
  const face=(a,b,c,d,...args)=>{tri(a,b,c,...args);tri(a,c,d,...args);};
  function prism(pts,z,h,color,s=0,rot=0) {
    const top=pts.map(p=>[...p,z+h/2]),bot=pts.map(p=>[...p,z-h/2]);
    for(let i=0;i<pts.length;i++){
      const j=(i+1)%pts.length;
      face(top[i],top[j],bot[j],bot[i],color,.66+.09*Math.cos(i),s,rot);
      if(i>0 && j){tri(top[0],top[i],top[j],color,1,s,rot);tri(bot[0],bot[i],bot[j],color,.86,s,rot);}
    }
  }
  const box=(x,y,w,h,z,d,col)=>prism([[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]],z,d,col);
  const circle=(x,y,r)=>Array.from({length:24},(_,i)=>[x+r*Math.cos(i*Math.PI/12),y+r*Math.sin(i*Math.PI/12)]);
  function barrel(p,diameter){
    const outer=circle(p.x,p.y,diameter/2),hole=circle(p.x,p.y,p.drill/2);
    const a=g.layers[0],b=g.layers.at(-1),hi=a.z+a.t/2+.001,lo=b.z-b.t/2-.001;
    for(let i=0;i<24;i++){
      const j=(i+1)%24;
      face([...hole[i],hi],[...hole[j],hi],[...hole[j],lo],[...hole[i],lo],cu,.5);
      for(const z of [hi,lo])face([...outer[i],z],[...outer[j],z],[...hole[j],z],[...hole[i],z],gold);
    }
  }
  let length=0;
  for(const q of g.tracks)for(let i=1;i<q.pts.length;i++){
    const [x,y]=q.pts[i-1],[u,v]=q.pts[i],l=Math.hypot(u-x,v-y);
    if(!l)continue;
    const dx=(v-y)*q.width/(2*l),dy=(x-u)*q.width/(2*l);
    length+=l;
    prism([[x-dx,y-dy],[x+dx,y+dy],[u+dx,v+dy],[u-dx,v-dy]],q.z,q.t,q.name==='B.Cu'?[.35,.68,.98]:cu,length);
  }
  for(const p of g.pads) {
    if(p.drill)barrel(p,p.w);
    else if(p.shape==='rect')box(p.x,p.y,p.w,p.h,p.z,p.t,p.role==='ground'?[.12,.48,.66]:gold);
    else prism(circle(p.x,p.y,p.w/2),p.z,p.t,gold);
  }
  for(const v of g.vias)barrel(v,v.diameter);
  if(kind==='position'){
    const t=c.angle*Math.PI/180;
    const [x,y]=c.motion==='linear'?[c.position,0]:[c.pitch*Math.cos(t),c.pitch*Math.sin(t)];
    prism(circle(x,y,c.targetRadius),g.thickness/2+c.lift+.1,.2,[.62,.69,.76]);
  }
  if(kind==='transformer' && transformerMode(c).magnetic==='ferrite' && c.corePostW>0) {
    const part=CORE_CATALOG[c.corePreset];
    const h=part?.windowHeight||c.coreWindowHeight||g.thickness+3,gap=Math.min(h,c.coreGap||0);
    const back=part?(part.height-h)/2:1.2;
    if(part)for(const side of [-1,1])box(side*(part.innerLegSpan+part.outerLegW)/2,0,part.outerLegW,part.depth,0,h,core);
    for(const side of [-1,1]){
      const z=side*(h+gap)/4;
      if(c.coreShape==='round')prism(circle(0,0,c.corePostW/2),z,(h-gap)/2,core);
      else box(0,0,c.corePostW,c.corePostH,z,(h-gap)/2,core);
      box(0,0,part?.width||b.w*.95,part?.depth||c.corePostH,side*(h+back)/2,back,core);
    }
  }
  if(kind==='motor'&&['rotary','dual-rotor'].includes(c.motorFamily)){
    const n=Math.min(160,2*c.polePairs),radius=Math.min(b.w,b.h)*.37;
    for(const side of (c.motorFamily==='dual-rotor'?[1,-1]:[1]))
      for(let i=0;i<n;i++){
        const t=2*Math.PI*i/n;
        prism(circle(radius*Math.cos(t),radius*Math.sin(t),Math.min(.17*radius,2.3*radius/n)),
          side*(g.thickness/2+radius*.22),radius*.1,(i%2?1:-1)===side?[.91,.32,.29]:[.18,.49,.91],0,1);
      }
  }
  const solids=vertices.length/8;
  box(b.cx,b.cy,b.w+2,b.h+2,0,Math.max(.001,g.thickness-g.layers[0].t-g.layers.at(-1).t),[.12,.56,.48]);
  return {vertices:new Float32Array(vertices),solids};
}

export function surface(kind,c,r,g,mode,settings) {
  if(mode==='thermal'){
    if(!['inductor','heater','wireless'].includes(kind))throw new Error('Thermal view supports heaters, inductors and the wireless transmitter.');
    const loss=lossMap(kind==='wireless'?{...r,analysis:{...r.analysis,Ploss:r.analysis.Rac*r.link.i**2}}:r);
    const plate=plateRise(loss,{thicknessMm:g.thickness,conductivity:settings.k,cooling:settings.h});
    return {values:plate.riseK,n:loss.n,peak:plate.maxRiseK,units:'K rise',side:loss.stepMm*loss.n,lines:[]};
  }
  if(!['wireless','inductor','heater'].includes(kind))throw new Error('Use a single current path for the field view. Multiphase motor studies are in Design tools.');
  const paths=kind==='heater'?g.tracks.map(t=>t.pts.map(p=>[...p,t.z])):windingPolys(kind==='wireless'?{...c,connection:'series'}:c,r.coil);
  const F=toFilaments(paths,.35,1700),n=51,b=g.bounds,side=Math.max(b.w,b.h)*1.35;
  const I=kind==='heater'?c.drive/r.analysis.Rdc:kind==='wireless'?r.link.i:c.current/(c.connection==='parallel'?c.layers:1);
  const z=Math.max(...paths.flatMap(p=>p.map(v=>v[2])))+settings.height;
  const field=(x,y)=>fieldAt(F,[x,y,z],I),values=[],lines=[];
  for(let y=0;y<n;y++)for(let x=0;x<n;x++)
    values.push(field(b.cx+((x+.5)/n-.5)*side,b.cy+(.5-(y+.5)/n)*side)[2]*1e6);
  // Streamlines of the in-plane projection, separate from the signed Bz color.
  for(let i=0;i<16;i++){
    let x=.33*Math.cos(i*Math.PI/8),y=.33*Math.sin(i*Math.PI/8);
    const line=[];
    for(let j=0;j<28;j++){
      const [u,v]=field(b.cx+x*side,b.cy+y*side),m=Math.hypot(u,v);
      if(m<1e-13 || Math.max(Math.abs(x),Math.abs(y))>.5)break;
      line.push([x+.5,.5-y]);x+=.011*u/m;y+=.011*v/m;
    }
    lines.push(line);
  }
  return {values,n,units:'µT · Bz',peak:Math.max(...values.map(Math.abs)),side,lines};
}
