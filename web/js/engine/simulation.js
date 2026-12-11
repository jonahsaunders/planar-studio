// Offline handoffs. Only finite numeric model values enter executable files.
import { bounds, assertRoutable } from './artwork.js';

function number(x) {
  if (!Number.isFinite(x)) throw new Error('A solver input is missing or non-finite.');
  return Number(x.toPrecision(12));
}

export function fastHenry(c, r) {
  assertRoutable(r.art);
  if ((c.layers>1 && c.connection!=='series') || r.art.arcs.length || r.art.meta.kind!=='coil')
    throw new Error('Choose a single-layer or series inductor.');
  const nodes=new Map(), edges=[], neighbors=[];
  function node(x,y,layer) {
    const z = r.coil.layers[layer]?.z;
    const coords=[x,y,z].map(number);
    const key=coords.map(v=>v.toFixed(6)).join(',');
    if(!nodes.has(key)) {
      nodes.set(key,{id:nodes.size,coords});
      neighbors.push([]);
    }
    return nodes.get(key).id;
  }
  function connect(a,b,w,h,vertical=false) {
    if (a===b) return;
    edges.push(`E${edges.length+1} N${a+1} N${b+1} w=${number(w)} h=${number(h)}` +
      (vertical?' wx=1 wy=0 wz=0':''));
    neighbors[a].push(b); neighbors[b].push(a);
  }
  for(const t of r.art.tracks) {
    const chain=t.pts.map(([x,y])=>node(x,y,t.layerIndex));
    for(let i=1;i<chain.length;i++) connect(chain[i-1],chain[i],t.width,r.coil.layers[t.layerIndex]?.t ?? r.analysis.tCu);
  }
  for(const v of r.art.vias) {
    const side=Math.sqrt(Math.PI*v.drill*0.025);
    connect(node(v.x,v.y,v.from),node(v.x,v.y,v.to),side,side,true);
  }
  const ends=neighbors.flatMap((list,i)=>list.length===1?[i]:[]);
  const seen=new Set(), todo=ends.slice(0,1);
  while(todo.length) {
    const i=todo.pop();
    if(seen.has(i)) continue;
    seen.add(i); todo.push(...neighbors[i]);
  }
  if(ends.length!==2 || nodes.size!==seen.size || neighbors.some(n=>n.length>2))
    throw new Error('The generated centerlines do not form one continuous path.');
  const f=number(c.freq);
  if (f<=0 || !(r.analysis.rho>0)) throw new Error('Check frequency and resistivity.');
  return ['* Planar Studio series conductor, dimensions in mm', '.units mm',
    `.default sigma=${number(.001/r.analysis.rho)} nhinc=3 nwinc=3`,
    ...[...nodes.values()].map(({id,coords:[x,y,z]})=>`N${id+1} x=${x} y=${y} z=${z}`),
    ...edges, `.external N${ends[0]+1} N${ends[1]+1}`,
    `.freq fmin=${f} fmax=${f} ndec=1`,'.end',''].join('\n');
}

export function femmRings(c,r) {
  const count=r.coil.spiral.turnsUsed;
  if (c.layers!==1 || c.shape!=='circle' || c.obstacleEnabled || !Number.isInteger(count))
    throw new Error('FEMM requires a circular single-layer coil with whole turns.');
  const width=number(c.traceW), half=number(r.analysis.tCu/2), outer=number(c.dOuter/2);
  const radius=number(6*outer);
  const rows=['-- Axisymmetric DC approximation. Review the geometry, save as a new .fem, then analyze.',
    'newdocument(0)', 'mi_probdef(0,"millimeters","axi",1e-8,0,30)',
    'mi_getmaterial("Air")','mi_getmaterial("Copper")','mi_addcircprop("Series",1,1)',
    'mi_addboundprop("Far field",0,0,0,0,0,0,0,0,0)',
    `mi_drawrectangle(0,-${radius},${radius},${radius})`];
  for(const [x,y] of [[0,0],[radius,0],[outer,radius],[outer,-radius]]) {
    rows.push(`mi_selectsegment(${x},${y})`,'mi_setsegmentprop("Far field",0,1,0,0)','mi_clearselected()');
  }
  rows.push(`mi_addblocklabel(${outer},${outer})`,`mi_selectlabel(${outer},${outer})`,
    'mi_setblockprop("Air",1,0,"<None>",0,0,0)','mi_clearselected()');
  for(let i=0;i<count;i++) {
    const x=number(outer-(i+.5)*(width+number(c.traceS)));
    if (x<=width/2) throw new Error('A ring would intersect the symmetry axis.');
    rows.push(`mi_drawrectangle(${number(x-width/2)},-${half},${number(x+width/2)},${half})`,
      `mi_addblocklabel(${x},0)`,`mi_selectlabel(${x},0)`,
      `mi_setblockprop("Copper",0,${half},"Series",0,1,1)`,'mi_clearselected()');
  }
  return [...rows,'mi_zoomnatural()',''].join('\n');
}

export function patchDimensions(c,r) {
  if (c.family!=='patch') throw new Error('Choose the edge-fed rectangular patch.');
  const {W,L,feedW}=r.analysis;
  const g=r.art.pads.find(p=>p.role==='ground');
  const y=r.art.ports[0].y, b=bounds(r.art);
  const inputs=[c.freq,c.boardT,c.epsR,c.feedZ,W,L,feedW,y,g.w,g.y-g.h/2,g.y+g.h/2,b.x0,b.x1,b.y0,b.y1].map(number);
  return inputs;
}

export function patchPython(c,r) {
  const inputs=patchDimensions(c,r);
  return `"""Planar Studio edge-fed patch. Ideal copper and lossless uniform dielectric."""
import tempfile
from pathlib import Path
import numpy as np
from openEMS import openEMS
from CSXCAD import ContinuousStructure

f0, h, er, z0, w, length, fw, feed_y, gw, gy0, gy1, x0, x1, y0, y1 = ${JSON.stringify(inputs)}
directory = Path(tempfile.mkdtemp(prefix="planar-patch-"))
print("Simulation directory", directory)
sim = openEMS(NrTS=60000, EndCriteria=1e-5)
sim.SetGaussExcite(f0, f0*0.45)
sim.SetBoundaryCond(["MUR"]*6)
model = ContinuousStructure()
sim.SetCSX(model)
grid = model.GetGrid()
grid.SetDeltaUnit(0.001)
air = 299792458000.0/f0/3
grid.AddLine("x", [x0-air, x0, x1, x1+air])
grid.AddLine("y", [y0-air, y0, y1, y1+air])
grid.AddLine("z", [-air, h+air])
grid.AddLine("z", np.linspace(0, h, 6))
laminate = model.AddMaterial("laminate", epsilon=er)
laminate.AddBox(start=[x0,y0,0], stop=[x1,y1,h], priority=1)
top = model.AddMetal("patch")
# Straddle the exact mesh plane to survive single-precision coordinate rounding.
tol = min(h*1e-4, 1e-4)
top.AddBox(start=[-w/2,-length/2,h-tol], stop=[w/2,length/2,h+tol], priority=10)
top.AddBox(start=[-fw/2,feed_y,h-tol], stop=[fw/2,-length/2+fw/2,h+tol], priority=10)
ground = model.AddMetal("ground")
ground.AddBox(start=[-gw/2,gy0,0], stop=[gw/2,gy1,0], priority=10)
for conductor in (top, ground):
    sim.AddEdges2Grid(dirs="xy", properties=conductor)
grid.AddLine("x", np.linspace(-fw/2,fw/2,5))
port = sim.AddLumpedPort(1,z0,[-fw/2,feed_y,0],[fw/2,feed_y,h],"z",1.0,priority=5,edges2grid="xy")
grid.SmoothMeshLines("all", air*3/(1.45*25*np.sqrt(er)), 1.35)
model.Write2XML(str(directory/"patch.xml"))
sim.Run(str(directory))
frequency = np.linspace(0.65*f0,1.35*f0,401)
port.CalcPort(str(directory),frequency)
reflection = port.uf_ref / port.uf_inc
np.savetxt(directory/"s11.csv",np.column_stack((frequency,20*np.log10(np.maximum(np.abs(reflection),1e-15)))),
           delimiter=",",header="Frequency (Hz),S11 (dB)",comments="")
`;
}

export function simulationPackage(kind,c,r) {
  const files={};
  if(kind==='inductor') {
    files['winding.inp']=fastHenry(c,r);
    files['README.txt']='Run fasthenry winding.inp in a fresh folder. Inspect Zc.mat at the design frequency. '
      +'Series centerlines use the model layer positions. Via cross sections use equal-area squares for 25 um plating. '
      +'Pads, unused barrel stubs, ground planes and capacitive coupling are omitted. Check filament convergence.\n';
    if(c.layers===1 && c.shape==='circle' && !c.obstacleEnabled && Number.isInteger(r.coil.spiral.turnsUsed)) {
      files['rings.lua']=femmRings(c,r);
      files['README.txt']+='Open rings.lua in FEMM. Save the new document and analyze at 1 A DC. '
        +'Compare flux linkage per ampere. The axisymmetric rings approximate the spiral and omit terminal leads. Check mesh and outer boundary convergence.\n';
    }
  } else if(kind==='antenna') {
    files['patch.py']=patchPython(c,r);
    files['README.txt']='Run python patch.py with openEMS, CSXCAD and NumPy installed. The printed temporary folder receives patch.xml and s11.csv. '
      +'The port terminates a rectangular feed at its centerline endpoint. This idealized launch excludes the rounded cap, connectors, mask and dissipative loss. '
      +'Check port definition, mesh, boundary distance and convergence before relying on the S11 curve.\n';
  } else throw new Error('Unsupported simulation geometry.');
  return files;
}
