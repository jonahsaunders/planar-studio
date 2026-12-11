import {mkdirSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {benchmarkCoils} from '../../web/js/engine/published.js';
import {compute,defaults} from '../../web/js/ws/inductor.js';
const benchmark=benchmarkCoils();
assert.equal(benchmark.rows.length,21);
assert.ok(benchmark.n>=15&&Number.isFinite(benchmark.maximum));
console.log('Published oval comparison',JSON.stringify({n:benchmark.n,median:benchmark.median,maximum:benchmark.maximum}));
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
writeFileSync('dist/validation.json',JSON.stringify({schema:1,benchmark,planned},null,2));
