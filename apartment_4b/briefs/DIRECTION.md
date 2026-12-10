# DIRECTION — "Apartment 4B" (Part 1)

13 shots, one per narration group. A beat starts on the FIRST WORD of its quoted text; its cue id is `s<NN>_b<k>`
(b1 = the shot's cut). A beat is normally a new camera setup (hard cut). Named sound cues are listed per shot with
the word they land on; the audio build exports every one of them in cues.json (ids exactly as written).
Captions: upper band y 480-700 (keep faces out of it). Hard cuts every 1.5-3 s. No black frames anywhere (the
"darkness" beats are very dark blue with a readable silhouette, never pure black); the film ENDS on a freeze of the
last picture with the bass boom (the bible's cut to black is replaced by the freeze).

Cast: LEO (narrator, dark gray hoodie, neutral tired eyes; backpack in S03-S04). DANIEL (30s, tan cardigan, thick
black-rimmed glasses). In S01-S02 he is the REAL Daniel: sweat drops, panicked wide eyes, ONE loafer + one bare gray
sock. From S03 on it is the MIMIC wearing Daniel: pristine cardigan, BOTH brown shoes, same glasses, warm smile that
can snap to a blank dead stare; it never blinks.
Sets: one compact 4th-floor HALLWAY (door 4A on one side, 4B directly across, elevator with silver doors at one
end, red glowing EXIT stairwell door at the other, one ceiling light above the 4A/4B doors); one APARTMENT
interior used for both 4A and 4B (living room: couch, coffee table, wall light switch by the door, a square
ceiling air vent above the couch; 4B: mirrors on the walls taped over with gray newspaper; 4A: dining chair, door
with deadbolt + slide chain + peephole); ELEVATOR interior (brushed steel).

Looks: `hall_night` (dim corridor, warm glow from 4A's open door, one ceiling bulb) S01-S02; `morning` (bright,
flat, slightly cold daylight) S03-S04; `midnight` (4A dark interior, cool blue; hallway seen through the
peephole under a single buzzing YELLOW bulb) S05-S06; `flashlight` (4B pitch dark, only Leo's narrow white phone
spotlight) S07-S09; `dark_blue` (4A in near-dark blue shadow, silhouettes readable) S10-S11; `white_snap` (harsh
flat white overhead light, every shadow hard) S12-S13.
PEEPHOLE POV (S05 b2-b3, S06 b2-b3): wide FOV ~88, slight fisheye, circular feathered black vignette mask with the
picture inside a circle ~900 px across centred at y ~1000 (caption band stays readable above it).

Music: code-made low drone under everything, very sparse; eerie low cello note as the elevator doors close (S04);
near silence + muted heartbeat in the peephole standoff (S05-S06); tape-hiss bed in S08; dead silence on "Nobody
answered."; horror string riser from the light switch (S12) into the boom on "hurry".

---------------------------------------------------------------------------------------------------------------
S01 — 2 AM
 b1 "Last Tuesday at two in the morning," — FRAME 0: tight on the closed wooden door labelled 4A (big brass "4A"
    plate) shaking hard with each pound, warm interior glow at its edges. Cues `pound1` (frame 0), `pound2` on
    "two", `pound3` on "morning".
 b2 "my neighbor from across the hall pounded" — the door swings open: Daniel panting in the dim corridor, sweat,
    panicked wide eyes, glasses askew. Cue `door_open` on "neighbor", `pound4` on "pounded".
 b3 "so hard the frame shook." — quick cut down to Daniel's feet: one brown loafer, one bare gray sock.
S02 — THE KEY
 b1 "He shoved a brass key into my palm." — close-up: Daniel presses a small brass key into Leo's blocky hand
    (dark gray hoodie sleeve). Cue `key` on "key".
 b2 "Tomorrow, when you see me—do not speak" — tight on Daniel's terrified eyes as he leans in, whispering.
 b3 "Not a single word." — same face, closer: the hallway ceiling light SNAPS off on "word" (frame goes very dark
    blue, eyes still readable). Cue `breaker` on "word".
 b4 "And he bolted down the emergency stairs." — wide down the dark hall: Daniel's silhouette sprints stiffly
    through the glowing red EXIT door, which bangs shut. Cue `stair_door` on "stairs".
S03 — MORNING
 b1 "Daniel was standing right across the hall," — bright flat morning. Medium across the hall: Daniel outside 4B
    holding envelopes, pristine tan cardigan, warm smile; Leo (backpack) frozen in 4A's doorway in the foreground
    edge. Cue `hall_hum` on "Daniel".
 b2 "Clean cardigan. Both shoes." — quick cut down to Daniel's feet: both matching brown shoes.
 b3 "Same thick glasses." — close on Daniel's face: thick black glasses, warm smile, no blink.
 b4 "Morning, Leo," — Daniel talks, mouth decal open/closed, cheerful but slightly flat. Cue `daniel_hi` on
    "Morning".
S04 — DON'T SPEAK
 b1 "I remembered his warning, kept my mouth" — close-up of Leo: confusion -> tight-lipped dread; one stiff nod;
    he turns and walks rigidly toward the elevator.
 b2 "Just as the steel doors slid closed," — POV from inside the elevator: the silver doors slide shut; framed in
    the shrinking gap, Daniel stands motionless in the bright hall. Cue `elevator_doors` on "doors".
 b3 "silently opening and closing his mouth" — tighter on Daniel in the narrowing gap: mouth decal rapidly toggling
    wide open / flat oval / closed smile in silence, eyes unblinking; the doors meet on "words". Cues `cello` on
    "silently", `elevator_shut` on "words".
S05 — MIDNIGHT
 b1 "At midnight, something knocked on my door." — inside 4A at night (blue): the steel deadbolt locked, a wooden
    dining chair tilted under the knob; Leo's face snaps toward the door. Cues `knock1` on "knocked", `knock2` on
    "door", `knock3` 0.5 s after "door".
 b2 "Hey... Leo," — PEEPHOLE POV: Daniel dead-centre under the buzzing yellow bulb, arms stiff at his sides,
    smiling wide. Cue `bulb_buzz` on "Hey".
 b3 "except every word sounded stitched together," — same POV, slow push in on his smile.
S06 — LISTENING
 b1 "I clamped my hand over my mouth" — close-up of Leo inside 4A clamping one hand tight over his mouth, wide
    terrified eyes. Cue `heartbeat` on "breath".
 b2 "Slowly, his smile dropped straight off" — PEEPHOLE POV: the smile decal snaps to a completely blank dead
    stare. Cue `smile_drop` on "dropped".
 b3 "He leaned forward and pressed his ear" — PEEPHOLE POV: his torso leans forward until his head turns sideways
    and his ear fills half the circle. Cue `ear_rub` on "pressed". In the payoff hold after "listening" he snaps
    upright, pivots 90 degrees and walks off; a distant elevator chime: cue `ding` 1.0 s after "listening".
S07 — INSIDE 4B
 b1 "I crossed the hall, unlocked 4B," — close on the brass key turning in 4B's lock (brass "4B" plate in frame).
    Cue `key_turn` on "unlocked".
 b2 "and slipped inside with my phone flashlight." — the door creaks open on pitch black; Leo steps in, only his
    narrow white phone beam; the beam sweeps across wall mirrors taped over with gray newspaper. Cue `door_creak` on
    "slipped".
 b3 "On the coffee table sat Daniel's glasses" — the beam lands on the low coffee table: the thick black glasses
    snapped clean in half at the bridge.
 b4 "next to a tiny voice recorder" — the beam slides to a small gray handheld recorder with a pulsing red dot;
    Leo's thumb presses its button at the end. Cue `rec_click` at the end of "light".
S08 — THE TAPE
 b1 "Daniel's voice crackled out, whispering fast:" — close-up of Leo's face lit from below by the phone, decal
    tightening in horror. Cue `tape_hiss` on "crackled".
 b2 "Day four." — close on the recorder, red dot pulsing.
 b3 "It crawls through the air ducts" — Leo's eyes flick up toward the ceiling.
 b4 "It can't hunt you until it learns" — tight on Leo, horror deepening.
 b5 "wait—it's in the kitchen—" — the recorder: harsh metal screech, then the tape stops dead. Cues `tape_screech`
    on "kitchen", `tape_stop` 0.6 s after "kitchen".
S09 — THE VENT
 b1 "The metal air vent was unscrewed" — the flashlight tilts slowly straight up to the dark ceiling: an open
    square duct, its steel grate dangling crookedly by one corner. Cue `grate_creak` on "unscrewed".
 b2 "hanging by one bolt." — tight into the dark metal duct: faint pale dusty handprints trailing inward toward the
    wall shared with 4A.
 b3 "Then my phone screen flashed one percent," — close on the phone screen: a red "1%" battery icon flashing; on
    "died" the screen and the beam snap off (frame very dark blue, not black). Cues `low_battery` on "percent",
    `phone_die` on "died".
S10 — THE CALL
 b1 "On pure instinct, I raised my phone" — inside dark 4A (blue): Leo slams his door, throws the brass deadbolt
    and the slide chain. Cues `door_slam` on "On", `chain` on "instinct".
 b2 "punched 911, and heard a sharp click." — dim silhouette of Leo jamming the phone to his ear. Cue `click` on
    "click".
 b3 "I'm in apartment 4A—something is in" — close-up: panicked open-mouth decal, frantic whisper.
S11 — ABOVE
 b1 "Nobody answered." — Leo frozen in dark blue, phone at his ear. Cue `silence` on "Nobody" (all music + bed out).
 b2 "Just slow, wet breathing." — same, tighter; eyes slide upward. Cue `breathing` on "breathing".
 b3 "Not from the speaker—right above my head." — low angle on Leo with the dark ceiling above him; the black square
    of the vent barely visible right over his head.
 b4 "My battery was still dead." — Leo slowly lowers the phone: a completely dead black rectangle; his eyes widen.
S12 — THE LIGHT
 b1 "I reached over and slammed my wall" — Leo's hand slams down the plastic wall switch: the look SNAPS to
    `white_snap`. Cue `switch_snap` on "slammed".
 b2 "Sitting neatly in the middle of my couch" — hard cut to the centre of Leo's couch: the square silver vent grate
    resting neatly on the cushions with four tiny screws lined up beside it. Cue `riser` on "couch".
S13 — IT
 b1 "Hanging upside down out of the pitch-black duct" — low angle: Leo tilting his head straight back toward the
    ceiling, horrified squiggly mouth.
 b2 "smiling ear to ear with Daniel's face" — straight up at the open black ceiling duct: Daniel's blocky head and
    shoulders hang upside down out of the darkness, neck at a wrong angle, wide unblinking ear-to-ear grin; two pale
    blocky hands grip the drywall edges of the vent.
 b3 "it opened its mouth," — slow push in; the grin opens.
 b4 "I'm in apartment 4A. Please hurry." — hold on the upside-down face, mouth moving with the words (in Leo's own
    voice, colder and flatter); the hands pull the vent edge down. FINAL FREEZE from "hurry": cue `boom` on "hurry",
    `freeze` right after it.
