# DIRECTION: shot by shot ("Why do you randomly choke on your own saliva?")

8 shots = the 8 paragraphs of audio/narration.txt. Beats start on the quoted words (bK). Times come from
`timing.CUT` / `timing.CUE` (audio/SHOTLIST.md lists every beat, word and sound cue). Beat cue = `sNN_bK`, word cues
`w_*`, sound cues `fx_sNN_*`. Captions are LOWER-middle (y 1105-1330): faces and action in y 200-1080. Pace: hard
cut on every beat; inside a beat > 2.5 s add a zoom punch or a cut on a sound cue. Stiff, snappy poses (3-4 frame
snaps, small overshoot), then holds. Shake on every impact. Hero = Milo, deadpan-manic; brows carry the jokes.
THE PURPLE CHOKE FACE (clamped mouth, eggplant head, tear cubes spraying sideways, torso vibrating) is the star.

## ACT A (shots_a.py): S01-S03, the date
S01 b1 "You're on a fancy first date" — FRAME 0 INTERESTING: warm candlelit restaurant, Milo in a suit stiffly
  smiling across the small table at his date (two-shot, both faces >= 200 px), candles flickering (fx_s01_violin).
S01 b2 "and you choke on your own spit" — mid-smile his eyes snap HUGE (record scratch fx_s01_scratch on "choke",
  gasp fx_s01_gasp); CUTAWAY (0.8-1.2 s) on "spit": side silhouette of a head + throat, a blue droplet icon bounces
  down the WRONG pipe (red X / the windpipe flashes).
S01 b3 "Not food. Just saliva." — close on Milo, frozen, eyes huge; the date oblivious, sipping wine.
S02 b1 "Too embarrassed to admit you failed at breathing" — snap zoom on his face: he CLAMPS his mouth shut.
S02 b2 "you hold the cough in" — muffled grunt fx_s02_grunt; cheeks puff.
S02 b3 "Face turns purple, tears pouring" — head shifts skin -> deep eggplant purple over ~0.4 s on "purple"; blue
  tear cubes spray sideways from both eyes on "tears"; the torso vibrates violently in the chair.
S02 b4 "wheezing like a dying lawnmower" — keep vibrating, lawnmower sputter fx_s02_mower; face >= 420 px.
S03 b1 "Your date screams, He's been poisoned!" — the date screams (fx_s03_scream), flips backward out of her chair,
  rigid arms waving.
S03 b2 "Busboys spear-tackle the waiter" — two busboys go fully horizontal like missiles and launch the waiter
  through a dessert cart: cakes and plates explode ON fx_s03_crash (on "waiter"), shake.
S03 b3 "You could say I'm fine" — close on purple Milo, panic / \ brows.
S03 b4 "instead, your ego takes the wheel" — his brows SNAP to cold calculating \ / on "ego" (fx_s03_pulse bass).

## ACT B (shots_b.py): S04-S05, the federal case
S04 b1 "You point weakly at the breadsticks" — he flops onto the white tablecloth, trembling arm pointing at a
  basket of yellow breadsticks (cough fx_s04_cough on "croak").
S04 b2 "Tell my mom... I knew too much." — close: dying face on the tablecloth, mouth flap, dramatic.
S04 b3 "Instant federal case." — SMASH CUT on fx_s04_gavel: yellow CRIME SCENE tape snaps across the restaurant
  windows, red-blue police lights flood the room (fx_s04_siren).
S05 b1 "Hazmat seals the restaurant." — yellow hazmat crew storms the entrance (fx_s05_radio).
S05 b2 "The chef gets dragged out swearing it's just garlic butter" — two agents carry the chef HORIZONTALLY, he
  clings to a giant stick of yellow butter, mouth flapping (fx_s05_shout).
S05 b3 "while you ride out on a stretcher sipping ginger ale" — Milo reclines smugly on a rolling stretcher wearing
  sunglasses, sipping a green can through a bendy straw (fx_s05_slurp on "sipping").

## ACT C (shots_c.py): S06-S08, witness protection + Ohio
S06 b1 "Now the feds think a cartel wants you dead." — dim interrogation room, a suited fed slaps a thick red
  folder labeled NEW IDENTITY on the metal table ON fx_s06_thud.
S06 b2 "Way too deep to admit you forgot how to swallow" — Milo glances nervously at the agent, gulp fx_s06_gulp.
S06 b3 "so you sign Witness Protection" — he shrugs stiffly and scribbles furiously with a comically giant pen
  (fx_s06_scribble), then the fed STAMPS it ON fx_s06_stamp.
S07 b1 "Six months later." — grey concrete basement, single hanging bulb, wall calendar reading OHIO, drip
  (fx_s07_drip). Dead still.
S07 b2 "New name, fake mustache, hiding in an Ohio basement" — Milo on a wooden chair, MASSIVE crooked black fake
  mustache, face >= 350 px.
S07 b3 "Your handler sets down a glass of water." — the handler (sunglasses) sets a clear glass of water on a
  cardboard box ON fx_s07_clink.
S08 b1 "You don't even drink it" — Milo stares at the glass, inhales slightly.
S08 b2 "you just choke on your spit again" — INSTANT eggplant purple + vibrate + tear cubes (same keyframe as S02),
  wheeze fx_s08_wheeze on "choke", face >= 420 px.
S08 b3 "Your handler pulls a gun on the sink." — the handler kicks Milo's chair backward (fx_s08_chair), dives into
  a stiff tactical crouch and aims TWO pistols straight at a plain rusty kitchen faucet (fx_s08_cock on "gun").
S08 b4 "They found us." — FINAL FREEZE (cue 'freeze' -> END) on the action sting fx_s08_sting: handler crouched
  aiming at the dripping faucet, Milo purple on the floor behind (both faces readable >= 200 px).
