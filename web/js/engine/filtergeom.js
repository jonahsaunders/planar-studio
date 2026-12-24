/* ============================================================================
   FILTER LAYOUT — synthesised networks into copper.

   Every generator returns an `artwork` and takes the same context: the layer
   names of the real board, the process minimums, and the substrate. They share
   one layout discipline:

     • The signal runs left to right along y = 0. Port 1 is at the left edge,
       port 2 at the right. Whatever the topology, the thing plugs into a board
       the same way.
     • Ground, where a topology needs it, is a rail below the signal at a fixed
       offset, stitched with vias.
     • Nothing crosses. Series elements sit above the spine, shunt elements
       below it, and the two never share an x-range — which is what makes the
       result routable on one copper layer without an underpass.

   The layouts are the textbook forms, not optimised ones. A parallel-coupled
   filter built from first-order synthesis lands maybe 20 % wide in bandwidth
   and a percent or two low in centre frequency; that is a property of the
   synthesis, not of the drawing, and the response plot shows it honestly
   rather than quietly retuning the geometry to hide it.
   ========================================================================= */

import {
  artwork, track, via, pad, label, run, rect, fillRect, uBend,
  merge, transform, defaultNet, boundsCopper,
} from './artwork.js';
import { buildCoil, analyse, solveCoilForL, narrowGapNote } from './coil.js';
import { interdigitalCap, interdigitalFingersFor, plateAreaFor, microstrip } from './microstrip.js';

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);

/* --------------------------------------------------------------------------
   Context defaults
   ----------------------------------------------------------------------- */

export function defaultContext(over = {}) {
  return {
    layers: ['F.Cu', 'B.Cu'],
    signalLayer: 'F.Cu',
    groundLayer: 'B.Cu',
    net: 'RF',
    gndNet: 'GND',
    traceW: 0.25,
    clearance: 0.2,
    minTrace: 0.15,
    viaDrill: 0.3,
    viaPad: 0.6,
    padSize: 1.6,
    padDrill: 0.8,
    feedLength: 3.0,
    railGap: 2.0,          // clearance between the lowest copper and the rail
    railWidth: 1.2,
    // Substrate
    h: 1.6, er: 4.4, t: 0.035, tanD: 0.02, minGap: 0.15,
    boardT: 1.6, copperOz: 1.0,
    // Lumped realisation
    capStyle: 'interdigital',   // or 'plate'
    fingerW: 0.25, fingerG: 0.25, capOverlap: 3.0,
    coilShape: 'racetrack', coilLayers: 2, coilDiameter: 6.0,
    ...over,
  };
}

/* --------------------------------------------------------------------------
   Small routing helpers. An L-route is two segments; nothing here needs more.
   ----------------------------------------------------------------------- */

function lroute(x0, y0, x1, y1, vertFirst) {
  if (Math.abs(x0 - x1) < 1e-9) return [[x0, y0], [x1, y1]];
  if (Math.abs(y0 - y1) < 1e-9) return [[x0, y0], [x1, y1]];
  return vertFirst
    ? [[x0, y0], [x0, y1], [x1, y1]]
    : [[x0, y0], [x1, y0], [x1, y1]];
}

/* Tapped feed ending on a resonator arm's centreline.
   Track ends are round, so a feed wider than the arm would bulge out of its
   far side: into a hairpin's own slot, or the gap to the next resonator. Stop
   the wide copper flush with that edge and finish on a neck of the arm width. */
function tappedFeed(A, ctx, { x, y, sign, armW, feedW, length, port, padDrill = 0, net = null, referenceSignal = false }) {
  const L = ctx.signalLayer;
  const opt = { port, net, ...(referenceSignal ? { referenceSignal } : {}) };
  const neck = Math.max(0, (feedW - armW) / 2);
  const offset = Math.max(length, neck > 0 ? neck + 0.1 : 0, (ctx.padSize - armW) / 2);
  const portX = x + sign * offset;
  if (neck > 0) A.tracks.push(track(L, armW, run(x + sign * neck, y, x, y), { role: 'feed-transition', ...opt }));
  A.tracks.push(track(L, feedW, run(portX, y, x + sign * neck, y), { role: 'feed', ...opt }));
  A.ports.push({ x: portX, y, name: `P${port}`, angle: sign < 0 ? Math.PI : 0, net: net || ctx.gndNet });
  A.pads.push(pad(portX, y, { w: ctx.padSize, drill: padDrill, layer: L, number: String(port), role: 'port', net }));
}

/* --------------------------------------------------------------------------
   1.  STEPPED-IMPEDANCE LOW-PASS
   ----------------------------------------------------------------------- */

export function layoutStepped(design, ctx) {
  const A = artwork({ name: 'stepped-lpf', kind: 'filter', topology: 'stepped' });
  const L = ctx.signalLayer;
  const feedW = design.feed.w;
  let x = 0;
  /* A single wide track would end in half circles that cover most of the narrow
     sections beside it. Outline each wide section with a narrower track, fill
     it, and run a thin track down the middle to overlap both neighbors. */
  const joinW = Math.min(feedW, ...design.sections.map((s) => s.w));
  const solid = (x0, x1, w, role) => {
    A.tracks.push(track(L, joinW, run(x0, 0, x1, 0), { role }));
    if (w <= joinW * 1.01 || !(x1 > x0)) return;
    const pen = Math.min(w, x1 - x0) / 8, l = x0 + pen / 2, r = x1 - pen / 2, top = (w - pen) / 2;
    A.tracks.push(track(L, pen, rect(l, -top, r, top), { role }));
    const rows = Math.ceil(2 * top / (0.8 * pen));
    for (let i = 1; i < rows; i++) A.tracks.push(track(L, pen, run(l, -top + 2 * top * i / rows, r, -top + 2 * top * i / rows), { role }));
  };

  solid(x, x + ctx.feedLength, feedW, 'feed');
  A.ports.push({ x, y: 0, name: 'P1', angle: Math.PI });
  A.pads.push(pad(x, 0, { w: ctx.padSize, drill: ctx.padDrill, layer: L, number: '1', role: 'port' }));
  x += ctx.feedLength;

  design.sections.forEach((s, i) => {
    if (s.role === 'L') A.tracks.push(track(L, s.w, run(x, 0, x + s.length, 0), { role: 'high-Z' }));
    else solid(x, x + s.length, s.w, 'low-Z');
    A.labels.push(label(x + s.length / 2, s.w / 2 + 0.6, `${s.role}${i + 1} ${s.Z.toFixed(0)}Ω`, { size: 0.7 }));
    x += s.length;
  });

  solid(x, x + ctx.feedLength, feedW, 'feed');
  x += ctx.feedLength;
  A.ports.push({ x, y: 0, name: 'P2', angle: 0 });
  A.pads.push(pad(x, 0, { w: ctx.padSize, drill: ctx.padDrill, layer: L, number: '2', role: 'port' }));

  defaultNet(A, ctx.net);
  A.notes.push({
    level: 'info',
    text: 'Stepped-impedance sections are lumped approximations. The corner sits a little high and the '
      + 'stopband re-enters near the first section resonance; the response plot shows both.',
  });
  return A;
}

/* --------------------------------------------------------------------------
   2.  PARALLEL EDGE-COUPLED BAND-PASS

   n+1 coupled sections, n resonators. Resonator j is one continuous
   half-wavelength line spanning sections j-1 and j; consecutive resonators
   step down in y by (w + s) so each adjacent pair overlaps for exactly one
   section length. That staircase is the whole layout.
   ----------------------------------------------------------------------- */

export function layoutEdgeCoupled(design, ctx) {
  const A = artwork({ name: 'edge-coupled-bpf', kind: 'filter', topology: 'edgeCoupled' });
  const L = ctx.signalLayer;
  const S = design.sections;                  // length n+1
  const n = S.length - 1;                     // resonator count
  const feedW = design.feed.w;

  // x where each section starts
  const X = [0];
  for (let k = 0; k < S.length; k++) X.push(X[k] + S[k].length);

  // y of each conductor: conductor k and k+1 are the pair of section k
  const Y = [0];
  for (let k = 0; k < S.length; k++) Y.push(Y[k] - (S[k].w + S[k].s));
  const clearance = Math.max(ctx.clearance, ctx.minGap);
  // KiCad track ends are round. Set a wider shoulder back from the end
  // of its neighboring strip so the outer copper, not just the centerlines,
  // clears the specified gap.
  const setback = (wide, narrowSection) => {
    const pitch = narrowSection.w + narrowSection.s;
    const needed = clearance + (wide + narrowSection.w) / 2;
    return needed > pitch ? Math.sqrt(needed ** 2 - pitch ** 2) + 0.01 : 0;
  };

  // Conductor 0 is the input feed line, conductors 1..n the resonators,
  // conductor n+1 the output feed line.
  for (let i = 0; i <= n + 1; i++) {
    // Open ends stop short by the length their fringing adds electrically.
    const xStart = i === 0 ? X[0] : X[i - 1] + (S[i - 1].openEnd || 0);
    const xEnd = i === n + 1 ? X[n] + S[n].length : X[i] + S[i].length - (S[i].openEnd || 0);
    const role = (i === 0 || i === n + 1) ? 'feed-coupled' : 'resonator';
    const net = i === 0 ? `${ctx.net}_IN` : i === n + 1 ? `${ctx.net}_OUT` : null;
    if (role === 'resonator') {
      const left = S[i - 1], right = S[i];
      const shift = right.w > left.w ? setback(right.w, left) : right.w < left.w ? -setback(left.w, right) : 0;
      const junction = X[i] + shift;
      if (junction <= xStart || junction >= xEnd) {
        A.meta.routingError ||= 'A coupled-line section is too short for a clear width transition at this gap.';
      }
      const split = junction > xStart && junction < xEnd ? junction : X[i];
      A.tracks.push(track(L, left.w, run(xStart, Y[i], split, Y[i]), { role, index: i, section: i - 1, net }));
      A.tracks.push(track(L, right.w, run(split, Y[i], xEnd, Y[i]), { role, index: i, section: i, net }));
      A.labels.push(label((xStart + xEnd) / 2, Y[i] + Math.max(S[i - 1].w, S[i].w) / 2 + 0.5, `R${i}`, { size: 0.7 }));
    } else {
      const section = i === 0 ? 0 : n;
      A.tracks.push(track(L, S[section].w, run(xStart, Y[i], xEnd, Y[i]), { role, index: i, section, net }));
    }
  }

  // Feed lines: in at the left end of conductor 0, out at the right end of the
  // last conductor.
  const inX = X[0], inY = Y[0];
  const inputNet = `${ctx.net}_IN`, outputNet = `${ctx.net}_OUT`;
  const outX = X[n] + S[n].length, outY = Y[n + 1];
  [[inX, inY, S[0], -1, inputNet], [outX, outY, S[n], 1, outputNet]].forEach(([x, y, section, sign, net], i) => {
    const neck = feedW > section.w ? setback(feedW, section) : 0;
    const padSetback = setback(ctx.padSize, section);
    const portX = x + sign * Math.max(ctx.feedLength, neck + 0.1, padSetback);
    if (neck > 0) A.tracks.push(track(L, section.w, run(x, y, x + sign * neck, y), { role: 'feed-transition', net }));
    A.tracks.push(track(L, feedW, run(x + sign * neck, y, portX, y), { role: 'feed', net }));
    A.ports.push({ x: portX, y, name: 'P' + (i + 1), angle: i ? 0 : Math.PI, net });
    A.pads.push(pad(portX, y, { w: ctx.padSize, drill: ctx.padDrill, layer: L, number: String(i + 1), role: 'port', net }));
  });

  for (let k = 0; k < S.length; k++) {
    A.labels.push(label(X[k] + S[k].length / 2, (Y[k] + Y[k + 1]) / 2, `${S[k].s.toFixed(2)}`, { size: 0.55, layer: 'F.SilkS' }));
  }

  A.notes.push({
    level: 'info',
    text: 'The circuit model uses uniform coupled sections with distinct even- and odd-mode velocities. '
      + 'It approximates width transitions and omits fringing and nonadjacent coupling.',
  });
  return A;
}

/* --------------------------------------------------------------------------
   3.  HAIRPIN BAND-PASS

   Alternating half-wave U resonators. Tap positions and bend lengths use the
   same conventions as the geometry-based narrowband response model.
   ----------------------------------------------------------------------- */

export function layoutHairpin(design, ctx) {
  const A = artwork({ name: 'hairpin-bpf', kind: 'filter', topology: 'hairpin' });
  const L = ctx.signalLayer;
  const R = design.resonators;
  if (!R || !R.length) return A;
  const inputNet = R.length === 1 ? ctx.net : `${ctx.net}_IN`;
  const outputNet = R.length === 1 ? ctx.net : `${ctx.net}_OUT`;

  let x = 0;
  const centres = [];
  R.forEach((r, i) => {
    const half = (r.armGap + r.w) / 2;
    const xc = x + r.span / 2;
    centres.push(xc);

    const xa = xc - half, xb = xc + half;
    const net = i === 0 ? inputNet : i === R.length - 1 ? outputNet : null;
    // Reflect alternating U's so adjacent-arm electric/magnetic coupling adds.
    A.tracks.push(track(L, r.w, run(xa, 0, xa, r.armLen), { role: 'hairpin-arm', index: i, net }));
    A.tracks.push(track(L, r.w, run(xb, 0, xb, r.armLen), { role: 'hairpin-arm', index: i, net }));
    const bend = r.flipped ? uBend(xa, xb, 0).map(([x, y]) => [x, -y]) : uBend(xa, xb, r.armLen);
    A.tracks.push(track(L, r.w, bend, { role: 'hairpin-bend', index: i, net }));
    A.labels.push(label(xc, r.flipped ? r.armLen + 1.2 : -1.2, `R${i + 1}`, { size: 0.7 }));

    // Physical edge-to-edge gap to the next resonator.
    const gap = i < R.length - 1 ? R[i + 1].gapLeft : 0;
    x += r.span + gap;
  });

  // Tapped feeds on the outer arms of the first and last resonators.
  const first = R[0], last = R[R.length - 1];
  const inTap = design.tapPositions[0];
  const outTap = design.tapPositions[1];
  const xIn = centres[0] - (first.armGap + first.w) / 2;
  const xOut = centres[centres.length - 1] + (last.armGap + last.w) / 2;

  tappedFeed(A, ctx, { x: xIn, y: inTap.y, sign: -1, armW: first.w, feedW: design.feed.w,
    length: ctx.feedLength, port: 1, padDrill: ctx.padDrill, net: inputNet });
  tappedFeed(A, ctx, { x: xOut, y: outTap.y, sign: 1, armW: last.w, feedW: design.feed.w,
    length: ctx.feedLength, port: 2, padDrill: ctx.padDrill, net: outputNet });

  A.notes.push({
    level: 'info',
    text: `Tap distances from the resonator midpoint: ${inTap.distance.toFixed(2)} / ${outTap.distance.toFixed(2)} mm; `
      + `estimated external Q (in / out): ${inTap.Qe.toFixed(1)} / ${outTap.Qe.toFixed(1)}.`,
  });
  return A;
}

/* --------------------------------------------------------------------------
   4.  INTERDIGITAL BAND-PASS

   Quarter-wave resonators grounded at alternating ends. Half the length of an
   edge-coupled filter and with no spurious response at 2·f₀ — paid for with a
   via to ground under every resonator.
   ----------------------------------------------------------------------- */

export function layoutInterdigital(design, ctx) {
  const A = artwork({ name: 'interdigital-bpf', kind: 'filter', topology: 'interdigital' });
  const L = ctx.signalLayer;
  const R = design.resonators;
  const len = design.quarter;
  const railW = ctx.railWidth;
  const railGap = Math.max(ctx.railGap, design.groundStub || 0, (railW + Math.max(design.feed.w, ...R.map(r => r.w))) / 2 + ctx.clearance);
  const railLeft = -ctx.feedLength - 1 - (ctx.padSize + railW) / 2 - ctx.clearance;

  let x = 0;
  const centres = [];
  R.forEach((r, i) => {
    const xc = x + r.w / 2;
    centres.push(xc);
    const rlen = r.length || len;
    A.tracks.push(track(L, r.w, run(xc, 0, xc, rlen), { role: 'resonator', index: i, referenceSignal: true }));

    // Grounded end alternates so adjacent resonators couple through their
    // open ends -- that is what makes the structure interdigital rather than
    // combline.
    const groundedAtBottom = i % 2 === 0;
    const gy = groundedAtBottom ? 0 : rlen;
    A.vias.push(via(xc, gy, { drill: ctx.viaDrill, diameter: ctx.viaPad, net: ctx.gndNet, role: 'resonator-ground' }));
    A.labels.push(label(xc, groundedAtBottom ? rlen + 0.9 : -0.9, `R${i + 1}`, { size: 0.6 }));

    const gap = i < R.length - 1 ? design.gaps[i].s : 0;
    x += r.w + gap;
  });

  /* Every resonator is grounded, so DRC sees one net and allows its via to
     touch the open end of the next resonator. That shorts both of them. */
  const viaGap = Math.min(...R.slice(1).map((r, i) =>
    centres[i + 1] - centres[i] - ctx.viaPad / 2 - Math.max(r.w, R[i].w) / 2));
  const viaLimit = Math.min(ctx.clearance, ctx.minGap);
  if (viaGap < viaLimit - 1e-6) {
    A.meta.routingError = `The ground vias ${viaGap > 0 ? `are only ${viaGap.toFixed(3)} mm from` : 'touch'} the next resonator. `
      + `Use a via pad under ${Math.max(0, ctx.viaPad - 2 * (viaLimit - viaGap)).toFixed(2)} mm, a thicker dielectric or a lower resonator impedance.`;
  }

  const xEnd = centres[centres.length - 1] + R[R.length - 1].w / 2;

  // Ground rails top and bottom, stitched.
  for (const [y, tag] of [[-railGap, 'bottom'], [len + railGap, 'top']]) {
    A.tracks.push(track(L, railW, run(railLeft, y, xEnd + ctx.feedLength + 1, y), { role: `rail-${tag}`, net: ctx.gndNet }));
    const stitch = Math.max(2, Math.round((xEnd + 2 * ctx.feedLength) / 4));
    for (let i = 0; i <= stitch; i++) {
      const sx = railLeft + (xEnd + ctx.feedLength + 1 - railLeft) * i / stitch;
      A.vias.push(via(sx, y, { drill: ctx.viaDrill, diameter: ctx.viaPad, net: ctx.gndNet, role: 'stitch' }));
    }
  }
  A.tracks.push(track(ctx.groundLayer, railW, run(railLeft, -railGap, railLeft, len + railGap), { role: 'rail-return', net: ctx.gndNet }));

  // Connect each grounded resonator end to its rail.
  R.forEach((r, i) => {
    const xc = centres[i];
    const bottom = i % 2 === 0;
    const y0 = bottom ? 0 : (r.length || len);
    const y1 = bottom ? -railGap : len + railGap;
    A.tracks.push(track(L, r.w, run(xc, y0, xc, y1), { role: 'ground-stub', net: ctx.gndNet }));
  });

  // Tapped feeds on the first and last resonators.
  const tapIn = design.tap?.length ?? len * 0.25;
  const tapOut = design.tapOut?.length ?? tapIn;
  const inY = tapIn, outY = R.length % 2 === 0 ? (R.at(-1).length || len) - tapOut : tapOut;
  tappedFeed(A, ctx, { x: centres[0], y: inY, sign: -1, armW: R[0].w, feedW: design.feed.w,
    length: ctx.feedLength + 1, port: 1, referenceSignal: true });
  tappedFeed(A, ctx, { x: centres[centres.length - 1], y: outY, sign: 1, armW: R.at(-1).w, feedW: design.feed.w,
    length: ctx.feedLength + 1, port: 2, referenceSignal: true });

  defaultNet(A, ctx.gndNet);

  A.notes.push({
    level: 'warn',
    text: 'The surface-mount taps are DC-connected to ground through the resonators. Add DC blocks where needed. '
      + 'Via and return-path inductance are outside the narrowband model, so verify the real ground connections and response.',
  });
  return A;
}

/* --------------------------------------------------------------------------
   5.  PLANAR PASSIVE COMPONENTS
   ----------------------------------------------------------------------- */

/**
 * Interdigital capacitor as artwork, vertical: comb A spine at the top, comb B
 * spine at the bottom, fingers interleaved between them.
 *
 * Returns {art, width, height, portA, portB, model} where the ports are the
 * mid-points of the two spines.
 */
export function interdigitalGeom(ctx, targetC, opt = {}) {
  if (!(targetC > 0) || !Number.isFinite(targetC)) throw new Error('The capacitor target must be positive and finite.');
  const fw = opt.fingerW || ctx.fingerW;
  const fg = opt.fingerG || ctx.fingerG;
  const spineW = opt.spineW || Math.max(fw, ctx.traceW);
  const endGap = opt.endGap || fg;

  /* Two knobs, used in the order that keeps the comb buildable.

     Finger count is quantised, so it is chosen first, at the nominal overlap;
     if that would need an absurd number of fingers the fingers are lengthened
     instead of running a hundred of them. Then the overlap is trimmed, which
     is continuous, to land the value exactly.

     Without the second step the comb can overshoot badly: after the overlap
     has been multiplied a few times, even the two-finger minimum can be worth
     more than the target, and taking "the nearest finger count" then delivers
     a capacitor 80 % too large with nothing to say about it. */
  const cell = (n, l) => interdigitalCap({
    fingers: n, length: l, width: fw, gap: fg, er: ctx.er, h: ctx.h, t: ctx.t,
  });

  const maxFingers = 48, maxOverlap = 400;
  let overlap = Math.min(maxOverlap, opt.overlap || ctx.capOverlap);
  let fingers = 2;
  for (let attempt = 0; attempt < 5; attempt++) {
    fingers = Math.max(2, interdigitalFingersFor(targetC, {
      length: overlap, width: fw, gap: fg, er: ctx.er, h: ctx.h, t: ctx.t,
    }));
    if (fingers <= maxFingers || overlap === maxOverlap) break;
    overlap = Math.min(maxOverlap, overlap * 1.8);
  }
  fingers = Math.min(fingers, maxFingers);

  // Trim the overlap. Capacitance is very nearly linear in it, so two or three
  // secant steps land inside a fraction of a percent.
  const minOverlap = Math.max(fw, 0.2);
  for (let i = 0; i < 6; i++) {
    const c = cell(fingers, overlap).C;
    if (Math.abs(c / targetC - 1) < 0.005) break;
    const next = clamp(overlap * (targetC / c), minOverlap, maxOverlap);
    if (Math.abs(next - overlap) < 1e-4) break;
    overlap = next;
  }

  const model = cell(fingers, overlap);

  const A = artwork({ name: 'idc', kind: 'component' });
  if (model.C < 0.99 * targetC && fingers >= maxFingers) {
    A.notes.push({ level: 'warn', text: 'The interdigital capacitor reached its layout limits before meeting the requested capacitance.' });
  }
  const L = ctx.signalLayer;
  const pitch = fw + fg;
  const width = fingers * fw + (fingers - 1) * fg;
  const x0 = -width / 2 + fw / 2;
  // Reserve the end gaps outside the modeled overlap, including round caps.
  const yTop = (overlap + 2 * endGap + fw) / 2, yBot = -yTop;

  for (let i = 0; i < fingers; i++) {
    const x = x0 + i * pitch;
    if (i % 2 === 0) A.tracks.push(track(L, fw, run(x, yBot + endGap + fw / 2, x, yTop), { role: 'idc-finger-a' }));
    else A.tracks.push(track(L, fw, run(x, yBot, x, yTop - endGap - fw / 2), { role: 'idc-finger-b' }));
  }
  const spineA = yTop + spineW / 2;
  const spineB = yBot - spineW / 2;
  A.tracks.push(track(L, spineW, run(-width / 2, spineA, width / 2, spineA), { role: 'idc-spine-a' }));
  A.tracks.push(track(L, spineW, run(-width / 2, spineB, width / 2, spineB), { role: 'idc-spine-b' }));

  return {
    art: A,
    width, height: spineA - spineB,
    portA: [0, spineA], portB: [0, spineB],
    model, fingers, overlap,
    kind: 'interdigital',
  };
}

/**
 * Parallel-plate capacitor across two copper layers.
 *
 * Far denser than an interdigital comb -- a 1 nF shunt is a few square
 * millimetres on 0.1 mm prepreg and is simply not buildable as a comb -- at
 * the cost of needing the layer pair and a stack-up you control.
 */
export function plateGeom(ctx, targetC, opt = {}) {
  const layerA = opt.layerA || ctx.layers[0] || 'F.Cu';
  const layerB = opt.layerB || ctx.layers[1] || 'B.Cu';
  const a = ctx.copperStack?.find(layer => layer.name === layerA);
  const b = ctx.copperStack?.find(layer => layer.name === layerB);
  const spacing = a && b ? Math.abs(a.centerHeightMm - b.centerHeightMm) - (a.thicknessMm + b.thicknessMm) / 2 : NaN;
  const nominalSpacing = ctx.layers.length > 1 ? ctx.boardT / (ctx.layers.length - 1) : ctx.boardT;
  const hDiel = opt.h ?? (Number.isFinite(spacing) && spacing > 0 ? spacing : nominalSpacing);
  const areaMM2 = plateAreaFor(targetC, hDiel, ctx.er);
  // A short round-ended track is legal copper on inner and outer layers.
  // Size both plates by its actual copper area, not its bounding rectangle.
  const area = Math.max(areaMM2, 0.01);
  const height = Math.sqrt(area / (Math.PI / 4 + 0.15));
  const width = height * 1.15;

  const A = artwork({ name: 'plate-cap', kind: 'component' });
  A.tracks.push(fillRect(layerA, -width / 2, -height / 2, width / 2, height / 2, { role: 'plate-a' }));
  A.tracks.push(fillRect(layerB, -width / 2, -height / 2, width / 2, height / 2, { role: 'plate-b' }));

  const model = { C: targetC * area / areaMM2, area, h: hDiel };
  return {
    art: A, width, height,
    portA: [0, height / 2], portB: [0, -height / 2],
    layerA, layerB, model, kind: 'plate',
  };
}

/**
 * A spiral inductor sized to a target inductance, oriented so its two
 * terminals point downward — left terminal on the left, right on the right.
 *
 * That orientation is the whole trick behind the lumped layouts. Both ends of
 * a planar spiral naturally leave on the same side, which normally forces an
 * underpass on a second layer. Rotating the coil a quarter turn puts one
 * terminal just left of bottom-dead-centre and the other just right of it, so
 * a series element can be entered from the left and left from the right with
 * no crossing at all.
 */
export function coilGeom(ctx, targetL, opt = {}) {
  const dOuter = opt.diameter || ctx.coilDiameter;
  const base = {
    shape: opt.shape || ctx.coilShape,
    turns: 6,
    dOuter,
    dInner: dOuter * 0.35,
    traceW: opt.traceW || Math.max(ctx.minTrace, ctx.traceW),
    traceS: opt.traceS || Math.max(ctx.minTrace, ctx.clearance),
    layers: opt.layers || ctx.coilLayers,
    connection: 'series',
    ppt: 96,
    sides: 4, fillet: dOuter * 0.06,
    aspect: opt.aspect || 1, cornerR: dOuter * 0.18,
    spanDeg: 30,
    sfM: 4, sfN1: 1, sfN2: 1, sfN3: 1,
    boardT: ctx.boardT, epsR: ctx.er, copperOz: ctx.copperOz,
    viaDrill: ctx.viaDrill, viaPad: ctx.viaPad,
    // The return terminal gets a via, so space the pair for whichever is wider.
    padSize: Math.max(ctx.padSize, ctx.viaPad), padDrill: ctx.padDrill, externalTerminals: true,
    freq: opt.freq || 1e8, current: 0.5, tempC: 25, cExtra: 0,
    layerNames: (opt.layers || ctx.coilLayers) <= ctx.layers.length ? ctx.layers.slice(0, opt.layers || ctx.coilLayers) : null,
  };

  const solve = maxTurns => solveCoilForL(base, targetL, {
    dMax: dOuter,
    dMin: opt.minDiameter || dOuter * 0.3,
    maxTurns,
    segmentCap: 1200,
  });
  let sol = solve(opt.maxTurns);
  // A winding packed to its center has no room for the via that connects its
  // layers. Give up inner turns, which add the least inductance, until it fits.
  while ((sol.coil?.routingError || sol.coil?.narrowGap) && sol.coil.spiral.turnsUsed >= 2) {
    const fewer = solve(Math.ceil(sol.coil.spiral.turnsUsed) - 1);
    if (!fewer.coil || fewer.coil.spiral.turnsUsed >= sol.coil.spiral.turnsUsed) break;
    sol = fewer;
  }
  // A single small loop can close on its own via. Use the smallest that clears.
  let floorNote = null;
  if ((sol.coil?.routingError || sol.coil?.narrowGap) && sol.coil.spiral.turnsUsed < 2) {
    const step = base.traceW / 4;
    for (let d = sol.cfg.dOuter + step; d <= dOuter + 1e-9; d += step) {
      const wider = { ...sol.cfg, dOuter: d, dInner: d * 0.35 };
      const loop = buildCoil(wider);
      if (loop.routingError || loop.narrowGap) continue;
      const measured = analyse(wider, loop, { segmentCap: 1200 });
      sol = { ...sol, cfg: wider, coil: loop, a: measured, L: measured.L, dOuter: d, converged: false };
      if (measured.L > 1.05 * targetL) floorNote = { level: 'warn', text: `The smallest coil that clears its own via gives ${(measured.L * 1e9).toFixed(1)} nH instead of ${(targetL * 1e9).toFixed(1)} nH. The response uses the larger value. Use a smaller via or a lower frequency, or a distributed filter.` };
      break;
    }
  }
  const cfg = sol.cfg || base;
  const coil = sol.coil || buildCoil(cfg);
  const a = sol.a || analyse(cfg, coil, { segmentCap: 1200 });

  // Quarter turn clockwise brings the terminal pair to the bottom.
  const A = artwork({ name: 'spiral', kind: 'component' });
  if (coil.exactPaths) A.meta.exactPaths = true;
  A.notes.push(...narrowGapNote(coil));
  if (floorNote) A.notes.push(floorNote);
  const ang = -Math.PI / 2;
  const rot = (p) => [p[0] * Math.cos(ang) - p[1] * Math.sin(ang), p[0] * Math.sin(ang) + p[1] * Math.cos(ang)];

  for (const layer of coil.layers) {
    A.tracks.push(track(layer.name, cfg.traceW, layer.pts.map(rot), { role: 'coil', layerIndex: layer.index }));
  }
  for (const lk of coil.links) {
    A.tracks.push(track(coil.layers[lk.layer].name, cfg.traceW, lk.pts.map(rot), { role: 'coil-link' }));
  }
  for (const ld of coil.leads) {
    A.tracks.push(track(coil.layers[ld.layer].name, cfg.traceW, ld.pts.map(rot), { role: 'coil-lead', terminal: ld.terminal }));
  }
  for (const v of coil.vias) {
    const [x, y] = rot([v.x, v.y]);
    A.vias.push(via(x, y, { drill: ctx.viaDrill, diameter: ctx.viaPad, role: 'coil-via' }));
  }

  const termA = rot(coil.terminals[0]);
  const termB = rot(coil.terminals[1]);
  if (coil.routingError) {
    A.meta.routingError = coil.routingError;
  } else if (!opt.surfaceTerminals && coil.enclosed) {
    A.meta.routingError = 'This filter winding needs an even layer count to bring both terminals out to the signal layer. Use an even number of coil layers before KiCad placement or export.';
  } else if (coil.layers.at(-1).name !== ctx.signalLayer) {
    // Both ladder routes are on the signal layer. Bring the fanned-out
    // return terminal back up at its lead end, beyond the winding.
    A.vias.push(via(termB[0], termB[1], { drill: ctx.viaDrill, diameter: ctx.viaPad, role: 'coil-return-via' }));
  }
  // After the rotation the first terminal is the left one. If the geometry
  // came out the other way round (an odd layer count leaves the second end
  // buried), swap so the caller can always trust left/right.
  const [pa, pb] = termA[0] <= termB[0] ? [termA, termB] : [termB, termA];

  return {
    art: A,
    coil, cfg, analysis: a, solve: sol,
    width: coil.outerR * 2, height: coil.outerR * 2,
    radius: coil.outerR,
    portA: pa, portB: pb,
    enclosed: coil.enclosed,
    kind: 'spiral',
  };
}

// Give every capacitor two accessible signal-layer ports. The second plate
// must escape on its own layer before a via brings it up outside the plates.
function layoutCap(ctx, value, netA, netB) {
  if (ctx.capStyle !== 'plate' || ctx.layers.length < 2) {
    const g = interdigitalGeom(ctx, value);
    g.art.tracks.forEach(t => { t.net = t.role.endsWith('-a') ? netA : netB; });
    return g;
  }
  const layerB = ctx.layers.find(layer => layer !== ctx.signalLayer);
  const g = plateGeom(ctx, value, { layerA: ctx.signalLayer, layerB });
  g.art.tracks.forEach(t => { t.net = t.role === 'plate-a' ? netA : netB; });
  const escape = Math.max(ctx.viaPad / 2, ctx.traceW / 2) + ctx.clearance;
  const a = [0, g.portA[1] + escape], b = [0, g.portB[1] - escape];
  g.art.tracks.push(track(g.layerA, ctx.traceW, [g.portA, a], { role: 'plate-lead-a', net: netA }));
  g.art.tracks.push(track(g.layerB, ctx.traceW, [g.portB, b], { role: 'plate-lead-b', net: netB }));
  g.art.vias.push(via(b[0], b[1], { drill: ctx.viaDrill, diameter: ctx.viaPad, role: 'plate-escape', net: netB }));
  return { ...g, portA: a, portB: b, height: a[1] - b[1] };
}

// Slots are centered on their full copper bounds, including leads and vias.
// In particular, a parallel shunt with a wide capacitor is NOT centered on
// its electrical node. Apply the same translation to every attachment point.
function fitElement(built, ctx) {
  const b = boundsCopper(built.art);
  const points = [built.portA, built.portB, ...(built.groundPoints || [])].filter(Boolean);
  const x0 = Math.min(b.x0, ...points.map(p => p[0] - ctx.traceW / 2));
  const x1 = Math.max(b.x1, ...points.map(p => p[0] + ctx.traceW / 2));
  const dx = -(x0 + x1) / 2;
  const move = p => [p[0] + dx, p[1]];
  const margin = Math.max(ctx.clearance, 0.2) + ctx.traceW / 2;
  return { ...built, art: transform(built.art, { dx }),
    portA: move(built.portA), portB: built.portB && move(built.portB),
    groundPoints: (built.groundPoints || []).map(move),
    span: x1 - x0 + 2 * margin, up: Math.max(0, b.y1), down: Math.max(0, -b.y0) };
}

/* --------------------------------------------------------------------------
   6.  LUMPED LC LADDER

   The signal spine runs along y = 0. Series elements sit above it, shunt
   elements below, and the ground rail is below everything. Because a series
   element and a shunt element never share an x-range, the whole ladder routes
   on one layer.
   ----------------------------------------------------------------------- */

function ladderNets(elements, ctx) {
  // Etched inductors are continuous at DC. Only a series capacitor separates
  // spine nodes. An inductive shunt ties its entire spine node to the rail.
  const grounded = new Set();
  let cursor = 0;
  const nodes = elements.map(el => {
    const input = cursor;
    if (el.kind === 'series' && ['C', 'LC-series'].includes(el.type)) cursor++;
    if (el.kind === 'shunt' && ['L', 'LC-parallel'].includes(el.type)) grounded.add(input);
    return [input, cursor];
  });
  const name = index => {
    if (grounded.has(index)) return ctx.gndNet;
    if (!cursor) return ctx.net;
    if (index === 0) return `${ctx.net}_IN`;
    if (index === cursor) return `${ctx.net}_OUT`;
    return `${ctx.net}_${index}`;
  };
  return { input: name(0), sections: nodes.map(pair => pair.map(name)) };
}

export function layoutLumped(design, ctx) {
  const A = artwork({ name: 'lc-ladder', kind: 'filter', topology: design.kind || 'lumped' });
  const L = ctx.signalLayer;
  const gap = Math.max(ctx.clearance * 3, 0.8);
  const placed = [];
  const assignment = ladderNets(design.elements, ctx);

  let x = 0;
  let spine = assignment.input;
  A.ports.push({ x, y: 0, name: 'P1', angle: Math.PI, net: spine });
  A.pads.push(pad(x, 0, { w: ctx.padSize, drill: ctx.padDrill, layer: L, number: '1', role: 'port', net: spine }));
  A.tracks.push(track(L, ctx.traceW, run(x, 0, x + ctx.feedLength, 0), { role: 'feed', net: spine }));
  x += ctx.feedLength;

  let maxUp = 0, maxDown = 0;
  const warn = [];

  for (const [i, el] of design.elements.entries()) {
    const [netIn, netOut] = assignment.sections[i];
    if (el.kind === 'series') {
      const built = fitElement(buildSeries(el, ctx, warn, netIn, netOut), ctx);
      const span = built.span;
      // Enter the element from the left node, leave from the right node.
      const dx = x + span / 2;
      merge(A, transform(built.art, { dx, dy: built.dy || 0 }));
      const aX = dx + built.portA[0], aY = built.portA[1] + (built.dy || 0);
      const bX = dx + built.portB[0], bY = built.portB[1] + (built.dy || 0);
      A.tracks.push(track(L, ctx.traceW, lroute(x, 0, aX, aY, false), { role: 'route', net: netIn }));
      A.tracks.push(track(L, ctx.traceW, lroute(bX, bY, x + span, 0, true), { role: 'route', net: netOut }));
      maxUp = Math.max(maxUp, built.up || 0);
      maxDown = Math.max(maxDown, built.down || 0);
      placed.push({ el, x: dx, ...built });
      x += span;
    } else {
      const built = fitElement(buildShunt(el, ctx, warn, netIn), ctx);
      // Shunt elements hang below the spine at a single node.
      const dx = x + built.span / 2;
      merge(A, transform(built.art, { dx, dy: built.dy || 0 }));
      const aX = dx + built.portA[0], aY = built.portA[1] + (built.dy || 0);
      // Run along the spine, then drop straight onto the terminal. A horizontal
      // leg in the terminal row passes the via at the coil's grounded end, and
      // touching it bypasses the inductor on a single net, unseen by DRC.
      A.tracks.push(track(L, ctx.traceW, lroute(dx, 0, aX, aY, false), { role: 'route', net: netIn }));
      built.groundPoints.forEach((gp) => {
        placed.push({ ground: [dx + gp[0], gp[1] + (built.dy || 0)] });
      });
      A.tracks.push(track(L, ctx.traceW, run(x, 0, x + built.span, 0), { role: 'spine', net: netIn }));
      maxDown = Math.max(maxDown, built.down || 0);
      placed.push({ el, x: dx, ...built });
      x += built.span;
    }
    spine = netOut;
    x += gap;
    A.tracks.push(track(L, ctx.traceW, run(x - gap, 0, x, 0), { role: 'spine', net: spine }));
  }

  A.tracks.push(track(L, ctx.traceW, run(x, 0, x + ctx.feedLength, 0), { role: 'feed', net: spine }));
  x += ctx.feedLength;
  A.ports.push({ x, y: 0, name: 'P2', angle: 0, net: spine });
  A.pads.push(pad(x, 0, { w: ctx.padSize, drill: ctx.padDrill, layer: L, number: '2', role: 'port', net: spine }));

  // Ground rail below everything that reaches downward.
  const grounds = placed.filter((p) => p.ground).map((p) => p.ground);
  if (grounds.length) {
    const railY = Math.min(boundsCopper(A).y0, ...grounds.map((g) => g[1]))
      - Math.max(ctx.railGap, ctx.clearance) - ctx.railWidth / 2;
    A.tracks.push(track(L, ctx.railWidth, run(-1, railY, x + 1, railY), { role: 'gnd-rail', net: ctx.gndNet }));
    grounds.forEach((g) => {
      A.tracks.push(track(L, ctx.traceW, run(g[0], g[1], g[0], railY), { role: 'gnd-drop', net: ctx.gndNet }));
      A.vias.push(via(g[0], railY, { drill: ctx.viaDrill, diameter: ctx.viaPad, net: ctx.gndNet, role: 'gnd' }));
    });
    A.vias.push(via(-1 + ctx.viaPad, railY, { drill: ctx.viaDrill, diameter: ctx.viaPad, net: ctx.gndNet, role: 'gnd' }));
    A.vias.push(via(x + 1 - ctx.viaPad, railY, { drill: ctx.viaDrill, diameter: ctx.viaPad, net: ctx.gndNet, role: 'gnd' }));
    maxDown = Math.max(maxDown, -railY);
  }

  warn.forEach((w) => A.notes.push({ level: 'warn', text: w }));
  A.notes.push({
    level: 'info',
    text: 'The response uses realised L and C and estimated winding Q. Full component parasitics and board coupling require measurement or EM analysis.',
  });
  A.meta.placed = placed.filter((p) => p.el).map((p) => ({
    type: p.el.type, kind: p.el.kind, x: p.x, realised: p.realised, target: p.target,
  }));
  return A;
}

/* One series arm of a ladder, as a self-contained artwork centred on x = 0. */
function buildSeries(el, ctx, warn, netIn, netOut) {
  const parts = [];
  if (el.type === 'L') parts.push({ kind: 'L', value: el.L });
  else if (el.type === 'C') parts.push({ kind: 'C', value: el.C });
  else if (el.type === 'LC-series') { parts.push({ kind: 'L', value: el.L }); parts.push({ kind: 'C', value: el.C }); }
  else if (el.type === 'LC-parallel') { parts.push({ kind: 'L', value: el.L }); parts.push({ kind: 'Cpar', value: el.C }); }

  const A = artwork({ kind: 'element' });
  const L = ctx.signalLayer;
  const inner = Math.max(ctx.clearance * 3, 0.8);
  let cursor = 0;
  let portA = null, portB = null;
  let up = 0, down = 0;
  const realised = {};
  const target = {};

  const chain = parts.filter((p) => p.kind !== 'Cpar');
  for (let i = 0; i < chain.length; i++) {
    const p = chain[i];
    if (p.kind === 'L') {
      const g = coilGeom(ctx, p.value, { freq: ctx.designF || 1e8 });
      defaultNet(g.art, netIn);
      // Coil sits above the spine; its terminals point down.
      const dy = -boundsCopper(g.art).y0 + Math.max(ctx.clearance * 2, 0.6);
      merge(A, transform(g.art, { dx: cursor + g.radius, dy }));
      const a = [cursor + g.radius + g.portA[0], g.portA[1] + dy];
      const b = [cursor + g.radius + g.portB[0], g.portB[1] + dy];
      if (!portA) portA = a; else A.tracks.push(track(L, ctx.traceW, [portB, a], { role: 'link', net: netIn }));
      portB = b;
      up = Math.max(up, dy + g.radius);
      cursor += g.radius * 2 + inner;
      realised.L = g.analysis.L; realised.qL = g.analysis.Q; target.L = p.value;
      if (g.solve && g.solve.saturated) warn.push(`A ${(p.value * 1e9).toFixed(1)} nH series inductor does not fit in a ${ctx.coilDiameter} mm spiral — widen the coil budget.`);
      if (g.enclosed) warn.push('The spiral came out with an odd layer count, so one terminal is enclosed by its own turns. Use an even layer count.');
    } else {
      const g = layoutCap(ctx, p.value, netIn, netOut);
      // Series capacitor: rotate a quarter turn so the two combs face left
      // and right instead of up and down.
      const rotated = transform(g.art, { angle: Math.PI / 2 });
      const halfW = g.height / 2;
      merge(A, transform(rotated, { dx: cursor + halfW, dy: 0 }));
      const a = [cursor + halfW - g.portA[1], 0];
      const b = [cursor + halfW - g.portB[1], 0];
      const left = a[0] <= b[0] ? a : b, right = a[0] <= b[0] ? b : a;
      if (!portA) portA = left; else A.tracks.push(track(L, ctx.traceW, [portB, left], { role: 'link', net: netIn }));
      portB = right;
      up = Math.max(up, g.width / 2);
      down = Math.max(down, g.width / 2);
      cursor += g.height + inner;
      realised.C = g.model.C; target.C = p.value;
      if (g.kind === 'interdigital' && 'fingers' in g && g.fingers >= 48) {
        warn.push(`A ${(p.value * 1e12).toFixed(1)} pF series capacitor needs ${g.fingers} fingers — switch to plate capacitors or a higher-impedance design.`);
      }
    }
  }

  // A parallel capacitor bridges the same two nodes, below the spine.
  const par = parts.find((p) => p.kind === 'Cpar');
  if (par && portA && portB) {
    const g = layoutCap(ctx, par.value, netIn, netOut);
    const rotated = transform(g.art, { angle: Math.PI / 2 });
    const mid = (portA[0] + portB[0]) / 2;
    const dy = -(g.width / 2 + Math.max(ctx.clearance * 2, 0.7));
    merge(A, transform(rotated, { dx: mid, dy }));
    const a = [mid - g.portA[1], dy];
    const b = [mid - g.portB[1], dy];
    // Approach each electrode from above, outside the capacitor body.
    A.tracks.push(track(L, ctx.traceW, [portA, [portA[0], 0], [a[0], 0], a], { role: 'par-link', net: netIn }));
    A.tracks.push(track(L, ctx.traceW, [b, [b[0], 0], [portB[0], 0], portB], { role: 'par-link', net: netOut }));
    down = Math.max(down, -dy + g.width / 2);
    realised.Cpar = g.model.C; target.Cpar = par.value;
  }

  const span = Math.max(cursor - inner, 1) + 2 * Math.max(ctx.clearance * 2, 0.6);
  const shift = -span / 2 + Math.max(ctx.clearance * 2, 0.6);
  const shifted = transform(A, { dx: shift, dy: 0 });
  return {
    art: shifted,
    portA: [portA[0] + shift, portA[1]],
    portB: [portB[0] + shift, portB[1]],
    span, up, down, realised, target,
    groundPoints: [],
  };
}

/* One shunt arm: node at the top, ground at the bottom. */
function buildShunt(el, ctx, warn, netIn) {
  const A = artwork({ kind: 'element' });
  const L = ctx.signalLayer;
  const inner = Math.max(ctx.clearance * 3, 0.8);
  const realised = {}, target = {};
  let span = 2, down = 0;
  let portA = [0, 0];
  const groundPoints = [];

  const makeCap = value => layoutCap(ctx, value, netIn, ctx.gndNet);

  if (el.type === 'C') {
    const g = makeCap(el.C);
    const dy = -(g.height / 2 + Math.max(ctx.clearance * 2, 0.7));
    merge(A, transform(g.art, { dx: 0, dy }));
    portA = [g.portA[0], g.portA[1] + dy];
    groundPoints.push([g.portB[0], g.portB[1] + dy]);
    span = g.width + 2 * ctx.clearance;
    down = -(g.portB[1] + dy);
    realised.C = g.model.C; target.C = el.C;
    if (g.kind === 'interdigital' && 'fingers' in g && g.fingers >= 48) {
      warn.push(`A ${(el.C * 1e12).toFixed(1)} pF shunt capacitor needs ${g.fingers} fingers — plate capacitors would be far smaller.`);
    }
  } else if (el.type === 'L') {
    const g = coilGeom(ctx, el.L, { freq: ctx.designF || 1e8 });
    const dy = boundsCopper(g.art).y0 - Math.max(ctx.clearance * 2, 0.6);
    // Terminals point down; the node is above, so the coil is flipped.
    const flipped = transform(g.art, { angle: Math.PI });
    merge(A, transform(flipped, { dx: 0, dy }));
    const a = [-g.portA[0], -g.portA[1] + dy];
    const b = [-g.portB[0], -g.portB[1] + dy];
    portA = a;
    // Bring the second terminal round the outside of the coil to the rail.
    const side = -boundsCopper(g.art).x1 - Math.max(ctx.clearance * 2, 0.5);
    A.tracks.push(track(L, ctx.traceW, [b, [side, b[1]], [side, dy - g.radius - 0.4]], { role: 'coil-return' }));
    groundPoints.push([side, dy - g.radius - 0.4]);
    span = g.radius * 2 + side + 2 * ctx.clearance;
    down = -(dy - g.radius - 0.4);
    realised.L = g.analysis.L; realised.qL = g.analysis.Q; target.L = el.L;
    if (g.solve && g.solve.saturated) warn.push(`A ${(el.L * 1e9).toFixed(1)} nH shunt inductor does not fit in a ${ctx.coilDiameter} mm spiral.`);
  } else if (el.type === 'LC-series') {
    // Capacitor first from the node, then the inductor to ground.
    const gc = makeCap(el.C);
    const dyC = -(gc.height / 2 + Math.max(ctx.clearance * 2, 0.7));
    merge(A, transform(gc.art, { dx: 0, dy: dyC }));
    portA = [gc.portA[0], gc.portA[1] + dyC];
    const gl = coilGeom(ctx, el.L, { freq: ctx.designF || 1e8 });
    const dyL = dyC + gc.portB[1] - Math.max(ctx.clearance * 2, 0.6) + boundsCopper(gl.art).y0;
    const flipped = transform(gl.art, { angle: Math.PI });
    merge(A, transform(flipped, { dx: 0, dy: dyL }));
    const a = [-gl.portA[0], -gl.portA[1] + dyL];
    const b = [-gl.portB[0], -gl.portB[1] + dyL];
    A.tracks.push(track(L, ctx.traceW, lroute(gc.portB[0], gc.portB[1] + dyC, a[0], a[1], false), { role: 'link' }));
    const side = -boundsCopper(gl.art).x1 - Math.max(ctx.clearance * 2, 0.5);
    A.tracks.push(track(L, ctx.traceW, [b, [side, b[1]], [side, dyL - gl.radius - 0.4]], { role: 'coil-return' }));
    groundPoints.push([side, dyL - gl.radius - 0.4]);
    span = Math.max(gc.width, gl.radius * 2 + side) + 2 * ctx.clearance;
    down = -(dyL - gl.radius - 0.4);
    realised.C = gc.model.C; realised.L = gl.analysis.L; realised.qL = gl.analysis.Q; target.C = el.C; target.L = el.L;
  } else if (el.type === 'LC-parallel') {
    // Side by side, both from the node to the rail.
    const gl = coilGeom(ctx, el.L, { freq: ctx.designF || 1e8 });
    const gc = makeCap(el.C);
    const dyL = boundsCopper(gl.art).y0 - Math.max(ctx.clearance * 2, 0.6);
    const flipped = transform(gl.art, { angle: Math.PI });
    const xL = -(gl.radius + inner / 2);
    merge(A, transform(flipped, { dx: xL, dy: dyL }));
    const la = [xL - gl.portA[0], -gl.portA[1] + dyL];
    const lb = [xL - gl.portB[0], -gl.portB[1] + dyL];

    const xC = gc.width / 2 + inner / 2;
    const dyC = -(gc.height / 2 + Math.max(ctx.clearance * 2, 0.7));
    merge(A, transform(gc.art, { dx: xC, dy: dyC }));
    const ca = [xC + gc.portA[0], gc.portA[1] + dyC];
    const cb = [xC + gc.portB[0], gc.portB[1] + dyC];

    portA = [0, Math.max(la[1], ca[1]) + 0.4];
    A.tracks.push(track(L, ctx.traceW, lroute(portA[0], portA[1], la[0], la[1], false), { role: 'link' }));
    A.tracks.push(track(L, ctx.traceW, lroute(portA[0], portA[1], ca[0], ca[1], false), { role: 'link' }));
    const bottom = Math.min(lb[1] - gl.radius, cb[1]) - 0.4;
    const side = xL - gl.radius - Math.max(ctx.clearance * 2, 0.5);
    A.tracks.push(track(L, ctx.traceW, [lb, [side, lb[1]], [side, bottom]], { role: 'coil-return' }));
    groundPoints.push([side, bottom]);
    groundPoints.push([cb[0], cb[1]]);
    span = (xC + gc.width / 2) - side + 2 * ctx.clearance;
    down = -bottom;
    realised.C = gc.model.C; realised.L = gl.analysis.L; realised.qL = gl.analysis.Q; target.C = el.C; target.L = el.L;
  }

  defaultNet(A, ctx.gndNet);
  const shift = -0;
  return { art: A, portA, groundPoints, span, down, realised, target, dy: shift };
}

/* --------------------------------------------------------------------------
   7.  COMMON-MODE CHOKE

   Two identical windings on adjacent layers, wound the same way so their
   fluxes add for common-mode current and cancel for differential. Stacking
   rather than interleaving on one layer is what buys the coupling: k above
   0.95 is routine across a thin prepreg and hard to reach side by side.
   ----------------------------------------------------------------------- */

export function layoutCMChoke(design, ctx) {
  const A = artwork({ name: 'cm-choke', kind: 'filter', topology: 'cm' });
  const perWinding = design.Lwinding || 10e-6;
  const layers = ['F.Cu', 'B.Cu'];
  const traceW = Math.max(ctx.minTrace, ctx.traceW);
  const traceS = Math.max(ctx.minTrace, ctx.clearance);
  const requiredRadius = ctx.padSize / 2 + traceW / 2 + ctx.clearance;
  const maxTurns = Math.max(1, Math.floor((ctx.coilDiameter / 2 - requiredRadius) / (traceW + traceS)));
  let r = 0;
  for (const [index, layer] of layers.entries()) {
    const g = coilGeom({ ...ctx, signalLayer: layer, layers: [layer], coilLayers: 1 }, perWinding, {
      shape: 'circle', layers: 1, freq: 1e6, surfaceTerminals: true,
      maxTurns, minDiameter: 2 * (requiredRadius + traceW + traceS),
    });
    const net = `${ctx.net}_${index + 1}`;
    defaultNet(g.art, net);
    merge(A, g.art);
    r = Math.max(r, g.radius);
    const outer = g.art.tracks.find(t => t.role === 'coil-lead').pts.at(-1);
    const inner = g.art.tracks.find(t => t.role === 'coil').pts.at(-1);
    if (g.coil.innerR < requiredRadius) {
      A.meta.routingError = 'The common-mode winding needs more room for its surface terminal. Increase the coil diameter or reduce the pad size.';
    }
    A.tracks.push(track(layer, traceW, [inner, [0, 0]], { role: 'feed', net }));
    for (const [terminal, [x, y]] of [outer, [0, 0]].entries()) {
      A.ports.push({ x, y, name: `L${index + 1}-${terminal ? 'out' : 'in'}`, net, layer, angle: terminal ? 0 : Math.PI });
      A.pads.push(pad(x, y, { w: ctx.padSize, number: String(index * 2 + terminal + 1), layer, net, role: 'port' }));
    }
    if (!index && g.solve.saturated) {
      A.notes.push({ level: 'warn', text: `The winding fits ${(g.analysis.L * 1e6).toFixed(3)} µH in the available area. Increase the coil diameter to approach the requested inductance.` });
    }
    if (!index) {
      A.meta.windingInductance = g.analysis.L;
      A.meta.placed = [{
        kind: 'series', type: 'L', target: { L: design.Lcm },
        realised: { L: g.analysis.L * (1 + design.coupling), qL: g.analysis.Q },
      }];
    }
  }

  const actualL = A.meta.windingInductance;
  A.labels.push(label(0, r + 1.5, `CM choke  L=${(actualL * (1 + design.coupling) * 1e6).toFixed(2)} µH`, { size: 0.8 }));
  A.notes.push({
    level: 'info',
    text: 'The two windings end at separate surface pads on opposite faces. Use a separately routed breakout if the circuit needs edge connections.',
  });
  if (design.yCap > 0) A.notes.push({ level: 'info', text: 'The Y capacitor in the response is an external component.' });
  A.notes.push({
    level: 'warn',
    text: 'Both windings carry the full line current. Check the trace width against the IPC rating on '
      + 'the Inductor tab before committing.',
  });
  return A;
}

/* --------------------------------------------------------------------------
   Dispatch
   ----------------------------------------------------------------------- */

export function layoutFilter(design, ctx) {
  switch (design.kind) {
    case 'stepped': return layoutStepped(design, ctx);
    case 'edgeCoupled': return layoutEdgeCoupled(design, ctx);
    case 'hairpin': return layoutHairpin(design, ctx);
    case 'interdigital': return layoutInterdigital(design, ctx);
    case 'cm': return layoutCMChoke(design, ctx);
    default: return layoutLumped(design, ctx);
  }
}

