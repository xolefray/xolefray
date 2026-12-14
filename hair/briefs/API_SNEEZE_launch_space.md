# API: set_launch.py + set_space.py (S05, S06, S08, S09)

Low-poly, flat-shaded faceted sets (engine 'mesh' items: chamfered boxes, n-gon frusta, convex hulls, icospheres
grouped by colour). Static geometry is cached; functions return fresh lists. Sheets: `tests/launch/views.png`,
`tests/space/views.png` (magenta lines = y 250 / 1080 / 1105 / 1330). Re-render: `python3 tests/launch/lookdev.py
[cam ...]`, `python3 tests/space/lookdev.py [name ...]`. Lookdev scripts are working recipes for every shot.

## set_launch.py

| function | notes |
|---|---|
| `launchpad_items(t, lights=0)` | pad, orange cradle bed (top y 2.5), gantry tower, umbilicals, flood lights, hills. ~290 items. No cast. |
| `stadium_items(t, lights=1)` | bowl with crowd, 6 floodlight masts, launch platform, big bed, probe launch arm. ~500 items. No cast. |
| `satellite_items(pos, rot, t, scale=1, m=None)` | gold-foil box, 2x2 solar wings (span 4.6), dish, blinking whip antenna. Origin = base plate, +Y = dish. |
| `sat_on_face(style, pose, scale=0.52)` -> 4x4 | forehead placement. `head_strap(style, pose)` = the yellow band around the head. |
| `sat_launch(tt)` -> 4x4 | satellite tt s after the sneeze: shoots up, accelerating and spinning (~12 units at 0.5 s, ~35 at 0.9 s). |
| `feather_items(pos, rot, wiggle_t, length=3.2, width=1)` / `feather_to(grip, tip, wiggle_t, roll=0, min_len=2.8)` | giant faceted white feather; the tip lands on `tip`. wiggle_t drives the tickle bend (17 cached shapes). |
| `blueprint_items(pos, rot, size=(2.6,1.8))`, `blueprint_hold(style, pose)` -> (pos, rot) | bowed blue sheet: tiny solar system, "YOU", big red arrow past the dashed edge. Hold with `BLUEPRINT_POSE`: the sheet hangs from both hands with the face above it. |
| `probe_items(pos, rot, t, scale=1, m=None)` | sleek faceted probe (white body, gold band, red fins, dish, antenna boom). Origin = engine bell, +Y = nose, ~3.4 long. |
| `clamp_items(pos, rot, open=0..1, valve_angle=deg, scale, m=None, nose=True)` | giant red locking vise-grip on the nose + big red valve wheel (yellow knobs) on a screw. `nose=True` adds a small faceted nose (the toon head has none). open swings the jaws apart. |
| `clamp_on_nose(style, pose, scale=None, side=1)` -> 4x4 | clamp placement on any toon head (side -1 = wheel on the other side). |
| `head_point(style, pose, x, y, dz)` | world point on the face (head-local units: eyes y 0.045, mouth -0.205). |
| `launch_look(center, radius)`, `stadium_look(center, radius)` | bright day / floodlit dusk (stars 0.35). |

Landmarks
- `LAUNCH`: `milo_bed` (Milo `pos`, yaw 90, head toward -X), `head`, `nose`, `tickle` (feather tip target),
  `sat_m` (4x4), `sat_on_face`, `tech`, `feather_grip`, `tech_bp` (+`yaw`), `tower`, `tower_top`, `sky_up`.
- Poses: `MILO_BED_POSE` (lie_back), `TECH_POSE` (style `TECH_STYLE` = 'tech'), `BLUEPRINT_POSE`.
- `STADIUM`: `center` (1000,0,0), `milo`, `head`, `nose` (blast origin), `blast_dir` (0,1,0), `clamp_m`, `wheel`
  (axis world +Z), `probe_m`, `probe_base`, `workers` [(pos, yaw)] x3, `run_to` [3 points], `head_scale` 2.6.
- Poses/styles: `MILO_BIG` (milo with head_scale 2.6), `MILO_STADIUM_POSE` (lying, body on the mattress, head in
  a cradle), `WORKER_POSE` (hands forward on the rim), `WORKER_STYLES` = worker1..3 (falls back to hazmat).

CAMS: `pad_wide`, `pad_face` (top-down from the feet: face upright about 250 px, satellite above, feather from
the lower right), `pad_launch` (straight down: the satellite blasts toward the lens, tt 0..0.5), `pad_sky` (low,
looking up past the tower, tt 0.6..1.1), `stadium_wide` (bowl + platform, big head + clamp visible),
`stadium_valve` (top-down, `roll -90`: wheel + workers on the left, face upright on the right),
`stadium_low` (up past the probe in its cradle to the dusk sky and stands).

Recipes
```python
import toon, set_launch as L, fx_ss
# S05 tickle
items = L.launchpad_items(t) + toon.avatar_items('milo', dict(L.MILO_BED_POSE, face='eyes_shut'))
items += L.head_strap('milo', L.MILO_BED_POSE) + L.satellite_items(m=L.LAUNCH['sat_m'], t=t)
items += toon.avatar_items(L.TECH_STYLE, L.TECH_POSE)
items += L.feather_to(L.LAUNCH['feather_grip'], L.LAUNCH['tickle'], wiggle_t=t, roll=-50)
fr = {**L.launch_look(radius=12), 'cam': L.CAMS['pad_face'], 'items': items}
# S05 launch: satellite_items(m=L.sat_launch(tt)) + fx_ss.puff(L.LAUNCH['nose'], tt, size=1.6); cam pad_launch
# S06 blueprint
p = dict(L.BLUEPRINT_POSE, pos=L.LAUNCH['tech_bp'], yaw=L.LAUNCH['yaw']['tech_bp'])
items += toon.avatar_items(L.TECH_STYLE, p) + L.blueprint_items(*L.blueprint_hold(L.TECH_STYLE, p))
# S08 stadium
items = L.stadium_items(t) + toon.avatar_items(L.MILO_BIG, L.MILO_STADIUM_POSE)
items += L.clamp_items(m=L.STADIUM['clamp_m'], open=k, valve_angle=360 * t)
items += L.probe_items(m=L.STADIUM['probe_m'], t=t)
for (p, yaw), st in zip(L.STADIUM['workers'], L.WORKER_STYLES):
    items += toon.avatar_items(st, dict(L.WORKER_POSE, pos=p, yaw=yaw))
fr = {**L.stadium_look(), 'cam': L.CAMS['stadium_valve'], 'items': items}
# BOOM: fx_ss.shockwave(L.STADIUM['nose'], tt, radius=20) + a probe moving up blast_dir
```

## set_space.py

`space_scene(t, scene, **state)`:
- `'mars'`: `bonk_t=1.0`, `sat_scale=3`. The satellite flies in from the lower right and BONKs Mars at `MARS['hit']`
  at bonk_t (white flash, sparkle stars, dusty puffs via fx_ss.puff, Mars wobble), then tumbles away up-right.
- `'galaxy'`: `probe=0..1` (start in an outer arm, flies out in profile to the lower right; leaves the frame at
  about 0.9), `spin` deg. Speed streaks + engine glow.
- `'earth'`: `recoil=0..1` (up-left and away by 84 units), `blast_t` (s since the blast: flash, ring and puffs on
  the far side), `ice=0..1`, `moon=True`, `orbit=True` (dashed orbit line), `sun=False`.

Parts: `mars_items(pos, r, rot)`, `earth_items(pos, rot, ice, r, clouds)` (ice freezes from the poles down, adds
ice shards; 1 = fully white; cached per 0.05), `galaxy_items(center, t, spin)`, `moon_items`, `sun_items(pos, r)`,
`stars_items(center, radius, n, seed)`, `sat_bonk(t, bonk_t)` -> (4x4, hit), `probe_path(k)` -> (pos, 4x4),
`earth_recoil_pos(k)`.
Landmarks: `MARS` (center (0,3000,0), r 24, hit, hit_n), `GALAXY` (center (0,6000,0), r 170, probe_start/end),
`SPACE_EARTH` (center (0,9000,0), r 24, recoil_dir, recoil_dist, blast_point, moon).
CAMS: `mars`, `galaxy`, `earth_recoil`, `earth_ice`. Look: `SPACE_LOOK` / `space_look(stars)` (fx_ss space sky
colours, key light from the upper left so facets read).
```python
import set_space as S
fr = {**S.SPACE_LOOK, 'cam': S.CAMS['earth_recoil'], 'items': S.space_scene(t, 'earth', recoil=ease(k), blast_t=t - t0)}
```

## Caveats
- Ease `recoil` / `probe` yourself (smoothstep or ease-out). Earth reaches y about 250 px at recoil=1; do not go
  past 1.1.
- `pad_face` / `stadium_valve` are top-down: screen-up = toward the top of his head. The probe is out of frame in
  `stadium_valve`; use `stadium_low` / `stadium_wide` for it.
- The stadium worker positions assume the default clamp (wheel on +Z). Swap `WORKER_STYLES` when final styles land.
- The blast puffs in the `earth` scene drift into the caption band for about 1 s (fine for FX).
- set_space imports fx_ss lazily for puffs; without it the puffs are skipped.
