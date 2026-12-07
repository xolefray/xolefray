// Render the movie to MP4 (video only) + cues.json, in parallel workers.
//   node movie/tools/render.js <outdir> [--workers 3] [--from s] [--to s] [--crf 18]
// Each worker opens movie.html, renders frames i/30 with Movie.render(t), captures JPEG via CDP and pipes them
// into its own ffmpeg (libx264). Segments are joined with the concat demuxer (-c copy).
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), { spawn, execFileSync } = require('child_process');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const out = args[0]; fs.mkdirSync(out, { recursive: true });
const WIDE = args.includes('--wide');
const VP = WIDE ? { width: 1920, height: 1080 } : { width: 1080, height: 1920 };
const LANG = opt('--lang', '');
const QS = [WIDE ? 'fmt=wide' : '', LANG ? 'lang=' + LANG : ''].filter(Boolean).join('&');
const PAGE = 'file://' + path.resolve(__dirname, '..', 'movie.html') + (QS ? '?' + QS : '');

async function openPage() {
  const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: VP, deviceScaleFactor: 1 })).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto(PAGE);
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  return { b, p, errs };
}

// Chrome stops rasterising some large 3D layers after ~1000 frames in one page, so each worker renders in short
// chunks, each on a fresh page (a short run is always clean).
const CHUNK = 150;
async function freshPage(b) {
  const ctx = await b.newContext({ viewport: VP, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto(PAGE);
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  return { ctx, p, errs, cdp: await ctx.newCDPSession(p) };
}
async function worker(k, f0, f1, crf) {
  const b = await chromium.launch();
  let cur = null; const errs = [];
  const seg = path.join(out, `seg${String(k).padStart(2, '0')}.mp4`);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', String(crf), '-pix_fmt', 'yuv420p', '-r', '30', '-g', '60', seg], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    if ((f - f0) % CHUNK === 0) {
      if (cur) { errs.push(...cur.errs); await cur.ctx.close(); }
      cur = await freshPage(b);
    }
    const { p, cdp } = cur;
    await p.evaluate(t => Movie.render(t), f / 30);
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 94 });
    if (!ff.stdin.write(Buffer.from(data, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if ((f - f0) % 300 === 0) console.log(`worker ${k}: frame ${f} (${f - f0}/${f1 - f0}) ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  if (cur) errs.push(...cur.errs);
  await b.close();
  if (errs.length) console.log(`worker ${k} JS errors:`, [...new Set(errs)].join(' | '));
  return seg;
}

(async () => {
  const workers = +opt('--workers', 3), crf = +opt('--crf', 18);
  const { b, p } = await openPage();
  const duration = await p.evaluate(() => Movie.duration);
  const cues = await p.evaluate(() => Movie.cues);
  const timeline = await p.evaluate(() => Movie.timeline);
  await b.close();
  const from = +opt('--from', 0), to = Math.min(+opt('--to', duration), duration);
  fs.writeFileSync(path.join(out, 'cues.json'), JSON.stringify({ duration, from, to, cues, timeline }, null, 1));
  const F0 = Math.round(from * 30), F1 = Math.round(to * 30), n = F1 - F0;
  console.log(`rendering ${n} frames (${(n / 30).toFixed(2)} s) with ${workers} workers`);
  const ranges = [...Array(workers)].map((_, k) => [F0 + Math.floor(n * k / workers), F0 + Math.floor(n * (k + 1) / workers)]);
  const t0 = Date.now();
  const segs = await Promise.all(ranges.map(([a, z], k) => worker(k, a, z, crf)));
  const list = path.join(out, 'segs.txt');
  fs.writeFileSync(list, segs.map(s => `file '${s}'`).join('\n') + '\n');
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', path.join(out, 'video.mp4')]);
  console.log(`done in ${((Date.now() - t0) / 1000).toFixed(0)} s -> ${path.join(out, 'video.mp4')}`);
})();
