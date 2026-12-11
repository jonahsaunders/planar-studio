import {el,num} from './controls.js';
import {geometry,mesh,surface} from '../engine/scene.js';

function webgl(canvas) {
  const gl=canvas.getContext('webgl',{antialias:true,alpha:true});
  if(!gl)throw new Error('WebGL is unavailable. Enable graphics acceleration or use Section.');
  const program=gl.createProgram();
  const shader=(type,src)=>{
    const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);gl.deleteShader(s);
  };
  shader(gl.VERTEX_SHADER,`
    attribute vec3 point,color;
    attribute vec2 motion;
    uniform vec4 camera;
    uniform vec4 center;
    uniform vec3 fx;
    varying vec4 tint;
    void main(){
      float a=camera.x+fx.x*motion.y;
      vec3 p=point-vec3(center.xy,fx.z);
      p.z*=center.z;
      float x=cos(a)*p.x-sin(a)*p.y;
      float y=sin(a)*p.x+cos(a)*p.y;
      float h=camera.y;
      gl_Position=vec4(camera.z*x,camera.w*(cos(h)*y+sin(h)*p.z),
        center.w*(sin(h)*y-cos(h)*p.z),1.);
      float pulse=motion.x>0. && fx.x>0.?pow(max(0.,cos(motion.x*.35-5.*fx.x)),12.):0.;
      tint=vec4(mix(color,vec3(1.,.99,.7),pulse),fx.y);
    }`);
  shader(gl.FRAGMENT_SHADER,'precision mediump float; varying vec4 tint; void main(){gl_FragColor=tint;}');
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
  for(const [name,n,offset] of [['point',3,0],['color',3,12],['motion',2,24]]){
    const loc=gl.getAttribLocation(program,name);
    gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,n,gl.FLOAT,false,32,offset);
  }
  const loc=name=>gl.getUniformLocation(program,name);
  gl.enable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
  return {
    upload:data=>gl.bufferData(gl.ARRAY_BUFFER,data.vertices,gl.STATIC_DRAW),
    draw({vertices,solids},b,s){
      const w=canvas.width,h=canvas.height,span=Math.max(b.w,b.h,(b.depth||0)*s.explode*1.4,1),scale=1.2*Math.min(w,h)*s.zoom/span;
      gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniform4f(loc('camera'),s.yaw,s.tilt,scale/w,scale/h);
      gl.uniform4f(loc('center'),b.cx,b.cy,s.explode,.52/span);
      gl.uniform3f(loc('fx'),s.time,1,b.cz||0);gl.drawArrays(gl.TRIANGLES,0,solids);
      gl.depthMask(false);gl.uniform3f(loc('fx'),s.time,s.opacity,b.cz||0);
      gl.drawArrays(gl.TRIANGLES,solids,vertices.length/8-solids);gl.depthMask(true);
    },
    dispose(){gl.deleteBuffer(buffer);gl.deleteProgram(program);}
  };
}
const btn=(text,onClick)=>el('button',{class:'btn small',type:'button',text,onClick});
export function sceneViewer(stage) {
  const panel=el('div',{class:'scene',hidden:true}),canvas=el('canvas',{tabindex:0,'aria-label':'3D model. Use the arrow keys to orbit and plus or minus to zoom.'});
  const map=el('canvas',{role:'img','aria-label':'Engineering view'});
  const controls=el('div',{class:'scene-controls'}),info=el('div',{class:'scene-info',role:'status'});
  panel.append(canvas,map,info,controls);stage.append(panel);
  let gl,mode='Layout',g,data,raf,last,drag,frame,playing=false;
  const initial={yaw:-.62,tilt:.96,zoom:1,time:0,explode:1,opacity:.14,cut:0,height:2,k:0,h:0};
  const s={...initial};
  function size(c){
    const ratio=Math.min(devicePixelRatio||1,2);
    const w=Math.round(panel.clientWidth*ratio),h=Math.round(panel.clientHeight*ratio);
    if(c.width!==w||c.height!==h){c.width=w;c.height=h;}
    return [w,h,ratio];
  }
  function paint(){
    if(panel.hidden||!g)return;
    if(mode==='3D'){
      if(gl&&data){size(canvas);gl.draw(data,data.bounds||g.bounds,s);}
      return;
    }
    const [w,h,d]=size(map),ctx=map.getContext('2d'),b=g.bounds;
    ctx.clearRect(0,0,w,h);
    if(mode==='Section'){
      const x=v=>w/2+(v-b.cx)*.82*w/(b.w+2),z=v=>h/2-v*h*.36/g.thickness;
      const y=b.cy+s.cut*b.h/2;
      ctx.fillStyle='#16826966';ctx.fillRect(.09*w,z(g.thickness/2),w*.82,h*.36);
      const plate=(x0,x1,q)=>{
        ctx.fillStyle=q.name==='B.Cu'?'#438ee7':'#df8a41';
        ctx.fillRect(x(x0),z(q.z+q.t/2),Math.max(1,x(x1)-x(x0)),Math.max(1,z(0)-z(q.t)));
      };
      for(const q of g.tracks)for(let i=1;i<q.pts.length;i++){
        const [u,v]=q.pts[i-1],[m,n]=q.pts[i],r=q.width/2;
        if(y<Math.min(v,n)-r||y>Math.max(v,n)+r)continue;
        const a=n===v?0:Math.max(0,Math.min(1,(y-v-r)/(n-v))),b=n===v?1:Math.max(0,Math.min(1,(y-v+r)/(n-v)));
        const l=u+a*(m-u),k=u+b*(m-u);
        plate(Math.min(l,k)-r,Math.max(l,k)+r,q);
      }
      for(const p of g.pads)if(Math.abs(p.y-y)<=p.h/2)plate(p.x-p.w/2,p.x+p.w/2,p);
      for(const p of [...g.vias,...g.pads.filter(q=>q.drill)])if(Math.abs(p.y-y)<p.drill/2){
        ctx.fillStyle='#d18342';ctx.fillRect(x(p.x-p.drill/2)-1,z(g.thickness/2),x(p.drill)-x(0)+2,h*.36);
        ctx.clearRect(x(p.x-p.drill/2),z(g.thickness/2),x(p.drill)-x(0),h*.36);
      }
      info.textContent='Approximate section · Y '+num(y,2)+' mm · '+num(g.thickness,3)+' mm board · vertical scale expanded';
      return;
    }
    if(!frame)return;
    const {n,values,peak,lines,side,units}=frame;
    const span=Math.min(w*.84,h*.68),cell=span/n,x0=(w-span)/2,y0=(h-span)/2;
    values.forEach((v,i)=>{
      const f=v/(peak||1);
      ctx.fillStyle=mode==='Fields'?'hsl('+(f<0?210:20)+' 82% '+(12+55*Math.sqrt(Math.abs(f)))+'%)':
        'hsl('+(228-210*f)+' 78% '+(18+48*f)+'%)';
      ctx.fillRect(x0+i%n*cell,y0+Math.floor(i/n)*cell,cell+1,cell+1);
    });
    ctx.strokeStyle='#ffffffbb';ctx.lineWidth=d;
    for(const line of lines){ctx.beginPath();for(const [u,v] of line)ctx.lineTo(x0+u*span,y0+v*span);ctx.stroke();}
    info.textContent=num(side,1)+' mm span · '+(mode==='Fields'?'blue − / orange + · projected field lines · peak |Bz| ':'uniform plate · peak ')+num(peak,3)+' '+units;
  }
  function stop(){cancelAnimationFrame(raf);s.time=0;playing=false;}
  function run(t){s.time=t*.0007;paint();if(playing)raf=requestAnimationFrame(run);}
  function rebuild(){
    stop();frame=data=null;info.textContent='';controls.replaceChildren();
    canvas.hidden=mode!=='3D';map.hidden=!canvas.hidden;
    panel.hidden=mode==='Layout';
    stage.dataset.scene=mode;
    if(panel.hidden||!last)return;
    const {kind,c,r,board}=last;
    g=geometry(c,r,board);
    function input(label,key,min,max,step,fn=paint,type='range'){
      const box=el('input',{type,min,max,step,'aria-label':label,value:s[key]|| (type==='range'?0:'')});
      box.addEventListener('input',()=>{s[key]=box.valueAsNumber;fn();});
      controls.append(el('label',{},label,box));
    }
    try{
      if(mode==='3D'){
        gl??=webgl(canvas);data=mesh(g,c,kind);gl.upload(data);
        input('Explode','explode',1,7,.1);input('Board','opacity',0,.8,.01);
        const play=btn('Animate',()=>{if(playing)stop();else{playing=true;raf=requestAnimationFrame(run);}play.textContent=playing?'Pause':'Animate';paint();});
        controls.append(play,btn('Reset',()=>{Object.assign(s,initial);rebuild();}));
        info.textContent=g.layers.length+' copper layers · board envelope · drag to orbit · scroll to zoom'+
          (kind==='wireless'?' · TX + RX, separation '+num(c.separation,2)+' mm':kind==='position'?' · circular target':kind==='motor'||kind==='transformer'?' · mechanical parts schematic':'')+' · motion is illustrative';
      }else if(mode==='Section')input('Section Y','cut',-1,1,.005);
      else {
        const update=()=>{
          frame=null;paint();
          try{frame=surface(kind,c,r,g,mode.toLowerCase(),s);paint();}
          catch(e){info.textContent=e.message;}
        };
        if(mode==='Fields')input('Probe height (mm)','height',.2,25,.2,update);
        else {
          input('In-plane k (W/m·K)','k',.001,2000,.1,update,'number');
          input('Both faces h (W/m²·K)','h',.01,1e5,.1,update,'number');
        }
        update();
      }
      paint();
    }catch(e){info.textContent=e.message;}
  }
  canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY,s.yaw,s.tilt];canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{if(drag){s.yaw=drag[2]+(e.clientX-drag[0])*.01;s.tilt=drag[3]+(e.clientY-drag[1])*.01;paint();}};
  canvas.onpointerup=canvas.onlostpointercapture=()=>{drag=null;};
  const zoom=f=>{s.zoom=Math.max(.1,Math.min(15,s.zoom*f));paint();};
  canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.001));};
  canvas.onkeydown=e=>{
    if(e.key.startsWith('Arrow')){e.preventDefault();s.yaw+=e.key==='ArrowLeft'?-.1:e.key==='ArrowRight'?.1:0;s.tilt+=e.key==='ArrowUp'?-.1:e.key==='ArrowDown'?.1:0;paint();}
    if(['+','=','-'].includes(e.key))zoom(e.key==='-'?.9:1.1);
  };
  new ResizeObserver(paint).observe(panel);
  return {show(next){mode=next;rebuild();},update(state){last=state;rebuild();},clear(){stop();last=null;g=null;canvas.hidden=map.hidden=true;info.textContent='Resolve the geometry errors to preview the design.';}};
}
