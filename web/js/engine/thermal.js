// @ts-check
// Steady state of an isolated, uniform square plate with insulated edges.
// For each square cell solve k*t*sum(T_i - T_neighbor) + h*area*T_i = P_i.
// T is rise over ambient. The orthonormal cosine basis diagonalizes the
// discrete no-flux operator. The constant mode carries total energy.
/**
 * @param {Pick<import('../../../types/engineering').Grid,'n'|'stepMm'|'watts'>} grid
 * @param {{thicknessMm:number, conductivity:number, cooling:number}} conditions
 */
export function plateRise(grid,conditions) {
  const {n,stepMm,watts}=grid;
  const {thicknessMm,conductivity,cooling}=conditions;
  if (![stepMm,thicknessMm,conductivity,cooling].every(x=>Number.isFinite(x)&&x>0))
    throw new Error('Enter positive board thickness, conductivity and combined cooling coefficients.');
  if (!Number.isInteger(n) || n<2 || n>128 || watts.length!==n*n ||
      watts.some(p=>!Number.isFinite(p)||p<0)) throw new Error('Invalid heat source grid.');
  const spread=conductivity*thicknessMm/1000, sink=cooling*(stepMm/1000)**2;
  const modes=Array.from({length:n},(_,k)=>4*Math.sin(Math.PI*k/(2*n))**2);
  const basis=modes.map((_,k)=>modes.map((_,i)=>
    Math.sqrt((k===0?1:2)/n)*Math.cos(Math.PI*k*(i+.5)/n)));
  // Transform rows and transpose. Two passes transform both axes.
  function transform(input,inverse=false) {
    const out=new Float64Array(n*n);
    for (let y=0;y<n;y++) for(let x=0;x<n;x++) {
      let sum=0;
      for(let i=0;i<n;i++) sum+=input[y*n+i]*(inverse ? basis[i][x] : basis[x][i]);
      out[x*n+y]=sum;
    }
    return out;
  }
  const spectrum=transform(transform(watts));
  for(let y=0;y<n;y++) for(let x=0;x<n;x++)
    spectrum[y*n+x]/=sink+spread*(modes[x]+modes[y]);
  const riseK=Array.from(transform(transform(spectrum,true),true));
  const power=watts.reduce((a,b)=>a+b,0);
  const removedW=riseK.reduce((a,b)=>a+b,0)*sink;
  if (!Number.isFinite(removedW) || Math.abs(removedW-power)>1e-8*Math.max(power,1e-12) ||
      riseK.some(t=>!Number.isFinite(t))) throw new Error('Check the thermal inputs and units.');
  return {model:'uniform square plate, insulated edges',conditions,n,stepMm,riseK,
    meanRiseK:removedW/(n*n*sink),maxRiseK:Math.max(...riseK),removedW};
}
