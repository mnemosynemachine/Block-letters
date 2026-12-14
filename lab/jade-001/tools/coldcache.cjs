// Cold-cache transfer: fresh browser context, HTTP cache disabled, every response's
// encoded bytes summed from the network layer (not the Resource Timing API).
//   node tools/coldcache.cjs <url-without-query> [exp ...]
const { chromium } = require('playwright');
const [url, ...exps] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(); const out = {};
  for (const exp of exps.length ? exps : ['003']) for (const q of ['', '&fmt=avif', '&tier=1']) {
    const ctx = await b.newContext({ viewport: { width: 820, height: 1180 }, deviceScaleFactor: 2 });
    const page = await ctx.newPage(); const cdp = await ctx.newCDPSession(page);
    await cdp.send('Network.enable'); await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    let bytes = 0, n = 0; const kinds = {};
    const urls = {}; cdp.on('Network.responseReceived', e => { urls[e.requestId] = e.response.url; });
    cdp.on('Network.loadingFinished', e => { bytes += e.encodedDataLength; n++; const u = urls[e.requestId] || ''; const k = u.match(/\.(\w+)(\?|$)/)?.[1] || 'html'; kinds[k] = (kinds[k] || 0) + e.encodedDataLength; });
    await page.goto(`${url}?exp=${exp}${q}`, { waitUntil: 'networkidle' });
    await page.waitForSelector('body[data-ready="1"]');
    out[`exp ${exp}${q || ' (webp 2x)'}`] = { requests: n, totalKB: +(bytes / 1024).toFixed(1), byType: Object.fromEntries(Object.entries(kinds).map(([k, v]) => [k, +(v / 1024).toFixed(1)])) };
    await ctx.close();
  }
  console.log(JSON.stringify(out, null, 1)); await b.close();
})();
