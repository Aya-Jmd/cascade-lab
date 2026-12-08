import React,{useEffect,useState} from 'react';
import {CalendarClock,ShieldCheck,KeyRound,Play,RefreshCw,FileCheck2,ExternalLink,Pause,Network} from 'lucide-react';
import './prediction-batch.css';

function tomorrowParis(){const now=new Date();const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Paris',year:'numeric',month:'2-digit',day:'2-digit'}).format(now);const next=new Date(day+'T12:00:00Z');next.setUTCDate(next.getUTCDate()+1);return next.toISOString().slice(0,10)}
const pct=x=>x==null?'—':`${(x*100).toFixed(1)}%`;

function BatchAuditGraph({batchGraph,onOpenRun}){
 if(!batchGraph||!batchGraph.forecasts?.length)return null;
 const {batch,forecasts,timestamps,outcomes}=batchGraph;
 const tsById=new Map((timestamps||[]).map(t=>[t.forecast_id,t]));
 const outById=new Map((outcomes||[]).map(o=>[o.forecast_id,o]));
 const runBySlug=new Map((batch.markets||[]).map(m=>[m.slug,m.run_id]));
 const rows=forecasts;
 const height=Math.max(260,80+rows.length*48);
 const yesCount=forecasts.filter(f=>f.choice==='YES').length;
 const avgEdge=forecasts.reduce((acc,f)=>acc+Math.abs((f.p_yes_ppm-(f.market_p_yes_ppm??f.p_yes_ppm))/1_000_000),0)/forecasts.length;
 return <section className="panel pb-graph">
  <div className="panel-heading"><h3><Network size={18}/>Batch Relate Graph (<code>audit.rl</code>)</h3><span className="badge green">{forecasts.length} Forecast nodes</span></div>
  <div className="pb-counts"><span><b>{yesCount} YES / {forecasts.length-yesCount} NO</b>Judge calls across batch</span><span><b>{(avgEdge*100).toFixed(1)} pp</b>Mean |Judge − Market|</span><span><b>{timestamps?.length||0}/{forecasts.length}</b>Rekor timestamps</span></div>
  <p>Read-only Cypher view of <code>audit.rl</code>: Frozen Market → Judge Forecast (vs Control &amp; Swarm R3) → Public Timestamp / Observed Outcome. Click any Forecast node to inspect its full 40-persona Relate graph.</p>
  <div className="pb-svg-wrap">
   <svg viewBox={`0 0 940 ${height}`} width="100%" role="img" aria-label="Relate batch forecast graph">
    <rect width="100%" height="100%" fill="#0d1520" rx="8"/>
    <text x="95" y="28" fill="#8fa6c2" fontSize="11" textAnchor="middle">MARKET</text>
    <text x="395" y="28" fill="#8fa6c2" fontSize="11" textAnchor="middle">JUDGE FORECAST (RELATE)</text>
    <text x="665" y="28" fill="#8fa6c2" fontSize="11" textAnchor="middle">SWARM vs CTRL</text>
    <text x="845" y="28" fill="#8fa6c2" fontSize="11" textAnchor="middle">PROOF / OUTCOME</text>
    {rows.map((f,i)=>{
     const y=62+i*48;
     const mp=(f.market_p_yes_ppm??500000)/1_000_000, jp=f.p_yes_ppm/1_000_000;
     const cp=f.control_mean_ppm!=null?f.control_mean_ppm/1_000_000:null;
     const fp=f.final_mean_ppm!=null?f.final_mean_ppm/1_000_000:null;
     const ts=tsById.get(f.id), out=outById.get(f.id), runId=runBySlug.get(f.slug);
     const callColor=f.choice==='YES'?'#d1ef86':'#e59f8d';
     return <g key={f.id}>
      <line x1="150" y1={y} x2="250" y2={y} stroke="#47617f" strokeWidth="1.5"/>
      <line x1="540" y1={y} x2="775" y2={y} stroke={ts?'#79a86a':'#3b4b5e'} strokeDasharray={ts?undefined:'4 4'} strokeWidth="1.5"/>
      <rect x="20" y={y-15} width="130" height="30" rx="6" fill="#152235" stroke="#8eb9ff"/>
      <text x="85" y={y+4} fill="#dbe6f5" fontSize="11" textAnchor="middle">Mkt {pct(mp)}</text>
      <g className="pb-graph-node" onClick={()=>runId&&onOpenRun(runId)} style={{cursor:runId?'pointer':'default'}}>
       <rect x="250" y={y-17} width="290" height="34" rx="7" fill="#172821" stroke={callColor} strokeWidth="1.8"/>
       <text x="262" y={y+4} fill={callColor} fontSize="12" fontWeight="bold">{f.choice} {pct(jp)}</text>
       <text x="352" y={y+4} fill="#d7e4f4" fontSize="11">{(f.question||f.slug).slice(0,26)}{(f.question||f.slug).length>26?'…':''}</text>
      </g>
      <text x="665" y={y+4} fill="#9eb2ca" fontSize="11" textAnchor="middle">R3 {pct(fp)} · C {pct(cp)}</text>
      <rect x="775" y={y-15} width="145" height="30" rx="6" fill="#16212e" stroke={out?'#d1ef86':ts?'#8eb9ff':'#48576a'}/>
      <text x="847" y={y+4} fill="#cfe0f2" fontSize="11" textAnchor="middle">{out?`Settled y=${out.y}`:ts?'Rekor verified':'Ed25519 sealed'}</text>
     </g>;
    })}
   </svg>
  </div>
 </section>;
}

export default function PredictionBatch({api,state,setPage,onOpenRun}){
 const[view,setView]=useState({batches:[],sandbase:{configured:false}}),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 const[key,setKey]=useState(''),[budget,setBudget]=useState(100),[quota,setQuota]=useState(false),[persist,setPersist]=useState(false);
 const[mode,setMode]=useState('rolling16'),[date,setDate]=useState(tomorrowParis),[limit,setLimit]=useState(20);
 const[provider,setProvider]=useState(()=>state.sandbase?.configured?'sandbase':'antinuous'),[includeX,setIncludeX]=useState(true),[includeNews,setIncludeNews]=useState(true),[includeWeb,setIncludeWeb]=useState(false),[includeComments,setIncludeComments]=useState(false),[useRoster,setUseRoster]=useState(false);
 const[publish,setPublish]=useState(false),[localOnly,setLocalOnly]=useState(true),[included,setIncluded]=useState(false),[checkSource,setCheckSource]=useState('auto'),[results,setResults]=useState(null);
 const[selectedId,setSelectedId]=useState(''),[batchGraph,setBatchGraph]=useState(null);
 const refresh=async()=>{const v=await api('/api/prediction-batches');setView(v);if(v.batches?.length&&!selectedId)setSelectedId(v.batches[0].id);return v};
 useEffect(()=>{let active=true;const load=()=>api('/api/prediction-batches').then(v=>{if(active){setView(v);if(v.batches?.length)setSelectedId(prev=>prev||v.batches[0].id)}}).catch(e=>{if(active)setError(e.message)});load();const timer=setInterval(load,4000);return()=>{active=false;clearInterval(timer)}},[]);
 const batch=view.batches.find(b=>b.id===selectedId)||(mode==='date'?view.batches.find(b=>b.id===date):view.batches[0]),active=view.batches.some(b=>b.state==='running');
 useEffect(()=>{if(!batch?.id){setBatchGraph(null);return}let activeReq=true;api('/api/prediction-batches/graph/'+batch.id).then(g=>{if(activeReq)setBatchGraph(g)}).catch(()=>{if(activeReq)setBatchGraph(null)});return()=>{activeReq=false}},[batch?.id,batch?.markets?.filter(m=>m.state==='complete').length,batch?.updated_at,results?.checked_at]);
 const act=async fn=>{setBusy(true);setError('');try{await fn();await refresh()}catch(e){setError(e.message)}finally{setBusy(false)}};
 return <div className="prediction-batch">
  {error&&<div className="error" role="alert">{error}</div>}
  <div className="notice"><CalendarClock size={18}/><span>Experimental prospective market predictions with zero real-money trading. Rolling window targets bets ending between today after 4pm and tomorrow by 4pm (Europe/Paris).</span></div>
  <section className="panel pb-provider"><div className="panel-heading"><h3><KeyRound size={18}/>SandBase Polymarket + X Data Gateway</h3><span className="badge">{view.sandbase.configured?'Configured':'Key required'}</span></div>
   <p>Server-side gateway for Polymarket metadata, optional X/Twitter chatter (<code>twitter/web/search-timeline</code>), and optional SandBase LLM calls. Credentials never enter the browser.</p>
   <form onSubmit={e=>{e.preventDefault();act(async()=>{await api('/api/sandbase/configure',{api_key:key||undefined,free_calls:Number(budget),free_allowance_confirmed:quota,persist});setKey('')})}}>
    <div className="two-fields"><label>SandBase API Key<input type="password" autoComplete="off" value={key} onChange={e=>setKey(e.target.value)} placeholder={view.sandbase.configured?'Existing server key retained':'Paste key here (never in chat)'}/></label><label>Daily data API call cap (UTC)<input type="number" min="0" max="100" value={budget} onChange={e=>setBudget(e.target.value)} required/></label></div>
    <label className="checkbox"><input type="checkbox" checked={quota} onChange={e=>setQuota(e.target.checked)}/>I confirmed my SandBase free data quota in SandBase Console.</label>
    <label className="checkbox"><input type="checkbox" checked={persist} onChange={e=>setPersist(e.target.checked)}/>Save preferences in local ignored <code>.secrets/sandbase.json</code>.</label>
    <button className="primary" disabled={busy||state.replay||!quota||(!key&&!view.sandbase.configured)}>Configure SandBase</button>
   </form>{view.sandbase.configured&&<p className="footnote">{view.sandbase.remaining_local_calls} local data calls remaining today ({view.sandbase.daily_limit} cap).</p>}
  </section>
  <section className="panel pb-prepare"><div className="panel-heading"><h3><CalendarClock size={18}/>Select Markets &amp; Freeze Protocol</h3><span className="badge">Target 15–20 bets</span></div>
   <p>Filters open binary markets in the chosen window, prioritizes uncertain contracts, diversifies event families, and freezes the selection before inference.</p>
   <div className="two-fields">
    <label>Selection window<select value={mode} onChange={e=>setMode(e.target.value)}><option value="rolling16">Today after 4pm → Tomorrow 4pm (Paris)</option><option value="date">Specific Paris calendar date</option></select></label>
    <label>Provider<select value={provider} onChange={e=>setProvider(e.target.value)}><option value="sandbase">SandBase ({state.sandbase_models?.persona||'deepseek/deepseek-v4.1-flash:free'})</option><option value="antinuous">Antinuous ({state.models?.persona||'configure in Connections'})</option></select></label>
   </div>
   <div className="button-row">
    {mode==='date'&&<label>Paris date<input aria-label="Date des marchés" type="date" value={date} onChange={e=>{setDate(e.target.value);setResults(null)}}/></label>}
    <label>Max bets<input type="number" min="1" max="30" value={limit} onChange={e=>setLimit(e.target.value)}/></label>
    <button className="secondary" disabled={busy||state.replay||!view.sandbase.configured||active} onClick={()=>act(async()=>{const roster=provider==='sandbase'&&useRoster?state.default_swarm_roster:null;const created=await api('/api/prediction-batches/prepare',{mode,date:mode==='date'?date:undefined,limit:Number(limit),provider,persona_model:roster?.persona_default,judge_model:roster?.judge,model_roster:roster?.model_roster,include_x:includeX,include_news:includeNews,include_web:includeWeb,include_comments:includeComments});setSelectedId(created.id)})}>Prepare selection</button>
   </div>
   {provider==='sandbase'&&state.default_swarm_roster?.model_roster&&<label className="checkbox"><input type="checkbox" checked={useRoster} onChange={e=>setUseRoster(e.target.checked)}/>Use 7-vendor SWARM <code>model_roster</code> (10 distinct roles + <code>{state.default_swarm_roster.judge}</code> judge).</label>}
   <label className="checkbox"><input type="checkbox" checked={includeX} onChange={e=>setIncludeX(e.target.checked)}/>Capture real X/Twitter trends (<code>twitter/web/search-timeline</code>) into <code>SocialPost</code> nodes.</label>
   <label className="checkbox"><input type="checkbox" checked={includeNews} onChange={e=>setIncludeNews(e.target.checked)}/>Capture public News &amp; Newsletter RSS articles (zero SandBase quota).</label>
   <label className="checkbox"><input type="checkbox" checked={includeWeb} onChange={e=>setIncludeWeb(e.target.checked)}/>Also capture SandBase Tavily web/newsletter search (uses SandBase quota).</label>
   <label className="checkbox"><input type="checkbox" checked={includeComments} onChange={e=>setIncludeComments(e.target.checked)}/>Also include public Polymarket comments for each selected market.</label>
  </section>
  {view.batches.length>0&&<div className="button-row"><label>Selected batch <select value={batch?.id||''} onChange={e=>{setSelectedId(e.target.value);setResults(null)}}>{view.batches.map(b=><option key={b.id} value={b.id}>{b.id} ({b.provider||'antinuous'} · {b.markets?.length||0} bets)</option>)}</select></label></div>}
  {batch&&<section className="panel pb-run"><div className="panel-heading"><h3><ShieldCheck size={18}/>Batch {batch.id}</h3><span className="badge">{batch.state}</span></div><p role="status">{batch.message}</p><div className="pb-counts"><span><b>{batch.markets?.filter(m=>m.state==='complete').length||0}/{batch.markets?.length||0}</b> sealed predictions</span><span><b>{batch.nominal_model_calls}</b> planned LLM calls</span><span><b>{batch.provider||'antinuous'}</b> ({batch.model_roster?`${new Set(Object.values(batch.model_roster)).size} models / ${batch.models?.judge} judge`:batch.models?.persona})</span></div>
   <details><summary>Protocol SHA-256{batch.model_roster?' · 7-vendor SWARM roster':''} &amp; selection rules</summary><code>{batch.protocol_sha256}</code>{batch.model_roster&&<pre>{JSON.stringify({models:batch.models,model_roster:batch.model_roster},null,2)}</pre>}<pre>{JSON.stringify(batch.selection,null,2)}</pre></details>
   <label className="checkbox"><input type="checkbox" checked={publish} onChange={e=>{setPublish(e.target.checked);if(e.target.checked)setLocalOnly(false)}}/>Publish hash-only SHA-256 + ephemeral signature to Sigstore Rekor (protocol + {batch.markets?.length} forecasts).</label>
   <label className="checkbox"><input type="checkbox" checked={localOnly} onChange={e=>{setLocalOnly(e.target.checked);if(e.target.checked)setPublish(false)}}/>Seal locally with Ed25519 + Relate graph only (no external Rekor publication).</label>
   <label className="checkbox"><input type="checkbox" checked={included} onChange={e=>setIncluded(e.target.checked)}/>I confirmed my provider allowance covers this batch.</label>
   <div className="button-row"><button className="primary" disabled={busy||active||state.replay||!included||(!publish&&!localOnly)||batch.state==='complete'||((batch.provider||'antinuous')==='antinuous'&&(!state.connected||!state.configured))} onClick={()=>act(()=>api('/api/prediction-batches/start',{date:batch.id,publish_hashes:publish,local_only:localOnly,included_allowance_confirmed:included}))}><Play size={16}/>Run or resume batch</button><button className="secondary" disabled={busy||!active} onClick={()=>act(()=>api('/api/prediction-batches/cancel',{}))}><Pause size={16}/>Pause</button><label>Outcome source<select value={checkSource} onChange={e=>setCheckSource(e.target.value)}><option value="auto">Auto (SandBase → Gamma fallback)</option><option value="gamma">Public Polymarket Gamma (no quota)</option><option value="sandbase">SandBase only</option></select></label><button className="secondary" disabled={busy||active||state.replay||(checkSource==='sandbase'&&!view.sandbase.configured)} onClick={()=>act(async()=>setResults(await api('/api/prediction-batches/check',{date:batch.id,source:checkSource})))}><RefreshCw size={16}/>Check outcomes</button></div>
   <div className="pb-table"><table><thead><tr><th>Market</th><th>Ends (Paris)</th><th>Status</th><th>Evidence</th></tr></thead><tbody>{batch.markets?.map(m=><tr key={m.slug}><td><b>{m.question}</b><small>{m.slug}</small></td><td>{new Date(m.endDate).toLocaleString('en-GB',{timeZone:'Europe/Paris'})}</td><td>{m.state}{m.error&&<small style={{color:'#e59f8d'}}>{m.error}</small>}</td><td>{m.state==='complete'&&<><button className="text-button" onClick={()=>onOpenRun(m.run_id)}>Open Relate graph</button><a href={`/api/prediction-batches/file/${batch.id}/${m.slug}/graph.svg`} target="_blank" rel="noreferrer">SVG Snapshot <ExternalLink size={12}/></a>{m.timestamp_url&&<a href={m.timestamp_url} target="_blank" rel="noreferrer">Rekor proof</a>}</>}</td></tr>)}</tbody></table></div>
   <p className="footnote">Artifacts live in <code>PREDICTIONS/{batch.id}/</code>: frozen <code>snapshot.json</code>, <code>decisions.json</code>, <code>run.rl</code>, Ed25519 <code>proof.json</code>, <code>graph.svg</code>, <code>README.md</code>, and batch <code>audit.rl</code>.</p>
  </section>}
  <BatchAuditGraph batchGraph={batchGraph} onOpenRun={onOpenRun}/>
  {results&&<section className="panel pb-results"><div className="panel-heading"><h3><FileCheck2 size={18}/>Outcome check</h3><span className="badge">{results.resolved}/{results.planned} settled</span></div><p>{results.resolved}/{results.planned} settled. {results.correct} correct.{results.hit_rate!==null&&` Descriptive hit rate: ${(results.hit_rate*100).toFixed(1)}%.`}{results.mean_brier!==null&&` Mean Brier — Judge: ${results.mean_brier.toFixed(4)} · Market: ${results.mean_market_brier.toFixed(4)}.`}</p><div className="pb-table"><table><thead><tr><th>Market</th><th>Status</th><th>Outcome y</th><th>Judge</th><th>Market</th><th>Brier (Judge / Mkt)</th><th>Source</th></tr></thead><tbody>{(results.rows||[]).map(r=><tr key={r.slug}><td><b>{r.question||r.slug}</b><small>{r.slug}</small></td><td>{r.status}{r.reason&&<small style={{color:'#e59f8d'}}>{r.reason}</small>}</td><td>{r.y??'—'}</td><td>{r.prediction?`${r.prediction} ${pct(r.p_yes)}`:'—'}</td><td>{r.market_p_yes!=null?pct(r.market_p_yes):'—'}</td><td>{r.brier!=null?`${r.brier.toFixed(4)} / ${r.market_brier.toFixed(4)}`:'—'}</td><td>{r.resolution_source||'—'}</td></tr>)}</tbody></table></div><details><summary>Full outcome report JSON</summary><pre>{JSON.stringify(results,null,2)}</pre></details></section>}
 </div>
}
