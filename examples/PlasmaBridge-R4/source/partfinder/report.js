import {mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {names} from './providers.js';

const num = x => x.toLocaleString('en-US');
const cash = x => x == null ? '—' : '$'+x.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:5});
const esc = x => String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
  .replaceAll('"','&quot;').replaceAll("'",'&#39;');
const md = x => esc(x).replace(/[\\|*_~\x60\[\]]/g,'\\$&').replace(/[\r\n]+/g,' ');
const labels = {short:'Short',ready:'Ready',unknown:'Unknown'};
const stamp = r => r.checkedAt.slice(0,16).replace('T',' ')+' UTC';
export const partBadge = line => 'parts/'+createHash('sha256').update(line.mpn || line.lcsc).digest('hex').slice(0,20)+'.svg';

export function badge(r,line) {
  const s = line || r.summary;
  const left = (r.demo ? 'sample ' : '')+(line ? line.mpn || line.lcsc : 'BOM');
  const right = line ? labels[line.status]+' · '+line.need+' needed' : s.ready+'/'+s.lines+' ready';
  const width = Math.ceil(left.length * 7.3)+20, w = width+Math.ceil(right.length*7.3)+20;
  const color = {ready:'#08735c',short:'#b53730',unknown:'#845208'}[s.status];
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="22" role="img" aria-label="'+
    esc(left+' '+right)+'"><title>'+esc(left+' · '+right+' · '+stamp(r))+'</title>'+
    '<rect width="'+w+'" height="22" fill="#23353a" rx="4"/><path fill="'+color+'" d="M'+width+
    ' 0H'+(w-4)+'q4 0 4 4v14q0 4-4 4H'+width+'Z"/><g text-anchor="middle" fill="white" font-family="monospace" font-size="11">'+
    '<text x="'+width/2+'" y="15">'+esc(left)+'</text><text x="'+(width+w)/2+'" y="15">'+esc(right)+'</text></g></svg>\n';
}

function stock(o) {
  if (o.status==='unknown') return o.reason;
  return num(o.stock);
}
export function markdown(r) {
  const s=r.summary;
  const lines = [
    '## '+(r.demo ? 'Sample · ' : '')+'BOM availability',
    '**'+s.ready+'/'+s.lines+' ready** · '+s.short+' short · '+s.unknown+' unknown · '+
    num(r.boards)+' board(s) + '+r.extra+'% · '+stamp(r),'',
    'Estimated USD subtotal **'+cash(s.subtotal)+'** for '+s.priced+' priced lines. Stock is checked per source, never pooled.','',
    ...r.changes.map(c=>'- '+md(c.part)+' changed from '+labels[c.from]+' to '+labels[c.to]),'',
    ...r.supplierChanges.map(c=>'- '+names[c.id]+' · '+md(c.part)+' · '+labels[c.from]+' → '+labels[c.to]),'',
    '| Part | Need | '+r.sources.map(id=>names[id]).join(' | ')+' | Result |',
    '|---|---:|'+r.sources.map(()=>'---:|').join('')+'---|',
    ...r.lines.map(l=>'| '+md(l.mpn||l.lcsc)+' | '+num(l.need)+' | '+l.offers.map(o=>md(stock(o))).join(' | ')+
      ' | '+labels[l.status]+' |'),
    '','Unknown includes missing exact matches and unavailable data. Verify stock, pricing and assembly eligibility before ordering.',''
  ];
  return lines.join('\n');
}

function supplierLink(o,line) {
  const q = encodeURIComponent(line.mpn || line.lcsc);
  switch (o.id) {
    case 'jlcpcb': return 'https://jlcpcb.com/parts/componentSearch?searchTxt='+encodeURIComponent(line.lcsc || o.sku || line.mpn);
    case 'mouser': return 'https://www.mouser.com/c/?q='+q;
    case 'digikey': return 'https://www.digikey.com/en/products/result?keywords='+q;
    case 'lcsc': return 'https://www.lcsc.com/search?q='+encodeURIComponent(line.lcsc || line.mpn);
  }
}

function breakdown(l) {
  return '<div class="inside">'+l.offers.map(o=>'<section><a target="_blank" rel="noreferrer" href="'+
    esc(supplierLink(o,l))+'">'+names[o.id]+' ↗</a><small>'+esc([o.sku,o.package,o.library,o.lifecycle].filter(Boolean).join(' · ') || 'No listing')+
    '</small><p>'+esc(o.status==='unknown' ? o.reason : 'Order '+num(o.order)+' × '+cash(o.unit)+' · '+cash(o.total))+
    '</p><small>'+esc([o.via==='tscircuit'?'tscircuit index':o.via,o.cached?'cached':'',o.estimate?'indicative price':'',
    o.stockCheckedAt?'stock checked '+o.stockCheckedAt.slice(0,16).replace('T',' ')+' UTC':'',
    o.min?'min '+o.min:'',o.step>1?'multiple '+o.step:'',o.was?'was '+labels[o.was]:'',
    o.stockDelta ? 'stock '+(o.stockDelta>0?'+':'')+num(o.stockDelta):''].filter(Boolean).join(' · '))+'</small></section>').join('')+
    '</div>';
}
function bar(r) {
  const s = r.summary;
  return '<div class="bar">'+['ready','short','unknown'].map(k=>'<b class="'+k+'" style="width:'+
    (100*s[k]/s.lines)+'%"></b>').join('')+'</div>';
}
function history(r) {
  if (r.history.length < 2) return '';
  const samples = r.history.slice(-30);
  return '<aside><span>Ready lines · last '+samples.length+' checks</span><div class="trend">'+samples.map(d=>
    '<i title="'+esc(d.at+' · '+d.ready+'/'+d.lines)+'" style="height:'+Math.round(d.ready*100/d.lines)+'%"></i>'
  ).join('')+'</div></aside>';
}

export function html(r) {
  const s=r.summary;
  const sorted=[...r.lines].sort((a,b)=>['short','unknown','ready'].indexOf(a.status)-['short','unknown','ready'].indexOf(b.status));
  const body=sorted.map((l,i)=>'<tbody data-status="'+l.status+'"><tr><th><button aria-expanded="false" aria-controls="detail'+i+
    '"><span class="chev">›</span>'+esc(l.mpn||l.lcsc)+'</button><small>'+esc([l.mpn && l.lcsc,...l.refs].filter(Boolean).join(' · '))+
    '</small></th><td>'+num(l.need)+'</td>'+l.offers.map(o=>'<td class="'+o.status+'" title="'+esc(o.reason || names[o.id])+
      '">'+(o.status==='unknown' ? '—' : num(o.stock))+'</td>').join('')+
    '<td>'+cash(l.cost)+'<small>'+esc(names[l.pick] || '')+'</small></td><td><span class="pill '+l.status+'">'+
    labels[l.status]+'</span>'+(l.was ? '<small>was '+labels[l.was]+'</small>':'')+
    '</td></tr><tr id="detail'+i+'" hidden><td colspan="'+(4+r.sources.length)+'">'+breakdown(l)+'</td></tr></tbody>').join('');
  const tabs=['all','short','unknown','ready'].map(k=>'<button data-filter="'+k+'" aria-pressed="'+(k==='all')+'">'+
    (labels[k]||'All')+' <span>'+(s[k]??s.lines)+'</span></button>').join('');
  return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
    '<title>Build availability · GitHubPartFinder</title><style>'+css+'</style></head><body>'+
    '<header><div><svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#085950"/>'+
    '<path d="M9 24V9H22M9 16H18L23 21" fill="none" stroke="#b9efc1" stroke-width="2.4"/>'+
    '<g fill="#fff"><circle cx="9" cy="24" r="2.5"/><circle cx="22" cy="9" r="2.5"/><circle cx="23" cy="21" r="2.5"/></g></svg>'+
    '<b>GitHubPartFinder</b><span class="grow"></span>'+(r.demo?'<strong>Sample data</strong>':'')+
    '<a href="report.json" download>JSON ↓</a><a href="parts.csv" download>CSV ↓</a></div></header><main>'+
    '<div class="intro"><div><h1>Build availability</h1><p>'+num(r.boards)+' board'+(r.boards===1?'':'s')+' · '+r.extra+
    '% spares · Checked '+stamp(r)+'</p></div>'+history(r)+'</div>'+
    '<div class="overview"><section><small>Parts ready</small><h2>'+s.ready+'<em> / '+s.lines+'</em></h2>'+bar(r)+'</section>'+
    '<section><small>Shortages</small><h2 class="short">'+s.short+'</h2><span>Below required stock</span></section>'+
    '<section><small>Unknown</small><h2 class="unknown">'+s.unknown+'</h2><span>Needs verification</span></section>'+
    '<section><small>Estimated subtotal</small><h2>'+cash(Number(s.subtotal.toFixed(2)))+'</h2><span>'+s.priced+' of '+s.lines+
    ' lines priced · USD</span></section></div>'+
    '<div class="tools"><nav aria-label="Filter by status">'+tabs+'</nav><input type="search" placeholder="Find part or reference" aria-label="Search parts"></div>'+
    '<div class="scroll"><table><thead><tr><th>Part / Ref</th><th>Need</th>'+r.sources.map(id=>'<th>'+names[id]+'</th>').join('')+
    '<th>Line cost</th><th>Status</th></tr></thead>'+body+'</table><p hidden id="empty" role="status">No matching parts.</p></div>'+
    '<footer><p>Expand a part for supplier links and order quantities. One exact listing must cover the entire line. A dash means unknown.</p>'+
    '<p>Search indexes may lag. JLCPCB assembly and retail stock are separate. Estimates exclude shipping, tax and assembly fees.</p></footer>'+
    '</main><script>'+script+'</script></body></html>';
}

const script = '('+function dashboard(){
  const search=document.querySelector('input');
  const tabs=document.querySelectorAll('nav button');
  const rows=document.querySelectorAll('tbody');
  let status='all';
  function filter(){
    let matches=0;
    for (const row of rows) {
      row.hidden=(status!=='all' && row.dataset.status!==status) ||
        !row.textContent.toLowerCase().includes(search.value.trim().toLowerCase());
      if(!row.hidden) matches++;
    }
    document.getElementById('empty').hidden=matches!==0;
  }
  search.oninput=filter;
  for (const b of tabs) b.onclick=()=>{
    status=b.dataset.filter;
    for (const t of tabs) t.setAttribute('aria-pressed',String(t===b));
    filter();
  };
  for(const b of document.querySelectorAll('th button')) b.onclick=()=>{
    const detail=document.getElementById(b.getAttribute('aria-controls'));
    detail.hidden=!detail.hidden;
    b.setAttribute('aria-expanded',String(!detail.hidden));
  };
}.toString()+')()';
const css = [
' *{box-sizing:border-box}body{margin:0;color:#162e32;background:#f5f7f6;font:14px/1.45 system-ui,sans-serif;font-variant-numeric:tabular-nums}',
'header{border-bottom:1px solid #dae2e0;background:white}header div,main{max-width:1190px;margin:auto;padding:0 28px}header div,.intro,.tools,nav,aside{display:flex;align-items:center;gap:14px;flex-wrap:wrap}',
'header div{min-height:68px;padding-block:12px}header b{font-size:17px;letter-spacing:-.6px}strong{background:#fff0cd;padding:3px 9px;border-radius:5px;font-size:12px;color:#804e16}.grow{flex:1}',
'a{font-weight:600;color:#006659;text-decoration:none}a:hover{text-decoration:underline}h1,h2,p{margin:0}h1{letter-spacing:-1.3px;font-size:clamp(28px,4vw,38px)}p,small,section span{color:#52696e}',
'.intro,.tools{justify-content:space-between}.intro{margin:32px 0 24px}.overview,.scroll{background:white;border:1px solid #d9e1de;border-radius:12px;overflow:auto}',
'.overview{display:grid;grid-template-columns:1.2fr 1fr 1fr 1.25fr}.overview section{padding:20px 24px;border-left:1px solid #e0e7e4}.overview section:first-child{border:0}small{display:block;font-size:12px}',
'.overview small{font-size:14px;font-weight:550}h2{font-size:31px;letter-spacing:-1px;line-height:1.7}em{font-size:21px;color:#617478;font-weight:400;font-style:normal}section span,aside{font-size:12px;color:#5e7174}',
'.bar{display:flex;height:8px;border-radius:5px;overflow:hidden;gap:2px;margin-top:7px}.bar b{background:currentColor}.ready{color:#006954;--tint:#dff6ec}.unknown{color:#8c550c;--tint:#fff0ce}.short{color:#ae332b;--tint:#fce6e3}',
'.trend{height:36px;display:flex;gap:3px;align-items:end}.trend i{background:#168170;width:6px;min-height:2px;border-radius:2px}.tools{margin:28px 0 13px}nav{gap:3px}',
'button,input{font:inherit;color:inherit}button{border:0;cursor:pointer;background:none;font-weight:600;padding:0}nav button{border-radius:7px;padding:8px 12px;color:#405a5e}nav button span{opacity:.8;margin-left:3px}nav button:hover{background:#e6ede9}nav button[aria-pressed=true]{background:#193f40;color:white}',
'input{border:1px solid #cbd8d5;background:white;border-radius:8px;padding:9px 13px;width:255px}table{width:100%;border-collapse:collapse;text-align:right;white-space:nowrap}th,td{padding:14px 18px;border-bottom:1px solid #e2e9e6}th:first-child{text-align:left}th:last-child,td:last-child{text-align:center}',
'thead{background:#eaf0ed;color:#455e60;font-size:12px}tbody th{font:600 14px ui-monospace,monospace}th small{margin:4px 0 0 18px;font:12px system-ui}tbody:last-child tr:first-child>*{border:0}tbody:hover{background:#f9fbfa}.pill{display:inline-block;background:var(--tint);padding:4px 10px;font-size:12px;border-radius:20px;font-weight:650}',
'.chev{display:inline-block;color:#196959;margin-right:9px;font-size:17px}button[aria-expanded=true] .chev{transform:rotate(90deg)}.inside{display:flex;gap:16px;text-align:left;white-space:normal;overflow-wrap:anywhere}.inside section{flex:1}.inside p{margin:6px 0;color:#263d3e}.inside small{margin-top:3px}footer,#empty{padding:18px 3px 32px;font-size:13px}#empty{text-align:center}',
'@media(max-width:760px){header div,main{padding-inline:14px}.overview{grid-template-columns:1fr 1fr}.overview section{padding:12px;border-top:1px solid #e0e7e4}.overview section:nth-child(2){border-top:0}.overview section:nth-child(3){border-left:0}h2{font-size:25px}.intro{margin:22px 0}.tools{margin-top:18px}input{width:100%}nav button{font-size:12px;padding:8px 6px}td,th{padding:11px}header div{gap:9px}header a{font-size:12px}}'
].join('\n');

export function csv(r) {
  const rows = [['MPN','LCSC','Refs','Need','Status','Source','Order','Subtotal USD',...r.sources.map(id=>names[id]+' stock')]];
  for (const l of r.lines) rows.push([l.mpn,l.lcsc,l.refs.join(' '),l.need,l.status,names[l.pick],
    l.offers.find(o=>o.id===l.pick)?.order,l.cost,...l.offers.map(o=>o.status==='unknown' ? '' : o.stock)]);
  return rows.map(row=>row.map(value=>{
    const s = String(value ?? '');
    return '"' + (/^\s*[=+@\-\t\r]/.test(s) ? "'" : '') + s.replaceAll('"','""')+'"';
  }).join(',')).join('\r\n')+'\r\n';
}

export function save(r,out) {
  mkdirSync(join(out,'parts'),{recursive:true});
  const write = (file,value)=>writeFileSync(join(out,file),value);
  for (const l of r.lines) {
    l.badge = partBadge(l);
    write(l.badge,badge(r,l));
  }
  write('report.json',JSON.stringify(r,null,2)+'\n');
  write('report.md',markdown(r));
  write('parts.csv',csv(r));
  write('badge.svg',badge(r));
  write('index.html',html(r));
}
