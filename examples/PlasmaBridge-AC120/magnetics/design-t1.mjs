/* T1 for PlasmaBridge AC120, designed with Planar Studio's own engine.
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
// JLCPCB's standard 1.6 mm four-layer board, 1 oz outside and 1 oz inside. The 1.065 mm core in the middle is the mains insulation,
// so the whole primary sits on the top two layers and the whole secondary on the bottom two.
const heights = '0,0.263,1.363,1.626', f = 110e3, Ae = 225e-6;
const slot = { ri: 4.45, ro: 17.05 }, edge = 2.5;          // routed core slots, and the copper-to-slot distance on both sides
export const base = { ...defaults(), ...corePresetPatch('eilp43'), stackPlan: 'P,P,S,S', copperLayers: 'F.Cu,In1.Cu,In2.Cu,B.Cu', layerPositions: heights,
  boardT: 1.63, copperOz: .93, traceS: .3, viaPad: 1.6, viaDrill: .8, coreClearance: .3, coreGap: .1, coreGapTreatment: 'film', windingIsolation: 5.5, viaCoreSpacing: edge,
  // 0.93 oz has the resistance of a 35 um outer layer in series with a 30 um inner layer
  operatingLinked: false, driveMode: 'current', freq: f, tempC: 90, lossModel: 'ac', leakageModel: 'geometry', coreLossModel: 'n87-fit', coreTemperature: 100, dielectricEr: 4.4 };
const design = (np, ns) => {
  const [p, s] = [np / 2, ns / 2], room = slot.ro - slot.ri - 2 * edge, w = n => Math.floor((room - (n - 1) * .3) / n * 100 - 1e-6) / 100;
  return { ...base, primaryTurns: p, secondaryTurns: s, dOuter: 2 * (slot.ro - edge - w(p) / 2), windingOptions: { P: { width: w(p), connection: 'series' }, S: { width: w(s), connection: 'series' } } };
};
const point = (np, ns, Io, Vbus) => {                      // full bridge into a choke: duty from the output, flux from the volt-seconds
  const n = ns / np, D = 122 / (Vbus * n * .97), B = Vbus * D / (2 * f) / (2 * np * Ae);
  return { D, B, current: Io * n * Math.sqrt(D), secondaryCurrent: Io * Math.sqrt(D), coreVoltage: B * 2 * Math.PI * f * np * Ae / Math.SQRT2 };
};
const rows = [];
for (const [np, ns] of [[4, 6], [6, 8], [6, 10], [8, 10], [8, 12]]) for (const [Io, Vbus] of [[3, 157], [5, 152]]) {
  const q = point(np, ns, Io, Vbus), low = 122 / (124 * ns / np * .97);
  try {
    const c = design(np, ns), r = compute({ ...c, ...q }), a = r.analysis;
    rows.push({ turns: `${np}:${ns}`, load: `${Io} A`, duty_at_108Vac: low, widthP: c.windingOptions.P.width, widthS: c.windingOptions.S.width, Bpk_mT: q.B * 1e3, Lm_uH: a.L1 * 1e6, Lleak_nH: a.leakage * 1e9, Rp_mohm: a.R1 * 1e3, Rs_mohm: a.R2 * 1e3, copper_W: a.losses.copper, core_W: r.core.loss, Cps_pF: a.capacitance.value * 1e12 });
  } catch (e) { rows.push({ turns: `${np}:${ns}`, load: `${Io} A`, note: e.message.slice(0, 60) }); }
}
console.table(rows.map(r => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, typeof v === 'number' ? +v.toPrecision(4) : v]))));
const cfg = { ...design(6, 8), ...point(6, 8, 3, 157) }, r = compute(cfg);
console.log(cfg.windingOptions, 'dOuter', cfg.dOuter, 'spacing', r.isolation, 'size', r.bounds.w, r.bounds.h);
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const w = (n, t) => writeFileSync(`${here}/${n}`, t);
  w('T1.planar.json', JSON.stringify(designFile('transformer', 'T1 — PlasmaBridge AC120', cfg, null, '2.0.1'), null, 1));
  w('T1-artwork.json', JSON.stringify(r.art, null, 1)); w('T1-windings.svg', exportSvg(r.art)); w('T1-windings.kicad_pcb', exportKicadPcb(r.art, { name: 'T1' }));
  w('T1-study.json', JSON.stringify({ rows, chosen: { config: cfg.windingOptions, spacing: r.isolation, windings: r.windings.map(x => ({ name: x.name, turns: x.turns, layers: x.layers })), L: r.analysis.L1, leakage: r.analysis.leakage, R: r.analysis.resistances, C: r.analysis.capacitance.value } }, null, 1));
}
