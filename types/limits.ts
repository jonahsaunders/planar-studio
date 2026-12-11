export type Limits = {targetL:number, errorPct:number, minQ:number, srfMargin?:number,
  maxRise?:number, maxCost?:number, limit?:number, minYield?:number};
type CoilResult = {L:number,Q:number,srf:number,rise:number,Ploss:number,
  drc:{turnsOK:boolean,clearanceOK:boolean}};
type Process = {freq:number,traceW:number,traceS:number,fabricationProfile?:{minTrace:number,minGap:number}};
export type Check = {label:string,actual:number,bound:number,unit:string,rule:string,pass:boolean,field:string,help:string};

export function checks(c:Process,a:CoilResult,s:Limits,span:number,route=true):Check[]{
  const rows:Check[]=[];
  function check(label:string,actual:number,bound:number,unit:string,rule:string,field:string,help:string){
    const pass=Number.isFinite(actual) && (rule==='≥'?actual>=bound:rule==='≤'?actual<=bound:
      Math.abs(actual/bound-1)<=s.errorPct/100);
    rows.push({label,actual,bound,unit,rule,pass,field,help});
  }
  check('Inductance',a.L*1e6,s.targetL*1e6,'µH','±'+s.errorPct+'%','turns','Adjust the number of turns or outer diameter.');
  check('Quality factor',a.Q,s.minQ,'','≥','traceW','Wider traces generally reduce resistance.');
  check('Resonance margin',a.srf/c.freq,s.srfMargin||3,'×','≥','traceS','Try a larger gap or fewer turns to raise self-resonance.');
  if(s.limit)check('Copper span',span,s.limit,'mm','≤','dOuter','Reduce the outer diameter or terminal size.');
  if(s.maxRise)check('Temperature rise',a.rise,s.maxRise,'K','≤','current','Review RMS current and the narrowest conductor.');
  if(s.maxCost)check('Copper loss',a.Ploss,s.maxCost,'W','≤','traceW','Increase trace width or reduce the current.');
  const p=c.fabricationProfile;
  if(p){
    check('Minimum width',c.traceW,p.minTrace,'mm','≥','traceW','Allow for etch variation when choosing a width.');
    check('Minimum gap',c.traceS,p.minGap,'mm','≥','traceS','Allow for etch variation when choosing a gap.');
  }
  check('Winding geometry',Number(route&&a.drc.turnsOK&&a.drc.clearanceOK),1,'','≥','turns','Review winding clearance, routing and fabrication findings.');
  return rows;
}

type Rates={batch?:number,setup?:number,areaRate?:number,viaRate?:number,layerRate?:number};
export function unitCost(areaMm2:number,vias:number,layers:number,rates:Rates) {
  const {batch=10,setup=0,areaRate=0,viaRate=0,layerRate=0}=rates;
  if(!Number.isInteger(batch)||batch<1||[setup,areaRate,viaRate,layerRate].some(x=>!Number.isFinite(x)||x<0))
    throw Error('Use nonnegative cost rates and a whole batch size.');
  return setup/batch+areaMm2/100*(areaRate+Math.max(0,layers-2)*layerRate)+vias*viaRate;
}

type Variation = {etch?:number,thickness?:number,copper?:number,er?:number};
type Sampling = Variation & {correlation?:number,seed?:number,samples?:number};
export function processVariation(c:{tools?:{tolerance?:Sampling},fabricationProfile?:Variation}) {
  const t=c.tools?.tolerance||{},p=c.fabricationProfile||{};
  return {samples:t.samples??50,seed:t.seed??42,correlation:t.correlation??0,
    ranges:{etch:t.etch??p.etch??.025,thickness:t.thickness??p.thickness??5,
      copper:t.copper??p.copper??10,er:t.er??p.er??5}};
}
