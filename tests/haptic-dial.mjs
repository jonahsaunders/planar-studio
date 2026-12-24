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
