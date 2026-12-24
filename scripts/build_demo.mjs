// Generate one offline HTML file, including the module worker. No runtime CDN.
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { resolve } from 'node:path';
const read = path => readFileSync(path,'utf8');
const binary=process.argv.includes('--wasm')?readFileSync('dist/filaments.wasm').toString('base64'):'';
const build = entry => execFileSync(process.env.ESBUILD || 'esbuild',
  [entry,'--bundle','--define:globalThis.PLANAR_KERNEL='+JSON.stringify(binary),entry.endsWith('study-worker.js')?'--format=iife':'--format=esm','--target=es2022','--legal-comments=inline'],
  {encoding:'utf8', maxBuffer:16*1024*1024});
const worker = Buffer.from(build('web/js/study-worker.js')).toString('base64');
// The single-file demo also works when opened without a web server.
const js=build('web/js/app.js')
  .replace(/images\/haptic-dial-[a-z]+\.jpg/g, path => 'data:image/jpeg;base64,' + readFileSync('web/' + path).toString('base64'))
  .replace(/new URL\(["']\.\.\/study-worker\.js["'],\s*import\.meta\.url\)/g,'studyUrl')
  .replace(/new Worker\(studyUrl,\s*\{\s*type: "module"\s*\}\)/g,'new Worker(studyUrl)');
if (!js.includes('new Worker(studyUrl') || /new URL\(.{0,40}study-worker/.test(js))
  throw new Error('Verify all worker URLs in the offline build.');
const script = 'const studyUrl=URL.createObjectURL(new Blob([Uint8Array.from(atob("'+worker+'"),c=>c.charCodeAt(0))],{type:"text/javascript"}));\n'+js;
const html=read('web/index.html')
  .replace(/<link rel="stylesheet" href="([^"]+)">/g,(_,href)=>'<style>'+read('web/'+href)+'</style>')
  .replace('__PLANAR_VERSION__','offline preview')
  .replace('<script type="module" src="js/app.js"></script>',()=>'<script type="module">'+script.replace(/<\\?\/script/gi,'<\\/script')+'</script>');
mkdirSync('dist',{recursive:true});
writeFileSync(resolve('dist/planar-studio-demo.html'),html);
