import React,{useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Network,Database,Play,ShieldCheck,ArrowLeft,LoaderCircle} from 'lucide-react';
import viral from '../../artifacts/viral-fakeout/browser-graph.json';
import durable from '../../artifacts/durable-consensus/browser-graph.json';
import polarised from '../../artifacts/polarised-stalemate/browser-graph.json';
import './style.css';
import './inspector.css';
import DiscussionGraph from './DiscussionGraph.jsx';
import {loadEngine} from './relate-engine.js';

const fixtures=[viral,durable,polarised];
const ENGINE_BYTES=__ENGINE_BYTES__;
const staticDemo=import.meta.env.VITE_STATIC_DEMO==='1';
const wanted=staticDemo?new URLSearchParams(location.search).get('graph'):null;
const repository='https://github.com/Aya-Jmd/cascade-lab/blob/codex/cascade-lab/';
const queries={
 'Hidden influence':"MATCH (d:Decision {group:'networked',round:3})-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost) RETURN s.id AS seed, s.author AS author, count(DISTINCT d) AS final_AIs_reached, count(DISTINCT CASE WHEN origin.id=d.id THEN d.id END) AS cite_it_directly ORDER BY final_AIs_reached DESC, cite_it_directly",
 'Cohort scorecard':"MATCH (d:Decision) RETURN d.group AS cohort, d.round AS round, avg(d.p_yes) AS p_yes, count(d) AS n ORDER BY round",
 'Trace seed influence':"MATCH (d:Decision)-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost) WHERE d.group='networked' RETURN DISTINCT d.id AS id, origin.id AS origin, s.id AS seed, d.round AS round LIMIT 100",
 'Most cited decisions':"MATCH (d:Decision)<-[:INFLUENCED_BY]-(other:Decision) RETURN d.id AS id, d.archetype AS archetype, count(other) AS citations ORDER BY citations DESC LIMIT 5",
 'Shared seed reach':"MATCH (d:Decision {group:'networked',round:3})-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost) RETURN s.id AS seed, count(DISTINCT d) AS final_decisions ORDER BY final_decisions DESC",
 'Control has zero peer links':"MATCH (d:Decision {group:'control'})-[:INFLUENCED_BY]->(peer) RETURN count(*) AS peer_links",
 'Judge synthesis':"MATCH (j:Judge)-[:WEIGHED]->(d:Decision) RETURN j.call AS call, j.final_p_yes AS judge_p_yes, avg(d.p_yes) AS r3_mean, count(d) AS weighed_decisions"
};
function App(){
 const[items,setItems]=useState(fixtures),[index,setIndex]=useState(0),[query,setQuery]=useState(queries['Hidden influence']),[result,setResult]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(true),[ready,setReady]=useState(false),[dbGraph,setDbGraph]=useState(null),[notice,setNotice]=useState(''),[listed,setListed]=useState(!wanted),[received,setReceived]=useState(0),[attempt,setAttempt]=useState(0);
 const worker=useRef(null),timer=useRef(null),selected=items[index]||fixtures[0];
 useEffect(()=>{
  let active=true;
  if(staticDemo){
   // Only graphs listed in the published index can be opened by a link.
   fetch('./graphs/index.json').then(r=>{if(!r.ok)throw Error('The list of real predictions could not be loaded.');return r.json()}).then(list=>{
    if(!active)return;
    const all=[...fixtures,...list.map(r=>({...r,remote:true}))];
    setItems(all);
    if(wanted){const found=all.findIndex(r=>r.id===wanted);if(found<0)setNotice('No published graph is named “'+wanted+'”. Showing an example instead.');else setIndex(found)}
   }).catch(e=>{if(active)setNotice(e.message)}).finally(()=>{if(active)setListed(true)});
   return()=>{active=false};
  }
  fetch('/api/state').then(r=>r.ok?r.json():null).then(s=>{
   if(!active||!s?.runs?.length)return;
   setItems(s.runs.map(r=>({id:r.id,title:r.title,provenance:r.provenance,local:true})));
  }).catch(()=>{});
  return()=>{active=false};
 },[]);
 useEffect(()=>{
  // Wait for the list when a link names a graph, instead of loading an example first.
  if(!listed)return;
  let active=true;
  setBusy(true);setReady(false);setDbGraph(null);setError('');setResult(null);
  const startWorker=async graphPayload=>{
   const engine=await loadEngine(setReceived);
   if(!active)return;
   const w=new Worker(new URL('./inspector-worker.js',import.meta.url),{type:'module'});worker.current=w;
   w.onmessage=({data})=>{clearTimeout(timer.current);if(data.type==='ready'){setDbGraph(data.graph);setReady(true);setBusy(false);setResult(null)}else if(data.type==='result'){setResult(data.result);setDbGraph(previous=>JSON.stringify(previous)===JSON.stringify(data.graph)?previous:data.graph);setBusy(false)}else if(data.type==='projection_error'){setResult(data.result);setDbGraph(null);setError(data.error);setBusy(false)}else{setError(data.error);setBusy(false)}};
   w.onerror=e=>{setError(e.message||'WASM worker failed');setBusy(false)};
   w.postMessage({type:'load',engine,graph:graphPayload});
   timer.current=setTimeout(()=>{w.terminate();setError('The graph took more than a minute to build in this browser.');setBusy(false)},60000);
  };
  if(selected.remote)history.replaceState(null,'','?graph='+selected.id);
  else if(staticDemo&&items.length>fixtures.length)history.replaceState(null,'',location.pathname);
  const fail=e=>{if(active){setError(e.message||'This graph could not be loaded.');setBusy(false)}};
  if((selected.local||selected.remote)&&!selected.graph){
   fetch(selected.remote?'./graphs/'+selected.id+'.json':'/api/runs/'+selected.id).then(r=>{if(!r.ok)throw Error('This graph could not be loaded.');return r.json()}).then(d=>{
    if(!active)return;
    return startWorker(selected.remote?d:d.graph);
   }).catch(fail);
  }else{
   startWorker(selected.graph).catch(fail);
  }
  return()=>{active=false;clearTimeout(timer.current);worker.current?.terminate()};
 },[selected.id,selected.local,selected.remote,listed,attempt]);
 const run=()=>{setBusy(true);setError('');worker.current.postMessage({type:'query',query});timer.current=setTimeout(()=>{worker.current.terminate();setError('Query exceeded five seconds; the worker was terminated. Select a cartridge to start a fresh sandbox.');setReady(false);setBusy(false)},5000)};
 const ids=new Set(result?.rows?.flatMap(r=>Object.values(r).filter(v=>typeof v==='string'&&(v.startsWith('networked-')||v.startsWith('control-')||v.startsWith('seed-')||v.startsWith('comment-')||v.startsWith('x-')||v.startsWith('news-')||v.startsWith('newsletter-')||v.startsWith('web-'))))||[]);
 return <div className="inspector-shell"><header><a href={staticDemo?"./":"/"} className="brand"><span className="brand-mark"><Network size={24}/></span><span>cascade<span className="brand-lab">lab</span></span></a><span className="badge green">Relate 1.5 · WebAssembly</span><a href={staticDemo?"https://relatedb.ai/docs/":"/"} className="secondary"><ArrowLeft size={15}/>{staticDemo?"Relate documentation":"Workspace"}</a></header><div className="inspector-body"><div className="eyebrow">THE DATABASE IS IN YOUR BROWSER.</div><h1>Open the graph. Ask it yourself.</h1><p>Real Cypher, real Relate, no Python or API keys. Each cartridge loads into a bounded Web Worker sandbox.</p><div className="notice"><ShieldCheck size={17}/>{selected.remote?<span>Real prediction, exported from its <a href={repository+selected.store}>run.rl Relate store</a>. Post text is replaced by links to the source. Not evidence of forecasting skill.</span>:staticDemo?'Fictional example exported from a committed .rl store. Pick a real prediction from the list below.':'Loaded from your local Relate cartridges into the browser WASM Cypher sandbox. Synthetic replays remain explicitly labelled.'}</div>{notice&&<div className="error" role="alert">{notice}</div>}<div className="inspector-tabs">{items.slice(0,staticDemo?fixtures.length:12).map((f,i)=><button key={f.id} onClick={()=>setIndex(i)} className={index===i?'selected':''}>{f.id.replaceAll('-',' ')}</button>)}{items.length>(staticDemo?fixtures.length:12)&&<select aria-label="All cartridges" value={index} onChange={e=>setIndex(Number(e.target.value))}>{items.map((f,i)=><option key={f.id} value={i}>{f.provenance==='synthetic-fixture'?`Example: ${f.id.replaceAll('-',' ')}`:f.remote?f.title:`${f.id} — ${(f.title||'').slice(0,48)}`}</option>)}</select>}</div>{selected.remote&&<p className="open-neo4j"><a className="primary" href={'./browser.html?graph='+encodeURIComponent(selected.id)}><Database size={16}/>Open in Neo4j Browser</a> The full graph with every Neo4j Browser feature. Nothing to install.</p>}<div className="inspector-grid"><section className="panel inspector-editor"><div className="panel-heading"><h3><Database size={18}/>Cypher workbench</h3><span className={'badge '+(ready?'green':'')}>{ready?'WASM ready':'Loading engine'}</span></div><label>Query recipe<select aria-label="Query recipe" onChange={e=>setQuery(queries[e.target.value])}>{Object.keys(queries).map(n=><option key={n}>{n}</option>)}</select></label><label>Cypher statement<textarea aria-label="Cypher statement" spellCheck={false} value={query} onChange={e=>setQuery(e.target.value)}/></label><div className="inspector-actions"><small>Local in-memory sandbox · 5 s query limit</small><button className="primary" onClick={run} disabled={!ready||busy}>{busy?<LoaderCircle size={16} className="spin"/>:<Play size={16}/>}Run Cypher</button></div>{error&&<div className="error" role="alert">{error}</div>}<div className="result-heading"><h3>Query result</h3><small>{result?`${result.rows.length} rows · ${result.elapsed_ms.toFixed(2)} ms in engine`:'Run the displayed query to see its results'}</small></div>{result&&<div className="inspector-table"><table><thead><tr>{result.columns.map(c=><th key={c}>{c}</th>)}</tr></thead><tbody>{result.rows.map((r,i)=><tr key={i}>{result.columns.map(c=><td key={c}>{typeof r[c]==='number'?Number(r[c].toFixed(5)):JSON.stringify(r[c])}</td>)}</tr>)}</tbody></table></div>}</section><section className="panel inspector-graph"><div className="panel-heading"><h3><Network size={18}/>AI discussion explorer</h3><small>30 networked decisions</small></div><div key={selected.id}>{dbGraph?<DiscussionGraph claim={selected.title} graph={dbGraph} highlighted={[...ids].some(id=>/^(networked|control)-/.test(id))?[...ids]:[]} initialMode={selected.remote?'flow':'agreement'}/>:<p className="dg-loading" role="status">{error?<>{error} <button className="secondary" onClick={()=>setAttempt(n=>n+1)}>Try again</button></>:!received?'Starting…':received>=ENGINE_BYTES?'Building the graph in Relate…':`Downloading the Relate database (first visit only): ${(received/1e6).toFixed(1)} of ${(ENGINE_BYTES/1e6).toFixed(1)} MB`}</p>}</div><p>The visual graph is read back from the running Relate WASM database. Query results containing decision IDs also highlight the explorer. Click a source to see which AIs cite it. Switch to Information flow or Prediction logic to trace citations and Judge synthesis.</p></section></div><p className="footnote">This inspector rebuilds a bounded JSON graph projection in Relate WASM. It does not open the native .rl binary directly. Edits are ephemeral; switching cartridges restores the original projection.</p></div></div>
}
createRoot(document.getElementById('root')).render(<App/>);
