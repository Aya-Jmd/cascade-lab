import React,{useEffect,useState} from 'react';
import {ClipboardCheck,ExternalLink,ShieldCheck} from 'lucide-react';

const label={judge:'Judge',swarm:'Networked swarm',control:'No-peer control',market_blend:'Predeclared market blend'};
const number=value=>value==null?'—':Number(value).toFixed(4);

export default function Evaluation({api}){
 const[items,setItems]=useState([]),[index,setIndex]=useState(0),[error,setError]=useState(''),[loaded,setLoaded]=useState(false);
 useEffect(()=>{let active=true;api('/api/evaluations').then(data=>{if(active){setItems(data.reports);setLoaded(true)}}).catch(e=>{if(active){setError(e.message);setLoaded(true)}});return()=>{active=false}},[]);
 const selected=items[index],report=selected?.report;
 return <>
  <div className="notice"><ShieldCheck size={18}/><span><b>Measure forecasts against outcomes.</b> One market supplies one outcome. Persona calls never increase the number of independent events.</span></div>
  {error&&<div className="error" role="alert">{error}</div>}
  {items.length>0&&<label className="evaluation-select">Evaluation report <select value={index} onChange={e=>setIndex(Number(e.target.value))}>{items.map((item,i)=><option key={item.id} value={i}>{item.id}</option>)}</select></label>}
  {selected?.error&&<div className="error" role="alert">{selected.error}</div>}
  {!report&&<section className="panel evaluation-empty"><ClipboardCheck size={34}/><h2>{loaded?'No prospective report yet':'Reading evaluation reports'}</h2><p>Register the markets and model choices before collecting forecasts. Timestamp the plan, run the experiments, then score confirmed outcomes.</p><ol><li>Seal a fixed evaluation plan</li><li>Timestamp the plan and every forecast</li><li>Review actual outcome timing against primary evidence</li><li>Compare paired Brier losses and inspect calibration</li></ol><a className="secondary" href="https://github.com/Aya-Jmd/cascade-lab/blob/codex/cascade-lab/docs/EVALUATION.md" target="_blank" rel="noreferrer">Open the evaluation guide <ExternalLink size={15}/></a></section>}
  {report&&<>
   <section className="panel methodology"><h2>{report.status==='evidence-of-improvement'?'The primary comparison favors this forecast':report.status==='no-demonstrated-improvement'?'The primary comparison does not establish improvement':'Collecting prospective evidence'}</h2><p>Primary forecast: {label[report.primary]||report.primary}. Eligibility requires preregistration, intact proofs, the fixed runtime models and reviewed outcome timing.</p><div className="audit-metrics"><div><b>{report.eligible_markets}<span> / {report.planned_markets}</span></b><p>eligible markets</p></div><div><b>{report.independent_event_groups}</b><p>event groups for uncertainty</p></div><div><b>{report.excluded.length+report.missing_markets.length+(report.load_failures?.length||0)}</b><p>excluded, missing or unreadable runs</p></div></div></section>
   <section className="panel methodology"><h3>Compared with the frozen market price</h3><p>Negative loss differences favor the candidate. The interval resamples whole event groups. Only the registered primary comparison determines the report status.</p><div className="table-scroll"><table><thead><tr><th>Forecast</th><th>Mean Brier difference</th><th>95% interval</th><th>Event groups</th></tr></thead><tbody>{Object.entries(report.comparisons_vs_market).map(([name,row])=><tr key={name}><td>{label[name]||name}{name===report.primary?' · primary':''}</td><td>{number(row.mean_loss_difference)}</td><td>{row.ci95?row.ci95.map(number).join(' to '):'Insufficient events'}</td><td>{row.events}</td></tr>)}</tbody></table></div></section>
   <section className="panel methodology"><h3>Calibration by probability range</h3><p>A forecast near 70% should succeed about 70% of the time over enough comparable events. Small bins remain descriptive.</p><div className="table-scroll"><table><thead><tr><th>Forecast</th><th>Range</th><th>Mean forecast</th><th>Observed frequency</th><th>Events</th></tr></thead><tbody>{report.reliability_bins.map((row,i)=><tr key={i}><td>{label[row.forecast]||row.forecast}</td><td>{Math.round(row.lower*100)}–{Math.round(row.upper*100)}%</td><td>{(row.mean_probability*100).toFixed(1)}%</td><td>{(row.observed_rate*100).toFixed(1)}%</td><td>{row.events}{row.small_sample?' · small sample':''}</td></tr>)}</tbody></table></div></section>
   <section className="panel methodology"><h3>Evidence gaps and interpretation</h3>{report.excluded.map((row,i)=><p key={'e'+i}><b>{row.slug}</b>: {row.reason}</p>)}{report.missing_markets.map(slug=><p key={slug}><b>{slug}</b>: no submitted run</p>)}{report.load_failures?.map((row,i)=><p key={'l'+i}>{row.reason}</p>)}{report.limitations.map(text=><p key={text}>{text}</p>)}</section>
  </>}
 </>
}
