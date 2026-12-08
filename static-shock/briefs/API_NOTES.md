# API NOTES for animators (director's digest of the phase-1 hand-offs)

The module docstrings are the reference (read them: engine.py, avatar.py, cast.py, creatures.py, props.py,
props_pt.py, props_misc.py, cards.py, set_town.py, set_storm.py, set_shop.py, overlay.py, world.py). This file
adds recipes and gotchas. WORKING EXAMPLE (run it, copy from it): `tests/director/lookdev.py` -> `tests/director/*.png`.

## Frame dict (what a shot function returns)
```python
{'cam': {'pos','target','fov','roll'}, 'items': [...], **look('day', center=feet_xyz), 'overlay': [...]}
```
- Looks: `world.look('day'|'gold'|'storm'|'twilight'|'shop', center=feet, radius=..)`. Always pass the shadow
  `center` = the subject's feet.
- Never mutate a cached list or the dicts inside it: `items = list(T.town_items()) + avatar_items(...) + ...`.
- THE 9:16 FRAME IS NARROW: at fov 42 the frame is only ~0.43 x distance wide (fov 50: 0.52 x, fov 60: 0.65 x).
  Compute it before placing a camera. Two bodies side by side need the camera 9+ units away.
- Overlays: kit kinds (`arrow`, `label`, `fx` ...) and this film's cards (`counter`, `timer`, `toast`, `blocked`,
  `banner`) all go in the same 'overlay' list, drawn in list order; every dict has 't' = seconds since it appeared.

## Characters (avatar.py / cast.py / creatures.py)
- Styles for this film: `milo`, squad `carry1` / `stu6` / `stu10` (world.SQUAD), `blondie` = that guy (world.GUY;
  pass face 'deadpan', his default face is 'off'), `stu1` / `stu5` / `stu8` (world.GUY_SQUAD), `vince`, `neighbor`,
  `grandma`. NEVER `town1..8` (iron boots). Kevin = `creatures.turtle_items(pose)` (NOT the style `kevin`).
- 'r' = the body's +X side = SCREEN-RIGHT when the character faces the camera.
- Arms/legs are (fwd, side): fwd 0 hangs, 90 forward, 180 up; side > 0 outward.
- Pose keys: pos, yaw, pitch, roll, lift, bend, head_yaw, head_pitch, arm_l/arm_r, leg_l/leg_r, face, blush,
  sweat (0-3), scale, look (dx,dy pupils), blink 0..1, mouth 0..1, prop_r/prop_l, squash, ground (bool), pivot.
- Faces: neutral happy smile_big panic shy_xo zen deadpan evil_grin shocked nervous_smile horrified stunned
  relieved raised_brow talk smug stern bored dizzy determined laugh scream strain yell eyes_shut wave_smile off
  squint hopeful tired_laugh sing pinpoint soft_smile sly_grin.
- Helpers: walk(pose,t), run(pose,t), wave, shrug, arms_crossed, flail, point_at(pose, side, yaw, pitch),
  cup_shout, hold_phone, sit, crouch, lie_back, belly_flop, tip_over, plank ... (see avatar.py docstring).
- The face is a flat decal: avoid pure profile close-ups; 3/4 is fine. An arm waved near the lens is a huge block.
- Kevin pose keys: pos, yaw, head (0..1), head_yaw, head_pitch, jaw, chew (phase), walk (phase), blink, rock
  ('rock'), squash. `creatures.turtle_head(pose)` / `turtle_top(pose)` for camera targets. Shell 2.0 x 2.4, top 1.62.

## Item shop (set_shop.py) — APPROVED
```python
shop_exterior(t=0.0, tag_scale=1.0, tag=True)   price_tag(scale, t, roll=None)   shop_interior(stock=1.0, t=0.0)
```
- Exterior: building x -28.5..-12.5, front z -56, faces +Z. SHOP: sign (-20.5,14.3,-55.8), tag (-19.6,16.175,-55.6),
  token_spot (-20.1,24.4,-55.2), front (-16.25,0.12,-53.6).
  CAMS['ext_hero'] = pos (-20,10,-34) target (-20.2,15,-56) fov 68: token spot lands at (545,402), "$0 FREE" tag
  x 170-852 / y 736-1034, ITEM SHOP board y 1072-1270. Also 'ext_wide', 'ext_side'.
  Frame: `list(T.town_items()) + SH.shop_exterior(t, tag_scale=k) + world.town_sky(mansion=False, layers=(1, 2))`
  with `look('day', center=(-20.5,0,-60), radius=40)`. USE layers=(1,2): cloud layer 0 hangs a grey underside over
  the sign. The hologram token at token_spot: scale it up to ~2.2-3 (clear sky around it).
  Tag bounce on `s01_free`: tag_scale 1 -> 1.25 -> 0.92 -> 1 over ~0.35 s (peak <= 1.3).
- Interior (room x -8.5..8.5, z -307..-281, ceiling 12.4): `SH.shop_interior(stock=0.0, t=g)` + `look('shop',
  center=SHOP['milo'])`. SHOP: milo (0.8,0,-300) yaw -4, kevin (-1.6,0,-299) yaw 18 (screen-left of Milo),
  counter (6,3.25,-298.4), pedestal (-6.1,2.85,-298.6), shelf_back.
  CAMS: 'int_medium' pos (0.4,4.8,-286) target (0.4,4.6,-300) fov 59 (Milo face ~306 px, hair top y 807, feet y 1514,
  Kevin fully in frame at the left); 'int_wide' pos (0.6,6,-284) target (0.6,4.6,-300) fov 65 (face 235);
  'int_kevin' pos (-1.7,1.9,-289) target (-1.2,1.5,-298) fov 40 (Milo's sleeve fills the right third: re-angle or
  move Milo if you use it). Keep cameras inside the room.
  Milo with phone: `{'pos': SHOP['milo'], 'yaw': -4, 'arm_r': (70,-14), 'prop_r': P.phone_held(70), 'head_pitch': 6}`
  (phone beside his chin, screen toward him); phone screen shown to camera: `arm_r=(150,20)`, phone rot (180,-160,0)
  (see tests/shop/pose_test.png). stock < 0.2 hangs a crooked SOLD OUT sign at the upper left.
- Sheets: tests/shop/sheet_ext.png, sheet_int.png, final_ext_hero.png, final_int_medium.png.

## Simple props (props_misc.py)
`PM.prop(name, m=None, pos=None, rot=(yaw,pitch,roll), scale=1.0, **kw)`; names tinfoil_hat, corkboard,
loading_pic, trash_can (kw lid 0..1), bandage, spoon.
- tinfoil_hat on the neighbour: `PM.prop('tinfoil_hat', m=P.on_head('neighbor', pose, sink=0.5), scale=1.6)`
  (it is too small at scale 1: check that it reads as a hat and sits on the bald head).
- corkboard: 4.5 wide, panel bottom 1.6 above ground, total ~5.0 tall, front +Z, origin ground centre. "PAID
  ACTORS" strip across the top. Straight-on it fills the frame at distance ~11.7 (fov 40).
- loading_pic (1.5 x 1.1; use scale 1.6-2.0 so it reads) in Grandma's raised fist:
  pose arm_r=(170,-20); `PM.prop('loading_pic', m=P.held_m(A.hand_matrix('grandma', pose, 'r'), (yaw,0,0),
  (0,0,0.3)), scale=1.7)` -> the picture faces the camera beside/above her head, clear of her face.
- Sheet: tests/misc/sheet.png.

## Cards (cards.py) — 2D, 1080x1920 px, 'xy' = card centre, 't' = seconds since it appeared
- `{'kind':'counter','xy':(540,1380),'t':t,'chests':40000,'tokens':0,'stamp_at':1.1}` 812 x 370: number counts up
  over 0.9 s, red 0 stamps at stamp_at (set stamp_at = CUE['s05_zero'] - CUE['s05_forty']).
- `{'kind':'timer','xy':(540,330),'t':t,'label':'FINAL','seconds':remaining}` ~780 x 190, lives in the sky strip
  y 237-425; pass the live remaining seconds every frame (pulses each second, red under 10 s).
- `{'kind':'toast','xy':(430,860),'t':t,'rows':[...3...],'times':[t1,t2,t3],'title':'3 Players Left the Party'}`
  rows 730 wide slide in from the left at their times (seconds after the card's t=0), then collapse into one pill.
  Set times from the leave cues: `[0, CUE['s07_leave2']-CUE['s07_leave1'], CUE['s07_leave3']-CUE['s07_leave1']]`.
- `{'kind':'blocked','xy':(540,1320),'t':t,'name':'THE BOYS','text':'blocked your number'}` 780 x 290.
- `{'kind':'banner','xy':(540,1250),'t':t,'title':'PIRATE TOKEN','sub':'1 IN 137,500'}` 812 x 250; sub=None -> one
  big title ('PIRATE TOKEN!').
- Keep every card out of the caption band (y 480-700) and inside x 60-950, y 170-1590. Sheets: tests/cards/out/.

## Hero props (props_pt.py) — APPROVED.  `import props_pt as PT` MUST run before any avatar holds a pickaxe
(importing it registers the new names with the kit; without the import a held pickaxe draws as a grey box).
`PT.prop(name, m=None, pos=None, rot=(yaw,pitch,roll), scale=1.0, t=0.0, **kw)`; kit names pass through.
- `token` (r 0.8, face +Z, spin with rot yaw): kw glow=0.6, rays=0..1 (rotate with t), holo=False, cone=0..1
  (projector cone under a hologram), cone_len. Hologram: keep it near face-on or spin slowly (<= 20 deg/s).
  ~139 items. The real token with rays=1 on a purple sky is the money shot (tests/loot/final_token.png).
- `chest_gold` kw open 0..1, glow, empty=False (True = dark inside, no light). `chest_wood` (always empty).
  `chest_rusty` (0.8x, dented, lid askew) kw open (lid back 125 deg), glow 0..1 (gold seam leak when closed, lit
  inside when open), shake (rattle, phase from t).
- `pickaxe` (3.4 long, grip origin, kw gold) · `helmet` kw lamp=0.6 (beam=False: leave it off, it washes faces).
- HELMET: `PT.prop('helmet', m=PT.helmet_m(style, pose), lamp=k)` — fit table for milo, carry1, stu6, stu10, blondie.
- CARRY over the shoulder: `pose = PT.carry_pose(pose, side='r')` AFTER `A.walk(...)` (walk overwrites arms); arm is
  (55,-20); reads best from front / front 3/4 (weak from pure side).
- SWING: `pose = PT.swing_pose(pose, phase, side='r', two_hands=True, gold=False)`; phase 0 ready, 0.4 wind-up
  overhead, 0.5 IMPACT (tip lands on top of a chest placed 3.85 units AHEAD of the feet), 0.62 rebound, 1.0 ready
  (loops). `PT.swing_tip(style, pose)` = world tip (spark position). Drive phase so 0.5 lands on the clink cue.
- CHEST MOUNTAIN: `PT.chest_pile(seed=3, center=c, radius=7.0, n=120, height=6.0)` (~1025 items, cached, fresh list)
  and `PT.pile_top(same args)` -> {'milo': (pos, yaw), 'kevin': (pos, yaw), 'loot': [8 points], 'summit'}; with
  center (0,0,0): Milo feet (0.9,3.44,0.9) buried to the waist, Kevin (-2.1,5.28,1.9) on a level chest lid.
  Keep cameras frontal (from +Z) and mid-height; low 3/4 views show Kevin's seat badly.
- Kevin's bandana: `items += PT.kevin_bandana(kevin_pose, t)` (same pose dict as turtle_items).
- Milo's haul: `PT.prop('crown_stack', m=PT.crown_stack_m('milo', pose), n=3, wobble=t)` (n=4 adds 2.4 units of
  height: use n=3 in the cover frame), `PT.cape_items('milo', pose, t)`, golden pickaxe via
  `PT.carry_pose(pose, side='l', gold=True)` leaves the right hand free for the phone.
- `PT.leave_beam(pos, t)`: blue teleport column; fully covers the body at t 0.10-0.15, so hide the avatar from
  t >= 0.15; beam fades by 0.7. `PT.token_pop(pos, t, cam=cam)`: gold column + rings + sparkles; pass the cam so
  the column sits behind the token. Very bright at t 0.1-0.2 (good for the impact frames).
- Sheets: tests/loot/sheet_*.png, final_token.png, final_holo.png, final_pile.png, final_pop_015.png, final_pop_060.png.

## Director look-dev lessons (tests/director/lookdev.py, lookdev.png) — read before staging
- S02 miners row: a carried pickaxe arm (55,-20) is a big block toward the lens: from closer than ~12 units it
  covers the neighbour. Stage the four in a shallow V, camera 14+ units away, fov 40-46, and check that all four
  helmets + faces are inside x 60-950 with Milo's face below y 715.
- S05 chest mountain: put it on MILO'S FRONT LAWN: `world.PILE_C` (centre) with radius 6 (lawn x -10..10,
  z -12..0.5; his sky-blue house behind), camera on the street side looking toward -Z. The pile top is ~6 high,
  so Milo's face lands high: aim the camera so his face is at y >= 760 and put the `counter` card LOW (centre
  y ~1390), where it covers only the base of the pile. In the look-dev frame his face sits in the caption band
  and the pile hits a far house: both are WRONG on purpose-built test coordinates; fix them in your staging.
- S10 cover frame: with CAMS['int_medium'] the crown stack reaches into the caption band and a card at y 1400
  covers Kevin on the floor. See DIRECTION S10 b3 for the layout targets (Kevin raised on the pedestal/counter,
  card low).
- The pale hologram token is weak against blue sky: use the GOLD token (glow 0.8, rays 0.6-1.0) for the S01 advert.
- Gold `emit` props bloom strongly under look('day'): fine, that is the style.

## Storm wall, twilight, tower (set_storm.py as ST) — APPROVED
```python
ST.storm_items(t, cam=None)      # the purple wall at x ~ 34 (116-120 items); add it to EVERY shot that looks east
ST.wall_x(z), ST.inside(p)       # ground line x 33.2..35.0; True if a point is inside the storm
world.look('storm', center=..)   # daytime inside the storm (S01);  world.look('twilight', center=..)  S07-S09
ST.tower_items(k, t)             # k 0 standing .. 1 rubble (>1 fades dust); break at ST.K_BREAK = 0.22;
ST.chest_rain(k, t, n=24, seed=5, detail='kit'|'cheap')   # 'kit' 1108 items, 'cheap' 196
ST.tower_time(k), ST.TOWER_SECONDS = 1.5                   # the collapse is designed to play over ~1.5 s
```
Landmarks `ST.STORM[name]`, yaws `ST.STORM['yaw'][name]` (yaw 90 faces +X):
- S01: guy (39.5,0,6.4) yaw 15 · guy_chest (40.0,0,8.25) yaw 38 · jumped (36.4,0,0.6) · jumped_spots x3
  [(35.6,0,-0.4),(37.4,0,0.2),(35.9,0,1.9)] yaws [20,60,0]. CAMS hook_guy (49.0,4.2,19.4)->(39.4,4.6,5.4) fov 40,
  hook_wide (48.6,4.2,18.8)->(37.6,3.8,2.8) fov 44. `look('storm', center=STORM['guy'])`.
  NOTE the swing recipe wants the chest 3.85 ahead of the feet along the avatar's yaw: place guy/chest to match
  (keep them near these landmarks) rather than trusting guy_chest blindly.
- S07: edge_street (26.8,0,3.0) yaw -96 (Milo) · edge_squad [(28.6,0,6.7),(27.3,0,8.9),(28.8,0,11.0)] yaws
  [-84,-96,-108] · edge_helmets (where the helmets land). CAMS edge_medium (0,4.4,7.2)->(28,4.6,6.6) fov 44: all
  four in a row across the street, wall behind. `look('twilight')`.
- S08/S09: alley (rusty chest origin) (32.99,0.08,13.15) yaw -131 · alley_trash (33.84,0.08,13.95) · alley_milo
  (31.25,0,15.9) yaw -163 (alley_milo_reverse yaw -146) · alley_kevin_from (23.99,0.08,12.75) -> alley_kevin_hit
  (30.19,0.08,12.75) yaw 90 · alley_token (28.3,3.3,11.4).
  CAMS alley_low (16.1,1.2,-1.4)->(23.0,2.31,5.75) fov 42 (Kevin walks AWAY from this camera: his face does not
  read; Milo is large) · alley_pop (28.2,2.6,2.0)->(32.4,1.7,13.0) fov 42 (Kevin's face toward camera with
  head_yaw ~+50; Milo is cut off at the right edge: move him to z ~17.4 or out) · alley_reverse (23.5,3.9,4.2)->
  (31.25,4.0,15.9) fov 42 (Milo's face clear at ~(540,853), token in front of his chest).
  These are starting points: re-aim so Kevin's FACE reads in S08 (camera ahead of him, 3/4 front, low).
- S03 b2 neighbour's lawn: lawn (23.6,0,-4.6) yaw -70; CAMS lawn_backdrop (14.5,4.0,5.5)->(27,7.2,-8) fov 44
  (the wall looms behind the peach house). day look + storm_items.
- TOWER: pos (-72,0,-9), butter yellow, 12 storeys. street_spot (-42.3,0,9.1) + TOWER['street_yaw'] 48 = Vince.
  CAMS['tower'] (-36,2.0,15.5)->(-62,16.5,-4.2) fov 66: Vince lower right, tower upper left. chest_center
  (-48,0,8.6). Drive k from the crash cue: `k = (g - CUE['s03_crash']) / ST.TOWER_SECONDS + ST.K_BREAK` style
  (lean before the cue, break ON the cue); read the docstring. look('day', center=street_spot, radius=40).
- Very close to the wall (inside, < 6 units) it reads flat pink: keep some distance or keep set pieces in between.
- Sheets: tests/storm/sheet.png, big_hook.png, big_hook_wide.png, big_edge.png, big_alley.png, big_alley_pop.png,
  big_alley_reverse.png, big_lawn.png, big_tower_k0.6.png, big_map.png.
