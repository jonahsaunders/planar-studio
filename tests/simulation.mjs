import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import * as coil from '../web/js/ws/inductor.js';
import * as antenna from '../web/js/ws/antenna.js';
import { simulationPackage } from '../web/js/engine/simulation.js';
for(const layers of [1,2,4,6]){
  const cfg={...coil.defaults(),layers};
  const files=simulationPackage('inductor',cfg,coil.compute(cfg,{}));
  const inp=files['winding.inp'];
  assert.equal(inp.match(/^N/gm).length,inp.match(/^E/gm).length+1);
  assert.match(inp,/\.external N\d+ N\d+/);
  assert.ok(!/NaN|Infinity|undefined/.test(inp));
  if (layers===1) assert.equal(files['rings.lua'].match(/mi_setblockprop\("Copper"/g).length,cfg.turns);
  else assert.equal(files['rings.lua'],undefined);
}
const cfg=antenna.defaults();
const py=simulationPackage('antenna',cfg,antenna.compute(cfg,{}))['patch.py'];
const check=spawnSync(process.env.PYTHON || (process.platform==='win32'?'python':'python3'),
  ['-c','import sys,ast;ast.parse(sys.stdin.read())'],{input:py,encoding:'utf8'});
assert.equal(check.status,0,check.stderr);
assert.match(py,/AddLumpedPort/);
assert.throws(()=>simulationPackage('antenna',{family:'nfc'},{}),/edge-fed/);
console.log('FastHenry topology, FEMM ring count and openEMS Python syntax passed.');
