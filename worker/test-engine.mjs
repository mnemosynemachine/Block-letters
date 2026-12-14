import assert from 'node:assert/strict';
import {makeGame,join,apply,expire,view,play,settle,settings,values,bonus,tileBag,overtime,nextDeadline} from './engine.mjs';
import {lexicon} from './test-store.mjs';
const t=10000,validWords=new Set(['AT','IT','ATS','QI','ZA']),lex=k=>k==='BL'?w=>validWords.has(w):null;
const setup=(options={})=>{const g=makeGame({speed:'casual',...options},t);for(let i=0;i<g.size;i++)join(g,{uid:i+1,name:'Player'+i},t);g.turn=0;g.players[0].rack=[...'ATHELLO'];return g};
const action=(g,uid,a,extra={},now=t)=>apply(g,{action:a,rev:g.rev,...extra},uid,now,lex);
assert.equal(tileBag.length,100);assert.equal(tileBag.reduce((n,c)=>n+values[c],0),187);assert.equal(Object.keys(bonus).length,61);
assert.deepEqual(settings({}),['standard',900]);for(const minutes of [0,181,2.5,true,'25'])assert.throws(()=>settings({speed:'custom',minutes}));
assert.throws(()=>makeGame({speed:'tournament',dictionary:'NWL'},t));
function score(existing,move,points){const board=Array(225).fill('');for(const [i,c] of existing)board[i]=c;const p={rack:move.map(([,c])=>c===c.toLowerCase()?'?':c),score:0};const [words,got]=play({board},p,move);assert.equal(got,points,words.join(','))}
score([[112,'A'],[113,'T']],[[97,'I']],2);score([[15,'A'],[1,'I']],[[16,'T']],8);score([[79,'A']],[[80,'T']],4);score([[106,'A']],[[105,'T']],6);score([[107,'A']],[[108,'T']],3);score([],Array.from('STREAMS',(c,i)=>[107+i,c]),70);score([],Array.from('QUIZ',(c,i)=>[112+i,c]),44);score([[25,'U']],[[24,'Q'],[26,'A'],[27,'R'],[28,'T']],68);score([[79,'A']],[[80,'t']],1);score([[3,'I']],Array.from('TRAINERS',(c,i)=>[i,c]).filter(([i])=>i!==3),122);
for(const size of [2,3,4]){let g=setup({size,speed:'tournament'});assert.equal(g.bag.length,100-7*size);g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});assert.equal(g.players[0].score,4);assert.deepEqual(g.review.eligible,Array.from({length:size-1},(_,i)=>i+1));assert.equal(g.review.deadline,t+60);assert.throws(()=>action(g,1,'challenge',{words:[0]}));const v=view(g,'TEST',1,t,lex);assert.equal(v.rack.length,5);assert(v.players.every(p=>p.length===2));assert(!('oldRack' in v.review));assert(!('gameid' in v));for(let uid=2;uid<=size;uid++)g=action(g,uid,'accept',{reviewId:g.review.id});assert.equal(g.players[0].rack.length,7);assert.equal(g.review,null);for(let j=0;j<6;j++)g=action(g,g.turn+1,'pass');assert(g.over);assert.equal(g.fees.length,size)}
for(const policy of ['lose','free','five']){let g=setup({size:4,policy});const bag=g.bag.slice();g=action(g,1,'play',{move:[[112,'H'],[113,'L']]});g=action(g,4,'challenge',{words:[0]});assert(!g.board.some(Boolean));assert.deepEqual(g.players[0].rack,[...'ATHELLO']);assert.deepEqual(g.bag,bag);assert.equal(g.players[0].score,0);g=setup({policy});g.board[15]='A';g.board[1]='I';g=action(g,1,'play',{move:[[16,'T']]});g=action(g,2,'challenge',{words:[0,1]});assert.equal(g.players[0].score,policy==='five'?18:8);assert.equal(g.turn,policy==='lose'?0:1)}
// Whole-play challenges ignore older clients' partial word selections.
for(const speed of ['casual','tournament']){let x=setup({speed});x.board[15]='A';x.board[1]='X';x=action(x,1,'play',{move:[[16,'T']]});assert.equal(x.review.words.length,2);const good=x.review.words.indexOf('AT');assert(good>=0);x=action(x,2,'challenge',{words:[good]});assert.equal(x.board[16],'');assert.equal(x.players[0].score,0);assert.deepEqual(x.players[0].rack,[...'ATHELLO']);}
{let x=setup({policy:'five'});x.board[15]='A';x.board[1]='I';x=action(x,1,'play',{move:[[16,'T']]});x=action(x,2,'challenge');assert.equal(x.players[0].score,18);}
let g=setup({size:4});g.players[1].rack=[...'SONRIME'];g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});const before=structuredClone(g),old=g.review.id;assert.throws(()=>action(g,2,'play',{move:[[1,'S']]}));assert.deepEqual(g,before);g=action(g,2,'play',{move:[[114,'S']]});assert.deepEqual(g.review.words,['ATS']);assert.throws(()=>action(g,4,'challenge',{words:[0],reviewId:old}));assert.equal(g.turn,2);
for(const a of ['pass','swap']){g=setup({size:3});g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});g=action(g,2,a,{tiles:g.players[1].rack.slice(0,1)});assert.equal(g.review,null);assert.throws(()=>action(g,3,'challenge',{words:[0]}))}
g=setup({size:3});g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});assert(!expire(g,t+59.999));assert(expire(g,t+60));assert.equal(g.review,null);assert.throws(()=>action(g,3,'challenge',{words:[0]},t+60));
g=setup({size:4,dictionary:'NWL'});g=action(g,1,'play',{move:[[112,'H'],[113,'L']]});g=action(g,3,'challenge',{words:[0]});assert.deepEqual(g.ruling,['HL']);assert(!g.ranked);assert.throws(()=>action(g,2,'rule',{valid:false}));g=action(g,3,'rule',{valid:false},t+90);assert(!g.board.some(Boolean));
g=setup({size:4,speed:'tournament'});g.bag=[];g.players[0].rack=['A','T'];g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});assert(g.review.closing);assert.throws(()=>action(g,2,'pass'));assert(expire(g,t+60));assert(g.over);assert.equal(g.elapsed[1],0);
g=setup({size:4,speed:'tournament'});g.elapsed[0]=2099;assert.equal(nextDeadline(g),t+1);assert(!expire(g,t+.99));assert(expire(g,t+1));assert.equal(g.forfeit,0);assert.equal(g.fees[0],100);
assert.deepEqual([1499,1500,1500.9,1501,1560,1561].map(v=>overtime(v)),[0,0,0,10,10,20]);for(const w of ['QI','ZA','PHO','AT','BITCOIN','BLOCKCHAIN','AA','ZZZ'])assert(lexicon('BL')(w),w);assert(!lexicon('BL')('ZXQZX'));assert(!lexicon('BL')('A'));assert(!lexicon('NWL'));
console.log('Rules: tile counts, premium scoring, blanks, bingos, 2–4 seats, review, rollback, three policies, manual decisions, final play, clocks, overtime, dictionary passed.');

{let g=setup({speed:'tournament'});g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});g=action(g,2,'accept');assert.equal(g.stats[0].turns,1);assert.equal(g.stats[0].bestWord,'AT');assert.equal(g.stats[0].bestWordPoints,4);g=action(g,1,'resign');assert(g.over&&g.ranked&&g.forfeit===0&&g.endReason==='resigned');assert.throws(()=>action(g,2,'pass'))}
{let g=setup({size:3,speed:'tournament'});g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});g=action(g,3,'resign');assert(g.over&&!g.ranked&&g.forfeit===2&&!g.board.some(Boolean)&&g.stats[0].turns===0)}
console.log('Resignation, pending-play rollback and confirmed word statistics passed.');


const challengeEvent=g=>JSON.parse(g.log.find(x=>x.includes(' · Result: ')).split(' · Result: ')[1]);
for(const policy of ['lose','free','five']){
 let g=setup({size:4,policy});g.board[15]='A';g.board[1]='X';g=action(g,1,'play',{move:[[16,'T']]});g=action(g,4,'challenge');
 const result=challengeEvent(g);assert.equal(result.valid,false);assert.deepEqual(result.invalidWords,['XT']);assert.equal(result.challenger,'Player3');assert.equal(result.player,'Player0');
 for(let uid=1;uid<=4;uid++)assert.deepEqual(challengeEvent(view(g,'TEST',uid,t,lex)),result);
 g=setup({size:4,policy});g=action(g,1,'play',{move:[[112,'A'],[113,'T']]});g=action(g,2,'challenge');const failed=challengeEvent(g);assert.equal(failed.valid,true);assert.deepEqual(failed.invalidWords,[]);assert.equal(failed.penalty,policy==='lose'?'Next turn forfeited':policy==='five'?'+5 points to Player0':'No penalty');
}
{let g=setup({dictionary:'NWL'});g=action(g,1,'play',{move:[[112,'H'],[113,'L']]});g=action(g,2,'challenge');g=action(g,2,'rule',{valid:false});assert.equal(challengeEvent(g).invalidWords,null)}
console.log('Challenge results are identical for all seats, with exact automatic invalid words and all penalty modes.');
{
 let g=setup({speed:'correspondence'})
 assert.equal(nextDeadline(g),t+86400)
 assert.throws(()=>action(g,1,'play',{move:[[112,'L'],[113,'L']]}))
 g=action(g,1,'play',{move:[[112,'A'],[113,'T']]},t+86399)
 assert.equal(g.turn,1);assert.equal(g.review,null);assert.equal(g.players[0].score,4)
 assert.equal(nextDeadline(g),t+86399+86400)
 assert.deepEqual(g.elapsed,[0,0])
 assert.equal(view(g,'room',2,t+86400,lex).turns,undefined)
 assert(!expire(g,t+86399+86399));assert(expire(g,t+86399+86400))
 assert(g.over);assert.equal(g.forfeit,1)
 const own=view(g,'room',1,t+172800,lex),other=view(g,'room',2,t+172800,lex)
 assert.deepEqual(own.turns[0].rack,[...'ATHELLO'])
 assert.deepEqual(other.turns[0].tiles,[[112,'A'],[113,'T']])
 assert(!Object.hasOwn(other.turns[0],'rack'))
 assert.equal(own.ranked,false)
}
console.log('Correspondence validation, deadline, expiry and per-seat replay visibility passed.')
