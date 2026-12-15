/* Rendering Lab boards: nine painted boards in two camera views (Overhead and Seated 60°).
   Art and registration data come from docs/boards/<board>/<view>/ (see docs/boards/SOURCE.txt).
   The game's own buttons stay the board: every empty square is mapped onto its painted square with a
   CSS matrix3d (exact in both views, so taps and drops use the browser's own hit-testing), every tile
   button covers the tile's top face and draws the Lab's sprite behind it. Game state never changes.
   Only the active board and view are loaded; the other view is fetched when the browser is idle. */
(()=>{
'use strict'
const BOARDS=[['alhambra','Alhambra'],['jade','Jade'],['murano','Murano'],['maison','Maison'],['foundry','Foundry'],['basilica','Basilica'],['metropolis','Metropolis'],['cabinetmaker','Cabinetmaker'],['circuit','Circuit']]
const NAMES=Object.fromEntries(BOARDS)
const BONUS={TW:['Triple word','Word score ×3',0],DW:['Double word','Word score ×2',1],TL:['Triple letter','Letter score ×3',2],DL:['Double letter','Letter score ×2',3]}
const KEY='tile-error:lab-board',VIEW_KEY='tile-error:lab-view',LABEL_KEY='tile-error:bonus-labels'
const root=document.documentElement,$=id=>document.getElementById(id)
const store={get(k){try{return localStorage.getItem(k)}catch{return null}},set(k,v){try{localStorage.setItem(k,v)}catch{}}}
let board=store.get(KEY);if(!Object.hasOwn(NAMES,board))board='alhambra'
let view=store.get(VIEW_KEY)==='seated'?'seated':'overhead'
let labels=store.get(LABEL_KEY)==='1'
let current=null,res='',styleEl=null,generation=0
const regs=new Map(),fetchReg=(b,v)=>{const k=b+'/'+v;if(!regs.has(k))regs.set(k,fetch(new URL('boards/'+k+'/registration.json?v=4.6.7',location.href),{signal:globalThis.AbortSignal?.timeout?.(15000)}).then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).catch(e=>{regs.delete(k);throw e}));return regs.get(k)}
const url=(b,v,f)=>new URL('boards/'+b+'/'+(v?v+'/':'')+f,location.href).href
const n=x=>+(+x).toFixed(4),m=x=>+(+x).toPrecision(9)

// Homography mapping the unit square (0,0),(1,0),(1,1),(0,1) onto a quad tl,tr,br,bl.
function homography([x0,y0],[x1,y1],[x2,y2],[x3,y3]){
 const dx1=x1-x2,dx2=x3-x2,dx3=x0-x1+x2-x3,dy1=y1-y2,dy2=y3-y2,dy3=y0-y1+y2-y3
 if(Math.abs(dx3)<1e-9&&Math.abs(dy3)<1e-9)return [x1-x0,x3-x0,x0,y1-y0,y3-y0,y0,0,0]
 const den=dx1*dy2-dx2*dy1,g=(dx3*dy2-dx2*dy3)/den,h=(dx1*dy3-dx3*dy1)/den
 return [x1-x0+g*x1,x3-x0+h*x3,x0,y1-y0+g*y1,y3-y0+h*y3,y0,g,h]
}
const apply=([a,b,c,d,e,f,g,h],u,v)=>{const w=g*u+h*v+1;return [(a*u+b*v+c)/w,(d*u+e*v+f)/w]}
// Return null for legacy boards; -1 for a painted border or out-of-grid drop.
function cellAt(x,y){
 if(!current||!root.dataset.lab)return null
 const b=$('board'),r=b.getBoundingClientRect(),reg=current.reg.board
 if(!r.width||!r.height)return -1
 const k=r.width/reg.size[0],px=(x-r.left)/k,py=(y-r.top)/k
 const G=reg.grid,[a,b1,c,d,e,f,g,h]=homography(G.tl,G.tr,G.br,G.bl)
 const A=a-px*g,B=b1-px*h,C=d-py*g,D=e-py*h,det=A*D-B*C
 if(Math.abs(det)<1e-9)return -1
 const u=((px-c)*D-B*(py-f))/det,v=(A*(py-f)-(px-c)*C)/det
 if(!Number.isFinite(u)||!Number.isFinite(v)||u<0||u>=1||v<0||v>=1)return -1
 return Math.floor(v*15)*15+Math.floor(u*15)
}

function css(reg,b,v,half){
 const B=reg.board,R=reg.rack,G=B.grid,H=homography(G.tl,G.tr,G.br,G.bl),T=B.tile,attached=!!reg.layout?.attached
 const [W,Hh]=B.size,layoutH=attached?reg.layout.board_layout_height:Hh,[RW,RH]=R.size
 const fx=T.face.map(p=>p[0]),fy=T.face.map(p=>p[1]),f0=[Math.min(...fx),Math.min(...fy)],f1=[Math.max(...fx),Math.max(...fy)]
 const rf=R.tile.face,r0=[Math.min(...rf.map(p=>p[0])),Math.min(...rf.map(p=>p[1]))],r1=[Math.max(...rf.map(p=>p[0])),Math.max(...rf.map(p=>p[1]))]
 const img=k=>url(b,v,reg.web[half?k+'_half':k]),q=s=>'html[data-lab] '+s
 const out=[]
 out.push(`:root{--lab-w:${W};--lab-rw:${RW};--lab-rack-share:${attached?1:'var(--lab-rack-loose,.9)'}}`)
 out.push(q(`#board{aspect-ratio:${W}/${n(layoutH)}!important}`))
 out.push(q(`#board::before{height:${n(Hh/layoutH*100)}%!important;background-image:url("${img('board')}")!important}`))
 out.push(q(`#rack{aspect-ratio:${RW}/${RH}!important;background-image:url("${img('rack')}")!important}`))
 out.push(q(`#rack::after{background-image:url("${img('rack_front')}")!important}`))
 const tiles=`url("${url(b,v,reg.web.tiles)}")`,rackTiles=`url("${url(b,v,reg.web.rack_tiles)}")`
 out.push(q(`#board>button.tile::before,#dragGhost::before{background-image:${tiles}!important}`))
 out.push(q(`#board>.tile{width:${n(f1[0]-f0[0])}px!important;height:${n(f1[1]-f0[1])}px!important}`))
 out.push(q(`#board>button.tile::before{left:${n(T.offset_from_cell_tl[0]-f0[0])}px!important;top:${n(T.offset_from_cell_tl[1]-f0[1])}px!important;width:${n(T.size[0])}px!important;height:${n(T.size[1])}px!important}`))
 out.push(q(`#dragGhost{aspect-ratio:${n(T.size[0])}/${n(T.size[1])}}`))
 const bw=f1[0]-f0[0],bh=f1[1]-f0[1],rw=r1[0]-r0[0],rh=r1[1]-r0[1]
 out.push(q(`#board>button.tile.assignedBlank[data-lab-letter]::after{font-size:${n(Math.min(bw,bh)*.68)}px!important}`))
 out.push(q(`#rack>button.assignedBlank[data-lab-letter]::after{font-size:${n(Math.min(rw,rh)*.68)}px!important}`))
 // The drag sprite contains the face plus its depth and margins. Align the
 // letter with the registered face rather than the entire image rectangle.
 out.push(q(`#dragGhost.assignedBlank[data-lab-letter]::after{inset:auto!important;left:${n((f0[0]-T.offset_from_cell_tl[0])/T.size[0]*100)}%!important;top:${n((f0[1]-T.offset_from_cell_tl[1])/T.size[1]*100)}%!important;width:${n(bw/T.size[0]*100)}%!important;height:${n(bh/T.size[1]*100)}%!important}`))
 out.push(q(`#rack>button{width:${n(r1[0]-r0[0])}px!important;height:${n(r1[1]-r0[1])}px!important}`))
 out.push(q(`#rack>button::before{background-image:${rackTiles}!important;left:${n(R.tile.offset_from_slot[0]-r0[0])}px!important;top:${n(R.tile.offset_from_slot[1]-r0[1])}px!important;width:${n(R.tile.size[0])}px!important;height:${n(R.tile.size[1])}px!important}`))
 R.slots.forEach(([x,y],s)=>out.push(q(`#rack>button:nth-child(${s+1}){transform:scale(var(--lab-rk)) translate(${n(x+r0[0])}px,${n(y+r0[1])}px)!important}`)))
 for(let r=0;r<15;r++)for(let c=0;c<15;c++){
  const i=r*15+c,p=[[c,r],[c+1,r],[c+1,r+1],[c,r+1]].map(([u,w])=>apply(H,u/15,w/15))
  const [a,bb,cc,d,e,f,g,h]=homography(...p),k=1/100
  out.push(q(`#board>[data-cell="${i}"]:not(.tile){z-index:${1+r}!important;transform:scale(var(--lab-k)) matrix3d(${[a*k,d*k,0,g*k,bb*k,e*k,0,h*k,0,0,1,0,cc,f,0,1].map(m).join(',')})!important}`))
  const sx=(p[1][0]-p[0][0])/T.ref_cell[0],sy=(p[3][1]-p[0][1])/T.ref_cell[1]
  out.push(q(`#board>[data-cell="${i}"].tile{z-index:${30+r}!important;transform:scale(var(--lab-k)) matrix(${n(sx)},0,0,${n(sy)},${n(p[0][0]+sx*f0[0])},${n(p[0][1]+sy*f0[1])})!important}`))
 }
 return out.join('\n')
}

// Letters → atlas cell (A–Z, assigned blanks, unassigned blank), as written by tools/import-lab-boards.py.
function letterIndex(b){
 if(b.classList.contains('unassignedBlank')||b.classList.contains('blank')&&!b.classList.contains('assignedBlank'))return 52
 const t=b.firstChild?.nodeType===3?b.firstChild.data.trim().toUpperCase():''
 const code=t.charCodeAt(0)-65;if(!(code>=0&&code<26))return 52
 return b.classList.contains('assignedBlank')?26+code:code
}
function paintTiles(){
 if(!current)return
 const set=b=>{
  const i=letterIndex(b);b.style.setProperty('--fx',i%9);b.style.setProperty('--fy',Math.floor(i/9))
  // Assigned blanks share the unlettered artwork; display their letter above it.
  if(b.classList.contains('assignedBlank')&&i>=26&&i<52)b.dataset.labLetter=String.fromCharCode(65+i-26)
  else delete b.dataset.labLetter
 }
 for(const b of document.querySelectorAll('#board>.tile,#rack>button'))set(b)
 const g=$('dragGhost');if(g&&!g.hidden)set(g)
}

// Share the same resolution policy between preloading and visible layout.
const boardResolution=(reg,width)=>width*(devicePixelRatio||1)<=reg.board.size[0]*.55?'half':'full'
function measure(){
 const b=$('board'),r=$('rack');if(!b||!current)return
 const bw=b.offsetWidth;if(bw)root.style.setProperty('--lab-k',String(bw/current.reg.board.size[0]))
 if(bw)root.style.setProperty('--lab-bw',bw+'px')
 const rw=r?.offsetWidth;if(rw)root.style.setProperty('--lab-rk',String(rw/current.reg.rack.size[0]))
 const want=boardResolution(current.reg,bw)
 if(bw&&want!==res){res=want;styleEl.textContent=BASE+css(current.reg,current.board,current.view,res==='half')}
 attach()
}
// Seated: the rack is the bottom of the same picture, so it sits directly under the board.
function attach(){
 const r=$('rack');if(!r)return
 r.style.removeProperty('--lab-lift')
 if(!current?.reg.layout?.attached||r.hidden||!r.offsetWidth)return
 const b=$('board').getBoundingClientRect(),rr=r.getBoundingClientRect(),zoomed=!!$('board').style.transform
 if(zoomed)return
 const gap=rr.top-b.bottom
 if(Math.abs(gap)>.5&&Math.abs(gap)<400&&Math.abs((rr.left+rr.width/2)-(b.left+b.width/2))<4)r.style.setProperty('--lab-lift',(-gap)+'px')
}

async function load(requestedBoard=board){
 const g=++generation
 hideTag();closeLegend()
 if(requestedBoard===board){
  $('boardNotice').hidden=!!current
  $('boardMessage').textContent='Loading board…'
  $('boardRetry').hidden=true
 }
 const requestedView=view
 let reg,preloadedRes;try{
  reg=await fetchReg(requestedBoard,requestedView)
  if(g!==generation)return
  const resources=['tiles','rack_tiles']
  {
   preloadedRes=boardResolution(reg,$('board').offsetWidth||innerWidth)
    const half=preloadedRes==='half'
   for(const key of ['board','rack','rack_front'])resources.push(half?key+'_half':key)
  }
  await Promise.all(resources.map(key=>new Promise((resolve,reject)=>{
   const image=new Image(),timeout=setTimeout(()=>reject(Error('Board asset timed out')),12000)
   image.onload=()=>{clearTimeout(timeout);image.naturalWidth?resolve():reject(Error('Empty board asset'))}
   image.onerror=()=>{clearTimeout(timeout);reject(Error('Board asset unavailable'))}
   image.src=url(requestedBoard,requestedView,reg.web[key])
  })))
 }catch(error){
  if(g===generation&&requestedBoard===board){
   // A failed selection must not replace the last usable set or change its hit map.
   if(current){
    board=current.board;view=current.view;store.set(KEY,board);store.set(VIEW_KEY,view)
   }
   $('boardMessage').textContent='Could not load '+NAMES[requestedBoard]+'.'
   $('boardRetry').onclick=()=>choose(requestedBoard,requestedView)
   $('boardRetry').hidden=false;$('boardNotice').hidden=false
   syncUi();console.warn('Board load failed',error)
  }
  return
 }
 if(g!==generation)return
 if(!styleEl){styleEl=document.createElement('style');styleEl.id='labBoardStyle';document.head.append(styleEl)}
 showBoard({board:requestedBoard,view:requestedView,reg,preloadedRes})
 if(requestedBoard!==board)return
 $('boardNotice').hidden=true
 // Do not compete with the active board or dictionary on touch-first devices.
 if(!matchMedia('(hover: hover) and (pointer: fine)').matches||navigator.connection?.saveData||$('game').hidden)return
 const loaded=current,other=loaded.view==='seated'?'overhead':'seated'
 const stillCurrent=()=>generation===g&&current===loaded&&!$('game').hidden&&!document.hidden
 const idle=window.requestIdleCallback||(f=>setTimeout(f,1500))
 idle(()=>{if(!stillCurrent())return;fetchReg(loaded.board,other).then(o=>{if(!stillCurrent())return;const variant=boardResolution(o,$('board').offsetWidth||innerWidth);for(const k of ['board','rack','rack_front'])new Image().src=url(loaded.board,other,o.web[variant==='half'?k+'_half':k]);for(const k of ['tiles','rack_tiles'])new Image().src=url(loaded.board,other,o.web[k])}).catch(()=>{})})
}
function showBoard(next){
 current=next;res=''
 root.dataset.lab=current.board;root.dataset.labView=current.view
 measure();if(!res){res=next.preloadedRes||'full';styleEl.textContent=BASE+css(current.reg,current.board,current.view,res==='half')}
 paintTiles();syncUi();requestAnimationFrame(()=>{measure();requestAnimationFrame(measure)})
}
let boardPreviewTimer,previewing=false,saved=null
function endPreview(){
 clearTimeout(boardPreviewTimer)
 if(!previewing)return
 ++generation
 previewing=false
 if(saved && current!==saved)showBoard(saved)
 saved=null
}
function preview(id){
 // Keep the last rendered preview through the gutters and discard stale downloads.
 if(previewing)++generation
 clearTimeout(boardPreviewTimer)
 if(id===board){endPreview();return}
 boardPreviewTimer=setTimeout(()=>{
  if(!current||!$('preferences').open)return
  if(!previewing){
   if(current.board!==board||current.view!==view)return
   saved=current;previewing=true
  }
  load(id)
 },160)
}
function choose(b,v=view){
 if(!Object.hasOwn(NAMES,b))b='alhambra'
 clearTimeout(boardPreviewTimer)
 previewing=false;saved=null
 board=b;view=v;store.set(KEY,b);store.set(VIEW_KEY,v);load()
}

// ── Bonus legend and bonus tag ───────────────────────────────────────────────
const bonusOf=b=>b&&!b.classList.contains('tile')?['TW','DW','TL','DL'].find(k=>b.classList.contains('b'+k)):null
const swatch=(k,size)=>`background-image:url("${url(current?.board||'alhambra','','legend.webp')}");background-size:${size*4}px ${size}px;background-position:${-BONUS[k][2]*size}px 0`
let tag=null,tagCell=null,tagBy='',hoverTimer=0,holdTimer=0,hold=null,swallowClick=false,lastClose={cell:null,t:0}
function showTag(cell,by){
 const k=bonusOf(cell);if(!k||!current)return
 if(!tag){tag=document.createElement('div');tag.id='labTag';tag.setAttribute('aria-hidden','true');document.body.append(tag)}
 const i=+cell.dataset.cell,name=BONUS[k][0]+(i===112?' · start':'')
 tag.innerHTML=`<i style='${swatch(k,22)}'></i><span><b></b><small></small></span>`
 tag.querySelector('b').textContent=name;tag.querySelector('small').textContent=BONUS[k][1]
 tag.classList.remove('show','below');tag.style.left='0px';tag.style.top='0px';tag.hidden=false
 const c=cell.getBoundingClientRect(),t=tag.getBoundingClientRect(),vw=document.documentElement.clientWidth
 const lift=by==='touch'?26:12
 let x=Math.min(Math.max(8,c.left+c.width/2-t.width/2),vw-8-t.width),y=c.top-lift-t.height,below=false
 if(y<8){y=c.bottom+lift;below=true;const rack=$('rack')?.getBoundingClientRect();if(rack&&rack.width&&y+t.height>rack.top-4)y=Math.max(8,rack.top-4-t.height)}
 tag.style.left=x+'px';tag.style.top=y+'px';tag.style.setProperty('--tail',(c.left+c.width/2-x)+'px')
 tag.classList.toggle('below',below)
 tagCell=cell;tagBy=by
 requestAnimationFrame(()=>tag&&tagCell===cell&&tag.classList.add('show'))
}
function hideTag(){
 clearTimeout(hoverTimer);clearTimeout(holdTimer);hold=null
 if(!tag||tag.hidden)return
 lastClose={cell:tagCell,t:performance.now()};tagCell=null
 tag.classList.remove('show');const t=tag;setTimeout(()=>{if(!t.classList.contains('show'))t.hidden=true},160)
}
// The hover tag only shows for the square the pointer is really on now; a board redraw can leave a stale :hover.
const lastPointer={x:-1,y:-1}
const underPointer=cell=>document.elementFromPoint(lastPointer.x,lastPointer.y)?.closest?.('#board>[data-cell]')===cell
const tileHeld=()=>{try{if(typeof selected==='number'&&selected>=0)return true}catch{}return !!document.querySelector('#rack>button.selected')||root.getAttribute('data-tile-drag')==='true'}
const dragging=()=>root.getAttribute('data-tile-drag')==='true'
function wireBoard(){
 const bd=$('board');if(!bd||bd.dataset.labWired)return;bd.dataset.labWired='1'
 // A tap on an empty bonus square with no tile in hand names the square; with a tile in hand the game places it.
 bd.addEventListener('click',e=>{
  if(!current)return
  const cell=e.target.closest?.('#board>[data-cell]'),k=bonusOf(cell)
  if(swallowClick){swallowClick=false;if(k&&!tileHeld()){e.stopPropagation();e.preventDefault();return}}
  if(!k||tileHeld()||e.detail===0)return
  e.stopPropagation();e.preventDefault()
  if(lastClose.cell===cell&&performance.now()-lastClose.t<450)return
  showTag(cell,'tap')
 },true)
 bd.addEventListener('pointerover',e=>{
  if(!current||e.pointerType==='touch')return
  const cell=e.target.closest?.('#board>[data-cell]');clearTimeout(hoverTimer)
  lastPointer.x=e.clientX;lastPointer.y=e.clientY
  if(!bonusOf(cell)||dragging())return
  hoverTimer=setTimeout(()=>{if(!dragging()&&cell.isConnected&&underPointer(cell))showTag(cell,'hover')},1000)
 })
 bd.addEventListener('pointermove',e=>{if(e.pointerType!=='touch'){lastPointer.x=e.clientX;lastPointer.y=e.clientY}})
 bd.addEventListener('pointerout',e=>{
  if(e.pointerType==='touch')return
  clearTimeout(hoverTimer)
  if(tagBy==='hover'&&tagCell&&!tagCell.contains(e.relatedTarget))hideTag()
 })
 bd.addEventListener('pointerdown',e=>{
  if(!current||e.pointerType!=='touch')return
  const cell=e.target.closest?.('#board>[data-cell]');if(!bonusOf(cell)||tileHeld())return
  hold={id:e.pointerId,x:e.clientX,y:e.clientY,cell}
  holdTimer=setTimeout(()=>{if(hold&&!dragging()){showTag(hold.cell,'touch');swallowClick=true;hold=null}},1000)
 })
 const cancel=e=>{if(hold&&(e.type!=='pointermove'||Math.hypot(e.clientX-hold.x,e.clientY-hold.y)>10)){clearTimeout(holdTimer);hold=null}}
 for(const t of ['pointermove','pointerup','pointercancel'])bd.addEventListener(t,cancel)
 bd.addEventListener('contextmenu',e=>{if(current&&bonusOf(e.target.closest?.('#board>[data-cell]')))e.preventDefault()})
}
// The next tap anywhere closes the tag (and the legend).
document.addEventListener('pointerdown',e=>{
 if(tag&&!tag.hidden&&tagBy!=='hover'&&!(hold&&e.pointerId===hold.id))hideTag()
 const lg=$('labLegend');if(lg&&!lg.hidden&&!e.target.closest?.('#labLegend,#labKey'))closeLegend()
},true)
document.addEventListener('keydown',e=>{if(e.key==='Escape'){hideTag();closeLegend()}})
addEventListener('scroll',()=>{hideTag();closeLegend()},{passive:true,capture:true})
addEventListener('resize',()=>{hideTag();closeLegend()})

function closeLegend(){const lg=$('labLegend');if(lg&&!lg.hidden){lg.hidden=true;lg.classList.remove('show');$('labKey')?.setAttribute('aria-expanded','false')}}
function openLegend(){
 const lg=$('labLegend');if(!lg||!current)return
 lg.querySelectorAll('[data-bonus]').forEach(i=>i.setAttribute('style',swatch(i.dataset.bonus,26)))
 lg.classList.remove('show');lg.hidden=false
 const k=$('labKey').getBoundingClientRect(),w=lg.offsetWidth,vw=document.documentElement.clientWidth
 lg.style.left=Math.max(8,Math.min(k.right-w,vw-8-w))+'px';lg.style.top=(k.bottom+8)+'px'
 requestAnimationFrame(()=>lg.classList.add('show'))
 $('labKey').setAttribute('aria-expanded','true')
}

// ── Controls: board tools on the frame, and the Settings picker ────────────────
function buildUi(){
 const frame=document.querySelector('#boardStage .frame')
 if(frame&&!$('labTools')){
  const tools=document.createElement('div');tools.id='labTools'
  tools.innerHTML=`<button type="button" id="labKey" aria-expanded="false" aria-controls="labLegend" aria-label="Bonus squares key" title="Bonus squares"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="7" height="7" rx="1.6"/><rect x="13" y="4" width="7" height="7" rx="1.6"/><rect x="4" y="13" width="7" height="7" rx="1.6"/><rect x="13" y="13" width="7" height="7" rx="1.6"/></svg></button><button type="button" id="labViewButton" aria-pressed="false" aria-label="Seated view" title="Seated view"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 17 7.5 7h9L21 17Z"/><path d="M5.2 12h13.6"/></svg></button>`
  const lg=document.createElement('div');lg.id='labLegend';lg.hidden=true;lg.setAttribute('role','group');lg.setAttribute('aria-label','Bonus squares')
  lg.innerHTML=Object.entries(BONUS).map(([k,[name,effect]])=>`<div class="labLegendRow"><i data-bonus="${k}" aria-hidden="true"></i><span><b>${name}</b><small>${effect}</small></span></div>`).join('')
  frame.append(tools);document.body.append(lg)
  $('labKey').onclick=()=>$('labLegend').hidden?openLegend():closeLegend()
  $('labViewButton').onclick=()=>choose(board,view==='seated'?'overhead':'seated')
 }
 const prefs=$('boardPreferences')
 if(prefs&&!$('labBoards')){
  const box=document.createElement('div');box.id='labBoards'
  box.innerHTML=`<label id="labBoardLabel">Board</label><div id="labBoardOptions" role="group" aria-labelledby="labBoardLabel">${BOARDS.map(([id,name])=>`<button type="button" data-lab-board="${id}" aria-pressed="false"><img src="boards/${id}/thumb.webp" alt="" loading="lazy" decoding="async" width="36" height="35"><span>${name}</span></button>`).join('')}</div><div id="labViewChoice" role="group" aria-label="View"><span>View</span><button type="button" data-lab-view="overhead" aria-pressed="false">Overhead</button><button type="button" data-lab-view="seated" aria-pressed="false">Seated 60°</button></div><label id="labLabelsRow"><input type="checkbox" id="labBonusLabels"> Bonus names on the board</label>`
  prefs.prepend(box)
  const picker=$('labBoardOptions')
  picker.querySelectorAll('[data-lab-board]').forEach(b=>{
   b.onpointerenter=e=>{if(e.pointerType==='mouse')preview(b.dataset.labBoard)}
   b.onfocus=()=>{if(b.matches(':focus-visible'))preview(b.dataset.labBoard)}
   b.onclick=()=>choose(b.dataset.labBoard)
  })
  picker.onpointerleave=endPreview
  picker.onfocusout=e=>{if(!picker.contains(e.relatedTarget))endPreview()}
  $('preferences').addEventListener('close',endPreview)
  window.addEventListener('blur',endPreview)
  box.querySelectorAll('[data-lab-view]').forEach(b=>b.onclick=()=>choose(board,b.dataset.labView))
  $('labBonusLabels').onchange=e=>{labels=e.target.checked;store.set(LABEL_KEY,labels?'1':'0');syncUi()}
 }
 syncUi()
}
function syncUi(){
 const on=!!current
 if(labels)root.dataset.labLabels='true';else delete root.dataset.labLabels
 document.querySelectorAll('[data-lab-board]').forEach(b=>b.setAttribute('aria-pressed',String(on&&b.dataset.labBoard===board)))
 document.querySelectorAll('[data-lab-view]').forEach(b=>{b.setAttribute('aria-pressed',String(b.dataset.labView===view));b.disabled=!on})
 const lc=$('labBonusLabels');if(lc){lc.checked=labels;lc.disabled=!on}
 const vb=$('labViewButton');if(vb){const seated=view==='seated';vb.setAttribute('aria-pressed',String(seated));vb.setAttribute('aria-label',seated?'Overhead view':'Seated view');vb.title=seated?'Switch to overhead view':'Switch to seated view (60°)'}
}

const BASE=`
html[data-lab] .frame{position:relative!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:auto!important;padding:0!important;background:none!important;border:0!important;box-shadow:none!important}
html[data-lab] .frame>.cols,html[data-lab] .frame>.rows{display:none!important}
html[data-lab] #board{grid-column:1/-1!important;grid-row:1/-1!important;display:block!important;position:relative!important;width:100%!important;height:auto!important;padding:0!important;gap:0!important;background:none!important;border:0!important;border-radius:0!important;box-shadow:none!important;outline:0!important;overflow:visible!important;isolation:isolate}
html[data-lab] #board::before{all:unset!important;content:""!important;position:absolute!important;left:0!important;top:0!important;width:100%!important;background-size:100% 100%!important;background-repeat:no-repeat!important;pointer-events:none!important;z-index:0!important}
html[data-lab] #board::after{content:none!important}
html[data-lab] #board>button{all:unset!important;position:absolute!important;left:0!important;top:0!important;width:100px!important;height:100px!important;box-sizing:border-box!important;transform-origin:0 0!important;color:transparent!important;font-size:0!important;cursor:pointer!important;-webkit-tap-highlight-color:transparent!important;-webkit-touch-callout:none!important;user-select:none!important;-webkit-user-select:none!important;touch-action:manipulation!important}
html[data-lab] #board>button::before,html[data-lab] #board>button::after{content:none!important}
/* Preserve native pointer capture for movable draft tiles. Empty squares remain scrollable. */
html[data-lab] #board>button.tile.draft{touch-action:none!important;cursor:grab!important}
html[data-lab] #board>button sub{display:none!important}
html[data-lab] #board>button.target:not(.tile){background:rgba(255,236,176,.2)!important;box-shadow:inset 0 0 0 4px rgba(255,232,160,.9),inset 0 0 14px rgba(255,214,120,.55)!important}
html[data-lab] #board>button.draftOption:not(.tile){background:rgba(255,255,255,.07)!important}
html[data-lab] #board>button:focus-visible{outline:5px solid #fff!important;outline-offset:-5px!important}
html[data-lab][data-lab-labels] #board>button:is(.bTW,.bDW,.bTL,.bDL):not(.tile){display:grid!important;place-items:center!important;color:#fffdf8!important;font:800 26px/1 system-ui,-apple-system,sans-serif!important;letter-spacing:.02em!important;text-shadow:0 1px 2px rgba(0,0,0,.7),0 0 6px rgba(0,0,0,.45)!important}
html[data-lab] #board>button.tile::before,html[data-lab] #rack>button::before{all:unset!important;content:""!important;position:absolute!important;pointer-events:none!important;z-index:0!important;background-repeat:no-repeat!important;background-size:900% 600%!important;background-position:calc(var(--fx,0)*12.5%) calc(var(--fy,0)*20%)!important}
html[data-lab] #board>button.tile.assignedBlank,html[data-lab] #rack>button.assignedBlank{color:transparent!important;font-size:0!important}
html[data-lab] #board>button.tile.assignedBlank[data-lab-letter]::after,
html[data-lab] #rack>button.assignedBlank[data-lab-letter]::after,
html[data-lab] #dragGhost.assignedBlank[data-lab-letter]::after{all:unset!important;content:attr(data-lab-letter)!important;position:absolute!important;inset:0!important;display:grid!important;place-items:center!important;z-index:2!important;pointer-events:none!important;color:#30251c!important;font-family:Georgia,serif!important;font-style:italic!important;font-weight:700!important;line-height:1!important;text-shadow:0 0 2px #fff7de,0 0 1px #fff7de!important;-webkit-text-stroke:.6px #fff7de!important;paint-order:stroke fill!important}
html[data-lab] #dragGhost.assignedBlank[data-lab-letter]::after{font-size:inherit!important}
html[data-lab] #board>button.draft::before{filter:drop-shadow(0 0 5px rgba(140,205,255,.95))!important}
html[data-lab] #board>button.recent::before{filter:drop-shadow(0 0 5px rgba(255,214,120,.85))!important}
html[data-lab] #rack{all:unset!important;display:block!important;position:relative!important;box-sizing:border-box!important;width:calc(var(--lab-bw,100%) * var(--lab-rack-share))!important;max-width:100%!important;margin:6px auto 0!important;background-size:100% 100%!important;background-repeat:no-repeat!important;isolation:isolate!important}
html[data-lab][data-lab-view=seated] #rack{margin-top:var(--lab-lift,0px)!important}
/* The legacy desktop tray reserves 20px for row labels. Painted seated boards hide those labels and must share the rack's full grid track. */
html[data-lab][data-lab-view=seated]:not([data-focus-play=true]) #game #rackStage{margin-left:0!important}
html[data-lab] #rack[hidden]{display:none!important}
html[data-lab] #rack::before{content:none!important}
html[data-lab] #rack::after{all:unset!important;content:""!important;position:absolute!important;inset:0!important;background-size:100% 100%!important;background-repeat:no-repeat!important;pointer-events:none!important;z-index:20!important}
html[data-lab] #rack>button{all:unset!important;position:absolute!important;left:0!important;top:0!important;box-sizing:border-box!important;transform-origin:0 0!important;z-index:5!important;color:transparent!important;font-size:0!important;cursor:pointer!important;-webkit-tap-highlight-color:transparent!important;-webkit-touch-callout:none!important;user-select:none!important;-webkit-user-select:none!important;touch-action:none!important}
html[data-lab] #rack>button sub{display:none!important}
/* Assigned blank text is painted by the registered face overlay. */
html[data-lab] #rack>button.used::before{opacity:0!important}
html[data-lab] #rack>button.selected::before{translate:0 -34px!important;filter:drop-shadow(0 0 9px rgba(255,222,150,.95))!important}
html[data-lab] #rack>button:focus-visible{outline:6px solid #fff!important;outline-offset:4px!important;border-radius:10px!important}
html[data-lab] #dragGhost{pointer-events:none!important;border:0!important;border-radius:0!important;background:none!important;box-shadow:none!important;color:transparent!important;height:auto!important;filter:drop-shadow(0 8px 10px rgba(0,0,0,.35))}
html[data-lab] #dragGhost::before{pointer-events:none!important;content:""!important;position:absolute!important;inset:0!important;width:100%!important;height:100%!important;border:0!important;opacity:1!important;z-index:0!important;background-repeat:no-repeat!important;background-size:900% 600%!important;background-position:calc(var(--fx,0)*12.5%) calc(var(--fy,0)*20%)!important}
html[data-lab] #dragGhost sub{display:none!important}
html[data-lab] #dragGhost.assignedBlank{color:transparent!important;font-family:Georgia,serif!important}
html[data-lab] #rackStage{display:flex!important;flex-direction:column!important}
html[data-lab] #game #rackStage,html[data-lab] #game #preview,html[data-lab] #game #focusBar{margin-left:0!important}
html[data-lab] #game #actions{left:0!important;margin-left:auto!important;margin-right:auto!important;width:min(100%,calc(var(--lab-bw,100%) * var(--lab-tray,.9)))!important}
html[data-lab][data-lab-view=seated]{--lab-tray:.86}
html[data-lab][data-lab-view=seated] #rackStage>#rack{order:0!important}
html[data-lab][data-lab-view=seated] #rackStage>#preview{order:1!important}
html[data-lab][data-lab-view=seated] #rackStage>#actions{order:2!important}
@media(max-width:600px){:root{--lab-rack-loose:.96}html[data-lab]:not([data-lab-view=seated]){--lab-tray:.96}}
#labTools{display:none}
html[data-lab] #labTools{display:flex;gap:6px;position:absolute;top:6px;right:6px;z-index:40}
html[data-lab][data-lab-view=seated] #labTools{top:2px;right:2px}
#labTools button{position:relative!important;width:30px!important;height:30px!important;min-height:0!important;min-width:0!important;display:grid!important;place-items:center!important;padding:0!important;margin:0!important;border-radius:50%!important;border:1px solid rgba(60,45,30,.18)!important;background:rgba(248,244,237,.88)!important;color:#2d2822!important;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);box-shadow:0 2px 7px rgba(0,0,0,.22),inset 0 1px #fff!important;cursor:pointer}
#labTools button svg{display:block!important;position:static!important;inset:auto!important;width:17px!important;height:17px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.7;stroke-linejoin:round;pointer-events:none}
#labTools button[aria-expanded=true],#labTools button[aria-pressed=true]{background:#2d2822!important;color:#f8f4ed!important;border-color:#2d2822!important}
#labLegend{position:fixed;left:0;top:0;z-index:10000;display:grid;gap:8px;padding:10px 14px 10px 10px;border-radius:12px;background:linear-gradient(180deg,#f8f4ed,#e7dfd2);color:#2d2822;border:1px solid rgba(60,45,30,.16);box-shadow:0 10px 26px rgba(0,0,0,.3),inset 0 1px #fff;font-family:inherit;opacity:0;transform:translateY(-4px);transition:opacity .14s ease-out,transform .14s ease-out}
#labLegend.show{opacity:1;transform:none}
html:not([data-lab]) #labLegend{display:none}
#labLegend[hidden]{display:none}
.labLegendRow{display:flex;align-items:center;gap:10px}
.labLegendRow i,#labTag i{flex:none;width:26px;height:26px;border-radius:6px;background-repeat:no-repeat;box-shadow:0 0 0 1px rgba(0,0,0,.18),0 1px 2px rgba(0,0,0,.25)}
.labLegendRow b,#labTag b{display:block;font-weight:650;font-size:13.5px;line-height:1.15}
.labLegendRow small,#labTag small{display:block;font-size:11.5px;font-weight:500;line-height:1.2;color:#6c6156;text-transform:none;letter-spacing:0}
.labLegendRow b,#labTag b{text-transform:none;letter-spacing:0;color:#2d2822}
#labTag{position:fixed;left:0;top:0;z-index:10000;pointer-events:none;display:flex;align-items:center;gap:9px;padding:6px 13px 6px 6px;border-radius:12px;background:linear-gradient(180deg,#f8f4ed,#e7dfd2);color:#2d2822;border:1px solid rgba(60,45,30,.16);box-shadow:0 8px 22px rgba(0,0,0,.32),inset 0 1px #fff;font-family:inherit;opacity:0;transform:translateY(5px) scale(.97);transition:opacity .14s ease-out,transform .14s ease-out}
#labTag.show{opacity:1;transform:none}
#labTag i{width:22px;height:22px;border-radius:5px}
#labTag::after{content:"";position:absolute;left:calc(var(--tail,20px) - 6px);bottom:-6px;width:11px;height:11px;background:#e7dfd2;border-right:1px solid rgba(60,45,30,.16);border-bottom:1px solid rgba(60,45,30,.16);transform:rotate(45deg)}
#labTag.below::after{bottom:auto;top:-6px;background:#f8f4ed;transform:rotate(225deg)}
#labTag[hidden]{display:none}
#labBoards{margin:2px 0 10px}
#labBoardOptions{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px;margin:4px 0 8px}
#labBoardOptions button{display:flex;align-items:center;gap:4px;padding:5px 4px;min-height:42px;font-size:12px;font-weight:650;text-align:left;border:1px solid var(--edge);border-radius:7px}
#labBoardOptions img{width:36px;min-width:18px;height:35px;flex:0 1 auto;object-fit:contain}
@media(hover:hover){#labBoardOptions button:hover{outline:1px dashed var(--accent);outline-offset:-3px}}
#labBoardOptions button[aria-pressed=true]{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
#labViewChoice{display:flex;align-items:center;gap:5px;margin:0 0 8px}
#preferences #labBonusLabels{width:18px;height:18px;margin:0;accent-color:var(--accent)}
#labViewChoice span{font-size:12px;font-weight:650;margin-right:4px}
#labViewChoice button{flex:1;padding:7px 8px;font-size:12px;font-weight:650;border:1px solid var(--edge);border-radius:7px}
#labViewChoice button[aria-pressed=true]{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
#preferences #labLabelsRow{display:flex;text-transform:none;letter-spacing:normal;cursor:pointer;align-items:center;gap:8px;font-size:13px;font-weight:500;margin:0 0 4px}
@media(max-width:600px){#labBoardOptions button{min-height:38px;padding:4px 5px;font-size:11.5px}#labBoardOptions img{width:30px;height:29px}}
@media(max-width:380px){#labBoardOptions button{flex-direction:column;justify-content:center;gap:1px;font-size:11px}}
@media(prefers-reduced-motion:reduce){#labTag,#labLegend{transition:none;animation:none}}
`

function init(){
 if(!styleEl){styleEl=document.createElement('style');styleEl.id='labBoardStyle';document.head.append(styleEl)}
 if(!current)styleEl.textContent=BASE
 buildUi();wireBoard()
 const obs=new MutationObserver(()=>{paintTiles();if(current){wireBoard();attach()}})
 for(const id of ['board','rack','dragGhost'])if($(id))obs.observe($(id),{childList:true})
 const ghost=$('dragGhost');if(ghost)new MutationObserver(paintTiles).observe(ghost,{attributes:true,attributeFilter:['hidden']})
 if(window.ResizeObserver){const ro=new ResizeObserver(()=>measure());for(const id of ['board','rack','game'])if($(id))ro.observe($(id))}
 addEventListener('resize',measure)
 load()
}
window.labBoards={boards:BOARDS.map(b=>b[0]),get state(){return {board,view,labels,ready:!!current&&current.board===board&&current.view===view,res}},choose,registration:()=>current?.reg,homography,apply,cellAt,
 images:()=>current?['board','rack','rack_front'].map(k=>url(current.board,current.view,current.reg.web[res==='half'?k+'_half':k])).concat(['tiles','rack_tiles'].map(k=>url(current.board,current.view,current.reg.web[k])),[url(current.board,'','legend.webp')]):[]}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init()
})()
