// part b: spreads 5-8 (movies, fate, official, home). Art is built with small helpers so the SVG stays readable.
(function () {
  const OL = 'stroke="#4a3024" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"';
  const HEART = 'M0 -22 C-8 -36 -42 -30 -42 -6 C-42 14 -14 30 0 42 C14 30 42 14 42 -6 C42 -30 8 -36 0 -22 Z';

  // svg that fills its box; viewBox uses design px so 1 unit = 1 px
  const sv = (w, h, inner, extra = '') =>
    `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="xMidYMid meet" style="display:block;width:100%;height:100%;overflow:visible" ${extra}>${inner}</svg>`;

  // absolutely placed flat piece on a page (page-local px)
  const at = (x, y, w, h, inner, o = {}) =>
    `<div class="abs ${o.cls || ''}" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px;${o.rot ? `transform:rotate(${o.rot}deg);` : ''}${o.style || ''}">${inner}</div>`;

  const heart = (cx, cy, s, fill, stroke = '#8f2420', sw = 2.5) =>
    `<path d="${HEART}" transform="translate(${cx} ${cy}) scale(${s})" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>`;

  const star = (cx, cy, r, fill = '#ffd54a') => {
    let d = '';
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r;
      d += (i ? 'L' : 'M') + (cx + rr * Math.cos(a)).toFixed(1) + ' ' + (cy + rr * Math.sin(a)).toFixed(1);
    }
    return `<path d="${d}Z" fill="${fill}" stroke="#4a3024" stroke-width="1.5" stroke-linejoin="round"/>`;
  };

  /* ================= Spread 5: movies ================= */
  const ticket = (color, sub, stub) => sv(220, 84,
    `<rect x="4" y="4" width="212" height="76" rx="6" fill="${color}" ${OL}/>
     <rect x="4" y="4" width="12" height="76" fill="#e9b44c"/>
     <circle cx="156" cy="4" r="8" fill="#f7efdf"/><circle cx="156" cy="80" r="8" fill="#f7efdf"/>
     <path d="M156 14 V70" stroke="#fff6e0" stroke-width="2" stroke-dasharray="4 4" opacity=".85"/>
     <text x="26" y="44" font-family="'Amatic SC',cursive" font-weight="700" font-size="32" fill="#fff6e0">ADMIT ONE</text>
     <text x="26" y="68" font-family="Caveat,cursive" font-weight="600" font-size="19" fill="#ffeaa8">${sub}</text>
     <text x="188" y="46" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="22" fill="#fff6e0">${stub}</text>`);

  const film = () => {
    let holes = '', frames = '';
    const cols = ['#f2a7b8', '#e9b44c', '#5fb39b', '#2f7fc1'];
    for (let i = 0; i < 10; i++) {
      holes += `<rect x="${8 + i * 24}" y="4" width="12" height="8" rx="2" fill="#f7efdf"/><rect x="${8 + i * 24}" y="44" width="12" height="8" rx="2" fill="#f7efdf"/>`;
    }
    for (let j = 0; j < 4; j++) frames += `<rect x="${12 + j * 58}" y="16" width="50" height="24" rx="2" fill="${cols[j]}" opacity=".92"/>`;
    return sv(236, 56, `<rect x="0" y="0" width="236" height="56" rx="4" fill="#2b2320" ${OL}/>${holes}${frames}`);
  };

  const theatreFloor = (() => {
    // aisle carpet runs from the bottom edge up to the seat row; lights sit along both edges
    const edgeL = y => 150 + (408 - y) * 78 / 172, edgeR = y => 450 - (408 - y) * 78 / 172;
    let lights = '';
    [262, 312, 360].forEach(y => {
      [edgeL(y) - 26, edgeR(y) + 26].forEach(x => {
        lights += `<circle cx="${x.toFixed(1)}" cy="${y}" r="11" fill="#ffe27a" opacity=".22"/><circle cx="${x.toFixed(1)}" cy="${y}" r="4" fill="#ffe27a"/>`;
      });
    });
    return `<defs><linearGradient id="mv-fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b4256"/><stop offset="1" stop-color="#2c2230"/></linearGradient></defs>
      <rect x="0" y="236" width="600" height="172" fill="url(#mv-fl)"/>
      <path d="M150 408 L450 408 L372 236 L228 236 Z" fill="#7d1f2a"/>
      <path d="M300 236 V408 M262 236 L228 408 M338 236 L372 408" stroke="#5c1620" stroke-width="4" opacity=".45"/>
      <path d="M150 408 L228 236 M450 408 L372 236" stroke="#e9b44c" stroke-width="2.5" opacity=".75" fill="none"/>
      ${lights}
      <path d="M150 322 Q190 300 232 282" fill="none" stroke="#fff3cf" stroke-width="3" stroke-linecap="round"/>
      <path d="M238 279 L220 270 L222 290 Z" fill="#fff3cf"/>`;
  })();

  const curtains = (() => {
    const W = 588, n = 7, sw = W / n;
    let valance = `M0 0 H${W} V38`;
    for (let k = n - 1; k >= 0; k--) valance += ` Q${k * sw + sw / 2} 62 ${k * sw} 38`;
    valance += ' Z';
    const folds = (xs, mirror) => xs.map(x => {
      const X = mirror ? W - x : x;
      return `<path d="M${X} 44 C${X + 6} 120 ${X - 6} 190 ${X} 268" fill="none" stroke="#7d141d" stroke-width="7" opacity=".5"/>
              <path d="M${X + 3} 50 C${X + 9} 120 ${X - 3} 190 ${X + 3} 260" fill="none" stroke="#e05a5a" stroke-width="2" opacity=".5"/>`;
    }).join('');
    const tie = mirror => {
      const X = m => mirror ? W - m : m;
      return `<path d="M${X(150)} 150 Q${X(104)} 176 ${X(132)} 214" fill="none" stroke="#e9b44c" stroke-width="7" stroke-linecap="round"/>
              <path d="M${X(132) - 6} 212 L${X(132) - 9} 240 H${X(132) + 9} L${X(132) + 6} 212 Z" fill="#e9b44c" stroke="#8a6420" stroke-width="1.5"/>`;
    };
    return sv(W, 270,
      `<defs><radialGradient id="mv-glow" cx="50%" cy="45%" r="70%"><stop offset="0" stop-color="#fffdf0"/><stop offset="1" stop-color="#ffe49a"/></radialGradient></defs>
       <rect x="0" y="30" width="${W}" height="240" fill="#3a2a40"/>
       <rect x="196" y="60" width="196" height="170" rx="8" fill="url(#mv-glow)" stroke="#6b4a1e" stroke-width="3"/>
       <rect x="204" y="68" width="180" height="154" rx="5" fill="none" stroke="#fff8d8" stroke-width="2" opacity=".7"/>
       ${heart(294, 146, 1.9, '#d9534a', '#8f2420', 1.2)}
       <path d="M0 34 H176 C152 110 190 180 164 270 H0 Z" fill="#b3262f"/>
       <path d="M${W} 34 H${W - 176} C${W - 152} 110 ${W - 190} 180 ${W - 164} 270 H${W} Z" fill="#b3262f"/>
       ${folds([22, 48, 74, 100, 126], false)}${folds([22, 48, 74, 100, 126], true)}
       ${tie(false)}${tie(true)}
       <path d="${valance}" fill="#c8323a" ${OL}/>
       <path d="M0 44 H${W}" stroke="#7d141d" stroke-width="3" opacity=".5"/>`);
  })();

  const seatRow = (() => {
    const seat = (x, name) => `
      <rect x="${x}" y="0" width="110" height="104" rx="22" fill="#b8322f" ${OL}/>
      <rect x="${x + 9}" y="8" width="92" height="10" rx="5" fill="#d85a4f" opacity=".7"/>
      <rect x="${x - 7}" y="84" width="12" height="46" rx="5" fill="#7a2420" stroke="#4a1a1a" stroke-width="2"/>
      <rect x="${x + 105}" y="84" width="12" height="46" rx="5" fill="#7a2420" stroke="#4a1a1a" stroke-width="2"/>
      <rect x="${x + 6}" y="92" width="98" height="30" rx="10" fill="#c9413a" stroke="#4a1a1a" stroke-width="2"/>
      <rect x="${x + 14}" y="140" width="82" height="8" fill="#3b2a20"/>
      ${name ? `<rect x="${x + 14}" y="28" width="82" height="36" rx="7" fill="#fff6e0" ${OL}/>
      <text x="${x + 55}" y="54" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="32" fill="#3b2a20">${name}</text>` : ''}`;
    return sv(530, 150, [seat(12, 'Brian'), seat(140, ''), seat(268, ''), seat(396, 'Marlin')].join(''));
  })();

  const popcorn = sv(124, 122,
    `<clipPath id="mv-bk"><path d="M8 44 H116 L104 122 H20 Z"/></clipPath>
     <path d="M8 44 H116 L104 122 H20 Z" fill="#d9534a"/>
     <g clip-path="url(#mv-bk)"><rect x="26" y="40" width="12" height="90" fill="#fff8ea"/><rect x="58" y="40" width="12" height="90" fill="#fff8ea"/><rect x="90" y="40" width="12" height="90" fill="#fff8ea"/></g>
     <path d="M8 44 H116 L104 122 H20 Z" fill="none" ${OL}/>
     <circle cx="26" cy="30" r="20" fill="#fffaf0" ${OL}/><circle cx="52" cy="20" r="22" fill="#fffaf0" ${OL}/>
     <circle cx="80" cy="22" r="22" fill="#fffaf0" ${OL}/><circle cx="102" cy="34" r="18" fill="#fffaf0" ${OL}/>
     <circle cx="64" cy="38" r="16" fill="#fffaf0" ${OL}/><circle cx="40" cy="40" r="14" fill="#fffaf0" ${OL}/><circle cx="90" cy="44" r="14" fill="#fffaf0" ${OL}/>
     <circle cx="48" cy="22" r="3" fill="#f4d58a"/><circle cx="78" cy="14" r="3" fill="#f4d58a"/><circle cx="100" cy="30" r="3" fill="#f4d58a"/><circle cx="30" cy="28" r="2.5" fill="#f4d58a"/>
     <rect x="4" y="36" width="116" height="12" rx="4" fill="#b3262f" ${OL}/>`);

  const flapMovies = {
    type: 'flap', x: 370, y: 404, w: 186, h: 112,
    html: '<div class="flapnote">Where are you going tonight?</div>',
    under: '<div class="flapunder"><span>Out with a friend...</span><small>(the friend was Brian!)</small></div>',
    hint: 'lift me!', label: 'Lift the flap'
  };

  const movies = {
    id: 'movies',
    chapter: 'Chapter 4',
    title: 'Our First Date',
    story: '<p>Our first official date outside of work was at the movies. We didn&rsquo;t even sit next to each other, but it was a start!</p>',
    storyOn: 'left',
    captionExtra: '<p>Top secret: Marlin had to pretend she was going out with a friend just to go on the date with Brian!</p>',
    left: [
      at(34, 196, 220, 84, ticket('#d9534a', 'Cinema 2 &middot; Row F', 'No. 0214'), { cls: 'tape', rot: -6 }),
      at(70, 300, 220, 84, ticket('#5fb39b', 'Fri 7:30 PM', 'No. 0215'), { cls: 'tape', rot: 3 }),
      at(322, 206, 236, 56, film(), { cls: 'tape', rot: 4 })
    ].join(''),
    right: `<svg viewBox="0 0 600 408" style="position:absolute;inset:0;width:100%;height:100%">${theatreFloor}</svg>` +
      `<div class="note" style="left:18px;top:326px;width:204px;--rot:-3deg">not even next to each other!</div>`,
    pops: [
      { x: 606, y: 90, w: 588, h: 270, d: .05, html: curtains },
      { x: 630, y: 292, w: 530, h: 150, d: .35, html: seatRow },
      { x: 1040, y: 402, w: 124, h: 122, d: .6, html: popcorn },
      flapMovies
    ]
  };

  /* ================= Spread 6: fate ================= */
  const campus = sv(560, 270,
    `<circle cx="34" cy="168" r="30" fill="#4f8a3c" ${OL}/><circle cx="66" cy="150" r="34" fill="#4f8a3c" ${OL}/><circle cx="96" cy="176" r="24" fill="#4f8a3c" ${OL}/>
     <circle cx="60" cy="132" r="12" fill="#6fae55"/>
     <rect x="40" y="196" width="12" height="74" rx="3" fill="#7a5236" ${OL}/>
     <circle cx="526" cy="168" r="30" fill="#4f8a3c" ${OL}/><circle cx="494" cy="150" r="34" fill="#4f8a3c" ${OL}/><circle cx="464" cy="176" r="24" fill="#4f8a3c" ${OL}/>
     <circle cx="500" cy="132" r="12" fill="#6fae55"/>
     <rect x="508" y="196" width="12" height="74" rx="3" fill="#7a5236" ${OL}/>
     <rect x="96" y="160" width="60" height="110" fill="#f4ead2" ${OL}/><rect x="404" y="160" width="60" height="110" fill="#f4ead2" ${OL}/>
     <rect x="92" y="154" width="68" height="8" fill="#e2cfa6" ${OL}/><rect x="400" y="154" width="68" height="8" fill="#e2cfa6" ${OL}/>
     <rect x="104" y="176" width="14" height="22" fill="#cfe9f5" ${OL}/><rect x="130" y="176" width="14" height="22" fill="#cfe9f5" ${OL}/>
     <rect x="426" y="176" width="14" height="22" fill="#cfe9f5" ${OL}/><rect x="452" y="176" width="14" height="22" fill="#cfe9f5" ${OL}/>
     <rect x="146" y="122" width="268" height="148" fill="#fbf1dc" ${OL}/>
     <rect x="138" y="112" width="284" height="12" rx="2" fill="#e2cfa6" ${OL}/>
     ${[164, 196, 350, 382].map(x => `<rect x="${x}" y="146" width="18" height="26" fill="#cfe9f5" ${OL}/><path d="M${x + 9} 146 V172" stroke="#4a3024" stroke-width="1.6"/>`).join('')}
     <path d="M158 124 Q202 138 246 124 M314 124 Q358 138 402 124" fill="none" stroke="#4a3024" stroke-width="1.6"/>
     ${[162, 176, 190, 204, 218, 232].map((x, i) => `<path d="M${x} ${124 + (i % 2 ? 6 : 2)} L${x + 12} ${124 + (i % 2 ? 6 : 2)} L${x + 6} ${142} Z" fill="${i % 2 ? '#e9b44c' : '#d9534a'}" ${OL}/>`).join('')}
     ${[322, 336, 350, 364, 378, 392].map((x, i) => `<path d="M${x} ${124 + (i % 2 ? 6 : 2)} L${x + 12} ${124 + (i % 2 ? 6 : 2)} L${x + 6} ${142} Z" fill="${i % 2 ? '#d9534a' : '#e9b44c'}" ${OL}/>`).join('')}
     <path d="M220 138 L280 116 L340 138 Z" fill="#efe2c4" ${OL}/>
     <rect x="222" y="136" width="116" height="10" fill="#e2cfa6" ${OL}/>
     <rect x="232" y="146" width="12" height="104" fill="#fffaf0" ${OL}/><rect x="244" y="146" width="3" height="104" fill="#e6d6b2"/>
     <rect x="256" y="146" width="12" height="104" fill="#fffaf0" ${OL}/><rect x="268" y="146" width="3" height="104" fill="#e6d6b2"/>
     <rect x="304" y="146" width="12" height="104" fill="#fffaf0" ${OL}/><rect x="316" y="146" width="3" height="104" fill="#e6d6b2"/>
     <rect x="328" y="146" width="12" height="104" fill="#fffaf0" ${OL}/><rect x="340" y="146" width="3" height="104" fill="#e6d6b2"/>
     <path d="M270 250 V206 Q280 194 290 206 V250 Z" fill="#6b4530" ${OL}/>
     <rect x="274" y="214" width="12" height="16" fill="#cfe9f5"/>
     <rect x="210" y="250" width="140" height="8" fill="#e6d6b2" ${OL}/>
     <rect x="200" y="258" width="160" height="8" fill="#d7c39c" ${OL}/>
     <rect x="190" y="266" width="180" height="4" fill="#c9b27f" ${OL}/>
     <rect x="256" y="58" width="48" height="58" fill="#fbf1dc" ${OL}/>
     <path d="M250 60 L280 8 L310 60 Z" fill="#5a6e8c" ${OL}/>
     <rect x="250" y="54" width="60" height="10" fill="#e2cfa6" ${OL}/>
     <circle cx="280" cy="86" r="14" fill="#fff" ${OL}/>
     <path d="M280 86 V77 M280 86 L287 90" stroke="#4a3024" stroke-width="2" stroke-linecap="round"/>`);

  const middle = sv(540, 175,
    // textbooks with graduation cap on top
    `<rect x="30" y="151" width="130" height="24" rx="3" fill="#5fb39b" ${OL}/>
     <rect x="36" y="127" width="118" height="24" rx="3" fill="#d9534a" ${OL}/>
     <rect x="28" y="103" width="134" height="24" rx="3" fill="#e9b44c" ${OL}/>
     <path d="M66 74 V98 Q95 110 124 98 V74 Q95 84 66 74 Z" fill="#223356" ${OL}/>
     <path d="M95 64 L160 84 L95 104 L30 84 Z" fill="#2c3e6b" ${OL}/>
     <path d="M95 84 L95 64" stroke="#8a9ac0" stroke-width="1" opacity=".6"/>
     <path d="M95 64 L148 70" stroke="#e9b44c" stroke-width="2.5"/>
     <rect x="146" y="68" width="6" height="28" fill="#e9b44c"/><circle cx="149" cy="68" r="4" fill="#e9b44c" ${OL}/>
     <!-- paper store with sign -->
     <rect x="196" y="58" width="140" height="30" rx="3" fill="#2f7fc1" ${OL}/>
     <text x="266" y="81" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="28" fill="#fff6e0">Walmart</text>
     <rect x="190" y="88" width="152" height="14" fill="#fff6e0" ${OL}/>
     ${[0, 1, 2, 3, 4, 5, 6, 7].map(i => `<rect x="${190 + i * 19}" y="88" width="9.5" height="14" fill="#d9534a"/>`).join('')}
     <rect x="200" y="102" width="132" height="73" fill="#fff3dd" ${OL}/>
     <rect x="208" y="116" width="40" height="34" fill="#bfe3f2" ${OL}/>
     <rect x="284" y="116" width="40" height="34" fill="#bfe3f2" ${OL}/>
     <rect x="254" y="118" width="24" height="57" fill="#3f6f9a" ${OL}/>
     <circle cx="272" cy="150" r="2" fill="#e9b44c"/>
     <!-- the string of fate -->
     <path d="M246 60 C 222 30 258 30 268 12" fill="none" stroke="#c8242b" stroke-width="3.5" stroke-linecap="round"/>
     <circle cx="246" cy="60" r="5" fill="#d9534a" ${OL}/><circle cx="268" cy="12" r="5" fill="#d9534a" ${OL}/>
     <!-- lamp post -->
     <rect x="468" y="50" width="6" height="125" fill="#3b2a20"/>
     <path d="M458 36 L484 36 L471 22 Z" fill="#3b2a20"/>
     <rect x="462" y="36" width="18" height="16" rx="3" fill="#ffe27a" ${OL}/>
     <rect x="460" y="168" width="22" height="7" fill="#3b2a20"/>
     ${star(350, 26, 11)}${star(420, 46, 9)}${star(502, 16, 10)}${star(160, 22, 8)}`);

  const bush = sv(116, 84,
    `<circle cx="24" cy="62" r="24" fill="#3f7d3a" ${OL}/><circle cx="56" cy="48" r="30" fill="#4a8c42" ${OL}/>
     <circle cx="90" cy="60" r="24" fill="#3f7d3a" ${OL}/><circle cx="60" cy="70" r="22" fill="#3f7d3a" ${OL}/>
     <circle cx="50" cy="38" r="8" fill="#6fae55"/>
     ${[[30, 52], [72, 34], [92, 62], [44, 70], [64, 58], [16, 74]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5.5" fill="#f2a7b8" stroke="#4a3024" stroke-width="1.2"/><circle cx="${x}" cy="${y}" r="1.8" fill="#e9b44c"/>`).join('')}`);

  const fate = {
    id: 'fate',
    chapter: 'Chapter 5',
    title: 'A Little Bit of Fate',
    story: '<p>Somewhere along the way, we also discovered that we were meant to cross paths again. When she was encouraged to attend college and was even considering leaving Walmart, she unexpectedly discovered that he attended the very same school.</p><p>What seemed like a coincidence felt a little more like fate.</p>',
    storyOn: 'right',
    left: `<svg viewBox="0 0 600 408" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M0 140 Q300 118 600 140 L600 408 L0 408 Z" fill="#a9d08a"/>
        <path d="M0 300 Q300 284 600 300 L600 408 L0 408 Z" fill="#96c274"/>
        <path d="M282 136 L318 136 L372 408 L228 408 Z" fill="#efe0bf" stroke="#c9ad80" stroke-width="1.5"/>
        <path d="M60 330 l6 -10 l6 10 M520 350 l6 -10 l6 10 M430 250 l5 -9 l5 9 M120 240 l5 -9 l5 9" fill="none" stroke="#6f9c52" stroke-width="2"/>
      </svg>`,
    right: '',
    pops: [
      { x: 20, y: 150, w: 560, h: 270, d: .05, html: campus },
      { x: 30, y: 300, w: 540, h: 175, d: .35, html: middle },
      { type: 'float', x: 36, y: 394, w: 206, h: 66, lift: 50, d: .9, bob: true,
        html: '<div class="bubble r bub">Wait... you go here too?!</div>' },
      { x: 466, y: 402, w: 116, h: 84, d: .6, html: bush }
    ]
  };

  /* ================= Spread 7: official ================= */
  const calendar = sv(240, 292,
    `<rect x="8" y="34" width="228" height="256" rx="12" fill="#e8dcc6"/>
     <rect x="6" y="28" width="228" height="262" rx="12" fill="#fffdf8" ${OL}/>
     <rect x="6" y="28" width="228" height="74" rx="12" fill="#d9534a"/><rect x="6" y="82" width="228" height="20" fill="#d9534a"/>
     <text x="120" y="60" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="44" fill="#fff6e0">FEBRUARY</text>
     <text x="120" y="92" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="30" fill="#ffe9b0">2024</text>
     ${[50, 114, 178].map(x => `<rect x="${x}" y="2" width="12" height="28" rx="6" fill="#8b96a3" stroke="#4a3024" stroke-width="2"/>`).join('')}
     ${heart(120, 176, 1.65, '#ffd6e0', '#d9534a', 4)}
     <text x="120" y="232" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="150" fill="#3b2a20">7</text>
     <text x="120" y="272" text-anchor="middle" font-family="Caveat,cursive" font-weight="600" font-size="32" fill="#c8382f" transform="rotate(-6 120 272)">Official!</text>`);

  const envelope = sv(280, 120,
    `<rect x="2" y="30" width="276" height="84" rx="6" fill="#fff8ec" ${OL}/>
     <path d="M2 32 L140 88 L278 32 Z" fill="#fbe9cf" ${OL}/>
     ${heart(140, 70, .5, '#d9534a', '#8f2420', 2.5)}
     <text x="140" y="104" text-anchor="middle" font-family="Caveat,cursive" font-weight="700" font-size="30" fill="#4a3426">Feb 14 - first kiss</text>`);

  const xo = sv(100, 62,
    `<rect x="4" y="6" width="92" height="50" rx="8" fill="#fff3a8" ${OL}/>
     <text x="50" y="44" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="40" fill="#c8382f">XO</text>`);

  const bubbleOfficial = '<div class="bubble bub">Wait... weren\'t we already dating?</div>';

  const official = {
    id: 'official',
    chapter: 'Chapter 6',
    title: 'Making It Official',
    story: '<p>On February 7, 2024, we finally made our relationship official, although he still insists he thought we were already dating.</p><p>We went to school together, worked together, and shared our first kiss on Valentine&rsquo;s Day.</p>',
    storyOn: 'left',
    captionExtra: '<p>Brian: &ldquo;Wait... weren&rsquo;t we already dating?&rdquo;</p>',
    sfx: 'sparkle',
    left: `<svg viewBox="0 0 600 408" style="position:absolute;inset:0;width:100%;height:100%">
        ${heart(60, 372, .42, 'none', '#f2a7b8', 3)}${heart(96, 384, .32, 'none', '#f2a7b8', 3)}${heart(536, 372, .42, 'none', '#f2a7b8', 3)}
      </svg>`,
    right: '',
    rightBg: 'radial-gradient(circle, rgba(242,167,184,.55) 2.6px, transparent 3.2px) 0 0 / 30px 30px, #fdf1ec',
    pops: [
      { x: 650, y: 120, w: 240, h: 292, d: .05, html: calendar },
      { type: 'float', x: 906, y: 232, w: 262, h: 84, lift: 40, d: .35, html: bubbleOfficial },
      { x: 884, y: 396, w: 280, h: 120, d: .6, html: envelope },
      { type: 'float', x: 620, y: 300, w: 58, h: 52, lift: 80, d: .3, bob: true, html: sv(58, 52, heart(29, 27, .62, '#f2a7b8')) },
      { type: 'float', x: 1124, y: 100, w: 44, h: 40, lift: 110, d: .5, html: sv(44, 40, heart(22, 20, .5, '#d9534a')) },
      { type: 'float', x: 900, y: 128, w: 40, h: 37, lift: 50, d: .7, html: sv(40, 37, heart(20, 18, .45, '#ff9fb6')) },
      { x: 632, y: 404, w: 100, h: 62, d: .8, html: xo }
    ]
  };

  /* ================= Spread 8: home ================= */
  const house = sv(300, 300,
    `<rect x="30" y="120" width="240" height="180" fill="#fbe7c6" ${OL}/>
     <rect x="30" y="120" width="22" height="180" fill="#7a5236" opacity=".10"/>
     <path d="M10 124 L150 12 L290 124 Z" fill="#b5452f" ${OL}/>
     <rect x="6" y="118" width="288" height="10" rx="3" fill="#8f3320" ${OL}/>
     <rect x="206" y="30" width="26" height="60" fill="#9c5438" ${OL}/><rect x="202" y="26" width="34" height="8" rx="2" fill="#7a3f2a" ${OL}/>
     <rect x="60" y="134" width="180" height="30" rx="6" fill="#7a5236" ${OL}/>
     <text x="150" y="157" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="25" fill="#fff6e0">Home Sweet Home</text>
     <rect x="56" y="178" width="56" height="44" rx="3" fill="#fff" ${OL}/><rect x="61" y="183" width="46" height="34" fill="#cfe9f5"/>
     <path d="M84 183 V217 M61 200 H107" stroke="#fff" stroke-width="4"/>
     <rect x="44" y="178" width="9" height="44" rx="2" fill="#5fb39b" ${OL}/><rect x="113" y="178" width="9" height="44" rx="2" fill="#5fb39b" ${OL}/>
     <rect x="196" y="178" width="46" height="44" rx="2" fill="#3a2a20"/>
     <rect x="200" y="182" width="38" height="36" fill="#ffe9a8" opacity=".55"/>
     <path d="M242 178 L270 162 V206 L242 222 Z" fill="#fff" stroke="#7a5236" stroke-width="2.5" stroke-linejoin="round"/>
     <path d="M254 170 V214" stroke="#7a5236" stroke-width="2" opacity=".5"/>
     <path d="M120 300 V232 Q150 206 180 232 V300 Z" fill="#7a5236" ${OL}/>
     <rect x="132" y="228" width="36" height="22" rx="4" fill="#fff6e0" opacity=".85"/>
     <circle cx="170" cy="262" r="3.5" fill="#e9b44c" stroke="#4a3024" stroke-width="1"/>
     <rect x="200" y="262" width="60" height="38" fill="#d9a26b" ${OL}/><rect x="226" y="262" width="8" height="38" fill="#f5e6c8" opacity=".9"/>
     <rect x="206" y="232" width="48" height="30" fill="#e4b47c" ${OL}/><rect x="228" y="232" width="6" height="30" fill="#f5e6c8" opacity=".9"/>
     <g transform="translate(286 232) rotate(-14)"><rect x="-20" y="-15" width="40" height="30" fill="#d9a26b" ${OL}/><rect x="-3" y="-15" width="6" height="30" fill="#f5e6c8"/></g>`);

  const soldSign = sv(140, 170,
    `<rect x="64" y="84" width="12" height="86" rx="2" fill="#7a5236" ${OL}/>
     <rect x="8" y="14" width="124" height="76" rx="6" fill="#fff8e8" ${OL}/>
     <rect x="8" y="14" width="124" height="18" rx="4" fill="#2f7fc1"/>
     <g transform="rotate(-6 70 56)"><rect x="-2" y="42" width="144" height="30" fill="#d9534a" ${OL}/>
     <text x="70" y="66" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="34" fill="#fff6e0">SOLD</text></g>`);

  const fence = sv(100, 52,
    `<rect x="0" y="14" width="100" height="6" rx="2" fill="#fffdf6" ${OL}/><rect x="0" y="34" width="100" height="6" rx="2" fill="#fffdf6" ${OL}/>
     ${[0, 1, 2, 3, 4, 5, 6].map(i => `<path d="M${3 + i * 14} 52 V4 L${9 + i * 14} 0 L${15 + i * 14} 4 V52 Z" fill="#fffdf6" ${OL} stroke-width="2"/>`).join('')}`);

  const cherry = `<div class="sticker" style="position:absolute;inset:0"><img src="assets/img/cherry.webp" alt="Cherry the dog"></div>`;

  const home = {
    id: 'home',
    chapter: 'Chapter 7',
    title: 'Building a Life',
    story: '<p>As time went on, we continued building our life together. We eventually moved in together, welcomed our first dog together, Cherry, and later bought a home of our own.</p>',
    storyOn: 'right',
    captionExtra: '<p>And when Marlin moved out, she snuck her things out the window!</p>',
    left: `<svg viewBox="0 0 600 408" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M0 116 Q300 94 600 116 L600 408 L0 408 Z" fill="#a6cf7e"/>
        <path d="M0 300 Q300 284 600 300 L600 408 L0 408 Z" fill="#93bf6c"/>
        <path d="M276 116 L296 116 L340 408 L232 408 Z" fill="#eadbb8" stroke="#cdb68a" stroke-width="1.5"/>
        <circle cx="90" cy="200" r="5" fill="#f2a7b8"/><circle cx="104" cy="208" r="4" fill="#fff3a8"/><circle cx="520" cy="236" r="5" fill="#f2a7b8"/>
      </svg>
      <div class="note" style="left:16px;top:26px;width:150px;--rot:-4deg">Marlin snuck her things out the window!</div>`,
    right: `<svg viewBox="0 0 600 408" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M0 300 Q300 284 600 300 L600 408 L0 408 Z" fill="#a6cf7e"/>
      </svg>` +
      at(326, 246, 150, 140, sv(150, 140,
        `${heart(75, 26, .55, '#f2a7b8', '#d9534a', 3)}
         <path d="M75 46 V74" stroke="#8a8a8a" stroke-width="2.5" stroke-dasharray="2 3"/>
         <path d="M55 96 L75 76 L95 96 V120 H55 Z" fill="#e9b44c" stroke="#7a5a1e" stroke-width="2.5" stroke-linejoin="round"/>
         <circle cx="75" cy="102" r="3.5" fill="#7a5a1e"/>
         <rect x="71" y="120" width="8" height="16" fill="#e9b44c" stroke="#7a5a1e" stroke-width="2"/>
         <rect x="79" y="126" width="8" height="6" fill="#e9b44c" stroke="#7a5a1e" stroke-width="2"/>`), {}) +
      at(54, 262, 150, 76, sv(150, 76,
        `<path d="M14 8 H116 L144 38 L116 68 H14 Z" fill="#fff8e8" ${OL}/>
         <circle cx="26" cy="38" r="5" fill="#f7efdf" stroke="#4a3024" stroke-width="2"/>
         <text x="84" y="52" text-anchor="middle" font-family="'Amatic SC',cursive" font-weight="700" font-size="36" fill="#d9534a">SOLD</text>`), { rot: -6 }),
    pops: [
      { x: 140, y: 130, w: 300, h: 300, d: .05, html: house },
      { x: 26, y: 392, w: 140, h: 170, d: .35, html: soldSign },
      { x: 340, y: 394, w: 100, h: 52, d: .55, html: fence },
      { x: 452, y: 384, w: 128, h: 124, d: .7, sway: true, html: cherry }
    ]
  };

  // register in the order given by the brief
  [movies, fate, official, home].forEach(s => PopupBook.addSpread(s));
})();
