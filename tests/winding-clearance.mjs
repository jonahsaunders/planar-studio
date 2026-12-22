/* One winding is one net, so KiCad DRC cannot see a pad, via or turn that
   touches the wrong part of it. These checks measure the exported copper. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { decimate } from '../web/js/engine/artwork.js';
import { parseBoard } from '../web/js/engine/boardcheck.js';
import { exportKicadPcb } from '../web/js/engine/exporters.js';
import { pointSegment, segmentDistance } from '../web/js/engine/obstacles.js';
import * as inductor from '../web/js/ws/inductor.js';
import * as motor from '../web/js/ws/motor.js';
import * as filter from '../web/js/ws/filter.js';

const length = ([a, b]) => Math.hypot(b[0] - a[0], b[1] - a[1]);

/** Every pad or barrel must meet each conductor it touches in one place. */
function contacts(board) {
  const found = [];
  for (const node of board.copper.filter(c => c.kind === 'pad' || c.kind === 'via')) {
    for (const layer of new Set(board.copper.filter(c => c.kind === 'segment').map(c => c.layer))) {
      if (node.layer !== '*.Cu' && !(node.layers || [node.layer]).includes(layer)) continue;
      const path = board.copper.filter(c => c.kind === 'segment' && c.layer === layer && c.net === node.net);
      const touched = path.map((s, i) => pointSegment(node.pts[0], ...s.pts) < (node.width + s.width) / 2 ? i : -1).filter(i => i >= 0);
      // Tracks are written winding first and lead last, so join by position.
      const groups = [];
      for (const i of touched) {
        const near = groups.find(g => g.some(j => segmentDistance(...path[i].pts, ...path[j].pts) < 1e-6));
        if (near) near.push(i); else groups.push([i]);
      }
      found.push(groups.length);
    }
  }
  return Math.max(...found);
}

/** Smallest copper gap between separate parts of one track. */
function turnGap({ pts, width }, pitch) {
  const s = pts.slice(1).map((b, i) => [pts[i], b]);
  let along = 0, least = Infinity;
  const at = s.map(q => { const from = along; along += length(q); return from; });
  for (let i = 0; i < s.length; i++) for (let j = i + 1; j < s.length; j++) {
    if (at[j] - at[i] - length(s[i]) > 2.1 * pitch) least = Math.min(least, segmentDistance(...s[i], ...s[j]));
  }
  return least - width;
}

const base = inductor.defaults();
for (const shape of ['circle', 'polygon', 'racetrack', 'log', 'wedge']) {
  for (const stack of [{ layers: 1 }, { layers: 2 }, { layers: 2, connection: 'parallel' }, { layers: 4, connection: 'parallel' }]) {
    for (const extra of [{}, { viaPad: 1.2 }, { sides: 4 }, { padDrill: 0 }]) {
      const c = { ...base, shape, ...stack, ...extra, ...(shape === 'wedge' ? { dOuter: 60, dInner: 28 } : {}) };
      const { art } = inductor.compute(c, {}, { quick: true });
      const name = JSON.stringify({ shape, ...stack, ...extra });
      assert.equal(art.meta.routingError, undefined, name);
      assert.equal(contacts(parseBoard(exportKicadPcb(art, { tolerance: 0.004 }))), 1, `${name}: a terminal or via bridges two turns`);
    }
  }
}

// Corners sampled at different points on each turn used to erode the gap.
for (const c of [
  { shape: 'racetrack', dOuter: 100, turns: 12, traceW: 0.3, traceS: 0.2 },
  { shape: 'racetrack', dOuter: 40, turns: 10, cornerR: 0 },
  { shape: 'polygon', sides: 4, turns: 8 },
  { shape: 'polygon', sides: 3, dOuter: 40, turns: 6 },
  { shape: 'wedge', dOuter: 150, dInner: 60, spanDeg: 50, turns: 12, traceW: 0.3, traceS: 0.2 },
]) {
  const cfg = { ...base, ...c }, r = inductor.compute(cfg, {}, { quick: true });
  const gap = turnGap(r.art.tracks[0], cfg.traceW + cfg.traceS);
  assert.ok(gap >= cfg.traceS * 0.9 - 1e-9, `${JSON.stringify(c)} leaves ${gap.toFixed(3)} mm`);
}

// Requested turns that do not fit are dropped, not drawn through the center.
{
  const r = inductor.compute({ ...base, turns: 40 }, {});
  assert.equal(r.coil.spiral.turnsUsed, Math.floor(r.coil.spiral.maxTurns));
  assert.equal(r.analysis.drc.turnsOK, false);
  const radii = r.coil.spiral.path.map(p => Math.hypot(...p));
  assert.ok(radii.every((v, i) => !i || v <= radii[i - 1] + 1e-9), 'The spiral only ever moves inward');
  assert.equal(inductor.compute({ ...base, turns: 7.5 }, {}, { quick: true }).coil.spiral.turnsUsed, 7.5);
}

// A logarithmic winding reports the copper gap, not the center spacing.
{
  const r = inductor.compute({ ...base, shape: 'log' }, {});
  assert.ok(Math.abs(r.analysis.drc.minClearance - turnGap(r.art.tracks[0], 0.6)) < 0.01);
  assert.equal(r.analysis.drc.clearanceOK, false);
  assert.match(inductor.compute({ ...base, shape: 'log', turns: 18 }, {}).art.meta.routingError, /turns are only/);
}

// Unbuildable copper is explained and cannot be exported.
for (const [workspace, c, message] of [
  [inductor, { viaDrill: 0.7 }, /larger than their drills/],
  [inductor, { padDrill: 1.8 }, /larger than their drills/],
  [motor, { spanDeg: 60 }, /coils overlap/],
]) {
  const { art } = workspace.compute({ ...workspace.defaults(), ...c }, {}, { quick: true });
  assert.match(art.meta.routingError, message);
  assert.throws(() => exportKicadPcb(art), message);
}
for (const c of [{ shape: 'polygon', dOuter: 0.5, traceW: 1 }, { shape: 'racetrack', dOuter: 0.5, traceW: 1 },
  { shape: 'wedge', dOuter: 20, dInner: 30 }, { traceW: -1 }, { turns: 0 }, { turns: 5e6 }]) {
  assert.throws(() => inductor.compute({ ...base, ...c }, {}, { quick: true }),
    e => e.constructor === Error && /winding|positive/i.test(e.message), JSON.stringify(c));
}

for (const c of [{ family: 'emi', emiTopology: 'pi' }, { family: 'lumped', band: 'lowpass' }]) {
  const { art } = filter.compute({ ...filter.defaults(), ...c }, {}, { quick: true });
  const coils = art.tracks.filter(t => t.role === 'coil');
  for (const via of art.vias.filter(v => v.role === 'coil-via')) for (const { pts, width } of coils) {
    const at = [via.x, via.y], reach = via.diameter / 2 + width / 2 + 0.02;
    const near = pts.slice(1).map((b, i) => pointSegment(at, pts[i], b) < reach);
    assert.ok(near.filter((v, i) => v && !near[i - 1]).length <= 1, 'A filter coil via stays clear of other turns');
  }
}

// The simplifier promises a distance to the remaining segment.
assert.equal(decimate([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]], 0.004).length, 5, 'A closed loop survives');
assert.deepEqual(decimate([[0, 0], [10, 0], [5, 0]], 0.004), [[0, 0], [10, 0], [5, 0]], 'So does a doubled-back end');
assert.equal(decimate([[0, 0], [5, 0.001], [10, 0]], 0.004).length, 2);

const coupons = parseBoard(readFileSync(new URL('../examples/inductor-coupons/inductor-coupons.kicad_pcb', import.meta.url), 'utf8'));
assert.equal(contacts(coupons), 1, 'Neither measurement coupon has a shorted turn');
console.log('Winding terminals, vias, corners, turn limits and export blocks passed.');
