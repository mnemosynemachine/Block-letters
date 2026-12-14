// Connects the material engine to the live board, rack and tiles.
const MaterialThemes={
 // mat: 0 marble 1 wood 2 felt 3 slate 4 jade 5 glaze 6 glass 7 bamboo 8 aluminium 9 ceramic
 // frameMat: 10 brushed metal 11 wood rail 12 same stone/material
 // style: 0 carved pockets, 1 flush slab with inlaid grid
 classic:{mat:2,a:'#163626',b:'#24503a',c:'#6f8f74',rough:.9,coat:0,scale:1,seed:3,
  frameMat:11,f1:'#c99a5e',f2:'#94693c',m:'#c4a265',frameSurf:[.42,0,1,.32],
  dl:'#8fa88f',tl:'#2f5546',dw:'#9c7a3f',tw:'#6e2228',inlayMetal:[0,0,1,0],
  tile:'#f2e6cc',tileSurf:[.38,.05,1,0],drop:.7,depth:1.1,chamfer:.08,style:0,
  ink:'#1d1710',label:{DL:'#1d2a1f',TL:'#e8efe6',DW:'#2a1e0c',TW:'#f6e2d4'},edge:'#a8936b'},
 walnut:{mat:3,a:'#1b1d1f',b:'#26292c',c:'#5d6268',rough:.55,coat:.05,scale:1.4,seed:9,
  frameMat:11,f1:'#6b4a33',f2:'#2e1c12',m:'#a68a63',frameSurf:[.38,0,1,.35],
  dl:'#8e959b',tl:'#2f4a55',dw:'#8c6a3f',tw:'#5a1f27',inlayMetal:[1,0,1,0],
  tile:'#efe5d0',tileSurf:[.36,.05,1,0],drop:.8,depth:1.3,chamfer:.08,style:0,
  ink:'#1c1610',label:{DL:'#1e2125',TL:'#e2ebef',DW:'#1f160b',TW:'#f2dcd2'},edge:'#a3906d'},
 dark:{mat:9,a:'#15181d',b:'#1d2128',c:'#3a414b',rough:.35,coat:.25,scale:1,seed:21,
  frameMat:10,f1:'#4a4f57',f2:'#2c3036',m:'#8a929d',frameSurf:[.38,1,1,.36],
  dl:'#8fb3cc',tl:'#2a3f66',dw:'#8f7556',tw:'#5d2432',inlayMetal:[0,0,1,0],
  tile:'#f4f4f1',tileSurf:[.22,.03,1,0],drop:.6,depth:1.2,chamfer:.06,style:0,
  ink:'#15181c',label:{DL:'#13202b',TL:'#e2e9f5',DW:'#1c140a',TW:'#f5dfe4'},edge:'#a9adb2'},
 minimal:{mat:9,a:'#eeeeea',b:'#f6f6f3',c:'#d9dad6',rough:.5,coat:.1,scale:1,seed:4,
  frameMat:10,f1:'#c7cacd',f2:'#a3a7ab',m:'#b4b8bc',frameSurf:[.55,1,1,.45],
  dl:'#c3ccd6',tl:'#7d8a99',dw:'#cdbfa8',tw:'#8c6878',inlayMetal:[0,0,0,0],
  tile:'#3a3d42',tileSurf:[.55,.04,1,0],drop:.5,depth:.9,chamfer:.06,style:0,
  ink:'#f1f1ee',label:{DL:'#2a3038',TL:'#f4f6f8',DW:'#2e2618',TW:'#fbf1f5'},edge:'#202226'},
 marble:{mat:0,a:'#e9e7e2',b:'#7d7a76',c:'#c9c5be',rough:.08,coat:1,scale:1.5,seed:42,light:1,
  frameMat:12,f1:'#cfccc6',f2:'#f4f2ee',m:'#b7bcc2',frameSurf:[.3,1,1,.35],
  dl:'#a9b9c9',tl:'#4c6178',dw:'#b39a6c',tw:'#6b2230',inlayMetal:[1,0,1,0],
  tile:'#22324d',tileSurf:[.18,.04,1,0],drop:.5,depth:1.1,chamfer:.05,style:1,
  ink:'#f3ede0',label:{DL:'#18222c',TL:'#eef3f8',DW:'#2a1f0e',TW:'#f8e3e3'},edge:'#0d1626'},
 'black-marble':{mat:0,a:'#08080a',b:'#e9e6df',c:'#4b4a4c',rough:.07,coat:1,scale:1.6,seed:17,
  frameMat:10,f1:'#cdb487',f2:'#8f7650',m:'#cdb487',frameSurf:[.32,1,1,.42],
  dl:'#a9adb2',tl:'#36404d',dw:'#9a7f55',tw:'#4f1520',inlayMetal:[1,1,1,0],
  tile:'#f3ead6',tileSurf:[.32,.05,1,0],drop:.6,depth:1.1,chamfer:.05,style:1,
  ink:'#17130e',label:{DL:'#25272b',TL:'#dfe4ea',DW:'#2e2213',TW:'#efd5c0'},edge:'#9c8a68'},
 ocean:{mat:4,a:'#123a2c',b:'#2f6e52',c:'#a6d1b5',rough:.12,coat:.9,scale:1.3,seed:8,
  frameMat:12,f1:'#2f6a55',f2:'#c8d8cf',m:'#c9a868',frameSurf:[.2,1,1,.38],
  dl:'#b7d3bd',tl:'#0f3b2f',dw:'#a3803f',tw:'#8a2c25',inlayMetal:[0,0,1,0],
  tile:'#f3ecdc',tileSurf:[.22,.04,1,0],drop:.7,depth:1.2,chamfer:.08,style:0,
  ink:'#13241d',label:{DL:'#12261c',TL:'#dff0e6',DW:'#24180a',TW:'#f8e2da'},edge:'#a59c83'},
 terracotta:{mat:5,a:'#a65a3c',b:'#b86b48',c:'#d9a27c',rough:.45,coat:.35,scale:1.2,seed:12,
  frameMat:10,f1:'#b87048',f2:'#7a3f26',m:'#c07a4e',frameSurf:[.34,1,1,.4],
  dl:'#8a9a6b',tl:'#2f6266',dw:'#c79a4a',tw:'#7d2a1f',inlayMetal:[0,0,0,0],
  tile:'#3b261b',tileSurf:[.3,.05,1,0],drop:.6,depth:1.2,chamfer:.08,style:0,
  ink:'#f3e3cf',label:{DL:'#1d2512',TL:'#e4f2f1',DW:'#2a1a05',TW:'#fbe4dc'},edge:'#1c110b'},
 glass:{mat:6,a:'#9fb9ba',b:'#b9cfcf',c:'#e8f2f2',rough:.38,coat:.6,scale:1,seed:30,
  frameMat:12,f1:'#cfe0e0',f2:'#e8f3f3',m:'#e9f3f3',frameSurf:[.1,0,0,.25],
  dl:'#dbe9ee',tl:'#4467a0',dw:'#d8b3b8',tw:'#5d4a78',inlayMetal:[0,0,0,0],
  tile:'#2b5558',tileSurf:[.12,.03,1,0],drop:.5,depth:1.,chamfer:.06,style:1,
  ink:'#effafa',label:{DL:'#1a2c38',TL:'#f0f5ff',DW:'#3b1b22',TW:'#f6ecfd'},edge:'#123234'},
 bamboo:{mat:7,a:'#cfae74',b:'#dcbf88',c:'#f1dcae',rough:.4,coat:.45,scale:1,seed:6,
  frameMat:12,f1:'#b58f55',f2:'#b4935e',m:'#a07c45',frameSurf:[.4,0,1,.36],
  dl:'#b9c59a',tl:'#2f5a3a',dw:'#c48a3c',tw:'#8a2a22',inlayMetal:[0,0,0,0],
  tile:'#1f3a2c',tileSurf:[.2,.04,1,0],drop:.6,depth:1.1,chamfer:.08,style:0,
  ink:'#f2e8d2',label:{DL:'#1d2612',TL:'#e8f3e8',DW:'#2b1806',TW:'#fbe4dc'},edge:'#0e1d15'},
}
const MaterialPaint=(()=>{
 const codes={DL:1,TL:2,DW:3,TW:4}
 let last={},queued=0,generation=0
 function bonusMap(){
  const m=new Uint8Array(225),src=(typeof state!=='undefined'&&state?.bonus)||[]
  for(let i=0;i<225;i++){const k=src[i]||premiums[i]||'';m[i]=i===112?5:codes[k]||0}
  // texture rows are bottom-up in GL; flip
  const f=new Uint8Array(225);for(let r=0;r<15;r++)for(let c=0;c<15;c++)f[(14-r)*15+c]=m[r*15+c];return f
 }
 const decoded=u=>{if(!u)return u;const i=new Image();i.src=u;return (i.decode?i.decode():Promise.resolve()).then(()=>u,()=>u)}
 function kfor(w){if(window.ATLAS)return window.ATLAS/w;return Math.min(Math.max(1,devicePixelRatio||1)*1.25,2048/w,3)}
 async function paint(){
  queued=0
  const gen=++generation,root=document.documentElement,name=root.dataset.board,t=MaterialThemes[name]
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
  jobs.push(Materials.bake(['b',name,W,Hh,k].join(':'),0,W,Hh,k,t,geoB,window.ATLAS?'image/webp':'image/jpeg').then(decoded).then(u=>u&&gen===generation&&B.style.setProperty('--plate','url('+u+')')))
  if(R.clientWidth){const rw=R.clientWidth,rh=R.clientHeight
   const geoR={frame:[Math.max(4,rh*.12),Math.max(2,rh*.06),Math.max(1.2,rh*.03),.0],pocket:[Math.max(1,rh*.05),2,0,0],seed:5}
   jobs.push(Materials.bake(['r',name,rw,rh,k].join(':'),1,rw,rh,k,t,geoR,'image/png').then(decoded).then(u=>u&&gen===generation&&R.style.setProperty('--plate','url('+u+')')))}
  const ts=96
  const geoT={frame:[ts*.1,0,ts*.035,0],pocket:[ts*.012,ts*.075,0,0],seed:3}
  for(const [v,dk] of [[0,0],[1,0],[2,0],[3,1]]){
   const g={...geoT,seed:3+v*11}
   jobs.push(Materials.bake(['t',name,v,dk].join(':'),dk?3:2,ts,ts,2,t,g,'image/png').then(decoded).then(u=>u&&gen===generation&&root.style.setProperty('--tile-face'+(dk?'-blank':v?'-'+v:''),'url('+u+')')))
  }
  await Promise.all(jobs)
  if(gen!==generation)return
  root.setAttribute('data-materials',name)
  for(const [k2,v] of Object.entries(t.label||{}))root.style.setProperty('--label-'+k2,v)
  root.style.setProperty('--tile-ink',t.ink);root.style.setProperty('--tile-edge-mat',t.edge)
 }
 function schedule(){if(!queued)queued=requestAnimationFrame(()=>paint())}
 new MutationObserver(schedule).observe(document.documentElement,{attributes:true,attributeFilter:['data-board']})
 if(typeof ResizeObserver==='function'){const ro=new ResizeObserver(schedule);ro.observe(el('board'));ro.observe(el('rack'))}
 return {paint,schedule}
})()
