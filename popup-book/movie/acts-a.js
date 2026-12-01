// acts a: written by its choreographer
(() => {
  // private helpers (this file only)
  const lin = (lt, a, b) => Math.min(1, Math.max(0, (lt - a) / (b - a)));
  const sg = (lt, a, b) => { const k = lin(lt, a, b); return k * k * (3 - 2 * k); };
  // piecewise smoothstep through [[t, v], ...]; times strictly increasing
  const pw = (lt, keys) => {
    if (lt <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) if (lt <= keys[i][0]) {
      const [t0, v0] = keys[i - 1], [t1, v1] = keys[i];
      return v0 + (v1 - v0) * sg(lt, t0, t1);
    }
    return keys[keys.length - 1][1];
  };
  // hop: arc up (negative px) between a and b, 0 outside
  const hop = (lt, a, b, h) => -Math.sin(Math.PI * lin(lt, a, b)) * h;

  /* ---------------- ACT 'title' (right page, balloons + title) ---------------- */
  Movie.act('title', {
    cast: {
      brian: { who: 'brian', outfit: 'casual', x: 655, y: 398, scale: 0.9, d: 0.45 },
      marlin: { who: 'marlin', outfit: 'casual', x: 1145, y: 398, scale: 0.88, d: 0.6 }
    },
    frame(lt, C, cue, K) {
      const c1 = cue.caps[1];
      // wave at the camera from 0.6 s; drop the wave for the look + cheer; wave again after
      const waveW = pw(lt, [[0, 0], [0.6, 0], [1.1, 1], [c1 + 1.0, 1], [c1 + 1.25, 0], [c1 + 2.8, 0], [c1 + 3.1, 1]]);
      const cheer = pw(lt, [[0, 0], [c1 + 1.0, 0], [c1 + 1.35, 1], [c1 + 2.5, 1], [c1 + 2.85, 0]]);
      const look = sg(lt, c1, c1 + 0.4) * (1 - sg(lt, c1 + 2.4, c1 + 2.9));   // look at each other
      const blush = sg(lt, c1, c1 + 0.6) * (1 - sg(lt, c1 + 2.4, c1 + 2.9));
      const jump = hop(lt, c1 + 1.0, c1 + 1.6, 20);
      const wv = K.wave(lt, 138, 18, 1.1);
      const rest = Math.max(0, 1 - waveW - cheer);
      const bob = K.osc(lt, 1.3, -1.2);
      C.brian.pose({
        armR: waveW * wv + cheer * 160 + rest * 8, armL: cheer * 160 + (1 - cheer) * 8,
        look, head: 6 * look, mouth: 'grin', bob: bob + jump, blush: 0
      });
      C.marlin.pose({
        armL: waveW * wv + cheer * 160 + rest * 8, armR: cheer * 160 + (1 - cheer) * 8,
        look: -look, head: -6 * look, mouth: 'grin', bob: K.osc(lt, 1.3, -1.2, 0.5) + jump, blush
      });
    }
  });

  /* ---------------- ACT 'walmart' (right page, store) ---------------- */
  Movie.act('walmart', {
    cast: {
      brian: { who: 'brian', outfit: 'vest', x: 700, y: 390, scale: 1, d: 0.5 },
      marlin: { who: 'marlin', outfit: 'vest', x: 960, y: 396, scale: 0.97, d: 0.7 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const c1 = c[1], c2 = c[2], c4 = c[4], c5 = c[5], c6 = c[6], c7 = c[7], c9 = c[9], c10 = c[10];
      const c11 = c[11], c12 = c[12], c13 = c[13];
      const walkOut = lt > c5 + 0.3 && lt < c5 + 2.9;      // the crossing
      const walkIn = lt > c12 + 0.2 && lt < c12 + 1.9;     // closing in
      const gest = K.osc(lt, 0.9, 14);

      /* Brian: throws arms out, stocks, crosses right, waves, offers a heart */
      const throwW = pw(lt, [[c1, 0], [c1 + 0.35, 1], [c1 + 1.3, 1], [c1 + 1.8, 0]]);
      const stockW = pw(lt, [[c2, 0], [c2 + 0.4, 1], [c4 + 0.5, 1], [c4 + 1.0, 0]]);
      const waveB = pw(lt, [[c9, 0], [c9 + 0.4, 1], [c10 + 0.2, 1], [c10 + 0.6, 0]]);
      const heartW = pw(lt, [[c13, 0], [c13 + 0.5, 1]]);
      const bx = pw(lt, [[0, 700], [c5 + 0.3, 700], [c5 + 2.9, 990], [c12 + 0.2, 990], [c12 + 1.9, 900], [1e9, 900]]);
      const bWalk = walkOut ? K.walk(lt, 1, +1) : walkIn ? K.walk(lt, 1, -1) : null;
      const bLook = pw(lt, [[0, 0], [c5, 0], [c5 + 0.5, -0.8], [c6 + 0.6, -0.8], [c7, 0], [c9, 0], [c9 + 0.5, -0.6],
        [c10, -0.6], [c10 + 0.5, -1], [c11, -1], [c11 + 0.5, 0]]);
      const bHead = pw(lt, [[c9, 0], [c9 + 0.5, -5], [c10, -5], [c10 + 0.5, -4], [c11, -4], [c11 + 0.5, 0]]);
      const bArmR = 8 + 62 * throwW + stockW * (14 + gest) + waveB * (K.wave(lt, 132, 18, 1.2) - 8) + heartW * 102;
      const bArmL = 8 + 62 * throwW + stockW * (14 - gest);
      C.brian.at(bx, 390).pose({
        ...(bWalk || {}),
        armR: bWalk ? bWalk.armR : bArmR, armL: bWalk ? bWalk.armL : bArmL,
        look: bLook, head: bHead, mouth: 'grin', lean: stockW * K.osc(lt, 0.9, 3),
        bob: K.osc(lt, 1.2, -1), prop: lt >= c13 ? 'heart' : null
      });

      /* Marlin: looks around while working, shy, peeks, walks in */
      const mx = pw(lt, [[0, 960], [c5 + 0.3, 960], [c5 + 2.9, 720], [c7, 720], [c7 + 0.8, 712], [c12 + 0.2, 712], [c12 + 1.9, 800], [1e9, 800]]);
      const mWalk = walkOut ? K.walk(lt, 1, -1) : walkIn ? K.walk(lt, 1, +1) : null;
      const shy = sg(lt, c7, c7 + 0.6) * (1 - sg(lt, c9, c9 + 0.6));
      const peek = sg(lt, c10, c10 + 0.6) * (1 - sg(lt, c12 + 0.2, c12 + 0.8));
      const around = lt > c2 && lt < c4 + 0.5 ? K.osc(lt, 2.4, 1) : 0;
      const lookEach = sg(lt, c10, c10 + 0.5);
      let mLook = around;
      if (walkOut) mLook = 0.8 * sg(lt, c5, c5 + 0.5);          // eyes away while crossing
      if (lt >= c10) mLook = lookEach;
      C.marlin.at(mx, 396).pose({
        ...(mWalk || {}),
        armL: mWalk ? mWalk.armL : 8 - 26 * shy, armR: mWalk ? mWalk.armR : 8 - 26 * shy,
        look: mLook, head: 8 * shy, blush: shy, mouth: lt < c9 ? 'flat' : lt < c10 ? 'smile' : 'grin',
        lean: 4 * peek, bob: K.osc(lt, 1.4, -1)
      });
    }
  });

  /* ---------------- ACT 'lunch' (left page, seated at the table) ---------------- */
  Movie.act('lunch', {
    cast: {
      brian: { who: 'brian', outfit: 'vest', x: 200, y: 318, scale: 0.98, d: 0.5 },
      marlin: { who: 'marlin', outfit: 'vest', x: 400, y: 318, scale: 0.95, d: 0.65 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const c1 = c[1], c2 = c[2], c3 = c[3], c4 = c[4], c5 = c[5], c6 = c[6];
      const eat = 1 - sg(lt, c2, c2 + 0.6);                 // eating until the clock glance
      const chew = Math.sin(lt * Math.PI * 2 / 1.8) > 0.2;
      const laugh = sg(lt, c3, c3 + 0.4) * (1 - sg(lt, c4 + 0.2, c4 + 0.6));
      const cover = sg(lt, c3 + 0.5, c3 + 1.0) * (1 - sg(lt, c4 + 0.2, c4 + 0.6));
      const clock = sg(lt, c2, c2 + 0.5) * (1 - sg(lt, c3, c3 + 0.4));
      const lookCam = sg(lt, c6, c6 + 0.6);
      const speakB = lt >= c4 && lt < c5, speakM = lt >= c5 && lt < c6;
      const alt = Math.floor((lt - (speakB ? c4 : c5)) / 0.4) % 2 === 0;
      const laughSway = K.osc(lt, 0.9, 4);
      const lean = laugh * K.osc(lt, 1.8, 3.5);

      /* Brian (left): sandwich, clock glance, laugh, talks at c4, waves thumbs-up at c6 */
      C.brian.at(200, 318).pose({
        sit: 1,
        armR: eat * (60 + K.osc(lt, 1.8, 55)) + (speakB ? 30 + K.osc(lt, 1.2, 14) : 0) * (1 - eat) + lookCam * 120,
        armL: 8 + speakB * 10,
        look: clock - 0.0, head: -4 * clock + 4 * laugh * laughSway / 4,
        mouth: eat > 0.5 ? (chew ? 'o' : 'smile') : laugh > 0.5 ? 'grin' : speakB ? (alt ? 'o' : 'smile') : 'smile',
        prop: eat > 0.5 ? 'sandwich' : null,
        lean: -lean, bob: laugh * K.osc(lt, 0.9, -1.2)
      });

      /* Marlin (right): watches Brian, laughs and covers her mouth, talks at c5, waves at c6 */
      C.marlin.at(400, 318).pose({
        sit: 1,
        armR: 8 + cover * (-150 - 8),
        armL: lookCam * K.wave(lt, 130, 18, 1.1) + speakM * (40 + K.osc(lt, 1.2, 10)) + (1 - lookCam) * (1 - speakM) * 8,
        look: lt < c6 ? -1 + lookCam : lookCam * 0,
        head: laugh * laughSway * 0.6 - 4 * (lt < c3 ? 1 : 0),
        mouth: laugh > 0.5 ? 'grin' : speakM ? (alt ? 'o' : 'smile') : lookCam > 0.5 ? 'grin' : 'smile',
        blush: laugh * 0.9, lean: lean * 0.6, bob: laugh * K.osc(lt, 0.9, -1.2, 0.5)
      });
    }
  });

  /* ---------------- ACT 'adventures' (right page, night, Oliver) ---------------- */
  Movie.act('adventures', {
    cast: {
      brian: { who: 'brian', outfit: 'casual', x: 700, y: 372, scale: 0.95, d: 0.5 },
      marlin: { who: 'marlin', outfit: 'casual', x: 790, y: 372, scale: 0.92, d: 0.6 },
      oliver: { who: 'oliver', x: 640, y: 392, scale: 1, d: 0.4 },
      sister: { who: 'sister', outfit: 'casual', x: 650, y: 380, scale: 0.72, d: 0.8 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const c1 = c[1], c2 = c[2], c4 = c[4], c5 = c[5], c6 = c[6], c8 = c[8], c9 = c[9], c10 = c[10], c11 = c[11];
      const eyesEach = sg(lt, c1, c1 + 0.4) * (1 - sg(lt, c2 + 0.2, c2 + 0.6));
      const overShoulder = sg(lt, c2, c2 + 0.4) * (1 - sg(lt, c4 + 0.2, c4 + 0.6));
      const moon = sg(lt, c8, c8 + 0.5) * (1 - sg(lt, c9 + 0.1, c9 + 0.6));
      const walkOn = lt > c4 + 0.5 && lt < c4 + 3.0;
      const ws = lin(lt, c4 + 0.5, c4 + 3.0);
      const run = lin(lt, c9 + 0.2, c10);                     // Brian sprints for the car
      const runOn = lt > c9 + 0.2 && lt < c10;

      /* Oliver: pops up at c4, trots right in front, sits at c6, happy at c11 */
      const sitDog = sg(lt, c6, c6 + 0.6) * (1 - sg(lt, c9, c9 + 0.5));
      const trot = walkOn ? K.trot(lt, 1.1) : {};
      C.oliver.rise(sg(lt, c4, c4 + 0.5, K.ease.out)).at(640 + 240 * ws, 392).pose({
        ...trot, sit: sitDog, mouth: 'open', tail: K.osc(lt, 0.5, 12) + 32, head: lt >= c11 ? -6 : 0,
        bob: K.osc(lt, 1.0, -0.8)
      });

      /* Brian: walks behind Oliver, sits out the sister, then runs behind everyone to the car */
      const squeeze = sg(lt, c6, c6 + 0.5) * (1 - sg(lt, c9 - 0.5, c9));   // steps left to let sister in
      const bx = 700 + 60 * ws - 25 * squeeze + (960 - (760 - 25 * squeeze)) * run;
      const by = 372 - 22 * run;
      const bWalk = walkOn && !runOn ? K.walk(lt, 1, +1) : runOn ? K.walk(lt, 2, +1) : null;
      let bLook = 0;
      if (lt >= c1 && lt < c2) bLook = eyesEach;                   // looks at Marlin
      if (lt >= c2 && lt < c4 + 0.2) bLook = -overShoulder;       // looks back over shoulder
      C.brian.at(bx, by).pose({
        ...(bWalk || {}),
        armR: runOn ? K.wave(lt, 150, 22, 1.4) : lt >= c10 ? 150 : 8,
        armL: bWalk ? bWalk.armL : 8,
        look: bLook, head: -4 * overShoulder + -4 * moon,
        mouth: lt >= c1 && lt < c1 + 0.8 ? 'o' : (runOn ? 'o' : 'grin'),
        bob: K.osc(lt, 1.2, -1), prop: lt >= c10 ? 'phone' : null
      });

      /* Marlin: looks at Brian for the idea, over her shoulder, then follows a little for the car */
      const mx = 790 + 60 * ws + 20 * squeeze + 20 * run;
      const mWalk = walkOn ? K.walk(lt, 1, +1) : null;
      C.marlin.at(mx, 372).pose({
        ...(mWalk || {}),
        look: lt >= c1 && lt < c2 ? -eyesEach : lt >= c2 && lt < c4 + 0.2 ? -overShoulder : (lt >= c11 ? 0 : 0.8 * run),
        head: -4 * overShoulder - 6 * moon, mouth: lt >= c8 && lt < c9 ? 'o' : 'smile',
        blush: sg(lt, c6 + 0.2, c6 + 0.8) * (1 - sg(lt, c10 + 0.2, c10 + 0.8)),
        armL: lt >= c11 ? K.wave(lt, 130, 18, 1.2) : (mWalk ? mWalk.armL : 8),
        bob: K.osc(lt, 1.3, -1, 0.5)
      });

      /* sister: rises at c5 left of the couple, walks in, squeezes between them at c6, waves at c11 */
      const sWalk = lt > c5 + 0.5 && lt < c6 + 0.4 ? K.walk(lt, 1, +1) : null;
      const sx = pw(lt, [[0, 650], [c5 + 0.5, 650], [c6 + 0.4, 805], [1e9, 805]]);
      C.sister.rise(sg(lt, c5, c5 + 0.5, K.ease.out)).at(sx, 380).pose({
        ...(sWalk || {}),
        mouth: lt >= c6 ? 'grin' : 'smile', head: lt >= c8 && lt < c9 + 0.6 ? -6 : 0,
        armL: lt >= c11 ? K.wave(lt, 130, 18, 1.6) : (sWalk ? sWalk.armL : 8),
        armR: sWalk ? sWalk.armR : 8, bob: K.osc(lt, 1.4, -1, 0.3)
      });
    }
  });
})();
