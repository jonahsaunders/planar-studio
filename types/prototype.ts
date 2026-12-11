// Local series-L and loss correction at fixed modeled parallel capacitance.
// The fit is a comparison trace only. Never change artwork, the baseline,
// the optimizer, or a verification pass on the strength of the fitted points.
type Reading={f:number,zRe?:number,zIm?:number};
type Model={L:number,Ctot:number,srf:number};
type Reference=(f:number)=>number;
const median=(a:number[])=>a.sort((x,y)=>x-y)[Math.floor(a.length/2)];
export function prototypeFit(model:Model, rows:Reading[], resistance:Reference){
  const usable=rows.filter(p=>p.f>0&&p.f<model.srf/5&&Number(p.zRe)>0&&Number(p.zIm)>0);
  if(usable.length<8)return null;
  const train=usable.filter((_,i)=>i%4!==3),test=usable.filter((_,i)=>i%4===3);
  const ratios=train.map(({f,zRe,zIm})=>{
    const w=2*Math.PI*f, r=Number(zRe), x=Number(zIm),d=r*r+x*x;
    const g=r/d,b=-x/d-w*model.Ctot,scale=1/(g*g+b*b);
    return {loss:g*scale/resistance(f),L:-b*scale/(w*model.L)};
  });
  const loss=median(ratios.map(p=>p.loss)),L=median(ratios.map(p=>p.L));
  if(![loss,L].every(x=>Number.isFinite(x)&&x>0))return null;
  function impedance(f:number,fit=true){
    const w=2*Math.PI*f,r=resistance(f)*(fit?loss:1),x=w*model.L*(fit?L:1);
    const b=w*model.Ctot,d=(1-b*x)**2+(b*r)**2;
    return {r:r/d,x:(x-b*(x*x+r*r))/d};
  }
  const rms=(fit:boolean)=>100*Math.sqrt(test.reduce((sum,p)=>{
    const z=impedance(p.f,fit),r=Number(p.zRe),x=Number(p.zIm);
    return sum+((r-z.r)**2+(x-z.x)**2)/(r*r+x*x);
  },0)/test.length);
  return {training:train.length,withheld:test.length,L,loss,before:rms(false),after:rms(true),
    curve:usable.map(p=>{
      const z=impedance(p.f),v=impedance(p.f,false);
      return {f:p.f,measured:Math.hypot(Number(p.zRe),Number(p.zIm)),base:Math.hypot(v.r,v.x),fit:Math.hypot(z.r,z.x)};
    })};
}
