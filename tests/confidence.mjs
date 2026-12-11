import {guidedSearch} from '../web/js/engine/guided.js';
import {prototypeFit} from '../web/js/engine/prototype.js';
import {readNanoVNA,decodeSweep} from '../web/js/engine/nanovna.js';
import {parseMeasurement} from '../web/js/engine/measurements.js';
import {pullTracks} from '../web/js/engine/sync.js';
import assert from 'node:assert/strict';
import {defaults,compute} from '../web/js/ws/inductor.js';
import {responseOf,toleranceStudy} from '../web/js/engine/studies.js';
import {planes} from '../web/js/engine/stack.js';
import {unitCost,processVariation} from '../web/js/engine/limits.js';
import {compensate} from '../web/js/engine/fixture.js';
import {geometry} from '../web/js/engine/scene.js';
import {fastHenry} from '../web/js/engine/simulation.js';
import {portableConfig} from '../web/js/engine/design-file.js';

const c={...defaults(),layers:4,turns:5};
const targets={target:5,current:1,freq:1e5,limit:40};
for(const [options,error] of [[{minYield:101},/100%/],[{maxRise:-1},/nonnegative/],[{srfMargin:.5},/ratio/]])
  assert.throws(()=>guidedSearch('inductor',c,targets,{},undefined,options),error);
const custom={tools:{tolerance:{samples:100,seed:123,correlation:.5,etch:0,copper:3}},
  fabricationProfile:{etch:.15,thickness:7,copper:8}};
assert.deepEqual(processVariation(custom),{samples:100,seed:123,correlation:.5,
  ranges:{etch:0,thickness:7,copper:3,er:5}});
const names=['F.Cu','In1.Cu','In2.Cu','B.Cu'];
function solve(depth,inner=.035){
  const board={copperLayers:[.0175,depth,1.6-depth,1.5825].map((centerHeightMm,i)=>({
    name:names[i],centerHeightMm,thicknessMm:i===1||i===2?inner:.035
  }))};
  const r=compute(c,{board});
  const g=geometry(c,r,board);
  assert.deepEqual(g.layers.map(l=>l.z),r.coil.layers.map(l=>l.z));
  assert.equal(compute(portableConfig('inductor',c,board),{}).analysis.L,r.analysis.L);
  return r;
}
const a=solve(.15),b=solve(.55),d=solve(.55,.018);
for(const k of ['L','Q','Cinter','srf'])assert.notEqual(a.analysis[k],b.analysis[k],k);
assert.ok(a.analysis.Cinter>b.analysis.Cinter);
assert.ok(d.analysis.Rdc>b.analysis.Rdc);
assert.match(fastHenry(c,d),/h=0\.018\b/);
assert.throws(()=>solve(.04),/overlap/);
assert.ok(planes(c,names,.035).every(p=>!p.physical));
const coil=defaults();
coil.freq=responseOf('inductor',coil).analysis.srf/3.01;
const options={samples:50,seed:42,targetL:responseOf('inductor',coil).analysis.L,errorPct:5,minQ:1,
  ranges:{etch:.025,thickness:5,copper:10,er:5}};
const report=toleranceStudy('inductor',coil,options);
assert.equal(report.invalid,0);
assert.ok(report.failures['Resonance margin']>0);
assert.equal(report.passed+report.failures['Resonance margin'],50);
assert.equal(toleranceStudy('inductor',coil,{...options,limit:1,maxCost:.0001,maxRise:.001}).passed,0);
assert.equal(unitCost(100,3,4,{batch:5,setup:10,viaRate:1,areaRate:2,layerRate:.5}),8);
const standard=r=>({name:'std',rows:[{f:100,zRe:r,zIm:0}]});
assert.ok(Math.abs(compensate(standard(6),standard(11),standard(1)).rows[0].Z-10)<1e-12);
assert.throws(()=>compensate(standard(6),standard(1),standard(1)),/Singular/);
console.log('Stack, losses, fixture and cost checks passed. Borderline coil',report.passed,'of 50 pass',report.failures);
const snapshot={excludedIds:['track'],text:'(kicad_pcb (segment (start 11 18) (end 10 20) (layer "F.Cu") (width 0.3) (uuid track)))'};
const payload={tracks:[{layer:'F.Cu',width:.2,pts:[[0,0],[1,-2]]}]};
assert.deepEqual(pullTracks(snapshot,payload),{origin:[10,20],segments:1,traceW:.3});
assert.throws(()=>pullTracks({...snapshot,text:snapshot.text.replace('18','17')},payload),/rerouted/);
const responses={'frequencies':'1000\r\n2000','data 0':'0 0\r\n0.1 0','data 1':'0.5 0\r\n0.8 0'};
let stream,closed=false;
const port={open:async()=>{},close:async()=>{closed=true;},
  readable:new ReadableStream({start(c){stream=c;}}),
  writable:new WritableStream({write(bytes){
    const name=new TextDecoder().decode(bytes).trim();
    for(const part of [name+'\r\n',responses[name]+'\r\nch','> '])stream.enqueue(new TextEncoder().encode(part));
  }})};
const capture=await readNanoVNA(port,true);
assert.ok(closed);
assert.ok(Math.abs(parseMeasurement(capture).rows[0].s21db+6.0206)<1e-4);
assert.equal(parseMeasurement(decodeSweep(responses.frequencies,responses['data 0']),'capture.s1p').rows[0].Z,50);
assert.throws(()=>decodeSweep('1\n2','0 0'),/Incomplete/);
const measured=Array.from({length:16},(_,i)=>{
  const f=1e4*(1+i),w=2*Math.PI*f,x=1.1e-6*w,r=1.25,b=w*1e-12,d=(1-b*x)**2+(b*r)**2;
  return {f,zRe:r/d,zIm:(x-b*(x*x+r*r))/d};
});
const fit=prototypeFit({L:1e-6,Ctot:1e-12,srf:1e8},measured,()=>1);
assert.equal(fit.withheld,4);
assert.ok(Math.abs(fit.L-1.1)<1e-9&&Math.abs(fit.loss-1.25)<1e-9);
assert.ok(fit.before>0 && fit.after<1e-9);
assert.equal(prototypeFit({srf:1},measured,()=>1),null);
