// Opt-in only. Use public supplier indexes without reading any credentials.
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {parseBom} from './partfinder/bom.js';
import {check, exitCode} from './partfinder/check.js';
import {providers} from './partfinder/providers.js';
import {html, csv} from './partfinder/report.js';

const folder = fileURLToPath(new URL('../review/backplane/',import.meta.url));
const warning = 'PlasmaBridge R4 · ENGINEERING HOLD · Stock only. D1/D2, D202, R367 and six RFQs excluded. No purchase or build authorized.';

export function basket() {
  const parts = parseBom(readFileSync(join(folder,'partfinder-HOLD.csv'),'utf8'));
  const saved = JSON.parse(readFileSync(join(folder,'stock.json'),'utf8'));
  assert.equal(parts.length,92);
  assert.deepEqual(parts,saved.lines.map(({mpn,lcsc,qty,refs})=>({mpn,lcsc,qty,refs})));
  const refs = new Set(parts.flatMap(p=>p.refs));
  for (const ref of ['J7','R31','R32','R33','R34','R201','R211','D202','R367']) assert.ok(!refs.has(ref));
  assert.ok(!parts.some(p=>p.lcsc==='C19190519'));
  return parts;
}

export async function query(parts, sources, out) {
  const report = await check(parts,{boards:5,extra:0,providers:sources});
  report.release = 'HOLD';
  report.scope = warning;
  mkdirSync(out,{recursive:true});
  writeFileSync(join(out,'report.json'),JSON.stringify(report,null,2)+'\n');
  writeFileSync(join(out,'parts.csv'),csv(report));
  writeFileSync(join(out,'index.html'),html(report).replace('<body>',
    '<body><div style="background:#772710;color:white;text-align:center;padding:16px">'+warning+'</div>'));
  return exitCode(report,'incomplete');
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  if (process.argv.length!==3 || process.argv[2]!=='--live') {
    console.error('Explicit public index lookup: node source/availability.mjs --live');
    process.exitCode=2;
  } else {
    const out = fileURLToPath(new URL('../partfinder-live/',import.meta.url));
    console.log(warning);
    process.exitCode=await query(basket(),providers({}),out);
    console.log('Saved stock comparison in',out);
  }
}
