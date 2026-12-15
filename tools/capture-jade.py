"""Review captures for the Mesoamerican Jade board.

usage: python tools/capture-jade.py <outdir> [base_url]
Serve docs/ first (python -m http.server 8766 --directory docs). Captures the
same staged states at the same viewports for every engine in ENGINES
(default chromium,webkit), so runs from two commits compare pixel for pixel.
"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
base = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8766/"
THEME = os.environ.get("THEME", "ocean")
ENGINES = os.environ.get("ENGINES", "chromium,webkit").split(",")
# JADE=c captures Jade experiment C; the choice is a URL switch, so builds without it simply ignore it.
if os.environ.get("JADE"): base += ("&" if "?" in base else "?") + "jade=" + os.environ["JADE"]
# LAYERS=<folder under docs> captures C with rendered frame and rack layers read from that folder's registration.json.
# SKIN=<folder under docs> captures with a drop-in skin (the Lab's renders); "?skin=" is always sent, so no earlier skin carries over.
base += ("&" if "?" in base else "?") + "skin=" + os.environ.get("SKIN", "")
if os.environ.get("LAYERS"): base += ("&" if "?" in base else "?") + "jadelayers=" + os.environ["LAYERS"]

STAGE = """(kind)=>{clearTimeout(botTimer);const s=state;s.board=Array(225).fill('');
const put=(r,c,w,d)=>{for(let i=0;i<w.length;i++){const k=(r+(d?i:0))*15+c+(d?0:i);s.board[k]=w[i]}};
pending={};assigned={};selected=-1;s.last=[];
if(kind==='letters'){put(2,1,'ABCDEFGHIJKLM',0);put(4,1,'NOPQRSTUVWXYZ',0);put(6,1,'jADE',0);}
else if(kind!=='empty'){put(7,4,'QUARTZ',0);put(6,6,'MARBLE',1);put(7,9,'ZEST',1);put(6,4,'AQUA',1);put(10,6,'LiNT',0);put(3,12,'JADE',1);put(6,12,'E',0);s.last=[10*15+7,10*15+8];}
s.rack=kind==='rackempty'?[]:kind==='rackpart'?['T','I','?']:['T','I','L','E','?','S','K'];
s.turn=0;s.review=null;s.over=false;s.players[0][1]=212;s.players[1][1]=187;
if(kind==='mid'){pending[11*15+7]=0;pending[11*15+8]=1;}
render();}"""

def ready(page):
    page.evaluate("async()=>{if(typeof MaterialPaint!=='undefined')await MaterialPaint.paint()}")
    # Older builds have no material engine, and any build may have it switched off (no WebGL): both are ready as they are.
    page.wait_for_function("t=>typeof MaterialPaint==='undefined'||document.documentElement.dataset.materialEngine==='off'||document.documentElement.dataset.materials===t", arg=THEME, timeout=120000)
    page.wait_for_timeout(400)

def start(page, theme):
    page.goto(base)
    page.locator("#guestSolo").click()
    page.locator("#difficulty").select_option("easy")
    page.locator("#format").select_option("casual")
    page.locator("#soloStart").click()
    page.locator("#board button").first.wait_for(timeout=30000)
    page.evaluate("t=>{el('boardTheme').value=t;previewBoardTheme(t);el('boardTheme').dispatchEvent(new Event('change'))}", theme)

def clip(page, sel, fx, fy, fw, fh, path):
    b = page.locator(sel).bounding_box()
    page.screenshot(path=path, clip={"x": b["x"] + b["width"] * fx, "y": b["y"] + b["height"] * fy, "width": b["width"] * fw, "height": b["height"] * fh})

with sync_playwright() as p:
    for name in ENGINES:
        browser = getattr(p, name).launch()
        for view, (w, h, dpr, scheme) in {"ipad": (1024, 1366, 2, "dark"), "ipad-light": (1024, 1366, 2, "light"),
                                         "ipadland": (1366, 1024, 2, "dark"), "phone": (390, 844, 3, "dark"),
                                         "desktop": (1440, 900, 1, "dark")}.items():
            if name == "webkit" and view not in ("ipad", "ipadland"):
                continue
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=dpr, color_scheme=scheme)
            page.on("console", lambda m: m.type in ("error", "warning") and print(name, view, m.type, m.text[:300]))
            start(page, THEME)
            page.evaluate(STAGE, "mid"); ready(page)
            pre = f"{out}/{name}-{view}"
            page.screenshot(path=f"{pre}-full.png")
            if view == "ipad":
                page.locator("#board").screenshot(path=f"{pre}-board.png")
                clip(page, "#board", 0, 0, .34, .34, f"{pre}-corner.png")
                clip(page, "#board", .22, .36, .44, .34, f"{pre}-tiles.png")
                # All four corners, to check that the corner squares and their stones stay inside the playing area.
                for cn, (cx, cy) in {"tl": (0, 0), "tr": (.84, 0), "bl": (0, .84), "br": (.84, .84)}.items():
                    clip(page, "#board", cx, cy, .16, .16, f"{pre}-corner-{cn}.png")
                # Every letter, A to Z, plus an assigned blank, on the board and as the baked tile faces.
                page.evaluate(STAGE, "letters"); page.wait_for_timeout(300); ready(page)
                clip(page, "#board", 0, .1, 1, .38, f"{pre}-letters.png")
                atlas = page.evaluate("""async()=>{const u=getComputedStyle(document.documentElement).getPropertyValue('--tile-atlas').trim().replace(/^url\\(["']?|["']?\\)$/g,'');
                    if(!u)return null;const b=await (await fetch(u)).blob();return await new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(b)})}""")
                if atlas:
                    import base64
                    Path(f"{pre}-atlas.png").write_bytes(base64.b64decode(atlas.split(",", 1)[1]))
                for kind in ("full", "rackpart", "rackempty"):
                    page.evaluate(STAGE, kind); page.wait_for_timeout(300); ready(page)
                    page.locator("#rack").screenshot(path=f"{pre}-rack-{kind}.png")
                    if kind == "full":
                        clip(page, "#rack", 0, 0, .42, 1, f"{pre}-rack-end.png")
                page.evaluate(STAGE, "empty"); page.wait_for_timeout(300); ready(page)
                page.locator("#board").screenshot(path=f"{pre}-board-empty.png")
                # Builds before the material engine have no Materials object; report nothing for them.
                stats = page.evaluate("typeof Materials==='undefined'?null:Materials.stats.filter(s=>/^b2?:/.test(s.key)).map(s=>s.ms)")
                print(name, "board bake ms", stats)
            page.close()
        browser.close()
