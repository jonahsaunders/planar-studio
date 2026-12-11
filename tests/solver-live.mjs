// Run the same FDTD model and result parser used by the application.
import {compute,defaults} from '../web/js/ws/antenna.js';
import {solverPayload,parseResult} from '../web/js/engine/analysis-results.js';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import assert from 'node:assert/strict';
const c={...defaults(),family:'patch',freq:2.45e9};
const dir='dist/fdtd/';
mkdirSync(dir,{recursive:true});
const payload=solverPayload('openEMS',c,compute(c,{}),18000);
if(process.argv.includes('--prepare')){
  writeFileSync(dir+'model.json',JSON.stringify(payload));
}else{
  const data=parseResult('openEMS',readFileSync(dir+'output/s11.csv','utf8'));
  assert.equal(data.rows.length,401);
  assert.ok(data.rows.every(p=>Number.isFinite(p.s11db) && p.s11db<0.5));
  const delta=data.minimum.f/c.freq-1;
  console.log({minimum:data.minimum,delta});
  // Broad sanity bound on an idealized launch. The dip need not be a good match.
  assert.ok(Math.abs(delta)<.25 && data.minimum.s11db < -1);
  writeFileSync(dir+'benchmark.json',JSON.stringify({payload,minimum:data.minimum,delta},null,2));
}
