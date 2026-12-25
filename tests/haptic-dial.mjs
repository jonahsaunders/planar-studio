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
for (const [board,count] of [['Encoder',5],['Stator',44]]) {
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
for (const name of [...fit.modules,'Axle','Dial','Main_U1_STM32G431_Body','Main_U2_STSPIN233_Body','Main_J1_USB_C_Shell','U1_AS5600_Body','U2_XC6206_Body',
    'C1_MLCC0603_Ceramic','C2_MLCC0603_Ceramic','C3_MLCC0603_Ceramic',...Object.keys(fit.lead_lengths_mm).map(net=>'J1_'+net)]) {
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

// In the GLB, local positions are millimetres with Y up and +Z forward.
// Test the actual assembly, so an old stand-alone module cannot silently ship.
function bounds(name) {
  const node=model.nodes.find(n=>n.name===name);
  assert(node && !node.translation && !node.rotation && !node.scale,name);
  const {POSITION}=model.meshes[node.mesh].primitives[0].attributes;
  return model.accessors[POSITION];
}
const stator=bounds('WindingBoard');
assert.deepEqual(fit.stator_mm,[96,115]);
assert.equal(saved.config.vdc,5);
assert.equal(saved.config.current,.09);
assert(!nodes.has('InsulatedCradle') && !nodes.has('MB1419'));
assert.equal(fit.populated_main_parts,37);
assert.equal(Object.keys(fit.lead_lengths_mm).length,4);
const orderFile=name=>readFileSync(new URL('order/Stator-'+name+'.csv',folder),'utf8')
  .trim().split(/\r?\n/).slice(1).map(line=>line.split(','));
const bom=orderFile('BOM'),cpl=orderFile('CPL');
assert.equal(cpl.length,37);
assert.equal(new Set(bom.map(row=>row[1])).size,37);
for(const [ref,x,y,layer] of cpl){
  assert.equal(layer,'T');
  assert(bom.some(row=>row[1]===ref && /^C\d+$/.test(row[3])));
  const parts=[...nodes].filter(n=>n.startsWith('Main_'+ref+'_'));
  assert(parts.length,ref);
  const solids=parts.map(bounds);
  // A pin, termination or contact must touch the main board.
  assert(solids.some(s=>Math.abs(s.min[1]-stator.max[1])<.01 ||
    (s.min[1]<stator.max[1] && s.max[1]>=stator.max[1]-.01)),ref);
  const body=solids.find((_,i)=>/_(Body|Shell|Centre|Ceramic)$/.test(parts[i]));
  assert(body,ref);
  assert(Math.abs((body.min[0]+body.max[0])/2-(+x-48))<.01,ref);
  assert(Math.abs((body.min[2]+body.max[2])/2-(67-y))<.01,ref);
  assert(body.min[2]>bounds('Dial').max[2],ref);
}
const report=load('review/gerbers.json').Stator;
assert.equal(report.unplated,6);
assert.equal(report.verified_phase_feeds,3);
assert.equal(report.verified_CPL_centers,37);
assert.equal(saved.config.physicalStack.reduce((n,l)=>n+report[l.name],0),7805);
assert(example.views.some(v=>v.title==='Main PCB'));
console.log('Haptic Dial: main-board contacts, heights, BOM and placement coordinates passed.');

// Compare the routing report with the actual board, including USB traces
// generated outside routing.json. Exclude the motor and its link feeds.
const board=readFileSync(new URL('stator/Stator.kicad_pcb',folder),'utf8');
const layout=load('review/placement.json').B2;
const segments=[...board.matchAll(/\(segment\s+\(start (\S+) (\S+)\)\s+\(end (\S+) (\S+)\)\s+\(width (\S+)\)\s+\(layer "(.*)"\)\s+\(net "\/(.*)"\)/g)]
  .filter(m=>m[7]!=='WINDING');
assert.equal(segments.length,layout.controller_segments);
let copper=0;
for(const [,x,y,u,v,,layer,net] of segments){
  const dx=Math.abs(x-u),dy=Math.abs(y-v);
  assert(dx===0||dy===0||Math.abs(dx-dy)<1e-6,net+' has a non-45-degree bend');
  copper+=Math.hypot(dx,dy);
  if(net.startsWith('PH_'))assert.equal(layer,'F.Cu');
}
assert.equal(+copper.toFixed(3),layout.controller_length_mm);
const vias=[...board.matchAll(/\(via\s+\(at .*\)\s+\(size .*\)\s+\(drill .*\)\s+\(layers .*\)\s+\(net "\/(.*)"\)/g)]
  .map(m=>m[1]).filter(n=>n!=='WINDING');
assert.equal(vias.length,layout.controller_vias);
assert.equal(vias.filter(n=>n==='GND').length,layout.controller_ground_vias);
for(const net of ['TX','RX','SDA','SCL','SWCLK','SWDIO']){
  assert(segments.some(m=>m[6]==='B.Cu' && m[7]===net && Math.abs(m[1]-m[3])>20),net);
}
assert.deepEqual(fit.stm32_center_mm,[-14,-54.5]);
assert(nodes.has('Stator rear routing'));
assert(example.views.some(v=>v.title==='Routing'));
const pickup=load('review/pickup.json');
assert.equal(pickup.standard.loops_touching_motor,4);
assert(pickup.standard.clearance_to_bore_mm<0);
assert.equal(pickup.rotated.loops_touching_motor,0);
assert(pickup.rotated.target_outer_radius_mm>pickup.rotor_radius_mm);
console.log('Haptic Dial: signal layers, segment geometry, via counts and pickup study passed.');
