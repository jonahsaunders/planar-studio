// Schedule for a five-board lot using the frozen S4 reference prices.
// Run with node tools/budget.mjs [total_drill_discount_usd].
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../review/'+p,import.meta.url),'utf8');
function budget(read,discount=0){
  if(!Number.isFinite(discount)||discount<0||discount>28.48)throw Error('Expected USD 0 through 28.48');
  const rows=name=>read(name).trim().split(/\r?\n/).slice(1).map(l=>l.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(v=>v.replace(/^"|"$/g,'')));
  const lines=rows('BOM-HOLD.csv');
  const smt=lines.filter(q=>q[6]==='SMT');
  const feeders=new Set(smt.map(q=>q[3]).filter(Boolean)).size+smt.filter(q=>!q[3]).length;
  const use=new Map();
  for(const [v,refs,f,c,mpn,count] of lines)if(c){
    if(refs.split(',').length!==Number(count))throw Error(refs);
    use.set(c,(use.get(c)||0)+Number(count));
  }
  const catalog=rows('cost-lines.csv');
  let cost=0;
  for(const [code,mpn,refs,qty,n,stock,minimum,tier,price,lineCost] of catalog){
    if(use.get(code)!==Number(qty)||Number(n)!==5*Number(qty))throw Error(code);
    const amount=Math.max(Number(minimum),1.03*n)*price;
    if(Math.abs(amount-lineCost)>.00001)throw Error('Price change '+code);
    cost+=amount;
  }
  if(use.size!==80||catalog.length!==80||feeders!==79||rows('sourcing-open.csv').length!==48)throw Error('Update cost basis');
  const plate=5*16*.0016;
  const assemblyDelta=(feeders-80)*1.53+plate;
  const materialsDelta=5*(1.03*(4*.3276+2*.0028+2*.0031+3*(.0087-.04))-3*.12);
  const delta=materialsDelta+assemblyDelta-discount;
  const usd=n=>Number(n.toFixed(2));
  return {lot:5,feeders,drill_credit_usd:discount,matched_lot:usd(cost),service_lot:usd(260.71+assemblyDelta),
    delta_lot:usd(delta),delta_each:usd(delta/5),pcba_each:usd((1877.41+delta)/5),
    full_each:usd((3288.43+delta)/5),reserve_with_12_usd_kits_each:usd((3538.49+delta)/5)};
}
console.log(budget(read,Number(process.argv[2]??0)));
