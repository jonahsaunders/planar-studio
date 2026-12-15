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

const coil = { ...inductor.defaults(), shape: 'polygon', sides: 6, dOuter: 38, turns: 10, current: 0.5 };
const sample = inductor.compute(coil, { board: null, name: 'L1', net: 'PREVIEW' });
const scene = geometry(coil, sample, null);
const { w, h, cx, cy } = scene.bounds;
const overviewScale = 222 / Math.max(w, h);
const fit = `scale(${overviewScale}) translate(${-cx} ${cy})`;
const stack = ['B.Cu', 'F.Cu'].map((layer, i) => {
  const tracks = sample.art.tracks.filter(t => t.layer === layer);
  return artwork({ ...sample.art, tracks, vias: [], pads: [] }, copper,
    `translate(0 ${i ? -43 : 43}) scale(1 .51) rotate(15) ${fit}`, 'stack-');
}).join('');

// Use the same winding silhouette in the two analysis icons. The flux loops
// are schematic so the direction stays legible at README scale.
const winding = sample.art.tracks.filter(t => t.layer === 'F.Cu' && t.role === 'winding');
const trace = { ...sample.art, tracks: winding, pads: [], vias: [] };

function fieldIcon() {
  const size = 218 / boundsCopper(trace).w;
  const loops = ['#579de2', '#5cc6ef', '#71e1d9', '#9af4db'].map((color, i) => {
    const inner = 9 + i * 10, outer = 112 - i * 9, bend = 120 - i * 21;
    return `<path d="M${inner} 0 C${inner} ${-bend} ${outer} ${-bend} ${outer} 0
      C${outer} ${bend} ${inner} ${bend} ${inner} 0Z"
      stroke="${color}" stroke-width="2.4"/>`;
  }).join('');
  const arrows = '<path fill="#87ddf9" d="M55 -96l13 6-13 6zm13 180-13 6 13 6z"/>';
  // Place the returning flux behind the front edge of the projected coil.
  const coilView = id => artwork(trace, copper, `scale(${size * .78} ${size * .43}) rotate(15)`, id);
  return `<g clip-path="url(#rear)">${coilView('rear-')}</g>
    <g fill="none">${loops}${arrows}<g transform="scale(-1 1)">${loops}${arrows}</g></g>
    <g clip-path="url(#front)">${coilView('front-')}</g>`;
}

// Sample the simulated plate temperature along the copper. Group segments
// by colour to keep the vector illustration small.
function heatIcon() {
  const { n, side, values, peak } = surface('inductor', coil, sample, scene, 'thermal', { k: 0.45, h: 18 });
  const terminals = { ...sample.art, tracks: sample.art.tracks.filter(t => t.role === 'lead') };
  const palette = ['#ff655d', '#ff7846', '#ff9144', '#ffab53', '#ffca65', '#ffea99'];
  const strokes = palette.map(() => '');
  const cell = v => Math.max(0, Math.min(n - 1, Math.floor((v / side + .5) * n)));
  for (const { pts } of winding) {
    let last = -1;
    for (let i = 1; i < pts.length; i++) {
      const [x, y] = pts[i], [px, py] = pts[i - 1];
      const rise = values[cell(x - cx) + n * cell(cy - y)];
      // Highlight the upper 35% of the range where the winding lies.
      const index = Math.max(0, Math.round((rise / peak - .65) * (palette.length - 1) / .35));
      if (last !== index) strokes[index] += `M${px.toFixed(2)} ${(-py).toFixed(2)}`;
      strokes[index] += `L${x.toFixed(2)} ${(-y).toFixed(2)}`;
      last = index;
    }
  }
  const paths = strokes.map((d, i) => `<path stroke="${palette[i]}" d="${d}"/>`).join('');
  return `<g fill="none" stroke-linecap="round" stroke-linejoin="round">
    <g transform="${fit}" stroke-width="${coil.traceW}">${paths}</g>
    ${artwork(terminals, copper, fit, 'thermal-')}
    <g transform="translate(${-cx * overviewScale} ${cy * overviewScale})" stroke="url(#heat)" stroke-width="5">
      <path d="M-24 26C-47 4 -7 -4 -28 -26"/>
      <path d="M2 37C-23 7 22 -6 -2 -37"/>
      <path d="M28 26C5 4 45 -4 24 -26"/>
    </g>
  </g>`;
}

const views = [
  ['Layout', artwork(sample.art, copper, fit)],
  ['Layer stack', stack],
  ['Magnetic field', fieldIcon()],
  ['Temperature rise', heatIcon()],
];
const overview = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="312" viewBox="0 0 1200 312">
<title>One inductor in four views</title>
<desc>Two-layer hexagonal spiral at 0.5 A. Layers separated for display. Schematic magnetic flux loops. Warm colours on the winding show relative temperature rise. The thermal estimate assumes a uniform plate with conductivity 0.45 W/(m·K) and combined cooling 18 W/(m²·K).</desc>
<defs>
  <linearGradient id="bg" x2="1" y2="1"><stop stop-color="#182c42"/><stop offset="1" stop-color="#0c1524"/></linearGradient>
  <clipPath id="rear"><rect x="-100" y="-55" width="200" height="55"/></clipPath>
  <clipPath id="front"><rect x="-100" y="0" width="200" height="55"/></clipPath>
  <linearGradient id="heat" x1="0" y1="1" x2="0" y2="0">
    <stop stop-color="#ff6953"/><stop offset=".52" stop-color="#ffad54"/><stop offset="1" stop-color="#ffe796"/>
  </linearGradient>
</defs>
<rect width="1200" height="312" rx="20" fill="url(#bg)"/>
<path d="M300 38v236M600 38v236M900 38v236" fill="none" stroke="#32445a"/>
${views.map(([title, image], i) => `<g transform="translate(${150 + i * 300} 130)">
  ${image}
  <text y="146" fill="#f0f6ff" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="bold">${title}</text>
</g>`).join('\n')}
</svg>
`;
await writeFile(new URL('overview.svg', dir), overview);
