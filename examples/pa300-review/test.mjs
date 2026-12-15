import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { gunzipSync } from 'node:zlib';

const dfm4 = process.argv.includes('--dfm4');
const file = new URL(dfm4 ? '../pa300-dfm4/PA300-DFM4.html' : './PA300-explorer.html', import.meta.url);
let template = await readFile(new URL('./viewer.template.html', import.meta.url), 'utf8');
if (dfm4) template = template.replaceAll('C3 DFM3B','C3 DFM4C');
const html = await readFile(file,'utf8');
const payload = html.match(/const boards = (\[.*\]);/)[1];
assert.equal(html, template.replace('/*DATA*/null', () => payload));
const boards = JSON.parse(payload);
for (const b of boards) {
  for (const [,svg] of [b.drawing,b.board]) {
    const xml = gunzipSync(Buffer.from(svg,'base64')).toString();
    assert.match(xml, /^<svg/);
    assert.doesNotMatch(xml, /<script|<foreignObject/i);
  }
  for (const [r,p] of Object.entries(b.parts)) {
    assert.equal(b.sections[p.section-1][0],p.section);
    assert.ok(p.pos.every((x,i)=>x>=0 && x<=b.board[0][i]),r);
    assert.deepEqual(new Set(p.pads.map(a=>a[0])),new Set(Object.keys(p.pins)));
    for (const [,n] of Object.values(p.pins)) {
      if (!n.startsWith('unconnected-')) assert.ok(b.wires[n]?.length,n);
    }
  }
}
const browser = await chromium.launch();
const page = await browser.newPage({viewport:{width:1440,height:940}});
const errors = [];
page.on('pageerror', e => errors.push(e.message));
page.on('request', req => {
  if (/^https?:/i.test(req.url())) errors.push('unexpected external request');
});
const element = id => page.locator('#'+id);
async function hit(view,xy){
  const p = await element(view).evaluate((svg,xy)=>{
    const point=new DOMPoint(...xy).matrixTransform(svg.getScreenCTM());
    return [point.x,point.y];
  },xy);
  await page.mouse.click(...p);
}
async function assertPart(name){
  assert.equal((await element('ref').innerText()).split(' ')[0],name);
  assert.ok(await page.locator('#sch g rect').count());
}
async function shot(name){
  await page.waitForFunction(()=>[...document.querySelectorAll('.view image')].every(img=>img.getAttribute('href')?.startsWith('blob:')));
  const checks=await page.evaluate(async ()=>Promise.all([...document.querySelectorAll('.view image')].map(async el=>{
    const source=new Image();
    source.src=el.getAttribute('href');
    await source.decode();
    return source.naturalWidth>300 && source.naturalHeight>250;
  })));
  assert.ok(checks.every(Boolean));
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.screenshot({path:name+'.png',fullPage:true});
}
try {
  await page.goto(file.href);
  await page.locator('#ref',{hasText:'C35'}).waitFor({timeout:10000});
  await assertPart('C35');
  await shot('power');
  await hit('sch',[boards[0].parts.D7.x,boards[0].parts.D7.y]);
  await assertPart('D7');
  await element('locate').click();
  await element('find').fill('U4');
  await element('find').press('Enter');
  await assertPart('U4');
  await page.locator('.pin[data-net="QSPI_SCLK"]').click();
  assert.ok(await page.locator('#sch g line').count());
  assert.equal(await page.locator('#netbox .chip').count(),2);
  await page.locator('#netbox [data-part="U6"]').click();
  await assertPart('U6');
  await element('locate').click();
  await shot('controller');
  await element('find').fill('R31');
  await element('find').press('Enter');
  assert.equal(await page.locator('.badge').innerText(),'DO NOT FIT');
  if (dfm4) {
    await element('find').fill('J4');
    await element('find').press('Enter');
    await page.locator('.pin[data-net="EXT_EN"]').click();
    await page.locator('#netbox [data-part="U8"]').click();
    await assertPart('U8');
    await page.locator('.pin[data-net="PERMIT"]').click();
    await page.locator('#netbox [data-part="U3"]').click();
    await assertPart('U3');
    assert.equal(boards[0].parts.J3.pads.length,20);
    for (const [signal, ref] of [['CC1','R51'],['CC2','R52'],['USB_DM','D10'],['USB_DP','D10']]) {
      await element('find').fill('J3');
      await element('find').press('Enter');
      await assertPart('J3');
      await page.locator('.pin[data-net="'+signal+'"]').first().click();
      await page.locator('#netbox [data-part="'+ref+'"]').first().click();
      await assertPart(ref);
    }
  }
  await element('guard').click();
  await page.locator('#value',{hasText:'TLV3201'}).waitFor();
  await assertPart('U1');
  assert.ok((await element('netbox').innerText()).includes('SENSE_A'));
  await hit('pcb',boards[1].parts.U7.pos);
  await assertPart('U7');
  await page.locator('.pin[data-net="P_A"]').click();
  await shot('guard');
  await element('sheet').click();
  assert.equal(await element('section').innerText(),'Full schematic');
  await page.setViewportSize({width:390,height:844});
  await element('mob').selectOption('5');
  await assertPart('U9');
  await page.locator('.pin[data-net="READY"]').first().click();
  await shot('phone');
  assert.deepEqual(errors,[]);
  console.log('Verified both standalone SVG pairs, all component locations, schematic and PCB clicks, pin navigation, open links and phone view.');
} finally {
  await browser.close();
}
