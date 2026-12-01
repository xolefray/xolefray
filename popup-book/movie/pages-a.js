// film pages a: written by its page builder
// Four film pages (PopupBook.filmPage): title (right, keeps the balloons + bunting), walmart (left, inside the store),
// lunch (right, rest of the break room), adventures (left, her parents' house at night).
(() => {
  const FULL = 'position:absolute;inset:0;width:100%;height:100%';
  const flat = inner => `<svg viewBox="0 0 600 408" style="${FULL}" aria-hidden="true">${inner}</svg>`;
  const svgOf = (w, h, inner) => `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">${inner}</svg>`;
  const heartPath = c => `<path d="M32 56 C4 36 2 20 12 12 C22 4 30 12 32 18 C34 12 42 4 52 12 C62 20 60 36 32 56Z" fill="${c}" stroke="#8a2e28" stroke-width="2" stroke-linejoin="round"/>
     <ellipse cx="20" cy="22" rx="5" ry="3" fill="#fff" opacity=".45" transform="rotate(-30 20 22)"/>`;
  const paperHeart = c => svgOf(64, 60, heartPath(c));

  /* ======================================================================
     1. TITLE  (right page: keeps the balloons, bunting and heart; pop-up sign in the middle)
     ====================================================================== */
  const TITLE_SIGN = svgOf(420, 170, `
    <rect x="58" y="152" width="28" height="16" rx="4" fill="#7a5236"/>
    <rect x="334" y="152" width="28" height="16" rx="4" fill="#7a5236"/>
    <rect x="6" y="4" width="408" height="118" rx="20" fill="#e8823a" stroke="#8a4a20" stroke-width="2.5"/>
    <rect x="18" y="16" width="384" height="94" rx="12" fill="#fff8e8" stroke="#c4602a" stroke-width="2"/>
    <rect x="30" y="24" width="360" height="78" rx="8" fill="none" stroke="#e8823a" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"/>
    <text x="210" y="84" text-anchor="middle" font-family="Amatic SC, cursive" font-weight="700" font-size="84" fill="#3b2a20">Our Love Story</text>
    <path d="M24 106 H396 L384 124 L396 142 H24 L36 124 Z" fill="#d9534a" stroke="#8a2e28" stroke-width="2" stroke-linejoin="round"/>
    <text x="210" y="134" text-anchor="middle" font-family="Caveat, cursive" font-weight="600" font-size="32" fill="#fff8e8">Brian &amp; Marlin</text>`);

  const TITLE_FILM_ART = flat(`
    <ellipse cx="900" cy="336" rx="230" ry="13" fill="#8a7bb5" opacity=".2"/>`);

  const TITLE = {
    keepArt: true,
    art: TITLE_FILM_ART,
    pops: [
      { x: 690, y: 330, w: 420, h: 170, d: 0.3, stand: 84, html: TITLE_SIGN },
      { type: 'float', x: 1112, y: 214, w: 46, h: 42, lift: 70, d: 1.0, html: paperHeart('#f2a7b8') },
      { type: 'float', x: 626, y: 200, w: 40, h: 37, lift: 60, d: 0.95, html: paperHeart('#e8823a') }
    ]
  };

  /* ======================================================================
     2. WALMART  (left page: inside the store, shelves, end-cap, basket, mop)
     ====================================================================== */
  const WM_COLS = ['#e8823a', '#2f7fc1', '#d9534a', '#5fb39b', '#e9b44c', '#9a8fc0', '#f2a7b8', '#ffffff', '#7cae5a'];
  const shelfUnit = seed => {
    const tiers = [54, 110, 166, 222];                       // y of each plank top
    let s = `<rect x="1" y="1" width="238" height="228" fill="#e4ecf2" stroke="#5e6f7d" stroke-width="2.5"/>
      <rect x="1" y="1" width="238" height="10" fill="#b8c8d4" stroke="#5e6f7d" stroke-width="2"/>`;
    tiers.forEach((top, t) => {
      s += `<rect x="6" y="${top}" width="228" height="7" fill="#8a9aa8" stroke="#5e6f7d" stroke-width="1.5"/>`;
      let x = 12, i = 0;
      while (x < 214) {
        const k = (seed * 7 + t * 5 + i * 3) % 9, col = WM_COLS[k];
        if (k % 3 === 0) {                                    // can
          const cw = 18, hh = 30 + (k % 2) * 8;
          if (x + cw > 226) break;
          s += `<rect x="${x}" y="${top - hh}" width="${cw}" height="${hh}" rx="4" fill="${col}" stroke="#4a5a68" stroke-width="1.2"/>
            <ellipse cx="${x + cw / 2}" cy="${top - hh}" rx="${cw / 2}" ry="3" fill="#ffffff" opacity=".7"/>`;
          x += cw + 3;
        } else {                                              // box
          const bw = 22 + (k % 4) * 4, hh = 34 + (k % 4) * 4;
          if (x + bw > 226) break;
          s += `<rect x="${x}" y="${top - hh}" width="${bw}" height="${hh}" fill="${col}" stroke="#4a5a68" stroke-width="1.2"/>
            <rect x="${x + 3}" y="${top - hh + 5}" width="${bw - 6}" height="5" fill="#ffffff" opacity=".55"/>`;
          x += bw + 3;
        }
        i++;
      }
    });
    return svgOf(240, 230, s);
  };

  const aisleSign = svgOf(150, 64, `
    <path d="M42 0 V12 M108 0 V12" stroke="#6b6b6b" stroke-width="2"/>
    <rect x="6" y="12" width="138" height="48" rx="8" fill="#e9b44c" stroke="#8a6212" stroke-width="2.5"/>
    <rect x="12" y="17" width="126" height="38" rx="5" fill="none" stroke="#fff3c4" stroke-width="1.5"/>
    <text x="75" y="49" text-anchor="middle" font-family="Amatic SC, cursive" font-weight="700" font-size="40" fill="#3b2a20">Aisle 7</text>`);

  const endCap = svgOf(150, 130, `
    <rect x="4" y="54" width="142" height="76" fill="#cfd8df" stroke="#5e6f7d" stroke-width="2"/>
    <rect x="0" y="44" width="150" height="10" fill="#e6ebef" stroke="#5e6f7d" stroke-width="2"/>
    <rect x="10" y="22" width="30" height="22" fill="#2f7fc1" stroke="#17466f" stroke-width="1.2"/>
    <rect x="44" y="12" width="26" height="32" fill="#e9b44c" stroke="#8a6212" stroke-width="1.2"/>
    <rect x="74" y="24" width="30" height="20" fill="#d9534a" stroke="#8a2e28" stroke-width="1.2"/>
    <rect x="108" y="14" width="26" height="30" fill="#5fb39b" stroke="#3d7f6b" stroke-width="1.2"/>
    <rect x="40" y="66" width="70" height="40" rx="6" fill="#d9534a" stroke="#8a2e28" stroke-width="2"/>
    <text x="75" y="97" text-anchor="middle" font-family="Amatic SC, cursive" font-weight="700" font-size="34" fill="#fff8e8">SALE</text>`);

  const basket = svgOf(110, 84, `
    <path d="M20 40 Q20 4 55 4 Q90 4 90 40" fill="none" stroke="#6b6b6b" stroke-width="5" stroke-linecap="round"/>
    <rect x="8" y="34" width="94" height="10" rx="3" fill="#b93d36" stroke="#8a2e28" stroke-width="1.5"/>
    <path d="M10 44 H100 L90 82 H20 Z" fill="#d9534a" stroke="#8a2e28" stroke-width="2" stroke-linejoin="round"/>
    <path d="M26 50 L32 78 M42 48 L46 80 M58 48 L60 80 M74 48 L72 80 M88 50 L84 78" stroke="#ffffff" stroke-width="1.6" opacity=".6"/>
    <rect x="22" y="36" width="20" height="14" fill="#e9b44c" stroke="#8a6212" stroke-width="1.2"/>
    <rect x="66" y="36" width="20" height="14" fill="#2f7fc1" stroke="#17466f" stroke-width="1.2"/>`);

  const mop = svgOf(140, 110, `
    <path d="M62 60 L96 4" stroke="#b08a5a" stroke-width="4" stroke-linecap="round"/>
    <path d="M86 4 Q96 -2 104 6 L100 14 L84 14 Z" fill="#ded6c4" stroke="#8e8a82" stroke-width="1.5"/>
    <path d="M24 56 H100 L94 104 H30 Z" fill="#2f7fc1" stroke="#17466f" stroke-width="2" stroke-linejoin="round"/>
    <rect x="18" y="50" width="88" height="12" rx="4" fill="#9aa3ad" stroke="#5e6f7d" stroke-width="2"/>
    <rect x="34" y="70" width="48" height="4" fill="#ffffff" opacity=".4"/>
    <path d="M106 106 L118 40 L130 106 Z" fill="#f4c430" stroke="#8a6212" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M112 70 H124 M110 86 H126" stroke="#ffffff" stroke-width="5"/>
    <rect x="100" y="104" width="36" height="6" rx="2" fill="#2b2b2b"/>`);

  const WALMART_ART = (() => {
    let tiles = '';
    [[302, 338], [338, 374], [374, 408]].forEach(([y0, y1], r) => {
      for (let c = 0; c < 10; c++) {
        tiles += `<rect x="${c * 60}" y="${y0}" width="60" height="${y1 - y0}" fill="${(r + c) % 2 ? '#cfd4d8' : '#eceeef'}"/>`;
      }
    });
    return flat(`
      <defs><linearGradient id="pf-wm-wall" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#dfe9f0"/><stop offset="1" stop-color="#c3d3de"/></linearGradient></defs>
      <rect width="600" height="408" fill="url(#pf-wm-wall)"/>
      <rect width="600" height="16" fill="#aab9c5"/>
      ${[60, 200, 340, 480].map(x => `<rect x="${x}" y="5" width="46" height="6" rx="2" fill="#ffffff"/>`).join('')}
      <rect y="296" width="600" height="6" fill="#9fb0bd"/>
      ${tiles}`);
  })();

  const WALMART = {
    art: WALMART_ART,
    keepArt: false,
    pops: [
      { x: 16, y: 150, w: 240, h: 230, d: 0.1, html: shelfUnit(1) },
      { x: 344, y: 150, w: 240, h: 230, d: 0.25, html: shelfUnit(4) },
      { type: 'float', x: 262, y: 178, w: 150, h: 64, lift: 24, d: 0.9, html: aisleSign },
      { x: 250, y: 304, w: 150, h: 130, d: 0.5, html: endCap },
      { x: 40, y: 400, w: 110, h: 84, d: 0.7, html: basket },
      { x: 436, y: 400, w: 140, h: 110, d: 0.85, html: mop }
    ]
  };

  /* ======================================================================
     3. LUNCH  (right page: rest of the break room; same floor and wall as the left page)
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
  const LUNCH_RIGHT = flat(`
      <rect width="600" height="300" fill="#e4f0e8"/>
      <rect y="236" width="600" height="20" fill="#c9e0d2"/>
      <rect y="296" width="600" height="8" fill="#b9a28a"/>
      ${floor}
      <rect x="0" y="304" width="600" height="3" fill="#00000010"/>`);

  const vending = svgOf(124, 206, `
    <rect x="2" y="2" width="120" height="202" rx="8" fill="#2f7fc1" stroke="#1d4f7e" stroke-width="3"/>
    <rect x="8" y="8" width="108" height="10" rx="3" fill="#5fb39b"/>
    <rect x="14" y="22" width="92" height="142" rx="5" fill="#cfe9f8" stroke="#17466f" stroke-width="2.5"/>
    ${[0, 1, 2, 3].map(r => [0, 1, 2].map(c => {
      const col = ['#e9b44c', '#d9534a', '#5fb39b', '#f2a7b8', '#e8823a', '#ffffff', '#9a8fc0', '#7cae5a', '#2f7fc1', '#e9b44c', '#d9534a', '#ffffff'][r * 3 + c];
      return `<rect x="${20 + c * 29}" y="${30 + r * 33}" width="24" height="27" rx="3" fill="${col}" stroke="#4a5a68" stroke-width="1"/>`;
    }).join('')).join('')}
    <rect x="110" y="30" width="8" height="78" rx="3" fill="#17466f"/>
    <rect x="111" y="40" width="6" height="6" fill="#e9b44c"/>
    <rect x="111" y="54" width="6" height="6" fill="#7cae5a"/>
    <rect x="18" y="172" width="88" height="26" rx="3" fill="#0f3450"/>
    <rect x="30" y="180" width="64" height="8" rx="2" fill="#2b4b5a"/>`);

  const fridge = svgOf(118, 200, `
    <rect x="2" y="2" width="114" height="196" rx="10" fill="#f4f1e8" stroke="#8e8a82" stroke-width="2.5"/>
    <line x1="2" y1="62" x2="116" y2="62" stroke="#8e8a82" stroke-width="2.5"/>
    <rect x="96" y="18" width="6" height="30" rx="3" fill="#9aa3ad"/>
    <rect x="96" y="80" width="6" height="90" rx="3" fill="#9aa3ad"/>
    <rect x="14" y="8" width="20" height="4" rx="2" fill="#dcd8ce"/>
    <circle cx="26" cy="94" r="4" fill="#d9534a" stroke="#8a2e28" stroke-width="1"/>`);

  const counter = svgOf(270, 130, `
    <rect x="16" y="8" width="136" height="54" rx="4" fill="#e4e8ec" stroke="#5e6f7d" stroke-width="2.5"/>
    <rect x="28" y="16" width="92" height="38" rx="3" fill="#2a3038" stroke="#17202a" stroke-width="2"/>
    <rect x="30" y="18" width="88" height="34" rx="2" fill="#3e4a58"/>
    <rect x="124" y="16" width="20" height="38" rx="2" fill="#c9d0d8" stroke="#5e6f7d" stroke-width="1"/>
    <rect x="128" y="22" width="12" height="6" fill="#9aa3ad"/><rect x="128" y="34" width="12" height="6" fill="#9aa3ad"/><rect x="128" y="46" width="12" height="6" fill="#9aa3ad"/>
    <rect x="0" y="62" width="270" height="12" rx="4" fill="#e9d2b0" stroke="#7a5236" stroke-width="2"/>
    <rect x="6" y="74" width="258" height="56" fill="#c9a27a" stroke="#7a5236" stroke-width="2.5"/>
    <path d="M96 74 V130 M180 74 V130" stroke="#7a5236" stroke-width="2"/>
    <rect x="86" y="96" width="4" height="14" rx="2" fill="#5e4028"/><rect x="180" y="96" width="4" height="14" rx="2" fill="#5e4028"/>
    <path d="M200 24 L222 24 L226 56 L196 56 Z" fill="#ffffff" stroke="#8e8a82" stroke-width="1.5"/>
    <path d="M200 24 H222 L224 20 H198 Z" fill="#2f2f2f"/>
    <path d="M198 40 L224 40 L220 56 L202 56 Z" fill="#5a3a22" opacity=".85"/>
    <path d="M226 34 Q236 38 226 50" fill="none" stroke="#8e8a82" stroke-width="2.5"/>
    <rect x="186" y="58" width="60" height="5" rx="2" fill="#9aa3ad"/>`);

  const trash = svgOf(74, 104, `
    <path d="M8 30 L66 30 L60 100 L14 100 Z" fill="#8e8a82" stroke="#5e5a54" stroke-width="2.5" stroke-linejoin="round"/>
    <path d="M22 34 L24 96 M38 34 V96 M52 34 L50 96" stroke="#6e6a64" stroke-width="2"/>
    <path d="M22 22 L28 4 L36 16 L44 2 L50 20 Z" fill="#ffffff" stroke="#b8b2a6" stroke-width="1.5"/>
    <rect x="4" y="20" width="66" height="10" rx="3" fill="#aaa59c" stroke="#5e5a54" stroke-width="2"/>`);

  const plant = svgOf(70, 100, `
    <ellipse cx="26" cy="40" rx="12" ry="22" transform="rotate(-24 26 40)" fill="#5fb39b"/>
    <ellipse cx="44" cy="36" rx="12" ry="24" transform="rotate(20 44 36)" fill="#7cae5a"/>
    <ellipse cx="35" cy="22" rx="10" ry="18" fill="#3d8a6b"/>
    <path d="M35 62 V40" stroke="#3d7f6b" stroke-width="2"/>
    <path d="M14 60 H56 L50 98 H20 Z" fill="#d9734a" stroke="#7a3a1e" stroke-width="2" stroke-linejoin="round"/>
    <rect x="12" y="56" width="46" height="8" rx="3" fill="#e4894f" stroke="#7a3a1e" stroke-width="1.5"/>`);

  const windowLunch = svgOf(170, 150, `
    <defs><linearGradient id="pf-lw-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#bfe2f3"/><stop offset="1" stop-color="#fff8e8"/></linearGradient></defs>
    <rect x="2" y="2" width="166" height="136" fill="#d9c09a" stroke="#7a5a3a" stroke-width="3"/>
    <rect x="12" y="12" width="146" height="116" fill="url(#pf-lw-sky)"/>
    <g fill="#ffffff" opacity=".9"><ellipse cx="46" cy="40" rx="16" ry="6"/><ellipse cx="58" cy="36" rx="10" ry="6"/><ellipse cx="128" cy="30" rx="12" ry="5"/></g>
    <path d="M85 12 V128 M12 70 H158" stroke="#7a5a3a" stroke-width="5"/>
    <rect x="0" y="138" width="170" height="12" rx="3" fill="#e8d6b8" stroke="#7a5a3a" stroke-width="2"/>
    <path d="M120 138 L128 118 H152 L160 138 Z" fill="#c4683c" stroke="#7a3a1e" stroke-width="2" stroke-linejoin="round"/>
    <ellipse cx="128" cy="102" rx="9" ry="16" transform="rotate(-24 128 102)" fill="#5fb39b"/>
    <ellipse cx="144" cy="96" rx="9" ry="17" transform="rotate(18 144 96)" fill="#7cae5a"/>
    <ellipse cx="136" cy="84" rx="7" ry="14" fill="#3d8a6b"/>`);

  const LUNCH = {
    art: LUNCH_RIGHT,
    keepArt: false,
    pops: [
      { x: 630, y: 170, w: 124, h: 206, d: 0.1, html: vending },
      { x: 772, y: 170, w: 118, h: 200, d: 0.25, html: fridge + `<div class="note pink" style="left:14px;top:86px;--rot:-6deg;font-size:28px;width:92px">lunch?</div>` },
      { x: 930, y: 156, w: 170, h: 150, d: 0.35, html: windowLunch },
      { x: 880, y: 306, w: 270, h: 130, d: 0.5, html: counter },
      { x: 1100, y: 400, w: 74, h: 104, d: 0.7, html: trash },
      { x: 640, y: 402, w: 70, h: 100, d: 0.85, html: plant }
    ]
  };

  /* ======================================================================
     4. ADVENTURES  (left page: her parents' house at night, strict parents)
     ====================================================================== */
  const STARS = [[30, 24], [92, 60], [160, 22], [220, 80], [292, 30], [340, 92], [14, 116], [250, 124], [360, 16], [186, 40], [60, 142], [324, 150]];
  const ADV_LEFT = flat(`
    <defs><linearGradient id="pf-ad-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#1f2750"/><stop offset=".65" stop-color="#4b3f7a"/><stop offset="1" stop-color="#8a6aa0"/></linearGradient>
      <linearGradient id="pf-ad-lawn" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2f6f5a"/><stop offset="1" stop-color="#1d4a3c"/></linearGradient></defs>
    <rect width="600" height="408" fill="url(#pf-ad-sky)"/>
    <g fill="#ffffff">${STARS.map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="${i % 3 ? 1.4 : 1.9}"/>`).join('')}</g>
    <path d="M0 178 Q150 160 300 176 T600 172 L600 200 L0 200 Z" fill="#2b5c4b"/>
    <path d="M0 262 Q150 246 300 262 T600 256 L600 408 L0 408 Z" fill="url(#pf-ad-lawn)"/>
    <path d="M0 264 Q150 248 300 264 T600 258" fill="none" stroke="#3f8a6b" stroke-width="3"/>
    <path d="M230 408 L268 408 L254 178 L244 178 Z" fill="#6b6480" opacity=".85"/>`);

  const house = svgOf(280, 240, `
    <defs><linearGradient id="pf-warm" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffe9a8"/><stop offset="1" stop-color="#f2b860"/></linearGradient></defs>
    <rect x="200" y="38" width="22" height="42" fill="#6b5a7a" stroke="#2a2140" stroke-width="2"/>
    <path d="M-2 100 L140 22 L282 100 Z" fill="#4b3a6a" stroke="#2a2140" stroke-width="2.5" stroke-linejoin="round"/>
    <path d="M140 22 L282 100 L140 100 Z" fill="#3a2d56" opacity=".6"/>
    <rect x="6" y="98" width="268" height="142" fill="#e9dcc8" stroke="#7a6a5a" stroke-width="2.5"/>
    <rect x="6" y="98" width="268" height="6" fill="#ffffff" opacity=".25"/>
    <rect x="36" y="116" width="56" height="46" fill="#2a2140" stroke="#7a6a5a" stroke-width="2.5"/>
    <path d="M36 139 H92 M64 116 V162" stroke="#7a6a5a" stroke-width="2"/>
    <rect x="184" y="116" width="60" height="46" fill="url(#pf-warm)" stroke="#7a5236" stroke-width="2.5"/>
    <path d="M214 116 V162 M184 139 H244" stroke="#7a5236" stroke-width="2.5"/>
    <rect x="36" y="180" width="68" height="46" fill="url(#pf-warm)" stroke="#7a5236" stroke-width="2.5"/>
    <path d="M70 180 V226" stroke="#7a5236" stroke-width="2.5"/>
    <circle cx="54" cy="194" r="8.5" fill="#2a2140"/>
    <path d="M40 224 Q40 200 54 200 Q68 200 68 224 Z" fill="#2a2140"/>
    <circle cx="86" cy="192" r="8.5" fill="#2a2140"/>
    <path d="M72 224 Q72 198 86 198 Q100 198 100 224 Z" fill="#2a2140"/>
    <rect x="118" y="166" width="44" height="74" rx="4" fill="#5a3a2a" stroke="#2a1a12" stroke-width="2"/>
    <circle cx="154" cy="206" r="3" fill="#e9b44c"/>
    <rect x="110" y="152" width="60" height="7" rx="2" fill="#4b3a6a" stroke="#2a2140" stroke-width="1.5"/>
    <circle cx="140" cy="146" r="14" fill="#ffe9a8" opacity=".25"/>
    <circle cx="140" cy="146" r="4.5" fill="#ffe9a8"/>
    <rect x="0" y="236" width="280" height="4" fill="#5e4e6e"/>`);

  const moonCard = svgOf(170, 110, `
    <defs><mask id="pf-moon-m"><rect width="170" height="110" fill="#fff"/><circle cx="108" cy="44" r="28" fill="#000"/></mask></defs>
    <rect x="2" y="2" width="166" height="106" rx="16" fill="#2e2760" stroke="#1b1638" stroke-width="2.5"/>
    <circle cx="86" cy="54" r="34" fill="#fff3c4" mask="url(#pf-moon-m)"/>
    ${[[24, 22], [146, 24], [140, 84], [30, 84]].map(([x, y]) => `<path d="M${x} ${y - 6} L${x + 2} ${y - 2} L${x + 6} ${y} L${x + 2} ${y + 2} L${x} ${y + 6} L${x - 2} ${y + 2} L${x - 6} ${y} L${x - 2} ${y - 2} Z" fill="#fff8e8"/>`).join('')}
    <circle cx="58" cy="60" r="2" fill="#fff8e8"/><circle cx="124" cy="56" r="1.6" fill="#fff8e8"/>`);

  const frontTree = svgOf(124, 200, `
    <rect x="56" y="120" width="12" height="80" fill="#4a3426"/>
    <circle cx="62" cy="70" r="54" fill="#245a48"/>
    <circle cx="30" cy="96" r="34" fill="#2f6f5a"/>
    <circle cx="94" cy="96" r="34" fill="#2f6f5a"/>
    <circle cx="62" cy="48" r="28" fill="#2f6f5a"/>
    <circle cx="48" cy="40" r="6" fill="#5fb39b" opacity=".18"/>`);

  const mailbox = svgOf(60, 84, `
    <rect x="26" y="42" width="8" height="42" fill="#7a5236"/>
    <path d="M6 44 V26 Q6 14 18 14 H40 Q52 14 52 26 V44 Z" fill="#c9d4de" stroke="#5e6f7d" stroke-width="2" stroke-linejoin="round"/>
    <rect x="52" y="14" width="3" height="30" fill="#5e6f7d"/>
    <rect x="52" y="14" width="8" height="10" rx="2" fill="#d9534a" stroke="#8a2e28" stroke-width="1"/>
    <rect x="8" y="40" width="44" height="4" fill="#9aa3ad"/>`);

  const fence = (() => {
    let pk = '';
    const n = 14, step = (336 - 14) / (n - 1);
    for (let i = 0; i < n; i++) {
      const x = i * step;
      pk += `<path d="M${x.toFixed(1)} 72 V26 L${(x + 7).toFixed(1)} 12 L${(x + 14).toFixed(1)} 26 V72 Z" fill="#efeaf6" stroke="#8e8aa0" stroke-width="1.5" stroke-linejoin="round"/>`;
    }
    return svgOf(336, 76, `
      <rect x="0" y="24" width="336" height="7" fill="#e9e3f0" stroke="#8e8aa0" stroke-width="1.5"/>
      <rect x="0" y="50" width="336" height="7" fill="#e9e3f0" stroke="#8e8aa0" stroke-width="1.5"/>
      ${pk}`);
  })();

  const streetLamp = svgOf(96, 176, `
    <defs><radialGradient id="pf-glow"><stop offset="0" stop-color="#ffe9a8" stop-opacity="1"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient></defs>
    <circle class="fp-glow" cx="48" cy="28" r="44" fill="url(#pf-glow)"/>
    <rect x="45" y="30" width="6" height="140" fill="#2a2140"/>
    <rect x="36" y="166" width="24" height="10" rx="2" fill="#2a2140"/>
    <path d="M32 18 L48 6 L64 18 Z" fill="#2a2140"/>
    <rect x="36" y="18" width="24" height="16" rx="3" fill="#fff3c4" stroke="#2a2140" stroke-width="2"/>`);

  const ADVENTURES = {
    art: ADV_LEFT,
    keepArt: false,
    pops: [
      { x: 404, y: 132, w: 170, h: 110, d: 0.05, html: moonCard },
      { x: 96, y: 176, w: 280, h: 240, d: 0.2, html: house },
      { x: 16, y: 300, w: 124, h: 200, d: 0.45, html: frontTree },
      { x: 168, y: 330, w: 60, h: 84, d: 0.6, html: mailbox },
      { x: 246, y: 402, w: 336, h: 76, d: 0.8, html: fence },
      { x: 24, y: 402, w: 96, h: 176, d: 0.95, html: streetLamp }
    ]
  };

  PopupBook.filmPage('title', TITLE);
  PopupBook.filmPage('walmart', WALMART);
  PopupBook.filmPage('lunch', LUNCH);
  PopupBook.filmPage('adventures', ADVENTURES);
})();
