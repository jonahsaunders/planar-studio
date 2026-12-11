import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { compute, defaults } from '../web/js/ws/inductor.js';
import { impedanceResiduals, lossMap, modelEvidence } from '../web/js/engine/evidence.js';
import { parseMeasurement } from '../web/js/engine/measurements.js';

const read = path => readFileSync(new URL('../examples/measured-inductor/'+path,import.meta.url),'utf8');
const cfg={...defaults(),...JSON.parse(read('design.json')).config};
const r=compute(cfg,{});
const rows=impedanceResiduals(cfg,r.analysis,parseMeasurement(read('impedance.csv')));
assert.equal(rows.length,5);
assert.ok(Math.abs(rows[0].modelResistanceOhm-0.3262)<0.0001);
assert.ok(Math.abs(rows[0].modelReactanceOhm-8.3959)<0.0001);
assert.ok(rows[0].errorPhaseDeg>0 && rows[0].errorPhaseDeg<2);
assert.ok(modelEvidence('inductor',cfg,r).join('').includes('Numerical'));
for (const layers of [1,2,4]) {
  const solution=compute({...defaults(),layers},{});
  const grid=lossMap(solution);
  assert.ok(Math.abs(grid.watts.reduce((a,b)=>a+b)-solution.analysis.Ploss)<1e-10);
  assert.ok(grid.maxCellWatts>0 && grid.watts.every(n=>n>=0));
}
console.log('Complex impedance and loss conservation passed.');
