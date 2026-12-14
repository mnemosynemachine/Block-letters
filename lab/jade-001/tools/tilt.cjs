const { chromium, devices } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ ...devices['iPhone 13'] });
  await ctx.grantPermissions(['accelerometer', 'gyroscope', 'magnetometer'], {origin: 'http://localhost:8765'});
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e))); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await p.goto('http://localhost:8765/index.html?exp=005');
  await p.waitForSelector('body[data-ready="1"]');
  console.log(await p.evaluate(() => [matchMedia('(prefers-reduced-motion: reduce)').matches, typeof DeviceOrientationEvent.requestPermission, localStorage.getItem('tileTilt')]));
  await p.click('#tilt'); await p.waitForTimeout(300);
  const r = await p.evaluate(async () => {
    const btn = document.querySelector('#tilt');
    const out = {hidden: btn.hidden, label: btn.textContent};
    const fire = (b, g) => window.dispatchEvent(Object.assign(new Event('deviceorientation'), {beta: b, gamma: g, alpha: 0}));
    fire(40, 0); for (let k = 0; k < 30; k++) { fire(40 + 10, 8); await new Promise(r => requestAnimationFrame(r)); }
    await new Promise(r => setTimeout(r, 400));
    out.wrapT = document.querySelector('#boardwrap').style.transform;
    out.glint = document.querySelector('.glint').style.backgroundPosition;
    // exactness: probe each square centre through the shifted picture
    let bad = 0;
    for (let i = 0; i < 225; i++) { const u = (i % 15 + .5) / 15, v = (Math.floor(i / 15) + .5) / 15; const [x, y] = __fwdClient(u, v);
      if (__cellAtClient(x, y) !== i) bad++; const el = document.elementFromPoint(x, y); if (!el || !el.classList.contains('cell') || +el.dataset.i !== i) bad++; }
    out.bad = bad; return out;
  });
  await p.screenshot({path: '/tmp/tilt-phone.png'});
  console.log(JSON.stringify(r), errs);
  await b.close();
})();
