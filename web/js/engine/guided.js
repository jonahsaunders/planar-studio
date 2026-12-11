import { solveCoilForL } from './coil.js';
import { sizeNfcLoop } from './antenna.js';
import { boundsCopper } from './artwork.js';
import { fabricationFindings } from './fabrication.js';
import * as coil from '../ws/inductor.js';
import * as motor from '../ws/motor.js';
import * as filter from '../ws/filter.js';
import * as antenna from '../ws/antenna.js';
import * as transformer from '../ws/transformer.js';

const workspaces = { inductor: coil, motor, filter, antenna, transformer };
const supported = {
  inductor: c => !c.obstacleEnabled,
  antenna: c => ['patch', 'inset-patch', 'nfc'].includes(c.family),
  motor: c => ['rotary', 'dual-rotor'].includes(c.motorFamily) && c.rotaryWinding !== 'radial-wave',
  filter: c => c.family !== 'emi',
  transformer: c => c.family === 'aircore',
};

export function requirements(kind, c) {
  if (!supported[kind]?.(c)) return [];
  const band = ['bandpass', 'bandstop'].includes(c.band);
  const fields = {
    inductor: [['target','Inductance (µH)',c.starterProject==='inductor' ? .88 : 10], ['freq','Frequency (Hz)',c.freq], ['current','RMS current (A)',c.current]],
    filter: [...(band ? [['f1','Lower edge (Hz)',c.f1],['f2','Upper edge (Hz)',c.f2]]
      : [['fc','Cutoff (Hz)',c.fc]]), ['z0','Port impedance (Ω)',c.z0]],
    motor: [['target','Torque (mN·m)',40],['current','Peak current (A)',c.current],['rpm','Speed (rpm)',c.rpm]],
    transformer: [['target','Primary / secondary turns ratio',2],['freq','Frequency (Hz)',c.freq]],
    antenna: [['freq','Frequency (Hz)',c.freq], ...(c.family === 'nfc'
      ? [['target','Inductance (µH)',c.targetLoopL * 1e6 || 1]] : [['feedZ','Feed impedance (Ω)',c.feedZ]])],
  };
  return [...fields[kind], ['limit','Maximum copper span (mm)', kind === 'inductor' ? 40 : 100]];
}

function trials(kind, c, s) {
  const shifts = [-2,-1,0,1,2];
  switch (kind) {
    case 'inductor': return [0.65,0.8,1,1.2,1.45].map(factor => () => {
      const traceW = Math.max(c.fabricationProfile?.minTrace || 0.025, c.traceW * factor);
      const {cfg} = solveCoilForL({...c, traceW}, s.target * 1e-6, {dMax:s.limit - c.padSize, segmentCap:3600});
      return {traceW, turns:cfg.turns, dOuter:cfg.dOuter, dInner:cfg.dInner};
    });
    case 'motor': return shifts.map(delta => () => ({
      turns: Math.max(1, c.turns - 2 + delta),
      traceW: Math.max(c.fabricationProfile?.minTrace || .075, c.traceW * (1 - delta * .16)),
    }));
    case 'filter': return shifts.map(delta => () => ({
      order:Math.max(1, Math.min(12,c.order + delta)), fixedDesign:null, tuning:{}, hairpinExtraction:null,
    }));
    case 'antenna': return shifts.map(delta => () => {
      if (c.family !== 'nfc') return {lengthScale:1 + delta * 0.02};
      const loopTurns = Math.max(1, c.loopTurns + delta), targetLoopL = s.target * 1e-6;
      return {loopTurns,targetLoopL,loopDiameter:sizeNfcLoop({...c,loopTurns,targetLoopL})};
    });
    case 'transformer': return shifts.map(delta => () => {
      const secondaryTurns = Math.max(1,c.secondaryTurns + delta);
      return {primaryTurns:Math.max(1,Math.round(s.target * secondaryTurns)),secondaryTurns};
    });
  }
}

function metrics(kind, c, r, target) {
  const a = r.analysis;
  const rel = value => Math.abs(value/target-1);
  switch (kind) {
    case 'inductor':
      if (!a.drc.turnsOK || !a.drc.clearanceOK || a.srf < 3*c.freq || rel(a.L*1e6) > .05)
        throw new Error('Allow more room or reduce the target. Search requires ±5% and 3× resonance margin.');
      return [rel(a.L*1e6),a.Ploss,'Copper loss (W)'];
    case 'motor':
      if (!r.motor?.winding?.balanced || !r.art.meta.busRouted || !a.drc.turnsOK)
        throw new Error('Choose a routable balanced rotary winding.');
      return [rel(r.motor.torque*1e3),r.motor.Pcu,'Copper loss (W)'];
    case 'transformer': return [rel(a.ratio),a.loss,'DC copper loss (W)'];
    case 'filter': {
      const m = r.response.metrics;
      // Rank the actual -3 dB crossings. Peak loss alone favors a broad
      // low-order response even when it misses both requested band edges.
      const band = c.band==='bandpass' || c.band==='bandstop';
      if (band ? !m.edges3.every(Number.isFinite) : !Number.isFinite(m.cutoff))
        throw new Error('No −3 dB crossing in the sweep. Adjust the span in Advanced.');
      const edgeError = band
        ? Math.max(Math.abs(m.edges3[0]-c.f1), Math.abs(m.edges3[1]-c.f2))/(c.f2-c.f1)
        : Math.abs(m.cutoff/c.fc-1);
      return [edgeError, m.insertionLoss, 'Insertion loss (dB)', m.worstReturnLoss];
    }
    case 'antenna': {
      if (c.family !== 'nfc') return [Math.abs(a.resonance/c.freq-1),Math.abs(a.feedZ-c.feedZ),'Feed error (Ω)'];
      if (!(a.externalC > 0)) throw new Error('The loop would need non-positive tuning capacitance.');
      return [rel(a.inductance*1e6), a.resistance,'DC resistance (Ω)'];
    }
  }
}

export function guidedSearch(kind, config, settings, env = {}, progress = () => {}) {
  const fields = requirements(kind,config);
  if (!fields.length) throw new Error('Use the family-specific tools in Advanced mode.');
  const inputs = Object.fromEntries(fields.map(([key]) => [key,settings[key]]));
  if ((kind==='inductor' && inputs.limit<=config.padSize) || Object.values(inputs).some(value=>!Number.isFinite(value)||value<=0) ||
      inputs.limit > 2000 || inputs.limit < 2 || inputs.f2 <= inputs.f1)
    throw new Error('Enter positive values, ordered band edges and a 2–2000 mm span.');
  const {target,limit,...operating} = inputs;
  const base = {...config,...operating};
  const candidates = [], rejected = [], seen = new Set();
  for (const trial of trials(kind,base,inputs)) {
    try {
      const patch = {...operating,...trial()}, key = JSON.stringify(patch);
      if (seen.has(key)) continue;
      seen.add(key);
      const c = {...config,...patch}, ws = workspaces[kind], r = ws.compute(c,env);
      const issue = r.art.meta.routingError || r.art.meta.placementError ||
        fabricationFindings(r.art,c.fabricationProfile)[0] || ws.notes(c,r).find(n=>n.level==='error')?.text;
      if (issue) throw new Error(issue);
      const box = boundsCopper(r.art);
      if (Math.max(box.w,box.h)>limit) throw new Error('Increase the maximum copper span.');
      const [error, cost, label, returnLoss = 0] = metrics(kind,c,r,target);
      if (![error,cost,returnLoss,box.w,box.h].every(Number.isFinite)) throw new Error('No finite performance estimate.');
      const area=box.w*box.h;
      candidates.push({patch,error,cost,area,label,returnLoss,width:box.w,height:box.h,
        description:ws.status(c,r).summary, primitives:r.art.tracks.reduce((n,t)=>n+t.pts.length-1,0)+r.art.vias.length+r.art.arcs.length+r.art.pads.length});
    } catch (e) { rejected.push(e.message); }
    progress({done:candidates.length+rejected.length,total:5});
  }
  for (const a of candidates) {
    a.pareto = !candidates.some(b=>b.error<=a.error && b.cost<=a.cost && b.area<=a.area && b.returnLoss>=a.returnLoss &&
      (b.error<a.error || b.cost<a.cost || b.area<a.area || b.returnLoss>a.returnLoss));
  }
  candidates.sort((a,b)=>Number(b.pareto)-Number(a.pareto)||a.error-b.error||a.area-b.area);
  return { candidates, rejected:[...new Set(rejected)] };
}
