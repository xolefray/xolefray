/* PopupBook engine: 3D page turns + fold-up paper pieces.
   Spreads register with PopupBook.addSpread({...}) (see spreads/README.md), then PopupBook.start(). */
(() => {
  'use strict';
  const SW = 1260, SH = 680;            // stage design size
  const PW = 600;                       // page width (spread is 1200 x 408)
  const TURN = 1100, TURN_FAST = 320;   // ms, must match .leaf transition in CSS
  const OPEN = { tilt: 36, ty: 70, zoom: 1, shift: 0 };
  const CLOSED = { tilt: 10, ty: -28, zoom: 1.3 };
  const spreads = [], filmPages = {};
  const filmMode = () => document.body.classList.contains('movie');
  let credits = '';
  const q = new URLSearchParams(location.search);
  const $ = (s, r = document) => r.querySelector(s);
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const wait = ms => new Promise(r => setTimeout(r, ms));

  /* ---------------- audio ---------------- */
  const Sound = (() => {
    const SRC = { turn: 'assets/audio/page-turn.mp3', open: 'assets/audio/book-open.mp3', pop: 'assets/audio/pop.mp3', sparkle: 'assets/audio/sparkle.mp3', whoosh: 'assets/audio/whoosh.mp3', music: 'assets/audio/music.mp3' };
    const MUSIC_VOL = 0.32;
    let ctx = null, out = null, music = null, mGain = null, started = false, on = true;
    const bufs = {};
    const fileMode = location.protocol === 'file:';
    function start() {
      if (started) { if (ctx && ctx.state === 'suspended') ctx.resume().catch(() => {}); return; }
      started = true;
      try { ctx = new (window.AudioContext || window.webkitAudioContext)(); out = ctx.createGain(); out.gain.value = 1; out.connect(ctx.destination); ctx.resume().catch(() => {}); } catch (e) { ctx = null; }
      if (ctx) for (const k of ['turn', 'open', 'pop', 'sparkle', 'whoosh']) {
        fetch(SRC[k]).then(r => { if (!r.ok) throw new Error(k); return r.arrayBuffer(); })
          .then(b => new Promise((res, rej) => ctx.decodeAudioData(b, res, rej)))
          .then(buf => { bufs[k] = buf; }).catch(() => {});
      }
      try {
        music = new Audio(SRC.music); music.loop = true; music.preload = 'auto';
        if (ctx && !fileMode) { const src = ctx.createMediaElementSource(music); mGain = ctx.createGain(); mGain.gain.value = 0; src.connect(mGain); mGain.connect(out); }
        else music.volume = 0;
        music.play().then(() => fade(on ? MUSIC_VOL : 0, 3)).catch(() => {});
      } catch (e) { music = null; }
    }
    function fade(to, secs) {
      if (!music) return;
      if (mGain && ctx) { const g = mGain.gain, t = ctx.currentTime; g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(to, t + secs); return; }
      const from = music.volume, steps = Math.max(1, secs * 20); let i = 0;
      const id = setInterval(() => { i++; try { music.volume = Math.max(0, Math.min(1, from + (to - from) * i / steps)); } catch (e) {} if (i >= steps) clearInterval(id); }, 50);
    }
    function play(k, o = {}) {
      if (!on || !started) return;
      const rate = o.rate || 1, vol = o.vol == null ? 1 : o.vol, at = o.at || 0;
      if (ctx && bufs[k]) {
        const s = ctx.createBufferSource(), g = ctx.createGain();
        s.buffer = bufs[k]; s.playbackRate.value = rate; g.gain.value = vol;
        s.connect(g); g.connect(out); s.start(ctx.currentTime + at); return;
      }
      setTimeout(() => { try { const a = new Audio(SRC[k]); a.volume = Math.min(1, vol); a.play().catch(() => {}); } catch (e) {} }, at * 1000);
    }
    function toggle() {
      on = !on;
      if (music) { if (on && music.paused) music.play().catch(() => {}); fade(on ? MUSIC_VOL : 0, on ? 1.2 : .4); }
      return on;
    }
    return { start, play, toggle, get on() { return on; } };
  })();

  /* ---------------- state ---------------- */
  let book, spin, stage, area, cap, portrait = false, leaves = [], sets = [], N = 0, cur = 0, busy = false, queued = null, autoTimer = null, autoOn = false, opened = false;

  function storyHTML(s, forCaption) {
    return (s.chapter ? `<div class="chap">${s.chapter}</div>` : '') +
      (s.title ? `<h2>${s.title}</h2>` : '') +
      (s.story ? `<div class="story-body">${s.story}</div>` : '') +
      (forCaption && s.captionExtra ? `<div class="cap-extra">${s.captionExtra}</div>` : '');
  }

  function face(p, side) {
    const f = el('div', 'face ' + side);
    if (p.kind === 'cover') { f.classList.add('cover-face'); f.innerHTML = '<img src="assets/img/cover.jpg" alt="Our Adventure Book">'; return f; }
    if (p.kind === 'back') {
      f.classList.add('back-face');
      f.innerHTML = `<div class="back-inner"><div class="back-mono">Brian <span>&amp;</span> Marlin</div><div class="back-date">est. February 7, 2024</div><div class="back-credits">${credits}</div></div>`;
      return f;
    }
    const s = p.s, pos = p.kind;
    f.classList.add('page', 'sp-' + s.id, 'page-' + pos);
    // film mode: the text page becomes a second pop-up scene (PopupBook.filmPage), no story card
    const fp = filmMode() && filmPages[s.id], storyPage = (s.storyOn || 'left') === pos;
    if (fp && storyPage) {
      f.classList.add('film-page');
      if (fp.bg) f.style.background = fp.bg;
      if (fp.keepArt) f.append(el('div', 'art', s[pos] || ''));
      f.append(el('div', 'art film-art', fp.art || ''));
      return f;
    }
    const bg = s[pos + 'Bg']; if (bg) f.style.background = bg;
    f.append(el('div', 'art', s[pos] || ''));
    if (storyPage && (s.title || s.story)) {
      const st = el('div', 'story', storyHTML(s));
      if (s.storyStyle) st.style.cssText = s.storyStyle;
      f.append(st);
    }
    return f;
  }

  function popEl(p, k, set) {
    const type = p.type || 'stand';
    const x = +p.x || 0, y = +p.y || 0, w = +p.w || 100, h = +p.h || 100;
    const d = (p.d != null ? +p.d : k * 0.12) + 0.05;
    const e = el('div', `pop pop-${type}${p.cls ? ' ' + p.cls : ''}`);
    e.style.cssText = `left:${x}px;top:${y - h}px;width:${w}px;height:${h}px;--stand:${p.stand != null ? p.stand : 80}deg;--d:${d.toFixed(2)}s;--lift:${p.lift != null ? p.lift : 30}px;${p.style || ''}`;
    if (type === 'flap') {
      e.innerHTML = `<div class="flap-under">${p.under || ''}</div><div class="flap"><div class="flap-front">${p.html || ''}<span class="flap-hint">${p.hint || 'lift me!'}</span></div><div class="flap-back">${p.back || ''}</div></div>`;
      e.setAttribute('role', 'button'); e.setAttribute('tabindex', '-1'); e.setAttribute('aria-label', p.label || 'Lift the flap');
    } else {
      e.append(el('div', 'pop-body' + (p.sway ? ' sway' : '') + (p.bob ? ' bob' : ''), p.html || ''));
      if (type === 'stand' && p.shade !== false) {
        const sh = el('div', 'pop-shade');
        const sd = Math.min(h * 0.22, 46);
        sh.style.cssText = `left:${x + w * 0.04}px;top:${y}px;width:${w * 0.92}px;height:${sd}px;--d:${d.toFixed(2)}s`;
        set.append(sh);
      }
    }
    return e;
  }

  function build() {
    book = $('#book'); stage = $('#stage'); area = $('#area'); cap = $('#caption');
    const pages = [{ kind: 'cover' }];
    let folio = 0;
    spreads.forEach((s, i) => {
      pages.push({ kind: 'left', s, i, folio: i > 0 ? ++folio : 0 });
      pages.push({ kind: 'right', s, i, folio: i < spreads.length - 1 ? ++folio : 0 });
    });
    pages.push({ kind: 'back' });
    N = pages.length / 2;
    spin = el('div', 'spin'); book.append(spin);
    spin.append(el('div', 'board l'), el('div', 'board r'));
    for (let j = 0; j < N; j++) {
      const leaf = el('div', 'leaf');
      leaf.append(face(pages[2 * j], 'front'), face(pages[2 * j + 1], 'back'));
      spin.append(leaf); leaves.push(leaf);
    }
    const layer = el('div', 'pops');
    layer.style.setProperty('--pz', (N * 0.6 + 4).toFixed(1) + 'px');
    spreads.forEach(s => {
      const set = el('div', 'popset sp-' + s.id);
      const fp = filmMode() && filmPages[s.id];
      (s.pops || []).concat(fp && fp.pops ? fp.pops : []).forEach((p, k) => set.append(popEl(p, k, set)));
      layer.append(set); sets.push(set);
    });
    spin.append(layer);
    // dots
    const dots = $('#dots');
    for (let c = 0; c <= N; c++) {
      const b = el('button', 'dot'); b.type = 'button';
      b.setAttribute('aria-label', c === 0 ? 'Front cover' : c === N ? 'Back cover' : 'Page ' + c + ': ' + (spreads[c - 1].title || '').replace(/<[^>]+>/g, ''));
      b.addEventListener('click', ev => { ev.stopPropagation(); userGo(c); });
      dots.append(b);
    }
  }

  /* ---------------- book pose & leaves ---------------- */
  function pose() {
    const closedFront = cur === 0, closedBack = cur === N;
    const P = closedFront || closedBack ? { ...CLOSED, shift: closedFront ? -PW / 2 : PW / 2 } : OPEN;
    const b = book.style;
    b.setProperty('--tilt', P.tilt + 'deg'); b.setProperty('--ty', P.ty + 'px');
    b.setProperty('--zoom', P.zoom); b.setProperty('--shift', P.shift + 'px');
    stage.classList.toggle('closed', closedFront || closedBack);
    book.querySelector('.board.l').classList.toggle('hide', cur === 0);
    book.querySelector('.board.r').classList.toggle('hide', cur === N);
  }
  function leafState(j) {
    const t = j < cur;
    leaves[j].classList.toggle('turned', t);
    leaves[j].style.setProperty('--z', ((t ? j : N - j) * 0.6).toFixed(1) + 'px');
  }
  function windowLeaves(a, b) {
    const lo = Math.min(a, b) - 2, hi = Math.max(a, b) + 1;
    leaves.forEach((l, j) => l.classList.toggle('far', j < lo || j > hi));
  }

  /* ---------------- pop-ups ---------------- */
  function raise(c, quiet) {
    const set = sets[c - 1]; if (!set) return;
    set.classList.remove('folding'); set.classList.add('on');
    void set.offsetWidth;
    set.classList.add('up');
    if (quiet) return;
    const pops = [...set.querySelectorAll('.pop-stand,.pop-float')].slice(0, 5);
    pops.forEach(p => Sound.play('pop', { at: parseFloat(p.style.getPropertyValue('--d')) + 0.08, rate: 0.85 + Math.random() * 0.35, vol: 0.35 }));
    const s = spreads[c - 1];
    if (s.sfx) Sound.play(s.sfx, { at: 0.9, vol: 0.55 });
  }
  function fold(c) {
    const set = sets[c - 1]; if (!set || !set.classList.contains('on')) return 0;
    set.querySelectorAll('.pop-flap.open').forEach(f => f.classList.remove('open'));
    set.classList.add('folding'); set.classList.remove('up');
    return 360;
  }
  function hide(c) { const set = sets[c - 1]; if (set) set.classList.remove('on', 'folding', 'up'); }

  /* ---------------- navigation ---------------- */
  async function go(to, fast) {
    to = Math.max(0, Math.min(N, to));
    if (busy) { queued = to; return; }
    if (to === cur) return;
    busy = true;
    if (!opened) { opened = true; $('#hint').classList.add('gone'); }
    const multi = Math.abs(to - cur) > 1;
    windowLeaves(cur, to);
    const f = fold(cur);
    const zoomOut = portrait && focusOf(cur) !== 'full' && focusOf(cur) !== 'cover';
    if (zoomOut) cam('full');
    if (f || zoomOut) await wait(Math.max(f, zoomOut ? 520 : 0));
    hide(cur);
    while (cur !== to) {
      const dir = to > cur ? 1 : -1;
      const j = dir > 0 ? cur : cur - 1;
      const quick = multi && Math.abs(to - cur) > 1;
      const leaf = leaves[j];
      leaf.classList.toggle('fast', quick);
      leaf.classList.add('turning');
      cur += dir;
      leafState(j);
      pose();
      if (cur === 0 || cur === N || !portrait) cam(focusOf(cur)); else cam('full');
      Sound.play(j === 0 || j === N - 1 ? 'open' : (quick ? 'whoosh' : 'turn'), { rate: 0.92 + Math.random() * 0.16, vol: quick ? 0.4 : 0.75 });
      const dur = quick ? TURN_FAST : TURN;
      setTimeout(() => leaf.classList.remove('turning'), dur * 0.55);
      await wait(quick ? dur * 0.55 : dur * 0.82);
      setTimeout(() => leaf.classList.remove('fast'), dur);
    }
    windowLeaves(cur, cur);
    ui();
    cam(focusOf(cur));
    if (cur >= 1 && cur <= spreads.length) raise(cur);
    await wait(260);
    busy = false;
    if (queued != null) { const n = queued; queued = null; if (n !== cur) go(n); }
    else scheduleAuto();
  }
  function userGo(to) { Sound.start(); stopAuto(); go(to); }
  const next = () => userGo(cur + 1), prev = () => userGo(cur - 1);

  /* ---------------- auto-play ---------------- */
  function readSecs(c) {
    if (c === 0) return 3;
    const s = spreads[c - 1];
    if (!s) return 6;
    const words = ((s.story || '') + ' ' + (s.captionExtra || '')).replace(/<[^>]+>/g, ' ').split(/\s+/).filter(Boolean).length;
    return Math.max(7, 3 + words / 2.7);
  }
  function scheduleAuto() {
    clearTimeout(autoTimer);
    if (!autoOn) return;
    if (cur >= N) { setAuto(false); return; }
    autoTimer = setTimeout(() => go(cur + 1), readSecs(cur) * 1000);
  }
  function setAuto(v) { autoOn = v; $('#auto').setAttribute('aria-pressed', String(v)); if (v) { Sound.start(); if (!busy) { if (cur === 0) go(1); else scheduleAuto(); } } else clearTimeout(autoTimer); }
  function stopAuto() { if (autoOn) setAuto(false); }

  /* ---------------- UI ---------------- */
  function ui() {
    const m = spreads.length;
    $('#prev').disabled = cur === 0;
    $('#next').disabled = cur === N;
    const lbl = cur === 0 ? 'Our Love Story' : cur === N ? 'The End' : `Page ${cur} of ${m}`;
    $('#plabel').textContent = lbl;
    [...$('#dots').children].forEach((d, i) => { d.classList.toggle('cur', i === cur); d.setAttribute('aria-current', i === cur ? 'step' : 'false'); });
    let html;
    if (cur === 0) html = `<div class="chap">Brian &amp; Marlin</div><h2>Our Love Story</h2><div class="story-body"><p>A pop-up adventure book. Tap the book (or the arrow) to open it, and turn the pages to read our story.</p></div>`;
    else if (cur === N) html = `<div class="chap">To be continued&hellip;</div><h2>See you February 6, 2027!</h2><div class="story-body"><p>Thank you for reading our story. We can&rsquo;t wait to celebrate the next chapter with you!</p>${credits ? `<p style="font-size:13px;opacity:.75">${credits}</p>` : ''}</div>`;
    else html = storyHTML(spreads[cur - 1], true);
    cap.innerHTML = `<div class="cap-card">${html}</div>`;
    cap.scrollTop = 0;
  }

  /* camera: 'full' spread, 'cover' (closed book) or zoomed on one page ('left'/'right', phones only) */
  function focusOf(c) {
    if (c <= 0 || c >= N) return 'cover';
    if (!portrait) return 'full';
    const s = spreads[c - 1];
    return s.focus || ((s.storyOn || 'left') === 'left' ? 'right' : 'left');
  }
  function cam(mode) {
    const W = area.clientWidth, H = area.clientHeight;
    let s, tx = 0;
    if (mode === 'cover') s = Math.min(W / (portrait ? 900 : 1000), H / SH, portrait ? 9 : 1.15);
    else if (mode === 'left' || mode === 'right') { s = Math.min(W / 660, H / SH); tx = (mode === 'left' ? 300 : -300) * s; }
    else s = Math.min(W / (SW - (portrait ? 50 : 0)), H / SH);
    stage.style.setProperty('--s', s.toFixed(4));
    stage.style.setProperty('--tx', tx.toFixed(1) + 'px');
  }
  function layout() {
    const vw = innerWidth, vh = innerHeight;
    const ctl = $('#controls').offsetHeight;
    let aw = vw, ah = vh - ctl;
    const compact = Math.min(aw / SW, ah / SH) < 0.64;
    portrait = false;
    document.body.classList.toggle('compact', compact);
    if (compact) {
      if (vw / vh > 1.2) {
        const pw = Math.round(Math.min(460, Math.max(270, vw * 0.38)));
        aw = vw - pw;
        cap.style.cssText = `left:${aw}px;top:0;width:${pw}px;height:${ah}px`;
      } else {
        portrait = true;
        ah = Math.round(Math.min(SH * vw / 660, (vh - ctl) * 0.58));
        cap.style.cssText = `left:0;top:${ah}px;width:${vw}px;height:${vh - ctl - ah}px`;
      }
    }
    area.style.cssText = `width:${aw}px;height:${ah}px`;
    stage.style.transition = 'none';
    cam(busy ? 'full' : focusOf(cur));
    void stage.offsetWidth; stage.style.transition = '';
    $('#hint').style.top = Math.round(ah - 54) + 'px';
  }

  /* ---------------- input ---------------- */
  function input() {
    $('#next').addEventListener('click', next);
    $('#prev').addEventListener('click', prev);
    $('#auto').addEventListener('click', () => setAuto(!autoOn));
    $('#snd').addEventListener('click', () => { Sound.start(); $('#snd').setAttribute('aria-pressed', String(Sound.toggle())); });
    addEventListener('keydown', e => {
      if (e.target.closest && e.target.closest('button') && (e.key === ' ' || e.key === 'Enter')) return;
      if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') { e.preventDefault(); next(); }
      else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); prev(); }
      else if (e.key === 'Home') userGo(0);
      else if (e.key === 'End') userGo(N);
    });
    let sx = 0, sy = 0, st = 0, down = false;
    stage.addEventListener('pointerdown', e => { down = true; sx = e.clientX; sy = e.clientY; st = Date.now(); });
    stage.addEventListener('pointerup', e => {
      if (!down) return; down = false;
      const dx = e.clientX - sx, dy = e.clientY - sy;
      const flap = e.target.closest && e.target.closest('.pop-flap');
      if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.2) { dx < 0 ? next() : prev(); return; }
      if (Math.abs(dx) > 12 || Math.abs(dy) > 12 || Date.now() - st > 900) return;
      if (flap) {
        Sound.start();
        flap.classList.toggle('open');
        Sound.play('pop', { rate: 0.8, vol: 0.5 }); Sound.play('turn', { rate: 1.3, vol: 0.35 });
        stopAuto(); return;
      }
      if (cur === 0) { next(); return; }
      if (cur === N) { prev(); return; }
      const r = area.getBoundingClientRect();
      (e.clientX - r.left) > r.width * (portrait ? 0.35 : 0.5) ? next() : prev();
    });
    stage.addEventListener('pointercancel', () => { down = false; });
    // gentle parallax so the standing pieces read as 3D (mouse only)
    if (matchMedia('(hover:hover) and (pointer:fine)').matches && !matchMedia('(prefers-reduced-motion:reduce)').matches) {
      let raf = 0;
      addEventListener('pointermove', e => {
        if (raf) return;
        raf = requestAnimationFrame(() => {
          raf = 0;
          const nx = e.clientX / innerWidth - 0.5, ny = e.clientY / innerHeight - 0.5;
          spin.style.setProperty('--yaw', (nx * 5).toFixed(2) + 'deg');
          spin.style.setProperty('--pitch', (ny * -5).toFixed(2) + 'deg');
        });
      });
    }
    addEventListener('resize', layout);
    addEventListener('orientationchange', () => setTimeout(layout, 200));
  }

  /* fit story text into its box (shrinks font a little when a page is crowded) */
  function fitText() {
    document.querySelectorAll('.story').forEach(st => {
      const body = st.querySelector('.story-body'); if (!body) return;
      let fs = parseFloat(getComputedStyle(body).fontSize), guard = 0;
      while (st.scrollHeight > st.clientHeight + 1 && fs > 13 && guard++ < 20) { fs -= 0.5; body.style.fontSize = fs + 'px'; }
    });
  }

  function start() {
    build(); input(); layout();
    let p = parseInt(q.get('p'), 10);
    if (q.get('id')) { const k = spreads.findIndex(x => x.id === q.get('id')); if (k >= 0) p = k + 1; }
    const instant = q.has('instant') || (!isNaN(p) && p > 0);
    if (instant) document.body.classList.add('instant');
    cur = !isNaN(p) ? Math.max(0, Math.min(N, p)) : 0;
    if (cur > 0) { opened = true; $('#hint').classList.add('gone'); }
    leaves.forEach((_, j) => leafState(j));
    windowLeaves(cur, cur); pose(); ui(); layout();
    if (cur >= 1 && cur <= spreads.length) raise(cur, true);
    const fonts = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
    fonts.then(() => { fitText(); document.documentElement.classList.add('ready'); });
    if (instant && !q.has('keep')) setTimeout(() => document.body.classList.remove('instant'), 400);
  }

  window.PopupBook = {
    addSpread: def => { spreads.push(def); },
    // film-only replacement for a spread's text page: { art, pops, bg, keepArt }
    filmPage: (id, def) => { filmPages[id] = def; },
    setCredits: html => { credits = html; },
    start,
    go: n => userGo(n),
    get spreads() { return spreads; }
  };
})();
