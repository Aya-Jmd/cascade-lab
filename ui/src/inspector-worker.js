import init, {RelateDb} from '@relate/relate-wasm';
import wasmUrl from '@relate/relate-wasm/relate_bg.wasm?url';
let db;
function query(statement,parameters=null){const result=JSON.parse(db.execute(statement,parameters?JSON.stringify(parameters):null));if(result.error)throw Error(typeof result.error==='string'?result.error:JSON.stringify(result.error));return result}
function projection(){
 const markets=query('MATCH (m:Market) RETURN m.id AS id, m.slug AS slug, m.question AS question, m.yes_price AS yes_price, m.end_date AS end_date LIMIT 1').rows;
 const judges=query('MATCH (j:Judge) RETURN j.id AS id, j.judge_model AS model, j.final_p_yes AS p_yes, j.call AS call, j.rationale AS rationale, j.runtime_model_verified AS runtime_model_verified LIMIT 1').rows;
 const outcomes=query('MATCH (o:Outcome) RETURN o.y AS y, o.winner AS winner, o.source AS source, o.checked_at AS checked_at LIMIT 1').rows;
 const graph={
  nodes:query('MATCH (d:Decision) RETURN d.id AS id, d.persona AS persona, d.archetype AS archetype, d.group AS cohort, d.round AS round, d.p_yes AS p_yes, d.rationale AS text, d.model AS model, d.runtime_model_verified AS runtime_model_verified ORDER BY round, id LIMIT 500').rows,
  posts:query('MATCH (s:SocialPost) RETURN s.id AS id, s.text AS text, s.platform AS platform, s.url AS url, s.author AS author ORDER BY id LIMIT 100').rows,
  edges:query('MATCH (d:Decision)-[r:INFLUENCED_BY|SEEDED_BY]->(n) RETURN d.id AS source, n.id AS target, type(r) AS type, r.inferred AS inferred LIMIT 5000').rows,
  market:markets[0]||null,
  judge:judges[0]||null,
  outcome:outcomes[0]||null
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
  if(data.graph.market){
   const m=data.graph.market;
   query('CREATE (:Market {id:$id, slug:$slug, question:$question, yes_price:$yes_price, end_date:$end_date})',{id:m.id||m.slug||'market',slug:m.slug||'',question:m.question||'',yes_price:Number(m.yes_price??0.5),end_date:m.end_date||''});
  }
  for(const n of data.graph.nodes)query('CREATE (:Decision {id:$id, persona:$persona, archetype:$archetype, group:$group, round:$round, p_yes:$p_yes, rationale:$text, model:$model, runtime_model_verified:$verified})',{...n,group:n.cohort,model:n.model||'',verified:n.runtime_model_verified===true});
  for(const n of data.graph.posts)query('CREATE (:SocialPost {id:$id, text:$text, platform:$platform, url:$url, author:$author})',{...n,url:n.url||'',author:n.author||''});
  for(const e of data.graph.edges){const type=e.type==='INFLUENCED_BY'?'INFLUENCED_BY':'SEEDED_BY';query(`MATCH (a {id:$source}), (b {id:$target}) CREATE (a)-[:${type} {inferred:false}]->(b)`,e)}
  if(data.graph.judge){
   const j=data.graph.judge;
   query('CREATE (:Judge {id:$id, judge_model:$model, final_p_yes:$p_yes, call:$call, rationale:$rationale, runtime_model_verified:$verified})',{id:j.id||'judge',model:j.model||'',p_yes:Number(j.p_yes??0.5),call:j.call||'YES',rationale:j.rationale||'',verified:j.runtime_model_verified===true});
   query('MATCH (j:Judge), (d:Decision {group:"networked", round:3}) CREATE (j)-[:WEIGHED]->(d)');
  }
  if(data.graph.outcome){
   const o=data.graph.outcome;
   query('CREATE (:Outcome {y:$y, winner:$winner, source:$source, checked_at:$checked_at})',{y:Number(o.y??0),winner:o.winner||'',source:o.source||'',checked_at:o.checked_at||''});
  }
  // Render what the database actually contains, rather than a disconnected mock network.
  self.postMessage({type:'ready',graph:projection()});
 }else if(data.type==='query'){
  const result=query(data.query);
  try{self.postMessage({type:'result',result,graph:projection()})}
  catch(error){self.postMessage({type:'projection_error',result,error:String(error.message||error)})}
 }
}catch(error){self.postMessage({type:'error',error:String(error.message||error)})}};
