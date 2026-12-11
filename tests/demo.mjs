import { chromium } from 'playwright';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
const browser = await chromium.launch({executablePath:process.env.PLAYWRIGHT_CHROMIUM||undefined});
try {
  const page = await browser.newPage({viewport:{width:1440,height:900}});
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  page.on('request',r=>{if (/^https?:/.test(r.url())) errors.push('Remote resource '+r.url());});
  await page.goto(pathToFileURL('dist/planar-studio-demo.html').href);
  await page.locator('#side .tile').first().waitFor();
  assert.ok(await page.locator('#btn-place').isDisabled());
  await page.locator('.workflow').getByText('Basic',{exact:true}).click();
  await page.getByText(/Generate candidates/).click();
  await page.locator('.workflow-options article').first().waitFor();
  await page.locator('#btn-tools').click();
  await page.locator('[data-tool=heat]').click();
  await page.locator('canvas.loss-map').waitFor();
  await page.keyboard.press('Escape');
  await page.locator('#btn-export').click();
  const download = page.waitForEvent('download');
  await page.locator('.export-card').filter({hasText:'Design JSON'}).click();
  assert.match((await download).suggestedFilename(),/\.json$/);
  assert.deepEqual(errors,[]);
  console.log('Offline demo solved, ran a worker, plotted loss and exported locally.');
} finally { await browser.close(); }
