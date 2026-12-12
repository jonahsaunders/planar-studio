// Sensitivity tests are selected perturbations, not a probability distribution.
import {F,T,OZ_MM,getM,L} from './model.mjs'
import {mutualOf,toFilaments} from '../../../web/js/engine/coil.js'
import fs from 'node:fs'
const read=f=>JSON.parse(fs.readFileSync(f+'.json','utf-8'))
const saved=read('results'),A=read('A'),B=read('B')
const variants=[['nominal',{}],['thin',{t:1.44}],['thick',{t:1.76}],['register-NE',{rx:.1,ry:.1}],['register-SW',{rx:-.1,ry:-.1}],['register-NW',{rx:-.1,ry:.1}],['register-SE',{rx:.1,ry:-.1}],['tilt-X+',{ax:5}],['tilt-X-',{ax:-5}],['tilt-Y+',{ay:5}],['tilt-Y-',{ay:-5}],['combined 1',{rx:.1,ry:.1,ax:5,t:1.44}],['combined 2',{rx:-.1,ry:-.1,ay:-5,t:1.76}],['3mm diameter',{rr:1.5}],['5mm diameter',{rr:2.5}],['6mm diameter',{rr:3}]]
function check(p,{t=T,rx=0,ry=0,ax=0,ay=0,rr=2}) {
 const path=p.map(([x,y,z])=>z>0?[x,y,F]:[x+rx,y+ry,F-t+OZ_MM]);
 // For layer offset, join at the nominal drill axis. Include short in-plane offsets to meet the shifted rear pattern.
 for(let i=path.length-1;i>=1;i--)if((p[i][2]>0)!=(p[i-1][2]>0))path.splice(i,0,[p[i][0],p[i][1],F-t+OZ_MM]);
 const f=toFilaments([[...path,path[0]]],.23,7000)
 const sin=a=>Math.sin(a*Math.PI/180),cos=a=>Math.cos(a*Math.PI/180)
 let max=0
 for(let dx of [-.5,-.25,0,.25,.5])for(let dy of [-.5,-.25,0,.25,.5])for(let z of [4.5,5,5.5]){
  const loop=Array.from({length:101},(_,i)=>{
    const a=i*2*Math.PI/100,x=rr*Math.cos(a),y=rr*Math.sin(a)
    return [.4+dx+x*cos(ay)+y*sin(ax)*sin(ay),dy+y*cos(ax),F+z-x*sin(ay)+y*sin(ax)*cos(ay)]
  })
  const M=1e12*mutualOf(f,toFilaments([loop],.15,600),0)
  max=Math.max(max,Math.abs(M))
 }
 return {max,L:L(path,.2)}
}
let out=['case,Amax_pH,Bmax_pH,dB_improvement,LA_nH,LB_nH']
for(let [n,u] of variants){
 let a=check(A.path,u),b=check(B.path,u)
 out.push([n,...[a.max,b.max,20*Math.log10(a.max/b.max),a.L,b.L].map(x=>x.toFixed(3))].join(','))
}
console.log(out.join('\n'));fs.writeFileSync('sensitivity.csv',out.join('\n')+'\n')
// Steady-state piecewise RL power stage with large C, constant Vo and identical 26 mOhm switches.
// Offset duty until the exact average of the continuous periodic current equals Iout.
let rows=['Vin_V,Iout_A,f_MHz,L_nH,T_C,trace_width_factor,Rcu_ohm,D,Imin_A,Ipk_A,mode_if_unidirectional,Pcu_equal_Rac_mW,eff_ceiling_pct']
for(let vin of [4.75,5,5.25])for(let i of [.4,.6,.75,1])for(let freq of [1.7,2.2,2.7])for(let l of [376,saved.B.L_nH,550])for(let temp of [20,60])for(let scale of [1,.8]){
 const r=saved.B.R20_mOhm*.001*(1+.00393*(temp-20))/scale, R=r+.026, vo=3.3,d=(vo+i*R)/vin;
 const k=R/(freq*1e6*l*1e-9),a=Math.exp(-k*d),b=Math.exp(-k*(1-d)),hi=(vin-vo)/R,lo=-vo/R;
 const min=(lo*(1-b)+b*hi*(1-a))/(1-a*b),pk=hi+(min-hi)*a
 function ms(init,asym,t){let e=Math.exp(-k*t),z=init-asym;return asym*asym*t+2*asym*z*(1-e)/k+z*z*(1-e*e)/(2*k)}
 const rms2=ms(min,hi,d)+ms(pk,lo,1-d)
 const row=[vin,i,freq,l,temp,scale,r,d,min,pk,min>0?'CCM':'CCM model invalid',min>0?r*rms2*1000:'',min>0?100*vo*i/(vo*i+R*rms2):'']
 rows.push(row.map(x=>typeof x==='number'?+x.toFixed(6):x).join(','))
}
fs.writeFileSync('operating.csv',rows.join('\n')+'\n')

