import init, {RelateDb} from '@relate/relate-wasm';
import wasmUrl from '@relate/relate-wasm/relate_bg.wasm?url';
let db;
function query(statement,parameters=null){const result=JSON.parse(db.execute(statement,parameters?JSON.stringify(parameters):null));if(result.error)throw Error(typeof result.error==='string'?result.error:JSON.stringify(result.error));return result}
function projection(){
 const graph={
  nodes:query('MATCH (d:Decision) RETURN d.id AS id, d.persona AS persona, d.archetype AS archetype, d.group AS cohort, d.round AS round, d.p_yes AS p_yes, d.rationale AS text, d.model AS model, d.runtime_model_verified AS runtime_model_verified ORDER BY round, id LIMIT 500').rows,
  posts:query('MATCH (s:SocialPost) RETURN s.id AS id, s.text AS text, s.platform AS platform, s.url AS url ORDER BY id LIMIT 100').rows,
  edges:query('MATCH (d:Decision)-[r:INFLUENCED_BY|SEEDED_BY]->(n) RETURN d.id AS source, n.id AS target, type(r) AS type, r.inferred AS inferred LIMIT 5000').rows
 };
 if(graph.nodes.some(n=>typeof n.id!=='string'||!/^p\d{2}$/.test(n.persona)||!['control','networked'].includes(n.cohort)||!Number.isInteger(n.round)||n.round<0||n.round>3||typeof n.p_yes!=='number'||!Number.isFinite(n.p_yes)||n.p_yes<0||n.p_yes>1)||graph.posts.some(n=>typeof n.id!=='string'))throw Error('Sandbox edits no longer fit the discussion graph schema. Repair the query or switch cartridges to restore it.');
 const ids=new Set([...graph.nodes,...graph.posts].map(n=>n.id));
 graph.edges=graph.edges.filter(e=>ids.has(e.source)&&ids.has(e.target));
 if(ids.size!==graph.nodes.length+graph.posts.length)throw Error('Graph projection requires unique node IDs. Switch cartridges to restore the sandbox.');
 return graph;
}
self.onmessage=async({data})=>{try{
 if(data.type==='load'){
  await init({module_or_path:wasmUrl});if(db)db.free();db=new RelateDb();
  for(const n of data.graph.nodes)query('CREATE (:Decision {id:$id, persona:$persona, archetype:$archetype, group:$group, round:$round, p_yes:$p_yes, rationale:$text, model:$model, runtime_model_verified:$verified})',{...n,group:n.cohort,model:n.model||'',verified:n.runtime_model_verified===true});
  for(const n of data.graph.posts)query('CREATE (:SocialPost {id:$id, text:$text, platform:$platform, url:$url})',{...n,url:n.url||''});
  for(const e of data.graph.edges){const type=e.type==='INFLUENCED_BY'?'INFLUENCED_BY':'SEEDED_BY';query(`MATCH (a {id:$source}), (b {id:$target}) CREATE (a)-[:${type} {inferred:false}]->(b)`,e)}
  // Render what the database actually contains, rather than a disconnected mock network.
  self.postMessage({type:'ready',graph:projection()});
 }else if(data.type==='query'){
  const result=query(data.query);
  try{self.postMessage({type:'result',result,graph:projection()})}
  catch(error){self.postMessage({type:'projection_error',result,error:String(error.message||error)})}
 }
}catch(error){self.postMessage({type:'error',error:String(error.message||error)})}};
