import {stackConfig} from './stack.js';
import {unitCost,checks,processVariation} from './limits.js';
import { toleranceStudy, random } from './studies.js';
import { copperArea } from './artwork.js';
import { solveCoilForL, OZ_MM } from './coil.js';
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

function metrics(kind, c, r, target,guard=true,options={}) {
  const a = r.analysis;
  const rel = value => Math.abs(value/target-1);
  switch (kind) {
    case 'inductor':
      if (guard) {
        const box=boundsCopper(r.art);
        const misses=checks(c,a,{...options,targetL:target*1e-6,errorPct:options.maxError||5,minQ:options.minQ||1},
          Math.max(box.w,box.h)).filter(q=>!q.pass);
        if(misses.length)throw Error(misses.map(q=>q.label).join(', ')+'. '+misses[0].help);
      }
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
        throw new Error('No −3 dB crossing in the sweep. Adjust the span in Expert.');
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

export function requirementStatus(kind,c,r) {
  const goal=c.studio?.goal;
  if(!goal)return [];
  const {target,limit,...operating}=goal;
  const b=boundsCopper(r.art),span=Math.max(b.w,b.h);
  const result=[[span<=limit,'Copper span '+span.toFixed(2)+' / '+limit+' mm']];
  for(const [key,label] of requirements(kind,c)){
    if(key in operating && c[key]!==operating[key])result.push([false,label+' changed from '+operating[key]]);
  }
  try{
    if(!requirements(kind,c).length || c.studio.family!==(c.family||c.motorFamily||kind))throw Error();
    const [error,cost,label]=metrics(kind,c,r,target,false);
    const options=c.studio.search||{};
    result.push([error<=(options.maxError||5)/100,'Target deviation '+(100*error).toFixed(2)+'%']);
    if(options.maxCost)result.push([cost<=options.maxCost,label+' ≤ '+options.maxCost]);
    if(kind==='inductor'){
      result.push([r.analysis.srf>=(options.srfMargin||3)*c.freq,'Modeled resonance margin '+(r.analysis.srf/c.freq).toFixed(2)+'×']);
      result.push([r.analysis.Q>=(options.minQ||1),'Quality factor ≥ '+(options.minQ||1)]);
      if(options.maxRise)result.push([r.analysis.rise<=options.maxRise,'Trace rise ≤ '+options.maxRise+' K']);
    }
  }catch{result.push([false,'Update the requirements for this construction.']);}
  return result;
}
export function rankDesigns(candidates,objective='error'){
  const value=(p,k)=>k==='yield'?-(p.yield||0):k==='returnLoss'?-p.returnLoss:(p[k]??0);
  const keys=['error','cost','area','returnLoss','yield','material','price'];
  for(const a of candidates)a.pareto=!candidates.some(b=>keys.every(k=>value(b,k)<=value(a,k)) &&
    keys.some(k=>value(b,k)<value(a,k)));
  return candidates.sort((a,b)=>Number(b.pareto)-Number(a.pareto)||value(a,objective)-value(b,objective)||a.error-b.error||a.area-b.area);
}
export const tunable={
  inductor:['traceW','traceS','dOuter','turns'],filter:['order','zRes','feedLength'],
  motor:['turns','traceW','traceS'],antenna:['lengthScale','loopTurns','loopDiameter'],
  transformer:['primaryTurns','secondaryTurns','traceW'],
};

export function guidedSearch(kind, config, settings, env = {}, progress = (_update) => {}, options={}) {
  const fields = requirements(kind,config);
  if (!fields.length) throw new Error('Use the family-specific tools in Expert mode.');
  const inputs = Object.fromEntries(fields.map(([key]) => [key,settings[key]]));
  if ((kind==='inductor' && inputs.limit<=config.padSize) || Object.values(inputs).some(value=>!Number.isFinite(value)||value<=0) ||
      inputs.limit > 2000 || inputs.limit < 2 || inputs.f2 <= inputs.f1)
    throw new Error('Enter positive values, ordered band edges and a 2–2000 mm span.');
  for(const k of ['maxCost','maxError','maxRise','minQ','minYield','srfMargin']){
    const value=options[k];
    if(value!=null&&(!Number.isFinite(value)||value<0))throw Error('Limits must be finite and nonnegative.');
  }
  if(options.minYield>100)throw Error('Minimum yield cannot exceed 100%.');
  if(options.srfMargin && options.srfMargin<1)throw Error('Use a resonance ratio of at least 1.');
  const {target,limit,...operating} = inputs;
  if(kind==='inductor')config=stackConfig(config,env.board);
  const base = {...config,...operating};
  const candidates = [], rejected = [], seen = new Set();
  const rng=random(37+(options.lane||0)),budget=options.adaptive?Math.min(120,options.budget||20):5;
  const queue=trials(kind,base,inputs).filter((_,i)=>i%(options.lanes||1)===(options.lane||0));
  const locks=options.locks||[];
  const evolve=()=>{
    // Breed from a feasible frontier, then shrink the mutation radius.
    const pool=rankDesigns(candidates,options.objective).filter(p=>p.pareto);
    const parent=()=>pool[Math.floor(rng()*pool.length)]?.patch||{};
    const a=parent(),b=parent(),child={...a};
    const jitter=()=>1+(rng()-.5)*(.62-.45*index/budget);
    for(const key of tunable[kind])if(b[key]!=null&&rng()<.5)child[key]=b[key];
    if(kind==='inductor'){
      const traceW=Math.max(base.fabricationProfile?.minTrace||.05,(child.traceW||base.traceW)*jitter());
      const traceS=Math.max(base.fabricationProfile?.minGap||.05,(child.traceS||base.traceS)*jitter());
      const x={...base,traceW,traceS};
      for(const k of locks)x[k]=base[k];
      const fit=solveCoilForL(x,target*1e-6,{dMax:(limit-base.padSize)*(.78+.22*rng()),segmentCap:2400});
      return {traceW,traceS,dOuter:fit.cfg.dOuter,dInner:fit.cfg.dInner,turns:fit.cfg.turns};
    }
    if(kind==='filter')return {order:Math.min(12,Math.max(1,Math.round((child.order||base.order)*jitter()))),
      zRes:Math.max(15,Math.min(130,(child.zRes||base.zRes)*jitter())),feedLength:Math.max(.5,(child.feedLength||base.feedLength)*jitter()),fixedDesign:null,tuning:{},hairpinExtraction:null};
    if(kind==='antenna'&&base.family!=='nfc')return {lengthScale:Math.max(.6,Math.min(1.4,(child.lengthScale||base.lengthScale)*jitter()))};
    const x={...base,...child};
    if(kind!=='antenna')x.traceW=Math.max(.075,x.traceW*jitter());
    if(kind==='motor')x.traceS=Math.max(.075,x.traceS*jitter());
    if(kind==='antenna')x.loopTurns=Math.max(1,Math.round(x.loopTurns*jitter()));
    return { ...trials(kind,x,inputs)[Math.floor(rng()*5)](),...(kind==='motor'?{traceS:x.traceS}:{}),
      ...(kind==='transformer'?{traceW:x.traceW}:{}) };
  };
  let index=0;
  const total=options.adaptive?budget:queue.length;
  for(;index<total;index++){
    const trial=queue[index]||evolve;
    try {
      const patch = {...operating,...trial()};
      for(const k of locks)if(tunable[kind].includes(k))patch[k]=base[k];
      if(locks.includes('dOuter'))patch.dInner=base.dInner;
      const key = JSON.stringify(patch);
      if (seen.has(key)) {progress({done:index+1,total});continue;}
      seen.add(key);
      const c = {...config,...patch}, ws = workspaces[kind], r = ws.compute(c,env);
      const issue = r.art.meta.routingError || r.art.meta.placementError ||
        fabricationFindings(r.art,c.fabricationProfile)[0] || ws.notes(c,r).find(n=>n.level==='error')?.text;
      if (issue) throw new Error(issue);
      const box = boundsCopper(r.art);
      if (Math.max(box.w,box.h)>limit) throw new Error('Increase the maximum copper span.');
      const [error, cost, label, returnLoss = 0] = metrics(kind,c,r,target,true,options);
      if (![error,cost,returnLoss,box.w,box.h].every(Number.isFinite)) throw new Error('No finite performance estimate.');
      if(options.maxCost && cost>options.maxCost)throw new Error(label+' exceeds limit.');
      if(options.maxError && error*100>options.maxError)throw new Error('Target deviation exceeds the requested limit.');
      if(kind==='inductor'&&options.maxRise&&r.analysis.rise>options.maxRise)throw new Error('Estimated temperature rise exceeds limit.');
      const area=box.w*box.h;
      const stack=c.fabricationProfile?.stack||env.board?.copperLayers||c.physicalStack||[];
      const material=[...copperArea(r.art)].reduce((sum,[name,mm2])=>{
        const t=stack.find(p=>p.name===name)?.thicknessMm;
        return sum+mm2*(t>0?t:(c.copperOz||1)*OZ_MM);
      },0);
      const price=unitCost(area,r.art.vias.length,c.fabricationProfile?.layers||stack.length||env.board?.layerCount||c.layers||2,options);
      if(options.objective==='price' && !(options.areaRate>0 || options.viaRate>0 || options.layerRate>0))
        throw Error('Enter your fabricator’s area, layer or via rate.');
      let yieldResult;
      if(kind==='inductor' && (options.objective==='yield'||options.minYield)){
        const mc=toleranceStudy(kind,c,{...processVariation(c),samples:Math.min(options.samples||12,60),
          targetL:target*1e-6,errorPct:options.maxError||5,minQ:options.minQ||1,
          limit,maxRise:options.maxRise,maxCost:options.maxCost,srfMargin:options.srfMargin||3});
        if(mc.yield*100<options.minYield)throw Error('Estimated yield is below the requested minimum.');
        yieldResult={yield:mc.yield,interval:mc.interval,failures:mc.failures};
      }
      candidates.push({patch,error,cost,price,area,label,returnLoss,material,...yieldResult,width:box.w,height:box.h,
        description:ws.status(c,r).summary, primitives:r.art.tracks.reduce((n,t)=>n+t.pts.length-1,0)+r.art.vias.length+r.art.arcs.length+r.art.pads.length});
    } catch (e) { rejected.push(e.message); }
    progress({done:index+1,total});
  }
  return { candidates:rankDesigns(candidates,options.objective),rejected:[...new Set(rejected)] };
}
