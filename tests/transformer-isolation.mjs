import assert from 'node:assert/strict';
import {defaults,compute} from '../web/js/ws/transformer.js';
import {corePresetPatch} from '../web/js/engine/transformer-cores.js';
// ELP 43 core, 6:32, both windings leaving at opposite ends with a requested spacing between them.
const cfg={...defaults(),...corePresetPatch('eilp43'),primaryTurns:3,secondaryTurns:8,stackPlan:'P,S,S,S,S,P',
  copperLayers:'F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu',layerPositions:'0,.27,.69,.88,1.30,1.57',boardT:1.64,copperOz:2,
  dOuter:29.7,traceS:.3,viaPad:1,viaDrill:.5,coreClearance:.3,windingIsolation:3.7,operatingLinked:false,
  windingOptions:{P:{width:3.4,connection:'series'},S:{width:1,connection:'series'}}};
const r=compute(cfg);
assert.deepEqual(r.windings.map(w=>w.turns),[6,32]);
assert.ok(r.isolation>=3.7-1e-6,'measured spacing must meet the request');
assert.ok(r.assembly.fits);
// A film on every mating face adds a series gap on top of the ungapped core.
const film=compute({...cfg,coreGap:.1,coreGapTreatment:'film'});
assert.ok(film.core.AL<r.core.AL*.4&&film.core.AL>1.5e-6);
const expected=1/(1/r.core.AL+.1e-3/(4e-7*Math.PI*225e-6));
assert.ok(Math.abs(film.core.AL-expected)/expected<.02,'film gap follows the series reluctance');
// Same-winding copper keeps its own spacing on every layer, checked segment by segment.
const seg=(a,b,p)=>{const dx=b[0]-a[0],dy=b[1]-a[1],l=dx*dx+dy*dy,t=l?Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/l)):0;return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy);};
for(const t of r.art.tracks){
  const s=[0];for(let i=1;i<t.pts.length;i++)s.push(s[i-1]+Math.hypot(t.pts[i][0]-t.pts[i-1][0],t.pts[i][1]-t.pts[i-1][1]));
  let gap=Infinity;
  for(let i=0;i<t.pts.length;i+=3)for(let j=1;j<t.pts.length;j++)if(Math.min(Math.abs(s[i]-s[j]),Math.abs(s[i]-s[j-1]))>4*t.width+6)gap=Math.min(gap,seg(t.pts[j-1],t.pts[j],t.pts[i])-t.width);
  assert.ok(gap>=cfg.traceS-.01,`${t.layer} turn-to-turn gap ${gap.toFixed(3)} mm`);
}
// High-voltage secondary vias keep their own distance from the ferrite.
const far=compute({...cfg,viaCoreSpacing:2.6}),slot=28.5/2+.3;
const inner=far.art.vias.filter(v=>v.net.endsWith('SEC')&&Math.abs(v.y)<25);
assert.equal(inner.length,2);inner.forEach(v=>assert.ok(Math.abs(v.y)-.5-slot>=2.6-1e-6,'via to core slot'));
assert.ok(far.isolation>=3.7-1e-6);
assert.throws(()=>compute({...cfg,windingIsolation:6}),/spacing|intersects|isolation/i);
assert.throws(()=>compute({...cfg,windingOptions:{P:{width:3.4,connection:'parallel'},S:{width:1,connection:'series'}}}),/series/);
console.log(`ELP 43 film gap, 6:32 series windings, ${r.isolation.toFixed(2)} mm winding spacing and turn gaps passed.`);
