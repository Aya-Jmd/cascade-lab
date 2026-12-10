// Owns the Relate database and answers every Bolt connection opened by the page.
import init,{RelateDb} from '@relate/relate-wasm';
import {boltServer} from './bolt-server.js';

let db;
const execute=(statement,parameters)=>JSON.parse(db.execute(statement,parameters&&Object.keys(parameters).length?JSON.stringify(parameters):null));
const must=(statement,parameters)=>{const result=execute(statement,parameters);if(result.error)throw Error(result.error);return result};

function load(graph){
 const labels=Object.groupBy?Object.groupBy(graph.nodes,n=>n.label):graph.nodes.reduce((g,n)=>((g[n.label]??=[]).push(n),g),{});
 for(const[label,nodes]of Object.entries(labels)){
  must(`UNWIND $rows AS row CREATE (n:${label}) SET n=row.p, n.\`_key\`=row.key`,{rows:nodes.map(n=>({key:n.key,p:n.properties}))});
  must(`CREATE INDEX key_${label} FOR (n:${label}) ON (n.\`_key\`)`);
 }
 const label=new Map(graph.nodes.map(n=>[n.key,n.label])),groups={};
 for(const r of graph.relationships)(groups[[label.get(r.from),r.type,label.get(r.to)]]??=[]).push(r);
 for(const[key,rows]of Object.entries(groups)){
  const[from,type,to]=key.split(',');
  must(`UNWIND $rows AS row MATCH (a:${from} {\`_key\`:row.from}), (b:${to} {\`_key\`:row.to}) CREATE (a)-[r:${type}]->(b) SET r=row.p`,{rows:rows.map(r=>({from:r.from,to:r.to,p:r.properties}))});
 }
 for(const name of Object.keys(labels)){must(`DROP INDEX key_${name}`);must(`MATCH (n:${name}) REMOVE n.\`_key\``)}
 const count=s=>must(s).rows[0].c;
 const loaded=[count('MATCH (n) RETURN count(n) AS c'),count('MATCH ()-[r]->() RETURN count(r) AS c')];
 if(loaded[0]!==graph.nodes.length||loaded[1]!==graph.relationships.length)throw Error(`Only part of the graph loaded: ${loaded}`);
}

function serve(port){
 const receive=boltServer(execute,bytes=>port.postMessage(bytes,[bytes.buffer]));
 port.onmessage=({data})=>receive(new Uint8Array(data));
 port.postMessage('open');
}

self.onmessage=async({data,ports})=>{
 if(data.type==='socket')return serve(ports[0]);
 if(data.type==='hub'){ports[0].onmessage=e=>serve(e.ports[0]);return}
 try{
  await init({module_or_path:data.engine});db=new RelateDb();load(data.graph);self.postMessage({type:'ready'});
 }catch(error){self.postMessage({type:'error',error:String(error.message||error)})}
};
