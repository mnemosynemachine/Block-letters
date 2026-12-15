"""Rendering Lab boards: every board, both views, phone and iPad sizes, Chromium and WebKit.

For each board and view it checks, in a real browser:
- all 225 squares: five points inside each painted square (centre and near each corner) hit that square's button;
- tiles: with a tile on every square, each tile's centre maps back (inverse homography) to its own square and is not covered;
- rack: each of the seven tiles sits on its slot and is the element under its centre; seated racks sit directly under the board;
- drag and drop from the rack, and tap-to-place, land on the intended square;
- the board and rack fit the screen width.
Screenshots go to lab-screenshots/. Run against the static docs directory (see .github/workflows/lab-boards.yml).
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, os, sys

base = os.environ.get("BLOCK_LETTERS_TEST_URL", "http://127.0.0.1:8766/")
out = Path("lab-screenshots"); out.mkdir(exist_ok=True)
engines = os.environ.get("LAB_ENGINES", "chromium,webkit").split(",")
SIZES = [("phone", {"width": 390, "height": 844}, 3, True), ("ipad", {"width": 1024, "height": 1366}, 2, False)]
failures = []
results = {}

HELPERS = r"""
window.__lab = {
  inv(H){const [a,b,c,d,e,f,g,h]=H;const m=[[a,b,c],[d,e,f],[g,h,1]];
    const A=m[0][0],B=m[0][1],C=m[0][2],D=m[1][0],E=m[1][1],F=m[1][2],G=m[2][0],Hh=m[2][1],I=m[2][2];
    const det=A*(E*I-F*Hh)-B*(D*I-F*G)+C*(D*Hh-E*G);
    const r=[[(E*I-F*Hh)/det,(C*Hh-B*I)/det,(B*F-C*E)/det],[(F*G-D*I)/det,(A*I-C*G)/det,(C*D-A*F)/det],[(D*Hh-E*G)/det,(B*G-A*Hh)/det,(A*E-B*D)/det]];
    return (x,y)=>{const w=r[2][0]*x+r[2][1]*y+r[2][2];return [(r[0][0]*x+r[0][1]*y+r[0][2])/w,(r[1][0]*x+r[1][1]*y+r[1][2])/w]}},
  geo(){const reg=labBoards.registration(),g=reg.board.grid,H=labBoards.homography(g.tl,g.tr,g.br,g.bl);
    const b=document.getElementById('board'),r=b.getBoundingClientRect(),k=r.width/reg.board.size[0];
    return {reg,H,r,k,toClient:(u,v)=>{const [x,y]=labBoards.apply(H,u,v);return [r.left+x*k,r.top+y*k]},inv:this.inv(H)}},
  cellCenter(i){const G=this.geo();return G.toClient((i%15+.5)/15,(Math.floor(i/15)+.5)/15)},
  squares(){const G=this.geo(),bad=[];const pts=[[.5,.5],[.14,.14],[.86,.14],[.86,.86],[.14,.86]];
    for(let i=0;i<225;i++){const c=i%15,r=Math.floor(i/15);
      for(const [fu,fv] of pts){const [x,y]=G.toClient((c+fu)/15,(r+fv)/15);const e=document.elementFromPoint(x,y)?.closest?.('#board>[data-cell]');
        if(!e||e.getAttribute('data-cell')!==String(i)){bad.push([i,fu,fv,Math.round(x),Math.round(y),e?.getAttribute('data-cell')??null]);break}}}
    return bad},
  sprite(el){
    if(!el)return false;
    const own=getComputedStyle(el),s=getComputedStyle(el,'::before');
    // WebKit reports an empty opacity for some pseudo-elements; empty means the default, 1.
    const op=v=>v===''?1:Number(v);
    return own.visibility==='visible'&&own.display!=='none'&&op(own.opacity)>0&&s.content!=='none'&&s.backgroundImage!=='none'&&parseFloat(s.width)>0&&parseFloat(s.height)>0&&op(s.opacity)>0&&s.visibility==='visible';
  },
  spriteWhy(el){
    if(!el)return 'no element';
    const own=getComputedStyle(el),s=getComputedStyle(el,'::before');
    return JSON.stringify({cls:el.className,vis:own.visibility,disp:own.display,op:own.opacity,content:s.content,img:(s.backgroundImage||'').slice(-30),w:s.width,h:s.height,bop:s.opacity,bvis:s.visibility});
  },
  blankLetter(el,letter){
    if(!el||el.dataset.labLetter!==letter||!this.sprite(el))return false;
    const s=getComputedStyle(el,'::after');
    return s.content.replace(/^['"]|['"]$/g,'')===letter&&s.display==='grid'&&parseFloat(s.width)>0&&parseFloat(s.height)>0&&parseFloat(s.fontSize)>0&&(s.opacity===''?1:Number(s.opacity))>0&&Number(s.zIndex)>Number(getComputedStyle(el,'::before').zIndex);
  },
  tiles(){const G=this.geo(),bad=[];const tiles=[...document.querySelectorAll('#board>.tile')];
    for(const t of tiles){const i=+t.getAttribute('data-cell'),q=t.getBoundingClientRect(),cx=q.left+q.width/2,cy=q.top+q.height/2;
      const [u,v]=G.inv((cx-G.r.left)/G.k,(cy-G.r.top)/G.k),cell=Math.floor(15*v)*15+Math.floor(15*u);
      const top=document.elementFromPoint(cx,cy)?.closest?.('#board>[data-cell]');
      const fx=getComputedStyle(t).getPropertyValue('--fx'),sp=getComputedStyle(t,'::before'),sw=parseFloat(sp.width),img=sp.backgroundImage;
      if(cell!==i||top!==t||fx===''||!this.sprite(t)||!(Math.abs(sw-G.reg.board.tile.size[0])<1)||!img.includes('tiles')||(t.classList.contains('assignedBlank')&&!this.blankLetter(t,t.textContent.trim().toUpperCase())))bad.push([i,cell,top?.getAttribute('data-cell')??null,fx,sw,img.slice(-24)])}
    return {count:tiles.length,bad}},
  rack(){const reg=labBoards.registration(),R=reg.rack,rk=document.getElementById('rack'),rr=rk.getBoundingClientRect(),s=rr.width/R.size[0];
    const f=R.tile.face,fx=(Math.min(...f.map(p=>p[0]))+Math.max(...f.map(p=>p[0])))/2,fy=(Math.min(...f.map(p=>p[1]))+Math.max(...f.map(p=>p[1])))/2,bad=[];
    const kids=[...rk.children];
    kids.forEach((b,n)=>{const q=b.getBoundingClientRect(),cx=q.left+q.width/2,cy=q.top+q.height/2;
      const ex=rr.left+(R.slots[n][0]+fx)*s,ey=rr.top+(R.slots[n][1]+fy)*s,top=document.elementFromPoint(cx,cy);
      const sp=getComputedStyle(b,'::before'),sw=parseFloat(sp.width);
      if(Math.abs(cx-ex)>1.5||Math.abs(cy-ey)>1.5||top!==b||!this.sprite(b)||!(Math.abs(sw-R.tile.size[0])<1)||!sp.backgroundImage.includes('rack-tiles'))bad.push([n,Math.round(cx-ex),Math.round(cy-ey),top?.id||top?.tagName,sw])});
    const b=document.getElementById('board'),br=b.getBoundingClientRect();
    return {count:kids.length,bad,rack:[rr.left,rr.top,rr.width,rr.height],board:[br.left,br.top,br.width,br.height],attached:!!reg.layout.attached,vw:document.documentElement.clientWidth}},
};
"""

def wait_ready(page, board, view):
    page.wait_for_function("([b,v])=>labBoards.state.ready&&labBoards.state.board===b&&labBoards.state.view===v", arg=[board, view], timeout=20000)
    page.evaluate("()=>Promise.all(labBoards.images().map(u=>new Promise((r,reject)=>{const i=new Image();i.onload=()=>i.naturalWidth?r():reject(Error(u));i.onerror=()=>reject(Error(u));i.src=u})))")
    page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    page.wait_for_timeout(120)

def touch_drag(page, engine_name, native_touch, sx, sy, tx, ty):
    if engine_name == "chromium" and native_touch:
        cdp = page.context.new_cdp_session(page)
        try:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": sx, "y": sy, "id": 1}]})
            for step in range(1, 9):
                q = step/8
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": sx+(tx-sx)*q, "y": sy+(ty-sy)*q, "id": 1}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        finally:
            cdp.detach()
    else:
        page.evaluate("""([sx,sy,tx,ty])=>{
          const source=document.elementFromPoint(sx,sy);
          if(!source)throw Error('touch source unavailable');
          const send=(type,x,y,active)=>{
            const t={identifier:1,target:source,clientX:x,clientY:y};
            const e=new Event(type,{bubbles:true,cancelable:true});
            Object.defineProperties(e,{touches:{value:active?[t]:[]},changedTouches:{value:[t]}});
            source.dispatchEvent(e);
          };
          send('touchstart',sx,sy,true);
          for(let i=1;i<=8;i++)send('touchmove',sx+(tx-sx)*i/8,sy+(ty-sy)*i/8,true);
          send('touchend',tx,ty,false);
        }""",[sx,sy,tx,ty])

def my_turn(page):
    page.wait_for_function("()=>{const r=document.getElementById('rack');return r&&!r.hidden&&r.children.length>=7&&typeof state!=='undefined'&&state&&state.turn===0}", timeout=30000)

def settle(page):
    # render() replays the tiles' arrival animation; let it finish before a rack click.
    wait_true(page, "()=>!document.getAnimations().some(a=>a.playState==='running'&&a.effect?.target?.closest?.('#rack,#board'))", 2000)

def wait_true(page, js, timeout=1500):
    try:
        page.wait_for_function(js, timeout=timeout); return True
    except Exception:
        return False

def check(cond, what):
    if not cond:
        failures.append(what); print("FAIL", what, flush=True)
    return cond

def check_picker_gaps(page):
    page.click("#appearance")
    def option(name):
        return page.locator(f'#labBoardOptions [data-lab-board="{name}"]')
    option("jade").hover()
    page.wait_for_function("document.documentElement.dataset.lab==='jade'", timeout=15000)
    page.evaluate("""() => {
      window.previewHistory=[]
      window.previewObserver=new MutationObserver(changes=>{
        for(const change of changes)previewHistory.push(change.oldValue)
      })
      previewObserver.observe(document.documentElement,{attributes:true,attributeOldValue:true,attributeFilter:['data-lab']})
    }""")
    for src,dst,horizontal in [('jade','murano',True),('murano','basilica',False)]:
        a,b=option(src).bounding_box(),option(dst).bounding_box()
        x=(a['x']+a['width']+b['x'])/2 if horizontal else a['x']+a['width']/2
        y=a['y']+a['height']/2 if horizontal else (a['y']+a['height']+b['y'])/2
        page.mouse.move(x,y,steps=6)
        page.wait_for_timeout(300)
        assert page.evaluate('document.documentElement.dataset.lab')==src
        option(dst).hover()
        page.wait_for_function("id=>document.documentElement.dataset.lab===id",arg=dst,timeout=15000)
    assert page.evaluate("()=>{previewObserver.disconnect();return !previewHistory.includes('alhambra') && labBoards.state.board==='alhambra'}")
    page.hover('#labBoardLabel')
    page.wait_for_function("labBoards.state.ready && document.documentElement.dataset.lab==='alhambra'")
    page.keyboard.press("Escape")
    page.locator("#preferences").wait_for(state="hidden")

def check_board_retry(browser):
    page = browser.new_page(viewport={"width":390,"height":844}, service_workers="block")
    page.set_default_timeout(15000)
    try:
        # A legacy preference and a failed initial download must never expose Walnut.
        page.add_init_script("localStorage.setItem('tile-error:lab-board','off')")
        first = "**/boards/alhambra/overhead/tiles.webp"
        page.route(first, lambda route: route.abort())
        page.goto(base)
        page.click("#guestSolo")
        page.click("#soloStart")
        page.wait_for_selector("#boardRetry")
        assert not page.locator("#board").is_visible() and not page.locator("#rack").is_visible()
        page.unroute(first)
        page.click("#boardRetry")
        my_turn(page)
        wait_ready(page, "alhambra", "overhead")
        page.evaluate("""()=>{clearDraft();state.board.fill('');state.rack[0]='?';selected=0;render();chooseBlank(112);assignBlank('Z')}""")
        assert page.evaluate("draft()[0][1]==='z'")
        # Keep the painted surface, its hit geometry and the draft on failure.
        next_asset = "**/boards/jade/seated/rack-tiles.webp"
        page.route(next_asset, lambda route: route.abort())
        page.evaluate("labBoards.choose('jade','seated')")
        page.wait_for_selector("#boardRetry")
        assert page.evaluate("document.documentElement.dataset.lab==='alhambra' && labBoards.state.ready && draft()[0][1]==='z'")
        page.unroute(next_asset)
        page.click("#boardRetry")
        wait_ready(page, "jade", "seated")
        assert page.evaluate("draft()[0][1]==='z' && document.getElementById('boardNotice').hidden")
    finally:
        page.close()

def run_size(browser, engine_name, size_name, viewport, dpr, touch):
    page = browser.new_page(viewport=viewport, device_scale_factor=dpr, has_touch=touch)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base)
    page.evaluate(HELPERS)
    # Default for a new player: Alhambra, overhead.
    page.wait_for_function("labBoards.state.ready", timeout=20000)
    state = page.evaluate("labBoards.state")
    check(state["board"] == "alhambra" and state["view"] == "overhead", f"{engine_name} {size_name}: default is {state}")
    try:
        page.evaluate("guestMode=true;mode('solo')")
        page.evaluate("()=>{const d=document.getElementById('difficulty');d.value='easy';d.dispatchEvent(new Event('change',{bubbles:true}));document.getElementById('soloStart').click()}")
        page.locator("#board button").first.wait_for(timeout=30000)
        my_turn(page)
        if touch:
            for expanded in (False, True):
                page.evaluate("(want)=>{if(focusPlay!==want)document.getElementById('focusToggle').click()}", expanded)
                settle(page)
                geometry = page.evaluate("""()=>{const main=document.querySelector('main'),game=document.getElementById('game'),root=document.documentElement,scroller=focusPlay?main:game;scroller.scrollLeft=100;window.scrollTo(100,0);return {rootWidth:root.clientWidth,rootScroll:root.scrollWidth,mainLeft:main.getBoundingClientRect().left,mainRight:main.getBoundingClientRect().right,overflow:getComputedStyle(scroller).overflowX,windowX:window.scrollX}}""")
                check(geometry["rootScroll"] <= geometry["rootWidth"]+1 and abs(geometry["mainLeft"])<=1 and geometry["mainRight"]<=geometry["rootWidth"]+1 and geometry["overflow"]=="hidden" and abs(geometry["windowX"])<=1, f"{engine_name} {size_name}: mobile shell overflow in expanded={expanded}: {geometry}")
                page.evaluate("()=>{document.querySelector('main').scrollLeft=0;document.getElementById('game').scrollLeft=0}")
            page.evaluate("()=>{if(focusPlay)document.getElementById('focusToggle').click()}")
            settle(page)
        if not touch: check_picker_gaps(page)
        # Geometry tests require a deterministic rack. Blank selection is tested
        # separately below, so random blanks cannot block all following checks.
        page.evaluate("()=>{state.board.fill('');state.last=[];state.rack.splice(0,state.rack.length,...'ABCDEFG');render()}")
    except Exception as e:
        check(False, f"{engine_name} {size_name}: could not start a solo game: {str(e)[:300]}")
        page.screenshot(path=str(out / f"error-{engine_name}-{size_name}-start.png"))
        page.close(); return
    for board in page.evaluate("labBoards.boards"):
        for view in ("overhead", "seated"):
            tag = f"{engine_name} {size_name} {board} {view}"
            try:
                page.evaluate("([b,v])=>labBoards.choose(b,v)", [board, view])
                wait_ready(page, board, view)
                page.evaluate("document.getElementById('board').scrollIntoView({block:'start'})")
                page.wait_for_timeout(60)
                # Make the whole board visible for hit tests (a fixed header must not cover it).
                page.evaluate("()=>{const r=document.getElementById('board').getBoundingClientRect();if(r.top<0||r.bottom>innerHeight)window.scrollBy(0,r.top-Math.max(0,(innerHeight-r.height)/2))}")
                page.wait_for_timeout(60)
                res = {}
                bad = page.evaluate("__lab.squares()")
                res["squares"] = 225 - len(bad)
                check(not bad, f"{tag}: squares hit wrong cell {bad[:5]}")
                rack = page.evaluate("__lab.rack()")
                res["rack"] = rack["count"] - len(rack["bad"])
                check(rack["count"] == 7 and not rack["bad"], f"{tag}: rack {rack['count']} tiles, bad {rack['bad']}")
                bl, bt, bw, bh = rack["board"]; rl, rt, rw, rh = rack["rack"]
                check(bl >= -0.5 and bl + bw <= rack["vw"] + 0.5 and rl >= -0.5 and rl + rw <= rack["vw"] + 0.5, f"{tag}: board or rack wider than the screen {rack}")
                if rack["attached"]:
                    check(abs(rt - (bt + bh)) < 1 and abs(rw - bw) < 1 and abs(rl - bl) < 1, f"{tag}: seated rack not directly under the board {rack}")
                else:
                    check(rt >= bt + bh - 1, f"{tag}: overhead rack overlaps the board {rack}")
                page.screenshot(path=str(out / f"{engine_name}-{size_name}-{board}-{view}.png"))
                # Drag a rack tile to a square, then tap-to-place; undo after each.
                drops = []
                for cell in (112, 7, 105, 119, 217):
                    page.evaluate("()=>{selected=-1;render()}")
                    wait_true(page, "()=>!document.querySelector('#board>.tile.draft')")
                    x, y = page.evaluate("i=>__lab.cellCenter(i)", cell)
                    src = page.locator("#rack>button:not(.blank)").nth(1).bounding_box()
                    sx, sy = src["x"] + src["width"] / 2, src["y"] + src["height"] / 2
                    for attempt in (1, 2):
                        under = page.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return e?(e.id||e.tagName)+'.'+[...e.classList].join('.'):null}", [sx, sy])
                        page.mouse.move(sx, sy)
                        page.mouse.down()
                        page.wait_for_timeout(40)
                        for s in range(1, 9):
                            page.mouse.move(sx + (x - sx) * s / 8, sy + (y - sy) * s / 8)
                        ghost = wait_true(page, "()=>__lab.sprite(document.getElementById('dragGhost'))")
                        page.mouse.up()
                        if ghost or attempt == 2:
                            break
                        # Report what was under the pointer, then try the same drag once more.
                        print(f"NOTE {tag}: drag to {cell} did not start (pointer over {under}); trying again", flush=True)
                        page.wait_for_timeout(200)
                        if page.evaluate("()=>!!document.querySelector('#board>.tile.draft')") and not page.locator("#undo").is_disabled():
                            page.locator("#undo").click()
                        src = page.locator("#rack>button:not(.blank)").nth(1).bounding_box()
                        sx, sy = src["x"] + src["width"] / 2, src["y"] + src["height"] / 2
                    check(ghost, f"{tag}: invisible mouse drag ghost (pointer over {under})")
                    placed = page.evaluate("()=>[...document.querySelectorAll('#board>.tile.draft')].map(e=>+e.dataset.cell)")
                    if placed == [cell]:
                        drops.append(cell)
                        if cell == 112 and board in ("alhambra", "murano"):
                            q = page.locator("#board>.tile.draft").bounding_box()
                            page.screenshot(path=str(out / f"drop-{engine_name}-{size_name}-{board}-{view}.png"), clip={"x": max(0, q["x"] - 2 * q["width"]), "y": max(0, q["y"] - 2 * q["height"]), "width": 5 * q["width"], "height": 5 * q["height"]})
                        check(page.evaluate("()=>__lab.sprite(document.querySelector('#board>.tile.draft'))"), f"{tag}: {page.evaluate("()=>__lab.spriteWhy(document.querySelector('#board>.tile.draft'))")} invisible dropped tile at {cell}")
                    else:
                        check(False, f"{tag}: drag to {cell} placed {placed}")
                    if not page.locator("#undo").is_disabled():
                        page.locator("#undo").click()
                res["drops"] = len(drops)
                settle(page)
                page.locator("#rack>button:not(.blank)").nth(2).click()
                x, y = page.evaluate("i=>__lab.cellCenter(i)", 52)
                page.mouse.click(x, y)
                placed = page.evaluate("()=>[...document.querySelectorAll('#board>.tile.draft')].map(e=>+e.dataset.cell)")
                res["tap"] = placed == [52]
                check(placed == [52], f"{tag}: tap-to-place on 52 placed {placed}")
                check(page.evaluate("()=>__lab.sprite(document.querySelector('#board>.tile.draft'))"), f"{tag}: {page.evaluate("()=>__lab.spriteWhy(document.querySelector('#board>.tile.draft'))")} invisible tapped tile")
                if not page.locator("#undo").is_disabled():
                    page.locator("#undo").click()
                # Native touch input in Chromium; DOM touch-event sequences in WebKit
                # (Playwright has no WebKit native swipe API). Verify both directions.
                if board in ("alhambra", "jade"):
                    source = page.locator("#rack>button").nth(0).bounding_box()
                    sx, sy = source["x"] + source["width"]/2, source["y"] + source["height"]/2
                    tx, ty = page.evaluate("i=>__lab.cellCenter(i)", 112)
                    touch_drag(page, engine_name, touch, sx, sy, tx, ty)
                    page.wait_for_timeout(100)
                    placed = page.evaluate("()=>[...document.querySelectorAll('#board>.tile.draft')].map(e=>+e.dataset.cell)")
                    check(placed == [112], f"{tag}: touch drag placement got {placed}")
                    check(page.evaluate("()=>document.getElementById('dragGhost').hidden && document.documentElement.getAttribute('data-tile-drag')!=='true'"), f"{tag}: touch left a stuck ghost")
                    if placed == [112]:
                        check(page.evaluate("()=>__lab.sprite(document.querySelector('#board>.tile.draft'))"), f"{tag}: {page.evaluate("()=>__lab.spriteWhy(document.querySelector('#board>.tile.draft'))")} invisible touch-dropped tile")
                        source = page.locator("#board>[data-cell='112']").bounding_box()
                        touch_drag(page, engine_name, touch, source["x"]+source["width"]/2, source["y"]+source["height"]/2, sx, sy)
                        check(page.evaluate("()=>!document.querySelector('#board>.tile.draft')"), f"{tag}: touch return to rack failed")
                    if not page.locator("#undo").is_disabled():
                        page.locator("#undo").click()
                    if touch:
                        page.touchscreen.tap(sx, sy)
                        page.touchscreen.tap(tx, ty)
                        check(page.evaluate("()=>!!document.querySelector('#board>[data-cell=\\\"112\\\"].draft')"), f"{tag}: native touch tap-to-place failed")
                        if not page.locator("#undo").is_disabled():
                            page.locator("#undo").click()
                # Exercise a real blank selection and its visible letter, not only the game state.
                page.evaluate("()=>{selected=-1;state.rack[0]='?';render()}")
                settle(page)
                page.locator("#rack>button").nth(0).click()
                x,y = page.evaluate("i=>__lab.cellCenter(i)",112)
                page.mouse.click(x,y)
                check(wait_true(page, "()=>{const w=document.getElementById('wild');return !!w&&w.checkVisibility?.()!==false&&w.offsetParent!==null||!!w?.open}", 3000), f"{tag}: blank picker did not open (selected={page.evaluate('()=>selected')}, rack0={page.evaluate('()=>state.rack[0]')}, drafts={page.evaluate('()=>draft().length')})")
                if page.locator("#wild").is_visible():
                    letter = "Z" if view == "seated" else "A"
                    page.locator("#letters button").filter(has_text=letter).click()
                    check(page.evaluate("l=>draft().some(([i,c])=>i===112&&c===l.toLowerCase())",letter), f"{tag}: blank assignment not preserved")
                    check(wait_true(page, f"()=>__lab.blankLetter(document.querySelector('#board>.tile.draft'),'{letter}')"), f"{tag}: assigned blank letter invisible")
                    tile = page.locator("#board>.tile.draft")
                    if tile.count():
                        bb = tile.bounding_box()
                        nx,ny = page.evaluate("i=>__lab.cellCenter(i)",113)
                        page.mouse.move(bb["x"]+bb["width"]/2,bb["y"]+bb["height"]/2)
                        page.mouse.down()
                        page.wait_for_timeout(40)
                        page.mouse.move(nx,ny,steps=8)
                        check(wait_true(page, f"()=>__lab.blankLetter(document.getElementById('dragGhost'),'{letter}')"), f"{tag}: assigned blank drag letter invisible")
                        page.mouse.up()
                        moved = wait_true(page, f"()=>draft().some(([i,c])=>i===113&&c==='{letter.lower()}')&&__lab.blankLetter(document.querySelector('#board>.tile.draft'),'{letter}')")
                        if not moved:
                            detail = page.evaluate("""([x,y])=>{
                              const t=document.querySelector('#board>.tile.draft')
                              return {draft:draft(), projected:labBoards.cellAt(x,y), tile:t?.dataset.cell,
                                      letter:t?.dataset.labLetter, sprite:__lab.spriteWhy(t)}
                            }""", [nx,ny])
                            check(False, f"{tag}: expected blank {letter} at 113, got {detail}")
                if page.locator("#wild").is_visible():
                    page.locator("#wildCancel").click()
                if not page.locator("#undo").is_disabled():
                    page.locator("#undo").click()
                page.evaluate("()=>{state.rack[0]='A';render()}")
                # A tile on every square.
                page.evaluate("()=>{window.__saved=state.board.slice();const L='ABCDEFGHIJKLMNOPQRSTUVWXYZ';for(let i=0;i<225;i++)state.board[i]=i%31===30?'e':L[i%26];render()}")
                page.wait_for_timeout(50)
                tiles = page.evaluate("__lab.tiles()")
                res["tiles"] = tiles["count"] - len(tiles["bad"])
                check(tiles["count"] == 225 and not tiles["bad"], f"{tag}: tiles {tiles['count']}, off-square {tiles['bad'][:5]}")
                if size_name == "ipad" and engine_name == "chromium":
                    page.screenshot(path=str(out / f"{engine_name}-{size_name}-{board}-{view}-full.png"))
                page.evaluate("()=>{state.board.splice(0,225,...window.__saved);render()}")
                results[tag] = res
                print(tag, json.dumps(res), flush=True)
            except Exception as e:
                check(False, f"{tag}: {type(e).__name__}: {str(e)[:300]}")
                page.screenshot(path=str(out / f"error-{engine_name}-{size_name}-{board}-{view}.png"))
    # Bonus tag and legend (Alhambra and two more boards, both views).
    for board in ("alhambra", "jade", "murano"):
        for view in ("overhead", "seated"):
            tag = f"{engine_name} {size_name} {board} {view}"
            try:
                page.evaluate("([b,v])=>labBoards.choose(b,v)", [board, view])
                wait_ready(page, board, view)
                page.evaluate("()=>{const r=document.getElementById('board').getBoundingClientRect();window.scrollBy(0,r.top-Math.max(0,(innerHeight-r.height)/2))}")
                page.wait_for_timeout(60)
                x, y = page.evaluate("i=>__lab.cellCenter(i)", 16)  # B2, double word
                page.mouse.click(x, y)
                page.wait_for_timeout(260)
                shown = page.evaluate("()=>{const t=document.getElementById('labTag');return t&&!t.hidden&&t.classList.contains('show')?t.textContent:''}")
                check(shown.startswith("Double word"), f"{tag}: tag on B2 showed {shown!r}")
                rack = page.locator("#rack").bounding_box(); tg = page.locator("#labTag").bounding_box()
                check(tg and tg["y"] + tg["height"] <= rack["y"], f"{tag}: tag covers the rack {tg} {rack}")
                if engine_name == "chromium":
                    clip = {"x": max(0, tg["x"] - 60), "y": max(0, tg["y"] - 30), "width": min(viewport["width"] - max(0, tg["x"] - 60), tg["width"] + 120), "height": 180}
                    page.screenshot(path=str(out / f"tag-{size_name}-{board}-{view}.png"), clip=clip)
                nx, ny = page.evaluate("i=>__lab.cellCenter(i)", 17)  # C2, plain square
                page.mouse.click(nx, ny)
                page.wait_for_timeout(260)
                check(page.evaluate("()=>document.getElementById('labTag').hidden"), f"{tag}: tag did not close on the next tap")
                # With a tile selected, a tap on a bonus square places the tile (no tag).
                page.evaluate("()=>{selected=-1;render()}")
                settle(page)
                page.locator("#rack>button:not(.blank)").nth(0).click()
                check(page.evaluate("()=>!!document.querySelector('#rack>button.selected')"), f"{tag}: rack tile did not select")
                page.mouse.click(x, y)
                placed = page.evaluate("()=>[...document.querySelectorAll('#board>.tile.draft')].map(e=>+e.dataset.cell)")
                check(placed == [16], f"{tag}: tap with a tile selected placed {placed}")
                check(page.evaluate("()=>document.getElementById('labTag').hidden"), f"{tag}: tag shown while placing")
                if not page.locator("#undo").is_disabled():
                    page.locator("#undo").click()
                if not touch:
                    # Settle first: pointer off the board, no tag, no pending timers from the taps above.
                    page.mouse.move(2, 2); page.wait_for_timeout(1200)
                    page.evaluate("()=>{const t=document.getElementById('labTag');if(t)t.hidden=true}")
                    cx, cy = page.evaluate("i=>__lab.cellCenter(i)", 0)  # A1, triple word
                    page.mouse.move(cx, cy); page.wait_for_timeout(500)
                    check(page.evaluate("()=>document.getElementById('labTag').hidden"), f"{tag}: hover tag too early")
                    page.wait_for_timeout(800)
                    shown = page.evaluate("()=>document.getElementById('labTag').textContent")
                    check(page.evaluate("()=>!document.getElementById('labTag').hidden") and shown.startswith("Triple word"), f"{tag}: hover tag {shown!r}")
                    page.mouse.move(nx, ny); page.wait_for_timeout(260)
                page.locator("#labKey").click()
                check(page.locator("#labLegend").is_visible(), f"{tag}: legend did not open")
                page.wait_for_function("()=>getComputedStyle(document.getElementById('labLegend')).opacity==='1'", timeout=3000)
                if engine_name == "chromium":
                    page.screenshot(path=str(out / f"legend-open-{size_name}-{board}-{view}.png"))
                page.locator("#labKey").click()
                check(not page.locator("#labLegend").is_visible(), f"{tag}: legend did not close")
            except Exception as e:
                check(False, f"{tag}: tag/legend {type(e).__name__}: {str(e)[:300]}")
    # Labels off by default; the settings switch turns them on.
    check(page.evaluate("()=>!document.documentElement.dataset.labLabels"), f"{engine_name} {size_name}: labels on by default")
    check(not errors, f"{engine_name} {size_name}: page errors {errors[:3]}")
    page.close()

with sync_playwright() as p:
    for engine_name in engines:
        engine = getattr(p, engine_name)
        browser = engine.launch()
        check_board_retry(browser)
        for size_name, viewport, dpr, touch in SIZES:
            # A headless WebKit page can crash on a CI runner. Start that size again
            # once in a fresh browser; a second crash counts as a failure.
            for attempt in (1, 2):
                before = len(failures)
                try:
                    run_size(browser, engine_name, size_name, viewport, dpr, touch)
                    break
                except Exception as e:
                    crashed = "closed" in str(e) or not browser.is_connected()
                    if attempt == 1 and crashed:
                        del failures[before:]
                        print(f"RETRY {engine_name} {size_name}: browser crashed ({type(e).__name__}); starting this size again", flush=True)
                        try: browser.close()
                        except Exception: pass
                        browser = engine.launch()
                        continue
                    check(False, f"{engine_name} {size_name}: {type(e).__name__}: {str(e)[:300]}")
                    if not browser.is_connected(): browser = engine.launch()
                    break
        browser.close()

(out / "results.json").write_text(json.dumps({"results": results, "failures": failures}, indent=1))
print(f"{len(results)} board/view/size/engine runs, {len(failures)} failures")
sys.exit(1 if failures else 0)
