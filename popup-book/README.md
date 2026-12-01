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

## The movie (vertical 1080×1920 video)
`dist/our-love-story-movie.mp4` is the non-interactive film of the book: the cover opens, pages turn, pieces pop up,
paper-cut Brian, Marlin, her sister, Oliver and Cherry act out each page, and captions tell the story (3:51, 30 fps,
music + page-turn/pop sounds, mastered to -14 LUFS).

Everything is rendered from code, frame by frame (`movie/`):
* `movie/script.js`: the on-screen captions (your words, chunked) and the end card.
* `movie/chars.js`: the paper-cut character rig and outfits (`movie/castsheet.html` shows every pose).
* `movie/acts-a.js`, `acts-b.js`, `acts-c.js`: what the characters do on each spread, timed to the captions.
* `movie/shots.js`: the camera (close-ups and two-shots that follow the characters).
* `movie/movie.js`: the timeline engine.

Re-render after an edit (needs Node + Playwright + ffmpeg):
```
node movie/tools/still.js /tmp/stills walmart@caps --sheet check   # preview one spread, one frame per caption
node movie/tools/render.js /tmp/film --workers 4                    # all frames -> video.mp4 (~10 min)
python3 movie/tools/mix.py /tmp/film                                # music + sound effects -> movie.mp4
```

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
