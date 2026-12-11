import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { characterize, summarize } from '../examples/validation/coiltile.mjs';
import { defaults, compute } from '../web/js/ws/inductor.js';
import { COUPON_BOARD_SHA } from '../web/js/engine/measurement-records.js';
import { impedanceResiduals } from '../web/js/engine/evidence.js';
import { parseMeasurement } from '../web/js/engine/measurements.js';
const read=path=>readFileSync(new URL('../examples/'+path,import.meta.url),'utf8');
const {records}=JSON.parse(read('validation/records.json'));
for (const record of records) {
  if (record.status==='published') {
    const cfg={...defaults(),...record.geometry};
    const r=compute(cfg,{});
    if (record.id==='TxB') {
      const data=parseMeasurement(read('measured-inductor/impedance.csv'));
      const rows=impedanceResiduals(cfg,r.analysis,data);
      assert.equal(rows.length,record.impedance.length);
      rows.forEach((row,i)=>{
        for(const [key,value] of Object.entries(row))
          assert.equal(+value.toPrecision(7),record.impedance[i][key],key+' row '+i);
      });
    }
    assert.equal(record.generatedTurns,r.coil.spiral.turnsUsed);
    assert.equal(record.predictedMHz,Number((r.analysis.srf/1e6).toFixed(4)));
    assert.equal(record.errorPercent,Number((100*(r.analysis.srf/1e6/record.measuredMHz-1)).toFixed(2)));
  } else if (record.id.startsWith('coupon-')) assert.equal(record.boardSHA256,COUPON_BOARD_SHA);
}
const demo=read('coil-tile/evidence/software-demo.csv');
const header=demo.split(/\r?\n/)[0];
// Synthetic parser fixtures exist only in memory.
function fixture(delta){
  return [header,...Array.from({length:80},(_,i)=>{
    const count=24000000+(i%4===2?delta:0);
    return [1+Math.floor(i/4),'hardware',i%4,count,count*43e6/2**28,'',0,0,5].join(',');
  })].join('\n');
}
const out=characterize(fixture(0),fixture(120000),2);
assert.ok(Math.abs(out.deltaPercent[2]-.5)<1e-8);
assert.deepEqual(out.relativeResponse,[0,0,1,0]);
assert.throws(()=>summarize(fixture(0).replace('hardware','SIMULATION')),/Simulation/);
assert.throws(()=>summarize(demo));
assert.throws(()=>summarize(fixture(0).replace(',,0,0,',',,1,0,')),/sensor error/);
assert.throws(()=>characterize(fixture(0),fixture(120000).replaceAll(',0,0,5',',0,0,6'),2),/drive settings/);
assert.throws(()=>summarize(fixture(0).replace('hardware,1','hardware,2')),/ordered/);
console.log('Measurement catalog, simulation rejection and four-channel bench analysis passed.');
