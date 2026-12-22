/* ============================================================================
   COIL AND STATOR LAYOUT — buildCoil output into artwork.

   Two jobs. Turning one winding into primitives, and tiling it around a ring
   for an axial-flux stator, including the phase interconnect that a real
   stator needs and that a bare array of coils does not have.
   ========================================================================= */

import {
  artwork, track, via, pad, label, arcPts, merge, transform, bounds, TAU,
} from './artwork.js';
import { layerNames, narrowGapNote } from './coil.js';
import { starBus, scheduledBus, phaseNet } from './motorbus.js';
import { windingSchedule } from './winding-design.js';

export const PHASE_NAMES = ['A', 'B', 'C', 'D', 'E', 'F'];

export function fitsCoilSlot(art, count, clearance) {
  const half = Math.PI / count;
  const fits = ([x, y], radius) => x * Math.sin(half) - Math.abs(y) * Math.cos(half) >= radius + clearance / 2 + 0.01;
  return art.tracks.every(t => t.pts.every(p => fits(p, t.width / 2))) &&
    art.vias.every(v => fits([v.x, v.y], v.diameter / 2)) &&
    art.pads.every(p => fits([p.x, p.y], p.w / 2));
}

/* Motor coils are positioned in their slot by buildCoil before rotation.
   Ordinary inductor shapes remain centred and are never arrayed. */
export function instances(cfg) {
  if ((!cfg.motorGeometry && cfg.shape !== 'wedge') || !cfg.arrayEnabled || cfg.coilCount < 2) {
    return [{ angle: 0, phase: 0, index: 0 }];
  }
  const n = cfg.coilCount;
  const out = [];
  const schedule = cfg.motorGeometry ? windingSchedule(cfg) : null;
  const offset = cfg.motorGeometry ? (cfg.terminalAngle ?? -90) * Math.PI / 180 + Math.PI / n : 0;
  for (let i = 0; i < n; i++) out.push({ angle: TAU * i / n + offset, phase: i % cfg.phases, polarity: 1, index: i, ...schedule?.[i] });
  return out;
}

/**
 * One winding as artwork, centred on the origin.
 * `names` overrides the layer names so a coil can be dropped onto whichever
 * copper layers the open board actually has.
 */
export function coilArtwork(cfg, coil, opt = {}) {
  const A = artwork({ name: opt.name || 'coil', kind: 'coil' });
  if (coil.routingError) A.meta.routingError = coil.routingError;
  if (coil.exactPaths) A.meta.exactPaths = true;
  const names = coil.names || layerNames(cfg.layers);
  const net = opt.net || 'COIL';

  for (const layer of coil.layers) {
    A.tracks.push(track(names[layer.index], cfg.traceW, layer.pts, {
      role: 'winding', layerIndex: layer.index, net,
    }));
  }
  for (const lk of coil.links) {
    A.tracks.push(track(names[lk.layer], cfg.traceW, lk.pts, { role: 'transition', layerIndex: lk.layer, net }));
  }
  for (const ld of coil.leads) {
    A.tracks.push(track(names[ld.layer], cfg.traceW, ld.pts, { role: 'lead', layerIndex: ld.layer, terminal: ld.terminal, net }));
  }
  for (const v of coil.vias) {
    A.vias.push(via(v.x, v.y, {
      drill: cfg.viaDrill, diameter: cfg.viaPad, net,
      role: v.stitch ? 'stitch' : 'transition', from: v.from, to: v.to,
    }));
  }
  coil.terminals.forEach((t, i) => {
    A.pads.push(pad(t[0], t[1], {
      w: cfg.padSize, drill: cfg.padDrill, number: String(i + 1), net, role: 'terminal',
      ...(!cfg.padDrill && cfg.connection === 'series' && i === 1 ? { layer: names.at(-1) } : {}),
    }));
  });
  return A;
}

/**
 * A full design: one coil, or a ring of them with the phase interconnect.
 *
 * A star connection uses an outer collar and two layers for crossings.
 * Its arcs implement the selected series or parallel topology.
 */
export function buildArtwork(cfg, coil, opt = {}) {
  const A = artwork({ name: opt.name || 'coil', kind: cfg.arrayEnabled && (cfg.shape === 'wedge' || cfg.motorGeometry) ? 'stator' : 'coil' });
  const inst = instances(cfg);
  const arrayed = inst.length > 1;
  const names = coil.names || layerNames(cfg.layers);

  const topology = cfg.motorTopology ?? 'wye';
  const scheduled = topology !== 'wye' || (cfg.windingMode && cfg.windingMode !== 'repeat');
  const bus = arrayed && cfg.busEnabled !== false ? (scheduled ? scheduledBus : starBus)(cfg, coil, inst, names, opt) : null;
  for (const it of inst) {
    const baseNet = opt.net || 'COIL';
    const netName = arrayed && (!bus?.meta.routed || topology === 'independent') ? phaseNet(baseNet, it.phase) : baseNet;
    const one = coilArtwork(cfg, coil, { net: netName, name: `${opt.name || 'coil'}-${it.index}` });
    if (arrayed && coil.exactPaths && it.index === 0 && !fitsCoilSlot(one, inst.length, cfg.traceS)) {
      one.meta.routingError = 'The series breakout does not fit between adjacent coils. Increase the slot spacing, or use fewer layers or smaller pads and vias.';
    }
    if (it.polarity < 0) {
      for (const t of one.tracks) t.pts = t.pts.map(([x, y]) => [x, -y]);
      for (const p of [...one.vias, ...one.pads]) p.y = -p.y;
    }
    for (const t of one.tracks) { t.phase = it.phase; if (arrayed) t.coilIndex = it.index; }
    if (arrayed) one.pads.forEach((p, i) => { p.number = `C${it.index + 1}.${i + 1}`; });
    if (arrayed && cfg.windingMode && cfg.windingMode !== 'repeat') one.labels.push(label((cfg.dOuter + cfg.dInner) / 4, 0,
      `C${it.index + 1} ${PHASE_NAMES[it.phase]}${it.polarity < 0 ? '−' : '+'} b${it.branch}`, { size: 0.65 }));
    merge(A, it.angle ? transform(one, { angle: it.angle }) : one);
  }

  if (bus) {
    merge(A, bus);
    A.meta.busRouted = !!bus.meta.routed && !A.meta.routingError;
    A.meta.starRouted = A.meta.busRouted && topology === 'wye';
    A.meta.routingOuterRadius = bus.meta.outerRadius;
    if (A.meta.busRouted) A.meta.motorCircuit = bus.meta.circuit;
    if ((topology !== 'wye' || [4, 6].includes(cfg.layers)) && !bus.meta.routed) A.meta.routingError ||= bus.notes[0]?.text;
  }

  if (opt.silk !== false) {
    const b = bounds(A);
    A.labels.push(label(0, b.y1 + 1.4, opt.label || A.meta.name, { size: 1 }));
  }
  if (coil.obstacleRegions) {
    A.meta.exactPaths = true;
    A.obstacles = coil.obstacleRegions.obstacles;
    A.notes.push({ level: 'info', text: `Obstacle-aware winding: ${coil.spiral.turnsUsed} turns per layer in one connected pocket; ${cfg.areaClearance} mm clearance to the marked regions and board boundary. Constraints reserve space; they do not create mounting drills or connector footprints. Export simplification is disabled to preserve checked clearance.` });
    A.notes.push({ level: 'info', text: 'Inductance and DC resistance use the generated paths. Capacitance, AC loss and thermal readouts remain approximate; nearby obstacle materials are not modeled.' });
  }
  if (arrayed && cfg.spanDeg * inst.length > 360 + 1e-6) {
    A.meta.routingError ||= `Neighboring coils overlap at a ${cfg.spanDeg}° span. Reduce the coil span to ${(360 / inst.length).toFixed(2)}° or less before placing or exporting in KiCad.`;
  }
  A.notes.push(...narrowGapNote(coil));
  A.meta.instances = inst.length;
  A.meta.phases = arrayed ? cfg.phases : 1;
  return A;
}

/** Disc outline, including the routing collar; stators also have a bore. */
export function outlineFor(cfg, coil, margin = 2, art = null) {
  if (coil.obstacleRegions) return [coil.obstacleRegions.board, ...coil.obstacleRegions.cutouts]
    .map(path => ({ layer: 'Edge.Cuts', pts: [...path, path[0]] }));
  const out = [];
  const R = Math.max(coil.outerR, art?.meta.routingOuterRadius || 0) + margin;
  if ((cfg.shape === 'wedge' || cfg.motorGeometry) && cfg.arrayEnabled) {
    out.push({ layer: 'Edge.Cuts', pts: arcPts(0, 0, R, 0, TAU, 0.05) });
    const ri = Math.max(1, cfg.dInner / 2 - margin);
    out.push({ layer: 'Edge.Cuts', pts: arcPts(0, 0, ri, 0, TAU, 0.05) });
  } else {
    out.push({ layer: 'Edge.Cuts', pts: arcPts(0, 0, R, 0, TAU, 0.05) });
  }
  return out;
}
