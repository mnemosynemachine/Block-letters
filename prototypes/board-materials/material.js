// Tile & Error material engine: bakes physically lit board, rack and tile
// surfaces once per theme and size with a single WebGL fragment shader.
// Nothing animates: the GPU runs only on theme change or resize.
const Materials=(()=>{
'use strict'
const FRAG=`precision highp float;
uniform vec2 uRes;      // bake size in CSS px
uniform float uK;       // device px per CSS px
uniform int uMode;      // 0 board, 1 rack, 2 tile, 3 blank tile
uniform vec4 uGrid;     // x0, y0, pitch, cell
uniform vec4 uFrame;    // outer radius, rail width, frame height, field drop
uniform vec4 uPocket;   // depth, chamfer, cell radius, groove
uniform int uMat;       // surface material id
uniform int uFrameMat;  // frame material id
uniform vec3 uA,uB,uC;  // surface palette
uniform vec3 uF1,uF2;   // frame palette
uniform vec3 uM;        // metal accent: fillets, grid, star
uniform vec3 uDL,uTL,uDW,uTW; // inlay albedo
uniform vec4 uInlay;    // metal flags DL TL DW TW
uniform vec4 uSurf;     // roughness, clearcoat, scale, seed
uniform vec4 uFrameSurf;// roughness, metal, scale, inlayRough
uniform vec3 uTile;     // tile albedo
uniform vec4 uTileSurf; // roughness, variation, edge, grain
uniform sampler2D uBonus;
uniform vec2 uLight;
varying vec2 vUv;

float h12(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float vnoise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*f*(f*(f*6.-15.)+10.);
 return mix(mix(h12(i),h12(i+vec2(1,0)),u.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),u.x),u.y);}
float fbm(vec2 p){float a=.5,s=0.;mat2 r=mat2(.8,.6,-.6,.8);for(int i=0;i<6;i++){s+=a*vnoise(p);p=r*p*2.03+11.7;a*=.5;}return s;}
float fbm3(vec2 p){float a=.5,s=0.;mat2 r=mat2(.8,.6,-.6,.8);for(int i=0;i<3;i++){s+=a*vnoise(p);p=r*p*2.03+5.3;a*=.5;}return s;}
float sdBox(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float star(vec2 p,float r){ // five point star sdf (iq)
 const vec2 k1=vec2(.809016994,-.587785252);const vec2 k2=vec2(-k1.x,k1.y);
 p.x=abs(p.x);p-=2.*max(dot(k1,p),0.)*k1;p-=2.*max(dot(k2,p),0.)*k2;p.x=abs(p.x);p.y-=r;
 vec2 ba=.38*vec2(-k1.y,k1.x)-vec2(0,1);float h=clamp(dot(p,ba)/dot(ba,ba),0.,r);
 return length(p-ba*h)*sign(p.y*ba.x-p.x*ba.y);}

// ---- geometry -------------------------------------------------------------
float cellD(vec2 p,out vec2 id){ // signed distance to nearest pocket
 vec2 q=(p-uGrid.xy)/uGrid.z;id=clamp(floor(q),0.,14.);
 vec2 c=uGrid.xy+id*uGrid.z+uGrid.w*.5;
 return sdBox(p-c,vec2(uGrid.w*.5),uPocket.z);}
float bevel(float d,float w){float t=clamp(d/w,0.,1.);return sqrt(1.-(1.-t)*(1.-t));}
float H(vec2 p){
 vec2 half_=uRes*.5;
 float dIn=-sdBox(p-half_,half_,uFrame.x);
 if(uMode>=2){ // tile: domed bevelled block
  return uFrame.z*bevel(dIn,uPocket.y)+uPocket.x*smoothstep(0.,1.,dIn/(uRes.x*.5));}
 float h=uFrame.z*bevel(dIn,uFrame.y*.45);
 float rail=dIn-uFrame.y; // inner edge of frame rail
 h-=uFrame.w*clamp(rail/max(1.,uPocket.y*1.2)+.5,0.,1.);
 if(uMode==1){ // rack tray: recessed channel with a soft floor
  float ch=-sdBox(p-half_,half_-vec2(uFrame.y),uFrame.x*.6);
  return h-uPocket.x*smoothstep(0.,uPocket.y*2.,ch);}
 vec2 id;float dc=cellD(p,id);
 float depth=uPocket.x;
 if(uPocket.w>.5){float b=texture2D(uBonus,(id+.5)/15.).r*255.;depth*=b>.5?.55:0.;}
 h-=depth*clamp(-dc/uPocket.y,0.,1.);
 return h;}

// ---- materials ------------------------------------------------------------
vec2 h22(vec2 p){return vec2(h12(p),h12(p+19.19));}
float vedge(vec2 p){ // distance to Voronoi cell borders: fracture network
 vec2 n=floor(p),f=fract(p);vec2 mg,mr;float md=8.;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=vec2(i,j),o=h22(n+g),r=g+o-f;float d=dot(r,r);if(d<md){md=d;mr=r;mg=g;}}
 md=8.;
 for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){vec2 g=mg+vec2(i,j),o=h22(n+g),r=g+o-f;if(dot(mr-r,mr-r)>1e-5)md=min(md,dot(.5*(mr+r),normalize(r-mr)));}
 return md;}
float mfield(vec2 q,float seed){vec2 w=vec2(fbm(q*.9+seed),fbm(q*.9+seed+7.3))-.5;vec2 q2=q+1.1*w;return dot(q2,normalize(vec2(.62,.78)))*.6+fbm(q2*.8+seed*.3)*.7;}
vec3 marble(vec2 q,float seed,out float vein){
 vec2 w=vec2(fbm(q*.9+seed),fbm(q*.9+seed+7.3))-.5;
 vec2 q2=q+1.1*w;
 // primary veins: level sets of a slanted, warped field; width is measured in
 // board space by dividing by the field gradient so seams never balloon.
 float field=mfield(q,seed);
 float e=.002;vec2 g=vec2(mfield(q+vec2(e,0),seed)-field,mfield(q+vec2(0,e),seed)-field)/e;
 float band=abs(fract(field*1.1)-.5)/max(length(g)*1.1,.35);
 float mask=smoothstep(.32,.55,fbm3(q*.5+seed*1.7));
 float width=(.0012+.0035*fbm3(q*2.1+3.1))*(.3+.7*mask);
 float v1=(1.-smoothstep(width*.4,width,band+.0006*vnoise(q*80.)))*mask*(.55+.45*fbm3(q*3.+1.));
 float halo=(1.-smoothstep(0.,width*6.,band))*mask;
 // fracture network: Voronoi borders of a warped, stretched domain
 vec2 qv=(q2+w*.6)*vec2(3.2,4.4);
 float ve=vedge(qv+fbm3(q*6.)*.35);
 float net=(1.-smoothstep(.0,.012+.01*h12(floor(qv)),ve))*smoothstep(.5,.78,fbm3(q*1.4+11.))*(.25+.75*h12(floor(qv+.5)));
 float ve2=vedge(qv*2.3+5.);
 float net2=(1.-smoothstep(.0,.014,ve2))*smoothstep(.5,.75,fbm3(q*2.+21.))*.45;
 float cloud=fbm(q*.6+seed*2.)-.5;
 vein=clamp(v1+net*.6+net2*.6,0.,1.);
 float lum=dot(uA,vec3(.3,.6,.1));vec3 base=uA*(1.+cloud*mix(1.,.12,lum))+uC*(halo*.08+smoothstep(.55,.85,fbm3(q*1.6))*.04);
 return mix(base,uB,vein);}
vec3 wood(vec2 p,float seed,bool vertical,vec3 A,vec3 B){
 vec2 q=vertical?p.yx:p;
 float wv=fbm(vec2(q.x*.004,q.y*.06)+seed);
 float rings=q.y*.11+wv*7.+fbm(q*vec2(.002,.02))*4.;
 float r=fract(rings);float late=smoothstep(.55,.95,r)*(1.-smoothstep(.95,1.,r));
 float fleck=smoothstep(.72,.8,vnoise(q*vec2(.05,.9)+seed))*.35;
 float pore=smoothstep(.6,.9,vnoise(q*vec2(.18,3.2)))*.25;
 vec3 c=mix(A,B,late*.85+wv*.4);
 c=mix(c,A*1.18,fleck);c*=1.-pore*.35;
 return c;}
vec2 q2j(vec2 q){return q+vec2(fbm3(q*1.3),fbm3(q*1.3+3.))*1.2;}
vec3 surface(int m,vec2 p,out float rough,out float bump){
 float s=uSurf.z,seed=uSurf.w;vec2 q=p/uRes.x*s;bump=0.;rough=uSurf.x;
 if(m==0){float v;vec3 c=marble(q,seed,v);rough=mix(uSurf.x,uSurf.x*1.6,v);bump=v*.08;return c;}
 if(m==1){return wood(p,seed,false,uA,uB);}
 if(m==2){ // wool felt: fibrous micro noise
  vec2 r1=mat2(.8,.6,-.6,.8)*p,r2=mat2(.6,-.8,.8,.6)*p;
  float n=vnoise(p*2.2)*.45+vnoise(p*4.4+4.)*.3+fbm3(p*.06)*.25;
  float fib=smoothstep(.7,.95,vnoise(r1*vec2(3.,.35)+seed))+smoothstep(.72,.95,vnoise(r2*vec2(3.,.35)+seed*2.));
  float nap=fbm3(q*6.)-.5;
  bump=(n-.5)*1.4;return mix(uA,uB,n+nap*.6)*(1.+nap*.25)+uC*fib*.18;}
 if(m==3){ // honed slate
  float n=fbm(q*3.)+.15*fbm(vec2(q.x*40.,q.y*2.));float cl=smoothstep(.45,.75,fbm(q*7.+3.));
  bump=(vnoise(p*.9)-.5)*.25;return mix(uA,uB,n)+uC*cl*.15;}
 if(m==4){ // nephrite jade: clouded depth
  float d1=fbm(q*1.1+seed),d2=fbm(q*3.5+d1*2.5);float fl=smoothstep(.6,.85,fbm(q*10.+d2*2.));
  float dark=smoothstep(.5,.75,fbm(q*2.2+vec2(d2,d1)*1.5+4.));
  float streak=1.-smoothstep(0.,.025,abs(fbm(q2j(q)*1.8)-.5));
  vec3 c=mix(uA,uB,smoothstep(.25,.75,d1));c=mix(c,uC,d2*d2*.45);c*=1.-dark*.35;c+=uC*fl*.08;c*=1.-streak*.18;
  return c;}
 if(m==5){ // fired glaze ceramic
  float n=fbm(q*2.+seed);float craz=1.-smoothstep(0.,.01,abs(fbm(q*14.)-.5));
  bump=(vnoise(p*.25)-.5)*.3;return mix(uA,uB,n)*(1.-craz*.12)+uC*smoothstep(.6,.8,fbm(q*5.))*.1;}
 if(m==6){ // acid-etched glass
  float n=vnoise(p*1.6)*.6+vnoise(p*.5)*.4;bump=(n-.5)*.35;
  return mix(uA,uB,fbm(q*1.2+seed))+uC*n*.05;}
 if(m==7){ // laminated bamboo strips
  float strip=floor(p.x/(uRes.x/24.));float sh=h12(vec2(strip,seed));
  float knuckle=smoothstep(.04,0.,abs(fract(p.y/uRes.y*1.3+sh*7.)-.5)-.0)*.0;
  vec3 c=mix(uA,uB,sh*.8+.25*vnoise(vec2(p.x*.5,p.y*.012)));
  float line=smoothstep(.85,1.,abs(fract(p.x/(uRes.x/24.))-.5)*2.);
  c*=1.-line*.18;c+=uC*smoothstep(.7,.95,vnoise(vec2(p.x*.9,p.y*.03)))*.12;return c+knuckle;}
 if(m==8){ // bead-blasted / anodised aluminium
  float n=vnoise(p*2.3)*.5+vnoise(p*.7)*.5;bump=(n-.5)*.2;return mix(uA,uB,n*.6+fbm(q)*.4);}
 // 9 satin ceramic
 float n=fbm(q*1.5+seed);bump=(vnoise(p*.6)-.5)*.1;return mix(uA,uB,n);}
vec3 frameMat(int m,vec2 p,vec2 dir,out float rough,out float metal){
 rough=uFrameSurf.x;metal=uFrameSurf.y;
 if(m==10){ // brushed metal along the rail
  vec2 a=vec2(dot(p,dir),dot(p,vec2(-dir.y,dir.x)));
  float b=vnoise(vec2(a.x*.02,a.y*4.))*.6+vnoise(vec2(a.x*.05,a.y*9.))*.4;
  rough=uFrameSurf.x*(.7+.6*b);return mix(uF1,uF2,b);}
 if(m==11){ // wood rail, grain runs along the rail
  vec2 a=vec2(dot(p,dir),dot(p,vec2(-dir.y,dir.x)));rough=uFrameSurf.x;return wood(a.yx+(abs(dir.x)>.5?0.:57.),uSurf.w+3.,true,uF1,uF2);}
 float r;float b;vec3 c=surface(uMat,p*1.03+31.,r,b);rough=r;metal=0.;return c*uF2;}

vec3 env(vec3 r,float rough){ // studio: large softbox upper-left, dim room
 vec3 sb=normalize(vec3(uLight,1.1));
 float a=dot(r,sb);
 float w=mix(.004,.5,rough);
 float box=smoothstep(1.-w*2.-.02,1.-w*.3,a);
 float fill=smoothstep(-.2,1.,r.z)*(.12+.3*rough);
 float rim=smoothstep(.6,1.,dot(r,normalize(vec3(.7,.8,.5))))*.15;
 return vec3(1.,.98,.95)*box*mix(2.2,.3,sqrt(rough))+vec3(.85,.9,1.)*fill*.6+rim*(1.-rough);}

void main(){
 vec2 p=vec2(vUv.x,1.-vUv.y)*uRes;
 float e=.5/uK+.25;
 float h0=H(p);
 vec3 n=normalize(vec3(-(H(p+vec2(e,0))-H(p-vec2(e,0)))/(2.*e),-(H(p+vec2(0,e))-H(p-vec2(0,e)))/(2.*e),1.));
 vec2 half_=uRes*.5;float dIn=-sdBox(p-half_,half_,uFrame.x);
 float alpha=clamp(dIn*uK+.5,0.,1.);
 vec3 L=normalize(vec3(uLight,.95));
 vec3 V=normalize(vec3(half_-p,uRes.x*5.)-vec3(0,0,h0));
 // soft shadow from the height field toward the light
 float sh=1.;vec2 ld=normalize(uLight);float slope=.62;
 for(int i=1;i<=10;i++){float t=float(i)*max(.6,uGrid.w*.018);float d=H(p+ld*t)-h0-t*slope;sh=min(sh,1.-clamp(d*1.6,0.,1.));}
 // ambient occlusion from the height field
 float ao=0.;float rad=max(1.5,uGrid.w*.08);
 for(int i=0;i<8;i++){float a=float(i)*.785398;vec2 o=vec2(cos(a),sin(a));
  ao+=clamp(H(p+o*rad)-h0,0.,rad)/rad+clamp(H(p+o*rad*2.2)-h0,0.,rad*2.2)/(rad*2.2)*.6;}
 ao=1.-clamp(ao/8.*.9,0.,.75);
 vec3 albedo;float rough,metal=0.,bump=0.,coat=uSurf.y;
 int region=0; // 0 field,1 frame,2 inlay,3 tile
 if(uMode>=2){
  float n1=fbm(p/uRes.x*3.+uTileSurf.w*13.),n2=vnoise(p*.9);
  albedo=uTile*(1.+(n1-.5)*uTileSurf.y+(n2-.5)*uTileSurf.y*.4);
  rough=uTileSurf.x;coat=.6;bump=(n2-.5)*.05;
  if(uMode==3){albedo*=.97;}
  region=3;
 }else{
  float rail=dIn-uFrame.y;
  if(rail<0.){
   vec2 dir=abs(p.x-half_.x)>abs(p.y-half_.y)?vec2(0,1):vec2(1,0);
   albedo=frameMat(uFrameMat,p,dir,rough,metal);region=1;coat=metal>.5?0.:uSurf.y;
  }else{
   albedo=surface(uMat,p,rough,bump);
   if(uMode==0){
    vec2 id;float dc=cellD(p,id);
    float b=texture2D(uBonus,(id+.5)/15.).r*255.;
    float inPocket=1.-smoothstep(-uPocket.y-1.,-uPocket.y,dc);
    if(b>.5&&dc<-uPocket.y*.6){
     vec3 ia=b<1.5?uDL:b<2.5?uTL:b<3.5?uDW:uTW;
     float im=b<1.5?uInlay.x:b<2.5?uInlay.y:b<3.5?uInlay.z:uInlay.w;
     // inlay sits in the pocket floor with a fine fillet of the frame metal
     float fil=smoothstep(-uPocket.y-.9,-uPocket.y-.2,dc)*(1.-smoothstep(-uPocket.y-.2,-uPocket.y+.2,dc));
     float tex=fbm(p*.35+b*9.);
     vec3 c=ia*(1.+(tex-.5)*(im>.5?.12:.22));
     if(im>.5){float br=vnoise(vec2(p.x*.06,p.y*5.))*.5+.5;c*=.88+.18*br;}
     albedo=mix(c,uM,fil*.9);metal=max(im,fil);rough=mix(uFrameSurf.w,.25,fil);coat=im>.5?0.:.8;region=2;bump=0.;
     if(b>4.5){ // centre star, inlaid metal
      vec2 c0=uGrid.xy+id*uGrid.z+uGrid.w*.5;float sd=star((p-c0)*vec2(1,-1),uGrid.w*.3);
      float st=1.-smoothstep(-.4,.4,sd);albedo=mix(albedo,uM*1.05,st);metal=mix(metal,1.,st);rough=mix(rough,.22,st);
     }
    }
    if(uPocket.w>.5&&region!=2){ // flush slab: inlaid metal grid lines between squares
     float lw=max(.5,uGrid.w*.018);float hg=(uGrid.z-uGrid.w)*.5;
     vec2 r=p-uGrid.xy+hg;vec2 m=abs(mod(r+uGrid.z*.5,uGrid.z)-uGrid.z*.5);
     float lim=15.*uGrid.z;vec2 out_=max(-r,r-lim);
     float dl=min(m.x+max(out_.y,0.),m.y+max(out_.x,0.));
     float g=smoothstep(lw+.6/uK,lw-.6/uK,dl)*step(max(out_.x,out_.y),lw);
     float br=vnoise(vec2(p.x+p.y,0.)*.08)*.4+.6;
     albedo=mix(albedo,uM*br,g);metal=max(metal,g*uFrameSurf.z);rough=mix(rough,.3,g);coat*=1.-g;
    }
    float wall=clamp(-dc/uPocket.y,0.,1.);wall=wall*(1.-wall)*4.*step(dc,0.);
    if(region!=2){rough=mix(rough,.24,wall);coat*=1.-max(wall*.85,inPocket*.35);}
    albedo*=1.-.06*inPocket*(1.-float(region==2));
   }
  }
 }
 n=normalize(n+vec3(bump*vec2(vnoise(p*1.3)-.5,vnoise(p*1.3+9.)-.5),0.));
 float ndl=max(dot(n,L),0.);
 vec3 diff=albedo*(1.-metal)*(.30*ao+.95*ndl*sh);
 vec3 R=reflect(-V,n);
 float ndv=max(dot(n,V),0.);
 vec3 F0=mix(vec3(.04),albedo,metal);
 vec3 F=F0+(1.-F0)*pow(1.-ndv,5.);
 vec3 spec=env(R,rough)*F*(.35+.65*sh)*ao*mix(1.,.85,metal);
 vec3 Hh=normalize(L+V);float a2=rough*rough*rough*rough+.0004;float d=dot(n,Hh);d=d*d*(a2-1.)+1.;
 spec+=F*ndl*sh*a2/(3.14*d*d)*.35;
 // clear coat on polished stone and lacquer
 float Fc=.04+.96*pow(1.-ndv,5.);
 spec+=coat*env(R,.03)*Fc*.5*sh*ao;
 vec3 col=(diff+spec)*mix(1.08,.86,clamp(dot(p/uRes,vec2(.5,.5)),0.,1.));
 // gentle filmic curve and grain to avoid banding
 col=col/(1.+col*.18);
 col=pow(col,vec3(1./2.2));
 col+=(h12(p*uK+uSurf.w)-.5)/255.;
 gl_FragColor=vec4(col*alpha,alpha);
}`
const VERT='attribute vec2 a;varying vec2 vUv;void main(){vUv=a*.5+.5;gl_Position=vec4(a,0,1);}'
let gl=null,prog=null,canvas=null,bonusTex=null,failed=false
const hex=h=>{h=h.replace('#','');return [0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255).map(c=>Math.pow(c,2.2))}
function init(){
 if(gl||failed)return !!gl
 try{
  canvas=document.createElement('canvas')
  gl=canvas.getContext('webgl',{premultipliedAlpha:true,preserveDrawingBuffer:true,antialias:false,powerPreference:'low-power'})
  if(!gl)throw 0
  const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(o));return o}
  prog=gl.createProgram();gl.attachShader(prog,sh(gl.VERTEX_SHADER,VERT));gl.attachShader(prog,sh(gl.FRAGMENT_SHADER,FRAG));gl.linkProgram(prog)
  if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(prog))
  gl.useProgram(prog)
  const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW)
  const a=gl.getAttribLocation(prog,'a');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0)
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();gl=null;prog=null;bonusTex=null;baked.clear();queue=Promise.resolve()})
  return true
 }catch(err){failed=true;gl=null;console.warn?.('Materials: WebGL unavailable',err);return false}
}
function setBonus(map){
 if(!bonusTex){bonusTex=gl.createTexture()}
 gl.bindTexture(gl.TEXTURE_2D,bonusTex)
 gl.pixelStorei(gl.UNPACK_ALIGNMENT,1)
 gl.texImage2D(gl.TEXTURE_2D,0,gl.LUMINANCE,15,15,0,gl.LUMINANCE,gl.UNSIGNED_BYTE,map)
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST)
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
}
function draw(mode,w,h,k,t,geo){
 const W=Math.round(w*k),Hh=Math.round(h*k)
 canvas.width=W;canvas.height=Hh;gl.viewport(0,0,W,Hh)
 const u=n=>gl.getUniformLocation(prog,n)
 const v3=(n,c)=>gl.uniform3fv(u(n),hex(c))
 gl.uniform2f(u('uRes'),w,h);gl.uniform1f(u('uK'),k);gl.uniform1i(u('uMode'),mode)
 gl.uniform4fv(u('uGrid'),geo.grid||[0,0,1,1]);gl.uniform4fv(u('uFrame'),geo.frame);gl.uniform4fv(u('uPocket'),geo.pocket)
 gl.uniform1i(u('uMat'),t.mat);gl.uniform1i(u('uFrameMat'),t.frameMat)
 v3('uA',t.a);v3('uB',t.b);v3('uC',t.c);v3('uF1',t.f1);v3('uM',t.m||t.f1);v3('uF2',t.f2)
 v3('uDL',t.dl);v3('uTL',t.tl);v3('uDW',t.dw);v3('uTW',t.tw);v3('uTile',geo.tileColor||t.tile)
 gl.uniform4fv(u('uInlay'),t.inlayMetal);gl.uniform4fv(u('uSurf'),[t.rough,t.coat,t.scale,t.seed+(geo.seed||0)])
 gl.uniform4fv(u('uFrameSurf'),t.frameSurf);gl.uniform4fv(u('uTileSurf'),t.tileSurf)
 gl.uniform2fv(u('uLight'),[-.55,-.75])
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,bonusTex);gl.uniform1i(u('uBonus'),0)
 gl.drawArrays(gl.TRIANGLE_STRIP,0,4)
}
const baked=new Map()
function toURL(type,q){return new Promise(r=>canvas.toBlob(b=>r(b?URL.createObjectURL(b):''),type,q))}
let queue=Promise.resolve()
// Bakes share one canvas, so they run strictly one after another; requests for
// the same key while it is baking share the result.
function bake(key,mode,w,h,k,t,geo,type){
 if(baked.has(key))return baked.get(key)
 const job=queue.then(async()=>{
  if(!init())return null
  const t0=performance.now()
  draw(mode,w,h,k,t,geo)
  const px=canvas.width*canvas.height,blob=await new Promise(r=>canvas.toBlob(r,type||'image/png',.9))
  Materials.stats.push({key,ms:Math.round(performance.now()-t0),px,bytes:blob?.size})
  return blob?URL.createObjectURL(blob):null
 })
 queue=job.catch(()=>null)
 baked.set(key,job)
 if(baked.size>40){const [old,val]=baked.entries().next().value;baked.delete(old);val.then(u=>u&&URL.revokeObjectURL(u))}
 return job
}
return {bake,setBonus:m=>{if(init())setBonus(m)},init,stats:[],get ok(){return init()}}
})()
