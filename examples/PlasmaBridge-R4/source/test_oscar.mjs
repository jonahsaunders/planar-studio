import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {parseRecord,recorder} from './oscar_log.mjs';
const data=readFileSync(new URL('../R4M/oscar/synthetic.csv',import.meta.url),'utf8');
const rows=data.trimEnd().split('\n');
function altered(i,j,x){
  const temp=[...rows],r=temp[i].split(',');
  r[j]=x;
  temp[i]=r.join(',');
  return temp.join('\n');
}
test('complete record and sample-hold duration',()=>{
  const r=parseRecord(data);
  assert.equal(r.status,'HOLD');
  assert.equal(r.count,241);
  assert.equal(r.signed_energy_J,28.75);
  assert.equal(r.command_minus_event_s,2);
  assert.equal(r.command_duration_s,23);
  assert.equal(r.maximum_C.length,4);
});
test('events never substitute for measured input',()=>{
  const text=rows.map(l=>l.split(',').slice(0,9).join(',')).join('\r\n');
  assert.equal(parseRecord(text).signed_energy_J,null);
  assert.throws(()=>parseRecord(rows.map(l=>l.split(',').slice(0,-1).join(',')).join('\n')));
});
test('reordered numeric exports and BOM prefix',()=>{
  const sample=rows.map(l=>l.split(',').reverse().map(v=>'"'+v+'"').join(',')).join('\n');
  assert.equal(parseRecord('\uFEFF'+sample).signed_energy_J,28.75);
});
test('reject dropped, reversed or repeated samples and silent unit changes',()=>{
  for(const text of [altered(3,0,0),altered(3,0,.25),altered(1,1,1),altered(8,3,'NaN'),altered(10,8,0),
                     altered(11,4,-274),altered(10,9,''),altered(5,6,'Infinity'),altered(0,2,'event'),
                     altered(0,3,'pressure_Pa'),altered(71,2,0),altered(66,1,0),altered(54,3,'=1+2'),
                     rows.filter((_,i)=>i!==18).join('\n'),rows.slice(0,55).join('\n')])
      assert.throws(()=>parseRecord(text));
});
test('preserve signed electrical data',()=>{
  assert.equal(parseRecord(data.replaceAll(',5,0.25',',5,-0.25')).signed_energy_J,-28.75);
});
test('streaming reader retains no preview samples',()=>{
  const m=recorder();
  for(const row of rows)m.push(row);
  const r=m.finish();
  assert.equal(r.preview.length,0);
  assert.equal(r.signed_energy_J,28.75);
});
test('exercise standalone review in an offline DOM harness',async()=>{
  const full=readFileSync(new URL('../R4M/review/index.html',import.meta.url),'utf8');
  const script=full.split('<script>')[1].split('</script>')[0];
  function element(){return {children:[],value:'',append(v){this.children.push(v)},replaceChildren(){this.children=[]}}}
  const nodes=Object.fromEntries([...full.matchAll(/ id="([^"]+)"/g)].map(m=>[m[1],element()]));
  nodes.lots.value='100';nodes.filter.value='short';
  runInNewContext(script,{document:{getElementById:k=>nodes[k],createElement:element}},{timeout:3000});
  assert.equal(nodes.partrows.children.length,12);
  assert.equal(nodes.graphs.innerHTML.match(/<svg/g).length,4);
  assert.ok(nodes.metrics.innerHTML.includes('28.75 J'));
  nodes.lots.value='1000';nodes.lots.onchange();
  assert.equal(nodes.partrows.children.length,24);
  nodes.filter.value='unknown';nodes.filter.onchange();
  assert.equal(nodes.partrows.children.length,16);
  nodes.filter.value='all';nodes.find.value='ES1J';nodes.find.oninput();
  assert.equal(nodes.partrows.children.length,1);
  const upload=text=>nodes.input.onchange({target:{files:[{name:'TEST',size:text.length,text:async()=>text}]}});
  await upload('broken,trace');
  assert.equal(nodes.result.disabled,true);
  assert.equal(nodes.graphs.innerHTML,'');
  await upload(data);
  assert.equal(nodes.result.disabled,false);
  nodes.reset.onclick();
  assert.match(nodes.state.textContent,/Synthetic/);
});
