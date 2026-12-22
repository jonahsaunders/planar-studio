/* ============================================================================
   EXPORTERS — one artwork, six file formats.

   Placing straight into the open board is the normal path. These exist for
   the cases it does not cover: a footprint you want in a library and reuse
   next year, a board file for someone who does not have the plugin, DXF for a
   mechanical model or an FEA mesh, SVG for a document, JSON so the design can
   be rebuilt or diffed.

   KiCad's board Y axis points down; artwork's points up. `toKicad` in
   artwork.js is the only place that flips, and these writers negate at the
   point of emission for the same reason: one conversion, visible where it
   happens.
   ========================================================================= */

import { assertRoutable, bounds, boundsCopper, decimate, copperLength, copperArea, pad, rect, segmentCount } from './artwork.js';

const f3 = (v) => {
  const x = Math.abs(v) < 5e-7 ? 0 : v;
  return x.toFixed(6).replace(/\.?0+$/, '') || '0';
};

/* A KiCad string token. Names and nets are free text, and one stray quote or
   backslash would make the whole file unreadable. */
const quote = (value) => `"${String(value ?? '').replace(/[\\"]/g, '\\$&').replace(/\r/g, '').replace(/\n/g, '\\n').replace(/\t/g, ' ')}"`;

const TECH_LAYERS = [
  [32, 'B.Adhes', 'user', 'B.Adhesive'], [33, 'F.Adhes', 'user', 'F.Adhesive'],
  [34, 'B.Paste', 'user'], [35, 'F.Paste', 'user'],
  [36, 'B.SilkS', 'user', 'B.Silkscreen'], [37, 'F.SilkS', 'user', 'F.Silkscreen'],
  [38, 'B.Mask', 'user'], [39, 'F.Mask', 'user'],
  [40, 'Dwgs.User', 'user', 'User.Drawings'], [41, 'Cmts.User', 'user', 'User.Comments'],
  [42, 'Eco1.User', 'user', 'User.Eco1'], [43, 'Eco2.User', 'user', 'User.Eco2'],
  [44, 'Edge.Cuts', 'user'], [45, 'Margin', 'user'],
  [46, 'B.CrtYd', 'user', 'B.Courtyard'], [47, 'F.CrtYd', 'user', 'F.Courtyard'],
  [48, 'B.Fab', 'user'], [49, 'F.Fab', 'user'],
];

const KICAD_COLORS = ['#C83434', '#7FC64D', '#CC7FCC', '#4CC3BD', '#BC8455',
  '#70A2E8', '#42B8B8', '#C7C74C', '#DE8686', '#3EBF3E', '#B37DB3', '#5BB8CE',
  '#A87A54', '#6E7FD6', '#5FB89B', '#4D7FC4'];

function prepared(A, tol) {
  if (!(tol > 0) || A.meta.exactPaths) return A;
  return { ...A, tracks: A.tracks.map((t) => ({ ...t, pts: decimate(t.pts, tol) })) };
}

/* Every copper layer the artwork actually touches, in stack order. */
export function usedLayers(A) {
  const order = ['F.Cu'].concat(Array.from({ length: 30 }, (_, i) => `In${i + 1}.Cu`)).concat(['B.Cu']);
  const seen = new Set(A.tracks.map((t) => t.layer).concat(A.pads.map((p) => p.layer)));
  return order.filter((n) => seen.has(n));
}

/* --------------------------------------------------------------------------
   KiCad footprint (.kicad_mod)
   ----------------------------------------------------------------------- */

export function exportKicadMod(A, opt = {}) {
  assertRoutable(A);
  const art = prepared(A, opt.tolerance);
  const name = opt.name || art.meta.name || 'planar';
  const b = bounds(art);
  const R = Math.max(Math.abs(b.x0), Math.abs(b.x1), Math.abs(b.y0), Math.abs(b.y1)) + 1;
  const L = [];

  L.push(`(footprint ${quote(name)}`);
  L.push(`  (version 20221018)`);
  L.push(`  (generator "planar-studio")`);
  L.push(`  (layer "F.Cu")`);
  L.push(`  (descr ${quote(opt.description || art.meta.kind || 'Planar Studio structure')})`);
  L.push(`  (tags ${quote(opt.tags || 'planar studio')})`);
  L.push(`  (attr ${art.pads.some(p => p.drill > 0) || art.vias.length ? 'through_hole' : 'smd'})`);
  L.push(`  (fp_text reference "${opt.reference || ({ antenna: 'ANT**', transformer: 'T**' })[art.meta.kind] || 'L**'}" (at 0 ${f3(-b.y1 - 1.6)} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))`);
  L.push(`  (fp_text value ${quote(name)} (at 0 ${f3(-b.y0 + 1.6)} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))`);

  for (const t of art.tracks) {
    for (let i = 1; i < t.pts.length; i++) {
      const a = t.pts[i - 1], c = t.pts[i];
      if (Math.abs(a[0] - c[0]) < 1e-7 && Math.abs(a[1] - c[1]) < 1e-7) continue;
      L.push(`  (fp_line (start ${f3(a[0])} ${f3(-a[1])}) (end ${f3(c[0])} ${f3(-c[1])}) `
        + `(stroke (width ${f3(t.width)}) (type solid)) (layer "${t.layer}"))`);
    }
  }
  for (const a of art.arcs) {
    L.push(`  (fp_arc (start ${f3(a.start[0])} ${f3(-a.start[1])}) (mid ${f3(a.mid[0])} ${f3(-a.mid[1])}) `
      + `(end ${f3(a.end[0])} ${f3(-a.end[1])}) (stroke (width ${f3(a.width)}) (type solid)) (layer "${a.layer}"))`);
  }
  for (const v of art.vias) {
    L.push(`  (pad "" thru_hole circle (at ${f3(v.x)} ${f3(-v.y)}) (size ${f3(v.diameter)} ${f3(v.diameter)}) `
      + `(drill ${f3(v.drill)}) (layers "*.Cu"))`);
  }
  for (const p of art.pads) {
    const shape = p.shape === 'rect' ? 'rect' : 'circle';
    const type = p.drill > 0 ? 'thru_hole' : 'smd';
    const layers = p.drill > 0 ? '"*.Cu" "*.Mask"' : `"${p.layer}"${p.mask === false ? '' : ` "${p.layer.replace('.Cu', '.Mask')}"`}`;
    L.push(`  (pad ${quote(p.number)} ${type} ${shape} (at ${f3(p.x)} ${f3(-p.y)}) (size ${f3(p.w)} ${f3(p.h)}) `
      + (p.drill > 0 ? `(drill ${f3(p.drill)}) ` : '') + `(layers ${layers}))`);
  }
  for (const t of art.labels) {
    L.push(`  (fp_text user ${quote(t.text)} (at ${f3(t.x)} ${f3(-t.y)} 0) (layer "${t.layer}") `
      + `(effects (font (size ${f3(t.size)} ${f3(t.size)}) (thickness ${f3(t.size * 0.15)}))))`);
  }
  L.push(`  (fp_circle (center 0 0) (end ${f3(R)} 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))`);
  L.push(`)`);
  return L.join('\n') + '\n';
}

/* --------------------------------------------------------------------------
   KiCad board (.kicad_pcb)
   ----------------------------------------------------------------------- */

export function exportKicadPcb(A, opt = {}) {
  assertRoutable(A);
  let art = prepared(A, opt.tolerance);
  let referencePlane = opt.referencePlane;
  if (art.meta.kind === 'filter' && !art.outline.length) {
    const b = boundsCopper(art);
    let extent = b;
    if (art.meta.rfReferenceLayer && !referencePlane) {
      const portPads = art.pads.filter(p => p.role === 'port');
      const ground = [portPads[0], portPads.at(-1)].filter(Boolean).map((port, i) => {
        const x = i ? b.x1 + port.w : b.x0 - port.w;
        return pad(x, port.y, { w: port.w, drill: port.drill || Math.min(0.7, port.w / 2), layer: port.layer,
          number: 'G' + (i + 1), role: 'reference-port', net: 'GND' });
      });
      art = { ...art, pads: [...art.pads, ...ground] };
      extent = boundsCopper(art);
      const inset = art.meta.rfPlaneInset || 3;
      referencePlane = { layer: art.meta.rfReferenceLayer,
        polygon: rect(extent.x0 - inset, extent.y0 - inset, extent.x1 + inset, extent.y1 + inset),
        clearance: art.meta.rfPlaneClearance || 0.2 };
      extent = { ...extent, x0: extent.x0 - inset, y0: extent.y0 - inset, x1: extent.x1 + inset, y1: extent.y1 + inset };
    }
    art = { ...art, outline: [{ layer: 'Edge.Cuts', pts: rect(extent.x0 - 1, extent.y0 - 1, extent.x1 + 1, extent.y1 + 1) }] };
  }
  // A PCB needs a complete, even copper stack, including unused inner layers.
  // Sparse transformer assignments must retain their actual KiCad layer IDs.
  const touched = [...usedLayers(art), ...(art.meta.boardLayers || [])];
  const inner = Math.max(0, ...touched.filter(n => /^In\d+\.Cu$/.test(n)).map(n => Number(n.match(/\d+/)[0])));
  const count = Math.max(2, inner + 2 + inner % 2);
  const layers = ['F.Cu', ...Array.from({ length: count - 2 }, (_, i) => `In${i + 1}.Cu`), 'B.Cu'];
  const L = [];

  L.push(`(kicad_pcb (version 20221018) (generator "planar-studio")`);
  L.push(`  (general (thickness ${f3(opt.boardThickness || 1.6)}))`);
  L.push(`  (paper "A4")`);
  L.push(`  (layers`);
  layers.forEach((n) => {
    const num = n === 'F.Cu' ? 0 : n === 'B.Cu' ? 31 : Number(n.match(/\d+/)[0]);
    L.push(`    (${num} "${n}" signal)`);
  });
  for (const t of TECH_LAYERS) L.push(`    (${t[0]} "${t[1]}" ${t[2]}${t[3] ? ` "${t[3]}"` : ''})`);
  L.push(`  )`);
  L.push(`  (setup (pad_to_mask_clearance 0) (grid_origin 0 0))`);

  // Nets: index 0 is the unconnected net and must exist.
  const netNames = ['""'];
  const netIndex = new Map();
  const allNets = new Set();
  [...art.tracks, ...art.arcs, ...art.vias, ...art.pads].forEach((o) => { if (o.net) allNets.add(o.net); });
  if (referencePlane) allNets.add('GND');
  for (const n of Array.from(allNets).sort()) { netNames.push(quote(n)); netIndex.set(n, netNames.length - 1); }
  netNames.forEach((n, i) => L.push(`  (net ${i} ${n})`));
  const netOf = (o) => (o.net && netIndex.has(o.net) ? netIndex.get(o.net) : 0);

  if (art.meta.kind === 'filter') {
    for (const p of art.pads.filter(p => p.drill > 0)) {
      L.push(`  (footprint "Planar_Filter_Terminal" (layer "${p.layer}") (at ${f3(p.x)} ${f3(-p.y)}) (attr through_hole)`
        + ` (pad ${quote(p.number)} thru_hole circle (at 0 0) (size ${f3(p.w)} ${f3(p.h)}) (drill ${f3(p.drill)})`
        + ` (layers "*.Cu" "*.Mask") (net ${netOf(p)} ${quote(p.net)})))`);
    }
    art = { ...art, pads: art.pads.filter(p => !(p.drill > 0)) };
  }

  for (const o of art.outline) {
    for (let i = 1; i < o.pts.length; i++) {
      const a = o.pts[i - 1], c = o.pts[i];
      L.push(`  (gr_line (start ${f3(a[0])} ${f3(-a[1])}) (end ${f3(c[0])} ${f3(-c[1])}) `
        + `(stroke (width 0.1) (type solid)) (layer "${o.layer || 'Edge.Cuts'}"))`);
    }
  }

  for (const t of art.tracks) {
    const net = netOf(t);
    for (let i = 1; i < t.pts.length; i++) {
      const a = t.pts[i - 1], c = t.pts[i];
      if (Math.abs(a[0] - c[0]) < 1e-7 && Math.abs(a[1] - c[1]) < 1e-7) continue;
      L.push(`  (segment (start ${f3(a[0])} ${f3(-a[1])}) (end ${f3(c[0])} ${f3(-c[1])}) `
        + `(width ${f3(t.width)}) (layer "${t.layer}") (net ${net}))`);
    }
  }
  for (const a of art.arcs) {
    L.push(`  (arc (start ${f3(a.start[0])} ${f3(-a.start[1])}) (mid ${f3(a.mid[0])} ${f3(-a.mid[1])}) `
      + `(end ${f3(a.end[0])} ${f3(-a.end[1])}) (width ${f3(a.width)}) (layer "${a.layer}") (net ${netOf(a)}))`);
  }
  for (const v of art.vias) {
    L.push(`  (via (at ${f3(v.x)} ${f3(-v.y)}) (size ${f3(v.diameter)}) (drill ${f3(v.drill)}) `
      + `(layers "F.Cu" "B.Cu") (net ${netOf(v)}))`);
  }
  for (const p of art.pads) {
    if (p.drill > 0) {
      L.push(`  (via (at ${f3(p.x)} ${f3(-p.y)}) (size ${f3(Math.max(p.w, p.h))}) `
        + `(drill ${f3(p.drill)}) (layers "F.Cu" "B.Cu") (net ${netOf(p)}))`);
    } else {
      const mask = p.mask === false ? '' : ` "${p.layer.replace('.Cu', '.Mask')}"`;
      L.push(`  (footprint "planar-pad" (layer "F.Cu") (at ${f3(p.x)} ${f3(-p.y)}) (attr smd)`
        + ` (pad ${quote(p.number)} smd ${p.shape === 'rect' ? 'rect' : 'circle'} (at 0 0) (size ${f3(p.w)} ${f3(p.h)})`
        + ` (layers "${p.layer}"${mask}) (net ${netOf(p)} ${quote(p.net)})))`);
    }
  }
  for (const t of art.labels) {
    L.push(`  (gr_text ${quote(t.text)} (at ${f3(t.x)} ${f3(-t.y)}) (layer "${t.layer}") `
      + `(effects (font (size ${f3(t.size)} ${f3(t.size)}) (thickness ${f3(t.size * 0.15)}))))`);
  }
  if (referencePlane) {
    const { layer, polygon, clearance } = referencePlane;
    const vertices = polygon.slice(0, -1).map(([x, y]) => `(xy ${f3(x)} ${f3(-y)})`).join(' ');
    L.push(`  (zone (net ${netIndex.get('GND')}) (net_name "GND") (layer "${layer}") (hatch edge 0.5)`
      + ` (connect_pads (clearance ${f3(clearance)})) (min_thickness 0.1)`
      + ` (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3) (island_removal_mode 1)) (polygon (pts ${vertices})))`);
  }
  L.push(`)`);
  return L.join('\n') + '\n';
}

/* --------------------------------------------------------------------------
   SVG — 1 user unit = 1 mm
   ----------------------------------------------------------------------- */

export function exportSvg(A, opt = {}) {
  const art = prepared(A, opt.tolerance);
  const b = bounds(art);
  const m = opt.margin != null ? opt.margin : 2;
  const x0 = b.x0 - m, y0 = -b.y1 - m, w = b.w + 2 * m, h = b.h + 2 * m;
  const bg = opt.background || '#0D1117';
  const S = [];
  S.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${w.toFixed(2)}mm" height="${h.toFixed(2)}mm" `
    + `viewBox="${x0.toFixed(3)} ${y0.toFixed(3)} ${w.toFixed(3)} ${h.toFixed(3)}">`);
  S.push(`<title>${(opt.name || art.meta.name || 'planar-studio').replace(/[<&]/g, '')}</title>`);
  if (bg !== 'none') S.push(`<rect x="${x0}" y="${y0}" width="${w}" height="${h}" fill="${bg}"/>`);

  const layers = usedLayers(art);
  // Draw the back layers first so the front sits on top, as KiCad shows it.
  for (let i = layers.length - 1; i >= 0; i--) {
    const ln = layers[i];
    const colour = (opt.colors && opt.colors[ln]) || (ln === 'B.Cu' ? KICAD_COLORS[15] : KICAD_COLORS[i % KICAD_COLORS.length]);
    const group = art.tracks.filter((t) => t.layer === ln);
    const pads = art.pads.filter(p => !p.drill && p.layer === ln);
    if (!group.length && !pads.length) continue;
    S.push(`<g id="${ln.replace('.', '_')}" fill="none" stroke="${colour}" stroke-linecap="round" stroke-linejoin="round">`);
    // Fill adjacent rectangles together so anti-aliasing cannot introduce
    // artificial dark seams through continuous stepped antenna copper.
    const rectangles = pads.filter(p => p.shape === 'rect');
    if (rectangles.length) S.push(`<path fill="${colour}" stroke="none" d="${rectangles.map(p => {
      const x0 = f3(p.x - p.w / 2), x1 = f3(p.x + p.w / 2), y0 = f3(-p.y - p.h / 2), y1 = f3(-p.y + p.h / 2);
      return `M${x0} ${y0}H${x1}V${y1}H${x0}Z`;
    }).join(' ')}"/>`);
    for (const p of pads.filter(p => p.shape !== 'rect')) S.push(`<circle cx="${f3(p.x)}" cy="${f3(-p.y)}" r="${f3(p.w / 2)}" fill="${colour}" stroke="none"/>`);
    for (const t of group) {
      S.push(`<path stroke-width="${f3(t.width)}" d="${pathD(t.pts)}"/>`);
    }
    S.push(`</g>`);
  }
  if (art.vias.length) {
    S.push(`<g id="vias" fill="#D8D2C4">`);
    for (const v of art.vias) S.push(`<circle cx="${f3(v.x)}" cy="${f3(-v.y)}" r="${f3(v.diameter / 2)}"/>`);
    S.push(`</g>`);
  }
  const drilledPads = art.pads.filter(p => p.drill > 0);
  if (drilledPads.length) {
    S.push(`<g id="pads" fill="#E8B23A">`);
    for (const p of drilledPads) S.push(`<circle cx="${f3(p.x)}" cy="${f3(-p.y)}" r="${f3(Math.max(p.w, p.h) / 2)}"/>`);
    S.push(`</g>`);
  }
  if (art.outline.length) {
    S.push(`<g id="outline" fill="none" stroke="#F0C674" stroke-width="0.15">`);
    for (const o of art.outline) S.push(`<path d="${pathD(o.pts)}"/>`);
    S.push(`</g>`);
  }
  if (art.labels.length) {
    const xml = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
    S.push('<g id="labels" fill="#E6EDF3" font-family="monospace" text-anchor="middle" dominant-baseline="middle">');
    for (const l of art.labels) S.push(`<text x="${f3(l.x)}" y="${f3(-l.y)}" font-size="${f3(l.size)}">${xml(l.text)}</text>`);
    S.push('</g>');
  }
  S.push(`</svg>`);
  return S.join('\n');
}

function pathD(pts) {
  let d = '';
  for (let i = 0; i < pts.length; i++) d += (i ? 'L' : 'M') + f3(pts[i][0]) + ' ' + f3(-pts[i][1]) + ' ';
  return d.trim();
}

/* --------------------------------------------------------------------------
   DXF R12 — POLYLINE / VERTEX / SEQEND, one DXF layer per copper layer
   ----------------------------------------------------------------------- */

export function exportDxf(A, opt = {}) {
  const art = prepared(A, opt.tolerance);
  const layers = [...new Set([...usedLayers(art), ...art.labels.map(l => l.layer)])];
  const dxfName = (n) => n.replace(/\./g, '_');
  const g = [];
  const put = (code, val) => { g.push(String(code)); g.push(String(val)); };

  put(0, 'SECTION'); put(2, 'HEADER'); put(0, 'ENDSEC');
  put(0, 'SECTION'); put(2, 'TABLES');
  put(0, 'TABLE'); put(2, 'LAYER'); put(70, layers.length + 2);
  layers.forEach((n, i) => { put(0, 'LAYER'); put(2, dxfName(n)); put(70, 0); put(62, (i % 7) + 1); put(6, 'CONTINUOUS'); });
  put(0, 'LAYER'); put(2, 'VIAS'); put(70, 0); put(62, 8); put(6, 'CONTINUOUS');
  put(0, 'LAYER'); put(2, 'OUTLINE'); put(70, 0); put(62, 2); put(6, 'CONTINUOUS');
  put(0, 'ENDTAB'); put(0, 'ENDSEC');

  put(0, 'SECTION'); put(2, 'ENTITIES');
  for (const t of art.tracks) {
    if (t.pts.length < 2) continue;
    const ln = dxfName(t.layer);
    put(0, 'POLYLINE'); put(8, ln); put(66, 1); put(70, 0);
    for (const p of t.pts) { put(0, 'VERTEX'); put(8, ln); put(10, f3(p[0])); put(20, f3(p[1])); put(30, 0); }
    put(0, 'SEQEND'); put(8, ln);
  }
  for (const o of art.outline) {
    if (o.pts.length < 2) continue;
    put(0, 'POLYLINE'); put(8, 'OUTLINE'); put(66, 1); put(70, 1);
    for (const p of o.pts) { put(0, 'VERTEX'); put(8, 'OUTLINE'); put(10, f3(p[0])); put(20, f3(p[1])); put(30, 0); }
    put(0, 'SEQEND'); put(8, 'OUTLINE');
  }
  for (const v of art.vias) {
    put(0, 'CIRCLE'); put(8, 'VIAS'); put(10, f3(v.x)); put(20, f3(v.y)); put(30, 0); put(40, f3(v.diameter / 2));
  }
  for (const p of art.pads) {
    const ln = p.drill > 0 ? 'VIAS' : dxfName(p.layer);
    if (p.shape === 'rect') {
      put(0, 'POLYLINE'); put(8, ln); put(66, 1); put(70, 1);
      for (const [x, y] of [[-1,-1], [1,-1], [1,1], [-1,1]]) { put(0, 'VERTEX'); put(8, ln); put(10, f3(p.x + x * p.w / 2)); put(20, f3(p.y + y * p.h / 2)); put(30, 0); }
      put(0, 'SEQEND'); put(8, ln);
    } else { put(0, 'CIRCLE'); put(8, ln); put(10, f3(p.x)); put(20, f3(p.y)); put(30, 0); put(40, f3(p.w / 2)); }
  }
  for (const l of art.labels) {
    put(0, 'TEXT'); put(8, dxfName(l.layer)); put(10, f3(l.x)); put(20, f3(l.y)); put(30, 0);
    put(40, f3(l.size)); put(1, String(l.text).replace(/[\r\n]/g, ' '));
  }
  put(0, 'ENDSEC'); put(0, 'EOF');
  return g.join('\n') + '\n';
}

/* --------------------------------------------------------------------------
   JSON — the design, not the drawing, so it can be rebuilt or diffed
   ----------------------------------------------------------------------- */

export function exportJson(payload) {
  return JSON.stringify({
    tool: 'planar-studio',
    version: payload.version || '1.0.0',
    generated: new Date().toISOString(),
    ...payload,
  }, null, 2) + '\n';
}

/* --------------------------------------------------------------------------
   Specification sheet
   ----------------------------------------------------------------------- */

export function exportSpec(sections, opt = {}) {
  const out = [];
  out.push(`# ${opt.title || 'Planar Studio design'}`);
  out.push('');
  if (opt.subtitle) { out.push(opt.subtitle); out.push(''); }
  out.push(`Generated ${new Date().toISOString().replace('T', ' ').slice(0, 19)} by Planar Studio.`);
  out.push('');
  for (const sec of sections) {
    if (!sec || !sec.rows || !sec.rows.length) continue;
    out.push(`## ${sec.title}`);
    out.push('');
    if (sec.note) { out.push(sec.note); out.push(''); }
    out.push('| Quantity | Value |');
    out.push('|---|---|');
    for (const [k, v] of sec.rows) out.push(`| ${k} | ${v} |`);
    out.push('');
  }
  if (opt.notes && opt.notes.length) {
    out.push('## Notes');
    out.push('');
    for (const n of opt.notes) out.push(`- ${typeof n === 'string' ? n : n.text}`);
    out.push('');
  }
  if (opt.references && opt.references.length) {
    out.push('## References');
    out.push('');
    for (const r of opt.references) out.push(`- ${r}`);
    out.push('');
  }
  return out.join('\n');
}

/* --------------------------------------------------------------------------
   Size estimate, shown before an export or a placement is committed
   ----------------------------------------------------------------------- */

export function estimate(A, tol) {
  const art = prepared(A, tol);
  const segs = segmentCount(art);
  const areas = copperArea(art);
  let area = 0;
  for (const v of areas.values()) area += v;
  return {
    segments: segs,
    vias: art.vias.length + art.pads.filter(p => p.drill > 0).length,
    pads: art.pads.filter(p => !p.drill).length,
    tracks: art.tracks.length,
    copperLengthMM: copperLength(art),
    copperAreaMM2: area,
    // A KiCad segment s-expression runs about 110 bytes once coordinates are
    // written out; close enough to warn before opening a 40 MB board.
    approxBytes: segs * 110 + art.vias.length * 90,
    bounds: bounds(art),
  };
}
