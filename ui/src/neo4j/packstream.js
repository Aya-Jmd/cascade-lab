// PackStream, the binary format of Neo4j's Bolt protocol. https://neo4j.com/docs/bolt/current/packstream/
export class Structure{constructor(tag,fields){this.tag=tag;this.fields=fields}}
export class Float{constructor(value){this.value=value}}

export function encode(value){
 const out=[];
 const size=(n,tiny,tags)=>{
  if(tiny!==null&&n<16)out.push(tiny|n);
  else if(n<256&&tags[0]!==null)out.push(tags[0],n);
  else if(n<65536)out.push(tags[1],n>>8,n&255);
  else out.push(tags[2],(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255);
 };
 const view=new DataView(new ArrayBuffer(8)),raw=n=>{for(let i=0;i<n;i++)out.push(view.getUint8(i))};
 const write=v=>{
  if(v===null||v===undefined)out.push(0xC0);
  else if(v===true)out.push(0xC3);
  else if(v===false)out.push(0xC2);
  else if(typeof v==='number'&&Number.isSafeInteger(v)){
   if(v>=-16&&v<128)out.push(v&255);
   else if(v>=-32768&&v<32768){out.push(0xC9);view.setInt16(0,v);raw(2)}
   else if(v>=-2147483648&&v<2147483648){out.push(0xCA);view.setInt32(0,v);raw(4)}
   else{out.push(0xCB);view.setBigInt64(0,BigInt(v));raw(8)}
  }
  else if(typeof v==='number'||v instanceof Float){out.push(0xC1);view.setFloat64(0,v instanceof Float?v.value:v);raw(8)}
  else if(typeof v==='string'){const bytes=new TextEncoder().encode(v);size(bytes.length,0x80,[0xD0,0xD1,0xD2]);for(const b of bytes)out.push(b)}
  else if(Array.isArray(v)){size(v.length,0x90,[0xD4,0xD5,0xD6]);v.forEach(write)}
  else if(v instanceof Structure){out.push(0xB0|v.fields.length,v.tag);v.fields.forEach(write)}
  else{const entries=Object.entries(v).filter(([,x])=>x!==undefined);size(entries.length,0xA0,[0xD8,0xD9,0xDA]);for(const[k,x]of entries){write(k);write(x)}}
 };
 write(value);
 return Uint8Array.from(out);
}

export function decode(bytes){
 const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);let at=0;
 const uint=n=>{const v=n===1?view.getUint8(at):n===2?view.getUint16(at):view.getUint32(at);at+=n;return v};
 const text=n=>{const v=new TextDecoder().decode(bytes.subarray(at,at+n));at+=n;return v};
 const list=n=>Array.from({length:n},read);
 const map=n=>Object.fromEntries(Array.from({length:n},()=>[read(),read()]));
 function read(){
  const m=uint(1);
  if(m<0x80)return m;
  if(m>=0xF0)return m-256;
  if(m<0x90)return text(m&15);
  if(m<0xA0)return list(m&15);
  if(m<0xB0)return map(m&15);
  if(m<0xC0){const tag=uint(1);return new Structure(tag,list(m&15))}
  switch(m){
   case 0xC0:return null;
   case 0xC1:{const v=view.getFloat64(at);at+=8;return v}
   case 0xC2:return false;
   case 0xC3:return true;
   case 0xC8:return view.getInt8(at++);
   case 0xC9:{const v=view.getInt16(at);at+=2;return v}
   case 0xCA:{const v=view.getInt32(at);at+=4;return v}
   case 0xCB:{const v=Number(view.getBigInt64(at));at+=8;return v}
   case 0xD0:case 0xD1:case 0xD2:return text(uint(1<<(m-0xD0)));
   case 0xD4:case 0xD5:case 0xD6:return list(uint(1<<(m-0xD4)));
   case 0xD8:case 0xD9:case 0xDA:return map(uint(1<<(m-0xD8)));
  }
  throw Error('Unsupported PackStream marker 0x'+m.toString(16));
 }
 return read();
}
