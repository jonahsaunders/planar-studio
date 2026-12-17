import {readFileSync,writeFileSync} from 'node:fs';
const file=p=>new URL('../'+p,import.meta.url);
const read=p=>readFileSync(file(p),'utf8');
const write=(p,s)=>writeFileSync(file(p),s);
// SVGs use saved filled copper, sampled centerlines and actual transient data.
const rows=p=>read(p).trim().split(/\r?\n/).slice(1).map(s=>s.split(','));
const lines=rows('review/signal-geometry.csv'),stat=rows('review/coverage.csv'),area=[];
const white='#e7f1f6',gray='#a6bdcf',mint='#66ebc1',red='#ff745b',gold='#ffd076';
let s='';
function label(x,y,t,z=17,c=white,w=400){s+='<text x="'+x+'" y="'+y+'" fill="'+c+'" font-family="Arial, sans-serif" font-weight="'+w+'" font-size="'+z+'">'+t+'</text>'}
function save(p,h){write('review/'+p+'.svg','<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="'+h+'" viewBox="0 0 1200 '+h+'"><rect width="1200" height="'+h+'" fill="#0b1623"/>'+s+'</svg>\n');s=''}
label(45,52,'Where the guard signals lose their return plane',31,white,700);
label(45,87,'PRIMARY GROUND    /    Same scale, component side    /    Coordinates in millimetres',17,gray);
for(const [v,x,x0,y0] of [['S2',50,281,166],['S3',395,136,160]]){
  const raw=read('../PA300ONE-'+v+'/PA300ONE_'+v+'.kicad_pcb').replace(/\r/g,'');
  const zones=raw.split('\n\t(zone\n').slice(1).filter(r=>r.startsWith('\t\t(net "/PRI_GND")'));
  label(x,131,v+(v==='S2'?'   /   Baseline':'   /   Revised'),21,white,700);
  s+='<svg x="'+x+'" y="150" width="304" height="532" viewBox="'+x0+' '+y0+' 40 70" overflow="hidden"><rect x="'+x0+'" y="'+y0+'" width="40" height="70" fill="#132432"/>';
  for(const l of ['In1.Cu','In2.Cu']){
    s+='<g fill="#61b3a6" opacity=".34" fill-rule="evenodd">';
    let count=0;
    for(const z of zones)for(const a of z.split('(filled_polygon').slice(1)){
      if(!a.trimStart().startsWith('(layer "'+l+'")'))continue;
      const p=[...a.split('\n\t\t\t)')[0].matchAll(/\(xy ([-.\d]+) ([-.\d]+)\)/g)].map(m=>[+m[1],+m[2]]);
      if(!p.length||p.every(q=>q[0]<x0)||p.every(q=>q[0]>x0+40)||p.every(q=>q[1]<y0)||p.every(q=>q[1]>y0+70))continue;
      count++;
      s+='<path d="M'+p.map(q=>q.map(b=>+b.toFixed(3)).join(' ')).join('L')+'Z"/>';
    }
    if(!count)throw Error(l);
    s+='</g>';
  }
  const g={};
  for(const [board,n,l,c,a,b,d,e] of lines.filter(r=>r[0]===v).sort((r,q)=>r[3]-q[3])){
    const len=Math.hypot(a-d,b-e);
    g[n]??=[0,0];
    if(c==='2')g[n][1]+=len;else g[n][0]+=len*(c==='1'?1.62:l.startsWith('In')?1.31:.31);
    if(n!=='SOURCE_OK'&&n!=='EXT_EN')continue;
    s+='<path d="M'+a+' '+b+'L'+d+' '+e+'" stroke="'+(c==='2'?red:n==='SOURCE_OK'?white:gold)+'" stroke-width="'+(c==='2'?.75:.42)+'" stroke-linecap="round"/>';
  }
  for(const [n,r] of Object.entries(g)){
    if(Math.abs(r[1]-stat.find(q=>q[0]===v&&q[1]===n)[5])>.002)throw Error(n);
    area.push([v,n,...r.map(b=>b.toFixed(4))]);
  }
  s+='</svg>';
  label(x,711,'X '+x0+'–'+(x0+40)+'      Y '+y0+'–'+(y0+70),16,gray);
}
label(762,167,'Full route gaps',25,white,700);label(762,198,'No inner fill, mm',18,gray);
for(const [i,n] of ['SOURCE_OK','EXT_EN','PERMIT'].entries()){
  let y=246+i*122;label(762,y,n,18,white,700);
  for(const [j,v] of ['S2','S3'].entries()){
    const h=y+31+j*29,len=+stat.find(r=>r[0]===v&&r[1]===n)[5];
    label(762,h,v,17,gray);label(1080,h,len.toFixed(2));
    s+='<rect x="805" y="'+(h-13)+'" width="'+len*9.5+'" height="13" fill="'+(j===0?'#819bb1':mint)+'"/>';
  }
}
label(762,628,'49.94 → 20.49 mm',30,mint,700);label(762,664,'Target below 10 mm remains open.',18,gold);
for(const [x,t,col] of [[50,'SOURCE_OK',white],[235,'EXT_EN',gold],[390,'No inner reference',red],[645,'One plane','#40877d'],[845,'Two planes','#64b5a7']]){
  s+='<rect x="'+x+'" y="751" width="27" height="5" fill="'+col+'"/>';label(x+37,759,t);
}
label(48,809,'PA300ONE S3    /    Samples every 0.1 mm or less. Copper coverage alone cannot establish return impedance.',16,gray);
save('returns',840);
write('review/area-proxy.csv','Board,Net,Covered length times separation mm2,Unmodeled length mm\n'+area.map(r=>r.join(',')).join('\n')+'\n');
label(45,50,'Modeled terminal voltage with an active pulse',31,white,700);
label(46,84,'120 V source and initial bank    /    Hypothetical insulated winding    /    Simulation only',18,gray);
for(let v=-2;v<=10;v+=2){let y=425-28*v;s+='<path d="M92 '+y+'H1134" stroke="'+(v===6?gold:'#283e52')+'" stroke-width="1.5"/>';label(48,y+5,v,16,gray)}
for(let t=0;t<=20;t+=2)label(85+49*t,511,t,16,gray);
label(44,118,'kV',16,gray);label(1098,511,'µs',17,gray);label(932,244,'6 kV comparison',17,gold);
s+='<path d="M'+rows('simulation/selected.csv').map(([time,v])=>(92+49e6*time).toFixed(2)+' '+(425-.028*v).toFixed(2)).join('L')+'" fill="none" stroke="'+mint+'" stroke-width="3"/>';
label(46,565,'5 of 972 cases missed 6 kV. The inhibited, discharged circuit produced no pulse.',20,white,700);
save('pulse',605);
