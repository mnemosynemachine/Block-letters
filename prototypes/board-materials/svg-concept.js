// Concept B: declarative SVG filters (feTurbulence marble + feSpecularLighting) + CSS.
(()=>{
 const B=el('board'),W=B.clientWidth,cs=getComputedStyle(B),pad=parseFloat(cs.paddingLeft),gap=parseFloat(cs.columnGap)||0,cell=(W-2*pad-14*gap)/15,pitch=cell+gap
 const svg=`<svg xmlns='http://www.w3.org/2000/svg' width='${W}' height='${W}' viewBox='0 0 ${W} ${W}'>
<filter id='m' x='0' y='0' width='100%' height='100%' color-interpolation-filters='sRGB'>
 <feTurbulence type='fractalNoise' baseFrequency='${(1.6/W).toFixed(5)} ${(2.6/W).toFixed(5)}' numOctaves='6' seed='17' result='t'/>
 <feColorMatrix in='t' type='matrix' values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  14 -14 0 0 0' result='band'/>
 <feComponentTransfer in='t' result='v'><feFuncR type='table' tableValues='0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0'/><feFuncG type='table' tableValues='0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0'/><feFuncB type='table' tableValues='0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0'/><feFuncA type='linear' slope='0' intercept='1'/></feComponentTransfer>
 <feColorMatrix in='v' type='matrix' values='.85 0 0 0 .03  .85 0 0 0 .03  .82 0 0 0 .035  0 0 0 0 1' result='marble'/>
 <feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='1' seed='3' result='grain'/>
 <feSpecularLighting in='grain' surfaceScale='.6' specularConstant='.5' specularExponent='30' lighting-color='#fff' result='spec'><feDistantLight azimuth='225' elevation='55'/></feSpecularLighting>
 <feComposite in='spec' in2='marble' operator='arithmetic' k2='.15' k3='1' result='lit'/>
</filter>
<pattern id='g' x='${pad-gap/2}' y='${pad-gap/2}' width='${pitch}' height='${pitch}' patternUnits='userSpaceOnUse'><path d='M0 0H${pitch}M0 0V${pitch}' stroke='#c9ad7a' stroke-width='${Math.max(1,cell*.035)}' fill='none'/></pattern>
<linearGradient id='s' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#fff' stop-opacity='.10'/><stop offset='.5' stop-color='#fff' stop-opacity='0'/><stop offset='1' stop-color='#000' stop-opacity='.25'/></linearGradient>
<rect width='100%' height='100%' filter='url(#m)'/>
<rect x='${pad-gap/2}' y='${pad-gap/2}' width='${15*pitch}' height='${15*pitch}' fill='url(#g)' stroke='#c9ad7a' stroke-width='${Math.max(1,cell*.035)}'/>
<rect width='100%' height='100%' fill='url(#s)'/>
<rect x='1.5' y='1.5' width='${W-3}' height='${W-3}' rx='6' fill='none' stroke='#cdb487' stroke-width='3'/>
</svg>`
 const t0=performance.now()
 B.style.setProperty('--plate',`url("data:image/svg+xml,${encodeURIComponent(svg)}")`)
 document.documentElement.setAttribute('data-svgconcept','')
 window.svgConceptMs=performance.now()-t0
})()
