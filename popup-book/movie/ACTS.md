# Choreographing the pop-up movie (v4: whole book, fixed camera, literal acting)

The film shows the **whole open book** the entire time (both pages, fixed camera, no zooms). Every page turn lands,
the paper scenery pops up on BOTH pages, and paper-cut characters act out the captions **literally**: each caption
on screen must be visibly performed by the characters (who, where, doing what). Slow, clear, readable movement.

You own ONE file (`movie/acts-a.js`, `acts-b.js` or `acts-c.js`): rewrite it completely. Never edit anything else. No git.

## The stage
Spread coordinates: x 0–1200 (left page 0–600, right page 600–1200; the fold at x = 600 can be walked across freely),
`y` = where the feet stand. **The characters' lane is y = 396 for people, y = 400 for dogs** (the front strip of both
pages; nothing else stands there, so nobody is covered). Only go behind furniture when the brief says so (seated at
a table / in cinema seats). Keep x between 50 and 1150. People are ~190 design px wide when arms are out: keep two
people at least 110 px apart unless they hug/kiss.

## API (read `movie/chars.js` top comment for all pose fields)
```js
Movie.act('walmart', {
  cast: {
    brian:  { who: 'brian',  outfit: 'vest', x: 760, y: 396 },        // scale optional (sister: 0.72)
    marlin: { who: 'marlin', outfit: 'vest', x: 980, y: 396 },
    cart:   { who: 'cart', x: 520, y: 398 },                           // props: car, cart, box, heart, suitcase
    heart:  { who: 'heart', x: 600, y: 390, hidden: false }
  },
  frame(lt, C, cue, K) {            // called every frame; lt = seconds since the page landed
    const c = cue.caps;             // c[i] = time caption i appears; cue.capEnds[i]; cue.end = page starts to close
    const bx = [[0, 760], [c[5], 760], [c[6] + 1.5, 300]];            // [time, x] keys
    const x = K.path(lt, bx), mv = K.moving(lt, bx);                  // position + "is he moving right now?"
    C.brian.at(x, 396).pose({ ...(mv ? K.walk(lt, 1, K.dir(lt, bx)) : {}), mouth: 'smile', look: mv ? K.dir(lt, bx) : 0 });
  }
});
```
* `C.name.at(x, y)`, `.pose({...})` (give the FULL pose every frame; missing fields reset to neutral).
* `.rise(v)`: 0 = folded flat & invisible, 1 = standing. Characters with no `.rise()` call pop up with the page
  automatically. Use it for late entrances: `C.sister.rise(K.seg(lt, c[5], c[5] + 0.6, K.ease.back))`, and for
  **paper-flip outfit changes** (two cast entries at the same spot, same pose every frame):
  `C.mVest.rise(1 - K.seg(lt, t0, t0 + 0.35)); C.mCasual.rise(K.seg(lt, t0 + 0.35, t0 + 0.7));`
  A character that must appear seated somewhere else folds down (rise 1→0), moves while invisible, and rises there.
* `.lift(px)`: raise a prop off the page (thrown box, floating heart). `C.heart.at(600, 390).lift(K.lerp(120, 260, k))`.
* `C.brian.leash('oliver', 'R')`: call every frame while he holds the dog's leash (hand 'R' or 'L').
* Human pose fields: armL / armR (deg raised outward: 0 down, 90 straight out, 150 up high, negative = across the body),
  legL, legR, liftL, liftR (use `K.walk`), lean, head, look (-1 left … +1 right), mouth ('smile' 'grin' 'o' 'flat' 'sick'
  'kiss'), blink, blush, kneel (0..1), sit (0..1), bob (px, negative = up: only for a jump), flip (mirror), box (carry a
  moving box with both arms), prop (right-hand prop: phone ringbox popcorn sandwich bouquet heart keys ticket camera book
  ramen). The RIGHT hand is on the viewer's right (viewer's left when `flip:true`).
* Dog pose: `{ ...K.trot(lt) }` while moving (else no walk field), tail (deg, wag with K.osc), head, mouth 'open'|'closed',
  sit 0..1, flip (dogs face RIGHT by default: flip when moving/looking left).
* Prop pose: `{ flip, rot, bob, roll }` (roll = wheel angle for car/cart: use `roll: x * 3`), car: `phone: true` shows a
  phone lying on its roof.
* Helpers: `K.path(lt, keys)`, `K.moving(lt, keys)`, `K.dir(lt, keys)`, `K.seg(lt, a, b[, ease])` eased 0..1,
  `K.lerp`, `K.clamp`, `K.walk(lt, speed, dir)` (ONLY while moving; speed 1 normal, 0.6 tiptoe, 1.8 run),
  `K.trot(lt, speed)`, `K.wave(lt)` (arm angle for a wave), `K.hop(lt, a, b, height)` (bob for one jump),
  `K.osc(lt, period, amp)`, `K.ease.{inOut,out,in,back,sine}`.

## Rules
1. **Time everything from `c[i]`** (+ offsets). Captions last about 1.7–3.5 s each. Never use absolute numbers for timing.
2. Walking speed: about 110–160 design px per second (running 250). If a walk needs more time, start it earlier.
   Use `K.walk` only while the x position is changing; feet stay on the ground otherwise.
3. Facing: `look` toward what they look at; `flip: true` when a right-hand prop must point left.
4. Never leave anyone frozen: add small life when idle (`head: K.osc(lt, 3, 2)`), but nothing floaty: no bob except jumps.
5. No teleporting. To relocate someone: walk, or fold down → rise elsewhere.
6. Every character and prop named in your brief must be clearly visible when its caption is on screen.

## Test loop (required: at least 3 passes per act)
From `/home/user/xolefray/popup-book`:
```
node movie/tools/still.js <scratch> walmart@caps --book --scale 0.5 --sheet walmart   # one frame per caption → <scratch>/walmart.jpg
node movie/tools/still.js <scratch> walmart@12.5 walmart@14 --book --scale 1         # single frames, full size
node movie/tools/still.js <scratch> walmart@all --book --scale 0.35 --sheet walmart-all   # every 0.7 s (motion check)
```
OPEN the images with the Read tool. For every caption ask: *does the picture show exactly what the caption says?*
Check: nobody covered by scenery, nobody off the page, feet on the ground, no overlapping bodies, props in the right
hand, outfit flips clean, no JS errors printed. Fix and repeat. Report honestly what still looks wrong.
