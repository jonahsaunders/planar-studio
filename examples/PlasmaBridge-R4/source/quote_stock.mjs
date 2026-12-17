// Re-evaluate the proposed quote basket with the pinned GitHubPartFinder library.
// Only observations supplied by the dated project study are visible to the checker.
import {parseBom, rows, normalize} from './partfinder/bom.js';
import {check} from './partfinder/check.js';
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const path = process.argv[2];
const raw = readFileSync(join(path,'quote-bom-HOLD.csv'),'utf8');
const parts = parseBom(raw);
const [header,...body]=rows(raw);
const offers = {jlcpcb:new Map(),digikey:new Map(),mouser:new Map()};
assert.equal(parts.length,95);
for(const line of body){
  const r=Object.fromEntries(header.map((k,i)=>[k,line[i]]));
  if(!r.Observed_stock) continue;
  const via=r.Observation_source.toLowerCase();
  const query=normalize(via==='jlcpcb' ? r['LCSC Part #'] : r.MPN);
  assert.ok(query && offers[via] && !offers[via].has(query));
  assert.equal(normalize(r.Observed_MPN),normalize(r.MPN));
  assert.match(r.Observed_stock,/^\d+$/);
  if(via==='jlcpcb') assert.equal(query,r.Observed_SKU);
  offers[via].set(query,{mpn:r.Observed_MPN, sku:r.Observed_SKU, stock:+r.Observed_stock,
    min:+r.Known_minimum||1});
}
const providers=Object.fromEntries(Object.entries(offers).map(([name,map])=>[name,{
  via:'R4 archive',lookup:async q=>({offers:map.has(q)?[map.get(q)]:[]})
}]));
const report = await check(parts,{boards:5,extra:0,providers});
assert.equal(report.lines.reduce((n,p)=>n+p.need,0),1610);
const result=report.lines.map(p=>({refs:p.refs,mpn:p.mpn,need:p.need,status:p.status,source:p.pick,
  observation:p.status==='ready'?'covered':p.offers.some(o=>o.status==='short')?'listed short':'no match'}));
assert.equal(result.find(p=>p.refs.includes('D1')).status,'unknown');
writeFileSync(join(path,'coverage.json'),JSON.stringify({
  date:'2026-12-17',scope:'Archived exact identifier checks • RFQ-HOLD • No procurement approval',
  covered:report.summary.ready,listed_short:result.filter(r=>r.observation==='listed short').length,
  no_match:result.filter(r=>r.observation==='no match').length,
  lines:result},null,2)+'\n');
