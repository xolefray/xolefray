// Screenshot spreads of the pop-up book.
// usage: node tools/shot.js <outdir> <p> [p ...] [--phone] [--landscape-phone]
//   p = 0 (front cover), 1..12 (spreads), 13 (back cover)
// Each shot opens index.html?p=N with pop-ups already standing (no animation) and reports JS errors.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
  const args = process.argv.slice(2);
  const out = args[0];
  fs.mkdirSync(out, { recursive: true });
  const phone = args.includes('--phone'), lphone = args.includes('--landscape-phone');
  const pages = args.slice(1).filter(a => !a.startsWith('--'));
  const browser = await chromium.launch();
  const vp = phone ? { width: 390, height: 844 } : lphone ? { width: 844, height: 390 } : { width: 1400, height: 820 };
  const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, hasTouch: phone || lphone });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  const file = 'file://' + path.resolve(__dirname, '..', 'index.html');
  for (const p of pages) {
    await page.goto(`${file}?${/^\d+$/.test(p) ? 'p' : 'id'}=${p}&instant&keep`);
    await page.mouse.move(vp.width / 2, vp.height / 2);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(350);
    const f = path.join(out, `${phone ? 'phone' : lphone ? 'lphone' : 'spread'}-${p}.png`);
    await page.screenshot({ path: f });
    console.log(f);
  }
  console.log(errors.length ? 'ERRORS:\n' + [...new Set(errors)].join('\n') : 'no JS errors');
  await browser.close();
})();
