// acts b: written by its choreographer (v4: the whole book, every caption acted out literally)
(() => {
  'use strict';
  // helpers (this file only)
  const mix = (a, b, k) => a + (b - a) * k;
  const lin = t => t;                                  // linear ease for walks (steady speed)
  const near = (a, b) => Math.max(0, 1 - Math.abs(a - b) / 120);   // 0..1: two people overlapping in depth
  // a mirrored figure (flip:true) turns its eyes too, so look is written in viewer terms
  const lk = (v, flip) => (flip ? -v : v);

  /* ---------- ACT movies: the lobby, then four seats in the theatre ---------- */
  Movie.act('movies', {
    cast: {
      brian:  { who: 'brian',  outfit: 'casual', x: 470, y: 396 },
      marlin: { who: 'marlin', outfit: 'casual', x: 60,  y: 396 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, seg = K.seg, back = K.ease.back;
      const seated = lt >= c[5] + 0.45;                          // folded flat in the lobby, risen in the theatre
      const fold = seg(lt, c[5], c[5] + 0.4);
      const riseSeated = seg(lt, c[5] + 0.5, c[5] + 1.0, back);
      const shrug = seg(lt, c[5] + 1.4, c[5] + 1.8);
      const wv = seg(lt, c[6], c[6] + 0.3);
      const wave = K.wave(lt, 140, 18, 1.1);

      /* Brian: waits with the tickets, then reaches across to hand one to Marlin */
      const osc = K.osc(lt, 1.3, 7);
      const s4 = seg(lt, c[4], c[4] + 0.8);
      const relax = seg(lt, c[4] + 0.8, c[4] + 1.4);
      const wavL = seg(lt, c[4] + 0.1, c[4] + 0.5);
      let bx = 470, by = 396, brise, bp;
      if (!seated) {
        brise = (1 - fold) * seg(lt, 0, 0.5, back);
        bp = {
          armL: wavL * wave + (1 - wavL) * 6,
          armR: mix(mix(100 + osc, -25, s4), 8, relax),
          prop: lt < c[4] + 0.8 ? 'ticket' : null,
          look: mix(K.osc(lt, 3.6, 0.9), -1, s4),
          mouth: lt < c[4] ? 'smile' : 'grin',
          blush: seg(lt, c[4], c[4] + 0.6) * (1 - fold) * 0.8
        };
      } else {
        bx = 695; by = 280; brise = riseSeated;
        bp = {
          sit: 0.75,
          look: seg(lt, c[5] + 1.0, c[5] + 1.4),                 // screen, then across the two empty seats
          armL: 50 * shrug * (1 - wv),
          armR: mix(50 * shrug, wave, wv),
          mouth: 'grin', blush: 0
        };
      }
      C.brian.at(bx, by).rise(brise).pose(bp);

      /* Marlin: sneaks in on tiptoe, hurries to Brian, then sits far away */
      const mKeys = [[0, 60], [c[2] + 0.5, 60], [c[4], 300], [c[4] + 0.8, 350]];
      const hurry = lt >= c[4] && lt < c[4] + 0.8;
      let mx = 60, my = 396, mrise, mp;
      if (!seated) {
        mx = K.path(lt, mKeys, lin);
        mrise = lt < c[2] ? 0 : seg(lt, c[2], c[2] + 0.5, back) * (1 - fold);
        const walking = K.moving(lt, mKeys);
        const mw = seg(lt, c[4] + 0.8, c[4] + 1.1);
        const peek = Math.floor(lt - c[2]) % 2 === 0 ? -1 : 1;   // looks back over her shoulder every second
        mp = {
          ...(walking ? K.walk(lt, hurry ? 1.3 : 0.6, K.dir(lt, mKeys)) : {}),
          armL: 0,
          armR: mw * wave,                                       // waves the ticket at Brian
          prop: lt >= c[4] + 0.8 && lt < c[5] ? 'ticket' : null,
          look: lt < c[2] + 0.5 ? 0 : (lt < c[4] ? peek : 1),
          mouth: lt < c[4] ? 'flat' : 'grin',
          blush: seg(lt, c[4], c[4] + 0.6) * (1 - fold) * 0.8
        };
      } else {
        mx = 1095; my = 280; mrise = riseSeated;
        const flip = lt >= c[6];                                 // popcorn on her other side
        mp = {
          sit: 0.75, flip,
          armL: flip ? mix(50 * shrug, wave, wv) : 50 * shrug,   // wave across the empty seats from c6
          armR: flip ? 70 : 50 * shrug,
          prop: flip ? 'popcorn' : null,
          look: lk(-seg(lt, c[5] + 1.0, c[5] + 1.4), flip),      // screen, then Brian
          mouth: 'grin', blush: 0
        };
      }
      C.marlin.at(mx, my).rise(mrise).pose(mp);
    }
  });

  /* ---------- ACT fate: campus, then the classroom ---------- */
  Movie.act('fate', {
    cast: {
      mV:    { who: 'marlin', outfit: 'vest',   x: 250, y: 396 },
      mC:    { who: 'marlin', outfit: 'casual', x: 250, y: 396 },
      brian: { who: 'brian',  outfit: 'casual', x: 990, y: 396 },
      heart: { who: 'heart',  x: 910, y: 392 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, seg = K.seg, back = K.ease.back;

      /* Marlin: vest -> casual paper flip, then walks across the fold into the classroom */
      const t0 = c[3] + 0.3;
      const intro = seg(lt, 0, 0.5, back);
      const vestR = (1 - seg(lt, t0, t0 + 0.35)) * intro;
      const casR = seg(lt, t0 + 0.35, t0 + 0.7);
      const walkStart = Math.max(c[3] + 1.4, Math.min(c[4], c[5] - 3.8));   // keeps the walk under ~160 px/s
      const mKeys = [[0, 250], [walkStart, 250], [c[5], 800], [c[6], 800], [c[6] + 1.0, 860]];
      const mx = K.path(lt, mKeys, lin);
      const mWalk = K.moving(lt, mKeys);
      const surprise = seg(lt, c[5], c[5] + 0.25) * (1 - seg(lt, c[5] + 0.9, c[5] + 1.4));
      const mouth = lt < c[2] ? 'flat'
        : lt < t0 + 0.6 ? 'smile'
        : lt < t0 + 1.5 ? 'flat'
        : lt < c[5] ? 'smile'
        : lt < c[5] + 0.9 ? 'o'
        : 'grin';
      const mp = {
        ...(mWalk ? K.walk(lt, 1.0, K.dir(lt, mKeys)) : {}),
        head: lt < c[2] ? -5 : (lt < c[3] ? K.osc(lt, 1.1, 6) : 0),
        look: lt >= t0 + 0.9 && lt < t0 + 1.7 ? -1 : 1,         // glances back once at the Walmart
        mouth,
        bob: K.hop(lt, c[2] + 0.2, c[2] + 1.0, 16) + K.hop(lt, c[5], c[5] + 0.7, 22),
        armL: 120 * surprise,
        armR: mix(35 * casR, 120, surprise),                    // book in the right hand
        prop: lt >= t0 + 0.35 ? 'book' : null,
        blush: seg(lt, c[6] + 1.0, c[6] + 1.4)
      };
      C.mV.at(mx, 396).rise(vestR).pose(mp);
      C.mC.at(mx, 396).rise(casR).pose(mp);

      /* Brian: pops up in the classroom with a book, waves, then walks to Marlin */
      const bKeys = [[0, 990], [c[6], 990], [c[6] + 1.0, 960]];
      const bWalk = K.moving(lt, bKeys);
      const bwave = seg(lt, c[5] + 0.3, c[5] + 0.6) * (1 - seg(lt, c[6] + 0.4, c[6] + 0.8));
      C.brian.at(K.path(lt, bKeys, lin), 396).rise(seg(lt, c[5], c[5] + 0.5, back)).pose({
        flip: true,                                             // book in the hand nearest Marlin
        ...(bWalk ? K.walk(lt, 1.0, K.dir(lt, bKeys)) : {}),
        armL: bwave * K.wave(lt, 140, 18, 1.1),
        armR: 35,
        prop: lt >= c[5] ? 'book' : null,
        look: 1,                                                // flipped: eyes point at Marlin (viewer's left)
        mouth: 'grin'
      });

      /* the heart floats above them */
      C.heart.at(910, 392).rise(seg(lt, c[7], c[7] + 0.5, back)).lift(K.lerp(200, 300, seg(lt, c[7], c[7] + 2.5)));
    }
  });

  /* ---------- ACT official: the Valentine park, then the calendar ---------- */
  Movie.act('official', {
    cast: {
      mC:    { who: 'marlin', outfit: 'casual', x: 1070, y: 396 },
      mV:    { who: 'marlin', outfit: 'vest',   x: 1070, y: 396 },
      bC:    { who: 'brian',  outfit: 'casual', x: 940,  y: 396 },
      bV:    { who: 'brian',  outfit: 'vest',   x: 940,  y: 396 },
      heart: { who: 'heart',  x: 1005, y: 392 },
      kiss:  { who: 'bigheart',  x: 1010, y: 400 }               // covers the kiss
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, seg = K.seg, back = K.ease.back;
      const intro = seg(lt, 0, 0.5, back);
      const s5 = seg(lt, c[5], c[5] + 0.3), s6 = seg(lt, c[6], c[6] + 0.6);
      const casR = intro * (1 - s5 + s6), vestR = s5 - s6;      // paper flip casual -> vest at c5, back at c6
      const pt = 1 - seg(lt, c[1], c[1] + 0.2);                 // pointing at the calendar until caption 1
      const offer = seg(lt, c[1], c[1] + 0.4) * (1 - seg(lt, c[1] + 1.2, c[1] + 1.8));
      const shrugK = seg(lt, c[2], c[2] + 0.3) * (1 - seg(lt, c[4] - 0.2, c[4] + 0.2));
      const bookK = seg(lt, c[4] - 0.2, c[4] + 0.2) * (1 - seg(lt, c[5] - 0.1, c[5] + 0.1));
      const kissK = seg(lt, c[6] + 0.9, c[6] + 1.2) * (1 - seg(lt, c[6] + 2.4, c[6] + 2.7));
      const inKiss = lt >= c[6] + 0.9 && lt < c[6] + 2.6;
      const turn = seg(lt, c[6] + 0.2, c[6] + 0.8);
      const walkB = [[0, 940], [c[6] + 0.3, 940], [c[6] + 1.2, 975]];
      const walkM = [[0, 1070], [c[6] + 0.3, 1070], [c[6] + 1.2, 1045]];
      const bxW = K.path(lt, walkB, lin), mxW = K.path(lt, walkM, lin);
      const bWalk = K.moving(lt, walkB), mWalk = K.moving(lt, walkM);
      const shake = K.osc(lt, 1.4, 5) * shrugK;
      const bLook = lt < c[1] ? -1 : (lt < c[2] ? 1 : 0);
      const flipM = lt >= c[1] + 1.2 && lt < c[4];              // heart goes into her right hand (viewer's left)
      const take = seg(lt, c[1] + 0.8, c[1] + 1.3);

      /* Brian: points at the calendar, offers Marlin a heart, shrugs, kisses */
      const bp = {
        ...(bWalk ? K.walk(lt, 0.6, 1) : {}),
        armL: 105 * pt + (60 + shake) * shrugK,
        armR: 85 * offer + (60 - shake) * shrugK + 35 * bookK,
        prop: lt < c[1] + 1.2 ? 'heart' : (bookK > 0.5 ? 'book' : null),
        look: mix(bLook, 1, turn),
        head: 8 * shrugK + 10 * kissK,
        lean: 8 * kissK,
        mouth: inKiss ? 'kiss' : (lt >= c[2] && lt < c[4] ? 'o' : 'smile'),
        blink: inKiss ? 1 : 0,
        blush: kissK
      };
      C.bC.at(bxW, 396).rise(casR).pose(bp);
      C.bV.at(bxW, 396).rise(vestR).pose(bp);

      /* Marlin: points at the calendar, takes the heart, laughs at him, kisses */
      const laugh = shrugK;
      const mp = {
        ...(mWalk ? K.walk(lt, 0.6, 1) : {}),
        flip: flipM,
        armL: 0,
        armR: mix(55 * take, 35, seg(lt, c[4] - 0.2, c[4] + 0.2)) * (1 - seg(lt, c[5] - 0.1, c[5] + 0.1)),
        prop: lt >= c[1] + 1.2 && lt < c[4] ? 'heart' : (bookK > 0.5 ? 'book' : null),
        look: lk(lt < c[4] ? -1 : (lt < c[6] ? 0 : mix(0, -1, turn)), flipM),
        bob: K.hop(lt, c[1] + 0.4, c[1] + 1.2, 16),
        lean: laugh * K.osc(lt, 1.6, 4) - 8 * kissK,
        head: -10 * kissK,
        mouth: inKiss ? 'kiss' : (lt < c[1] ? 'smile' : lt < c[1] + 0.6 ? 'o' : lt < c[4] ? 'grin' : 'smile'),
        blink: inKiss ? 1 : 0,
        blush: Math.max(seg(lt, c[1] + 0.6, c[1] + 1.0), kissK)
      };
      C.mC.at(mxW, 396).rise(casR).pose(mp);
      C.mV.at(mxW, 396).rise(vestR).pose(mp);

      /* the heart floats up above them at the kiss */
      /* a big heart pops up in front of their faces for the kiss; afterwards a little heart floats up above them */
      K.kissHeart(C.kiss, lt, c[6] + 0.9, c[6] + 2.6, 1010, 3.4);
      C.heart.at(1005, 392).rise(seg(lt, c[6] + 2.7, c[6] + 3.2, back)).lift(K.lerp(300, 330, seg(lt, c[6] + 2.7, c[6] + 4.4)));
    }
  });

  /* ---------- ACT home: the new home, boxes out of the window, Cherry ---------- */
  Movie.act('home', {
    cast: {
      brian:  { who: 'brian',  outfit: 'casual', x: 380, y: 396 },
      marlin: { who: 'marlin', outfit: 'casual', x: 260, y: 396 },
      box1:   { who: 'box', x: 405, y: 150 },
      box2:   { who: 'box', x: 405, y: 150 },
      cherry: { who: 'cherry', scale: 1.15, x: 1090, y: 400 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, seg = K.seg, back = K.ease.back;

      // walks: both carry boxes into the living room (start early enough for speed), Marlin walks back out,
      // Brian walks to the dog, Marlin walks in again
      const bStart = Math.min(c[2], c[3] - 3.3);                 // ~140 px/s for the 460 px into the living room
      const bKeys = [[0, 380], [bStart, 380], [c[3] - 0.1, 840], [c[5] + 0.2, 840], [c[5] + 1.8, 1040]];
      // Marlin turns round at 720 just before c3 so her walk back out to 330 is not too fast; she gets to the
      // living room again at c5 + 1.9 (after the boxes are caught)
      const mKeys = [[0, 260], [bStart, 260], [c[3] - 0.1, 720], [c[3] + 0.5, 720], [c[4], 330], [c[4] + 2.0, 330], [c[5] + 1.9, 800]];
      const cKeys = [[0, 1090], [c[5] + 0.5, 1090], [c[5] + 2.0, 930]];

      const bx = K.path(lt, bKeys, lin), mx = K.path(lt, mKeys, lin), cx = K.path(lt, cKeys, lin);
      const bWalk = K.moving(lt, bKeys), mWalk = K.moving(lt, mKeys);
      const cWalk = K.moving(lt, cKeys);

      /* Brian */
      const holdHands = lt < bStart;
      const carrying = lt >= bStart && lt < c[3];
      const kneelB = 0.45 * seg(lt, c[5] + 1.9, c[5] + 2.3) * (1 - seg(lt, c[6], c[6] + 0.4));
      let bLook;
      if (holdHands) bLook = -1;                                 // toward Marlin (on his left)
      else if (lt < c[5] + 0.2) bLook = lt < c[3] ? 0 : -1;     // watches her go
      else bLook = lt < c[5] + 1.6 ? 1 : -1;                    // then turns to Cherry
      C.brian.at(bx, 396 - 12 * Math.max(near(bx, mx), near(bx, cx))).pose({
        ...(bWalk && !holdHands ? K.walk(lt, 0.9, K.dir(lt, bKeys)) : {}),
        box: carrying,
        armL: holdHands ? 35 : 0,
        lean: holdHands ? K.osc(lt, 3.2, 2) : 0,
        head: holdHands ? K.osc(lt, 4, 2) : 0,
        kneel: kneelB,
        armR: lt >= c[6] ? 150 * seg(lt, c[6], c[6] + 0.5) : 0,
        prop: lt >= c[6] ? 'keys' : null,
        look: bLook,
        mouth: lt >= c[5] + 1.5 ? 'grin' : 'smile'
      });

      /* Marlin */
      const holdM = lt < bStart;
      const carryM = lt >= bStart && lt < c[3] - 0.1;
      const catchK = seg(lt, c[4], c[4] + 0.3) * (1 - seg(lt, c[4] + 1.8, c[4] + 2.1));
      const kneelM = 0.45 * seg(lt, c[5] + 2.0, c[5] + 2.4) * (1 - seg(lt, c[6], c[6] + 0.4));
      const hop = K.hop(lt, c[6] + 0.1, c[6] + 0.8, 20);
      let mLook;
      if (holdM) mLook = 1;                                       // toward Brian (on her right)
      else if (lt < c[3] + 0.5) mLook = 1;                        // carrying the boxes in, toward the living room
      else if (lt < c[4]) mLook = -1;                             // walking back out
      else if (lt < c[4] + 1.8) mLook = Math.floor((lt - c[4]) / 0.8) % 2 === 0 ? -1 : 1;   // sneaky look-around
      else mLook = 1;
      C.marlin.at(mx, 396).pose({
        ...(mWalk && !holdM ? K.walk(lt, 0.9, K.dir(lt, mKeys)) : {}),
        box: carryM,
        armL: catchK * 70 + (lt >= c[6] ? 150 * seg(lt, c[6], c[6] + 0.4) : 0),
        armR: holdM ? 35 : catchK * 70 + (lt >= c[6] ? 150 * seg(lt, c[6], c[6] + 0.4) : 0),
        kneel: kneelM,
        bob: hop,
        look: mLook,
        mouth: lt >= c[4] + 1.8 ? 'grin' : (lt >= c[4] && lt < c[4] + 1.8 ? 'flat' : 'smile'),
        blush: 0
      });

      /* the boxes: fly out of the window one after the other and land by Marlin */
      const flight = t0 => [t0, t0 + 0.45, t0 + 0.9];
      const f1 = flight(c[4] + 0.1), f2 = flight(c[4] + 0.8);
      const b1 = K.path(lt, [[f1[0], [405, 150, 95]], [f1[1], [418, 270, 130]], [f1[2], [430, 392, 0]]], lin);
      const b2 = K.path(lt, [[f2[0], [405, 150, 95]], [f2[1], [418, 270, 130]], [f2[2], [430, 392, 46]]], lin);
      C.box1.rise(seg(lt, c[4] + 0.05, c[4] + 0.15)).at(b1[0], b1[1]).lift(b1[2]).pose({ rot: 360 * K.lin(lt, f1[0], f1[2]) });
      C.box2.rise(seg(lt, c[4] + 0.75, c[4] + 0.85)).at(b2[0], b2[1]).lift(b2[2]).pose({ rot: 360 * K.lin(lt, f2[0], f2[2]) });

      /* Cherry: pops up in the living room and trots left to the two of them */
      const cMoving = cWalk;
      C.cherry.rise(seg(lt, c[5], c[5] + 0.5, back)).at(cx, 400).pose({
        ...(cMoving ? K.trot(lt) : {}),
        flip: true,
        mouth: 'open',
        tail: 12 + K.osc(lt, 0.28, 22),
        bob: K.hop(lt, c[6] + 0.2, c[6] + 0.9, 22)
      });
    }
  });
})();
