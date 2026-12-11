import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));

function startServer(state) {
  return new Promise((resolve, reject) => {
    const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
    const proc = spawn(python, ['ipc_entry.py', '--print-url'], { cwd: ROOT, env: { ...process.env, PLANAR_STUDIO_HOME: state } });
    let buf = '';
    const timer = setTimeout(() => reject(new Error('server did not print a URL')), 12000);
    proc.stdout.on('data', (d) => {
      buf += d.toString();
      const m = buf.match(/https?:\/\/\S+/);
      if (m) { clearTimeout(timer); resolve({ proc, url: m[0] }); }
    });
    proc.stderr.on('data', (d) => process.env.VERBOSE && process.stderr.write(d));
    proc.on('error', reject);
  });
}


import assert from 'node:assert/strict';
const state=fs.mkdtempSync(path.join(os.tmpdir(),'studio-ci-'));
const {proc,url}=await startServer(state);
const browser=await chromium.launch({executablePath:process.env.PLAYWRIGHT_CHROMIUM||undefined,args:['--enable-unsafe-swiftshader']});
try{
  const p=await browser.newPage({viewport:{width:1440,height:900}});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(12000);
  await p.goto(url);
  const solve=()=>p.waitForFunction(()=>document.querySelector('#side .tile')&&document.querySelector('#st-solve').textContent.includes(' ms'));
  const mode=name=>p.locator('.view-switch').getByText(name,{exact:true}).click();
  await solve();
  const pixels=async selector=>{
    const png=await p.locator(selector).screenshot({animations:'disabled'});
    return p.evaluate(async data=>{
      const picture=new Image();picture.src='data:image/png;base64,'+data;await picture.decode();
      const canvas=document.createElement('canvas');canvas.width=128;canvas.height=96;
      const ctx=canvas.getContext('2d');ctx.drawImage(picture,0,0,128,96);
      return Array.from(ctx.getImageData(0,0,128,96).data);
    },png.toString('base64'));
  };
  const difference=(a,b)=>a.reduce((sum,v,i)=>sum+Math.abs(v-b[i]),0)/a.length;
  const baseline=await pixels('#view');
  await p.locator('#btn-theme').click();
  assert.ok(difference(baseline,await pixels('#view'))>20,'canvas follows appearance');
  await p.locator('#btn-theme').click();
  assert.ok(difference(baseline,await pixels('#view'))<3,'switching back restores the drawing');
  await p.keyboard.press('d');
  assert.equal(await p.locator('#t-measure').getAttribute('aria-pressed'),'true');
  assert.ok(difference(baseline,await pixels('#view'))>.015,'dimensions visible');
  await p.keyboard.press('d');
  await p.locator('#view').focus();
  await p.keyboard.press('ArrowRight');
  await p.getByRole('region',{name:'Selection'}).waitFor();
  await p.keyboard.press('Escape');
  assert.equal(await p.locator('.object-inspector').count(),0);
  await p.keyboard.press('Shift+F');
  assert.equal(await p.locator('#app').getAttribute('data-rail'),'off');
  await p.keyboard.press('Escape');
  await p.locator('.workflow').getByText('Verify',{exact:true}).click();
  const review=p.getByRole('dialog',{name:'Verify design'});
  await review.getByRole('button',{name:'Run yield study'}).click();
  await review.getByText(/of 50 pass/).waitFor({timeout:30000});
  await p.screenshot({path:'dist/verify.png'});
  await review.getByText('Requirements',{exact:true}).click();
  await review.getByLabel('Minimum SRF ratio').fill('100');
  assert.ok(await review.locator('.fail').count());
  await review.getByRole('button',{name:'Resonance margin'}).click();
  await p.getByRole('region',{name:'Selection'}).waitFor();
  await p.getByRole('button',{name:'Clear',exact:true}).click();
  await p.click('#design-revisions');
  await p.getByLabel('Revision name').fill('First trial');
  await p.getByRole('button',{name:'Keep revision'}).click();
  await solve();
  await p.click('#design-revisions');
  await p.getByRole('button',{name:'Compare with current'}).click();
  await p.getByRole('dialog',{name:'Compare revisions'}).waitFor();
  await p.getByLabel('Thermal comparison split').press('End');
  assert.ok(await p.locator('.comparison-plots canvas.chart').count()>0);
  await p.keyboard.press('Escape');
  await p.click('#simulation');
  await p.getByText('Run impedance sweep',{exact:true}).click();
  await p.getByText('Keep with design',{exact:true}).waitFor();
  assert.ok(await p.locator('.strip-profile span').count()>=10);
  await p.getByRole('button',{name:'Done',exact:true}).click();
  await p.click('#review');
  await p.getByText('Board copper and placement',{exact:true}).click();
  await p.getByLabel('Import board',{exact:true}).setInputFiles({name:'board.kicad_pcb',mimeType:'text/plain',buffer:Buffer.from('(kicad_pcb (layers (0 "F.Cu" signal)(31 "B.Cu" signal)) (gr_rect (start 0 0) (end 60 60) (layer "Edge.Cuts")))')});
  await p.getByText('Alternative placement origins',{exact:true}).waitFor();
  await p.getByText('Board copper and placement',{exact:true}).click();
  await p.getByText('Engineering PDF',{exact:true}).click();
  await p.waitForFunction(()=>Array.from(document.querySelectorAll('.studio-modal [role=status]')).some(n=>n.textContent));
  const saveMessage=await p.locator('.studio-modal [role=status]').last().textContent();
  assert.match(saveMessage,/^Saved .*\.pdf$/);
  const pdf=fs.readdirSync(state,{recursive:true}).find(f=>f.endsWith('.pdf'));
  assert.ok(pdf&&fs.readFileSync(path.join(state,pdf),'utf8').startsWith('%PDF-'));
  await p.getByText('Build package',{exact:true}).click();
  await p.getByText(/^Saved .*-review\.zip$/).waitFor();
  const archive=fs.readdirSync(state,{recursive:true}).find(f=>f.endsWith('-review.zip'));
  const zip=fs.readFileSync(path.join(state,archive));
  for(const file of ['report.pdf','drawing.svg','geometry.json','review.json','design.kicad_pcb','design.planar.json'])assert.ok(zip.includes(file));
  await p.getByRole('button',{name:'Done',exact:true}).click();
  await mode('3D');
  await p.getByLabel('Explode',{exact:true}).waitFor();
  assert.ok(await p.locator('.scene canvas:visible').evaluate(c=>c.width>200));
  fs.mkdirSync('dist',{recursive:true});
  await p.screenshot({path:'dist/scene.png'});
  const original=await pixels('.scene canvas:visible');
  await p.getByLabel('Explode',{exact:true}).press('End');
  assert.ok(difference(original,await pixels('.scene canvas:visible'))>.2,'exploded geometry changes');
  await p.getByRole('button',{name:'Reset',exact:true}).click();
  assert.ok(difference(original,await pixels('.scene canvas:visible'))<3,'3D reset restores the view');
  await mode('Section');await p.getByLabel('Section Y').waitFor();
  await mode('Fields');await p.getByText(/projected field lines/).waitFor();
  await mode('Layout');
  for(const id of ['wireless','current','position','transmission','heater']){
    await p.selectOption('#more-ws',id);
    await solve();
    assert.equal(await p.locator('#app').getAttribute('data-workspace'),id);
    assert.ok(await p.locator('#side .tile').count()>=4);
    await p.click('#btn-export');
    await p.locator('.export-card').first().waitFor();
    await p.keyboard.press('Escape');
  }
  await p.keyboard.press('Control+k');await p.getByRole('searchbox').fill('Open Inductor');
  await p.keyboard.press('Enter');await solve();
  assert.equal(await p.locator('[aria-modal=true]').count(),0);
  // Simulate a calibrated measurement with fixture standards. A tools-only
  // edit must be recoverable without adjusting a geometry control afterward.
  const measurements=async()=>{
    await p.locator('.workflow').getByText('Verify',{exact:true}).click();
    await review.getByRole('button',{name:'Measurements',exact:true}).click();
  };
  await measurements();
  const sample=async(label,point)=>{
    const lines=Array.from({length:16},(_,i)=>{
      const f=(i+1)*10000;
      return [f,...point(f)].join(',');
    });
    await p.getByLabel(label,{exact:true}).setInputFiles({
      name:label+'.csv',mimeType:'text/csv',buffer:Buffer.from('frequencyHz,R,X\n'+lines.join('\n'))});
  };
  await sample('Open standard',()=>[5000,-5000]);
  await sample('Short standard',()=>[.01,.005]);
  await sample('Measurement file',f=>[1,2*Math.PI*f*1.2e-6]);
  await p.getByText(/Prototype calibration ·/).click();
  const calibration=p.locator('details.review-group').filter({hasText:'Prototype calibration'});
  assert.match(await calibration.textContent(),/Withheld points4/);
  await p.keyboard.press('Escape');
  await p.click('#projects');
  await p.getByRole('dialog',{name:'Projects'}).getByText('Recover drafts').click();
  const recover=p.getByRole('dialog',{name:'Recover drafts'});
  p.once('dialog',dialog=>dialog.accept());
  await recover.getByRole('button',{name:'Open copy'}).first().click();
  await solve();
  await measurements();
  await p.getByText(/Prototype calibration ·/).waitFor();
  assert.match(await p.getByLabel('Saved measurement').textContent(),/compensated/);
  await p.keyboard.press('Escape');
  await p.setViewportSize({width:1120,height:760});
  await p.click('#more-actions');
  await p.click('#drafts');
  await p.getByRole('dialog',{name:'Recover drafts'}).waitFor();
  assert.ok(await p.getByRole('button',{name:'Open copy'}).count());
  await p.keyboard.press('Escape');
  await p.screenshot({path:'dist/layout.png'});
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&document.querySelector('#stage').clientWidth>260));
  await p.emulateMedia({reducedMotion:'reduce',contrast:'more'});
  await p.setViewportSize({width:390,height:844});
  assert.ok(await p.evaluate(()=>document.querySelector('#app').clientWidth<=innerWidth&&document.querySelector('#stage').clientWidth>200));
  assert.deepEqual(errors,[]);
  console.log('Studio views and five instrument workspaces passed.');
} finally {await browser.close();proc.kill();}
