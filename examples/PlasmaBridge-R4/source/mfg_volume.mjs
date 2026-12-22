// Replay GitHubPartFinder at volume without a provider account or a live order.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {parseBom,normalize,rows} from './partfinder/bom.js';
import {check} from './partfinder/check.js';
const r4q=process.argv.includes('--r4q');
const rev=r4q?'R4Q':'R4M';
const root=new URL('../'+rev+'/review/',import.meta.url);
const read=p=>readFileSync(new URL(p,root),'utf8');
const table=t=>{
  const [h,...body]=rows(t);
  return body.map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]])));
};
const bomText=read(rev+'-partfinder-HOLD.csv');
const bom=table(bomText);
const parts=parseBom(bomText);
const archive=JSON.parse(read('coverage.json'));
const fit=table(read('fit-only.csv'));
const quote=table(read('vendor-response.csv'));
const known=new Map(archive.lines.map(v=>[v.mpn,v]));
const toCSV=list=>{
  const cell=s=>/[\r\n",]/.test(s)?'"'+String(s).replaceAll('"','""')+'"':String(s);
  const keys=Object.keys(list[0]);
  return [keys.join(','),...list.map(r=>keys.map(k=>cell(r[k]??'')).join(','))].join('\n')+'\n';
};
function output(file,content){
  if(process.argv.includes('--write'))writeFileSync(new URL(file,root),content);
  else assert.equal(read(file),content,file);
}
assert.equal(bom.length,102);
assert.equal(known.size,102);
assert.equal(quote.length,113);
assert.equal(fit.length,10);
const provider={digikey:{via:'Archived MPN cross-check only',lookup:async mpn=>{
  const rec=known.get(mpn);
  assert.ok(rec,'Missing original normalized identifier '+mpn);
  return {offers:rec.archived==null?[]:[{mpn,sku:mpn,stock:rec.archived,min:1}]};
}}};
const byGroup=new Map(bom.map(r=>[normalize(r.MPN),r]));
const perLot=[],results=[];
const production=[5,25,100,1000];
for(const n of production){
  const res=await check(parts,{boards:n,providers:provider,extra:0});
  const sums={boards:n,exact_units:0,SMT_placements:0,other_units:0,covered:0,short:0,unknown:0,
    observed_gap:0,fit_units:fit.length*n,trial_buffered_need:0,status:'HOLD'};
  for(const p of res.lines){
    const r=byGroup.get(p.mpn);
    const prior=known.get(p.mpn);
    const coverage=p.status==='ready'?'covered':p.status;
    assert.equal(p.need,n*Number(r.Qty));
    if(n===5)assert.equal(coverage,prior.coverage);
    const miss=prior.archived==null?null:Math.max(0,p.need-prior.archived);
    // Separate illustration only. No extra stock on magnetics or hand placements.
    const allowance=r.Process==='SMT'?Math.ceil(p.need*2/100)+5:0;
    sums.exact_units+=p.need;
    sums[r.Process==='SMT'?'SMT_placements':'other_units']+=p.need;
    sums[coverage]++;
    sums.observed_gap+=miss||0;
    sums.trial_buffered_need+=p.need+allowance;
    results.push({boards:n,mpn:r.MPN,maker:r.Maker,refs:r.Reference,process:r.Process,
        each:r.Qty,need:p.need,listing:r['LCSC Part #'],archived_source:prior.source,
        archived_count:prior.archived,coverage,observed_gap:miss,illustrative_extra:allowance,
        illustrative_total:p.need+allowance,status:'HOLD'});
  }
  assert.equal(sums.exact_units,n*(r4q?347:343));
  assert.equal(sums.SMT_placements,n*(r4q?308:305));
  assert.equal(sums.covered+sums.short+sums.unknown,102);
  perLot.push(sums);
}
output('volume.csv',toCSV(perLot));
output('demand.csv',toCSV(results));
// One independent price tier per board count. No implicit price interpolation.
const form=[];
for(const n of production)for(const r of quote){
  const factor=r.Unit==='lot'?1:n/5;
  const qty=Number(r.Need)*factor;
  assert.ok(Number.isSafeInteger(qty)&&qty>0);
  form.push({...r,ID:n+'-'+r.ID,Need:qty});
}
assert.equal(new Set(form.map(r=>r.ID)).size,452);
output('tier-inquiry.csv',toCSV(form));
console.table(perLot);
