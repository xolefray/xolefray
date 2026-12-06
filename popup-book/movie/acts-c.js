/* Acts C (v4, whole-book literal acting): japan, proposal, date, next.
   Every time comes from cue.caps (caption start, spread-local seconds). */
(() => {
  // dog tail wag
  const wag = (K, lt, base = 25, amp = 20) => base + K.osc(lt, 0.38, amp);

  /* ------------------------------------------------------------------ JAPAN (scene: left street, right temple) */
  Movie.act('japan', {
    cast: {
      marlin:   { who: 'marlin', outfit: 'winter', x: 150, y: 396 },
      brian:    { who: 'brian', outfit: 'winter', x: 270, y: 396 },
      suitcase: { who: 'suitcase', x: 80, y: 398 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const wEnd = c[1] + Math.max(c[3] - c[1], 550 / 150);      // arrive by c[3] (later only if that walk would be too fast)
      const mk = [[0, 150], [c[1], 150], [wEnd, 700]];
      const bk = [[0, 270], [c[1], 270], [wEnd, 820]];
      const mx = K.path(lt, mk), bx = K.path(lt, bk);
      const mv = K.moving(lt, mk);
      const wf = mv ? K.walk(lt, 1, 1) : {};
      const arrived = lt >= wEnd;
      const amazed = arrived && lt < c[3];
      const eatM = lt >= c[3] && lt < c[5];           // Marlin eats until she gets sick
      const eatB = lt >= c[3] && lt < c[4];           // Brian eats until he takes out the ring box
      const ring = lt >= c[4] && lt < c[5] + 0.1;
      const sick = lt >= c[5];

      // suitcase rolls behind Marlin
      C.suitcase.at(mx - 75, 398).pose({ roll: mx * 3 });

      // BRIAN (on Marlin's right after the walk: flip so his prop hand points at her)
      const bKneel = K.seg(lt, c[4], c[4] + 1.5) * (1 - K.seg(lt, c[5], c[5] + 0.5));
      C.brian.at(bx, 396).pose({
        ...(mv ? wf : {}),
        flip: arrived,
        armL: mv ? wf.armL : (lt < c[1] ? 35 : 0),                       // holds hands with Marlin before the walk
        armR: mv ? wf.armR
            : eatB ? 72 + K.osc(lt, 1.2, 23)
            : ring ? 60
            : sick ? 75                                                 // reaches out to help her
            : 0,
        kneel: bKneel,
        lean: mv ? wf.lean : 0,
        head: amazed ? -5 : sick ? 10 : eatB ? K.osc(lt, 1.6, 4) : K.osc(lt, 3.2, 1.2),
        look: mv ? 1 : (lt < c[1] ? -1 : amazed ? K.osc(lt, 2.2, 0.8) : eatB ? 1 : ring ? -1 : 0),
        mouth: sick ? 'o' : amazed ? 'o' : eatB ? 'grin' : 'smile',
        prop: eatB ? 'ramen' : ring ? 'ringbox' : null,
        bob: mv ? wf.bob : 0
      });

      // MARLIN (eats with her bowl; the bowl sits between them)
      C.marlin.at(mx, 396).pose({
        ...(mv ? wf : {}),
        armL: sick ? -30 : mv ? wf.armL : 0,
        armR: sick ? -30 : mv ? wf.armR : eatM ? 72 + K.osc(lt, 1.2, 23) : (lt < c[1] ? 35 : 0),
        lean: sick ? 7 + K.osc(lt, 0.7, 3) : mv ? wf.lean : 0,
        head: amazed ? -5 : eatM && !sick ? K.osc(lt, 1.6, 4) : 0,
        look: mv ? 1 : (lt < c[3] ? (amazed ? K.osc(lt, 2.2, 0.8) : 1) : (lt < c[4] ? 1 : lt < c[5] ? -1 : 0)),
        mouth: sick ? 'sick' : amazed ? 'o' : eatM ? 'grin' : 'smile',
        blink: sick ? 0.5 : undefined,
        prop: eatM && !sick ? 'ramen' : null,
        bob: mv ? wf.bob : 0
      });
    }
  });

  /* ------------------------------------------------------------------ PROPOSAL (birthday party, right page: family) */
  Movie.act('proposal', {
    cast: {
      brian:  { who: 'brian', outfit: 'party', x: 215, y: 396 },
      marlin: { who: 'marlin', outfit: 'party', x: 345, y: 396 },
      sister: { who: 'sister', scale: 0.72, x: 655, y: 396 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const kneel = K.seg(lt, c[1], c[1] + 1.0) * (1 - K.seg(lt, c[4], c[4] + 0.6));
      const clap = -20 + K.osc(lt, 0.5, 12);
      const mStepK = [[0, 345], [c[4] + 1.2, 345], [c[4] + 2.0, 320]];
      const mStep = K.path(lt, mStepK), mStepMv = K.moving(lt, mStepK);

      // BRIAN: claps, kneels, holds up the ring box, stands up with it high
      C.brian.at(215, 396).pose({
        kneel,
        armL: lt < c[1] ? clap : 0,
        armR: lt < c[1] ? clap : K.path(lt, [[c[1], 0], [c[2], 30], [c[2] + 0.6, 95], [c[4], 95], [c[4] + 0.6, 150]]),
        prop: lt >= c[2] ? 'ringbox' : null,
        head: K.path(lt, [[c[1], 0], [c[1] + 0.8, -6], [c[4], -6], [c[4] + 0.5, 0]]) + K.osc(lt, 3, 1.5),
        look: 1,
        mouth: kneel > 0.05 && lt < c[4] ? 'smile' : 'grin'
      });

      // MARLIN (birthday girl): cheers, gasps, looks at the family, nods, jumps, steps closer
      const armsUp = lt < c[4]
        ? K.path(lt, [[0, 150], [c[1] + 0.2, 150], [c[2], 60]])
        : K.path(lt, [[c[4], 60], [c[4] + 0.4, 150]]);
      const amazed = lt >= c[2] && lt < c[4];
      C.marlin.at(mStep, 396).pose({
        ...(mStepMv ? K.walk(lt, 0.6, -1) : {}),
        armL: armsUp,
        armR: armsUp,
        bob: K.hop(lt, c[0] + 0.2, c[0] + 1.0, 18)
           + K.hop(lt, c[4] + 0.1, c[4] + 0.7, 22) + K.hop(lt, c[4] + 0.9, c[4] + 1.5, 22),
        blush: lt >= c[2] ? 1 : (lt >= c[4] ? 1 : 0),
        lean: amazed ? K.osc(lt, 0.35, 1.5) : 0,
        look: K.path(lt, [[0, 0], [c[0] + 0.3, 0], [c[1], -1], [c[3] - 0.2, -1], [c[3] + 0.5, 1], [c[3] + 1.3, 1], [c[3] + 2.1, -1]]),
        head: lt >= c[4] && lt < c[4] + 1.8 ? K.osc(lt, 0.6, 7) : 0,
        mouth: amazed ? 'o' : 'grin'
      });

      // SISTER: pops up at c[3] and cheers (hopping)
      const sRise = K.seg(lt, c[3], c[3] + 0.5, K.ease.back);
      C.sister.rise(sRise).at(655, 396).pose({
        armL: 150, armR: 150,
        mouth: 'grin',
        look: -1,
        bob: lt < c[3] + 0.5 ? 0 : -Math.max(0, K.osc(lt, 1.1, 14))
      });
    }
  });

  /* ------------------------------------------------------------------ DATE (beach page -> wedding arch on the right) */
  Movie.act('date', {
    cast: {
      bC: { who: 'brian', outfit: 'casual', x: 400, y: 396 },
      mC: { who: 'marlin', outfit: 'casual', x: 510, y: 396 },
      bW: { who: 'brian', outfit: 'wedding', x: 400, y: 396 },
      mW: { who: 'marlin', outfit: 'wedding', x: 510, y: 396 },
      kiss: { who: 'bigheart', x: 895, y: 400 }                      // covers the kiss
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const T = c[2] + 0.9, fl = K.seg(lt, T, T + 0.35);          // casual -> wedding paper flip ("in a whole new way!")
      const wS = c[2] + 1.5, wE = c[4] + 0.3;                    // unhurried walk to the arch
      const bk = [[0, 400], [wS, 400], [wE, 840]], mk = [[0, 510], [wS, 510], [wE, 950]];
      const bx = K.path(lt, bk), mx = K.path(lt, mk);
      const mv = K.moving(lt, bk);
      const wf = mv ? K.walk(lt, 1, 1) : {};
      const up = lt >= c[2] && lt < c[2] + 0.8;                  // little hop with arms up
      const kissOn = lt >= c[4] + 1.2 && lt < c[4] + 2.5;
      const pointing = lt >= c[5];
      const shrug = lt >= c[7] && lt < c[8];
      const laugh = lt >= c[8];
      const waveB = laugh && lt >= c[8] + 1.2;
      const hop = K.hop(lt, c[2], c[2] + 0.8, 20);

      const armsB = {
        armL: mv ? wf.armL : up ? 150 : pointing ? 105 : shrug || laugh ? (shrug ? 50 : 55) : 0,
        armR: mv ? wf.armR : up ? 150 : shrug || laugh ? (shrug ? 50 : 55) : pointing ? 0 : (lt < c[5] ? 35 : 0)
      };
      const armsM = {
        armL: mv ? wf.armL : up ? 150 : shrug || laugh ? (shrug ? 50 : 55) : (lt < c[5] ? 35 : 0),
        armR: mv ? wf.armR : up ? 150 : shrug || laugh ? (shrug ? 50 : 55) : 0
      };
      const mouthOf = () => (kissOn ? 'kiss' : pointing && lt < c[7] ? 'o' : shrug ? 'flat' : laugh ? 'grin' : 'smile');
      const turn = lt >= c[1];

      const bP = {
        ...(mv ? wf : {}),
        ...armsB,
        bob: hop,
        lean: mv ? wf.lean : kissOn ? 6 : laugh ? K.osc(lt, 1.0, 3) : 0,
        head: shrug ? K.osc(lt, 0.5, 8) : 0,
        look: mv ? 1 : turn && lt < c[5] ? 1 : pointing && lt < c[7] ? -1 : (kissOn ? 1 : 0),
        mouth: mouthOf(),
        blink: kissOn ? 1 : undefined,
        blush: kissOn || (wE <= lt) ? 1 : 0
      };
      if (lt < c[0]) bP.lean = K.osc(lt, 2.6, 2.5);               // gentle sway while holding hands
      if (laugh && waveB) bP.armL = K.wave(lt);
      const mP = {
        ...(mv ? wf : {}),
        ...armsM,
        bob: hop,
        lean: mv ? wf.lean : kissOn ? -6 : laugh ? K.osc(lt, 1.0, 3) : 0,
        head: shrug ? K.osc(lt, 0.5, 8) : 0,
        look: mv ? 1 : turn && lt < c[5] ? -1 : pointing && lt < c[7] ? -1 : (kissOn ? -1 : 0),
        mouth: mouthOf() === 'o' ? 'smile' : mouthOf(),
        blink: kissOn ? 1 : undefined,
        blush: kissOn || (wE <= lt) ? 1 : 0,
        prop: lt >= T + 0.35 ? 'bouquet' : null
      };
      if (lt < c[0]) mP.lean = K.osc(lt, 2.6, 2.5, 0.2);
      if (laugh && waveB) mP.armR = K.wave(lt);
      if (lt < c[0]) { bP.look = 0; mP.look = 0; }

      // paper flip into the wedding outfits at c[3]
      C.bC.rise(1 - fl).at(bx, 396).pose(bP);
      C.bW.rise(fl).at(bx, 396).pose(bP);
      C.mC.rise(1 - fl).at(mx, 396).pose(mP);
      C.mW.rise(fl).at(mx, 396).pose(mP);
      K.kissHeart(C.kiss, lt, c[4] + 1.2, c[4] + 2.5, (bx + mx) / 2, 3.8);
    }
  });

  /* ------------------------------------------------------------------ NEXT (paper road left, family banner right) */
  Movie.act('next', {
    cast: {
      bV: { who: 'brian', outfit: 'vest', x: 110, y: 396 },
      bC: { who: 'brian', outfit: 'casual', x: 110, y: 396 },
      bW: { who: 'brian', outfit: 'wedding', x: 110, y: 396 },
      mV: { who: 'marlin', outfit: 'vest', x: 225, y: 396 },
      mC: { who: 'marlin', outfit: 'casual', x: 225, y: 396 },
      mW: { who: 'marlin', outfit: 'wedding', x: 225, y: 396 },
      oliver: { who: 'oliver', x: 0, y: 400 },
      cherry: { who: 'cherry', scale: 1.15, x: 0, y: 400 },
      heart:  { who: 'heart', x: 0, y: 392 },
      kiss:   { who: 'bigheart', x: 0, y: 400 }                    // covers the kiss
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, end = cue.endCard;
      const T1 = c[0] + 1.5, T2 = c[2];                            // vest -> casual (T1), casual -> wedding (T2)
      const sA = K.seg(lt, T1, T1 + 0.35), sB = K.seg(lt, T1 + 0.35, T1 + 0.7);
      const sC = K.seg(lt, T2, T2 + 0.35), sD = K.seg(lt, T2 + 0.35, T2 + 0.7);
      const riseV = 1 - sA, riseC = sB * (1 - sC), riseW = sD;     // sequential paper flips
      const vest = lt < T1 + 0.35, casual = lt >= T1 + 0.35 && lt < T2 + 0.35, wedding = lt >= T2 + 0.35;

      const bk = [[0, 110], [c[1], 260], [c[2], 420], [c[3], 790]];
      const bx = K.path(lt, bk, K.ease.sine), mx = bx + 115;
      const mv = K.moving(lt, bk);
      const wf = mv ? K.walk(lt, 1, 1) : {};
      const dog = mv ? K.trot(lt, 1) : {};
      const still = lt >= c[3];
      const family = lt >= c[3] && lt < c[5];                     // laughing together
      const waving = lt >= c[5] && lt < c[7] + 0.2;               // faces the camera and waves
      const kiss = lt >= c[7] + 0.2 && lt < c[7] + 1.6;
      const endWave = end != null && lt >= end;
      const up = lt >= c[2] && lt < c[2] + 1.2;                   // arms up in the wedding hop
      const keysUp = lt >= c[1] + 1.3 && lt < T2;                 // Brian holds keys up for "homeowners"
      const hopB = still && lt >= c[6] ? K.hop(lt, c[6], c[6] + 0.6, 18) : 0;

      // BRIAN
      const bP = {
        ...(mv ? wf : {}),
        armL: up ? 150 : vest ? (mv ? wf.armL : 0) : endWave || waving ? K.wave(lt) : mv ? wf.armL : 0,
        armR: keysUp || up ? 150 : vest ? K.wave(lt) : mv ? wf.armR : 0,
        prop: keysUp ? 'keys' : (casual && lt < c[1] + 0.1 ? 'book' : null),
        lean: family ? K.osc(lt, 1.2, 3) : (kiss ? 6 : 0),
        look: mv ? 1 : (kiss || family ? 1 : (waving || endWave ? 0 : 0)),
        mouth: kiss ? 'kiss' : family || endWave ? 'grin' : 'smile',
        blink: kiss ? 1 : undefined,
        blush: kiss ? 1 : 0,
        bob: mv ? wf.bob : hopB
      };

      // MARLIN
      const mP = {
        ...(mv ? wf : {}),
        armL: up ? 150 : vest ? K.wave(lt) : mv ? wf.armL : 0,
        armR: up ? 150 : endWave || waving ? K.wave(lt) : mv ? wf.armR : 0,
        prop: casual && lt < c[1] + 0.1 ? 'book' : (wedding && !up ? 'bouquet' : null),
        lean: family ? K.osc(lt, 1.2, 3) : (kiss ? -6 : 0),
        look: mv ? 1 : (kiss || family ? -1 : 0),
        mouth: kiss ? 'kiss' : family || endWave ? 'grin' : 'smile',
        blink: kiss ? 1 : undefined,
        blush: kiss ? 1 : 0,
        bob: mv ? wf.bob : hopB
      };

      // the outfits (same pose for every entry of a person; only rise differs)
      C.bV.rise(riseV).at(bx, 396).pose(bP);
      C.bC.rise(riseC).at(bx, 396).pose(bP);
      C.bW.rise(riseW).at(bx, 396).pose(bP);
      C.mV.rise(riseV).at(mx, 396).pose(mP);
      C.mC.rise(riseC).at(mx, 396).pose(mP);
      C.mW.rise(riseW).at(mx, 396).pose(mP);

      // leashes: Brian holds Oliver on his left, Marlin holds Cherry on her right (drawn only while the holder is visible)
      if (lt >= c[1] + 0.4 && lt < T2) { C.bC.leash('oliver', 'L'); C.mC.leash('cherry', 'R'); }   // only while they walk as dog parents

      // dogs pop up beside them at c[1], then follow at fixed offsets; Oliver sits at c[3]
      const dogRise = K.seg(lt, c[1], c[1] + 0.5, K.ease.back);
      const sit = mv ? 0 : K.seg(lt, c[3], c[3] + 0.8);
      const mouthD = lt >= c[3] ? 'open' : 'closed';
      C.oliver.rise(dogRise).at(bx - 120, 400).pose({ ...dog, tail: wag(K, lt), mouth: mouthD, sit,
        bob: still && lt >= c[6] ? K.hop(lt, c[6], c[6] + 0.6, 10) : 0 });
      C.cherry.rise(dogRise).at(mx + 100, 400).pose({ ...dog, tail: wag(K, lt, 30, 22), mouth: mouthD,
        bob: still && lt >= c[6] ? K.hop(lt, c[6] + 0.1, c[6] + 0.7, 10) : 0 });

      // a heart rises above the couple at c[4]
      C.heart.rise(K.seg(lt, c[4], c[4] + 0.6)).at((bx + mx) / 2, 392).lift(K.lerp(210, 345, K.lin(lt, c[4], c[4] + 2.0)));
      K.kissHeart(C.kiss, lt, c[7] + 0.2, c[7] + 1.6, (bx + mx) / 2, 3.8);
    }
  });
})();
