/* Film-only layout changes to the book's pop-ups (the interactive book is untouched).
   Indexes are the pop order of each spread in film mode (spread pops, then film-page pops); list them with
   `node movie/tools/still.js` ... or see movie/README notes.
     remove: [idx]                  drop the piece (and its shadow)
     move:   { idx: {x, y, s, cap} }  new left edge / baseline, s = uniform scale, cap = rise when that caption starts
   Applied automatically everywhere: sticky notes, speech bubbles, lift-flaps and photo captions are removed, and any
   standing piece in the front strip (baseline y > 376) moves back to y = 372 so the characters' lane stays clear. */
window.FILM_TWEAKS = {
  // no Walmart photo (it was only a reference for the vest), no name-badge pieces, static cart -> movable prop
  walmart: { remove: [1, 2, 3, 4, 5] },
  lunch: { remove: [4] },
  // Oliver's photo goes to the back; tricycle note, static car and bubble go (sister + car are animated now)
  adventures: { remove: [3, 4, 5], move: { 2: { x: 1056, y: 196, s: 0.62 } } },
  movies: { remove: [3] },
  fate: { remove: [2] },
  official: { remove: [1, 6], move: { 2: { x: 905, y: 338, s: 0.8 } } },
  home: { move: { 3: { x: 470, y: 214, s: 0.78 } } },
  japan: { move: { 1: { x: 806, y: 236, s: 0.84 } } },
  // the "She said YES!" banner and the cheering family rise when the story gets there
  proposal: { move: { 3: { x: 222, y: 206, s: 0.82 }, 7: { cap: 4 }, 8: { cap: 3 } } },
  date: { move: { 1: { x: 612, y: 300, s: 0.8 }, 2: { x: 1024, y: 292, s: 0.86 }, 3: { x: 838, y: 372, s: 0.52 } } },
  // no dog photos at the end: just the paper family
  next: { remove: [2, 3, 4] }
};
