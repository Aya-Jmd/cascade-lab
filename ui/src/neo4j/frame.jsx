import React,{useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import './frame.css';

function Frame(){
 const[list,setList]=useState([]),[id,setId]=useState(new URLSearchParams(location.search).get('graph')),[error,setError]=useState('');
 useEffect(()=>{fetch('./graphs/index.json').then(r=>{if(!r.ok)throw Error();return r.json()}).then(all=>{setList(all);setId(current=>current||all[0].id)}).catch(()=>setError('The list of predictions could not be loaded. Reload the page to try again.'))},[]);
 const choose=next=>{setId(next);history.replaceState(null,'','?graph='+encodeURIComponent(next))};
 return <div className="frame"><header>
  <a className="frame-brand" href="./">cascade<b>lab</b></a>
  <label>Prediction <select value={id||''} onChange={e=>choose(e.target.value)}>{list.length&&!list.some(r=>r.id===id)?<option value={id||''}>Unknown prediction</option>:null}{list.map(r=><option key={r.id} value={r.id}>{r.title}</option>)}</select></label>
  <p>Neo4j Browser, running on a Relate database inside this page. Open <b>★ Favorites</b> for ready-made queries. Changes stay in your tab.</p>
  {id&&<a className="frame-link" href={'./?graph='+encodeURIComponent(id)}>Simple view</a>}
 </header>{error?<p className="frame-error" role="alert">{error}</p>:id&&<iframe key={id} title="Neo4j Browser" src={'./neo4j/index.html?graph='+encodeURIComponent(id)} allow="fullscreen; clipboard-write"/>}</div>;
}
createRoot(document.getElementById('root')).render(<Frame/>);
