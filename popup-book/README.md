# Our Love Story: a pop-up book

An animated paper pop-up book telling Brian & Marlin's story, from Walmart coworkers to husband & wife
(wedding: February 6, 2027). The cover is our "Our Adventure Book" scrapbook. When it opens, each page
turns in 3D and paper pieces fold up off the spread with a little pop.

## Open it
* **Easiest:** `dist/our-love-story.html` is one self-contained file (photos, music, sounds and fonts are
  all inside). Open it in any browser, host it anywhere, or send it to people.
* **From source:** serve this folder (`python3 -m http.server` → http://localhost:8000). Opening
  `index.html` straight from disk works too, but browsers block music from `file://` pages.

Controls: tap the right side of the book / swipe left / → for the next page; left side / swipe right / ← to go
back; the dots jump to a page; ▶ auto-plays the whole story (good on a TV); the note button mutes music
and sounds. Some notes are lift-the-flaps: tap them. On phones the story text appears under the book.

## Edit it
* Story text and page art live in `spreads/part-a.js` (pages 1–4), `part-b.js` (5–8), `part-c.js` (9–12),
  with styles in the matching `.css`. The authoring guide is `spreads/README.md`.
* The engine (page turning, pop-ups, sound, layout) is `js/book.js` + `css/book.css`.
* After editing, run `python3 build.py` to rebuild `dist/`.
* Screenshots of any page: `node tools/shot.js /tmp/shots walmart japan --phone` (needs Playwright).

## Credits
* Music, page-turn sound and fonts: see `spreads/credits.js` (also printed on the book's back cover).
* UI sound effects: [uisfx](https://www.npmjs.com/package/uisfx) (CC0).
* Fonts: Amatic SC, Kalam, Caveat (SIL Open Font License), via Fontsource.
