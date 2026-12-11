export type Foil = {name:string, centerHeightMm?:number, thicknessMm?:number};
type Config = {
  fabricationProfile?:{stack?:Foil[]}, physicalStack?:Foil[], boardT:number,
  stackDepthScale?:number, stackFoilScale?:number
};
type Board = {copperLayers?:Foil[]}|null;
export function stackConfig<T extends Config>(c:T, board?:Board):T {
  const stack=c.fabricationProfile?.stack || board?.copperLayers || c.physicalStack;
  return stack?.length ? {...c,physicalStack:stack.map(({name,centerHeightMm,thicknessMm})=>
    ({name,centerHeightMm,thicknessMm}))} : c;
}

// Board midplane origin, front positive. Depth is measured from the top surface.
// If IPC supplies only names, interpolate *all* planes, including unused ones.
export function planes(c:Config,names:string[],foil:number,board?:Board) {
  const stack=stackConfig(c,board).physicalStack || [];
  const ordered=stack.length && names.every(name=>stack.some(p=>p.name===name))
    ? stack : names.map((name):Foil=>({name}));
  const physical=ordered.every(p=>Number.isFinite(p.centerHeightMm));
  const full=ordered.map((p,i)=>{
    const t=p.thicknessMm && p.thicknessMm>0 ? p.thicknessMm*(c.stackFoilScale??1) : foil;
    const z=physical ? c.boardT/2-Number(p.centerHeightMm)*(c.stackDepthScale??1)
      : (c.boardT-t)*(.5-i/Math.max(1,ordered.length-1));
    if (!Number.isFinite(z+t) || t<=0) throw Error('Invalid foil thickness or position.');
    return {name:p.name,z,t,physical};
  });
  for(let i=1;i<full.length;i++) {
    const a=full[i-1], b=full[i];
    if(a.z-b.z <= (a.t+b.t)/2) throw Error('Copper planes overlap. Check board thickness and stack-up.');
  }
  return names.map(name=>full.find(p=>p.name===name)!);
}
