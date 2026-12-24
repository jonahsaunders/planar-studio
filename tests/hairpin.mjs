/* Independent copper-path, tap-loading and response-sensitivity regressions.
 * These are model/software checks, not full-wave validation of the hardware. */
import assert from 'node:assert/strict';
import { defaults, compute, synth, spec, charts, handles, filterStudyConfig } from '../web/js/ws/filter.js';
import { hairpin, respond } from '../web/js/engine/filter.js';
import { hairpinBendExtension, hairpinCoupling, hairpinMode, hairpinTapQ } from '../web/js/engine/hairpin-model.js';
import { coupledPair, openEnd, stripCapacitance } from '../web/js/engine/coupled-strips.js';
import { tuneDistributed } from '../web/js/engine/filtertune.js';
import { reviewBoardPlacement, segmentDistance } from '../web/js/engine/boardcheck.js';
import { exportKicadPcb, exportSvg } from '../web/js/engine/exporters.js';
import { extractedHairpin, hairpinFixtures } from '../web/js/engine/hairpin-fixtures.js';

const cfg = { ...defaults(), family: 'hairpin', band: 'bandpass', points: 801, spanDecades: 0.15 };
const sub = { h: cfg.subH, er: cfg.subEr, t: cfg.subT, tanD: cfg.tanD, minGap: cfg.minGap };
const clone = (x) => JSON.parse(JSON.stringify(x));
const near = (a, b, rel = 1e-9) => assert.ok(Math.abs(a - b) <= rel * Math.max(Math.abs(b), 1e-12), `${a} != ${b}`);
const pathLength = (pts) => pts.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
const difference = (a, b) => Math.max(...a.response.s21db.map((v, i) => Math.abs(v - b.response.s21db[i])));
let count = 0;
function check(name, fn) { fn(); count++; console.log(`  ok ${name}`); }

check('An asymmetric four-layer stack drives hairpin synthesis, export and reference coverage', () => {
  const board = { copperLayers: [
    { name: 'F.Cu', centerHeightMm: 0.0175, thicknessMm: 0.035 },
    { name: 'In1.Cu', centerHeightMm: 0.224, thicknessMm: 0.018 },
    { name: 'In2.Cu', centerHeightMm: 1.169, thicknessMm: 0.018 },
    { name: 'B.Cu', centerHeightMm: 1.5825, thicknessMm: 0.035 },
  ] };
  const config = { ...cfg, rfReferenceLayer: 'In1.Cu' };
  const result = compute(config, { board });
  near(result.rfStack.h, 0.18);
  near(result.ctx.h, filterStudyConfig(config, board).subH);
  const manual = compute({ ...config, rfStackSource: 'manual' }, { board });
  assert.notEqual(result.design.feed.w, manual.design.feed.w);
  assert.equal(compute(config, {}).ctx.h, config.subH);
  assert.match(exportKicadPcb(result.art), /"In1.Cu" signal/);
  const options = { distributed: true, signalLayer: result.rfStack.signal, groundLayer: result.rfStack.reference };
  const destination = layer => `(kicad_pcb
    (layers (0 "F.Cu" signal) (1 "In1.Cu" signal) (2 "In2.Cu" signal) (31 "B.Cu" signal) (37 "F.SilkS" user) (39 "F.Mask" user))
    (gr_rect (start -500 -500) (end 500 500) (layer "Edge.Cuts"))
    (zone (net "GND") (layer "${layer}") (filled_polygon (layer "${layer}") (pts (xy -200 -200) (xy 200 -200) (xy 200 200) (xy -200 200)))))`;
  assert.ok(reviewBoardPlacement(result.art, config, destination('B.Cu'), [], options)
    .issues.some(i => i.type === 'reference-ground'));
  assert.ok(!reviewBoardPlacement(result.art, config, destination('In1.Cu'), [], options)
    .issues.some(i => i.type === 'reference-ground'));
  const back = compute({ ...cfg, rfSignalLayer: 'B.Cu', rfReferenceLayer: 'In2.Cu', padDrill: 0 }, { board });
  near(back.ctx.h, 0.387);
  assert.ok(back.art.tracks.every(t => t.layer === 'B.Cu'));
  assert.ok(back.art.pads.every(p => p.layer === 'B.Cu'));
});

for (const order of [1, 2, 3, 4, 5, 10, 12]) {
  check(`Order ${order}: copper length, resonance, tap loading, isolation and exports`, () => {
    const r = compute({ ...cfg, order }, {}), d = r.design;
    const byResonator = d.resonators.map((_, i) => r.art.tracks.filter((t) => t.index === i && t.role.startsWith('hairpin')));
    const lengths = byResonator.map((ts) => ts.reduce((s, t) => s + pathLength(t.pts), 0));
    lengths.forEach((length, i) => {
      const resonator = d.resonators[i];
      const tank = d.elements.find((e) => e.resonator === i);
      near(1 / (2 * Math.PI * Math.sqrt(tank.L * tank.C)), d.f0, 1e-4);
      // Read the arm from the generated polyline. Each arm is a quarter wave of
      // the odd mode from the bend's midpoint to the open end.
      const arm = pathLength(byResonator[i].find((t) => t.role === 'hairpin-arm').pts);
      const pair = coupledPair(resonator.w, resonator.armGap, r.ctx, d.f0);
      const quarter = 299792458e3 / (4 * d.f0 / (1 + tank.loading) * Math.sqrt(pair.epsEffOdd));
      near(arm + openEnd(resonator.w, r.ctx, resonator.model.epsEff) + hairpinBendExtension(resonator, r.ctx.h), quarter, 1e-4);
      assert.ok(length > 2 * arm);
    });
    for (const [port, index] of [[0, 0], [1, order - 1]]) {
      const resonator = d.resonators[index], y = r.art.ports[port].y;
      // Read the feed position from the artwork, not the stored tap distance.
      const fromOpen = resonator.flipped ? resonator.armLen - y : y;
      const qe = hairpinTapQ(hairpinMode(resonator, r.ctx, d.f0), fromOpen, d.Z0);
      const actual = port ? d.Qen : d.Qe1;
      near(qe, actual, 5e-4);
      if (!d.tapPositions[port].clamped) near(actual, d.targetQe[port]);
      assert.ok(fromOpen >= d.feed.w / 2 && fromOpen <= resonator.armLen);
    }
    // Distinct resonators must remain separated even at the curved bends.
    for (let i = 0; i < order - 1; i++) {
      let clearance = Infinity;
      for (const a of byResonator[i]) for (const b of byResonator[i + 1]) {
        for (let j = 1; j < a.pts.length; j++) for (let k = 1; k < b.pts.length; k++) {
          clearance = Math.min(clearance, segmentDistance(a.pts[j - 1], a.pts[j], b.pts[k - 1], b.pts[k]) - (a.width + b.width) / 2);
        }
      }
      near(clearance, d.resonators[i + 1].gapLeft, 1e-7);
    }
    for (const exporter of [exportKicadPcb, exportSvg]) assert.ok(!/NaN|Infinity|undefined/.test(exporter(r.art)));
    assert.ok(spec({ ...cfg, order }, r).some((s) => s.title === 'Hairpin resonators'));
    assert.ok(r.response.s21db.every(Number.isFinite));
  });
}

check('Round feed ends stay out of the hairpin slot and the interdigital gap', () => {
  const spacing = (a, b) => {
    let d = Infinity;
    for (let j = 1; j < a.pts.length; j++) for (let k = 1; k < b.pts.length; k++) {
      d = Math.min(d, segmentDistance(a.pts[j - 1], a.pts[j], b.pts[k - 1], b.pts[k]));
    }
    return d - (a.width + b.width) / 2;
  };
  for (const family of ['hairpin', 'interdigital']) for (const order of [3, 4]) {
    for (const subH of [0.2, 0.8, 1.6]) for (const zRes of [40, 60, 80]) for (const feedLength of [3, 0]) {
      const r = compute({ ...cfg, family, order, subH, zRes, feedLength }, {}, { quick: true });
      const { tracks, pads } = r.art, R = r.design.resonators;
      for (const [port, index] of [[1, 0], [2, order - 1]]) {
        const feed = tracks.filter(t => t.role.startsWith('feed'));
        const p = pads.find(item => item.number === String(port));
        feed.push({ width: p.w, pts: [[p.x, p.y], [p.x, p.y]] });
        const arms = tracks.filter(t => t.role === 'hairpin-arm' && t.index === index);
        // The input taps the left arm of its U and the output the right one.
        const other = family === 'hairpin' ? arms[port === 1 ? 1 : 0]
          : tracks.find(t => t.role === 'resonator' && t.index === (port === 1 ? 1 : order - 2));
        const gap = family === 'hairpin' ? R[index].armGap : r.design.gaps[port === 1 ? 0 : order - 2].s;
        const got = Math.min(...feed.map(t => spacing(t, other)));
        assert.ok(got >= gap - 1e-6, `${family} order ${order} h ${subH} Zr ${zRes} port ${port}: ${got} < ${gap}`);
      }
    }
  }
});

check('A coupling gap too narrow to etch blocks placement', () => {
  const edge = { ...cfg, family: 'edgeCoupled' };
  assert.ok(!compute(edge, {}, { quick: true }).art.meta.routingError);
  const thin = compute({ ...edge, subH: 0.1, subEr: 2.2 }, {}, { quick: true });
  assert.ok(Math.min(...thin.design.sections.map(s => s.s)) < 0.1);
  assert.throws(() => exportKicadPcb(thin.art), /narrowest coupling gap/);
  // A process that etches finer than 0.1 mm keeps its own limit.
  const fine = compute({ ...edge, subH: 0.2, minGap: 0.05 }, {}, { quick: true });
  assert.ok(!fine.art.meta.routingError);
});

check('Interdigital ground vias clear the next resonator or block placement', () => {
  let blocked = 0, clear = 0;
  for (const order of [2, 3, 5]) for (const subH of [0.1, 0.2, 0.8, 1.6]) for (const viaPad of [0.45, 0.6, 0.9]) {
    const c = { ...cfg, family: 'interdigital', order, subH, viaPad };
    const { art } = compute(c, {}, { quick: true });
    const lines = art.tracks.filter(t => t.role === 'resonator');
    let gap = Infinity;
    for (const v of art.vias.filter(item => item.role === 'resonator-ground')) for (const t of lines) {
      if (Math.abs(t.pts[0][0] - v.x) < 1e-9) continue;
      gap = Math.min(gap, segmentDistance(...t.pts, [v.x, v.y], [v.x, v.y]) - (t.width + v.diameter) / 2);
    }
    if (gap < cfg.minGap - 1e-6) {
      blocked++;
      assert.match(art.meta.routingError, /ground vias/);
      assert.throws(() => exportKicadPcb(art), /ground vias/);
    } else { clear++; assert.ok(!art.meta.routingError); }
  }
  assert.ok(blocked && clear);
});

const base = compute(cfg, {});
check('Tapped resonators and pad nets follow their physical DC connection', () => {
  assert.deepEqual(base.art.pads.map(p => p.net), ['RF_IN', 'RF_OUT']);
  assert.ok(base.art.tracks.filter(t => t.index > 0 && t.index < cfg.order - 1).every(t => t.net === null));
  assert.equal(new Set(compute({ ...cfg, order: 1 }, {}, { quick: true }).art.pads.map(p => p.net)).size, 1);
  const grounded = compute({ ...cfg, family: 'interdigital' }, {}, { quick: true }).art;
  assert.ok([...grounded.tracks, ...grounded.vias, ...grounded.pads].every(item => item.net === 'GND'));
  assert.ok(grounded.tracks.filter(t => t.role === 'resonator').every(track => track.referenceSignal));
});
check('A saved fabrication limit catches tuned copper below the minimum gap', () => {
  const profile = { minGap: cfg.minGap, minTrace: cfg.minTrace, name: 'RF process' };
  const tuned = compute({ ...cfg, fabricationProfile: profile, tuning: { gapScale: 0.01 } }, {}, { quick: true });
  assert.match(tuned.art.meta.routingError, /gap is below/);
  assert.throws(() => exportKicadPcb(tuned.art), /gap is below/);
});
check('Simulation fixtures preserve reused copper, ports and stack, with geometry-bound extraction', () => {
  const { manifest, report, files } = hairpinFixtures(base, 'Hairpin fixture test');
  const expected = cfg.order * 2 + 1;
  assert.equal(manifest.fixtures.length, expected);
  assert.equal(manifest.stack.dielectricMm, base.rfStack.h);
  const input = manifest.fixtures.find(f => f.id === 'input-feed');
  assert.deepEqual(input.copper.pads, [base.art.pads[0]]);
  assert.equal(input.ports[0].x, base.art.ports[0].x);
  assert.equal(input.referencePlane.antipads.length, 0);
  const drilled = hairpinFixtures(compute({ ...cfg, rfTerminal: 'drilled' }, {}), 'Drilled fixture');
  assert.equal(drilled.manifest.fixtures.find(f => f.id === 'input-feed').referencePlane.antipads.length, 1);
  const pair = manifest.fixtures.find(f => f.id === 'pair-1-2');
  assert.deepEqual(pair.copper.tracks, base.art.tracks.filter(track => [0, 1].includes(track.index))
    .map(track => ({ ...track, net: null })));
  assert.match(files[input.file], /\(zone .*\(layer "B.Cu"\)/);
  assert.throws(() => extractedHairpin(base, report), /valid extracted frequency/);
  base.design.elements.filter(item => item.type === 'LC-parallel').forEach((tank, i) => {
    report.resonators[`resonator-${i + 1}`].resonanceHz = 1.03 / (2 * Math.PI * Math.sqrt(tank.L * tank.C));
  });
  base.design.kCouple.forEach((value, i) => { report.pairs[`pair-${i+1}-${i+2}`].coupling = Math.abs(value); });
  report.feeds['input-feed'].externalQ = base.design.Qe1;
  report.feeds['output-feed'].externalQ = base.design.Qen;
  const compared = compute({ ...cfg, hairpinExtraction: report }, {});
  assert.ok(compared.extractedResponse);
  assert.deepEqual(compared.response.s21db, base.response.s21db);
  assert.ok(compared.extractedResponse.metrics.centreF > compared.response.metrics.centreF);
  const stale = compute({ ...cfg, hairpinExtraction: report, tuning: { lengthScale: 1.01 } }, {});
  assert.match(stale.extractionError, /different hairpin geometry/);
  assert.equal(stale.extractedResponse, undefined);
});
check('Moving a tap changes the placed feed, external Q and S21', () => {
  const fixed = clone(base.nominal);
  fixed.tap.length *= 1.6;
  const moved = compute({ ...cfg, fixedDesign: fixed }, {});
  assert.notEqual(moved.art.ports[0].y, base.art.ports[0].y);
  assert.ok(moved.design.Qe1 < base.design.Qe1);
  near(moved.design.Qen, base.design.Qen);
  assert.ok(difference(base, moved) > 0.1);
});

check('Actual nominal gaps determine coupling, including the disconnected limit', () => {
  const fixed = clone(base.nominal);
  fixed.resonators.forEach((r) => { r.gapLeft = 20; r.gapRight = 20; });
  const wide = compute({ ...cfg, fixedDesign: fixed }, {});
  assert.ok(wide.design.kCouple.every((k) => Math.abs(k) < 1e-3));
  assert.ok(wide.response.s21db.every(Number.isFinite));
  assert.ok(Math.max(...wide.response.s21db) < -60);
  assert.ok(difference(base, wide) > 50);
});

check('Retuned and reloaded identical copper have identical response', () => {
  const tuned = compute({ ...cfg, tuning: { gapScale: 1.4, lengths: [1.03, 1, 1, 1, 0.98], taps: [1.3, 1.2] } }, {});
  const reloaded = compute({ ...cfg, fixedDesign: clone(tuned.design) }, {});
  near(difference(tuned, reloaded), 0, 0.01);
  assert.deepEqual(tuned.art.tracks, reloaded.art.tracks);
});

check('Tap drag handles work independently for both feed orientations', () => {
  const c = { ...cfg, order: 4 }, r = compute(c, {});
  for (const i of [0, 1]) {
    let tuning;
    const h = handles(c, r, { set: (key, value) => { assert.equal(key, 'tuning'); tuning = value; } }).find((h) => h.id === `tap-${i}`);
    assert.ok(h);
    h.drag(h.x, h.y + (i ? 1 : -1));
    const changed = compute({ ...c, tuning }, {});
    assert.notEqual(changed.art.ports[i].y, r.art.ports[i].y);
    near(changed.art.ports[1 - i].y, r.art.ports[1 - i].y);
    assert.ok(difference(r, changed) > 0.1);
  }
});

check('Length and material studies use frozen copper and do not mutate the base', () => {
  const initial = synth(cfg), saved = clone(initial);
  const nominal = tuneDistributed(initial, cfg);
  const varied = tuneDistributed(initial, cfg, {}, { er: 6 });
  assert.deepEqual(clone(initial), saved);
  near(varied.resonators[0].armLen, nominal.resonators[0].armLen);
  assert.notEqual(varied.Qe1, nominal.Qe1);
  assert.notEqual(varied.kCouple[0], nominal.kCouple[0]);
  const longer = compute({ ...cfg, tuning: { lengthScale: 1.1 } }, {});
  assert.ok(longer.response.metrics.centreF < base.response.metrics.centreF);
});

check('Coupling has the homogeneous-line limits when the arms are far apart', () => {
  // In a homogeneous medium capacitive and inductive coupling are equal. With
  // far arms and negligible bends: opposite U's -> 2*k_line/pi, same U's -> 0.
  const a = { w: 1, armGap: 1000, armLen: 1e7 }, b = { ...a, flipped: true };
  const air = { h: 1, er: 1, t: 0 }, gap = 1, f = 1e6;
  const k = coupledPair(a.w, gap, air, f).coupling;
  near(hairpinCoupling(a, b, gap, air, f).k, 2 * k / Math.PI, 1e-2);
  assert.ok(Math.abs(hairpinCoupling(a, a, gap, air, f).k) < 3e-3);
  near(hairpinCoupling(a, b, gap, air, f).k, hairpinCoupling(b, a, gap, air, f).k);
});

check('Strip solver matches an independent spectral-domain solution', () => {
  // References from a separate spectral Galerkin code, pF/m.
  const close = (got, want) => got.forEach((v, i) => near(v * 1e12, want[i], 4e-3));
  close(stripCapacitance([0, 3], [2.137, 2.137], 1.6, 4.4)[0], [102.0901, -16.8966]);
  close(stripCapacitance([0, 4.294], [2.137, 2.137], 1.6, 4.4)[0], [98.4148, -6.1604]);
  close(stripCapacitance([0, 2.437, 6.7, 9.137], Array(4).fill(2.137), 1.6, 10.5)[0], [245.7648, -65.0012, -0.6628, -0.2829]);
  assert.throws(() => stripCapacitance([0, 1], [2, 2], 1.6, 4.4), /gaps/);
});

check('Bend extension follows the magnetostatic reference', () => {
  // [w/h, slot/h, extension/h] from a separate stream-function solution.
  for (const [w, armGap, want] of [[0.25, 0.5, 0.462], [1, 0.2, 0.440], [1, 1, 1.136], [1.5, 0.5, 0.894], [2.5, 2, 2.684], [4, 0.5, 1.811]]) {
    near(hairpinBendExtension({ w: w * 1.6, armGap: armGap * 1.6 }, 1.6), want * 1.6, 0.05);
  }
});

check('The far arm of a narrow U cancels coupling, and synthesis closes the gaps to make up for it', () => {
  const u = (armGap) => ({ w: 2.137, armGap, armLen: 13 });
  const k = (armGap) => hairpinCoupling(u(armGap), { ...u(armGap), flipped: true }, 2.157, sub, 2.4e9).k;
  assert.ok(k(0.3) < 0.75 * k(8), `${k(0.3)} against ${k(8)}`);
  const narrow = compute({ ...cfg, hairpinGap: 0.3 }, {}).design, wide = compute({ ...cfg, hairpinGap: 1.5 }, {}).design;
  assert.equal(narrow.resonators[0].armGap, 0.3);
  for (const d of [narrow, wide]) d.kCouple.forEach((v, i) => near(v, d.targetCouplings[i], 1e-3));
  assert.ok(narrow.resonators[1].gapLeft < wide.resonators[1].gapLeft);
});

check('Lossless response conserves power and removes per-resonator loss', () => {
  assert.ok(base.response.metrics.insertionLoss > 1);
  assert.ok(base.ideal.metrics.insertionLoss < 1e-6);
  base.ideal.s21db.forEach((v, i) => near(10 ** (v / 10) + 10 ** (base.ideal.s11db[i] / 10), 1, 1e-8));
  assert.ok(charts(cfg, base).some((c) => c.title === 'Hairpin estimate against the lumped prototype'));
});

check('Unreachable geometry and process-limited taps/gaps are exposed', () => {
  for (const edges of [[0, 2e9], [2e9, 2e9], [2e9, Infinity]]) {
    assert.throws(() => hairpin({ response: 'chebyshev', order: 3, ripple: 0.1, f1: edges[0], f2: edges[1] }, sub));
  }
  assert.throws(() => compute({ ...cfg, f1: 19e9, f2: 20e9 }, {}), /too short/);
  const narrow = compute({ ...cfg, f1: 2.399e9, f2: 2.401e9 }, {});
  assert.ok(narrow.review.some((n) => n.text.includes('tap was limited')));
  assert.ok(narrow.design.Qe1 < narrow.design.targetQe[0]);
  const limited = compute({ ...cfg, minGap: 5 }, {});
  assert.ok(limited.review.some((n) => n.text.includes('cannot reach')));
  assert.ok(limited.design.resonators.every((r) => r.gapLeft >= 5));
  const tuned = compute({ ...cfg, tuning: { gapScale: 0.01 } }, {});
  assert.ok(tuned.review.some((n) => n.level === 'error' && n.text.includes('gap')));
});

check('Direct synthesis and workspace computation share one response model', () => {
  const direct = respond(synth(cfg), { f0: base.response.freqs[0], f1: base.response.freqs.at(-1), points: cfg.points });
  direct.s21db.forEach((v, i) => near(v, base.response.s21db[i], 1e-8));
});

console.log(`\n${count} hairpin checks passed`);
