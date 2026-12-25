import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {defaults, compute, spec} from '../../../web/js/ws/motor.js';
import {hardwareExamples} from '../../../web/js/engine/starter-projects.js';
import {designFile} from '../../../web/js/engine/design-file.js';
import {decimate} from '../../../web/js/engine/artwork.js';
import {interconnectGroups} from '../../../tests/helpers/motor-connectivity.mjs';

const example = hardwareExamples.find(x => x.id === 'haptic-dial-planar');
const cfg = {...example.setup(defaults()), starterProject: example.id};
const r = compute(cfg, {}), a = r.art;
assert.equal(r.analysis.turns, 5);
assert.equal(a.meta.starRouted, true);
assert(!a.meta.routingError && r.motor.winding.balanced);
assert.equal(a.tracks.filter(t=>t.role === 'winding').length, 72);
assert.equal(a.vias.length,84);
const groups=interconnectGroups(a);
console.log(groups);
const design=designFile('motor',example.name,cfg,{},'2.0.2',
  '12 coils, eight pole pairs, two rotors. Estimates only.',spec(cfg,r));
writeFileSync('Dial.planar.json', JSON.stringify(design,null,2)+'\n');
const tracks=a.tracks.map(({pts,role,layer,phase,coilIndex})=>
  ({pts:decimate(pts,0.007),role,layer,phase,coilIndex}));
writeFileSync('build/winding.json',JSON.stringify({tracks,pads:a.pads,vias:a.vias,cfg,groups,
  kt:r.motor.Kt,phaseR:r.motor.Rphase,L:r.motor.Lphase,B:r.dual.combined}));
