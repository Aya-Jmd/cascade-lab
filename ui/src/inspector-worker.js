import init, {RelateDb} from '@relate/relate-wasm';
import wasmUrl from '@relate/relate-wasm/relate_bg.wasm?url';
let db;
function query(statement,parameters=null){const result=JSON.parse(db.execute(statement,parameters?JSON.stringify(parameters):null));if(result.error)throw Error(typeof result.error==='string'?result.error:JSON.stringify(result.error));return result}
self.onmessage=async({data})=>{try{
 if(data.type==='load'){
  await init({module_or_path:wasmUrl});if(db)db.free();db=new RelateDb();
  for(const n of data.graph.nodes)query('CREATE (:Decision {id:$id, persona:$persona, archetype:$archetype, group:$group, round:$round, p_yes:$p_yes, rationale:$text})',{...n,group:n.cohort});
  for(const n of data.graph.posts)query('CREATE (:SocialPost {id:$id, text:$text, platform:$platform})',n);
  for(const e of data.graph.edges){const type=e.type==='INFLUENCED_BY'?'INFLUENCED_BY':'SEEDED_BY';query(`MATCH (a {id:$source}), (b {id:$target}) CREATE (a)-[:${type} {inferred:false}]->(b)`,e)}
  self.postMessage({type:'ready',result:query('MATCH (d:Decision) RETURN d.group AS cohort, count(d) AS decisions')});
 }else if(data.type==='query'){self.postMessage({type:'result',result:query(data.query)})}
}catch(error){self.postMessage({type:'error',error:String(error.message||error)})}};
