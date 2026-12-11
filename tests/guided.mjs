import assert from 'node:assert/strict';
import { guidedSearch, requirements } from '../web/js/engine/guided.js';
import { fabricationTemplates, validateFabrication } from '../web/js/engine/fabrication.js';
for (const t of fabricationTemplates) assert.equal(validateFabrication(t).stack.length, t.layers);
for (const [kind,family] of [['inductor'],['filter'],['filter','hairpin'],['motor'],['transformer'],['antenna'],['antenna','nfc']]) {
  const ws = await import('../web/js/ws/'+kind+'.js');
  const cfg = ws.defaults();
  if (family) { cfg.family=family; ws.reconcile(cfg,'family',family); }
  const before=JSON.stringify(cfg);
  const settings=Object.fromEntries(requirements(kind,cfg).map(([key,,value])=>[key,value]));
  const result=guidedSearch(kind,cfg,settings);
  assert.ok(result.candidates.length,result.rejected.join(' '));
  assert.ok(result.candidates[0].pareto);
  for (const item of result.candidates) {
    assert.ok(item.width<=settings.limit && item.height<=settings.limit);
    const regenerated=ws.compute({...cfg,...item.patch},{});
    assert.ok(!regenerated.art.meta.routingError);
  }
  assert.equal(JSON.stringify(cfg),before);
  assert.throws(()=>guidedSearch(kind,cfg,{...settings,limit:-1}),/positive/);
  console.log(kind, family||'', result.candidates.length, 'candidates');
}
