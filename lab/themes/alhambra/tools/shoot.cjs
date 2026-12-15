// Screenshots + measurements for the lab page.
//   node tools/shoot.cjs <url> <out_dir> [--perf]
const { chromium, devices } = require('playwright');
const fs = require('fs');
const [url, out] = process.argv.slice(2);
const perf = process.argv.includes('--perf');
fs.mkdirSync(out, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const shots = [
    ['ipad-portrait', { viewport: { width: 820, height: 1180 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }],
    ['ipad-landscape', { viewport: { width: 1180, height: 820 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }],
    ['phone', { ...devices['iPhone 13'] }],
    ['desktop', { viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 2 }],
  ];
  const results = {};
  for (const [name, opts] of shots) {
    const ctx = await browser.newContext(opts);
    const page = await ctx.newPage();
    const errs = []; page.on('pageerror', e => errs.push(String(e))); page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.waitForSelector('body[data-ready="1"]');
    await page.screenshot({ path: `${out}/${name}.png` });
    results[name] = { lab: await page.evaluate(() => window.__lab), errors: errs };
    if (name === 'ipad-portrait') {
      const b = await page.locator('#boardwrap').boundingBox();
      await page.screenshot({ path: `${out}/board-full.png`, clip: b });
      // construction close-up: south-west corner, frame, rack in the same view
      await page.screenshot({ path: `${out}/closeup-corner.png`, clip: { x: b.x, y: b.y + b.height * 0.55, width: b.width * 0.45, height: b.height * 0.45 } });
      await page.screenshot({ path: `${out}/closeup-tiles.png`, clip: { x: b.x + b.width * 0.2, y: b.y + b.height * 0.32, width: b.width * 0.42, height: b.height * 0.34 } });
      const r = await page.locator('#rackwrap').boundingBox();
      await page.screenshot({ path: `${out}/rack-occupied.png`, clip: r });
      // interaction: drag Q from the rack onto H9 (below the centre)
      const q = await page.locator('.rtile').first().boundingBox();
      const h9 = await page.locator('.cell[data-i="127"]').boundingBox();
      await page.mouse.move(q.x + q.width / 2, q.y + q.height / 2);
      await page.mouse.down();
      for (let k = 1; k <= 12; k++) await page.mouse.move(q.x + q.width / 2 + (h9.x + h9.width / 2 - q.x - q.width / 2) * k / 12, q.y + q.height / 2 + (h9.y + h9.height / 2 - q.y - q.height / 2) * k / 12);
      await page.waitForTimeout(250);
      await page.screenshot({ path: `${out}/drag-midflight.png` });
      await page.mouse.up();
      await page.waitForTimeout(100);
      results.dragPlaced = await page.evaluate(() => document.querySelector('.cell[data-i="127"]').getAttribute('aria-label'));
      results.dropToFrameMs = await page.evaluate(() => window.__lastDropMs);
      // hit-test accuracy: click the centre of every cell and check the inverse mapping
      // Hit-test agreement: the visible cell boxes are placed with the forward
      // homography; drops use the inverse. Probe 9 points inside every cell.
      results.hitTest = await page.evaluate(() => {
        // 9 points inside every square, placed in board (u,v) space and projected with the forward
        // homography (true geometry, works for perspective). Each must hit-test back to its square,
        // and the element under the finger must be that square's button.
        let n = 0, bad = 0, badEl = 0;
        for (let r = 0; r < 15; r++) for (let c = 0; c < 15; c++) {
          for (const fx of [0.06, 0.5, 0.94]) for (const fy of [0.06, 0.5, 0.94]) {
            const [x, y] = window.__fwdClient((c + fx) / 15, (r + fy) / 15);
            n++; if (window.__cellAtClient(x, y) !== r * 15 + c) bad++;
            const el = document.elementFromPoint(x, y);
            if (!el || !el.classList.contains('cell') || +el.dataset.i !== r * 15 + c) badEl++;
          }
        }
        return { probes: n, mismatches: bad, elementMismatches: badEl };
      });
      void (() => {
        let n = 0, bad = 0;
        return { probes: n, mismatches: bad };
      });
      await page.screenshot({ path: `${out}/after-drop.png`, clip: { x: b.x + b.width * 0.3, y: b.y + b.height * 0.35, width: b.width * 0.4, height: b.height * 0.3 } });
      await page.locator('#empty').click();
      await page.screenshot({ path: `${out}/rack-empty.png`, clip: r });
    }
    await ctx.close();
  }
  fs.writeFileSync(`${out}/results.json`, JSON.stringify(results, null, 1));
  console.log(JSON.stringify(results, null, 1));
  await browser.close();
})();
