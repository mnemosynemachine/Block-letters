// Smoke test against actual workerd via Wrangler (not the Node SQLite adapter).
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {connect} from 'node:net';
import {readFileSync} from 'node:fs';
const base=process.env.WORKER_URL||'http://127.0.0.1:8766',origin='https://mnemosynemachine.github.io';
async function call(data,token='',status=200,site=origin){const r=await fetch(base+'/game',{method:'POST',headers:{Origin:site,'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:JSON.stringify(data),signal:AbortSignal.timeout(20000)});const result=await r.json();assert.equal(r.status,status,JSON.stringify(result));return result}
assert.equal((await (await fetch(base+'/healthz')).json()).backend,'cloudflare-beta');await call({action:'lists'},'',403,'https://evil.test');await call({action:'profile'},'',401);assert.equal((await call({action:'lists'})).transport,'ws');
// Verify production static asset routing and the exact deployed vocabulary/attribution bytes.
for(const name of ['bot-vocabulary.txt','BOT-VOCABULARY-LICENSE.txt','Block-Letters-Words.txt']){
 const asset=await fetch(base+'/'+name);assert.equal(asset.status,200,name);assert.equal(await asset.text(),readFileSync(new URL('../docs/'+name,import.meta.url),'utf8'),name);
}
const home=await fetch(base+'/');assert.equal(home.status,200);assert.equal(await home.text(),readFileSync(new URL('../docs/index.html',import.meta.url),'utf8'),'Exact frontend release bytes');assert.equal(home.headers.get('X-Frame-Options'),'DENY');assert.equal(home.headers.get('X-Content-Type-Options'),'nosniff');assert(home.headers.get('Content-Security-Policy')?.includes("frame-ancestors 'none'"));
for(const name of ['manifest.webmanifest','icon.svg','sw.js','credits.html','material-marble.svg','material-black-marble.svg','material-wood.svg','material-felt.svg']){const res=await fetch(base+'/'+name);assert.equal(res.status,200,name);assert.equal(await res.text(),readFileSync(new URL('../docs/'+name,import.meta.url),'utf8'),name)}
console.log('Actual Worker: v4.3 frontend, installable app assets and complete vocabulary assets served.');
const salt=randomBytes(4).toString('hex'),password='Runtime-test-'+randomBytes(14).toString('hex');
const a=await call({action:'signup',name:'Alpha'+salt,password}),b=await call({action:'signup',name:'Beta'+salt,password});
const login=await call({action:'login',name:a.name,password});await call({action:'logout'},login.session);await call({action:'profile'},login.session,401);
await call({action:'friend_request',name:b.name},a.session);assert.equal((await call({action:'profile'},b.session)).notifications,1);await call({action:'friend_reply',name:a.name,accept:true},b.session);assert.equal((await call({action:'directory'},a.session)).rows[0].relation,'friend');
let s=await call({action:'create',speed:'tournament',size:2},a.session);await call({action:'join',code:s.code},b.session);s=await call({action:'state',code:s.code},a.session);
const users=[a,b],active=users[s.turn],other=users[1-s.turn],room=s.code;
// A minimal RFC6455 test client using the real HTTP Upgrade and Origin header.
function subscribe(session,code){const u=new URL(base);assert.equal(u.protocol,'http:','Local test requires http://');const socket=connect(Number(u.port),u.hostname);let buffer=Buffer.alloc(0),upgraded=false,queue=[],waiters=[];
function fail(e){for(const w of waiters.splice(0))w.reject(e)}
function send(msg){const bytes=Buffer.from(JSON.stringify(msg)),mask=randomBytes(4);assert(bytes.length<126);const payload=Buffer.from(bytes.map((v,i)=>v^mask[i%4]));socket.write(Buffer.concat([Buffer.from([0x81,0x80|bytes.length]),mask,payload]))}
socket.on('connect',()=>socket.write(`GET /ws HTTP/1.1\r\nHost: ${u.host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: ${randomBytes(16).toString('base64')}\r\nSec-WebSocket-Version: 13\r\nOrigin: ${origin}\r\n\r\n`));socket.on('error',fail);socket.on('data',chunk=>{try{buffer=Buffer.concat([buffer,chunk]);if(!upgraded){const i=buffer.indexOf('\r\n\r\n');if(i<0)return;assert.match(buffer.subarray(0,i).toString(),/^HTTP\/1\.1 101 /);buffer=buffer.subarray(i+4);upgraded=true;send({action:'subscribe',session,code})}while(buffer.length>=2){const opcode=buffer[0]&15;let len=buffer[1]&127,offset=2;if(len===126){if(buffer.length<4)return;len=buffer.readUInt16BE(2);offset=4}assert(len<65536);if(buffer.length<offset+len)return;const payload=buffer.subarray(offset,offset+len);buffer=buffer.subarray(offset+len);if(opcode===1){const m=JSON.parse(payload.toString());if(waiters.length)waiters.shift().resolve(m);else queue.push(m)}else if(opcode===8)throw Error('Unexpected socket close')}}catch(e){fail(e);socket.destroy()}});
return {next:()=>queue.length?Promise.resolve(queue.shift()):new Promise((resolve,reject)=>{const id=setTimeout(()=>reject(Error('WebSocket notification timed out')),10000);waiters.push({resolve:m=>{clearTimeout(id);resolve(m)},reject:e=>{clearTimeout(id);reject(e)}})}),close:()=>socket.destroy()}}
await call({action:'solo_submit',difficulty:'easy',score:10,opponent:10,speed:'standard'},a.session,400);
assert.equal((await call({action:'solo_submit',difficulty:'hard',score:310,opponent:250,speed:'standard'},a.session)).best,310);
assert.equal((await call({action:'solo_submit',difficulty:'hard',score:300,opponent:250,speed:'standard'},a.session)).best,310);
assert((await call({action:'solo_standings',difficulty:'hard'},a.session)).rows.some(r=>r[1]===a.name&&r[2]===310));
assert(!(await call({action:'solo_standings',difficulty:'medium'},a.session)).rows.some(r=>r[1]===a.name));
const ws=subscribe(other.session,room);try{assert.equal((await ws.next()).type,'ready');const p=await call({action:'state',code:room},active.session);const rack=p.rack.map(c=>c==='?'?'a':c);let proposal=await call({action:'play',code:room,rev:p.rev,move:[[112,rack[0]],[113,rack[1]]]},active.session);assert(proposal.review);assert.equal((await ws.next()).rev,proposal.rev);await call({action:'accept',code:room,rev:proposal.rev,reviewId:proposal.review.id},other.session);assert.equal((await ws.next()).type,'changed');s=await call({action:'state',code:room},active.session);assert.equal(s.rack.length,7);assert(!s.review);for(let i=0;i<6;i++)s=await call({action:'pass',code:room,rev:s.rev},users[s.turn].session);assert(s.over);assert((await call({action:'standings'},a.session)).rows.some(r=>r[1]===a.name));console.log('Actual Worker: auth, CORS, persistent SQL, game, WebSocket notifications and leaderboard passed.')}finally{ws.close()}
