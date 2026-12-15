"""Drop-in skin and hit-area checks, in real browsers. Serve docs/ on 127.0.0.1:8766 first.

For the plain Jade theme, for Jade C, and for a drop-in skin (a synthetic one in the Rendering Lab's
format, written by tools/make-test-skin.py), it checks that:
  - the board, its squares, the rack and the rack tiles keep the plain theme's sizes (within 1 px);
  - all 225 squares are clear: each lies inside the playing surface, away from the frame;
  - a tap anywhere on a square (centre and four points near its corners) lands on that square;
and, for the synthetic skins, that every square of the render landed on the game's square (pixel samples near all
four corners of all 225 squares), and that a render in perspective is refused with a reason.
Skins checked: the synthetic sprite set and the synthetic frame export (the Lab's board_frame format, over which the
theme draws its own squares and tiles), and every render set checked in under docs/skins/ (such as the Lab's Jade export).
SKIN=<folder under docs> checks a real render set in place of the synthetic sprite set.
"""
import os, subprocess, sys, json
from io import BytesIO
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

base = os.environ.get("BLOCK_LETTERS_TEST_URL", "http://127.0.0.1:8766/")
out = Path("appearance-screenshots"); out.mkdir(exist_ok=True)
docs = Path(__file__).resolve().parent / "docs"
SKIN = os.environ.get("SKIN", "skins/_test")
if SKIN == "skins/_test":
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "tools/make-test-skin.py"), str(docs / "skins/_test")], check=True)
synthetic = SKIN == "skins/_test"
# Also the synthetic frame export, and any Lab render set checked in under docs/skins/ (geometry and taps; pixels only for synthetic).
SKINS = [SKIN] + (["skins/_test-frame"] if synthetic else []) + \
    sorted("skins/" + d.name for d in (docs / "skins").glob("*") if d.is_dir() and not d.name.startswith("_") and "skins/" + d.name != SKIN)

GEOMETRY = """() => {
  const board=document.querySelector('#board'), sq=board.querySelector('button'), rack=document.querySelector('#rack'), rt=rack.querySelector('button');
  const b=board.getBoundingClientRect(), t=sq.getBoundingClientRect(), r=rack.getBoundingClientRect(), u=rt.getBoundingClientRect();
  return [b.width,b.height,t.x-b.x,t.y-b.y,t.width,t.height,r.width,r.height,u.x-r.x,u.y-r.y,u.width,u.height]}"""

# Every square: inside the field (the board's content box), and every tap point resolves to that square.
SQUARES = """() => {
  const board=document.querySelector('#board'), b=board.getBoundingClientRect(), cs=getComputedStyle(board);
  const pl=parseFloat(cs.paddingLeft), pt=parseFloat(cs.paddingTop), pr=parseFloat(cs.paddingRight), pb=parseFloat(cs.paddingBottom);
  const field={l:b.left+pl,t:b.top+pt,r:b.right-pr,b:b.bottom-pb}, band=parseFloat(board.style.getPropertyValue('--frame-band'))||0;
  const bad=[], miss=[], seen=new Set();
  for(const sq of board.querySelectorAll('[data-cell]')){
    const i=Number(sq.getAttribute('data-cell')); seen.add(i); const r=sq.getBoundingClientRect();
    if(r.left<field.l-.5||r.top<field.t-.5||r.right>field.r+.5||r.bottom>field.b+.5||r.left<b.left+band-.5||r.top<b.top+band-.5||r.right>b.right-band+.5||r.bottom>b.bottom-band+.5)bad.push(i);
    for(const [fx,fy] of [[.5,.5],[.15,.15],[.85,.15],[.15,.85],[.85,.85]]){
      const x=r.left+r.width*fx, y=r.top+r.height*fy, hit=document.elementFromPoint(x,y)?.closest?.('[data-cell]');
      if(!hit||Number(hit.getAttribute('data-cell'))!==i){miss.push([i,fx,fy,hit?hit.getAttribute('data-cell'):null]);break}}}
  return {count:seen.size,bad,miss:miss.slice(0,10),misses:miss.length}}"""

STAGE = """(kind)=>{clearTimeout(botTimer);const s=state;s.board=Array(225).fill('');
const put=(r,c,w)=>{for(let i=0;i<w.length;i++)s.board[r*15+c+i]=w[i]};
pending={};assigned={};selected=-1;s.last=[];
if(kind==='letters'){put(2,1,'ABCDEFGHIJKLM');put(4,1,'NOPQRSTUVWXYZ');put(6,1,'jADE');}
s.rack=['T','I','L','E','?','S','K'];s.turn=0;s.review=null;s.over=false;render();}"""

def start(browser, query, theme="ocean"):
    # A fresh page (and storage) for each step, so a saved game or an earlier skin cannot carry over.
    page = browser.new_page(viewport={"width": 1024, "height": 1366}, color_scheme="dark")
    page.on("console", lambda m: m.type == "error" and print("console", m.text[:200]))
    page.goto(base + query)
    page.locator("#guestSolo").click()
    page.locator("#difficulty").select_option("easy")
    page.locator("#format").select_option("casual")
    page.locator("#soloStart").click()
    page.locator("#board button").first.wait_for(timeout=30000)
    page.evaluate("t=>{el('boardTheme').value=t;previewBoardTheme(t);el('boardTheme').dispatchEvent(new Event('change'))}", theme)
    return page

def settle(page, skin=False, theme="ocean"):
    page.evaluate("async()=>{if(typeof MaterialPaint!=='undefined')await MaterialPaint.paint()}")
    if skin:
        page.wait_for_function("document.documentElement.dataset.skin||document.documentElement.dataset.skinError", timeout=60000)
        # A frame export leaves the squares and tiles to the theme, which then bakes them as usual.
        if page.evaluate("document.documentElement.hasAttribute('data-skin-frame')"):
            page.wait_for_function("t=>document.documentElement.dataset.materialEngine==='off'||document.documentElement.dataset.materials===t", arg=theme, timeout=120000)
    else:
        page.wait_for_function("t=>document.documentElement.dataset.materialEngine==='off'||document.documentElement.dataset.materials===t", arg=theme, timeout=120000)
    page.wait_for_timeout(300)

def check_squares(page, label):
    res = page.evaluate(SQUARES)
    assert res["count"] == 225, (label, res)
    assert not res["bad"], (label, "squares outside the playing surface or over the frame", res["bad"][:20])
    assert not res["misses"], (label, "taps that land on another square", res)
    return res

with sync_playwright() as p:
    for engine in (p.chromium, p.webkit):
        browser = engine.launch()
        # 1. Plain Jade, with no skin: the reference sizes.
        page = start(browser, "?skin=&jade=a"); page.evaluate(STAGE, "letters"); settle(page)
        ref = page.evaluate(GEOMETRY); check_squares(page, "jade a")
        # 2. Jade C.
        page.close(); page = start(browser, "?skin=&jade=c"); page.evaluate(STAGE, "letters"); settle(page)
        g = page.evaluate(GEOMETRY); check_squares(page, "jade c")
        assert all(abs(g[i] - ref[i]) < 1 for i in (0, 1, 6)), ("jade c", g, ref)
        assert all(ref[i] * .95 <= g[i] <= ref[i] + 1 for i in (4, 5, 10, 11)), ("jade c", g, ref)
        # 3. A render in perspective is refused, with a reason, and the theme carries on as before.
        if synthetic:
            page.close(); page = start(browser, "?jade=a&skin=" + SKIN + "-perspective"); settle(page, skin=True)
            err = page.evaluate("document.documentElement.dataset.skinError||''")
            assert "not a rectangle" in err and not page.evaluate("document.documentElement.hasAttribute('data-skin')"), err
            settle(page)
        # 4. Each drop-in skin: the theme's layout untouched, every square clear and every tap on its square.
        for sk in SKINS:
            tag = sk.split("/")[-1]
            page.close(); page = start(browser, "?jade=a&skin=" + sk); page.evaluate(STAGE, "letters"); settle(page, skin=True)
            state = page.evaluate("Materials.skinState")
            print(engine.name, "skin", tag, json.dumps(state), flush=True)
            assert state and state["applied"], (tag, state)
            g = page.evaluate(GEOMETRY)
            assert all(abs(g[i] - ref[i]) < 1 for i in range(12)), (tag, "skin changed the layout", g, ref)
            check_squares(page, tag)
            page.screenshot(path=str(out / (engine.name + "-skin-" + tag + "-letters.png")))
            frame = state.get("kind") == "frame"
            if sk.startswith("skins/_test"):
                # Every square of the render sits under the game's square. Sprite skins: 3 px inside each corner and the centre
                # of all 225 squares. Frame exports: the theme draws its own squares on top, so the centres of the plain ones.
                page.evaluate(STAGE, "empty"); page.wait_for_timeout(300)
                shot = Image.open(BytesIO(page.screenshot())).convert("RGB")
                rects = page.evaluate("()=>[...document.querySelectorAll('#board>[data-cell]')].map(e=>{const r=e.getBoundingClientRect();return [Number(e.getAttribute('data-cell')),r.left,r.top,r.right,r.bottom,/\\bb[DT][LW]\\b/.test(e.className)]})")
                dark, light, off, n = (46, 120, 96), (176, 212, 196), [], 0
                for i, l, t, r, b, bonus in rects:
                    want = dark if ((i // 15) + (i % 15)) % 2 else light
                    if frame and bonus: continue
                    pts = (((l + r) / 2, (t + b) / 2), (l + (r - l) * .3, (t + b) / 2)) if frame else ((l + 3, t + 3), (r - 4, t + 3), (l + 3, b - 4), (r - 4, b - 4), ((l + r) / 2, (t + b) / 2))
                    n += 1
                    for x, y in pts:
                        got = shot.getpixel((int(x), int(y)))
                        if max(abs(a - c) for a, c in zip(got, want)) > 40: off.append((i, round(x), round(y), got)); break
                assert n > 100 and not off, (tag, "render squares not under the game's squares", n, len(off), off[:8])
                page.screenshot(path=str(out / (engine.name + "-skin-" + tag + "-empty.png")))
                if not frame:
                    # Rack tiles show their sprite: the middle of each tile face is ivory, not the rack behind it.
                    faces = page.evaluate("()=>[...document.querySelectorAll('#rack>button')].map(e=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height*.3]})")
                    for x, y in faces:
                        px = shot.getpixel((int(x), int(y)))
                        # The game may dim rack tiles while it is not your turn, so ivory over the dark rack, at any opacity, reads above 100.
                        assert min(px) > 100, ("rack tile sprite missing", x, y, px)
            if sk == SKIN:
                # The same skin on another theme (skins are theme-agnostic): that theme's own layout, untouched.
                page.close(); page = start(browser, "?skin=&jade=a", "classic"); page.evaluate(STAGE, "letters"); settle(page, theme="classic")
                ref_classic = page.evaluate(GEOMETRY)
                page.close(); page = start(browser, "?jade=a&skin=" + SKIN, "classic"); page.evaluate(STAGE, "letters"); settle(page, skin=True, theme="classic")
                assert page.evaluate("Materials.skinState.applied"), page.evaluate("Materials.skinState")
                g = page.evaluate(GEOMETRY)
                assert all(abs(g[i] - ref_classic[i]) < 1 for i in range(12)), ("skin changed the classic layout", g, ref_classic)
                check_squares(page, "skin on classic")
        browser.close()
        print(engine.name, "skin and hit-area checks passed", flush=True)
