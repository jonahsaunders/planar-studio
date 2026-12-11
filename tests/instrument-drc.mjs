import {coupon} from '../web/js/engine/production.js';
import {instruments} from '../web/js/ws/instruments.js';
import {exportKicadPcb} from '../web/js/engine/exporters.js';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const work=mkdtempSync(join(tmpdir(),'planar-instruments-'));
function check(id,art){
  const pcb=join(work,id+'.kicad_pcb'),report=pcb+'.rpt';
  writeFileSync(pcb,exportKicadPcb(art));
  console.log('Checking',id);
  try{execFileSync('kicad-cli',['pcb','drc','--severity-error','--exit-code-violations','--output',report,pcb],{stdio:'inherit'});}
  catch(e){console.error(readFileSync(report,'utf8').slice(0,2000));throw e;}
}
check('coupon',coupon({}).art);
for(const [id,w] of Object.entries(instruments)){
  const c=w.defaults();
  check(id,w.compute(c).art);
  if(id==='current')check('split',w.compute({...c,pickup:'differential'}).art);
  if(id==='position')check('linear',w.compute({...c,motion:'linear'}).art);
  if(id==='transmission')for(const line of ['cpw','pair','stripline'])check(line,w.compute({...c,line}).art);
}
