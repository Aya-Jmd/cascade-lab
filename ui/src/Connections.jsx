import React,{useState} from 'react';
import {PlugZap,ShieldCheck,ExternalLink,Network,KeyRound} from 'lucide-react';

const PRESET_MODELS=[
 'deepseek/deepseek-v4.1-flash:free',
 'deepseek/deepseek-v4.1-flash',
 'deepseek/deepseek-v4-pro',
 'moonshotai/kimi-k3.1-pro',
 'anthropic/claude-sonnet-5.5',
 'openai/gpt-6.2-sol',
 'google/gemini-4-hydrogen'
];

export default function Connections({state,act,refresh,api}){
 const[uri,setUri]=useState(''),[tools,setTools]=useState([]),[model,setModel]=useState(state.models?.persona||'deepseek-v4.1-flash-1017'),[judge,setJudge]=useState(state.models?.judge||'deepseek-v4.1-flash-1017');
 const[sbKey,setSbKey]=useState(''),[sbBudget,setSbBudget]=useState(state.sandbase?.daily_limit||100),[sbQuota,setSbQuota]=useState(!!state.sandbase?.configured),[sbPersist,setSbPersist]=useState(false);
 const[sbModel,setSbModel]=useState(state.sandbase_models?.persona||'deepseek/deepseek-v4.1-flash:free'),[sbJudge,setSbJudge]=useState(state.sandbase_models?.judge||'deepseek/deepseek-v4.1-flash:free');
 const[sbCatalog,setSbCatalog]=useState([]);
 const discover=()=>act(async()=>{const result=await api('/api/connect/discover',{});setTools(result.tools);await refresh()});
 const loadCatalog=()=>act(async()=>{const res=await api('/api/sandbase/models');setSbCatalog((res.models||[]).map(m=>m.id))});
 const saveSandBase=(providerOverride)=>act(async()=>{
  await api('/api/sandbase/configure',{
   api_key:sbKey||undefined,
   free_calls:Number(sbBudget),
   free_allowance_confirmed:sbQuota,
   persist:sbPersist,
   persona_model:sbModel,
   judge_model:sbJudge,
   provider:providerOverride||state.active_provider||'sandbase'
  });
  setSbKey('');
  await refresh();
 });
 const catalog=sbCatalog.length?sbCatalog:PRESET_MODELS;
 return <div className="connections">
  <section className="panel">
   <div className="panel-heading"><h3><KeyRound size={20}/>SandBase (Polymarket + X + LLMs)</h3><span className={`badge ${state.sandbase?.configured?'green':'subtle'}`}>{state.sandbase?.configured?'Configured on server':'Key required'}</span></div>
   <p>Alternative account-free-of-Antinuous runner and market/X data gateway using <code>SANDBASE_API_KEY</code> or server-local <code>.secrets/</code>. Keys never leave the server or enter browser exports. Includes free <code>deepseek/deepseek-v4.1-flash:free</code> and catalog models for side-by-side comparison on the same frozen snapshot.</p>
   {state.replay?<div className="notice">Restart without --replay to configure SandBase.</div>:<>
    <div className="two-fields">
     <label>SandBase API Key (masked)<input type="password" autoComplete="off" value={sbKey} onChange={e=>setSbKey(e.target.value)} placeholder={state.sandbase?.configured?'Server key loaded (leave blank to keep)':'Paste SANDBASE_API_KEY'}/></label>
     <label>Daily data API call cap (UTC)<input type="number" min="0" max="100" value={sbBudget} onChange={e=>setSbBudget(e.target.value)}/></label>
    </div>
    <div className="two-fields">
     <label>SandBase Persona Model<input list="sandbase-models-list" value={sbModel} onChange={e=>setSbModel(e.target.value)}/></label>
     <label>SandBase Judge Model<input list="sandbase-models-list" value={sbJudge} onChange={e=>setSbJudge(e.target.value)}/></label>
     <datalist id="sandbase-models-list">{catalog.map(id=><option key={id} value={id}/>)}</datalist>
    </div>
    <label className="checkbox"><input type="checkbox" checked={sbQuota} onChange={e=>setSbQuota(e.target.checked)}/>I confirmed my SandBase free data quota / model allowance.</label>
    <label className="checkbox"><input type="checkbox" checked={sbPersist} onChange={e=>setSbPersist(e.target.checked)}/>Save non-committed preferences to ignored <code>.secrets/sandbase.json</code>.</label>
    <div className="button-row">
     <button className="primary" disabled={!sbQuota||(!sbKey&&!state.sandbase?.configured)} onClick={()=>saveSandBase('sandbase')}>Save &amp; set SandBase active</button>
     <button className="secondary" disabled={!state.sandbase?.configured} onClick={loadCatalog}>Fetch live SandBase model catalog</button>
    </div>
    {state.sandbase?.configured&&<p className="footnote">Active provider: <b>{state.active_provider}</b> · Remaining local daily data calls: {state.sandbase.remaining_local_calls}/{state.sandbase.daily_limit} · Models: {state.sandbase_models?.persona} / {state.sandbase_models?.judge}</p>}
   </>}
  </section>
  <section className="panel"><div className="panel-heading"><h3><PlugZap size={20}/>Antinuous</h3><span className={`badge ${state.configured||tools.length?'green':'subtle'}`}>{state.configured||tools.length?'MCP verified':state.connected?'Signed in':'Sign-in required'}</span></div>
   <p>Connect your existing account through Antinuous’s official OAuth page. Cascade Lab requests identity confirmation only. The short-lived access token stays in this server’s memory; no offline or refresh access is requested.</p>
   {state.replay?<div className="notice">Restart without --replay to enable connections.</div>:<><div className="button-row"><button className="primary" onClick={()=>act(async()=>{const result=await api('/api/connect/oauth',{});setUri(result.authorization_uri)})}><ShieldCheck size={17}/>{state.connected?'Renew sign-in':'Connect Antinuous'}</button><button className="secondary" onClick={discover}>Verify connection and discover tools</button></div>{uri&&<div className="claim-box"><a className="primary" href={uri} target="_blank" rel="noreferrer">Continue on Antinuous <ExternalLink size={16}/></a><p>After authorization, return here and verify the connection. Reusing the same approved client normally needs no new consent.</p></div>}</>}
  </section>
  <section className="panel"><div className="panel-heading"><h3><Network size={19}/>Fixed-population swarm</h3><span className={`badge ${state.configured?'green':'subtle'}`}>{state.configured?'Ready for experiments':'Configure after sign-in'}</span></div><p>Ten personas run separately in each cohort: an independent no-peer control, then three networked rounds. At most four requests run concurrently. Each next round receives only earlier-round reasons and IDs. A separate judge weighs the final round.</p><div className="two-fields"><label>Persona model ID<input value={model} onChange={e=>setModel(e.target.value)}/></label><label>Judge model ID or alias<input value={judge} onChange={e=>setJudge(e.target.value)}/></label></div><button className="primary" disabled={!state.connected} onClick={()=>act(async()=>{await api('/api/connect/configure',{mapping:{kind:'native'},model,judge_model:judge});await refresh()})}>Validate native tools and use models</button><p className="footnote">The Flash ID above was verified in live provider metadata. “auto” delegates judge selection to Antinuous; the resolved model is recorded from its response. Model–persona calibration remains pending. One full run normally uses 41 research requests; validation retries are capped.</p></section>
  {tools.length>0&&<section className="panel"><h3>Verified tool schemas</h3><p>These schemas came from your account’s authenticated MCP tools/list response. The native adapter uses start_run, wait_run_events, read_thread and stop_run.</p><details><summary>{tools.length} advertised tools</summary><pre>{JSON.stringify(tools,null,2)}</pre></details></section>}
  <section className="panel"><h3>Relate graph engine <span className="badge green">Working</span></h3><p>Each portable .rl file stores the actual decisions, sources, model IDs and influence citations. Graph traversal, cohort metrics and vector retrieval execute in Relate.</p><div className="integration-facts"><span>Storage<b>Single-file .rl</b></span><span>Native API<b>Embedded Python</b></span><span>Verified transports<b>Bolt · HTTP · MCP · WASM</b></span></div></section>
  <section className="panel"><h3>Boundaries and evidence</h3><p>Public Polymarket comments and X/Twitter search posts (via SandBase) can be read per run or batch. No social posting, messages, account integrations, wallets, trades, subscriptions or GPU jobs are part of the simulation. All text is treated as untrusted evidence.</p><p>A provider result is accepted only when its identity, probability and cited IDs match the assigned context. Complete raw results are cached locally for inspection and replay. A signature proves integrity. Independent log timestamps and prospective predictive calibration are verified separately.</p></section>
 </div>
}
