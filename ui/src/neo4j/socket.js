// Route WebSocket connections for the host "relate" to the in-page database.
// The function must stay self-contained: its source is also injected into Neo4j Browser's worker.
export function installSocket(scope,hub){
 const waiting=[];
 const connect=port=>hub?hub.postMessage({type:'socket'},[port]):waiting.push(port);
 class RelateSocket{
  constructor(url){
   this.url=url;this.readyState=0;this.binaryType='arraybuffer';this.bufferedAmount=0;
   const{port1,port2}=new MessageChannel();this.port=port1;
   port1.onmessage=({data})=>{
    if(data==='open'){if(this.readyState===0){this.readyState=1;this.onopen?.({type:'open'})}}
    else if(this.readyState===1)this.onmessage?.({data:data.buffer});
   };
   connect(port2);
  }
  send(data){const bytes=new Uint8Array(data.buffer?data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength):data.slice(0));this.port.postMessage(bytes.buffer,[bytes.buffer])}
  close(){if(this.readyState>1)return;this.readyState=3;this.port.close();setTimeout(()=>this.onclose?.({type:'close',code:1000,reason:'',wasClean:true}))}
 }
 scope.WebSocket=new Proxy(scope.WebSocket,{construct:(Native,args)=>new URL(args[0]).hostname==='relate'?new RelateSocket(args[0]):new Native(...args)});
 if(!hub)scope.addEventListener('message',event=>{
  if(!event.data?.relateHub)return;
  event.stopImmediatePropagation();hub=event.data.relateHub;
  for(const port of waiting.splice(0))connect(port);
 });
}
