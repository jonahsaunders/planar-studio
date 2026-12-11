import {inspector,section,heading,hint,row,el,num,specTable} from './inspector.js';
import {usage,coupon,reportPDF,symbols} from '../engine/production.js';
import {geometry} from '../engine/scene.js';
import {boardObstaclePatch,boardObstacleSource} from '../engine/board-obstacles.js';
import {gerber,plotLayer} from '../engine/gerber.js';
import {stamp} from '../engine/analysis-results.js';
import {designFile} from '../engine/design-file.js';
import {exportKicadPcb,exportSvg} from '../engine/exporters.js';
import {zipTextFiles} from '../engine/zip-text.js';
import {call,api,STANDALONE,saveFile,saveBytes,state} from '../bridge.js';
import {requirementStatus} from '../engine/guided.js';
import {CORE_CATALOG,corePresetPatch} from '../engine/transformer-cores.js';
import {CORE_MATERIALS} from '../engine/transformer.js';
import {fabricationTemplates,supplierProfiles,fabricationPatch} from '../engine/fabrication.js';

const detail=(name,...kids)=>el('details',{class:'review-group'},el('summary',{text:name}),section(...kids));
function file(label,accept,fn){
  const input=el('input',{type:'file',accept,'aria-label':label});
  const message=el('span',{role:'status',class:'hint'});
  input.onchange=async()=>{
    const f=input.files?.[0];if(!f)return;
    try{message.textContent='';await fn(await f.text(),f.name);}catch(e){message.textContent=e.message;}
  };
  return el('label',{class:'tools-field'},label,input,message);
}
export function manufacturing(host){
  const {body,act,status,close,cleanups}=inspector(host,'Manufacturing review');
  const {c,r,board,kind,name,ws}=host,revision=stamp(c,board),m=usage(c,r,board);
  let worker,drc,ticket=0;
  cleanups.push(()=>{ticket++;worker?.terminate();});
  const pcb=()=>exportKicadPcb(r.art,{tolerance:c.tolerance,boardThickness:c.boardT});
  const design=()=>designFile(kind,name,c,board,state.version,ws.status(c,r).summary,ws.spec(c,r));
  const notes=()=>[...ws.spec(c,r).flatMap(s=>s?.rows?[s.title,...s.rows.filter(Boolean).map(([a,b])=>a+'     '+b)]:[]),
    ...ws.notes(c,r).map(q=>q.text),...requirementStatus(kind,c,r).map(([ok,t])=>(ok?'Met   ':'Check   ')+t),
    'Process   '+(c.fabricationProfile?.name||'Unspecified'),
    ...(c.fabricationProfile?.source?[c.fabricationProfile.scope,c.fabricationProfile.source]:[]),
    'DRC   '+(drc?drc.errors+' errors of '+drc.total+' findings on standalone copy':'Pending'),
    'Schematic   '+(c.studio?.symbol?.reference||'Unlinked'),
    ...(c.studio?.results||[]).map(q=>q.solver+'     '+q.revision+'     '+q.date)];
  const pdf=()=>reportPDF(name,revision,c,r,board,notes());
  const exported=out=>{status.textContent=out.local?'Downloaded.':'Saved '+out.path;};
  const save=async(n,v,mime='application/json')=>exported(await saveFile(name+n,v,mime));
  const zip=async(n,files)=>exported(await saveBytes(name+n,zipTextFiles(files)));
  const findings=section();
  body.append(heading(name+' · '+revision),specTable([
    ['Copper envelope',num(m.width,2)+' × '+num(m.height,2)+' mm'],['Trace length',num(m.length,2)+' mm'],
    ['Copper estimate',num(m.volume,2)+' mm³ · '+num(m.mass,3)+' g'],['Holes',String(m.holes)],
    ['Fabrication',c.fabricationProfile?.name||'No active profile'],['Schematic',c.studio?.symbol?.reference||'Unlinked']]),
    hint('Copper volume sums track and pad areas, including overlaps. Drilling and plated barrels are omitted. Confirm process tolerances with your fabricator.'),
    ...m.findings.map(hint),
    row(act('Run KiCad DRC',async()=>{
      if(STANDALONE)throw Error('Launch the plugin to run the installed KiCad checker.');
      findings.replaceChildren(hint('Checking temporary board…'));
      try{
        drc=await call('board.generatedDRC',{text:pcb()},{timeout:65000});
        findings.replaceChildren(heading(drc.errors+' errors · '+drc.total+' findings'),hint('Standalone copy with default rules. Check the live destination separately.'),
          ...drc.items.map(q=>hint(q.severity+' · '+q.type+' · '+q.description)));
      }catch(e){findings.replaceChildren(hint(e.message));}
    },true),act('Review live placement',()=>{if(!state.hasBoard)throw Error('Connect to PCB Editor first.');close();host.place();}),
    act('Board checks',()=>{close();host.tools('board');})),findings);
  const exports=detail('Reports, drawings and coupons',
    row(act('Engineering PDF',()=>save('.pdf',pdf(),'application/pdf')),
      act('Build package',()=>zip('-review.zip',{
        'design.planar.json':JSON.stringify(design(),null,2),'drawing.svg':exportSvg(r.art,{name,tolerance:c.tolerance}),
        'report.pdf':pdf(),'design.kicad_pcb':pcb(),'geometry.json':JSON.stringify(geometry(c,r,board)),
        'review.json':JSON.stringify({revision,usage:m,drc:drc||null,targets:requirementStatus(kind,c,r)},null,2)})),
      act('Measurement coupon',()=>{
        const q=coupon(c);
        return zip('-coupon.zip',{'coupon.kicad_pcb':exportKicadPcb(q.art,{boardThickness:c.boardT}),
          'measurement.json':JSON.stringify(q.manifest,null,2)});
      })),
    hint('The separate coupon contains three reference traces and a two-via chain. Review and run DRC before use.'));
  exports.open=true;body.append(exports);
  const library=section(),search=el('input',{type:'search',class:'textin',placeholder:'Search stacks, materials and cores','aria-label':'Find fabrication or core'});
  /** @typedef {[string,()=>object,string,boolean,string?]} LibraryItem */
  /** @type {LibraryItem[]} */
  const catalog=[
    ...[...fabricationTemplates,...supplierProfiles].map(profile=>/** @type {LibraryItem} */([profile.name,()=>fabricationPatch(c,kind,profile),'source' in profile?profile.source:'Illustrative physical stack',false,'scope' in profile?String(profile.scope):undefined])),
    ...Object.entries(CORE_CATALOG).map(([id,k])=>/** @type {LibraryItem} */([k.name,()=>({...corePresetPatch(id),family:'ferrite'}),k.source,true])),
    ...Object.entries(CORE_MATERIALS).filter(([,v])=>v.muR).map(([id,k])=>/** @type {LibraryItem} */([k.name,()=>({coreMaterial:id,coreMuR:k.muR,corePreset:'custom'}),'Nominal initial permeability',true])),
  ];
  const render=()=>{
    library.replaceChildren();
    for(const [label,patch,source,transformer,scope] of catalog.filter(([a])=>a.toLowerCase().includes(search.value.toLowerCase()))){
      const select=act(label,()=>{const p=patch();close();host.apply(p);});
      if(transformer&&kind!=='transformer'){select.disabled=true;select.title='Apply in Transformer';}
      library.append(row(select,/^https:\/\//.test(source)?el('a',{href:source,target:'_blank',rel:'noopener noreferrer',text:'Supplier capabilities'}):hint(source),scope?hint(scope):null));
    }
  };
  render();search.oninput=render;
  body.append(detail('Process and material library',search,hint('Core presets apply in Transformer. Supplier line and space limits use an illustrative stack. Check the ordered service, foil, mask and annular rings.'),library));

  const report=section();
  function inspect(text,filename,snapshot){
    const excluded=snapshot?.excludedIds||[];
    worker?.terminate();const token=++ticket;
    report.replaceChildren(hint('Reading '+filename+'…'));
    worker=new Worker(new URL('../study-worker.js',import.meta.url),{type:'module'});
    const active=worker;
    worker.onerror=()=>report.replaceChildren(hint('Board analysis failed.'));
    worker.onmessage=({data})=>{
      if(token!==ticket)return;
      if(data.progress){report.replaceChildren(hint('Checking origin '+data.progress.done+' / '+data.progress.total));return;}
      active.terminate();
      if(data.error){report.replaceChildren(hint(data.error));return;}
      const {summary:s,options}=data.result;
      report.replaceChildren(heading(filename),hint(s.components+' footprints with pads · '+s.holes+' holes · '+s.zones+' copper fills · '+s.keepouts+' keepouts'),
        ...s.warnings.map(hint),detail('Routed copper by net',hint('Sum of individual track resistances at 20 °C using design copper weight. Excludes vias, branching and planes.'),
          specTable(s.nets.slice(0,150).map(q=>[q.name,num(q.mm,2)+' mm · '+num(1000*q.ohm,3)+' mΩ']))));
      if(kind==='inductor')report.append(hint('Routing reserves pad bounds, vias, routed tracks, drills, cutouts and keepouts across layers. Inspect zone fills and component bodies separately.'),act('Route around board obstacles',()=>{
        const src=boardObstacleSource(text,filename,excluded,true);
        if(src.islands.length!==1)throw Error('Choose the board island in Design around obstacles.');
        const patch=boardObstaclePatch(src,0,true,src.keepouts.map((_,i)=>i));
        const test=ws.compute({...c,...patch},{board});
        if(test.art.meta.routingError)throw Error(test.art.meta.routingError);
        close();host.apply(patch);
      }));
      report.append(heading('Alternative placement origins'),hint('Checks 0° and 90° against supported geometry. Confirm destination nets, outline, layers and KiCad rules before placement.'));
      if(!options.length)report.append(hint('No candidate fits the outline or the outline is open.'));
      for(const o of options.slice(0,6)){
        const actions=row(act(o.origin.map(n=>num(n,2)).join(', ')+' mm · '+o.rotation+'° · '+o.count+' findings',()=>{
          close();host.apply({placementOrigin:o.origin,placementRotation:o.rotation});
        }));
        if(snapshot&&o.ids.length)actions.append(act('Select conflicts',async()=>{
          const result=await call('board.highlight',{designId:host.id,revision:snapshot.revision,ids:o.ids});
          status.textContent=result.selected+' selectable tracks, vias or footprints highlighted in KiCad.';
        }));
        report.append(actions);
      }
    };
    worker.postMessage({task:'inspectBoard',args:{text,excluded,art:r.art,cfg:c}});
  }
  body.append(detail('Board copper and placement',row(act('Read open board',async()=>{
    const source=await api.snapshot(host.id);inspect(source.text,source.name||'Open board',source);
  }),act('Cancel analysis',()=>{ticket++;worker?.terminate();report.replaceChildren();})),
  file('Import board','.kicad_pcb',inspect),report));

  const layer=section();
  body.append(detail('Inspect a Gerber layer',hint('Single-layer RS-274X preview with standard apertures. Verify complex features and drill registration in a CAM viewer.'),
    file('Select layer','.gbr,.gtl,.gbl,.gm1,.gko,.gts,.gbs',text=>{
      layer.replaceChildren();
      const parsed=gerber(text),canvas=el('canvas',{width:1000,height:540,role:'img','aria-label':'Gerber layer'});
      plotLayer(canvas,parsed);
      layer.append(hint(parsed.items.length+' objects · '+parsed.tools+' apertures · '+num(parsed.b.x1-parsed.b.x0,2)+' × '+num(parsed.b.y1-parsed.b.y0,2)+' mm'),canvas);
    }),layer));
  const links=section();
  body.append(detail('Schematic and project handoff',
    hint('Link a symbol on one sheet by its UUID. This records its reference in the design and report. It leaves schematic wiring and net assignments unchanged.'),
    file('Open schematic','.kicad_sch',(text,name)=>{
      const entries=symbols(text);
      links.replaceChildren();
      if(!entries.length)throw Error('No placed symbols on this sheet.');
      const list=el('select',{'aria-label':'Symbol reference'},entries.map((v,i)=>el('option',{value:i,text:v.reference+' · '+(v.value||'')})));
      links.append(row(list,act('Link symbol',()=>{close();host.update({symbol:{sheet:name,...entries[+list.value]}});})));
    }),links,
    row(act('Export linked project',async()=>{
      const snapshot=state.hasBoard?await api.snapshot(host.id):null;
      const placement=snapshot?.previousPlacement;
      if(placement&&placement.editState!=='unchanged')throw Error('Reconcile board edits before sharing the placement.');
      await save('.project.planar.json',JSON.stringify({...design(),placement:placement&&{
        designId:host.id,ids:placement.ids,meta:placement.meta}},null,2));
    })),
    hint('On another computer open the same PCB and restore the association below. Item IDs and the full placement fingerprint must match. No copper is edited.'),
    file('Recover board association','.json',async text=>{
      const {placement}=JSON.parse(text);
      if(!placement?.meta?.designConfig)throw Error('This file has no placed revision. Use Import in Designs.');
      if(!window.confirm('Associate '+placement.ids.length+' matching items on the current board with this design?'))return;
      const response=await call('board.bind',{placement});
      status.textContent=response.count+' items linked. Select one and use Edit KiCad selection.';
    })));
}
