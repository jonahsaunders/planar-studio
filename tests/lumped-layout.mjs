/* Physical-copper regressions, independent of the circuit response model.
   Run: node tests/lumped-layout.mjs (no third-party packages required). */
import assert from 'node:assert/strict';
import { defaults, compute } from '../web/js/ws/filter.js';
import { coilGeom, defaultContext, interdigitalGeom, plateGeom } from '../web/js/engine/filtergeom.js';
import { segmentDistance } from '../web/js/engine/boardcheck.js';
import { toKicad, boundsCopper } from '../web/js/engine/artwork.js';
import { exportKicadPcb } from '../web/js/engine/exporters.js';

const eps = 1e-7;
const routeRoles = new Set(['route', 'link', 'par-link', 'spine', 'feed', 'coil-return', 'gnd-drop', 'gnd-rail']);
const distance = (a, b) => {
  let d = Infinity;
  for (let i = 1; i < a.pts.length; i++) for (let j = 1; j < b.pts.length; j++) {
    d = Math.min(d, segmentDistance(a.pts[i - 1], a.pts[i], b.pts[j - 1], b.pts[j]));
  }
  return d;
};
const gap = (a, b) => distance(a, b) - (a.width + b.width) / 2;
const samePoint = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < eps;
let checks = 0;
function check(name, fn) { fn(); checks++; console.log(`  ok ${name}`); }

function assertRouting(art) {
  const fingers = art.tracks.filter(t => t.role.startsWith('idc-finger'));
  // Different components may have the same orientation, so test every pair.
  for (let i = 0; i < fingers.length; i++) for (let j = i + 1; j < fingers.length; j++) {
    const a = fingers[i], b = fingers[j];
    if (a.layer === b.layer) assert.ok(gap(a, b) > eps, 'Capacitor fingers touch or cross');
  }
  const routes = art.tracks.filter(t => routeRoles.has(t.role));
  const coils = art.tracks.filter(t => t.role === 'coil');
  const leads = art.tracks.filter(t => t.role === 'coil-lead');
  for (const a of routes) {
    for (const b of coils) if (a.layer === b.layer) {
      assert.ok(gap(a, b) >= -eps, `${a.role} cuts through a winding`);
    }
    // A wire may join its own terminal, but must not run over the other lead.
    for (const b of leads) if (a.layer === b.layer && gap(a, b) < -eps) {
      assert.ok(a.pts.some(p => samePoint(p, b.pts.at(-1))), `${a.role} crosses an unrelated coil lead`);
    }
    for (const b of fingers) if (a.layer === b.layer) {
      // Contacts at an electrode spine are intentional; crossing the finger
      // interior is not. Trim only the small endpoint contact neighborhoods.
      const [p, q] = b.pts, len = Math.hypot(q[0] - p[0], q[1] - p[1]);
      const trim = (a.width + b.width) / 2 + 0.01;
      if (len <= 2 * trim) continue;
      const inside = { ...b, pts: [p.map((v, i) => v + (q[i] - v) * trim / len), q.map((v, i) => v + (p[i] - v) * trim / len)] };
      assert.ok(gap(a, inside) >= -eps, `${a.role} crosses capacitor fingers`);
    }
  }
  // Through vias must escape the plate on BOTH layers before changing layers.
  const plates = art.tracks.filter(t => t.role === 'plate-a' || t.role === 'plate-b');
  for (const v of art.vias.filter(v => v.role === 'plate-escape')) {
    for (const p of plates) {
      const hole = { pts: [[v.x, v.y], [v.x, v.y]], width: v.diameter };
      assert.ok(gap(hole, p) >= 0.2 - eps, 'Plate escape via shorts/approaches a plate');
    }
  }
  // P2 must be beyond the last component, not inside a giant shunt capacitor.
  const components = { ...art, tracks: art.tracks.filter(t => !routeRoles.has(t.role)), pads: [], vias: [], outline: [] };
  assert.ok(boundsCopper(components).x1 < art.ports[1].x, 'Component extends beyond P2');
  const rail = art.tracks.find(t => t.role === 'gnd-rail');
  if (rail) {
    const copper = { ...art, tracks: art.tracks.filter(t => !['gnd-rail', 'gnd-drop'].includes(t.role)), vias: [], pads: [], outline: [] };
    assert.ok(rail.pts[0][1] + rail.width / 2 <= boundsCopper(copper).y0 - 0.2 + eps, 'Ground rail overlaps component copper');
  }
}

for (const capStyle of ['interdigital', 'plate']) {
  for (const band of ['lowpass', 'highpass', 'bandpass', 'bandstop']) {
    for (const seriesFirst of [true, false]) {
      check(`${capStyle}, ${band}, ${seriesFirst ? 'series' : 'shunt'} first: physical routing`, () => {
        const cfg = { ...defaults(), capStyle, band, seriesFirst, response: 'butterworth', f1: 90e6, f2: 110e6 };
        assertRouting(compute(cfg, {}, { quick: true }).art);
      });
    }
  }
}

for (const order of [3, 7]) check(`Narrow band-pass, order ${order}: oversized capacitors stay in their slots`, () => {
  assertRouting(compute({ ...defaults(), order, band: 'bandpass', response: 'chebyshev', f1: 95e6, f2: 105e6 }, {}, { quick: true }).art);
});

check('Wires into a coil stay clear of the via at its other end', () => {
  // Both ends of a shunt inductor share the ground net, so DRC cannot see a
  // wire that touches the far via and bypasses the winding.
  let pairs = 0;
  for (const band of ['lowpass', 'highpass', 'bandpass', 'bandstop']) for (const capStyle of ['interdigital', 'plate']) {
    for (const seriesFirst of [true, false]) for (const [traceW, viaPad, padSize] of [[0.3, 0.6, 1.4], [0.6, 0.9, 0.8], [0.15, 0.9, 0.8]]) {
      const cfg = { ...defaults(), band, capStyle, seriesFirst, order: 3, f1: 90e6, f2: 110e6, coilDiameter: 20, traceW, viaPad, padSize };
      const { art } = compute(cfg, {}, { quick: true });
      if (art.meta.routingError) continue;
      for (const v of art.vias.filter(item => item.role === 'coil-return-via')) {
        const hole = { pts: [[v.x, v.y], [v.x, v.y]], width: v.diameter };
        for (const t of art.tracks.filter(item => routeRoles.has(item.role) && item.layer === cfg.rfSignalLayer)) {
          if (t.pts.some(p => samePoint(p, [v.x, v.y]))) continue;
          pairs++;
          assert.ok(gap(hole, t) >= 0.15 - eps, `${band} ${capStyle}: ${t.role} is ${gap(hole, t).toFixed(3)} mm from a coil via`);
        }
      }
    }
  }
  assert.ok(pairs > 100);
});

check('A single small loop clears its own via and reports the inductance it reaches', () => {
  for (const nH of [0.5, 2, 5, 7, 20]) {
    const g = coilGeom(defaultContext({ traceW: 0.3, coilDiameter: 10 }), nH * 1e-9);
    assert.ok(!g.coil.routingError && !g.coil.narrowGap);
    const [hole] = g.art.vias.filter(v => v.role === 'coil-via');
    for (const { pts, width } of g.art.tracks.filter(t => t.role === 'coil')) {
      const path = samePoint(pts[0], [hole.x, hole.y]) ? pts : pts.slice().reverse();
      let run = 0;
      for (let i = 1; i < path.length; i++) {
        run += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
        if (run < 1.5) continue;
        const space = segmentDistance(path[i - 1], path[i], [hole.x, hole.y], [hole.x, hole.y]) - (width + hole.diameter) / 2;
        assert.ok(space >= 0.1 - 1e-6, `${nH} nH loop is ${space.toFixed(3)} mm from its own via`);
      }
    }
    assert.equal(g.art.notes.some(n => /smallest coil/.test(n.text)), g.analysis.L > 1.05e-9 * nH);
  }
});

check('IDC physical end gaps include round trace caps', () => {
  const ctx = defaultContext({ fingerW: 0.2, fingerG: 0.2, traceW: 0.3 });
  const { art } = interdigitalGeom(ctx, 100e-12);
  for (const f of art.tracks.filter(t => t.role.startsWith('idc-finger'))) {
    const other = art.tracks.find(t => t.role === (f.role.endsWith('-a') ? 'idc-spine-b' : 'idc-spine-a'));
    assert.ok(gap(f, other) >= ctx.fingerG - eps, 'Rounded finger tip violates its configured end gap');
  }
});

check('KiCad placement payload preserves the checked geometry and adds no crossings', () => {
  const { art } = compute({ ...defaults(), band: 'bandpass', response: 'butterworth', f1: 90e6, f2: 110e6 }, {}, { quick: true });
  const placed = toKicad(art, { tolerance: 0 });
  assert.equal(placed.tracks.length, art.tracks.length);
  placed.tracks.forEach((t, i) => {
    assert.equal(t.layer, art.tracks[i].layer);
    assert.equal(t.width, art.tracks[i].width);
    assert.equal(t.pts.length, art.tracks[i].pts.length);
    t.pts.forEach(([x, y], j) => assert.ok(samePoint([x, -y], art.tracks[i].pts[j])));
  });
  const pcb = exportKicadPcb(art, { name: 'layout-regression', tolerance: 0 });
  assert.match(pcb, /\(kicad_pcb/);
  assert.match(pcb, /\(segment/);
});
check('Layered plates have real exported copper and the model uses its physical area', () => {
  const { art, model } = plateGeom(defaultContext(), 10e-12);
  assert.equal((exportKicadPcb(art).match(/\(segment /g) || []).length, 2);
  assert.ok(art.tracks.every(t => !samePoint(...t.pts)));
  const { pts: [a, b], width } = art.tracks[0];
  const area = Math.PI * width ** 2 / 4 + width * Math.hypot(b[0] - a[0], b[1] - a[1]);
  assert.ok(Math.abs(model.area - area) < 1e-8);
});
check('Lumped coils connect back to the route layer and shunt capacitor electrodes keep separate nets', () => {
  const { art } = compute(defaults(), {}, { quick: true });
  const left = art.tracks.filter(item => item.role === 'idc-spine-a');
  const right = art.tracks.filter(item => item.role === 'idc-spine-b');
  assert.ok(left.length && left.every(t => t.net === 'RF'));
  assert.ok(right.length && right.every(t => t.net === 'GND'));
  const ends = art.tracks.filter(t => t.role === 'coil-lead' && t.layer === 'B.Cu');
  assert.ok(ends.length);
  for (const end of ends) assert.ok(art.vias.some(v => v.role === 'coil-return-via'
    && v.net === end.net && samePoint([v.x, v.y], end.pts.at(-1))));
});
check('Common-mode choke has four isolated layer-specific terminals and uses realized inductance', () => {
  const result = compute({ ...defaults(), family: 'emi', emiTopology: 'cm' }, {});
  assert.equal(result.art.vias.length, 0);
  assert.deepEqual(result.art.pads.map(p => [p.layer, p.net, p.drill]),
    [['F.Cu', 'RF_1', 0], ['F.Cu', 'RF_1', 0], ['B.Cu', 'RF_2', 0], ['B.Cu', 'RF_2', 0]]);
  assert.equal(result.art.meta.placed[0].realised.L, result.art.meta.windingInductance * (1 + result.design.coupling));
  assert.match(exportKicadPcb(result.art), /\(pad "4" smd/);
});
check('Unreachable IDC targets produce bounded artwork and a saturation warning', () => {
  const request = 10e-6;
  const result = interdigitalGeom(defaultContext(), request);
  assert.ok(result.fingers <= 48 && result.overlap <= 400 && result.model.C < request);
  assert.ok(result.art.notes.some(note => /layout limits/.test(note.text)));
});
check('Stack-aware plates use the dielectric gap between their actual copper layers', () => {
  const ctx = defaultContext({ layers: ['F.Cu', 'In1.Cu', 'B.Cu'],
    copperStack: [{ name: 'F.Cu', centerHeightMm: 0.0175, thicknessMm: 0.035 },
      { name: 'In1.Cu', centerHeightMm: 0.1375, thicknessMm: 0.035 }] });
  assert.ok(Math.abs(plateGeom(ctx, 10e-12).model.h - 0.085) < eps);
});
check('Distributed exports include routed reference copper and board edges', () => {
  for (const family of ['stepped', 'edgeCoupled', 'hairpin', 'interdigital']) {
    const { art } = compute({ ...defaults(), family, order: 2, fc: 2e9,
      band: family === 'stepped' ? 'lowpass' : 'bandpass', rfSignalLayer: 'B.Cu', rfReferenceLayer: 'In1.Cu' }, {}, { quick: true });
    const pcb = exportKicadPcb(art);
    assert.match(pcb, /\(layer "Edge\.Cuts"\)/);
    assert.match(pcb, /\(zone .*\(layer "In1\.Cu"\)/);
    assert.match(pcb, /\(pad "G1" thru_hole/);
    assert.match(pcb, /\(pad "G2" thru_hole/);
  }
});
check('Interdigital draws and models different taps on an asymmetric fixed design', () => {
  const cfg = { ...defaults(), family: 'interdigital', order: 2, ripple: 0.5, band: 'bandpass' };
  const { nominal } = compute(cfg, {}, { quick: true });
  const fixedDesign = { ...nominal, tapOut: { ...nominal.tapOut, length: 1.2 * nominal.tapOut.length } };
  const { art, design } = compute(cfg, {}, { quick: true, fixedDesign });
  const [input, output] = art.ports;
  assert.ok(Math.abs(design.tap.length - design.tapOut.length) > 0.1);
  assert.notEqual(design.elements[0].J, design.elements.at(-1).J);
  assert.ok(Math.abs(input.y - design.tap.length) < eps);
  assert.ok(Math.abs(output.y - (design.resonators.at(-1).length - design.tapOut.length)) < eps);
  assert.ok(art.pads.every(p => p.drill === 0), 'Tap pads must not connect directly to the reference plane');
  assert.ok(art.tracks.some(t => t.role === 'rail-return' && t.layer === 'B.Cu'));
});
check('Stepped sections keep their modelled width along their whole length', () => {
  for (const cfg of [{}, { subH: 0.2 }, { fc: 5e9, subH: 0.8 }, { seriesFirst: false }, { feedLength: 0 }]) {
    const { art, design, ctx } = compute({ ...defaults(), family: 'stepped', fc: 2e9, ...cfg }, {}, { quick: true });
    // Half height of the copper at one x, counting every round track end.
    const reach = x => Math.max(...art.tracks.flatMap(t => t.pts.slice(1).map((q, i) => {
      const p = t.pts[i], r = t.width / 2, lo = Math.min(p[0], q[0]), hi = Math.max(p[0], q[0]);
      const off = Math.max(lo - x, x - hi, 0);
      return off < r ? Math.max(p[1], q[1]) + Math.sqrt(r * r - off * off) : 0;
    })));
    let x = ctx.feedLength;
    design.sections.forEach((s, i) => {
      const margin = s.role === 'L' ? s.w : 0.13 * s.length;
      for (const at of [x + margin, x + s.length / 2, x + s.length - margin]) {
        assert.ok(Math.abs(2 * reach(at) - s.w) < 0.02 * s.w, `section ${i + 1} at ${at}: ${2 * reach(at)} against ${s.w}`);
      }
      x += s.length;
    });
    // Every track must touch the rest, or the line is broken.
    const joined = new Set([0]);
    for (let grew = true; grew;) {
      grew = false;
      art.tracks.forEach((t, i) => {
        if (joined.has(i) || ![...joined].some(j => gap(t, art.tracks[j]) < -1e-3)) return;
        joined.add(i); grew = true;
      });
    }
    assert.equal(joined.size, art.tracks.length);
  }
});
check('Open ends are shortened in copper and counted in the response', () => {
  const base = { ...defaults(), family: 'edgeCoupled', band: 'bandpass', order: 3 };
  const { art, design, ideal } = compute(base, {});
  const strips = art.tracks.filter(t => t.role === 'resonator' && t.index === 2);
  const drawn = Math.max(...strips.flatMap(t => t.pts.map(p => p[0]))) - Math.min(...strips.flatMap(t => t.pts.map(p => p[0])));
  const [a, b] = design.sections.slice(1, 3);
  assert.ok(a.openEnd > 1 && Math.abs(drawn - (a.length + b.length - a.openEnd - b.openEnd)) < eps);
  // A design saved without the correction was drawn too long, so it runs low.
  const fixedDesign = JSON.parse(JSON.stringify(compute(base, {}).nominal));
  fixedDesign.sections.forEach(s => { delete s.openEnd; });
  assert.ok(compute({ ...base, fixedDesign }, {}).ideal.metrics.centreF < 0.95 * ideal.metrics.centreF);
});
check('Interdigital resonators allow for the ground via and open end', () => {
  const base = { ...defaults(), family: 'interdigital', band: 'bandpass', order: 3 };
  const thin = compute({ ...base, viaDrill: 0.2 }, {}), wide = compute({ ...base, viaDrill: 0.8 }, {});
  assert.ok(thin.design.quarter < wide.design.quarter && wide.design.quarter < thin.design.msRes.lambda / 4 - 1);
  for (const r of [thin, wide]) {
    assert.ok(Math.abs(r.ideal.metrics.centreF / r.design.f0 - 1) < 2e-3);
    r.design.gaps.forEach(g => assert.ok(Math.abs(g.actualK / g.k - 1) < 1e-3));
  }
});
check('Edge-coupled section copper uses the two widths assumed by the response', () => {
  const { art, design, ctx } = compute({ ...defaults(), family: 'edgeCoupled', band: 'bandpass', order: 5 }, {}, { quick: true });
  for (const [i, section] of design.sections.entries()) {
    const pair = art.tracks.filter(t => t.section === i);
    assert.equal(pair.length, 2);
    assert.ok(pair.every(t => t.width === section.w));
    assert.ok(Math.abs(Math.abs(pair[0].pts[0][1] - pair[1].pts[0][1]) - section.w - section.s) < eps);
  }
  const strips = art.tracks.filter(t => t.section != null);
  for (const [i, strip] of strips.entries()) for (const other of strips.slice(i + 1)) {
    if (strip.index !== other.index) assert.ok(gap(strip, other) >= ctx.clearance - eps);
  }
});
console.log(`\n${checks} filter-layout checks passed`);
