import assert from 'node:assert/strict';
import {instruments as all,registerWorkspace} from '../web/js/ws/instruments.js';
import {matchDimension} from '../web/js/engine/instruments.js';
import {geometry,mesh,surface} from '../web/js/engine/scene.js';
import {exportKicadPcb} from '../web/js/engine/exporters.js';
assert.throws(()=>registerWorkspace(all,all.heater));
for(const [id,w] of Object.entries(all)){
  const c=w.defaults(),r=w.compute(c),g=geometry(c,r);
  assert.ok(g.tracks.length);
  assert.ok(mesh(g,c,id).vertices.every(Number.isFinite));
  assert.match(exportKicadPcb(r.art),/\(segment/);
  assert.throws(()=>w.compute({...c,traceW:0}));
  if(id==='heater'||id==='wireless'){
    const result=surface(id,c,r,g,'thermal',{k:5,h:20});
    assert.ok(result.peak>0);
    assert.ok(surface(id,c,r,g,'fields',{height:2}).values.every(Number.isFinite));
  }
  if(id==='wireless'){
    assert.ok(r.link.p>0&&r.link.eff<100&&r.receiver.tracks.length);
    assert.equal(mesh(g,c,id).bounds.depth,c.separation+c.boardT);
    assert.equal(g.assembly.receiver.tracks.length,r.receiver.tracks.length+r.receiver.arcs.length);
  }
  if(id==='heater')assert.ok(Math.abs(w.compute({...c,...matchDimension(id,c)}).analysis.Rdc-c.targetR)<1e-8);
  if(id==='current')assert.equal(w.compute({...c,pickup:'differential'}).art.vias.length,2*r.art.vias.length);
  if(id==='position')assert.equal(w.compute({...c,motion:'linear'}).art.pads.length,8);
  if(id==='transmission')for(const line of ['microstrip','pair','stripline','cpw']){
    const x={...c,line,impedance:line==='pair'?100:50};
    const n=w.compute({...x,...matchDimension(id,x)});
    assert.ok(Math.abs(n.metrics[0][1]-x.impedance)<1e-6);
  }
}
console.log('Instrument geometries, exports, meshes, matching, thermal and magnetic maps passed.');
