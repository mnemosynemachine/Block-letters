// Tile & Error material engine (see ART-DIRECTION.md, Rendering architecture): bakes physically lit board, rack and tile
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
// Second-generation shader (src/materials/shader.glsl), used by themes marked v2.
const FRAG2=/*#shader*/''
const VERT='attribute vec2 a;varying vec2 vUv;void main(){vUv=a*.5+.5;gl_Position=vec4(a,0,1);}'
let link=null,gl=null,prog=null,prog2=null,canvas=null,bonusTex=null,textTex=null,textCanvas=null,photoTex=null,inlayTex=null,failed=false
const hex=h=>{h=h.replace('#','');return [0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255).map(c=>Math.pow(c,2.2))}
function init(){
 if(gl||failed)return !!gl
 try{
  canvas=document.createElement('canvas')
  gl=canvas.getContext('webgl',{premultipliedAlpha:true,preserveDrawingBuffer:true,antialias:false,powerPreference:'low-power'})
  if(!gl)throw 0
  const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(o));return o}
  link=frag=>{const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,VERT));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,frag));gl.bindAttribLocation(p,0,'a');gl.linkProgram(p)
   if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));return p}
  prog=link(FRAG);gl.useProgram(prog)
  const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW)
  gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0)
  // Finished bakes are blobs and survive a lost context; only the GL objects go.
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();gl=null;prog=prog2=null;bonusTex=textTex=photoTex=inlayTex=null;queue=Promise.resolve();Materials.onlost?.()})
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
// v2 themes: geometry, construction and engraving are described per theme; text
// is a mask drawn with Canvas2D (so any installed font works) and carved by the shader.
function draw2(mode,w,h,k,t,geo,text){
 if(!prog2)prog2=link(FRAG2)
 const W=Math.round(w*k),Hh=Math.round(h*k)
 if(!textCanvas)textCanvas=document.createElement('canvas')
 textCanvas.width=text?W:1;textCanvas.height=text?Hh:1
 const cx=textCanvas.getContext('2d');cx.fillStyle='#000';cx.fillRect(0,0,textCanvas.width,textCanvas.height)
 if(text){cx.setTransform(k,0,0,k,0,0);cx.fillStyle='#fff';cx.textAlign='center';cx.textBaseline='alphabetic';text(cx)}
 if(!textTex)textTex=gl.createTexture()
 gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,textTex)
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,textCanvas)
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
 // Optional stone image for image-assisted themes; without one the shader's own stone is used.
 const img=t.photo&&Materials.usePhoto?photos.get(t.photo):null
 if(!photoTex)photoTex=gl.createTexture()
 gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,photoTex)
 if(img)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,1,1,0,gl.RGB,gl.UNSIGNED_BYTE,new Uint8Array(3))
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
 // Optional inlay atlas (2x2: DL, TL / DW, spare) for image-assisted bonus squares.
 const ii=t.inlayPhoto&&Materials.usePhoto?photos.get(t.inlayPhoto):null
 if(!inlayTex)inlayTex=gl.createTexture()
 gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,inlayTex)
 if(ii)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,ii);else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,1,1,0,gl.RGB,gl.UNSIGNED_BYTE,new Uint8Array(3))
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
 gl.useProgram(prog2)
 canvas.width=W;canvas.height=Hh;gl.viewport(0,0,W,Hh)
 const u=n=>gl.getUniformLocation(prog2,n),v3=(n,c)=>gl.uniform3fv(u(n),hex(c)),v4=(n,a)=>gl.uniform4fv(u(n),a)
 const rk=mode===1&&t.rack||{}
 gl.uniform2f(u('uRes'),w,h);gl.uniform1f(u('uK'),k);gl.uniform1f(u('uUnit'),geo.unit);gl.uniform1i(u('uMode'),mode)
 v4('uGrid',geo.grid||[0,0,1,1]);v4('uFrame',geo.frame);v4('uPocket',geo.pocket||[0,0,0,0])
 v4('uStyle',[t.grid,t.inlaySet,t.orn,t.rackEnds]);gl.uniform1f(u('uPersp'),t.variant!=='c'?0:mode===0&&geo.frame?geo.frame[1]*.42:mode===1&&geo.rack?geo.rack[2]*.3:0);v4('uRack',geo.rack||[0,0,0,0]);v4('uAtlas',geo.atlas||[1,1,1,1])
 gl.uniform1i(u('uMat'),t.mat);gl.uniform1i(u('uFrameMat'),rk.mat??t.frameMat)
 v3('uA',t.a);v3('uB',t.b);v3('uC',t.c);v3('uF1',rk.f1||t.f1);v3('uF2',rk.f2||t.f2);v3('uM',t.m)
 v3('uDL',t.dl);v3('uTL',t.tl);v3('uDW',t.dw);v3('uTW',t.tw);v4('uInlay',t.inlayMetal)
 ;['DL','TL','DW','TW'].forEach((n,i)=>v3('uL'+i,t.labelFill[n]));v4('uLabMetal',t.labelMetal||[0,0,0,0])
 v4('uSurf',[t.rough,t.coat,t.scale,t.seed+(geo.seed||0)]);v4('uFrameSurf',t.frameSurf)
 v3('uTile',t.tile);v4('uTileSurf',[t.tileSurf[0],t.tileSurf[1],t.tileSurf[2],t.sss||0])
 v3('uInk',t.ink);v4('uInkSurf',[t.inkSurf[0],t.inkSurf[1],geo.engrave||0,t.tileMat||0])
 gl.uniform2fv(u('uLight'),[-.55,-.75])
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,bonusTex);gl.uniform1i(u('uBonus'),0);gl.uniform1i(u('uText'),1);gl.uniform1i(u('uPhoto'),2);gl.uniform1i(u('uInlayPhoto'),3);v4('uPhotoSurf',[img?1:0,t.photoMM||200,1,ii?1:0])
 return strips(W,Hh)
}
// Draw in horizontal bands and yield between them, so a slow (software) GPU does not freeze the page for seconds.
// Band height adapts to about 24 ms per band; a fast GPU ends up drawing the whole image in one or two bands.
const px1=new Uint8Array(4)
async function strips(W,Hh){
 gl.enable(gl.SCISSOR_TEST)
 try{
  let y=0,rows=Math.max(8,Math.min(Hh,Math.floor(16000/W))) // start small: one software band of a heavy shader can take seconds
  while(y<Hh){
   const t0=performance.now(),n=Math.min(rows,Hh-y)
   gl.scissor(0,y,W,n);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)
   gl.readPixels(0,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px1) // waits for this band to finish
   y+=n;if(y>=Hh)break
   const dt=performance.now()-t0
   rows=Math.max(8,Math.min(Hh,Math.round(n*Math.min(4,24/Math.max(1,dt)))))
   // yield until the page has painted a frame (so input, layout and animations keep running), or 100 ms in a hidden tab
   if(dt>8)await new Promise(r=>{let done=false;const go=()=>{if(!done){done=true;r()}};requestAnimationFrame(()=>setTimeout(go,0));setTimeout(go,100)})
   if(!gl)throw new Error('context lost')
  }
 }finally{gl&&gl.disable(gl.SCISSOR_TEST)}
 gl.useProgram(prog)
}
// Stone images load once per URL; a missing or broken image resolves to null and the theme stays procedural.
const photos=new Map(),photoJobs=new Map()
function photo(url){
 if(!photoJobs.has(url))photoJobs.set(url,new Promise(r=>{const i=new Image();i.onload=()=>{photos.set(url,i);r(i)};i.onerror=()=>r(null);i.src=url}))
 return photoJobs.get(url)
}
const baked=new Map()
function toURL(type,q){return new Promise(r=>canvas.toBlob(b=>r(b?URL.createObjectURL(b):''),type,q))}
let queue=Promise.resolve()
// Bakes share one canvas, so they run strictly one after another; requests for
// the same key while it is baking share the result.
function bake(key,mode,w,h,k,t,geo,type,wanted,text){
 if(baked.has(key))return baked.get(key)
 const job=queue.then(async()=>{
  if(wanted&&!wanted()){baked.delete(key);return 'skip'}
  if(!init())return null
  try{
  const t0=performance.now()
  if(t.v2)await draw2(mode,w,h,k,t,geo,text);else draw(mode,w,h,k,t,geo)
  const px=canvas.width*canvas.height,blob=await new Promise(r=>canvas.toBlob(r,type||'image/png',.9))
  const ms=performance.now()-t0
  Materials.stats.push({key,ms:Math.round(ms),px,bytes:blob?.size})
  if(mode===0&&ms>700)Materials.slow=true
  return blob?URL.createObjectURL(blob):null
  }catch(err){console.warn?.('Materials: bake failed',key,err);baked.delete(key);return null}
 })
 queue=job.catch(()=>null)
 baked.set(key,job)
 if(baked.size>40){const [old,val]=baked.entries().next().value;baked.delete(old);val.then(u=>u&&URL.revokeObjectURL(u))}
 return job
}
// Jade experiment: ?jade=c switches the Jade theme to experiment C and ?jade=a back; the choice is kept on this device.
const bonusLabels=()=>{try{const q=new URLSearchParams(location.search).get('labels');if(q!=null)localStorage.setItem('te-bonus-labels',q==='1'?'1':'0');return localStorage.getItem('te-bonus-labels')==='1'}catch{return false}}
const variant=(()=>{try{const q=new URLSearchParams(location.search).get('jade');if(q!=null)localStorage.setItem('te-jade',q==='c'||q==='b'?q:'');const v=localStorage.getItem('te-jade')||'';return v==='b'||v==='c'?v:''}catch{return ''}})()
// Rendered layers for Jade C can also come from a folder that holds the Rendering Lab's registration.json and renders:
// ?jadelayers=<folder> on the page URL. The Lab's contract gives the grid corners and the rack slots in image pixels.
const layerBase=(()=>{try{const q=new URLSearchParams(location.search).get('jadelayers');return q&&/^[\w./-]+$/.test(q)&&!q.includes('..')?q.replace(/\/?$/,'/'):''}catch{return ''}})()
function fromRegistration(reg,base){
 const b=reg.board,g=b.grid,[bw,bh]=b.size,r=reg.rack,[rw,rh]=r.size,sl=r.slots,pitch=sl[1][0]-sl[0][0],f=r.tile.face
 return {board:{src:base+'board.webp',field:[g.tl[0]/bw,g.tl[1]/bh,g.br[0]/bw,g.br[1]/bh]},
  rack:{src:base+'rack-back.webp',front:base+'rack-front.webp',fit:'width',
   row:[(sl[0][0]-pitch/2)/rw,(sl[0][1]+f[0][1])/rh,(sl[sl.length-1][0]+pitch/2)/rw,(sl[0][1]+f[2][1])/rh]}}}
let layerJob=null
function layersFor(){
 if(Materials.layers)return Promise.resolve(Materials.layers)
 if(!layerBase)return Promise.resolve(null)
 if(!layerJob)layerJob=fetch(layerBase+'registration.json').then(r=>r.ok?r.json():null).then(j=>j&&fromRegistration(j,layerBase)).catch(()=>null)
 return layerJob}
// Drop-in skins: a folder of finished renders (the Rendering Lab's registration.json, frame, rack and tile sprites) shown as the
// whole look of a theme, with no art of ours. ?skin=<folder> turns one on (kept on this device), ?skin= turns it off.
// The game's own grid, squares and hit areas never move: each image is placed so its registered playing surface lands on them.
const skinBase=(()=>{try{const q=new URLSearchParams(location.search).get('skin');if(q!=null)localStorage.setItem('te-skin',q&&/^[\w./-]+$/.test(q)&&!q.includes('..')?q.replace(/\/?$/,'/'):'');return localStorage.getItem('te-skin')||''}catch{return ''}})()
const LETTERS='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
// Reads a skin and checks it against what the game needs. Problems that would move or shrink a square are errors (the skin is
// not used); the rest are numbers in the report, so a render can be judged against the size note before anyone looks at it.
const n3=v=>Math.round(v*1000)/1000
// The registered playing surface must be a flat, square-ish rectangle; returns it as fractions of the image, or null (with errors).
function readGrid(g,size,err,rep){
 const n=n3,pts=['tl','tr','br','bl'].map(k=>(g||{})[k]);if(pts.some(p=>!Array.isArray(p))){err.push('the board grid needs tl, tr, br and bl');return null}
 const [tl,tr,br,bl]=pts,top=tr[0]-tl[0],bottom=br[0]-bl[0],left=bl[1]-tl[1],right=br[1]-tr[1]
 rep.gridTop=n(top);rep.gridBottom=n(bottom)
 if(Math.abs(top-bottom)>1||Math.abs(left-right)>1||Math.abs(tl[1]-tr[1])>1||Math.abs(tl[0]-bl[0])>1)
  err.push('the playing surface is not a rectangle (a perspective view): top '+n(top)+' px wide, bottom '+n(bottom)+' px; squares would shrink toward the back')
 const gw=(top+bottom)/2,gh=(left+right)/2,[bw,bh]=size||[0,0]
 rep.pitch=[n(gw/15),n(gh/15)];rep.stretch=n(gw/gh)
 // The game's squares are square: a surface that is not would be stretched to fit, which bends the art.
 if(Math.abs(gw/gh-1)>.05)err.push('the playing surface is '+n(gw)+' by '+n(gh)+' px; squares need it within 5% of square')
 if(!bw||!bh)err.push('the board image size is missing')
 rep.frame={left:n(tl[0]/gw),right:n((bw-tr[0])/gw),top:n(tl[1]/gh),bottom:n((bh-bl[1])/gh)}
 return [tl[0]/bw,tl[1]/bh,tr[0]/bw,bl[1]/bh]}
// The Lab's names for its render sets, where they dress one of the game's themes.
const SKIN_THEMES={'mesoamerican-jade':'ocean',jade:'ocean'}
// A frame export (the Lab's "board_frame" format): the frame around a bare playing surface, and the rack in two layers
// (behind the tiles and the ledge in front of them). The game draws its own squares and tiles on top.
function readFrameSkin(reg,base){
 const err=[],rep={},n=n3,b=reg.board_frame||{},r=reg.rack||{}
 const field=readGrid(b.grid,b.size,err,rep)
 if(b.grid_intrusions&&b.grid_intrusions.length)err.push('the frame reaches into the playing surface at '+b.grid_intrusions.length+' places')
 const tr=r.tile_row,[rw,rh]=r.size||[0,0]
 if(!r.file||!Array.isArray(tr)||!rw)err.push('rack needs its file, size and tile_row')
 if(r.slots_xywh&&r.slots_xywh.length!==7)err.push('rack needs 7 slots')
 const row=err.length?null:[tr[0][0]/rw,tr[0][1]/rh,tr[1][0]/rw,tr[1][1]/rh]
 if(row)rep.rack={width:n(rw/(tr[1][0]-tr[0][0])),rowRatio:n((tr[1][0]-tr[0][0])/(tr[1][1]-tr[0][1]))}
 return {kind:'frame',base,errors:err,report:rep,theme:SKIN_THEMES[reg.theme]||reg.theme||'',
  board:field&&{src:base+(b.file||'board-frame.png'),size:b.size,field},rack:row&&{back:base+r.file,front:r.ledge_file?base+r.ledge_file:null,size:r.size,row}}}
function readSkin(reg,base){
 if(reg.board_frame)return readFrameSkin(reg,base)
 const err=[],rep={},n=n3,b=reg.board||{},r=reg.rack||{}
 const field=readGrid(b.grid,b.size,err,rep)
 const sl=r.slots||[],f=r.tile&&r.tile.face
 if(sl.length!==7||!f)err.push('rack needs 7 slots and the tile face')
 let row=null
 if(!err.length){const pitch=(sl[6][0]-sl[0][0])/6,[rw,rh]=r.size,fw=f[1][0]-f[0][0],fh=f[2][1]-f[0][1]
  row=[(sl[0][0]-pitch/2)/rw,(sl[0][1]+f[0][1])/rh,(sl[6][0]+pitch/2)/rw,(sl[0][1]+f[2][1])/rh]
  rep.rack={width:n(rw/(pitch*7)),face:[n(fw),n(fh)],faceRatio:n(fw/fh)}}
 const tile=(kind,c)=>base+(kind==='rack'?'rack-tile-':'tile-')+c+'.webp'
 return {kind:'sprites',base,errors:err,report:rep,theme:SKIN_THEMES[reg.theme]||reg.theme||'',board:field&&{src:base+'board.webp',size:b.size,field,tile:b.tile,pitch:rep.pitch},
  rack:row&&{back:base+'rack-back.webp',front:base+'rack-front.webp',size:r.size,row,tile:r.tile,slots:sl},tile}}
let skinJob=null
function skin(){
 if(!skinBase)return Promise.resolve(null)
 if(!skinJob)skinJob=fetch(skinBase+'registration.json').then(r=>r.ok?r.json():Promise.reject(new Error('no registration.json in '+skinBase)))
  .then(j=>readSkin(j,skinBase)).catch(e=>({base:skinBase,errors:[String(e&&e.message||e)],report:{}}))
 return skinJob}
return {photo,usePhoto:true,variant,bonusLabels,layersFor,fromRegistration,skinBase,skin,readSkin,LETTERS,bake,setBonus:m=>{if(init())setBonus(m)},init,stats:[],slow:false,get ok(){return init()}}
})()

const MaterialThemes={
 // mat: 0 marble 1 wood 2 felt 3 slate 4 jade 5 glaze 6 glass 7 bamboo 8 aluminium 9 ceramic
 // frameMat: 10 brushed metal 11 wood rail 12 same stone/material
 // style: 0 carved pockets, 1 flush slab with inlaid grid
 classic:{mat:2,a:'#163626',b:'#24503a',c:'#6f8f74',rough:.9,coat:0,scale:1,seed:3,
  frameMat:11,f1:'#c99a5e',f2:'#94693c',m:'#c4a265',frameSurf:[.42,0,1,.32],
  dl:'#8fa88f',tl:'#2f5546',dw:'#9c7a3f',tw:'#6e2228',inlayMetal:[0,0,1,0],
  tile:'#f2e6cc',tileSurf:[.38,.05,1,0],drop:.7,depth:1.1,chamfer:.08,style:0,
  ink:'#1d1710',label:{DL:'#1d2a1f',TL:'#e8efe6',DW:'#0e0903',TW:'#f6e2d4'},edge:'#a8936b'},
 walnut:{mat:3,a:'#1b1d1f',b:'#26292c',c:'#5d6268',rough:.55,coat:.05,scale:1.4,seed:9,
  frameMat:11,f1:'#6b4a33',f2:'#2e1c12',m:'#a68a63',frameSurf:[.38,0,1,.35],
  dl:'#8e959b',tl:'#2f4a55',dw:'#97744a',tw:'#5a1f27',inlayMetal:[1,0,1,0],
  tile:'#efe5d0',tileSurf:[.36,.05,1,0],drop:.8,depth:1.3,chamfer:.08,style:0,
  ink:'#1c1610',label:{DL:'#1e2125',TL:'#e2ebef',DW:'#0c0803',TW:'#f2dcd2'},edge:'#a3906d'},
 dark:{mat:9,a:'#15181d',b:'#1d2128',c:'#3a414b',rough:.35,coat:.25,scale:1,seed:21,
  frameMat:10,f1:'#4a4f57',f2:'#2c3036',m:'#8a929d',frameSurf:[.38,1,1,.36],
  dl:'#8fb3cc',tl:'#2a3f66',dw:'#8f7556',tw:'#5d2432',inlayMetal:[0,0,1,0],
  tile:'#f4f4f1',tileSurf:[.22,.03,1,0],drop:.6,depth:1.2,chamfer:.06,style:0,
  ink:'#15181c',label:{DL:'#13202b',TL:'#e2e9f5',DW:'#0d0903',TW:'#f5dfe4'},edge:'#a9adb2'},
 minimal:{mat:9,a:'#eeeeea',b:'#f6f6f3',c:'#d9dad6',rough:.5,coat:.1,scale:1,seed:4,
  frameMat:10,f1:'#c7cacd',f2:'#a3a7ab',m:'#b4b8bc',frameSurf:[.55,1,1,.45],
  dl:'#c3ccd6',tl:'#7d8a99',dw:'#cdbfa8',tw:'#765164',inlayMetal:[0,0,0,0],
  tile:'#3a3d42',tileSurf:[.55,.04,1,0],drop:.5,depth:.9,chamfer:.06,style:0,
  ink:'#f1f1ee',label:{DL:'#2a3038',TL:'#0f141a',DW:'#2e2618',TW:'#fdf5f8'},edge:'#202226'},
 marble:{mat:0,a:'#e9e7e2',b:'#7d7a76',c:'#c9c5be',rough:.08,coat:1,scale:1.5,seed:42,light:1,
  frameMat:12,f1:'#cfccc6',f2:'#f4f2ee',m:'#b7bcc2',frameSurf:[.3,1,1,.35],
  dl:'#a9b9c9',tl:'#4c6178',dw:'#b39a6c',tw:'#6b2230',inlayMetal:[1,0,1,0],
  tile:'#22324d',tileSurf:[.18,.04,1,0],drop:.5,depth:1.1,chamfer:.05,style:1,
  ink:'#f3ede0',label:{DL:'#18222c',TL:'#eef3f8',DW:'#2a1f0e',TW:'#f8e3e3'},edge:'#0d1626'},
 'black-marble':{mat:0,a:'#08080a',b:'#e9e6df',c:'#4b4a4c',rough:.07,coat:1,scale:1.6,seed:17,
  frameMat:10,f1:'#cdb487',f2:'#8f7650',m:'#cdb487',frameSurf:[.32,1,1,.42],
  dl:'#a9adb2',tl:'#36404d',dw:'#9a7f55',tw:'#4f1520',inlayMetal:[1,1,1,0],
  tile:'#f3ead6',tileSurf:[.32,.05,1,0],drop:.6,depth:1.1,chamfer:.05,style:1,
  ink:'#17130e',label:{DL:'#25272b',TL:'#dfe4ea',DW:'#0e0903',TW:'#efd5c0'},edge:'#9c8a68'},
 // Mesoamerican Jade (v2 shader). Pale jadeite cut into fitted plaques, a border
 // carved with a step fret, and inlays of turquoise, obsidian, shell and spondylus.
 // grid: 3 fitted mosaic; inlaySet: 3 Mesoamerican minerals; orn: 4 step fret; rackOrn: 3 fret ledge with shell roundels
 ocean:{v2:1,mat:4,a:'#b9dcc7',b:'#d3e8da',c:'#86b9a4',rough:.16,coat:.55,scale:1,seed:8,sss:.6,
  grid:3,inlaySet:3,orn:4,rackEnds:1,rackOrn:3,
  frameMat:12,f1:'#a5ceb7',f2:'#e3ece6',m:'#b9995a',frameSurf:[.2,0,0,.3],
  rack:{mat:12,f1:'#a5ceb7',f2:'#d2e4d9'},
  // Image-assisted stone: used when this file exists, otherwise the procedural jadeite above. photoMM is the width one repeat covers.
  photo:'./textures/jade-surface.jpg',photoMM:220,
  // Experiment C (?jade=c): reference-led construction. A bolder carved frame with raised corner blocks, a front sidewall
  // under the board, finer joints, a paler field and white porcelain tiles with grey engraved letters. Gameplay geometry is unchanged.
  variantB:{photoMM:240,inlayPhoto:'./textures/jade-inlays.jpg',tile:'#efebe3'},
  variantC:{photoMM:240,inlayPhoto:'./textures/jade-inlays.jpg',orn:6,rackOrn:6,rackRise:.34,apron:.03,joint:.55,a:'#c3ddce',b:'#d8eadf',c:'#9fc5b2',f1:'#a9cdb9',f2:'#e1ebe4',tile:'#f0ebe0',ink:'#2b3230',edge:'#a8a496',tileSurf:[.34,.05,.45]},
  dl:'#45a9a2',tl:'#23272a',dw:'#ecd9c6',tw:'#a9432f',inlayMetal:[0,0,0,0],
  labelFill:{DL:'#052326',TL:'#e9f1ec',DW:'#3b2413',TW:'#fff3e6'},labelMetal:[0,0,0,0],
  tile:'#ecdcb9',tileSurf:[.3,.07,.5],tileMat:1,ink:'#16352b',inkSurf:[0,.5],
  font:"'Charter','Bitstream Charter','Iowan Old Style','Palatino Linotype',Palatino,'Book Antiqua',Georgia,serif",
  label:{DL:'#052326',TL:'#e9f1ec',DW:'#3b2413',TW:'#fff3e6'},edge:'#a9a089'},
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
// Connects the material engine to the live board, rack and tiles. Everything for a
// theme is baked first and applied in one step, so a switch never mixes themes.
const MaterialPaint=(()=>{
 const codes={DL:1,TL:2,DW:3,TW:4}
 let queued=0,generation=0
 function bonusMap(){
  const m=new Uint8Array(225),src=(typeof state!=='undefined'&&state?.bonus)||[]
  for(let i=0;i<225;i++){const k=src[i]||premiums[i]||'';m[i]=i===112?5:codes[k]||0}
  const f=new Uint8Array(225);for(let r=0;r<15;r++)for(let c=0;c<15;c++)f[(14-r)*15+c]=m[r*15+c];return f // GL rows run bottom-up
 }
 const decoded=u=>{if(!u)return Promise.resolve(u);const i=new Image();i.src=u;return (i.decode?i.decode():Promise.resolve()).then(()=>u,()=>u)}
 // Device resolution, capped at 2048 px. Slow GPUs (one board bake over 0.7 s) drop to 1x.
 const kfor=w=>Math.max(.75,Math.min(Materials.slow?1:Math.max(1,devicePixelRatio||1)*1.25,2048/w,3))
 // Drop-in skin (see Materials.skin): the renders are the whole look; nothing of ours is drawn under or over them.
 const skinAtlas=new Map()
 function skinAtlasFor(sk,kind){
  const key=sk.base+kind
  if(!skinAtlas.has(key))skinAtlas.set(key,(async()=>{
   const chars=[...Materials.LETTERS,'_'],imgs=await Promise.all(chars.map(c=>Materials.photo(sk.tile(kind,c))))
   const missing=chars.filter((c,i)=>!imgs[i]).map(c=>(kind==='rack'?'rack-tile-':'tile-')+c+'.webp')
   if(missing.length)return {missing}
   // One atlas in the layout tileFace() expects: A to Z, then the assigned blanks (a to z), then the unassigned blank.
   const w=Math.max(...imgs.map(i=>i.naturalWidth)),h=Math.max(...imgs.map(i=>i.naturalHeight)),cv=document.createElement('canvas')
   cv.width=w*9;cv.height=h*6;const cx=cv.getContext('2d')
   for(let i=0;i<53;i++)cx.drawImage(imgs[i<26?i:26],(i%9)*w,Math.floor(i/9)*h)
   const url=await new Promise(r=>cv.toBlob(b=>r(b?URL.createObjectURL(b):''),'image/png'))
   return {url,w,h}})())
  return skinAtlas.get(key)}
 const SKIN_VARS=['--skin-board','--skin-board-x','--skin-board-y','--skin-board-w','--skin-board-h','--skin-below','--skin-rack-back','--skin-rack-front','--skin-rack-x','--skin-rack-y','--skin-rack-w','--skin-rack-h','--skin-board-atlas','--skin-rack-atlas','--st-x','--st-y','--st-w','--st-h','--rt-x','--rt-y','--rt-w','--rt-h']
 function clearSkin(){const root=document.documentElement;if(!root.hasAttribute('data-skin'))return
  root.removeAttribute('data-skin');root.removeAttribute('data-skin-wide');root.removeAttribute('data-skin-frame');SKIN_VARS.forEach(v=>root.style.removeProperty(v))}
 async function paintSkin(name,t,B,R,pad,gap,cell,wanted){
  const root=document.documentElement,sk=await Materials.skin()
  if(!wanted())return true
  const fail=msg=>{Materials.skinState={base:Materials.skinBase,applied:false,errors:[].concat(msg),report:sk&&sk.report||{}};root.dataset.skinError=Materials.skinState.errors.join('; ');clearSkin();return false}
  if(!sk||sk.errors.length)return fail(sk?sk.errors:'no skin')
  // A skin that names one of the game's themes dresses only that theme; one that names none (or a theme of its own) dresses any.
  if(sk.theme&&sk.theme!==name&&MaterialThemes[sk.theme]){clearSkin();return false}
  const frame=sk.kind==='frame',file=u=>u.slice(u.lastIndexOf('/')+1)
  const [board,back,front,ba,ra]=await Promise.all([Materials.photo(sk.board.src),Materials.photo(sk.rack.back),sk.rack.front?Materials.photo(sk.rack.front):null,
   frame?{}:skinAtlasFor(sk,'board'),frame?{}:skinAtlasFor(sk,'rack')])
  if(!wanted())return true
  const missing=[!board&&file(sk.board.src),!back&&file(sk.rack.back),sk.rack.front&&!front&&file(sk.rack.front),...(ba.missing||[]),...(ra.missing||[])].filter(Boolean)
  if(missing.length)return fail('missing '+missing.join(', '))
  const px=v=>(Math.round(v*100)/100)+'px',set=(k2,v)=>root.style.setProperty(k2,v)
  // Board: the registered playing surface lands exactly on the 15 by 15 grid; the frame overhangs the board's box.
  const bw=B.clientWidth,bh=B.clientHeight,fw=bw-2*pad,fh=bh-2*pad,f=sk.board.field
  const iw=fw/(f[2]-f[0]),ih=fh/(f[3]-f[1]),bx=pad-f[0]*iw,by=pad-f[1]*ih
  set('--skin-board','url("'+sk.board.src+'")');set('--skin-board-x',px(bx));set('--skin-board-y',px(by));set('--skin-board-w',px(iw));set('--skin-board-h',px(ih))
  set('--skin-below',px(Math.max(0,by+ih-bh)))
  root.toggleAttribute('data-skin-wide',bx<-.5||by<-.5||bx+iw>bw+.5)
  // Rack: the row of tile faces lands on the rack's row of tiles; the image keeps its proportions.
  const cs=getComputedStyle(R),pl=parseFloat(cs.paddingLeft)||0,pt=parseFloat(cs.paddingTop)||0
  const cw=R.clientWidth-pl-(parseFloat(cs.paddingRight)||0),ch=R.clientHeight-pt-(parseFloat(cs.paddingBottom)||0),r=sk.rack.row
  const rw=cw/(r[2]-r[0]),rh=rw*back.naturalHeight/back.naturalWidth
  set('--skin-rack-back','url("'+sk.rack.back+'")');if(front)set('--skin-rack-front','url("'+sk.rack.front+'")');else root.style.removeProperty('--skin-rack-front')
  set('--skin-rack-x',px(pl-r[0]*rw));set('--skin-rack-y',px(pt+ch/2-(r[1]+r[3])/2*rh));set('--skin-rack-w',px(rw));set('--skin-rack-h',px(rh))
  root.removeAttribute('data-skin-error');Materials.skinState={base:sk.base,kind:sk.kind,applied:true,errors:[],report:sk.report}
  // A frame export dresses the board and the rack only: the theme goes on to draw its own squares and tiles over it.
  if(frame){root.setAttribute('data-skin-frame','');root.setAttribute('data-skin',sk.base);return 'frame'}
  root.removeAttribute('data-skin-frame')
  // Board tiles: one sprite per letter, placed against its square as the render placed it against the cell.
  const sx=(cell+gap)/sk.board.pitch[0],sy=(cell+gap)/sk.board.pitch[1],to=sk.board.tile&&sk.board.tile.offset||[0,0]
  set('--skin-board-atlas','url("'+ba.url+'")');set('--st-x',px(to[0]*sx));set('--st-y',px(to[1]*sy));set('--st-w',px(ba.w*sx));set('--st-h',px(ba.h*sy))
  // Rack tiles: the sprite's face fills the tile button; in percent, so it follows the button at any size.
  const rf=sk.rack.tile.face,ro=sk.rack.tile.offset,fW=rf[1][0]-rf[0][0],fH=rf[2][1]-rf[0][1],pc=v=>(Math.round(v*1e4)/100)+'%'
  set('--skin-rack-atlas','url("'+ra.url+'")');set('--rt-x',pc((ro[0]-rf[0][0])/fW));set('--rt-y',pc((ro[1]-rf[0][1])/fH));set('--rt-w',pc(ra.w/fW));set('--rt-h',pc(ra.h/fH))
  // The theme's own layout stays (its v2 rack box, padding and tile sizes); only its drawn surfaces give way to the renders.
  ;['data-materials','data-material-stone','data-jade-c','data-jade-board-layer','data-jade-rack-layer'].forEach(a=>root.removeAttribute(a))
  root.toggleAttribute('data-material-v2',!!(t&&t.v2));if(t&&t.variantC)root.dataset.jadeVariant='a'
  root.setAttribute('data-skin',sk.base)
  return true}
 async function paint(){
  queued=0
  const gen=++generation,root=document.documentElement,name=root.dataset.board;let t=MaterialThemes[name]
  const B=el('board'),R=el('rack');let skinned=false
  // A drop-in skin is the whole look of whichever theme is chosen (or of the one it names); it needs no WebGL.
  if(Materials.skinBase&&B.clientWidth){const cs=getComputedStyle(B),pad=parseFloat(cs.paddingLeft)||0,gap=parseFloat(cs.columnGap)||0
   skinned=await paintSkin(name,t,B,R,pad,gap,(B.clientWidth-2*pad-14*gap)/15,()=>gen===generation);if(skinned===true||gen!==generation)return}
  else clearSkin()
  if(!Materials.ok){root.removeAttribute('data-materials');root.setAttribute('data-material-engine','off');return}
  if(!t||!B.clientWidth){if(!t)root.removeAttribute('data-materials');return}
  const wanted=()=>gen===generation,cs=getComputedStyle(B),W=B.clientWidth,Hh=B.clientHeight
  const pad=parseFloat(cs.paddingLeft)||0,gap=parseFloat(cs.columnGap)||0,cell=(W-2*pad-14*gap)/15,k=kfor(W)
  Materials.setBonus(bonusMap())
  const geoB={grid:[pad,pad,cell+gap,cell],frame:[Math.max(4,W*.012),Math.max(3,pad*.62),Math.max(1.2,cell*.05),t.drop*Math.max(.6,cell*.025)],pocket:[t.depth*Math.max(.6,cell*.035),Math.max(.7,cell*t.chamfer),cell*.08,t.style||0]}
  const bonusKey=Array.from(bonusMap()).join('')
  // Labels are carved into this bake, so a slow GPU still gets full device resolution here (up to 2048 px); only the oversampling is dropped.
  // Jade comparison: A procedural (default), B the same board with David's Grok stone image, C the carved hybrid with that image.
  // Under a frame export the theme draws only its squares and tiles, so it keeps its plain form (no Jade B or C).
  if(t.v2&&t.variantC&&Materials.variant==='c'&&skinned!=='frame')t={...t,...t.variantC,variant:'c'}
  else if(t.v2&&t.variantC&&Materials.variant==='b'&&skinned!=='frame')t={...t,...t.variantB,variant:'b'}
  else if(t.variantC)t={...t,photo:null}
  root.toggleAttribute('data-jade-c',t.variant==='c')
  root.dataset.jadeVariant=t.variantC?(t.variant||'a'):''
  if(t.v2)return paint2(gen,name,t,B,R,W,Hh,pad,gap,cell,Materials.slow?Math.max(1,Math.min(devicePixelRatio||1,2048/W,3)):k,bonusKey,wanted)
  const jobs={board:Materials.bake(['b',name,W,Hh,k,pad,gap,bonusKey].join(':'),0,W,Hh,k,t,geoB,'image/jpeg',wanted)}
  const rw=R.clientWidth,rh=R.clientHeight
  if(rw&&rh)jobs.rack=Materials.bake(['r',name,rw,rh,k].join(':'),1,rw,rh,k,t,{frame:[Math.max(4,rh*.12),Math.max(2,rh*.06),Math.max(1.2,rh*.03),0],pocket:[Math.max(1,rh*.05),2,0,0],seed:5},'image/png',wanted)
  const ts=96,geoT={frame:[ts*.1,0,ts*.035,0],pocket:[ts*.012,ts*.075,0,0]}
  ;[['tile',0,2],['tile-1',1,2],['tile-2',2,2],['tile-blank',3,3]].forEach(([id,v,mode])=>{jobs[id]=Materials.bake(['t',name,v].join(':'),mode,ts,ts,2,t,{...geoT,seed:3+v*11},'image/png',wanted)})
  const names=Object.keys(jobs),urls=await Promise.all(names.map(n=>jobs[n].then(u=>u==='skip'?u:decoded(u))))
  if(!wanted())return
  // A job started by a superseded paint was skipped; bake it again for this one.
  if(urls.includes('skip'))return schedule()
  if(!urls[0]){root.removeAttribute('data-materials');return}
  const set=(node,prop,u)=>u?node.style.setProperty(prop,'url('+u+')'):node.style.removeProperty(prop)
  names.forEach((n,i)=>n==='board'?set(B,'--plate',urls[i]):n==='rack'?set(R,'--plate',urls[i]):set(root,'--'+n+'-face',urls[i]))
  root.removeAttribute('data-material-v2')
  B.style.setProperty('--cell',cell+'px')
  for(const [k2,v] of Object.entries(t.label))root.style.setProperty('--label-'+k2,v)
  root.style.setProperty('--tile-ink',t.ink);root.style.setProperty('--tile-edge-mat',t.edge)
  root.setAttribute('data-materials',name)
 }
 // v2 themes: carved labels on the board, a rack drawn from the front, and one
 // atlas holding an engraved face for every letter.
 const LABEL={1:'DL',2:'TL',3:'DW',4:'TW'}
 // The labels switch lives in the in-game Appearance panel and shows only while Jade C is on the board.
 function labelToggle(){
  const host=el('boardPreferences');if(!host||el('bonusLabels'))return
  const lab=document.createElement('label');lab.id='bonusLabelsRow'
  const box=document.createElement('input');box.type='checkbox';box.id='bonusLabels';box.checked=Materials.bonusLabels()
  box.onchange=()=>{try{localStorage.setItem('te-bonus-labels',box.checked?'1':'0')}catch{}schedule()}
  lab.append(box,' Show bonus labels on the squares');host.append(lab)
 }
 async function paint2(gen,name,t,B,R,W,Hh,pad,gap,cell,k,bonusKey,wanted){
  const root=document.documentElement,unit=cell/19,bm=bonusMap(),jn=t.joint||1
  const key=name+(t.variant?'-'+t.variant:'')
  const ph=t.photo&&Materials.usePhoto?await Materials.photo(t.photo):null
  const ip=t.inlayPhoto&&Materials.usePhoto?await Materials.photo(t.inlayPhoto):null,pk=(ph?'p':'n')+(ip?'i':'')
  if(!wanted())return
  const geoB={unit,grid:[pad,pad,cell+gap,cell],frame:[Math.max(3,W*.008),pad*.9,Math.max(1.4,unit*1.5),unit*.45],
   pocket:[Math.max(.4,unit*.28)*jn,Math.max(.5,unit*.36)*jn,cell*.03,Math.max(.25,unit*.12)*jn],engrave:Math.max(.5,unit*.45)}
  // C tells the bonus squares apart by stone and carving alone; printed labels are an option (Appearance settings, or ?labels=1).
  const showLabels=t.variant!=='c'||Materials.bonusLabels()
  labelToggle()
  const labels=cx=>{
   if(!showLabels)return
   cx.font='700 '+(cell*(t.inlaySet===3?(cell<34?.42:.35):(cell<34?.5:.43)))+'px '+t.font;try{cx.letterSpacing=(cell*.02)+'px'}catch{}
   for(let r=0;r<15;r++)for(let c=0;c<15;c++){const b=bm[(14-r)*15+c];if(LABEL[b])cx.fillText(LABEL[b],pad+c*(cell+gap)+cell*.515,pad+r*(cell+gap)+cell*.655)}
  }
  const jobs={board:Materials.bake(['b2',pk+(showLabels?'L':''),key,W,Hh,k,pad,gap,bonusKey].join(':'),0,W,Hh,k,t,geoB,t.variant==='c'?'image/webp':'image/jpeg',wanted,labels)}
  // The rack body starts just below the tile tops (the CSS insets ::before by the same 3%); the backrest crest sits 30% down it,
  // so tile tops stand clear of the backrest while the carved end blocks rise to the tile tops.
  const rw=R.clientWidth,rh=Math.round(R.clientHeight*.97),rcs=getComputedStyle(R),rpad=parseFloat(rcs.paddingLeft)||0,lip=Math.round(rh*.235)
  // Experiment C raises the backrest above the tile tops (rise, in px) so a carved band shows over the tiles.
  const rise=t.rackRise?Math.round(rh*t.rackRise):0,rh2=rh+rise,rtop=rise-Math.round(R.clientHeight*.03)
  if(rw&&rh)jobs.rack=Materials.bake(['r3',key,rw,rh2,k,rpad].join(':'),1,rw,rh2,k,t,{unit:rh/30,frame:[rise?Math.round(rh2*.04):Math.round(rh*.3),rtop,Math.max(2,rh*.06),0],rack:[lip,Math.max(1.5,rh*.05),Math.max(8,rpad*.92),t.rackOrn],seed:5},'image/png',wanted)
  const ap=t.apron?Math.max(5,Math.round(W*t.apron)):0
  if(ap)jobs.apron=Materials.bake(['ap',key,W,ap,k].join(':'),3,W,ap,k,t,{unit,frame:[0,0,Math.max(1.4,unit*1.5),0],seed:9},'image/png',wanted)
  const ts=96,tk=Materials.slow?1.5:2,vals=(typeof state!=='undefined'&&state?.values)||{}
  let faceProbe=null
  const faces=cx=>{
   for(let i=0;i<53;i++){
    const x=(i%9)*ts,y=Math.floor(i/9)*ts,blank=i>25,ch=i<52?String.fromCharCode(65+i%26):''
    if(!ch)continue
    const v=blank?null:vals[ch]??vals[ch.toLowerCase()]
    // The value sits in the lower-left corner, clear of tails that sweep right (Q, R, K). Each letter is drawn on its own
    // and its ink is tested against the value's corner, so the check follows the real glyph, not its box: a letter whose ink
    // comes within a small gap of the value moves right a little, then shrinks, until it stands clear.
    const gap=Math.ceil(ts*.03),edge=ts*.095,vb=ts*.9;let vr=0,vt=ts
    if(v!=null){cx.font='700 '+(ts*(v>9?.21:.27))+'px '+t.font;const s=String(v),m=cx.measureText(s),dw=m.width
     cx.fillText(s,x+edge+dw/2,y+vb);vr=Math.ceil(edge+dw+gap);vt=Math.floor(vb-(m.actualBoundingBoxAscent||ts*.21)-gap)}
    let fs=ts*.64,c=ts*.5;const base=ts*.645,font=()=>(blank?'italic 600 ':'700 ')+fs+'px '+t.font
    if(vr>0){
     const sc=faceProbe||(faceProbe=document.createElement('canvas'));sc.width=sc.height=ts
     const px=sc.getContext('2d',{willReadFrequently:true});px.textAlign='center';px.textBaseline='alphabetic'
     const hits=()=>{px.clearRect(0,0,ts,ts);px.font=font();px.fillStyle='#fff';px.fillText(ch,c,base)
      const d=px.getImageData(0,vt,vr,ts-vt).data;for(let q=3;q<d.length;q+=4)if(d[q]>24)return true;return false}
     const right=()=>{px.font=font();const m=px.measureText(ch);return c+(m.actualBoundingBoxRight??m.width/2)}
     for(let k=0;k<14&&hits();k++){if(c<ts*.57&&right()<ts*.9)c+=ts*.01;else fs*=.97}
    }
    cx.font=font();cx.fillText(ch,x+c,y+base)
   }
  }
  jobs.atlas=Materials.bake(['a4',key,tk,JSON.stringify(vals)].join(':'),2,ts*9,ts*6,tk,t,{unit:ts/19,frame:[0,0,ts*.035,0],atlas:[9,6,ts,ts*.075],engrave:ts*(t.variant==='c'?.034:.022),seed:3},'image/png',wanted,faces)
  const names=Object.keys(jobs),urls=await Promise.all(names.map(n=>jobs[n].then(u=>u==='skip'?u:decoded(u))))
  if(!wanted())return
  if(urls.includes('skip'))return schedule()
  // A failed bake leaves the plain theme styles in charge, so play continues.
  if(urls.some(u=>!u)){root.removeAttribute('data-materials');root.removeAttribute('data-material-v2');return}
  // Rendered layers for C: the frame and the rack can come from offline renders (the Rendering Lab's), while the squares,
  // inlays, labels and tiles stay drawn here. Each layer gives, as fractions of its image, the rectangle that must land on
  // the playing field (board) or on the tile row (rack); the image is scaled and placed so that rectangle matches exactly,
  // and whatever lies outside it (a wider frame, a taller backrest) overhangs the box without moving any hit area.
  const L=t.variant==='c'?((await Materials.layersFor())||t.layers||null):null
  const lb=L&&L.board?await Materials.photo(L.board.src):null,lr=L&&L.rack?await Materials.photo(L.rack.src):null
  if(!wanted())return
  const px=v=>(Math.round(v*100)/100)+'px',place=(node,pre,src,img,r,fit)=>{
   const cs=getComputedStyle(node),pl=parseFloat(cs.paddingLeft)||0,pt=parseFloat(cs.paddingTop)||0
   const cw=node.clientWidth-pl-(parseFloat(cs.paddingRight)||0),ch=node.clientHeight-pt-(parseFloat(cs.paddingBottom)||0)
   // fit 'width' keeps the image's proportions (scaled to the row's width, centred on the row); otherwise the rectangle fits exactly.
   const iw=cw/(r[2]-r[0]),ih=fit==='width'?iw*img.naturalHeight/img.naturalWidth:ch/(r[3]-r[1])
   const y=fit==='width'?pt+ch/2-(r[1]+r[3])/2*ih:pt-r[1]*ih
   node.style.setProperty(pre,'url("'+src+'")')
   ;[['x',pl-r[0]*iw],['y',y],['w',iw],['h',ih]].forEach(([k2,v])=>node.style.setProperty(pre+'-'+k2,px(v)))
   return ih}
  const unplace=(node,pre)=>['','-x','-y','-w','-h','-ledge'].forEach(s2=>node.style.removeProperty(pre+s2))
  if(lb){place(B,'--layer',L.board.src,lb,L.board.field,L.board.fit) // room below for whatever of the render hangs under the board (its front thickness)
   const st=B.style,below=parseFloat(st.getPropertyValue('--layer-y'))+parseFloat(st.getPropertyValue('--layer-h'))-B.offsetHeight;st.setProperty('--layer-below',px(Math.max(0,below)))}
  else{unplace(B,'--layer');B.style.removeProperty('--layer-below')}
  const lf=lr&&L.rack.front?await Materials.photo(L.rack.front):null
  if(lr){const ih=place(R,'--rack-layer',L.rack.src,lr,L.rack.row,L.rack.fit);R.style.setProperty('--rack-layer-ledge',px((L.rack.ledge??1)*ih))
   // a separate front (ledge) render goes over the tiles whole; otherwise the lower part of the one image does
   if(lf){R.style.setProperty('--rack-front','url("'+L.rack.front+'")');R.style.setProperty('--rack-layer-ledge','0px')}else R.style.removeProperty('--rack-front')}
  else{unplace(R,'--rack-layer');R.style.removeProperty('--rack-front')}
  root.toggleAttribute('data-jade-board-layer',!!lb);root.toggleAttribute('data-jade-rack-layer',!!lr)
  const set=(node,prop,u)=>node.style.setProperty(prop,'url('+u+')')
  set(B,'--plate',urls[0]);if(jobs.rack)set(R,'--plate',urls[names.indexOf('rack')]);set(root,'--tile-atlas',urls[names.indexOf('atlas')])
  B.style.setProperty('--cell',cell+'px');B.style.setProperty('--frame-band',(pad*.9)+'px');R.style.setProperty('--ledge',lip+'px');R.style.setProperty('--rack-rise',rise+'px')
  if(ap){set(B,'--apron',urls[names.indexOf('apron')]);B.style.setProperty('--apron-h',ap+'px')}else{B.style.removeProperty('--apron');B.style.removeProperty('--apron-h')}
  for(const [k2,v] of Object.entries(t.label))root.style.setProperty('--label-'+k2,v)
  root.style.setProperty('--tile-ink',t.ink);root.style.setProperty('--tile-edge-mat',t.edge)
  root.setAttribute('data-material-v2','');root.setAttribute('data-material-stone',ph?'image':'procedural');root.setAttribute('data-materials',name)
  dock(t,B,R,ap)
 }
 // C seats the rack against the board's front edge, as one carved object: the gap between the bottom of the board's apron
 // and the top of the rack's backrest is measured and taken up by the rack's top margin. Only the position moves;
 // the rack, its tiles and every hit area keep their size.
 function dock(t,B,R,ap){
  if(t.variant!=='c'){R.style.removeProperty('--dock');return}
  const old=parseFloat(R.style.getPropertyValue('--dock'))||0,b=B.getBoundingClientRect(),r=R.getBoundingClientRect()
  const rise=parseFloat(R.style.getPropertyValue('--rack-rise'))||0
  const under=r.left<b.right&&r.right>b.left&&r.top>b.top+b.height*.5
  const gap=(r.top+r.height*.03-rise)-(b.bottom+(ap||0))
  if(!under||Math.abs(gap)>120){R.style.removeProperty('--dock');return}
  const want=Math.round(old-gap-1)
  if(Math.abs(want-old)>=1)R.style.setProperty('--dock',want+'px')
 }
 // Coalesce hover previews and resize bursts into one bake.
 function schedule(){clearTimeout(queued);queued=setTimeout(paint,90)}
 if(typeof MutationObserver==='function')new MutationObserver(schedule).observe(document.documentElement,{attributes:true,attributeFilter:['data-board']})
 if(typeof ResizeObserver==='function'){const ro=new ResizeObserver(schedule);ro.observe(el('board'));ro.observe(el('rack'))}
 Materials.onlost=schedule
 return {paint,schedule}
})()
// Position of a tile's engraved face in the atlas: A to Z, then assigned blanks, then the unassigned blank.
function tileFace(b,c){
 if(!c||!b?.style?.setProperty)return
 const n=c==='?'?52:c.toUpperCase().charCodeAt(0)-65+(face(c)==='?'?26:0)
 if(n<0||n>52)return
 b.style.setProperty('--fx',n%9);b.style.setProperty('--fy',Math.floor(n/9))
}
