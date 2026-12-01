/* Acts C: japan, proposal, date, next. Every time comes from cue.caps (caption start, spread-local seconds). */
(() => {
  const END = 1e9;
  // 0..1 window: eases in from a over fi s, eases out before b over fo s (b may be END = "until the end")
  const env = (K, lt, a, b, fi = 0.35, fo = 0.35) => Math.min(K.seg(lt, a, a + fi), 1 - K.seg(lt, b - fo, b));
  // a short blink-like pulse between a and b (0 outside)
  const pulse = (K, lt, a, b) => Math.sin(Math.PI * K.lin(lt, a, b));

  /* ------------------------------------------------------------------ JAPAN (scene: right page) */
  Movie.act('japan', {
    cast: {
      brian:  { who: 'brian',  outfit: 'winter', x: 700,  y: 372, scale: 0.97, d: 0.5 },
      marlin: { who: 'marlin', outfit: 'winter', x: 1100, y: 370, scale: 0.94, d: 0.65 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, path = k => K.path(lt, k);

      // BRIAN: wave, look at the gate, snack, reach for the ring box, kneel, then freeze
      const walkP = K.seg(lt, c[4] + 0.2, c[4] + 1.7);
      const walking = walkP > 0 && walkP < 1;
      const wf = walking ? K.walk(lt, 1, 1) : {};
      const bWave = env(K, lt, c[0] - 0.2, c[1] + 0.4) * K.wave(lt);
      const snack = env(K, lt, c[3] + 0.5, c[4] - 0.2, 0.3, 0.3);
      C.brian.at(K.lerp(700, 760, walkP), 372).pose({
        ...wf,
        armL: bWave,
        armR: path([[0, 0], [c[3] - 0.2, 0], [c[3] + 0.5, -35], [c[4] - 0.2, -35], [c[4] + 0.5, 70], [c[5], 70], [c[5] + 0.4, 60]])
              + K.osc(lt, 1.6, 8) * snack,
        kneel: 0.5 * K.seg(lt, c[4] + 0.2, c[4] + 1.2) * (1 - K.seg(lt, c[5], c[5] + 0.5)),
        lean: walking ? wf.lean : path([[c[3], 0], [c[3] + 0.6, 6], [c[4] - 0.2, 6], [c[4] + 0.4, 0]]),
        head: path([[c[2], 0], [c[2] + 0.5, -5], [c[3] - 0.1, -5], [c[3] + 0.4, 0], [c[5] + 0.6, 0], [c[5] + 1.3, 10]])
              + K.osc(lt, 1.4, 3) * env(K, lt, c[3] + 0.5, c[4] - 0.2, 0.3, 0.3),
        look: path([[c[4] - 0.1, 0], [c[4] + 0.3, 1]]),
        mouth: lt >= c[5] ? 'o' : lt >= c[3] ? 'grin' : 'smile',
        prop: lt >= c[4] + 0.2 && lt < c[5] ? 'ringbox'
            : lt >= c[3] - 0.2 && lt < c[4] - 0.05 ? 'sandwich' : null,
        bob: (walking ? wf.bob : 0) + K.osc(lt, 3.2, 1.2)
      });

      // MARLIN: wave, take a photo, look up, grin, rub belly, then turn green
      const mWave = env(K, lt, c[0] - 0.2, c[1] - 0.1) * K.wave(lt);
      const camUp = K.seg(lt, c[1] - 0.1, c[1] + 0.35) * (1 - K.seg(lt, c[2] + 0.1, c[2] + 0.6)) * 120;
      const rub = env(K, lt, c[3] - 0.1, c[4] - 0.1, 0.4, 0.4);
      const sick = lt >= c[5];
      C.marlin.at(1100, 370).pose({
        armL: path([[0, 0], [c[3] - 0.1, 0], [c[3] + 0.4, -25], [c[4] - 0.1, -25], [c[4] + 0.5, 30], [c[5] - 0.1, 30], [c[5] + 0.3, -30]])
              + K.osc(lt, 0.9, 6) * rub,
        armR: mWave + camUp
              + path([[0, 0], [c[3] - 0.1, 0], [c[3] + 0.4, -25], [c[4] - 0.1, -25], [c[4] + 0.5, 0], [c[5] - 0.1, 0], [c[5] + 0.3, -30]])
              - K.osc(lt, 0.9, 6) * rub,
        lean: path([[c[3], 0], [c[3] + 0.5, -6], [c[4] - 0.2, -6], [c[4] + 0.4, 0], [c[5], 0], [c[5] + 0.5, 7]])
              + K.seg(lt, c[5] + 0.5, c[5] + 0.9) * K.osc(lt, 0.8, 1.5),
        head: path([[c[2], 0], [c[2] + 0.5, -5], [c[3] - 0.2, -5], [c[3] + 0.3, 0]])
              + (sick ? K.osc(lt, 1.3, 2) : 0),
        look: path([[c[4] - 0.1, 0], [c[4] + 0.4, -1]]),
        mouth: sick ? 'sick' : lt >= c[2] ? 'grin' : 'smile',
        blink: sick ? 0.4 : pulse(K, lt, c[1] + 0.7, c[1] + 0.95),
        blush: sick ? 0.4 : 0,
        prop: lt >= c[1] - 0.1 && lt < c[2] + 0.3 ? 'camera' : null,
        bob: K.osc(lt, 3.4, 1.2)
      });
    }
  });

  /* ------------------------------------------------------------------ PROPOSAL (scene: left page) */
  Movie.act('proposal', {
    cast: {
      marlin: { who: 'marlin', outfit: 'party',  x: 470, y: 384, scale: 0.95, d: 0.5 },
      brian:  { who: 'brian',  outfit: 'party',  x: 145, y: 384, scale: 0.98, d: 0.65 },
      sister: { who: 'sister', outfit: 'casual', x: 560, y: 396, scale: 0.72 },
      oliver: { who: 'oliver', x: 60, y: 398, scale: 0.9 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, path = k => K.path(lt, k);

      // BRIAN: kneels with the ring box, then stands up with it raised
      const kneel = K.seg(lt, c[1], c[1] + 0.7) * (1 - K.seg(lt, c[4] + 0.1, c[4] + 1.0));
      C.brian.at(145, 384).pose({
        kneel,
        armR: path([[0, 0], [c[1], 0], [c[1] + 0.6, 70], [c[1] + 1.8, 85], [c[4], 85], [c[4] + 0.8, 150]]),
        head: path([[c[1] + 0.3, 0], [c[1] + 1.0, -6], [c[4] - 0.1, -6], [c[4] + 0.5, 0]]),
        look: path([[c[0], 0], [c[0] + 0.4, 1]]),
        mouth: lt >= c[2] ? 'grin' : 'smile',
        prop: lt >= c[1] + 0.2 ? 'ringbox' : null,
        bob: K.osc(lt, 3.2, 1)
      });

      // MARLIN: cheers, hands to her chest, gasps, then jumps for joy
      const arms = path([[0, 0], [c[0] - 0.1, 0], [c[0] + 0.3, 160], [c[1], 160], [c[1] + 0.6, 30], [c[2], 30],
                         [c[2] + 0.25, -125], [c[3], -125], [c[3] + 0.6, 30], [c[4], 30], [c[4] + 0.3, 160]]);
      const gasp = c[2] + 0.3 <= lt && lt < c[3] + 0.3;
      C.marlin.at(470, 384).pose({
        armL: arms,
        armR: arms,
        look: path([[c[1], 0], [c[1] + 0.4, -1], [c[3], -1], [c[3] + 0.4, 0]]),
        mouth: gasp ? 'o' : 'grin',
        blush: K.seg(lt, c[2], c[2] + 0.4),
        head: K.osc(lt, 0.6, 1.5) * K.seg(lt, c[2], c[2] + 0.3) * (1 - K.seg(lt, c[3] - 0.2, c[3] + 0.3)),
        bob: K.hop(lt, c[0] + 0.1, c[0] + 0.9, 16) + K.hop(lt, c[0] + 1.1, c[0] + 1.9, 16)
           + K.hop(lt, c[4] + 0.1, c[4] + 0.7, 26) + K.hop(lt, c[4] + 0.9, c[4] + 1.5, 22)
           + K.osc(lt, 3.4, 1.2)
      });

      // SISTER and OLIVER pop up in front of the crowd at caps[3]
      const up = K.seg(lt, c[3], c[3] + 0.6, K.ease.back);
      const cheer = K.seg(lt, c[4] - 0.1, c[4] + 0.3);
      C.sister.at(560, 396).rise(up).pose({
        armL: 130 + 30 * cheer + K.osc(lt, 0.5, 25) * (1 - cheer * 0.6),
        armR: 130 + 30 * cheer - K.osc(lt, 0.5, 25) * (1 - cheer * 0.6),
        mouth: 'grin',
        head: K.osc(lt, 2, 3),
        bob: K.hop(lt, c[4] + 0.1, c[4] + 0.7, 14) + K.osc(lt, 1.8, 1)
      });
      C.oliver.at(60, 398).rise(up).pose({
        mouth: lt >= c[3] ? 'open' : 'closed',
        tail: 35 + K.osc(lt, 0.3, 22),
        head: K.osc(lt, 1.6, 4),
        bob: K.hop(lt, c[4] + 0.1, c[4] + 0.7, 16) - Math.abs(K.osc(lt, 0.5, 2))
      });
    }
  });

  /* ------------------------------------------------------------------ DATE (scene: right page) */
  Movie.act('date', {
    cast: {
      // no wedding suit exists for brian in chars.js: 'party' is the formal stand-in
      brian:  { who: 'brian',  outfit: 'wedding', x: 640,  y: 396, scale: 0.95, d: 0.5 },
      marlin: { who: 'marlin', outfit: 'wedding', x: 1150, y: 396, scale: 0.93, d: 0.65 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, path = k => K.path(lt, k);
      const walkP = K.seg(lt, c[4] + 0.05, c[4] + 1.4);
      const walking = lt > c[4] + 0.05 && lt < c[4] + 1.4;
      const bw = walking ? K.walk(lt, 1, 1) : {}, mw = walking ? K.walk(lt, 1, -1) : {};
      const kiss = lt >= c[4] + 1.7 && lt < c[4] + 2.7;
      const kissTilt = path([[c[4] + 1.5, 0], [c[4] + 2.0, 1], [c[4] + 2.8, 1], [c[4] + 3.2, 0]]);
      const laugh = K.seg(lt, c[8], c[8] + 0.4);
      const shake = K.osc(lt, 0.5, 8) * K.seg(lt, c[7], c[7] + 0.2) * (1 - K.seg(lt, c[8], c[8] + 0.2));
      const waveIn = env(K, lt, c[0] - 0.2, c[2] + 0.1, 0.35, 0.3) * K.wave(lt);

      // BRIAN
      const brianArms = path([[0, 0], [c[2], 0], [c[2] + 0.3, 160], [c[3], 160], [c[3] + 0.4, 95], [c[4] + 0.2, 95],
                              [c[4] + 0.8, 35], [c[5] + 0.9, 35], [c[5] + 1.3, 55], [c[8], 55], [c[8] + 0.4, 40]]);
      C.brian.at(K.lerp(640, 845, walkP), lt > c[4] ? 398 : 396).pose({
        ...bw,
        armL: waveIn + path([[0, 0], [c[2], 0], [c[2] + 0.3, 160], [c[3], 160], [c[3] + 0.4, 0],
                             [c[5] + 0.9, 0], [c[5] + 1.3, 55], [c[8], 55], [c[8] + 0.4, 40]]),
        armR: brianArms,
        lean: (walking ? bw.lean : 0) + kissTilt * 8 - laugh * 4,
        head: shake + kissTilt * 6 + K.osc(lt, 2.4, 1.5) * laugh,
        look: path([[c[3], 0], [c[3] + 0.3, 1], [c[7], 1], [c[7] + 0.3, 0]]),
        mouth: kiss ? 'kiss' : lt >= c[8] ? 'grin' : lt >= c[7] ? 'flat'
             : (lt >= c[5] + 0.9 && lt < c[6] + 0.5) ? 'o' : 'smile',
        blink: kiss ? 1 : undefined,
        blush: K.seg(lt, c[4] + 1.6, c[4] + 2.0),
        bob: (walking ? bw.bob : 0) - Math.abs(K.osc(lt, 0.6, 4)) * laugh + K.hop(lt, c[2] + 0.1, c[2] + 0.9, 16)
           + K.hop(lt, c[2] + 1.1, c[2] + 1.9, 16) + K.osc(lt, 3.2, 1)
      });

      // MARLIN
      const marlinArms = path([[0, 0], [c[2], 0], [c[2] + 0.3, 160], [c[3], 160], [c[3] + 0.4, 20]]);
      const marlinPoint = path([[0, 0], [c[2], 0], [c[2] + 0.3, 160], [c[3], 160], [c[3] + 0.4, 95], [c[4] + 0.3, 95],
                                [c[4] + 0.9, 35], [c[5] + 0.9, 35], [c[5] + 1.3, 20]]);
      C.marlin.at(K.lerp(1150, 955, walkP), lt > c[4] ? 398 : 396).pose({
        ...mw,
        armL: marlinPoint,
        armR: K.wave(lt) * env(K, lt, c[0] - 0.2, c[2] + 0.1, 0.35, 0.3) + marlinArms,
        lean: (walking ? mw.lean : 0) - kissTilt * 8 + laugh * 4,
        head: path([[c[6], 0], [c[6] + 0.4, 12], [c[7] - 0.1, 12], [c[7] + 0.1, 0]])
              + shake - kissTilt * 6 + K.osc(lt, 2.4, 1.5) * laugh,
        look: path([[c[3], 0], [c[3] + 0.3, -1], [c[7], -1], [c[7] + 0.3, 0]]),
        mouth: kiss ? 'kiss' : lt >= c[8] ? 'grin' : lt >= c[7] ? 'flat' : 'smile',
        blink: kiss ? 1 : undefined,
        blush: K.seg(lt, c[4] + 1.6, c[4] + 2.0),
        prop: 'bouquet',
        bob: (walking ? mw.bob : 0) - Math.abs(K.osc(lt, 0.6, 4)) * laugh + K.hop(lt, c[2] + 0.1, c[2] + 0.9, 18)
           + K.hop(lt, c[2] + 1.1, c[2] + 1.9, 18) + K.osc(lt, 3.4, 1.2)
      });
    }
  });

  /* ------------------------------------------------------------------ NEXT (last spread, scene: right page) */
  Movie.act('next', {
    cast: {
      // outfit recap: one entry per outfit, paper-flipped in and out at the same spot
      bV: { who: 'brian',  outfit: 'vest',   x: 660,  y: 384, scale: 0.95 },
      bC: { who: 'brian',  outfit: 'casual', x: 660,  y: 384, scale: 0.95 },
      bP: { who: 'brian',  outfit: 'wedding', x: 660,  y: 384, scale: 0.95 },
      mV: { who: 'marlin', outfit: 'vest',   x: 1140, y: 384, scale: 0.93 },
      mC: { who: 'marlin', outfit: 'casual', x: 1140, y: 384, scale: 0.93 },
      mW: { who: 'marlin', outfit: 'wedding', x: 1140, y: 384, scale: 0.93 },
      oliver: { who: 'oliver', x: 790,  y: 392, scale: 1 },
      cherry: { who: 'cherry', x: 990,  y: 396, scale: 1.1 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, path = k => K.path(lt, k);
      // outfit windows: vest -> casual at caps[0]+1.4 (out, then in 0.25 s later) -> wedding at caps[2]
      const inT = (s, e) => Math.min(K.seg(lt, s, s + 0.3), 1 - K.seg(lt, e, e + 0.25));
      const rVest = inT(0.4, c[0] + 1.4), rCas = inT(c[0] + 1.65, c[2]), rWed = inT(c[2] + 0.25, END);
      // waves: start of the montage, the final hands-up wave, and the wave after the kiss
      const wave = (env(K, lt, 0.9, c[1] - 0.1) + env(K, lt, c[5], c[7] + 0.6) + env(K, lt, c[7] + 2.3, END)) * K.wave(lt);
      const kissWin = lt >= c[7] + 0.9 && lt < c[7] + 2.2;
      const kissTilt = path([[c[7] + 0.6, 0], [c[7] + 1.2, 1], [c[7] + 2.0, 1], [c[7] + 2.4, 0]]);
      const sway = K.seg(lt, c[3] + 0.4, c[3] + 0.7) * (1 - K.seg(lt, c[4] + 0.5, c[4] + 0.9));
      const swayA = sway * K.osc(lt, 1.2, 10);
      const hops = K.hop(lt, c[2] + 0.3, c[2] + 1.0, 18) + K.hop(lt, c[2] + 1.2, c[2] + 1.9, 18)
                 + K.hop(lt, c[5] + 0.2, c[5] + 0.9, 14) + K.hop(lt, c[6] + 0.2, c[6] + 0.9, 14);
      const kissBlush = kissWin ? 1 : 0;

      const brianPose = {
        armL: wave + path([[c[2] + 0.25, 0], [c[2] + 0.55, 160], [c[3], 160], [c[3] + 0.4, 60], [c[4] + 0.5, 60], [c[4] + 0.9, 0], [END, 0]]) + swayA,
        armR: path([[0, 0], [c[1] + 1.0, 0], [c[1] + 1.5, 60], [c[2] + 0.25, 60], [c[2] + 0.55, 160], [c[3], 160],
                    [c[3] + 0.4, 60], [c[4] + 0.5, 60], [c[4] + 0.9, 0], [END, 0]]) - swayA,
        lean: kissTilt * 8 + sway * K.osc(lt, 1.6, 4),
        head: kissTilt * 8 + K.osc(lt, 2.4, 1.5),
        look: path([[c[7] + 0.6, 0], [c[7] + 1.2, 1], [c[7] + 2.0, 1], [c[7] + 2.4, 0]]),
        mouth: kissWin ? 'kiss' : lt >= c[3] ? 'grin' : 'smile',
        blink: kissWin ? 1 : undefined,
        blush: kissBlush,
        prop: lt >= c[1] + 1.1 && lt < c[2] ? 'keys' : null,
        bob: hops + K.osc(lt, 3.2, 1)
      };
      const marlinPose = {
        armL: path([[c[2] + 0.25, 0], [c[2] + 0.55, 160], [c[3], 160], [c[3] + 0.4, 60], [c[4] + 0.5, 60], [c[4] + 0.9, 0], [END, 0]]) - swayA,
        armR: wave + path([[c[2] + 0.25, 0], [c[2] + 0.55, 160], [c[3], 160], [c[3] + 0.4, 60], [c[4] + 0.5, 60], [c[4] + 0.9, 0], [END, 0]]) + swayA,
        lean: -kissTilt * 8 - sway * K.osc(lt, 1.6, 4),
        head: -kissTilt * 8 + K.seg(lt, c[1] - 0.3, c[1] + 0.2) * (1 - K.seg(lt, c[2], c[2] + 0.3)) * 6 + K.osc(lt, 2.4, 1.5),
        look: path([[c[1], 0], [c[1] + 0.3, -1], [c[2], -1], [c[2] + 0.3, 0], [c[7] + 0.6, 0], [c[7] + 1.2, -1], [c[7] + 2.0, -1], [c[7] + 2.4, 0]]),
        mouth: kissWin ? 'kiss' : lt >= c[3] ? 'grin' : 'smile',
        blink: kissWin ? 1 : undefined,
        blush: kissBlush,
        prop: lt >= c[2] + 0.25 ? 'bouquet' : null,
        bob: hops + K.osc(lt, 3.4, 1.2)
      };
      const dogPose = phase => ({
        mouth: lt >= c[1] + 0.3 ? 'open' : 'closed',
        tail: 25 + K.osc(lt, 0.35, 22) * (phase ? 1 : 0.5),
        head: K.osc(lt, 2.4, 3),
        bob: -Math.abs(K.osc(lt, 0.5, 4)) * (lt >= c[1] ? 1 : 0)
      });

      // before the kiss the couple walks together, behind the dogs (director's patch)
      const together = K.seg(lt, c[6] + 1.0, c[7] + 0.7);
      const bx = K.lerp(660, 845, together), mx = K.lerp(1140, 958, together);
      if (together > 0 && together < 1) {
        const wb = K.walk(lt, 1, 1), wm = K.walk(lt + 0.3, 1, -1);
        Object.assign(brianPose, { liftL: wb.liftL, liftR: wb.liftR, legL: wb.legL, legR: wb.legR, bob: brianPose.bob + wb.bob });
        Object.assign(marlinPose, { liftL: wm.liftL, liftR: wm.liftR, legL: wm.legL, legR: wm.legR, bob: marlinPose.bob + wm.bob });
      }
      // paper-flip outfits (vest / casual / wedding) at the same spot
      C.bV.at(660, 384).rise(rVest).pose(brianPose);
      C.bC.at(660, 384).rise(rCas).pose(brianPose);
      C.bP.at(bx, 380).rise(rWed).pose(brianPose);
      C.mV.at(1140, 384).rise(rVest).pose(marlinPose);
      C.mC.at(1140, 384).rise(rCas).pose(marlinPose);
      C.mW.at(mx, 380).rise(rWed).pose(marlinPose);

      // dog parents: pop up at caps[1], stay to the end
      C.oliver.at(790, 392).rise(K.seg(lt, c[1], c[1] + 0.5, K.ease.back)).pose(dogPose(true));
      C.cherry.at(990, 396).rise(K.seg(lt, c[1] + 0.1, c[1] + 0.6, K.ease.back)).pose(dogPose(false));
    }
  });
})();
