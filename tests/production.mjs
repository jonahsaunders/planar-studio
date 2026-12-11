import assert from 'node:assert/strict';
import {coupon,usage,inspectBoard,reportPDF,symbols} from '../web/js/engine/production.js';
import {gerber} from '../web/js/engine/gerber.js';
import {exportKicadPcb} from '../web/js/engine/exporters.js';

const c={traceW:.25,traceS:.2,copperOz:1,boardT:1.6};
const sample=coupon(c),{art,manifest}=sample;
assert.equal(art.vias.length,2);
assert.equal(art.pads.length,8);
assert.ok(manifest.idealTraceOhm20C>.1&&manifest.idealTraceOhm20C<.13);
assert.ok(usage(c,sample).mass>0);
assert.match(exportKicadPcb(art),/VIA_CHAIN/);
const sheet=reportPDF('µH (A)','example',c,sample,null,['Copper Ω','Etch +0.1']);
assert.equal(+sheet.match(/startxref\n(\d+)/)[1],sheet.indexOf('xref'));
assert.equal(Buffer.byteLength(sheet),sheet.length);
for(const [i,entry] of Array.from(sheet.matchAll(/(\d{10}) 00000 n/g)).entries())
  assert.ok(sheet.slice(+entry[1]).startsWith((i+1)+' 0 obj'));
const layer='%FSLAX46Y46*%\n%MOMM*%\n%ADD10C,0.20*%\nD10*X0Y0D02*X1000000Y2000000D01*M02*';
assert.deepEqual(gerber(layer).b,{x0:-.1,y0:-.1,x1:1.1,y1:2.1});
assert.throws(()=>gerber(layer.replace('D10*','G91*')));
assert.throws(()=>gerber(layer.replace('M02*','')));
assert.equal(symbols('(kicad_sch (lib_symbols (symbol "Lib"))(symbol (lib_id "Device:L") (uuid "456") (property "Reference" "L9")))')[0].reference,'L9');
const {options,summary}=inspectBoard('(kicad_pcb (layers (0 "F.Cu" signal) (31 "B.Cu" signal)) (gr_rect (start 0 0) (end 100 100) (layer "Edge.Cuts")) (segment (start 1 50) (end 99 50) (width 1) (layer "F.Cu") (net 1)))',c,art,[]);
assert.equal(summary.nets[0].mm,98);
assert.equal(options.length,18);
assert.equal(options[0].count,0);
assert.ok(options.at(-1).count>0);
console.log('Copper usage, coupon, vector report, Gerber, schematic and placement review passed.');

import {restore,snapshot} from '../web/js/engine/revisions.js';
const initial={...c,studio:{revisions:[{name:'older'}],results:[{id:1}],goal:{target:10}}};
const first=snapshot('v1',initial,null);
assert.equal(first.config.studio.revisions,undefined);
assert.equal(first.config.studio.results,undefined);
const next=restore(first,{...initial,viaDrill:1.2,traceW:.1});
assert.equal(next.traceW,c.traceW);
assert.equal(next.viaDrill,undefined);
assert.equal(next.studio.results.length,1);

import {boardObstacleSource,boardObstaclePatch} from '../web/js/engine/board-obstacles.js';
const routed=boardObstacleSource('(kicad_pcb (gr_rect (start 0 0)(end 100 100)(layer "Edge.Cuts")) (segment (start 35 45)(end 50 45)(width 1)(layer "F.Cu")) (via (at 50 45)(size 2)(drill .7)(layers "F.Cu" "B.Cu")))', 'in.kicad_pcb',[],true);
const reserved=boardObstaclePatch(routed,0,true,[0,1]).obstacleBoard.keepouts;
assert.equal(reserved.length,2);
assert.deepEqual(reserved[0].polygon[0],[-15.5,4.5]);
assert.deepEqual(reserved[1].polygon[2],[1,6]);
