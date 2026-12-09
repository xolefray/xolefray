# BRIEF — "Why shouldn't you hold in a sneeze?" (Semigenius-style short)

Read this first. Source script: `briefs/BIBLE.md` (visual + SFX table). This brief overrides it where they differ.
`briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/user/xolefray/sneeze` (ALWAYS absolute paths).

## The film
54.8 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan-manic in second person ("you").
At a dead-silent funeral Milo feels a sneeze coming, pinches his nose, and — being a semigenius — duct-tapes his
mouth. His head inflates like a beach ball, turns red and vents out his ears: two air jets launch the casket
through the stained-glass window. SWAT kicks in the doors; he unplugs one nostril and the blast sends their van
tumbling over the treeline. New plan: NASA uses him as a reusable rocket booster — satellite strapped to his face,
a technician tickles him with a feather, ACHOO, the satellite bonks into Mars. They need a deep-space probe: he
snorts a pound of pepper, clamps his nose with a giant red vise and holds one sneeze for a year (calendar pages
fly, pollen outside, his head swells boulder-sized). Launch day in a stadium-sized launchpad: workers unscrew the
clamp, BOOM — the probe leaves the Milky Way and Earth is knocked out of orbit like a billiard ball. Earth freezes;
Milo stands frozen in an ice cube, blinks, deadpan smile; a frozen bystander says "bless you" with a thumbs-up.

Quality bar: polished, appealing toy-like animated short that reads instantly on a phone: big faces, saturated
colour, readable silhouettes, grounded shadows, snappy stiff-but-punchy animation, big bright VFX.
NO MUSIC. Narration (ElevenLabs Adam, sped up) + ElevenLabs sound effects only. Already mixed: audio/final_mix.m4a.

## Continuity
1. HERO = Milo (toon). S01-S04 church: `milo_black` (black funeral suit). From S05 on: `milo` (blue tee, jeans).
   Head: normal; S03 swells to ~3x + red (head_scale/head_tint), back to normal by S04 b2 (slight red is fine).
   Tape on his mouth from S02 b2 through S04 (he unplugs a nostril, not the tape). No tape from S05.
   S07: clamp on his nose, head growing 1 -> ~3.5x and reddening across the shot. S08 stadium: giant head + red
   stadium clamp until the BOOM; after the BOOM his head is normal again. S09 frozen in an ice cube (frost=1).
2. WORLD: church interior + exterior (set_church.py), launchpad (set_launch.py), Mars/galaxy/Earth
   (set_space.py), his apartment = set_ss living room, stadium launchpad (set_launch.py), icy Earth ground (S09).
3. CAST (toon.py): milo, milo_black, mourner1-6, swat1-4, tech, worker1-3, plus p1-p8 for extras.

## Style (ORIGINAL designs; NOT Roblox / blocky)
LOW-POLY, FLAT-SHADED, FACETED people and props (style ref `ref/style_ref_character.png`: slim adults, thin neck,
small painted face). Bright saturated sets. No real logos or brand text; "SWAT" and a generic space-agency look are
fine (no NASA meatball logo).

## Units & frame
Y up, avatar ~5.3 tall, yaw 0 faces +Z. Frame 1080x1920; PHONE SAFE ZONE: key content out of the top 160 px,
bottom 330 px, right 130 px. CAPTION BAND y 1105-1330: no faces or key action there; subjects in y 200-1080,
x 60-950. Faces >= 240 px in close-ups, >= 130 px in mediums.

## Hard rules
- Only edit files you own; scratch in `tests/<your-name>/`. Kit modules (engine, toon, sets, props, fx) are frozen
  for animators: work around bugs in your own file and report them.
- 4 CPU cores are shared: stills at 540x960 while iterating, no video renders.
- Determinism: frames are pure functions of time; seeded RNG per object; never hash(); no state between frames.
- Performance: a frame under ~0.9 s at 1080x1920.
- Never call ElevenLabs or any generation service; no network downloads. No git.
