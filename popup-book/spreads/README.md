# Writing spreads for the pop-up book

The engine (`js/book.js`, `css/book.css`) is finished. **Do not edit it.** You only write your own
`spreads/part-X.js` and `spreads/part-X.css`. If you think the engine has a bug, say so in your report.

## How a spread works

The open book is a tilted 3D spread, **1200 × 408 design px**:

```
 x: 0 ─────────── 600 ─────────── 1200
 y=0   (far / top edge of the book)
   │   LEFT PAGE   │   RIGHT PAGE  │
 y=408 (near / bottom edge, closest to the reader)
```

Each spread has:
* **flat page art**: HTML painted on the paper (`left`, `right`). It turns with the page. Positions are page-local (each page is 600 × 408, origin at the page's top-left).
* **the story card**: title + story text, drawn by the engine on the page named in `storyOn`. By default it fills that whole page (inset `top:22px; left:36px; right:32px; bottom:30px`). Font auto-shrinks if it overflows.
* **pop-ups** (`pops`): paper pieces that lie flat while the page turns, then fold UP off the page with a springy pop when the page lands. They are positioned in **spread coordinates** (x 0–1200, y 0–408).

### Pop-up geometry (important)
`{ x, y, w, h }`: `x` = left edge, **`y` = the BASELINE**, the fold line where the piece is glued to the page.
The piece stands up from that line toward the reader, `h` tall and `w` wide. So:
* small `y` (≈ 60–170) = back row: tall backdrop pieces (buildings, trees, curtains, arches; h 200–330). They may stick up far above the page's top edge. That's good, it's what pop-ups do.
* middle `y` (≈ 200–300) = middle row (photos, main objects; h 150–260).
* large `y` (≈ 320–395) = front row (small props; h 60–160).
* A standing piece hides the page area *behind* it (smaller y), so **never stand pieces in the middle of the story text.** On the story page, only use pieces with baseline `y ≤ 40` (they stand along the back edge above the title), or move the text with `storyStyle` (e.g. `'top:70px'`) to make room.
* Keep everything inside x 10–1190. Pieces may cross the gutter (x = 600) but the phone camera zooms to ONE page (below), so the main scene should live on the scene page.
* Later items draw in front only when they are physically in front (larger `y`). The browser sorts in 3D.

### Phones
On a phone the story text moves into a panel under the book, and the camera zooms onto the **scene page**: the page that is *not* `storyOn` (override with `focus: 'left'|'right'`). Make the scene page rich and readable at about 0.6× scale: bold shapes, big lettering (≥ 22px), no tiny text.

## API

```js
PopupBook.addSpread({
  id: 'walmart',                 // unique, lowercase; also used as CSS scope class .sp-walmart
  chapter: 'Chapter 1',          // small handwritten label above the title (optional)
  title: 'Where It All Began',   // big title
  story: '<p>…</p><p>…</p>',     // story text, EXACTLY as given below
  storyOn: 'left',               // page that hosts the story card ('left' | 'right')
  storyStyle: '',                // optional CSS for the story card, e.g. 'top:60px;right:200px'
  focus: 'right',                // optional: page the phone camera shows (default = the non-story page)
  captionExtra: '<p>…</p>',      // optional: text of important notes/flaps so phone readers see it (shown under the story)
  sfx: 'sparkle',                // optional: extra sound when the pop-ups rise ('sparkle' for magical moments)
  left:  `<div>…flat art for the left page…</div>`,
  right: `<div>…flat art for the right page…</div>`,
  leftBg: '', rightBg: '',       // optional CSS background for a page (default: cream paper)
  pops: [
    { x: 700, y: 170, w: 420, h: 280, html: `<svg …>…</svg>` },                        // stands up (default type 'stand')
    { x: 760, y: 320, w: 200, h: 230, d: .35, stand: 76, html: `<figure class="photo fill tape" style="--rot:-3deg"><img src="assets/img/walmart.jpg" alt="Marlin in her work vest"><figcaption>Marlin, on shift</figcaption></figure>` },
    { x: 1000, y: 380, w: 120, h: 120, d: .6, sway: true, html: `…` },                // gentle idle sway (use bob:true for floating up/down)
    { type: 'float', x: 640, y: 120, w: 90, h: 80, lift: 50, d: .8, bob: true, html: `…` },   // rises parallel to the page and hovers
    { type: 'flap', x: 980, y: 400, w: 170, h: 80, html: `front of flap`, under: `revealed underneath`, hint: 'lift me!', label: 'Lift the flap' }  // tap to lift
  ]
});
```
Pop fields: `d` = rise delay in seconds (stagger back→front, 0–1.4), `stand` = degrees the piece stands up from the page (default 80; 65–88), `sway`, `bob`, `cls` (extra class), `style` (extra inline CSS), `shade:false` to drop its little shadow.
Each pop's `html` fills a box of exactly `w × h` (position:absolute; inset:0). For SVG use `viewBox="0 0 w h"` with the same numbers, so 1 unit = 1 design px.
Use **3–7 pops per spread**. One flap at most per spread. Max 2 `sway`/`bob` pieces per spread.

## Shared classes (in css/book.css, use them)
* `.paper`: cut-paper block, colour via `style="--c:#2f7fc1"` (adds grain + edge).
* `.photo`: white-bordered photo print. `<figure class="photo fill tape" style="--rot:-3deg"><img src="…"><figcaption>…</figcaption></figure>`. `fill` = fill the pop box; `tape` = washi tape on top (`tape tl` = corner).
* `.note` (+ `.pink` `.blue` `.green`): sticky note in Caveat handwriting, rotate with `--rot`.
* `.bubble` (`.bubble.r` = tail on right): speech bubble.
* `.banner`: notched ribbon, colour via `--c`.
* `.sticker`: wraps an `<img>` with a die-cut drop shadow (use for `oliver.webp`, `cherry.webp`).
* `.abs` = position:absolute, `.center` = flex-centred, `.ttl` = Amatic SC bold (titles), `.scrawl` = Caveat (handwriting), `.hand` = Kalam.
* Colour variables: `--orange #e8823a  --lav #9a8fc0  --teal #5fb39b  --red #d9534a  --gold #e9b44c  --blue #2f7fc1  --pink #f2a7b8  --brown #7a5236  --green #7cae5a  --ink #3b2a20  --paper #f7efdf`.
* Fonts: `var(--title)` (Amatic SC 700), `var(--hand)` (Kalam), `var(--note)` (Caveat 600).

Put your own CSS in `spreads/part-X.css`, **every rule scoped** under your spread's class, e.g. `.sp-walmart .sign{…}`. Never style bare elements or shared classes globally.

## Images you may use (nothing else; no remote URLs)
| file | what |
|---|---|
| `assets/img/walmart.jpg` (640×1403, tall) | Marlin's mirror selfie in her blue work vest + white sneakers |
| `assets/img/japan.jpg` (1100×825) | selfie of the couple in front of a big red temple gate with a giant lantern in Tokyo |
| `assets/img/proposal.jpg` (900×1099) | Brian on one knee with the ring at Marlin's birthday party (red/black/white balloons, "Happy Birthday" banner) |
| `assets/img/beach.jpg` (960×1247) | couple in white at the beach, framed portrait |
| `assets/img/dogs.jpg` (1200×900) | Oliver (big husky mix, blue eyes) and Cherry (tiny tan chihuahua) on grass |
| `assets/img/oliver.webp` (477×660, transparent rounded sticker) | Oliver close-up |
| `assets/img/cherry.webp` (570×540, transparent rounded sticker) | Cherry |
Use `object-fit:cover` + `object-position` to frame photos. Each photo should appear at least once in your spreads only where listed below.

## Art direction
* **Paper-craft pop-up book.** Flat fills from the palette, bold simple silhouettes, layered shapes (a darker tone for the shadow side, a lighter strip on top edges), a 2–3px darker outline (`stroke`) on SVG pieces so they read as cut card. Curves, not just rectangles. Draw real recognisable objects with true proportions (doors with handles, windows with panes, a car with wheels and windows).
* Inline SVG for illustrations; HTML for text. Lettering on pieces uses `font-family: Amatic SC` (titles/signs) or `Caveat` (notes); size ≥ 22px.
* **No emoji characters anywhere** (draw hearts, rings, etc. in SVG). No logos or brand marks (a plain painted word on a sign is fine).
* No people drawn as detailed characters; use the photos. Simple paper silhouettes are OK where noted.
* Flat page art should be quiet (light tints, simple ground/floor/sky shapes, a few doodles) so the pop-ups pop.
* Keep the story page readable: light background, nothing busy under text.
* Every piece must look intentional at both desktop size and phone zoom.

## Testing (required)
From `/home/user/xolefray/popup-book` run:
```
node tools/shot.js <your-scratch-dir> <spread-id> [<spread-id> …]            # desktop 1400×820
node tools/shot.js <your-scratch-dir> <spread-id> [<spread-id> …] --phone    # phone 390×844
```
Then **view the PNGs with the Read tool** and fix what you see: overlaps, text hidden behind pieces, pieces floating outside the book, ugly or unreadable art, story text too long for its page. It prints JS errors; there must be none. Iterate until each spread looks like a polished page of a real pop-up book (at least 2 rounds).

## Story text, use EXACTLY (spread ids, chapter labels, titles fixed)
See the brief from your orchestrator for which spreads are yours.
