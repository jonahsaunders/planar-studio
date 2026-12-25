import {stackConfig,planes} from './stack.js';
// SI for electrical quantities, mm for artwork. Each generator returns the same
// geometry used by the renderer, review, manufacturing checks and export.
import { artwork, track, pad, via, rect, boundsCopper, copperLength } from './artwork.js';
import { MU0, RHO_CU20, ALPHA_CU, OZ_MM } from './coil.js';
import { coupledCoils } from './magnetics.js';
import { microstrip, ellipticRatio, coupledMicrostrip } from './microstrip.js';
import { compute as winding, defaults as coilDefaults } from '../ws/inductor.js';

const tau=2*Math.PI;
const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i));
const polar=(r,t)=>[r*Math.cos(t),r*Math.sin(t)];
const resistivity=c=>RHO_CU20*(1+ALPHA_CU*(c.tempC-20));
const ohms=(c,len)=>resistivity(c)*len*1000/(c.traceW*c.copperOz*OZ_MM);
const out=(art,metrics,model,xLabel,yLabel,xs,series,note,extra={})=>{
  const b=boundsCopper(art);
  if (!art.outline.length) art.outline.push({layer:'Edge.Cuts',pts:rect(b.x0-2,b.y0-2,b.x1+2,b.y1+2)});
  if (![...metrics.map(m=>m[1]),...xs,...series.flatMap(s=>s.values)].every(Number.isFinite))
    throw new Error('Adjust geometry or operating point to obtain a finite result.');
  return {art,metrics,model,note,chart:{x:{label:xLabel,values:xs},y:{label:yLabel},series},...extra};
};

export function wireless(c,env,opt={}) {
  const tx=stackConfig({...coilDefaults(),...c,connection:'series',layers:2,shape:'circle',padDrill:0},env?.board);
  const rx={...tx,dOuter:c.rxDiameter,turns:c.rxTurns};
  const a=winding(tx,{...env,net:'TX'},opt);
  if(opt.quick) return {...a,metrics:[],model:'Coupled windings'};
  const b=winding(rx,{...env,name:'RX1',net:'RX'});
  for(const r of [a,b]) if(!r.analysis.drc.turnsOK || !r.analysis.drc.clearanceOK || r.art.meta.routingError)
    throw new Error('Both windings need complete turns and routable terminals.');
  const link=coupledCoils(tx,rx,{x:c.offset,y:0,z:c.separation},{points:23,maxOffset:c.dOuter,segmentCap:950});
  const w=tau*c.freq, R1=a.analysis.Rac, R2=b.analysis.Rac+c.load;
  const performance=M=>{
    const reflected=(w*M)**2/R2, i=c.drive/(R1+reflected);
    const p=i*i*reflected*c.load/R2;
    return {i,p,eff:100*p/(i*c.drive)};
  };
  const {i,p,eff}=performance(link.M);
  const response=link.curve.map(q=>performance(q.M).eff);
  // Radial interpolation is valid only for coaxial circular winding approximations.
  const efficiencyMap=seq(21,j=>seq(21,k=>{
    const u=Math.hypot(j-10,k-10)/Math.sqrt(200)*(response.length-1);
    const i=Math.min(response.length-2,Math.floor(u));
    return response[i]+(response[i+1]-response[i])*(u-i);
  }));
  return out(a.art,[['Link efficiency',eff,'%'],['Load power',p,'W'],['Coupling',link.k,''],
    ['Primary current',i,'A RMS'],['Series C · TX',1e9/(w*w*link.L1),'nF'],['Series C · RX',1e9/(w*w*link.L2),'nF'],
    ['Mutual L',link.M*1e6,'µH'],['Secondary L',link.L2*1e6,'µH']],
    'Series–series resonant link','Offset (mm)','Link efficiency (%)',link.curve.map(q=>q.x),
    [{name:'Load / source',values:response}],
    'Ideal sinusoidal voltage drive and lossless compensation. Excludes rectifier, shields and switching losses. Only TX is placed. Export RX separately.',
    {analysis:a.analysis,coil:a.coil,receiver:b.art,efficiencyMap,link:{M:link.M,k:link.k,p,i,eff},
      warning:Math.min(a.analysis.srf,b.analysis.srf)<3*c.freq?'Operating frequency is near winding resonance. Check compensation externally.':''});
}

export function heater(c) {
  const a=artwork({kind:'heater'}), pts=[], pitch=c.traceW+c.traceS;
  for(let i=0;i<c.rows;i++) {
    const sign=i%2?1:-1, y=(i-(c.rows-1)/2)*pitch;
    pts.push([sign*c.length/2,y],[-sign*c.length/2,y]);
  }
  a.tracks.push(track('F.Cu',c.traceW,pts,{net:'HEAT'}));
  for(const [i,p] of [pts[0],pts.at(-1)].entries())
    a.pads.push(pad(...p,{w:c.traceW,number:String(i+1),net:'HEAT'}));
  const len=copperLength(a), r=ohms(c,len), p=c.drive**2/r;
  const area=(c.length+c.traceW)*((c.rows-1)*pitch+c.traceW);
  const temps=seq(41,i=>i*4);
  return out(a,[['Resistance',r,'Ω'],['Power',p,'W'],['Current',c.drive/r,'A'],
    ['Areal power',100*p/area,'W/cm²'],['Length',len,'mm'],['Target error',100*(r/c.targetR-1),'%']],
    'DC meander · fixed copper temperature','Copper (°C)','Power (W)',temps,
    [{name:'Fixed voltage',values:temps.map(tempC=>c.drive**2/ohms({...c,tempC},len))}],
    'The average uses the trace envelope. Corner crowding and contact resistance are excluded. Check hot spots and drive limits.',
    {analysis:{Ploss:p,Rdc:r,viaR:0},length:len});
}

export function currentPickup(c,env={}) {
  const [top,bottom]=planes(c,['F.Cu','B.Cu'],c.copperOz*OZ_MM,env.board);
  const a=artwork({kind:'current'}), ri=c.bore/2, ro=c.dOuter/2;
  const groups=c.pickup==='differential'?2:1, d=c.turns*groups;
  const t=tau/(d+2*groups);
  const land=Math.max(c.viaPad,c.traceW);
  if(ro-ri<=land+c.traceS || 2*ri*Math.sin(t/2)<land+c.traceS || c.viaDrill>=c.viaPad)
    throw new Error('Increase bore or outer diameter, reduce turns, or check via size.');
  for(let group=0;group<groups;group++){
    const net='SENSE'+(group+1), phase=group*tau/groups;
    for(let i=0;i<c.turns;i++) {
      const angle=phase+i*t;
      const p=polar(ri,angle), q=polar(ro,angle), next=polar(ri,angle+t);
      a.tracks.push(track('F.Cu',c.traceW,[p,q],{net}),track('B.Cu',c.traceW,[q,next],{net}));
      a.vias.push(via(...q,{net,diameter:land,drill:c.viaDrill,from:0,to:1}));
      if(i) a.vias.push(via(...p,{net,diameter:land,drill:c.viaDrill,from:0,to:1}));
      else a.pads.push(pad(...p,{net,w:land,number:String(2*group+1)}));
      if(i===c.turns-1) a.pads.push(pad(...next,{net,w:land,layer:'B.Cu',number:String(2*group+2)}));
    }
  }
  const rh=ri-land/2-Math.max(.6,c.traceS);
  if(rh<=0) throw new Error('No space remains for the aperture.');
  a.outline.push({layer:'Edge.Cuts',pts:rect(-ro-2,-ro-2,ro+2,ro+2)},
    {layer:'Edge.Cuts',pts:seq(97,i=>polar(rh,tau*(i%96)/96))});
  const M=MU0*c.turns*(top.z-bottom.z)*.001*Math.log(ro/ri)/tau;
  if(M<=0) throw new Error('Check copper thickness against board thickness.');
  const freqs=seq(61,i=>c.freq*10**(i/30-1)), gain=f=>tau*f*M*1000;
  return out(a,[['Sensitivity',gain(c.freq),'mV/A'],['Signal',gain(c.freq)*c.current,'mV RMS'],
    ['Mutual L',M*1e9,'nH'],['Free bore',2*rh,'mm'],['Via count',a.vias.length,'']],
    'Rogowski pickup · per channel','Frequency (Hz)','Open-circuit mV/A',freqs,[{name:'Sensitivity',values:freqs.map(gain)}],
    'Centered straight primary, air core and high impedance readout below resonance. Two-channel mode splits the annulus. Reverse one channel before differential subtraction. Provide the bore cutout on the destination board.');
}

// Revision C. Keep the exciter and both receivers in the common artwork
// format so the instrument preview and the PCB build use the same points.
function dialPickup(c) {
  const a=artwork({kind:'position',boardLayers:['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']});
  const round=v=>Math.round(v*1e6)/1e6;
  // The polar construction uses clockwise board coordinates from the USB edge.
  /** @returns {[number, number]} */
  const pt=(t,r)=>[round(r*Math.sin(t)),round(r*Math.cos(t))];
  const sample=(s,e,f)=>{
    const n=Math.ceil(Math.abs(e-s)/(tau/432));
    return seq(n+1,j=>f(s+(e-s)*j/n));
  };
  function wire(net,pts,layer='F.Cu',width=.2) {
    a.tracks.push(track(layer,width,pts.map(([x,y])=>[round(x),-round(y)]),{net}));
  }
  function hole(net,[x,y]) {
    a.vias.push(via(x,-y,{net,diameter:.55,drill:.25,from:0,to:5}));
  }
  const spiral=sample(0,6*tau,t=>pt(t-.38,51.38+.68*Math.min(1,t/tau)+.488*Math.max(0,t/tau-1)));
  wire('EXC',spiral,'F.Cu',.25);
  hole('EXC',spiral[0]);
  wire('EXC',[spiral[0],[-19.14,49.5],[-21.075,51.435],[-21.075,54.9]],'B.Cu');
  hole('EXC',[-21.075,54.9]);
  wire('EXC',[[-21.075,54.9],[-22.4875,54.9],[-22.725,55.1375]]);
  wire('EXC',[spiral.at(-1),[-21.075,51.972],[-21.075,53.2],[-22.9,53.2],[-23.375,53.675],[-23.375,55.1375]]);
  const start=.064,end=tau-.041,base=-.49;
  for(let i=0;i<2;i++){
    const net='RX'+i, layer='In'+(1+i)+'.Cu', jump='In'+(3+i)+'.Cu';
    // The difference of squared radii sets the signed area per radian.
    const phase=(i?-1:1)*Math.PI/4;
    const branch=(t,sign)=>pt(t+base,Math.sqrt(48**2+sign*96*2.68*Math.sin(t+phase)));
    const roots=(i?[1,5]:[3,7]).map(k=>k*Math.PI/4);
    const cuts=[start,...roots.flatMap(t=>[t-.155,t+.155]),end];
    for(let j=0;j<cuts.length-1;j++){
      wire(net,sample(cuts[j],cuts[j+1],t=>branch(t,1)),j%2?jump:layer);
      if(j)hole(net,branch(cuts[j],1));
    }
    wire(net,[branch(end,1),...sample(end,start,t=>branch(t,-1))],layer);
    for(let p=0;p<2;p++){
      const x=(p?-24:-26)-i,xpin=(p?-24.675:-25.975)-i*.65;
      const t=Math.asin(x/55.4),b=branch(start,(p?1:-1)*(i?-1:1)),lead=pt(t,55.4);
      wire(net,[b,pt(t,Math.hypot(...b)),lead],layer);
      hole(net,lead);
      wire(net,[lead,[x,51.8],[xpin,51.8+Math.abs(x-xpin)],[xpin,55.1375]]);
    }
  }
  // Ideal half-annulus projection, excluding field strength and lead-out asymmetry.
  const angles=seq(121,i=>3*i);
  const series=[0,1].map(i=>{
    const response=x=>(i?-1:1)*Math.sin(Math.PI/2-x*tau/360-base+(i?-1:1)*Math.PI/4);
    return {name:'RX'+i,values:angles.map(response),at:response(c.angle)};
  });
  return out(a,[['RX0',series[0].at,'rel.'],['RX1',series[1].at,'rel.'],['Exciter turns',6,''],['Target gap',1.05,'mm']],
    'Haptic Dial C · ideal signed area','Target angle clockwise from +X (°)','Relative overlap',angles,series,
    'Fixed six-layer artwork for a single mechanical cycle. The target spans radii 44.8–52.3 mm. The ideal curves omit lead-outs, lift, gain and metal coupling. Use the project PCB for fabrication.');
}

export function positionPickup(c) {
  if(c.motion==='annular')return dialPickup(c);
  const a=artwork({kind:'position'}), linear=c.motion==='linear', r=c.loopRadius;
  const spacing=linear?c.pitch:Math.SQRT2*c.pitch;
  if(spacing<=2*r+c.traceW+c.traceS) throw new Error('Increase pickup spacing or reduce loop radius.');
  const gap=(c.traceW+c.traceS)/r;
  if(gap>=1) throw new Error('Increase loop radius for the terminal gap.');
  const centers=seq(4,i=>linear?[(i-1.5)*c.pitch,0]:polar(c.pitch,i*tau/4));
  for(const [i,[x,y]] of centers.entries()){
    const net='PICKUP'+(i+1);
    const pts=seq(97,j=>{const [u,v]=polar(r,gap+(tau-2*gap)*j/96);return [x+u,y+v];});
    a.tracks.push(track('F.Cu',c.traceW,pts,{net}));
    for(const [j,p] of [pts[0],pts.at(-1)].entries()) a.pads.push(pad(...p,{w:c.traceW,number:String(i*2+j+1),net}));
  }
  const xs=seq(121,i=>linear?3*c.pitch*(i/120-.5):3*i);
  function signal(x){
    const [u,v]=linear?[x,0]:polar(c.pitch,x*tau/360);
    // Gaussian spatial sensitivity surrogate. No target material fit.
    const scale=r*r+c.targetRadius**2+c.lift**2;
    const z=centers.map(([cx,cy])=>Math.exp(-((u-cx)**2+(v-cy)**2)/scale)*r*r/scale);
    return linear?[z[3]-z[0],z[2]-z[1]]:[z[0]-z[2],z[1]-z[3]];
  }
  const responses=xs.map(signal), at=signal(linear?c.position:c.angle);
  return out(a,[['Differential A',at[0],'rel.'],['Differential B',at[1],'rel.'],['Span',linear?3*c.pitch:360,linear?'mm':'°'],['Channels',4,'']],
    'Position pickup · spatial approximation',linear?'Travel (mm)':'Angle (°)','Relative response',xs,
    ['A','B'].map((name,i)=>({name,values:responses.map(z=>z[i])})),
    'Normalized Gaussian footprint of a circular target. Relative sensitivity only. Calibrate actual amplitude and position with the target material, excitation and readout.');
}

export function transmission(c,env={}) {
  const [top,bottom]=planes(c,['F.Cu','B.Cu'],c.copperOz*OZ_MM,env.board);
  const clearance=top.z-bottom.z-(top.t+bottom.t)/2;
  const a=artwork({kind:'transmission'}), w=c.traceW, h=c.line==='cpw'?c.boardT:clearance, er=c.epsR, g=c.traceS, l=c.length;
  const diff=c.line==='pair', buried=c.line==='stripline', cpw=c.line==='cpw';
  const opts={f:c.freq,t:top.t};
  const ms=microstrip(w,h,er,opts), pair=coupledMicrostrip(w,g,h,er,opts);
  const eff=cpw?(1+er)/2:buried?er:diff?pair.epsEffOdd:ms.epsEff;
  const z=diff?2*pair.Z0o:buried?30*Math.PI/Math.sqrt(er)/ellipticRatio(Math.tanh(Math.PI*w/(2*h))):
    cpw?30*Math.PI/Math.sqrt(eff)/ellipticRatio(w/(w+2*g)):ms.Z0;
  if(!(z>0)) throw new Error('Adjust line width and board thickness.');
  const layer=buried?'In1.Cu':'F.Cu',span=diff?2*w+g:w;
  function line(y,width,net){
    a.tracks.push(track(layer,width,[[-l/2,y],[l/2,y]],{net}));
    if(!buried)for(const x of [-l/2,l/2])a.pads.push(pad(x,y,{net,w:width,number:String(a.pads.length+1)}));
  }
  if(diff){line((g+w)/2,w,'RF_P');line(-(g+w)/2,w,'RF_N');}else line(0,w,'RF');
  if(cpw)for(const s of [-1,1])line(s*(w/2+g+2*h),4*h,'GND');
  else for(const face of buried?['F.Cu','B.Cu']:['B.Cu'])
    a.pads.push(pad(0,0,{w:l+w+2*h,h:span+8*h,shape:'rect',net:'GND',layer:face,role:'ground',mask:false,number:String(a.pads.length+1)}));
  if(buried)a.meta.boardLayers=['F.Cu','In1.Cu','In2.Cu','B.Cu'];
  // Tie both reference conductors together at the ports. Unbacked CPW has
  // local bridges on the reverse face only, with no plane below the line.
  if(cpw||buried){
    if(h<.2||l<1.5)throw Error('Allow 0.2 mm stack thickness and 1.5 mm length for ground stitching.');
    const y=w/2+(cpw?g:0)+2*h;
    for(const x of [-l/2+.4,l/2-.4]){
      for(const s of [-1,1])a.vias.push(via(x,s*y,{net:'GND',from:0,to:buried?3:1,role:'ground'}));
      if(cpw)a.tracks.push(track('B.Cu',.3,[[x,-y],[x,y]],{net:'GND',role:'ground'}));
    }
  }
  const delay=l/1000*Math.sqrt(eff)/299792458,fs=seq(61,i=>c.freq*(.5+i/60));
  return out(a,[['Impedance',z,'Ω'],['Target error',100*(z/c.impedance-1),'%'],['Delay',delay*1e12,'ps'],
    ['Phase',360*delay*c.freq,'°'],['Effective εr',eff,'']], 'Quasi-static line · '+c.line,
    'Frequency (Hz)','Phase (°)',fs,[{name:'Electrical length',values:fs.map(f=>360*f*delay)}],
    buried?'Thin centered strip between reference planes. Use a symmetric custom stack, confirm In1.Cu is centered and route launches separately.':
    cpw?'Unbacked coplanar approximation with wide side grounds. End bridges and launches need separate validation.':
    'Continuous back reference assumed. Verify actual signal-to-ground spacing, launch and stack. The pair uses twice the odd-mode impedance.');
}

export function matchDimension(kind,c,board=null) {
  c=stackConfig(c,board);
  if(kind==='heater'){
    const length=(c.targetR/ohms(c,1)-(c.rows-1)*(c.traceW+c.traceS))/c.rows;
    if(length<2||length>500) throw new Error('Resistance needs a run outside 2–500 mm. Adjust width or row count.');
    return {length};
  }
  let lo=.05,hi=Math.min(20,5*c.boardT);
  const calc=traceW=>transmission({...c,traceW}).metrics[0][1];
  if(calc(lo)<c.impedance||calc(hi)>c.impedance)throw new Error('Target outside the available widths. Adjust the stack or gap.');
  for(let i=0;i<40;i++){const mid=(lo+hi)/2;if(calc(mid)>c.impedance)lo=mid;else hi=mid;}
  return {traceW:(lo+hi)/2};
}
