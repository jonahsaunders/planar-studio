import assert from 'node:assert/strict';
import { starterProjects } from '../web/js/engine/starter-projects.js';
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
    if (kind==='filter') {
      const {edges3,cutoff,worstReturnLoss}=regenerated.response.metrics;
      const error=family==='hairpin'
        ? Math.max(Math.abs(edges3[0]-settings.f1), Math.abs(edges3[1]-settings.f2))/(settings.f2-settings.f1)
        : Math.abs(cutoff/settings.fc-1);
      assert.ok(Math.abs(item.error-error)<1e-9);
      assert.equal(item.returnLoss,worstReturnLoss);
    }
  }
  assert.equal(JSON.stringify(cfg),before);
  assert.throws(()=>guidedSearch(kind,cfg,{...settings,limit:-1}),/positive/);
  console.log(kind, family||'', result.candidates.length, 'candidates');
}

for (const {kind,name,setup} of starterProjects) {
  const ws=await import('../web/js/ws/'+kind+'.js');
  const config={...setup(ws.defaults()),starterProject:kind};
  const settings=Object.fromEntries(requirements(kind,config).map(([key,,value])=>[key,value]));
  const result=guidedSearch(kind,config,settings);
  assert.ok(result.candidates.length,name+': '+result.rejected.join(' '));
  if(kind==='filter') assert.ok(result.candidates[0].error<.1);
}
