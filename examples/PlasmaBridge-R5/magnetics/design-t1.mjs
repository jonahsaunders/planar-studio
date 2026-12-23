/* T1 for PlasmaBridge R5, designed with Planar Studio's own engine.
   node design-t1.mjs      writes the design file, copper, drawing and comparison next to this script.
   Open T1.planar.json in Planar Studio to edit it. */
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname } from 'node:path';
import { defaults, compute } from '../../../web/js/ws/transformer.js';
import { corePresetPatch } from '../../../web/js/engine/transformer-cores.js';
import { designFile } from '../../../web/js/engine/design-file.js';
import { exportSvg, exportKicadPcb } from '../../../web/js/engine/exporters.js';
const here = dirname(fileURLToPath(import.meta.url));
// JLCPCB stackup JLC062022-7628: 2.0 mm, 2 oz everywhere. 0.3555 prepreg (3 plies), 0.30 core, 0.325 prepreg (3 plies), 0.30 core, 0.3555 prepreg.
const heights = '0,0.421,0.782,1.168,1.529,1.950';
const Vin = 120, f = 110e3, Ae = 225e-6;
export const base = { ...defaults(), ...corePresetPatch('eilp43'), stackPlan: 'P,S,S,S,S,P', copperLayers: 'F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu', layerPositions: heights,
  boardT: 2.02, copperOz: 2, traceS: .3, viaPad: 1.0, viaDrill: .5, coreClearance: .3, coreGap: .1, coreGapTreatment: 'film', windingIsolation: 3.9, viaCoreSpacing: 3.1,
  operatingLinked: false, driveMode: 'current', freq: f, tempC: 80, lossModel: 'ac', leakageModel: 'geometry', coreLossModel: 'n87-fit', coreTemperature: 100, dielectricEr: 4.4 };
const point = (Np, Io, Vo, Ns = Np * 5.5) => {             // full bridge into a current-fed choke: duty from the output, flux from the volt-seconds
  const D = Vo / (Vin * Ns / Np * .955), B = Vin * D / (2 * f) / (2 * Np * Ae);
  return { D, B, current: Io * Ns / Np * Math.sqrt(D), secondaryCurrent: Io * Math.sqrt(D), coreVoltage: B * 2 * Math.PI * f * Np * Ae / Math.SQRT2 };
};
const design = (p, s, wp, ws, d) => ({ ...base, primaryTurns: p, secondaryTurns: s, dOuter: d, windingOptions: { P: { width: wp, connection: 'series' }, S: { width: ws, connection: 'series' } } });
const clears = (s, wp, ws, d) => d / 2 + wp / 2 <= 16.5501 && d / 2 - (s - 1) * (ws + .3) - ws / 2 >= 4.9499;   // 0.5 mm from copper to every routed slot
const works = (...a) => { if (!clears(...a.slice(1))) return null; try { const c = design(...a.map(x => +x.toFixed(2))); compute(c, {}, { quick: true }); return c; } catch { return null; } };
const fit = (p, s) => {                      // widest primary that clears the core slots, then the widest secondary beside it
  for (let wp = 5.4; wp > .8; wp -= .1) for (let d = 33.1 - wp; d > 32.5 - wp; d -= .1) {
    if (!works(p, s, wp, .3, d)) continue;
    for (let ws = 2.6; ws >= .3; ws -= .05) { const c = works(p, s, wp, ws, d); if (c) return c; }
  }
  return null;
};
const rows = [];
for (const [p, s] of [[2, 6], [3, 8], [4, 11], [5, 14], [6, 16]]) {
  const c = fit(p, s); if (!c) { rows.push({ turns: `${2 * p}:${4 * s}`, note: 'does not fit' }); continue; }
  for (const [Io, Vo] of [[1.05, 285], [3, 100]]) {
    const q = point(2 * p, Io, Vo, 4 * s), r = compute({ ...c, ...q }), a = r.analysis;
    rows.push({ turns: `${2 * p}:${4 * s}`, load: `${Vo} V ${Io} A`, widthP: c.windingOptions.P.width, widthS: c.windingOptions.S.width, Bpk_mT: q.B * 1e3, Lm_uH: a.L1 * 1e6, Lleak_nH: a.leakage * 1e9, Rp_mohm: a.R1 * 1e3, Rs_ohm: a.R2, copper_W: a.losses.copper, core_W: r.core.loss, Cps_pF: a.capacitance.value * 1e12, h: r.bounds.h });
  }
}
console.table(rows.map(r => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, typeof v === 'number' ? +v.toPrecision(4) : v]))));
const chosen = fit(3, 8), q = point(6, 1.05, 285, 32), cfg = { ...chosen, ...q }, r = compute(cfg);
console.log(chosen.windingOptions, 'dOuter', chosen.dOuter, 'spacing', r.isolation, JSON.stringify(r.analysis.losses));
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const w = (n, t) => writeFileSync(`${here}/${n}`, t);
  w('T1.planar.json', JSON.stringify(designFile('transformer', 'T1 — PlasmaBridge R5', cfg, null, '2.0.1'), null, 1));
  w('T1-artwork.json', JSON.stringify(r.art, null, 1)); w('T1-windings.svg', exportSvg(r.art)); w('T1-windings.kicad_pcb', exportKicadPcb(r.art, { name: 'T1' }));
  w('T1-study.json', JSON.stringify({ rows, chosen: { config: chosen.windingOptions, spacing: r.isolation, windings: r.windings.map(x => ({ name: x.name, turns: x.turns, layers: x.layers })), L: r.analysis.L1, leakage: r.analysis.leakage, R: r.analysis.resistances, C: r.analysis.capacitance.value } }, null, 1));
}
