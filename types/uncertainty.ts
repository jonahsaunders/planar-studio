// 95% Wilson interval on the sampled success probability, conditional on
// this fixed design, tolerance model and independent trials.
export function yieldInterval(k:number,n:number):[number,number] {
  if(!Number.isInteger(n)||n<1||!Number.isInteger(k)||k<0||k>n)throw Error('Check the number of passing samples.');
  const z=1.95996398454,p=k/n,den=1+z*z/n,mid=(p+z*z/(2*n))/den;
  const d=z*Math.sqrt((p*(1-p)+z*z/(4*n))/n)/den;
  return [k===0?0:mid-d,k===n?1:mid+d];
}
function normalCdf(x:number):number {
  const t=1/(1+.2316419*Math.abs(x));
  const q=Math.exp(-x*x/2)/Math.sqrt(2*Math.PI)*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));
  return x>=0?1-q:q;
}
export function correlatedUniforms(rng:()=>number,rho:number):[number,number] {
  if(!Number.isFinite(rho)||Math.abs(rho)>1)throw new Error('Use a correlation between −1 and 1.');
  const mag=Math.sqrt(-2*Math.log(1-rng())),angle=2*Math.PI*rng();
  const a=mag*Math.cos(angle),b=mag*Math.sin(angle);
  const r=2*Math.sin(Math.PI*rho/6);
  return [normalCdf(a),normalCdf(r*a+Math.sqrt(Math.max(0,1-r*r))*b)];
}
