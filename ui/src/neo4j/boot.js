// Load one published prediction into Relate, then start the unmodified Neo4j Browser on top of it.
import {loadEngine} from '../relate-engine.js';
import {installSocket} from './socket.js';
import {FAVORITES,FIRST_QUERY,STYLE} from './presets.js';

const BROWSER=__NEO4J_BROWSER_FILES__;
const status=document.getElementById('status');
const say=text=>{status.textContent=text};

function remember(key,value){localStorage.setItem('neo4j.'+key,JSON.stringify(value))}
function recall(key,fallback){try{return JSON.parse(localStorage.getItem('neo4j.'+key))??fallback}catch{return fallback}}

function configure(){
 const id='$$discovery',saved=recall('settings',{});
 // Any name and password work: the database is private to this page.
 remember('connections',{allConnectionIds:[id],connectionsById:{[id]:{id,name:id,type:'bolt',host:'bolt://relate:7687',username:'neo4j',password:'relate',authEnabled:true,authenticationMethod:'NATIVE'}}});
 // Usage statistics and crash reports stay off unless the visitor turns them on.
 remember('settings',{allowUserStats:false,allowCrashReports:false,theme:'dark',...saved,initCmd:FIRST_QUERY,playImplicitInitCommands:true});
 const own=recall('documents',[]).filter(d=>!d.isStatic&&!String(d.id).startsWith('cascade-'));
 remember('documents',[...FAVORITES,...own]);
 remember('grass',{...recall('grass',null),...STYLE});
}

function script(src){
 return new Promise((resolve,reject)=>{
  const element=document.createElement('script');element.src=src;element.onload=resolve;element.onerror=()=>reject(Error('Neo4j Browser could not be downloaded.'));
  document.body.append(element);
 });
}

async function start(){
 const wanted=new URLSearchParams(location.search).get('graph');
 const get=async url=>{const r=await fetch(url);if(!r.ok)throw Error('The prediction could not be downloaded.');return r.json()};
 const list=await get('../graphs/index.json');
 const item=wanted?list.find(r=>r.id===wanted):list[0];
 if(!item)throw Error(`No published graph is named “${wanted}”.`);
 const[graph,engine]=await Promise.all([get(`../graphs/neo4j/${item.id}.json`),loadEngine(n=>say(`Downloading the Relate database (first visit only): ${(n/1e6).toFixed(1)} of ${(__ENGINE_BYTES__/1e6).toFixed(1)} MB`))]);
 say('Loading the prediction into Relate…');
 const database=new Worker(new URL('./engine-worker.js',import.meta.url),{type:'module'});
 await new Promise((resolve,reject)=>{
  database.onmessage=({data})=>data.type==='ready'?resolve():reject(Error(data.error));
  database.onerror=e=>reject(Error(e.message||'The Relate database could not start.'));
  database.postMessage({type:'load',engine,graph});
 });
 installSocket(window,database);
 window.Worker=new Proxy(window.Worker,{construct(Native,[url,options]){
  if(!String(url).includes('bolt-worker'))return new Native(url,options);
  const source=`(${installSocket})(self);importScripts(${JSON.stringify(new URL(url,document.baseURI).href)});`;
  const worker=new Native(URL.createObjectURL(new Blob([source],{type:'text/javascript'}))),{port1,port2}=new MessageChannel();
  database.postMessage({type:'hub'},[port2]);worker.postMessage({relateHub:port1},[port1]);
  return worker;
 }});
 configure();
 say('Starting Neo4j Browser…');
 for(const file of BROWSER)await script(file);
 status.remove();
}
start().catch(error=>{
 say(error.message+' ');
 const retry=document.createElement('button');retry.textContent='Try again';retry.onclick=()=>location.reload();status.append(retry);
});
