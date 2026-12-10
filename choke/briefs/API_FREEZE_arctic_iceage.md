# API: set_arctic.py (S05/S06) + set_ice_age.py (S08/S09)

Low-poly, FLAT-SHADED faceted sets built on set_launch's mesh kit (merged per colour, cached, instanced). Every
icicle / ice shard / glacier spike / frost-breath shard / sun ray is the ONE spike mesh `set_arctic.spike_geo()`.
Sheets: `tests/arctic/views.png`, `tests/iceage/views.png` (magenta = y 200 / 1080 / 1105 / 1330).
Re-render: `python3 tests/arctic/lookdev.py [name ...]`, `python3 tests/iceage/lookdev.py [name ...]` (working recipes
for every cam; they fall back to the committed toon.py if the live one is mid-edit). Bears / mammoths / parka crew
in the sheets are crude stand-ins (props_fz / toon own the real ones).

## set_arctic.py  (sea level y 0; raft at the origin)
| function | notes |
|---|---|
| `arctic_items(t, glacier=0..1, melt=0..1, sea=True, sky=True, raft=True)` | animated faceted dark-blue sea + far icebergs + raft + glacier. glacier grows from in front of the raft out along -Z (Voronoi ice plates pop up behind the frontier, spiky rim shards, tall jagged spike ridge at the far end). melt shrinks it toward `ARCTIC['floe']`, plates crack apart, slush puddle; melt=1 = one small blue floe in a slush puddle. Cached per 1/40. 45-170 items. |
| `breath_items(t, k=1, origin=ARCTIC['mouth'], target=None)` | spiky frost breath stream (shards + small fx_ss puffs) toward the frontier. |
| `sun_items(pos=ARCTIC['sun'], r=0.9, t, beams_to=ARCTIC['floe'], facing=(0,1,0))` | yellow faceted sun ball + ring of orange spike rays (facing the overhead cam) + glow + faint additive beams down to the floe. |
| `sea_items(center, t, palette, amp, reach, key)` | the faceted sea (also used for the Pacific). 24 cached wave states / 3 s. |
| `spike_geo()`, `spike(base, tip, r, color)`, `spike_m(base, tip, r)` | THE spike mesh (base radius ~1, apex at local y 1). |
| `bear_stand_in(pos, yaw)` | lookdev placeholder only. |
| `arctic_look(center, radius)` / `heat_look(center, radius)` | cold bright day (key light travels +Z so Milo facing -Z is front-lit) / "July": warm sky, warm light. |

Landmarks `ARCTIC`: `raft` (Milo's feet, top y 0.42), `milo_yaw` 180 (faces -Z toward the glacier), `mouth`,
`glacier_origin`, `bears` [(pos, yaw)] x3 (pos = flat plate top at glacier=1), `floe` (top y 0.62),
`floe_bear` (pos, yaw) for melt=1, `sun` (overhead cam corner), `sun_close` (overhead_close corner).
CAMS: `raft_wide` (Milo 3/4 on the raft, head ~430 / feet ~1100; the glacier tongue grows into the right/back),
`glacier_wide` (high, over Milo's shoulder: slab + 3 bears y ~500-1000, ridge at the top; Milo+raft sit BELOW the
captions ~y 1550), `overhead` (straight down, screen-up = -Z; whole melting slab, sun upper-left),
`overhead_close` (low: last floe + annoyed bear ~y 800-1000), `milo_close` (face y ~330-650).
```python
import toon, set_arctic as A
items = A.arctic_items(t, glacier=g) + toon.avatar_items('milo', {'pos': A.ARCTIC['raft'], 'yaw': 180, ...})
items += A.breath_items(t, 1.0)                     # while g is growing
for p, yaw in A.ARCTIC['bears']: items += props_fz.<bear>(p, yaw)
fr = {**A.arctic_look(), 'cam': A.CAMS['glacier_wide'], 'items': items}
# S06 melt: A.arctic_items(t, 1, melt=m) + A.sun_items(t=t) + bear at ARCTIC['floe_bear'];  look heat_look(center=ARCTIC['floe'])
#           close: cam overhead_close + A.sun_items(A.ARCTIC['sun_close'], r=0.45, t=t)
```

## set_ice_age.py
| function | notes |
|---|---|
| `pacific_items(t, steam=0..1, heli=True)` | heatwave Pacific at (3000,0,0): lighter faceted sea, rising steam wisps + low haze, far islands; heli hovering at `PACIFIC['heli']` (yaw 24) with hoist cable to `PACIFIC['hook']` and a hanging steel crew PLATFORM (yellow rails, 4 cables to the skids). ~240 items. |
| `helicopter_items(pos, rot, t, scale=1, door=1, m=None)` | red/white faceted chopper: glass canopy, open door + hoist boom on local +X, skids, tail; main/tail rotors spin with t (+ blur discs), blinking beacon. Origin = cabin floor centre, +Z nose. |
| `heli_cable(a, b, sag=0, r)` | cable between two points. |
| `steam_items(t, steam, ...)` | the wisps alone. |
| `earth_freeze(t, k, spin=True)` | Earth (0,12000,0) r 24: flash at the Pacific (k<0.25), CYAN shockwave ring (glow band + white core) sweeping over the globe, white ice + glowing cyan fresh-ice band behind it (front face covered by k~0.6), k 0.78-1 a smooth glossy white sphere fades in = CUE BALL with specular spot. Cached per 1/48. ~75 items. |
| `frozen_city_items(t, snow_n=220, throne=True)` | snowy street (x -140..40): faceted buildings (snow caps, icicles on roofs/sills/awnings, frosted windows), far towers, 6 iced cars on the sidewalks (car inside a translucent faceted ice shell + spikes), frozen hydrant, icy streetlights, drifts, ICE THRONE, falling snow. ~390 items. |
| `ice_throne_items(pos, rot=(90,0,0))`, `throne_seat(pos, rot)` | crystal-cluster throne with spike crown; seat -> (xyz, yaw) for `toon.sit(..., seat_y=seat[1])`. |
| `car_iced_items(pos, yaw, color, seed)`, `hydrant_items(pos, yaw)`, `snow(t, center, radius, height, n)` | standalone pieces. |
| `pacific_look()`, `earth_look()` (= set_space.space_look()), `iceage_look()` | hazy hot / space / cold overcast blue. |

Landmarks: `PACIFIC` `hook` (cable end = Milo's raised mitts), `milo` (feet pos, yaw; use `ground: False`, arms
~(176, +-8) up), `face` (his head centre), `crew` [(pos, yaw)] x2 on the platform facing his face (toon.reach to
`face` works, see lookdev `dangle()`), `platform`, `platform_y`, `pulley`. `EARTH_FZ` center/r/pacific/pacific_n.
`ICEAGE` `throne`, `throne_yaw` 90 (faces +X = camera), `seat`, `seat_y` 2.27, `face`, `mammoths` [(start, end)]
x2 (lanes z +4.5 / -4.5 walking toward +X; ends stop short of the throne), `hydrant`, `cars`.
CAMS: `heli_wide` (heli y ~250-600, Milo+crew ~900-1080, steaming sea below), `heli_crew` (Milo's face ~y 640,
crew hands at his face, skids top), `earth` (globe y ~300-1080), `street_wide` (throne centre, Milo face ~830,
mammoth lanes left/right of it, cars, buildings), `throne_medium` (3/4, face y ~330-650, crystals + street behind).
```python
import toon, set_ice_age as I
items = I.pacific_items(t, steam=1) + toon.avatar_items('milo', {'pos': I.PACIFIC['milo'][0], 'yaw': I.PACIFIC['milo'][1],
        'ground': False, 'arm_l': (176, -8), 'arm_r': (176, 8)})
for p, yaw in I.PACIFIC['crew']: items += toon.avatar_items(PARKA, toon.reach({'pos': p, 'yaw': yaw}, 'r', I.PACIFIC['face'], PARKA))
fr = {**I.pacific_look(), 'cam': I.CAMS['heli_crew'], 'items': items}
fr = {**I.earth_look(), 'cam': I.CAMS['earth'], 'items': I.earth_freeze(t, k)}     # ease k; shake the cam yourself
seat, yaw = I.throne_seat()
items = I.frozen_city_items(t) + toon.avatar_items('milo', toon.sit({'pos': seat, 'yaw': yaw, 'face': 'deadpan'}, seat_y=seat[1]))
fr = {**I.iceage_look(), 'cam': I.CAMS['throne_medium'], 'items': items}
```

## Perf / caveats
- Arctic 45-170 items, 0.1-0.35 s; Pacific ~245 items 0.2-0.4 s; Earth ~75 items 0.15 s; city ~390 items 0.45 s
  (first frame ~1.5 s while the merged meshes upload).
- glacier_wide keeps the bears in frame; Milo + raft land below the caption band (foreground). Use raft_wide for him.
- raft_wide at glacier > 0.4: the ice tongue fills the lower right foreground.
- Plates are a Voronoi tiling with hairline cracks (sea shows through): reads as a cracked slab, a bit "tiled".
- The cue-ball sphere uses the engine's smooth 'sphere' (20 slices): faint polygonal silhouette at full res.
- Milo's raised mitts sit near but not exactly on the hook: use toon.reach to the hook if it matters.
- Steam is subtle (alpha wisps + additive haze); bump `steam` >1 for more.
