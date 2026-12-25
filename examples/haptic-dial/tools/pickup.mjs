// Overlay the real rotary workspace artwork on the stator. No PCB edits.
import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {instruments} from '../../../web/js/ws/instruments.js';
import {positionPickup} from '../../../web/js/engine/instruments.js';
const pcb=readFileSync('stator/Stator.kicad_pcb','utf8');
const cfg=instruments.position.defaults(), origin=[0,0];
const bore=12, rotor=29;
const xy=(x,y)=>[x-100,100-y];
const traces=[], disks=[];
for(const [,x,y,u,v,w] of pcb.matchAll(/\(segment\s+\(start (\S+) (\S+)\)\s+\(end (\S+) (\S+)\)\s+\(width (\S+)\)\s+\(layer "F.Cu"\)\s+\(net "\/WINDING"\)/g)){
  traces.push([xy(x,y),xy(u,v),w/2]);
}
for(const [,x,y,d] of pcb.matchAll(/\(via\s+\(at (\S+) (\S+)\)\s+\(size (\S+)\)\s+\(drill .*\)\s+\(layers .*\)\s+\(net "\/WINDING"\)/g)){
  disks.push([xy(x,y),d/2]);
}
for(const p of JSON.parse(readFileSync('build/checked.json')).pads){
  if(p.role==='phase-terminal')disks.push([[p.x,p.y],p.w/2]);
}
assert.equal(traces.length,JSON.parse(readFileSync('review/gerbers.json')).Stator['F.Cu']);
assert.equal(disks.length,99);
function pointGap([x,y],[a,b],[c,d]){
  const u=c-a,v=d-b, t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v)));
  return Math.hypot(x-a-t*u,y-b-t*v);
}
const sign=([a,b],[c,d],[x,y])=>(c-a)*(y-b)-(d-b)*(x-a);
function gap(a,b,c,d){
  if(sign(a,b,c)*sign(a,b,d)<0 && sign(c,d,a)*sign(c,d,b)<0)return 0;
  return Math.min(pointGap(a,c,d),pointGap(b,c,d),pointGap(c,a,b),pointGap(d,a,b));
}
const round=v=>+v.toFixed(6);
const fmt=p=>p.map(v=>v.toFixed(3)).join(',');
const path=(a,b,w)=>'<path d="M'+fmt(a)+'L'+fmt(b)+'" stroke-width="'+w+'"/>';
const ring=(r,style)=>'<circle r="'+r+'" '+style+'/>';
const artwork=traces.map(([a,b,r])=>path(a,b,r*2)).join('')+
  disks.map(([[x,y],r])=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#7994a9" stroke="none"/>').join('');
const panels=[];
function measure(settings,offset,heading,rotation=0){
  const {art,chart}=positionPickup(settings);
  const mag=chart.series[0].values.map((v,i)=>Math.hypot(v,chart.series[1].values[i]));
  let clearance=Infinity,near=Infinity,far=0,segments=0,touch=0,loops=0,lines='';
  for(const t of art.tracks){
    let collision=false;
    const theta=rotation*Math.PI/180, cs=Math.cos(theta), sn=Math.sin(theta);
    const pts=t.pts.map(([x,y])=>[x*cs-y*sn,x*sn+y*cs]);
    for(let k=1;k<pts.length;k++){
      const a=pts[k-1],b=pts[k],r=t.width/2;
      near=Math.min(near,pointGap(origin,a,b)-r);
      far=Math.max(far,Math.hypot(...a)+r,Math.hypot(...b)+r);
      let margin=Infinity;
      for(const [c,d,s] of traces)margin=Math.min(margin,gap(a,b,c,d)-r-s);
      for(const [p,s] of disks)margin=Math.min(margin,pointGap(p,a,b)-r-s);
      clearance=Math.min(clearance,margin);
      const hit=margin<=0;
      segments++;
      if(hit){touch++;collision=true;}
      lines+='<g stroke="'+(hit?'#ff8364':'#54dfcc')+'">'+path(a,b,t.width)+'</g>';
    }
    if(collision)loops++;
  }
  panels.push('<g transform="translate('+offset+' 68)"><text y="-53" font-size="4.3" font-weight="bold">'+heading+'</text>'+
    '<text y="-46.8" font-size="3.2" fill="#abc3d9">'+settings.pitch+' mm radius   ·   '+rotation+'° offset</text>'+
    '<g transform="scale(1,-1)" fill="none" stroke-linecap="round">'+
    ring(bore,'fill="#070e17" stroke="#b0c2d6" stroke-width=".25"')+
    '<g stroke="#7994a9">'+artwork+'</g>'+ring(rotor,'stroke="#f5ca76" stroke-width=".3" stroke-dasharray="1.2 1"')+
    lines+'</g><text y="52" font-weight="bold" font-size="3.6">'+loops+' of 4 loops intersect motor copper</text></g>');
  return {center_radius_mm:settings.pitch,rotation_deg:rotation,
    winding_clearance_mm:round(Math.max(0,clearance)),radial_extent_mm:[round(near),round(far)],
    clearance_to_bore_mm:round(near-bore),target_outer_radius_mm:settings.pitch+settings.targetRadius,
    loops_touching_motor:loops,segments_touching_motor:touch,total_pickup_segments:segments,
    normalized_magnitude_halfway_between_loops:round(mag[15]/Math.max(...mag))};
}
const results={scope:'Front winding tracks, phase feeds, winding vias and test pads only. No design-rule margins or component clearances. The workspace response is a spatial approximation, without noise or electromagnetic modelling.',
  bore_radius_mm:bore,rotor_radius_mm:rotor,settings:cfg,
  standard:measure(cfg,55,'Standard rotary pickup'),
  outboard:measure({...cfg,pitch:36},161,'Outboard trial'),
  rotated:measure({...cfg,pitch:37},267,'Rotated trial',60)};
console.log(results);
writeFileSync('review/pickup.json',JSON.stringify(results,null,2)+'\n');
writeFileSync('review/pickup.svg','<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 322 139" width="1932" height="834">'+
  '<rect width="322" height="139" fill="#101e2d"/><g text-anchor="middle" font-family="DejaVu Sans,sans-serif" fill="#edf6ff">'+panels.join('')+
  '<g font-size="3.4" font-weight="bold"><text x="45" y="132" fill="#9ab2c7">Front winding</text><text x="118" y="132" fill="#f5ca76">Rotor edge</text><text x="190" y="132" fill="#54dfcc">Pickup loop</text><text x="266" y="132" fill="#ff8364">Overlapping segments</text></g></g></svg>\n');
