// Analyze two native CoilTile hardware logs. No file writes and no USB access.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export function summarize(csv) {
  const [header,...rows]=csv.trim().split(/\r?\n/);
  if (header!=='unix_time,mode,channel,count,nominal_hz,delta_percent,data_error_nibble,status_errors,init_drive_code')
    throw new Error('Use the original CoilTile logger CSV.');
  if (rows.length<80 || rows.length%4) throw new Error('Record at least 20 complete four-channel frames.');
  const channels=Array.from({length:4},()=>[]);
  const driveCodes=[];
  let frame;
  for(const [i,line] of rows.entries()) {
    const cells=line.split(',');
    if (cells[1]!=='hardware') throw new Error('Simulation and mixed-mode captures cannot be used as bench data.');
    if(cells.length!==9 || [0,2,3,4,6,7,8].some(k=>!cells[k].trim() || !Number.isFinite(+cells[k])))
      throw new Error('Invalid logger record on line '+(i+2));
    const [time,,ch,count,hz,,error,status,drive]=cells.map(Number);
    if (ch!==i%4 || (ch && time!==frame) || (!ch && frame!=null && time<=frame))
      throw new Error('Frames must be complete and ordered.');
    if(error || status || !Number.isInteger(count) || count<=0 || count>=2**28 || hz<=0 ||
       Math.abs(hz-43e6*count/2**28)>.01) throw new Error('Invalid count, reference or sensor error on line '+(i+2));
    if (!Number.isInteger(drive) || drive<0 || drive>31 || (i>=4 && driveCodes[ch]!==drive))
      throw new Error('Invalid or changing drive code on line '+(i+2));
    driveCodes[ch]=drive;
    frame=time;
    channels[ch].push(hz);
  }
  return {sha256:createHash('sha256').update(csv).digest('hex'),frames:rows.length/4,driveCodes,
    channels:channels.map(values=>{
      const meanHz=values.reduce((a,b)=>a+b,0)/values.length;
      return {meanHz,sdHz:Math.sqrt(values.reduce((a,b)=>a+(b-meanHz)**2,0)/(values.length-1))};
    })};
}

export function characterize(baseline,target,channel) {
  if(!Number.isInteger(channel) || channel<0 || channel>3) throw new Error('Choose the target channel from 0 to 3.');
  const a=summarize(baseline), b=summarize(target);
  if (a.sha256===b.sha256) throw new Error('Use separate baseline and target captures.');
  if (a.driveCodes.some((v,i)=>v!==b.driveCodes[i])) throw new Error('Match the drive settings for both captures.');
  const deltaPercent=b.channels.map((v,i)=>100*(v.meanHz/a.channels[i].meanHz-1));
  return {schema:1,mode:'hardware',nominalReferenceHz:43e6,channel,baseline:a,target:b,deltaPercent,
    relativeResponse:deltaPercent.map(v=>deltaPercent[channel]===0?null:v/deltaPercent[channel])};
}
if (process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url) {
  const [baseline,target,index]=process.argv.slice(2);
  if(!baseline||!target||!index) throw new Error('Supply baseline.csv target.csv channel');
  console.log(JSON.stringify(characterize(readFileSync(baseline,'utf8'),readFileSync(target,'utf8'),Number(index)),null,2));
}
