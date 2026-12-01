# Film pages: turning the text pages into pop-up scenes

The movie must be a pure pop-up book film: **no pages of text**. In the book every spread has one "story page"
covered in paragraphs. In film mode that page is replaced by a **second pop-up scene** that you build.
(The story is told by captions burnt into the video, so the page needs no words except short signs.)

You own `movie/pages-X.js` and `movie/pages-X.css` only. Do not edit anything else. No git.

## API
```js
PopupBook.filmPage('walmart', {
  keepArt: false,          // true = keep the page's existing flat art (listed in your brief) underneath yours
  bg: '',                  // optional CSS background for the page (default: cream paper texture)
  art: `<div>…flat art painted on the page…</div>`,   // page-local coords: the page is 600 × 408
  pops: [ { x, y, w, h, d, stand, html, sway, bob, type } ]   // SPREAD coords, same rules as spreads/README.md
});
```
Read `spreads/README.md` (geometry, pop-up rules, shared CSS classes, art direction) and look at how the existing
spreads are drawn in `spreads/part-*.js`: match that paper-craft style, palette and stroke weight.
* Your page is the LEFT page (spread x 0–600) or the RIGHT page (x 600–1200), as your brief says. Keep every pop
  inside your page: x from 15 to 585 (left) or 615 to 1185 (right). Never cross the gutter: the characters act on
  the other page.
* Pops: 4–7 per page, layered: back row (y 100–180, tall pieces may rise far above the page), middle (y 220–320),
  front (y 330–400, small). Stagger `d` 0.1–1.0 s, back first. At most 2 `sway`/`bob`.
* Art: a quiet painted backdrop for the scene (floor, wall, ground, sky band, simple shapes). No paragraphs of text.
  Short signs (1–4 words, ≥ 24px lettering) are fine and fun.
* No emoji, no logos, no photos except where your brief names one.
* CSS: scope every rule under `.sp-<id>` (e.g. `.sp-walmart .shelf{…}`) in your pages-X.css.

## Test loop (required, 3 passes)
From `/home/user/xolefray/popup-book`:
```
node movie/tools/still.js <scratch> <id>@1.7 <id>@-0.3 <id>@6 --sheet <id> --scale 0.5
```
`@1.7` = camera on YOUR page with the pieces standing; `@-0.3` = page turning (whole spread); `@6` = camera on the
scene page (your page at the edge). OPEN the sheet with the Read tool. Check: pieces stand inside your page, nothing
crosses the gutter, scene reads instantly at phone size, matches the style of the other page, no JS errors printed.
