import {dailyRack} from './engine.mjs';
import {lexicon} from './test-store.mjs';
import assert from 'node:assert/strict';
import {glicko} from './hub.mjs';
const baseRating={rating:1500,rd:350,vol:.06,games:0,updated:1,peak:1500};
const win=glicko(baseRating,[{...baseRating,actual:1}],1),loss=glicko(baseRating,[{...baseRating,actual:0}],1),tie=glicko(baseRating,[{...baseRating,actual:.5}],1);
assert(Math.abs(win.rating-1662.31)<.1);assert(Math.abs(loss.rating-1337.69)<.1);assert.equal(tie.rating,1500);assert(win.rd<350);
assert(Math.abs(glicko(baseRating,Array.from({length:3},()=>({...baseRating,actual:1})),1).rating-win.rating)<1e-8);

import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {makeHub,env} from './test-store.mjs';
const dir=mkdtempSync(join(tmpdir(),'block-letters-')),path=join(dir,'test.sqlite');let service=makeHub(path);
const origin=env.CLIENT_ORIGIN,base='https://block-letters.test';
async function call(data,token='',status=200,extra={}){const response=await service.hub.fetch(new Request(base+'/game',{method:'POST',headers:{'Content-Type':'application/json',Origin:origin,'CF-Connecting-IP':'192.0.2.1',...(token?{Authorization:'Bearer '+token}:{}),...extra},body:JSON.stringify(data)}));const result=await response.json();assert.equal(response.status,status,JSON.stringify(result));return result}
const pw='Long integration passphrase!';const signup=name=>call({action:'signup',name,password:pw});
try{
 await call({action:'state'},'',401);await call({action:'create'},'',401);await call({action:'lists'},'',403,{Origin:'https://evil.test'});assert.equal((await call({action:'lists'})).transport,'ws');await call({action:[]},'',400);await call({action:'lists',padding:'x'.repeat(5000)},'',413);
 let response=await service.hub.fetch(new Request(base+'/healthz',{headers:{Origin:origin}}));assert.equal(response.status,200);assert.equal(response.headers.get('Access-Control-Allow-Origin'),origin);assert.equal(response.headers.get('Cache-Control'),'no-store');response=await service.hub.fetch(new Request(base+'/accounts.py'));assert.equal(response.status,404);
 const users=[];for(const name of ['PlayerA','PlayerB','PlayerC','PlayerD','Outsider'])users.push(await signup(name));await call({action:'signup',name:'playera',password:pw},'',400);await call({action:'login',name:'PlayerA',password:'Incorrect passphrase!'},'',400);
 const extraSession=(await call({action:'login',name:'PlayerA',password:pw})).session;await call({action:'logout'},extraSession);await call({action:'profile'},extraSession,401);
 const A=users[0].session,B=users[1].session,C=users[2].session;
 await call({action:'directory'},'',401);
 assert.deepEqual((await call({action:'directory'},A)).rows.map(x=>x.name),['Outsider','PlayerB','PlayerC','PlayerD']);
 await call({action:'friend_request',name:'PlayerA'},A,400);
 await call({action:'friend_request',name:'PlayerB'},A);
 await call({action:'friend_request',name:'PlayerB'},A,400);
 assert.equal((await call({action:'profile'},B)).notifications,1);
 await call({action:'friend_reply',name:'PlayerB',accept:true},A,400);
 await call({action:'friend_reply',name:'PlayerA',accept:true},B);
 assert.deepEqual((await call({action:'directory'},A)).rows[0],{name:'PlayerB',relation:'friend'});
 assert.equal((await call({action:'profile'},B)).notifications,0);
 assert.equal((await call({action:'player_profile',name:'PlayerA'},B)).relation,'friend');
 assert.equal((await call({action:'player_profile'},A)).ratedGames,0);
 await call({action:'friend_request',name:'PlayerC'},A);await call({action:'friend_reply',name:'PlayerA',accept:false},C);
 assert.equal((await call({action:'social'},A)).requests.length,0);
 const inviteRoom=await call({action:'create',size:2,speed:'casual'},A);
 await call({action:'invite_send',name:'PlayerC',code:inviteRoom.code},A,400);
 await call({action:'invite_send',name:'PlayerB',code:inviteRoom.code},A);
 assert.equal((await call({action:'profile'},B)).notifications,1);
 await call({action:'invite_reply',code:inviteRoom.code,accept:true},C,400);
 const joined=await call({action:'invite_reply',code:inviteRoom.code,accept:true},B);
 assert.equal(joined.game.players.length,2);assert.equal(joined.notifications,0);
 const a=await call({action:'create',size:4,speed:'tournament'},users[0].session);for(let i=1;i<4;i++)await call({action:'join',code:a.code},users[i].session);await call({action:'join',code:a.code},users[4].session,400);await call({action:'state',code:a.code,token:a.token},users[4].session,400);
 const states=[];for(let i=0;i<4;i++)states.push(await call({action:'state',code:a.code},users[i].session));assert(states.every(s=>s.rack.length===7&&s.bag===72));let s=states[0];assert(s.players.every(p=>p.length===2));assert(!('gameid' in s));assert(!('uid' in s));assert(!('oldRack' in s));
 const seat=s.turn,token=users[seat].session;const player=states[seat],letters=player.rack.map(c=>c==='?'?'a':c);await call({action:'play',code:a.code,rev:s.rev,move:[[0,letters[0]]]},token,400);
 // Simulate a hibernating websocket: only a valid session and room membership may subscribe.
 function socket(){let attachment={expires:Date.now()/1000+15};return {sent:[],closed:null,deserializeAttachment:()=>attachment,serializeAttachment:a=>attachment=a,send(m){this.sent.push(JSON.parse(m))},close(code){this.closed=code}}}
 const ws=socket();service.sockets.push(ws);service.hub.webSocketMessage(ws,JSON.stringify({action:'subscribe',session:users[(seat+1)%4].session,code:a.code}));assert.equal(ws.sent[0].type,'ready');const stranger=socket();service.sockets.push(stranger);service.hub.webSocketMessage(stranger,JSON.stringify({action:'subscribe',session:users[4].session,code:a.code}));assert.equal(stranger.closed,1008);
 s=await call({action:'play',code:a.code,rev:s.rev,move:[[112,letters[0]],[113,letters[1]]]},token);assert(s.review&&s.review.remaining>59);assert.equal(s.rack.length,5);assert.deepEqual(Object.keys(ws.sent.at(-1)).sort(),['code','rev','type']);assert(service.alarm()>Date.now());
 await call({action:'challenge',code:a.code,rev:s.rev,reviewId:s.review.id,words:[0]},token,400);
 const reviewId=s.review.id;const next=(seat+1)%4;await call({action:'play',code:a.code,rev:s.rev,reviewId,move:[[0,'A']]},users[next].session,400);assert.equal((await call({action:'state',code:a.code},token)).review.id,reviewId);
 // Stop/reconstruct the object while a challenge is pending. Both session and game survive.
 service.close();service=makeHub(path);s=await call({action:'state',code:a.code},token);assert.equal(s.review.id,reviewId);assert.equal(s.rack.length,5);for(let i=1;i<=3;i++)await call({action:'accept',code:a.code,rev:s.rev,reviewId},users[(seat+i)%4].session);s=await call({action:'state',code:a.code},token);assert.equal(s.rack.length,7);assert.equal(s.review,null);
 // Concurrent identical revision requests cannot both commit.
 const curr=users[s.turn].session,body={action:'pass',code:a.code,rev:s.rev};const r=await Promise.all([service.hub.fetch(new Request(base+'/game',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+curr},body:JSON.stringify(body)})),service.hub.fetch(new Request(base+'/game',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+curr},body:JSON.stringify(body)}))]);assert.deepEqual(r.map(x=>x.status).sort(),[200,400]);
 s=await call({action:'state',code:a.code},token);for(let i=0;i<5;i++)s=await call({action:'pass',code:a.code,rev:s.rev},users[s.turn].session);assert(s.over);const ranks=(await call({action:'standings'},token)).rows;assert.equal(ranks.length,4);assert(ranks.every(r=>r[2]===1));assert.equal((await call({action:'player_profile'},A)).ratedGames,1);assert.equal(service.db.prepare('SELECT COUNT(*) n FROM ratings_v2').get().n,4);
 // Verify persisted leaderboard is idempotent and excludes unranked games.
 service.close();service=makeHub(path);assert.deepEqual((await call({action:'standings'},token)).rows,ranks);let c=await call({action:'create',size:2,speed:'casual'},users[0].session);await call({action:'join',code:c.code},users[1].session);c=await call({action:'state',code:c.code},users[0].session);for(let i=0;i<4;i++)c=await call({action:'pass',code:c.code,rev:c.rev},users[c.turn].session);assert(c.over);assert.deepEqual((await call({action:'standings'},token)).rows,ranks);
 // Solo leaderboards are independent, authenticated, bounded and idempotent personal bests.
 await call({action:'solo_submit',difficulty:'hard',score:420,opponent:300,speed:'standard'},'',401);
 await call({action:'solo_standings',difficulty:'medium'},'',401);
 for(const data of [{difficulty:'easy',score:100},{difficulty:'medium',score:1.5},{difficulty:'medium',score:9000},{difficulty:'hard',score:'200'}])await call({action:'solo_submit',opponent:250,speed:'casual',...data},users[0].session,400);
 const submit=(uid,difficulty,score,opponent=200)=>call({action:'solo_submit',difficulty,score,opponent,speed:'standard'},users[uid].session);
 const soloRanks=difficulty=>call({action:'solo_standings',difficulty},users[0].session);
 assert.equal((await submit(0,'medium',300)).best,300);assert.equal((await submit(0,'medium',250)).best,300);assert.equal((await submit(0,'medium',300)).best,300);
 assert.equal((await submit(0,'medium',350)).best,350);await submit(1,'medium',400);await submit(0,'hard',275);
 assert.deepEqual((await soloRanks('medium')).rows,[[1,'PlayerB',400,200,'standard'],[2,'PlayerA',350,200,'standard']]);assert.deepEqual((await soloRanks('hard')).rows,[[1,'PlayerA',275,200,'standard']]);
 assert.equal(service.db.prepare('SELECT COUNT(*) n FROM solo_bests').get().n,3);
 assert.equal((await submit(0,'computer',510)).best,510);
 assert.equal((await soloRanks('computer')).rows[0][2],510);
 assert.equal((await soloRanks('medium')).rows.length,2);
 // Exercise old schema migration using real SQLite, not an empty database.
 service.db.exec("DROP INDEX solo_bests_rank; ALTER TABLE solo_bests RENAME TO tmp_solo; CREATE TABLE solo_bests(uid INTEGER NOT NULL,difficulty TEXT NOT NULL,score INTEGER NOT NULL,opponent INTEGER NOT NULL,speed TEXT NOT NULL,PRIMARY KEY(uid,difficulty),CHECK(difficulty IN ('medium','hard'))); INSERT INTO solo_bests SELECT * FROM tmp_solo WHERE difficulty!='computer'; DROP TABLE tmp_solo;");
 service.close();service=makeHub(path);
 assert.equal((await soloRanks('medium')).rows.length,2);assert.equal((await soloRanks('hard')).rows.length,1);
 assert.equal((await submit(0,'computer',510)).best,510);
 service.close();service=makeHub(path);assert.equal((await soloRanks('hard')).rows[0][2],275);assert.deepEqual((await call({action:'standings'},token)).rows,ranks);
 console.log('Separate solo personal bests: authentication, validation, idempotency, sorting, isolation and persistence passed.');
 // Alarm must advance review with no polling; inject time only into the persisted test fixture.
 let p=await call({action:'create',size:2,speed:'tournament'},users[0].session);await call({action:'join',code:p.code},users[1].session);p=await call({action:'state',code:p.code},users[0].session);const active=await call({action:'state',code:p.code},users[p.turn].session);const rack=active.rack.map(c=>c==='?'?'a':c);const proposed=await call({action:'play',code:p.code,rev:p.rev,move:[[112,rack[0]],[113,rack[1]]]},users[p.turn].session);const g=service.hub.load(p.code);g.start-=61;g.review.deadline-=61;service.hub.save(p.code,g);await service.hub.alarm();const closed=await call({action:'state',code:p.code},users[0].session);assert(!closed.review);assert.equal(closed.rev,proposed.rev+1);
 {
  const day=new Date().toISOString().slice(0,10),rack=dailyRack(day)
  const valid=lexicon('BL')
  const pairs=rack.flatMap((a,i)=>rack.flatMap((b,j)=>i!==j&&valid(a+b)?[[[112,a],[113,b]]]:[]))
  assert(pairs.length)
  const data={action:'daily_post',day,move:pairs[0]}
  await call(data,'',401)
  await call({...data,day:'2000-01-01'},A,400)
  await call({...data,move:[[12,'A']]},A,400)
  const result=await call(data,A)
  assert(result.rows[0].score>0);assert.equal(result.rows[0].name,'PlayerA')
  assert.deepEqual(await call(data,A),result)
  const room=await call({action:'create',speed:'correspondence',size:2},A)
  await call({action:'join',code:room.code},B)
  assert((await call({action:'my_rooms'},A)).rooms.some(r=>r.code===room.code))
  assert(!(await call({action:'my_rooms'},users[4].session)).rooms.some(r=>r.code===room.code))
  const game=service.hub.load(room.code)
  game.start=game.seen=Date.now()/1000-86401
  service.hub.save(room.code,game)
  await service.hub.alarm()
  const finished=await call({action:'state',code:room.code},A)
  assert(finished.over);assert.equal(finished.forfeit,game.turn)
 }
 const db=service.db;assert(!db.prepare('SELECT * FROM users').all().some(x=>x.verifier===pw||x.salt===pw));assert(!db.prepare('SELECT * FROM sessions').all().some(x=>users.some(u=>u.session===x.key)));db.prepare('UPDATE sessions SET expires=0 WHERE key=(SELECT key FROM sessions LIMIT 1)').run();
 // A large enough fixture proves the exact ten-row limit on each leaderboard.
 for(let i=0;i<12;i++){const id=100+i;db.prepare('INSERT INTO users(id,name,salt,verifier) VALUES(?,?,?,?)').run(id,'Fixture'+i,'fixture','fixture');
  db.prepare('INSERT INTO solo_bests VALUES(?,?,?,?,?)').run(id,'medium',600+i,200,'standard');
  db.prepare('INSERT INTO solo_bests VALUES(?,?,?,?,?)').run(id,'hard',500+i,200,'standard');
  db.prepare('INSERT INTO solo_bests VALUES(?,?,?,?,?)').run(id,'computer',700+i,200,'standard');
  db.prepare('INSERT INTO results VALUES(?,?,?,?,?)').run('fixture'+i,id,800+i,1,0);db.prepare('INSERT INTO ratings_v2 VALUES(?,?,?,?,?,?,?)').run(id,1500+i,200,.06,1,1,1500+i)}
 assert.equal(service.hub.soloStandings({difficulty:'medium'}).rows.length,10);
 assert.equal(service.hub.soloStandings({difficulty:'hard'}).rows.length,10);assert.equal(service.hub.soloStandings({difficulty:'computer'}).rows.length,10);
 assert.equal(service.hub.standings(1).rows.length,10);
 assert.equal(service.hub.directory({q:'Fixture'},1).rows.length,12);
 for(let i=0;i<35;i++)db.prepare('INSERT INTO users(id,name,salt,verifier) VALUES(?,?,?,?)').run(200+i,'Directory'+String(i).padStart(2,'0'),'fixture','fixture');
 const page1=service.hub.directory({q:'Directory'},1),page2=service.hub.directory({q:'Directory',after:page1.next},1);assert.equal(page1.rows.length,30);assert.equal(page2.rows.length,5);assert.equal(page2.next,null);assert.equal(new Set([...page1.rows,...page2.rows].map(x=>x.name)).size,35);
 assert.equal(service.hub.soloStandings({difficulty:'medium'}).rows[0][2],611);
 console.log('All three leaderboard categories enforce the top-ten limit.');
 console.log('HTTP/SQLite: origin, body bounds, auth, room/rack isolation, WebSocket subscription, rollback, concurrency, persistence, ranking, and scheduled review passed.');
}finally{service.close();rmSync(dir,{recursive:true,force:true})}
