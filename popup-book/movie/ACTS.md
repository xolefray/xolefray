# Choreographing characters for the pop-up movie

The film is a 1080x1920 (vertical) 30 fps movie of the pop-up book. Every frame is rendered from a timeline:
the cover opens, each page turns, its paper pieces pop up, the camera pushes in on the **scene page**, captions
tell the story. Your job: put paper-cut **characters** on the spreads and make them act out the captions.

You own ONE file (`movie/acts-a.js`, `acts-b.js` or `acts-c.js`). Do not edit anything else. Do not use git.

## Read first
1. `movie/chars.js`: the cast and the pose API (top comment lists every human pose field; dogs: walk, bob,
   tail, head, mouth, sit, flip). Outfits: brian `casual|vest|party|winter|wedding`, marlin
   `casual|vest|party|winter|wedding`, sister `casual`, oliver, cherry. Right-hand props: `phone ringbox popcorn
   sandwich bouquet heart keys ticket camera`. `box:true` = carrying a moving box.
2. `movie/movie.js`: just the top comment and the `K` helpers.
3. Look at the spread you are directing: `node tools/shot.js /tmp/x <spreadId>` from `/home/user/xolefray/popup-book`
   shows the book page (desktop) so you know the scene.

## API
```js
Movie.act('walmart', {
  cast: {
    // name: { who, outfit, x, y, scale, d, stand, hidden }
    brian:  { who: 'brian',  outfit: 'vest', x: 700, y: 392, scale: 1, d: 0.5 },
    marlin: { who: 'marlin', outfit: 'vest', x: 930, y: 392, scale: 0.96, d: 0.65 }
  },
  // called EVERY frame. lt = seconds since this spread's page landed (pop-ups start rising at lt = 0).
  // cue.caps[i] = start time (lt) of caption i of this spread, cue.capEnds[i] its end, cue.end = when the page
  // starts folding, cue.flap = when the flap opens (or null), cue.endCard (last spread only).
  frame(lt, C, cue, K) {
    const c = cue.caps;
    // walk Brian from x 700 to 1000 during caption 5
    const p = K.seg(lt, c[5], c[5] + 2.2);                       // eased 0..1
    C.brian.at(K.lerp(700, 1000, p)).pose({ ...(p > 0 && p < 1 ? K.walk(lt, 1, +1) : {}), mouth: 'smile' });
    C.marlin.pose({ armR: lt > c[2] ? K.wave(lt) : 0, mouth: lt > c[2] ? 'grin' : 'smile' });
  }
});
```
* `x, y` are in **spread coordinates**: the open book is 1200 × 408; x 0–600 = left page, 600–1200 = right
  page; y 0 = far (top) edge, 408 = near edge. **`y` is where the feet stand** (the fold line). Front row
  y ≈ 370–400; behind a front prop ≈ 330–360. Characters at larger y are drawn in front.
* `C.name.at(x, y)` moves (either may be null), `.pose({...})` sets the pose for this frame (pose fields not given
  reset to neutral, so give the full pose every frame), `.scale(s)`, `.hide()` / `.show()`,
  `.rise(v)` overrides the pop-up progress (0 = lying flat/invisible, 1 = standing) for a delayed entrance or an
  early exit: `C.sister.rise(K.seg(lt, c[5], c[5] + 0.5, K.ease.back))`.
* Characters pop up automatically with the page (`d` = delay in s, default staggered) and fold down when the page turns.
  Blinking is automatic unless you set `blink`.
* Helpers: `K.seg(lt,a,b[,ease])` eased 0..1, `K.lin`, `K.lerp`, `K.clamp`, `K.path(lt, [[t,v],...])` piecewise
  (v may be [x,y]), `K.walk(lt, speed, dir)` human walk fields (dir +1 right / -1 left; ONLY while moving),
  `K.trot(lt, speed)` dog walk fields, `K.wave(lt)` arm angle for waving, `K.hop(lt,a,b,height)` bob value for a
  jump, `K.osc(lt, period, amp)` sine, `K.ease.{inOut,out,in,back,sine}`.
* **ALWAYS time actions from `cue.caps[i]` (plus small offsets), never from raw numbers**: caption timing may be
  re-tuned later and your actions must follow.

## Framing (what the camera sees)
After a page lands the camera pushes in on the scene page and holds it while captions run. Visible area ≈ the
scene page, x 610–1190 (right page) or 10–590 (left page), plus pieces sticking up above it. Keep every
character's x inside that range, and keep faces visible (do not hide a face behind a tall piece: characters
stand at about 64°, leaning back, and a piece in front of them with larger y covers them).
Scale: adults 0.95–1.1, sister 0.72, oliver 1.0, cherry 1.0. A human at scale 1 is ~290 px tall on the video.
Characters may overlap scene pieces, but the caption-critical piece of each spread (named in your brief) must stay readable.

## Rules
* Something should change every 2–4 seconds (a gesture, a step, a turn of the head), tied to the caption on screen.
* Movements are puppet-like: slide with `K.walk` stepping, hop, wave, lean, look. 0.4–2.5 s per move. No teleporting:
  if a character must move far, walk or hide (`rise` down) and re-appear.
* Faces mostly toward the camera; use `look` (-1..1) and `head` tilt to look at each other. `flip:true` mirrors.
* Never leave a character frozen for more than ~3 s: add small life (`K.osc` head sway 2–3°, breathing bob 1–2 px).

## Test loop (required, at least 3 passes per spread)
From `/home/user/xolefray/popup-book`:
```
node movie/tools/still.js <your-scratch-dir> walmart@all --sheet walmart        # whole spread every 0.7 s → <dir>/walmart.jpg
node movie/tools/still.js <your-scratch-dir> walmart@12.9 walmart@20.8           # single frames (half scale)
```
OPEN the sheet/PNGs with the Read tool. Check: characters visible and big enough, faces not hidden, actions match the
caption shown in the frame, nothing popping/teleporting, no JS errors printed. Fix and repeat.
Print the cue times once with: `node -e "..."` is not needed; the sheet labels show `id@lt`, and captions are on the frames.
