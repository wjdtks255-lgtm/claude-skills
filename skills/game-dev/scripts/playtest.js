#!/usr/bin/env node
// Headless playtest for an HTML game: load it, press keys, catch console
// errors, save screenshots. Exit code 1 if the page threw any error.
// usage: node playtest.js game.html [--keys "Space,ArrowLeft"] [--seconds 4]
//        [--out DIR] [--mobile]
const path = require('path'), fs = require('fs');
let pw;
try { pw = require('playwright'); } catch (e) {
  try { pw = require('/usr/lib/node_modules/playwright'); } catch (e2) {
    console.error('playwright not found: npm i -g playwright && npx playwright install chromium');
    process.exit(2);
  }
}
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const withVal = new Set(['--keys', '--seconds', '--out']);
const file = args.find((a, i) => !a.startsWith('--') && !withVal.has(args[i - 1]));
if (!file) { console.error('usage: node playtest.js game.html [--keys K1,K2] [--seconds N] [--out DIR] [--mobile]'); process.exit(2); }
const keys = opt('--keys', 'Space,ArrowRight,ArrowLeft,ArrowUp').split(',').filter(Boolean);
const secs = parseFloat(opt('--seconds', '4'));
const out = opt('--out', path.join(path.dirname(path.resolve(file)), 'playtest'));
const mobile = args.includes('--mobile');
fs.mkdirSync(out, { recursive: true });

(async () => {
  const browser = await pw.chromium.launch();
  const ctx = await browser.newContext(mobile
    ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 }
    : { viewport: { width: 1000, height: 700 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  await page.goto('file://' + path.resolve(file));
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(out, '1-start.png') });
  // start the game (title screen) with a click/tap and Space
  const vp = page.viewportSize();
  if (mobile) await page.touchscreen.tap(vp.width / 2, vp.height / 2);
  else await page.mouse.click(vp.width / 2, vp.height / 2);
  await page.keyboard.press('Space');
  const t0 = Date.now(); let i = 0, shot = 2;
  while (Date.now() - t0 < secs * 1000) {
    const k = keys[i++ % keys.length];
    await page.keyboard.down(k); await page.waitForTimeout(120); await page.keyboard.up(k);
    if (Date.now() - t0 > (shot - 1) * secs * 1000 / 3 && shot <= 3) {
      await page.screenshot({ path: path.join(out, `${shot}-play.png`) }); shot++;
    }
  }
  const fps = await page.evaluate(() => new Promise(r => {
    let n = 0; const s = performance.now();
    const f = () => { n++; performance.now() - s < 1000 ? requestAnimationFrame(f) : r(n); };
    requestAnimationFrame(f);
  }));
  await page.screenshot({ path: path.join(out, '4-end.png') });
  await browser.close();
  console.log(`screens: ${out}/{1-start,2-play,3-play,4-end}.png  rAF/s: ${fps}`);
  if (errors.length) { console.log(`ERRORS (${errors.length}):\n` + [...new Set(errors)].slice(0, 15).join('\n')); process.exit(1); }
  console.log('no errors');
})().catch(e => { console.error('playtest failed:', e.message); process.exit(2); });
