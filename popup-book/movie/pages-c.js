// film pages c: japan (left), proposal (right), date (left), next (left, keeps its road).
// Styles in movie/pages-c.css, every rule scoped to its spread (.sp-<id>).
(() => {
  'use strict';

  const RED = '#d9534a', BLACK = '#2b2320', WHITE = '#fffaf2', WEDGE = '#3b2a20', GOLD = '#e9b44c';
  const ORANGE = '#e8823a', LAV = '#9a8fc0', TEAL = '#5fb39b';

  // deterministic pseudo-random so every render is identical
  const rng = seed => { let s = seed; return () => (s = (s * 9301 + 49297) % 233280) / 233280; };
  const svg = (w, h, inner) => `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true">${inner}</svg>`;
  const pageSvg = inner => `<svg class="pc-svg" viewBox="0 0 600 408" aria-hidden="true">${inner}</svg>`;
  const confetti = (seed, n, colors) => {
    const r = rng(seed); let g = '';
    for (let i = 0; i < n; i++) {
      const x = (r() * 600).toFixed(1), y = (r() * 408).toFixed(1), c = colors[i % colors.length], rad = (2 + r() * 2.4).toFixed(1);
      g += `<circle cx="${x}" cy="${y}" r="${rad}" fill="${c}" opacity=".7"/>`;
    }
    return pageSvg(g);
  };
  const petal = (x, y, rot, s = 1) =>
    `<path d="M0-6C5-3 5 4 0 6C-5 4-5-3 0-6Z" transform="translate(${x} ${y}) rotate(${rot}) scale(${s})" fill="#f2a7b8" opacity=".9"/>`;
  const flower = (x, y, r, c) => {
    let g = '';
    for (let i = 0; i < 5; i++) {
      const a = i * 2 * Math.PI / 5 - Math.PI / 2;
      g += `<circle cx="${(x + Math.cos(a) * r * .55).toFixed(1)}" cy="${(y + Math.sin(a) * r * .55).toFixed(1)}" r="${(r * .5).toFixed(1)}" fill="${c}" stroke="rgba(90,50,60,.22)" stroke-width="1"/>`;
    }
    return g + `<circle cx="${x}" cy="${y}" r="${(r * .27).toFixed(1)}" fill="${GOLD}"/>`;
  };
  const balloon = (x, y, rx, ry, fill, edge, bottom) => {
    const kn = y + ry;
    return `<path d="M${x} ${kn + 8}Q${x + 9} ${((kn + bottom) / 2).toFixed(1)} ${x - 2} ${bottom}" fill="none" stroke="#5a4a42" stroke-width="1.2"/>` +
      `<path d="M${x - 4} ${kn + 1}L${x + 4} ${kn + 1}L${x} ${kn + 9}Z" fill="${fill}" stroke="${edge}" stroke-width="1"/>` +
      `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${edge}" stroke-width="2"/>` +
      `<ellipse cx="${(x - rx * .38).toFixed(1)}" cy="${(y - ry * .4).toFixed(1)}" rx="${(rx * .17).toFixed(1)}" ry="${(ry * .26).toFixed(1)}" fill="#fff" opacity=".5"/>`;
  };
  const heart = (x, y, s, c) =>
    `<path d="M${x} ${y + s * .35} C${x - s * .6} ${y - s * .25} ${x - s * .5} ${y - s * .75} ${x} ${y - s * .35} C${x + s * .5} ${y - s * .75} ${x + s * .6} ${y - s * .25} ${x} ${y + s * .35}Z" fill="${c}"/>`;
  const star = (cx, cy, R, r, fill, stroke) => {
    let d = '';
    for (let k = 0; k < 10; k++) {
      const a = -Math.PI / 2 + k * Math.PI / 5, rad = k % 2 ? r : R;
      d += `${k ? 'L' : 'M'}${(cx + Math.cos(a) * rad).toFixed(1)} ${(cy + Math.sin(a) * rad).toFixed(1)}`;
    }
    return `<path d="${d}Z" fill="${fill}" stroke="${stroke}" stroke-width="2" stroke-linejoin="round"/>`;
  };

  /* =====================================================================
     japan (LEFT): a Tokyo street
     ===================================================================== */
  const jpStreet = pageSvg(`
    <defs>
      <linearGradient id="pc-jp-sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#d8ccd4"/><stop offset=".6" stop-color="#ebe0e5"/><stop offset="1" stop-color="#f7efdf"/>
      </linearGradient>
      <pattern id="pc-jp-st" width="56" height="30" patternUnits="userSpaceOnUse">
        <rect x="1" y="1" width="26" height="13" rx="4" fill="#ece0cb" stroke="#cdb99b" stroke-width="1.4"/>
        <rect x="29" y="1" width="26" height="13" rx="4" fill="#e5d6bd" stroke="#cdb99b" stroke-width="1.4"/>
        <rect x="15" y="16" width="26" height="13" rx="4" fill="#e9dcc5" stroke="#cdb99b" stroke-width="1.4"/>
        <rect x="43" y="16" width="26" height="13" rx="4" fill="#e3d3b8" stroke="#cdb99b" stroke-width="1.4"/>
      </pattern>
    </defs>
    <rect width="600" height="300" fill="url(#pc-jp-sky)"/>
    ${petal(70, 40, 20, 1.1)}${petal(210, 70, -30)}${petal(330, 30, 15, .9)}${petal(470, 96, 40, 1.2)}${petal(548, 40, -20)}${petal(150, 150, 10, .9)}${petal(410, 170, -15)}${petal(258, 232, 30)}
    <rect y="292" width="600" height="116" fill="url(#pc-jp-st)"/>
    <rect y="284" width="600" height="10" fill="#c9b594"/>
    <rect y="294" width="600" height="6" fill="#00000012"/>`);

  // back row: city skyline with a generic red-and-white tower
  const skyline = () => {
    const TX = 275, hw = y => 8 + (y - 60) * 31 / 180; // tower half-width at height y (top 60, base 240)
    const B = [[0, 60, 150, '#b9aeb6'], [52, 46, 112, '#cbbfc6'], [92, 64, 176, '#a79ba5'], [150, 56, 128, '#c9bcc4'], [200, 36, 190, '#9b8f9b'],
      [318, 52, 130, '#b9aeb6'], [368, 60, 112, '#cbbfc6'], [428, 54, 182, '#a79ba5'], [480, 70, 122, '#c9bcc4']];
    const blocks = B.map(([x, w, h, c]) =>
      `<rect x="${x}" y="${240 - h}" width="${w}" height="${h}" fill="${c}" stroke="#7c6f78" stroke-width="1.5"/>` +
      `<rect x="${x}" y="${240 - h}" width="${w}" height="${h}" fill="url(#pc-jp-win)"/>`).join('');
    const bands = [[84, 100], [124, 140], [164, 180], [204, 220]].map(([a, b]) =>
      `<path d="M${(TX - hw(a)).toFixed(1)} ${a}H${(TX + hw(a)).toFixed(1)}L${(TX + hw(b)).toFixed(1)} ${b}H${(TX - hw(b)).toFixed(1)}Z" fill="#c9372c"/>`).join('');
    const tower = `<path d="M${(TX - hw(60)).toFixed(1)} 60H${(TX + hw(60)).toFixed(1)}L${(TX + hw(240)).toFixed(1)} 240H${(TX - hw(240)).toFixed(1)}Z" fill="#fbf5e6" stroke="#8d7b86" stroke-width="2"/>`
      + bands
      + `<ellipse cx="${TX}" cy="150" rx="19" ry="9" fill="#fffaf2" stroke="#8d7b86" stroke-width="2"/><path d="M${TX - 19} 150q19 6 38 0" fill="none" stroke="#c9372c" stroke-width="3"/>`
      + `<path d="M${TX} 60V22" stroke="#6b5a62" stroke-width="2.5"/><circle cx="${TX}" cy="20" r="3.5" fill="#c9372c"/>`;
    return svg(550, 240,
      `<defs><pattern id="pc-jp-win" width="11" height="13" patternUnits="userSpaceOnUse"><rect x="3" y="3" width="5" height="6" fill="#fbf5e6" opacity=".55"/></pattern></defs>`
      + blocks + tower);
  };

  // middle row: ramen shop front with noren curtain and two red lanterns
  const lantern = x => `<path d="M${x} 30V42" stroke="#5a4a42" stroke-width="1.5"/>
      <rect x="${x - 8}" y="42" width="16" height="5" rx="2" fill="#2b2320"/>
      <ellipse cx="${x}" cy="64" rx="14" ry="18" fill="#e0392b" stroke="#8c1f18" stroke-width="2"/>
      <path d="M${x - 6} 50Q${x} 64 ${x - 6} 78M${x + 6} 50Q${x} 64 ${x + 6} 78" fill="none" stroke="#b02a20" stroke-width="1.5"/>
      <rect x="${x - 8}" y="81" width="16" height="5" rx="2" fill="#2b2320"/>
      <path d="M${x} 86V92" stroke="${GOLD}" stroke-width="3" stroke-linecap="round"/>`;
  const shopFront = () => {
    let cloth = 'M82 90H158V120';
    for (let i = 7; i >= 0; i--) { const x0 = 82 + i * 9.5; cloth += `Q${(x0 + 4.75).toFixed(2)} 130 ${x0.toFixed(2)} 120`; }
    return svg(240, 190, `
      <rect x="8" y="60" width="224" height="122" fill="#f3e5cb" stroke="#7a5236" stroke-width="2.5"/>
      <rect x="84" y="124" width="72" height="66" fill="#2b2320"/>
      <rect x="84" y="126" width="72" height="26" fill="#e7b56a" opacity=".75"/>
      <rect x="84" y="150" width="72" height="5" fill="#7a5236"/>
      <rect x="28" y="96" width="50" height="46" fill="#fbf5e6" stroke="#7a5236" stroke-width="2"/>
      <path d="M53 96V142M28 119H78" stroke="#7a5236" stroke-width="2"/>
      <rect x="162" y="96" width="50" height="46" fill="#fbf5e6" stroke="#7a5236" stroke-width="2"/>
      <path d="M187 96V142M162 119H212" stroke="#7a5236" stroke-width="2"/>
      <path d="${cloth}Z" fill="#b8322b" stroke="#6e1d18" stroke-width="1.5"/>
      <path d="M120 90V116" stroke="#6e1d18" stroke-width="2"/>
      <rect x="96" y="98" width="7" height="12" fill="#fff8ec"/><rect x="136" y="98" width="7" height="12" fill="#fff8ec"/>
      <path d="M-2 60H242L226 34H14Z" fill="#5a3d2f" stroke="#3b2a20" stroke-width="2"/>
      <rect x="54" y="4" width="132" height="26" rx="3" fill="#b8322b" stroke="#6e1d18" stroke-width="2"/>
      <text x="120" y="24" text-anchor="middle" font-family="Amatic SC" font-weight="700" font-size="24" fill="#fff8ec">RAMEN</text>
      ${lantern(36)}${lantern(204)}
      <rect y="182" width="240" height="8" fill="#c9b594"/>`);
  };

  // middle row: drinks vending machine
  const vending = () => {
    const cans = ['#d9534a', '#2f7fc1', '#7cae5a', '#e9b44c', '#f2a7b8', '#9a8fc0', '#5fb39b', '#e8823a', '#d9534a', '#2f7fc1', '#7cae5a', '#e9b44c'];
    const grid = cans.map((c, i) => `<rect x="${18 + (i % 3) * 20}" y="${40 + Math.floor(i / 3) * 21}" width="16" height="18" rx="4" fill="${c}" stroke="#5a4a42" stroke-width="1"/>`).join('');
    return svg(96, 150, `
      <rect x="4" y="4" width="88" height="142" rx="6" fill="#f5f1ea" stroke="#5a4a42" stroke-width="2.5"/>
      <rect x="4" y="4" width="88" height="22" rx="6" fill="#2f7fc1"/>
      <rect x="12" y="34" width="62" height="88" rx="3" fill="#cfe6f3" stroke="#5a4a42" stroke-width="1.5"/>
      ${grid}
      <rect x="80" y="70" width="8" height="16" fill="#5a4a42"/>
      <rect x="78" y="96" width="12" height="24" rx="2" fill="#5a4a42"/>
      <rect x="14" y="126" width="66" height="14" rx="2" fill="#4b3e38"/>`);
  };

  // front row: bowl of ramen on a sign stand
  const signStand = () => svg(110, 100, `
      <path d="M30 84L20 100M80 84L90 100" stroke="#7a5236" stroke-width="4" stroke-linecap="round"/>
      <rect x="6" y="4" width="98" height="80" rx="6" fill="#fffaf2" stroke="#3b2a20" stroke-width="2.5"/>
      <path d="M22 30H88Q86 58 55 60Q24 58 22 30Z" fill="#2f2622" stroke="#15100d" stroke-width="2"/>
      <ellipse cx="55" cy="30" rx="33" ry="5" fill="#e8b65a" stroke="#c9963a" stroke-width="1"/>
      <path d="M32 29q5-3 10 0t10 0t10 0t10 0" fill="none" stroke="#f6dc8e" stroke-width="2"/>
      <path d="M42 22q-7-7 0-14t0-12M55 20q-7-7 0-14t0-12M68 22q-7-7 0-14t0-12" fill="none" stroke="#b7aca3" stroke-width="2.6" stroke-linecap="round"/>
      <path d="M84 4L66 26M90 6L72 28" stroke="#c9372c" stroke-width="2.5" stroke-linecap="round"/>
      <circle cx="55" cy="72" r="0" fill="none"/>`);

  // front row: cherry-blossom branch
  const branch = () => {
    const blossoms = [[120, 20, 13], [100, 36, 12], [128, 44, 10], [70, 54, 12], [44, 38, 11], [30, 24, 9], [88, 64, 8]];
    return svg(140, 110, `
      <path d="M14 108Q40 82 60 62Q86 42 126 12" fill="none" stroke="#6e4a35" stroke-width="5" stroke-linecap="round"/>
      <path d="M62 60Q50 44 36 40" fill="none" stroke="#6e4a35" stroke-width="3.5" stroke-linecap="round"/>
      ${blossoms.map(([x, y, r]) => flower(x, y, r * 1.2, '#f2a7b8')).join('')}
      ${petal(22, 96, 20, .9)}${petal(96, 92, -30)}${petal(124, 70, 40, .8)}`);
  };

  PopupBook.filmPage('japan', {
    keepArt: false,
    art: jpStreet,
    pops: [
      { x: 25, y: 150, w: 550, h: 240, d: .1, html: skyline() },
      { x: 40, y: 296, w: 240, h: 190, d: .35, stand: 78, html: shopFront() },
      { x: 318, y: 300, w: 96, h: 150, d: .55, html: vending() },
      { x: 56, y: 394, w: 110, h: 100, d: .75, html: signStand() },
      { x: 430, y: 392, w: 140, h: 110, d: .9, sway: true, html: branch() }
    ]
  });

  /* =====================================================================
     proposal (RIGHT): the party crowd
     ===================================================================== */
  const arch = () => {
    let g = ''; const N = 11, cx = 280, cy = 190, rx = 240, ry = 150;
    const cols = [[RED, '#8f2f28'], [BLACK, '#000'], [WHITE, WEDGE]];
    for (let i = 0; i < N; i++) {
      const t = Math.PI * (0.04 + 0.92 * i / (N - 1)), c = cols[i % 3];
      g += balloon(cx - rx * Math.cos(t), cy - ry * Math.sin(t), 28, 34, c[0], c[1], 216);
    }
    return svg(560, 220, g);
  };
  const figure = (x, c) => `<path d="M${x - 24} 112Q${x - 26} 60 ${x} 50Q${x + 26} 60 ${x + 24} 112Z" fill="${c}"/>
      <circle cx="${x}" cy="34" r="16" fill="${c}"/>
      <path d="M${x - 17} 62L${x - 34} 22M${x + 17} 62L${x + 34} 22" stroke="${c}" stroke-width="11" stroke-linecap="round"/>
      <circle cx="${x - 35}" cy="16" r="6" fill="${c}"/><circle cx="${x + 35}" cy="16" r="6" fill="${c}"/>`;
  const family = () => svg(550, 112,
    [[55, '#6e5a7e'], [165, '#7a9a8a'], [275, '#b8645a'], [385, '#d7a866'], [495, '#5d7d98']].map(([x, c]) => figure(x, c)).join(''));
  const gifts = () => svg(300, 100, `
      <rect x="2" y="44" width="296" height="54" rx="4" fill="#fffaf2" stroke="#7a5236" stroke-width="2"/>
      <path d="M2 44H298V54H2Z" fill="#f3e7cf" stroke="#7a5236" stroke-width="1.5"/>
      ${[30, 90, 150, 210, 270].map(x => `<path d="M${x} 56V96" stroke="#efe0c8" stroke-width="4"/>`).join('')}
      <rect x="18" y="14" width="76" height="30" fill="${RED}" stroke="#7a221c" stroke-width="2"/>
      <rect x="52" y="14" width="8" height="30" fill="${GOLD}"/>
      <circle cx="56" cy="10" r="7" fill="${GOLD}" stroke="#9a6f22" stroke-width="1.5"/>
      <rect x="112" y="6" width="60" height="38" fill="#5fb39b" stroke="#2f6f5e" stroke-width="2"/>
      <rect x="112" y="22" width="60" height="6" fill="#fffaf2"/>
      <circle cx="142" cy="4" r="6" fill="#fffaf2" stroke="#9a8f80" stroke-width="1.5"/>
      <rect x="192" y="22" width="84" height="22" fill="#9a8fc0" stroke="#5b5088" stroke-width="2"/>
      <rect x="230" y="22" width="8" height="22" fill="#fffaf2"/>
      <circle cx="234" cy="18" r="6" fill="#fffaf2" stroke="#9a8f80" stroke-width="1.5"/>`);
  const champagne = () => {
    const cols = [RED, GOLD, '#2f7fc1', '#f2a7b8', '#9a8fc0', '#5fb39b'];
    let burst = '';
    [-165, -135, -105, -75, -45, -15].forEach((deg, i) => {
      const a = deg * Math.PI / 180;
      burst += `<path d="M${(62 + Math.cos(a) * 14).toFixed(1)} ${(36 + Math.sin(a) * 14).toFixed(1)}L${(62 + Math.cos(a) * 28).toFixed(1)} ${(36 + Math.sin(a) * 28).toFixed(1)}" stroke="${cols[i]}" stroke-width="3.5" stroke-linecap="round"/>`;
    });
    for (let i = 0; i < 8; i++) {
      const a = (-160 + i * 20) * Math.PI / 180, d = 36 + (i % 2) * 6;
      burst += `<circle cx="${(62 + Math.cos(a) * d).toFixed(1)}" cy="${(36 + Math.sin(a) * d).toFixed(1)}" r="2.4" fill="${cols[(i + 2) % cols.length]}"/>`;
    }
    return svg(130, 118, `${burst}
      <path d="M57 40V62Q57 70 44 80V110Q44 116 52 116H76Q84 116 84 110V80Q71 70 71 62V40Z" fill="#2f5d4a" stroke="#173a2c" stroke-width="1.5"/>
      <path d="M50 84V110" stroke="#fff" stroke-width="3" opacity=".25"/>
      <rect x="56" y="42" width="16" height="14" fill="${GOLD}" stroke="#9a6f22" stroke-width="1"/>
      <ellipse cx="62" cy="36" rx="7" ry="5" fill="#f7e7c9" stroke="#b59a6b" stroke-width="1.5"/>
      <rect x="46" y="84" width="36" height="26" fill="#fffaf2" stroke="#c9b594"/>
      ${heart(64, 98, 12, RED)}`);
  };

  PopupBook.filmPage('proposal', {
    keepArt: false,
    art: confetti(41, 70, [RED, GOLD, '#2f7fc1', '#f2a7b8', '#9a8fc0']),
    pops: [
      { x: 620, y: 118, w: 560, h: 220, d: .1, html: arch() },
      { x: 690, y: 206, w: 420, h: 80, d: .35, html: `<div class="pc-ban"><div class="banner" style="--c:${RED}">She said YES!</div></div>` },
      { x: 630, y: 322, w: 550, h: 112, d: .5, html: family() },
      { x: 640, y: 398, w: 300, h: 100, d: .7, html: gifts() },
      { x: 980, y: 400, w: 130, h: 118, d: .85, html: champagne() }
    ]
  });

  /* =====================================================================
     date (LEFT): a beach ceremony
     ===================================================================== */
  const beachArt = () => {
    const r = rng(5); let dots = '';
    for (let i = 0; i < 90; i++) {
      dots += `<circle cx="${(r() * 600).toFixed(1)}" cy="${(180 + r() * 228).toFixed(1)}" r="${(1.3 + r() * 1.1).toFixed(1)}" fill="#d4b47e" opacity=".6"/>`;
    }
    return pageSvg(`
      <defs>
        <linearGradient id="pc-dt-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#bfe0ef"/><stop offset=".7" stop-color="#f3efe2"/><stop offset="1" stop-color="#fbf4e4"/>
        </linearGradient>
        <linearGradient id="pc-dt-sand" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#eed9ad"/><stop offset="1" stop-color="#e2c48f"/>
        </linearGradient>
      </defs>
      <rect width="600" height="172" fill="url(#pc-dt-sky)"/>
      <rect y="166" width="600" height="242" fill="url(#pc-dt-sand)"/>
      <path d="M0 166Q150 154 300 164T600 160V172H0Z" fill="#f3e4c2"/>
      ${dots}`);
  };
  const waves = () => svg(568, 190, `
      <path d="M0 74Q36 48 71 74T142 74T213 74T284 74T355 74T426 74T497 74T568 74V190H0Z" fill="#7fbfe2"/>
      <path d="M0 74Q36 48 71 74T142 74T213 74T284 74T355 74T426 74T497 74T568 74" fill="none" stroke="#fff" stroke-width="3" opacity=".85"/>
      <path d="M0 104Q40 78 80 104T160 104T240 104T320 104T400 104T480 104T568 104V190H0Z" fill="#2f7fc1"/>
      <path d="M0 104Q40 78 80 104T160 104T240 104T320 104T400 104T480 104T568 104" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>
      <path d="M0 134Q40 110 80 134T160 134T240 134T320 134T400 134T480 134T568 134V190H0Z" fill="#1f6aa8"/>
      <path d="M0 134Q40 110 80 134T160 134T240 134T320 134T400 134T480 134T568 134" fill="none" stroke="#fff" stroke-width="4" stroke-dasharray="14 10" stroke-linecap="round"/>`);
  const chairsAndPosts = () => {
    const chair = (x, y, c) => `<g transform="translate(${x} ${y}) scale(1.3)"><rect width="26" height="16" rx="4" fill="${c}" stroke="#8a7d74" stroke-width="1.5"/>
      <rect x="-2" y="16" width="30" height="6" rx="2" fill="${c}" stroke="#8a7d74" stroke-width="1.5"/>
      <path d="M4 22V32M22 22V32" stroke="#8a7d74" stroke-width="2"/></g>`;
    let g = `<rect x="232" y="124" width="64" height="26" fill="#f2a7b8" opacity=".55"/>`;
    // two rows of white chairs on each side of the aisle (back row first)
    [20, 60, 100, 140, 180, 322, 362, 402, 442, 482].forEach(x => { g += chair(x, 36, '#e9e2d6') + chair(x, 92, '#fffdf6'); });
    // flower posts at the aisle with a garland between them
    [240, 288].forEach(x => { g += `<path d="M${x} 148V44" stroke="#7a5236" stroke-width="4" stroke-linecap="round"/>`; });
    g += `<path d="M240 40Q264 62 288 40" fill="none" stroke="#7cae5a" stroke-width="3"/>`;
    g += `<ellipse cx="252" cy="52" rx="6" ry="3" fill="#7cae5a" transform="rotate(-20 252 52)"/><ellipse cx="276" cy="56" rx="6" ry="3" fill="#7cae5a" transform="rotate(20 276 56)"/>`;
    g += flower(240, 40, 13, '#f2a7b8') + flower(288, 40, 13, '#b9aed6') + flower(264, 58, 11, '#f2a7b8');
    return svg(528, 150, g);
  };
  const shells = () => {
    const fan = (cx, cy, r, c) => {
      const a0 = -Math.PI * .92, a1 = -Math.PI * .08;
      const P = a => `${(cx + r * Math.cos(a)).toFixed(1)} ${(cy + r * Math.sin(a)).toFixed(1)}`;
      let ribs = '';
      for (let i = 1; i < 6; i++) { const a = a0 + (a1 - a0) * i / 6; ribs += `<path d="M${cx} ${cy}L${P(a)}" stroke="#b9a08a" stroke-width="1.3"/>`; }
      return `<path d="M${cx} ${cy}L${P(a0)}A${r} ${r} 0 0 1 ${P(a1)}Z" fill="${c}" stroke="#9a7c64" stroke-width="2"/>${ribs}`;
    };
    return svg(150, 62, fan(34, 58, 30, '#f2c9b4') + fan(78, 56, 28, '#fbe6c2') + fan(122, 58, 30, '#d6e6f2'));
  };
  const starfish = () => {
    let dots = '';
    for (let k = 0; k < 5; k++) {
      const a = -Math.PI / 2 + k * 2 * Math.PI / 5;
      dots += `<circle cx="${(32 + Math.cos(a) * 17).toFixed(1)}" cy="${(33 + Math.sin(a) * 17).toFixed(1)}" r="2.2" fill="#fbd0b8"/>`;
    }
    return svg(64, 64, star(32, 33, 29, 12, '#f08a5d', '#b5532f') + dots);
  };
  const sign = () => svg(120, 110, `
      <ellipse cx="60" cy="107" rx="16" ry="4" fill="#c9b594"/>
      <rect x="54" y="60" width="12" height="46" fill="#9c6b43" stroke="#5e3f27" stroke-width="2"/>
      <rect x="6" y="6" width="108" height="56" rx="6" fill="#d9b07c" stroke="#5e3f27" stroke-width="3"/>
      <rect x="12" y="12" width="96" height="44" rx="3" fill="none" stroke="#b08048" stroke-width="1.5" stroke-dasharray="2 3"/>
      <text x="60" y="50" text-anchor="middle" font-family="Amatic SC" font-weight="700" font-size="44" fill="#3b2a20">Feb 6</text>`);

  PopupBook.filmPage('date', {
    keepArt: false,
    art: beachArt(),
    pops: [
      { x: 16, y: 170, w: 568, h: 190, d: .1, html: waves() },
      { x: 36, y: 318, w: 528, h: 150, d: .35, html: chairsAndPosts() },
      { x: 36, y: 398, w: 150, h: 62, d: .6, html: shells() },
      { x: 204, y: 398, w: 64, h: 64, d: .75, html: starfish() },
      { x: 420, y: 398, w: 120, h: 110, d: .9, html: sign() }
    ]
  });

  /* =====================================================================
     next (LEFT): balloons and a signpost above the kept road
     ===================================================================== */
  const cloud = (x, y, s) => `<g transform="translate(${x} ${y}) scale(${s})">
      <path d="M-40 14Q-48 -6 -26 -6Q-22 -26 2 -22Q16 -40 34 -24Q56 -24 54 -2Q70 2 64 14Z" fill="#fffdf6" stroke="#bcd6e4" stroke-width="2"/></g>`;
  const skyArt = pageSvg(`
      <defs><linearGradient id="pc-nx-sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#cfe6f2"/><stop offset="1" stop-color="#f7efdf"/>
      </linearGradient></defs>
      <rect width="600" height="300" fill="url(#pc-nx-sky)"/>
      ${cloud(92, 60, 1)}${cloud(330, 44, .9)}${cloud(506, 118, .8)}${cloud(120, 176, .7)}${cloud(400, 214, .7)}`);
  const hotAir = (c, dark) => `<svg viewBox="0 0 116 176" width="100%" height="100%" aria-hidden="true">
      <path d="M50 136L46 164M66 136L70 164" stroke="#5a4a42" stroke-width="1.6"/>
      <rect x="44" y="163" width="28" height="11" rx="2" fill="#8a6a4c" stroke="#5a4232" stroke-width="1.5"/>
      <path d="M58 3C104 8 114 62 104 96C96 124 74 138 58 138C42 138 20 124 12 96C2 62 12 8 58 3Z" fill="${c}" stroke="${dark}" stroke-width="2.5"/>
      <path d="M58 3C80 40 80 102 58 138M58 3C36 40 36 102 58 138" fill="none" stroke="${dark}" stroke-width="2" opacity=".55"/>
      <path d="M12 96Q58 110 104 96" fill="none" stroke="#fffaf2" stroke-width="5" opacity=".55"/>
      <ellipse cx="32" cy="46" rx="6" ry="15" fill="#fff" opacity=".35"/>
    </svg>`;
  const signpost = () => svg(170, 200, `
      <rect x="80" y="18" width="10" height="182" fill="#7a5236" stroke="#4a3426" stroke-width="1.5"/>
      <ellipse cx="85" cy="198" rx="22" ry="5" fill="#c9b594"/>
      <path d="M8 34H128L160 56L128 78H8Z" fill="#2f7fc1" stroke="#1d4f82" stroke-width="2"/>
      <text x="64" y="64" text-anchor="middle" font-family="Amatic SC" font-weight="700" font-size="32" fill="#fffaf2">Next chapter</text>
      <path d="M170 96H40L10 118L40 140H170Z" fill="${ORANGE}" stroke="#9a4f1c" stroke-width="2"/>
      <text x="104" y="125" text-anchor="middle" font-family="Amatic SC" font-weight="700" font-size="30" fill="#fffaf2">Forever</text>`);

  PopupBook.filmPage('next', {
    keepArt: true,
    art: skyArt,
    pops: [
      { x: 40, y: 178, w: 116, h: 176, d: .1, html: hotAir(ORANGE, '#b05c24') },
      { x: 210, y: 150, w: 104, h: 170, d: .3, sway: true, html: hotAir(LAV, '#6d62a0') },
      { x: 372, y: 178, w: 116, h: 176, d: .5, html: hotAir(TEAL, '#3b7f6b') },
      { x: 412, y: 300, w: 170, h: 200, d: .7, html: signpost() }
    ]
  });
})();
