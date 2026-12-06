/* Film script: on-screen captions per spread (the couple's own words, chunked for reading).
   Each chunk is shown in the caption band; its time on screen is derived from its length (Movie.capDur).
   Flags:  sfx:'sparkle' -> sound cue when this chunk appears
           hold:<s> -> extra seconds on screen */
window.FILM = {
  cover: { chapter: 'Brian &amp; Marlin', title: 'Our Love Story' },
  spreads: {
    title: [
      'From Walmart coworkers', 'to husband &amp; wife.'
    ],
    walmart: [
      'Our story began in the most unexpected place&hellip;', { t: 'Walmart.', hold: 0.3 },
      'What started as two coworkers', 'quickly turned into something', 'neither of us saw coming.',
      'At first, we were just passing', 'by each other during shifts.',
      'She was a little shy', 'and nervous around people,', 'while he was always kind and easy to talk to.',
      'There was something that made us', 'curious about each other,',
      'and eventually, our conversations', 'turned into something more.'
    ],
    lunch: [
      'Our first real connection happened', 'during an assigned lunch break.',
      'What was supposed to be a quick break', 'turned into hours of talking and laughing.',
      'From then on, lunch breaks became our thing,', 'and somehow, we always found ourselves', 'looking forward to the next one.'
    ],
    adventures: [
      'As we got closer,', 'we had to get creative with our dates.',
      'Because of strict parents,', 'our first little adventures included', 'walking Oliver together,',
      'and eventually, her little sister', 'became our unofficial third wheel,', 'accompanying us on practically every date.',
      'Between dog walks, late nights,', 'and even chasing down an Uber', 'to recover a forgotten phone,', 'we started making memories of our own.'
    ],
    movies: [
      'Our first official date outside of work', 'was at the movies.',
      'Marlin had to pretend', { t: 'she was going out with a friend&hellip;' }, 'just to go on the date with Brian!',
      'We didn&rsquo;t even sit next to each other,', 'but it was a start!'
    ],
    fate: [
      'Somewhere along the way, we also discovered', 'that we were meant to cross paths again.',
      'When she was encouraged to attend college', 'and was even considering leaving Walmart,',
      'she unexpectedly discovered', 'that he attended the very same school.',
      'What seemed like a coincidence', { t: 'felt a little more like fate.', hold: 0.4 }
    ],
    official: [
      'On February 7, 2024,', 'we finally made our relationship official&hellip;',
      'although he still insists', 'he thought we were already dating.',
      'We went to school together,', 'worked together,', { t: 'and shared our first kiss on Valentine&rsquo;s Day.', sfx: 'sparkle', hold: 0.4 }
    ],
    home: [
      'As time went on, we continued', 'building our life together.',
      'We eventually moved in together&hellip;', 'and when Marlin moved out,', 'she snuck her things out the window!',
      'We welcomed our first dog together, Cherry,', 'and later bought a home of our own.'
    ],
    japan: [
      'For our two-year anniversary,', 'we traveled to Japan,', 'where another unforgettable chapter began.',
      'We tried so much food&hellip;', 'and that&rsquo;s when Brian was supposed to propose&hellip;',
      { t: '&hellip;but Marlin got food poisoning!', hold: 0.4 }
    ],
    proposal: [
      'So on her birthday,', 'he got down on one knee', 'and asked her to spend forever with him,',
      'in front of her and his family.', { t: 'She said YES!', sfx: 'sparkle', hold: 0.8 }
    ],
    date: [
      'And now, after three years together,', 'we&rsquo;re finally making it official', 'in a whole new way!',
      { t: 'On February 6, 2027,', sfx: 'sparkle', hold: 0.8 }, { t: 'we&rsquo;ll be saying &ldquo;I do.&rdquo;', hold: 0.9 },
      'We originally wanted February 7,', 'our anniversary,', 'but apparently celebrating on a Sunday', 'wasn&rsquo;t everyone&rsquo;s idea of a good party!'
    ],
    next: [
      'From Walmart coworkers to college classmates,', 'dog parents, homeowners,', 'and now husband and wife,',
      'our story has been full of unexpected turns,', 'laughter, and a little bit of fate.',
      'We can&rsquo;t wait to celebrate', { t: 'the next chapter with you!', hold: 0.5 },
      { t: 'Love, Brian &amp; Marlin', hold: 0.6 }
    ]
  },
  endCard: { t: 'See you February 6, 2027!' },
  // the last frame, once the book has closed: a save-the-date card
  finale: { chapter: 'Brian &amp; Marlin', title: 'Save the Date', date: 'February 6, 2027', cover: '02 &middot; 06 &middot; 2027' },
  credit: 'Music: &ldquo;Salut d&rsquo;Amour&rdquo; by Edward Elgar, performed by Emanuel Salvador &amp; Pau Casan (Wikimedia Commons, CC BY 3.0)'
};
