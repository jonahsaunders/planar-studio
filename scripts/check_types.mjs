// Native Node 24 erasure keeps the shipped engine dependency-free.
import {stripTypeScriptTypes} from 'node:module';
import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';

const file='web/js/engine/uncertainty.js';
const emitted='// Generated from types/uncertainty.ts by npm run emit:types.\n'+
  stripTypeScriptTypes(readFileSync('types/uncertainty.ts','utf8')).replace(/ +(?=[,)])/g,'').replace(/\) +\{/g,') {');
if(process.argv.includes('--write'))writeFileSync(file,emitted);
else assert.equal(readFileSync(file,'utf8').replaceAll('\r',''),emitted.replaceAll('\r',''),'Run npm run emit:types to update '+file);
