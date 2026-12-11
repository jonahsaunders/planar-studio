import {parseBoard} from './boardcheck.js';

// A parametric pull is intentionally limited to geometry that can be
// represented exactly. Coordinates here are KiCad mm, positive Y down.
export function pullTracks(snapshot,payload){
  const owned=new Set(snapshot.excludedIds);
  const visible=parseBoard(snapshot.text).copper.filter(p=>owned.has(p.id));
  const live=visible.filter(p=>p.kind==='segment').map(p=>({
    a:[p.pts[0][0],-p.pts[0][1]],b:[p.pts[1][0],-p.pts[1][1]],layer:p.layer,width:p.width
  }));
  const base=[];
  for(const {pts,width,layer} of payload.tracks)for(let i=1;i<pts.length;i++)
    if(Math.hypot(pts[i-1][0]-pts[i][0],pts[i-1][1]-pts[i][1])>=1e-7)
      base.push({a:pts[i-1],b:pts[i],width,layer});
  if(!base.length||base.length!==live.length||snapshot.previousPlacement?.missingCount)
    throw Error('Track count changed. Keep the manual routing in KiCad and open a separate design copy.');
  const center=rows=>[0,1].map(k=>rows.reduce((s,p)=>s+p.a[k]+p.b[k],0)/(2*rows.length));
  const from=center(base),to=center(live),origin=to.map((x,i)=>+(x-from[i]).toFixed(6));
  const width=live[0].width,uniform=live.every(q=>q.width===width)&&base.every(q=>q.width===base[0].width);
  const normalize=(rows,offset)=>rows.map(q=>{
    const ends=[q.a,q.b].map(p=>p.map((v,k)=>+(v-offset[k]).toFixed(6)))
      .sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
    return {key:q.layer+' '+ends.flat().join(' '),width:q.width};
  }).sort((a,b)=>a.key.localeCompare(b.key));
  const expected=normalize(base,[0,0]),found=normalize(live,origin);
  if(expected.some((q,i)=>q.key!==found[i].key||!uniform&&Math.abs(q.width-found[i].width)>1e-6))
    throw Error('Some tracks were rerouted. Keep those changes in KiCad and open a separate copy.');
  return {origin,segments:base.length,traceW:uniform&&Math.abs(base[0].width-width)>1e-6?width:null};
}
