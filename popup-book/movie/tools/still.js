// Render movie stills.  node movie/tools/still.js <outdir> <spec> [<spec> ...] [--sheet name] [--scale 0.5]
//   spec = global seconds ("12.5") or spreadId@localSeconds ("walmart@3.2") or spreadId@all (whole spread every 0.7 s)
// Prints each file path and any JS errors. With --sheet, also writes <outdir>/<name>.jpg contact sheet (labels = spec).
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), { execFileSync } = require('child_process');
(async () => {
  const args = process.argv.slice(2);
  const out = args[0]; fs.mkdirSync(out, { recursive: true });
  const opt = (k, d) => { const i = args.indexOf(k); return i > 0 ? args[i + 1] : d; };
  const sheet = opt('--sheet', null), scale = parseFloat(opt('--scale', '0.5'));
  const book = args.includes('--book');     // crop each still to the book band (title + book + caption)
  const specs = args.slice(1).filter((a, i, arr) => !a.startsWith('--') && !['--sheet', '--scale', '--lang'].includes(arr[i - 1] || ''));
  const b = await chromium.launch();
  const wide = args.includes('--wide');
  const p = await (await b.newContext({ viewport: wide ? { width: 1920, height: 1080 } : { width: 1080, height: 1920 }, deviceScaleFactor: scale })).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  const lang = opt('--lang', '');
  const qs = [wide ? 'fmt=wide' : '', lang ? 'lang=' + lang : ''].filter(Boolean).join('&');
  await p.goto('file://' + path.resolve(__dirname, '..', 'movie.html') + (qs ? '?' + qs : ''));
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  const list = [];
  for (const s of specs) {
    if (/@caps$/.test(s)) {
      const id = s.split('@')[0];
      const info = await p.evaluate(id => Movie.timeline.find(x => x.id === id), id);
      if (!info) { errs.push('unknown spread ' + id); continue; }
      list.push([`${id}@0.6`, info.land + 0.6]);
      info.caps.forEach((c, i) => list.push([`${id}#${i}@${(c.start + 0.9).toFixed(1)}`, info.land + c.start + 0.9]));
    } else if (/@all$/.test(s)) {
      const id = s.split('@')[0];
      const info = await p.evaluate(id => Movie.timeline.find(x => x.id === id), id);
      if (!info) { errs.push('unknown spread ' + id); continue; }
      const endLt = info.turn - info.land;
      for (let lt = -0.6; lt <= endLt + 0.01; lt += 0.7) list.push([`${id}@${lt.toFixed(1)}`, info.land + lt]);
    } else if (s.includes('@')) {
      const [id, lt] = s.split('@');
      const g = await p.evaluate(([id, lt]) => Movie.at(id, +lt), [id, lt]);
      if (g == null) { errs.push('unknown spread ' + id); continue; }
      list.push([s, g]);
    } else list.push([s, +s]);
  }
  const files = [];
  for (const [label, t] of list) {
    await p.evaluate(t => Movie.render(t), t);
    const f = path.join(out, label.replace(/[^\w.@-]/g, '_') + '.png');
    await p.screenshot(book && !wide ? { path: f, clip: { x: 0, y: 470, width: 1080, height: 980 } } : { path: f }); files.push([f, label]); console.log(f, `(t=${t.toFixed(2)})`);
  }
  if (sheet && files.length) {
    const py = `import sys,json\nfrom PIL import Image,ImageDraw\nfs=json.loads(sys.argv[1]);out=sys.argv[2]\nims=[(Image.open(f).convert('RGB'),l) for f,l in fs]\nw,h=ims[0][0].size;tw,th=int(w*.5),int(h*.5);cols=min(4 if w>h else 6,len(ims));rows=(len(ims)+cols-1)//cols\ng=Image.new('RGB',(cols*tw,rows*(th+26)),'white');d=ImageDraw.Draw(g)\nfor i,(im,l) in enumerate(ims):\n  x,y=(i%cols)*tw,(i//cols)*(th+26);g.paste(im.resize((tw,th)),(x,y+26));d.text((x+6,y+6),l,fill='black')\ng.save(out,quality=88)\nprint(out)`;
    console.log(execFileSync('python3', ['-c', py, JSON.stringify(files), path.join(out, sheet + '.jpg')]).toString().trim());
  }
  console.log(errs.length ? 'ERRORS:\n' + [...new Set(errs)].join('\n') : 'no JS errors');
  await b.close();
})();
