# Red Signal: Blender foundation brief

Read first: `briefs/BIBLE.md` (story, look, effects), `SCRIPT_CUT.md` (what is narrated), `/home/user/xolefray/CLAUDE.md`.
For proportions and face-drawing style, look at (do not copy wholesale) `fog_horn/avatar.py`, `fog_horn/cast.py`.

## Environment (already verified)
- Blender 5.3 as a Python module: `import bpy` works. Run scripts as `EGL_PLATFORM=surfaceless python3 x.py`
  (the "EGL_BAD_MATCH" lines it prints are harmless noise).
- 4 CPU cores, no GPU (Mesa llvmpipe). EEVEE: ~2.6 s/frame at 1 sample, ~3.6 s at 2 samples on a toy scene;
  Workbench ~1 s. Target EEVEE, 1080x1920, 2 samples, <= 4.5 s per frame on real sets. Measure and report it.
  If a set blows the budget, simplify geometry, use instancing, and avoid volumetrics (fake fog with world
  colour + mist/compositor or with cheap translucent cards).

## Deliverable: package `red_signal/blk/` + `red_signal/briefs/API_NOTES.md`
Style: Roblox R6. Blocky parts with slightly bevelled edges, flat bright colours, 2D face decal on the
head front (drawn with PIL into textures, swappable per frame). Moody horror lighting.

1. Rig (`blk/rig.py`): R6 avatar = head, torso, 2 arms, 2 legs, accessory hook (cap, beanie, earflap hat,
   backpack, scarf, vest, mittens). Pose dict API like fog_horn's (joint angles + body pos/yaw), plus
   helpers: idle, walk, sprint loop, stiff mimic stand/walk, skid, reach, fall, kneel, point.
2. Faces (`blk/faces.py`): neutral, wide-eyed panic, determined, dead-serious flat line, crying, hopeful gasp,
   "o" mouth, smile, blank stare, unblinking, gentle flat smile, hollow black void, stony flat, scarred
   milky-white left eye + scar (Graves), twin black-dot eyes + ear-to-ear dead grin (Graves mimic), talk
   mouth frames. Swap per frame.
3. Cast (`blk/cast.py`): noah (dark green parka, gray beanie), sam (tan jacket, earflap hat, heavy
   backpack), graves (navy conductor coat, peaked cap; scarred face; mimic variant), claire (maroon parka,
   knit scarf), maya (small, bright purple puffer, pink mittens), sams_dad (neon orange safety vest),
   pete (old man), miller twin x2, rookie, 6 rail workers. Mimics are barefoot.
4. Sets (`blk/sets.py`), each a function that builds into the scene: snowy rail line (rails, wooden ties,
   gravel, snow banks, endless dark pines, cliff), railway signal post (two round bulbs, green/red, emissive
   + red light wash), armored steel-plated train (locomotive with two headlight cones + caboose with rear
   deck, iron railing, sliding steel door, lock light red/green), cliffside town lights on the ridge,
   caboose interior (benches, flickering yellow overhead lamp cone, front bulkhead door, DOOR OVERRIDE red
   wall switch), ridge station platform/window (frosted glass, warm interior).
5. FX (`blk/fx.py`), all pure functions of time (no simulation caches, so any frame renders on its own):
   upward drifting snow, white breath puffs per living character (off for mimics), thin gray ear smoke,
   orange sparks, rib-crawler (10-12 white rib parts that fan out of a split orange-vest torso; limbs bent
   backward), two long pale arms rising from snow, snow sealing flat.
6. Looks (`blk/looks.py`): red_signal dusk (navy sky), night + headlights, flashback (cold blue
   desaturated), caboose interior warm lamp, station warm.
7. Harness: a shot is a module with `build()` (creates its objects once) and `pose(t)` (sets every
   transform/face/visibility for local time t, deterministic). `blk/render.py` renders a frame range of a
   shot to `out/frames/<shot>/%05d.png` (resumable: skips frames that exist). `tools/sheet.py` makes one
   contact sheet (frames tiled, small) for look-dev.
8. Prove it: one demo shot (Noah close-up on the rail line under the red signal, breath puffs, upward snow,
   face swap neutral -> panic) rendered as a contact sheet at `out/lookdev/demo_sheet.png`, plus the
   measured seconds per frame.

Write `briefs/API_NOTES.md` (short, for animators: how to write a shot, names of everything).
Report back in about 5 lines: what exists, seconds/frame, anything that didn't work. No logs.
