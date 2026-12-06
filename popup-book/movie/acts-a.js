// acts a (v4): 'title', 'walmart', 'lunch', 'adventures'. Whole-book camera, captions acted out literally.
(() => {
  const lin = x => x;                                            // linear segments for positions
  const LANE = 396, DOG = 400;
  // eased track: starts at v0; each step [t0, t1, value] glides to value between t0 and t1
  const ease01 = (lt, a, b) => { const k = Math.min(1, Math.max(0, (lt - a) / (b - a))); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
  const track = (lt, v0, steps) => steps.reduce((v, [a, b, x]) => v + (x - v) * ease01(lt, a, b), v0);
  const mirror = (flip, s) => (flip ? -s : s);                   // screen direction -> eye/head direction on a mirrored figure
  const waveArm = (K, lt, base = 138) => K.wave(lt, base, 18, 1.1);

  /* ---------------- ACT 'title' ---------------- */
  Movie.act('title', {
    cast: {
      bV: { who: 'brian', outfit: 'vest', x: 650, y: LANE },
      mV: { who: 'marlin', outfit: 'vest', x: 1150, y: LANE },
      bW: { who: 'brian', outfit: 'wedding', x: 650, y: LANE },
      mW: { who: 'marlin', outfit: 'wedding', x: 1150, y: LANE }
    },
    frame(lt, C, cue, K) {
      const c1 = cue.caps[1];
      const seg = (a, b) => K.seg(lt, a, b);
      const pop = K.seg(lt, 0, 0.7, K.ease.back);                  // page-landing pop
      const vest = pop * (1 - seg(c1, c1 + 0.35));                 // work vests fold away
      const wed = seg(c1 + 0.35, c1 + 0.7);                        // wedding outfits rise
      const w = seg(0.4, 0.9) * (1 - seg(c1, c1 + 0.4)) + seg(c1 + 2.3, c1 + 2.8);   // wave weight
      const look = seg(c1 + 0.6, c1 + 1.0) * (1 - seg(c1 + 2.0, c1 + 2.5));          // look at each other, blush
      const arm = w * waveArm(K, lt) + (1 - w) * 8;
      const head = K.osc(lt, 3, 2);
      C.bV.at(650, LANE).rise(vest).pose({ armL: arm, head, mouth: 'smile' });
      C.mV.at(1150, LANE).rise(vest).pose({ armR: arm, head, mouth: 'smile' });
      C.bW.at(650, LANE).rise(wed).pose({ armL: arm, look, head: 6 * look, blush: look, mouth: 'smile' });
      C.mW.at(1150, LANE).rise(wed).pose({ armR: arm, look: -look, head: -6 * look, blush: look, mouth: 'smile', prop: 'bouquet' });
    }
  });

  /* ---------------- ACT 'walmart' ---------------- */
  Movie.act('walmart', {
    cast: {
      brian: { who: 'brian', outfit: 'vest', x: 760, y: LANE },
      marlin: { who: 'marlin', outfit: 'vest', x: 980, y: LANE },
      cart: { who: 'cart', x: 560, y: 398 },
      heart: { who: 'heart', x: 600, y: 392 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, c1 = c[1], c2 = c[2], c4 = c[4], c5 = c[5], c7 = c[7], c9 = c[9], c10 = c[10], c11 = c[11], c12 = c[12], c13 = c[13];
      const seg = (a, b) => K.seg(lt, a, b);
      const talkT = c12 + 1.6, talking = lt >= talkT && lt < c13;
      const spB = Math.floor((lt - talkT) / 0.45) % 2 === 0;         // Brian speaks on even beats, Marlin on odd

      /* Brian: presents the store, pushes the cart left, turns it, pushes right, parks, walks to her, talks */
      const bK = [[0, 760], [c1 + 1.7, 760], [c2 + 0.5, 640], [c4 + 1.0, 330], [c4 + 1.6, 330], [c7, 1000],
                  [c9, 1000], [c9 + 1.9, 860], [c10 + 0.3, 860], [c11 + 1.2, 780], [c12, 780], [c12 + 1.6, 680]];
      const bx = K.path(lt, bK, lin), bmv = K.moving(lt, bK), bdir = K.dir(lt, bK);
      const pushL = lt > c2 + 0.5 && lt < c4 + 1.0, pushR = lt > c4 + 1.6 && lt < c7;
      const bw = bmv ? K.walk(lt, pushL ? 0.8 : 1, bdir) : {};
      const presB = seg(c1, c1 + 0.4) * (1 - seg(c1 + 1.6, c1 + 2.0));
      const waveB = seg(c9, c9 + 0.4) * (1 - seg(c10, c10 + 0.4));
      let aLb = bw.armL ?? 8, aRb = bw.armR ?? 8;
      if (pushL) aLb = 55;                                           // hand on the cart handle
      if (pushR) aRb = 55;
      aLb = aLb * (1 - presB) + 120 * presB;
      aLb = aLb * (1 - waveB) + waveB * waveArm(K, lt);
      if (talking) aLb = spB ? 50 + K.osc(lt, 1.1, 10) : 18;        // inner arm gestures while he talks
      let lookB;
      if (lt < c1 + 0.5) lookB = 0.4 * K.osc(lt, 4, 1);
      else if (bmv) lookB = bdir;
      else lookB = lt < c7 ? 0 : -seg(c7, c7 + 0.5);                // after the cart he turns to look at her
      let mouthB = 'smile';
      if (lt >= c1 && lt < c1 + 2.0) mouthB = 'grin';
      if (lt >= c9 && lt < c10) mouthB = 'grin';
      if (talking) mouthB = spB ? 'o' : 'smile';
      if (lt >= c13) mouthB = 'grin';
      C.brian.at(bx, LANE).pose({ ...bw, armL: aLb, armR: aRb, look: lookB, mouth: mouthB, blush: seg(c13, c13 + 0.8), head: 0 });

      /* Marlin: presents, carries a box left, puts it away, shy, then talks */
      const mK = [[0, 980], [c2, 980], [c2 + 2.6, 740], [c5 + 0.2, 740], [c7, 200], [c7 + 0.8, 185],
                  [c10 + 0.3, 185], [c11 + 1.2, 330], [c12, 330], [c12 + 1.6, 520]];
      const mx = K.path(lt, mK, lin), mmv = K.moving(lt, mK), mdir = K.dir(lt, mK);
      const mw = mmv ? K.walk(lt, 1, mdir) : {};
      const presM = seg(c1, c1 + 0.4) * (1 - seg(c1 + 1.6, c1 + 2.0));
      const shy = seg(c7, c7 + 0.5) * (1 - seg(c10, c10 + 0.5));     // 1 while shy (c7 .. c10)
      const warm = seg(c10, c10 + 0.5);                              // turns to look at him after c10
      let aLm = mw.armL ?? 8, aRm = mw.armR ?? 8;
      aLm = aLm * (1 - shy) - 15 * shy;                              // arms in
      aRm = aRm * (1 - presM) + 120 * presM;
      aRm = aRm * (1 - shy) - 15 * shy;
      if (talking) aRm = spB ? 18 : 50 + K.osc(lt, 1.1, 10);
      let lookM;
      if (lt < c1 + 0.5) lookM = 0.4 * K.osc(lt, 4, 1, 0.5);
      else if (mmv) lookM = mdir;
      else lookM = warm;
      let mouthM = 'smile';
      if (lt >= c1 && lt < c1 + 2.0) mouthM = 'grin';
      if (lt >= c7 + 0.5 && lt < c10) mouthM = 'flat';
      if (talking) mouthM = spB ? 'smile' : 'o';
      if (lt >= c13) mouthM = 'grin';
      const my = K.path(lt, [[0, LANE], [c5, LANE], [c5 + 0.7, LANE - 16], [c7 - 0.7, LANE - 16], [c7, LANE]]);   // passes behind Brian's cart
      C.marlin.at(mx, my).pose({
        ...mw, armL: aLm, armR: aRm, box: lt >= c2 && lt < c7, look: lookM, mouth: mouthM,
        head: 9 * shy - 6 * warm, blush: Math.max(shy, 0.4 * warm, seg(c13, c13 + 0.8)), prop: null
      });

      /* the cart: pushed left into the aisle, swung round over Brian's head, pushed right, parked at 1080 */
      let cx, cSide = -1, cLift = 0;
      if (lt < c2 + 0.5) cx = 560;
      else if (lt < c4 + 1.0) cx = bx - 80;
      else if (lt < c4 + 1.6) { const s = seg(c4 + 1.0, c4 + 1.6); cSide = -1 + 2 * s; cx = bx + 80 * cSide; }
      else if (lt < c7) { cSide = 1; cx = bx + 80; }
      else { cSide = 1; cx = 1080; }
      C.cart.at(cx, 398).lift(cLift).pose({ flip: cSide < 0, roll: cx * 3 });

      /* the heart rises between them at c13 */
      C.heart.at(600, 392).rise(K.seg(lt, c13, c13 + 0.5, K.ease.back)).lift(K.lerp(190, 300, seg(c13, c13 + 2.5)))
        .pose({ bob: K.osc(lt, 2.2, 5) });
    }
  });

  /* ---------------- ACT 'lunch' ---------------- */
  Movie.act('lunch', {
    cast: {
      bench: { who: 'bench', x: 326, y: 322, d: 0.4 },             // they sit on a bench behind the table
      brian: { who: 'brian', outfit: 'vest', x: 250, y: 326 },
      marlin: { who: 'marlin', outfit: 'vest', x: 402, y: 326 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const seg = (a, b) => K.seg(lt, a, b);
      const talkB = Math.floor((lt - c[3]) / 1.2) % 2 === 0;          // who talks in the laughing beat
      const gate = seg(c[3], c[3] + 0.3) * (1 - seg(c[4], c[4] + 0.3));  // laughing window (c3 .. c4)
      const nodB = gate * K.osc(lt, 0.5, 4) * (talkB ? 1 : 0.3);
      const nodM = gate * K.osc(lt, 0.5, 4, 0.5) * (talkB ? 0.3 : 1);
      const leanB = gate * 5 * K.osc(lt, 1.2, 1);

      /* Brian (left): eats, glances at the clock, laughs, toasts, waves at camera */
      const eatB = lt < c[2] ? K.osc(lt, 1.6, 27.5) + 67.5 : 40;
      const armRb = track(lt, eatB, [[c[4], c[4] + 0.5, 110], [c[6], c[6] + 0.4, 8]]);
      const armLb = 8 + (waveArm(K, lt) - 8) * seg(c[6], c[6] + 0.4);
      const lookB = track(lt, 0, [[c[2], c[2] + 0.3, 1], [c[3], c[3] + 0.3, 0], [c[5], c[5] + 0.4, 1], [c[6], c[6] + 0.4, 0]]);
      const headB = track(lt, 0, [[c[2], c[2] + 0.3, -4], [c[3], c[3] + 0.3, 0]]) + nodB;
      let mouthB = 'smile';
      if (lt >= c[2] && lt < c[3]) mouthB = 'o';
      if (lt >= c[3] && lt < c[5]) mouthB = 'grin';
      if (lt >= c[5] && lt < c[6]) mouthB = 'smile';
      if (lt >= c[6]) mouthB = 'grin';
      C.brian.at(250, 326).pose({
        sit: 0.9, prop: lt < c[6] ? 'sandwich' : null, armR: armRb, armL: armLb, look: lookB, head: headB,
        lean: leanB, mouth: mouthB, blush: track(lt, 0, [[c[3], c[3] + 0.4, 0.9]])
      });

      /* Marlin (right): shy at first, looks at the clock, laughs, toasts with her right hand (flipped), waves */
      const flipM = lt >= c[4] && lt < c[6];
      const armRm0 = track(lt, 8, [[c[4], c[4] + 0.5, 110], [c[5] + 0.3, c[5] + 1.1, 40], [c[6] - 0.4, c[6] - 0.05, 8]]);
      const waveM = seg(c[6], c[6] + 0.4);
      const armRm = armRm0 * (1 - waveM) + waveM * waveArm(K, lt);
      // screen direction of her look: -1 = toward Brian (left), +1 = toward the clock/right
      const lookS = track(lt, 0, [[c[0], c[0] + 0.4, -1], [c[2], c[2] + 0.3, 1], [c[3], c[3] + 0.3, -1], [c[6], c[6] + 0.4, 0]]);
      let mouthM = 'smile';
      if (lt >= c[2] && lt < c[3]) mouthM = 'o';
      if (lt >= c[3] && lt < c[5]) mouthM = 'grin';
      if (lt >= c[5] && lt < c[6]) mouthM = 'smile';
      if (lt >= c[6]) mouthM = 'grin';
      C.marlin.at(402, 326).pose({
        sit: 0.9, flip: flipM, prop: flipM ? 'sandwich' : null, armR: armRm, armL: 8,
        look: mirror(flipM, lookS), head: track(lt, 0, [[c[2], c[2] + 0.3, -4], [c[3], c[3] + 0.3, 0]]) + nodM,
        lean: -leanB, mouth: mouthM, blush: track(lt, 0.5, [[c[3], c[3] + 0.3, 1]])
      });
    }
  });

  /* ---------------- ACT 'adventures' ---------------- */
  Movie.act('adventures', {
    cast: {
      marlin: { who: 'marlin', outfit: 'casual', x: 300, y: LANE },
      brian: { who: 'brian', outfit: 'casual', x: 450, y: LANE },
      oliver: { who: 'oliver', x: 540, y: DOG },
      sister: { who: 'sister', outfit: 'casual', scale: 0.72, x: 230, y: LANE },
      car: { who: 'car', x: 640, y: 380 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, c0 = c[0], c1 = c[1], c2 = c[2], c3 = c[3], c5 = c[5], c6 = c[6], c7 = c[7], c8 = c[8], c9 = c[9], c10 = c[10], c11 = c[11];
      const seg = (a, b) => K.seg(lt, a, b);

      /* Marlin */
      const mK = [[0, 300], [c2, 300], [c2 + 2.0, 330], [c3 + 0.8, 330], [c5, 600], [c7, 600], [c8, 700]];
      const mx = K.path(lt, mK, lin), mmv = K.moving(lt, mK), mdir = K.dir(lt, mK);
      const mw = mmv ? K.walk(lt, lt < c3 ? 0.6 : (lt < c5 ? 1 : 0.8), mdir) : {};
      const nodM = seg(c1, c1 + 0.3) * (1 - seg(c2 - 0.3, c2)) * K.osc(lt, 1, 5);
      const wvM = seg(c11 + 1.5, c11 + 1.9);
      let armLm = (mw.armL ?? 8) * (1 - wvM) + wvM * waveArm(K, lt);
      let armRm = (mw.armR ?? 8) * (1 - seg(c9 + 1.4, c9 + 1.8)) + 35 * seg(c9 + 1.4, c9 + 1.8);   // takes Oliver's leash when Brian runs
      if (lt >= c9 + 1.5) C.marlin.leash('oliver', 'R');
      let mouthM = 'smile';
      if (lt >= c1 && lt < c2) mouthM = 'grin';
      if (lt >= c2 && lt < c3 + 0.8) mouthM = 'flat';
      if (lt >= c8 + 0.5 && lt < c8 + 2.0) mouthM = 'o';             // yawn
      if (lt >= c11 + 1.5) mouthM = 'grin';
      C.marlin.at(mx, LANE).pose({
        ...mw, armL: armLm, armR: armRm, mouth: mouthM,
        look: track(lt, 0, [[c0, c0 + 0.4, 1], [c2, c2 + 0.3, -1], [c3 + 0.8, c3 + 1.2, 0], [c6, c6 + 0.4, -1], [c7, c7 + 0.4, 0], [c8, c8 + 0.4, 1], [c11, c11 + 0.4, 0]]),
        head: track(lt, 0, [[c2, c2 + 0.3, 6], [c3 + 0.8, c3 + 1.2, 0], [c8, c8 + 0.4, -7], [c11, c11 + 0.4, 0]]) + nodM,
        blush: 0
      });

      /* Brian */
      const bK = [[0, 450], [c0, 450], [c0 + 1.2, 400], [c2, 400], [c2 + 2.0, 440], [c3 + 0.8, 440], [c5, 700],
                  [c7, 700], [c8, 800], [c9 + 1.6, 800], [c9 + 2.8, 990], [c11 + 0.2, 990], [c11 + 1.4, 925]];
      const bx = K.path(lt, bK, lin), bmv = K.moving(lt, bK), bdir = K.dir(lt, bK);
      const run = lt >= c9 + 1.6 && lt < c9 + 2.8;
      const bw = bmv ? K.walk(lt, run ? 1.8 : 1, bdir) : {};
      let armRb = track(lt, 8, [[c1, c1 + 0.3, 150], [c2, c2 + 0.6, 8], [c3 + 0.3, c3 + 0.9, 35], [c9 + 1.5, c9 + 1.9, 150], [c11 + 0.2, c11 + 0.6, 8]]);
      const wvB = seg(c11 + 1.5, c11 + 1.9);
      armRb = armRb * (1 - wvB) + wvB * waveArm(K, lt);
      if (lt >= c3 + 0.3 && lt < c9 + 1.5) C.brian.leash('oliver', 'R');  // holds the leash (hand next to the dog) until Marlin takes it
      let mouthB = 'smile';
      if (lt >= c1 && lt < c1 + 0.6) mouthB = 'o';
      else if (lt >= c1 + 0.6 && lt < c2) mouthB = 'grin';
      if (lt >= c2 && lt < c3 + 0.8) mouthB = 'flat';
      if (lt >= c6 && lt < c6 + 1.0) mouthB = 'flat';
      if (lt >= c9 + 0.3 && lt < c9 + 2.8) mouthB = 'o';
      if (lt >= c10 + 0.7 && lt < c11 + 1.2) mouthB = 'grin';
      C.brian.at(bx, LANE).pose({
        ...bw, armR: armRb, armL: bw.armL ?? 8, mouth: mouthB,
        prop: lt >= c10 + 0.7 && lt < c11 + 0.2 ? 'phone' : null,
        look: track(lt, 0, [[c0, c0 + 0.4, -1], [c3 + 0.3, c3 + 0.7, 1], [c6, c6 + 0.4, -1], [c7, c7 + 0.4, 0], [c8, c8 + 0.4, 1], [c9, c9 + 0.3, -1], [c9 + 1.2, c9 + 1.6, 1], [c11, c11 + 0.4, 0]]),
        head: track(lt, 0, [[c2, c2 + 0.3, 6], [c3 + 0.3, c3 + 0.8, 0], [c8, c8 + 0.4, -7], [c9, c9 + 0.3, 0]])
      });

      /* Oliver: pops up, walks with them, sits to watch the moon, stands again for the wave */
      const oK = [[0, 540], [c3 + 0.8, 540], [c5, 810], [c7, 810], [c8, 910], [c9 + 1.6, 910], [c9 + 2.6, 815]];   // trots back to Marlin when Brian runs off
      const ox = K.path(lt, oK, lin), omv = K.moving(lt, oK), oBack = lt > c9 + 1.6 && lt < c9 + 2.6;
      const sitO = seg(c8, c8 + 0.6) * (1 - seg(c9 + 1.2, c9 + 1.6)) + seg(c9 + 2.6, c9 + 3.0) * (1 - seg(c11, c11 + 0.6));
      const wagFast = seg(c11, c11 + 0.4);
      const tailO = (K.osc(lt, 0.6, 15) + 25) * (1 - wagFast) + (K.osc(lt, 0.22, 25) + 30) * wagFast;
      C.oliver.at(ox, DOG).rise(K.seg(lt, c3, c3 + 0.5, K.ease.back))
        .pose({ ...(omv ? K.trot(lt, lt < c7 ? 1 : 0.5) : {}), flip: oBack, sit: omv ? 0 : sitO, tail: tailO, mouth: lt >= c3 ? 'open' : 'closed' });

      /* sister: pops up at c5, runs after them, waves, strolls along, looks at the moon */
      const sK = [[0, 230], [c5, 230], [c6 + 0.5, 500], [c7, 500], [c8, 605]];
      const sx = K.path(lt, sK, lin), smv = K.moving(lt, sK);
      const sw = smv ? K.walk(lt, lt < c6 + 0.5 ? 1.6 : 0.8, 1) : {};
      const wvS = seg(c6 + 0.5, c6 + 0.9) * (1 - seg(c7, c7 + 0.4)) + seg(c11 + 1.5, c11 + 1.9);
      const sArm = waveArm(K, lt, 140);
      C.sister.at(sx, LANE).rise(K.seg(lt, c5, c5 + 0.6, K.ease.back)).pose({
        ...sw, armL: (sw.armL ?? 8) * (1 - wvS) + wvS * sArm, armR: (sw.armR ?? 8) * (1 - wvS) + wvS * sArm,
        look: track(lt, 0, [[c5, c5 + 0.3, 1], [c6 + 0.5, c6 + 0.9, 0], [c8, c8 + 0.4, 1], [c11, c11 + 0.4, 0]]),
        head: track(lt, 0, [[c8, c8 + 0.4, -7], [c11, c11 + 0.4, 0]]),
        mouth: lt >= c6 + 0.5 ? 'grin' : 'smile'
      });

      /* the Uber: pops up outside her parents' house with a phone left on its roof, drives off to the right behind
         them and stops at the edge of the page; Brian catches it and takes the phone */
      const carX = K.path(lt, [[0, 250], [c9 + 0.2, 250], [c9 + 2.6, 1075]], lin);
      C.car.at(carX, 386).rise(K.seg(lt, c9 - 0.5, c9 - 0.1, K.ease.back)).pose({ phone: lt < c10 + 0.7, roll: carX * 3 });
    }
  });
})();
