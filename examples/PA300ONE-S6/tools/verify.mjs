// Saved KiCad 10 text audit. Run with Node 20+ from anywhere in this checkout.
// This reader targets the emitted S6 syntax. It does not interpret zone geometry.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const read = p=>readFileSync(new URL('../'+p, import.meta.url),'utf8');
const blob = p=>{
    const data=Buffer.from(read(p));
    return createHash('sha1').update('blob '+data.length+'\0').update(data).digest('hex');
};
function inspect(read,blob) {
const need=(ok,reason)=>{if(!ok)throw Error(reason)};
const rows=p=>read(p).trim().split(/\r?\n/).slice(1).map(line=>line.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(x=>x.replace(/^"|"$/g,'').replaceAll('""','"')));
const b=read('PA300ONE_S6.kicad_pcb').replaceAll('\r','');
const fs={};
for(const body of b.split(/\n\t\(footprint /).slice(1)){
    const raw=body.split(/\n\t\)\n/)[0],r=raw.match(/property "Reference" "([^"]+)"/)[1];
    need(!fs[r],r+' duplicated');
    fs[r]=raw;
}
const pop=rows('review/population.csv'),m=[];
const pins=new Map(rows('review/pins.csv'));
const pr=new Map(rows('review/CPL-HOLD.csv').map(([r,...rest])=>[r,rest]));
const bom=new Map();
for(let [v,refs,f,c,mpn,qty,process] of rows('review/BOM-HOLD.csv')){
    need(refs.split(',').length===Number(qty),refs+' count');
    for(let r of refs.split(',')){
        need(!bom.has(r)&&pr.has(r),r+' does not match CPL');
        bom.set(r,[v,f,c,mpn,process].join('|'));
    }
}
const base=new Map(rows('../PA300ONE-S5/review/pins.csv'));
need(base.size===1004&&pins.size===1004,'pin count');
for(let [key,n] of base)need(pins.get(key)===n,key+' changed');
for(let [r,spec] of Object.entries(JSON.parse(read('additions.json'))))
    for(let [i,n] of spec.nets.entries())need(pins.get(r+'.'+(i+1))===n,r+' pin mismatch');
let narrow=[];
for(const [r,process,v,mpn,code,fp] of pop){
    const raw=fs[r];
    if(process==='THT'||process==='SMT')need(bom.get(r)===[v,fp,code,mpn,process].join('|'),r+' BOM mismatch');
    else need(!bom.has(r)&&!pr.has(r),r+' excluded');
    const [x,y,a=0]=raw.match(/\(at ([^)]+)\)/)[1].split(' ').map(Number);
    const t=-a*Math.PI/180,c=Math.cos(t),s=Math.sin(t),pads=[];
    for(let p of raw.split(/\n\t\t\(pad /).slice(1)){
        const no=p.split('"')[1];
        if(!no)continue;
        const [i,j]=p.match(/\(at ([^)]+)\)/)[1].split(' ').map(Number);
        const [w,h]=p.match(/\(size ([^)]+)\)/)[1].split(' ').map(Number);
        if(Math.min(w,h)<.25&&p.startsWith('"'+no+'" smd'))narrow.push(r);
        if(/^TP(9|1[0-8])$/.test(r))need(w===1.6&&h===1.6&&p.includes('F.Mask'),r+' land');
        pads.push([x+c*i-s*j,y+s*i+c*j]);
    }
    m.push({r,process,v,mpn,code,fp,x,y,pads});
}
need(bom.size===311&&pr.size===311&&Object.keys(fs).length===381&&new Set(m.map(p=>p.r)).size===381,'population');
need(narrow.length===60&&narrow.every(r=>r==='U4'),'unexpected pad width');
let fail=[],exp=new Map(),dnp=[],vias=b.match(/\n\t\(via\n[^]*?\n\t\)/g),tracks=b.match(/\n\t\(segment\n[^]*?\n\t\)/g),holes=[],back=0,paste=0,thermal=0,labels=[],visible=[],widths=[],miss=[];
let net=/\(net "\/?([^"]+)"\)/,drill=/\(drill ([\d.]+)\)/,size=/\(size ([\d.]+) ([\d.]+)\)/,pos=/\(at ([^)]*)\)/;
for(let v of vias)holes.push(['via',+v.match(drill)[1],+v.match(/\(size ([\d.]+)\)/)[1]]);
for(let f of m){let {r,fp,process,v,mpn,x,y,pads}=f,raw=fs[r],d=/\(attr [^\n]*dnp/.test(raw)
 if(d)dnp.push(r);
 if(d!=(process=='DNP')||!raw.startsWith('"'+fp+'"')||!raw.includes('(property "Value" "'+v+'"')||mpn&&!raw.includes('(property "MPN" "'+mpn+'"'))fail.push(r+' attributes')
 let ref=raw.match(/\(property "Reference"[^]*?\n\t\t\)/)[0]
 if(!ref.includes('(hide yes)')&&ref.includes('F.SilkS')){visible.push(r);labels.push(ref)}
 let fss=raw.match(/\n\t\t\(fp_(?:line|rect|arc|circle|poly)[^]*?\n\t\t\)/g)||[];for(let s of fss)if(s.includes('F.SilkS'))widths.push(+s.match(/\(width ([\d.]+)/)?.[1])
 let pp=raw.split(/\n\t\t\(pad /).slice(1).map(t=>t.split(/\n\t\t\)/)[0])
 for(let p of pp){
 let no=p.split('"')[1],n=p.match(net)?.[1];if(no&&n){let k=r+'.'+no;if(n!=pins.get(k))fail.push([k,n,pins.get(k)]);exp.set(k,n)}
 let q=+p.match(drill)?.[1];if(q){holes.push([p.includes('np_thru_hole')?'NPTH':'PTH',q,+p.match(size)[1]]);if(r=='U4')thermal++}
 if(p.includes('F.Paste'))paste++;if(p.includes('B.Paste'))back++;if((d||r.startsWith("TP"))&&p.includes('.Paste'))fail.push(r+' paste');
 }
 if(pr.has(r)){
 let [cx,cy,L,deg]=pr.get(r),a=+(raw.match(pos)[1].split(' ')[2]??0)
 if(process=='THT'){x=pads.reduce((s,p)=>s+p[0],0)/pads.length;y=pads.reduce((s,p)=>s+p[1],0)/pads.length}
 if(Math.abs(+cx-x)>.0001||Math.abs(+cy-(370-y))>.0001||L!='T'||(+deg-a+720)%360!=0)fail.push([r,'CPL',cx,cy,x,y,a,deg])
 }
}
for(let [k,v] of pins)if(!exp.has(k))miss.push(k)
let texts=b.match(/\n\t\(gr_text [^]*?\n\t\)/g).filter(t=>t.includes('.SilkS'));labels.push(...texts)
let seg=b.match(/\n\t\(gr_(?:line|rect|arc|circle|poly)[^]*?\n\t\)/g).filter(t=>t.includes('.SilkS'));for(let s of seg)widths.push(+s.match(/\(width ([\d.]+)/)?.[1])
let report={decision:'HOLD',source:'CAD and netlist audit. See the independent CAM results in cam.json and review/winding-cam.json.',board_blob:blob('PA300ONE_S6.kicad_pcb'),schematic_blob:blob('PA300ONE_S6.kicad_sch'),footprints:m.length,physical_pin_keys:exp.size,unseen:miss,conflicts:fail,DNP:dnp,regular_placements:pr.size,SMT:m.filter(f=>f.process=='SMT').length,THT:m.filter(f=>f.process=='THT').length,pads_with_front_paste:paste,pads_with_back_paste:back,drill_min_mm:Math.min(...holes.map(h=>h[1])),plated_bores:holes.filter(h=>h[0]!='NPTH').length,nonplated_bores:holes.filter(h=>h[0]=='NPTH').length,shortest_via_ring_mm:+Math.min(...holes.filter(h=>h[0]=='via').map(h=>(h[2]-h[1])/2)).toFixed(4),U4_EP_bores:thermal,vias:vias.length,route_segments:tracks.length,visible_front_reference_fields:visible.length,standalone_silk_labels:texts.length,min_legend_char_height_mm:Math.min(...labels.map(t=>+t.match(size)[1])),min_legend_text_stroke_mm:Math.min(...labels.map(t=>+t.match(/\(thickness ([\d.]+)/)[1])),min_legend_line_width_mm:Math.min(...widths)}

need(!miss.length&&!fail.length&&exp.size===1004, JSON.stringify({miss,fail}));
need(dnp.join(' ')==='J7 R31 R32 R33 R34 R201 R211','inhibit parts');
need(report.plated_bores===854&&report.nonplated_bores===2&&thermal===9&&report.drill_min_mm>=.30,'drill');
need(paste===837&&back===0,'stencil');
need(report.min_legend_char_height_mm>=1&&report.min_legend_line_width_mm>=.15&&report.min_legend_text_stroke_mm>=.15,'silkscreen');
return report;
}
console.log(JSON.stringify(inspect(read,blob),null,2));
