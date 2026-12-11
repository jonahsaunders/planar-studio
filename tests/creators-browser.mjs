/* Real plugin page: new tabs, edits, saved designs, exports, invalid geometry.
   Optional paths let CI reuse a managed Playwright/browser installation. */
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const { chromium } = await import(process.env.PLANAR_PLAYWRIGHT_MODULE || 'playwright');
const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const stateDir = fs.mkdtempSync(path.join(os.tmpdir(), 'planar-creators-'));
const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const proc = spawn(python, ['ipc_entry.py', '--print-url'], { cwd: root, env: { ...process.env, PLANAR_STUDIO_HOME: stateDir } });
let browser;
try {
  const url = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('Server URL timeout')), 12000);
    proc.stdout.on('data', d => { const m = String(d).match(/http\S+/); if (m) { clearTimeout(timer); resolve(m[0]); } });
    proc.on('error', reject);
  });
  browser = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM || undefined });
  const page = await browser.newPage({ viewport: { width: 1500, height: 1000 } });
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const solved = () => page.waitForFunction(() => !document.querySelector('#st-solve').textContent.includes('solving') && document.querySelector('#side .tile'));
  const control = async label => {
    const field = page.getByLabel(label, { exact: true });
    if (!await field.isVisible()) {
      const summary = field.locator('xpath=ancestor::details[not(@open)][1]/summary');
      if (await summary.isVisible()) await summary.click();
    }
    return field;
  };
  const set = async (label, value) => { const field = await control(label); await field.fill(String(value)); await field.press('Tab'); };
  const showDesigns = async () => {
    if (!await page.getByRole('button', { name: 'Save', exact: true }).isVisible()) {
      await page.locator('[data-key="designs"] > summary').click();
    }
  };
  await page.goto(url); await solved();
  assert.equal(await page.getByRole('tab').count(), 5);
  for (const name of ['Antenna', 'Transformer']) {
    await page.getByRole('tab', { name, exact: true }).click(); await solved();
    if (name === 'Transformer') await page.locator('#transformer-tab-windings').click();
    assert.match(await page.locator('#side').textContent(), name === 'Antenna' ? /Estimated resonance/ : /Coupling k/);
    await set(name === 'Antenna' ? 'Length tuning' : 'Primary turns', name === 'Antenna' ? 1.1 : 7); await solved();
    await page.locator('#btn-export').click();
    assert.equal(await page.locator('.export-card').count(), name === 'Transformer' ? 7 : 6);
    await page.locator('.export-card').filter({ hasText: 'KiCad board' }).click();
    const filename = name === 'Antenna' ? 'ANT1' : 'T1';
    await page.waitForFunction(n => document.querySelector('#toasts').textContent.includes(`Wrote ${n}.kicad_pcb`), filename);
    const pcb = fs.readFileSync(path.join(stateDir, 'exports', `${filename}.kicad_pcb`), 'utf8');
    assert.match(pcb, /smd/); assert.ok(!pcb.includes('(via '));
    await showDesigns();
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await page.waitForFunction(n => document.querySelector('#toasts').textContent.includes(`Saved “${n}”`), filename);
    await page.locator('#btn-tools').click();
    assert.equal(await page.locator('[data-tool="board"]').getAttribute('aria-pressed'), 'true');
    await page.locator('[data-tool="measurements"]').click();
    assert.match(await page.locator('.tools-content').textContent(), /main workspace/);
    await page.getByRole('button', { name: 'Close', exact: true }).click();
    fs.mkdirSync(path.join(root, 'dist'), { recursive: true });
    await page.screenshot({ path: path.join(root, 'dist', `${name.toLowerCase()}-creator.png`) });
  }
  await set('Primary turns', 60);
  await page.waitForFunction(() => document.querySelector('#st-algo').textContent === 'geometry failed');
  assert.equal(await page.locator('#side .tile').count(), 0);
  await page.locator('#btn-export').click();
  assert.equal(await page.locator('.export-card').count(), 0);
  await set('Primary turns', 6); await solved();
  // Tab switches keep each creator's configuration and old workspaces running.
  for (const name of ['Inductor', 'PCB motor', 'Filter', 'Antenna']) {
    await page.getByRole('tab', { name, exact: true }).click(); await solved();
  }
  assert.equal(Number(await page.getByLabel('Length tuning', { exact: true }).inputValue()), 1.1);
  // New families run through real selectors and the backend save/export path.
  const choose = async (name, value) => {
    await (await control(name)).selectOption(value);
    const apply = page.getByRole('button', { name: 'Apply preset', exact: true });
    if (name === 'Transformer type' && await apply.isVisible()) await apply.click();
    await page.waitForTimeout(220); await solved();
  };
  const saveAndExport = async (kind, family) => {
    await showDesigns();
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await page.locator('#btn-export').click();
    // The dialog closes only after this particular export finishes. A toast
    // may still be visible from the previous revision of the same filename.
    const card = page.locator('.export-card').filter({ hasText: 'Design JSON' });
    const filename = kind === 'antenna' ? 'ANT1' : 'T1';
    const target = path.join(stateDir, 'exports', filename+'.json');
    const saved = page.waitForResponse(response => {
      const req=response.request();
      if (!response.url().endsWith('/api') || req.method()!=='POST') return false;
      const payload=req.postDataJSON();
      return payload.method==='file.save' && payload.params.name===filename+'.json';
    });
    await card.click();
    const reply=await (await saved).json();
    assert.ok(reply.ok,reply.error);
    await card.waitFor({state:'hidden'});
    const config = JSON.parse(fs.readFileSync(target, 'utf8')).config;
    assert.equal(config.family, family);
    await page.screenshot({ path: path.join(root, 'dist', `${kind}-${family}.png`) });
    return config;
  };
  await showDesigns();
  for (const family of ['circular-patch', 'slot', 'inset-patch', 'dipole', 'folded-dipole', 'ifa', 'mifa', 'nfc', 'vivaldi', 'yagi', 'lpda', 'bowtie', 'patch-array']) {
    await choose('Antenna type', family);
    assert.ok(!/undefined|NaN/.test(await page.locator('#side').textContent()));
    if (family === 'nfc') {
      assert.ok(await page.getByLabel('Loop turns', { exact: true }).isVisible());
      await page.getByRole('button', { name: 'Size loop to target inductance' }).click(); await page.waitForTimeout(220); await solved();
    }
    if (family === 'patch-array') assert.equal(await page.locator('#side canvas').count(), 1);
    await saveAndExport('antenna', family);
  }
  for (const [family, field, value, key, readout] of [
    ['monopole', 'Ground length', 35, 'groundLength', 'Radiator length'],
    ['full-wave-loop', 'Feed gap', 1.3, 'feedGap', 'Copper path length'],
    ['truncated-patch', 'Corner cut / square side', 0.12, 'cpCornerCut', 'Untrimmed square resonance'],
    ['archimedean-spiral', 'Turns per arm', 2, 'spiralTurns', 'Target active radius'],
    ['siw-slot-array', 'Slot count', 5, 'siwSlots', 'Fence vias'],
    ['cpw-ellipse', 'Coplanar ground gap', 0.5, 'cpwGap', 'Radiator height'],
    ['forked-monopole', 'Upper / lower frequency', 1.9, 'forkRatio', 'Upper frequency reference'],
    ['u-slot-patch', 'U span / patch width', 0.6, 'uSlotSpan', 'Unslotted resonance'],
    ['annular-ring-patch', 'Inner / outer radius', 0.5, 'ringInnerRatio', 'Circumference reference'],
    ['aperture-stacked-patch', 'Aperture length / patch side', 0.55, 'stackAperture', 'Patch-to-patch spacing'],
    ['turnstile', 'Dipole length tuning', 1.05, 'turnstileScale', 'Balanced feed gap'],
    ['four-arm-sinuous', 'Angular swing', 23, 'sinuousSwing', 'Cells per arm'],
    ['cavity-backed-slot', 'Slot position / cavity length', 0.7, 'cavitySlotPosition', 'Fence vias'],
    ['microstrip-leaky-wave', 'Loading cells', 5, 'lwaCells', 'Cell pitch'],
    ['franklin-collinear', 'Radiating sections', 4, 'franklinSections', 'Fold leg length'],
  ]) {
    await choose('Antenna type', family);
    await set(field, value);
    if (family === 'truncated-patch') await set('Corner copper edge step', 0.15);
    await solved();
    assert.ok((await page.locator('#side').textContent()).includes(readout));
    assert.ok(await page.locator('#side table.spec').evaluate(table =>
      table.getBoundingClientRect().right <= table.closest('#side').getBoundingClientRect().right &&
      [...table.rows].every(row => row.cells[1].scrollWidth <= row.cells[1].clientWidth)),
      `${family} specification should fit inside the sidebar`);
    const config = await saveAndExport('antenna', family);
    assert.equal(config[key], value);
    if (family === 'truncated-patch') assert.equal(config.cpProfileStep, 0.15);
  }
  await page.getByRole('tab', { name: 'Transformer', exact: true }).click(); await solved();
  await page.locator('#transformer-tab-windings').click();
  await showDesigns();
  for (const family of ['multilayer', 'center-tapped', 'multi-secondary', 'interleaved', 'ferrite']) {
    await choose('Transformer type', family);
    if (family === 'center-tapped') assert.match(await page.locator('#side').textContent(), /S_CT/);
    if (family === 'ferrite') {
      await choose('Core material', '3C95');
      assert.match(await page.locator('#side').textContent(), /Ferroxcube 3C95/);
      await choose('Core post shape', 'round');
    }
    await saveAndExport('transformer', family);
  }
  await choose('Transformer type', 'multilayer');
  await page.locator('#transformer-tab-requirements').click();
  await choose('Drive model', 'voltage');
  await set('S load resistance', 25); await page.waitForTimeout(220); await solved();
  await page.locator('#transformer-tab-windings').click();
  assert.match(await page.locator('#side').textContent(), /Loaded primary current/);
  assert.equal(await page.locator('.winding-row').count(), 4);
  await page.getByLabel('Move winding 2 down', { exact: true }).click();
  await page.waitForTimeout(220); await solved();
  assert.equal(await page.getByLabel('Winding assignment, front to back', { exact: true }).inputValue(), 'P,S,P,S');
  await page.screenshot({ path: path.join(root, 'dist', 'transformer-loaded-stack.png') });
  // Keep the polled connection and the simulated board stack in agreement.
  let boardContext = { layerCount: 2, thickness: 1.6, warnings: [] };
  await page.route('**/api', async route => {
    const request = route.request().postDataJSON();
    if (request.method === 'kicad.status') {
      return route.fulfill({ json: { ok: true, result: { connected: true, hasBoard: true } } });
    }
    if (request.method === 'board.context') return route.fulfill({ json: { ok: true, result: boardContext } });
    return route.continue();
  });
  const assistant = page.locator('[data-key="layer-assistant"]');
  if (await assistant.count() && !(await assistant.evaluate(el => el.open))) {
    await assistant.locator('summary').click();
  }
  await page.getByRole('button', { name: 'Refresh board settings', exact: true }).click();
  await page.waitForFunction(() => document.querySelector('.layer-assistant')?.textContent.includes('Board has 2'));
  boardContext = { layerCount: 4, thickness: 1.8, warnings: [] };
  await page.getByRole('button', { name: 'Refresh board settings', exact: true }).click();
  await page.waitForFunction(() => document.querySelector('.layer-assistant')?.textContent.includes('Board has 4'));
  await solved();
  assert.equal(Number(await page.getByLabel('Winding separation', { exact: true }).inputValue()), 1.8);
  await showDesigns();
  const [chooser] = await Promise.all([
    page.waitForEvent('filechooser'),
    page.getByRole('button', { name: 'Import…', exact: true }).click(),
  ]);
  await chooser.setFiles({ name: 'invalid.json', mimeType: 'application/json',
    buffer: Buffer.from(JSON.stringify({ kind: 'toString', config: {} })) });
  await page.waitForFunction(() => document.querySelector('#toasts').textContent.includes('Unknown design workspace'));
  assert.equal(await page.locator('#app').getAttribute('data-workspace'), 'transformer');
  await page.setViewportSize({ width: 1100, height: 800 });
  assert.ok(await page.locator('#btn-place').evaluate(e => e.getBoundingClientRect().right <= innerWidth), 'Toolbar must fit at 1100px');
  assert.deepEqual(errors, []);
  console.log('Creator browser flows passed: five workspaces, edits, saves, exports, invalid state, tool guards and all antenna/transformer families.');
} finally { await browser?.close(); proc.kill(); fs.rmSync(stateDir, { recursive: true, force: true }); }
