// A small Bolt 5.0 server over an in-page Relate database, enough for Neo4j Browser.
// Each statement commits on its own: BEGIN, COMMIT and ROLLBACK are accepted, but the
// WebAssembly engine has no multi-statement transactions to undo.
import {Structure,Float,encode,decode} from './packstream.js';

const SUCCESS=0x70,RECORD=0x71,IGNORED=0x7E,FAILURE=0x7F;
const nodeId=id=>`4:rl-id:n${id}`,relId=id=>`5:rl-id:r${id}`;
const isEntity=v=>v&&typeof v==='object'&&(v.kind==='node'||v.kind==='relationship')&&'properties'in v;

function path(items){
 const nodes=[],rels=[],indices=[],place=(list,item)=>{let i=list.findIndex(x=>x.id===item.id);if(i<0)i=list.push(item)-1;return i};
 items.forEach((item,i)=>{
  if(item.kind==='node'){const at=place(nodes,item);if(i)indices.push(at)}
  else{const at=place(rels,item)+1;indices.push(item.start_node===items[i-1].id?at:-at)}
 });
 return new Structure(0x50,[nodes.map(n=>toBolt(n)),rels.map(r=>new Structure(0x72,[r.id,r.type,toBolt(r.properties),relId(r.id)])),indices]);
}

// Relate returns JSON. A path arrives as a list that alternates nodes and relationships.
export function toBolt(value,type){
 if(value===null||typeof value!=='object')return type==='FLOAT'&&typeof value==='number'?new Float(value):value;
 if(Array.isArray(value)){
  const alternates=value.length%2===1&&value.length>1&&value.every((v,i)=>isEntity(v)&&v.kind===(i%2?'relationship':'node'));
  return (type==='PATH'&&value.every(isEntity))||alternates?path(value):value.map(v=>toBolt(v));
 }
 if(isEntity(value)&&value.kind==='node')return new Structure(0x4E,[value.id,value.labels,toBolt(value.properties),nodeId(value.id)]);
 if(isEntity(value))return new Structure(0x52,[value.id,value.start_node,value.end_node,value.type,toBolt(value.properties),relId(value.id),nodeId(value.start_node),nodeId(value.end_node)]);
 return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,toBolt(v)]));
}

const plan=(node,profiled)=>({
 operatorType:node.operator,identifiers:node.identifiers||[],args:{Details:node.details||'',...(node.estimated_rows===null?{}:{EstimatedRows:new Float(node.estimated_rows)})},
 ...(profiled?{rows:node.actual?.rows||0,dbHits:node.actual?.db_hits||0,time:Math.round((node.actual?.time_ms||0)*1e6)}:{}),
 children:(node.children||[]).map(child=>plan(child,profiled))
});
const queryPlan=({root,profiled})=>{const top=plan(root,profiled);Object.assign(top.args,{version:'25',planner:'Relate',runtime:'WebAssembly'});return top};

function failure(text){
 const message=text.replace(/^syntax error: /,'');
 const kind=/^syntax error|parse error/.test(text)?'Statement.SyntaxError':'Statement.ExecutionFailed';
 return{code:/ProcedureNotFound/.test(text)?'Neo.ClientError.Procedure.ProcedureNotFound':`Neo.ClientError.${kind}`,message};
}

// execute(statement, parameters) returns Relate's result envelope; send(bytes) writes to the client.
export function boltServer(execute,send){
 let buffer=new Uint8Array(0),ready=false,failed=false,result=null;
 const reply=(tag,...fields)=>{
  const bytes=encode(new Structure(tag,fields)),parts=[];
  for(let i=0;i<bytes.length;i+=65535){const part=bytes.subarray(i,i+65535);parts.push(Uint8Array.of(part.length>>8,part.length&255),part)}
  parts.push(new Uint8Array(2));
  const whole=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let at=0;for(const p of parts){whole.set(p,at);at+=p.length}
  send(whole);
 };
 const summary=()=>{
  const{envelope}=result,stats=Object.fromEntries(Object.entries(envelope.stats||{}).filter(([,v])=>v).map(([k,v])=>[k.replaceAll('_','-'),v]));
  const changed=Object.keys(stats).length>0;
  return{type:changed?(result.fields.length?'rw':'w'):'r',t_last:Math.round(envelope.execute_ms||0),db:'neo4j',bookmark:'relate:1',
   ...(changed?{stats:{...stats,'contains-updates':true}}:{}),...(envelope.plan?{[envelope.plan.profiled?'profile':'plan']:queryPlan(envelope.plan)}:{})};
 };
 const take=(n,visit)=>{
  const end=n<0?result.rows.length:Math.min(result.rows.length,result.at+n);
  for(;result.at<end;result.at++)visit?.(result.rows[result.at]);
  if(result.at<result.rows.length)return reply(SUCCESS,{has_more:true});
  const meta=summary();result=null;reply(SUCCESS,meta);
 };
 const handle=message=>{
  const[first,second]=message.fields;
  if(message.tag===0x02)return; // GOODBYE
  if(message.tag===0x0F){failed=false;result=null;return reply(SUCCESS,{})} // RESET
  if(failed)return reply(IGNORED);
  switch(message.tag){
   case 0x01:return reply(SUCCESS,{server:'Neo4j/5.26.0',connection_id:'relate-wasm',hints:{}}); // HELLO
   case 0x11:case 0x13:return reply(SUCCESS,{}); // BEGIN, ROLLBACK
   case 0x12:return reply(SUCCESS,{bookmark:'relate:1'}); // COMMIT
   case 0x10:{ // RUN
    const envelope=execute(first,second);
    if(envelope.error){failed=true;return reply(FAILURE,failure(envelope.error))}
    result={envelope,fields:envelope.columns,rows:envelope.rows,at:0};
    return reply(SUCCESS,{fields:envelope.columns,t_first:Math.round(envelope.plan_ms||0),qid:0});
   }
   case 0x3F:case 0x2F: // PULL, DISCARD
    if(!result)return reply(SUCCESS,{});
    return take(first?.n??-1,message.tag===0x3F&&(row=>reply(RECORD,result.fields.map((name,i)=>toBolt(row[name],result.envelope.columnTypes?.[i])))));
   case 0x66:{ // ROUTE
    const addresses=['relate:7687'];
    return reply(SUCCESS,{rt:{ttl:3600,db:'neo4j',servers:['ROUTE','READ','WRITE'].map(role=>({addresses,role}))}});
   }
  }
  failed=true;reply(FAILURE,{code:'Neo.ClientError.Request.Invalid',message:'Unsupported Bolt message 0x'+message.tag.toString(16)});
 };
 return bytes=>{
  const joined=new Uint8Array(buffer.length+bytes.length);joined.set(buffer);joined.set(bytes,buffer.length);buffer=joined;
  if(!ready){
   if(buffer.length<20)return;
   ready=true;buffer=buffer.slice(20);send(Uint8Array.of(0,0,0,5)); // Bolt 5.0
  }
  for(;;){
   // A message is a run of length-prefixed chunks, closed by an empty chunk.
   const chunks=[];let at=0,complete=false;
   while(at+2<=buffer.length){
    const length=buffer[at]<<8|buffer[at+1];
    if(!length){at+=2;complete=true;break}
    if(at+2+length>buffer.length)break;
    chunks.push(buffer.subarray(at+2,at+2+length));at+=2+length;
   }
   if(!complete)return;
   const body=new Uint8Array(chunks.reduce((n,c)=>n+c.length,0));let to=0;for(const c of chunks){body.set(c,to);to+=c.length}
   buffer=buffer.slice(at);
   if(body.length)handle(decode(body));
  }
 };
}
