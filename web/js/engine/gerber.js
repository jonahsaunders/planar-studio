// Restricted RS-274X preview. Stop on unsupported interpolation or apertures.
export function gerber(text) {
  if(text.length>8e6)throw Error('Use a single layer under 8 MB.');
  const format=text.match(/FSLAX(\d)(\d)Y\1\2/),unit=/MOMM/.test(text)?1:/MOIN/.test(text)?25.4:null;
  if(!format||!unit)throw Error('Expected absolute, leading-zero omitted Gerber with explicit units.');
  const scale=unit*10**(-Number(format[2])),tools=new Map(),items=[];
  let x=0,y=0,shape,mode=2,interpolation=1,region=null,clear=false,finished=false,points=0;
  for(const raw of text.replaceAll('%','').split('*')){
    let s=raw.trim();if(!s||/^(G0?4|FS|MO|T[FADO]|G75$|IPPOS|LN)/.test(s))continue;
    if(s==='M02'){finished=true;break;}
    if(/^LP[DC]$/.test(s)){clear=s==='LPC';continue;}
    const aperture=s.match(/^ADD(\d+)([CRO]),([\d.]+)(?:X([\d.]+))?$/);
    if(aperture){
      if(aperture[2]==='C'&&aperture[4])throw Error('Aperture holes need a CAM viewer.');
      const w=Number(aperture[3])*unit,h=Number(aperture[4]||aperture[3])*unit;
      if(!(w>0&&h>0))throw Error('Invalid aperture size.');
      tools.set(+aperture[1],{type:aperture[2],w,h});continue;
    }
    if(s==='G36'){region=[];continue;}
    if(s==='G37'){if(!region?.length)throw Error('Incomplete fill.');items.push({pts:region,fill:true,clear});region=null;continue;}
    const g=s.match(/^G0?([123])(?=[XYD]|$)/);
    if(g){interpolation=+g[1];s=s.slice(g[0].length);if(!s)continue;}
    const change=s.match(/^(?:G54)?D(\d+)$/);
    if(change&&+change[1]>=10){shape=tools.get(+change[1]);if(!shape)throw Error('Unknown aperture.');continue;}
    const hit=s.match(/^(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(?:D0?([123]))?$/);
    if(!hit)throw Error('Unsupported Gerber command '+s.slice(0,22)+'. Inspect in a full CAM viewer.');
    const u=hit[1]==null?x:+hit[1]*scale,v=hit[2]==null?y:+hit[2]*scale;
    if(hit[5])mode=+hit[5];
    if(mode!==2&&!shape&&!region)throw Error('No aperture selected.');
    if(mode===3){
      if(region)throw Error('Unexpected flash inside region.');
      items.push({pts:[[u,v]],aperture:shape,clear});
    }
    if(mode===2&&region){if(region.length)throw Error('Compound regions need a CAM viewer.');region.push([u,v]);}
    if(mode===1){
      if(!region&&shape.type!=='C')throw Error('Use a CAM viewer for non-circular strokes.');
      const pts=[[x,y]];
      if(interpolation!==1){
        const cx=x+(+hit[3]||0)*scale,cy=y+(+hit[4]||0)*scale,r=Math.hypot(x-cx,y-cy);
        if(!r||Math.abs(r-Math.hypot(u-cx,v-cy))>Math.max(.005,2*scale))throw Error('Invalid arc.');
        const start=Math.atan2(y-cy,x-cx);
        let angle=Math.atan2(v-cy,u-cx)-start;
        if(interpolation===2&&angle>=0)angle-=2*Math.PI;
        if(interpolation===3&&angle<=0)angle+=2*Math.PI;
        const n=Math.ceil(Math.abs(angle)*24);
        for(let i=1;i<n;i++)pts.push([cx+r*Math.cos(start+angle*i/n),cy+r*Math.sin(start+angle*i/n)]);
      }
      pts.push([u,v]);points+=pts.length;
      if(region)region.push(...pts.slice(1));else items.push({pts,aperture:shape,clear});
    }
    if(points>700000||items.length>120000)throw Error('Reduce the size of this layer.');
    x=u;y=v;
  }
  if(!finished||!items.length||region)throw Error('Incomplete or empty Gerber.');
  const b={x0:Infinity,x1:-Infinity,y0:Infinity,y1:-Infinity};
  for(const {pts,aperture:a} of items)for(const [x,y] of pts){
    const dx=(a?.w||0)/2,dy=(a?.h||0)/2;
    b.x0=Math.min(b.x0,x-dx);b.x1=Math.max(b.x1,x+dx);
    b.y0=Math.min(b.y0,y-dy);b.y1=Math.max(b.y1,y+dy);
  }
  return {items,tools:tools.size,b};
}
export function plotLayer(canvas,{items,b}){
  const ctx=canvas.getContext('2d'),s=Math.min((canvas.width-30)/(b.x1-b.x0),(canvas.height-30)/(b.y1-b.y0));
  ctx.save();ctx.translate(canvas.width/2,canvas.height/2);ctx.scale(s,-s);ctx.translate(-(b.x1+b.x0)/2,-(b.y1+b.y0)/2);
  ctx.strokeStyle=ctx.fillStyle='#d7823b';ctx.lineCap=ctx.lineJoin='round';
  for(const {pts,aperture:a,fill,clear} of items){
    ctx.globalCompositeOperation=clear?'destination-out':'source-over';
    ctx.beginPath();
    if(pts.length===1&&a){
      const [x,y]=pts[0];ctx.roundRect(x-a.w/2,y-a.h/2,a.w,a.h,a.type==='R'?0:Math.min(a.w,a.h)/2);ctx.fill();continue;
    }
    for(const [x,y] of pts)ctx.lineTo(x,y);
    if(fill)ctx.fill();else {ctx.lineWidth=a.w;ctx.stroke();}
  }
  ctx.restore();
}
