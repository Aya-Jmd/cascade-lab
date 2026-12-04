// Read-only views of recorded Relate relationships. Similarity never becomes a citation.
export const COLORS = {fundamentals:'#8eb9ff', sentiment:'#d1ef86', contrarian:'#c7a1ef'};
export const NAMES = ['The Analyst','The Economist','The Researcher','The Observer','The Narrator','The Momentum Reader','The Community Reader','The Skeptic','The Risk Auditor','The Independent'];
export const nameOf = n => n.platform ? `Seed ${n.id.replace('seed-','')}` : NAMES[Number(n.persona?.slice(1))-1] || n.id;
export const stance = p => p < .4 ? 'Leaning NO' : p > .6 ? 'Leaning YES' : 'Uncertain';

export function agreementPairs(nodes, tolerance = .1) {
  const pairs = [];
  for (let i=0; i<nodes.length; i++) for (let j=i+1; j<nodes.length; j++) {
    const a=nodes[i], b=nodes[j];
    if (a.round!==b.round || a.cohort!==b.cohort) continue;
    const gap=Math.abs(a.p_yes-b.p_yes);
    if ((a.p_yes>=.5)===(b.p_yes>=.5) && gap<=tolerance+1e-12)
      pairs.push({source:a.id, target:b.id, type:'SIMILAR_FORECAST', gap, derived:true});
  }
  return pairs;
}

export function seedReach(id, graph) {
  const seeds=new Set(), seen=new Set();
  const visit=(node, depth)=>{
    if (depth>3 || seen.has(node)) return;
    seen.add(node);
    for (const e of graph.edges) if(e.source===node && e.inferred!==true) {
      if(e.type==='SEEDED_BY') seeds.add(e.target);
      else if(e.type==='INFLUENCED_BY') visit(e.target,depth+1);
    }
  };
  visit(id,0);
  return seeds;
}

export function priorDecision(node, graph) {
  // Control is a separate experiment, never a previous discussion round.
  return graph.nodes.find(n=>n.persona===node.persona && n.cohort===node.cohort && n.round===node.round-1);
}

export function neighborhood(id, graph) {
  const ids=new Set([id]);
  const walk=(current, depth)=>{
    if(depth>3) return;
    for(const e of graph.edges) if(e.source===current && e.inferred!==true && !ids.has(e.target)) {
      ids.add(e.target); walk(e.target,depth+1);
    }
  };
  walk(id,0);
  const downstream=new Set([id]);
  const follow=(current, depth)=>{
    if(depth>3) return;
    for(const e of graph.edges) if(e.target===current && e.inferred!==true && !downstream.has(e.source)) {
      downstream.add(e.source);ids.add(e.source);follow(e.source,depth+1);
    }
  };
  follow(id,0);
  return ids;
}

export function scene(graph, {mode='flow', round=3, control=false}={}) {
  const decisions=graph.nodes.filter(n=>n.cohort===(control?'control':'networked') && (mode==='flow'?n.round<=round:n.round===round));
  const posts=mode==='flow'?graph.posts:[];
  const nodes=[...posts,...decisions], ids=new Set(nodes.map(n=>n.id));
  const edges=mode==='flow'?graph.edges.filter(e=>e.inferred!==true && ids.has(e.source) && ids.has(e.target) && ['SEEDED_BY','INFLUENCED_BY'].includes(e.type)):agreementPairs(decisions);
  return {nodes, decisions, posts, edges};
}

export function insights(graph, round=3, control=false) {
  const nodes=graph.nodes.filter(n=>n.cohort===(control?'control':'networked') && n.round===round);
  // The bridge can be in an earlier round; rank only evidence already revealed.
  const revealed=graph.nodes.filter(n=>n.cohort===(control?'control':'networked') && n.round<=round);
  const cited=revealed.map(n=>({node:n,count:graph.edges.filter(e=>e.type==='INFLUENCED_BY' && e.target===n.id && graph.nodes.some(d=>d.id===e.source && d.round<=round) && e.inferred!==true).length})).sort((a,b)=>b.count-a.count||a.node.id.localeCompare(b.node.id))[0];
  const shifts=nodes.map(node=>({node, prior:priorDecision(node,graph)})).filter(x=>x.prior).map(x=>({...x,delta:x.node.p_yes-x.prior.p_yes})).sort((a,b)=>Math.abs(b.delta)-Math.abs(a.delta)||a.node.id.localeCompare(b.node.id));
  const shared=graph.posts.map(node=>({node,count:nodes.filter(n=>seedReach(n.id,graph).has(node.id)).length})).sort((a,b)=>b.count-a.count||a.node.id.localeCompare(b.node.id))[0];
  const pairs=agreementPairs(nodes);
  const sharedPairs=pairs.filter(p=>{const a=seedReach(p.source,graph), b=seedReach(p.target,graph);return [...a].some(s=>b.has(s))});
  return {nodes, pairs, sharedPairs, cited:cited?.count?cited:null, shift:shifts[0], shared:shared?.count?shared:null};
}

export function layout(view, mode, round, control=false) {
  const positions={};
  if(mode==='flow') {
    view.posts.forEach((n,i)=>positions[n.id]={x:64,y:85+(i+.5)*430/Math.max(1,view.posts.length)});
    view.decisions.forEach(n=>positions[n.id]={x:control?425:245+(n.round-1)*240,y:100+(Number(n.persona.slice(1))-1)*47});
  } else {
    const centers={'Leaning NO':{x:170,y:310},'Uncertain':{x:430,y:310},'Leaning YES':{x:690,y:310}};
    const groups={};
    for(const n of view.decisions) (groups[stance(n.p_yes)]??=[]).push(n);
    for(const [band,nodes] of Object.entries(groups)) nodes.sort((a,b)=>a.p_yes-b.p_yes||a.id.localeCompare(b.id)).forEach((n,i)=>{
      const angle=-Math.PI/2+i*Math.PI*2/nodes.length, radius=nodes.length===1?0:Math.min(115,46+nodes.length*7);
      positions[n.id]={x:centers[band].x+Math.cos(angle)*radius,y:centers[band].y+Math.sin(angle)*radius};
    });
  }
  return positions;
}
