/* Pop-up book MOVIE engine.
   Builds a fixed timeline from the spreads + movie/script.js, then render(t) sets every visual from t alone
   (book pose, page turns, pop-ups, characters, camera, title + captions, CSS loop animations), so frames can be
   captured one by one at any speed and in parallel.

   Acts (movie/acts-*.js) put characters on spreads:
     Movie.act('walmart', {
       cast: { brian: { who:'brian', outfit:'vest', x:700, y:392, scale:1, d:.4, stand:88 }, ... },
       frame(lt, C, cue, K) { C.brian.at(x, y).pose({...}); }   // lt = seconds since this spread's page landed
     });
*/
(() => {
  'use strict';
  const FW = 1080, FH = 1920, FPS = 30;
  const TURN = 1.15, OPEN_DUR = 1.4, FOLD = 0.36, RISE = 0.85;
  const CAP_LEAD = 0.95, END_HOLD = 0.55, GAP = 0.08, COVER_HOLD = 2.6;
  const CLOSED = { tilt: 10, ty: -28, zoom: 1.3, shift: -300 };
  const OPEN = { tilt: 36, ty: 70, zoom: 1, shift: 0 };
  const ANCHOR = { x: 540, y: 690 };
  const CAM = { full: 0.86, page0: 1.36, page1: 1.47, cover0: 1.16, cover1: 1.23, cy: 300, coverCy: 330 };

  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const E = {
    inOut: x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
    out: x => 1 - Math.pow(1 - x, 3),
    in: x => x * x * x,
    back: x => { const c1 = 1.55, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
    sine: x => 0.5 - 0.5 * Math.cos(Math.PI * x)
  };
  const strip = s => String(s).replace(/<[^>]+>/g, '').replace(/&[a-z]+;/g, 'x');
  const capDur = (text, hold) => clamp(0.5 + strip(text).length * 0.047, 1.25, 3.2) + (hold || 0);

  /* helpers handed to acts */
  const K = {
    clamp, lerp, ease: E,
    seg: (lt, a, b, ease = E.inOut) => ease(clamp((lt - a) / (b - a))),           // eased 0..1 between a and b
    lin: (lt, a, b) => clamp((lt - a) / (b - a)),
    path: (lt, keys, ease = E.inOut) => {                                             // keys: [[t, v], ...] (v number or [x, y])
      if (lt <= keys[0][0]) return keys[0][1];
      for (let i = 1; i < keys.length; i++) if (lt <= keys[i][0]) {
        const [t0, v0] = keys[i - 1], [t1, v1] = keys[i], k = ease((lt - t0) / (t1 - t0));
        return Array.isArray(v0) ? v0.map((v, j) => lerp(v, v1[j], k)) : lerp(v0, v1, k);
      }
      return keys[keys.length - 1][1];
    },
    walk: (t, speed, dir) => window.Cast.walk(t, speed, dir),
    trot: (t, speed) => window.Cast.trot(t, speed),
    wave: (lt, base = 140, amp = 18, speed = 1) => base + amp * Math.sin(lt * Math.PI * 2 * 1.4 * speed),
    hop: (lt, a, b, height = 18) => { const k = clamp((lt - a) / (b - a)); return -Math.sin(Math.PI * k) * height; },
    osc: (lt, period = 2, amp = 1, phase = 0) => amp * Math.sin((lt / period + phase) * Math.PI * 2)
  };

  const acts = {};
  let spreads, N, book, stage, leaves, sets, popRecs, castBySpread, T, titleEl, capEl, capFill, lastCapKey = '', lastTitleKey = '';
  let cues = [];

  function act(id, def) { acts[id] = def; }

  /* ---------------- build ---------------- */
  function collectPops() {
    popRecs = sets.map(set => {
      const recs = []; let pendingShade = null;
      [...set.children].forEach(ch => {
        if (ch.classList.contains('pop-shade')) { pendingShade = ch; return; }
        if (!ch.classList.contains('pop')) return;
        const type = ch.classList.contains('pop-flap') ? 'flap' : ch.classList.contains('pop-float') ? 'float' : 'stand';
        const body = ch.querySelector(':scope > .pop-body');
        recs.push({
          el: ch, type, body, shade: pendingShade,
          stand: parseFloat(ch.style.getPropertyValue('--stand')) || 80,
          d: parseFloat(ch.style.getPropertyValue('--d')) || 0,
          lift: parseFloat(ch.style.getPropertyValue('--lift')) || 30,
          sway: body && body.classList.contains('sway'), bob: body && body.classList.contains('bob'),
          flap: ch.querySelector('.flap')
        });
        pendingShade = null;
      });
      return recs;
    });
  }

  function buildCast() {
    castBySpread = spreads.map((s, i) => {
      const a = acts[s.id];
      if (!a || !a.cast) return null;
      const set = sets[i], C = {}, list = [];
      Object.entries(a.cast).forEach(([name, spec], k) => {
        const ch = window.Cast.make(spec.who, spec.outfit);
        const wrap = document.createElement('div');
        wrap.className = 'pop pop-char';
        const shade = document.createElement('div');
        shade.className = 'char-shade';
        wrap.appendChild(ch.el);
        set.appendChild(shade); set.appendChild(wrap);
        const st = { name, spec, ch, wrap, shade, x: spec.x ?? 600, y: spec.y ?? 390, sc: spec.scale ?? 1, stand: spec.stand ?? 64,
          d: spec.d ?? 0.35 + k * 0.15, riseOv: null, hidden: !!spec.hidden, p: {}, seed: k * 1.7 + i * 0.9 };
        C[name] = {
          at(x, y) { if (x != null) st.x = x; if (y != null) st.y = y; return this; },
          pose(p) { st.p = p || {}; return this; },
          scale(s) { st.sc = s; return this; },
          rise(v) { st.riseOv = v; return this; },
          hide() { st.hidden = true; return this; },
          show() { st.hidden = false; return this; },
          get x() { return st.x; }, get y() { return st.y; }
        };
        list.push(st);
      });
      return { def: a, C, list };
    });
  }

  function buildTimeline() {
    const film = window.FILM;
    const t = { spreads: [], camKeys: [] };
    t.open = COVER_HOLD;
    let land = t.open + OPEN_DUR - 0.12;
    spreads.forEach((s, i) => {
      const caps = (film.spreads[s.id] || []).map(c => (typeof c === 'string' ? { t: c } : { ...c }));
      let ct = land + CAP_LEAD;
      caps.forEach(c => { const d = capDur(c.t, c.hold); c.start = ct; c.end = ct + d; ct += d + GAP; });
      const end = (caps.length ? caps[caps.length - 1].end : land + 3.5) + END_HOLD;
      const flapCap = caps.find(c => c.flap);
      const S = { i, id: s.id, s, land, caps, end, fold: end, turn: end + 0.22, flapT: flapCap ? flapCap.start - 0.15 : null,
                  focus: s.focus || ((s.storyOn || 'left') === 'left' ? 'right' : 'left') };
      t.spreads.push(S);
      land = S.turn + TURN;
    });
    const last = t.spreads[t.spreads.length - 1];
    last.fold = last.turn = Infinity;
    t.endCard = { start: last.end, end: last.end + film.endCard.secs };
    t.duration = Math.ceil((t.endCard.end + 0.8) * FPS) / FPS;
    t.leafTurn = [t.open];
    for (let j = 1; j < N; j++) t.leafTurn[j] = t.spreads[j - 1] ? t.spreads[j - 1].turn : Infinity;

    // camera keys {t, s, cx, cy}
    const K2 = t.camKeys, pageX = f => (f === 'left' ? 330 : 930);
    K2.push({ t: 0, s: CAM.cover0, cx: 630, cy: CAM.coverCy });
    K2.push({ t: t.open, s: CAM.cover1, cx: 630, cy: CAM.coverCy });
    t.spreads.forEach((S, i) => {
      const px = pageX(S.focus), drift = (i % 2 ? -1 : 1) * 14;
      K2.push({ t: S.land + 0.1, s: CAM.full, cx: 630, cy: CAM.cy });
      K2.push({ t: S.land + 1.35, s: CAM.page0, cx: px, cy: CAM.cy - 6 });
      K2.push({ t: S.end, s: CAM.page1, cx: px + drift, cy: CAM.cy - 14 });
      if (S.turn !== Infinity) K2.push({ t: S.turn + 0.25, s: CAM.full, cx: 630, cy: CAM.cy });
    });
    K2.push({ t: t.endCard.start + 1.4, s: 1.02, cx: last.focus === 'right' ? 800 : 460, cy: CAM.cy - 10 });
    K2.push({ t: t.duration, s: 1.04, cx: last.focus === 'right' ? 800 : 460, cy: CAM.cy - 12 });

    // sound cues
    cues = [{ t: 0, s: 'music' }, { t: t.open, s: 'open', v: 0.9 }];
    t.spreads.forEach((S, i) => {
      if (S.turn !== Infinity) cues.push({ t: S.turn, s: 'turn', v: 0.8, r: 0.95 + ((i * 37) % 10) / 100 });
      const ds = popRecs[i].filter(p => p.type !== 'flap').map(p => p.d).slice(0, 4);
      (castBySpread[i] ? castBySpread[i].list.map(c => c.d) : []).forEach(d => ds.push(d));
      ds.slice(0, 6).forEach((d, k) => cues.push({ t: S.land + d + 0.1, s: 'pop', v: 0.32, r: 0.85 + ((k * 13 + i * 7) % 30) / 100 }));
      if (S.s.sfx) cues.push({ t: S.land + 0.9, s: S.s.sfx, v: 0.5 });
      S.caps.forEach(c => { if (c.sfx) cues.push({ t: c.start, s: c.sfx, v: 0.6 }); });
      if (S.flapT != null) { cues.push({ t: S.flapT, s: 'pop', v: 0.5, r: 0.8 }); cues.push({ t: S.flapT + 0.05, s: 'turn', v: 0.35, r: 1.3 }); }
    });
    cues.push({ t: t.endCard.start + 0.2, s: 'sparkle', v: 0.6 });
    cues.sort((a, b) => a.t - b.t);
    return t;
  }

  function buildOverlays() {
    titleEl = document.createElement('div'); titleEl.id = 'mv-title';
    capEl = document.createElement('div'); capEl.id = 'mv-cap';
    capEl.innerHTML = '<div class="mv-cap-in"><span class="mv-stroke"></span><span class="mv-fill"></span></div>';
    document.getElementById('app').append(titleEl, capEl);
    capFill = capEl.querySelector('.mv-fill');
  }

  /* ---------------- render ---------------- */
  function camAt(t) {
    const k = T.camKeys;
    if (t <= k[0].t) return k[0];
    for (let i = 1; i < k.length; i++) if (t <= k[i].t) {
      const a = k[i - 1], b = k[i], q = E.inOut(clamp((t - a.t) / (b.t - a.t)));
      return { s: lerp(a.s, b.s, q), cx: lerp(a.cx, b.cx, q), cy: lerp(a.cy, b.cy, q) };
    }
    return k[k.length - 1];
  }

  function renderPops(S, recs, t) {
    const lt = t - S.land, fq = E.inOut(clamp((t - S.fold) / FOLD));
    recs.forEach((r, k) => {
      const rp = clamp((lt - r.d) / RISE);
      const kk = E.back(rp) * (1 - fq);
      const op = rp > 0 && fq < 0.92 ? 1 : 0;
      if (r.type === 'stand') r.el.style.transform = `rotateX(${(-r.stand * kk).toFixed(2)}deg)`;
      else if (r.type === 'float') r.el.style.transform = `translateZ(${(r.lift * kk).toFixed(2)}px)`;
      r.el.style.opacity = r.type === 'flap' ? (lt > 0.1 && fq < 0.92 ? 1 : 0) : op;
      if (r.shade) r.shade.style.opacity = clamp(kk).toFixed(3);
      if (r.body) {
        if (r.sway) r.body.style.transform = `rotate(${(1.6 * Math.sin((t / 5.5 + k * 0.23) * Math.PI * 2)).toFixed(3)}deg)`;
        else if (r.bob) r.body.style.transform = `translateY(${(-5 - 5 * Math.sin((t / 4.5 + k * 0.31) * Math.PI * 2)).toFixed(2)}px)`;
      }
      if (r.flap) {
        const fp = S.flapT == null ? 0 : clamp((t - S.flapT) / 0.75);
        const ang = 150 * E.back(fp) * (1 - fq);
        r.flap.style.transform = `translateZ(1px) rotateX(${ang.toFixed(2)}deg)`;
      }
    });
  }

  function renderCast(S, cast, t) {
    if (!cast) return;
    const lt = t - S.land, fq = E.inOut(clamp((t - S.fold) / FOLD));
    const cue = { land: 0, caps: S.caps.map(c => c.start - S.land), capEnds: S.caps.map(c => c.end - S.land), end: S.end - S.land,
                  flap: S.flapT == null ? null : S.flapT - S.land, endCard: S === T.spreads[T.spreads.length - 1] ? T.endCard.start - S.land : null };
    if (cast.def.frame) cast.def.frame(lt, cast.C, cue, K);
    cast.list.forEach(st => {
      const rp = st.riseOv != null ? clamp(st.riseOv) : clamp((lt - st.d) / RISE);
      const kk = (st.riseOv != null ? rp : E.back(rp)) * (1 - fq);
      const vis = !st.hidden && (st.riseOv != null ? st.riseOv > 0.001 : rp > 0) && fq < 0.92;
      const w = st.ch.w * st.sc, h = st.ch.h * st.sc;
      st.wrap.style.cssText = `left:${(st.x - w / 2).toFixed(1)}px;top:${(st.y - h).toFixed(1)}px;width:${w.toFixed(1)}px;height:${h.toFixed(1)}px;opacity:${vis ? 1 : 0};transform:rotateX(${(-st.stand * kk).toFixed(2)}deg)`;
      st.ch.el.style.transform = `scale(${st.sc})`;
      st.shade.style.cssText = `left:${(st.x - w * 0.36).toFixed(1)}px;top:${(st.y - 6).toFixed(1)}px;width:${(w * 0.72).toFixed(1)}px;height:${(16 * st.sc).toFixed(1)}px;opacity:${vis ? (0.9 * clamp(kk)).toFixed(2) : 0}`;
      const p = { ...st.p };
      if (p.blink == null && /brian|marlin|sister/.test(st.spec.who)) {
        const ph = (t + st.seed) % 3.7;
        p.blink = ph < 0.12 ? Math.sin(ph / 0.12 * Math.PI) : 0;
      }
      st.ch.pose(p);
    });
  }

  function renderOverlays(t) {
    // title band
    let title = null, top = 0;
    if (t < T.spreads[0].land) { title = window.FILM.cover; top = 1; }
    else T.spreads.forEach(S => {
      if (t >= S.land + (S.i === 0 ? 0 : 0.25) && t < S.fold + 0.1) {
        const fin = S.i === 0 ? 1 : clamp((t - S.land - 0.25) / 0.45);   // first spread keeps the cover's title (same words): no dip
        const a = fin * (1 - clamp((t - S.fold + 0.3) / 0.4));
        if (a > 0) { title = { chapter: S.s.chapter || '', title: S.s.title || '' }; top = a; }
      }
    });
    const tk = title ? title.chapter + '|' + title.title : '';
    if (tk !== lastTitleKey) { titleEl.innerHTML = title ? `<div class="mv-chap">${title.chapter}</div><div class="mv-ttl">${title.title}</div>` : ''; lastTitleKey = tk; }
    titleEl.style.opacity = title ? top.toFixed(3) : 0;
    titleEl.style.transform = `translateY(${((1 - top) * -14).toFixed(1)}px)`;

    // caption band
    let cap = null, ca = 0, end = false;
    for (const S of T.spreads) for (const c of S.caps) if (t >= c.start - 0.001 && t < c.end + 0.1) { cap = c; ca = Math.min(clamp((t - c.start) / 0.16), 1 - clamp((t - c.end) / 0.1)); }
    if (!cap && t >= T.endCard.start) { cap = { t: window.FILM.endCard.t }; ca = clamp((t - T.endCard.start) / 0.3); end = true; }
    const ck = cap ? cap.t : '';
    if (ck !== lastCapKey) { capEl.querySelector('.mv-stroke').innerHTML = ck; capFill.innerHTML = ck; lastCapKey = ck; }
    capEl.classList.toggle('end', end);
    capEl.style.opacity = cap ? ca.toFixed(3) : 0;
    capEl.style.transform = `translateY(${((1 - ca) * 10).toFixed(1)}px) scale(${(0.97 + 0.03 * ca).toFixed(3)})`;
  }

  function render(t) {
    // book pose (closed -> open)
    const pe = E.inOut(clamp((t - T.open) / OPEN_DUR));
    const b = book.style;
    b.setProperty('--tilt', lerp(CLOSED.tilt, OPEN.tilt, pe).toFixed(3) + 'deg');
    b.setProperty('--ty', lerp(CLOSED.ty, OPEN.ty, pe).toFixed(2) + 'px');
    b.setProperty('--zoom', lerp(CLOSED.zoom, OPEN.zoom, pe).toFixed(4));
    b.setProperty('--shift', lerp(CLOSED.shift, OPEN.shift, pe).toFixed(2) + 'px');
    book.querySelector('.board.l').style.opacity = pe > 0.55 ? 1 : 0;
    // leaves
    let started = 0;
    leaves.forEach((leaf, j) => {
      const ts = T.leafTurn[j], dur = j === 0 ? OPEN_DUR : TURN;
      const q = clamp((t - ts) / dur);
      if (t >= ts) started = j + 1;
      const ang = -180 * E.inOut(q);
      leaf.style.transform = `translateZ(${(((ang > -90) ? (N - j) : j) * 0.6).toFixed(2)}px) rotateY(${ang.toFixed(3)}deg)`;
      leaf.style.setProperty('--shade', (Math.sin(Math.PI * q) * 0.85).toFixed(3));
    });
    leaves.forEach((leaf, j) => { leaf.style.visibility = j >= started - 2 && j <= started + 1 ? 'visible' : 'hidden'; });
    // spreads: pops + cast
    T.spreads.forEach((S, i) => {
      const vis = t >= S.land - 0.02 && t < S.turn + 0.05;
      sets[i].style.visibility = vis ? 'visible' : 'hidden';
      if (!vis) return;
      renderPops(S, popRecs[i], t);
      renderCast(S, castBySpread[i], t);
    });
    // camera
    const c = camAt(t);
    stage.style.transform = `translate(${(ANCHOR.x - c.cx * c.s).toFixed(2)}px, ${(ANCHOR.y - c.cy * c.s).toFixed(2)}px) scale(${c.s.toFixed(4)})`;
    renderOverlays(t);
    // CSS loop animations (clouds, balloons, clock hands...) locked to t
    document.getAnimations().forEach(a => { try { a.pause(); a.currentTime = t * 1000; } catch (e) {} });
  }

  function init() {
    document.documentElement.setAttribute('data-theme', 'light');
    document.body.classList.add('movie');
    window.Cast.installDefs();
    window.PopupBook.start();
    spreads = window.PopupBook.spreads;
    book = document.getElementById('book'); stage = document.getElementById('stage');
    document.getElementById('area').style.cssText = `width:${FW}px;height:${FH}px`;
    leaves = [...book.querySelectorAll('.leaf')]; N = leaves.length;
    sets = [...book.querySelectorAll('.popset')];
    collectPops(); buildCast(); buildOverlays();
    T = buildTimeline();
    render(0);
  }

  // global time of a spread-local time (for tools): Movie.at('walmart', 2.5)
  function at(id, lt) { const S = T.spreads.find(s => s.id === id); return S ? S.land + lt : null; }

  window.Movie = {
    act, init, render, at, K, FPS, W: FW, H: FH,
    get duration() { return T.duration; },
    get cues() { return cues; },
    get timeline() { return T.spreads.map(S => ({ id: S.id, land: +S.land.toFixed(3), end: +S.end.toFixed(3), turn: S.turn === Infinity ? null : +S.turn.toFixed(3), focus: S.focus, flap: S.flapT, caps: S.caps.map(c => ({ t: strip(c.t), start: +(c.start - S.land).toFixed(2), end: +(c.end - S.land).toFixed(2) })) })); },
    get endCard() { return T.endCard; }
  };
})();
