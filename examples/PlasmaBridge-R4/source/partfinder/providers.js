import {createHash, randomUUID} from 'node:crypto';
import {setTimeout as wait} from 'node:timers/promises';
import {normalize} from './bom.js';

export const names = {jlcpcb:'JLCPCB', digikey:'DigiKey', mouser:'Mouser', lcsc:'LCSC retail'};
const amount = x => {
  const s = String(x ?? '').trim();
  if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(s)) return null;
  const n = Number(s.replaceAll(',',''));
  return Number.isSafeInteger(n) ? n : null;
};
const price = x => {
  const s = String(x ?? '').trim().replace(/^\$\s*/, '');
  return /^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$/.test(s) && +s.replaceAll(',','') > 0
    ? Number(s.replaceAll(',','')) : null;
};
function listing(mpn, sku, stock, min, step, levels = [], extra = {}) {
  return {mpn:normalize(mpn), sku:String(sku ?? ''), stock:amount(stock), min:amount(min)||1,
    step:amount(step)||1, breaks:levels.map(([q,p])=>[amount(q),price(p)])
      .filter(([q,p])=>q && p).sort((a,b)=>a[0]-b[0]), ...extra};
}

export function publicData(id, data) {
  if (!Array.isArray(data.components)) throw Error('Invalid search response');
  return data.components.map(c => {
    const sku = id === 'jlcpcb' ? 'C' + String(c.lcsc).replace(/^C/i,'')
      : c.supplier_part_number || c[id + '_product_number'];
    return listing(c.mfr, sku, c.stock, c.min_order_quantity, c.order_multiple,
      [[1, c.price1 ?? c.price]], {
        package:c.package || '', stale:!!data.stale, cached:!!data.cached,
        stockCheckedAt:Number.isFinite(Date.parse(c.stock_checked_at)) ?
          new Date(c.stock_checked_at).toISOString() : null,
        estimate:true, lifecycle:c.discontinued ? 'Discontinued' : '',
        library:id === 'jlcpcb' ? (c.is_basic ? 'Basic' : c.is_preferred ? 'Preferred' : 'Extended') : ''
      });
  });
}

export function digiData(data) {
  const p = data.Product;
  if (!p?.ManufacturerProductNumber) throw Error('Invalid DigiKey response');
  const variants = p.ProductVariations?.length ? p.ProductVariations : [p];
  return variants.map(v => listing(p.ManufacturerProductNumber,v.DigiKeyProductNumber,
    v.QuantityAvailableforPackageType ?? (variants.length === 1 ? p.QuantityAvailable : null),
    v.MinimumOrderQuantity, v.OrderMultiple,
    (v.StandardPricing || []).map(b=>[b.BreakQuantity,b.UnitPrice]),
    {package:v.PackageType?.Name || '',lifecycle:p.ProductStatus?.Status || ''}));
}

export function mouserData(data) {
  if (data.Errors?.length || !Array.isArray(data.SearchResults?.Parts)) throw Error('Mouser lookup failed');
  return data.SearchResults.Parts.map(p => listing(p.ManufacturerPartNumber,p.MouserPartNumber,
    p.AvailabilityInStock ?? /^([\d,]+)\s+in stock/i.exec(p.Availability)?.[1],
    p.Min, p.Mult, (p.PriceBreaks || []).filter(b=>b.Currency === 'USD').map(b=>[b.Quantity,b.Price]),
    {package:p.Packaging || '',lifecycle:p.LifecycleStatus || ''}));
}

export function retailData(data, byCode) {
  if (data.code !== 200 && !data.success) throw Error('LCSC rejected request');
  const entries = byCode ? [data.result].filter(Boolean) : data.result?.products || [];
  return entries.map(p => listing(p.manufacturerProductNumber,p.lcscProductNumber,
    p.isOnSale === false ? 0 : p.productPrice?.quantityAvailable, p.minimumOrderQuantity,p.incrementQuantity,
    p.productPrice?.currency === 'USD' ? (p.productPrice.standardPricing || []).map(b=>[b.breakQuantity,b.unitPrice]) : []));
}

class RequestError extends Error {}
async function request(fetcher, url, init = {}) {
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const r = await fetcher(url, {...init,headers:{Accept:'application/json',...init.headers},
        signal:AbortSignal.timeout(12000),redirect:'error'});
      if (r.ok) return await r.json();
      const delay = Number(r.headers.get('retry-after')) || 0;
      if ((r.status === 429 || r.status >= 500) && attempt < 2 && delay <= 10) {
        await wait(Math.max(delay*1000, 650 * 2**attempt));
        continue;
      }
      throw new RequestError('HTTP ' + r.status);
    } catch (error) {
      if (error instanceof RequestError) throw error;
      if (attempt === 2 || error instanceof SyntaxError) throw new RequestError('Network or response error');
      await wait(700 * 2**attempt);
    }
  }
}

export function providers(env = process.env, fetcher = fetch) {
  const {DIGIKEY_CLIENT_ID:dk, DIGIKEY_CLIENT_SECRET:ds, MOUSER_API_KEY:mk,
    LCSC_API_KEY:lk,LCSC_API_SECRET:ls} = env;
  const get = (url, init) => request(fetcher,url,init);
  let token, expires = 0;
  async function digi(mpn) {
    if (!dk || !ds) throw Error('Incomplete DigiKey credentials');
    const base = 'https://api.digikey.com';
    for (let i=0;i<2;i++) {
      if (!token || expires < Date.now()) {
        const auth = await get(base+'/v1/oauth2/token',{method:'POST',
          body:new URLSearchParams({client_id:dk,client_secret:ds,grant_type:'client_credentials'})});
        if (!auth.access_token) throw Error('Token unavailable');
        token = auth.access_token;
        expires = Date.now() + (Number(auth.expires_in || 600) - 30)*1000;
      }
      try {
        return digiData(await get(base+'/products/v4/search/'+encodeURIComponent(mpn)+'/productdetails',
          {headers:{Authorization:'Bearer '+token,'X-DIGIKEY-Client-Id':dk,
            'X-DIGIKEY-Locale-Site':'US','X-DIGIKEY-Locale-Language':'en','X-DIGIKEY-Locale-Currency':'USD'}}));
      } catch (error) {
        if (error.message === 'HTTP 404') return [];
        if (error.message !== 'HTTP 401' || i) throw error;
        token = null;
      }
    }
  }
  async function retail(query, byCode) {
    if (!lk || !ls) throw Error('Incomplete LCSC credentials');
    const params = new URLSearchParams({currency:'USD',returnInformation:'All',
      ...(byCode ? {lcscProductNumber:query} : {keyword:query,limit:'20'})});
    params.sort();
    const nonce = randomUUID().replaceAll('-',''), timestamp = String(Math.floor(Date.now()/1000));
    const signature = createHash('sha256').update('key='+lk+'&nonce='+nonce+'&secret='+ls+
      '&timestamp='+timestamp+'&'+params).digest('hex');
    const path = byCode ? 'productdetails' : 'keywordsearch';
    return retailData(await get('https://api.lcsc.com/rest/api/agent/product/v1/'+path+'?'+params,
      {headers:{key:lk,nonce,timestamp,signature}}),byCode);
  }
  function source(id, official, read) {
    // Serialize each supplier separately. A slow source needn't block the other queues.
    let tail = Promise.resolve(), earliest = 0;
    return {id, via:official ? 'direct' : 'tscircuit', lookup(query, byCode) {
      const job = tail.then(async()=>{
        if (earliest > Date.now()) await wait(earliest-Date.now());
        earliest = Date.now() + (id==='mouser' && official ? 2100 : 350);
        try {
          if (official) return {offers:await read(query, byCode)};
          const site = id === 'jlcpcb' ? 'jlc' : id;
          const url = 'https://'+site+'search.tscircuit.com/api/search?'+
            new URLSearchParams({q:query,limit:'30',json:'true'});
          return {offers:publicData(id,await get(url))};
        } catch (error) {
          // Never emit response bodies, signed URLs, tokens or client exception text.
          return {offers:[], error:error instanceof RequestError ? error.message : 'Provider rejected request or data'};
        }
      });
      tail = job.catch(()=>{});
      return job;
    }};
  }
  const sources = {
    jlcpcb:source('jlcpcb',false),
    digikey:source('digikey',!!(dk || ds),digi),
    mouser:source('mouser',!!mk,async mpn=>mouserData(await get(
      'https://api.mouser.com/api/v1/search/partnumber?apiKey='+encodeURIComponent(mk),
      {method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({SearchByPartRequest:{mouserPartNumber:mpn,partSearchOptions:'Exact'}})})))
  };
  if (lk || ls) sources.lcsc=source('lcsc',true,retail);
  return sources;
}
