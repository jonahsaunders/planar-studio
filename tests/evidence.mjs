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

import { plateRise } from '../web/js/engine/thermal.js';
const conditions={thicknessMm:1,conductivity:5,cooling:20};
const uniform=plateRise({n:8,stepMm:10,watts:Array(64).fill(.01)},conditions);
assert.ok(uniform.riseK.every(v=>Math.abs(v-5)<1e-9));
const watts=Array(25).fill(0);
watts[12]=1;
const hot=plateRise({n:5,stepMm:10,watts},conditions);
assert.ok(Math.abs(hot.removedW-1)<1e-10);
assert.ok(hot.riseK[12]>hot.riseK[13] && hot.riseK[13]>hot.riseK[14]);
for (let i=0;i<25;i++) {
  const neighbors=[i<20?i+5:-1,i>=5?i-5:-1,i%5<4?i+1:-1,i%5?i-1:-1].filter(v=>v>=0);
  const net=.002*hot.riseK[i]+.005*neighbors.reduce((s,j)=>s+hot.riseK[i]-hot.riseK[j],0);
  assert.ok(Math.abs(net-watts[i])<1e-10);
}
assert.throws(()=>plateRise({n:5,stepMm:10,watts},{...conditions,cooling:0}));
console.log('Thermal grid uniform field, energy balance and individual cell equations passed.');
