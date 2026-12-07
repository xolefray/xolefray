/* Pop-up book MOVIE engine (v4: fixed camera on the whole book, slow pacing, smooth flips).
   Builds a fixed timeline from the spreads + movie/script.js, then render(t) sets every visual from t alone
   (book pose, page turns, pop-ups, characters, title + captions, CSS loop animations), so frames can be captured one
   by one, in any order and in parallel.

   Acts (movie/acts-*.js) put characters and props on spreads:
     Movie.act('walmart', {
       cast: { brian: { who:'brian', outfit:'vest', x:300, y:396 }, cart: { who:'cart', x:380, y:398 }, ... },
       frame(lt, C, cue, K) { C.brian.at(x).pose({...}); }     // lt = seconds since this spread's page landed
     });
*/
(() => {
  'use strict';
  const QS = new URLSearchParams(location.search);
  const WIDE = QS.get('fmt') === 'wide';                           // ?fmt=wide -> 1920x1080 landscape cut
  const LANG = QS.get('lang') || '';                               // ?lang=es -> Spanish cut (movie/lang-es.js + signs-es.js)
  const FW = WIDE ? 1920 : 1080, FH = WIDE ? 1080 : 1920, FPS = 30;
  const TURN = 2.3, OPEN_DUR = 2.8, CLOSE_DUR = 2.8, FOLD = 0.75, RISE = 1.0;
  const CAP_LEAD = 1.9, END_HOLD = 1.0, GAP = 0.14, COVER_HOLD = 3.0, BACK_HOLD = 7.0, END_CARD = 3.6;
  const CLOSED = { tilt: 12, ty: -10, zoom: 1.2 };
  const OPEN = { tilt: 36, ty: 70, zoom: 1 };
  const CAM = WIDE ? { full: 1.34, cover: 1.08, cx: 630, cy: 330, coverCy: 332, ax: 960, ay: 575 }
                   : { full: 0.815, cover: 0.98, cx: 630, cy: 330, coverCy: 276, ax: 540, ay: 915 };
  const CHAR = { stand: 78, scale: 1.2, stretch: 1.1 };      // characters stand parallel to the scenery, a bit oversized
  const LANE_BACK = 372, PAD = 60;                                       // nothing but characters stands in front of this line

  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const E = {
    inOut: x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
    out: x => 1 - Math.pow(1 - x, 3),
    in: x => x * x * x,
    back: x => { const c1 = 1.25, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
    sine: x => 0.5 - 0.5 * Math.cos(Math.PI * x)
  };
  const strip = s => String(s).replace(/<[^>]+>/g, '').replace(/&[a-z]+;/g, 'x');
  const capDur = (text, hold) => clamp(0.7 + strip(text).length * 0.052, 1.7, 4.0) + (hold || 0);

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
    moving: (lt, keys) => {                                                          // true while a K.path with these keys is changing
      for (let i = 1; i < keys.length; i++) if (lt > keys[i - 1][0] && lt < keys[i][0]) {
        const a = keys[i - 1][1], b = keys[i][1];
        return Array.isArray(a) ? a.some((v, j) => v !== b[j]) : a !== b;
      }
      return false;
    },
    dir: (lt, keys) => {                                                             // +1 / -1: direction of travel of a K.path of x keys (or [x, ...] keys)
      for (let i = 1; i < keys.length; i++) if (lt <= keys[i][0]) {
        const a = keys[i - 1][1], b = keys[i][1], d = (Array.isArray(b) ? b[0] : b) - (Array.isArray(a) ? a[0] : a);
        return d < 0 ? -1 : 1;
      }
      return 1;
    },
    walk: (t, speed, dir) => window.Cast.walk(t, speed, dir),
    trot: (t, speed) => window.Cast.trot(t, speed),
    wave: (lt, base = 140, amp = 18, speed = 1) => base + amp * Math.sin(lt * Math.PI * 2 * 1.1 * speed),
    hop: (lt, a, b, height = 14) => { const k = clamp((lt - a) / (b - a)); return -Math.sin(Math.PI * k) * height; },
    osc: (lt, period = 2, amp = 1, phase = 0) => amp * Math.sin((lt / period + phase) * Math.PI * 2),
    // a big paper heart that pops up in FRONT of the couple's faces while they kiss (t0..t1) and pops away after.
    // h = a cast entry { who: 'bigheart' }; cx = the point between them; size 3.4 covers two faces 70 px apart, 3.8 = 110 px
    kissHeart: (h, lt, t0, t1, cx, size = 3.4, y = 400) => {
      const on = lt > t0 - 0.35 && lt < t1 + 0.35;
      const k = E.back(clamp((lt - (t0 - 0.35)) / 0.4)) * (1 - E.in(clamp((lt - t1) / 0.35)));
      const sc = size / 4 * Math.max(0.04, k);                    // bigheart is drawn 4x the size of the small heart
      h.at(cx, y).scale(sc).rise(on ? 1 : 0).lift(252 - 132 * sc).pose({ rot: 4 * Math.sin(lt * 2.6) });
      return on;
    }
  };

  const acts = {};
  let spreads, N, book, stage, leaves, sets, popRecs, castBySpread, T, titleEl, capEl, capFill, creditEl, heartsEl, lastCapKey = '', lastTitleKey = '';
  let cues = [];

  function act(id, def) { acts[id] = def; }

  /* ---------------- language: captions, titles and the signs painted in the scenery ---------------- */
  function applyLang() {
    const L = LANG && window.FILM_LANG && window.FILM_LANG[LANG];
    if (!L) return;
    document.documentElement.lang = LANG; document.body.classList.add('lang-' + LANG);
    window.FILM = Object.assign({}, window.FILM, L.film);
    spreads.forEach(s => { const o = (L.spreads || {})[s.id]; if (o) Object.assign(s, o); });
    // signs: { all: { 'English text': 'texto' | { t, s } | [first, second, ...] }, bySpread: { id: {...} } }; s = font scale
    const SG = (window.FILM_SIGNS || {})[LANG] || {}, used = {};
    const w = document.createTreeWalker(book, NodeFilter.SHOW_TEXT), nodes = [];
    while (w.nextNode()) nodes.push(w.currentNode);
    nodes.forEach(n => {
      const key = n.nodeValue.replace(/\s+/g, ' ').trim(); if (!key) return;
      const host = n.parentElement.closest('.popset, .face');
      const id = host ? ([...host.classList].find(c => c.startsWith('sp-')) || '').slice(3) : '';
      const local = (SG.bySpread || {})[id] || {};
      let e = key in local ? local[key] : (SG.all || {})[key];
      if (e == null) return;
      if (Array.isArray(e)) { const uk = id + '|' + key; used[uk] = (used[uk] || 0) + 1; e = e[Math.min(used[uk], e.length) - 1]; }
      if (typeof e === 'string') e = { t: e };
      n.nodeValue = e.t;
      if (e.s && e.s !== 1) { const el = n.parentElement, fs = parseFloat(getComputedStyle(el).fontSize); if (fs) el.style.fontSize = (fs * e.s).toFixed(2) + 'px'; }
    });
  }

  /* ---------------- film clean-up of the book's pieces ---------------- */
  function applyTweaks() {
    const TW = window.FILM_TWEAKS || {};
    const shadeOf = e => (e.previousElementSibling && e.previousElementSibling.classList.contains('pop-shade')) ? e.previousElementSibling : null;
    const drop = e => { const sh = shadeOf(e); if (sh) sh.remove(); e.remove(); };
    spreads.forEach((s, i) => {
      const tw = TW[s.id] || {};
      [...sets[i].querySelectorAll(':scope > .pop')].forEach((e, k) => {
        if (e.classList.contains('pop-flap') || (tw.remove || []).includes(k)) { drop(e); return; }
        e.querySelectorAll('.note,.bubble,figcaption').forEach(n => n.remove());
        const body = e.querySelector(':scope > .pop-body');
        const w = parseFloat(e.style.width), h = parseFloat(e.style.height), x = parseFloat(e.style.left), y = parseFloat(e.style.top) + h;
        const m = (tw.move || {})[k] || {};
        const sc = m.s || 1, nw = w * sc, nh = h * sc, nx = m.x != null ? m.x : x;
        const ny = m.y != null ? m.y : (e.classList.contains('pop-stand') && y > LANE_BACK + 4 ? LANE_BACK : y);
        if (nx !== x || ny !== y || sc !== 1) {
          e.style.left = nx + 'px'; e.style.top = (ny - nh) + 'px'; e.style.width = nw + 'px'; e.style.height = nh + 'px';
          if (sc !== 1 && body) {
            const inner = document.createElement('div');
            inner.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${h}px;transform:scale(${sc});transform-origin:0 0`;
            while (body.firstChild) inner.appendChild(body.firstChild);
            body.appendChild(inner);
          }
          const sh = shadeOf(e);
          if (sh) { sh.style.left = (nx + nw * 0.04) + 'px'; sh.style.top = ny + 'px'; sh.style.width = (nw * 0.92) + 'px'; sh.style.height = Math.min(nh * 0.22, 46) + 'px'; }
        }
        if (m.cap != null) e.dataset.cap = m.cap;
      });
    });
    book.querySelectorAll('.art .note, .art .bubble').forEach(n => n.remove());
    book.querySelectorAll('.face.sp-next .art:not(.film-art) svg text').forEach(n => n.remove());   // tiny labels on the timeline road
  }

  /* ---------------- build ---------------- */
  function collectPops() {
    popRecs = sets.map(set => {
      const recs = []; let pendingShade = null;
      [...set.children].forEach(ch => {
        if (ch.classList.contains('pop-shade')) { pendingShade = ch; return; }
        if (!ch.classList.contains('pop')) return;
        const type = ch.classList.contains('pop-float') ? 'float' : 'stand';
        const body = ch.querySelector(':scope > .pop-body');
        recs.push({
          el: ch, type, body, shade: pendingShade,
          stand: parseFloat(ch.style.getPropertyValue('--stand')) || 80,
          d: (parseFloat(ch.style.getPropertyValue('--d')) || 0) * 1.25,
          lift: parseFloat(ch.style.getPropertyValue('--lift')) || 30,
          cap: ch.dataset.cap != null ? +ch.dataset.cap : null,
          sway: body && body.classList.contains('sway'), bob: body && body.classList.contains('bob')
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
        const human = !!window.Cast.defs[spec.who].outfits.casual;
        const st = { name, spec, ch, wrap, shade, human, x: spec.x ?? 600, y: spec.y ?? 396, sc: spec.scale ?? 1, stand: spec.stand ?? CHAR.stand,
          d: spec.d ?? 0.5 + k * 0.18, riseOv: null, hidden: !!spec.hidden, p: {}, lift: 0, leash: null, seed: k * 1.7 + i * 0.9 };
        C[name] = {
          at(x, y) { if (x != null) st.x = x; if (y != null) st.y = y; return this; },
          pose(p) { st.p = p || {}; return this; },
          scale(v) { st.sc = v; return this; },
          rise(v) { st.riseOv = v; return this; },                 // 0 = folded flat/invisible .. 1 = standing
          lift(px) { st.lift = px || 0; return this; },           // raise off the page (for thrown / floating props)
          leash(to, hand) { st.leash = { to, hand: hand || 'R' }; return this; },   // draw a leash from this person's hand to a dog (call every frame)
          hide() { st.hidden = true; return this; },
          show() { st.hidden = false; return this; },
          get x() { return st.x; }, get y() { return st.y; }
        };
        list.push(st);
      });
      // one standing "plane" per spread for leashes
      const plane = document.createElement('div');
      plane.className = 'pop pop-char stage-plane';
      plane.innerHTML = '<svg viewBox="0 0 1200 420" width="1200" height="420" style="position:absolute;left:0;top:0;overflow:hidden"></svg>';
      set.appendChild(plane);
      return { def: a, C, list, plane, byName: Object.fromEntries(list.map(st => [st.name, st])) };
    });
  }

  function buildTimeline() {
    const film = window.FILM;
    const t = { spreads: [] };
    t.open = COVER_HOLD;
    let land = t.open + OPEN_DUR - 0.15;
    spreads.forEach((s, i) => {
      const caps = (film.spreads[s.id] || []).map(c => (typeof c === 'string' ? { t: c } : { ...c }));
      let ct = land + CAP_LEAD;
      caps.forEach(c => { const d = capDur(c.t, c.hold); c.start = ct; c.end = ct + d; ct += d + GAP; });
      const end = (caps.length ? caps[caps.length - 1].end : land + 4) + END_HOLD;
      const S = { i, id: s.id, s, land, caps, end, fold: end, turn: end + FOLD * 0.8 };
      t.spreads.push(S);
      land = S.turn + TURN - 0.12;
    });
    const last = t.spreads[t.spreads.length - 1];
    t.endCard = { start: last.caps[last.caps.length - 1].end + 0.3 };
    last.end = last.fold = t.endCard.start + END_CARD;
    last.turn = last.fold + FOLD * 0.8;
    t.close = last.turn;
    t.finale = t.close + CLOSE_DUR * 0.72;                       // the save-the-date card appears as the book shuts
    t.duration = Math.ceil((t.close + CLOSE_DUR + BACK_HOLD) * FPS) / FPS;
    t.leafTurn = [t.open];
    for (let j = 1; j < N; j++) t.leafTurn[j] = t.spreads[j - 1].turn;
    // pieces that wait for a caption
    t.spreads.forEach((S, i) => popRecs[i].forEach(r => { if (r.cap != null && S.caps[r.cap]) r.d = S.caps[r.cap].start - S.land - 0.15; }));

    // sound cues
    cues = [{ t: 0, s: 'music' }, { t: t.open + 0.1, s: 'open', v: 0.9 }];
    t.spreads.forEach((S, i) => {
      cues.push({ t: S.turn + 0.25, s: i === t.spreads.length - 1 ? 'open' : 'turn', v: 0.8, r: 0.86 + ((i * 37) % 10) / 100 });
      const ds = popRecs[i].map(p => p.d).slice(0, 4);
      (castBySpread[i] ? castBySpread[i].list.filter(c => !c.hidden).map(c => c.d) : []).slice(0, 2).forEach(d => ds.push(d));
      ds.forEach((d, k) => cues.push({ t: S.land + d + 0.15, s: 'pop', v: 0.28, r: 0.85 + ((k * 13 + i * 7) % 30) / 100 }));
      if (S.s.sfx) cues.push({ t: S.land + 1.2, s: S.s.sfx, v: 0.45 });
      S.caps.forEach(c => { if (c.sfx) cues.push({ t: c.start, s: c.sfx, v: 0.55 }); });
    });
    cues.push({ t: t.endCard.start + 0.2, s: 'sparkle', v: 0.55 });
    cues.push({ t: t.finale + 0.35, s: 'sparkle', v: 0.7, r: 0.9 });
    cues.sort((a, b) => a.t - b.t);
    return t;
  }

  function buildOverlays() {
    titleEl = document.createElement('div'); titleEl.id = 'mv-title';
    capEl = document.createElement('div'); capEl.id = 'mv-cap';
    capEl.innerHTML = '<div class="mv-cap-in"><span class="mv-stroke"></span><span class="mv-fill"></span></div>';
    creditEl = document.createElement('div'); creditEl.id = 'mv-credit'; creditEl.innerHTML = window.FILM.credit || '';
    // little paper hearts that drift up beside the closed book on the last frame
    heartsEl = document.createElement('div'); heartsEl.id = 'mv-hearts';
    const cols = ['#d9534a', '#f2a7b8', '#e9b44c', '#d9534a', '#9a8fc0', '#f2a7b8'];
    heartsEl.innerHTML = [...Array(14)].map((_, i) => `<svg viewBox="-4 -4 58 54" style="width:${34 + (i * 37) % 30}px"><path d="M25 42 C-6 20 6 -4 25 12 C44 -4 56 20 25 42 Z" fill="${cols[i % cols.length]}" stroke="#fffdf6" stroke-width="4" stroke-linejoin="round"/></svg>`).join('');
    document.getElementById('app').append(heartsEl, titleEl, capEl, creditEl);
    const fin = window.FILM.finale;
    const bd = document.querySelector('.back-date'), bm = document.querySelector('.back-mono');
    if (fin && bd) bd.innerHTML = fin.cover;
    if (fin && bm) bm.insertAdjacentHTML('beforebegin', '<svg class="back-heart" viewBox="0 0 50 46"><path d="M25 42 C-6 20 6 -4 25 12 C44 -4 56 20 25 42 Z" fill="none" stroke="#e9b44c" stroke-width="3" stroke-linejoin="round"/></svg>');
    capFill = capEl.querySelector('.mv-fill');
  }

  /* ---------------- render ---------------- */
  function renderPops(S, recs, t) {
    const lt = t - S.land, fq = E.inOut(clamp((t - S.fold) / FOLD));
    const fade = 1 - clamp((fq - 0.7) / 0.3);
    recs.forEach((r, k) => {
      const rp = clamp((lt - r.d) / RISE);
      const kk = E.back(rp) * (1 - fq);
      if (r.type === 'stand') r.el.style.transform = `rotateX(${(-r.stand * kk).toFixed(2)}deg)`;
      else r.el.style.transform = `translateZ(${(r.lift * kk).toFixed(2)}px)`;
      r.el.style.opacity = rp > 0 ? (Math.min(1, rp * 6) * fade).toFixed(3) : 0;
      if (r.shade) r.shade.style.opacity = (clamp(kk) * fade).toFixed(3);
      if (r.body) {
        if (r.sway) r.body.style.transform = `rotate(${(1.4 * Math.sin((t / 6.5 + k * 0.23) * Math.PI * 2)).toFixed(3)}deg)`;
        else if (r.bob) r.body.style.transform = `translateY(${(-4 - 4 * Math.sin((t / 5.5 + k * 0.31) * Math.PI * 2)).toFixed(2)}px)`;
      }
    });
  }

  // a point on a character, in spread x and height above the page (used for leashes)
  function anchorOf(st, kind) {
    const d = window.Cast.defs[st.spec.who], p = st.p || {}, g = st.sc * CHAR.scale;
    let lx, ly;
    if (kind === 'collar') { [lx, ly] = d.collar || [d.w * 0.7, d.h * 0.5]; }
    else {
      const H = window.Cast.human, right = kind !== 'L';
      const a = (right ? (p.armR || 0) : (p.armL || 0)) * Math.PI / 180;
      lx = right ? H.shR + 58 * Math.sin(a) : H.shL - 58 * Math.sin(a);
      ly = H.shY + 58 * Math.cos(a) + (p.bob || 0) + (p.kneel || 0) * 46 + (p.sit || 0) * 58;
    }
    if (p.flip) lx = d.w - lx;
    return { x: st.x + (lx - d.w / 2) * g, z: (d.h - ly) * g * (st.human ? CHAR.stretch : 1) + st.lift };
  }

  function renderCast(S, cast, t) {
    if (!cast) return;
    const lt = t - S.land, fq = E.inOut(clamp((t - S.fold) / FOLD)), fade = 1 - clamp((fq - 0.7) / 0.3);
    const cue = { land: 0, caps: S.caps.map(c => c.start - S.land), capEnds: S.caps.map(c => c.end - S.land), end: S.end - S.land,
                  endCard: S === T.spreads[T.spreads.length - 1] ? T.endCard.start - S.land : null };
    cast.list.forEach(st => { st.leash = null; st.lift = 0; });
    if (cast.def.frame) cast.def.frame(lt, cast.C, cue, K);
    const leashes = [];
    cast.list.forEach(st => {
      // characters never stand before the page has landed: act-driven rises are gated by a landing pop
      const gate = clamp((lt - 0.45) / 0.8);
      const rp = st.riseOv != null ? clamp(st.riseOv) * Math.min(1, gate * 4) : clamp((lt - st.d) / RISE);
      const kk = (st.riseOv != null ? clamp(st.riseOv) * E.back(gate) : E.back(rp)) * (1 - fq);
      const vis = st.vis = !st.hidden && rp > 0.001;
      const g = st.sc * CHAR.scale, sy = st.human ? CHAR.stretch : 1;
      const w = st.ch.w * g, h = st.ch.h * g * sy;
      st.kk = kk;
      // the wrapper is padded (PAD design px around the figure) so raised arms and props never leave its box
      const px = PAD * g, py = PAD * g * sy;
      st.wrap.style.cssText = `left:${(st.x - w / 2 - px).toFixed(1)}px;top:${(st.y - h - py).toFixed(1)}px;width:${(w + 2 * px).toFixed(1)}px;height:${(h + 2 * py).toFixed(1)}px;transform-origin:50% ${(h + py).toFixed(1)}px;opacity:${vis ? fade.toFixed(3) : 0};transform:rotateX(${(-st.stand * kk).toFixed(2)}deg) translateY(${(-st.lift).toFixed(1)}px)`;
      st.ch.el.style.cssText += `;left:${px.toFixed(1)}px;top:${py.toFixed(1)}px;transform:scale(${g.toFixed(4)}, ${(g * sy).toFixed(4)})`;
      const sk = clamp(1 - st.lift / 220, 0.25, 1);
      st.shade.style.cssText = `left:${(st.x - w * 0.34 * sk).toFixed(1)}px;top:${(st.y - 7).toFixed(1)}px;width:${(w * 0.68 * sk).toFixed(1)}px;height:${(18 * Math.min(1.4, g)).toFixed(1)}px;opacity:${vis ? (0.95 * clamp(kk) * fade * sk).toFixed(2) : 0}`;
      const p = { ...st.p };
      if (st.human && p.blink == null) { const ph = (t + st.seed) % 3.9; p.blink = ph < 0.14 ? Math.sin(ph / 0.14 * Math.PI) : 0; }
      st.ch.pose(p);
      if (st.leash && vis && cast.byName[st.leash.to]) leashes.push([st, cast.byName[st.leash.to]]);
    });
    // leashes: drawn in a standing plane at the dog's depth
    const svg = cast.plane.firstChild;
    if (leashes.length) {
      const dog0 = leashes[0][1];
      cast.plane.style.cssText = `left:0;top:${(dog0.y - 420).toFixed(1)}px;width:1200px;height:420px;opacity:${fade.toFixed(3)};transform:rotateX(${(-dog0.stand * dog0.kk).toFixed(2)}deg)`;
      svg.innerHTML = leashes.filter(([, d]) => d.vis).map(([st, dog]) => {
        const a = anchorOf(st, st.leash.hand), b = anchorOf(dog, 'collar');
        const mx = (a.x + b.x) / 2, mz = Math.min(a.z, b.z) * 0.55 + Math.abs(a.x - b.x) * 0.02;
        const d = `M${a.x.toFixed(1)} ${(420 - a.z).toFixed(1)} Q${mx.toFixed(1)} ${(420 - mz).toFixed(1)} ${b.x.toFixed(1)} ${(420 - b.z).toFixed(1)}`;
        return `<path d="${d}" fill="none" stroke="#fffdf6" stroke-width="7" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#c0392b" stroke-width="3.4" stroke-linecap="round"/>`;
      }).join('');
    } else if (svg.firstChild) { svg.innerHTML = ''; cast.plane.style.opacity = 0; }
  }

  function renderOverlays(t, openK) {
    // title band: cover title, then each chapter while its spread is open
    let title = null, top = 0;
    if (t < T.spreads[0].land) { title = window.FILM.cover; top = 1; }
    else T.spreads.forEach(S => {
      if (t >= S.land + (S.i === 0 ? 0 : 0.3) && t < S.fold + 0.5) {
        const fin = S.i === 0 ? 1 : clamp((t - S.land - 0.3) / 0.6);
        const a = fin * (1 - clamp((t - S.fold) / 0.5));
        if (a > 0) { title = { chapter: S.s.chapter || '', title: S.s.title || '' }; top = a; }
      }
    });
    const fin = window.FILM.finale, fk = fin ? clamp((t - T.finale) / 0.7) : 0;
    if (fk > 0) { title = { chapter: fin.chapter, title: fin.title }; top = E.out(fk); }
    const tk = title ? title.chapter + '|' + title.title : '';
    if (tk !== lastTitleKey) { titleEl.innerHTML = title ? `<div class="mv-chap">${title.chapter}</div><div class="mv-ttl">${title.title}</div>` : ''; lastTitleKey = tk; }
    titleEl.style.opacity = title ? top.toFixed(3) : 0;

    // caption band
    let cap = null, ca = 0, end = false;
    for (const S of T.spreads) for (const c of S.caps) if (t >= c.start - 0.001 && t < c.end + 0.12) { cap = c; ca = Math.min(clamp((t - c.start) / 0.22), 1 - clamp((t - c.end) / 0.12)); }
    let finale = false, pop = 1;
    if (!cap && t >= T.endCard.start) {
      const sw = T.finale + 0.25;                                  // "See you..." hands over to the big date
      if (fin && t >= sw) { cap = { t: fin.date }; ca = clamp((t - sw) / 0.3); pop = 0.6 + 0.4 * E.back(clamp((t - sw) / 0.55)); finale = true; }
      else { cap = { t: window.FILM.endCard.t }; ca = Math.min(clamp((t - T.endCard.start) / 0.4), fin ? 1 - clamp((t - (sw - 0.3)) / 0.3) : 1); }
      end = true;
    }
    const ck = cap ? cap.t : '';
    if (ck !== lastCapKey) { capEl.querySelector('.mv-stroke').innerHTML = ck; capFill.innerHTML = ck; lastCapKey = ck; }
    capEl.classList.toggle('end', end);
    capEl.classList.toggle('finale', finale);
    titleEl.classList.toggle('finale', fk > 0);
    capEl.style.opacity = cap ? ca.toFixed(3) : 0;
    capEl.style.transform = `translateY(${((1 - ca) * 8).toFixed(1)}px) scale(${pop.toFixed(3)})`;
    // drifting hearts on the last frame (positions are a pure function of t)
    const ht = t - T.finale;
    heartsEl.style.opacity = clamp(ht / 0.8).toFixed(3);
    if (ht > -0.1) [...heartsEl.children].forEach((h, i) => {
      const side = i % 2, lane = (i * 53) % 100 / 100;
      const x = side ? FW * (0.80 + 0.16 * lane) : FW * (0.04 + 0.16 * lane);
      const span = FH * 0.62, y0 = FH * 0.86;
      const ph = ((ht * (0.045 + 0.02 * ((i * 29) % 10) / 10)) + (i * 0.173) % 1) % 1;
      const y = y0 - span * ph, sway = 16 * Math.sin(ht * 1.1 + i * 1.7);
      const a = Math.min(1, ph * 6) * Math.min(1, (1 - ph) * 5);
      h.style.transform = `translate(${(x + sway).toFixed(1)}px, ${y.toFixed(1)}px) rotate(${(10 * Math.sin(ht * 0.9 + i)).toFixed(1)}deg)`;
      h.style.opacity = a.toFixed(3);
    });
    creditEl.style.opacity = clamp((t - T.finale - 0.6) / 0.8).toFixed(3);
  }

  function render(t) {
    // book pose: closed front -> open -> closed back
    const o = E.inOut(clamp((t - T.open) / OPEN_DUR)), c = E.inOut(clamp((t - T.close) / CLOSE_DUR));
    const k = o * (1 - c);
    const b = book.style;
    b.setProperty('--tilt', lerp(CLOSED.tilt, OPEN.tilt, k).toFixed(3) + 'deg');
    b.setProperty('--ty', lerp(CLOSED.ty, OPEN.ty, k).toFixed(2) + 'px');
    b.setProperty('--zoom', lerp(CLOSED.zoom, OPEN.zoom, k).toFixed(4));
    b.setProperty('--shift', (-300 * (1 - o) + 300 * c).toFixed(2) + 'px');
    book.querySelector('.board.l').style.opacity = clamp((o - 0.35) / 0.3).toFixed(3);
    book.querySelector('.board.r').style.opacity = (1 - clamp((c - 0.55) / 0.3)).toFixed(3);
    // leaves
    let started = 0;
    leaves.forEach((leaf, j) => {
      const ts = T.leafTurn[j], dur = j === 0 ? OPEN_DUR : j === N - 1 ? CLOSE_DUR : TURN;
      const q = clamp((t - ts) / dur);
      if (t >= ts) started = j + 1;
      const ang = -180 * E.sine(q);
      const zk = clamp((q - 0.38) / 0.24);                               // swap stacks while the page is upright
      leaf.style.transform = `translateZ(${(lerp(N - j, j, zk) * 0.6).toFixed(2)}px) rotateY(${ang.toFixed(3)}deg)`;
      leaf.style.setProperty('--shade', (Math.sin(Math.PI * q) * 0.7).toFixed(3));
    });
    leaves.forEach((leaf, j) => { const on = j >= started - 2 && j <= started + 1; leaf.style.visibility = on ? 'visible' : 'hidden'; leaf.style.display = on ? '' : 'none'; });
    // spreads: pops + cast
    T.spreads.forEach((S, i) => {
      const vis = t >= S.land - 0.02 && t < S.turn + 0.05;
      sets[i].style.visibility = vis ? 'visible' : 'hidden';
      sets[i].style.display = vis ? '' : 'none';
      if (!vis) return;
      renderPops(S, popRecs[i], t);
      renderCast(S, castBySpread[i], t);
    });
    // camera: fixed on the whole book (only eases back as the cover opens, and in again when the book closes)
    const s = lerp(CAM.cover, CAM.full, k), cy = lerp(CAM.coverCy, CAM.cy, k);
    stage.style.transform = `translate(${(CAM.ax - CAM.cx * s).toFixed(2)}px, ${(CAM.ay - cy * s).toFixed(2)}px) scale(${s.toFixed(4)})`;
    renderOverlays(t, k);
    // CSS loop animations (clouds, balloons, clock hands...) locked to t
    document.getAnimations().forEach(a => { try { a.pause(); a.currentTime = t * 1000; } catch (e) {} });
  }

  function init() {
    document.documentElement.setAttribute('data-theme', 'light');
    document.body.classList.add('movie');
    if (WIDE) document.body.classList.add('wide');
    window.Cast.installDefs();
    window.PopupBook.start();
    spreads = window.PopupBook.spreads;
    book = document.getElementById('book'); stage = document.getElementById('stage');
    document.getElementById('area').style.cssText = `width:${FW}px;height:${FH}px`;
    leaves = [...book.querySelectorAll('.leaf')]; N = leaves.length;
    sets = [...book.querySelectorAll('.popset')];
    applyTweaks(); applyLang(); collectPops(); buildCast(); buildOverlays();
    T = buildTimeline();
    render(0);
  }

  // global time of a spread-local time (for tools): Movie.at('walmart', 2.5)
  function at(id, lt) { const S = T.spreads.find(s => s.id === id); return S ? S.land + lt : null; }

  window.Movie = {
    act, shots: () => {}, init, render, at, K, FPS, W: FW, H: FH, CHAR, LANE_BACK,
    get duration() { return T.duration; },
    get cues() { return cues; },
    get timeline() { return T.spreads.map(S => ({ id: S.id, land: +S.land.toFixed(3), end: +S.end.toFixed(3), turn: +S.turn.toFixed(3), caps: S.caps.map(c => ({ t: strip(c.t), start: +(c.start - S.land).toFixed(2), end: +(c.end - S.land).toFixed(2) })) })); },
    get endCard() { return T.endCard; },
    get close() { return T.close; },
    get finale() { return T.finale; }
  };
})();
