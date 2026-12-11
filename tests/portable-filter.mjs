import assert from 'node:assert/strict';
import * as filter from '../web/js/ws/filter.js';
import { designFile, readDesign, portableConfig } from '../web/js/engine/design-file.js';
import { buildPlacementReview } from '../web/js/engine/placement-review.js';
import { exportJson, exportKicadPcb } from '../web/js/engine/exporters.js';
import { boundsCopper, toKicad } from '../web/js/engine/artwork.js';
import { parseBoard, checkPlacement, placementClearance } from '../web/js/engine/boardcheck.js';

const board = { copperLayers: ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'].map((name, i) => ({
  name, centerHeightMm: [0.0175, 0.244, 1.356, 1.5825][i], thicknessMm: i === 0 || i === 3 ? 0.035 : 0.018,
})) };
const cfg = { ...filter.defaults(), family: 'hairpin', order: 3, band: 'bandpass', rfReferenceLayer: 'In1.Cu' };
const result = filter.compute(cfg, { board });
const read = entry => readDesign(entry, 'filter', { filter }, { filter: 'FL1' }).config;
const file = designFile('filter', 'FL1', cfg, board, 'preview', 'test', filter.spec(cfg, result));
assert.equal(file.config.subH, 0.2);
assert.equal(file.config.subReferenceT, 0.018);
assert.equal(file.copperLayers.length, 4);
assert.equal(cfg.rfStackSource, 'board');
for (const entry of [JSON.parse(exportJson(file)), { config: portableConfig('filter', cfg, board) }]) {
  const reopened = filter.compute(read(entry), {});
  assert.deepEqual(reopened.art.tracks, result.art.tracks);
  assert.deepEqual(toKicad(reopened.art), toKicad(result.art));
  assert.equal(exportKicadPcb(reopened.art), exportKicadPcb(result.art));
  assert.deepEqual(reopened.response.s21db, result.response.s21db);
}
assert.equal(read({ config: { family:'hairpin' } }).rfTerminal, 'drilled');
assert.throws(() => read({ ...file, schemaVersion: 3 }), /version/);
assert.throws(() => read({ config: { subH: -1 } }), /substrate/);
const destination = (left = -200, right = 200, extra = '') => ({
  name: 'Fixture', nets: ['RF_IN', 'RF_OUT', 'OTHER', 'GND'], excludedIds: [],
  text: `(kicad_pcb (layers (0 "F.Cu" signal) (1 "In1.Cu" signal) (2 "In2.Cu" signal)
    (31 "B.Cu" signal) (37 "F.SilkS" user) (39 "F.Mask" user))
    (gr_rect (start -500 -500) (end 500 500) (layer "Edge.Cuts"))
    (zone (net "GND") (layer "In1.Cu") (filled_polygon (layer "In1.Cu")
    (pts (xy ${left} -200) (xy ${right} -200) (xy ${right} 200) (xy ${left} 200)))) ${extra})`,
});
const review = (c, dest) => buildPlacementReview('filter', c, filter.compute(c, { board }), dest);
const surface = review(cfg, destination());
assert.equal(surface.ready, true, JSON.stringify(surface.issues));
assert.equal(surface.payload.pads.length, 2);
const drilled = { ...cfg, rfTerminal: 'drilled' };
assert.equal(review(drilled, destination()).ready, false);
const [a,b] = result.art.pads;
assert.equal(review(drilled, destination(a.x + 0.93, b.x - 0.93)).ready, true);
assert.equal(review(drilled, destination(a.x + 2, b.x - 2)).ready, false);
const x = boundsCopper(result.art).x1 + 0.40;
const near = destination(-200, 200, `(segment (start ${x} -150) (end ${x} 150) (width 0.2) (layer "F.Cu") (net "OTHER"))`);
assert.equal(review(cfg, near).ready, true);
for (const patch of [{clearance: 0.5}, {tools: {board:{clearance:0.5}}}]) {
  const c = { ...cfg, ...patch };
  const preview = checkPlacement(result.art, parseBoard(near.text), { kind:'filter', clearance:placementClearance(c) });
  assert.equal(preview.findings.some(f=>f.type==='copper'), true);
  assert.equal(review(c, near).ready, false);
}
assert.equal(placementClearance({ traceS:0.4, fabricationProfile:{minGap:0.6} },0.1),0.6);
console.log('Portable filter geometry, legacy files, feed clearances and placement agreement passed.');
