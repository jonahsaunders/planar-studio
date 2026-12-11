// @ts-check
/** @typedef {import('../../../types/engineering').Filaments} Filaments */
/** @typedef {import('../../../types/engineering').NeumannSum} NeumannSum */

/** Pass null for the second set to integrate distinct pairs only.
 * @type {NeumannSum} */
export function reference(A,B,g2){
  const {mx,my,mz,dx,dy,dz,n}=B||A;
  let sum=0;
  for(let i=0;i<A.n;i++){
    const x=A.mx[i],y=A.my[i],z=A.mz[i],u=A.dx[i],v=A.dy[i],w=A.dz[i];
    let acc=0;
    for(let j=B?0:i+1;j<n;j++){
      const dot=u*dx[j]+v*dy[j]+w*dz[j];
      if(dot===0)continue;
      const rx=x-mx[j],ry=y-my[j],rz=z-mz[j];
      acc+=dot/Math.sqrt(rx*rx+ry*ry+rz*rz+g2);
    }
    sum+=acc;
  }
  return sum;
}

/** @param {Uint8Array} bytes @returns {NeumannSum} */
export function compile(bytes){
  const instance=new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(bytes)));
  const k=/** @type {import('../../../types/engineering').RustKernel} */(/** @type {unknown} */(instance.exports));
  const view=new Float64Array(k.memory.buffer,k.buffer(),16384*6);
  /** @param {Filaments} f @param {number} offset */
  function pack(f,offset){
    for(let i=0;i<f.n;i++){
      view[offset++]=f.mx[i];view[offset++]=f.my[i];view[offset++]=f.mz[i];
      view[offset++]=f.dx[i];view[offset++]=f.dy[i];view[offset++]=f.dz[i];
    }
  }
  return (A,B,g2)=>{
    if(!A.n||B?.n===0)return 0;
    if(A.n+(B?.n||0)>16384)return reference(A,B,g2);
    pack(A,0);if(B)pack(B,6*A.n);
    return k.integral(A.n,B?.n||0,g2);
  };
}

/** @param {NeumannSum} candidate @param {Filaments} f */
export function comparePerformance(candidate,f){
  const g=1e-9;
  for(const other of [null,f]){
    const x=reference(f,other,g),y=candidate(f,other,g);
    if(!Number.isFinite(y)||Math.abs(x-y)>1e-12*Math.max(1e-9,Math.abs(x)))throw Error('Integral parity check failed.');
  }
  /** @param {NeumannSum} fn */
  const time=fn=>{const start=performance.now();fn(f,null,g);return performance.now()-start;};
  const js=[],wasm=[];
  for(let i=0;i<9;i++){
    if(i%2)wasm.push(time(candidate));
    js.push(time(reference));
    if(!(i%2))wasm.push(time(candidate));
  }
  const jsMs=js.sort((a,b)=>a-b)[4],wasmMs=wasm.sort((a,b)=>a-b)[4];
  return {jsMs,wasmMs,enabled:wasmMs>0&&wasmMs<jsMs*.95};
}

// Only the offline builder supplies the embedded module. Normal development,
// CSP-restricted hosts and undersized workloads stay on the reference path.
/** @type {NeumannSum} */
let selected=reference;
let checked=false;
/** @type {NeumannSum} */
export function integral(A,B,g2){
  if(!checked&&A.n>=384){
    checked=true;
    try{
      const encoded=globalThis.PLANAR_KERNEL;
      if(encoded){
        const candidate=compile(Uint8Array.from(atob(encoded),ch=>ch.charCodeAt(0)));
        if(comparePerformance(candidate,{...A,n:Math.min(A.n,640)}).enabled)selected=candidate;
      }
    }catch{selected=reference;}
  }
  return A.n<256?reference(A,B,g2):selected(A,B,g2);
}
