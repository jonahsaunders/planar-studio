import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {basket,query} from './availability.mjs';
import {parseBom} from './partfinder/bom.js';

test('exact five-board demand, no example substitutes or unapproved positions',()=>{
  const p=basket();
  assert.equal(p.reduce((n,r)=>n+r.qty*5,0),1590);
  assert.ok(!p.some(x=>x.mpn==='ES2J'));
  assert.equal(p.find(r=>r.mpn==='RL-1256-6-2200').qty,1);
  assert.equal(p.find(r=>r.mpn==='B66297G0000X187').qty,4);
  assert.throws(()=>parseBom('MPN,LCSC\nX,C1\nY,C1'),/Conflicting/);
});

test('a different suffix fails, unknown and short remain distinct, and reports retain HOLD',async()=>{
  const out=mkdtempSync(join(tmpdir(),'r4-test-'));
  try {
    const fake={jlcpcb:{via:'test',lookup: async q=>({offers:[
      {mpn:q==='A'?'A-OTHER':q,stock:q==='B'?4:10,sku:'C91'}]})}};
    const status=await query(parseBom('MPN,Qty\nA,1\nB,1\nC,1'),fake,out);
    const report=JSON.parse(readFileSync(join(out,'report.json'),'utf8'));
    assert.deepEqual(report.lines.map(r=>r.status),['unknown','short','ready']);
    assert.equal(report.release,'HOLD');
    assert.notEqual(status,0);
    assert.match(readFileSync(join(out,'index.html'),'utf8'),/ENGINEERING HOLD/);
  } finally {
    rmSync(out,{recursive:true,force:true});
  }
});
