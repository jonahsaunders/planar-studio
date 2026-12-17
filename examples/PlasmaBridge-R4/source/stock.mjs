// Exercise the actual GitHubPartFinder parser, grouping and availability engine offline.
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {strict as assert} from 'node:assert';
import {parseBom, rows, normalize} from './partfinder/bom.js';
import {check} from './partfinder/check.js';

const out = process.argv[2];
const read = p => readFileSync(p, 'utf8');
const parts = parseBom(read(join(out, 'partfinder-HOLD.csv')));
const [head,...data] = rows(read(new URL('./stock-2026-12-17.csv', import.meta.url)));
const catalog = data.map(row => Object.fromEntries(head.map((h,i)=>[h,row[i]])));
const key = refs => [...refs].sort().join(' ');
const byRefs = new Map(catalog.map(r => [key(r.References.split(' ')),r]));
assert.equal(byRefs.size,95);
assert.equal(parts.length,92);
const offers = new Map();
for (const part of parts) {
  const r = byRefs.get(key(part.refs));
  assert.ok(r && normalize(r.MPN) === part.mpn && Number(r.Need_5) === part.qty*5, part.mpn);
  assert.ok(!part.lcsc || part.lcsc === r.JLCPCB, part.mpn);
  // Preserve preorder and unavailable as unknown. A catalog price is not available stock.
  assert.notEqual(part.lcsc,'C19190519');
  if (!['In stock','Short'].includes(r.Status)) continue;
  assert.equal(r.Match,'R4 code');
  assert.match(r.Stock,/^\d+$/);
  assert.match(r.Minimum,/^[1-9]\d*$/);
  offers.set(part.lcsc || part.mpn, {mpn:r.MPN, sku:r.JLCPCB, stock:+r.Stock, min:+r.Minimum});
}
const providers = {jlcpcb:{via:'R4 archive',lookup: async q => ({offers:offers.has(q)?[offers.get(q)]:[]})}};
const {lines,summary} = await check(parts,{providers,boards:5,extra:0});
const result = lines.map(({refs,mpn,lcsc,qty,need,status,offers}) => {
  const r = byRefs.get(key(refs));
  return {refs,mpn,lcsc,qty,need,status,archived:r.Status,stock:offers[0].stock ?? null,
    minimum:offers[0].min ?? null,required:offers[0].order ?? null};
});
assert.equal(result.reduce((n,r)=>n+r.need,0),1590);
assert.deepEqual([summary.ready,summary.short,summary.unknown],[68,3,21]);
const snapshot = {date:'2026-12-17',release:'HOLD',boards:5,extra:0,
  source:'Archived JLCPCB observations only',ready:summary.ready,short:summary.short,
  unknown:summary.unknown,lines:result};
writeFileSync(join(out,'stock.json'),JSON.stringify(snapshot,null,2)+'\n');
