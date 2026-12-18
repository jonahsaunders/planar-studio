// Verify five-board R4 derivatives quantities against the saved R4 observations. No live providers.
import {parseBom, rows, normalize} from './partfinder/bom.js';
import {check} from './partfinder/check.js';
import {readFileSync, writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';

const r4q=process.argv.includes('--r4q');
const mfg=r4q || process.argv.includes('--r4m');
const port=mfg || process.argv.includes('--r4p');
const damped=process.argv.includes('--r4d');
const rev=r4q?'R4Q':mfg?'R4M':port?'R4P':damped?'R4D':'R4S';
const root=new URL('../'+rev+'/review/',import.meta.url);
const read = path => readFileSync(new URL(path,root),'utf8');
const raw = read(rev+'-partfinder-HOLD.csv');
const parts = parseBom(raw);
function records(text) {
  const [head, ...body] = rows(text);
  return body.map(line => Object.fromEntries(head.map((field,i) => [field,line[i]])));
}
const plan = records(raw);
const archive = records(read('../../review/purchase/quote-bom-HOLD.csv'));
const quote = records(read('vendor-response.csv'));
const priority = new Set(records(read('priority-queries.csv')).map(r=>normalize(r.MPN)));
const offers = {jlcpcb:new Map(),digikey:new Map(),mouser:new Map()};
assert.equal(parts.length,port?102:damped?101:98);
assert.equal(quote.length,port?113:damped?112:109);
assert.equal(priority.size,port?20:damped?19:16);
const lookup = new Map(archive.map(r=>[normalize(r.MPN),r]));
const refs = new Set();
for(const [i,part] of parts.entries()) {
  const r=plan[i];
  const form=quote[i];
  assert.equal(form.ID,rev.at(-1)+'-'+part.refs[0]);
  assert.equal(form.Description,r.Maker+' '+r.MPN);
  assert.equal(+form.Need,part.qty*5);
  assert.equal(form.Status,'HOLD');
  assert.equal(+r.Need_five,part.qty*5);
  assert.equal(part.qty,part.refs.length*(r.Process==='Magnetic subassembly'?2:1));
  for(const ref of part.refs) {
    assert.ok(!refs.has(ref) && !/^(J7|R3[1-4]|R201|R211)$/.test(ref));
    refs.add(ref);
  }
  const old=lookup.get(part.mpn);
  if(!old?.Observed_stock) continue;
  assert.equal(old.Manufacturer,r.Maker);
  assert.equal(old['LCSC Part #'],part.lcsc);
  assert.equal(normalize(old.Observed_MPN),part.mpn);
  const via=old.Observation_source.toLowerCase();
  const key=via==='jlcpcb'?part.lcsc:part.mpn;
  assert.ok(key && offers[via] && !offers[via].has(key));
  if(via==='jlcpcb') assert.equal(key,old.Observed_SKU);
  assert.match(old.Observed_stock,/^\d+$/);
  offers[via].set(key,{mpn:old.Observed_MPN,sku:old.Observed_SKU,stock:+old.Observed_stock,
    min:+old.Known_minimum||1});
}
assert.equal(refs.size,r4q?342:port?338:damped?336:332);
const providers=Object.fromEntries(Object.entries(offers).map(([name,map])=>[name,{
  via:'R4 archive',lookup:async q=>({offers:map.has(q)?[map.get(q)]:[]})
}]));
const report=await check(parts,{boards:5,extra:0,providers});
const total=report.lines.reduce((n,p)=>n+p.need,0);
assert.equal(total,r4q?1735:port?1715:damped?1705:1685);
const lines=report.lines.map(p=>{
  const offer=p.offers.find(o=>o.status==='ready') ?? p.offers.find(o=>o.status==='short');
  const coverage=offer?.status==='ready'?'covered':offer?'short':'unknown';
  assert.equal(priority.has(p.mpn),coverage!=='covered'||p.mpn==='RP2350A');
  return {mpn:p.mpn,refs:p.refs,need:p.need,source:offer?.id ?? null,archived:offer?.stock ?? null,
    coverage,priority:priority.has(p.mpn)};
});
const count=k=>lines.filter(l=>l.coverage===k).length;
const tally={covered:count('covered'),short:count('short'),unknown:count('unknown'),priority:priority.size};
const output=JSON.stringify({date:'2026-12-17',status:'HOLD',scope:'Historical observations only',
  units:total,boards:5,tally,lines},null,2)+'\n';
if(process.argv.includes('--write')) writeFileSync(new URL('coverage.json',root),output);
else assert.equal(read('coverage.json'),output);
console.log(rev,'archived supply evidence. HOLD.',tally);
