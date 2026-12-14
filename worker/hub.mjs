// SQLite-backed Durable Object. The existing /game JSON API is authoritative.
import {createHash,randomBytes,scrypt,timingSafeEqual} from 'node:crypto';
import {GameError,check,makeGame,dailyRack,play,join,expire,apply,view,nextDeadline} from './engine.mjs';
const now=()=>Date.now()/1000;
const scale=173.7178, tau=.5, initial=()=>({rating:1500,rd:350,vol:.06,games:0,updated:0,peak:1500});
export function glicko(p,opponents,t){
 const phi=Math.min(350,Math.sqrt(p.rd**2+scale**2*p.vol**2*Math.max(0,(t-p.updated)/86400)))/scale;
 const mu=(p.rating-1500)/scale, w=1/opponents.length;
 let info=0, residual=0;
 for(const o of opponents){const rd=Math.min(350,Math.sqrt(o.rd**2+scale**2*o.vol**2*Math.max(0,(t-o.updated)/86400)))/scale;
 const g=1/Math.sqrt(1+3*rd**2/Math.PI**2), e=1/(1+Math.exp(-g*(mu-(o.rating-1500)/scale)));
 info+=w*g*g*e*(1-e);residual+=w*g*(o.actual-e);}
 const v=1/info, delta=v*residual,a=Math.log(p.vol**2);
 const f=x=>{const ex=Math.exp(x),d=phi**2+v+ex;return ex*(delta**2-phi**2-v-ex)/(2*d*d)-(x-a)/tau**2};
 let A=a,B=delta**2>phi**2+v?Math.log(delta**2-phi**2-v):a-tau;
 for(let k=2;f(B)<0&&delta**2<=phi**2+v&&k<100;k++)B=a-k*tau;
 let fa=f(A),fb=f(B);
 for(let k=0;k<100&&Math.abs(B-A)>1e-6;k++){const C=A+(A-B)*fa/(fb-fa),fc=f(C);if(fc*fb<=0){A=B;fa=fb}else fa/=2;B=C;fb=fc;}
 const vol=Math.exp(A/2), star=Math.sqrt(phi**2+vol**2), next=1/Math.sqrt(1/star**2+info),rating=1500+scale*(mu+next**2*residual);
 return {rating,rd:next*scale,vol,games:p.games+1,updated:t,peak:Math.max(p.peak,rating)};
}
const rankName=r=>['Novice','Apprentice','Intermediate','Advanced','Expert','Master','Grandmaster','Legend'][Math.max(0,Math.min(7,Math.floor((r-1000)/200)))];
const hash=s=>createHash('sha256').update(s).digest('hex');
const derive=(password,salt)=>new Promise((ok,fail)=>scrypt(password,Buffer.from(salt,'hex'),32,{N:32768,r:8,p:3,maxmem:64*1024*1024},(e,k)=>e?fail(e):ok(k.toString('hex'))));
const actions=new Set('login signup logout my_rooms daily_post standings solo_standings solo_submit profile directory player_profile social friend_request friend_reply friend_remove invite_send invite_reply lists create join state accept challenge rule play swap pass resign'.split(' '));
const SESSION=43200,TTL=86400,ROOM_LIMIT=12,MAX_ROOMS=1000,MAX_SOCKETS=128;
export function allowed(req,env){const origin=req.headers.get('Origin');return !origin||origin===env.CLIENT_ORIGIN||origin===new URL(req.url).origin}
export function reply(req,env,status,data){const h=new Headers({'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','Access-Control-Allow-Headers':'Content-Type, Authorization','Access-Control-Allow-Methods':'POST, GET, OPTIONS','Access-Control-Max-Age':'600','Vary':'Origin'});const origin=req.headers.get('Origin');if(origin&&allowed(req,env))h.set('Access-Control-Allow-Origin',origin);return new Response(status===204?null:JSON.stringify(data),{status,headers:h})}
export async function boundedJSON(req){check(/^application\/json(?:\s*;|$)/i.test(req.headers.get('Content-Type')||''),'Bad request.');const len=req.headers.get('Content-Length');check(len===null||(/^\d+$/.test(len)&&Number(len)<=4096),'Invalid length.',413);check(req.body,'Incomplete body.');const reader=req.body.getReader();let chunks=[],n=0;try{for(;;){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>4096){await reader.cancel();throw new GameError('Invalid length.',413)}chunks.push(value)}}finally{reader.releaseLock()}check(n>0,'Incomplete body.');let data;try{data=JSON.parse(Buffer.concat(chunks).toString('utf8'))}catch{throw new GameError('Invalid JSON.')}check(data&&typeof data==='object'&&!Array.isArray(data),'Invalid request.');return data}
export class Hub {
 constructor(ctx,env,lexicon){this.ctx=ctx;this.env=env;this.lexicon=lexicon;this.sql=ctx.storage.sql;this.rates=new Map();this.hashing=false;
  this.sql.exec(`CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL COLLATE NOCASE,salt TEXT NOT NULL,verifier TEXT NOT NULL)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS sessions(key TEXT PRIMARY KEY,uid INTEGER NOT NULL,expires REAL NOT NULL)`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS sessions_expires ON sessions(expires)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY,start REAL NOT NULL,count INTEGER NOT NULL)`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS attempts_start ON attempts(start)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS daily_scores(day TEXT,uid INTEGER,score INTEGER NOT NULL,PRIMARY KEY(day,uid))`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY,game TEXT NOT NULL,due REAL NOT NULL,seen REAL NOT NULL,over INTEGER NOT NULL)`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS rooms_due ON rooms(due)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS members(code TEXT NOT NULL,uid INTEGER NOT NULL,PRIMARY KEY(code,uid))`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS members_user ON members(uid)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS results(game TEXT NOT NULL,uid INTEGER NOT NULL,score INTEGER NOT NULL,win INTEGER NOT NULL,tie INTEGER NOT NULL,PRIMARY KEY(game,uid))`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS results_user ON results(uid)`);
  // Migrate in-place once, preserving every existing score and primary key.
  this.tx(()=>{
   const ddl=this.one("SELECT sql FROM sqlite_master WHERE type='table' AND name='solo_bests'")?.sql;
   if(ddl&&!ddl.includes("'computer'"))this.sql.exec('ALTER TABLE solo_bests RENAME TO solo_bests_old');
   this.sql.exec(`CREATE TABLE IF NOT EXISTS solo_bests(uid INTEGER NOT NULL,difficulty TEXT NOT NULL,score INTEGER NOT NULL,opponent INTEGER NOT NULL,speed TEXT NOT NULL,PRIMARY KEY(uid,difficulty),CHECK(difficulty IN ('medium','hard','computer')))`);
   if(ddl&&!ddl.includes("'computer'")){this.sql.exec('INSERT INTO solo_bests SELECT uid,difficulty,score,opponent,speed FROM solo_bests_old');this.sql.exec('DROP TABLE solo_bests_old')}
  });
  this.sql.exec(`CREATE INDEX IF NOT EXISTS solo_bests_rank ON solo_bests(difficulty,score DESC,uid)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS friendships(lo INTEGER NOT NULL,hi INTEGER NOT NULL,requester INTEGER NOT NULL,accepted INTEGER NOT NULL DEFAULT 0,created REAL NOT NULL,PRIMARY KEY(lo,hi),CHECK(lo<hi))`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS friendship_hi ON friendships(hi,lo)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS invitations(code TEXT NOT NULL,sender INTEGER NOT NULL,recipient INTEGER NOT NULL,created REAL NOT NULL,PRIMARY KEY(code,recipient))`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS invite_recipient ON invitations(recipient,created)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS ratings_v2(uid INTEGER PRIMARY KEY,rating REAL NOT NULL,rd REAL NOT NULL,vol REAL NOT NULL,games INTEGER NOT NULL,updated REAL NOT NULL,peak REAL NOT NULL)`);
  this.sql.exec(`CREATE TABLE IF NOT EXISTS rating_history(game TEXT NOT NULL,uid INTEGER NOT NULL,rating REAL NOT NULL,delta REAL NOT NULL,played REAL NOT NULL,PRIMARY KEY(game,uid))`);
  this.sql.exec(`CREATE INDEX IF NOT EXISTS rating_history_user ON rating_history(uid,played)`);
 }
 rows(q,...v){return this.sql.exec(q,...v).toArray()}
 one(q,...v){return this.rows(q,...v)[0]}
 tx(f){return this.ctx.storage.transactionSync(f)}
 rate(key,limit,t=now()){let r=this.rates.get(key);if(!r||t-r.start>=60)r={start:t,count:0};if(r.count>=limit)return false;r.count++;this.rates.delete(key);this.rates.set(key,r);while(this.rates.size>10000)this.rates.delete(this.rates.keys().next().value);return true}
 authRate(ip,name,t){return this.tx(()=>{this.sql.exec('DELETE FROM attempts WHERE start<=?',t-60);if(this.one('SELECT COUNT(*) n FROM attempts').n>=10000)return false;const keys=[[`ip:${hash(ip)}`,40],[`name:${hash(name.toLowerCase())}`,10]];if(keys.some(([k,limit])=>(this.one('SELECT count FROM attempts WHERE key=?',k)?.count??0)>=limit))return false;for(const [k] of keys)this.sql.exec('INSERT INTO attempts VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET count=count+1',k,t);return true})}
 async authenticate(data,ip){const {name,password}=data;const signup=data.action==='signup';check(typeof name==='string'&&/^[A-Za-z0-9_]{3,18}$/.test(name),'Use 3–18 letters, numbers or underscores.');check(typeof password==='string'&&[...password].length>=15&&[...password].length<=128,'Use a passphrase of 15–128 characters.');check(!this.hashing,'Sign-in busy. Please retry.',429);check(this.authRate(ip,name,now()),'Too many attempts. Try again in a minute.',429);this.hashing=true;try{const row=this.one('SELECT * FROM users WHERE name=?',name);const salt=signup||!row?randomBytes(16).toString('hex'):row.salt;const verifier=await derive(password,salt);return this.tx(()=>{let uid,display=name;if(signup){check(!this.one('SELECT id FROM users WHERE name=?',name),'That player name is unavailable.');uid=this.one('INSERT INTO users(name,salt,verifier) VALUES(?,?,?) RETURNING id',name,salt,verifier).id}else{check(row&&timingSafeEqual(Buffer.from(row.verifier,'hex'),Buffer.from(verifier,'hex')),'Incorrect player name or passphrase.');uid=row.id;display=row.name}const token=randomBytes(32).toString('base64url'),t=now();this.sql.exec('DELETE FROM sessions WHERE expires<=?',t);this.sql.exec('INSERT INTO sessions VALUES(?,?,?)',hash(token),uid,t+SESSION);return {session:token,name:display,social:true,notifications:this.notificationCount(uid)}})}finally{this.hashing=false}}
 identify(token){check(typeof token==='string'&&/^[A-Za-z0-9_-]{43}$/.test(token),'Sign in to continue.',401);const key=hash(token),row=this.one('SELECT users.id uid,name,expires FROM users JOIN sessions ON users.id=sessions.uid WHERE key=? AND expires>?',key,now());check(row,'Session expired. Please sign in again.',401);return {...row,key}}
 notificationCount(uid){return this.one('SELECT COUNT(*) n FROM friendships WHERE (lo=? OR hi=?) AND requester!=? AND accepted=0',uid,uid,uid).n+this.one('SELECT COUNT(*) n FROM invitations JOIN rooms USING(code) WHERE recipient=? AND rooms.over=0 AND rooms.seen>? AND invitations.created>?',uid,now()-TTL,now()-TTL).n}
 relation(uid,other){const f=this.one('SELECT requester,accepted FROM friendships WHERE lo=? AND hi=?',Math.min(uid,other),Math.max(uid,other));return !f?'none':f.accepted?'friend':f.requester===uid?'sent':'incoming'}
 target(data,uid){check(typeof data.name==='string'&&/^[A-Za-z0-9_]{3,18}$/.test(data.name),'Invalid player name.');const p=this.one('SELECT id,name FROM users WHERE name=?',data.name);check(p&&p.id!==uid,'Player unavailable.');return p}
 directory(data,uid){
  const q=data.q??'',after=data.after??null;check(typeof q==='string'&&/^[A-Za-z0-9_]{0,18}$/.test(q),'Invalid search.');
  check(after===null||after&&[0,1].includes(after.group)&&typeof after.name==='string'&&/^[A-Za-z0-9_]{3,18}$/.test(after.name),'Invalid cursor.');
  const rows=this.rows(`WITH people AS (SELECT u.name,CASE WHEN f.accepted=1 THEN 0 ELSE 1 END grp,CASE WHEN f.accepted=1 THEN 'friend' WHEN f.requester=? THEN 'sent' WHEN f.requester IS NOT NULL THEN 'incoming' ELSE 'none' END relation FROM users u LEFT JOIN friendships f ON f.lo=MIN(u.id,?) AND f.hi=MAX(u.id,?) WHERE u.id!=? AND substr(u.name,1,length(?))=? COLLATE NOCASE) SELECT name,grp,relation FROM people WHERE grp>? OR (grp=? AND name COLLATE NOCASE>?) ORDER BY grp,name COLLATE NOCASE LIMIT 31`,uid,uid,uid,uid,q,q,after?.group??-1,after?.group??-1,after?.name??'');
  const page=rows.slice(0,30),last=page.at(-1);return {rows:page.map(({name,relation})=>({name,relation})),next:rows.length>30?{group:last.grp,name:last.name}:null}
 }
 publicProfile(data,uid){const p=data.name===undefined?this.one('SELECT id,name FROM users WHERE id=?',uid):this.target(data,uid),stats=this.one('SELECT COUNT(*) games,COALESCE(SUM(win),0) wins,COALESCE(SUM(tie),0) ties,COALESCE(SUM(score),0) points,MAX(score) best FROM results WHERE uid=?',p.id),rating=this.one('SELECT * FROM ratings_v2 WHERE uid=?',p.id);return {name:p.name,relation:p.id===uid?'self':this.relation(uid,p.id),ranked:stats,rating:Math.round(rating?.rating??1500),ratedGames:rating?.games??0,provisional:(rating?.games??0)<10,rank:rankName(rating?.rating??1500),peak:Math.round(rating?.peak??1500),ratingDeviation:Math.round(rating?.rd??350),history:this.rows('SELECT rating,delta,played FROM rating_history WHERE uid=? ORDER BY played DESC LIMIT 100',p.id).reverse(),solo:this.rows('SELECT difficulty,score,opponent FROM solo_bests WHERE uid=? ORDER BY difficulty',p.id)}}
 social(uid){
  const requests=this.rows(`SELECT u.name,CASE WHEN f.requester=? THEN 'sent' ELSE 'incoming' END relation FROM friendships f JOIN users u ON u.id=CASE WHEN f.lo=? THEN f.hi ELSE f.lo END WHERE (f.lo=? OR f.hi=?) AND f.accepted=0 ORDER BY f.created DESC LIMIT 200`,uid,uid,uid,uid);
  const invites=this.rows('SELECT i.code,u.name FROM invitations i JOIN users u ON u.id=i.sender JOIN rooms r ON r.code=i.code WHERE i.recipient=? AND r.over=0 AND r.seen>? AND i.created>? ORDER BY i.created DESC LIMIT 50',uid,now()-TTL,now()-TTL);return {requests,invites,notifications:this.notificationCount(uid)}
 }
 async socialChange(a,data,user){
  const uid=user.uid;check(this.rate('social:'+uid,30),'Too many social requests.',429);
  if(a==='invite_reply'){check(typeof data.code==='string'&&/^[A-F0-9]{8}$/.test(data.code),'Invalid room.');check(typeof data.accept==='boolean','Invalid response.');const inv=this.one('SELECT code FROM invitations WHERE code=? AND recipient=?',data.code,uid);check(inv,'Invitation unavailable.');let game=null;if(data.accept)game=await this.game({action:'join',code:data.code},user);this.sql.exec('DELETE FROM invitations WHERE code=? AND recipient=?',data.code,uid);return {game,...this.social(uid)}}
  const p=this.target(data,uid),lo=Math.min(uid,p.id),hi=Math.max(uid,p.id);
  if(a==='invite_send'){check(this.relation(uid,p.id)==='friend','Only friends can be invited.');check(typeof data.code==='string'&&/^[A-F0-9]{8}$/.test(data.code),'Invalid room.');const g=this.load(data.code);check(g&&!g.over&&g.players.length<g.size&&g.players.some(x=>x.uid===uid)&&!g.players.some(x=>x.uid===p.id),'Invite requires an open room you joined.');this.sql.exec('DELETE FROM invitations WHERE created<=?',now()-TTL);check(this.one('SELECT COUNT(*) n FROM invitations WHERE recipient=?',p.id).n<50,'Player has too many invitations.');this.sql.exec('INSERT OR IGNORE INTO invitations VALUES(?,?,?,?)',data.code,uid,p.id,now());return {ok:true}}
  return this.tx(()=>{const rel=this.relation(uid,p.id);
   if(a==='friend_request'){check(rel==='none','Friend request already exists.');check(this.one('SELECT COUNT(*) n FROM friendships WHERE (lo=? OR hi=?)',uid,uid).n<200&&this.one('SELECT COUNT(*) n FROM friendships WHERE (lo=? OR hi=?)',p.id,p.id).n<200,'Friend list or requests full.');this.sql.exec('INSERT INTO friendships VALUES(?,?,?,?,?)',lo,hi,uid,0,now())}
   else if(a==='friend_reply'){check(rel==='incoming'&&typeof data.accept==='boolean','No pending incoming request.');if(data.accept)this.sql.exec('UPDATE friendships SET accepted=1 WHERE lo=? AND hi=?',lo,hi);else this.sql.exec('DELETE FROM friendships WHERE lo=? AND hi=?',lo,hi)}
   else if(a==='friend_remove'){check(rel==='sent'||rel==='friend','No friendship or outgoing request.');this.sql.exec('DELETE FROM friendships WHERE lo=? AND hi=?',lo,hi);this.sql.exec('DELETE FROM invitations WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)',uid,p.id,p.id,uid)}
   else check(false,'Unknown social action.');
   return {relation:this.relation(uid,p.id),notifications:this.notificationCount(uid)};
  })
 }
 updateRatings(g){const ps=g.players,t=now(),old=ps.map(p=>this.one('SELECT * FROM ratings_v2 WHERE uid=?',p.uid)||initial());const rank=i=>i===g.forfeit?-Infinity:ps[i].score;
  ps.forEach((p,i)=>{const opponents=old.flatMap((o,j)=>i===j?[]:[{...o,actual:rank(i)>rank(j)?1:rank(i)<rank(j)?0:.5}]);const n=glicko(old[i],opponents,t);
   this.sql.exec('INSERT INTO ratings_v2 VALUES(?,?,?,?,?,?,?) ON CONFLICT(uid) DO UPDATE SET rating=excluded.rating,rd=excluded.rd,vol=excluded.vol,games=excluded.games,updated=excluded.updated,peak=excluded.peak',p.uid,n.rating,n.rd,n.vol,n.games,n.updated,n.peak);
   this.sql.exec('INSERT INTO rating_history VALUES(?,?,?,?,?)',g.gameid,p.uid,n.rating,n.rating-old[i].rating,t);
  });
 }
 standings(uid){return {rows:this.rows(`WITH totals AS (SELECT results.uid,name,COUNT(*) games,SUM(win) wins,SUM(tie) ties,SUM(score) points,MAX(score) best FROM results JOIN users ON users.id=results.uid GROUP BY results.uid), ranked AS (SELECT ROW_NUMBER() OVER (ORDER BY r.rating DESC,r.rd ASC,name COLLATE NOCASE) place,totals.*,r.rating,r.games ratedGames FROM totals JOIN ratings_v2 r USING(uid)) SELECT * FROM ranked WHERE place<=10 ORDER BY place`).map(r=>[r.place,r.name,r.games,r.wins,r.ties,r.points,r.best,Math.round(r.rating),r.ratedGames<10]),ratingSystem:'Glicko-2'}}
 soloDifficulty(value){check(['medium','hard','computer'].includes(value),'Choose Medium, Hard or Computer.');return value}
 soloStandings(data){const difficulty=this.soloDifficulty(data.difficulty);return {rows:this.rows('SELECT users.name,solo_bests.score,solo_bests.opponent,solo_bests.speed FROM solo_bests JOIN users ON users.id=solo_bests.uid WHERE difficulty=? ORDER BY solo_bests.score DESC,solo_bests.uid LIMIT 10',difficulty).map((r,i)=>[i+1,r.name,r.score,r.opponent,r.speed]),selfReported:true}}
 soloSubmit(data,uid){const difficulty=this.soloDifficulty(data.difficulty),{score,opponent,speed}=data;check([score,opponent].every(n=>Number.isSafeInteger(n)&&n>=-5000&&n<=5000),'Invalid score.');check(['casual','blitz','rapid','standard','tournament','custom'].includes(speed),'Invalid game speed.');check(this.rate('solo:'+uid,8),'Too many score submissions.',429);return this.tx(()=>{this.sql.exec('INSERT INTO solo_bests(uid,difficulty,score,opponent,speed) VALUES(?,?,?,?,?) ON CONFLICT(uid,difficulty) DO UPDATE SET score=excluded.score,opponent=excluded.opponent,speed=excluded.speed WHERE excluded.score>solo_bests.score',uid,difficulty,score,opponent,speed);return {best:this.one('SELECT score FROM solo_bests WHERE uid=? AND difficulty=?',uid,difficulty).score,selfReported:true}})}
 record(g){if(!g.over||g.saved)return;if(g.speed==='tournament'&&g.ranked&&g.dictionary==='BL'){const first=!this.one('SELECT 1 FROM results WHERE game=? LIMIT 1',g.gameid);if(first)this.updateRatings(g);const eligible=g.players.filter((_,i)=>i!==g.forfeit),best=Math.max(...eligible.map(p=>p.score)),shared=eligible.filter(p=>p.score===best).length>1;g.players.forEach((p,i)=>{const top=i!==g.forfeit&&p.score===best;this.sql.exec('INSERT OR IGNORE INTO results VALUES(?,?,?,?,?)',g.gameid,p.uid,p.score,+(top&&!shared),+(top&&shared))})}g.saved=true}
 save(code,g){this.tx(()=>{this.record(g);g.log.length=Math.min(g.log.length,200);this.sql.exec('INSERT INTO rooms VALUES(?,?,?,?,?) ON CONFLICT(code) DO UPDATE SET game=excluded.game,due=excluded.due,seen=excluded.seen,over=excluded.over',code,JSON.stringify(g),nextDeadline(g),g.seen,+g.over);for(const p of g.players)this.sql.exec('INSERT OR IGNORE INTO members VALUES(?,?)',code,p.uid)})}
 remove(code){this.tx(()=>{this.sql.exec('DELETE FROM invitations WHERE code=?',code);this.sql.exec('DELETE FROM members WHERE code=?',code);this.sql.exec('DELETE FROM rooms WHERE code=?',code)});for(const ws of this.ctx.getWebSockets?.()??[]){if(ws.deserializeAttachment()?.code===code)this.close(ws,1000,'Room expired')}}
 load(code){const row=this.one('SELECT game,seen FROM rooms WHERE code=?',code);if(!row)return null;if(row.seen+TTL<=now()&&!this.activeLongGame(JSON.parse(row.game))){this.remove(code);return null}return JSON.parse(row.game)}
 activeLongGame(g){return g.speed==='correspondence'&&!g.over&&g.start!=null}
 myRooms(uid){
  const rooms=[]
  for(const row of this.rows('SELECT code FROM members JOIN rooms USING(code) WHERE uid=? ORDER BY over,seen DESC LIMIT 24',uid)){
   const g=this.load(row.code);if(!g)continue
   const label=g.over?'Finished':g.players.length<g.size?'Waiting':g.players[g.turn].uid===uid?'Your turn':g.players[g.turn].name+' to play'
   rooms.push({code:row.code,label:label+' · '+g.players.filter(p=>p.uid!==uid).map(p=>p.name).join(', ')})
  }
  return {rooms}
 }
 dailyPost(data,uid){
  const day=new Date().toISOString().slice(0,10)
  check(data.day===day,'The daily rack changed. Open today’s challenge.')
  const player={rack:dailyRack(day),score:0}
  const [words,score]=play({board:Array(225).fill('')},player,data.move)
  const valid=this.lexicon('BL')
  check(valid&&words.every(w=>valid(w)),'Choose a valid word.')
  this.sql.exec('DELETE FROM daily_scores WHERE day<?',day)
  this.sql.exec('INSERT INTO daily_scores VALUES(?,?,?) ON CONFLICT(day,uid) DO UPDATE SET score=MAX(score,excluded.score)',day,uid,score)
  return {rows:this.rows('SELECT name,score FROM daily_scores JOIN users ON users.id=daily_scores.uid WHERE day=? ORDER BY score DESC,name COLLATE NOCASE LIMIT 10',day)}
 }
 async schedule(){const row=this.one('SELECT due FROM rooms ORDER BY due LIMIT 1');if(row)await this.ctx.storage.setAlarm(Math.max(Date.now()+20,Math.ceil(row.due*1000)));else await this.ctx.storage.deleteAlarm()}
 close(ws,code,reason){try{ws.close(code,reason)}catch{}}
 broadcast(code,rev){for(const ws of this.ctx.getWebSockets?.()??[]){try{const a=ws.deserializeAttachment();if(a?.code!==code)continue;if(a.expires<=now()){this.close(ws,1008,'Session expired');continue}ws.send(JSON.stringify({type:'changed',code,rev}))}catch{this.close(ws,1011,'Reconnect')}}}
 async alarm(){const t=now();for(const {code,game,seen} of this.rows('SELECT code,game,seen FROM rooms WHERE due<=? ORDER BY due LIMIT 100',t)){const g=JSON.parse(game);if(expire(g,t)){this.save(code,g);this.broadcast(code,g.rev)}if(g.seen+TTL<=t&&!this.activeLongGame(g))this.remove(code)}await this.schedule()}
 async game(data,user){const a=data.action,t=now();let code=data.code,changed=false;try{check(a==='create'||typeof code==='string'&&/^[A-F0-9]{8}$/.test(code),'Invalid room.');let g=a==='create'?null:this.load(code);if(a==='create'||a==='join'){if(g&&g.players.some(p=>p.uid===user.uid)){/* resume */}else{check(a==='create'||g,'Room unavailable. Check the code.');check(this.one('SELECT COUNT(*) n FROM members JOIN rooms USING(code) WHERE uid=? AND over=0 AND seen>?',user.uid,t-TTL).n<ROOM_LIMIT,'Too many active rooms.');if(a==='create'){check(this.one('SELECT COUNT(*) n FROM rooms WHERE seen>?',t-TTL).n<MAX_ROOMS,'Server full.');do{code=randomBytes(4).toString('hex').toUpperCase()}while(this.one('SELECT 1 FROM rooms WHERE code=?',code));g=makeGame(data,t)}join(g,user,t);this.save(code,g);changed=true;this.broadcast(code,g.rev)}}check(g,'Room expired. Return to the lobby.');check(g.players.some(p=>p.uid===user.uid),'Invalid seat.');const tick=now();const oldRev=g.rev;if(expire(g,tick)){this.save(code,g);changed=true;this.broadcast(code,g.rev)}
  if(!['create','join','state'].includes(a)){if(g.over&&oldRev!==g.rev)return view(g,code,user.uid,tick,this.lexicon);g=apply(g,data,user.uid,tick,this.lexicon);this.save(code,g);changed=true;this.broadcast(code,g.rev)}
  return view(g,code,user.uid,now(),this.lexicon)
 }finally{if(changed)await this.schedule()}}
 async fetch(req){const url=new URL(req.url);try{check(allowed(req,this.env),'Origin denied.',403);if(req.method==='OPTIONS')return reply(req,this.env,204,null);if(req.method==='GET'&&url.pathname==='/healthz'){this.one('SELECT 1 AS ok');return reply(req,this.env,200,{status:'ok',backend:'cloudflare-beta'})}const ip=req.headers.get('CF-Connecting-IP')||'unknown';if(url.pathname==='/ws'&&req.method==='GET'){check(req.headers.get('Upgrade')?.toLowerCase()==='websocket','WebSocket required.',426);check(req.headers.get('Origin')&&allowed(req,this.env),'Origin denied.',403);check(this.rate('ws:'+ip,20),'Too many connections.',429);const sockets=this.ctx.getWebSockets();for(const ws of sockets){const a=ws.deserializeAttachment();if(!a||a.expires<=now())this.close(ws,1008,'Session expired')}check(this.ctx.getWebSockets().length<MAX_SOCKETS,'Server busy.',503);const pair=new WebSocketPair();this.ctx.acceptWebSocket(pair[1]);pair[1].serializeAttachment({expires:now()+15});return new Response(null,{status:101,webSocket:pair[0]})}
  check(req.method==='POST'&&url.pathname==='/game','Not found.',404);const data=await boundedJSON(req),a=data.action;check(typeof a==='string'&&actions.has(a),'Unknown action.');let result;if(a==='login'||a==='signup')result=await this.authenticate(data,ip);else if(a==='lists')result={loaded:[],edition:'NWL2023',transport:'ws'};else{const auth=req.headers.get('Authorization')||'';check(auth.startsWith('Bearer '),'Sign in to continue.',401);const user=this.identify(auth.slice(7));check(this.rate('user:'+user.uid,180),'Too many requests. Retry shortly.',429);if(a==='logout'){this.sql.exec('DELETE FROM sessions WHERE key=?',user.key);for(const ws of this.ctx.getWebSockets?.()??[])if(ws.deserializeAttachment()?.key===user.key)this.close(ws,1008,'Signed out');result={}}else if(a==='profile')result={name:user.name,social:true,notifications:this.notificationCount(user.uid)};else if(a==='my_rooms')result=this.myRooms(user.uid);else if(a==='daily_post')result=this.dailyPost(data,user.uid);else if(a==='directory')result=this.directory(data,user.uid);else if(a==='player_profile')result=this.publicProfile(data,user.uid);else if(a==='social')result=this.social(user.uid);else if(['friend_request','friend_reply','friend_remove','invite_send','invite_reply'].includes(a))result=await this.socialChange(a,data,user);else if(a==='standings')result=this.standings(user.uid);else if(a==='solo_standings')result=this.soloStandings(data);else if(a==='solo_submit')result=this.soloSubmit(data,user.uid);else result=await this.game(data,user)}return reply(req,this.env,200,result)
 }catch(e){return reply(req,this.env,e instanceof GameError?e.status:503,{error:e instanceof GameError?e.message:'Service unavailable. Retry shortly.'})}}
 webSocketMessage(ws,message){try{check(typeof message==='string'&&message.length<=256,'Invalid subscription.');const data=JSON.parse(message),a=ws.deserializeAttachment();check(!a?.key&&a?.expires>now()&&data?.action==='subscribe','Invalid subscription.');const user=this.identify(data.session);check(this.rate('user:'+user.uid,180),'Too many requests.',429);check(typeof data.code==='string'&&/^[A-F0-9]{8}$/.test(data.code),'Invalid room.');const g=this.load(data.code);check(g?.players.some(p=>p.uid===user.uid),'Invalid seat.');for(const other of this.ctx.getWebSockets?.()??[]){if(other!==ws&&other.deserializeAttachment()?.key===user.key&&other.deserializeAttachment()?.code===data.code)this.close(other,1000,'New connection')}ws.serializeAttachment({uid:user.uid,key:user.key,code:data.code,expires:user.expires});ws.send(JSON.stringify({type:'ready',code:data.code,rev:g.rev}))}catch{this.close(ws,1008,'Subscription denied')}}
 webSocketClose(ws,code,reason){this.close(ws,code,reason)}
 webSocketError(ws){this.close(ws,1011,'Reconnect')}
}
