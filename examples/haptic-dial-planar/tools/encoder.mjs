import {instruments} from '../../../web/js/ws/instruments.js';
import {designFile} from '../../../web/js/engine/design-file.js';
import {writeFileSync} from 'node:fs';
const workspace=instruments.position;
const config={...workspace.defaults(),motion:'annular'};
const r=workspace.compute(config,{});
const file=designFile('position','Haptic Dial C encoder',config,{},'2.0.2',
  'Six-turn exciter and two one-cycle differential pickups.',workspace.spec(config,r));
writeFileSync('Encoder.planar.json',JSON.stringify(file,null,2)+'\n');
const tracks=r.art.tracks.map(({net,width,layer,pts})=>[net,width,layer,pts.map(([x,y])=>[x,-y])]);
const vias=r.art.vias.map(({net,x,y})=>[net,0,'via',[x,-y]]);
writeFileSync('build/coils.json',JSON.stringify([...tracks,...vias]));
