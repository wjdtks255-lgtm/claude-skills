#!/usr/bin/env node
// Post-deploy smoke test: open a site on desktop and phone, report HTTP
// status, console errors, failed requests, load time, mobile overflow, and
// save screenshots. Exit 1 if any check fails.
// usage: node smoke.js URL [--paths /,/about] [--out DIR] [--wait MS] [--expect TEXT]
const path = require('path'), fs = require('fs');
let pw;
try { pw = require('playwright'); } catch (e) {
  try { pw = require('/usr/lib/node_modules/playwright'); } catch (e2) {
    console.error('playwright not found: npm i -g playwright && npx playwright install chromium'); process.exit(2);
  }
}
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const withVal = new Set(['--paths', '--out', '--wait', '--expect']);
const base = args.find((a, i) => !a.startsWith('--') && !withVal.has(args[i - 1]));
if (!base) { console.error('usage: node smoke.js URL [--paths /,/about] [--out DIR] [--wait MS] [--expect TEXT]'); process.exit(2); }
const paths = opt('--paths', '/').split(',').filter(Boolean);
const out = opt('--out', 'smoke');
const wait = parseInt(opt('--wait', '1500'), 10);
const expect = opt('--expect', '');
fs.mkdirSync(out, { recursive: true });

const views = {
  desktop: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 },
  mobile: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1,
            userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' },
};

(async () => {
  const browser = await pw.chromium.launch();
  let failed = 0;
  for (const p of paths) {
    const url = new URL(p, base).toString();
    for (const [name, v] of Object.entries(views)) {
      const ctx = await browser.newContext(v);
      const page = await ctx.newPage();
      const errs = [], bad = [], blocked = [];
      page.on('pageerror', e => errs.push(e.message));
      page.on('console', m => { if (m.type() === 'error' && !m.text().includes('ERR_TUNNEL_CONNECTION_FAILED')) errs.push(m.text()); });
      page.on('response', r => { if (r.status() >= 400) bad.push(`${r.status()} ${r.url()}`); });
      page.on('requestfailed', r => {
        const why = r.failure()?.errorText || '';
        // blocked by this machine's proxy, not a site bug
        if (why.includes('ERR_TUNNEL_CONNECTION_FAILED')) blocked.push(new URL(r.url()).host);
        else bad.push(`FAILED ${r.url()} (${why})`);
      });
      const t0 = Date.now(); let status = 0, note = '';
      try {
        const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
        status = resp ? resp.status() : 0;
        await page.waitForLoadState('load', { timeout: 15000 }).catch(() => {});
        await page.waitForTimeout(wait);
      } catch (e) { note = e.message.split('\n')[0]; }
      const ms = Date.now() - t0;
      const info = await page.evaluate(() => ({
        title: document.title,
        overflow: document.documentElement.scrollWidth - window.innerWidth,
        viewportMeta: !!document.querySelector('meta[name=viewport]'),
        text: (document.body && document.body.innerText || '').slice(0, 20000),
      })).catch(() => ({ title: '', overflow: 0, viewportMeta: true, text: '' }));
      const slug = (p.replace(/[^a-z0-9]+/gi, '_').replace(/^_|_$/g, '') || 'home') + '-' + name;
      await page.screenshot({ path: path.join(out, slug + '.png') }).catch(() => {});
      const problems = [];
      if (!(status >= 200 && status < 400)) problems.push(`HTTP ${status || 'none'} ${note}`);
      if (errs.length) problems.push(`${errs.length} console error(s): ` + [...new Set(errs)].slice(0, 3).join(' | ').slice(0, 300));
      if (bad.length) problems.push(`${bad.length} bad request(s): ` + [...new Set(bad)].slice(0, 3).join(' | ').slice(0, 300));
      if (name === 'mobile' && !info.viewportMeta) problems.push('no <meta name="viewport"> (renders zoomed out on phones)');
      if (name === 'mobile' && info.overflow > 4) problems.push(`mobile horizontal overflow ${info.overflow}px`);
      if (expect && !info.text.includes(expect)) problems.push(`text "${expect}" not found`);
      if (ms > 8000) problems.push(`slow load ${ms} ms`);
      failed += problems.length ? 1 : 0;
      console.log(`${problems.length ? 'FAIL' : 'OK  '} ${name.padEnd(7)} ${url}  ${status} ${ms}ms "${info.title.slice(0, 40)}"  ${out}/${slug}.png`);
      for (const pr of problems) console.log('     - ' + pr);
      if (blocked.length) console.log(`     ~ not checked, host blocked from this machine: ${[...new Set(blocked)].join(', ')}`);
      await ctx.close();
    }
  }
  await browser.close();
  console.log(failed ? `${failed} check(s) failed` : 'all checks passed');
  process.exit(failed ? 1 : 0);
})().catch(e => { console.error('smoke failed:', e.message); process.exit(2); });
