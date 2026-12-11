import {mkdirSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {benchmarkCoils} from '../../web/js/engine/published.js';
import {compute,defaults} from '../../web/js/ws/inductor.js';
import {holdout} from './holdout.mjs';
const benchmark=benchmarkCoils(), independent=holdout();
console.log('Independent four-layer validation',independent.uH,independent.delta,independent.turns,independent.routing);
assert.equal(benchmark.rows.length,21);
assert.equal(benchmark.n,18);
assert.ok(benchmark.median < 14.5 && benchmark.maximum < 20.5 && Math.abs(benchmark.bias)<16);
assert.equal(independent.turns,26);
assert.equal(independent.routing,null);
assert.ok(Math.abs(independent.delta)<5);
console.log('Published oval comparison',JSON.stringify({n:benchmark.n,median:benchmark.median,maximum:benchmark.maximum,bias:benchmark.bias,vsQ3D:benchmark.medianVsQ3D}));
const planned=[];
for(const layers of [1,2,4,6])for(const shape of ['circle','polygon'])for(const copperOz of [1,2]){
  const geometry={layers,shape,sides:4,copperOz,turns:5,traceW:.35,traceS:.35,dOuter:32,freq:1e6,connection:'series'};
  const c={...defaults(),...geometry},r=compute(c,{}),a=r.analysis;
  const predicted={uH:a.L*1e6,Rdc:a.Rdc,Rac:a.Rac,Q:a.Q,MHz:a.srf/1e6};
  assert.ok(Object.values(predicted).every(v=>Number.isFinite(v)&&v>0));
  planned.push({id:[shape,layers,copperOz].join('-'),geometry:c,predicted,measured:null,
    routing:r.art.meta.routingError||null,status:'Prediction only. Verify routing before ordering.'});
}
mkdirSync('dist',{recursive:true});
writeFileSync('dist/validation.json',JSON.stringify({schema:2,benchmark,independent,planned},null,2));
