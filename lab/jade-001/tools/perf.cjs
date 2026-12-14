// Repeatable performance probe (Chromium only; WebKit is not installed here).
//   node tools/perf.cjs <url>
const { chromium } = require('playwright');
const url = process.argv[2];
(async () => {
  const b = await chromium.launch();
  const out = {};
  for (const [label, q, throttle] of [['webp', '', 1], ['avif', '?fmt=avif', 1], ['webp-cpu4x', '', 4], ['avif-cpu4x', '?fmt=avif', 4], ['webp-1x-tier', '?tier=1', 1]]) {
    const runs = [];
    for (let k = 0; k < 5; k++) {
      const ctx = await b.newContext({ viewport: { width: 820, height: 1180 }, deviceScaleFactor: 2, hasTouch: true });
      const page = await ctx.newPage();
      const cdp = await ctx.newCDPSession(page);
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: throttle });
      await page.goto(url + q, { waitUntil: 'load' });
      await page.waitForSelector('body[data-ready="1"]');
      const lab = await page.evaluate(() => window.__lab);
      // tap-to-place latency: select rack tile, tap cell, time to next painted frame
      const place = await page.evaluate(async () => {
        const t = [];
        for (let n = 0; n < 5; n++) {
          document.querySelector('.rtile').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerId: 1 }));
          document.querySelector('.rtile').dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 1 }));
          const empty = [...document.querySelectorAll('.cell')].find(c => c.getAttribute('aria-label').endsWith('empty') && !c.getAttribute('aria-label').includes('blank'));
          const t0 = performance.now(); empty.click(); const t1 = performance.now();
          await new Promise(r => requestAnimationFrame(r));
          t.push(t1 - t0);
          document.getElementById('recall').click();
        }
        return t;
      });
      const m = await cdp.send('Performance.enable').then(() => cdp.send('Performance.getMetrics'));
      const get = n => m.metrics.find(x => x.name === n)?.value;
      runs.push({ readyMs: lab.readyMs, bytes: lab.bytes, decoded: lab.decodedBytes, placeMs: Math.max(...place), heapMB: get('JSHeapUsedSize') / 1048576, nodes: get('Nodes') });
      await ctx.close();
    }
    const med = k => { const v = runs.map(r => r[k]).sort((a, c) => a - c); return +v[2].toFixed(2); };
    out[label] = { readyMs_median: med('readyMs'), transferKB: +(runs[0].bytes / 1024).toFixed(1), decodedMB: +(runs[0].decoded / 1048576).toFixed(1), worstPlaceHandlerMs_median: med('placeMs'), jsHeapMB: med('heapMB'), domNodes: runs[0].nodes };
  }
  console.log(JSON.stringify(out, null, 1));
  await b.close();
})();
