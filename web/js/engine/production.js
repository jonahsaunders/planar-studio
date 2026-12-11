import {artwork,boundsCopper,copperArea,copperLength,rect,track,pad,via} from './artwork.js';
import {geometry} from './scene.js';
import {RHO_CU20,OZ_MM} from './coil.js';
import {parseBoard,checkPlacement,placementClearance,sexpr} from './boardcheck.js';
import {placementArtwork} from './transformer-handoff.js';
import {fabricationFindings} from './fabrication.js';

export function usage(c,r,board){
  const g=geometry(c,r,board),areas=copperArea(g);
  const volume=g.layers.reduce((s,l)=>s+(areas.get(l.name)||0)*l.t,0);
  return {width:g.bounds.w,height:g.bounds.h,volume,mass:volume*.00896,layers:g.layers,
    length:copperLength(g),holes:g.vias.length+g.pads.filter(p=>p.drill).length,
    findings:fabricationFindings(r.art,c.fabricationProfile)};
}

export function coupon(c) {
  const w=Math.max(.1,c.traceW||c.minTrace||.25),gap=Math.max(c.traceS||c.clearance||.25,c.fabricationProfile?.minGap||0);
  const drill=c.viaDrill||.3,diameter=Math.max(c.viaPad||.65,drill+.3);
  const h=Math.max(3,w+1,diameter),pitch=h+gap,a=artwork({name:'Process coupon',kind:'coupon'});
  const x=Math.max(30,h+15);
  for(let i=0;i<3;i++){
    const y=pitch*(i-1),net='STRIP_'+(i+1);
    a.tracks.push(track('F.Cu',w,[[-x,y],[x,y]],{net}));
    for(const side of [-1,1])a.pads.push(pad(side*x,y,{w:h,h,shape:'rect',net,number:String(2*i+(side===1?2:1))}));
  }
  const y=-2*pitch,net='VIA_CHAIN';
  for(const side of [-1,1]){
    a.vias.push(via(side*15,y,{net,from:0,to:1,diameter,drill}));
    a.pads.push(pad(side*x,y,{w:h,net,number:side<0?'7':'8'}));
    a.tracks.push(track('F.Cu',w,[[side*x,y],[side*15,y]],{net}));
  }
  a.tracks.push(track('B.Cu',w,[[-15,y],[15,y]],{net}));
  a.outline.push({layer:'Edge.Cuts',pts:rect(-x-h,-3*pitch,x+h,2*pitch)});
  return {art:a,manifest:{nominalWidthMm:w,copperOz:c.copperOz||1,traceLengthMM:x*2,
    idealTraceOhm20C:RHO_CU20*x*2000/(w*(c.copperOz||1)*OZ_MM),
    procedure:'Record finished width, thickness, lot, temperature and fixture. Measure four-wire resistance for 1–2, 3–4 and 5–6. Compare with 7–8 including two vias. Account for pad spreading and bottom foil.'}};
}

export function symbols(text) {
  return sexpr(text,'kicad_sch').filter(q=>q[0]==='symbol').map(q=>{
    const property=name=>q.find(p=>p[0]==='property'&&p[1]===name)?.[2];
    return {reference:property('Reference'),value:property('Value'),footprint:property('Footprint'),
      uuid:q.find(p=>p[0]==='uuid')?.[1],library:q.find(p=>p[0]==='lib_id')?.[1]};
  }).filter(v=>v.reference&&v.uuid&&!v.reference.startsWith('#'));
}
export function boardSummary(board,c){
  const nets=new Map(),components=new Set();
  for(const item of board.copper){
    if(item.owner)components.add(item.owner);
    if(!item.pts||!['segment','arc'].includes(item.kind)||!(item.width>0))continue;
    const key=(item.net||'Unassigned')+' · '+item.layer;
    const record=nets.get(key)||{name:key,mm:0,ohm:0};
    for(let i=1;i<item.pts.length;i++){
      const [x,y]=item.pts[i],p=item.pts[i-1],length=Math.hypot(x-p[0],y-p[1]);
      record.mm+=length;
      record.ohm+=RHO_CU20*length*1000/(item.width*(c.copperOz||1)*OZ_MM);
    }
    nets.set(key,record);
  }
  return {nets:[...nets.values()].sort((a,b)=>b.mm-a.mm),components:components.size,holes:board.holes.length,
    keepouts:board.keepouts.length,zones:board.copper.filter(p=>p.polygon).length,warnings:board.warnings};
}
export function inspectBoard(text,c,art,excluded,progress = (_update) =>{}){
  const board=parseBoard(text,excluded),summary=boardSummary(board,c),options=[];
  if(!board.loops.length)return {summary,options};
  const extent=boundsCopper({...artwork(),tracks:board.edges.map(pts=>track('Edge.Cuts',0,pts))});
  const clearance=placementClearance(c);
  for(const rotation of [0,90]){
    const rotated=placementArtwork({...c,placementRotation:rotation},art),b=boundsCopper(rotated);
    const dx=extent.w-b.w-2*(clearance+.1),dy=extent.h-b.h-2*(clearance+.1);
    if(dx<0||dy<0)continue;
    for(const i of [1,0,2])for(const j of [1,0,2]){
      const origin=[extent.cx-b.cx+(i-1)*dx/2,-extent.cy+b.cy+(j-1)*dy/2];
      const found=checkPlacement(rotated,board,{origin,clearance,allFindings:true});
      options.push({origin,rotation,count:found.total,ids:[...new Set(found.findings.map(v=>v.id).filter(Boolean))].slice(0,100)});
      progress({done:options.length,total:18});
    }
  }
  return {summary,options:options.sort((a,b)=>a.count-b.count)};
}

// The document contains only ASCII. Stream lengths and xref offsets are byte exact.
export function reportPDF(name,revision,c,r,board,rows){
  const g=geometry(c,r,board),b=g.bounds,m=usage(c,r,board);
  const clean=s=>String(s).replaceAll('µ','u').replaceAll('Ω','ohm').replaceAll('°',' deg').replaceAll('×','x').replaceAll('−','-').replace(/[^ -~]/g,' ').replace(/[()\\]/g,'\\$&');
  const label=(x,y,s,size=10)=>'0.09 0.15 0.23 rg BT /F '+size+' Tf '+x+' '+y+' Td ('+clean(s)+') Tj ET\n';
  const fixed=x=>Number(x.toFixed(3));
  const scale=Math.min(475/(b.w+1),410/(b.h+1)),X=x=>fixed(298+(x-b.cx)*scale),Y=y=>fixed(480+(y-b.cy)*scale);
  const title=label(40,796,'PLANAR STUDIO     /     ENGINEERING REVIEW     /     '+revision)+label(40,755,name.slice(0,48),18);
  let content=title+'1 J 1 j\n';
  const line=(pts,width,color)=>{
    content+=color+' RG '+Math.max(.2,fixed(width*scale))+' w\n';
    pts.forEach(([x,y],i)=>{content+=X(x)+' '+Y(y)+(i?' l\n':' m\n');});content+='S\n';
  };
  for(const q of g.tracks)line(q.pts,q.width,q.name==='F.Cu'?'.77 .31 .08':'.12 .36 .64');
  for(const p of g.pads){
    if(p.role==='ground')continue;
    content+='.64 .36 .13 rg '+X(p.x-p.w/2)+' '+Y(p.y-p.h/2)+' '+fixed(p.w*scale)+' '+fixed(p.h*scale)+' re f\n';
  }
  for(const v of g.vias)line([[v.x,v.y],[v.x,v.y]],v.diameter,'.14 .2 .27');
  const x0=X(b.x0),x1=X(b.x1),y0=Y(b.y0),y1=Y(b.y1);
  content+='.24 .36 .49 RG 0.7 w '+x0+' 244 m '+x1+' 244 l S 36 '+y0+' m 36 '+y1+' l S\n';
  for(const x of [x0,x1])content+=x+' 239 m '+x+' 249 l S\n';
  for(const y of [y0,y1])content+='31 '+y+' m 41 '+y+' l S\n';
  content+=label(266,222,fixed(b.w)+' mm')+label(40,715,'Height '+fixed(b.h)+' mm     /     Combined copper layers     /     Drawing scale varies');
  content+=label(40,178,'Board thickness '+g.thickness+' mm      |      '+m.holes+' drills      |      '+fixed(m.length)+' mm routed length',11);
  content+=label(40,155,'Estimated copper mass '+fixed(m.mass)+' g. Projected shapes can overlap. Barrel plating excluded.');
  content+=label(40,132,'Front copper in orange, other layers in blue. Ground fills omitted. Pads shown by their bounds.');
  content+=label(40,76,'Reference drawing. Verify exported board layers, drill sizes, rules and connectivity before fabrication.');
  const pages=[content];
  const lines=[...g.layers.map(l=>l.name+'    z '+fixed(l.z)+' mm    foil '+fixed(l.t*1000)+' um'),
    ...m.findings.map(t=>'Review   '+t),...rows].flatMap(s=>String(s).match(/.{1,79}/g)||[]);
  for(let i=0;i<lines.length;i+=39)pages.push(title+lines.slice(i,i+39).map((s,j)=>label(40,715-16*j,s)).join(''));
  const objects=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Count '+pages.length+' /Kids ['+pages.map((p,i)=>(4+2*i)+' 0 R').join(' ')+'] >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'];
  pages.forEach((stream,i)=>objects.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F 3 0 R >> >> /Contents '+(5+i*2)+' 0 R >>',
    '<< /Length '+stream.length+' >>\nstream\n'+stream+'endstream'));
  let pdf='%PDF-1.4\n',xref='xref\n0 '+(objects.length+1)+'\n0000000000 65535 f \n';
  objects.forEach((obj,i)=>{xref+=String(pdf.length).padStart(10,'0')+' 00000 n \n';pdf+=(i+1)+' 0 obj\n'+obj+'\nendobj\n';});
  return pdf+xref+'trailer\n<< /Size '+(objects.length+1)+' /Root 1 0 R >>\nstartxref\n'+pdf.length+'\n%%EOF\n';
}
