// Node 24 strips erasable types for a dependency-free browser build.
import {stripTypeScriptTypes} from 'node:module';
import {readFileSync,writeFileSync,readdirSync} from 'node:fs';
import assert from 'node:assert/strict';

for(const name of readdirSync('types').filter(n=>n.endsWith('.ts') && n!=='engineering.ts')){
  const src='types/'+name, file='web/js/engine/'+name.replace(/\.ts$/,'.js');
  const emitted='// Generated from '+src+' by npm run emit:types.\n'+
    stripTypeScriptTypes(readFileSync(src,'utf8').replaceAll('\r','')).replace(/ +(?=[,)])/g,'').replace(/\) +\{/g,') {').replace(/ +$/gm,'').replace(/\n{3,}/g,'\n\n');
  if(process.argv.includes('--write'))writeFileSync(file,emitted);
  else assert.equal(readFileSync(file,'utf8').replaceAll('\r',''),emitted,'Run npm run emit:types to update '+file);
}
