import {readFileSync,writeFileSync} from 'node:fs';
const file=p=>new URL('../'+p,import.meta.url);
const read=p=>readFileSync(file(p),'utf8');
const write=(p,s)=>writeFileSync(file(p),s);
// Model-only comparison. No GPIO, equipment connection or firmware output.
const csv=(name,header,rows)=>write("simulation/"+name+".csv",[header,...rows.map(r=>r.join(","))].join("\n")+"\n");
const round=x=>Number(x.toFixed(5));
const product=(...args)=>args.reduce((a,b)=>a.flatMap(row=>b.map(v=>row.concat(v))),[[]]);
const corners=[];
for(const [rail,volts,turns,lower] of [["VHOT",5.1,4,21.5],["BIAS",15,11,21.5],["P_12V",12,9,21.9]]){
  for(const [vin,L,cs,vs,vf,f,e] of product([115,125],[270,330],[.720,.784],[4.02,4.10],[.35,.85],[78,94],[-.01,.01])){
    const ip=cs/(.43*(1+e)), va=vs*(1+68*(1+e)/(lower*(1-e)));
    const t=L*ip*(1/vin+1/(5*va)), bound=.5*L*ip*ip*.8*Math.min(f,1000/(t+1))/1000;
    corners.push([rail,vin,L,cs,vs,vf,f,e,...[va*turns/12-vf,(vin/5-.325)/(68*(1+e))*1000,ip,t,bound,L*ip/(60*40),ip*60/turns,20/volts].map(round)]);
  }
}
csv("aux-corners","rail,Vin,primary_uH,CS_V,VS_V,Vf_V,limit_kHz,resistor_error,cv_screen_V,start_VS_uA,peak_A,active_us,power_bound_W,T_if_Ae40,rectifier_peak_A,allocated_A",corners);
const thermal=[];
for(const [eff,Ta,theta,tau,aux] of product([.6,.8,.91],[25,50],[.8,2,4],[8,30],[0,15,75])){
  const loss=300*(1/eff-1);
  thermal.push([eff,Ta,theta,tau,aux,loss,300/(300/eff+aux),(300/eff+aux)/115,...[10,30,60,600].map(t=>Ta+theta*loss*(1-Math.exp(-t/tau)))].map(round));
}
csv("thermal","assumed_main_eff,ambient_C,K_per_W,tau_s,aux_input_W,main_loss_W,net_eff,source_at_115V_A,C_10s,C_30s,C_60s,C_600s",thermal);
const vi=product([.5,.75,1,Math.sqrt(300/270),1.5,2,2.5,3],[50,75,100,120,150,200,230,270,Math.sqrt(300*270),300,320,325,340]);
csv("vi-map","V,A,W,ohm,static_screen",vi.map(([i,v])=>[...[v,i,v*i,v/i].map(round),v<325&&i*v<=300+1e-9?'inside':'outside']));
if(corners.length!==384||thermal.length!==108||vi.length!==104)throw Error("grid");

// Same state order and component values as transfer.py. Fourth state is the held source.
// Evaluate exp(A dt) by 30 Taylor terms. Check the one-cycle vs eight-step identity.
function multiply(a,b){
  let c=Array(16).fill(0);
  for(let i=0;i<4;i++)for(let j=0;j<4;j++)for(let k=0;k<4;k++)c[4*i+j]+=a[4*i+k]*b[4*k+j];
  return c;
}
function plant(R,L,rate){
  const lf=.0022,c=4.4e-6;
  const A=[-.4/lf,-1/lf,0,1/lf,1/c,-1/(495000*c),-1/c,0,0,1/L,-(R+.8)/L,0,0,0,0,0].map(x=>x/130000/rate);
  let t=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1], S=t.slice();
  for(let n=1;n<=30;n++){t=multiply(A,t).map(x=>x/n);S=S.map((x,i)=>x+t[i]);}
  return S;
}
function step(a,x){
  const [i,b,u,v]=x;
  x[0]=Math.max(0,a[0]*i+a[1]*b+a[2]*u+a[3]*v);
  x[1]=a[4]*i+a[5]*b+a[6]*u+a[7]*v;
  x[2]=a[8]*i+a[9]*b+a[10]*u+a[11]*v;
}
function trial(r,target,latency,drift,cap,start){
  const [vin,R,cp,bd,hit,,bus,cur]=r;
  if(!hit)return [0,0,0,0,"no transfer"];
  const lh=49**2*3.2e-6, load=R*(1+drift), actual=plant(load,lh*(1-drift),8), model=plant(R,lh,1);
  let cross=plant(R,lh,8);
  for(let j=0;j<3;j++)cross=multiply(cross,cross);
  if(cross.some((x,i)=>Math.abs(x-model[i])>1e-10))throw Error("state transition");
  const state=[0,bus,cur,0], history=[];
  const goal=Math.min(3,Math.sqrt(Math.min(target,cap)/R),323/(R+.8)), initial=start*Math.min(goal,bus/(R+.8));
  let peak=0,period=0,sum=0,trip=false;
  for(let j=0;j<1040;j++){
    history.push(state.slice());
    const m=Math.max(0,j-latency),x=history[m].slice();
    if(x[1]>=325||x[1]<0||x[0]>4||x[2]>3.2||x[2]**2*load>300||x[2]*load>=325)trip=true;
    for(let k=m;k<j;k++){x[3]=history[k][3];step(model,x);}
    const [i,b]=x, f=Math.min(1,Math.max(0,(j-4)/510));
    const cmd=initial+(goal-initial)*f*f*(3-2*f),ref=cmd*(R+.8);
    const demand=b+.40*i+110*(cmd+ref/495000-i)+1.55*(ref-b);
    state[3]=trip||j<4?0:Math.min(Math.max(demand,0),vin*3.5*.87);
    history[j][3]=state[3];
    let avg=0;
    for(let s=0;s<8;s++){
      step(actual,state);
      const p=load*state[2]**2;
      peak=Math.max(peak,p);avg+=p/8;
    }
    period=Math.max(period,avg);
    if(j>=975)sum+=avg;
  }
  return [...[goal,sum/65,peak,period].map(round),trip?'trip':'none'];
}
const seeds=read("simulation/coupled.csv").trim().split(/\r?\n/).slice(1).map(s=>s.split(",").map(Number)).filter(r=>r[8]===0&&r[9]===230&&r[10]===-1);
if(seeds.length!==48)throw Error("handoff grid");
const summary=[];
for(const start of [0,1,.45]){
  const all=[];
  for(const spec of [[230,8,0,299],[300,0,0,299],[300,8,0,299],[300,8,-.08,299],[300,8,.08,299],[300,8,.08,275],[300,8,-.08,275],[300,8,0,295],[300,8,-.08,295],[300,8,.08,295]]){
    const results=seeds.map(r=>trial(r,...spec,start));
    if(!results.every(r=>r.slice(0,4).every(Number.isFinite)))throw Error("solver");
    results.forEach((r,i)=>all.push([...seeds[i].slice(0,5),...spec,...r]));
    summary.push([start,...spec,results.length,results.filter(r=>r[4]==="no transfer").length,results.filter(r=>r[3]>300).length,results.filter(r=>r[4]==="none"&&r[1]>=.95*spec[0]&&r[1]<=1.05*spec[0]).length,Math.max(...results.map(r=>r[3]))]);
  }
  csv(start===0?"ramp-zero-start":start===1?"ramp-full-start":"ramp","input_V,load_ohm,harness_pF,breakdown_V,proxy_hit,requested_W,delay_cycles,plant_error,cap_W,goal_A,final_W,peak_W,peak_cycle_W,stop",all);
}
csv("ramp-summary","initial_fraction,requested_W,delay_cycles,plant_error,cap_W,rows,missed_transfer,over_300W,settled_5pct,max_cycle_W",summary);
