const vm=require('vm'),fs=require('fs'),assert=require('assert')
function client(storage=new Map(),href='http://localhost/'){
 const nodes={},location=new URL(href),history={state:null,replaceState(_state,_title,url){location.href=url}}
 function element(){return {children:[],value:'',style:{},attrs:{},get textContent(){return this._text||''},set textContent(x){this._text=x;this.children=[]},append(x){this.children.push(x)},prepend(x){this.children.unshift(x)},replaceChildren(){this.children=[]},setAttribute(k,v){this.attrs[k]=v},getAttribute(k){return this.attrs[k]},closest(){return this},showModal(){this.open=true},close(){this.open=false}}}
 const get=id=>nodes[id]??=element()
 const html=fs.readFileSync('docs/index.html','utf8')
 get('tileData').textContent=html.split('type="application/json">')[1].split('</script>')[0]
 get('boardData').textContent=html.split('id="boardData" type="application/json">')[1].split('</script>')[0]
 get("dictionary").value="NWL"
 const ctx=vm.createContext({localStorage:{getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},URL,location,history,crypto:require('crypto').webcrypto,document:{documentElement:element(),createElement:element,getElementById:get,elementFromPoint:()=>nodes.dropTarget},fetch:(path,opt)=>fetch(new URL(path,'http://127.0.0.1:8765/'),opt),setInterval(){},setTimeout,clearTimeout,AbortSignal,confirm:()=>{throw Error('Native confirmation is forbidden')}})
 vm.runInContext(fs.readFileSync('docs/index.html','utf8').split('<script>')[1].split('</script>')[0],ctx)
 ctx.testVocabulary=fs.readFileSync('docs/bot-vocabulary.txt','utf8');vm.runInContext('botRank=parseBotVocabulary(testVocabulary)',ctx)
 return {drop:i=>{nodes.dropTarget=get('board').children[i]},run:src=>vm.runInContext(src,ctx),bag:()=>vm.runInContext('table.bag.concat(...table.racks).sort().join("")',ctx),get,send:ctx.send,state:()=>vm.runInContext('state',ctx)}
}
async function play(c,n=3){
 assert.equal(c.get("rack").children.length,7)
 assert.equal(c.get('board').children.length,225)
 const blankProbe=c.run("tile('choices','?','',()=>{})");assert.equal(blankProbe.textContent,'');assert.equal(blankProbe.children.length,0);assert.equal(blankProbe.getAttribute('aria-label'),'Blank tile');const assignedProbe=c.run("tile('choices','q','',()=>{})");assert.equal(assignedProbe.textContent,'Q');assert.equal(assignedProbe.children.length,0);assert(assignedProbe.className.includes('assignedBlank'));assert(assignedProbe.getAttribute('aria-label').includes('0 points'));c.get('choices').replaceChildren()
 assert(c.get('rack').children.every(b=>b.getAttribute('aria-label')==='Blank tile'?b.textContent===''&&b.children.length===0:/^\d+$/.test(b.children[0].textContent)))
 for(let i=0;i<n;i++){
  c.get('rack').children[i].onclick()
  c.get('board').children[112-i].onclick()
  if(c.get('wild').open)c.get('letters').children[0].onclick()
 }
 const predicted=+c.get('preview').textContent.split('+').pop()
 const k=c.state().turn
 await c.get('play').onclick()
 assert(c.get('playLabel').textContent.includes('+'))
 assert(c.state().log[0].includes('+'))
 assert(predicted>0)
 assert.equal(c.state().players[k][1],predicted)
}
(async()=>{
{
 const c=client()
 for(const id of ['rules','preferences','leaders','personalStats','exchange','playerDirectory','wild','confirmDialog']){
  const d=c.get(id);d.getBoundingClientRect=()=>({left:10,top:10,right:110,bottom:110});d.showModal()
  const inside={target:d,clientX:50,clientY:50},outside={target:d,clientX:0,clientY:0}
  d.onpointerdown(inside);d.onclick(inside);assert(d.open,id+' closed inside')
  d.onpointerdown(inside);d.onclick(outside);assert(d.open,id+' closed after inside drag')
  d.onpointerdown(outside);d.onclick(outside);assert(!d.open,id+' did not dismiss')
 }
 assert.equal(c.run("themeNames.ocean"),'Jade')
 console.log('All modal backdrops dismiss safely; Jade preserves existing theme key.')
}
{
 const c=client(new Map(),'https://tile-and-error.mnemosynemachine.workers.dev/?utm_source=chatgpt.com&room=ABCD12#rules')
 assert.equal(c.run('location.href'),'https://tile-and-error.mnemosynemachine.workers.dev/?room=ABCD12#rules')
 assert.equal(c.run('incomingRoom'),'ABCD12')
 assert.equal(c.run("roomInviteURL('ABCD12')"),'https://tile-and-error.mnemosynemachine.workers.dev/?room=ABCD12')
 assert.equal(c.run('socketURL()'),'wss://tile-and-error.mnemosynemachine.workers.dev/ws')
 c.run("session='test';account='Test';restoreLobby()");assert.equal(c.get('code').value,'ABCD12');assert.equal(c.run('soloMode'),false)
 assert.equal(c.run("cleanReferralURL('https://example.com/?utm_source=chatgpt.com&utm_medium=chat&gclid=123')"),'https://example.com/')
 assert.equal(c.run("cleanReferralURL('https://example.com/?room=ABCDE&view=game')"),'https://example.com/?room=ABCDE&view=game')
 assert.equal(client().run('socketURL()'),'ws://localhost/ws')
 console.log('Clean URL, direct invite and same-origin WebSocket endpoint checks passed.')
}
{
 const c=client();c.run('botRank=null');c.get('guestSolo').onclick();c.get('difficulty').value='medium';c.get('format').value='casual'
 await c.get('soloStart').onclick()
 assert(c.state()?.solo,c.get('notice').textContent);assert.equal(c.state().difficulty,'medium')
 assert(c.run('houseWords.size===183997&&botRank.size===30000&&[...botRank.keys()].every(w=>houseWords.has(w))'))
 c.get('back').onclick();c.get('guestExit').onclick()
 const unrestricted=client();unrestricted.run('botRank=null');unrestricted.get('guestSolo').onclick();unrestricted.get('difficulty').value='computer';unrestricted.get('format').value='casual'
 await unrestricted.get('soloStart').onclick()
 assert.equal(unrestricted.state()?.difficulty,'computer');assert(unrestricted.run('botRank===null&&houseWords.size===183997'))
 unrestricted.get('back').onclick();unrestricted.get('guestExit').onclick()
 console.log('Actual solo startup downloads and validates both vocabularies; Computer skips the frequency download.')
}
{
 const storage=new Map(),a=client(storage);a.get('guestSolo').onclick();a.get('difficulty').value='medium';a.get('format').value='standard'
 await a.get('soloStart').onclick()
 a.run("clearTimeout(botTimer);botTimer=null;state.elapsed=[12,8];state.stamp=Date.now();saveSolo()")
 const saved=a.run("readSoloSave()");assert(saved);assert.equal(saved.owner,'guest');assert(saved.state.rack===undefined)
 assert(!JSON.stringify(saved).includes('session'));assert(!JSON.stringify(saved).includes('password'))
 const before=a.state().board.join('.'),rack=a.run("table.racks.map(r=>r.join('')).join('/')"),bag=a.run("table.bag.join('')")
 a.get('back').onclick();assert(!a.get('soloResumeBox').hidden)
 const b=client(storage);b.get('guestSolo').onclick();assert(!b.get('soloResumeBox').hidden)
 await b.get('soloResume').onclick();assert.equal(b.state().board.join('.'),before);assert.equal(b.run("table.racks.map(r=>r.join('')).join('/')"),rack);assert.equal(b.run("table.bag.join('')"),bag);assert.equal(b.state().difficulty,'medium')
 b.run("clearTimeout(botTimer);botTimer=null");b.get('back').onclick()
 const originalSave=storage.get('block-letters:solo:v1');let op=b.get('soloStart').onclick();assert(b.get('confirmDialog').open);b.get('confirmNo').onclick();await op;assert.equal(storage.get('block-letters:solo:v1'),originalSave);assert(!b.state())
 op=b.get('soloStart').onclick();assert(b.get('confirmDialog').open);b.get('confirmYes').onclick();await op;assert(b.state());assert.notEqual(storage.get('block-letters:solo:v1'),originalSave);b.run('clearTimeout(botTimer);botTimer=null');b.get('back').onclick()
 const other=client(storage);other.run("session='other-test';account='Other';soloMode=true");assert.equal(other.run('readSoloSave()'),null)
 const entry=storage.get('block-letters:solo:v1');storage.set('block-letters:solo:v1','{"v":1}');assert.equal(b.run('readSoloSave()'),null);storage.set('block-letters:solo:v1',entry)
 assert(b.run("!botExchange([... 'QQAZT??']).includes('?')&&botExchange([... 'QQAZT??']).length>0"))
 assert(b.run("rackLeaveValue(['A','E','S','T','?'])>rackLeaveValue(['Q','Q','Z','J','V'])"))
 console.log('Solo save recovery, privacy, corruption rejection and better rack management passed.')
}
{
 const storage=new Map(),c=client(storage)
 assert.equal(c.run("document.documentElement.getAttribute('data-appearance')"),'auto')
 assert.equal(c.get('boardTheme').value,'walnut')
 c.get('appearanceChoice').value='dark';c.get('boardTheme').value='classic';c.get('appearanceChoice').onchange()
 assert.equal(c.run("document.documentElement.getAttribute('data-appearance')"),'dark')
 const reload=client(storage);assert.equal(reload.get('boardTheme').value,'classic');assert.equal(reload.get('appearanceChoice').value,'dark')
 for(const theme of ['walnut','classic','dark','minimal','marble','black-marble','ocean','terracotta','glass','bamboo']){
  c.get('boardTheme').value=theme;c.get('boardTheme').onchange()
  assert.equal(c.run("document.documentElement.getAttribute('data-site')"),theme)
  assert.equal(c.run("document.documentElement.getAttribute('data-board')"),'walnut')
 }
 c.get('appearanceChoice').value='light';c.get('appearanceChoice').onchange()
 assert.equal(c.run("document.documentElement.getAttribute('data-appearance')"),'light')
 assert.equal(c.run("document.documentElement.getAttribute('data-resolved-appearance')"),'light')
 c.get('appearanceChoice').value='dark';c.get('appearanceChoice').onchange();assert.equal(c.run("document.documentElement.getAttribute('data-resolved-appearance')"),'dark')
 c.get('appearanceChoice').value='auto';c.get('appearanceChoice').onchange();assert.equal(c.run("document.documentElement.getAttribute('data-resolved-appearance')"),'light')
 c.get('appearanceChoice').value='light';c.get('appearanceChoice').onchange()
 assert.equal(client(storage).get('boardTheme').value,'bamboo')
 c.get('theme-ocean').onpointerenter({pointerType:'mouse'});assert.equal(c.run("document.documentElement.getAttribute('data-site')"),'ocean');assert.equal(client(storage).get('boardTheme').value,'bamboo');assert.equal(c.get('theme-ocean').onpointerleave,undefined);assert.equal(c.run("document.documentElement.getAttribute('data-site')"),'ocean');c.get('themeOptions').onpointerleave();assert.equal(c.run("document.documentElement.getAttribute('data-site')"),'bamboo');c.get('theme-terracotta').onfocus();assert.equal(c.run("document.documentElement.getAttribute('data-site')"),'terracotta');c.get('themeOptions').onfocusout({relatedTarget:null});assert.equal(c.run("document.documentElement.getAttribute('data-site')"),'bamboo');c.get('theme-ocean').onclick();assert.equal(client(storage).get('boardTheme').value,'ocean');c.get('theme-bamboo').onclick();
 const html=fs.readFileSync('docs/index.html','utf8');assert(!html.includes('id="personalStatsButton"'));assert(html.includes('--page:#fff;'));assert(html.includes('class="betaMark">Beta</span>'));assert(html.includes('href="mailto:hello@secondlifelabs.org?subject=Tile%20%26%20Error%20'+html.match(/class="releaseMark">(v[\d.]+)</)[1]+'%20feedback"'));assert(!/class="releaseMark">[^<]*patch/i.test(html))
 const nav=html.match(/<nav class="headerTools"[^]*?<\/nav>/)[0];assert(nav.indexOf('id="ranking"')<nav.indexOf('id="help"')&&nav.indexOf('id="help"')<nav.indexOf('id="appearance"'));assert.equal((nav.match(/class="headerIcon"/g)||[]).length,6);assert(nav.includes('id="focusLobby"')&&nav.includes('id="sound"'));assert(nav.indexOf('id="players"')<nav.indexOf('id="ranking"'))
 c.get('help').onclick();assert(c.get('rules').open);c.get('rules').close()
 c.get('appearance').onclick();assert(c.get('boardPreferences').hidden);c.get('preferences').close()
 c.get('guestSolo').onclick();assert(!c.get('menu').hidden);assert(c.get('ranking').hidden);assert(c.get('logout').hidden)
 c.get('name').value='Guest';c.get('name').oninput();assert.equal(c.get('identity').textContent,'Guest')
 c.get('identity').onclick();assert(c.get('personalStats').open);c.get('personalStats').close()
 c.get('difficulty').value='medium';c.get('format').value='casual';await c.get('soloStart').onclick()
 c.get('appearance').onclick();assert(!c.get('boardPreferences').hidden);c.get('preferences').close()
 assert.equal(c.run("document.documentElement.getAttribute('data-focus-play')"),'false');c.get('focusToggle').onclick();assert.equal(c.run("document.documentElement.getAttribute('data-focus-play')"),'true');assert.equal(c.get('focusToggle').getAttribute('aria-label'),'Exit focus');assert.equal(client(storage).run("document.documentElement.getAttribute('data-focus-play')"),'true');c.get('focusToggle').onclick();assert.equal(c.run("document.documentElement.getAttribute('data-focus-play')"),'false');assert.equal(c.get('game').getAttribute('data-focus-eligible'),'true');assert(!html.includes('<div class="legend">'));assert(html.includes('id="undo" title="Return unsubmitted letters to the rack">Undo</button>'))
 assert.equal(c.get('bag').textContent,'86 letters left');c.run('const originalBagForLabel=state.bag;state.bag=1;render()');assert.equal(c.get('bag').textContent,'1 letter left');c.run('state.bag=originalBagForLabel;render()')
 c.run("const previousSpeed=state.speed,previousSkips=state.skips;state.speed='tournament';state.skips=2;render()");assert.equal(c.get('bag').children.length,0);c.run('state.skips=3;render()');assert.equal(c.get('bag').children[0].textContent,' · 3/6 scoreless');assert.equal(c.get('bag').children[0].className,'scorelessWarning');c.run('state.skips=4;render()');assert.equal(c.get('bag').children[0].textContent,' · 4/6 scoreless');assert.equal(c.get('bag').children[0].className,'scorelessWarning');c.run('state.skips=5;render()');assert.equal(c.get('bag').children[0].textContent,' · 5/6 scoreless');c.run('state.skips=0;render()');assert.equal(c.get('bag').children.length,0);c.run('state.speed=previousSpeed;state.skips=previousSkips;render()')
 c.run("clearTimeout(botTimer);botTimer=null;state.turn=0;state.rack=table.racks[0];state.rack.splice(0,7,...'ATHELLO');render()")
 const b=c.get('rack').children[0],ev={pointerId:1,button:0,clientX:10,clientY:10,preventDefault(){}}
 let prevented=0;const touch={...ev,preventDefault(){prevented++}}
 b.onpointerdown(touch);assert.equal(c.run("document.documentElement.getAttribute('data-tile-drag')"),'true')
 b.onpointercancel(touch);assert.equal(c.run("document.documentElement.getAttribute('data-tile-drag')"),'false');assert(c.get('dragGhost').hidden)
 b.onpointerdown(touch);b.onpointerup(touch);assert.equal(c.run('selected'),0);assert.equal(c.run('draft().length'),0)
 const again=c.get('rack').children[0];c.drop(112);again.onpointerdown(touch);again.onpointermove({...touch,clientX:50});again.onpointerup({...touch,clientX:50})
 assert(prevented>=5);assert.equal(c.run("document.documentElement.getAttribute('data-tile-drag')"),'false');assert(c.get('dragGhost').hidden)
 assert.equal(c.run('draft().length'),1);assert.equal(c.run('draft()[0][0]'),112)
 const reverse=c.get('board').children[112];assert.equal(typeof reverse.onpointerdown,'function')
 reverse.onpointerdown(touch);reverse.onpointermove({...touch,clientX:50});reverse.onpointercancel(touch);assert.equal(c.run('draft().length'),1);assert.equal(reverse.style.opacity,'')
 const scale=c.run("[50,150,225].map(y=>dragScale(50,y,{left:0,right:100,top:0,bottom:100},{left:0,right:100,top:200,bottom:250}))");assert.deepEqual(Array.from(scale),[0,.5,1])

 c.get('rack').children[1].onclick();c.get('board').children[113].onclick()
 await c.get('play').onclick();c.run("clearTimeout(botTimer);botTimer=null;botAct(state);clearTimeout(botTimer);botTimer=null")
 assert.equal(c.state().stats[0].bestWord,'AT');assert.equal(c.state().stats[0].bestWordPoints,4)
 {const op=c.get('resign').onclick();assert(c.get('confirmDialog').open);c.get('confirmYes').onclick();await op}assert(c.state().over);assert.equal(c.state().forfeit,0);assert(!c.get('postGame').hidden)
 assert.equal(c.run("readStats().medium.losses"),1);c.run('render()');assert.equal(c.run("readStats().medium.losses"),1)
 c.get('identity').onclick();assert(c.get('personalStats').open);assert(c.get('personalStatsRows').children[0].children[1].textContent.includes('1 losses'));c.get('personalStats').close()
 const id=c.state().localId;await c.get('rematch').onclick();assert(!c.state().over);assert.notEqual(c.state().localId,id);assert.equal(c.state().difficulty,'medium')
 c.run("clearTimeout(botTimer);botTimer=null");c.get('back').onclick();c.get('guestExit').onclick()
 console.log('Appearance persistence, pointer placement, confirmed word statistics, resignation, personal totals and rematch passed')
}
{
 const storage=new Map(),c=client(storage)
 c.run("signedIn({session:'test',name:'David'})");c.get('soloTab').onclick()
 c.get('difficulty').value='hard';c.get('difficulty').onchange()
 c.get('format').value='custom';c.get('format').onchange()
 c.get('minutes').value='12';c.get('minutes').onchange()
 c.get('policy').value='five';c.get('policy').onchange()
 const reload=client(storage);reload.run("signedIn({session:'test',name:'David'})")
 assert(reload.run('soloMode'));assert.equal(reload.get('difficulty').value,'hard');assert.equal(reload.get('format').value,'custom');assert.equal(+reload.get('minutes').value,12);assert.equal(reload.get('policy').value,'five')
 reload.get('localTab').onclick();reload.get('size').value='4';reload.get('size').onchange()
 const same=client(storage);same.run("signedIn({session:'test',name:'David'})")
 assert(!same.get('localNames').hidden);assert.equal(+same.get('size').value,4)
 const other=client(storage);other.run("signedIn({session:'test',name:'Other'})")
 assert(other.get('localNames').hidden&&!other.run('soloMode'));assert.equal(other.get('difficulty').value,'medium')
 const html=fs.readFileSync('docs/index.html','utf8');assert(!html.match(/<header>.*?id="logout".*?<\/header>/s));assert(html.match(/<dialog id="preferences">.*?id="logout".*?<\/dialog>/s))
 other.get('appearance').onclick();assert(!other.get('accountSettings').hidden&&!other.get('logout').hidden)
 other.run('signOutView()');assert(other.get('logout').hidden&&other.get('accountSettings').hidden&&!other.get('preferences').open)
 other.get('appearance').onclick();assert(other.get('accountSettings').hidden)
 console.log('Per-account last lobby mode and game preferences restored; logout only in signed-in Settings.')
}
for(let size of [2,3,4]){
 const group=Array.from({length:size},()=>client()),a=group[0]
 for(const c of group){
  c.get('handle').value='Demo'+require('crypto').randomBytes(4).toString('hex')
  c.get('secret').value=require('crypto').randomBytes(16).toString('hex')
  c.get('authSwitch').onclick()
  await c.get('auth').onsubmit({preventDefault(){}})
  assert(c.get('auth').hidden,c.get('authStatus').textContent)
  assert(!c.get('ranking').hidden&&!c.get('logout').hidden);c.get('identity').onclick();assert(c.get('personalStats').open);c.get('personalStats').close()
 }
 await a.send('create',{name:'Host',size,speed:'tournament'})
 for(const c of group.slice(1))await c.send('join',{name:'Guest',code:a.state().code})
 await a.send('state')
 const start=a.state().turn,c=group[start]
 await c.send('state')
 assert.equal(c.state().bag,100-size*7)
 await play(c,7)
 assert.equal(c.state().rack.length,0)
 for(let i=1;i<size;i++){
  const reviewer=group[(start+i)%size]
  await reviewer.send('state')
  await reviewer.get('accept').onclick()
 }
 await c.send('state')
 assert.equal(c.state().rack.length,7)
 for(let i=0;i<6;i++){
 const player=group[(start+i+1)%size];await player.send('state');await player.send('pass')
 }
 await a.send('state');assert(a.state().over)
 await a.get('ranking').onclick()
 assert(a.get('rankRows').children.length>=size)
 const full=client()
 full.run("session='local-test'")
 full.get('size').value=size
 full.run('startLocal()')
 full.get('reveal').onclick()
 full.state().rack.splice(0,7,...'YLKCIUQ')
 assert.deepEqual(full.state().bonus,c.state().bonus)
 assert.equal(full.get('board').children[112].textContent,'★')
 await play(full,7)
 assert.equal(full.state().players.reduce((n,p)=>n+p[1],0),102)
 const local=client()
 local.run("session='local-test'")
 local.get('size').value=size
 local.run('startLocal()')
 assert.equal(local.state().bag,100-size*7)
 assert.equal(local.bag(),Object.entries(JSON.parse(local.get('tileData').textContent)).map(([c,[n]])=>c.repeat(n)).join(''))
 assert.deepEqual(Object.entries(local.state().values),Object.entries(c.state().values))
 local.get('reveal').onclick()
 local.state().rack.splice(0,3,'?','T','E')
 await play(local)
 assert.equal(local.state().board[112],'a')
 assert.equal(local.state().players.reduce((n,p)=>n+p[1],0),4)
 local.get('reveal').onclick()
 while(local.state().review){await local.get('accept').onclick();local.get('reveal').onclick()}
 local.get('swap').onclick()
 local.get('choices').children[1].onclick()
 await local.get('trade').onclick()
 assert.equal(local.state().skips,0)
 for(let j=0;j<2*size;j++){
  local.get('reveal').onclick()
  {const op=local.get('pass').onclick();assert(local.get('confirmDialog').open);local.get('confirmYes').onclick();await op}
 }
 assert(local.state().over&&local.state().log[0].startsWith('Net adjustments'))
 assert(local.get('cover').hidden)
 const final=client()
 final.run("session='local-test'")
 final.get('size').value=size
 final.run('startLocal()')
 final.get('reveal').onclick()
 final.run("table.bag=[];state.bag=0;state.board[112]='A';table.racks.forEach((r,i)=>r.splice(0,r.length,...(i===state.turn?'T':'?Q')))")
 const who=final.state().turn
 await final.send('play',{move:[[113,'T']]})
 assert(!final.state().over)
 while(final.state().review){final.get('reveal').onclick();await final.get('accept').onclick()}
 assert(final.state().over)
 assert(final.get('scores').children.every(d=>d.children.at(-1).textContent.match(/ = −?\d+$/)))
 final.state().players.forEach((p,i)=>assert.equal(p[1],i===who?2+10*(size-1):-10))
 console.log(size,'local + online passed')
}
{
 const h=client()
 h.run("session='local-test'")
 h.get('dictionary').value='BL'
 h.get('size').value='2'
 await h.run("fetch('/Block-Letters-Words.txt').then(r=>r.text()).then(str=>houseWords=parseHouse(str))")
 h.run("startLocal();state.rack.splice(0,7,...'QIABCDE')")
 h.get('reveal').onclick()
 await h.send('play',{move:[[112,'Q'],[113,'I']]})
 h.get('reveal').onclick()
 await h.send('challenge',{words:[0]})
 assert(!h.state().ruling&&h.state().board[112]==='Q')
 assert(h.run("table.lex.has('PHO')&&!table.lex.has('ZXQZX')"))
 console.log('House dictionary and local automatic rulings passed')
}
for(const policy of ['lose','five','free']){
 const x=client()
 x.run("session='local-test'")
 x.get('size').value=2;x.get('policy').value=policy;x.get('format').value='tournament'
 x.run("houseWords=new Set(['AT']);startLocal();table.lex=null");x.get('reveal').onclick()
 const a=x.state().turn
 x.run("state.rack.splice(0,7,...'ATHELLO');state.elapsed[state.turn]=1561")
 await x.send('play',{move:[[112,'A'],[113,'T']]})
 x.get('reveal').onclick()
 assert(!x.get('challenge').disabled)
 await x.get('challenge').onclick()
 assert(x.state().ruling)
 await x.get('invalid').onclick()
 assert(!x.state().board.some(Boolean))
 assert.equal(x.state().skips,1)
 x.get('reveal').onclick()
 await x.send('pass')
 x.get('reveal').onclick()
 x.run("table.lex=new Set(['AT'])")
 await x.send('play',{move:[[112,'A'],[113,'T']]})
 x.get('reveal').onclick()
 await x.send('challenge',{words:[0]})
 assert.equal(x.state().turn,policy==='lose'?a:1-a)
 assert.equal(x.state().players[a][1],policy==='five'?9:4)
 for(let i=x.state().skips;i<6;i++){
  assert(!x.state().over)
  x.get('reveal').onclick();await x.send('pass')
 }
 assert(x.state().over)
 assert.equal(x.state().fees[a],20)
}
console.log('Local challenge controls, penalties, clocks and scoreless end passed')
for(const [speed,limit] of Object.entries({standard:900,rapid:600,blitz:300,casual:0,tournament:1500,custom:1500})){
 const c=client()
 c.run("session='local-test'")
 c.get('size').value=2
 c.get('format').value=speed
 c.get('minutes').value=25
 c.run("houseWords=new Set(['AT']);startLocal()")
 const s=c.state()
 assert.equal(s.limit,limit)
 assert(c.get('gameRules').textContent.includes('Unranked'))
 if(!limit){assert(c.get('scores').children.every(row=>!row.className.includes('timed')));continue}
 const stamp=t=>{s.elapsed[s.turn]=t;s.stamp=Date.now();c.run('updateClocks()')}
 stamp(limit-299);assert.equal(c.get('clock'+s.turn).className,'soon')
 stamp(limit-59);assert.equal(c.get('clock'+s.turn).className,'late')
 stamp(limit+61);assert(c.get('clock'+s.turn).textContent.includes('−20'))
 stamp(limit+600);assert.equal(!!s.over,speed==='tournament')
}
{
 const c=client();c.run("session='local-test';houseWords=new Set(['AT'])");c.get('size').value=2;c.get('format').value='standard';c.run('startLocal()');
 c.run('state.elapsed=[10,20];state.turn=0;state.stamp=Date.now()-5000')
 let t=c.run('elapsed(state)');assert(t[0]>=15&&t[0]<16);assert.equal(t[1],20)
 c.run('state.elapsed=elapsed(state);state.turn=1;state.stamp=Date.now()-3000')
 t=c.run('elapsed(state)');assert(t[0]>=15&&t[0]<16);assert(t[1]>=23&&t[1]<24)
 c.run('updateClocks()');assert(/^\d+:\d\d$/.test(c.get('clock1').textContent))
}
console.log('All clock speeds, warning colors, inactive clock freezing and local tournament forfeits passed')
const y=client()
y.run("session='local-test'")
y.get('size').value=4
y.get('format').value='casual'
y.run("startLocal();state.rack.splice(0,7,...'ATHELLO')")
y.get('reveal').onclick()
await y.send('play',{move:[[112,'A'],[113,'T']]})
y.get('coverReview').onclick()
assert(y.get('rack').hidden)
const next=y.state().turn
const third=(next+1)%4
y.get('challenger').value=String(third)
assert(!y.get('challenge').disabled)
await y.get('challenge').onclick()
assert.equal(y.state().review.challenger,third)
await y.get('valid').onclick()
assert.equal(y.state().turn,next)
assert.equal(y.run('table.lost['+third+']'),1)
y.get('returnRack').onclick();y.get('reveal').onclick()
y.run("state.rack.splice(0,7,...'SILKEND');render()")
y.get('rack').children[0].onclick();y.get('board').children[114].onclick()
assert.equal(y.run('draft().length'),1)
y.run('state.review.deadline=Date.now()-100;updateReview()')
assert(!y.state().review)
assert.equal(y.run('draft()[0][1]'),'S')
await y.get('play').onclick()
assert.equal(y.state().review.words[0],'ATS')
assert.equal(y.state().turn,(next+2)%4)
assert.deepEqual(y.get('scores').children.map(row=>row.getAttribute('data-seat')),['0','1','2','3'])
assert.equal(y.get('scores').children.filter(row=>row.getAttribute('aria-current')==='true').length,1)
assert.equal(y.get('scores').children[y.state().turn].getAttribute('aria-current'),'true')
console.log('Private shared-device challenge, draft preservation and off-turn forfeiture passed')
{
 const c=client();c.run("session='local-test';houseWords=new Set(['AT'])");c.get('size').value=2;c.get('dictionary').value='BL';c.get('format').value='casual';c.run('startLocal()');c.get('reveal').onclick()
 c.run("state.board.fill('');state.board[15]='A';state.board[1]='X';state.rack.splice(0,7,...'ATHELLO');render()")
 await c.send('play',{move:[[16,'T']]});assert.equal(c.state().review.words.length,2);c.get('reveal').onclick();assert(!c.get('challenge').disabled)
 await c.get('challenge').onclick();assert.equal(c.state().board[16],'');assert.equal(c.state().players.reduce((n,p)=>n+p[1],0),0)
 const rows=c.run('historyRows(state.log)');assert.equal(rows.filter(r=>r.kind==='withdrawn').length,1);assert.equal(rows.filter(r=>r.kind==='pending').length,0)
 assert(rows.some(r=>r.status==='Challenge'))
 assert.equal(c.get('challengeToast').hidden,false);assert.equal(c.get('challengeToast').getAttribute('data-outcome'),'upheld');assert.equal(c.get('challengeSymbol').textContent,'✓');assert(c.get('challengeWords').textContent.includes('XT'));c.get('challengeDismiss').onclick();assert(c.get('challengeToast').hidden);c.run('render()');assert(c.get('challengeToast').hidden)
 c.run("showNextChallenge()");assert(c.get('challengeToast').hidden)
 c.run("challengeQueue.push({valid:true,challenger:'B',player:'A',invalidWords:[],penalty:'No penalty'});showNextChallenge()");assert.equal(c.get('challengeSymbol').textContent,'✕');assert.equal(c.get('challengeToast').getAttribute('data-outcome'),'failed');c.get('challengeDismiss').onclick()

 const h=c.run("historyRows(['Player · Confirmed AT · +₿4','Player · Proposed AT · +₿4','Opening draw · Player A'])")
 assert.equal(h.length,2);assert.equal(h[0].kind,'confirmed');assert.equal(h[0].score,'+4');assert(!JSON.stringify(h).includes('₿'));const modern=c.run("historyRows(['Player · Confirmed AT · +4','Player · Proposed AT · +4'])");assert.equal(modern.length,1);assert.equal(modern[0].score,'+4')
 c.run("render()");assert(c.get('log').children.some(r=>r.className.includes('withdrawn')))
 console.log('One-tap multiword challenge and consolidated move history passed')
}
{
 const c=client();c.run("session='local-test';houseWords=new Set(['AT'])");c.get('size').value=2;c.get('format').value='casual';c.run('startLocal()');c.get('reveal').onclick()
 c.run("state.board.fill('');state.board[112]='A';state.board[118]='T';state.board[97]='E';state.rack.splice(0,7,...'CATSE??');render()")
 c.get('rack').children[0].onclick();c.get('board').children[111].onclick()
 c.get('rack').children[1].onclick();c.get('board').children[95].onclick()
 assert.equal(c.run('draft().length'),1);assert(!c.get('board').children[95].className.includes('target'))
 c.get('board').children[96].onclick();assert.equal(c.run('draft().length'),2)
 c.get('rack').children[2].onclick();c.get('board').children[113].onclick();assert.equal(c.run('draft().length'),2)
 c.get('undo').onclick();c.get('rack').children[0].onclick();c.get('board').children[111].onclick()
 c.get('rack').children[1].onclick();c.get('board').children[113].onclick();assert.equal(c.run('draft().length'),2)
 c.get('rack').children[2].onclick();c.get('board').children[114].onclick();assert.equal(c.run('draft().length'),3)
 c.get('board').children[113].onclick();assert.equal(c.run('draft().length'),2)
 c.get('board').children[113].onclick();assert.equal(c.run('draft().length'),3)
 assert(c.run('preview(state,draft())!==null'))
 c.get('undo').onclick();const old=c.state().board.slice(),before=c.state().players.map(x=>x[1]).join(',')
 await c.send('play',{move:[[111,'Z']]});assert.equal(c.state().board.join(''),old.join(''));assert.equal(c.state().players.map(x=>x[1]).join(','),before)
 assert(c.run("preview(state,[[112,'X']])===null&&preview(state,[[111,'C'],[111,'A']])===null"))
 // Read top-to-bottom into a committed letter; isolated and gapped drafts cannot submit.
 c.run("state.board.fill('');state.board[112]='T';state.rack.splice(0,7,...'CAESE??');clearDraft();render()")
 c.get('rack').children[0].onclick();assert(c.get('board').children[82].className.includes('draftOption'));c.get('board').children[82].onclick()
 assert.equal(c.run('draft().length'),1);assert(c.get('play').disabled)
 c.get('rack').children[1].onclick();c.get('board').children[97].onclick()
 assert.equal(c.run('preview(state,draft()).words'),'CAT');assert(!c.get('play').disabled)
 c.get('undo').onclick()
 c.get('rack').children[0].onclick();c.get('board').children[67].onclick()
 c.get('rack').children[1].onclick();c.get('board').children[97].onclick()
 assert.equal(c.run('draft().length'),2);assert(c.get('play').disabled)
 c.get('rack').children[2].onclick();c.get('board').children[82].onclick()
 assert.equal(c.run('preview(state,draft()).words'),'CEAT');assert(!c.get('play').disabled)
 c.get('undo').onclick();c.run("state.board.fill('');render()")
 c.get('rack').children[0].onclick();c.get('board').children[110].onclick()
 c.get('rack').children[1].onclick();c.get('board').children[111].onclick();assert(c.get('play').disabled)
 c.get('rack').children[2].onclick();c.get('board').children[112].onclick();assert(!c.get('play').disabled)
 c.get('undo').onclick()
 c.get('rack').children[5].onclick();c.get('board').children[112].onclick();assert(c.get('wild').open);assert.equal(c.get('letters').children.length,26);assert.equal(c.get('wildSquare').textContent,'Place at H8')
 c.get('wildCancel').onclick();assert(!c.get('wild').open);assert.equal(c.run('draft().length'),0)
 c.get('board').children[112].onclick();assert(c.get('wild').open)
 c.get('wild').onkeydown({key:'t',preventDefault(){}});assert(!c.get('wild').open);assert.equal(c.run('draft()[0][1]'),'t');assert.equal(c.get('board').children[112].children.length,0)
 c.get('board').children[112].onclick();assert.equal(c.run('draft().length'),0);c.get('board').children[112].onclick();c.get('letters').children[0].onclick();assert.equal(c.run('draft()[0][1]'),'a')
 c.get('undo').onclick();assert.equal(c.run('draft().length'),0)
 console.log('Free drafting, blank picker, cancel, keyboard assignment and reassignment passed.')
}

{
 const c=client();c.get('guestSolo').onclick();assert(c.get('auth').hidden);assert(!c.get('soloOptions').hidden)
 c.get('difficulty').value='hard';c.get('format').value='casual'
 c.run("houseWords=new Set(['AT','ATE','TEA','EAT','CAT','CATS','SCAT','QAT','QI']);startLocal();clearTimeout(botTimer);botTimer=null")
 assert(c.state().solo);assert.equal(c.state().difficulty,'hard');assert.equal(c.state().me,0);assert(c.get('cover').hidden)
 c.run("state.turn=1;state.rack=table.racks[1];state.rack.splice(0,7,...'CATSE??');clearDraft();render();clearTimeout(botTimer);botTimer=null")
 assert(c.get('rack').hidden);assert.equal(c.get('rack').children.length,0)
 for(const d of ['easy','medium','hard','computer']){
  const m=c.run("findBotMove(state,state.rack,table.lex,'"+d+"')")
  assert(m&&m.move.some(([i])=>i===112));assert(m.words.split(' + ').every(w=>c.run("table.lex.has("+JSON.stringify(w)+")")))
 }
 c.run("botAct(state);clearTimeout(botTimer);botTimer=null")
 assert(c.state().review&&c.state().review.actor===1);assert.equal(c.state().turn,0)
 await c.get('accept').onclick();assert(!c.state().review);assert.equal(c.state().turn,0)
 c.run("state.board.fill('');state.rack.splice(0,7,...'ZZABCDE');clearDraft();render()")
 await c.send('play',{move:[[112,'Z'],[113,'Z']]})
 c.run("clearTimeout(botTimer);botTimer=null;botAct(state);clearTimeout(botTimer);botTimer=null")
 assert(!c.state().review);assert(!c.state().board[112]);assert(c.state().log.some(x=>x.includes('Challenge upheld')))
 assert(c.run("Array.from({length:20},()=>botDelay({})).every(n=>n>=1400&&n<=1800)"))
 assert(c.run("Array.from({length:20},()=>botDelay({review:{eligible:[1]}})).every(n=>n>=400&&n<=650)"))
 assert(c.run("botRank.size===30000&&botRank.get('CAT')<=4500&&botRank.get('QUIZ')>4500&&botRank.get('QUIZ')<=12000&&!botRank.has('QI')"))
 c.run("state.board.fill('');state.rack.splice(0,7,...'QIZZZZZ');table.lex=new Set(['QI']);")
 for(const d of ['easy','medium','hard'])assert.equal(c.run("findBotMove(state,state.rack,table.lex,'"+d+"')"),null)
 const unrestricted=c.run("findBotMove(state,state.rack,table.lex,'computer')")
 assert(unrestricted&&unrestricted.words==='QI')
 c.run("state.board.fill('');state.rack.splice(0,7,...'QUIZZES');table.lex=new Set(['QUIZ','QUIZZES','IS']);")
 assert(c.run("botVocabulary(table.lex,'easy').known.has('IS')&&!botVocabulary(table.lex,'easy').known.has('QUIZ')&&botVocabulary(table.lex,'medium').known.has('QUIZ')"))
 assert(c.run("botMoveRank(20,['CAT'],'hard')>botMoveRank(20,['ZA'],'hard')"))
 c.get('back').onclick()
 assert(!c.state());c.get('guestExit').onclick();assert(!c.get('auth').hidden)
 console.log('Guest solo, four difficulty searches, human vocabulary restrictions, unrestricted computer, hidden rack, natural delay and automatic challenge passed')
}
{
 const c=client();c.run("session='rank-test';account='Tester';serverTransport='ws';soloMode=true;houseWords=new Set(['AT']);startLocal();clearTimeout(botTimer);botTimer=null;state.over=true;state.difficulty='medium';state.players[0][1]=350;state.players[1][1]=200;render()")
 assert(!c.get('soloPost').hidden);assert(!c.get('soloScoreBox').hidden)
 c.run("var posted=0;api=async(action,data)=>{if(action==='solo_submit'){posted++;if(data.score!==350||data.difficulty!=='medium')throw Error('bad payload');return {best:350}}return {rows:[[1,'Tester',350,200,'standard']]}}")
 await c.get('soloPost').onclick();assert(c.get('soloPost').disabled);assert.equal(c.run('posted'),1)
 await c.get('soloPost').onclick();assert.equal(c.run('posted'),1)
 await c.get('soloView').onclick();assert.equal(c.get('rankCategory').value,'medium');assert(!c.get('soloRanks').hidden);assert.equal(c.get('soloRankRows').children.length,1)
 c.run("state.difficulty='easy';render()");assert(c.get('soloScoreBox').hidden)
 c.run("state.difficulty='computer';render()");assert(!c.get('soloScoreBox').hidden)
 c.run("state.difficulty='hard';state.forfeit=0;render()");assert(c.get('soloScoreBox').hidden)
 console.log('Solo score UI: submission, duplicate prevention, category and eligibility passed')
}
})()
