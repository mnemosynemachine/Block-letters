precision highp float;
// Tile & Error material shader. One program bakes three kinds of image:
//   mode 0  board plate, seen from above
//   mode 1  rack, seen from the front (backrest, groove, lower ledge, ends)
//   mode 2  tile atlas, one engraved face per letter
// All procedural detail is defined in millimetres (uUnit = CSS px per mm, a
// board square being 19 mm) so grain, veins and fibres keep a real-world scale
// on every screen.
uniform vec2 uRes;       // bake size, CSS px
uniform float uK;        // device px per CSS px
uniform float uUnit;     // CSS px per millimetre
uniform int uMode;
uniform vec4 uGrid;      // x0, y0, pitch, cell
uniform vec4 uFrame;     // outer radius, frame width, frame height, field drop
uniform vec4 uPocket;    // depth, chamfer, cell radius, inset
uniform vec4 uStyle;     // grid construction, inlay set, frame ornament, rack ends
uniform int uMat;        // field material
uniform int uFrameMat;   // frame and rack material
uniform vec3 uA,uB,uC;   // field palette
uniform vec3 uF1,uF2;    // frame palette
uniform vec3 uM;         // metal accent
uniform vec3 uDL,uTL,uDW,uTW;
uniform vec4 uInlay;     // metal flag per inlay
uniform vec3 uL0,uL1,uL2,uL3; // engraved label fill per inlay
uniform vec4 uLabMetal;  // gilded label flag per inlay
uniform vec4 uSurf;      // roughness, clear coat, scale, seed
uniform vec4 uFrameSurf; // roughness, metal, grid metal, inlay roughness
uniform vec3 uTile;
uniform vec4 uTileSurf;  // roughness, variation, clear coat, translucency
uniform vec3 uInk;
uniform vec4 uInkSurf;   // metal, roughness, engraving depth, tile material
uniform vec4 uAtlas;     // columns, rows, tile size, bevel
uniform vec4 uRack;      // ledge height, top roundover, end width, ornament
uniform sampler2D uBonus;
uniform sampler2D uText;
uniform sampler2D uPhoto;
uniform sampler2D uInlayPhoto; // optional 2x2 atlas of inlay stones: DL turquoise, TL black stone / DW mother-of-pearl, spare  // optional photographic or generated stone texture
uniform vec4 uPhotoSurf;   // enabled, millimetres covered by one repeat, blend with the procedural stone, unused
uniform vec2 uLight;
uniform float uPersp;   // C: inset of the far corners of the board frame or rack, CSS px (0 = flat)
varying vec2 vUv;

// ---- noise -----------------------------------------------------------------
float h12(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
vec2 h22(vec2 p){return vec2(h12(p),h12(p+19.19));}
float vnoise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*f*(f*(f*6.-15.)+10.);
 return mix(mix(h12(i),h12(i+vec2(1,0)),u.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),u.x),u.y);}
float fbm(vec2 p){float a=.5,s=0.;mat2 r=mat2(.8,.6,-.6,.8);for(int i=0;i<5;i++){s+=a*vnoise(p);p=r*p*2.03+11.7;a*=.5;}return s;}
float fbm3(vec2 p){float a=.5,s=0.;mat2 r=mat2(.8,.6,-.6,.8);for(int i=0;i<3;i++){s+=a*vnoise(p);p=r*p*2.03+5.3;a*=.5;}return s;}
float sdBox(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float segD(vec2 p,vec2 a,vec2 b){vec2 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.);return length(pa-ba*h);}
// Carved motifs for C's bonus stones, as distance to the cut line in millimetres; q is measured from the square's centre and
// r is the stone's half width. TL: a square spiral; DW: a diamond in a diamond; TW: a stepped cross round a small square.
float motifD(float b,vec2 q,float r){
 float s=r/7.8;q/=s;float d=99.;
 if(b<2.5){
  d=min(segD(q,vec2(-5.6,-5.6),vec2(5.6,-5.6)),segD(q,vec2(5.6,-5.6),vec2(5.6,5.6)));
  d=min(d,min(segD(q,vec2(5.6,5.6),vec2(-5.6,5.6)),segD(q,vec2(-5.6,5.6),vec2(-5.6,-2.8))));
  d=min(d,min(segD(q,vec2(-5.6,-2.8),vec2(2.8,-2.8)),segD(q,vec2(2.8,-2.8),vec2(2.8,2.8))));
  d=min(d,min(segD(q,vec2(2.8,2.8),vec2(-2.8,2.8)),segD(q,vec2(-2.8,2.8),vec2(-2.8,0.))));
  d=min(d,segD(q,vec2(-2.8,0.),vec2(0.,0.)));}
 else if(b<3.5){vec2 t=mat2(.7071,-.7071,.7071,.7071)*q;d=min(abs(sdBox(t,vec2(4.4),0.)),abs(sdBox(t,vec2(1.9),0.)));}
 else{float c=min(min(sdBox(q,vec2(5.4,1.9),0.),sdBox(q,vec2(1.9,5.4),0.)),sdBox(q,vec2(3.6),0.));d=min(abs(c),abs(sdBox(q,vec2(1.),0.)));}
 return d*s;}
float motifCut(float b,vec2 q,float r){return 1.-smoothstep(.22,.46,motifD(b,q,r));}
float star(vec2 p,float r){
 const vec2 k1=vec2(.809016994,-.587785252);const vec2 k2=vec2(-.809016994,-.587785252);
 p.x=abs(p.x);p-=2.*max(dot(k1,p),0.)*k1;p-=2.*max(dot(k2,p),0.)*k2;p.x=abs(p.x);p.y-=r;
 vec2 ba=.38*vec2(.587785252,.809016994)-vec2(0,1);float h=clamp(dot(p,ba)/dot(ba,ba),0.,r);
 return length(p-ba*h)*sign(p.y*ba.x-p.x*ba.y);}
// Distance to Voronoi borders plus a hash that identifies the border, so each
// fracture can have its own presence and thickness.
vec2 vedge(vec2 p){
 vec2 n=floor(p),f=fract(p);vec2 mg,mr;float md=8.;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=vec2(i,j),o=h22(n+g),r=g+o-f;float d=dot(r,r);if(d<md){md=d;mr=r;mg=g;}}
 md=8.;vec2 ng=mg;
 for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){vec2 g=mg+vec2(i,j),o=h22(n+g),r=g+o-f;
  if(dot(mr-r,mr-r)>1e-5){float d=dot(.5*(mr+r),normalize(r-mr));if(d<md){md=d;ng=g;}}}
 vec2 a=n+mg,b=n+ng;
 return vec2(md,h12(a+b+a*b*.013));}
vec3 irid(float t){return .5+.5*cos(6.2832*(t+vec3(0.,.33,.67)));}

// ---- text mask ---------------------------------------------------------------
float txt(vec2 p){return texture2D(uText,p/uRes).r;}
float txtSoft(vec2 p,float r){return (txt(p)*2.+txt(p+vec2(r,0.))+txt(p-vec2(r,0.))+txt(p+vec2(0.,r))+txt(p-vec2(0.,r)))/6.;}

// ---- board geometry ---------------------------------------------------------
float cellD(vec2 p,out vec2 id){
 vec2 q=(p-uGrid.xy+(uGrid.z-uGrid.w)*.5)/uGrid.z;id=clamp(floor(q),0.,14.);
 vec2 c=uGrid.xy+id*uGrid.z+uGrid.w*.5;
 float jig=uStyle.x>2.5?(h12(id+3.)-.5)*uUnit*.5:0.; // mosaic pieces are cut by hand
 return sdBox(p-c,vec2(uGrid.w*.5-uPocket.w-jig),uPocket.z);}
float bonusAt(vec2 id){return texture2D(uBonus,(id+.5)/15.).r*255.;}
float round1(float d,float w){float t=clamp(d/w,0.,1.);return sqrt(1.-(1.-t)*(1.-t));}
// Height across the frame, from the outer edge (d=0) to the field (d=w).
float frameProfile(float d,float w,float h){
 int o=int(uStyle.z+.5);
 if(o==1||o==2){ // cabinet moulding: roundover, flat, bead, cove down to the field
  float a=h*round1(d,w*.16);
  float bead=h*.22*exp(-pow((d-w*.78)/(w*.045),2.));
  float cove=smoothstep(w*.86,w,d);
  return a+bead-(h+uFrame.w)*cove*cove;}
 if(o>=3){ // stone: chamfer, table, step down
  float a=h*clamp(d/(w*.12),0.,1.);
  float st=smoothstep(w*.88,w,d);
  return a-(h+uFrame.w)*st;}
 float a=h*round1(d,w*.3);
 return a-(h+uFrame.w)*smoothstep(w*.82,w,d);}
// Stepped fret relief (a running geometric key) carved into a band; u runs along
// the band in units of one repeat, v across it from 0 to 1.
float fret(vec2 uv){ // stepped triangles, three courses high
 float c=floor(fract(uv.x)*4.),r=floor(clamp(uv.y,0.,.999)*3.);
 float bits=r<1.?4.:r<2.?6.:7.;
 return mod(floor(bits/pow(2.,c)),2.);}
// Raised part of the fret band that runs round the frame, mirrored about the
// middle of each rail so the four sides meet the corner blocks the same way.
float fretMask(vec2 p,float dIn){
 vec2 hs=uRes*.5,rel=p-hs;float t=dIn/uFrame.y;
 if(t<.26||t>.74)return 0.;
 bool horiz=abs(rel.x)-hs.x<abs(rel.y)-hs.y;
 float along=horiz?rel.x:rel.y,len=horiz?uRes.x:uRes.y;
 if(abs(along)>len*.5-uFrame.y*1.02)return 0.;
 float inner=len*.5-uFrame.y*1.02;float rep=inner/max(1.,floor(inner/(uFrame.y*.64)));
 return fret(vec2(abs(along)/rep+.125,(t-.26)/.48));}
// Scrolling cloud band: linked spirals drawn as gold wire.
float cloudWire(vec2 uv,float w){
 float u=fract(uv.x)-.5,v=uv.y-.5;
 float r=length(vec2(u,v*.9)),a=atan(v,u);
 float sp=abs(fract(r*3.2-a/6.2832+.5)-.5)/3.2;
 float inside=step(r,.36);
 float link=abs(v+.28*sin(uv.x*6.2832))*step(.3,r);
 return max(inside*smoothstep(w,w*.4,sp),smoothstep(w*1.2,w*.5,link)*.9);}
float blossom(vec2 p,float r){ // five petals and a centre
 float a=atan(p.y,p.x),l=length(p);
 float pet=l-r*(.62+.38*abs(cos(a*2.5)));
 return pet;}

// Mesoamerican inlays are set inside each square, leaving a polished jade margin around them.
float inlayInset(){return uStyle.y>2.5&&uStyle.y<3.5?uUnit*1.7:uPocket.y*.6;}
// ---- rack geometry -------------------------------------------------------------
// The rack is drawn in front elevation, seen slightly from above. From the top:
// a backrest leaning away with a rounded crest, the groove the tiles stand in,
// a lower ledge (lit top face, carved front), and a proud plinth on the table.
// Each end is a stepped block, taller than the backrest, carrying an inset panel.
// uFrame.x is the y of the backrest crest, uFrame.z the relief unit.
float rackEnd(vec2 q){ // inside distance of the stepped end block; q.x from the outer end
 float ew=uRack.z,yo=uRes.y*.035,ys=uFrame.x*.5;
 float a=-sdBox(q-vec2(ew*.3,(yo+uRes.y)*.5),vec2(ew*.3,(uRes.y-yo)*.5),ew*.08);
 float b=-sdBox(q-vec2(ew*.5,(ys+uRes.y)*.5),vec2(ew*.5,(uRes.y-ys)*.5),ew*.06);
 return max(a,b);}
float rackSil(vec2 p){ // inside distance of the whole rack outline
 vec2 q=vec2(min(p.x,uRes.x-p.x),p.y);
 float body=-sdBox(p-vec2(uRes.x*.5,(uFrame.x+uRes.y)*.5),vec2(uRes.x*.5-uRack.z*.5,(uRes.y-uFrame.x)*.5),uRack.y*.6);
 return max(body,rackEnd(q));}
vec4 rackRows(){float lip=uRack.x;return vec4(uRes.y-lip,uRes.y-lip*.26,lip,lip*.26);} // ledge top, plinth top, ledge, plinth
float rackPanel(vec2 q){ // inside distance of the inset panel on an end block
 float ew=uRack.z;vec4 r=rackRows();float y0=uFrame.x*.5+ew*.32,y1=r.y-ew*.16;
 return -sdBox(q-vec2(ew*.5,(y0+y1)*.5),vec2(ew*.3,(y1-y0)*.5),ew*.04);}
float rackKey(vec2 p);
float rackH(vec2 p){
 float y=p.y,hz=uFrame.z,bt=uFrame.x;vec4 r=rackRows();float yl=r.x,yb=r.y,lip=r.z;
 vec2 q=vec2(min(p.x,uRes.x-p.x),y);
 float h;
 if(y<yl){ // backrest: rounded crest, a face leaning back, the groove at its foot
  float tb=clamp((y-bt)/max(1.,yl-bt),0.,1.);
  h=hz*(.35+1.2*round1(y-bt,uRack.y*1.8)+.6*tb);
  h-=hz*.22*(1.-smoothstep(0.,max(.5,uUnit*.3),abs(y-bt-uRack.y*3.2)));
  h-=hz*1.25*smoothstep(yl-lip*.55,yl-lip*.05,y);
  float kb=rackKey(p);if(kb>=0.)h-=hz*.55*(1.-kb);}
 else if(y<yb){ // ledge: lit top face, carved front, small arris at the foot
  float lt=y-yl,fh=yb-yl;
  h=hz*(.7+1.9*round1(lt,lip*.22))-hz*.35*smoothstep(fh*.8,fh,lt);
  float v=(lt-fh*.32)/(fh*.58);
  if((uRack.w>2.5&&uRack.w<3.5||uRack.w>5.5)&&v>0.&&v<1.&&q.x>uRack.z*1.25){
   float w=uRes.x*.5-uRack.z*1.25;float rep=w/max(1.,floor(w/(lip*.85)));
   h-=hz*.42*(1.-fret(vec2(abs(p.x-uRes.x*.5)/rep+.125,v)));}}
 else{ // plinth, a little proud of the ledge so it reads as the base
  h=hz*(2.15+.75*round1(y-yb,r.w*.55));}
 float de=rackEnd(q);
 if(de>0.){ // end block stands in front of everything
  float eh=hz*3.4*round1(de,uRack.z*.16);
  float pd=rackPanel(q);
  eh-=hz*.7*smoothstep(-.5,.5,pd)-hz*.35*smoothstep(-.5,.5,pd-uRack.z*.07)*(1.-smoothstep(-.5,.5,pd-uRack.z*.11));
  h=max(h,eh);}
 return h;}

// ---- Jade C: bold carved frame and a front sidewall --------------------------
// One meander key per module: a baseline on the outer side and a squared spiral hooked onto it.
// u runs along the band (0..1 per module), v across it from the outer edge; returns distance in band heights.
float sdSeg(vec2 p,vec2 a,vec2 b){vec2 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.);return length(pa-ba*h);}
float keyD(vec2 q){
 float d=sdSeg(q,vec2(-.01,.12),vec2(1.01,.12));
 d=min(d,sdSeg(q,vec2(.12,.12),vec2(.12,.88)));
 d=min(d,sdSeg(q,vec2(.12,.88),vec2(.88,.88)));
 d=min(d,sdSeg(q,vec2(.88,.88),vec2(.88,.36)));
 d=min(d,sdSeg(q,vec2(.88,.36),vec2(.38,.36)));
 d=min(d,sdSeg(q,vec2(.38,.36),vec2(.38,.64)));
 d=min(d,sdSeg(q,vec2(.38,.64),vec2(.62,.64)));
 return d;}
// Tall Jade C rack: a meander band on the backrest above the tile tops (uFrame.y). Returns -1 outside the band, else 1 on the key, 0 on the sunk ground.
float rackKey(vec2 p){
 if(uRack.w<5.5)return -1.;
 float b0=uFrame.x+uRack.y*2.6,b1=uFrame.y-uUnit*.8;
 float x0=uRack.z*1.15,w=uRes.x-2.*x0;
 if(b1<b0+2.||p.y<b0||p.y>b1||p.x<x0||p.x>uRes.x-x0)return -1.;
 float bh=b1-b0,v=(p.y-b0)/bh,n=max(1.,floor(w/bh+.5)),u=(p.x-x0)/(w/n);
 float ridge=smoothstep(.095,.05,keyD(vec2(fract(u),1.-v)));
 float ground=smoothstep(0.,.07,v)*(1.-smoothstep(.93,1.,v));
 return 1.-ground*(1.-ridge);}
bool jadeC(){return uStyle.z>5.5&&uStyle.z<6.5;}
// Position in the frame: x = rail coordinate in module units, y = across the band (0..1), z = inside a corner block (signed distance, CSS px), w = band mask.
vec4 jadeFrameUV(vec2 p,float dIn){
 float w=uFrame.y;vec2 c2=vec2(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y));
 float blk=-sdBox(c2-vec2(w*.5),vec2(w*.5),w*.07);
 vec2 hs=uRes*.5,rel=p-hs;bool horiz=abs(rel.x)-hs.x<abs(rel.y)-hs.y;
 float t=dIn/w,b0=.09,b1=.86,bh=w*(b1-b0); // the key band uses most of the frame, so it reads at the standard frame width
 float len=horiz?uRes.x:uRes.y,along=(horiz?p.x:p.y)-w;float inner=len-2.*w;
 float n=max(1.,floor(inner/bh+.5)),rep=inner/n;
 // rails run clockwise so the key turns the same way on every side
 bool flip=horiz?rel.y>0.:rel.x<0.;if(flip)along=inner-along;
 return vec4(along/rep,(t-b0)/(b1-b0),blk,step(b0,t)*step(t,b1)*step(0.,along)*step(along,inner));}
float jadeFrameH(vec2 p,float dIn){
 float w=uFrame.y,hz=uFrame.z;
 float h=hz*round1(dIn,w*.1)-(hz+uFrame.w)*smoothstep(w*.9,w,dIn);
 vec4 f=jadeFrameUV(p,dIn);
 if(f.w>.5){ // sunk ground with the key standing proud in it
  float ground=smoothstep(0.,.06,f.y)*(1.-smoothstep(.94,1.,f.y));
  float d=keyD(vec2(fract(f.x),f.y));float sw=.085;
  float ridge=smoothstep(sw,sw*.25,d);
  h-=hz*.75*ground*(1.-ridge);}
 if(f.z>0.){ // raised corner block with a carved border and a roundel
  float w2=uFrame.y;
  h=max(h,hz*1.7*round1(f.z,w2*.09));
  vec2 c2=vec2(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y))-w2*.5;
  float brd=abs(f.z-w2*.14);h-=hz*.35*smoothstep(w2*.035,w2*.01,brd)*step(0.,f.z);
  float r=length(c2);
  h+=hz*.25*smoothstep(w2*.03,0.,abs(r-w2*.29)); // ring
  h-=hz*.2*smoothstep(w2*.23,w2*.21,r);} // the shell disc sits a little below the ring
 return h;}
// Front sidewall, drawn as its own strip under the board (orthographic oblique view): rounded top arris, flat face, small foot.
float apronH(vec2 p){
 float A=uRes.y,hz=uFrame.z;
 float h=hz*min(round1(p.y,A*.3),round1(A-p.y,A*.18));
 h*=round1(min(p.x,uRes.x-p.x),A*.35);
 h-=hz*.25*exp(-pow((p.y-A*.56)/max(.6,uUnit*.3),2.));
 return h;}
float H(vec2 p){
 vec2 hs=uRes*.5;
 if(uMode==2){ // one tile per atlas cell
  float s=uAtlas.z;vec2 l=mod(p,s)-s*.5;
  float dIn=-sdBox(l,vec2(s*.5),s*.1);
  float h=uFrame.z*round1(dIn,uAtlas.w);
  float e=txtSoft(p,.8/uK+.35);
  return h-uInkSurf.z*smoothstep(.5,.85,e);}
 if(uMode==1)return rackH(p);
 if(uMode==3)return apronH(p);
 float dIn=-sdBox(p-hs,hs,uFrame.x);
 if(dIn<uFrame.y){
  if(jadeC())return jadeFrameH(p,dIn);
  float h=frameProfile(dIn,uFrame.y,uFrame.z);
  if(uStyle.z>3.5&&uStyle.z<4.5){float t=dIn/uFrame.y;
   float ch=smoothstep(.2,.24,t)*(1.-smoothstep(.76,.8,t));
   h-=uFrame.z*.5*ch*(1.-fretMask(p,dIn));}
  return h;}
 float h=-uFrame.w;
 vec2 id;float dc=cellD(p,id);
 int g=int(uStyle.x+.5);
 if(g==0){h-=uPocket.x*clamp(-dc/uPocket.y,0.,1.);}
 else if(g==1){float b=bonusAt(id);if(b>.5)h-=uPocket.x*.5*clamp(-dc/uPocket.y,0.,1.);}
 else if(g==2){h-=uPocket.x*clamp(-dc/uPocket.y,0.,1.);}
 else{h-=uPocket.x*(1.-clamp(-dc/uPocket.y,0.,1.));}
 if(dc<0.&&bonusAt(id)>.5){float e=txtSoft(p,.8/uK+.3);h-=uInkSurf.z*.8*smoothstep(.5,.85,e);
  if(uStyle.y>2.5&&uStyle.y<3.5){float w=-dc-inlayInset();
   // C: each stone sits in a pocket carved into the jade, with a sloped wall 1 mm wide down to a floor 0.75 mm deep.
   if(jadeC()){h-=uUnit*.75*smoothstep(-uUnit,uUnit*.12,w);
    float bb=bonusAt(id);vec2 c0=uGrid.xy+id*uGrid.z+uGrid.w*.5;
    if(bb>4.5)h-=uUnit*.4*(1.-smoothstep(-.6,.6,star((p-c0)*vec2(1,-1),uGrid.w*.3)));
    else if(bb>1.5&&w>0.)h-=uUnit*.35*motifCut(bb,(p-c0)*vec2(1,-1)/uUnit,uGrid.w*.5/uUnit-1.7);}
   else h-=uUnit*.32*smoothstep(-.35,.35,w);}}
 return h;}

// ---- materials --------------------------------------------------------------
// Wood in millimetres: a along the grain, c across it.
vec3 wood(vec2 mm,float seed,vec3 A,vec3 B,float oak,out float bump){
 float a=mm.x,c=mm.y;
 float slow=fbm(vec2(a*.004,c*.03)+seed);
 float cath=fbm(vec2(a*.012,c*.05)+seed*1.7);
 float g=c*mix(.42,.62,oak)+slow*mix(9.,3.,oak)+cath*mix(5.,1.2,oak);
 float ring=fract(g);
 float late=smoothstep(.0,.45,ring)*(1.-smoothstep(.8,1.,ring));
 float fibre=vnoise(vec2(a*.06,c*3.2)+seed)*.6+vnoise(vec2(a*.02,c*7.))*.4;
 float pore=smoothstep(.66,.9,vnoise(vec2(a*.22,c*4.5)+seed*3.))*(.35+.65*(1.-late));
 float board=fbm3(vec2(a*.002,c*.008)+seed*5.);
 vec3 col=mix(A,B,late*.7+fibre*.22+slow*.25);
 col*=.9+.22*board;
 col*=1.-pore*mix(.42,.3,oak);
 // medullary rays: pale lens-shaped flecks lying across quarter-sawn oak
 float ray=smoothstep(.74,.9,vnoise(vec2(a*.09+c*.25,c*.55)+seed*2.))*smoothstep(.35,.6,fbm3(vec2(a*.01,c*.02)+seed));
 col=mix(col,A*1.22+.03,ray*oak*.55);
 bump=-pore*.5+late*.12+ray*oak*.1;
 return col;}
// Nero Marquina and Calacatta share the fracture model; the palette decides which.
float fractures(vec2 mm,float seed,out float patch){
 const mat2 R=mat2(.819,.574,-.574,.819); // dominant direction of the seams
 vec2 q=R*mm;
 vec2 w=vec2(fbm3(q*.012+seed),fbm3(q*.012+seed+7.))-.5;
 vec2 e1=vedge((q+w*26.)*vec2(.0075,.016)+seed);
 float keep1=step(.62,e1.y);
 float wide=mix(.5,2.8,pow(fract(e1.y*7.31),2.))*(.45+1.1*fbm3(q*.03+seed*2.));
 float d1=e1.x/.0105; // back to millimetres, roughly
 float ragged=(vnoise(mm*1.7)-.5)*.5;
 float v1=keep1*(1.-smoothstep(wide*.35,wide,d1+ragged));
 patch=keep1*smoothstep(.72,.9,fbm3(q*.02+seed*4.))*(1.-smoothstep(wide*1.5,wide*5.,d1+ragged*3.))*(.45+.55*vnoise(mm*.9));
 vec2 e2=vedge((q+w*14.)*vec2(.019,.036)+seed*3.);
 float keep2=step(.7,e2.y);
 float v2=keep2*(1.-smoothstep(.08,.34,e2.x/.026+ragged*.3))*(.4+.6*fract(e2.y*5.7));
 vec2 e3=vedge((mm+w*6.)*vec2(.07,.09)+seed*5.);
 float v3=step(.86,e3.y)*(1.-smoothstep(.03,.14,e3.x/.08))*.35;
 float fleck=smoothstep(.93,.97,vnoise(mm*.55+seed))*smoothstep(.6,.8,vnoise(mm*.08+seed*2.))*.6;
 return clamp(v1+v2*.8+v3+fleck,0.,1.);}
vec3 marble(vec2 mm,float seed,out float vein){
 float patch;vein=fractures(mm,seed,patch);
 float cloud=fbm(mm*.006+seed*2.)-.5;
 float lum=dot(uA,vec3(.3,.6,.1));
 vec3 base=uA*(1.+cloud*mix(.9,.1,lum))+uC*smoothstep(.55,.85,fbm3(mm*.02+seed))*mix(.05,.5,lum)*.2;
 vec3 c=mix(base,uB,clamp(vein+patch*.8,0.,1.));
 return c;}
// Pale jade: milky body, mineral clouds at two depths, feathery white
// inclusions and sparse darker threads. depth shifts the lower layer so the
// stone reads as translucent rather than painted.
vec3 jade(vec2 mm,float seed,vec2 par,out float bump){
 if(uPhotoSurf.x>.5&&uPhotoSurf.z>.99){ // image-assisted stone: the image supplies colour, the shader still lights and carves it
  vec2 uv=abs(fract((mm+seed*37.)/uPhotoSurf.y*.5)*2.-1.); // mirrored repeat hides the seams of a non-tiling image
  bump=0.;return pow(texture2D(uPhoto,uv).rgb,vec3(2.2))*vec3(.8,.84,.82);} // a little deeper than the photo, so the pale tiles stand off the board
 vec2 q=mm*.016+seed;
 vec2 w=vec2(fbm3(q*1.7),fbm3(q*1.7+4.));
 float c1=fbm(q+w*1.3);
 float c2=fbm((mm+par*5.)*.045+seed*3.+w*2.);
 float deep=fbm((mm+par*11.)*.006+seed*7.);
 vec3 c=mix(uA,uB,smoothstep(.28,.7,c1));
 c=mix(c,uC,smoothstep(.45,.75,c2)*.7+smoothstep(.5,.78,deep)*.4);
 c=mix(c,uC*.7,smoothstep(.6,.85,c1*c2*3.2)*.35);
 // snowy felted patches of pale mineral
 float snow=smoothstep(.5,.8,fbm(mm*.06+w*4.+seed))*smoothstep(.4,.65,fbm3(mm*.014+seed*9.));
 float fl=.6+.4*vnoise(mm*vec2(.5,1.4)+w*20.);
 c=mix(c,vec3(.95,.98,.95),snow*.8*fl);
 // healed veins: fine wandering lines, some pale, some deep green
 float f1=fbm((mm+par*3.)*.017+seed*11.+w);float th=1.-smoothstep(0.,.035,abs(f1-.5));
 float f2=fbm(mm*.024+seed*17.-w*1.5);float th2=1.-smoothstep(0.,.02,abs(f2-.5));
 c=mix(c,uC*.62,th*smoothstep(.5,.75,fbm3(mm*.008+seed*13.))*.6);
 c=mix(c,vec3(.94,.97,.94),th2*smoothstep(.45,.7,fbm3(mm*.011+seed*19.))*.5);
 // chromite specks and russet skin stains
 float spk=smoothstep(.9,.97,vnoise(mm*.8+seed))*smoothstep(.55,.8,vnoise(mm*.05));
 c=mix(c,uC*.4,spk*.5);
 float rus=smoothstep(.7,.92,fbm(mm*.012+seed*23.))*smoothstep(.5,.8,fbm3(mm*.07));
 c=mix(c,vec3(.72,.6,.42),rus*.22);
 bump=0.;return c;}
vec3 slate(vec2 mm,float seed,out float bump){
 float layer=fbm(mm*.018+seed);
 float terr=floor(layer*7.)/7.;float edge=1.-smoothstep(0.,.02,abs(fract(layer*7.)-.5)-.46);
 float grainy=vnoise(mm*2.3)*.5+vnoise(mm*5.1+3.)*.5;
 float streak=fbm(vec2(mm.x*.01+mm.y*.004,mm.y*.12)+seed*2.);
 vec3 c=mix(uA,uB,terr*.6+streak*.5)+uC*smoothstep(.7,.9,fbm3(mm*.05+seed*4.))*.12;
 c*=.92+.16*grainy;
 bump=terr*1.6+edge*.5+(grainy-.5)*.25;return c;}
vec3 felt(vec2 mm,float seed,out float bump){
 vec2 r1=mat2(.8,.6,-.6,.8)*mm,r2=mat2(.6,-.8,.8,.6)*mm;
 float n=vnoise(mm*3.1)*.4+vnoise(mm*7.3+4.)*.35+fbm3(mm*.12)*.25;
 float fib=smoothstep(.68,.95,vnoise(r1*vec2(5.,.6)+seed))+smoothstep(.7,.95,vnoise(r2*vec2(5.,.6)+seed*2.));
 float nap=fbm3(mm*.035+seed)-.5;
 bump=(n-.5)*1.1+fib*.25;
 return mix(uA,uB,n*.8+nap*.9+.1)*(1.+nap*.3)+uC*fib*.14;}
vec3 surface(int m,vec2 p,vec2 par,out float rough,out float bump){
 vec2 mm=p/uUnit;float seed=uSurf.w;bump=0.;rough=uSurf.x;
 if(m==0){float v;vec3 c=marble(mm*uSurf.z,seed,v);rough=mix(uSurf.x,uSurf.x*1.8,v);bump=-v*.15;return c;}
 if(m==2)return felt(mm,seed,bump);
 if(m==3)return slate(mm,seed,bump);
 if(m==4)return jade(mm*uSurf.z,seed,par,bump);
 if(m==5){float n=fbm(mm*.02+seed);float craz=1.-smoothstep(0.,.012,abs(fbm(mm*.11)-.5));
  bump=(vnoise(mm*.5)-.5)*.3;return mix(uA,uB,n)*(1.-craz*.12)+uC*smoothstep(.6,.8,fbm(mm*.04))*.1;}
 if(m==6){float n=vnoise(mm*3.)*.6+vnoise(mm*1.)*.4;bump=(n-.5)*.35;return mix(uA,uB,fbm(mm*.01+seed))+uC*n*.05;}
 if(m==7){float w=12.;float strip=floor(mm.x/w);float sh=h12(vec2(strip,seed));
  vec3 c=mix(uA,uB,sh*.8+.25*vnoise(vec2(mm.x*1.,mm.y*.03)));
  float line=smoothstep(.88,1.,abs(fract(mm.x/w)-.5)*2.);c*=1.-line*.2;
  float node=1.-smoothstep(0.,1.2,abs(fract(mm.y/95.+sh*7.)-.5)*95.);c*=1.-node*.16;
  c+=uC*smoothstep(.7,.95,vnoise(vec2(mm.x*1.8,mm.y*.06)))*.12;bump=-line*.5-node*.3;return c;}
 if(m==8){float n=vnoise(mm*4.)*.5+vnoise(mm*1.4)*.5;bump=(n-.5)*.2;return mix(uA,uB,n*.6+fbm(mm*.01)*.4);}
 float n=fbm(mm*.015+seed);bump=(vnoise(mm*1.2)-.5)*.1;return mix(uA,uB,n);}
vec3 frameMat(int m,vec2 p,vec2 dir,out float rough,out float metal,out float bump){
 rough=uFrameSurf.x;metal=uFrameSurf.y;bump=0.;
 vec2 mm=p/uUnit;vec2 a=vec2(dot(mm,dir),dot(mm,vec2(-dir.y,dir.x)));
 if(m==10){float b=vnoise(vec2(a.x*.05,a.y*8.))*.6+vnoise(vec2(a.x*.12,a.y*18.))*.4;
  rough=uFrameSurf.x*(.7+.6*b);return mix(uF1,uF2,b);}
 if(m==11||m==13){metal=0.;return wood(a+(abs(dir.x)>.5?0.:231.),uSurf.w+3.,uF1,uF2,m==11?1.:0.,bump);}
 float r;vec3 c=surface(uMat,p*1.03+uUnit*311.,vec2(0.),r,bump);rough=r;metal=0.;return c*uF2;}

vec3 env(vec3 r,float rough){
 vec3 sb=normalize(vec3(uLight,1.1));
 float a=dot(r,sb);
 float w=mix(.004,.5,rough);
 float box=smoothstep(1.-w*2.-.02,1.-w*.3,a);
 float fill=smoothstep(-.2,1.,r.z)*(.12+.3*rough);
 float rim=smoothstep(.6,1.,dot(r,normalize(vec3(.7,.8,.5))))*.15;
 return vec3(1.,.98,.95)*box*mix(2.2,.3,sqrt(rough))+vec3(.85,.9,1.)*fill*.6+rim*(1.-rough);}

// Material of one bonus inlay. b: 1 DL, 2 TL, 3 DW, 4 TW.
vec3 inlay(float b,vec2 p,vec2 id,vec3 n,vec3 V,out float rough,out float metal,out float coat,out float bump){
 vec3 ia=b<1.5?uDL:b<2.5?uTL:b<3.5?uDW:uTW;
 float im=b<1.5?uInlay.x:b<2.5?uInlay.y:b<3.5?uInlay.z:uInlay.w;
 vec2 mm=p/uUnit+id*37.;int s=int(uStyle.y+.5);
 rough=uFrameSurf.w;metal=im;coat=im>.5?0.:.8;bump=0.;
 float tex=fbm(mm*.2+b*9.);
 vec3 c=ia*(1.+(tex-.5)*(im>.5?.12:.2));
 if(im>.5){float br=vnoise(vec2(mm.x*.12,mm.y*9.));c*=.86+.22*br;bump=(br-.5)*.15;}
 if(s==1&&im<.5){ // dyed leather: pebbled grain, low sheen
  vec2 e=vedge(mm*1.6+b*5.);float peb=smoothstep(0.,.12,e.x);
  c=ia*(.82+.2*peb)*(1.+(fbm3(mm*.08)-.5)*.25);rough=.55;coat=.08;bump=peb*.5;}
 if(s==2&&im<.5){ // pietra dura: each plaque is its own piece of stone
  float patch;float v=fractures(mm*2.2+id*91.,b*3.1,patch);
  float cl=fbm(mm*.09+b*7.+id);
  c=ia*(.8+.45*cl);
  vec3 veinCol=b>3.5?vec3(.86,.8,.76):b>1.5?ia*.45:vec3(.42,.43,.45);
  c=mix(c,veinCol,clamp(v+patch*.5,0.,1.)*(b>3.5?.75:.55));rough=.09;coat=1.;}
 if(s==3&&im<.5){
  float jt=0.,pc=.5;
  vec2 c0=uGrid.xy+id*uGrid.z+uGrid.w*.5,lc=(p-c0)/uUnit; // millimetres from the centre of the square
  if(b<1.5){ // turquoise mosaic: small fitted tesserae, each its own tone, set in dark mastic
   vec2 tq=lc*.46+id*11.3;vec2 e=vedge(tq+vec2(fbm3(tq*.7),fbm3(tq*.7+3.))*.35);
   float piece=h12(floor(tq+.5)+e.y*17.);
   float joint=1.-smoothstep(.02,.09,e.x);jt=joint;pc=piece;
   vec3 tA=ia*vec3(.86,1.02,1.08),tB=ia*vec3(1.08,1.04,.84);
   c=mix(tA,tB,piece)*(.86+.24*h12(vec2(e.y,piece)))*(1.+(fbm3(mm*.6)-.5)*.18);
   float mtx=(1.-smoothstep(0.,.05,vedge(mm*.9).x))*step(.82,piece);c=mix(c,vec3(.32,.27,.2),mtx*.6);
   c=mix(c,vec3(.07,.09,.07),joint*.9);rough=mix(.24,.6,joint);coat=.6*(1.-joint);bump=-joint*.6+(1.-smoothstep(.0,.2,e.x))*.25;}
  else if(b<2.5){ // obsidian: one polished piece of volcanic glass, smoky at the edges, with conchoidal ripples
   float r=length(lc+vec2(3.,-2.)+vec2(fbm3(mm*.2),fbm3(mm*.2+4.))*2.);
   float rip=.5+.5*sin(r*1.7+fbm(mm*.12)*5.);
   float smoke=smoothstep(.55,.85,fbm(mm*.09+id));
   c=ia*(.7+.45*rip)+vec3(.05,.065,.06)*smoke+vec3(.03,.035,.02)*smoothstep(.6,.9,fbm(mm*.3));
   c+=vec3(.06,.075,.075)*pow(max(0.,1.-abs(lc.x+lc.y+2.5)*.16),4.); // a soft window sheen across the glass
   rough=.04;coat=1.;bump=(rip-.5)*.18;}
  else if(b<3.5){ // conch shell: cream body, pink blush, fine growth lines and a trace of nacre
   float lay=fbm(mm*.07+id*5.);float gl=.5+.5*sin((lc.x*.35+lc.y+lay*7.)*2.3);
   c=mix(ia,vec3(.95,.76,.7),smoothstep(.35,.85,lay+lc.y*.02)*.5)*(.94+.07*gl);
   c=mix(c,irid(lay*1.4+dot(n,V)*2.)*.85+.15,.06);rough=.2;coat=.9;bump=(gl-.5)*.1;}
  else{ // spondylus: coral red shell with growth bands and a paler worn rim
   float gl=.5+.5*sin((lc.y*1.1+fbm3(mm*.1+id)*5.)*1.6);
   float rim=smoothstep(uGrid.w*.5/uUnit-4.,uGrid.w*.5/uUnit-1.5,max(abs(lc.x),abs(lc.y)));
   c=ia*(.74+.44*gl)*(1.+(fbm3(mm*.07+id)-.5)*.3);c=mix(c,vec3(.93,.62,.5),rim*.35);rough=.26;coat=.75;bump=(gl-.5)*.12;}
  if(uPhotoSurf.w>.5&&b<3.5){ // image-assisted inlay: a window into the atlas, offset per square so neighbours differ
   vec2 uv=clamp(lc/(uGrid.w/uUnit)+.5,0.,1.)*.6+.2+(vec2(h12(id),h12(id+7.3))-.5)*.3;
   vec2 q=b<1.5?vec2(0.):b<2.5?vec2(.5,0.):vec2(0.,.5);
   vec3 ic=pow(texture2D(uInlayPhoto,q+uv*.5).rgb,vec3(2.2));
   c=b<1.5?mix(c,ic*1.05,.85):b<2.5?ic*.85:mix(c,min(ic*1.22,vec3(1.)),.85);
   if(jadeC()&&b<1.5)c=mix(c*(.86+.28*pc),vec3(.07,.09,.07),jt*.9);} // C keeps the fitted tesserae over the photo
  if(jadeC()&&b>1.5&&b<4.5){ // the carved motif: a matte cut that shows paler stone in obsidian and jasper, a grey shadow in shell
   float mk=motifCut(b,lc*vec2(1,-1),uGrid.w*.5/uUnit-1.7);
   c=b<2.5?mix(c,vec3(.36,.42,.38),mk*.75):b<3.5?mix(c,c*.62,mk):mix(c,vec3(.86,.66,.55),mk*.6);
   rough=mix(rough,.55,mk);coat*=1.-mk*.8;}
  }
 if(s==4&&im<.5){
  if(b<2.5){ // mother-of-pearl (DL) and abalone (TL): layered interference colour
   float ab=b<1.5?0.:1.;
   vec2 q=mm*mix(.09,.16,ab)+id*7.;
   float lay=fbm(q+vec2(fbm3(q*1.3),fbm3(q*1.3+5.))*mix(.8,1.9,ab));
   float ph=lay*mix(1.6,3.4,ab)+dot(n,V)*3.+p.x/uRes.x*.6+p.y/uRes.y*.4;
   vec3 ir=irid(ph);
   float lines=1.-smoothstep(0.,.03,abs(fract(lay*mix(5.,11.,ab))-.5)-.44);
   c=mix(ia,ir*mix(1.,.75,ab),mix(.2,.62,ab))*(1.-lines*mix(.08,.45,ab));
   c*=.9+.2*fbm3(mm*.7);rough=.14;coat=1.;bump=-lines*.2;}
  else{ // cinnabar lacquer
   c=ia*(.9+.2*fbm3(mm*.05+id));rough=.12;coat=1.;}}
 if(s==4&&im>.5){float ham=vedge(mm*.9+id).x;c=ia*(.86+.3*smoothstep(0.,.3,ham));bump=smoothstep(0.,.3,ham)*.3;rough=.22;}
 return c;}

void main(){
 vec2 p=vec2(vUv.x,1.-vUv.y)*uRes;
 if(uMode==0&&uPersp>0.){ // frame drawn in perspective; the field between the bands is untouched
  float fb=uFrame.y,x0=uPersp*(1.-p.y/uRes.y),y0=uPersp*.35;
  if(p.x<fb)p.x=(p.x-x0)/(fb-x0)*fb;
  else if(p.x>uRes.x-fb)p.x=uRes.x-(uRes.x-p.x-x0)/(fb-x0)*fb;
  if(p.y<fb)p.y=(p.y-y0)/(fb-y0)*fb;}
 if(uMode==1&&uPersp>0.){ // rack end posts lean in toward the back, like the board's sides; the tile bay is untouched
  float ew=uRack.z,x0=uPersp*(1.-p.y/uRes.y);
  if(p.x<ew)p.x=(p.x-x0)/(ew-x0)*ew;
  else if(p.x>uRes.x-ew)p.x=uRes.x-(uRes.x-p.x-x0)/(ew-x0)*ew;}
 vec2 hs=uRes*.5;
 float e=.5/uK+.25;
 float h0=H(p);
 vec3 n=normalize(vec3(-(H(p+vec2(e,0))-H(p-vec2(e,0)))/(2.*e),-(H(p+vec2(0,e))-H(p-vec2(0,e)))/(2.*e),1.));
 vec3 L=normalize(vec3(uLight,.95));
 vec3 V=normalize(vec3(hs-p,uRes.x*5.)-vec3(0,0,h0));
 float alpha=1.,sh=1.,ao=0.;
 vec2 ld=normalize(uLight);
 float stepLen=max(.6,uUnit*.35);
 for(int i=1;i<=10;i++){float t=float(i)*stepLen;float d=H(p+ld*t)-h0-t*.62;sh=min(sh,1.-clamp(d*1.6,0.,1.));}
 float rad=max(1.5,uUnit*1.5);
 for(int i=0;i<8;i++){float a=float(i)*.785398;vec2 o=vec2(cos(a),sin(a));
  ao+=clamp(H(p+o*rad)-h0,0.,rad)/rad+clamp(H(p+o*rad*2.2)-h0,0.,rad*2.2)/(rad*2.2)*.6;}
 ao=1.-clamp(ao/8.*.9,0.,.75);
 vec3 albedo=vec3(.5),emit=vec3(0.);float rough=.4,metal=0.,bump=0.,coat=0.,sss=0.;
 vec2 mm=p/uUnit;

 if(uMode==2){ // ---------------------------------------------------------- tiles
  float s=uAtlas.z;vec2 cell=floor(p/s);vec2 l=mod(p,s)-s*.5;
  float dIn=-sdBox(l,vec2(s*.5),s*.1);
  alpha=clamp(dIn*uK+.5,0.,1.);
  float seed=h12(cell+uSurf.w)*40.;
  vec2 tm=l/uUnit+seed*13.;
  int tmat=int(uInkSurf.w+.5);
  float n1=fbm(tm*.09+seed),n2=vnoise(tm*1.6);
  albedo=uTile*(1.+(n1-.5)*uTileSurf.y+(n2-.5)*uTileSurf.y*.35);
  rough=uTileSurf.x;coat=uTileSurf.z;sss=uTileSurf.w;bump=(n2-.5)*.06;
  if(tmat==1){ // ivory porcelain: a faint long grain, soft warm clouding and the odd pore, never wood-like streaks
   float gr=vnoise(vec2(tm.x*.16,tm.y*1.9)+seed);float cl=fbm(tm*.05+seed*3.);
   albedo*=(.975+.045*gr)*mix(vec3(1.),vec3(1.025,.99,.93),smoothstep(.35,.8,cl));
   albedo*=1.-.12*smoothstep(.93,.99,h12(floor(tm*3.)+seed))*step(.5,h12(floor(tm*3.)+seed+.3));
   bump=(gr-.5)*.04;}
  if(tmat==2){ // pale stone or jade tile
   float jb;vec3 jc=jade(tm*.9+seed,uSurf.w+seed,vec2(0.),jb);albedo=mix(uTile,jc*dot(uTile,vec3(.34))/max(.05,dot(jc,vec3(.34))),.55);}
  bool blank=cell.y>4.5&&cell.x>7.5;
  float m=txtSoft(p,.6/uK+.2);
  float inkA=smoothstep(.42,.62,m);
  albedo=mix(albedo,uInk,inkA);metal=uInkSurf.x*inkA;rough=mix(rough,uInkSurf.y,inkA);coat*=1.-inkA*.6;
  // worn arris: edges catch a little more light
  albedo*=1.+.06*(1.-smoothstep(0.,uAtlas.w*1.2,dIn));
 }else if(uMode==1){ // ----------------------------------------------------- rack
  float y=p.y;vec4 rr=rackRows();float yl=rr.x,yb=rr.y,lip=rr.z;
  vec2 q=vec2(min(p.x,uRes.x-p.x),y);float ex=q.x;
  alpha=clamp(rackSil(p)*uK+.5,0.,1.);
  float bb;float fr,fm;
  albedo=frameMat(uFrameMat,p,vec2(1,0),fr,fm,bb);rough=fr;metal=fm;bump=bb;coat=fm>.5?0.:uSurf.y;
  if(uFrameMat==12)sss=uTileSurf.w;
  float de=rackEnd(q);float post=smoothstep(-.4,.6,de);
  // the backrest sits in the tiles' shade and its groove is dark; the ledge and plinth are lit
  float back=step(y,yl)*(1.-post);
  float gro=smoothstep(yl-lip*.5,yl-lip*.05,y)*back;
  albedo*=1.-.14*smoothstep(uFrame.x,yl,y)*back;
  albedo*=1.-gro*.5;ao*=1.-gro*.45;rough=mix(rough,.4,gro);coat*=1.-gro;
  // contact shadow where the rack meets the table
  float base=smoothstep(uRes.y-rr.w*.45,uRes.y,y);albedo*=1.-base*.35;
  int orn=int(uRack.w+.5);
  float inLip=step(yl,y)*step(y,yb)*(1.-post);
  float v=(y-yl-(yb-yl)*.32)/((yb-yl)*.58);
  if(orn==1){float line=smoothstep(.12,.06,abs(v-.5))*inLip;albedo=mix(albedo,uM,line);metal=max(metal,line);rough=mix(rough,.3,line);}
  if(orn==2){float line=smoothstep(.3,.24,abs(v-.5))*inLip;float br=vnoise(vec2(mm.x*.08,mm.y*9.));
   albedo=mix(albedo,uM*(.85+.25*br),line);metal=max(metal,line);rough=mix(rough,.3,line);coat*=1.-line;}
  if(orn==6){float kb=rackKey(p);if(kb>=0.){float g=1.-kb;albedo*=1.-g*.16;rough=mix(rough,.42,g);coat*=1.-g*.6;}
   back*=step(uFrame.y,y);}
  if(orn==3||orn==6){
   // sunk ground of the fret is left matt from the tool
   float w=uRes.x*.5-uRack.z*1.25;float rep=w/max(1.,floor(w/(lip*.85)));
   float f=(1.-fret(vec2(abs(p.x-uRes.x*.5)/rep+.125,v)))*inLip*step(0.,v)*step(v,1.)*step(uRack.z*1.25,ex);
   albedo*=1.-f*.2;rough=mix(rough,.42,f);coat*=1.-f*.6;
   // end blocks: a turquoise mosaic panel set in a raised frame, a spondylus stud on the crest
   float pd=rackPanel(q);float pm=smoothstep(-.4,.4,pd)*post;
   vec2 e2=vedge(mm*.9+7.+step(uRes.x*.5,p.x)*13.);
   float joint=1.-smoothstep(0.,.08,e2.x);
   vec3 turq=uDL*(.78+.45*h12(floor(mm*.9+7.)+e2.y))*(1.+(fbm3(mm*.4)-.5)*.3);
   turq=mix(turq,vec3(.12,.14,.1),joint*.85);
   albedo=mix(albedo,turq,pm);coat=mix(coat,.7,pm);rough=mix(rough,.28,pm);sss*=1.-pm;metal*=1.-pm;
   vec2 sc=vec2(ex-uRack.z*.3,y-uRack.z*.42);
   float sd=-sdBox(sc,vec2(uRack.z*.13),uRack.z*.03);float sm=smoothstep(-.4,.4,sd)*post;
   float gl=.5+.5*sin((sc.y/uUnit+fbm3(mm*.3)*4.)*3.);
   albedo=mix(albedo,uTW*(.8+.3*gl),sm);coat=mix(coat,.8,sm);rough=mix(rough,.25,sm);sss*=1.-sm;
   // incised line framing each block
   float ln=(1.-smoothstep(0.,max(.5,uUnit*.25),abs(de-uRack.z*.07)))*post*(1.-pm);
   albedo*=1.-ln*.22;}
  if(orn==4){ // gold cloud scroll on the ledge, pearl blossoms on the ends
   float w=cloudWire(vec2(p.x/(lip*1.5),clamp(v,0.,1.)),.05)*inLip*step(0.,v)*step(v,1.);
   albedo=mix(albedo,uM,w);metal=max(metal,w);rough=mix(rough,.25,w);coat*=1.-w;
   vec2 bc=vec2(ex-uRack.z*.5,y-uRes.y*.5);
   float bl=blossom(bc,uRack.z*.34);float bm=(1.-smoothstep(-.6,.6,bl))*post;
   float lay=fbm(mm*.14+3.);vec3 pearl=mix(vec3(.93,.92,.88),irid(lay*1.8+dot(n,V)*3.),.28);
   albedo=mix(albedo,pearl,bm);coat=mix(coat,1.,bm);
   float ctr=(1.-smoothstep(-.5,.5,length(bc)-uRack.z*.07))*post;albedo=mix(albedo,uM,ctr);metal=max(metal,ctr);}
  if(orn==5){float mk=max(post,inLip*step(.85,v));float br=vnoise(vec2(mm.x*.08,mm.y*9.));
   albedo=mix(albedo,uM*(.82+.3*br),mk);metal=max(metal,mk);rough=mix(rough,.28,mk);coat*=1.-mk;}
 }else if(uMode==3){ // ------------------------------------------------------ front sidewall
  float A=uRes.y;
  alpha=clamp(-sdBox(p-vec2(uRes.x*.5,A*.5-A*.5),vec2(uRes.x*.5,A),A*.3)*uK+.5,0.,1.);
  float fr,fm,bb;albedo=frameMat(uFrameMat,p+vec2(0.,371.),vec2(1,0),fr,fm,bb);rough=fr;metal=fm;bump=bb*.6;coat=uSurf.y;
  if(uFrameMat==12)sss=uTileSurf.w;
  // a vertical face turned away from the key light: darker, with a little bounce from the table near the foot
  float fy=p.y/A;albedo*=mix(.8,.68,smoothstep(.25,.95,fy))+.06*smoothstep(.8,1.,fy);
  coat*=.7;
 }else{ // ------------------------------------------------------------------ board
  float dIn=-sdBox(p-hs,hs,uFrame.x);
  alpha=clamp(dIn*uK+.5,0.,1.);
  int orn=int(uStyle.z+.5);
  vec2 par=normalize(uLight)*1.5;
  if(dIn<uFrame.y){ // frame
   vec2 rel=p-hs;vec2 dir=abs(rel.x)-hs.x>abs(rel.y)-hs.y?vec2(0,1):vec2(1,0);
   float fr,fm,bb;albedo=frameMat(uFrameMat,p,dir,fr,fm,bb);rough=fr;metal=fm;bump=bb;coat=fm>.5?0.:uSurf.y;
   if(uFrameMat==12)sss=uTileSurf.w;
   float t=dIn/uFrame.y;
   float along=dir.x>.5?p.x:p.y;float corner=min(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y));
   float diag=abs((abs(rel.x)-hs.x)-(abs(rel.y)-hs.y)); // distance to the mitre
   if(orn==1||orn==2){
    float seam=1.-smoothstep(.0,.9/uK+.35,diag*.7071);albedo*=1.-seam*.55;
    albedo*=.94+.1*h12(dir+floor(vec2(rel.x>0.?1.:0.,rel.y>0.?1.:0.))); // each rail is its own board
   }
   if(orn==1){ // antique brass corner plates with two screws
    vec2 c2=vec2(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y));
    float arm=uFrame.y*2.6,wid=uFrame.y*.68,o=uFrame.y*.14;
    float plate=max(-sdBox(c2-vec2(o+arm*.5,o+wid*.5),vec2(arm*.5,wid*.5),wid*.18),-sdBox(c2-vec2(o+wid*.5,o+arm*.5),vec2(wid*.5,arm*.5),wid*.18));
    float pm=smoothstep(-.5,.5,plate);
    float br=vnoise(mm*vec2(.3,6.))*.5+vnoise(mm*.25)*.5;
    float tarn=fbm3(mm*.12+9.);
    vec3 brass=uM*(.8+.25*br)*(.82+.3*tarn);
    albedo=mix(albedo,brass,pm);metal=max(metal,pm);rough=mix(rough,.34+.2*tarn,pm);coat*=1.-pm;bump=mix(bump,0.,pm);
    float edge=pm*(1.-smoothstep(.6,1.8,plate));albedo*=1.-edge*.35;
    vec2 s1=c2-vec2(o+arm*.78,o+wid*.5),s2=c2-vec2(o+wid*.5,o+arm*.78);
    float sr=wid*.2;float sc=min(length(s1),length(s2));
    float screw=1.-smoothstep(sr-.5,sr+.5,sc);albedo*=1.-screw*.25*pm;
    float slot=(1.-smoothstep(sr*.16,sr*.3,abs(length(s1)<length(s2)?s1.x+s1.y:s2.x-s2.y)*.7071))*screw;albedo*=1.-slot*.6;
   }
   if(orn==2){ // contrasting spline keys across each mitre and a fine metal string line
    float key=step(diag*.7071,uFrame.y*.55)*step(abs(fract(corner/(uFrame.y*.34))-.5),.16)*step(uFrame.y*.12,corner)*step(corner,uFrame.y*.9);
    albedo=mix(albedo,vec3(.62,.5,.33),key*.85);
    float line=smoothstep(.022,.012,abs(t-.63));albedo=mix(albedo,uM,line);metal=max(metal,line);rough=mix(rough,.3,line);
   }
   if(orn==3){ // polished stone border with a metal fillet on both edges
    float line=max(smoothstep(.05,.03,abs(t-.9)),smoothstep(.05,.03,abs(t-.12)));
    float br=vnoise(vec2(along/uUnit*.06,t*30.))*.4+.6;
    albedo=mix(albedo,uM*br,line);metal=max(metal,line);rough=mix(rough,.3,line);coat*=1.-line;
   }
   if(orn==4){ // carved step fret (relief is in H); turquoise blocks set into the corners
    float ch=smoothstep(.2,.24,t)*(1.-smoothstep(.76,.8,t))*(1.-fretMask(p,dIn));
    albedo*=1.-ch*.16;rough=mix(rough,.34,ch);coat*=1.-ch*.5; // the sunk ground is left matt from the tool
    vec2 cc=vec2(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y))-uFrame.y*.5;
    float sq=-sdBox(cc,vec2(uFrame.y*.22),uFrame.y*.03);float cm=smoothstep(-.5,.5,sq);
    vec2 e2=vedge(mm*.45+7.);float web=1.-smoothstep(0.,.06,e2.x);
    vec3 turq=uDL*(.85+.3*fbm3(mm*.2))*(1.-web*.6*step(.35,e2.y));
    albedo=mix(albedo,turq,cm);coat=mix(coat,.6,cm);rough=mix(rough,.3,cm);sss*=1.-cm;
   }
   if(orn==6){ // Jade C: polished key on a matt tooled ground; corner blocks with a turquoise ring and a mother-of-pearl disc
    vec4 f=jadeFrameUV(p,dIn);
    float ridge=0.;if(f.w>.5)ridge=smoothstep(.085,.06,keyD(vec2(fract(f.x),f.y)));
    float gr=f.w*(1.-ridge)*smoothstep(0.,.06,f.y)*(1.-smoothstep(.94,1.,f.y));
    albedo*=1.-gr*.12;rough=mix(rough,.42,gr);coat*=1.-gr*.6;
    if(f.z>0.){
     vec2 c2=vec2(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y))-uFrame.y*.5;float r=length(c2),w2=uFrame.y;
     albedo*=1.04;
     float ring=smoothstep(w2*.04,w2*.025,abs(r-w2*.255));
     vec2 e2=vedge(mm*.6+5.);vec3 turq=uDL*(.85+.3*fbm3(mm*.3))*(1.-(1.-smoothstep(0.,.06,e2.x))*.5);
     albedo=mix(albedo,turq,ring);coat=mix(coat,.6,ring);sss*=1.-ring;
     float disc=1.-smoothstep(w2*.2,w2*.215,r);
     float lay=fbm(mm*.5+3.);float crack=1.-smoothstep(0.,.05,vedge(mm*.35+2.).x);
     vec3 pearl=mix(vec3(.94,.93,.89),irid(lay*1.6+dot(n,V)*3.+r/w2*2.),.32)*(1.-crack*.18);
     albedo=mix(albedo,pearl,disc);metal*=1.-disc;coat=mix(coat,1.,disc);rough=mix(rough,.12,disc);sss*=1.-disc;
     emit+=vec3(.05,.05,.06)*disc*pow(max(0.,dot(reflect(-V,n),normalize(vec3(-.4,-.6,.7)))),6.);}
   }
   if(orn==5){ // inlaid gold cloud band and mother-of-pearl blossoms at the corners
    float band=step(.26,t)*step(t,.7);
    float inCorner=step(max(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y)),uFrame.y*1.7);
    float w=cloudWire(vec2(along/(uFrame.y*.9),(t-.26)/.44),.045)*band*(1.-inCorner);
    float edgeL=max(smoothstep(.03,.015,abs(t-.16)),smoothstep(.03,.015,abs(t-.8)));
    float gm=max(w,edgeL);
    albedo=mix(albedo,uM,gm);metal=max(metal,gm);rough=mix(rough,.24,gm);coat*=1.-gm;
    vec2 cc=vec2(min(p.x,uRes.x-p.x),min(p.y,uRes.y-p.y))-uFrame.y*.5;
    float bl=blossom(cc,uFrame.y*.36);float bm=(1.-smoothstep(-.6,.6,bl))*step(t,.98);
    float lay=fbm(mm*.14+3.);vec3 pearl=mix(vec3(.93,.92,.88),irid(lay*1.8+dot(n,V)*3.+p.x/uRes.x),.3);
    albedo=mix(albedo,pearl,bm);metal*=1.-bm;coat=mix(coat,1.,bm);
    float ctr=1.-smoothstep(-.5,.5,length(cc)-uFrame.y*.08);albedo=mix(albedo,uM,ctr);metal=max(metal,ctr);
   }
  }else{ // field
   vec2 id;float dc=cellD(p,id);float b=bonusAt(id);
   int g=int(uStyle.x+.5);
   vec2 off=g==2?id*uUnit*53.:vec2(0.); // fitted pieces come from different stock
   albedo=surface(uMat,p+off,par,rough,bump);coat=uSurf.y;
   if(uMat==4)sss=uTileSurf.w;
   if(g==2){albedo*=.9+.2*h12(id+uSurf.w);}
   if(g==3){albedo*=.97+.06*h12(id+uSurf.w);} // piece-to-piece tone
   float hg=(uGrid.z-uGrid.w)*.5;
   bool set3=uStyle.y>2.5&&uStyle.y<3.5;
   bool inl=b>.5&&dc<-inlayInset();
   if(set3&&b>.5&&!inl){ // jade margin round the inlay: a dark mastic bedding line where it meets the stone
    float bed=1.-smoothstep(0.,max(.45,uUnit*.28),-dc-inlayInset()+uUnit*.12);
    float lip=smoothstep(uUnit*.5,uUnit*.1,-dc-inlayInset()+uUnit*.6)*(1.-bed);
    albedo=mix(albedo,vec3(.06,.1,.08),bed*.85*smoothstep(-uUnit*.6,0.,-dc-inlayInset()));coat*=1.-bed;rough=mix(rough,.5,bed);
    emit+=uB*lip*.06*sss;}
   if(inl){
    float ir,im,ic,ib;vec3 c=inlay(b,p,id,n,V,ir,im,ic,ib);
    float fil=set3?0.:smoothstep(-uPocket.y-1.1,-uPocket.y-.25,dc)*(1.-smoothstep(-uPocket.y-.25,-uPocket.y+.2,dc));
    float fmet=uFrameSurf.z;albedo=mix(c,fmet>.5?uM:c*.25,fil*.9);metal=max(im,fil*fmet);rough=mix(ir,.25,fil);coat=ic*(1.-fil);bump=ib;sss=0.;
    if(int(uStyle.y+.5)==1&&im<.5){ // gold-tooled line inside leather panels
     float tl=smoothstep(.5,.2,abs(-dc-uGrid.w*.13)/max(.5,uUnit*.16));albedo=mix(albedo,uM,tl*.8);metal=max(metal,tl*.8);}
    if(b>4.5){
     vec2 c0=uGrid.xy+id*uGrid.z+uGrid.w*.5;float sd=star((p-c0)*vec2(1,-1),uGrid.w*.3);
     float st=(1.-smoothstep(-.4,.4,sd))*(jadeC()?.35:1.);albedo=mix(albedo,fmet>.5?uM*1.05:uL3,st);metal=mix(metal,fmet,st);rough=mix(rough,.22,st);coat*=1.-st*fmet;}
    else{
     float m=txtSoft(p,.6/uK+.2);float ia=smoothstep(.42,.62,m);
     vec3 lc=b<1.5?uL0:b<2.5?uL1:b<3.5?uL2:uL3;
     float lm=b<1.5?uLabMetal.x:b<2.5?uLabMetal.y:b<3.5?uLabMetal.z:uLabMetal.w;
     albedo=mix(albedo,lc,ia);metal=mix(metal,lm,ia);rough=mix(rough,lm>.5?.3:.5,ia);coat*=1.-ia*.7;}
   }else if(g==1){ // flush slab: fine inlaid lines between squares
    float lw=max(.5,uUnit*.32);
    vec2 r=p-uGrid.xy+hg;vec2 m2=abs(mod(r+uGrid.z*.5,uGrid.z)-uGrid.z*.5);
    float lim=15.*uGrid.z;vec2 o2=max(-r,r-lim);
    float dl=min(m2.x+max(o2.y,0.),m2.y+max(o2.x,0.));
    float gl=smoothstep(lw+.6/uK,lw-.6/uK,dl)*step(max(o2.x,o2.y),lw);
    float br=vnoise(vec2(p.x+p.y,0.)/uUnit*.15)*.4+.6;
    albedo=mix(albedo,uM*br,gl);metal=max(metal,gl*uFrameSurf.z);rough=mix(rough,.3,gl);coat*=1.-gl;sss*=1.-gl;
    if(uMat==2){albedo*=1.-.3*smoothstep(lw*3.,lw,dl)*(1.-gl);} // felt is pressed down beside the stringing
   }else if(g==2&&dc>-uPocket.y*.3){ // lattice of frame wood between fitted pieces
    vec2 r=p-uGrid.xy+hg;vec2 m2=abs(mod(r+uGrid.z*.5,uGrid.z)-uGrid.z*.5);
    vec2 dir=m2.y<m2.x?vec2(1,0):vec2(0,1);
    float fr,fm,bb;albedo=frameMat(uFrameMat,p,dir,fr,fm,bb);rough=fr;metal=0.;bump=bb;coat=uSurf.y*.5;
    float joint=1.-smoothstep(0.,.8/uK+.3,abs(m2.x-m2.y)*.7071);albedo*=1.-joint*.4*step(max(m2.x,m2.y),uGrid.z*.2);
   }else if(g==3&&dc>-uPocket.y){ // incised joint: deeper colour where the cut gathers shade, unpolished
    float gr=1.-clamp(-dc/uPocket.y,0.,1.);
    albedo=mix(albedo,uC*.5,gr*.75);rough=mix(rough,.45,gr);coat*=1.-gr;
   }
   if(g==0||g==2){float wall=clamp(-dc/uPocket.y,0.,1.);wall=wall*(1.-wall)*4.*step(dc,0.);if(!inl){rough=mix(rough,.3,wall);coat*=1.-wall*.8;}}
   if(g==3&&dc<0.&&!inl){ // light gathers in the thin, polished edges of each jade piece
    float edge=smoothstep(uPocket.y,uPocket.y*1.2,-dc)*(1.-smoothstep(uPocket.y*1.2,uPocket.y*3.5,-dc));emit+=uB*edge*.09*sss;}
  }
 }

 // micro relief from the material itself
 vec2 bj=vec2(vnoise(p*1.3+bump)-.5,vnoise(p*1.3+9.-bump)-.5);
 n=normalize(n+vec3(bj*abs(bump)*.5,0.));
 float ndl=max(dot(n,L),0.);
 float wrap=mix(ndl,ndl*.55+.45,sss); // translucent stone lets light through
 vec3 diff=albedo*(1.-metal)*(.30*ao+.95*wrap*mix(sh,sh*.5+.5,sss));
 vec3 R=reflect(-V,n);
 float ndv=max(dot(n,V),0.);
 vec3 F0=mix(vec3(.04),albedo,metal);
 vec3 F=F0+(1.-F0)*pow(1.-ndv,5.);
 vec3 spec=env(R,rough)*F*(.35+.65*sh)*ao*mix(1.,.85,metal);
 vec3 Hh=normalize(L+V);float a2=rough*rough*rough*rough+.0004;float d=dot(n,Hh);d=d*d*(a2-1.)+1.;
 spec+=F*ndl*sh*a2/(3.14*d*d)*.35;
 float Fc=.04+.96*pow(1.-ndv,5.);
 spec+=coat*env(R,.03)*Fc*.5*sh*ao;
 float fall=uMode==0?mix(1.08,.86,clamp(dot(p/uRes,vec2(.5,.5)),0.,1.)):1.;
 vec3 col=(diff+spec+emit)*fall;
 col=col/(1.+col*.18);
 col=pow(col,vec3(1./2.2));
 col+=(h12(p*uK+uSurf.w)-.5)/255.;
 gl_FragColor=vec4(col*alpha,alpha);
}
