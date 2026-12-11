// Read a frozen NanoVNA-H sweep. No changes to the instrument configuration.
export type SerialPort = {
  open(options:{baudRate:number}):Promise<void>
  close():Promise<void>
  readable:ReadableStream<Uint8Array>
  writable:WritableStream<Uint8Array>
};
export function decodeSweep(freq:string, s11:string, s21?:string) {
  function rows(text:string,width:number){
    return text.trim().split(/\r?\n/).filter(x=>x.trim()).map(line=>{
      const row=line.trim().split(/\s+/).map(Number);
      if(row.length!==width||row.some(v=>!Number.isFinite(v)))throw Error('Unrecognized NanoVNA-H reply.');
      return row;
    });
  }
  const fs=rows(freq,1),a=rows(s11,2),b=s21===undefined?null:rows(s21,2);
  if(fs.length<2||a.length!==fs.length||(b&&b.length!==fs.length))throw Error('Incomplete NanoVNA sweep.');
  if(fs.some(([f],i)=>!(f>0)||(i>0&&f<=fs[i-1][0])))throw Error('Choose an increasing sweep on the analyzer.');
  return b?'Frequency (Hz),S11 (dB),S21 (dB)\n'+fs.map(([f],i)=>{
    const db=(v:number[])=>20*Math.log10(Math.max(1e-15,Math.hypot(...v)));
    return [f,db(a[i]),db(b[i])].join(',');
  }).join('\n'):'# Hz S RI R 50\n'+fs.map(([f],i)=>[f,...a[i]].join(' ')).join('\n');
}

export async function readNanoVNA(port:SerialPort,twoPort=false){
  await port.open({baudRate:115200});
  const reader=port.readable.getReader(),writer=port.writable.getWriter();
  const encoder=new TextEncoder(),decoder=new TextDecoder();
  async function query(command:'frequencies'|'data 0'|'data 1'){
    let response='';
    const timer=setTimeout(()=>{void reader.cancel();},8000);
    try{
      await writer.write(encoder.encode(command+'\r'));
      while(response.length<512000){
        const {value,done}=await reader.read();
        if(done)throw Error('NanoVNA did not complete the response.');
        response+=decoder.decode(value,{stream:true});
        const echo=response.indexOf(command+'\r');
        const end=response.indexOf('ch>',echo+command.length);
        if(echo>=0&&end>echo)return response.slice(echo+command.length,end).trim();
      }
      throw Error('Unexpected NanoVNA response length.');
    }finally{clearTimeout(timer);}
  }
  try{
    const f=await query('frequencies'),s11=await query('data 0');
    const s21=twoPort?await query('data 1'):undefined;
    if(f!==await query('frequencies'))throw Error('Analyzer span changed during readout.');
    return decodeSweep(f,s11,s21);
  }finally{
    reader.releaseLock();writer.releaseLock();await port.close();
  }
}
