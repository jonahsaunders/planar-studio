// Read-only ground-data interchange. No NI driver, actuation, firmware, or network path.
// The column names are this project's convention, not a published NASA format.
export const fields=['time_s','event','heater_cmd','pressure_kPa','tc1_C','tc2_C','tc3_C','tc4_C','valid'];
export const measured=['heater_V','heater_A'];
const fail=(test,message)=>{if(!test)throw new Error(message)};
function number(raw,row,column){
  fail(typeof raw==='string' && /^[+-]?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?$/.test(raw),'Row '+row+' · missing or invalid '+column);
  const n=Number(raw);
  fail(Number.isFinite(n),'Row '+row+' · nonfinite '+column);
  return n;
}
export function recorder({previewLimit=0}={}){
  let count=0, time0, dt, prev, order, ncols, power=false, event, call, end, events=0, calls=0;
  let joules=0, callDuration=0, peakW=-Infinity, valleyW=Infinity, pmin=Infinity,pmax=-Infinity;
  let maxSpread=0,tmax=[-Infinity,-Infinity,-Infinity,-Infinity],tmin=[Infinity,Infinity,Infinity,Infinity];
  const preview=[];
  const columns=s=>s.split(',').map(c=>c.trim().replace(/^"([^"]*)"$/,'$1'));
  return {
    push(line){
      const cols=columns(line);
      if(!order){
        ncols=cols.length;
        power=measured.every(k=>cols.includes(k));
        const want=power?[...fields,...measured]:fields;
        fail(ncols===want.length && new Set(cols).size===ncols && want.every(k=>cols.includes(k)),
            'Check all column names and units. Voltage and current are an optional pair.');
        order=want.map(k=>cols.indexOf(k));
        return;
      }
      const row=count+2;
      fail(cols.length===ncols,'Row '+row+' · wrong field count');
      const x=order.map((col,i)=>number(cols[col],row,[...fields,...measured][i]));
      const [t,mark,cmd,p]=x;
      fail(t>=0 && x[8]===1 && [0,1].includes(mark) && [0,1].includes(cmd),'Row '+row+' · invalid timing, status or event bit');
      const temps=x.slice(4,8);
      fail(temps.every(v=>v>=-273.15),'Row '+row+' · invalid Celsius value');
      const watts=power?x[9]*x[10]:null;
      if(power){
        fail(Number.isFinite(watts),'Power overflow');
        peakW=Math.max(peakW,watts);
        valleyW=Math.min(valleyW,watts);
      }
      if(!prev){
        time0=t;
        fail(!mark&&!cmd,'Include pre-event data with the two flags low.');
      }else{
        const delta=t-prev.t;
        fail(delta>0,'Row '+row+' · duplicate or reversed timestamp');
        if(!dt)dt=delta;
        fail(Math.abs(delta-dt)<=dt*1e-5,'Row '+row+' · gap or sampling period change');
        if(mark&&!prev.mark){events++;event=t}
        if(cmd&&!prev.cmd){calls++;call=t}
        if(!cmd&&prev.cmd)end=t;
        callDuration+=delta*prev.cmd;
        if(power)joules+=delta*(watts+prev.watts)/2;
      }
      for(let i=0;i<4;i++){
        tmax[i]=Math.max(tmax[i],temps[i]);
        tmin[i]=Math.min(tmin[i],temps[i]);
      }
      maxSpread=Math.max(maxSpread,Math.max(...temps)-Math.min(...temps));
      pmax=Math.max(pmax,p);
      pmin=Math.min(pmin,p);
      prev={t,mark,cmd,watts};
      if(previewLimit){
        fail(count<previewLimit,'Preview limit reached. Use the streaming CLI for larger records.');
        preview.push({t,mark,cmd,p,temps,watts});
      }
      count++;
    },
    finish(){
      fail(count>=4&&events===1&&calls===1&&end!=null&&!prev.cmd&&!prev.mark,
          'One complete event and one complete command interval required, with quiet endpoints.');
      fail([maxSpread,joules,callDuration,dt].every(Number.isFinite),'Invalid interval or integral');
      return {status:'HOLD',kind:'Single-window data review only',count,duration_s:prev.t-time0,dt_s:dt,
        event_s:event,command_s:call,command_minus_event_s:call-event,command_duration_s:callDuration,
        measured_pair:power,signed_energy_J:power?joules:null,min_W:power?valleyW:null,max_W:power?peakW:null,
        min_kPa:pmin,max_kPa:pmax,minimum_C:tmin,maximum_C:tmax,max_axial_spread_C:maxSpread,preview};
    }
  };
}
export function parseRecord(text){
  const input=recorder({previewLimit:100000});
  for(const line of text.replace(/\r?\n$/,'').split(/\r?\n/))input.push(line);
  return input.finish();
}
