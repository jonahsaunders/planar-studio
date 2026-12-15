// Generate the README illustrations with `node scripts/render-workspace-gallery.mjs`.
// Each preview uses the workspace's own copper and a readout from that design.
import { mkdir, writeFile } from 'node:fs/promises';
import { geometry, surface } from '../web/js/engine/scene.js';
import { matchDimension } from '../web/js/engine/instruments.js';
import { exportSvg } from '../web/js/engine/exporters.js';
import { corePresetPatch } from '../web/js/engine/transformer-cores.js';
import * as inductor from '../web/js/ws/inductor.js';
import * as transformer from '../web/js/ws/transformer.js';
import * as motor from '../web/js/ws/motor.js';
import * as filter from '../web/js/ws/filter.js';
import * as antenna from '../web/js/ws/antenna.js';
import { instruments } from '../web/js/ws/instruments.js';
import { boundsCopper } from '../web/js/engine/artwork.js';

const dir = new URL('../docs/workspaces/', import.meta.url);
await mkdir(dir, { recursive: true });
const copper = '#ffb378', mint = '#64e3c3', blue = '#7cbfff', violet = '#c3a4ff';
const designs = [
  ['inductor', inductor, { layers: 1, turns: 12, dOuter: 26 }, copper, 'Inductance'],
  ['transformer', transformer, { ...corePresetPatch('eelp32'), primaryTurns: 4 }, mint, 'Primary inductance', 'Primary L'],
  ['motor', motor, { current: 1.5 }, blue, 'Torque at 1.5 A', 'Torque at I'],
  ['wireless', instruments.wireless, { offset: 4 }, copper, 'Coupling'],
  ['filter', filter, { family: 'hairpin' }, mint, 'Centre frequency', 'Centre'],
  ['antenna', antenna, { family: 'patch-array' }, violet, 'Resonance', 'Estimated resonance'],
  ['current', instruments.current, { turns: 32 }, copper, 'Sensitivity'],
  ['position', instruments.position, { angle: 40, traceW: .65 }, blue, 'Channels'],
  ['transmission', instruments.transmission, { line: 'cpw', traceS: 0.4, length: 32 }, violet, 'Impedance'],
  ['heater', instruments.heater, { rows: 24, length: 32 }, copper, 'Resistance'],
];

// Use the normal SVG exporter, with the drawing centred on the copper.
function artwork(art, color, transform = '', id = '') {
  const colors = { 'F.Cu': color, 'B.Cu': '#507fb3', 'In1.Cu': copper, 'In2.Cu': violet };
  const svg = exportSvg({ ...art, labels: [], outline: [] },
    { colors, background: 'none', tolerance: 0.012 });
  const body = svg.slice(svg.indexOf('</title>') + 8, svg.lastIndexOf('</svg>'))
    .replaceAll('id="', 'id="' + id);
  return '<g transform="' + transform + '">' + body + '</g>';
}

function drawing(name, { art, receiver }, cfg, color) {
  const b = boundsCopper(art);
  const scale = Math.min(222 / b.w, 186 / b.h);
  const fit = `scale(${scale}) translate(${-b.cx} ${b.cy})`;

  // Separate the layers in projection to show how the windings line up.
  if (name === 'transformer') {
    return ['B.Cu', 'In2.Cu', 'In1.Cu', 'F.Cu'].map((layer, i) => {
      const tracks = art.tracks.filter(t => t.layer === layer);
      return artwork({ ...art, tracks, pads: [], vias: [] }, color,
        `translate(0 ${54 - 36 * i}) scale(1 .36) rotate(-58) ${fit}`);
    }).join('\n');
  }
  if (name === 'wireless') {
    return artwork(art, color, `translate(-9 39) scale(.89 .44) ${fit}`, 'tx-')
      + artwork(receiver, mint, `translate(${-9 + cfg.offset * scale * .89} -44) scale(.89 .44) ${fit}`, 'rx-');
  }
  if (name === 'motor') {
    // Highlight each phase over the shared connections.
    return artwork(art, '#4879a8', fit, 'stator-') + [blue, copper, mint].map((phaseColor, i) => {
      const tracks = art.tracks.filter(t => t.phase === i && t.layer === 'F.Cu');
      return artwork({ ...art, tracks, pads: [], vias: [] }, phaseColor, fit, 'phase-' + i);
    }).join('\n');
  }
  if (name === 'transmission') {
    const tracks = art.tracks.filter(t => t.net !== 'GND');
    const pads = art.pads.filter(p => p.net !== 'GND');
    return artwork(art, '#47719a', fit, 'plane-')
      + artwork({ ...art, tracks, pads, vias: [] }, color, fit, 'signal-');
  }
  if (name === 'position') {
    return artwork(art, color, fit) + `<g transform="${fit} rotate(${-cfg.angle})">
      <circle r="${cfg.pitch}" stroke="${color}" fill="none" stroke-dasharray="1 1" stroke-width=".25" opacity=".6"/>
      <circle cx="${cfg.pitch}" r="${cfg.targetRadius}" fill="${copper}" fill-opacity=".24" stroke="${copper}" stroke-width=".45"/>
    </g>`;
  }
  if (name === 'antenna') {
    return artwork({ ...art, pads: art.pads.filter(p => p.role !== 'ground') }, color, fit);
  }
  return artwork(art, color, fit);
}

for (const [name, ws, patch, color, label, key = label] of designs) {
  const cfg = { ...ws.defaults(), ...patch };
  if (name === 'transmission') Object.assign(cfg, matchDimension(name, cfg));
  const result = ws.compute(cfg, { board: null, name, net: 'PREVIEW' });
  const tile = ws.tiles(cfg, result).find(t => t.k === key);
  if (!tile) throw new Error(`Missing ${name} readout: ${key}`);
  const value = tile.v.replace(/\.0+$/, '') + (tile.u ? ' ' + tile.u : '');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="222" viewBox="0 0 512 222">
<title>${name} · ${label} · ${value}</title>
<defs>
  <radialGradient id="light" cx="26%" cy="45%" r="72%">
    <stop stop-color="#192e44"/><stop offset="1" stop-color="#0d1727"/>
  </radialGradient>
  <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
    <circle cx="5" cy="7" r=".95" fill="#8dafcf" opacity=".24"/>
  </pattern>
</defs>
<rect width="512" height="222" rx="13" fill="url(#light)"/>
<rect x="10" y="10" width="248" height="202" fill="url(#dots)"/>
<g transform="translate(133 111)">${drawing(name, result, cfg, color)}</g>
<g font-family="Arial, Helvetica, sans-serif">
  <path d="M282 64h32" stroke="${color}" stroke-width="4" stroke-linecap="round"/>
  <text x="280" y="101" fill="#c0d1e4" font-size="21">${label}</text>
  <text x="279" y="148" fill="#f0f6ff" font-size="${value.length > 10 ? 27 : 34}" font-weight="bold">${value}</text>
</g>
</svg>
`;
  await writeFile(new URL(name + '.svg', dir), svg);
}

// Draw the same winding in four views. Quantise the app's surface colours
// so cells with the same fill share a path instead of thousands of elements.
function map(frame, thermal) {
  const { n, values, peak, lines } = frame;
  const fills = new Map();
  values.forEach((v, i) => {
    const f = Math.round(100 * v / peak) / 100;
    const hue = thermal ? 228 - 210 * f : f < 0 ? 210 : 20;
    const light = thermal ? 18 + 48 * f : 12 + 55 * Math.sqrt(Math.abs(f));
    const color = `hsl(${hue.toFixed(1)},${thermal ? 78 : 82}%,${light.toFixed(1)}%)`;
    // A slight overlap prevents seams in rasterisers that anti-alias cell edges.
    fills.set(color, (fills.get(color) || '') + `M${i % n} ${Math.floor(i / n)}h1.15v1.15h-1.15Z`);
  });
  const cells = Array.from(fills, ([fill, d]) => `<path fill="${fill}" d="${d}"/>`);
  const curves = lines.map(line => line.map(([x, y], i) =>
    (i ? 'L' : 'M') + (x * n).toFixed(2) + ' ' + (y * n).toFixed(2)).join('')).join('');
  return `<g transform="translate(-100 -100) scale(${200 / n})">
    <g shape-rendering="crispEdges">${cells.join('\n')}</g>
    <path fill="none" stroke="#fff" stroke-opacity=".72" stroke-width=".3" d="${curves}"/>
  </g>`;
}

const coil = { ...inductor.defaults(), shape: 'polygon', sides: 6, dOuter: 38, turns: 10, current: 0.5 };
const sample = inductor.compute(coil, { board: null, name: 'L1', net: 'PREVIEW' });
const scene = geometry(coil, sample, null);
const { w, h, cx, cy } = scene.bounds;
const fit = `scale(${222 / Math.max(w, h)}) translate(${-cx} ${cy})`;
const stack = ['B.Cu', 'F.Cu'].map((layer, i) => {
  const tracks = sample.art.tracks.filter(t => t.layer === layer);
  return artwork({ ...sample.art, tracks, vias: [], pads: [] }, copper,
    `translate(0 ${i ? -43 : 43}) scale(1 .51) rotate(15) ${fit}`, 'stack-');
}).join('');
const views = [
  ['Layout', artwork(sample.art, copper, fit)],
  ['Layer stack', stack],
  ['Magnetic field', map(surface('inductor', coil, sample, scene, 'fields', { height: 2 }), false)],
  ['Temperature rise', map(surface('inductor', coil, sample, scene, 'thermal', { k: 0.45, h: 18 }), true)],
];
const overview = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="312" viewBox="0 0 1200 312">
<title>One inductor in four views</title>
<desc>Two-layer hexagonal spiral at 0.5 A. Layers separated for display. The field shows Bz at 2 mm with projected field lines. The thermal estimate assumes a uniform plate with conductivity 0.45 W/(m·K) and combined cooling 18 W/(m²·K).</desc>
<defs>
  <linearGradient id="bg" x2="1" y2="1"><stop stop-color="#182c42"/><stop offset="1" stop-color="#0c1524"/></linearGradient>
  <clipPath id="viewport"><rect x="-100" y="-100" width="200" height="200" rx="12"/></clipPath>
</defs>
<rect width="1200" height="312" rx="20" fill="url(#bg)"/>
<path d="M300 38v236M600 38v236M900 38v236" fill="none" stroke="#32445a"/>
${views.map(([title, image], i) => `<g transform="translate(${150 + i * 300} 130)">
  <g${i > 1 ? ' clip-path="url(#viewport)"' : ''}>${image}</g>
  <text y="146" fill="#f0f6ff" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="bold">${title}</text>
</g>`).join('\n')}
</svg>
`;
await writeFile(new URL('overview.svg', dir), overview);
