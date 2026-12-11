type Sample={f:number,zRe?:number,zIm?:number,Z?:number};
type Sweep={rows:Sample[],name:string,z0?:number};
type Pair=[number,number];
function inverse([r,x]:Pair):Pair{
  const d=r*r+x*x;
  if(!(d>0) || !Number.isFinite(d)) throw Error('Singular fixture data. Check the standards.');
  return [r/d,-x/d];
}
function subtract([r,x]:Pair,[s,y]:Pair):Pair{return [r-s,x-y];}
function impedance(p:Sample,f:number):Pair{
  if(!p||p.f!==f||!Number.isFinite(p.zRe)||!Number.isFinite(p.zIm))
    throw Error('Use complex impedance sweeps on the same frequency grid.');
  return [Number(p.zRe),Number(p.zIm)];
}
// Lumped fixture consisting of series impedance followed by shunt admittance.
// The short measures Zs and the open measures Zs+1/Yp.
export function compensate(dut:Sweep,open:Sweep,short:Sweep){
  for(const ref of [open,short]){
    if(ref.rows.length!==dut.rows.length||ref.z0!==dut.z0)
      throw Error('Use the same sweep length and reference impedance for all three files.');
  }
  const rows=dut.rows.map((p,i)=>{
    const zs=impedance(short.rows[i],p.f);
    const yp=inverse(subtract(impedance(open.rows[i],p.f),zs));
    const [zRe,zIm]=inverse(subtract(inverse(subtract(impedance(p,p.f),zs)),yp));
    const Z=Math.hypot(zRe,zIm);
    if(!Number.isFinite(Z))throw Error('Unusable impedance after correction.');
    return {f:p.f,zRe,zIm,Z};
  });
  return {name:dut.name+' · compensated',rows,format:'impedance',z0:dut.z0,
    fixture:{kind:'series-shunt',open:open.name,short:short.name}};
}
