// Tile & Error rendering lab 001: layered compositing of offline Cycles renders
// with live, precisely registered DOM gameplay. No dependencies, no render loop.
'use strict';
const VALUES = {"?":0,A:1,B:3,C:3,D:2,E:1,F:4,G:2,H:4,I:1,J:8,K:5,L:1,M:3,N:1,O:1,P:3,Q:10,R:1,S:1,T:1,U:1,V:4,W:4,X:8,Y:4,Z:10};
// Canonical production layout (worker/tiles.mjs on main @ cf71a55)
const LAYOUT = {TW:"A1 H1 O1 A8 O8 A15 H15 O15",DW:"H8 B2 C3 D4 E5 N2 M3 L4 K5 B14 C13 D12 E11 N14 M13 L12 K11",TL:"B6 B10 F2 F6 F10 F14 J2 J6 J10 J14 N6 N10",DL:"D1 L1 A4 O4 A12 O12 D15 L15 H4 D8 L8 H12 G3 I3 C7 C9 M7 M9 G13 I13 G7 I7 G9 I9"};
const BONUS = {};
for (const [k, cells] of Object.entries(LAYOUT)) for (const c of cells.split(' ')) BONUS[15 * (+c.slice(1) - 1) + c.charCodeAt(0) - 65] = k;
const NAMES = {DL: 'double letter', TL: 'triple letter', DW: 'double word', TW: 'triple word'};
const N = 15, CENTER = 112;
const $ = s => document.querySelector(s);
const params = new URLSearchParams(location.search);
const FMT = params.get('fmt') === 'avif' ? 'avif' : 'webp';
const EXPS = ['001', '002', '003', '004', '005', 'murano', 'maison', 'foundry', 'basilica', 'metropolis', 'cabinetmaker', 'circuit', 'alhambra'];
// Board themes (006+) share Jade 005's pipeline; each has its own title and legend.
const THEMES = {
  alhambra: {title: 'Tile &amp; Error · Alhambra', words: [['ZELLIGE', 'E8', 'across'], ['GILT', 'I7', 'down']], rack: 'PALACE?', legend: [['#8e3a2c', 'Madder-red zellige square, carved 8-point star: triple word'], ['#1f5a3c', 'Bottle-green zellige square, carved diamond: double word'],
    ['#2342a0', 'Cobalt zellige square, carved octagon: triple letter'], ['#c9a03a', 'Gilded mosaic square: double letter'], ['radial-gradient(#e0b54a 35%,#2342a0 40%)', 'Gold star on cobalt (H8): start, double word']]},
  metropolis: {title: 'Tile &amp; Error · Metropolis', words: [['DECO', 'F8', 'across'], ['JEWEL', 'G7', 'down'], ['OPAL', 'D11', 'across']], rack: 'QUARTZ?', legend: [['#c2402f', 'Coral square, brass stepped tower: triple word'], ['linear-gradient(135deg,#f4f0ea,#d9e4ef,#f1dfe6)', 'Mother-of-pearl square, brass fan: double word'],
    ['#1f7a45', 'Green guilloché enamel square, brass chevrons: triple letter'], ['#b8873a', 'Brushed brass square, black diamond: double letter'], ['radial-gradient(#c9a24a 30%,#f4f0ea 32%)', 'Pearl square with brass star (H8): start, double word']]},
  cabinetmaker: {title: 'Tile &amp; Error · Cabinetmaker', words: [['WALNUT', 'F8', 'across'], ['CHISEL', 'H3', 'down']], rack: 'BUREAU?', legend: [
    ['linear-gradient(45deg,#8a2a10 25%,#b4421b 25% 50%,#8a2a10 50% 75%,#b4421b 75%)', 'Quartered padauk square: triple word'],
    ['radial-gradient(circle at 30% 40%,#a0642c,#4a2a14 45%,#7a4a22 70%,#3a2010)', 'Burl walnut square: double word'],
    ['linear-gradient(#111,#111) padding-box,#d8cba8', 'Ebony square with holly lines: triple letter'],
    ['linear-gradient(90deg,#6d6a63,#8d8a82,#6d6a63)', 'Harewood (silver sycamore) square: double letter'],
    ['conic-gradient(#efe6cc 0 25%,#1c1612 0 50%,#efe6cc 0 75%,#1c1612 0)', 'Compass rose (H8): start, double word']]},
  circuit: {title: 'Tile &amp; Error · Circuit', words: [['SILICON', 'E8', 'across'], ['CHIP', 'I8', 'down']], rack: 'BINARY?', legend: [['#b8121a', 'Red light panel, three engraved bars: triple word'], ['#7b55da', 'Violet light panel, two bars: double word'],
    ['#14c8cc', 'Cyan light panel, three square pads: triple letter'], ['linear-gradient(135deg,#1d6b2c,#c9a04a)', 'Green circuit board, two gold pads: double letter'], ['#b9b9bd', 'Milled chip (H8): start, double word']]},
  basilica: {title: 'Tile &amp; Error · Basilica', words: [['CHAPEL', 'F8', 'across'], ['VAULT', 'H7', 'down']], rack: 'GOTHIC?', legend: [['#6b1830', 'Porphyry square, gilt quatrefoil: triple word'], ['#1f3a8a', 'Lapis square, gilt cross: double word'],
    ['#5f8a55', 'Verde antico square, gilt trefoil: triple letter'], ['linear-gradient(135deg,#a8741f,#f1c766,#a8741f)', 'Gold mosaic square: double letter'], ['#1f3a8a', 'Lapis square, gilt rosette (H8): start, double word']]},
  foundry: {title: 'Tile &amp; Error · Foundry', words: [['FORGE', 'F8', 'across'], ['STEEL', 'J5', 'down']], rack: 'RIVETS?', legend: [['linear-gradient(135deg,#e7a58f,#b8705c)', 'Rose gold square, engraved gear: triple word'],
    ['repeating-linear-gradient(160deg,#2b2c30 0 3px,#a9abaf 3px 5px)', 'Damascus steel square, engraved diamond: double word'],
    ['linear-gradient(135deg,#d9b25a,#8a4f2a,#6b3a8f,#2b5fb8)', 'Heat-tinted titanium square, engraved squares: triple letter'],
    ['radial-gradient(circle at 30% 40%,#c8703f 0 18%,#3f8f78 22%)', 'Verdigris copper square: double letter'],
    ['repeating-radial-gradient(circle,#d8dce4 0 1px,#1f3f8a 1px 4px)', 'Guilloché rosette (H8): start, double word']]},
  maison: {title: 'Tile &amp; Error · Maison Marble', words: [['MARBLE', 'E8', 'across'], ['GILT', 'I6', 'down']], rack: 'PLINTH?',
    legend: [['#7a1a1c', 'Rosso marble, three gold squares: triple word'], ['#2f7a55', 'Malachite, two gold squares: double word'],
    ['#22409a', 'Sodalite, three gold lozenges: triple letter'], ['#111', 'Nero marble, two gold lozenges: double letter'], ['#e7a9ae', 'Rhodochrosite with gold star (H8): start, double word']]},
  murano: {title: 'Tile &amp; Error · Murano Glass', words: [['VENICE', 'F8', 'across'], ['FIRE', 'I7', 'down']], rack: 'MURANO?', legend: [['#8d0f1c', 'Ruby glass square: triple word'], ['conic-gradient(#e33,#fc3,#3a6,#36c,#c3c,#e33)', 'Millefiori square: double word'],
    ['linear-gradient(135deg,#0b2a8a,#3d6cf0,#0b2a8a)', 'Cobalt dichroic square: triple letter'], ['#e19a12', 'Amber glass square: double letter'], ['#c9a24a', 'Gold rosette (H8): start, double word']]},
};
const HASH = location.hash.replace(/-60$/, '');
const EXP = EXPS.find(e => params.get('exp') === e || HASH === '#exp-' + e) || '005';   // experiment asset set (#exp-001 works inside the artifact viewer)
// Jade 005 and the themes have two views (2026-12-15): the default "legible" view (board ~20 deg from overhead,
// rack on its own lower camera, like 003) and the original 60 deg seated view in one picture (#exp-<name>-60 or ?view=60).
const BOARDS = EXP === '005' || /^[a-z]/.test(EXP);
const LEGIBLE = BOARDS && !/-60$/.test(location.hash) && params.get('view') !== '60';
const DIR = EXP === '001' ? 'assets' : 'assets-' + EXP + (LEGIBLE ? '-legible' : '');
document.documentElement.dataset.exp = EXP;
if (BOARDS) document.documentElement.dataset.board = '1';   // one-camera boards (005 and the themes)
if (LEGIBLE) document.documentElement.dataset.view = 'legible';
const t0 = performance.now();

// ---------------------------------------------------------------- geometry
// Homography from the unit square (u,v) to image pixels, solved from the four
// rendered grid corners. For the recommended orthographic tilt it reduces to an
// affine map, but the same code handles a perspective board exactly.
function homography(q) { // q: [tl,tr,br,bl] -> maps (0,0),(1,0),(1,1),(0,1)
  const [[x0,y0],[x1,y1],[x2,y2],[x3,y3]] = q;
  const dx1 = x1 - x2, dx2 = x3 - x2, dy1 = y1 - y2, dy2 = y3 - y2;
  const sx = x0 - x1 + x2 - x3, sy = y0 - y1 + y2 - y3;
  const den = dx1 * dy2 - dx2 * dy1;
  const g = (sx * dy2 - dx2 * sy) / den, h = (dx1 * sy - sx * dy1) / den;
  const a = x1 - x0 + g * x1, b = x3 - x0 + h * x3, c = x0;
  const d = y1 - y0 + g * y1, e = y3 - y0 + h * y3, f = y0;
  const M = [a, b, c, d, e, f, g, h, 1];
  const fwd = (u, v) => { const w = g * u + h * v + 1; return [(a * u + b * v + c) / w, (d * u + e * v + f) / w]; };
  // inverse = adjugate
  const A = [e - f * h, c * h - b, b * f - c * e, f * g - d, a - c * g, c * d - a * f, d * h - e * g, b * g - a * h, a * e - b * d];
  const inv = (x, y) => { const w = A[6] * x + A[7] * y + A[8]; return [(A[0] * x + A[1] * y + A[2]) / w, (A[3] * x + A[4] * y + A[5]) / w]; };
  return {fwd, inv, M};
}

let R, H, boardScale = 1, rackScale = 1;
const state = {board: Array(225).fill(null), rack: [], pending: new Set(), sel: null};

function cellTL(i) { return H.fwd((i % N) / N, Math.floor(i / N) / N); }
function cellRect(i) {   // bounding box of the projected square (a trapezoid under perspective)
  const c = i % N, r = Math.floor(i / N);
  const q = [[c, r], [c + 1, r], [c + 1, r + 1], [c, r + 1]].map(([u, v]) => H.fwd(u / N, v / N));
  const xs = q.map(p => p[0]), ys = q.map(p => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)];
}
function cellName(i) { return String.fromCharCode(65 + i % N) + (Math.floor(i / N) + 1); }
function rectOf(pts) { const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)]; }
const px = n => n.toFixed(2) + 'px';
function place(el, x, y, w, h) { const s = el.style; s.left = px(x); s.top = px(y); if (w != null) { s.width = px(w); s.height = px(h); } }

// ---------------------------------------------------------------- assets
const SLICES = new Map();  // atlas packs: per-letter sprite name -> blob URL
function src(name) { return SLICES.get(name) || `${DIR}/${name}${tier === 1 ? '@1x' : ''}.${FMT}`; }
// A published preview packs the 28 tile sprites of a board into one sheet per kind (R.atlas), to stay under the
// artifact's file cap; slice it back into per-letter images so the rest of the page is unchanged.
async function unpackAtlas(A) {
  await Promise.all(Object.entries(A.sheets).map(async ([base, sh]) => {
    const bmp = await createImageBitmap(await (await fetch(`${DIR}/${sh.file}`)).blob());
    await Promise.all(A.names.map((n, i) => { const c = document.createElement('canvas'); c.width = sh.w; c.height = sh.h; c.getContext('2d').drawImage(bmp, (i % A.cols) * sh.w, Math.floor(i / A.cols) * sh.h, sh.w, sh.h, 0, 0, sh.w, sh.h);
      return new Promise(ok => c.toBlob(b => { SLICES.set(n ? `${base}-${n}` : base, URL.createObjectURL(b)); ok(); })); }));
  }));
}
let tier = 2;
function img(name, w, h, cls) { const i = new Image(); i.decoding = 'async'; i.alt = ''; i.draggable = false; i.src = src(name); if (w) { i.width = w; i.height = h; } if (cls) i.className = cls; return i; }

// ---------------------------------------------------------------- tile DOM
// Experiment 003 ships one rendered sprite per letter, with the letter and value
// physically engraved; older experiments overlay live CSS letters on one sprite.
const engraved = () => !!(R && R.board.tile.letters);
function sprite(base, t) { return engraved() ? `${base}-${t.blank ? '_' : t.ch}` : base; }
function faceEl(ch, blank, face) {
  const [x, y, w, h] = rectOf(face);
  const f = document.createElement('div'); f.className = 'face';
  place(f, x, y, w, h);
  if (engraved() && !blank) return f;   // engraving is in the image; aria labels carry the letter
  f.style.setProperty('--fs', px(h * 0.64)); f.style.setProperty('--vs', px(h * 0.22));
  const l = document.createElement('span'); l.className = 'l'; l.textContent = ch && ch !== '?' ? ch : '';
  l.style.transform = `scaleY(${(h / w).toFixed(3)})`;
  f.append(l);
  if (!blank && ch && ch !== '?') { const v = document.createElement('span'); v.className = 'v'; v.textContent = VALUES[ch]; f.append(v); }
  return f;
}
function boardTileEl(t, i) {
  const T = R.board.tile, [cx, cy] = cellTL(i);
  const el = document.createElement('div');
  el.className = 'tile' + (t.blank ? ' blank' : '') + (state.pending.has(i) ? ' pending' : '');
  // 004 is perspective: the sprite was rendered on the centre square; scale it to this square's size
  const [, , cw, ch] = cellRect(i), k = T.ref_cell ? [cw / T.ref_cell[0], ch / T.ref_cell[1]] : [1, 1];
  place(el, cx + T.offset[0] * k[0], cy + T.offset[1] * k[1], T.size[0], T.size[1]);
  if (T.ref_cell) { el.style.transformOrigin = '0 0'; el.style.transform = `scale(${k[0].toFixed(4)},${k[1].toFixed(4)})`; }
  el.style.zIndex = 10 + Math.floor(i / N);  // painter's order: back rows first
  el.append(img(sprite('tile', t)));
  el.append(faceEl(t.ch, t.blank, T.face.map(p => [p[0] - T.offset[0], p[1] - T.offset[1]])));
  return el;
}

// ---------------------------------------------------------------- build
const boardStage = $('#board'), rackStage = $('#rack');
let tileLayer, cells = [], rackLayer;

function buildBoard() {
  const [W, Hh] = R.board.size;
  boardStage.style.width = px(W); boardStage.style.height = px(Hh);
  boardStage.append(img('board', W, Hh + (R.board.overlap || 0)));                                   // L1
  const inl = document.createElement('div'); inl.className = 'layer';       // L3
  for (const [i, k] of Object.entries(BONUS)) {
    const key = +i === CENTER ? 'STAR' : k, S = R.board.inlays[key], [cx, cy] = cellTL(+i);
    const d = document.createElement('div'); d.className = 'inlay ' + key;
    if (!S) {   // 004: the stones are part of the render; only the optional text label is an overlay
      if (key === 'STAR') continue;
      const [x, y, w, h] = cellRect(+i); place(d, x, y, w, h);
      const b = document.createElement('b'); b.textContent = k; b.style.fontSize = px(h * 0.42); d.append(b); inl.append(d); continue;
    }
    place(d, cx + S.offset[0], cy + S.offset[1], S.size[0], S.size[1]);
    d.style.backgroundImage = `url(${src('inlay-' + key.toLowerCase())})`;
    if (key !== 'STAR') { const b = document.createElement('b'); b.textContent = k; b.style.fontSize = px(S.size[1] * 0.30); d.append(b); }
    inl.append(d);
  }
  boardStage.append(inl);
  tileLayer = document.createElement('div'); tileLayer.className = 'layer'; // L4
  boardStage.append(tileLayer);
  const grid = document.createElement('div'); grid.className = 'layer';     // L2 (top for hit/focus)
  grid.style.pointerEvents = 'none';
  for (let r = 0; r < N; r++) {
    const row = document.createElement('div'); row.setAttribute('role', 'row');
    for (let c = 0; c < N; c++) {
      const i = r * N + c, b = document.createElement('button');
      b.className = 'cell'; b.setAttribute('role', 'gridcell'); b.tabIndex = i === CENTER ? 0 : -1;
      const [x, y, w, h] = cellRect(i); place(b, x, y, w, h);
      if (R.board.tile.perspective) {   // trapezoid squares: clip the button so taps never reach a neighbour
        const q = [[c, r], [c + 1, r], [c + 1, r + 1], [c, r + 1]].map(([u, v]) => H.fwd(u / N, v / N));
        b.style.clipPath = 'polygon(' + q.map(([qx, qy]) => `${(qx - x).toFixed(2)}px ${(qy - y).toFixed(2)}px`).join(',') + ')';
      }
      b.dataset.i = i;
      b.addEventListener('click', () => onCell(i));
      b.addEventListener('keydown', e => gridKey(e, i));
      cells[i] = b; row.append(b);
    }
    grid.append(row);
  }
  boardStage.append(grid);
}

function buildRack() {
  const [W, Hh] = R.rack.size;
  rackStage.style.width = px(W); rackStage.style.height = px(Hh);
  rackStage.append(img('rack-back', W, Hh));                                 // L5
  rackLayer = document.createElement('div'); rackLayer.className = 'layer'; // L6
  rackLayer.style.pointerEvents = 'none';
  rackStage.append(rackLayer);
  const front = img('rack-front', W, Hh); front.style.zIndex = 5;            // L7 occluding ledge
  rackStage.append(front);
}

function renderBoardTiles() {
  tileLayer.replaceChildren();
  state.board.forEach((t, i) => {
    const b = cells[i];
    const label = `${cellName(i)}${BONUS[i] ? ', ' + NAMES[BONUS[i]] : ''}${t ? `, ${t.ch}${t.blank ? ' (blank)' : ''}` : ', empty'}`;
    b.setAttribute('aria-label', label);
    if (t) tileLayer.append(boardTileEl(t, i));
  });
}

function renderRack() {
  rackLayer.replaceChildren();
  const T = R.rack.tile;
  state.rack.forEach((t, s) => {
    if (!t) return;
    const [ox, oy] = R.rack.slots[s];
    const b = document.createElement('button');
    b.className = 'rtile' + (state.sel === s ? ' lift' : '');
    b.setAttribute('aria-label', t.blank ? 'Blank tile' : `${t.ch}, ${VALUES[t.ch]} point${VALUES[t.ch] === 1 ? '' : 's'}`);
    b.setAttribute('aria-pressed', state.sel === s);
    place(b, ox + T.offset[0], oy + T.offset[1], T.size[0], T.size[1]);
    b.append(img(sprite('rack-tile', t)));
    b.firstChild.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%';
    // The ledge hides the bottom of the face: centre the engraving on the visible part
    const vis = T.face.map(p => [p[0] - T.offset[0], Math.min(p[1], R.rack.ledge_top - oy - 4) - T.offset[1]]);
    b.append(faceEl(t.blank ? '' : t.ch, t.blank, vis));
    if (state.sel === s) b.querySelector('.face').style.boxShadow = 'inset 0 0 0 5px #e0b64a';
    b.dataset.s = s;
    b.addEventListener('pointerdown', e => startDrag(e, s));
    b.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(s); cells[CENTER].focus(); } });
    rackLayer.append(b);
  });
}

// ---------------------------------------------------------------- layout
function layout() {
  const vw = innerWidth, vh = innerHeight;
  const [BW, BH] = R.board.size, [RW, RH] = R.rack.size;
  const land = vw > vh && vw >= 900;
  let bw, rw;
  if (land) {
    bw = Math.min((vh - 80) * BW / BH, vw - 400);
    rw = Math.min(460, vw - bw - 24 - 14 - 12);   // padding + grid gap
  } else {
    const avail = vh - 64 - 170;               // header, controls, notes
    bw = Math.min(vw - 24, 980);
    rw = Math.min(bw * 0.9, 760);
    const needH = bw * BH / BW + rw * RH / RW;
    if (vw < 600) rw = bw;                       // phones: full-width board and rack, page scrolls
    else if (needH > avail) { const k = avail / needH; bw *= Math.max(k, 0.72); rw = Math.min(rw, bw * 0.9); }
  }
  if (R.attached) {   // 004: one picture split in two; stack edge to edge at one scale
    const availH = land ? vh - 70 : (vw < 600 ? Infinity : vh - 64 - 150);
    bw = Math.min(vw - 24, 1100, availH * BW / (BH + RH));
    rw = bw * RW / BW;
  } else if (LEGIBLE) {   // two pieces, rack centred below the board at k x its width
    const k = vw < 600 ? 0.96 : 0.9, availH = land ? vh - 84 : (vw < 600 ? Infinity : vh - 64 - 164);
    bw = Math.min(vw - 24, 1100, availH / (BH / BW + k * RH / RW));
    rw = bw * k;
  }
  boardScale = bw / BW; rackScale = rw / RW;
  const set = (wrap, stage, s, W, Hh) => { wrap.style.width = px(W * s); wrap.style.height = px(Hh * s); stage.style.transform = `scale(${s})`; };
  set($('#boardwrap'), boardStage, boardScale, BW, BH);
  set($('#rackwrap'), rackStage, rackScale, RW, RH);
  const want = (Math.max(bw / BW, rw / RW)) * devicePixelRatio;
  return want;
}

// ---------------------------------------------------------------- interaction
function announce(t) { $('#live').textContent = t; }
function select(s) { state.sel = state.sel === s ? null : s; renderRack(); }
function onCell(i) {
  const t = state.board[i];
  if (t && state.pending.has(i)) { returnToRack(i); return; }
  if (state.sel != null && !t) { placeFromRack(state.sel, i); }
}
function returnToRack(i) {
  const t = state.board[i]; state.board[i] = null; state.pending.delete(i);
  const s = state.rack.indexOf(null); state.rack[s] = {ch: t.blank ? '?' : t.ch, blank: t.blank};
  renderBoardTiles(); renderRack(); announce(`${t.ch} returned to rack`);
}
function placeFromRack(s, i, then) {
  const t = state.rack[s]; if (!t || state.board[i]) return false;
  state.rack[s] = null; state.sel = null;
  const commit = ch => { state.board[i] = {ch, blank: t.blank}; state.pending.add(i); renderBoardTiles(); renderRack(); announce(`${ch} placed on ${cellName(i)}`); cells[i].focus({preventScroll: true}); then && then(); };
  if (t.blank) pickLetter(ch => commit(ch), () => { state.rack[s] = t; renderRack(); });
  else commit(t.ch);
  return true;
}
function pickLetter(ok, cancel) {
  const p = $('#picker'), box = p.firstElementChild; box.replaceChildren();
  for (let k = 0; k < 26; k++) {
    const b = document.createElement('button'), ch = String.fromCharCode(65 + k);
    b.textContent = ch; b.onclick = () => { p.classList.remove('on'); ok(ch); };
    box.append(b);
  }
  p.onclick = e => { if (e.target === p) { p.classList.remove('on'); cancel(); } };
  p.classList.add('on'); box.firstChild.focus();
}
function gridKey(e, i) {
  const d = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -N, ArrowDown: N}[e.key];
  if (d) { e.preventDefault(); const j = i + d; if (j >= 0 && j < 225 && !(Math.abs(d) === 1 && Math.floor(j / N) !== Math.floor(i / N))) { cells[i].tabIndex = -1; cells[j].tabIndex = 0; cells[j].focus(); } }
}

// Screen -> board cell through the inverse homography. Tiles sit TILE_T above
// the grid plane, so the finger aims at the tile face: shift by half the
// rendered face elevation before inverting.
function cellAtClient(x, y) {
  const r = boardStage.getBoundingClientRect();
  const bx = (x - r.left) / boardScale, by = (y - r.top) / boardScale;
  const [u, v] = H.inv(bx, by);
  const c = Math.floor(u * N), rr = Math.floor(v * N);
  return c >= 0 && c < N && rr >= 0 && rr < N ? rr * N + c : -1;
}

let drag = null;
function startDrag(e, s) {
  e.preventDefault();
  const t = state.rack[s]; if (!t) return;
  const el = e.currentTarget, r = el.getBoundingClientRect();
  drag = {s, t, el, id: e.pointerId, x0: e.clientX, y0: e.clientY, dx: e.clientX - r.left, dy: e.clientY - r.top, moved: false, ghost: null, scale: rackScale, target: rackScale, over: -1, raf: 0, tDown: performance.now()};
  el.setPointerCapture(e.pointerId);
  el.addEventListener('pointermove', moveDrag); el.addEventListener('pointerup', endDrag); el.addEventListener('pointercancel', endDrag);
}
function makeGhost(t) {
  const T = R.board.tile, g = document.createElement('div'); g.className = 'ghost';
  g.style.width = px(T.size[0]); g.style.height = px(T.size[1]);
  g.append(img(sprite('tile', t))); g.firstChild.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%';
  g.append(faceEl(t.blank ? '' : t.ch, t.blank, T.face.map(p => [p[0] - T.offset[0], p[1] - T.offset[1]])));
  document.body.append(g); return g;
}
function moveDrag(e) {
  if (!drag) return;
  if (!drag.moved && Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) < 6) return;
  if (!drag.moved) { drag.moved = true; drag.ghost = makeGhost(drag.t); drag.el.style.visibility = 'hidden'; }
  drag.cx = e.clientX; drag.cy = e.clientY;
  const i = cellAtClient(e.clientX, e.clientY);
  const T = R.board.tile, RT = R.rack.tile;
  // rack face width -> board face width: interpolate scale so the tile grows/shrinks smoothly
  const rackFaceW = rectOf(RT.face)[2] * rackScale, boardFaceW = rectOf(T.face)[2];
  drag.target = i >= 0 ? boardScale : rackFaceW / boardFaceW;
  if (i !== drag.over) { if (drag.over >= 0) cells[drag.over].classList.remove('target'); if (i >= 0 && !state.board[i]) cells[i].classList.add('target'); drag.over = i; }
  if (!drag.raf) drag.raf = requestAnimationFrame(frame);
}
function frame() {
  if (!drag || !drag.ghost) return;
  drag.raf = 0;
  drag.scale += (drag.target - drag.scale) * 0.35;
  const T = R.board.tile, f = rectOf(T.face);
  const fx = (f[0] + f[2] / 2 - T.offset[0]) * drag.scale, fy = (f[1] + f[3] / 2 - T.offset[1]) * drag.scale;
  drag.ghost.style.transform = `translate(${px(drag.cx - fx)},${px(drag.cy - fy - 18 * drag.scale)}) scale(${drag.scale.toFixed(4)})`;
  if (Math.abs(drag.target - drag.scale) > 0.002) drag.raf = requestAnimationFrame(frame);
}
function endDrag(e) {
  if (!drag) return;
  const d = drag; drag = null;
  d.el.removeEventListener('pointermove', moveDrag); d.el.removeEventListener('pointerup', endDrag); d.el.removeEventListener('pointercancel', endDrag);
  if (d.over >= 0) cells[d.over].classList.remove('target');
  if (d.ghost) d.ghost.remove();
  if (!d.moved) { select(d.s); return; }
  d.el.style.visibility = '';
  const i = e.type === 'pointerup' ? cellAtClient(e.clientX, e.clientY) : -1;
  const t1 = performance.now();
  if (i >= 0 && !state.board[i]) placeFromRack(d.s, i, () => requestAnimationFrame(() => { window.__lastDropMs = performance.now() - t1; }));
  else {
    // dropped back on the rack: move to the nearest slot (swap)
    const rr = rackStage.getBoundingClientRect();
    if (e.clientY >= rr.top && e.clientY <= rr.bottom) {
      const x = (e.clientX - rr.left) / rackScale;
      let best = 0; R.rack.slots.forEach((p, k) => { if (Math.abs(p[0] - x) < Math.abs(R.rack.slots[best][0] - x)) best = k; });
      [state.rack[best], state.rack[d.s]] = [state.rack[d.s], state.rack[best]];
    }
    renderRack();
  }
}

// ---------------------------------------------------------------- demo state
function demo() {
  const put = (word, cell, dir) => { let i = 15 * (+cell.slice(1) - 1) + cell.charCodeAt(0) - 65; for (const ch of word) { state.board[i] = {ch, blank: false}; i += dir === 'across' ? 1 : N; } };
  const T = THEMES[EXP];
  if (T && T.words) { T.words.forEach(w => put(...w)); state.rack = [...T.rack].map(ch => ({ch, blank: ch === '?'})); return; }
  put('JADE', 'F8', 'across'); put('CARVE', 'G7', 'down'); put('TILE', 'D11', 'across');
  state.rack = [...'QUETZA', '?'].map(ch => ({ch, blank: ch === '?'}));
}
$('#recall').onclick = () => { [...state.pending].forEach(returnToRack); };
$('#shuffle').onclick = () => { for (let k = state.rack.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [state.rack[k], state.rack[j]] = [state.rack[j], state.rack[k]]; } renderRack(); };
if (THEMES[EXP]) {
  const T = THEMES[EXP], ul = $('#legend'); document.querySelector('header h1').innerHTML = T.title;
  ul.replaceChildren(...T.legend.map(([bg, txt]) => { const li = document.createElement('li'); const i = document.createElement('i'); i.className = 'sw'; i.style.background = bg; li.append(i, txt); return li; }));
}
if (EXP === '005') { const li = document.querySelectorAll('#legend li'); li[1].lastChild.textContent = 'Abalone square: double word'; li[2].lastChild.textContent = 'Obsidian square: triple letter'; const c = document.createElement('li'); c.innerHTML = '<i class="sw" style="background:#cfe3d6"></i>Carved sun face (H8): start, double word'; li[3].after(c); }
if (EXP === '004' || EXP === '005' || THEMES[EXP]) { $('#labels').setAttribute('aria-pressed', 'false'); document.documentElement.style.setProperty('--labels', 0); $('#legend').hidden = false; }
$('#labels').onclick = e => { const on = e.target.getAttribute('aria-pressed') !== 'true'; e.target.setAttribute('aria-pressed', on); document.documentElement.style.setProperty('--labels', on ? 1 : 0); };
$('#empty').onclick = e => { if (state.rack.some(Boolean)) { state.saved = state.rack; state.rack = Array(7).fill(null); e.target.textContent = 'Refill rack'; } else { state.rack = state.saved || state.rack; e.target.textContent = 'Empty rack'; } state.sel = null; renderRack(); };

// ---------------------------------------------------------------- boot
(async () => {
  R = await (await fetch(`${DIR}/registration.json`)).json();
  const next = EXPS[(EXPS.indexOf(EXP) + 1) % EXPS.length];
  const xb = $('#exp'); xb.textContent = THEMES[next] ? 'Show ' + next[0].toUpperCase() + next.slice(1) : 'Show experiment ' + next;
  const nextBoards = next === '005' || /^[a-z]/.test(next), keep60 = BOARDS && !LEGIBLE && nextBoards ? '-60' : '';
  xb.onclick = () => { if (params.get('exp')) { const q = new URLSearchParams(location.search); q.set('exp', next); location.search = q; } else { location.hash = 'exp-' + next + keep60; location.reload(); } };
  const vb = $('#view');
  if (BOARDS) {
    vb.hidden = false; vb.textContent = LEGIBLE ? 'View: overhead (switch to 60°)' : 'View: 60° seated (switch to overhead)';
    vb.setAttribute('aria-label', LEGIBLE ? 'Switch to the 60 degree seated view' : 'Switch to the overhead view');
    vb.onclick = () => { if (params.get('exp') || params.get('view')) { const q = new URLSearchParams(location.search); if (LEGIBLE) q.set('view', '60'); else q.delete('view'); location.search = q; } else { location.hash = 'exp-' + EXP + (LEGIBLE ? '-60' : ''); location.reload(); } };
  }
  $('.badge').textContent = 'Rendering lab ' + EXP + (BOARDS ? (LEGIBLE ? ' · overhead' : ' · 60°') : '');
  const g = R.board.grid; H = homography([g.tl, g.tr, g.br, g.bl]);
  const want = layout();
  tier = R.atlas ? 2 : params.get('tier') ? +params.get('tier') : (want > 0.62 ? 2 : 1);
  if (R.atlas) await unpackAtlas(R.atlas);
  if (params.get('state') === 'empty') state.rack = Array(7).fill(null); else demo();
  if (params.get('board') === 'empty') state.board.fill(null);
  buildBoard(); buildRack(); layout(); renderBoardTiles(); renderRack();
  addEventListener('resize', layout);
  const imgs = [...document.images];
  await Promise.all(imgs.map(i => i.decode().catch(() => {})));
  const t1 = performance.now();
  const res = performance.getEntriesByType('resource');
  const bytes = res.reduce((a, r) => a + (r.transferSize || r.encodedBodySize || 0), 0);
  const uniq = new Map(); imgs.forEach(i => uniq.set(i.currentSrc, i.naturalWidth * i.naturalHeight * 4));
  document.querySelectorAll('.inlay').forEach(d => uniq.set(d.style.backgroundImage, 0));
  const decoded = [...uniq.values()].reduce((a, b) => a + b, 0);
  window.__cellAtClient = cellAtClient;
  window.__fwdClient = (u, v) => { const r = boardStage.getBoundingClientRect(), [x, y] = H.fwd(u, v); return [r.left + x * boardScale, r.top + y * boardScale]; };
  window.__lab = {readyMs: t1 - t0, bytes, decodedBytes: decoded, tier, fmt: FMT, dom: document.querySelectorAll('*').length};
  $('#stats').textContent = `Measured here: ready in ${(t1 - t0).toFixed(0)} ms · ${(bytes / 1024).toFixed(0)} KB transferred · ~${(decoded / 1048576).toFixed(1)} MB decoded (main layers) · ${tier}x ${FMT.toUpperCase()} assets · experiment ${EXP}`;
  document.body.dataset.ready = '1';
  initTilt();
})();

// ---------------------------------------------------------------- tilt (phones and tablets only)
// Device motion moves the whole picture a few px and the tiles a little more (they stand
// above the surface), and slides a soft specular glint across the stone, masked to the
// render's own alpha. Only translations: getBoundingClientRect() already includes them,
// so cellAtClient() and the clipped square buttons stay exact while it moves.
// Off on desktop, off with prefers-reduced-motion, off when the player turns it off.
function initTilt() {
  const touch = matchMedia('(hover: none) and (pointer: coarse)').matches || params.get('tilt') === 'force';
  if (!touch || !('DeviceOrientationEvent' in window)) return;
  const btn = $('#tilt'), reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const needsAsk = typeof DeviceOrientationEvent.requestPermission === 'function';   // iOS 13+
  let on = false, listening = false, base = null, cur = [0, 0], tgt = [0, 0], raf = 0;
  const wraps = [$('#boardwrap'), $('#rackwrap')], extra = [tileLayer, rackLayer];
  const glints = [boardStage, rackStage].map((st, k) => {
    const g = document.createElement('div'); g.className = 'glint';
    const m = `url(${src(k ? 'rack-back' : 'board')})`; g.style.webkitMaskImage = g.style.maskImage = m;
    st.insertBefore(g, k ? st.lastChild : st.lastChild);   // above tiles, below the square buttons / ledge
    return g;
  });
  btn.hidden = false;
  const MAXD = 14, SHIFT = 4, TILE = 2;   // degrees of usable tilt; px of picture shift; extra px for tiles
  function onOri(e) {
    if (e.beta == null) return;
    const a = (screen.orientation && screen.orientation.angle) || window.orientation || 0;
    let x = e.gamma, y = e.beta;
    if (a === 90) [x, y] = [e.beta, -e.gamma]; else if (a === -90 || a === 270) [x, y] = [-e.beta, e.gamma]; else if (a === 180) [x, y] = [-e.gamma, -e.beta];
    if (!base) base = [x, y];
    base[0] += (x - base[0]) * 0.01; base[1] += (y - base[1]) * 0.01;   // slowly re-centre on however the device is held
    const cl = v => Math.max(-1, Math.min(1, v / MAXD));
    tgt = [cl(x - base[0]), cl(y - base[1])];
    if (!raf) raf = requestAnimationFrame(step);
  }
  function apply(v) {
    wraps.forEach(w => { w.style.transform = v ? `translate3d(${(v[0] * SHIFT).toFixed(2)}px,${(v[1] * SHIFT).toFixed(2)}px,0)` : ''; });
    extra.forEach(l => { l.style.transform = v ? `translate3d(${(v[0] * TILE / boardScale).toFixed(2)}px,${(v[1] * TILE / boardScale).toFixed(2)}px,0)` : ''; });
    glints.forEach(g => { g.style.opacity = v ? 1 : 0; if (v) g.style.backgroundPosition = `${(50 - v[0] * 45).toFixed(1)}% ${(35 - v[1] * 40).toFixed(1)}%`; });
  }
  function step() {
    raf = 0;
    cur = cur.map((c, k) => c + (tgt[k] - c) * 0.18);
    apply(cur);
    if (Math.abs(tgt[0] - cur[0]) + Math.abs(tgt[1] - cur[1]) > 0.002) raf = requestAnimationFrame(step);
  }
  function listen(v) {
    if (v === listening) return; listening = v;
    if (v) addEventListener('deviceorientation', onOri); else { removeEventListener('deviceorientation', onOri); base = null; cur = [0, 0]; apply(null); }
  }
  function set(v, remember) {
    on = v && !reduce.matches; btn.setAttribute('aria-pressed', on);
    btn.textContent = on ? 'Tilt effect: on' : 'Tilt effect: off';
    if (remember) try { localStorage.setItem('tileTilt', v ? 'on' : 'off'); } catch (_) {}
    listen(on);
  }
  btn.onclick = async () => {
    if (on) return set(false, true);
    if (needsAsk) { try { if (await DeviceOrientationEvent.requestPermission() !== 'granted') return set(false, false); } catch (_) { return set(false, false); } }
    set(true, true);
  };
  reduce.addEventListener?.('change', () => set(on || (!reduce.matches && saved === 'on'), false));
  let saved = null; try { saved = localStorage.getItem('tileTilt'); } catch (_) {}
  // Android and others start on by default; iOS needs one tap (its permission prompt must come from a gesture)
  set(saved !== 'off' && !needsAsk, false);
  if (reduce.matches) btn.title = 'Off because your device asks for reduced motion';
  window.__tilt = {apply, set};
}
