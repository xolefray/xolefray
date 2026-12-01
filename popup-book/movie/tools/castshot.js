// node movie/tools/castshot.js <out.png> [who,who]   -> full-page PNG of the cast sheet (reports JS errors)
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const out = process.argv[2], who = process.argv[3];
  const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 2300, height: 900 } })).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(__dirname, '..', 'castsheet.html') + (who ? '?who=' + who : ''));
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  await p.screenshot({ path: out, fullPage: true });
  console.log(out); console.log(errs.length ? 'ERRORS:\n' + errs.join('\n') : 'no JS errors');
  await b.close();
})();
