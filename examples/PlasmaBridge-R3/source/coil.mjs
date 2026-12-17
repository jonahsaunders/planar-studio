// Load the actual Planar Studio inductor workspace engine from the repository checkout.
import {existsSync, mkdirSync, writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
const path=process.argv[2]||'./engine';
const {buildCoil,analyse,polyLength,OZ_MM}=await import(pathToFileURL(resolve(path,'coil.js')));
const {buildArtwork}=await import(pathToFileURL(resolve(path,'coilgeom.js')));
const root=process.argv[3]||'../PlasmaBridge-R3/L1';
mkdirSync(root,{recursive:true});
const cfg={shape:'racetrack',turns:2,dOuter:41.6,dInner:26,traceW:2.64,traceS:.39,aspect:33.7/41.6,cornerR:6.8,
  layers:2,connection:'series',ppt:128,sides:6,fillet:1.2,boardT:1,epsR:4.4,copperOz:4.5,
  viaDrill:0.9,viaPad:1.8,padSize:2.6,padDrill:0,freq:130000,current:4,tempC:20,cExtra:0,
  arrayEnabled:false,tolerance:0.004,obstacleEnabled:false,_schemaVersion:2};
const coil=buildCoil(cfg);
if (coil.routingError || coil.layers.length!==2||coil.vias.length!==1) throw Error('Unexpected spiral topology');
const raw=analyse(cfg,coil);
// The stack uses face contacts in register. Replace the two fanout leads only.
const pad=[23,0];
coil.leads=[{layer:0,pts:[coil.layers[0].pts[0],pad],terminal:0},
            {layer:1,pts:[coil.layers[1].pts.at(-1),pad],terminal:1}];
coil.terminals=[pad,pad];coil.leadLen=coil.leads.reduce((s,l)=>s+polyLength(l.pts,false),0);
coil.lenTotal=2*coil.lenPerLayer+coil.linkLen+coil.leadLen;
const art=buildArtwork(cfg,coil);
const r=analyse(cfg,coil);
const design={tool:'planar-studio',kind:'inductor',name:'PlasmaBridge R3 L1 • one winding slice before terminal adaptation',schemaVersion:2,config:cfg};
function save(name,obj){writeFileSync(join(root,name),JSON.stringify(obj,null,2)+'\n')}
save('L1.planar.json',design);
const toxy=([x,y])=>[+(-y).toFixed(5),+x.toFixed(5)];
const paths=coil.layers.map((l,i)=>[...(i?[]:[pad]),...l.pts,...(i?[pad]:[])].map(toxy));
const screening={engine:'Planar Studio buildCoil + buildArtwork + analyse',description:'Air-core model of one two-sided slice. The face contacts replace the default terminal fans. Use the saved PCB for production geometry.',
    pitch_mm:coil.pitch,oz_mm:OZ_MM,foil_mm:r.tCu,turns_per_face:r.turns,slice_length_mm:coil.lenTotal,
    slice_Rdc_20_ohm:r.Rdc,air_core_H:r.L,air_core_Rac_ohm:r.Rac,original_untailored_H:raw.L,via_R_ohm:r.viaR,
    track_count:art.tracks.length,pad_count:art.pads.length,via_count:art.vias.length};
save('engine-report.json',screening);save('paths.json',{paths,via:toxy([coil.vias[0].x,coil.vias[0].y]),pad:toxy(pad)});
console.log(screening);
