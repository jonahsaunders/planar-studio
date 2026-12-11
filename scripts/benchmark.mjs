import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {reference,compile,comparePerformance} from '../web/js/engine/acceleration.js';
import {toFilaments} from '../web/js/engine/coil.js';
mkdirSync('dist',{recursive:true});
execFileSync('rustc',['--edition=2021','--crate-type=cdylib','--target=wasm32-unknown-unknown',
  '-C','opt-level=3','-C','panic=abort','-C','strip=symbols','accelerator/filaments.rs','-o','dist/filaments.wasm'],{stdio:'inherit'});
const fast=compile(readFileSync('dist/filaments.wasm'));
const coil=(n,z)=>toFilaments([Array.from({length:2001},(_,i)=>{
  const r=10-i*.002,theta=i*Math.PI/125;
  return [r*Math.cos(theta),r*Math.sin(theta),z];
})],.01,n);
const report=[];
for(const n of [400,1200,2400]){
  const a=coil(n,0),b=coil(n/2,1.6);
  for(const other of [null,b]){
    const expected=reference(a,other,1e-10),actual=fast(a,other,1e-10);
    assert.ok(Math.abs(expected-actual)<=Math.abs(expected)*1e-12);
  }
  report.push({segments:a.n,...comparePerformance(fast,a)});
}
console.table(report);
writeFileSync('dist/performance.json',JSON.stringify({runtime:process.version,platform:process.platform,report},null,2));
