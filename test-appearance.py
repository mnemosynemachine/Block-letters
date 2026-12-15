"""Real browser regression test. Run against the local static docs directory."""
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright
import os

base=os.environ.get("BLOCK_LETTERS_TEST_URL","http://127.0.0.1:8766/")
out=Path("appearance-screenshots")
out.mkdir(exist_ok=True)
def resize(browser_page, size):
    browser_page.set_viewport_size(size)
    # The previous small board can fit the new window before visualViewport fires.
    # Measure only after the app receives both dimensions of this rotation.
    browser_page.wait_for_function("""({width,height}) => {
        const style=document.documentElement.style
        return innerWidth===width && innerHeight===height &&
          Math.abs(parseFloat(style.getPropertyValue('--visible-width'))-width)<1 &&
          Math.abs(parseFloat(style.getPropertyValue('--visible-height'))-height)<1
    }""",arg=size,timeout=5000)

with sync_playwright() as p:
    for engine in (p.chromium,p.webkit):
        browser=engine.launch()
        page=browser.new_page(viewport={"width":1024,"height":1366},color_scheme="dark")
        page.goto(base)
        page.wait_for_function("document.documentElement.dataset.resolvedAppearance === 'dark'")
        assert page.locator("#boardTheme").input_value()=="walnut"
        assert page.locator("#boardTheme option").first.get_attribute("value")=="classic"
        page.locator("#appearance").click()
        page.locator("#appearanceChoice").select_option("light")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(255, 255, 255)"
        assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")in ("only light","light only")
        assert page.locator('meta[name="theme-color"]').get_attribute("content")=="#ffffff"
        # Guests get one full-width action. Signed-in layout uses the same row for both.
        assert not page.locator("#logout").is_visible()
        install=page.locator("#installApp").bounding_box()
        actions=page.locator("#settingsActions").bounding_box()
        assert abs(install["width"]-actions["width"])<1
        page.evaluate("document.querySelector('#accountSettings').hidden=false;document.querySelector('#logout').hidden=false")
        for width in (390,1024):
            resize(page,{"width":width,"height":844 if width==390 else 1366})
            install=page.locator("#installApp").bounding_box()
            logout=page.locator("#logout").bounding_box()
            divider=page.locator("#preferences .settingsDivider").bounding_box()
            assert abs(install["y"]-logout["y"])<1
            assert abs(install["width"]-logout["width"])<1
            assert abs(install["height"]-logout["height"])<1
            assert divider["y"]+divider["height"]<install["y"]
        page.evaluate("document.querySelector('#accountSettings').hidden=true;document.querySelector('#logout').hidden=true")

        page.locator("#preferences button[aria-label='Close settings']").click()
        page.screenshot(path=str(out/(engine.name+"-light.png")))
        page.reload()
        page.wait_for_function("document.documentElement.dataset.resolvedAppearance === 'light'")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(255, 255, 255)"
        assert page.locator(".landingBrand svg[data-brand=editorial]").is_visible()
        assert page.locator(".hero").count()==0
        assert page.locator(".landingWordmark").inner_text()=="Tile & Error"
        assert page.locator(".landingBrand img").count()==0
        assert page.locator(".landingWordmark svg").get_attribute("viewBox")=="0 0 1189 248"
        assert page.locator(".landingWordmark .brandInkPath").get_attribute("d").count("C")>20
        assert page.locator(".landingWordmark .brandAmpPath").get_attribute("d").count("C")>10
        assert page.locator(".landingWordmark .brandWordmark").is_visible()
        assert page.locator("#authButton").is_visible() and page.locator("#guestSolo").is_visible()
        page.screenshot(path=str(out/(engine.name+"-landing-tablet.png")))
        resize(page,{"width":390,"height":844})
        assert page.locator(".landingBrand svg[data-brand=editorial]").is_visible()
        assert page.locator(".hero").count()==0
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(out/(engine.name+"-landing-phone.png")))
        resize(page,{"width":1024,"height":1366})
        page.locator("#help").click()
        assert page.locator("#rules").is_visible()
        page.mouse.click(2,2)
        assert not page.locator("#rules").is_visible()
        page.locator("#appearance").click()
        assert page.locator("#preferences").is_visible()
        page.mouse.click(2,2)
        assert not page.locator("#preferences").is_visible()
        page.locator("#guestSolo").click()
        assert page.locator(".entryBrand svg.brandSecondary[data-brand=editorial]").is_visible()
        assert page.locator("#difficulty").is_visible()
        assert page.locator("#difficultyNote").count()==0
        # Shared controls stay in the same position as modes change.
        for width,height in [(1024,1366),(390,844)]:
            resize(page,{"width":width,"height":height})
            page.evaluate("guestMode=false;mode('solo')")
            positions=[page.locator(sel).bounding_box() for sel in ("#name","#difficulty","#format","#settings")]
            for mode in ("true","false"):
                page.evaluate("mode("+mode+")")
                others=[page.locator(sel).bounding_box() for sel in ("#name","#size","#format","#settings")]
                for a,b in zip(positions,others):
                    assert abs(a["x"]-b["x"])<1 and abs(a["y"]-b["y"])<1 and abs(a["width"]-b["width"])<1 and abs(a["height"]-b["height"])<1,(a,b)
            page.evaluate("guestMode=true;mode('solo')")
        resize(page,{"width":1024,"height":1366})
        assert page.locator(".entryBrand img").count()==0
        page.locator("#difficulty").select_option("easy")
        page.locator("#format").select_option("casual")
        page.locator("#soloStart").click()
        page.locator("#board button").first.wait_for(timeout=30000)
        assert page.locator("header .brandWordmark[data-brand=editorial]").is_visible()
        page.locator("#focusLobby").click()
        page.locator("#soloStart").click()
        page.locator("#confirmDialog").wait_for()
        page.locator("#confirmNo").click()
        assert page.locator("#soloResumeBox").is_visible()
        page.locator("#soloStart").click()
        page.locator("#confirmYes").click()
        page.locator("#board button").first.wait_for(timeout=30000)
        def geometry():
            return page.evaluate("""() => {
                const board=document.querySelector('#board'), tile=board.querySelector('button'), rack=document.querySelector('#rack'), rt=rack.querySelector('button');
                const b=board.getBoundingClientRect(), t=tile.getBoundingClientRect(), r=rack.getBoundingClientRect(), u=rt.getBoundingClientRect();
                return [b.width,b.height,t.x-b.x,t.y-b.y,t.width,t.height,r.width,r.height,u.x-r.x,u.y-r.y,u.width,u.height,getComputedStyle(board).padding,getComputedStyle(board).gap,getComputedStyle(tile).borderRadius]
            }""")
        page.locator("#rack").wait_for(state="visible",timeout=30000)
        initial_geometry=geometry()
        # Drag a nonblank rack tile to an empty board square, then back.
        def check_drag():
            tile=page.locator("#rack button:not(.blank)").first
            start=tile.bounding_box()
            target=page.locator("#board button").nth(112).bounding_box()
            rack=page.locator("#rack").bounding_box()
            board=page.locator("#board").bounding_box()
            # The initial game may contain a computer opening; use an empty cell.
            target_cell=page.locator("#board button:not(.tile)").first
            target=target_cell.bounding_box()
            idx=int(target_cell.get_attribute("data-cell"))
            sx,sy=start["x"]+start["width"]/2,start["y"]+start["height"]/2
            tx,ty=target["x"]+target["width"]/2,target["y"]+target["height"]/2
            page.mouse.move(sx,sy)
            page.mouse.down()
            page.mouse.move(tx,ty,steps=12)
            ghost=page.locator("#dragGhost")
            assert ghost.is_visible()
            assert abs(ghost.bounding_box()["width"]-target["width"])<1
            page.mouse.up()
            placed=page.locator("#board button").nth(idx)
            assert "draft" in placed.get_attribute("class")
            page.mouse.move(tx,ty)
            page.mouse.down()
            page.mouse.move(sx,sy,steps=12)
            assert abs(ghost.bounding_box()["width"]-start["width"])<1
            page.mouse.up()
            assert "draft" not in placed.get_attribute("class")
            assert not ghost.is_visible()
        check_drag()

        # Force only panel visibility (not game state) to verify the layout invariant.
        def panel_geometry():
            return page.evaluate("""() => {
                const rect=id=>{const r=document.getElementById(id).getBoundingClientRect();return [r.x,r.y,r.width,r.height]};
                return Object.fromEntries(['boardStage','rackStage','board','rack','actions','scoreHistory','review'].map(id=>[id,rect(id)]))
            }""")
        page.evaluate("document.querySelector('#review').hidden=true")
        before=panel_geometry()
        assert abs(before['board'][1]-before['scoreHistory'][1])<1, before
        assert abs(before['board'][1]+before['board'][3]-before['scoreHistory'][1]-before['scoreHistory'][3])<1, before
        assert abs(before['board'][0]-before['rack'][0])<1, before
        assert abs(before['board'][2]-before['rack'][2])<1, before
        page.evaluate("document.querySelector('#review').hidden=false")
        after=panel_geometry()
        for name in ('board','rack','actions','scoreHistory'):
            assert all(abs(x-y)<1 for x,y in zip(before[name],after[name])), (name,before,after)
        assert abs(after['review'][0]-after['scoreHistory'][0])<1
        assert abs(after['review'][2]-after['scoreHistory'][2])<1
        assert abs(after['review'][1]-after['scoreHistory'][1]-after['scoreHistory'][3]-12)<1
        assert abs(after['review'][1]-after['rackStage'][1])<1
        assert abs(after['review'][1]+after['review'][3]-after['rackStage'][1]-after['rackStage'][3])<1 or after['review'][3]>=after['rackStage'][3], after
        page.screenshot(path=str(out/(engine.name+"-game-review-tablet.png")))
        page.evaluate("document.querySelector('#review').hidden=true")
        page.screenshot(path=str(out/(engine.name+"-game-tablet.png")))

        assert page.title().startswith("Tile & Error")
        assert "₿" not in page.locator("#scores").inner_text()
        assert page.locator("header h1").inner_text()=="Tile & Error"
        def board_style(theme):
            # Names the step in the log, so an intermittent WebKit timeout says which theme it was on.
            print(engine.name,"board style",theme,page.evaluate("JSON.stringify({baking:(window.Materials&&Materials.stats||[]).length,materials:document.documentElement.dataset.materials||''})"),flush=True)
            page.locator("#appearance").click()
            page.locator("#theme-"+theme).click()
            # Materials are baked asynchronously; the legacy styles are the fallback without WebGL. Wait for the bake before
            # closing settings: on WebKit's software renderer the Jade bake can keep the close button from settling for 30 s.
            page.wait_for_function("t => document.documentElement.dataset.materials===t || document.documentElement.dataset.materialEngine==='off'",arg=theme,timeout=60000)
            page.locator("#preferences button[aria-label='Close settings']").click()
            page.wait_for_timeout(400)
            assert page.evaluate("document.documentElement.dataset.board")==theme
            page.wait_for_function("t => document.documentElement.dataset.materials===t || document.documentElement.dataset.materialEngine==='off'",arg=theme,timeout=60000)
            assert "letters left" in page.locator("#bag").text_content().lower()
            rack_tile=page.locator("#rack button").first
            assert rack_tile.evaluate("(e)=>getComputedStyle(e).color") != rack_tile.evaluate("(e)=>getComputedStyle(e).backgroundColor")
            assert rack_tile.evaluate("(e)=>getComputedStyle(e).color") != ""
            assert all(v.isdigit() for v in page.locator("#rack sub, #board sub").all_text_contents())
            actual_geometry=geometry()
            if theme=="ocean" and materials_on():
                # Mesoamerican Jade has a wider carved frame and rack end posts by design: the outer
                # board and rack keep their size, and squares and rack tiles may give up at most 5%.
                assert actual_geometry[-1]==initial_geometry[-1], (theme,actual_geometry,initial_geometry)
                assert all(abs(actual_geometry[i]-initial_geometry[i])<1 for i in (0,1,6)), (theme,actual_geometry,initial_geometry)
                assert all(initial_geometry[i]*.95<=actual_geometry[i]<=initial_geometry[i]+1 for i in (4,5,10,11)), (theme,actual_geometry,initial_geometry)
                assert abs(actual_geometry[7]-initial_geometry[7])<4, (theme,actual_geometry,initial_geometry)
            else:
                assert actual_geometry[-3:]==initial_geometry[-3:], (theme,actual_geometry,initial_geometry)
                assert all(abs(a-b)<1 for a,b in zip(actual_geometry[:12],initial_geometry[:12])), (theme,actual_geometry,initial_geometry)
            image=page.locator("#board").screenshot()
            (out/(engine.name+"-"+theme+".png")).write_bytes(image)
            with Image.open(BytesIO(image)) as im:
                return ImageStat.Stat(im.convert("L")).mean[0]
        def materials_on():
            return page.evaluate("document.documentElement.dataset.materialEngine!=='off'")
        selection_colors=set()
        page_palettes=set()
        for theme in ("classic","walnut","dark","minimal","ocean","terracotta","glass","bamboo"):
            board_style(theme)
            selection_colors.add(page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--selection-bg').trim()"))
            page_palettes.add(page.evaluate("getComputedStyle(document.body).backgroundColor"))
            assert page.evaluate("document.querySelector('meta[name=theme-color]').content === getComputedStyle(document.documentElement).getPropertyValue('--page').trim()")
        assert len(selection_colors)>=6, selection_colors
        assert len(page_palettes)>=7, page_palettes
        if materials_on():
            # The Jade comparison variants (B: Grok stone image, C: carved hybrid) are held to the same size limits as the default.
            board_style("ocean")
            for variant in ("b","c",""):
                page.evaluate("v=>{Materials.variant=v;MaterialPaint.schedule()}",variant)
                page.wait_for_function("v=>document.documentElement.dataset.jadeVariant===v",arg=variant or "a",timeout=60000)
                page.wait_for_timeout(400)
                g=geometry()
                print(engine.name,"Jade",variant or "a","square",round(g[4]/initial_geometry[4],4),"rack tile",round(g[10]/initial_geometry[10],4),"rack height",g[7]-initial_geometry[7])
                assert all(abs(g[i]-initial_geometry[i])<1 for i in (0,1,6)), (variant,g,initial_geometry)
                assert all(initial_geometry[i]*.95<=g[i]<=initial_geometry[i]+1 for i in (4,5,10,11)), (variant,g,initial_geometry)
                assert abs(g[7]-initial_geometry[7])<4, (variant,g,initial_geometry)
                # Every one of the 225 squares is fully available: none reaches into the carved frame band or its corner
                # blocks (the engine reports the band's width), and each keeps at least half a pixel of clear jade.
                bad=page.evaluate("""()=>{const B=document.querySelector('#board'),b=B.getBoundingClientRect(),band=parseFloat(B.style.getPropertyValue('--frame-band'))||0;
                    const sq=[...B.querySelectorAll('[data-cell]')];if(sq.length!==225||!band)return 'squares '+sq.length+', band '+band;
                    return sq.filter(e=>{const r=e.getBoundingClientRect();return r.left<b.left+band+.5||r.top<b.top+band+.5||r.right>b.right-band-.5||r.bottom>b.bottom-band-.5}).map(e=>e.dataset.cell).join(' ')}""")
                assert not bad, (variant,"squares overlapping the frame",bad)
            # C with rendered frame and rack layers (stand-in images drawn here): the field and tile row land exactly on the
            # live squares and rack tiles, and no gameplay geometry moves.
            page.evaluate("""()=>{const img=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');f(x);return c.toDataURL('image/png')};
                Materials.layers={board:{src:img(1000,1000,x=>{x.fillStyle='#7fb39b';x.fillRect(0,0,1000,1000)}),field:[.1,.12,.9,.92]},
                 rack:{src:img(1000,240,x=>{x.fillStyle='#7fb39b';x.fillRect(0,0,1000,240)}),row:[.06,.25,.94,.8],ledge:.7}};
                Materials.variant='c';MaterialPaint.schedule()}""")
            page.wait_for_function("document.documentElement.hasAttribute('data-jade-board-layer')&&document.documentElement.hasAttribute('data-jade-rack-layer')",timeout=60000)
            page.wait_for_timeout(400)
            g=geometry()
            assert all(abs(g[i]-initial_geometry[i])<1 for i in (0,1,6)), ("layers",g,initial_geometry)
            assert all(initial_geometry[i]*.95<=g[i]<=initial_geometry[i]+1 for i in (4,5,10,11)), ("layers",g,initial_geometry)
            fit=page.evaluate("""()=>{const out=[];for(const [id,r] of [['board',Materials.layers.board.field],['rack',Materials.layers.rack.row]]){
                const n=document.getElementById(id),cs=getComputedStyle(n),a=getComputedStyle(n,'::'+(id==='board'?'after':'before'));
                const pl=parseFloat(cs.paddingLeft),pt=parseFloat(cs.paddingTop),cw=n.clientWidth-pl-parseFloat(cs.paddingRight),ch=n.clientHeight-pt-parseFloat(cs.paddingBottom);
                const x=parseFloat(a.left),y=parseFloat(a.top),w=parseFloat(a.width),h=parseFloat(a.height);
                out.push([id,x+r[0]*w-pl,y+r[1]*h-pt,w*(r[2]-r[0])-cw,h*(r[3]-r[1])-ch])}return out}""")
            assert all(abs(v)<1 for row in fit for v in row[1:]), fit
            page.evaluate("()=>{Materials.layers=null;Materials.variant='';MaterialPaint.schedule()}")
            page.wait_for_function("!document.documentElement.hasAttribute('data-jade-board-layer')&&document.documentElement.dataset.jadeVariant==='a'",timeout=60000)
        white=board_style("marble")
        if materials_on():
            # Bonus squares are inlays in the baked plate, labelled in the material serif.
            assert "Charter" in page.locator("#board .bDL:not(.tile)").first.evaluate("(e)=>getComputedStyle(e).fontFamily")
            assert page.locator("#board .bTW:not(.tile)").first.evaluate("(e)=>getComputedStyle(e).backgroundImage")=="none"
            assert "blob:" in page.locator("#board").evaluate("(e)=>getComputedStyle(e).backgroundImage")
        else:
            assert page.locator("#board .bDL:not(.tile)").first.evaluate("(e)=>getComputedStyle(e).fontFamily").startswith("Georgia")
            assert "linear-gradient" in page.locator("#board .bTW:not(.tile)").first.evaluate("(e)=>getComputedStyle(e).backgroundImage")
        black=board_style("black-marble")
        assert white>155 and black<135 and white-black>50, (engine.name,white,black)
        page.locator("#appearance").click()
        page.locator("#theme-bamboo").hover()
        assert page.evaluate("document.documentElement.dataset.board")=="bamboo"
        assert page.locator("#boardTheme").input_value()=="black-marble"
        assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(247, 244, 232)"
        bamboo=page.locator("#theme-bamboo").bounding_box()
        glass=page.locator("#theme-glass").bounding_box()
        # Move into the real gutter between the two bottom-row choices.
        page.mouse.move((glass["x"]+glass["width"]+bamboo["x"])/2,bamboo["y"]+bamboo["height"]/2)
        assert page.evaluate("document.documentElement.dataset.board")=="bamboo"
        assert page.locator("#boardTheme").input_value()=="black-marble"
        page.locator("#theme-glass").hover()
        assert page.evaluate("document.documentElement.dataset.board")=="glass"
        page.locator("#themePreview").hover()
        assert page.evaluate("document.documentElement.dataset.board")=="black-marble"
        assert page.locator("#theme-ocean").inner_text().strip()=="Mesoamerican Jade"
        page.locator("#theme-ocean").click()
        assert page.locator("#boardTheme").input_value()=="ocean"
        page.locator("#preferences button[aria-label='Close settings']").click()
        assert page.evaluate("document.documentElement.dataset.board")=="ocean"
        assert page.locator("footer .footerMeta .creditsLink").count()==1
        assert page.locator("#playTools button").evaluate_all("(bs)=>bs.map(b=>b.id)") == ["focusToggle"]
        assert page.locator("header #focusToggle").is_visible()
        assert page.locator("#boardStage #focusBar").count()==0
        assert page.locator("header #focusLobby svg").count()==1
        assert page.locator("header #sound").count()==1
        assert page.locator("#focusToggle").evaluate("(e)=>getComputedStyle(e).backgroundColor")==page.locator("#appearance").evaluate("(e)=>getComputedStyle(e).backgroundColor")
        assert page.locator("#focusToggle").get_attribute("aria-label")=="Expand board"
        assert page.locator("#rack").evaluate("(e)=>parseFloat(getComputedStyle(e,'::before').top)>0")
        # Exercise real swap tiles at tablet and phone widths, including Q/Z and blanks.
        def check_swap():
            page.locator("#swap").wait_for(state="visible",timeout=30000)
            page.evaluate("""() => {
                const original=state.rack.slice();
                state.rack.splice(0,7,'Q','Z','A','?','M','I','W');
                try { document.querySelector('#swap').click(); }
                finally { state.rack.splice(0,state.rack.length,...original); }
            }""")
            page.locator("#exchange").wait_for(state="visible")
            assert page.locator("#choices button").count()==7
            assert page.locator("#choices sub").all_text_contents()==["10","10","1","3","1","4"]
            blank=page.locator("#choices button").nth(3)
            assert blank.text_content()=="" and blank.get_attribute("aria-label")=="Blank tile" and blank.locator("sub").count()==0
            def separation():
                return page.locator("#choices button").evaluate_all("""(bs)=>bs.filter(b=>b.querySelector("sub")).map(b=>{
                    const r=document.createRange();r.selectNode(b.firstChild);
                    const letter=r.getBoundingClientRect(),score=b.querySelector('sub').getBoundingClientRect(),tile=b.getBoundingClientRect();
                    return {letter:letter.bottom,score:score.top,scoreBottom:score.bottom,tileBottom:tile.bottom,scoreLeft:score.left,scoreRight:score.right,tileLeft:tile.left,tileRight:tile.right}
                })""")
            for d in separation():
                assert d["score"]>=d["letter"]-1 and d["scoreBottom"]<=d["tileBottom"]+1, d
                assert d["scoreLeft"]>=d["tileLeft"]-1 and d["scoreRight"]<=d["tileRight"]+1, d
            q=page.locator("#choices button").first
            assert "ten" in q.get_attribute("class")
            q.click()
            assert "ten" in q.get_attribute("class") and "selected" in q.get_attribute("class")
            for d in separation():
                assert d["score"]>=d["letter"]-1, d
            page.locator("#exchange").screenshot(path=str(out/(engine.name+"-swap-"+str(page.viewport_size["width"])+".png")))
            page.locator("#exchange button").filter(has_text="Cancel").click()
        check_swap()
        resize(page,{"width":390,"height":844})
        check_swap()
        resize(page,{"width":1024,"height":1366})
        # Check the exact dimensions of the action row and rack, not a visual approximation.
        def check_actions():
            page.locator("#rack").wait_for(state="visible",timeout=30000)
            rack=page.locator("#rack").bounding_box()
            actions=page.locator("#actions").bounding_box()
            assert abs(rack["width"]-actions["width"]) < 1 and abs(rack["x"]-actions["x"]) < 1
            widths=[b.bounding_box()["width"] for b in page.locator("#actions button").all()]
            assert len(widths)==5 and max(widths)-min(widths)<1, widths
        # Freeze no state: wait for the computer to complete its initial turn if necessary.
        page.locator("#rack").wait_for(state="visible",timeout=30000)
        check_actions()
        # Assigned blanks must have the same typography and point placement as ordinary tiles.
        page.evaluate("""() => { const board=document.querySelector('#board'); const assigned=tile('board','t','tile',()=>{}), regular=tile('board','T','tile',()=>{}); assigned.id='blankAudit';regular.id='normalAudit';board.append(assigned,regular); }""")
        assigned=page.locator("#blankAudit")
        regular=page.locator("#normalAudit")
        assert assigned.locator("sub").count()==0
        assert regular.locator("sub").inner_text()=="1"
        assert assigned.evaluate("(e)=>getComputedStyle(e).fontStyle")=="italic"
        assert assigned.evaluate("(e)=>getComputedStyle(e).textDecorationLine")=="none"
        for prop in ("fontFamily","fontSize","paddingBottom"):
            assert assigned.evaluate("(e,p)=>getComputedStyle(e)[p]",prop)==regular.evaluate("(e,p)=>getComputedStyle(e)[p]",prop),prop
        page.evaluate("document.querySelector('#blankAudit').remove();document.querySelector('#normalAudit').remove()")
        assert not page.locator("#back").is_visible()
        # The editorial wordmark is never full-bleed or clipped by a viewport edge.
        assert page.locator("#focusToggle .iconExpand path").get_attribute("d")=="M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7"
        for w,h in [(320,740),(390,844),(844,390),(1024,1366),(1366,1024)]:
            resize(page,{"width":w,"height":h})
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_function("""() => {const e=document.querySelector('header .brandWordmark'),r=e.getBoundingClientRect(),header=e.closest('header').getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&r.left>=header.left-1&&r.right<=header.right+1&&r.left>=8&&r.right<=innerWidth-8&&s.marginLeft==='0px'&&s.marginRight==='0px'}""")
        resize(page,{"width":1024,"height":1366})
        # Header and game content occupy separate viewport regions.
        for w,h in [(390,844),(844,390),(1024,1366),(1366,1024)]:
            resize(page,{"width":w,"height":h})
            page.wait_for_function("""() => {const a=document.querySelector('header').getBoundingClientRect(),b=document.querySelector('#game').getBoundingClientRect();return b.top>=a.bottom+5&&a.top>=-1}""")
            page.evaluate("document.querySelector('#game').scrollTop=0")
            assert page.locator("#board").bounding_box()["y"]>=page.locator("header").bounding_box()["y"]+page.locator("header").bounding_box()["height"]-1
        # The normal header must remain in the visible viewport when the page is scrolled.
        for w,h in [(390,844),(844,390),(1024,1366)]:
            resize(page,{"width":w,"height":h})
            page.evaluate("window.scrollTo(0,Math.max(0,document.documentElement.scrollHeight-innerHeight))")
            page.wait_for_function("""() => {const v=visualViewport;const top=v?.offsetTop||0;const bottom=top+(v?.height||innerHeight);return [...document.querySelectorAll('header button:not([hidden])')].filter(e=>e.getClientRects().length).every(e=>{const r=e.getBoundingClientRect();return r.top>=top-1&&r.bottom<=bottom+1&&r.left>=-1&&r.right<=innerWidth+1})}""")
            page.evaluate("window.scrollTo(0,0)")
        resize(page,{"width":1024,"height":1366})
        original_board=page.locator("#board").bounding_box()["width"]
        page.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)")
        page.locator("#focusToggle").click()
        def check_visible_focus(p):
            p.wait_for_function("""() => { const v=visualViewport, left=v?.offsetLeft||0,top=v?.offsetTop||0,width=v?.width||innerWidth,height=v?.height||innerHeight;return ['board','scores','rack','focusToggle'].every(id=>{const e=document.getElementById(id),r=e.getBoundingClientRect();return e.hidden||!r.width||!r.height||(r.left>=left-1&&r.top>=top-1&&r.right<=left+width+1&&r.bottom<=top+height+1)}) }""")
        check_visible_focus(page)
        assert page.evaluate("document.documentElement.dataset.focusPlay")=="true"
        assert not page.locator("header").is_visible()
        assert not page.locator("#log").is_visible()
        assert page.locator("#scores").is_visible()
        assert not page.locator("#bag").is_visible()
        assert not page.locator("#focusLobby").is_visible()
        assert not page.locator("header #appearance").is_visible()
        assert not page.locator("#turnCue").is_visible()
        assert not page.locator("footer").is_visible()
        assert page.locator("#scores .active").count()==1
        assert page.locator("#focusToggle").get_attribute("aria-label")=="Exit focus"
        assert page.locator("#focusToggle").evaluate("(e)=>getComputedStyle(e).backgroundColor")=="rgba(0, 0, 0, 0)"
        assert page.locator("#focusToggle .iconCollapse").is_visible()
        assert page.locator("#boardStage #focusToggle").is_visible()
        assert page.locator("header #focusToggle").count()==0
        assert page.locator("#board").bounding_box()["width"]>original_board, (original_board,page.locator("#board").bounding_box())
        assert page.locator(".legend").count()==0
        check_actions()
        assert abs(page.locator("#board").bounding_box()["width"]-page.locator("#rack").bounding_box()["width"])<1
        page.screenshot(path=str(out/(engine.name+"-focus-tablet.png")))
        resize(page,{"width":390,"height":844})
        check_visible_focus(page)
        check_actions()
        page.screenshot(path=str(out/(engine.name+"-focus-phone.png")))
        snapshot=page.evaluate("JSON.stringify({board:state.board,rack:state.rack,players:state.players,turn:state.turn})")
        for w,h in [(844,390),(850,1100),(1180,820),(1366,1024)]:
            resize(page,{"width":w,"height":h})
            check_visible_focus(page)
            board=page.locator("#board").bounding_box()
            assert board["width"]>=min(w-20,max(160,(h-140)*.875))-3, (w,h,board)
            assert board["y"]>=0,board
            scores=page.locator("#scores").bounding_box()
            rack=page.locator("#rack").bounding_box()
            close=page.locator("#focusToggle").bounding_box()
            assert abs(board["width"]-board["height"])<2, board
            assert board["y"]+board["height"]<=scores["y"]+1, (board,scores)
            assert scores["y"]+scores["height"]<=rack["y"]+1, (scores,rack)
            assert abs(board["width"]-rack["width"])<1, (board,rack)
            assert abs(board["x"]-rack["x"])<1, (board,rack)
            assert close["y"]+close["height"]<=board["y"]+1, (close,board)
            assert board["y"]+board["height"]<=h+1, (board,h)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.evaluate("JSON.stringify({board:state.board,rack:state.rack,players:state.players,turn:state.turn})")==snapshot
            check_actions()
            page.screenshot(path=str(out/(engine.name+"-focus-landscape-"+str(w)+".png")))
        resize(page,{"width":390,"height":844})
        page.locator("#focusToggle").click()
        assert page.locator("header").is_visible()
        page.locator("#appearance").click()
        page.locator("#theme-dark").click()
        page.locator("#preferences button[aria-label='Close settings']").click()
        page.wait_for_function("document.documentElement.dataset.materials==='dark' || document.documentElement.dataset.materialEngine==='off'",timeout=60000)
        if materials_on():
            # Midnight is baked like every theme: aluminium frame, ceramic field, porcelain tiles.
            assert "blob:" in page.locator("#board").evaluate("(e)=>getComputedStyle(e).backgroundImage")
            assert "blob:" in page.locator("#rack").evaluate("(e)=>getComputedStyle(e).backgroundImage")
            assert "blob:" in page.locator("#rack button").first.evaluate("(e)=>getComputedStyle(e).backgroundImage")
        else:
            assert "linear-gradient" in page.locator("#board").evaluate("(e)=>getComputedStyle(e).backgroundImage")
            assert "url(" not in page.locator("#board").evaluate("(e)=>getComputedStyle(e).backgroundImage")
            assert page.locator("#rack").evaluate("(e)=>getComputedStyle(e).backgroundImage")=="none"
            assert "linear-gradient" in page.locator("#rack button").first.evaluate("(e)=>getComputedStyle(e).backgroundImage")
        assert page.locator("header").is_visible() and page.locator("#log").is_visible()
        resize(page,{"width":844,"height":390})
        page.locator("#scoreHistory #scores").wait_for(state="visible")
        board=page.locator("#board").bounding_box()
        sidebar=page.locator("#scoreHistory").bounding_box()
        assert board["x"]+board["width"]<=sidebar["x"]+1
        assert abs(board["y"]-sidebar["y"])<=1, (board,sidebar)
        # In short landscape the rack completes the right column.
        actions=page.locator("#actions").bounding_box()
        assert sidebar["y"]+sidebar["height"] <= page.locator("#rack").bounding_box()["y"]
        assert abs(board["y"]+board["height"]-actions["y"]-actions["height"])<=2, (board,actions)
        assert actions["y"]+actions["height"]<=390
        for w,h in [(1024,1366),(1366,1024)]:
            resize(page,{"width":w,"height":h})
            board=page.locator("#board").bounding_box()
            sidebar=page.locator("#scoreHistory").bounding_box()
            expand=page.locator("#focusToggle").bounding_box()
            assert abs(board["y"]-sidebar["y"])<=1, (board,sidebar)
            assert abs(board["y"]+board["height"]-sidebar["y"]-sidebar["height"])<=1, (board,sidebar)
            assert expand["y"]+expand["height"]<=board["y"]+1, (expand,board)
        resize(page,{"width":844,"height":390})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(out/(engine.name+"-normal-landscape-phone.png")))
        resize(page,{"width":1024,"height":1366})
        page.locator("#appearance").click()
        page.locator("#appearanceChoice").select_option("dark")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(21, 24, 27)"
        page.locator("#appearanceChoice").select_option("auto")
        page.emulate_media(color_scheme="light")
        page.wait_for_function("document.documentElement.dataset.resolvedAppearance === 'light'")
        # A real timed game must separate the clock from the point total in both layouts.
        timed=browser.new_page(viewport={"width":1024,"height":1366},color_scheme="light")
        timed.goto(base)
        timed.locator("#guestSolo").click()
        timed.locator("#difficulty").select_option("easy")
        timed.locator("#format").select_option("tournament")
        timed.locator("#soloStart").click()
        timed.locator("#scores .row.timed time").first.wait_for(timeout=30000)
        def check_score_layout():
            # matchMedia change is delivered asynchronously during a viewport rotation.
            timed.wait_for_function("""() => { const s=document.querySelector('#scores'); const small=matchMedia('(max-width:639px), (max-width:999px) and (orientation:portrait)').matches; const focus=document.documentElement.dataset.focusPlay==='true'; return s?.parentElement?.id===(small&&!focus?'mobileScores':'scoreHistory') && s.getBoundingClientRect().height>0 }""")
            rows=timed.locator("#scores .row.timed")
            assert rows.count()==2
            assert timed.locator("#scores .active").count()==1
            assert timed.locator("#scores").count()==1
            assert timed.locator("#scores time").count()==2
            assert timed.locator("#scores [aria-current='true']").count()==1
            assert timed.locator("#timerBar,#activeTime,#turnCue").count()==0
            assert not timed.locator("#status").is_visible()
            # Snapshot all rectangles in one browser task, avoiding bot-turn rerender races.
            positions=timed.evaluate("""() => [...document.querySelectorAll('#scores .row.timed')].map(row => {
                const box=selector=>{const e=row.querySelector(selector);if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}};
                return {name:box('.playerName'),clock:box('time'),score:box('b'),label:row.querySelector('time').textContent};
            })""")
            assert len(positions)==2
            for position in positions:
                name,clock,score=position["name"],position["clock"],position["score"]
                assert name and clock and score and all(r["width"]>0 and r["height"]>0 for r in (name,clock,score))
                assert clock["y"]>=name["y"]+name["height"]-1, (name,clock,score)
                assert score["x"]>=max(name["x"]+name["width"],clock["x"]+clock["width"])+4, (name,clock,score)
                assert score["y"]<clock["y"]+clock["height"] and score["y"]+score["height"]>name["y"], (name,clock,score)
                assert position["label"].strip()
            assert timed.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for w,h in [(1024,1366),(390,844),(844,390),(1366,1024)]:
            resize(timed,{"width":w,"height":h})
            check_score_layout()
        resize(timed,{"width":1024,"height":1366})
        timed.locator("#focusToggle").click()
        for w,h in [(1024,1366),(390,844),(844,390),(1366,1024)]:
            resize(timed,{"width":w,"height":h})
            check_score_layout()
            board=timed.locator("#board").bounding_box()
            assert board["y"]+board["height"]<=h+1, (board,h)
            timed.screenshot(path=str(out/(engine.name+"-timed-focus-"+str(w)+".png")))
        # Isolate four-seat CSS from game logic using the actual rendered score rows.
        timed.evaluate("""() => {
            clearTimeout(botTimer);botTimer=null;state.solo=false;state.timed=false;
            const scores=document.querySelector('#scores');
            for(let i=2;i<4;i++){const r=scores.firstElementChild.cloneNode(true);r.dataset.seat=String(i);r.classList.remove('active','thinking');r.removeAttribute('aria-current');r.querySelector('time').removeAttribute('id');r.querySelector('.playerName').textContent='Player '+(i+1);scores.append(r);}
        }""")
        for scheme in ("light","dark"):
            timed.emulate_media(color_scheme=scheme)
            timed.wait_for_function("document.documentElement.dataset.resolvedAppearance === '"+scheme+"'")
            for focus in (True,False):
                timed.evaluate("(v)=>document.documentElement.dataset.focusPlay=String(v)",focus)
                for seat in range(4):
                    colors=timed.evaluate("""(seat) => {
                        const rows=[...document.querySelectorAll('#scores .row')];
                        rows.forEach((r,i)=>r.classList.toggle('active',i===seat));
                        return rows.map(r=>{const s=getComputedStyle(r);return [s.borderLeftColor,s.backgroundColor,s.getPropertyValue('--seat-tint').trim(),getComputedStyle(r.querySelector('b')).color]})
                    }""",seat)
                    assert len(colors)==4 and len(set(c[0] for c in colors))==4, colors
                    assert all(c[0]==c[3] for c in colors), colors
                    assert len(set(c[1] for i,c in enumerate(colors) if i!=seat))==1
                    assert colors[seat][1]!=colors[(seat+1)%4][1]
        timed.close()
        page.locator("#preferences").evaluate("(dialog)=>dialog.close()")
        # Controlled guest fixture, independent of the random opening draw.
        page.evaluate("""() => {
         clearTimeout(botTimer);botTimer=null;state.review=null;state.turn=state.me=0
         state.board.fill('');state.last=[];state.rack=table.racks[0]=['?','T','L','R','S','O','E']
         clearDraft();render()
        }""")
        page.locator('#rack button').first.click()
        page.locator('[data-cell="112"]').click()
        page.keyboard.press("a")
        page.locator('#rack button').nth(1).press("Enter")
        page.locator('[data-cell="112"]').focus()
        page.keyboard.press("ArrowRight")
        assert page.evaluate("document.activeElement.dataset.cell")=="113"
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.dataset.cell")=="113"
        assert page.locator('#board button[tabindex="0"]').count()==1
        for _ in range(3):
            page.locator('#shuffle').click()
            assert page.evaluate("draft()")==[[112,'a'],[113,'T']]
            assert page.evaluate("state.rack.slice().sort().join('')")=="?ELORST"
            assert page.locator('#play').is_enabled()
        page.locator('#undo').click()
        assert page.evaluate("draft()")==[]
        page.evaluate("""() => {
         fillRanks([[1,'Test',12,7,1,2400,280,1572,false]])
         const box=el('ownRating');box.replaceChildren()
         showCompetitive('ownRating',{ratedGames:0})
        }""")
        assert page.locator('#rankRows td').all_text_contents()==['1','Test','1572','12','7','1','2400','280']
        assert 'Unrated' in page.locator('#ownRating').text_content()
        page.evaluate("""() => {
         el('ownRating').replaceChildren()
         showCompetitive('ownRating',{rating:1572,ratedGames:12,rank:'Intermediate',peak:1572,ranked:{games:12,wins:7,ties:1,points:2400,best:280},history:[{rating:1571.6,delta:0.2}]})
        }""")
        assert '+1 · 1571 → 1572' in page.locator('#ownRating').text_content()
        for w,h in [(820,1180),(1024,768),(844,390),(320,568)]:
            resize(page,{"width":w,"height":h})
            page.wait_for_function("""() => {
              const board=el('board').getBoundingClientRect(),actions=el('actions').getBoundingClientRect()
              return actions.bottom<=Math.min(innerHeight,el('game').getBoundingClientRect().bottom)+1 &&
                actions.width>0 && (board.bottom<=actions.top || board.right<=actions.left)
            }""",timeout=3000)
            if w==820:
                assert page.locator('#board').bounding_box()['width']>700
        page.evaluate("""() => {
         state.review={actor:1,eligible:[0],words:['AT'],score:2,deadline:Date.now()+60000}
         render()
        }""")
        resize(page,{"width":844,"height":390})
        for toggle in range(2):
            page.locator('#reviewJump').click()
            assert page.locator('#accept').evaluate("(b)=>b===document.activeElement && b.getBoundingClientRect().bottom<=innerHeight+1")
            page.evaluate("el('focusToggle').click()")

        daily=browser.new_page(viewport={"width":390,"height":844},has_touch=True)
        daily.goto(base)
        daily.locator("#guestSolo").click()
        daily.locator("#dailyStart").click()
        daily.locator("#board button").first.wait_for()
        first=daily.evaluate("state.rack.join('')")
        assert len(first)==7
        assert not daily.locator("#pass").is_visible()
        daily.locator("#zoomBoard").click()
        assert daily.evaluate("lens.scale===2")
        daily.locator("#zoomBoard").click()
        assert daily.evaluate("""() => {
          const grid=el('board')
          const fire=(name,points)=>{
            const ev=new Event(name,{bubbles:true,cancelable:true})
            Object.defineProperty(ev,'touches',{value:points.map(clientX=>({clientX,clientY:290}))})
            grid.dispatchEvent(ev)
          }
          fire('touchstart',[150,230]);fire('touchmove',[90,290]);fire('touchend',[])
          return lens.scale===2.5 && !draft().length
        }""")
        daily.evaluate("""() => {
          zoomBoard()
          for(let i=0;i<7;i++)for(let j=0;j<7;j++){
            if(i!==j&&houseWords.has(state.rack[i]+state.rack[j])){
              pending={112:i,113:j};render();return
            }
          }
        }""")
        daily.locator("#play").click()
        daily.locator("#openReplay").click()
        assert daily.locator("#replayGrid .piece").count()==2
        daily.locator("#analyzeTurn").click()
        daily.wait_for_function("!el('analysisText').textContent.includes('Checking')")
        assert "unavailable" not in daily.locator("#analysisText").inner_text()
        daily.locator("#replay button[aria-label='Close replay']").click()
        daily.locator("#dailyRetry").click()
        daily.wait_for_function("state?.daily && !state.over")
        assert daily.evaluate("state.rack.join('')")==first
        assert daily.evaluate("!localStorage.getItem(SOLO_SAVE_KEY)")
        daily.close()
        # Report whether this engine baked materials or used the CSS fallback, and how long board bakes took.
        bake_report=page.evaluate("JSON.stringify({engine:document.documentElement.dataset.materialEngine||'on',boardBakesMs:Materials.stats.filter(s=>s.key[0]==='b').map(s=>s.ms)})")
        print("::notice title=Material engine "+engine.name+"::"+bake_report)
        browser.close()
        print(engine.name, "appearance checks passed; marble luminance", white, black)
