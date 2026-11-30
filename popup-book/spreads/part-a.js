// part a: written by its spread builder
// Four spreads: title, walmart, lunch, adventures. Wrapped in an IIFE so helper names stay private.
(() => {
  const FULL = 'position:absolute;inset:0;width:100%;height:100%';
  const flat = inner => `<svg viewBox="0 0 600 408" style="${FULL}" aria-hidden="true">${inner}</svg>`;
  const svgOf = (w, h, inner) => `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">${inner}</svg>`;

  /* ======================================================================
     1. TITLE  (left: endpaper + bookplate, right: title page with balloons)
     ====================================================================== */
  const TITLE_LEFT = `
    <svg viewBox="0 0 600 408" style="${FULL}" aria-hidden="true">
      <defs>
        <path id="pa-heart" d="M0 5 C-8 -1 -5 -8 0 -3.5 C5 -8 8 -1 0 5Z"/>
        <path id="pa-plane" d="M-10 -4 L10 0 L-10 4 L-5 0Z"/>
      </defs>
      <rect width="600" height="408" fill="#ebe4f6"/>
      <g fill="none" stroke="#9a8fc0" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="0.5 9" opacity=".8">
        <path d="M-10 300 C120 200 200 360 330 250 S520 110 620 190"/>
        <path d="M-10 70 C90 140 160 20 250 84 S420 170 520 64"/>
        <path d="M260 420 C300 330 420 380 470 300 S560 250 620 300"/>
      </g>
      <g opacity=".55" fill="#f2a7b8">
        <use href="#pa-heart" transform="translate(70 120) scale(2.4) rotate(-12)"/>
        <use href="#pa-heart" transform="translate(520 36) scale(2) rotate(10)"/>
        <use href="#pa-heart" transform="translate(556 362) scale(2.6) rotate(-6)"/>
        <use href="#pa-heart" transform="translate(38 384) scale(1.8) rotate(8)"/>
        <use href="#pa-heart" transform="translate(470 196) scale(1.6) rotate(-14)"/>
      </g>
      <g fill="#fff" stroke="#9a8fc0" stroke-width="1.4" opacity=".9">
        <use href="#pa-plane" transform="translate(338 252) rotate(-18) scale(1.3)"/>
        <use href="#pa-plane" transform="translate(150 150) rotate(24) scale(1.1)"/>
        <use href="#pa-plane" transform="translate(470 330) rotate(-30) scale(1)"/>
        <use href="#pa-plane" transform="translate(64 40) rotate(8) scale(1)"/>
      </g>
    </svg>
    <div class="ta-plate">
      <div class="ta-k">This book belongs to</div>
      <div class="ta-n">Brian &amp; Marlin</div>
      <div class="ta-d">est. February 7, 2024</div>
    </div>`;

  const TITLE_RIGHT = flat(`
    <g opacity=".7">
      <rect x="40" y="350" width="12" height="5" rx="2" transform="rotate(20 46 352)" fill="#e8823a"/>
      <rect x="520" y="342" width="12" height="5" rx="2" transform="rotate(-24 526 344)" fill="#5fb39b"/>
      <rect x="110" y="380" width="10" height="4" rx="2" transform="rotate(-10 115 382)" fill="#9a8fc0"/>
      <rect x="470" y="388" width="10" height="4" rx="2" transform="rotate(14 475 390)" fill="#e9b44c"/>
      <circle cx="90" cy="368" r="3" fill="#d9534a"/>
      <circle cx="560" cy="372" r="3" fill="#9a8fc0"/>
      <circle cx="300" cy="392" r="2.5" fill="#f2a7b8"/>
    </g>`);

  // balloon bunch: strings gather to one point at the bottom of the piece
  const GATHER_X = 190, GATHER_Y = 318;
  const BALLOONS = [
    [70, 150, 0.86, '#e8823a'],
    [130, 88, 1.0, '#9a8fc0'],
    [196, 60, 1.08, '#5fb39b'],
    [262, 92, 1.0, '#d9534a'],
    [318, 150, 0.9, '#e9b44c'],
    [168, 180, 0.92, '#f2a7b8'],
    [236, 180, 0.9, '#2f7fc1']
  ];
  const balloonBunch = () => {
    let strings = '', bodies = '';
    for (const [cx, cy, s, c] of BALLOONS) {
      const ky = cy + 62 * s;
      const qx = (cx + GATHER_X) / 2 + (cx < GATHER_X ? -14 : 14);
      strings += `<path d="M${cx} ${ky} Q${qx} ${(ky + GATHER_Y) / 2} ${GATHER_X} ${GATHER_Y}" fill="none" stroke="#6b5444" stroke-width="1.3"/>`;
      bodies += `<g transform="translate(${cx} ${cy}) scale(${s})">
        <path d="M0 -54 C30 -54 42 -26 40 0 C38 28 16 48 0 58 C-16 48 -38 28 -40 0 C-42 -26 -30 -54 0 -54Z" fill="${c}" stroke="rgba(40,20,10,.3)" stroke-width="2"/>
        <ellipse cx="-16" cy="-26" rx="7" ry="12" fill="#fff" opacity=".4" transform="rotate(18 -16 -26)"/>
        <path d="M-5 57 L5 57 L0 65Z" fill="${c}"/></g>`;
    }
    return svgOf(380, 330, strings + bodies +
      `<path d="M${GATHER_X} ${GATHER_Y} L${GATHER_X - 4} 332 M${GATHER_X} ${GATHER_Y} L${GATHER_X + 4} 332" stroke="#d9534a" stroke-width="2"/>
       <path d="M${GATHER_X} ${GATHER_Y} l-13 -7 v14z M${GATHER_X} ${GATHER_Y} l13 -7 v14z" fill="#d9534a"/>
       <circle cx="${GATHER_X}" cy="${GATHER_Y}" r="2.6" fill="#3b2a20"/>`);
  };

  const paperHeart = svgOf(64, 60,
    `<path d="M32 56 C4 36 2 20 12 12 C22 4 30 12 32 18 C34 12 42 4 52 12 C62 20 60 36 32 56Z" fill="#d9534a" stroke="#8a2e28" stroke-width="2" stroke-linejoin="round"/>
     <ellipse cx="20" cy="22" rx="5" ry="3" fill="#fff" opacity=".45" transform="rotate(-30 20 22)"/>`);

  // bunting garland: pennants hang from a sagging string (quadratic curve, x = 576t, y = 12 + 56t(1-t))
  const bunting = () => {
    const cols = ['#e8823a', '#9a8fc0', '#5fb39b', '#d9534a', '#e9b44c', '#f2a7b8'];
    const n = 13;
    let out = '<path d="M0 12 Q288 40 576 12" fill="none" stroke="#6b5444" stroke-width="2"/>';
    for (let i = 0; i < n; i++) {
      const t = (i + 0.5) / n;
      const x = 576 * t, y = 12 + 56 * t * (1 - t);
      out += `<path d="M${(x - 17).toFixed(1)} ${(y - 1).toFixed(1)} L${(x + 17).toFixed(1)} ${(y - 1).toFixed(1)} L${x.toFixed(1)} ${(y + 36).toFixed(1)}Z" fill="${cols[i % cols.length]}" stroke="rgba(40,20,10,.22)" stroke-width="1.5"/>`;
    }
    return out;
  };

  const TITLE = {
    id: 'title',
    chapter: 'Brian &amp; Marlin',
    title: 'Our Love Story',
    story: '<p>From Walmart coworkers to husband &amp; wife: our adventure so far, one page at a time.</p>',
    storyOn: 'right',
    storyStyle: 'top:150px;left:60px;right:60px;text-align:center',
    focus: 'right',
    sfx: 'sparkle',
    left: TITLE_LEFT,
    right: TITLE_RIGHT,
    pops: [
      { x: 740, y: 136, w: 380, h: 330, sway: true, shade: false, html: balloonBunch() },
      { type: 'float', x: 1110, y: 128, w: 64, h: 60, lift: 46, d: 0.9, bob: true, html: paperHeart },
      { x: 612, y: 42, w: 576, h: 84, d: 0.25, shade: false, html: svgOf(576, 84, bunting()) }
    ]
  };

  /* ======================================================================
     2. WALMART  (story left, scene right: store, photo, badges, cart, sneakers)
     ====================================================================== */
  const WALMART_RIGHT = flat(`
    <defs><linearGradient id="pa-wm-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#cfe6f4"/><stop offset="1" stop-color="#f7efdf"/></linearGradient></defs>
    <rect width="600" height="408" fill="url(#pa-wm-sky)"/>
    <rect x="0" y="222" width="600" height="186" fill="#8d9096"/>
    <rect x="0" y="214" width="600" height="10" fill="#cfc8b8"/>
    <rect x="0" y="222" width="600" height="3" fill="#a9abb0"/>
    ${[24, 116, 208, 300, 392, 484, 576].map(x => `<rect x="${x}" y="300" width="4" height="108" fill="#f4f1e8" opacity=".85"/>`).join('')}
    <rect x="0" y="352" width="600" height="3" fill="#f4f1e8" opacity=".6"/>`);

  const storefront = `<svg viewBox="10 0 540 210" aria-hidden="true">
    <rect x="0" y="28" width="560" height="182" fill="#2f7fc1"/>
    <rect x="0" y="18" width="560" height="12" fill="#1d5a8f"/>
    <rect x="0" y="18" width="560" height="3" fill="#6aaee6"/>
    <rect x="150" y="42" width="260" height="60" rx="6" fill="#3d8fd0" stroke="#1d5a8f" stroke-width="3"/>
    <text x="280" y="90" text-anchor="middle" font-family="Amatic SC, cursive" font-weight="700" font-size="66" fill="#ffffff">Walmart</text>
    <g fill="#cfe9f8" stroke="#17466f" stroke-width="3">
      <rect x="30" y="118" width="96" height="62"/>
      <rect x="434" y="118" width="96" height="62"/>
    </g>
    <g stroke="#17466f" stroke-width="3"><path d="M78 118 V180 M482 118 V180 M30 149 H126 M434 149 H530"/></g>
    <rect x="186" y="102" width="188" height="12" fill="#dfe4ea" stroke="#17466f" stroke-width="2"/>
    <rect x="196" y="114" width="82" height="96" fill="#bfe2f3" stroke="#17466f" stroke-width="3"/>
    <rect x="282" y="114" width="82" height="96" fill="#bfe2f3" stroke="#17466f" stroke-width="3"/>
    <path d="M204 122 L232 122 L206 160 Z M290 122 L318 122 L292 160 Z" fill="#ffffff" opacity=".45"/>
    <rect x="269" y="150" width="5" height="40" fill="#c8ccd2"/>
    <rect x="286" y="150" width="5" height="40" fill="#c8ccd2"/>
    <rect x="186" y="208" width="188" height="4" fill="#9aa3ad"/></svg>`;

  const nameBadge = (name, nameSize) => svgOf(104, 128, `
    <rect x="38" y="0" width="28" height="12" rx="3" fill="#9aa3ad"/>
    <rect x="2" y="8" width="100" height="118" rx="12" fill="#2f7fc1" stroke="#1d4f7e" stroke-width="3"/>
    <text x="52" y="36" text-anchor="middle" font-family="Caveat, cursive" font-weight="600" font-size="26" fill="#ffffff">Hi, I'm</text>
    <rect x="12" y="46" width="80" height="70" rx="8" fill="#ffffff"/>
    <text x="52" y="${nameSize === 42 ? 98 : 100}" text-anchor="middle" font-family="Amatic SC, cursive" font-weight="700" font-size="${nameSize}" fill="#1d4f7e">${name}</text>`);

  const cart = svgOf(90, 80, `
    <path d="M2 6 L14 6 L26 50" fill="none" stroke="#6b6b6b" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M18 16 L86 16 L78 50 L26 50 Z" fill="#d9534a" stroke="#8a2e28" stroke-width="2" stroke-linejoin="round"/>
    <path d="M26 28 H84 M24 39 H81 M34 16 L30 50 M50 16 L47 50 M66 16 L64 50" stroke="#ffffff" stroke-width="1.6" opacity=".7"/>
    <path d="M24 54 H80" stroke="#6b6b6b" stroke-width="3"/>
    <circle cx="36" cy="68" r="7" fill="#2b2b2b"/><circle cx="36" cy="68" r="2.5" fill="#9aa3ad"/>
    <circle cx="72" cy="68" r="7" fill="#2b2b2b"/><circle cx="72" cy="68" r="2.5" fill="#9aa3ad"/>`);

  const sneakers = svgOf(150, 70, `
    <g transform="translate(0 4)">
      <path d="M2 50 Q2 62 14 62 L62 62 Q70 62 70 52 L70 48 L2 48 Z" fill="#e4dfd5" stroke="#8e8a82" stroke-width="2"/>
      <path d="M4 48 L4 26 Q4 18 12 18 L26 20 Q30 22 36 30 L44 36 L62 38 Q70 40 70 48 Z" fill="#ffffff" stroke="#8e8a82" stroke-width="2" stroke-linejoin="round"/>
      <path d="M24 24 L30 30 M28 22 L34 28 M32 20 L38 26" stroke="#b8b2a6" stroke-width="2"/>
      <path d="M6 40 L66 42" stroke="#2f7fc1" stroke-width="3"/>
    </g>
    <g transform="translate(78 0)">
      <path d="M2 52 Q2 64 14 64 L62 64 Q70 64 70 54 L70 50 L2 50 Z" fill="#e4dfd5" stroke="#8e8a82" stroke-width="2"/>
      <path d="M4 50 L4 28 Q4 20 12 20 L26 22 Q30 24 36 32 L44 38 L62 40 Q70 42 70 50 Z" fill="#ffffff" stroke="#8e8a82" stroke-width="2" stroke-linejoin="round"/>
      <path d="M24 26 L30 32 M28 24 L34 30 M32 22 L38 28" stroke="#b8b2a6" stroke-width="2"/>
      <path d="M6 42 L66 44" stroke="#2f7fc1" stroke-width="3"/>
    </g>`);

  const WALMART = {
    id: 'walmart',
    chapter: 'Chapter 1',
    title: 'Where It All Began',
    story: '<p>Our story began in the most unexpected place &mdash; Walmart. What started as two coworkers quickly turned into something neither of us saw coming.</p><p>At first, we were just passing by each other during shifts. She was a little shy and nervous around people, while he was always kind and easy to talk to. There was something that made us curious about each other, and eventually, our conversations turned into something more.</p>',
    storyOn: 'left',
    captionExtra: '<p>Fun fact: Marlin only wears shoes!</p>',
    left: '',
    right: WALMART_RIGHT,
    pops: [
      { x: 630, y: 226, w: 540, h: 210, d: 0.05, html: storefront },
      { x: 1000, y: 300, w: 160, h: 236, d: 0.35, stand: 76, html: '<figure class="photo fill tape" style="--rot:-3deg"><img src="assets/img/walmart.jpg" alt="Marlin in her work vest"><figcaption>Marlin, on shift</figcaption></figure>' },
      { x: 636, y: 352, w: 104, h: 128, d: 0.5, html: nameBadge('Brian', 46) },
      { x: 752, y: 352, w: 104, h: 128, d: 0.6, html: nameBadge('Marlin', 42) },
      { x: 856, y: 398, w: 90, h: 80, d: 0.75, html: cart },
      { x: 950, y: 404, w: 210, h: 70, d: 0.9, html: `<div style="position:absolute;left:62px;top:0;width:150px;height:70px">${sneakers}</div><div class="note pink" style="left:0;top:-14px;--rot:-4deg;font-size:23px;width:138px">Fun fact: Marlin only wears shoes!</div>` }
    ]
  };

  /* ======================================================================
     3. LUNCH  (scene left: break room, story right)
     ====================================================================== */
  const floor = (() => {
    let s = '';
    [[304, 336], [336, 372], [372, 408]].forEach(([y0, y1], r) => {
      for (let c = 0; c < 10; c++) {
        s += `<rect x="${c * 60}" y="${y0}" width="60" height="${y1 - y0}" fill="${(r + c) % 2 ? '#f7d6c2' : '#fbeee4'}"/>`;
      }
    });
    return s;
  })();
  const LUNCH_LEFT = `
    ${flat(`
      <rect width="600" height="300" fill="#e4f0e8"/>
      <rect y="236" width="600" height="20" fill="#c9e0d2"/>
      <rect y="296" width="600" height="8" fill="#b9a28a"/>
      ${floor}
      <rect x="0" y="304" width="600" height="3" fill="#00000010"/>`)}
    <div class="note blue" style="left:36px;top:30px;--rot:-4deg;font-size:25px;width:200px">lunch breaks = our thing</div>`;

  const clock = svgOf(120, 120, `
    <circle cx="60" cy="60" r="57" fill="#d9534a" stroke="#8a2e28" stroke-width="2"/>
    <circle cx="60" cy="60" r="48" fill="#fffaf0"/>
    ${Array.from({ length: 12 }, (_, i) => {
      const a = i * Math.PI / 6;
      const r1 = i % 3 === 0 ? 36 : 40, r2 = 45;
      return `<line x1="${(60 + r1 * Math.sin(a)).toFixed(1)}" y1="${(60 - r1 * Math.cos(a)).toFixed(1)}" x2="${(60 + r2 * Math.sin(a)).toFixed(1)}" y2="${(60 - r2 * Math.cos(a)).toFixed(1)}" stroke="#3b2a20" stroke-width="${i % 3 === 0 ? 3 : 1.8}" stroke-linecap="round"/>`;
    }).join('')}
    <g class="hand-h"><path d="M60 62 L60 36" stroke="#3b2a20" stroke-width="6" stroke-linecap="round"/></g>
    <g class="hand-m"><path d="M60 62 L60 20" stroke="#3b2a20" stroke-width="4" stroke-linecap="round"/></g>
    <circle cx="60" cy="60" r="4.5" fill="#d9534a"/>`);

  const breakSign = svgOf(196, 64, `
    <rect x="2" y="8" width="192" height="50" rx="10" fill="#7a5236" stroke="#4f3322" stroke-width="2"/>
    <rect x="4" y="10" width="188" height="12" rx="6" fill="#9a6b45"/>
    <circle cx="16" cy="34" r="3.5" fill="#d9c3a3"/><circle cx="180" cy="34" r="3.5" fill="#d9c3a3"/>
    <text x="98" y="49" text-anchor="middle" font-family="Amatic SC, cursive" font-weight="700" font-size="42" fill="#fff3dc">Break Room</text>`);

  const table = svgOf(364, 120, `
    <rect x="18" y="62" width="14" height="58" fill="#8a5a33"/>
    <rect x="332" y="62" width="14" height="58" fill="#8a5a33"/>
    <path d="M14 22 L350 22 L364 52 L0 52 Z" fill="#d9a46b" stroke="#8a5a33" stroke-width="2" stroke-linejoin="round"/>
    <path d="M18 26 L346 26" stroke="#f0c896" stroke-width="2" opacity=".6"/>
    <rect x="0" y="52" width="364" height="12" fill="#a86b40"/>
    <rect x="28" y="30" width="136" height="18" rx="5" fill="#5fb39b" stroke="#3d7f6b" stroke-width="2"/>
    <path d="M50 30 L102 30 L76 4 Z" fill="#f2c77e" stroke="#9a6b45" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M64 16 L88 16 L94 22 L58 22 Z" fill="#d9534a"/>
    <path d="M124 12 L138 12 L136 30 L126 30 Z" fill="#ffffff" stroke="#8e8a82" stroke-width="1.5"/>
    <path d="M130 12 L137 0" stroke="#d9534a" stroke-width="2.5" stroke-linecap="round"/>
    <rect x="196" y="30" width="136" height="18" rx="5" fill="#f2a7b8" stroke="#b06d7d" stroke-width="2"/>
    <path d="M218 30 L270 30 L244 4 Z" fill="#f2c77e" stroke="#9a6b45" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M232 16 L256 16 L262 22 L226 22 Z" fill="#7cae5a"/>
    <path d="M292 12 L306 12 L304 30 L294 30 Z" fill="#ffffff" stroke="#8e8a82" stroke-width="1.5"/>
    <path d="M298 12 L305 0" stroke="#5fb39b" stroke-width="2.5" stroke-linecap="round"/>
    <circle cx="322" cy="22" r="9" fill="#d9534a" stroke="#8a2e28" stroke-width="1.2"/>
    <path d="M322 13 q4 -6 9 -3 q-4 6 -9 3z" fill="#7cae5a"/>
    <path d="M322 13 q-1 -4 1 -6" stroke="#6b4a33" stroke-width="1.6" fill="none"/>`);

  const chair = (x, col) => `<g transform="translate(${x} 0)">
    <rect x="10" y="0" width="64" height="84" rx="12" fill="${col}" stroke="rgba(40,20,10,.3)" stroke-width="2"/>
    <rect x="22" y="14" width="40" height="10" rx="4" fill="#ffffff" opacity=".35"/>
    <rect x="22" y="36" width="40" height="10" rx="4" fill="#ffffff" opacity=".35"/>
    <rect x="2" y="84" width="84" height="14" rx="6" fill="${col}" stroke="rgba(40,20,10,.3)" stroke-width="2"/>
    <rect x="12" y="98" width="10" height="52" fill="#6b4a33"/>
    <rect x="66" y="98" width="10" height="52" fill="#6b4a33"/></g>`;
  const chairs = svgOf(520, 150, chair(4, '#5fb39b') + chair(432, '#e8823a'));

  const bubbles = `
    <div class="bubble" style="left:0;top:10px;font-size:32px;padding:6px 16px 8px">haha!</div>
    <div class="bubble r" style="left:44px;top:62px;font-size:28px;padding:6px 16px 8px;white-space:nowrap">...and then?</div>`;

  const LUNCH = {
    id: 'lunch',
    chapter: 'Chapter 2',
    title: 'The Lunch Break',
    story: '<p>Our first real connection happened during an assigned lunch break. What was supposed to be a quick break turned into hours of talking and laughing.</p><p>From then on, lunch breaks became our thing, and somehow, we always found ourselves looking forward to the next one.</p>',
    storyOn: 'right',
    left: LUNCH_LEFT,
    right: '',
    pops: [
      { x: 72, y: 176, w: 196, h: 64, d: 0.05, html: breakSign },
      { x: 452, y: 186, w: 120, h: 120, d: 0.2, html: clock },
      { x: 118, y: 328, w: 364, h: 120, d: 0.4, html: table },
      { x: 36, y: 372, w: 520, h: 150, d: 0.6, html: chairs },
      { type: 'float', x: 230, y: 178, w: 236, h: 118, lift: 40, d: 0.85, html: bubbles }
    ]
  };

  /* ======================================================================
     4. ADVENTURES  (story left, scene right: dusk walk with Oliver)
     ====================================================================== */
  const ADV_RIGHT = flat(`
    <defs><linearGradient id="pa-ad-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#e7c7d8"/><stop offset="1" stop-color="#fbd8b0"/></linearGradient>
      <linearGradient id="pa-ad-grass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#9dcc78"/><stop offset="1" stop-color="#6fae5a"/></linearGradient></defs>
    <rect width="600" height="408" fill="url(#pa-ad-sky)"/>
    <path d="M0 262 Q150 236 300 262 T600 254 L600 408 L0 408 Z" fill="url(#pa-ad-grass)"/>
    <path d="M250 408 Q300 330 600 318 L600 346 Q360 358 320 408 Z" fill="#ead7ab" stroke="#d2b98a" stroke-width="1.5"/>
    <g stroke="#5f9e4c" stroke-width="2" stroke-linecap="round" opacity=".7">
      <path d="M40 300 l-3 -8 M46 300 l0 -10 M52 300 l3 -8"/>
      <path d="M90 350 l-3 -8 M96 350 l0 -10 M102 350 l3 -8"/>
      <path d="M560 380 l-3 -8 M566 380 l0 -10 M572 380 l3 -8"/>
    </g>`);

  const SKY_PIECE = `<svg viewBox="18 0 540 230" aria-hidden="true">
    <defs><linearGradient id="pa-dusk" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#1f2750"/><stop offset=".7" stop-color="#4b3f7a"/><stop offset="1" stop-color="#8a6aa0"/></linearGradient>
      <mask id="pa-moonm"><rect width="576" height="230" fill="#fff"/><circle cx="484" cy="42" r="23" fill="#000"/></mask></defs>
    <rect width="576" height="230" fill="url(#pa-dusk)"/>
    <g fill="#ffffff">
      <circle cx="60" cy="40" r="1.8"/><circle cx="130" cy="92" r="1.4"/><circle cx="210" cy="30" r="1.8"/>
      <circle cx="300" cy="110" r="1.4"/><circle cx="360" cy="46" r="2"/><circle cx="530" cy="120" r="1.6"/>
      <circle cx="24" cy="130" r="1.4"/><circle cx="250" cy="150" r="1.2"/><circle cx="420" cy="150" r="1.4"/>
      <circle cx="560" cy="30" r="1.6"/><circle cx="110" cy="20" r="1.3"/>
    </g>
    <circle cx="470" cy="50" r="28" fill="#fff3c4" mask="url(#pa-moonm)"/>
    <path d="M0 186 Q120 160 230 184 T460 180 T576 172 L576 230 L0 230 Z" fill="#2b4b5a"/>
  </svg>`;

  const tree = (cx, base, h, col) => {
    const r = h * 0.22;
    return `<rect x="${cx - 7}" y="${base - h * 0.42}" width="14" height="${h * 0.42}" fill="#6b4a33"/>
      <circle cx="${cx}" cy="${base - h * 0.62}" r="${r * 1.25}" fill="${col}"/>
      <circle cx="${cx - r * 0.9}" cy="${base - h * 0.48}" r="${r}" fill="${col}"/>
      <circle cx="${cx + r * 0.9}" cy="${base - h * 0.48}" r="${r}" fill="${col}"/>
      <circle cx="${cx - r * 0.3}" cy="${base - h * 0.66}" r="${r * 0.5}" fill="#ffffff" opacity=".12"/>`;
  };
  const trees = svgOf(560, 190, tree(60, 190, 190, '#3f8a6b') + tree(470, 190, 176, '#5fb39b') + tree(290, 190, 120, '#2f6f5a'));

  const oliver = `<div class="sticker" style="left:0;top:0;width:100%;height:100%"><img src="assets/img/oliver.webp" alt="Oliver"></div>
    <svg viewBox="0 0 170 222" aria-hidden="true" style="position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible">
      <path d="M98 204 Q124 222 150 214 Q170 206 176 222" fill="none" stroke="#d9534a" stroke-width="3.5" stroke-linecap="round"/>
      <circle cx="177" cy="222" r="4" fill="#d9534a"/>
    </svg>`;

  const trike = svgOf(196, 112, `
    <circle cx="34" cy="92" r="16" fill="none" stroke="#3b2a20" stroke-width="6"/>
    <circle cx="116" cy="88" r="20" fill="none" stroke="#3b2a20" stroke-width="6"/>
    <circle cx="34" cy="92" r="4" fill="#e9b44c"/>
    <circle cx="116" cy="88" r="4" fill="#e9b44c"/>
    <path d="M34 92 L62 60 L110 60 L116 88" fill="none" stroke="#e8823a" stroke-width="5" stroke-linejoin="round"/>
    <path d="M62 60 L56 40" stroke="#e8823a" stroke-width="4"/>
    <rect x="42" y="30" width="30" height="12" rx="5" fill="#d9534a"/>
    <path d="M108 60 L112 24" stroke="#3b2a20" stroke-width="4" stroke-linecap="round"/>
    <rect x="104" y="18" width="18" height="9" rx="4" fill="#3b2a20"/>
    <circle cx="166" cy="36" r="12" fill="#5a3d2c"/>
    <path d="M176 32 Q194 34 188 52 Q182 44 176 42 Z" fill="#5a3d2c"/>
    <path d="M154 50 Q166 46 178 50 L183 64 L184 96 L186 108 L172 108 L168 92 L164 108 L150 108 L152 96 L153 64 Z" fill="#5a3d2c"/>
    <path d="M154 58 Q146 74 150 84 M178 58 Q186 72 184 82" fill="none" stroke="#5a3d2c" stroke-width="5" stroke-linecap="round"/>`);

  const car = svgOf(196, 110, `
    <path d="M6 84 L6 62 Q6 52 18 50 L56 44 L80 26 Q86 22 98 22 L146 22 Q158 24 168 42 L184 46 Q194 50 194 62 L194 84 Q194 92 186 92 L14 92 Q6 92 6 84 Z" fill="#2c3e50" stroke="#1b2631" stroke-width="2" stroke-linejoin="round"/>
    <path d="M86 46 L94 28 L116 28 L116 46 Z" fill="#bfe3f5"/>
    <path d="M122 46 L122 28 L146 28 L160 46 Z" fill="#bfe3f5"/>
    <path d="M6 64 L14 60 L14 70 L6 70 Z" fill="#d9534a"/>
    <circle cx="190" cy="70" r="4" fill="#ffe9a8"/>
    <rect x="88" y="6" width="34" height="14" rx="2" fill="#ffffff" stroke="#1b2631" stroke-width="1"/>
    <text x="105" y="17" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="11" fill="#1b2631">UBER</text>
    <g transform="rotate(-12 128 14)"><rect x="124" y="0" width="12" height="20" rx="3" fill="#1b2631" stroke="#ffffff" stroke-width="1.5"/><rect x="126.5" y="3" width="7" height="13" fill="#9fd8f0"/></g>
    <circle cx="46" cy="94" r="15" fill="#1b2631"/><circle cx="46" cy="94" r="6" fill="#bfc7cf"/>
    <circle cx="152" cy="94" r="15" fill="#1b2631"/><circle cx="152" cy="94" r="6" fill="#bfc7cf"/>`);

  const ADVENTURES = {
    id: 'adventures',
    chapter: 'Chapter 3',
    title: 'Little Adventures',
    story: '<p>As we got closer, we had to get creative with our dates. Because of strict parents, our first little adventures included walking Oliver together, and eventually, her little sister became our unofficial third wheel, accompanying us on practically every date.</p><p>Between dog walks, late nights, and even chasing down an Uber to recover a forgotten phone, we started making memories of our own.</p>',
    storyOn: 'left',
    left: '',
    right: ADV_RIGHT,
    pops: [
      { x: 630, y: 120, w: 540, h: 230, d: 0.05, shade: false, html: SKY_PIECE },
      { x: 630, y: 152, w: 560, h: 190, d: 0.2, shade: false, html: trees },
      { x: 806, y: 300, w: 170, h: 222, d: 0.5, sway: true, html: oliver },
      { x: 614, y: 396, w: 196, h: 112, d: 0.4, html: trike + '<div class="note blue" style="left:0;top:-46px;--rot:-2deg;font-size:23px;width:190px">the unofficial third wheel</div>' },
      { x: 988, y: 396, w: 196, h: 110, d: 0.7, html: car },
      { x: 1010, y: 270, w: 180, h: 60, d: 0.95, html: '<div class="bubble r" style="left:0;top:2px;width:180px;font-size:24px">Wait! My phone!!</div>' }
    ]
  };

  [TITLE, WALMART, LUNCH, ADVENTURES].forEach(s => PopupBook.addSpread(s));
})();
