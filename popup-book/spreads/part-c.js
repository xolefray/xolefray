// part c: spreads 9-12 (japan, proposal, date, next). Styles in part-c.css, every rule scoped to its spread.
(() => {
  'use strict';

  /* ---------- helpers ---------- */
  // deterministic confetti so screenshots are stable
  const confetti = (seed, n, colors) => {
    let s = seed;
    const rnd = () => (s = (s * 9301 + 49297) % 233280) / 233280;
    let g = '';
    for (let i = 0; i < n; i++) {
      const x = (rnd() * 600).toFixed(1), y = (rnd() * 408).toFixed(1);
      const c = colors[i % colors.length], r = (2 + rnd() * 2.4).toFixed(1);
      g += `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" opacity=".7"/>`;
    }
    return `<svg class="cf" viewBox="0 0 600 408" aria-hidden="true">${g}</svg>`;
  };
  const sparkle = (x, y, s, f) =>
    `<path d="M${x} ${y - s}L${x + s * .25} ${y - s * .25}L${x + s} ${y}L${x + s * .25} ${y + s * .25}L${x} ${y + s}L${x - s * .25} ${y + s * .25}L${x - s} ${y}L${x - s * .25} ${y - s * .25}Z" fill="${f}"/>`;
  const flower = (x, y, r, c) => {
    let g = '';
    for (let i = 0; i < 5; i++) {
      const a = i * 2 * Math.PI / 5 - Math.PI / 2;
      g += `<circle cx="${(x + Math.cos(a) * r * .55).toFixed(1)}" cy="${(y + Math.sin(a) * r * .55).toFixed(1)}" r="${(r * .5).toFixed(1)}" fill="${c}" stroke="rgba(90,50,60,.22)" stroke-width="1"/>`;
    }
    return g + `<circle cx="${x}" cy="${y}" r="${(r * .27).toFixed(1)}" fill="#e9b44c"/>`;
  };
  const balloon = (x, y, rx, ry, fill, edge, bottom) => {
    const kn = y + ry;
    return `<path d="M${x} ${kn + 8}Q${x + 9} ${(kn + bottom) / 2} ${x - 2} ${bottom}" fill="none" stroke="#5a4a42" stroke-width="1.2"/>` +
      `<path d="M${x - 4} ${kn + 1}L${x + 4} ${kn + 1}L${x} ${kn + 9}Z" fill="${fill}" stroke="${edge}" stroke-width="1"/>` +
      `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${edge}" stroke-width="2"/>` +
      `<ellipse cx="${(x - rx * .38).toFixed(1)}" cy="${(y - ry * .4).toFixed(1)}" rx="${(rx * .17).toFixed(1)}" ry="${(ry * .26).toFixed(1)}" fill="#fff" opacity=".5"/>`;
  };
  const RED = '#d9534a', BLACK = '#2b2320', WHITE = '#fffaf2', WEDGE = '#3b2a20';

  /* =====================================================================
     SPREAD 9  japan
     ===================================================================== */
  const japanBackdrop = () => {
    const tree = tx => `<g transform="translate(${tx} 70)">
      <path d="M65 230Q63 170 58 132Q48 112 26 96M60 150Q84 124 104 106" fill="none" stroke="#6e4a35" stroke-width="11" stroke-linecap="round"/>
      ${[[30, 62, 26], [64, 34, 30], [102, 62, 28], [64, 80, 34], [18, 98, 20], [112, 98, 19]].map(([x, y, r]) =>
        `<circle cx="${x}" cy="${y}" r="${r}" fill="#f2a7b8" stroke="#d98aa0" stroke-width="1.5"/><circle cx="${(x - r * .3).toFixed(1)}" cy="${(y - r * .35).toFixed(1)}" r="${(r * .45).toFixed(1)}" fill="#fde3ea"/>`).join('')}
      </g>`;
    return `<svg viewBox="0 0 588 300" width="588" height="300">
      <defs><clipPath id="jp-lan"><ellipse cx="155" cy="200" rx="56" ry="62"/></clipPath></defs>
      ${tree(4)}${tree(454)}
      <g transform="translate(139 0)">
        <rect x="40" y="176" width="230" height="10" fill="#2c2320"/>
        <rect x="36" y="120" width="30" height="180" fill="#c9372c"/><rect x="58" y="120" width="8" height="180" fill="#a52a22"/>
        <rect x="244" y="120" width="30" height="180" fill="#c9372c"/><rect x="266" y="120" width="8" height="180" fill="#a52a22"/>
        <rect x="26" y="286" width="50" height="14" rx="3" fill="#8c8178"/><rect x="234" y="286" width="50" height="14" rx="3" fill="#8c8178"/>
        <rect x="10" y="112" width="290" height="14" rx="2" fill="#2c2320"/><rect x="10" y="112" width="290" height="3" fill="#6a5a52"/>
        <path d="M-16 112Q155-6 326 112L308 134Q155 40 -2 134Z" fill="#3a2f2c"/>
        <path d="M-4 120Q155 28 318 120M2 127Q155 44 312 127M8 134Q155 58 306 134" fill="none" stroke="#5a4a42" stroke-width="2"/>
        <path d="M-16 112Q155-6 326 112" fill="none" stroke="#6a5a52" stroke-width="3"/>
        <rect x="68" y="192" width="28" height="48" rx="3" fill="#1f1714" stroke="#e9b44c" stroke-width="2"/>
        <text x="82" y="232" text-anchor="middle" font-family="Amatic SC" font-weight="700" font-size="19" fill="#e9b44c" transform="rotate(-90 82 218)">TOKYO</text>
        <path d="M150 128L146 140M160 128L164 140" stroke="#2c2320" stroke-width="2.5"/>
        <rect x="128" y="136" width="54" height="10" rx="3" fill="#1c1412"/>
        <ellipse cx="155" cy="200" rx="56" ry="62" fill="#e0392b" stroke="#8c1f18" stroke-width="3"/>
        <g clip-path="url(#jp-lan)">
          <rect x="90" y="146" width="130" height="16" fill="#1c1412"/>
          <rect x="90" y="240" width="130" height="16" fill="#1c1412"/>
          <path d="M155 140Q120 200 155 262M155 140Q190 200 155 262M155 140V262" fill="none" stroke="#b02a20" stroke-width="2"/>
        </g>
        <path d="M155 262V276" stroke="#e9b44c" stroke-width="5" stroke-linecap="round"/>
        <circle cx="155" cy="281" r="5" fill="#e9b44c"/>
      </g>
    </svg>`;
  };
  const ramenSVG = `<svg viewBox="0 0 132 96" width="132" height="96" aria-hidden="true">
      <path d="M100 2L78 38M110 6L86 44" stroke="#c8a27a" stroke-width="3.5" stroke-linecap="round"/>
      <path d="M12 40H120Q116 88 66 90Q16 88 12 40Z" fill="#2f2622" stroke="#15100d" stroke-width="2"/>
      <path d="M16 60Q66 72 116 60" fill="none" stroke="#c9372c" stroke-width="5"/>
      <ellipse cx="66" cy="40" rx="54" ry="9" fill="#4a3a31"/>
      <ellipse cx="66" cy="41" rx="48" ry="6.5" fill="#e8b65a"/>
      <path d="M30 41q6-4 12 0t12 0t12 0t12 0t12 0" fill="none" stroke="#f6dc8e" stroke-width="2.4"/>
      <ellipse cx="46" cy="38" rx="7" ry="5" fill="#fff" stroke="#e0d2c0"/><circle cx="46" cy="38" r="2" fill="#f2a7b8"/>
      <ellipse cx="90" cy="38" rx="8" ry="4.5" fill="#f0cfa0" stroke="#c9a06a"/>
      <circle cx="78" cy="42" r="2" fill="#7cae5a"/><circle cx="84" cy="44" r="1.8" fill="#7cae5a"/><circle cx="60" cy="44" r="1.8" fill="#7cae5a"/>
    </svg>`;
  const sushiSVG = `<svg viewBox="0 0 152 66" width="152" height="66" aria-hidden="true">
      <ellipse cx="76" cy="50" rx="72" ry="13" fill="#f4ede0" stroke="#d6c8b0" stroke-width="1.5"/>
      <rect x="20" y="34" width="36" height="14" rx="7" fill="#fffdf6" stroke="#c9bca6"/>
      <rect x="18" y="25" width="40" height="13" rx="6" fill="#f2845c" stroke="#b5532f"/>
      <path d="M27 25V38M37 25V38M47 25V38" stroke="#fbd0b8" stroke-width="1.3"/>
      <rect x="66" y="34" width="36" height="14" rx="7" fill="#fffdf6" stroke="#c9bca6"/>
      <rect x="64" y="25" width="40" height="13" rx="6" fill="#b8323a" stroke="#7a1f25"/>
      <circle cx="126" cy="33" r="16" fill="#2b2420"/><circle cx="126" cy="33" r="11" fill="#fffdf6"/><circle cx="126" cy="33" r="4.5" fill="#f29aa8"/>
    </svg>`;
  const dangoSVG = `<svg viewBox="0 0 84 92" width="84" height="92" aria-hidden="true">
      <path d="M8 86L80 8" stroke="#d9b98a" stroke-width="4" stroke-linecap="round"/>
      <circle cx="30" cy="64" r="11" fill="#fffdf6" stroke="#c9bca6" stroke-width="1.5"/>
      <circle cx="46" cy="48" r="11" fill="#f2a7b8" stroke="#c9829a" stroke-width="1.5"/>
      <circle cx="62" cy="32" r="11" fill="#9cc56f" stroke="#5d8a40" stroke-width="1.5"/>
      <circle cx="27" cy="60" r="2.4" fill="#fff" opacity=".8"/><circle cx="43" cy="44" r="2.4" fill="#fff" opacity=".8"/><circle cx="59" cy="28" r="2.4" fill="#fff" opacity=".8"/>
    </svg>`;
  const queasyFace = `<svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">
      <circle cx="20" cy="20" r="18" fill="#a9d36b" stroke="#5d8a40" stroke-width="2"/>
      <path d="M11 17q3-3 6 0M23 17q3-3 6 0" fill="none" stroke="#3b2a20" stroke-width="2" stroke-linecap="round"/>
      <path d="M12 30q4-4 8 0t8 0" fill="none" stroke="#3b2a20" stroke-width="2" stroke-linecap="round"/>
      <path d="M34 4q-3 5 0 7q3-2 0-7z" fill="#8fd3f0"/>
    </svg>`;
  const japanStone = `<svg class="jp-svg" viewBox="0 0 600 408" aria-hidden="true">
      <defs><pattern id="jp-stone" width="56" height="30" patternUnits="userSpaceOnUse">
        <rect x="1" y="1" width="26" height="13" rx="4" fill="#ece0cb" stroke="#cdb99b" stroke-width="1.4"/>
        <rect x="29" y="1" width="26" height="13" rx="4" fill="#e5d6bd" stroke="#cdb99b" stroke-width="1.4"/>
        <rect x="15" y="16" width="26" height="13" rx="4" fill="#e9dcc5" stroke="#cdb99b" stroke-width="1.4"/>
        <rect x="43" y="16" width="26" height="13" rx="4" fill="#e3d3b8" stroke="#cdb99b" stroke-width="1.4"/>
      </pattern></defs>
      <rect x="0" y="160" width="600" height="248" fill="url(#jp-stone)"/>
      <rect x="0" y="152" width="600" height="11" fill="#c9b594"/>
      <rect x="0" y="163" width="600" height="6" fill="#00000012"/>
      ${[[70, 92, 0], [190, 110, 25], [330, 84, -20], [450, 120, 15], [540, 96, -35], [120, 60, 40], [380, 58, 10], [260, 230, -15]].map(([x, y, r]) =>
        `<path d="M0-6C5-3 5 4 0 6C-5 4-5-3 0-6Z" transform="translate(${x} ${y}) rotate(${r})" fill="#f2a7b8" opacity=".85"/>`).join('')}
    </svg>`;
  const japanRight = `<div class="jp-sky"></div>${japanStone}`;
  const japanLeft = `<div class="jp-stamp"><b>TOKYO</b><span>Japan</span></div>`;

  /* =====================================================================
     SPREAD 10  proposal
     ===================================================================== */
  const balloonCluster = (mirror) => {
    const X = x => (mirror ? 160 - x : x);
    return `<svg viewBox="0 0 160 240" width="160" height="240" aria-hidden="true">
      ${balloon(X(46), 72, 33, 40, RED, '#8f2f28', 236)}
      ${balloon(X(100), 52, 30, 37, BLACK, '#000', 236)}
      ${balloon(X(128), 108, 25, 31, WHITE, WEDGE, 236)}
    </svg>`;
  };
  const ringBoxSVG = `<svg viewBox="0 0 150 100" width="150" height="100" aria-hidden="true">
      <defs><linearGradient id="pp-gem" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#cfeaf7"/><stop offset="1" stop-color="#8fc3dd"/></linearGradient></defs>
      <path d="M20 50L130 50L120 18L10 18Z" fill="#a52d26" stroke="#5e1915" stroke-width="2"/>
      <rect x="22" y="22" width="106" height="5" fill="#c9423a" opacity=".6"/>
      <rect x="24" y="40" width="102" height="12" rx="3" fill="#f7e7c9"/>
      <ellipse cx="75" cy="44" rx="24" ry="9" fill="none" stroke="#9a6f22" stroke-width="8"/>
      <ellipse cx="75" cy="44" rx="24" ry="9" fill="none" stroke="#e9b44c" stroke-width="5"/>
      <path d="M62 10L88 10L100 22L75 36L50 22Z" fill="url(#pp-gem)" stroke="#6f9fbe" stroke-width="1.5"/>
      <path d="M50 22H100M62 10L70 22L80 22L88 10M70 22L75 36L80 22" fill="none" stroke="#6f9fbe" stroke-width="1.2"/>
      <rect x="20" y="50" width="110" height="46" rx="5" fill="#c93b33" stroke="#7a221c" stroke-width="2"/>
      <rect x="70" y="50" width="10" height="46" fill="#e9b44c"/>
      <rect x="20" y="50" width="110" height="6" fill="#e0574c"/>
      <path d="M75 1V5M46 6L49 9M104 6L101 9M40 22L44 22M110 22L106 22" stroke="#e9b44c" stroke-width="2" stroke-linecap="round"/>
      ${sparkle(20, 14, 7, '#e9b44c')}${sparkle(130, 12, 6, '#e9b44c')}${sparkle(140, 46, 5, '#e9b44c')}${sparkle(10, 46, 4, '#e9b44c')}
    </svg>`;
  const cakeSVG = `<svg viewBox="0 0 140 110" width="140" height="110" aria-hidden="true">
      <ellipse cx="70" cy="104" rx="66" ry="6" fill="#efe2c8" stroke="#cdbb9d"/>
      <rect x="16" y="70" width="108" height="32" rx="6" fill="#fbe3ea" stroke="#d98aa0" stroke-width="1.5"/>
      <rect x="34" y="44" width="72" height="28" rx="6" fill="#fff8f0" stroke="#d6c8b0" stroke-width="1.5"/>
      ${[24, 40, 56, 72, 88, 104, 120].map(x => `<circle cx="${x}" cy="72" r="6" fill="#fbe3ea" stroke="#d98aa0" stroke-width="1"/>`).join('')}
      ${[42, 56, 70, 84, 98].map(x => `<circle cx="${x}" cy="46" r="5" fill="#fff8f0" stroke="#d6c8b0" stroke-width="1"/>`).join('')}
      <circle cx="30" cy="92" r="4" fill="#d9534a"/><circle cx="110" cy="92" r="4" fill="#d9534a"/><circle cx="70" cy="58" r="4" fill="#9a8fc0"/>
      <rect x="52" y="24" width="6" height="22" rx="2" fill="#d9534a"/>
      <rect x="67" y="24" width="6" height="22" rx="2" fill="#2b2320"/>
      <rect x="82" y="24" width="6" height="22" rx="2" fill="#fff" stroke="#c9bca6"/>
      <path d="M55 22q-5-7 0-12q5 5 0 12z" fill="#e9b44c"/><path d="M70 22q-5-7 0-12q5 5 0 12z" fill="#e9b44c"/><path d="M85 22q-5-7 0-12q5 5 0 12z" fill="#e9b44c"/>
    </svg>`;

  /* =====================================================================
     SPREAD 11  date
     ===================================================================== */
  const archSVG = () => {
    const cx = 180, cy = 140, R = 130;
    let s = `<path d="M50 300V140A130 130 0 0 1 310 140V300" fill="none" stroke="#c9b596" stroke-width="30"/>`;
    s += `<path d="M50 300V140A130 130 0 0 1 310 140V300" fill="none" stroke="#fbf5e6" stroke-width="24"/>`;
    for (let i = 0; i <= 16; i++) {
      const t = Math.PI + i * Math.PI / 16;
      const deg = t * 180 / Math.PI + 90;
      const out = i % 2 === 0;
      const rr = R + (out ? 22 : -22);
      s += `<ellipse cx="${(cx + rr * Math.cos(t)).toFixed(1)}" cy="${(cy + rr * Math.sin(t)).toFixed(1)}" rx="11" ry="4.5" fill="#7cae5a" transform="rotate(${(deg + (out ? 25 : -25)).toFixed(1)} ${(cx + rr * Math.cos(t)).toFixed(1)} ${(cy + rr * Math.sin(t)).toFixed(1)})"/>`;
    }
    [1, 3, 5, 7, 9, 11, 13, 15].forEach(i => {
      const t = Math.PI + i * Math.PI / 16;
      const x = cx + (R + 2) * Math.cos(t), y = cy + (R + 2) * Math.sin(t);
      s += flower(x, y, 15, i % 4 === 1 ? '#f2a7b8' : '#b9aed6');
    });
    // column bases
    s += `<rect x="30" y="286" width="40" height="14" rx="3" fill="#d9c7a3"/><rect x="290" y="286" width="40" height="14" rx="3" fill="#d9c7a3"/>`;
    return `<svg viewBox="0 0 360 300" width="360" height="300" aria-hidden="true">${s}</svg>`;
  };
  const calendarHTML = () => {
    const H = ['M', 'T', 'W', 'T', 'F', 'S', 'S'].map(h => `<span class="dh">${h}</span>`).join('');
    let D = '';
    for (let d = 1; d <= 28; d++) {
      const cls = d === 6 ? ' hi' : d === 7 ? ' x' : '';
      const heart = d === 6 ? `<svg class="hrt" viewBox="0 0 20 18" aria-hidden="true"><path d="M10 17L2.5 9.6C-.4 6.8.9 1.5 5.2 1.5c2 0 3.6 1.3 4.8 3 1.2-1.7 2.8-3 4.8-3 4.3 0 5.6 5.3 2.7 8.1z" fill="#d9534a"/></svg>` : '';
      D += `<span class="d${cls}">${d}${heart}</span>`;
    }
    return `<div class="cal"><div class="cal-top">FEBRUARY 2027</div><div class="cal-grid">${H}${D}</div></div>` +
      `<div class="note pink cal-note">a Sunday party? nope!</div>`;
  };
  const ringsSVG = `<svg viewBox="0 0 200 100" width="200" height="100" aria-hidden="true">
      <defs>
        <linearGradient id="dt-gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff3c4"/><stop offset=".45" stop-color="#e9b44c"/><stop offset="1" stop-color="#a87422"/></linearGradient>
        <clipPath id="dt-top"><rect x="0" y="0" width="200" height="50"/></clipPath>
      </defs>
      ${[80, 120].map(cx => `<circle cx="${cx}" cy="50" r="34" fill="none" stroke="#8a5f1c" stroke-width="13"/><circle cx="${cx}" cy="50" r="34" fill="none" stroke="url(#dt-gold)" stroke-width="9"/>`).join('')}
      <g clip-path="url(#dt-top)"><circle cx="80" cy="50" r="34" fill="none" stroke="#8a5f1c" stroke-width="13"/><circle cx="80" cy="50" r="34" fill="none" stroke="url(#dt-gold)" stroke-width="9"/></g>
      <path d="M62 30A24 24 0 0 1 74 20" fill="none" stroke="#fff" stroke-width="2" opacity=".7" stroke-linecap="round"/>
      <path d="M102 80A24 24 0 0 1 114 70" fill="none" stroke="#fff" stroke-width="2" opacity=".7" stroke-linecap="round"/>
    </svg>`;

  /* =====================================================================
     SPREAD 12  next
     ===================================================================== */
  const timelineSVG = () => {
    const stops = [[70, 352, 'coworkers', 'up'], [175, 334, 'classmates', 'down'], [285, 362, 'dog parents', 'up'], [395, 338, 'homeowners', 'down'], [505, 358, 'husband &amp; wife', 'up']];
    const icons = [
      `<path d="M-4-12L0-4L4-12" fill="none" stroke="#2f7fc1" stroke-width="2"/><rect x="-8" y="-5" width="16" height="15" rx="2" fill="#2f7fc1"/><circle cx="0" cy="0" r="3" fill="#fff"/><path d="M-5 8Q0 2 5 8Z" fill="#fff"/>`,
      `<path d="M-12-3L0-9L12-3L0 3Z" fill="${WEDGE}"/><path d="M-7 0V6Q0 10 7 6V0" fill="${WEDGE}"/><path d="M12-3V6" stroke="#e9b44c" stroke-width="2"/><circle cx="12" cy="7" r="2" fill="#e9b44c"/>`,
      `<ellipse cx="0" cy="3" rx="6" ry="5" fill="#e8823a"/><circle cx="-6" cy="-4" r="2.6" fill="#e8823a"/><circle cx="-2" cy="-8" r="2.6" fill="#e8823a"/><circle cx="2" cy="-8" r="2.6" fill="#e8823a"/><circle cx="6" cy="-4" r="2.6" fill="#e8823a"/>`,
      `<path d="M-12 0L0-11L12 0Z" fill="#d9534a"/><rect x="-9" y="0" width="18" height="11" fill="#f7efdf" stroke="#7a5236" stroke-width="1"/><rect x="-2" y="4" width="4" height="7" fill="#7a5236"/>`,
      `<circle cx="-5" cy="0" r="6" fill="none" stroke="#e9b44c" stroke-width="3"/><circle cx="5" cy="0" r="6" fill="none" stroke="#e9b44c" stroke-width="3"/>`
    ];
    let g = '';
    stops.forEach(([x, y, label, pos], i) => {
      g += `<circle cx="${x}" cy="${y}" r="20" fill="#fffaf1" stroke="#7a5236" stroke-width="2.5"/>`;
      g += `<g transform="translate(${x} ${y})">${icons[i]}</g>`;
      const ty = pos === 'up' ? y - 30 : y + 42;
      g += `<text x="${x}" y="${ty}" text-anchor="middle" font-family="Caveat" font-weight="600" font-size="22" fill="#4a3426">${label}</text>`;
    });
    return `<svg class="tl" viewBox="0 0 600 408" aria-hidden="true">
      <path d="M10 368Q40 340 70 352T175 334T285 362T395 338T505 358T590 340" fill="none" stroke="#c9b08a" stroke-width="26" stroke-linecap="round"/>
      <path d="M10 368Q40 340 70 352T175 334T285 362T395 338T505 358T590 340" fill="none" stroke="#f3e7cf" stroke-width="20" stroke-linecap="round"/>
      <path d="M10 368Q40 340 70 352T175 334T285 362T395 338T505 358T590 340" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="6 7"/>
      ${g}
    </svg>`;
  };
  const endpaperRight = `<svg class="jp-svg" viewBox="0 0 600 408" aria-hidden="true">
      <defs><pattern id="sp12-end" width="80" height="80" patternUnits="userSpaceOnUse">
        <path transform="translate(14 14) scale(1.1)" d="M0 3C-2 1-6-1-6-4C-6-7-2-7 0-4C2-7 6-7 6-4C6-1 2 1 0 3Z" fill="#f0b9c8"/>
        <g transform="translate(56 50) rotate(15)" fill="#d6cdea"><ellipse cx="0" cy="3" rx="4.5" ry="3.6"/><circle cx="-5" cy="-1" r="1.8"/><circle cx="-1.8" cy="-4" r="1.8"/><circle cx="1.8" cy="-4" r="1.8"/><circle cx="5" cy="-1" r="1.8"/></g>
        <g transform="translate(40 16) rotate(-12)" fill="#f0b9c8"><ellipse cx="0" cy="3" rx="4.5" ry="3.6"/><circle cx="-5" cy="-1" r="1.8"/><circle cx="-1.8" cy="-4" r="1.8"/><circle cx="1.8" cy="-4" r="1.8"/><circle cx="5" cy="-1" r="1.8"/></g>
        <path transform="translate(66 62) scale(.9)" d="M0 3C-2 1-6-1-6-4C-6-7-2-7 0-4C2-7 6-7 6-4C6-1 2 1 0 3Z" fill="#d6cdea"/>
      </pattern></defs>
      <rect width="600" height="408" fill="#fbe6ec"/>
      <rect width="600" height="408" fill="url(#sp12-end)"/>
      <rect x="14" y="14" width="572" height="380" rx="6" fill="none" stroke="#e7b9c8" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>
    </svg>`;

  /* =====================================================================
     SPREADS
     ===================================================================== */
  PopupBook.addSpread({
    id: 'japan',
    chapter: 'Chapter 8',
    title: 'Japan!',
    story: '<p>For our two-year anniversary, we traveled to Japan, where another unforgettable chapter began. We tried so much food &mdash; and that&rsquo;s when Brian was supposed to propose&hellip;</p><p>&hellip;but Marlin got food poisoning!</p>',
    storyOn: 'left',
    captionExtra: '<p>The plan: propose in Japan. The reality: food poisoning. Plan B coming up&hellip;</p>',
    left: `${japanLeft}`,
    right: japanRight,
    pops: [
      { x: 606, y: 175, w: 588, h: 300, d: 0, html: japanBackdrop() },
      { x: 782, y: 305, w: 236, h: 190, d: .35, stand: 76, html: `<figure class="photo fill tape" style="--rot:-2deg"><img src="assets/img/japan.jpg" alt="Brian and Marlin in front of the big red temple gate in Tokyo"><figcaption>2-year anniversary</figcaption></figure>` },
      { x: 620, y: 392, w: 132, h: 96, d: .6, html: ramenSVG },
      { x: 762, y: 396, w: 152, h: 66, d: .7, html: sushiSVG },
      { x: 935, y: 398, w: 84, h: 92, d: .8, html: dangoSVG },
      { type: 'flap', x: 1040, y: 398, w: 160, h: 92, d: .9, hint: 'lift me!', label: 'Lift the flap: food poisoning',
        html: `<div class="note jp-note">The plan: propose in Japan!</div>`,
        under: `<div class="jp-under">${queasyFace}<p>...then: food poisoning.</p></div>` }
    ]
  });

  PopupBook.addSpread({
    id: 'proposal',
    chapter: 'Chapter 9',
    title: 'The Question',
    storyStyle: 'bottom:196px',
    story: '<p>So on her birthday, he got down on one knee and asked her to spend forever with him &mdash; in front of her and his family.</p>',
    storyOn: 'right',
    sfx: 'sparkle',
    left: `${confetti(7, 60, ['#d9534a', '#e9b44c', '#2f7fc1', '#f2a7b8'])}`,
    right: `${confetti(11, 40, ['#e9b44c', '#f2a7b8', '#9a8fc0'])}
      <div class="ys-wrap">
        <div class="ys">She said YES!</div>
        <svg class="ys-sp" viewBox="0 0 600 180" aria-hidden="true">
          <path d="M120 150Q300 166 480 148" fill="none" stroke="#e9b44c" stroke-width="5" stroke-linecap="round" opacity=".85"/>
          ${sparkle(64, 40, 16, '#e9b44c')}${sparkle(540, 34, 14, '#e9b44c')}${sparkle(92, 150, 10, '#d9534a')}${sparkle(520, 146, 11, '#d9534a')}${sparkle(300, 10, 9, '#e9b44c')}
          <path d="M40 74l-10-4M44 88l-12 2M562 80l10-4M556 94l12 2M300 24v-8" stroke="#e9b44c" stroke-width="3" stroke-linecap="round"/>
        </svg>
      </div>`,
    pops: [
      { x: 80, y: 84, w: 440, h: 74, d: .1, html: `<div class="banner" style="--c:${RED};inset:0;font-size:50px">Happy Birthday</div>` },
      { x: 0, y: 185, w: 160, h: 240, d: .25, sway: true, html: balloonCluster(false) },
      { x: 440, y: 185, w: 160, h: 240, d: .3, html: balloonCluster(true) },
      { x: 205, y: 300, w: 190, h: 230, d: .45, stand: 78, html: `<figure class="photo fill tape" style="--rot:2deg"><img src="assets/img/proposal.jpg" alt="Brian on one knee with the ring at Marlin's birthday party"><figcaption>She said yes!</figcaption></figure>` },
      { x: 22, y: 402, w: 184, h: 122, d: .75, html: ringBoxSVG },
      { x: 398, y: 404, w: 172, h: 135, d: .85, html: cakeSVG }
    ]
  });

  PopupBook.addSpread({
    id: 'date',
    chapter: 'Chapter 10',
    title: 'Save the Date',
    story: '<p>And now, after three years together, we&rsquo;re finally making it official in a whole new way!</p><p>On <b>February 6, 2027</b>, we&rsquo;ll be saying &ldquo;I do.&rdquo; We originally wanted February 7, our anniversary, but apparently celebrating on a Sunday wasn&rsquo;t everyone&rsquo;s idea of a good party!</p>',
    storyOn: 'left',
    sfx: 'sparkle',
    left: confetti(21, 60, ['#f2a7b8', '#9a8fc0', '#e9b44c', '#5fb39b']),
    right: confetti(33, 50, ['#f2a7b8', '#9a8fc0', '#e9b44c']),
    pops: [
      { x: 720, y: 170, w: 360, h: 300, d: .05, html: archSVG() },
      { x: 676, y: 302, w: 236, h: 280, d: .3, stand: 78, html: calendarHTML() },
      { x: 936, y: 296, w: 176, h: 225, d: .4, stand: 78, html: `<figure class="photo fill tape" style="--rot:2deg"><img src="assets/img/beach.jpg" alt="The couple in white at the beach"><figcaption>Feb 6, 2027</figcaption></figure>` },
      { x: 776, y: 400, w: 248, h: 124, d: .7, html: ringsSVG }
    ]
  });

  PopupBook.addSpread({
    id: 'next',
    chapter: 'Our story so far',
    title: 'To Be Continued&hellip;',
    story: '<p>From Walmart coworkers to college classmates, dog parents, homeowners, and now husband and wife, our story has been full of unexpected turns, laughter, and a little bit of fate.</p><p><b>We can&rsquo;t wait to celebrate the next chapter with you!</b></p><p>Love, Brian &amp; Marlin</p>',
    storyOn: 'left',
    focus: 'right',
    storyStyle: 'bottom:120px',
    left: timelineSVG(),
    right: endpaperRight,
    pops: [
      { x: 606, y: 200, w: 580, h: 190, d: .05, html: `<svg viewBox="0 0 580 190" width="580" height="190" aria-hidden="true">
          ${balloon(40, 72, 24, 29, '#e8823a', '#9a4f1c', 186)}
          ${balloon(78, 50, 21, 26, '#5fb39b', '#2f6f5e', 186)}
          ${balloon(64, 112, 19, 24, '#9a8fc0', '#5b5088', 186)}
          ${balloon(540, 72, 24, 29, '#d9534a', '#8f2f28', 186)}
          ${balloon(502, 50, 21, 26, '#e9b44c', '#8a6218', 186)}
          ${balloon(516, 112, 19, 24, '#f2a7b8', '#a85a70', 186)}
        </svg>` },
      { x: 710, y: 84, w: 380, h: 56, d: .15, html: `<div class="banner" style="--c:#7d70a8;inset:0;font-size:40px">Our family</div>` },
      { x: 700, y: 310, w: 175, h: 230, d: .35, sway: true, html: `<div class="sticker" style="inset:0 0 40px 0"><img src="assets/img/oliver.webp" alt="Oliver"></div><div class="nametag">Oliver</div>` },
      { x: 905, y: 330, w: 150, h: 142, d: .5, bob: true, html: `<div class="sticker" style="inset:0 0 34px 0"><img src="assets/img/cherry.webp" alt="Cherry"></div><div class="nametag">Cherry</div>` },
      { x: 640, y: 398, w: 520, h: 56, d: .75, html: `<div class="banner" style="--c:${RED};inset:0;font-size:34px">See you on February 6, 2027!</div>` }
    ]
  });
})();
