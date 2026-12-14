// Connects the material engine to the live board, rack and tiles.
const MaterialThemes={
 'black-marble':{mat:0,a:'#08080a',b:'#e9e6df',c:'#4b4a4c',rough:.07,coat:1,scale:1.6,seed:17,
  frameMat:10,f1:'#cdb487',f2:'#8f7650',frameSurf:[.32,1,1,.42],
  dl:'#a9adb2',tl:'#36404d',dw:'#9a7f55',tw:'#4f1520',inlayMetal:[1,1,1,0],
  tile:'#f3ead6',tileSurf:[.32,.05,1,0],frameW:.022,drop:.6,depth:1.1,chamfer:.05,style:1,
  ink:'#17130e',label:{DL:'#25272b',TL:'#dfe4ea',DW:'#2e2213',TW:'#efd5c0'}},
}
const MaterialPaint=(()=>{
 const codes={DL:1,TL:2,DW:3,TW:4}
 let last={},queued=0
 function bonusMap(){
  const m=new Uint8Array(225),src=(typeof state!=='undefined'&&state?.bonus)||[]
  for(let i=0;i<225;i++){const k=src[i]||premiums[i]||'';m[i]=i===112?5:codes[k]||0}
  // texture rows are bottom-up in GL; flip
  const f=new Uint8Array(225);for(let r=0;r<15;r++)for(let c=0;c<15;c++)f[(14-r)*15+c]=m[r*15+c];return f
 }
 function kfor(w){if(window.ATLAS)return window.ATLAS/w;return Math.min(Math.max(1,devicePixelRatio||1)*1.25,2048/w,3)}
 async function paint(){
  queued=0
  const root=document.documentElement,name=root.dataset.board,t=MaterialThemes[name]
  if(!t||!Materials.ok){root.removeAttribute('data-materials');return}
  const B=el('board'),R=el('rack'),cs=getComputedStyle(B)
  const W=B.clientWidth,Hh=B.clientHeight
  if(!W)return
  const pad=parseFloat(cs.paddingLeft),gap=parseFloat(cs.columnGap)||0
  const cell=(W-2*pad-14*gap)/15
  const k=kfor(W)
  B.style.setProperty('--cell',cell+'px');R.style.setProperty('--cell',(R.querySelector('button')?.offsetWidth||cell)+'px')
  Materials.setBonus(bonusMap())
  const geoB={grid:[pad,pad,cell+gap,cell],frame:[Math.max(4,W*.012),Math.max(3,pad*.62),Math.max(1.2,cell*.05),t.drop*Math.max(.6,cell*.025)],pocket:[t.depth*Math.max(.6,cell*.035),Math.max(.7,cell*t.chamfer),cell*.08,t.style||0]}
  const jobs=[]
  jobs.push(Materials.bake(['b',name,W,Hh,k].join(':'),0,W,Hh,k,t,geoB,window.ATLAS?'image/webp':'image/jpeg').then(u=>u&&B.style.setProperty('--plate','url('+u+')')))
  if(R.clientWidth){const rw=R.clientWidth,rh=R.clientHeight
   const geoR={frame:[Math.max(4,rh*.12),Math.max(2,rh*.06),Math.max(1.2,rh*.03),.0],pocket:[Math.max(1,rh*.05),2,0,0],seed:5}
   jobs.push(Materials.bake(['r',name,rw,rh,k].join(':'),1,rw,rh,k,t,geoR,'image/png').then(u=>u&&R.style.setProperty('--plate','url('+u+')')))}
  const ts=96
  const geoT={frame:[ts*.1,0,ts*.035,0],pocket:[ts*.012,ts*.075,0,0],seed:3}
  for(const [v,dk] of [[0,0],[1,0],[2,0],[3,1]]){
   const g={...geoT,seed:3+v*11}
   jobs.push(Materials.bake(['t',name,v,dk].join(':'),dk?3:2,ts,ts,2,t,g,'image/png').then(u=>u&&root.style.setProperty('--tile-face'+(dk?'-blank':v?'-'+v:''),'url('+u+')')))
  }
  await Promise.all(jobs)
  root.setAttribute('data-materials',name)
  for(const [k2,v] of Object.entries(t.label||{}))root.style.setProperty('--label-'+k2,v)
  root.style.setProperty('--tile-ink',t.ink)
 }
 function schedule(){if(!queued)queued=requestAnimationFrame(()=>paint())}
 new MutationObserver(schedule).observe(document.documentElement,{attributes:true,attributeFilter:['data-board']})
 if(typeof ResizeObserver==='function'){const ro=new ResizeObserver(schedule);ro.observe(el('board'));ro.observe(el('rack'))}
 return {paint,schedule}
})()
