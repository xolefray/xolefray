// acts b: written by its choreographer
(() => {
  'use strict';

  /* ---------- ACT movies: the cinema, four seats ---------- */
  Movie.act('movies', {
    cast: {
      brian:  { who: 'brian',  outfit: 'casual', x: 690,  y: 250, scale: 0.95, d: 0.5 },
      marlin: { who: 'marlin', outfit: 'casual', x: 1100, y: 250, scale: 0.92, d: 0.7 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps, a = c[2], b = c[3], d = c[4], e = c[5], f = c[6];
      const seated = { sit: 1 };

      // Brian: watches the screen, smiles; waves back at caption 4; leans in and shrugs at 5; cheers at 6
      const bcheer = K.seg(lt, f, f + 0.4);
      const bshrug = K.seg(lt, e, e + 0.45);
      const bWave = lt >= d && lt < e;
      C.brian.pose({
        ...seated,
        mouth: lt >= d ? 'grin' : 'smile',
        head: -3 + K.osc(lt, 4.2, 1.6),
        look: lt >= e - 0.2 ? 1 : 0,
        lean: 8 * K.seg(lt, e, e + 0.9),
        armR: bWave ? K.wave(lt) : lt >= e ? 40 * bshrug + bcheer * (K.wave(lt, 60, 18, 0.7) - 40) : 0,
        armL: lt >= e ? 40 * bshrug : 0,
        blush: K.seg(lt, f, f + 0.6) * 0.3
      });

      // Marlin: munches popcorn, sneaks a look, whispers, waves, shrugs, blushes
      const munch = lt < a;
      const sneak = lt >= a && lt < d;
      const whisper = K.seg(lt, b, b + 0.4);
      const wave = K.seg(lt, d, d + 0.35);
      const armL = lt < d
        ? -110 * whisper
        : K.lerp(-110, K.wave(lt), wave);
      const mouth = munch || sneak ? (sneak ? 'flat' : 'smile') : lt < b + 0.3 ? 'o' : lt < d ? 'o' : lt < e ? 'grin' : lt < f ? 'smile' : 'grin';
      C.marlin.pose({
        ...seated,
        mouth,
        look: sneak ? K.clamp(K.osc(lt, 2.4, 1.6)) : lt >= d && lt < e ? -1 : lt >= e ? -1 : 0,
        armR: munch ? 120 + K.osc(lt, 1.1, 12) : 12 + K.osc(lt, 3.4, 2),
        armL: lt >= b ? armL : 0,
        head: lt >= b ? 2 + K.osc(lt, 3.5, 2) : K.osc(lt, 3, 1.5),
        lean: lt >= e ? -8 * K.seg(lt, e, e + 0.9) : 0,
        blush: K.seg(lt, f, f + 0.6),
        prop: 'popcorn'
      });
    }
  });

  /* ---------- ACT fate: the college, the little Walmart, a coincidence ---------- */
  Movie.act('fate', {
    cast: {
      marlin: { who: 'marlin', outfit: 'casual', x: 300, y: 392, scale: 0.95, d: 0.5 },
      brian:  { who: 'brian',  outfit: 'casual', x: 470, y: 386, scale: 0.97, d: 0.5 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const c2 = c[2], c3 = c[3], c4 = c[4], c5 = c[5], c6 = c[6], c7 = c[7];

      // Marlin: alone, looks up at the college; steps toward it; looks back at the Walmart; then surprised
      const step = K.seg(lt, c2, c2 + 1.6);
      const stepping = step > 0 && step < 1;
      const hop = K.hop(lt, c5, c5 + 0.6, 24);
      const surprise = lt >= c5 && lt < c5 + 1.0;
      const meet = K.seg(lt, c6, c6 + 1.2);      // she rests her head toward him at caption 7
      const lift = K.seg(lt, c7, c7 + 0.6);
      const walmart = lt >= c3 && lt < c4;
      const pose = {
        mouth: surprise ? 'o' : lt >= c2 && lt < c3 ? 'grin' : lt >= c3 && lt < c4 ? 'flat' : 'grin',
        head: lt < c3 ? -5 + K.osc(lt, 3.2, 2) : walmart ? 7 : 2 + K.osc(lt, 3, 1.5),
        look: lt < c3 ? 0 : walmart ? -1 : lt < c5 ? 1 : 1,
        armL: surprise ? 120 * K.seg(lt, c5, c5 + 0.2) : 0,
        armR: surprise ? 120 * K.seg(lt, c5, c5 + 0.2) : 0,
        bob: hop,
        blush: K.seg(lt, c6, c6 + 1.0) * 0.6
      };
      if (stepping) Object.assign(pose, K.walk(lt, 1, 1));
      if (lt >= c6 && stepping === false) {
        pose.armR = 40 * lift;
        pose.head = pose.head + 10 * meet;
      }
      if (lt >= c7) { pose.armR = 40 * lift; pose.head = 10 * meet; }
      if (lt >= c5 + 1.0 && lt < c6) { pose.armL = 0; pose.armR = 0; }
      if (lt >= c4 && lt < c5) pose.mouth = 'grin';
      C.marlin.at(300 + 30 * step, 392).pose(pose);

      // Brian: pops up to the right of her and waves, then walks in to meet her
      const risen = K.seg(lt, c4, c4 + 0.5, K.ease.back);
      const walk = K.seg(lt, c6, c6 + 2.0);
      const bWalking = walk > 0 && walk < 1;
      const bp = {
        mouth: lt >= c5 && lt < c6 ? 'grin' : 'grin',
        look: -1,
        head: 2 + K.osc(lt, 3.8, 1.5),
        armL: lt >= c4 && lt < c5 + 0.6 ? K.wave(lt) : lt >= c7 ? 40 * K.seg(lt, c7, c7 + 0.6) : 0,
        blush: K.seg(lt, c6, c6 + 1.0) * 0.6
      };
      if (lt >= c6) bp.look = 1;
      if (bWalking) Object.assign(bp, K.walk(lt, 1, -1));
      if (lt >= c7) bp.head = -10 * K.seg(lt, c7, c7 + 1.0);
      C.brian.rise(risen).at(K.lerp(470, 420, walk), 386).pose(bp);
    }
  });

  /* ---------- ACT official: the calendar, the kiss ---------- */
  Movie.act('official', {
    cast: {
      marlin: { who: 'marlin', outfit: 'casual', x: 760,  y: 388, scale: 0.95, d: 0.5 },
      brian:  { who: 'brian',  outfit: 'casual', x: 1040, y: 386, scale: 0.98, d: 0.65 }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const c0 = c[0], c1 = c[1], c2 = c[2], c3 = c[3], c4 = c[4], c5 = c[5], c6 = c[6];

      // walk toward each other across captions 4 and 5
      const walk = K.seg(lt, c4, c5 + 0.6);
      const walking = walk > 0 && walk < 1;
      const mx = K.lerp(760, 860, walk), bx = K.lerp(1040, 960, walk);

      // kiss window for caption 6
      const lean = K.seg(lt, c6, c6 + 0.6) * (1 - K.seg(lt, c6 + 2.0, c6 + 2.6));
      const kissing = lt >= c6 + 0.6 && lt < c6 + 1.9;
      const cheer = K.hop(lt, c1, c1 + 0.6, 20) + K.hop(lt, c1 + 0.9, c1 + 1.5, 16);

      // Marlin: points at the calendar, cheers, laughs, walks, kisses
      const mp = {
        mouth: kissing ? 'kiss' : lt >= c6 ? 'grin' : lt >= c1 ? 'grin' : 'smile',
        blink: kissing ? 1 : 0,
        blush: K.seg(lt, c6, c6 + 1.0),
        lean: lt >= c2 && lt < c4 ? -5 * K.seg(lt, c2, c2 + 0.5) + K.osc(lt, 0.9, 2) * K.seg(lt, c2, c2 + 0.5) : 9 * lean,
        head: lt >= c6 ? 10 * lean : K.osc(lt, 3, 2),
        bob: cheer,
        armL: lt < c1 ? 150 * K.seg(lt, c0 + 0.2, c0 + 0.8) : lt < c2 ? 160 : lt < c3 ? 30 : 0,
        armR: lt >= c1 && lt < c2 ? 160 : lt >= c2 && lt < c4 ? 0 : lt >= c4 ? 0 : 0
      };
      if (lt >= c1 && lt < c2) mp.armL = 160 + K.osc(lt, 0.8, 6);
      if (lt >= c1 && lt < c2) mp.armR = 160 + K.osc(lt, 0.8, 6);
      if (walking) Object.assign(mp, K.walk(lt, 1, 1));
      C.marlin.at(mx, 388).pose(mp);

      // Brian: claps, shrugs at the dating question, walks to meet her, kisses
      const bp = {
        mouth: kissing ? 'kiss' : lt >= c2 && lt < c4 ? 'o' : 'grin',
        blink: kissing ? 1 : 0,
        blush: K.seg(lt, c6, c6 + 1.0),
        look: lt >= c2 && lt < c4 ? -1 : 0,
        head: lt >= c2 && lt < c4 ? 12 : lt >= c6 ? -10 * lean : K.osc(lt, 3.6, 1.5),
        lean: lt >= c6 ? -9 * lean : 0,
        armL: lt < c1 ? 0 : lt < c2 ? -20 + K.osc(lt, 0.7, 14) : lt < c4 ? 55 * K.seg(lt, c2, c2 + 0.5) : 0,
        armR: lt < c1 ? 0 : lt < c2 ? -20 + K.osc(lt, 0.7, 14) : lt < c4 ? 55 * K.seg(lt, c2, c2 + 0.5) : 0
      };
      if (walking) Object.assign(bp, K.walk(lt, 1, -1));
      C.brian.at(bx, 386).pose(bp);
    }
  });

  /* ---------- ACT home: the house, the window, Cherry ---------- */
  Movie.act('home', {
    cast: {
      brian:  { who: 'brian',  outfit: 'casual', x: 430, y: 374, scale: 0.95, d: 0.5 },
      marlin: { who: 'marlin', outfit: 'casual', x: 210, y: 376, scale: 0.93, d: 0.6 },
      cherry: { who: 'cherry', x: 560, y: 396, scale: 1.1, d: 0.8, hidden: true }
    },
    frame(lt, C, cue, K) {
      const c = cue.caps;
      const c0 = c[0], c1 = c[1], c2 = c[2], c3 = c[3], c4 = c[4], c5 = c[5], c6 = c[6];

      // Marlin: waves at the house; walks in with a box; tiptoes out the window; walks back and kneels to Cherry
      const inWalk = K.seg(lt, c2, c3 + 0.2);           // 210 -> 250
      const outWalk = K.seg(lt, c3 + 0.3, c4 + 1.2);    // 250 -> 120, tiptoe
      const backWalk = K.seg(lt, c5, c5 + 2.4);         // 120 -> 330
      const mxLeft = K.lerp(210, 250, inWalk);
      let mx = mxLeft;
      if (lt >= c3) mx = K.lerp(250, 120, outWalk);
      if (lt >= c5) mx = K.lerp(120, 280, backWalk);
      const movingIn = inWalk > 0 && inWalk < 1 && lt >= c2;
      const movingOut = outWalk > 0 && outWalk < 1;
      const movingBack = backWalk > 0 && backWalk < 1;
      const mKneel = 0.5 * K.seg(lt, c5 + 2.2, c5 + 2.9) * (1 - K.seg(lt, c6, c6 + 0.5));
      const mCheer = K.seg(lt, c6, c6 + 0.6);
      const mp = {
        mouth: lt >= c4 ? 'grin' : lt >= c3 ? 'flat' : 'smile',
        look: lt < c3 + 1.0 ? (lt >= c3 ? -1 : 1) : lt < c3 + 1.5 ? K.lerp(-1, 1, K.seg(lt, c3 + 1.0, c3 + 1.5)) : 1,
        box: lt >= c2 && lt < c5,
        head: K.osc(lt, 3, 1.5),
        kneel: mKneel * (lt >= c5 ? 1 : 0),
        armR: lt < c2 ? K.wave(lt) : 0,
        armL: lt >= c6 ? 165 * mCheer : 0,
        bob: 0
      };
      if (lt < c2) mp.look = 1;
      if (lt >= c6) { mp.armR = 165 * mCheer; mp.kneel = 0; mp.look = 1; }
      if (movingIn) Object.assign(mp, K.walk(lt, 1, 1));
      if (movingOut) {
        const w = K.walk(lt, 0.6, -1);
        Object.assign(mp, w, { bob: w.bob * 0.4 });
      }
      if (movingBack) Object.assign(mp, K.walk(lt, 1, 1));
      C.marlin.at(mx, 376).pose(mp);

      // Brian: waves at the house, carries a box to the door, watches her sneak out, waves at Cherry, holds up keys
      const bIn = K.seg(lt, c2, c3 + 0.2);              // 430 -> 340, then steps aside to 460 for Cherry
      const bOut = K.seg(lt, c4 + 0.4, c5 + 0.6);
      const bx = K.lerp(K.lerp(430, 340, bIn), 460, bOut);
      const bMoving = (bIn > 0 && bIn < 1 && lt >= c2) || (bOut > 0 && bOut < 1);
      const keysUp = K.seg(lt, c6, c6 + 0.5);
      const bp = {
        mouth: lt >= c3 && lt < c4 ? 'o' : lt >= c6 ? 'grin' : 'smile',
        look: lt < c2 ? -1 : lt < c3 ? -1 : -1,
        box: lt >= c2 && lt < c3,
        head: K.osc(lt, 3.6, 1.5),
        armL: lt < c2 ? K.wave(lt) : lt >= c5 && lt < c6 ? K.wave(lt) : 0,
        armR: lt >= c6 ? 140 * keysUp : 0,
        prop: lt >= c6 ? 'keys' : null
      };
      if (lt >= c3) bp.look = 1;
      if (bMoving) Object.assign(bp, K.walk(lt, 1, bOut > 0 ? 1 : -1));
      C.brian.at(bx, 374).pose(bp);

      // Cherry: pops up and trots in from the right, tail wagging, then hops for joy
      const trotIn = K.lin(lt, c5, c5 + 1.6);
      const cx = K.lerp(560, 370, trotIn);
      const cMoving = trotIn > 0 && trotIn < 1;
      const hops = K.hop(lt, c6, c6 + 0.5, 16) + K.hop(lt, c6 + 0.7, c6 + 1.2, 16);
      const cp = {
        mouth: 'open',
        tail: 20 + K.osc(lt, 0.42, 22),
        flip: true,
        head: K.osc(lt, 1.6, 4),
        bob: hops
      };
      if (cMoving) { const tr = K.trot(lt, 1.3); cp.walk = tr.walk; cp.bob = tr.bob + hops; }
      C.cherry.show().rise(K.seg(lt, c5, c5 + 0.5, K.ease.back)).at(cx, 396).pose(cp);
    }
  });
})();
