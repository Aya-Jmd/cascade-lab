import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import init,{RelateDb} from '@relate/relate-wasm';
import {boltServer} from '../ui/src/neo4j/bolt-server.js';
import {Structure,Float,encode,decode} from '../ui/src/neo4j/packstream.js';

await init({module_or_path:readFileSync(new URL('../node_modules/@relate/relate-wasm/relate_bg.wasm',import.meta.url))});

function client(){
 const db=new RelateDb(),received=[];
 const feed=boltServer((s,p)=>JSON.parse(db.execute(s,p?JSON.stringify(p):null)),bytes=>received.push(bytes));
 feed(Uint8Array.of(0x60,0x60,0xB0,0x17,0,0,1,0xFF,0,8,8,5,0,2,4,4,0,0,0,3));
 assert.deepEqual([...received.shift()],[0,0,0,5]);
 const send=(tag,...fields)=>{
  const body=encode(new Structure(tag,fields)),chunk=Uint8Array.of(body.length>>8,body.length&255,...body,0,0);
  // Split the message to prove that partial frames are buffered.
  feed(chunk.subarray(0,3));feed(chunk.subarray(3));
  return received.splice(0).map(bytes=>{
   const parts=[];let at=0;
   for(;;){const n=bytes[at]<<8|bytes[at+1];at+=2;if(!n)break;parts.push(...bytes.subarray(at,at+n));at+=n}
   assert.equal(at,bytes.length);
   return decode(Uint8Array.from(parts));
  });
 };
 assert.equal(send(0x01,{user_agent:'test'})[0].fields[0].server,'Neo4j/5.26.0');
 const run=(query,parameters={})=>{const[head]=send(0x10,query,parameters,{});if(head.tag!==0x70)return{failure:head.fields[0]};const replies=send(0x3F,{n:-1});return{fields:head.fields[0].fields,records:replies.slice(0,-1).map(r=>r.fields[0]),summary:replies.at(-1).fields[0]}};
 return{send,run};
}

test('PackStream keeps values across sizes',()=>{
 const value={n:null,t:true,f:false,small:[-16,127,-17,200,-200,70000,-70000,2**40,-(2**40)],real:1.5,text:'é'.repeat(200),list:Array(300).fill('x'),map:Object.fromEntries(Array.from({length:40},(_,i)=>['k'+i,i]))};
 assert.deepEqual(decode(encode(value)),value);
 assert.deepEqual([...encode(new Float(1)).subarray(0,1)],[0xC1]);
});

test('Relate nodes, relationships and paths reach a Bolt client',()=>{
 const{run}=client();
 const created=run("CREATE (:A {id:'x'})-[:R {w:2}]->(:B {id:'y'})");
 assert.equal(created.summary.type,'w');assert.equal(created.summary.stats['nodes-created'],2);assert.equal(created.summary.stats['contains-updates'],true);
 const{fields,records:[[a,r,path,text]]}=run('MATCH p=(b:B)<-[r]-(a:A) RETURN a, r, p, $text AS text',{text:'given'});
 assert.deepEqual(fields,['a','r','p','text']);assert.equal(text,'given');
 assert.equal(a.tag,0x4E);assert.deepEqual(a.fields[1],['A']);assert.deepEqual(a.fields[2],{id:'x'});
 assert.equal(r.tag,0x52);assert.deepEqual([r.fields[1],r.fields[3],r.fields[4]],[a.fields[0],'R',{w:2}]);
 assert.equal(path.tag,0x50);
 assert.deepEqual(path.fields[2],[-1,1]); // walked against the arrow
 // The element ids sent to the client are the ones Relate accepts back.
 assert.equal(run('MATCH (n) WHERE elementId(n)=$id RETURN n.id AS id',{id:a.fields[3]}).records[0][0],'x');
 assert.equal(run('MATCH ()-[r]->() WHERE elementId(r)=$id RETURN r.w AS w',{id:r.fields[5]}).records[0][0],2);
});

test('paging, large messages and failures follow the protocol',()=>{
 const{send,run}=client();
 send(0x10,'UNWIND range(1,5) AS n RETURN n',{},{});
 const page=send(0x3F,{n:2});assert.equal(page.length,3);assert.equal(page[2].fields[0].has_more,true);
 assert.equal(send(0x3F,{n:-1}).length,4);
 assert.equal(run('RETURN $big AS big',{big:'x'.repeat(60000)}).records[0][0].length,60000);
 assert.equal(run("RETURN reduce(s='', i IN range(1,7000) | s+'0123456789') AS big").records[0][0].length,70000);
 const{failure}=run('MATCH (n) RETURN nope');
 assert.equal(failure.code,'Neo.ClientError.Statement.SyntaxError');assert.match(failure.message,/nope/);
 assert.equal(send(0x10,'RETURN 1',{},{})[0].tag,0x7E);
 assert.equal(send(0x0F)[0].tag,0x70);
 assert.equal(run('RETURN 1 AS n').records[0][0],1);
 const profile=run('PROFILE MATCH (n) RETURN n').summary.profile;assert.equal(profile.args.planner,'Relate');assert.ok(profile.children.length);
});
