export function integer(value, label, min = 1, max = 1_000_000) {
  if (!/^\d+$/.test(String(value)) || +value < min || +value > max)
    throw Error(label + ' must be a whole number from ' + min + ' to ' + max);
  return Number(value);
}

export const normalize = value => String(value ?? '').trim().toUpperCase();
const header = value => value.toLowerCase().replace(/[^a-z0-9]/g, '');

// Parse quoted fields (including newlines) before interpreting headings.
export function rows(text) {
  text = text.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n');
  const first = text.trimStart().split('\n', 1)[0];
  const delimiter = first.includes('\t') ? '\t' : first.includes(';') && !first.includes(',') ? ';' : ',';
  const result = [];
  let row = [], field = '', quote = false, closed = false;
  for (let i = 0; i <= text.length; i++) {
    const c = text[i] ?? '\n';
    if (quote) {
      if (c !== '"') field += c;
      else if (text[i + 1] === '"') { field += '"'; i++; }
      else { quote = false; closed = true; }
    } else if (c === delimiter || c === '\n') {
      row.push(field.trim());
      field = '';
      closed = false;
      if (c === '\n') {
        if (row.some(Boolean)) result.push(row);
        row = [];
      }
    } else if (c === '"' && !field.trim() && !closed) {
      field = '';
      quote = true;
    } else if (c === '"' || (closed && !/\s/.test(c))) {
      throw Error('Invalid quote near BOM row ' + (result.length + 1));
    } else field += c;
  }
  if (quote) throw Error('Unclosed quoted field in BOM');
  return result;
}

export function parseBom(text) {
  const [head, ...body] = rows(text);
  if (!head) throw Error('Empty BOM');
  const names = head.map(header);
  const col = (...aliases) => names.findIndex(n => aliases.includes(n));
  const mpn = col('mpn','manufacturerpartnumber','manufacturerpart','mfrpart','mfrpartnumber',
    'mfrpn','partnumber','manfnum','mfrpartno','manufacturerpartno','mfgpartnumber');
  const code = col('lcsc','lcscpart','lcscpartnumber','lcscpartno','jlcpcbpart','jlcpcbpartnumber',
    'jlcpcb','lcscnumber','lcscid','supplierpart','supplierpartnumber');
  const count = col('quantity','qty','qtyperboard','qtyperpcb','quantityperboard','quantityperpcb','count');
  const refs = col('references','reference','ref','refs','refdes','designator','designators');
  const omit = col('dnp','dnf','donotpopulate','donotplace','exclude');
  if (mpn < 0 && code < 0) throw Error('Add an MPN or LCSC Part # column to the BOM');
  return group(body.flatMap((r,i) => {
    if (/^(1|y|yes|true|dnp|dnf|x)$/i.test(r[omit]) || r[count] === '0') return [];
    if (r.length !== head.length) throw Error('Incorrect column count in row ' + (i+2));
    const designators = (r[refs] || '').split(/[,;\s]+/).filter(Boolean);
    if (!r[count] && designators.some(v => /[-:]/.test(v)))
      throw Error('Specify Qty for designator ranges in row ' + (i+2));
    return [{mpn:r[mpn], lcsc:r[code], qty:r[count] || designators.length || 1, refs:designators}];
  }));
}

export function group(parts) {
  if (!Array.isArray(parts) || !parts.length) throw Error('Provide at least one populated part');
  const codes = new Map(), numbers = new Map(), result = new Map();
  const clean = parts.map((p,i) => {
    if (!p || typeof p !== 'object' || Array.isArray(p) ||
        [p.mpn,p.lcsc].some(x=>x!=null && typeof x!=='string')) throw Error('Invalid part ' + (i+1));
    const mpn = normalize(p.mpn), lcsc = normalize(p.lcsc);
    if ((!mpn && !lcsc) || mpn.length > 120 || /[\x00-\x1f\x7f|]/.test(mpn) ||
        (lcsc && !/^C\d{1,12}$/.test(lcsc))) throw Error('Invalid MPN or LCSC code at part ' + (i+1));
    if (lcsc && mpn) {
      if ((codes.has(lcsc) && codes.get(lcsc) !== mpn) || (numbers.has(mpn) && numbers.get(mpn) !== lcsc))
        throw Error('Conflicting LCSC mapping for ' + mpn + ' / ' + lcsc);
      codes.set(lcsc,mpn);
      numbers.set(mpn,lcsc);
    }
    return {mpn,lcsc,qty:integer(p.qty ?? 1,'Quantity'),refs:Array.isArray(p.refs) ? p.refs.map(String) : []};
  });
  for (const p of clean) {
    p.mpn ||= codes.get(p.lcsc) || '';
    p.lcsc ||= numbers.get(p.mpn) || '';
    const id = p.mpn ? 'mpn:' + p.mpn : 'lcsc:' + p.lcsc;
    const prior = result.get(id);
    if (prior) {
      prior.qty = integer(prior.qty + p.qty,'Combined quantity');
      prior.refs.push(...p.refs);
    } else result.set(id,p);
  }
  return [...result.values()];
}
