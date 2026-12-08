import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {agreementPairs,seedReach,priorDecision,scene,insights,neighborhood,layout} from '../ui/src/graph-model.js';

const graph=JSON.parse(readFileSync(new URL('../artifacts/viral-fakeout/browser-graph.json',import.meta.url))).graph;
const decision=(id,p,round=1,cohort='networked')=>({id,p_yes:p,round,cohort,persona:'p01',archetype:'fundamentals'});

test('similar forecasts never fabricate agreement across the decision boundary, round, or cohort',()=>{
  const nodes=[decision('a',.49),decision('b',.51),decision('c',.59),decision('d',.6),decision('e',.55,2),decision('f',.55,1,'control')];
  const pairs=agreementPairs(nodes);
  assert.deepEqual(pairs.map(p=>[p.source,p.target]),[['b','c'],['b','d'],['c','d']]);
  assert.ok(pairs.every(p=>p.derived && p.type==='SIMILAR_FORECAST'));
});
test('flow contains only captured links whose endpoints are revealed',()=>{
  const first=scene(graph,{mode:'flow',round:1});
  assert.equal(first.decisions.length,10);
  assert.ok(first.edges.every(e=>e.type==='SEEDED_BY' && graph.edges.includes(e)));
  const final=scene(graph,{mode:'flow',round:3});
  assert.equal(final.decisions.length,30);
  assert.ok(final.edges.every(e=>graph.edges.includes(e)));
});
test('control never receives a peer discussion or a fictitious previous round',()=>{
  const control=scene(graph,{mode:'flow',round:0,control:true});
  assert.equal(control.decisions.length,10);
  assert.ok(control.edges.every(e=>e.type!=='INFLUENCED_BY'));
  const first=graph.nodes.find(n=>n.cohort==='networked'&&n.round===1);
  assert.equal(priorDecision(first,graph),undefined);
  assert.equal(insights(graph,0,true).shift,undefined);
});
test('agreement view is a single round and never mutates the stored graph',()=>{
  const before=JSON.stringify(graph), view=scene(graph,{mode:'agreement',round:2});
  assert.equal(view.nodes.length,10);assert.equal(view.posts.length,0);
  assert.ok(view.nodes.every(n=>n.round===2));
  assert.equal(JSON.stringify(graph),before);
});
test('seed overlap deduplicates multiple paths and rejects inferred links',()=>{
  const g={nodes:[],posts:[{id:'s'}],edges:[
    {source:'a',target:'b',type:'INFLUENCED_BY'},
    {source:'a',target:'c',type:'INFLUENCED_BY'},
    {source:'b',target:'s',type:'SEEDED_BY'},
    {source:'c',target:'s',type:'SEEDED_BY'},
    {source:'c',target:'fake',type:'SEEDED_BY',inferred:true},
    {source:'b',target:'a',type:'INFLUENCED_BY'}]};
  assert.deepEqual([...seedReach('a',g)],['s']);
  assert.deepEqual([...neighborhood('a',g)].sort(),['a','b','c','s']);
});
test('mind-change insight uses the same persona and previous discussion round',()=>{
  const result=insights(graph,3);
  assert.equal(result.shift.prior.persona,result.shift.node.persona);
  assert.equal(result.shift.prior.round,2);
  assert.equal(result.shift.delta,result.shift.node.p_yes-result.shift.prior.p_yes);
  assert.ok(result.sharedPairs.length<=result.pairs.length);
});
test('selecting a seed reveals all recorded downstream rounds, without inferred links',()=>{
  const g={edges:[{source:'a',target:'s',type:'SEEDED_BY'},{source:'b',target:'a',type:'INFLUENCED_BY'},{source:'c',target:'b',type:'INFLUENCED_BY'},{source:'fake',target:'c',type:'INFLUENCED_BY',inferred:true}]};
  assert.deepEqual([...neighborhood('s',g)].sort(),['a','b','c','s']);
});
test('earlier replay rounds never leak future citation counts',()=>{
  const g={nodes:[decision('a',.2,1),decision('b',.3,2)],posts:[],edges:[{source:'b',target:'a',type:'INFLUENCED_BY'}]};
  assert.equal(insights(g,1).cited,null);
  assert.equal(insights(g,2).cited.count,1);
});
test('all three fixtures yield deterministic finite layouts with bounded nodes',()=>{
  for(const fixture of ['viral-fakeout','durable-consensus','polarised-stalemate']){
    const g=JSON.parse(readFileSync(new URL(`../artifacts/${fixture}/browser-graph.json`,import.meta.url))).graph;
    for(const mode of ['flow','agreement','logic'])for(const round of [1,2,3]){
      const view=scene(g,{mode,round}), positions=layout(view,mode,round);
      assert.deepEqual(positions,layout(view,mode,round));
      for(const p of Object.values(positions))assert.ok(Number.isFinite(p.x)&&p.x>=0&&p.x<=860&&Number.isFinite(p.y)&&p.y>=0&&p.y<=620);
      assert.equal(Object.keys(positions).length,view.nodes.length);
    }
  }
});
test('prediction logic view connects market, seeds, control, rounds, judge, and outcome',()=>{
  const enriched={...graph,market:{id:'m',slug:'m',question:'Q?',yes_price:0.4,end_date:'2026-12-09T12:00:00Z'},judge:{id:'judge',model:'deepseek',p_yes:0.75,call:'YES',rationale:'r'},outcome:{y:1,winner:'Yes'}};
  const view=scene(enriched,{mode:'logic'});
  const positions=layout(view,'logic',3);
  assert.ok(view.edges.some(e=>e.type==='WEIGHED' && e.source==='judge-node'));
  assert.ok(view.edges.some(e=>e.type==='RESOLVED_AS' && e.source==='outcome-node'));
  assert.ok(positions['market-node'] && positions['judge-node'] && positions['outcome-node']);
  assert.equal(Object.keys(positions).length, view.nodes.length);
});
test('multi-seed SWARM graphs lay out 16 seeds in two bounded non-overlapping columns',()=>{
  const posts=Array.from({length:16},(_,i)=>({id:`news-${i}`,platform:i<6?'X':'News',text:`Seed ${i}`}));
  const multi={...graph,posts,market:{id:'m',slug:'m',question:'Q?',yes_price:0.4},judge:{id:'judge',model:'haiku',p_yes:0.42,call:'NO',rationale:'r'}};
  for(const mode of ['flow','logic']){
    const view=scene(multi,{mode,round:3});
    const pos=layout(view,mode,3);
    assert.equal(Object.keys(pos).length, view.nodes.length);
    for(const p of Object.values(pos))assert.ok(p.x>=0&&p.x<=860&&p.y>=0&&p.y<=620);
    const seedCoords=posts.map(p=>pos[p.id]);
    assert.equal(new Set(seedCoords.map(c=>c.x)).size,2);
    for(let i=0;i<seedCoords.length;i++)for(let j=i+1;j<seedCoords.length;j++){
      const dy=Math.abs(seedCoords[i].y-seedCoords[j].y), dx=Math.abs(seedCoords[i].x-seedCoords[j].x);
      assert.ok(dx>=60 || dy>=35);
    }
  }
});
