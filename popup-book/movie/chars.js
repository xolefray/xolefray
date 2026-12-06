/* Paper-cut character rig for the pop-up movie.
   Cast.make(who, outfit) -> { el, w, h, parts, pose(p) }
   Humans share one front-view skeleton (130 x 230 units, feet at the bottom centre).
   Every part is a <g data-part="..."> rotated about a fixed joint, so poses are just angles.

   Human pose p (all optional):
     armL, armR   degrees raised OUTWARD from hanging (0 = down, 90 = straight out sideways, 165 = up high,
                  negative = swung in across the body). L = viewer's left.
     legL, legR   leg swing in degrees (+ = foot moves outward/left for L, outward/right for R)
     liftL, liftR 0..1 lift that foot off the ground (stepping). Walking = alternate lifts + bob (see Cast.walk)
     lean         whole-body tilt in degrees about the feet (+ = clockwise)
     head         head tilt in degrees (+ = clockwise)
     look         -1..1 eyes look left/right
     mouth        'smile' | 'grin' | 'o' | 'flat' | 'sick' | 'kiss'
     blink        0..1 (1 = eyes closed)
     blush        0..1 extra blush
     kneel        0..1 drop onto one knee (proposal)
     sit          0..1 sit down: the body lowers and the legs bend with the feet on the floor (give them a bench/seat)
     bob          px vertical offset (negative = up)
     flip         true = mirror (face the other way)
     prop         right-hand prop: 'phone' | 'ringbox' | 'popcorn' | 'sandwich' | 'bouquet' | 'heart' |
                  'keys' | 'ticket' | 'camera' | null
     box          true = carrying a moving box in front with both arms

   Dog pose p (side view, faces RIGHT by default; dogs: 'oliver', 'cherry'; all fields optional):
     walk         0..1 trot phase (use Cast.trot(t)). undefined = standing with straight legs.
                  Front pair and back pair swing in opposite phase, +/-22 deg about hip/shoulder, feet lift on the forward swing.
     bob          px vertical offset of the whole dog (negative = up). Feet stay on the ground.
     tail         deg about the tail base (+ = tail lifts/rises, - = droops). Rest = drawn tail.
     head         deg tilt about the neck (+ = nose dips, - = nose raised)
     mouth        'open' (long pink tongue) | 'closed'
     sit          0..1 rear lowers, hind legs fold, chest stays up (head kept upright)
     flip         true = mirror (face LEFT)
*/
(() => {
  const INK = '#3b2a20';
  const defs = {};
  const S = 'stroke="' + INK + '" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"';
  const LEO = '#c79a62', LEO_DARK = '#5a2f14';

  /* ---------- shared human geometry ---------- */
  const SIT_DROP = 42;                                             // how far the body lowers when seated (sit: 1)
  const H = { w: 130, h: 230, cx: 65, hipY: 142, hipL: 54, hipR: 76, shY: 88, shL: 41, shR: 89, neck: [65, 72], headC: [65, 44] };

  // irregular rosette (leopard spot) centred on x,y; seed makes the shape vary but stay deterministic
  const blob = (x, y, r, seed) => {
    const n = 7, pts = [];
    for (let k = 0; k < n; k++) {
      const a = k / n * Math.PI * 2 + seed * 0.7;
      const rr = r * (0.72 + 0.4 * Math.abs(Math.sin(seed * 3.1 + k * 2.3)));
      pts.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.8]);
    }
    const f = v => v.toFixed(2), mid = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
    const m0 = mid(pts[n - 1], pts[0]);
    let d = `M${f(m0[0])} ${f(m0[1])}`;
    for (let k = 0; k < n; k++) { const m = mid(pts[k], pts[(k + 1) % n]); d += `Q${f(pts[k][0])} ${f(pts[k][1])} ${f(m[0])} ${f(m[1])}`; }
    return `<path d="${d}Z" fill="${LEO_DARK}"/><circle cx="${f(x)}" cy="${f(y)}" r="${f(r * 0.32)}" fill="${LEO}"/>`;
  };
  const leopard = pts => pts.map(p => blob(p[0], p[1], p[2], p[3])).join('');
  // sherpa fluff: small scallop arcs on a grid
  const fluff = (xs, ys, dx = 5) => ys.flatMap((y, i) => xs.map(x => [x + (i % 2 ? dx : 0), y]))
    .map(([x, y]) => `<path d="M${x - 2.6} ${y} q1.3 -2.6 2.6 0 q1.3 -2.6 2.6 0" fill="none" stroke="#5a5a62" stroke-width="1.1" stroke-linecap="round"/>`).join('');

  function face(o) {
    const brows = o.brows || '#2a1d17';
    return `
      <g data-part="eyes">
        <ellipse cx="55" cy="46" rx="3.4" ry="4.3" fill="#2a1d17"/><circle cx="56.2" cy="44.6" r="1.2" fill="#fff"/>
        <ellipse cx="75" cy="46" rx="3.4" ry="4.3" fill="#2a1d17"/><circle cx="76.2" cy="44.6" r="1.2" fill="#fff"/>
      </g>
      <g data-part="lids" style="display:none"><path d="M51 46 Q55 49 59 46M71 46 Q75 49 79 46" fill="none" ${S}/></g>
      <path d="M50 38.5 Q55 36 60 38M70 38 Q75 36 80 38.5" fill="none" stroke="${brows}" stroke-width="${o.browW || 2.4}" stroke-linecap="round"/>
      <path d="M64 50 Q66 54 63.5 55" fill="none" stroke="#9c6446" stroke-width="1.6" stroke-linecap="round"/>
      <g data-part="blush" opacity=".45"><ellipse cx="48" cy="54" rx="5" ry="3" fill="#f08a8a"/><ellipse cx="82" cy="54" rx="5" ry="3" fill="#f08a8a"/></g>
      ${o.extraFace || ''}
      <g data-part="m-smile"><path d="M57 59 Q65 66 73 59" fill="none" stroke="#7a3328" stroke-width="2.4" stroke-linecap="round"/></g>
      <g data-part="m-grin" style="display:none"><path d="M56 58 Q65 70 74 58 Z" fill="#7a3328" ${S}/><path d="M58.5 59 L71.5 59 L70 61 L60 61Z" fill="#fff"/></g>
      <g data-part="m-o" style="display:none"><ellipse cx="65" cy="61" rx="4" ry="5" fill="#7a3328" ${S}/></g>
      <g data-part="m-flat" style="display:none"><path d="M59 61 L71 61" stroke="#7a3328" stroke-width="2.4" stroke-linecap="round"/></g>
      <g data-part="m-sick" style="display:none"><path d="M56 61 q3 -3 6 0 t6 0 t6 0" fill="none" stroke="#5b7a35" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="65" cy="50" rx="22" ry="16" fill="#8fd16a" opacity=".28"/></g>
      <g data-part="m-kiss" style="display:none"><path d="M62 58 q4 -2 5 1 q-1 3 -5 1 q4 0 5 3 q-1 2 -5 0" fill="#d65a5a" ${S}/></g>`;
  }

  // outfit: { shirt, sleeve, pants, shoes, shoeSole, legSkin(bool), extraTorso, collar, skirt, longSkirt, longTop,
  //           shortSleeve, bareArms(bool), sleeveExtra(x)->svg, legExtra(x)->svg }
  function human(c, outfitName, opts) {
    const o = c.outfits[outfitName] || c.outfits[c.defaultOutfit];
    const skin = c.skin, skinD = c.skinDark;
    const legFill = o.legSkin ? skin : o.pants;
    const leg = (x, part) => `
      <g data-part="${part}">
        <path d="M${x - 9.5} ${H.hipY - 4} L${x + 9.5} ${H.hipY - 4} L${x + 8.5} 218 L${x - 8.5} 218 Z" fill="${legFill}" ${S}/>
        ${o.legExtra ? o.legExtra(x) : ''}
        <path d="M${x - 12} 230 Q${x - 13} 216 ${x} 215 Q${x + 13} 216 ${x + 13} 226 L${x + 13} 230 Z" fill="${o.shoes}" ${S}/>
        ${o.shoeSole ? `<path d="M${x - 12} 227 L${x + 13} 227" stroke="${o.shoeSole}" stroke-width="2.4"/>` : ''}
      </g>`;
    const F = 230 - SIT_DROP;                                     // floor line (body-local) when fully seated
    const sitLeg = x => `
      <g>
        <path d="M${x - 8.5} ${H.hipY + 6} L${x + 8.5} ${H.hipY + 6} L${x + 8} ${F - 12} L${x - 8} ${F - 12} Z" fill="${legFill}" ${S}/>
        <rect x="${x - 10.5}" y="${H.hipY - 8}" width="21" height="24" rx="9" fill="${legFill}" ${S}/>
        <path d="M${x - 5} ${H.hipY + 11} Q${x} ${H.hipY + 14} ${x + 5} ${H.hipY + 11}" fill="none" stroke="${INK}" stroke-width="1.2" opacity=".45"/>
        <path d="M${x - 12} ${F} Q${x - 13} ${F - 14} ${x} ${F - 15} Q${x + 13} ${F - 14} ${x + 13} ${F - 4} L${x + 13} ${F} Z" fill="${o.shoes}" ${S}/>
        ${o.shoeSole ? `<path d="M${x - 12} ${F - 3} L${x + 13} ${F - 3}" stroke="${o.shoeSole}" stroke-width="2.4"/>` : ''}
      </g>`;
    const shortArm = o.shortSleeve && !o.bareArms;
    const arm = (x, part, flip) => `
      <g data-part="${part}">
        <rect x="${x - 7.5}" y="${H.shY - 6}" width="15" height="${shortArm ? 30 : 58}" rx="7.5" fill="${o.bareArms ? skin : o.sleeve}" ${S}/>
        ${shortArm ? `<rect x="${x - 6}" y="${H.shY + 20}" width="12" height="34" rx="6" fill="${skin}" ${S}/>` : ''}
        ${o.sleeveExtra ? o.sleeveExtra(x) : ''}
        <circle cx="${x}" cy="${H.shY + 58}" r="7.5" fill="${skin}" ${S}/>
        ${flip ? '' : `<g data-part="hand-props" transform="translate(${x} ${H.shY + 58})">${props()}</g>`}
      </g>`;
    return `
      <g data-part="root"><g data-part="body">
        <g data-part="hairBack">${c.hairBack || ''}</g>
        <g data-part="legs">${leg(H.hipL, 'legL')}${leg(H.hipR, 'legR')}</g>
        <g data-part="sitLegs" style="display:none">${sitLeg(H.hipL)}${sitLeg(H.hipR)}</g>
        ${o.skirt || ''}
        <g data-part="torso">
          <path d="M40 89 Q40 79 49 78 L81 78 Q90 79 90 89 L88 ${o.longTop ? 152 : 148} L42 ${o.longTop ? 152 : 148} Z" fill="${o.shirt}" ${S}/>
          ${o.extraTorso || ''}
        </g>
        ${o.longSkirt || ''}
        <rect x="58" y="62" width="14" height="20" rx="4" fill="${skinD}" ${S}/>
        ${o.collar || ''}
        <g data-part="armL">${arm(H.shL, 'armL-in', true)}</g>
        <g data-part="armR">${arm(H.shR, 'armR-in', false)}</g>
        <g data-part="boxprop" style="display:none">
          <rect x="37" y="104" width="56" height="40" rx="3" fill="#c9965c" ${S}/><path d="M37 116 L93 116M65 104 L65 116" stroke="${INK}" stroke-width="2"/>
          <rect x="52" y="122" width="26" height="10" fill="#f7efdf" opacity=".85"/>
          <circle cx="38" cy="124" r="7.5" fill="${skin}" ${S}/><circle cx="92" cy="124" r="7.5" fill="${skin}" ${S}/>
        </g>
        <g data-part="head">
          <circle cx="39" cy="47" r="6" fill="${skin}" ${S}/><circle cx="91" cy="47" r="6" fill="${skin}" ${S}/>
          ${c.facePath ? `<path d="${c.facePath}" fill="${skin}" ${S}/>` : `<ellipse cx="65" cy="44" rx="26" ry="29" fill="${skin}" ${S}/>`}
          ${face(c)}
          ${c.hairFront || ''}
          ${c.headExtra || ''}
        </g>
      </g></g>`;
  }

  function props() {
    return `
      <g data-prop="phone" style="display:none"><rect x="-6" y="-14" width="12" height="20" rx="2.5" fill="#222" ${S}/><rect x="-4" y="-11.5" width="8" height="13" fill="#6fb6e8"/></g>
      <g data-prop="ringbox" style="display:none"><rect x="-10" y="-8" width="20" height="13" rx="2" fill="#c0392b" ${S}/><path d="M-10 -8 L-8 -20 L8 -20 L10 -8 Z" fill="#a52d22" ${S}/><circle cx="0" cy="-12" r="4.5" fill="none" stroke="#e9b44c" stroke-width="2.4"/><path d="M-3 -19 L0 -23 L3 -19 L0 -16Z" fill="#d6f1ff" stroke="#7fb3d0" stroke-width="1"/></g>
      <g data-prop="popcorn" style="display:none"><path d="M-12 -18 L12 -18 L9 8 L-9 8 Z" fill="#fff" ${S}/><path d="M-6 -18 L-4.5 8M0 -18 L0 8M6 -18 L4.5 8" stroke="#d9534a" stroke-width="3.2"/><circle cx="-7" cy="-21" r="5" fill="#fff6d6" ${S}/><circle cx="1" cy="-24" r="5.5" fill="#fff6d6" ${S}/><circle cx="8" cy="-20" r="4.5" fill="#fff6d6" ${S}/></g>
      <g data-prop="sandwich" style="display:none"><path d="M-13 -4 L13 -4 L0 -18 Z" fill="#f2d49b" ${S}/><path d="M-11 -6 L11 -6" stroke="#7cae5a" stroke-width="3"/></g>
      <g data-prop="bouquet" style="display:none"><path d="M-4 6 L0 -10 L4 6Z" fill="#7cae5a" ${S}/><circle cx="-6" cy="-14" r="6" fill="#f2a7b8" ${S}/><circle cx="6" cy="-14" r="6" fill="#fff" ${S}/><circle cx="0" cy="-22" r="6" fill="#9a8fc0" ${S}/></g>
      <g data-prop="book" style="display:none"><rect x="-10" y="-16" width="20" height="24" rx="2" fill="#3f7fd1" ${S}/><path d="M-6 -16 V8" stroke="${INK}" stroke-width="1.4"/><rect x="-3" y="-10" width="10" height="5" fill="#fff" opacity=".85"/></g>
      <g data-prop="ramen" style="display:none"><path d="M-15 -8 H15 Q13 8 0 9 Q-13 8 -15 -8 Z" fill="#d9534a" ${S}/><path d="M-12 -8 Q-6 -14 0 -9 Q6 -14 12 -8" fill="#f6e3a1" ${S}/><path d="M4 -10 L16 -26 M8 -9 L20 -24" stroke="#7a5236" stroke-width="2.2" stroke-linecap="round"/></g>
      <g data-prop="heart" style="display:none"><path d="M0 4 C-14 -6 -10 -20 0 -12 C10 -20 14 -6 0 4Z" fill="#d9534a" ${S}/></g>
      <g data-prop="keys" style="display:none">
        <circle cx="0" cy="-10" r="3.2" fill="none" stroke="#9aa3ad" stroke-width="1.8"/>
        <path d="M0 -17 C-5 -22 -8 -18 0 -12 C8 -18 5 -22 0 -17 Z" fill="#e0524f" ${S}/>
        <path d="M-3 -6 L-3 10" stroke="${INK}" stroke-width="4.6" stroke-linecap="round"/><path d="M-3 -6 L-3 10" stroke="#d5dbe2" stroke-width="2.2" stroke-linecap="round"/>
        <circle cx="-3" cy="-6" r="3" fill="#d5dbe2" ${S}/><path d="M-3 7 H-7 M-3 10 H-6" stroke="${INK}" stroke-width="1.6"/>
        <path d="M3 -6 L3 6" stroke="${INK}" stroke-width="4.6" stroke-linecap="round"/><path d="M3 -6 L3 6" stroke="#d5dbe2" stroke-width="2.2" stroke-linecap="round"/>
        <circle cx="3" cy="-6" r="3" fill="#d5dbe2" ${S}/><path d="M3 3 H7" stroke="${INK}" stroke-width="1.6"/>
      </g>
      <g data-prop="ticket" style="display:none">
        <rect x="-13" y="-7" width="26" height="13" rx="2" fill="#e8664a" ${S}/>
        <path d="M5 -6 V5" stroke="#fff6e6" stroke-width="1.4" stroke-dasharray="2 1.6"/>
        <rect x="-10" y="-3" width="11" height="1.8" fill="#fff6e6"/><rect x="-10" y="1" width="8" height="1.6" fill="#fff6e6"/>
        <text x="-1" y="-1" font-size="4" font-family="Kalam,sans-serif" font-weight="700" fill="#fff6e6" text-anchor="middle">CINEMA</text>
      </g>
      <g data-prop="camera" style="display:none">
        <rect x="-11" y="-8" width="22" height="16" rx="2.5" fill="#e9e2d2" ${S}/>
        <rect x="-9" y="-12.5" width="8" height="5" rx="1.2" fill="#f3c64a" ${S}/>
        <circle cx="2" cy="-1" r="5.6" fill="#2d2a2c" ${S}/><circle cx="2" cy="-1" r="2.6" fill="#6a7f93"/>
        <circle cx="0.8" cy="-2.2" r="1" fill="#fff"/>
        <rect x="-8" y="3" width="8" height="2.4" rx="1" fill="#8a7b67"/>
      </g>`;
  }

  function humanPose(P, p) {
    const sit = p.sit || 0, kneel = p.kneel || 0;
    const drop = (p.bob || 0) + kneel * 46 + sit * SIT_DROP;
    P.root.setAttribute('transform', p.flip ? `translate(${H.w} 0) scale(-1 1)` : '');
    P.body.setAttribute('transform', `translate(0 ${drop.toFixed(2)}) rotate(${(p.lean || 0).toFixed(2)} 65 230)`);
    P.armL.setAttribute('transform', `rotate(${(p.armL || 0).toFixed(2)} ${H.shL} ${H.shY})`);
    P.armR.setAttribute('transform', `rotate(${(-(p.armR || 0)).toFixed(2)} ${H.shR} ${H.shY})`);
    const lk = (1 - 0.48 * kneel) * (1 - 0.2 * (p.liftL || 0)), rk = (1 - 0.62 * kneel) * (1 - 0.2 * (p.liftR || 0));
    P.legL.setAttribute('transform', `rotate(${(p.legL || 0).toFixed(2)} ${H.hipL} ${H.hipY}) translate(0 ${H.hipY}) scale(1 ${lk.toFixed(3)}) translate(0 ${-H.hipY})`);
    P.legR.setAttribute('transform', `rotate(${(-(p.legR || 0) - kneel * 8).toFixed(2)} ${H.hipR} ${H.hipY}) translate(0 ${H.hipY}) scale(1 ${rk.toFixed(3)}) translate(0 ${-H.hipY})`);
    const seated = sit > 0.5;                                     // seated: bent legs with the feet on the floor
    P.legs.style.display = seated ? 'none' : '';
    P.sitLegs.style.display = seated ? '' : 'none';
    if (seated) P.sitLegs.setAttribute('transform', `translate(0 ${(SIT_DROP * (1 - sit)).toFixed(2)})`);
    P.head.setAttribute('transform', `rotate(${(p.head || 0).toFixed(2)} ${H.neck[0]} ${H.neck[1]})`);
    const bl = Math.min(1, Math.max(0, p.blink || 0));
    P.eyes.setAttribute('transform', `translate(${((p.look || 0) * 2.6).toFixed(2)} 46) scale(1 ${(1 - bl).toFixed(3)}) translate(0 -46)`);
    P.lids.style.display = bl > 0.85 ? '' : 'none';
    P.blush.setAttribute('opacity', (0.4 + 0.5 * (p.blush || 0)).toFixed(2));
    const m = p.mouth || 'smile';
    for (const k of ['smile', 'grin', 'o', 'flat', 'sick', 'kiss']) if (P['m-' + k]) P['m-' + k].style.display = k === m ? '' : 'none';
    if (P['hand-props']) P['hand-props'].querySelectorAll('[data-prop]').forEach(g => { g.style.display = g.dataset.prop === p.prop ? '' : 'none'; });
    P.boxprop.style.display = p.box ? '' : 'none';
    if (p.box) { P.armL.style.display = 'none'; P.armR.style.display = 'none'; } else { P.armL.style.display = ''; P.armR.style.display = ''; }
  }

  /* ---------- characters ---------- */
  const vest = name => `
    <path d="M42 84 Q42 80 49 79 L58 79 L62 148 L42 148 Z" fill="#2f7fc1" ${S}/>
    <path d="M88 84 Q88 80 81 79 L72 79 L68 148 L88 148 Z" fill="#2f7fc1" ${S}/>
    <rect x="44" y="96" width="16" height="10" rx="1.5" fill="#fff" stroke="${INK}" stroke-width="1.2"/>
    <text x="52" y="103.5" font-size="5" text-anchor="middle" font-family="Kalam,sans-serif" font-weight="700" fill="${INK}">${name}</text>`;

  defs.brian = {
    // From the photos: dark hair slicked straight back off a high forehead, collar length at the back, a little grey at
    // the temple; mustache joined to a goatee + a thin beard line along the jaw; longer face; thick straight brows.
    w: H.w, h: H.h, skin: '#d6a37d', skinDark: '#c08b65', defaultOutfit: 'casual',
    facePath: 'M38 44 Q37 15 65 14 Q93 15 92 44 Q92 62 82 71 Q74 77 65 77 Q56 77 48 71 Q38 62 38 44 Z',
    brows: '#1b1411', browW: 3.4,
    hairBack: `<path d="M40 40 Q39 18 65 16 Q91 18 90 40 L91 60 Q88 66 82 64 L80 56 L50 56 L48 64 Q42 66 39 60 Z" fill="#1b1411" ${S}/>`,
    hairFront: `<path d="M37 48 Q32 30 37 18 Q41 9 49 6 Q52 14 51 21 Q56 8 70 -2 Q90 -3 98 13 Q102 30 93 48 Q92 37 87 31 Q81 25 72 24 Q62 23 55 26 Q47 28 42 34 Q39 40 37 48 Z" fill="#1b1411" ${S}/>
                <path d="M49 6 Q52 14 51 22" fill="none" stroke="#5b4a40" stroke-width="1.6" stroke-linecap="round"/>
                <path d="M56 14 Q68 3 86 6 M55 21 Q70 10 92 15 M60 25 Q76 17 93 26" fill="none" stroke="#3f322b" stroke-width="1.7" stroke-linecap="round"/>
                <path d="M57 9 Q66 2 78 2 M41 22 Q44 15 48 11" fill="none" stroke="#b9b3ad" stroke-width="2" stroke-linecap="round" opacity=".9"/>`,
    extraFace: `<path d="M40 51 Q42 72 65 77.5 Q88 72 90 51 Q87 60 80 63.5 Q74 65 70 61.6 Q65 60.2 60 61.6 Q56 65 50 63.5 Q43 60 40 51 Z" fill="#4a382d" opacity=".3"/>
                <path d="M55.5 57.2 Q60.5 54.2 65 55.6 Q69.5 54.2 74.5 57.2 Q72 58.2 68 57.8 Q65 57.4 62 57.8 Q58 58.2 55.5 57.2 Z" fill="#3a2b23" opacity=".55"/>
                <path d="M41 52 Q43 71 65 77 Q87 71 89 52" fill="none" stroke="#3a2b23" stroke-width="1.6" opacity=".35"/>`,
    outfits: {
      casual: { shirt: '#3d5a80', sleeve: '#3d5a80', pants: '#2b2f3a', shoes: '#4a3426' },
      vest: { shirt: '#8a8f98', sleeve: '#8a8f98', pants: '#b99d74', shoes: '#4a3426', shortSleeve: true, extraTorso: vest('BRIAN') },
      party: { shirt: '#5b3a2b', sleeve: '#5b3a2b', pants: '#1f1f24', shoes: '#1a1a1a',
               collar: `<path d="M56 78 L65 88 L74 78" fill="#6e4835" ${S}/><path d="M56 78 L65 88 L74 78" fill="none" stroke="#4a2c1e" stroke-width="1"/>`,
               extraTorso: `<path d="M65 88 L65 146" stroke="${INK}" stroke-width="1.4"/><circle cx="65" cy="100" r="1.4" fill="${INK}"/><circle cx="65" cy="114" r="1.4" fill="${INK}"/><circle cx="65" cy="128" r="1.4" fill="${INK}"/>
                            <path d="M47 96 L58 96 L58 108 L47 108 Z" fill="none" stroke="${INK}" stroke-width="1.2"/><path d="M50 96 L52 92 L56 92 L58 96" fill="none" stroke="${INK}" stroke-width="1"/>` },
      winter: { shirt: '#222428', sleeve: '#b07a45', pants: '#2b2f3a', shoes: '#1a1a1a', longTop: true,
                extraTorso: `<path d="M42 84 Q42 80 49 79 L56 79 L60 150 L42 150 Z" fill="#b07a45" ${S}/><path d="M88 84 Q88 80 81 79 L74 79 L70 150 L88 150 Z" fill="#b07a45" ${S}/>
                             <path d="M56 79 L65 92 L74 79 Z" fill="#15171a" ${S}/>
                             <path d="M50 80 L58 80 L64 104 L50 100 Z" fill="#8f5f36" ${S}/><path d="M80 80 L72 80 L66 104 L80 100 Z" fill="#8f5f36" ${S}/>
                             <path d="M65 92 L65 150" stroke="#15171a" stroke-width="3"/>` },
      wedding: { shirt: '#f6f4ee', sleeve: '#f6f4ee', pants: '#c8b08a', shoes: '#7a5236', shortSleeve: true,
                 collar: `<path d="M55 78 L65 90 L75 78" fill="#f6f4ee" ${S}/>`,
                 extraTorso: `<path d="M65 90 L65 146" stroke="#c9c3b5" stroke-width="1.4"/><circle cx="65" cy="104" r="1.3" fill="#c9c3b5"/><circle cx="65" cy="120" r="1.3" fill="#c9c3b5"/><circle cx="65" cy="136" r="1.3" fill="#c9c3b5"/>
                              <path d="M50 92 Q53 86 57 92 Q53 96 50 92Z" fill="#f2a7b8" ${S}/><path d="M53.5 93 L53.5 100" stroke="#7cae5a" stroke-width="2"/>` }
    }
  };

  const marlinHairBack = `<path d="M30 42 Q27 6 65 7 Q103 6 100 42 L104 132 Q96 142 85 134 L84 84 L46 84 L45 134 Q34 142 26 132 Z" fill="#2a1c16" ${S}/>`;
  const TORSO_SPOTS = [[50, 92, 3.4, 1], [66, 93, 3.8, 2], [81, 94, 3.2, 3], [57, 106, 3.6, 4], [73, 108, 3.9, 5],
                       [46, 118, 3.1, 6], [64, 121, 3.5, 7], [83, 122, 3.6, 8], [56, 136, 3.2, 9], [73, 137, 3.4, 10]];
  defs.marlin = {
    w: H.w, h: H.h, skin: '#d39a6e', skinDark: '#bf8659', defaultOutfit: 'casual',
    hairBack: marlinHairBack,
    hairFront: `<path d="M65 13 Q38 13 36 46 Q35 70 41 96 L48 94 Q44 62 50 38 Q56 22 65 20 Q74 22 80 38 Q86 62 82 94 L89 96 Q95 70 94 46 Q92 13 65 13 Z" fill="#2a1c16" ${S}/>
                <path d="M65 14 L65 22" stroke="#4a362d" stroke-width="1.6"/>`,
    extraFace: `<circle cx="66.4" cy="55.6" r="1" fill="#d9dde3" stroke="#8a8f98" stroke-width=".6"/>`,
    outfits: {
      casual: { shirt: '#b9a3e3', sleeve: '#b9a3e3', pants: '#1f1f24', shoes: '#ffffff', shoeSole: '#d9d9d9' },
      vest: { shirt: '#b9a3e3', sleeve: '#b9a3e3', pants: '#1f1f24', shoes: '#ffffff', shoeSole: '#d9d9d9', extraTorso: vest('MARLIN') },
      // tan leopard-print long-sleeve mini dress, bare legs, white sneakers
      party: { shirt: LEO, sleeve: LEO, pants: '#1f1f24', legSkin: true, shoes: '#ffffff', shoeSole: '#d9d9d9',
               extraTorso: leopard(TORSO_SPOTS),
               sleeveExtra: x => leopard([[x - 2, 92, 2.6, 11], [x + 2.5, 104, 2.8, 12], [x - 2, 116, 2.6, 13], [x + 2, 128, 2.7, 14]]),
               skirt: `<path d="M42 140 L88 140 L94 178 L36 178 Z" fill="${LEO}" ${S}/>` +
                      leopard([[50, 150, 3.2, 20], [66, 151, 3.4, 21], [80, 150, 3, 22], [57, 164, 3.4, 23], [74, 165, 3.3, 24], [46, 173, 2.8, 25], [66, 176, 3, 26], [84, 172, 2.6, 27]]) },
      // black fluffy sherpa coat with a bump texture, white sneakers
      winter: { shirt: '#1e1e21', sleeve: '#1e1e21', pants: '#1f1f24', shoes: '#ffffff', shoeSole: '#d9d9d9', longTop: true,
                extraTorso: fluff([46, 56, 66, 76, 84], [92, 104, 116, 128, 140]) +
                            `<path d="M52 78 Q56 88 65 85 Q74 88 78 78 L78 80 Q72 92 65 90 Q58 92 52 80 Z" fill="#33333a" ${S}/>` +
                            fluff([54, 65, 76], [83], 0),
                sleeveExtra: x => fluff([x - 3, x + 3], [92, 104, 116, 128], 0) },
      // long flowing white dress, thin straps, bare arms, soft hem with white sneakers just showing
      wedding: { shirt: '#fbf8f1', sleeve: '#fbf8f1', pants: '#fbf8f1', legSkin: true, shoes: '#ffffff', shoeSole: '#d9d9d9', shortSleeve: true, bareArms: true,
                 collar: `<path d="M56 79 L65 92 L74 79 Z" fill="#fbf8f1" ${S}/>
                          <path d="M57 77 L47 79.5 L47 82.5 L57 80 Z" fill="#fbf8f1" ${S}/><path d="M73 77 L83 79.5 L83 82.5 L73 80 Z" fill="#fbf8f1" ${S}/>`,
                 longSkirt: `<path d="M44 132 L86 132 Q100 180 110 206 Q98 212 88 207 Q77 213 66 208 Q55 213 44 208 Q33 212 22 206 Q32 180 44 132 Z" fill="#fbf8f1" ${S}/>` }
    }
  };

  defs.sister = {
    w: H.w, h: H.h, skin: '#d39a6e', skinDark: '#bf8659', defaultOutfit: 'casual',
    // hood behind the neck, then the ponytail falling over the right shoulder with a pink scrunchie
    hairBack: `<path d="M36 60 Q30 26 65 24 Q100 26 94 60 Q96 74 100 86 L30 86 Q34 74 36 60 Z" fill="#e47f9e" ${S}/>
               <path d="M86 30 Q112 30 112 60 Q113 84 103 100 Q98 88 97 70 Q96 46 82 42 Z" fill="#2a1c16" ${S}/>
               <ellipse cx="92" cy="38" rx="5" ry="4.2" fill="#ff7fb0" ${S}/>`,
    hairFront: `<path d="M37 46 Q34 12 65 12 Q96 12 93 46 Q90 32 80 28 Q70 34 52 32 Q44 34 37 46 Z" fill="#2a1c16" ${S}/>
                <path d="M52 30 Q60 24 72 26" fill="none" stroke="#4a362d" stroke-width="1.4" stroke-linecap="round" opacity=".7"/>`,
    outfits: {
      casual: { shirt: '#f29bb5', sleeve: '#f29bb5', pants: '#4a6fa5', shoes: '#ffffff', shoeSole: '#d9d9d9',
                extraTorso: `<path d="M61 84 L60 102" stroke="#fff6e6" stroke-width="1.6"/><path d="M69 84 L70 102" stroke="#fff6e6" stroke-width="1.6"/>
                             <circle cx="60" cy="103" r="1.6" fill="#fff6e6" stroke="${INK}" stroke-width=".8"/><circle cx="70" cy="103" r="1.6" fill="#fff6e6" stroke="${INK}" stroke-width=".8"/>
                             <path d="M52 118 L78 118 L80 134 L50 134 Z" fill="#e47f9e" ${S}/><path d="M52 118 L65 126 L78 118" fill="none" stroke="${INK}" stroke-width="1"/>
                             <rect x="42" y="141" width="46" height="7" fill="#e47f9e" ${S}/>`,
                legExtra: x => `<path d="M${x - 3} ${H.hipY + 8} L${x - 3} 206" stroke="#a9c4e6" stroke-width="1.2" stroke-dasharray="3 2"/>` +
                                `<path d="M${x + 3} ${H.hipY + 8} L${x + 3} 206" stroke="#a9c4e6" stroke-width="1.2" stroke-dasharray="3 2"/>` }
    }
  };

  /* ---------- dogs: side view, facing right ---------- */
  // rotate point p about centre c by deg (SVG convention, + = clockwise on screen)
  function rot(p, deg, c) {
    const r = deg * Math.PI / 180, dx = p[0] - c[0], dy = p[1] - c[1];
    return [c[0] + dx * Math.cos(r) - dy * Math.sin(r), c[1] + dx * Math.sin(r) + dy * Math.cos(r)];
  }
  // a leg is a line from its joint (local 0,0) down to a paw; setLeg re-fits the length so the paw meets the ground
  function dogLeg(part, fill, paw, width) {
    return `<g data-part="${part}">
      <path class="lk" d="M0 0 L0 30" fill="none" stroke="${INK}" stroke-width="${width + 2.6}" stroke-linecap="round"/>
      <path class="lf" d="M0 0 L0 30" fill="none" stroke="${fill}" stroke-width="${width}" stroke-linecap="round"/>
      <circle class="pw" cx="0" cy="30" r="${paw}" fill="${fill}" ${S}/></g>`;
  }
  function setLeg(g, x, y, deg, lift, G) {
    const c = Math.max(0.35, Math.cos(deg * Math.PI / 180));
    const L = Math.max(G.legMin, (G.ground - G.paw - y - lift) / c);
    g.setAttribute('transform', `translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${deg.toFixed(2)})`);
    g.querySelectorAll('.lk,.lf').forEach(e => e.setAttribute('d', `M0 0 L0 ${L.toFixed(2)}`));
    g.querySelector('.pw').setAttribute('cy', L.toFixed(2));
  }
  function dogPose(G) {
    return (P, p) => {
      P.root.setAttribute('transform', p.flip ? `translate(${G.w} 0) scale(-1 1)` : '');
      const bob = p.bob || 0;
      const sit = Math.min(1, Math.max(0, p.sit || 0));
      const moving = p.walk !== undefined && p.walk !== null;
      const s = moving ? Math.sin(p.walk * Math.PI * 2) : 0;
      const R = -sit * G.sitAngle, Y = bob + sit * G.sitDrop;
      P.body.setAttribute('transform', `translate(0 ${Y.toFixed(2)}) rotate(${R.toFixed(2)} ${G.pivot[0]} ${G.pivot[1]})`);
      P.head.setAttribute('transform', `rotate(${((p.head || 0) + sit * G.sitAngle).toFixed(2)} ${G.neck[0]} ${G.neck[1]})`);
      P.tail.setAttribute('transform', `translate(${G.tail[0]} ${G.tail[1]}) rotate(${(p.tail || 0).toFixed(2)})`);
      const open = p.mouth === 'open';
      P['mouth-open'].style.display = open ? '' : 'none';
      P['mouth-closed'].style.display = open ? 'none' : '';
      // hip positions in the root frame
      const hipF = [G.pivot[0], G.pivot[1] + Y];
      const hipB = rot(G.hipB, R, G.pivot); hipB[1] += Y;
      const fDeg = moving ? -G.swing * s : 0;
      const bDeg = (moving ? G.swing * s : 0) - sit * G.fold;
      const lF = moving ? G.lift * Math.max(0, s) : 0, lB = moving ? G.lift * Math.max(0, -s) : 0;
      setLeg(P.frontFar, hipF[0] + G.farDx, hipF[1], fDeg, lF, G);
      setLeg(P.backFar, hipB[0] - G.farDx, hipB[1], bDeg, lB, G);
      setLeg(P.frontNear, hipF[0], hipF[1], fDeg, lF, G);
      setLeg(P.backNear, hipB[0], hipB[1], bDeg, lB, G);
    };
  }
  function dogDef(G, art, poses) {
    return { w: G.w, h: G.h, collar: G.collar, defaultOutfit: 'default', outfits: { default: {} }, poses, build: () => art(G), pose: dogPose(G) };
  }
  const trotPose = t => { const ph = (t * 2.2) % 1; return { walk: ph, bob: -Math.abs(Math.sin(ph * Math.PI * 2)) * 3 }; };
  const dogPoses = [
    ['stand', {}], ['trot A', trotPose(0.1)], ['trot B', trotPose(0.35)],
    ['sit', { sit: 1 }], ['happy', { mouth: 'open', tail: 38, head: -6 }], ['flip', { flip: true }]
  ];

  // Oliver: husky mix, 170 x 140
  const OLIVER = { w: 170, h: 140, ground: 139, paw: 6.8, width: 12.5, swing: 22, lift: 4, fold: 36, sitAngle: 16, sitDrop: 6,
    pivot: [118, 98], hipB: [60, 98], neck: [120, 62], tail: [52, 80], farDx: 4, legMin: 8, collar: [126, 70] };
  function oliverArt(G) {
    const cream = '#f1dfb8', creamD = '#d7bd8d', grey = '#8c7866', pink = '#f2a7b8';
    return `<g data-part="root">
      ${dogLeg('backFar', creamD, G.paw, G.width)}${dogLeg('frontFar', creamD, G.paw, G.width)}
      <g data-part="body">
        <g data-part="tail">
          <path d="M0 0 C-12 -2 -24 -8 -30 -22" fill="none" stroke="${INK}" stroke-width="16" stroke-linecap="round"/>
          <path d="M0 0 C-12 -2 -24 -8 -30 -22" fill="none" stroke="${cream}" stroke-width="11.5" stroke-linecap="round"/>
          <path d="M-18 -8 Q-24 -12 -28 -18" fill="none" stroke="${creamD}" stroke-width="2" stroke-linecap="round"/>
          <circle cx="-30" cy="-22" r="6" fill="${grey}" ${S}/>
        </g>
        <path d="M50 78 C50 62 62 58 84 58 L112 58 C126 58 132 68 130 80 C129 96 120 102 104 102 L66 102 C56 102 50 92 50 78 Z" fill="${cream}" ${S}/>
        <path d="M52 74 C54 62 68 57 86 57 C100 57 112 58 118 62 C116 72 108 76 96 76 C82 80 66 80 52 74 Z" fill="${grey}" ${S}/>
        <path d="M76 90 Q92 92 108 88" fill="none" stroke="${creamD}" stroke-width="1.6" stroke-linecap="round"/>
        <g data-part="collar">
          <path d="M119 62 Q126 70 134 62 L135 72 Q126 80 117 73 Z" fill="#c0392b" ${S}/>
          <circle cx="121" cy="72" r="1.5" fill="#dfe5ea" stroke="${INK}" stroke-width=".7"/>
          <g transform="translate(128 70) rotate(-25)"><path d="M-3 0 H3" stroke="${INK}" stroke-width="3.8" stroke-linecap="round"/><path d="M-3 0 H3" stroke="#dfe5ea" stroke-width="1.8" stroke-linecap="round"/></g>
        </g>
        <g data-part="head">
          <path d="M129 36 Q125 17 129 5 Q139 15 143 34 Z" fill="${creamD}" ${S}/>
          <path d="M140 36 Q142 13 150 3 Q157 17 157 37 Z" fill="${cream}" ${S}/>
          <path d="M131 33 Q129 20 131 12 Q137 20 139 32 Z" fill="${pink}"/>
          <path d="M143 34 Q144 19 150 10 Q154 20 154 35 Z" fill="${pink}"/>
          <ellipse cx="143" cy="46" rx="17" ry="15" fill="${cream}" ${S}/>
          <path d="M128 44 Q130 30 144 31 Q158 30 160 42 Q150 38 128 44 Z" fill="${grey}" opacity=".85"/>
          <path d="M150 46 Q160 42 168 46 Q172 50 169 55 Q162 60 150 57 Q146 52 150 46 Z" fill="#fffaf1" ${S}/>
          <ellipse cx="151.5" cy="40.5" rx="3.6" ry="3.2" fill="#a8e4fb" stroke="${INK}" stroke-width="1.1"/>
          <circle cx="152.3" cy="40.9" r="1.7" fill="#1d2e38"/><circle cx="153.3" cy="39.6" r=".8" fill="#fff"/>
          <ellipse cx="168" cy="48" rx="3" ry="2.5" fill="#1d1512"/><circle cx="167" cy="47" r=".7" fill="#7a6a66"/>
          <g data-part="mouth-closed"><path d="M166 56 Q160 59 152 57" fill="none" stroke="${INK}" stroke-width="1.6" stroke-linecap="round"/></g>
          <g data-part="mouth-open" style="display:none">
            <path d="M150 55 Q158 50 167 54 Q165 61 156 62 Q151 60 150 55 Z" fill="#5a2a2a"/>
            <path d="M156 59 Q154 72 160 74 Q167 72 164 59 Z" fill="#f08aa6" ${S}/><path d="M160 61 L160 70" stroke="#d05a7c" stroke-width="1.2"/>
          </g>
        </g>
      </g>
      ${dogLeg('backNear', cream, G.paw, G.width)}${dogLeg('frontNear', cream, G.paw, G.width)}
    </g>`;
  }
  defs.oliver = dogDef(OLIVER, oliverArt, dogPoses);

  // Cherry: tiny tan chihuahua puppy, 84 x 74
  const CHERRY = { w: 84, h: 74, ground: 72, paw: 2.9, width: 4.6, swing: 20, lift: 1.4, fold: 36, sitAngle: 14, sitDrop: 3,
    pivot: [50, 56], hipB: [28, 56], neck: [50, 40], tail: [22, 42], farDx: 2.5, legMin: 6, collar: [53, 47] };
  function cherryArt(G) {
    const tan = '#d9a46a', tanD = '#b98048', cream = '#f5e6c8', pink = '#f0a6b4';
    return `<g data-part="root">
      ${dogLeg('backFar', tanD, G.paw, G.width)}${dogLeg('frontFar', tanD, G.paw, G.width)}
      <g data-part="body">
        <g data-part="tail">
          <path d="M0 0 C-4 -4 -8 -10 -6 -18" fill="none" stroke="${INK}" stroke-width="4.4" stroke-linecap="round"/>
          <path d="M0 0 C-4 -4 -8 -10 -6 -18" fill="none" stroke="${tan}" stroke-width="2.2" stroke-linecap="round"/>
        </g>
        <path d="M22 46 C22 38 32 36 42 37 L50 37 C58 38 60 46 58 52 C57 59 50 60 42 60 C30 60 22 56 22 46 Z" fill="${tan}" ${S}/>
        <ellipse cx="50" cy="50" rx="6" ry="8" fill="${cream}" opacity=".9"/>
        <g data-part="collar">
          <path d="M46 40 Q52 48 60 44 L61 50 Q52 56 45 48 Z" fill="#3f7fd1" ${S}/>
          <circle cx="52" cy="53" r="2.2" fill="#e9c46a" stroke="${INK}" stroke-width=".8"/>
        </g>
        <g data-part="head">
          <path d="M55 20 Q49 4 53 2 Q61 6 63 20 Z" fill="${tanD}" ${S}/>
          <path d="M61 20 Q62 2 68 1 Q74 8 72 22 Z" fill="${tan}" ${S}/>
          <path d="M57 19 Q55 9 58 6 Q62 10 62 19 Z" fill="${pink}"/>
          <path d="M63 19 Q64 9 67 6 Q70 10 70 20 Z" fill="${pink}"/>
          <ellipse cx="62" cy="28" rx="12" ry="11" fill="${tan}" ${S}/>
          <ellipse cx="71" cy="34" rx="6" ry="4.5" fill="${cream}" ${S}/>
          <circle cx="76" cy="32" r="2.2" fill="#1a100b"/>
          <ellipse cx="66" cy="26" rx="2.7" ry="3.2" fill="#140c08"/><circle cx="67" cy="24.8" r="1" fill="#fff"/><circle cx="65.2" cy="27.6" r=".5" fill="#fff"/>
          <g data-part="mouth-closed"><path d="M74 39 Q71 41 68 39" fill="none" stroke="${INK}" stroke-width="1.2" stroke-linecap="round"/></g>
          <g data-part="mouth-open" style="display:none">
            <path d="M70 39 Q70 46 73 46 Q76 45 75 39 Z" fill="#f08aa6" stroke="${INK}" stroke-width="1"/>
            <path d="M70 39 Q71 41 75 39" fill="none" stroke="${INK}" stroke-width="1.1"/>
          </g>
        </g>
      </g>
      ${dogLeg('backNear', tan, G.paw, G.width)}${dogLeg('frontNear', tan, G.paw, G.width)}
    </g>`;
  }
  defs.cherry = dogDef(CHERRY, cherryArt, dogPoses);

  /* ---------- movable props: Cast.make('car') etc. Pose: { flip, bob, rot (deg), roll (wheel deg), phone (car only) } ---------- */
  function propDef(w, h, art, extra) {
    return { w, h, defaultOutfit: 'default', outfits: { default: {} }, build: () => `<g data-part="root"><g data-part="body">${art}</g></g>`,
      poses: [['prop', {}], ['flip', { flip: true }]],
      pose: (P, p) => {
        P.root.setAttribute('transform', p.flip ? `translate(${w} 0) scale(-1 1)` : '');
        P.body.setAttribute('transform', `translate(0 ${(p.bob || 0).toFixed(2)}) rotate(${(p.rot || 0).toFixed(2)} ${w / 2} ${h / 2})`);
        if (extra) extra(P, p);
      } };
  }
  const wheel = (part, x, y, r) => `<g data-part="${part}" data-c="${x} ${y}" transform="translate(${x} ${y})"><circle r="${r}" fill="#26262b" ${S}/><circle r="${(r * 0.45).toFixed(1)}" fill="#cfd4da"/><path d="M${-r * 0.42} 0 H${r * 0.42} M0 ${-r * 0.42} V${r * 0.42}" stroke="#6b7078" stroke-width="1.6"/></g>`;
  const spin = (P, p, names) => names.forEach(n => { const g = P[n]; if (g) g.setAttribute('transform', `translate(${g.dataset.c}) rotate(${(p.roll || 0).toFixed(1)})`); });
  defs.car = propDef(200, 95, `
      <path d="M8 66 Q8 50 24 48 L52 46 Q66 22 92 20 L128 20 Q150 22 164 46 L184 50 Q194 54 194 66 L194 76 Q194 81 188 81 L14 81 Q8 81 8 76 Z" fill="#2c3e57" ${S}/>
      <path d="M62 46 Q72 28 92 27 L104 27 L104 46 Z" fill="#bfe3f5" ${S}/><path d="M110 27 L128 27 Q144 29 154 46 L110 46 Z" fill="#bfe3f5" ${S}/>
      <path d="M12 62 H192" stroke="#1d2a3d" stroke-width="2"/><rect x="100" y="52" width="12" height="4" rx="2" fill="#cfd4da"/>
      <rect x="86" y="7" width="44" height="14" rx="3" fill="#fffdf6" ${S}/><g data-part="sign"><text x="108" y="18" font-size="10" text-anchor="middle" font-family="Kalam,sans-serif" font-weight="700" fill="${INK}">UBER</text></g>
      <circle cx="188" cy="60" r="4.5" fill="#ffe08a" ${S}/><rect x="8" y="56" width="6" height="9" rx="2" fill="#d9534a" ${S}/>
      <g data-part="phone" style="display:none"><rect x="142" y="6" width="10" height="16" rx="2.2" fill="#222" ${S}/><rect x="143.8" y="8.2" width="6.4" height="10" fill="#6fb6e8"/></g>
      ${wheel('wheelB', 48, 80, 13)}${wheel('wheelF', 152, 80, 13)}`,
    (P, p) => { spin(P, p, ['wheelB', 'wheelF']); P.phone.style.display = p.phone ? '' : 'none'; P.sign.setAttribute('transform', p.flip ? 'translate(216 0) scale(-1 1)' : ''); });
  defs.cart = propDef(100, 90, `
      <path d="M6 20 L22 20 L32 62" fill="none" stroke="${INK}" stroke-width="6.4" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M6 20 L22 20 L32 62" fill="none" stroke="#9aa3ad" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="38" y="14" width="20" height="18" rx="2" fill="#e9b44c" ${S}/><rect x="60" y="8" width="22" height="24" rx="2" fill="#5fb39b" ${S}/>
      <path d="M24 30 L94 30 L84 62 L32 62 Z" fill="#f4c9c4" stroke="#c0392b" stroke-width="3.2" stroke-linejoin="round"/>
      <path d="M38 30 L42 62 M54 30 L55 62 M70 30 L68 62 M84 30 L78 62 M28 46 H89" stroke="#c0392b" stroke-width="1.8"/>
      <path d="M32 62 L28 76 L82 76" fill="none" stroke="#9aa3ad" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
      ${wheel('wheelB', 34, 82, 6.5)}${wheel('wheelF', 76, 82, 6.5)}`,
    (P, p) => spin(P, p, ['wheelB', 'wheelF']));
  defs.box = propDef(60, 48, `
      <rect x="3" y="6" width="54" height="40" rx="3" fill="#c9965c" ${S}/><path d="M3 18 H57 M30 6 V18" stroke="${INK}" stroke-width="2"/>
      <rect x="18" y="25" width="24" height="11" fill="#f7efdf" opacity=".9"/>`);
  defs.heart = propDef(50, 46, `<path d="M25 42 C-6 20 6 -4 25 12 C44 -4 56 20 25 42 Z" fill="#d9534a" ${S}/><path d="M13 14 Q17 9 22 12" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" opacity=".7"/>`);
  // drawn at full size (not a scaled-up small heart) so its die-cut edge stays crisp: used to cover the kisses
  defs.bigheart = propDef(200, 184, `<path d="M100 170 C-26 82 22 -18 100 46 C178 -18 226 82 100 170 Z" fill="#d9534a" stroke="${INK}" stroke-width="5" stroke-linejoin="round"/>
      <path d="M100 158 C58 126 36 98 34 70" fill="none" stroke="#b83f37" stroke-width="8" stroke-linecap="round" opacity=".4"/>
      <path d="M46 58 Q60 34 84 44" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity=".75"/>`);
  defs.bench = propDef(250, 62, `
      <path d="M22 16 L16 60 M228 16 L234 60" stroke="${INK}" stroke-width="9.4" stroke-linecap="round"/>
      <path d="M22 16 L16 60 M228 16 L234 60" stroke="#8f5f36" stroke-width="6" stroke-linecap="round"/>
      <path d="M20 40 H230" stroke="${INK}" stroke-width="5.4"/><path d="M20 40 H230" stroke="#8f5f36" stroke-width="2.6"/>
      <rect x="4" y="4" width="242" height="13" rx="4" fill="#c9965c" ${S}/><path d="M10 9 H240" stroke="#e2b680" stroke-width="2" opacity=".8"/>`);
  defs.suitcase = propDef(56, 80, `
      <path d="M20 16 V8 Q20 4 24 4 H32 Q36 4 36 8 V16" fill="none" stroke="${INK}" stroke-width="3.2"/>
      <rect x="6" y="16" width="44" height="54" rx="6" fill="#5fb39b" ${S}/><path d="M6 34 H50 M6 52 H50" stroke="${INK}" stroke-width="1.6" opacity=".6"/>
      <circle cx="16" cy="74" r="4.5" fill="#26262b" ${S}/><circle cx="40" cy="74" r="4.5" fill="#26262b" ${S}/>`);

  for (const k of ['brian', 'marlin', 'sister']) { defs[k].build = (outfit, o) => human(defs[k], outfit, o); defs[k].pose = humanPose; }

  function make(who, outfit, opts) {
    const d = defs[who];
    if (!d) throw new Error('Unknown character ' + who);
    const el = document.createElement('div');
    el.className = 'char char-' + who;
    el.style.width = d.w + 'px'; el.style.height = d.h + 'px';
    const P = 60;   // padding so raised arms / tails stay inside the SVG box (overflow:visible SVGs get culled by Chrome at high zoom)
    el.innerHTML = `<svg viewBox="${-P} ${-P} ${d.w + 2 * P} ${d.h + 2 * P}" width="${d.w + 2 * P}" height="${d.h + 2 * P}" overflow="hidden" style="position:absolute;left:${-P}px;top:${-P}px;overflow:hidden;filter:url(#cut-edge)">${d.build(outfit || d.defaultOutfit, opts || {})}</svg>`;
    const parts = {};
    el.querySelectorAll('[data-part]').forEach(g => { parts[g.dataset.part] = g; });
    const api = { el, who, w: d.w, h: d.h, parts, pose: p => { d.pose(parts, p || {}); return api; } };
    api.pose({});
    return api;
  }

  // one shared filter: white die-cut margin + soft shadow around each character
  function installDefs() {
    if (document.getElementById('cast-defs')) return;
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.id = 'cast-defs'; s.setAttribute('width', '0'); s.setAttribute('height', '0'); s.style.position = 'absolute';
    s.innerHTML = `<filter id="cut-edge" x="-20%" y="-20%" width="140%" height="140%">
      <feMorphology in="SourceAlpha" operator="dilate" radius="3.5" result="d"/>
      <feFlood flood-color="#fffdf6"/><feComposite in2="d" operator="in" result="w"/>
      <feGaussianBlur in="d" stdDeviation="2.2" result="b"/><feOffset dy="2" in="b" result="bo"/>
      <feFlood flood-color="#3b2a20" flood-opacity=".28"/><feComposite in2="bo" operator="in" result="sh"/>
      <feMerge><feMergeNode in="sh"/><feMergeNode in="w"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
    document.body.appendChild(s);
  }

  /* walking helper: phase advances with time; returns pose fields for a stepping paper puppet.
     dir = +1 moving right, -1 moving left (feet lean into the motion). Spread over a pose: {...Cast.walk(t), armR: 20} */
  function walk(t, speed = 1, dir = 1) {
    const ph = t * Math.PI * 2 * 1.6 * speed, s = Math.sin(ph);
    return { liftL: Math.max(0, s), liftR: Math.max(0, -s), legL: dir * 6 + 4 * s, legR: -dir * 6 + 4 * s,
             armL: 8 - 10 * s, armR: 8 + 10 * s, bob: 0, lean: dir * 2 };
  }
  // dog walk helper: returns {walk: phase0..1, bob}
  function trot(t, speed = 1) { const ph = (t * 2.2 * speed) % 1; return { walk: ph, bob: -Math.abs(Math.sin(ph * Math.PI * 2)) * 3 }; }

  window.Cast = { defs, make, installDefs, walk, trot, human: H, INK, S, register: (who, def) => { defs[who] = def; } };
})();
