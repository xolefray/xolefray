// film pages b: written by its page builder
(function () {
  const OL = 'stroke="#4a3024" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"';
  const HEART = 'M0 -22 C-8 -36 -42 -30 -42 -6 C-42 14 -14 30 0 42 C14 30 42 14 42 -6 C42 -30 8 -36 0 -22 Z';

  // svg that fills its box; viewBox in design px so 1 unit = 1 px
  const sv = (w, h, inner) =>
    `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="xMidYMid meet" style="display:block;width:100%;height:100%;overflow:visible">${inner}</svg>`;

  // full page-local art (600 x 408)
  const page = inner =>
    `<svg viewBox="0 0 600 408" style="position:absolute;inset:0;width:100%;height:100%">${inner}</svg>`;

  const heart = (cx, cy, s, fill, stroke = '#8f2420', sw = 2.5) =>
    `<path d="${HEART}" transform="translate(${cx} ${cy}) scale(${s})" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>`;

  /* ================= page 1: movies (LEFT) lobby ================= */
  const lobbyArt = page(`
    <defs>
      <linearGradient id="fp-mv-wall" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#f3d3a3"/><stop offset="1" stop-color="#e0ab70"/>
      </linearGradient>
      <pattern id="fp-mv-gold" width="40" height="40" patternUnits="userSpaceOnUse">
        <path d="M20 3 L37 20 L20 37 L3 20 Z" fill="none" stroke="#e9b44c" stroke-width="2" opacity=".7"/>
        <circle cx="20" cy="20" r="3" fill="#f2c86a" opacity=".8"/>
      </pattern>
    </defs>
    <rect x="0" y="0" width="600" height="252" fill="url(#fp-mv-wall)"/>
    <path d="M0 60 H600 M0 150 H600" stroke="#d9986a" stroke-width="2" opacity=".35"/>
    <rect x="0" y="236" width="600" height="16" fill="#8a4a2a"/>
    <rect x="0" y="252" width="600" height="156" fill="#7d1a22"/>
    <rect x="0" y="252" width="600" height="156" fill="url(#fp-mv-gold)"/>
    <path d="M0 252 H600" stroke="#e9b44c" stroke-width="4"/>
  `);

  const bulbs = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map(i => {
    const x = 16 + i * 24;
    return `<circle cx="${x}" cy="20" r="8" fill="#ffe27a" opacity=".35"/><circle cx="${x}" cy="20" r="3.6" fill="#fff6c2"/>
            <circle cx="${x}" cy="98" r="8" fill="#ffe27a" opacity=".35"/><circle cx="${x}" cy="98" r="3.6" fill="#fff6c2"/>`;
  }).join('');

  const marquee = sv(300, 130,
    `<rect x="22" y="112" width="10" height="18" fill="#5a3a2a" ${OL}/>
     <rect x="268" y="112" width="10" height="18" fill="#5a3a2a" ${OL}/>
     <rect x="4" y="8" width="292" height="104" rx="10" fill="#3b2a20" ${OL}/>
     ${bulbs}
     <rect x="20" y="30" width="260" height="58" rx="4" fill="#c8323a" stroke="#6b1a20" stroke-width="2"/>
     <text class="fp-sign" x="150" y="73" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="42" fill="#fff6e0">NOW SHOWING</text>`);

  const bigHeart = sv(130, 130,
    `${heart(65, 66, 1.4, '#d9534a', '#8f2420', 3)}
     <path d="M-30 -10 C-30 -26 -14 -30 -6 -22" transform="translate(65 66) scale(1.4)" stroke="#fff" stroke-width="3" fill="none" opacity=".55" stroke-linecap="round"/>`);

  const booth = sv(186, 176,
    `<rect x="44" y="8" width="98" height="26" rx="4" fill="#2f7fc1" ${OL}/>
     <text x="93" y="28" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="26" fill="#fff6e0">TICKETS</text>
     ${[0, 1, 2, 3, 4, 5, 6, 7].map(i => `<rect x="${6 + i * 22}" y="36" width="22" height="18" fill="${i % 2 ? '#fff8ea' : '#d9534a'}"/>`).join('')}
     ${[0, 1, 2, 3, 4, 5, 6, 7].map(i => `<circle cx="${17 + i * 22}" cy="54" r="11" fill="${i % 2 ? '#fff8ea' : '#d9534a'}" stroke="#4a3024" stroke-width="2"/>`).join('')}
     <rect x="14" y="70" width="158" height="100" fill="#6b3f2a" ${OL}/>
     <rect x="40" y="92" width="106" height="52" rx="4" fill="#ffe9a8" ${OL}/>
     <path d="M93 92 V144 M40 118 H146" stroke="#4a3024" stroke-width="3"/>
     <rect x="30" y="150" width="126" height="10" rx="3" fill="#d9a26b" ${OL}/>
     <rect x="92" y="132" width="34" height="18" fill="#d9534a" stroke="#6b1a20" stroke-width="1.5"/>
     <rect x="6" y="166" width="174" height="8" rx="3" fill="#3b2a20"/>`);

  const popcornMachine = sv(126, 150,
    `<clipPath id="fp-pc-clip"><rect x="12" y="66" width="102" height="72" rx="6"/></clipPath>
     <circle cx="22" cy="142" r="7" fill="#3b2a20"/><circle cx="104" cy="142" r="7" fill="#3b2a20"/>
     <rect x="6" y="12" width="114" height="12" rx="4" fill="#d9534a" ${OL}/>
     <path d="M18 66 V32 Q63 6 108 32 V66 Z" fill="#fffaf0" opacity=".4"/>
     <circle cx="34" cy="46" r="9" fill="#fffaf0" ${OL} stroke-width="2"/><circle cx="52" cy="38" r="10" fill="#fffaf0" ${OL} stroke-width="2"/>
     <circle cx="70" cy="40" r="10" fill="#fffaf0" ${OL} stroke-width="2"/><circle cx="88" cy="48" r="9" fill="#fffaf0" ${OL} stroke-width="2"/>
     <circle cx="60" cy="54" r="8" fill="#fffaf0" ${OL} stroke-width="2"/>
     <path d="M18 66 V32 Q63 6 108 32 V66 Z" fill="#cfe9f5" opacity=".25" ${OL} stroke-width="2"/>
     <rect x="12" y="66" width="102" height="72" rx="6" fill="#fff8ea"/>
     <g clip-path="url(#fp-pc-clip)">${[0, 1, 2, 3, 4].map(i => `<rect x="${12 + i * 42}" y="66" width="21" height="72" fill="#d9534a"/>`).join('')}</g>
     <rect x="12" y="66" width="102" height="72" rx="6" fill="none" ${OL}/>
     <rect x="22" y="94" width="82" height="28" rx="4" fill="#fff8ea" ${OL} stroke-width="2"/>
     <text x="63" y="115" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="24" fill="#c8323a">POPCORN</text>`);

  const velvetRope = (() => {
    const post = x => `<rect x="${x - 12}" y="84" width="24" height="10" rx="4" fill="#c99332" ${OL}/>
      <rect x="${x - 4}" y="36" width="8" height="50" fill="#e9b44c" ${OL}/>
      <circle cx="${x}" cy="32" r="8" fill="#f2c86a" ${OL}/>`;
    return sv(262, 96,
      `<path d="M14 32 Q131 84 248 32" fill="none" stroke="#7a1420" stroke-width="9" stroke-linecap="round"/>
       <path d="M14 30 Q131 80 248 30" fill="none" stroke="#c8323a" stroke-width="3" stroke-linecap="round"/>
       ${post(14)}${post(248)}`);
  })();

  const sodaCup = sv(54, 80,
    `<rect x="34" y="0" width="6" height="14" rx="2" fill="#2f7fc1" ${OL} stroke-width="2"/>
     <path d="M8 14 L46 14 L41 78 L13 78 Z" fill="#fff8e8" ${OL}/>
     <path d="M10 30 H44 L42.6 46 H11.4 Z" fill="#d9534a"/>
     <path d="M12 58 H42 L41.2 66 H12.8 Z" fill="#2f7fc1"/>
     <rect x="3" y="8" width="48" height="8" rx="3" fill="#d9534a" ${OL} stroke-width="2"/>`);

  const movies = {
    id: 'movies',
    keepArt: false,
    art: lobbyArt,
    pops: [
      { x: 120, y: 140, w: 300, h: 130, d: .05, html: marquee },
      { x: 440, y: 150, w: 130, h: 130, d: .2, sway: true, html: bigHeart },
      { x: 22, y: 300, w: 186, h: 176, d: .3, html: booth },
      { x: 240, y: 300, w: 126, h: 150, d: .45, html: popcornMachine },
      { x: 80, y: 392, w: 262, h: 96, d: .6, html: velvetRope },
      { x: 20, y: 400, w: 54, h: 80, d: .75, html: sodaCup }
    ]
  };

  /* ================= page 2: fate (RIGHT) classroom ================= */
  const classArt = page(`
    <rect x="0" y="0" width="600" height="262" fill="#d9ead6"/>
    <rect x="0" y="0" width="600" height="14" fill="#c4dcc0"/>
    <rect x="0" y="252" width="600" height="10" fill="#b3cbae"/>
    <rect x="0" y="262" width="600" height="146" fill="#c48a57"/>
    <path d="M0 262 H600" stroke="#8f5d36" stroke-width="3"/>
    ${[292, 322, 352, 382].map(y => `<path d="M0 ${y} H600" stroke="#a8703f" stroke-width="2" opacity=".6"/>`).join('')}
    ${[0, 1, 2, 3].map(r => [90, 240, 390, 540].map((x, i) => `<path d="M${x + (r % 2 ? 60 : 0)} ${292 + r * 30} V${322 + r * 30}" stroke="#a8703f" stroke-width="2" opacity=".5"/>`).join('')).join('')}
  `);

  const chalkboard = sv(340, 200,
    `<rect x="4" y="4" width="332" height="192" rx="8" fill="#b8864b" ${OL}/>
     <rect x="16" y="16" width="308" height="168" rx="4" fill="#2f5a46" stroke="#6b4a2a" stroke-width="3"/>
     <rect x="40" y="120" width="90" height="34" fill="#fff" opacity=".05"/>
     <rect x="220" y="44" width="70" height="26" fill="#fff" opacity=".05"/>
     <text x="170" y="76" text-anchor="middle" font-family="Caveat,cursive" font-weight="700" font-size="50" fill="#f4f7f0">Welcome!</text>
     ${heart(170, 128, .85, 'none', '#ffb6c8', 3)}`);

  const clock = (() => {
    const ticks = Array.from({ length: 12 }, (_, k) => {
      const a = k * Math.PI / 6;
      return `<path d="M${(55 + 36 * Math.sin(a)).toFixed(1)} ${(55 - 36 * Math.cos(a)).toFixed(1)} L${(55 + 42 * Math.sin(a)).toFixed(1)} ${(55 - 42 * Math.cos(a)).toFixed(1)}" stroke="#3b2a20" stroke-width="${k % 3 ? 2 : 4}" stroke-linecap="round"/>`;
    }).join('');
    return sv(110, 110,
      `<circle cx="55" cy="55" r="50" fill="#fffdf6" stroke="#4a3024" stroke-width="4"/>
       <circle cx="55" cy="55" r="44" fill="none" stroke="#d9534a" stroke-width="2.5"/>
       ${ticks}
       <path d="M55 55 L37 42" stroke="#3b2a20" stroke-width="6" stroke-linecap="round"/>
       <path d="M55 55 L86 37" stroke="#3b2a20" stroke-width="4" stroke-linecap="round"/>
       <circle cx="55" cy="55" r="4.5" fill="#d9534a"/>`);
  })();

  const desk = x => `
    <rect x="${x + 14}" y="82" width="10" height="72" fill="#6b7785" ${OL} stroke-width="2"/>
    <rect x="${x + 196}" y="82" width="10" height="72" fill="#6b7785" ${OL} stroke-width="2"/>
    <rect x="${x + 14}" y="130" width="192" height="6" fill="#6b7785"/>
    <rect x="${x + 6}" y="66" width="208" height="16" fill="#b5783f" ${OL}/>
    <rect x="${x}" y="48" width="220" height="18" rx="3" fill="#d49a5a" ${OL}/>
    <rect x="${x + 30}" y="36" width="70" height="12" rx="2" fill="#2f7fc1" ${OL} stroke-width="2"/>
    <rect x="${x + 36}" y="24" width="62" height="12" rx="2" fill="#d9534a" ${OL} stroke-width="2"/>
    <rect x="${x + 124}" y="36" width="74" height="12" rx="2" fill="#5fb39b" ${OL} stroke-width="2"/>
    <path d="M${x + 128} 48 Q${x + 152} 30 ${x + 176} 46 V48 Z" fill="#fffaf0" ${OL} stroke-width="2"/>`;

  const desks = sv(500, 160, `${desk(10)}${desk(262)}`);

  const textbooksApple = sv(160, 84,
    `<rect x="18" y="60" width="106" height="16" rx="2" fill="#2f7fc1" ${OL}/>
     <rect x="24" y="44" width="100" height="16" rx="2" fill="#d9534a" ${OL}/>
     <rect x="16" y="28" width="108" height="16" rx="2" fill="#e9b44c" ${OL}/>
     <path d="M30 66 H110 M30 50 H110" stroke="#fffaf0" stroke-width="2" opacity=".6"/>
     <path d="M142 46 V36" stroke="#6b4530" stroke-width="3" stroke-linecap="round"/>
     <path d="M144 40 Q156 28 162 34 Q154 44 144 40 Z" fill="#5a9a4a" ${OL} stroke-width="2"/>
     <circle cx="142" cy="62" r="16" fill="#d9534a" ${OL}/>
     <path d="M136 54 Q138 50 142 50" stroke="#fff" stroke-width="3" fill="none" opacity=".6" stroke-linecap="round"/>`);

  const backpack = sv(80, 84,
    `<path d="M28 18 Q40 2 52 18" fill="none" stroke="#3f8f79" stroke-width="4" stroke-linecap="round"/>
     <rect x="12" y="16" width="56" height="64" rx="18" fill="#5fb39b" ${OL}/>
     <rect x="22" y="44" width="36" height="28" rx="8" fill="#3f8f79" ${OL} stroke-width="2"/>
     <path d="M26 30 H54" stroke="#3f8f79" stroke-width="2" opacity=".7"/>`);

  const fate = {
    id: 'fate',
    keepArt: false,
    art: classArt,
    pops: [
      { x: 648, y: 150, w: 340, h: 200, d: .05, html: chalkboard },
      { x: 1030, y: 120, w: 110, h: 110, d: .2, html: clock },
      { x: 630, y: 312, w: 500, h: 160, d: .35, html: desks },
      { x: 640, y: 400, w: 160, h: 84, d: .6, html: textbooksApple },
      { x: 1100, y: 400, w: 80, h: 84, d: .8, html: backpack }
    ]
  };

  /* ================= page 3: official (LEFT) Valentine's day ================= */
  const parkArt = page(`
    <path d="M0 318 Q300 306 600 318 L600 408 L0 408 Z" fill="#f7c3cf" opacity=".9"/>
    <path d="M0 344 Q300 334 600 344 L600 408 L0 408 Z" fill="#f2a7b8" opacity=".5"/>
  `);

  const arch = (() => {
    const W = 340, H = 270, cx = 170, cy = 116, k = 9, N = 24;
    const pts = Array.from({ length: N }, (_, i) => {
      const t = i / N * Math.PI * 2;
      return [cx + k * 16 * Math.pow(Math.sin(t), 3),
              cy - k * (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t))];
    });
    const path = pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' ') + ' Z';
    const cols = ['#f2a7b8', '#f7c0cc', '#e8788f', '#f2a7b8'];
    const roses = pts.map(([x, y], i) => {
      const r = 14, c = cols[i % cols.length];
      return `<ellipse cx="${(x + 11).toFixed(1)}" cy="${(y + 9).toFixed(1)}" rx="9" ry="5" transform="rotate(35 ${(x + 11).toFixed(1)} ${(y + 9).toFixed(1)})" fill="#5a9a4a" ${OL} stroke-width="1.8"/>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r}" fill="${c}" ${OL} stroke-width="2"/>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r * .62}" fill="#e0607a" stroke="#8f2a3c" stroke-width="1.5"/>
        <path d="M${(x - 4).toFixed(1)} ${(y - 2).toFixed(1)} Q${x.toFixed(1)} ${(y - 8).toFixed(1)} ${(x + 4).toFixed(1)} ${(y - 1).toFixed(1)}" fill="none" stroke="#8f2a3c" stroke-width="1.6" stroke-linecap="round"/>`;
    }).join('');
    return sv(W, H,
      `<path d="${path}" fill="none" stroke="#5a9a4a" stroke-width="6" stroke-linejoin="round"/>
       ${roses}`);
  })();

  const bench = sv(260, 200,
    `<rect x="22" y="94" width="196" height="14" rx="3" fill="#a0683a" ${OL}/>
     <rect x="22" y="114" width="196" height="14" rx="3" fill="#a0683a" ${OL}/>
     <rect x="30" y="150" width="12" height="44" fill="#3b2a20"/>
     <rect x="190" y="150" width="12" height="44" fill="#3b2a20"/>
     <rect x="10" y="134" width="220" height="16" rx="4" fill="#b97a48" ${OL}/>
     <rect x="206" y="84" width="10" height="66" fill="#3b2a20"/>
     <path d="M214 80 Q224 90 211 98" fill="none" stroke="#6b6b6b" stroke-width="1.5"/>
     ${heart(214, 40, .95, '#d9534a', '#8f2420', 2.5)}
     <path d="M196 26 C196 16 204 14 208 20" fill="none" stroke="#fff" stroke-width="3" opacity=".6" stroke-linecap="round"/>`);

  const chocolates = sv(150, 76,
    `<rect x="4" y="30" width="142" height="44" rx="4" fill="#6b3f2a" ${OL}/>
     ${[24, 46, 104, 126].map(x => `<circle cx="${x}" cy="52" r="9" fill="#fff8e8" stroke="#4a3024" stroke-width="2"/><circle cx="${x}" cy="52" r="5.5" fill="#5a3324"/>`).join('')}
     <rect x="0" y="16" width="150" height="16" rx="4" fill="#7a4c33" ${OL}/>
     <rect x="67" y="16" width="16" height="58" fill="#e9b44c" stroke="#8a6420" stroke-width="1.5"/>
     <ellipse cx="62" cy="10" rx="14" ry="8" transform="rotate(-20 62 10)" fill="#e9b44c" stroke="#8a6420" stroke-width="2"/>
     <ellipse cx="90" cy="10" rx="14" ry="8" transform="rotate(20 90 10)" fill="#e9b44c" stroke="#8a6420" stroke-width="2"/>
     <circle cx="75" cy="12" r="5" fill="#d9a23a" stroke="#8a6420" stroke-width="1.5"/>`);

  const roseBouquet = (() => {
    const heads = [[40, 44], [66, 28], [92, 44], [52, 70], [80, 72]];
    const stems = heads.map(([hx, hy]) => `<path d="M65 112 Q${((65 + hx) / 2).toFixed(1)} ${((112 + hy) / 2).toFixed(1)} ${hx} ${hy}" stroke="#5a9a4a" stroke-width="3.5" fill="none" stroke-linecap="round"/>`).join('');
    const rose = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#d9534a" ${OL} stroke-width="2"/>
      <circle cx="${x}" cy="${y}" r="${r * .62}" fill="#b3262f"/>
      <circle cx="${x}" cy="${y}" r="${r * .3}" fill="#8f1d28"/>`;
    return sv(130, 120,
      `${stems}
       <ellipse cx="54" cy="96" rx="9" ry="4.5" transform="rotate(-30 54 96)" fill="#5a9a4a" ${OL} stroke-width="1.8"/>
       <ellipse cx="78" cy="96" rx="9" ry="4.5" transform="rotate(30 78 96)" fill="#5a9a4a" ${OL} stroke-width="1.8"/>
       ${heads.map(([x, y]) => rose(x, y, 13)).join('')}
       <path d="M34 92 H96 L84 118 H46 Z" fill="#f8e6c8" ${OL}/>
       <path d="M65 96 L52 88 L54 104 Z M65 96 L78 88 L76 104 Z" fill="#c8323a" ${OL} stroke-width="2"/>
       <circle cx="65" cy="96" r="3.5" fill="#c8323a" ${OL} stroke-width="1.5"/>`);
  })();

  const official = {
    id: 'official',
    keepArt: false,
    bg: 'radial-gradient(circle, rgba(242,167,184,.55) 2.6px, transparent 3.2px) 0 0 / 30px 30px, #fdf1ec',
    art: parkArt,
    pops: [
      { x: 96, y: 176, w: 340, h: 270, d: .05, html: arch },
      { x: 290, y: 312, w: 260, h: 200, d: .3, html: bench },
      { type: 'float', x: 30, y: 236, w: 56, h: 52, lift: 70, d: .3, bob: true,
        html: sv(56, 52, heart(28, 26, .6, '#f2a7b8', '#d9534a', 2.5)) },
      { type: 'float', x: 478, y: 206, w: 44, h: 44, lift: 110, d: .6,
        html: sv(44, 44, heart(22, 21, .5, '#d9534a')) },
      { type: 'float', x: 208, y: 236, w: 36, h: 34, lift: 50, d: .9,
        html: sv(36, 34, heart(18, 17, .4, '#ff9fb6')) },
      { x: 40, y: 398, w: 150, h: 76, d: .75, html: chocolates },
      { x: 200, y: 398, w: 130, h: 120, d: .55, html: roseBouquet }
    ]
  };

  /* ================= page 4: home (RIGHT) living room ================= */
  const roomArt = page(`
    <defs>
      <linearGradient id="fp-ho-wall" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#f8e4c2"/><stop offset="1" stop-color="#efcb98"/>
      </linearGradient>
    </defs>
    <rect x="0" y="0" width="600" height="262" fill="url(#fp-ho-wall)"/>
    <rect x="0" y="254" width="600" height="10" fill="#b97a48"/>
    <rect x="0" y="264" width="600" height="144" fill="#c58b57"/>
    <path d="M0 264 H600" stroke="#8f5d36" stroke-width="3"/>
    ${[292, 322, 352, 382].map(y => `<path d="M0 ${y} H600" stroke="#a8703f" stroke-width="2" opacity=".6"/>`).join('')}
    ${[0, 1, 2, 3].map(r => [60, 200, 340, 480].map(x => `<path d="M${x + (r % 2 ? 40 : 0)} ${292 + r * 30} V${322 + r * 30}" stroke="#a8703f" stroke-width="2" opacity=".5"/>`).join('')).join('')}
    <ellipse cx="200" cy="352" rx="210" ry="30" fill="#7fb59a" opacity=".45"/>
  `);

  const windowArt = sv(240, 200,
    `<rect x="14" y="14" width="212" height="176" rx="4" fill="#8f5a36" ${OL}/>
     <rect x="26" y="26" width="188" height="152" fill="#bfe3f2"/>
     <path d="M30 150 Q60 110 90 150 Z M120 170 Q150 120 180 170 Z" fill="#6fae55" opacity=".9"/>
     <circle cx="180" cy="60" r="12" fill="#fff6c2" opacity=".9"/>
     <rect x="118" y="26" width="8" height="152" fill="#8f5a36"/>
     <rect x="26" y="98" width="188" height="8" fill="#8f5a36"/>
     <rect x="10" y="188" width="220" height="10" rx="3" fill="#f5e6c8" ${OL} stroke-width="2"/>
     <rect x="0" y="2" width="240" height="6" rx="3" fill="#5a3a2a"/>
     <path d="M4 8 H60 Q54 100 62 196 H4 Z" fill="#e9a0a8" ${OL}/>
     <path d="M180 8 H236 Q230 100 238 196 H180 Z" fill="#e9a0a8" ${OL}/>
     <path d="M18 14 C22 60 14 120 20 180 M46 14 C50 60 42 120 48 180 M190 14 C194 60 186 120 192 180 M222 14 C226 60 218 120 224 180" fill="none" stroke="#c4707a" stroke-width="2" opacity=".6"/>`);

  const picture = sv(120, 110,
    `<rect x="6" y="6" width="108" height="96" rx="3" fill="#c8905a" ${OL}/>
     <rect x="16" y="16" width="88" height="76" fill="#fff6e0"/>
     ${heart(60, 57, .9, '#f2a7b8', '#d9534a', 3)}`);

  const lamp = sv(70, 200,
    `<circle cx="35" cy="48" r="30" fill="#ffe27a" opacity=".22"/>
     <path d="M16 30 H54 L64 84 H6 Z" fill="#ffe9a8" ${OL}/>
     <rect x="33" y="84" width="4" height="106" fill="#3b2a20"/>
     <ellipse cx="35" cy="193" rx="20" ry="5" fill="#3b2a20"/>`);

  const couch = sv(330, 130,
    `<rect x="10" y="10" width="310" height="60" rx="16" fill="#3f8f79" ${OL}/>
     <rect x="0" y="50" width="34" height="70" rx="14" fill="#5fb39b" ${OL}/>
     <rect x="296" y="50" width="34" height="70" rx="14" fill="#5fb39b" ${OL}/>
     <rect x="30" y="84" width="270" height="36" rx="6" fill="#5fb39b" ${OL}/>
     <rect x="36" y="66" width="124" height="50" rx="14" fill="#8fd3b8" ${OL}/>
     <rect x="170" y="66" width="124" height="50" rx="14" fill="#8fd3b8" ${OL}/>
     ${heart(98, 92, .35, '#f2a7b8', '#d9534a', 2)}
     <rect x="30" y="118" width="10" height="12" fill="#3b2a20"/>
     <rect x="290" y="118" width="10" height="12" fill="#3b2a20"/>`);

  const dogBed = sv(150, 84,
    `<ellipse cx="72" cy="60" rx="66" ry="22" fill="#c9413a" ${OL}/>
     <ellipse cx="72" cy="56" rx="50" ry="12" fill="#8f2420" opacity=".35"/>
     <ellipse cx="72" cy="54" rx="46" ry="8" fill="#e46a5f" opacity=".45"/>
     <g transform="translate(120 76)">
       <rect x="-14" y="-3" width="28" height="6" fill="#fffaf0" ${OL} stroke-width="2"/>
       <circle cx="-14" cy="-4" r="4.5" fill="#fffaf0" ${OL} stroke-width="2"/><circle cx="-14" cy="4" r="4.5" fill="#fffaf0" ${OL} stroke-width="2"/>
       <circle cx="14" cy="-4" r="4.5" fill="#fffaf0" ${OL} stroke-width="2"/><circle cx="14" cy="4" r="4.5" fill="#fffaf0" ${OL} stroke-width="2"/>
     </g>`);

  const moveBoxes = sv(180, 90,
    `<rect x="4" y="42" width="172" height="44" fill="#d9a26b" ${OL}/>
     <rect x="84" y="42" width="16" height="44" fill="#f5e6c8" opacity=".8"/>
     <rect x="18" y="52" width="150" height="20" fill="#fff6e0" ${OL} stroke-width="1.5"/>
     <text x="93" y="69" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="26" fill="#3b2a20">KITCHEN</text>
     <rect x="18" y="4" width="150" height="38" fill="#e4b47c" ${OL}/>
     <rect x="86" y="4" width="14" height="38" fill="#f5e6c8" opacity=".8"/>
     <text x="93" y="30" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="24" fill="#3b2a20">MARLIN'S SHOES</text>`);

  const plant = sv(74, 100,
    `<path d="M12 66 L62 66 L54 96 L20 96 Z" fill="#d9725a" ${OL}/>
     <rect x="10" y="60" width="54" height="10" rx="3" fill="#e5866e" ${OL} stroke-width="2"/>
     <g transform="translate(37 62)">
       ${[-50, -25, 0, 25, 50].map(a => `<path d="M0 0 C-14 -20 -10 -44 0 -56 C10 -44 14 -20 0 0 Z" transform="rotate(${a})" fill="#5fa35a" ${OL} stroke-width="2"/>`).join('')}
     </g>`);

  const home = {
    id: 'home',
    keepArt: false,
    art: roomArt,
    pops: [
      { x: 660, y: 160, w: 240, h: 200, d: .05, html: windowArt },
      { x: 930, y: 150, w: 120, h: 110, d: .15, html: picture },
      { x: 1100, y: 170, w: 70, h: 200, d: .2, html: lamp },
      { x: 640, y: 310, w: 330, h: 130, d: .35, html: couch },
      { x: 1010, y: 322, w: 150, h: 84, d: .5, html: dogBed },
      { x: 640, y: 398, w: 180, h: 90, d: .65, html: moveBoxes },
      { x: 1100, y: 398, w: 74, h: 100, d: .8, html: plant }
    ]
  };

  [movies, fate, official, home].forEach(p => PopupBook.filmPage(p.id, p));
})();
