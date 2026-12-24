import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {hardwareExamples,starterProjects} from '../web/js/engine/starter-projects.js';
import {readDesign} from '../web/js/engine/design-file.js';
import * as motor from '../web/js/ws/motor.js';
import {interconnectGroups} from './helpers/motor-connectivity.mjs';
const example=hardwareExamples.find(x=>x.id==='haptic-dial');
assert(example && !starterProjects.some(p=>p.kind===example.id));
const folder=new URL('../'+example.folder+'/',import.meta.url);
const load=path=>JSON.parse(readFileSync(new URL(path,folder)));
const saved=readDesign(load('Dial.planar.json'),'motor',{motor},{});
assert.deepEqual(saved.config,{...example.setup(motor.defaults()),starterProject:example.id});
const r=motor.compute(saved.config,{});
assert(r.art.meta.starRouted && !r.art.meta.routingError);
assert.equal(r.layers.length,6);
assert.equal(r.analysis.turns,5);
assert.equal(r.motor.p,8);
assert.equal(r.motor.Nseries,120);
assert.equal(r.family,'dual-rotor');
assert.equal(r.motor.winding.balanced,true);
assert.deepEqual(interconnectGroups(r.art),load('review/winding.json').connections);
for(const sub of ['','encoder/','stator/']){
  for(const path of Object.values(load(sub+'.backplane.json'))) assert(readFileSync(new URL(sub+path,folder)).length);
}
console.log('Haptic Dial: preset, portable file, windings and Backplane paths passed.');

// A portable copy needs every file that the two native KiCad viewers reference.
for (const [board,count] of [['Encoder',5],['Stator',8]]) {
  const pcb=new URL(board.toLowerCase()+'/'+board+'.kicad_pcb',folder);
  const paths=[...readFileSync(pcb,'utf8').matchAll(/\(model\s+"([^"]+)"/g)].map(m=>m[1]);
  assert.equal(paths.length,count);
  for(const path of paths){
    assert(path.startsWith('${KIPRJMOD}/'));
    const file=new URL(path.slice('${KIPRJMOD}/'.length),pcb);
    assert(file.href.startsWith(folder.href));
    assert(readFileSync(file).subarray(0,13).toString().startsWith('ISO-10303-21;'));
  }
}
const fit=load('review/fit.json');
assert.deepEqual(fit.nominal_intersections,{});
const step=readFileSync(new URL('mechanical/HapticDial.step',folder),'utf8');
assert.equal(step.match(/MANIFOLD_SOLID_BREP\(/g).length,fit.solids);
const glb=readFileSync(new URL('mechanical/HapticDial.glb',folder));
assert.equal(glb.toString('ascii',0,4),'glTF');
assert.equal(glb.readUInt32LE(4),2);
assert.equal(glb.readUInt32LE(8),glb.length);
const model=JSON.parse(glb.toString('utf8',20,20+glb.readUInt32LE(12)));
const nodes=new Set(model.nodes.map(n=>n.name));
for (const name of [...fit.modules,'Axle','Dial','STM32G431CBU6','U1_AS5600_Body','U2_XC6206_Body',
    'C1_MLCC0603_Ceramic','C2_MLCC0603_Ceramic','C3_MLCC0603_Ceramic',...Object.keys(fit.lead_lengths_mm)]) {
  assert(nodes.has(name),name);
}
for(const side of ['Upper','Lower']) {
  assert.equal([...nodes].filter(n=>n.startsWith(side+'Magnet')).length,16);
}
for(const layer of saved.config.physicalStack)assert(nodes.has('Coils '+layer.name));
for(const {image,caption} of example.views){
  const preview=readFileSync(new URL('../web/'+image,import.meta.url));
  assert.equal(preview.readUInt16BE(0),0xffd8);
  assert(caption);
}
console.log('Haptic Dial: KiCad links, 3D assembly, six copper layers and preview assets passed.');
