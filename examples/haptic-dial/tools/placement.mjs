// Match the KiCad raytrace and both SVG exports at the same scale and orientation.
import {execFileSync as run} from 'node:child_process';
import {readFileSync,writeFileSync} from 'node:fs';
const board='stator/Stator.kicad_pcb';
const bg='#101d2d',panel='#172b40',gold='#ffcf83',front='#67e6d2',back='#7cbcff';
function copper(layer,ink,y){
  const out='build/'+layer+'.svg';
  run('kicad-cli',['pcb','export','svg','--mode-single','--layers',layer+'.Cu,Edge.Cuts',
     '--page-size-mode','2','--exclude-drawing-sheet','-o',out,board]);
  const file=readFileSync(out,'utf8');
  const color=layer==='F'?'#C83434':'#4D7FC4';
  if(!file.includes(color))throw new Error('Check KiCad SVG colours before plotting');
  const body=file.slice(file.indexOf('<g '),file.lastIndexOf('</svg>'))
    .replaceAll('#FFFFFF',bg).replaceAll('#000000',bg).replaceAll('#D0D2CD','#527189')
    .replaceAll('fill:'+color,'fill:'+gold).replaceAll('stroke:'+color,'stroke:'+ink);
  // The crop starts 42 mm forward of the shaft. The bottom edge is 67 mm forward.
  return '<g transform="translate(4 '+y+')"><clipPath id="crop'+layer+'"><rect width="96.1" height="25.1"/></clipPath>'+
    '<g clip-path="url(#crop'+layer+')"><path d="M0 0 H96 V20 A5 5 0 0 1 91 25 H5 A5 5 0 0 1 0 20Z" fill="'+panel+'"/>'+
    '<g transform="translate(0 -90)">'+body+'</g></g></g>';
}
const w=Number(run('convert',['review/Stator.png','-trim','-format','%w','info:']).toString().trim());
const h=Math.round(25.7*w/96);
run('convert',['review/Stator.png','-trim','+repage','-gravity','South','-crop',w+'x'+h+'+0+0','+repage','build/components.png']);
const photo=readFileSync('build/components.png').toString('base64');
function caption(y,color,name,details){
  return '<text y="'+y+'" x="4" fill="'+color+'" font-size="1.76" font-weight="bold">'+name+'</text>'+
    '<text y="'+y+'" x="100" text-anchor="end" fill="#bfcee2" font-size="1.45">'+details+'</text>';
}
const svg='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2080" height="2040" viewBox="0 0 104 102">'+
  '<rect width="104" height="102" fill="'+bg+'"/><g font-family="DejaVu Sans,sans-serif">'+
  caption(5,gold,'HAPTIC DIAL   /   B2','Stator   ·   37 components   ·   96 mm wide')+
  '<image x="4" y="7" width="96" height="25.7" xlink:href="data:image/png;base64,'+photo+'"/>'+
  caption(37.5,front,'F.Cu   /   Front','Motor phases   ·   PWM   ·   USB   ·   Power')+copper('F',front,39.5)+
  caption(70,back,'B.Cu   /   Back','SWD   ·   UART   ·   I²C   ·   Viewed from above')+copper('B',back,72)+
  '</g></svg>';
writeFileSync('build/layout.svg',svg);
run('inkscape',['build/layout.svg','-o','review/Routing.png']);
