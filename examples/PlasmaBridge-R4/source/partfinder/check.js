import {group, integer, normalize} from './bom.js';
import {providers, names} from './providers.js';

export const statuses = ['ready','short','unknown'];

function evaluate(offer, need) {
  const step = offer.step || 1;
  const order = Math.ceil(Math.max(offer.min || 1,need)/step)*step;
  const unit = offer.breaks?.filter(([q])=>q<=order).at(-1)?.[1] ?? null;
  const total = unit ? Number((unit*order).toFixed(6)) : null;
  const status = offer.stale || offer.stock == null ? 'unknown' : offer.stock >= order ? 'ready' : 'short';
  return {...offer,order,unit,total,status};
}

function resultFor(p, id, via, response, need) {
  const code = ['jlcpcb','lcsc'].includes(id) && p.lcsc;
  const match = (response?.offers || []).filter(o =>
    (!code || normalize(o.sku) === code) && (!p.mpn || normalize(o.mpn) === p.mpn)
  ).map(o=>evaluate(o,need));
  const ready = match.filter(o=>o.status === 'ready');
  const best = ready.sort((a,b)=>(a.total ?? Infinity)-(b.total ?? Infinity) || b.stock-a.stock)[0];
  const bestOther = match.sort((a,b)=>Number(!!a.stale)-Number(!!b.stale) || (b.stock ?? -1)-(a.stock ?? -1))[0];
  const reason = !response ? 'No MPN' : response.error || (!match.length
    ? code && response.offers?.some(o=>normalize(o.sku) === code) ? 'MPN mismatch' : 'No exact match'
    : bestOther.stale ? 'Stale' : 'Stock not reported');
  const chosen = best || bestOther;
  const status = best ? 'ready' : !match.length || match.some(o=>o.status==='unknown') ? 'unknown' : 'short';
  return {id,via,...chosen,status,...(status === 'unknown' ? {reason:match.length > 1 ? 'Incomplete data' : reason} : {})};
}

export async function check(input, options = {}) {
  const boards = integer(options.boards ?? 1,'Boards');
  const extra = integer(options.extra ?? 0,'Extra percent',0,100);
  const available = options.providers ?? providers();
  const sources = options.sources ? [...new Set(options.sources)] : Object.keys(available);
  if (!sources.length || sources.some(id=>!Object.hasOwn(names,id) || !available[id]))
    throw Error('Unknown or unconfigured source. Use jlcpcb, digikey, mouser or lcsc (requires credentials)');
  const cache = new Map();
  function lookup(p,id) {
    const byCode = Boolean(p.lcsc && ['jlcpcb','lcsc'].includes(id));
    const query = byCode ? p.lcsc : p.mpn;
    if (!query) return;
    const key = JSON.stringify([id,byCode,query]);
    if (!cache.has(key)) cache.set(key,available[id].lookup(query,byCode));
    return cache.get(key);
  }
  const initial = group(input);
  // Resolve a C-code first so duplicate MPN-only and C-code-only rows share one demand.
  for (const part of initial) {
    if (part.mpn) continue;
    for (const id of sources.filter(id=>['jlcpcb','lcsc'].includes(id))) {
      const {offers} = await lookup(part,id);
      const matches = new Set(offers.filter(o=>normalize(o.sku)===part.lcsc && !o.stale)
        .map(o=>normalize(o.mpn)).filter(Boolean));
      if (matches.size === 1) { part.mpn = [...matches][0]; break; }
    }
  }
  const parts = group(initial);
  const lines = [];
  for (const p of parts) {
    const need = Math.ceil(p.qty*boards*(100+extra)/100);
    const offers = await Promise.all(sources.map(async id => resultFor(p,id,available[id].via,await lookup(p,id),need)));
    const ready = offers.filter(o=>o.status==='ready');
    const pick = ready.sort((a,b)=>(a.total ?? Infinity)-(b.total ?? Infinity) || b.stock-a.stock)[0];
    const status = pick ? 'ready' : offers.some(o=>o.status==='unknown') ? 'unknown' : 'short';
    lines.push({...p,need,offers,status,pick:pick?.id ?? null,cost:pick?.total ?? null});
  }
  const summary = {lines:lines.length,ready:0,short:0,unknown:0,priced:0,subtotal:0};
  for (const line of lines) {
    summary[line.status]++;
    if (line.cost != null) { summary.priced++; summary.subtotal+=line.cost; }
  }
  summary.subtotal = Number(summary.subtotal.toFixed(6));
  summary.status = summary.short ? 'short' : summary.unknown ? 'unknown' : 'ready';
  summary.errors = lines.flatMap(l=>l.offers).filter(o=>o.reason && /^(HTTP|Network|Provider)/.test(o.reason)).length;
  const report = {schemaVersion:1, checkedAt:new Date().toISOString(),demo:!!options.demo,
    boards,extra,sources,summary,lines};
  track(report, options.previous);
  return report;
}

export function track(report, previous) {
  const key = l=>l.lcsc || l.mpn;
  const scope = r=>JSON.stringify([r.schemaVersion,r.demo,r.boards,r.extra,r.sources]);
  const comparable = previous && scope(report)===scope(previous) && Array.isArray(previous.lines);
  const old = new Map(comparable ? previous.lines.map(l=>[key(l),l]) : []);
  report.changes = [];
  report.supplierChanges = [];
  for (const l of report.lines) {
    const before = old.get(key(l));
    if (!before || before.need !== l.need || before.mpn !== l.mpn) continue;
    if (before.status !== l.status) {
      l.was = before.status;
      report.changes.push({part:l.mpn || l.lcsc,from:l.was,to:l.status});
    }
    for (const offer of l.offers) {
      const prior = before.offers?.find(o=>o.id===offer.id && o.via===offer.via);
      if (!prior) continue;
      if (prior.status!==offer.status) {
        offer.was = prior.status;
        report.supplierChanges.push({part:l.mpn || l.lcsc,id:offer.id,from:prior.status,to:offer.status});
      }
      // Package changes or stale numbers do not constitute inventory movements.
      if (offer.sku && offer.sku===prior.sku && offer.status!=='unknown' && prior.status!=='unknown')
        offer.stockDelta = offer.stock - prior.stock;
    }
  }
  const {ready,short,unknown,lines} = report.summary;
  report.history = [...(comparable ? previous.history || [] : []),
    {at:report.checkedAt,ready,short,unknown,lines}].slice(-90);
}

export function exitCode(report, gate) {
  if (!['never','short','incomplete'].includes(gate)) throw Error('Gate must be never, short or incomplete');
  if (report.summary.errors === report.lines.length*report.sources.length) return 2;
  if (gate !== 'never' && report.summary.short) return 1;
  if (gate === 'incomplete' && report.summary.unknown) return 2;
  return 0;
}
