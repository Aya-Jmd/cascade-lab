// Download and compile the Relate engine once, then share it with every worker.
import wasmUrl from '@relate/relate-wasm/relate_bg.wasm?url';

const STALLED_MS=30000;
let engine=null;

async function download(onProgress){
 const abort=new AbortController();
 let stalled,timer;
 const alive=()=>{clearTimeout(timer);timer=setTimeout(()=>{stalled=true;abort.abort()},STALLED_MS)};
 try{
  alive();
  const response=await fetch(wasmUrl,{signal:abort.signal});
  if(!response.ok)throw Error(`The Relate engine could not be downloaded (HTTP ${response.status}).`);
  const reader=response.body.getReader(),chunks=[];
  let received=0;
  for(;;){
   const{done,value}=await reader.read();
   if(done)break;
   alive();chunks.push(value);received+=value.length;onProgress?.(received);
  }
  return await WebAssembly.compile(await new Blob(chunks).arrayBuffer());
 }catch(error){
  throw stalled?Error('The download of the Relate engine stalled. Check your connection and try again.'):error;
 }finally{clearTimeout(timer)}
}

// A failed download is forgotten, so the next call tries again.
export function loadEngine(onProgress){
 engine??=download(onProgress).catch(error=>{engine=null;throw error});
 return engine;
}
