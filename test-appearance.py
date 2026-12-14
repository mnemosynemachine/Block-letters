"""Real browser regression test. Run against the local static docs directory."""
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright
import os

base=os.environ.get("BLOCK_LETTERS_TEST_URL","http://127.0.0.1:8766/")
out=Path("appearance-screenshots")
out.mkdir(exist_ok=True)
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
        page.locator("#preferences button[aria-label='Close settings']").click()
        page.screenshot(path=str(out/(engine.name+"-light.png")))
        page.reload()
        page.wait_for_function("document.documentElement.dataset.resolvedAppearance === 'light'")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(255, 255, 255)"
        page.locator("#guestSolo").click()
        page.locator("#difficulty").select_option("easy")
        page.locator("#format").select_option("casual")
        page.locator("#soloStart").click()
        page.locator("#board button").first.wait_for(timeout=30000)
        page.locator("#back").click()
        page.locator("#soloStart").click()
        page.locator("#confirmDialog").wait_for()
        page.locator("#confirmNo").click()
        assert page.locator("#soloResumeBox").is_visible()
        page.locator("#soloStart").click()
        page.locator("#confirmYes").click()
        page.locator("#board button").first.wait_for(timeout=30000)
        def board_style(theme):
            page.locator("#appearance").click()
            page.locator("#boardTheme").select_option(theme)
            page.locator("#preferences button[aria-label='Close settings']").click()
            page.wait_for_timeout(400)
            assert page.evaluate("document.documentElement.dataset.board")==theme
            assert "letters left" in page.locator("#bag").text_content().lower()
            rack_tile=page.locator("#rack button").first
            assert rack_tile.evaluate("(e)=>getComputedStyle(e).color") != rack_tile.evaluate("(e)=>getComputedStyle(e).backgroundColor")
            assert rack_tile.evaluate("(e)=>getComputedStyle(e).color") != ""
            image=page.locator("#board").screenshot()
            (out/(engine.name+"-"+theme+".png")).write_bytes(image)
            with Image.open(BytesIO(image)) as im:
                return ImageStat.Stat(im.convert("L")).mean[0]
        for theme in ("classic","walnut","dark","minimal","ocean","terracotta","glass","bamboo"):
            board_style(theme)
        white=board_style("marble")
        black=board_style("black-marble")
        assert white>155 and black<135 and white-black>50, (engine.name,white,black)
        page.locator("#appearance").click()
        page.locator("#appearanceChoice").select_option("dark")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(21, 24, 27)"
        page.locator("#appearanceChoice").select_option("auto")
        page.emulate_media(color_scheme="light")
        page.wait_for_function("document.documentElement.dataset.resolvedAppearance === 'light'")
        browser.close()
        print(engine.name, "appearance checks passed; marble luminance", white, black)
