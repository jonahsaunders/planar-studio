/* Nominal mechanical data transcribed from TDK's October 2022 drawing,
   pages 6–7 (without clamp recess). Dimensions are mm; these are core sets,
   not individual halves. Max post / min window dimensions govern clearance. */
import { rect } from './artwork.js';
export const CORE_SOURCE = 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_32_6_20.pdf';
const base = { manufacturer: 'TDK', material: 'N87', width: 31.75, depth: 20.35, postW: 6.35, postH: 20.35,
  postMaxW: 6.5, postMaxH: 20.75, innerLegSpan: 25.4, innerLegSpanMin: 24.9, outerLegW: 3.175,
  ae: 130, source: CORE_SOURCE, mounting: 'Adhesive or an external fixture; no integral screw holes. No clamp recess on B66457.' };
const core43 = { width: 43.2, widthMax: 44.1, depth: 27.9, postW: 8.1, postH: 27.9, postMaxW: 8.3, postMaxH: 28.5,
  innerLegSpan: 35.4, innerLegSpanMin: 34.7, outerLegW: 3.9, ae: 225,
  source: 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf', mounting: 'Clamp, tape or adhesive; no integral screw holes.' };
export const CORE_CATALOG = {
  'eelp22-stock-gap': { manufacturer:'TDK', material:'N87', name:'TDK EELP 22/6/16 · 2 × factory 0.05 mm gap · N87',
    parts:['2 × B66285G0050X187', '2 × B66286A2000X000 clamps'],
    width:21.8, widthMax:22.2, depth:15.8, postW:5, postH:15.8, postMaxW:5.1, postMaxH:16.1,
    innerLegSpan:16.8, innerLegSpanMin:16.4, outerLegW:2.5, ae:78.3, le:32.5, volume:2540,
    al:820e-9, factoryGap:.10, height:11.4, windowHeight:6.4, windowMin:6.2,
    source:'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_22_6_16.pdf',
    alScope:'Estimated pair AL from the 0.10 mm total-gap table; each ordered half has 0.05 ±0.01 mm gap. Measure assembled L; not a toleranced-AL assembly.',
    mounting:'Two B66286A2000X000 spring clamps. Reserve separate clamp clearance; ferrite openings alone do not verify clamp fit.' },
  'eelp32': { ...base, name: 'TDK EELP 32/6/20 · E + E · N87', parts: ['2 × B66457G0000X187'], le: 41.4, volume: 5390, al: 5700e-9, height: 12.7, windowHeight: 6.4, windowMin: 6.1 },
  // TDK ELP 43/10/28 drawing: 43.2 ±0.9 x 27.9 ±0.6 mm, post 8.1 ±0.2, leg span 35.4 ±0.7, depth 5.4 ±0.15.
  'eilp43': { manufacturer: 'TDK', material: 'N87', name: 'TDK EILP 43/10/28 · E + I · N87', parts: ['B66291G0000X187', 'B66291K0000X187'], ...core43, le: 50.8, volume: 11430, al: 8500e-9, height: 13.6, windowHeight: 5.4, windowMin: 5.25 },
  'eelp43': { manufacturer: 'TDK', material: 'N87', name: 'TDK EELP 43/10/28 · E + E · N87', parts: ['2 × B66291G0000X187'], ...core43, le: 61.6, volume: 13748, al: 7300e-9, height: 19, windowHeight: 10.8, windowMin: 10.5 },
  'eilp32': { ...base, name: 'TDK EILP 32/6/20 · E + I · N87', parts: ['B66457G0000X187', 'B66457K0000X187'], le: 35.1, volume: 4560, al: 6300e-9, height: 9.5, windowHeight: 3.2, windowMin: 3.05 },
};
export function corePresetPatch(id) {
  const p = CORE_CATALOG[id];
  if (!p) { if (id === 'custom') return { corePreset: id }; throw new Error('Unknown catalog core.'); }
  return { corePreset: id, magneticModel: 'ferrite', routedWindings: true, coreMaterial: 'N87', coreShape: 'rectangular',
    corePostW: p.postMaxW, corePostH: p.postMaxH, coreWindowHeight: p.windowMin, coreClearance: .25,
    coreAe: p.ae, coreLe: p.le, coreGap: p.factoryGap ?? 0, coreGapTreatment: p.factoryGap ? 'factory-gapped' : 'unmodified', shape: 'polygon', dOuter: p.factoryGap ? 14 : 22,
    primaryTurns: p.factoryGap ? 2 : 3, secondaryTurns: 2, traceW: .35, traceS: .2, windingOptions: {},
    leakageModel: 'geometry', coreLossModel: 'n87-fit', coreTemperature: 100, lossModel: 'ac' };
}
export function catalogFor(c) {
  if (!c.corePreset || c.corePreset === 'custom') return null;
  const p = CORE_CATALOG[c.corePreset];
  if (!p) throw new Error('Unknown catalog core.');
  if (p.factoryGap) {
    if (c.coreGap !== p.factoryGap || c.coreGapTreatment !== 'factory-gapped') throw new Error('Factory-gapped catalog assembly has a fixed total gap. Select Custom core to change the ordered parts.');
  } else {
    const film = c.coreGapTreatment === 'film';
    if (c.coreGap !== 0 && !film && c.coreGapTreatment !== 'ground-center-leg') throw new Error('Catalog parts are ungapped. Select Custom core or explicitly specify a ground center-leg assembly.');
    if (film && !(c.coreGap > 0 && c.coreGap <= 1)) throw new Error('Film spacing needs a total gap from 0 to 1 mm: one film on every mating face, two in series.');
    if (c.coreGap !== 0 && !film && (c.corePreset !== 'eelp32' || c.coreGap <= .1 || c.coreGap >= 1.5)) throw new Error('Published EELP32 N87 gap data requires 0.10 < gap < 1.50 mm.');
  }
  if (c.corePostW !== p.postMaxW || c.corePostH !== p.postMaxH || c.coreAe !== p.ae || c.coreLe !== p.le || c.coreWindowHeight !== p.windowMin || c.coreMaterial !== p.material || c.coreShape !== 'rectangular') throw new Error('Catalog dimensions were edited. Select Custom core before changing the assembly or magnetic data.');
  if (c.shape !== 'polygon') throw new Error('Catalog E cores require the rectangular winding shape. Select Square or use a custom core.');
  return p;
}
export function catalogAL(c, p) {
  // TDK EELP32 N87: AL[nH] = K1 * s[mm]^K2, page 6.
  // This is an ordered/prepared center-leg gap, not an ungapped stock part.
  // A film under all three legs puts two films in series with the flux path; both areas equal Ae.
  if (c.coreGapTreatment === 'film' && !p.factoryGap) return 1 / (1 / p.al + c.coreGap * 1e-3 / (4e-7 * Math.PI * p.ae * 1e-6));
  return p.factoryGap ? p.al : c.coreGap > 0 ? 208e-9 * c.coreGap ** -.819 : p.al;
}
export function coreOpenings(c) {
  const p = catalogFor(c), clearance = c.coreClearance;
  const center = rect(-c.corePostW/2-clearance, -c.corePostH/2-clearance, c.corePostW/2+clearance, c.corePostH/2+clearance);
  if (!p) return [center];
  const inner = p.innerLegSpanMin/2-clearance, outer = (p.widthMax ?? p.width+.65)/2+clearance, y = p.postMaxH/2+clearance;
  return [center, rect(-outer,-y,-inner,y), rect(inner,-y,outer,y)];
}
export function assemblyStatus(c, art) {
  const p = catalogFor(c); if (!p) return null;
  const slots = coreOpenings(c), issues = [];
  // Every generated track vertex and segment is checked against all rectangular
  // leg openings expanded by half track width. Axis slab clipping catches crossings.
  const hit = (a,b,box) => {
    let lo=0,hi=1;
    for(let k=0;k<2;k++) {const d=b[k]-a[k];if(Math.abs(d)<1e-12){if(a[k]<box[k]||a[k]>box[k+2])return false;}
      else {let u=(box[k]-a[k])/d,v=(box[k+2]-a[k])/d;if(u>v)[u,v]=[v,u];lo=Math.max(lo,u);hi=Math.min(hi,v);if(lo>hi)return false;}}
    return true;
  };
  slots.forEach((pts, slot) => {
    for(const t of art.tracks){const m=t.width/2+c.traceS, xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);const b=[Math.min(...xs)-m,Math.min(...ys)-m,Math.max(...xs)+m,Math.max(...ys)+m];
      if(t.pts.slice(1).some((v,i)=>hit(t.pts[i],v,b)))issues.push(`${t.layer} copper intersects core opening ${slot+1}. Reduce winding width/turns or move terminals.`);}
    for(const v of [...art.pads,...art.vias]){const m=(v.w||v.diameter)/2+c.traceS,xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
      if(v.x>=Math.min(...xs)-m&&v.x<=Math.max(...xs)+m&&v.y>=Math.min(...ys)-m&&v.y<=Math.max(...ys)+m)issues.push(`Terminal or via intersects core opening ${slot+1}.`);}
  });
  if(c.boardT+2*c.coreClearance>p.windowMin)issues.push('PCB and clearance exceed the minimum core window.');
  const film = c.coreGapTreatment === 'film';
  return { ...p, parts: film ? [...p.parts, `${+(c.coreGap/2).toFixed(3)} mm polyimide film on every mating face`] : c.coreGap > 0 && !p.factoryGap ? [`Prepared EELP32 N87 set: ${c.coreGap} mm total center-leg gap; supplier drawing required`, 'Base geometry: 2 × B66457G0000X187; do not substitute an ungapped pair'] : p.parts, modified: c.coreGap > 0 && !p.factoryGap && !film, issues: [...new Set(issues)], fits: !issues.length, openings: slots, cutoutStatus: 'Not checked against destination board' };
}

export function checkCoreCutouts(required, board, origin = [0,0], tolerance = .08) {
  // Require closed local loops, not just a nearby edge or the outside outline.
  const distance=(p,a,b)=>{const x=b[0]-a[0],y=b[1]-a[1],u=Math.max(0,Math.min(1,((p[0]-a[0])*x+(p[1]-a[1])*y)/(x*x+y*y||1)));return Math.hypot(p[0]-a[0]-u*x,p[1]-a[1]-u*y);};
  const directed=(a,b)=>a.every(p=>Math.min(...b.slice(1).map((q,i)=>distance(p,b[i],q)))<=tolerance);
  const results=required.map((loop,index)=>{
    const target=loop.map(([x,y])=>[x+origin[0],y-origin[1]]);
    const found=board.loops.some(loop=>directed(target,loop)&&directed(loop,target));
    return { opening:index+1, found };
  });
  return { results, complete: results.every(r=>r.found) };
}
