# API: set_court.py (S06) + set_tower.py (S07-S08) + set_montage.py (S05)

Low-poly, flat-shaded faceted sets. Static geometry is merged into one mesh item per colour (`set_court.Kit`,
cached on first call), so every set is 7-170 items and renders in 0.12-0.25 s at 1080x1920 (first call ~1-2 s for
textures/merges). No real logos/seals/brands: flags are generic (teal+gold star, maroon/white+chevron), the profile
app is a generic blue "networking" UI with an invented two-node mark, the evidence bottle is a plain green bottle.
Sheets: `tests/court/views.png`, `tests/tower/views.png`, `tests/montage/views.png` (magenta ticks = caption band).
Re-render: `python3 tests/<set>/lookdev.py [--full] [name ...]` (540x960 by default; working recipes inside).
Stand-ins in the sheets: toon `milo` (scale 0.55 milo ~ the walking leg's height), `p3` as the judge.

## set_court.py - courtroom (warm honey wood, cream walls, teal runner, bright windows + sun shafts)
| function | notes |
|---|---|
| `court_items(t=0, gavel_t_slam=None, easel=True)` | whole room (~170 items) + animated gavel + evidence easel + dust motes. |
| `gavel_items(t, t_slam=None)` | gavel + round sound block. Before t_slam: raised ~62 deg, anticipation lift in the last 0.3 s, SNAP down at t_slam, 12 deg rebound, settled by +0.16 s; flash + ring + wood chips for 0.22 s. None = lying on the block. |
| `gavel_grip(t, t_slam=None)` | world grip point: `pose = toon.reach(pose, 'r', S.gavel_grip(t, ts), 'p3')` (the judge's 'r' hand is +x). |
| `easel_items()` | evidence easel alone ("EXHIBIT A", green bottle with Zz label, big red X); board centre `COURT['easel_board']`. |
| `court_look(center=None, radius=22)` | warm daylight interior. |

Landmarks `COURT`: `judge` (0,0,-10) yaw 0 + `judge_seat_y` 5.02 (use `toon.sit(pose, seat_y=...)`), `block`,
`podium` (0,0,-1.4) (short lectern, top 2.3, faces the bench), `podium_leg` (-1.25,0,-1.2) yaw 180 = where the LEG
stands (beside the podium, facing the bench and the podium cam), `easel` (-3.3,0,1.2) yaw 150 / `easel_board` (point the
toe here), `defendant` (5.6,0,3.2) yaw 180 + `defendant_seat_y` 1.75, `cuffs` (wrists on the table), `witness` +
`witness_seat_y`, `bailiff` (-3,0,-6.2) yaw 160, `gallery_seats` (24 spots, yaw 180, seat_y 1.62), `door`,
`entry_path` (doors -> aisle -> podium_leg) for the drag-in.
CAMS: `wide` (from the gallery back: bench, flags, judge, podium, easel back), `podium` (in front of the podium:
leg big at frame centre-left, knee ~y 900 at full leg height, easel board top-right behind it), `bench_low`
(low-angle on the judge, gavel + block at frame right y ~450-650), `defendant` (Milo seated, face ~420 px), `door`.

```python
import set_court as S, toon
items = S.court_items(t, gavel_t_slam=ts)
jp = toon.reach(toon.sit({'pos': S.COURT['judge'], 'yaw': 0, 'face': 'angry'}, seat_y=S.COURT['judge_seat_y']),
                'r', S.gavel_grip(t, ts), 'judge_style')
fr = {'cam': S.CAMS['bench_low'], 'items': items + toon.avatar_items('judge_style', jp),
      **S.court_look(center=S.COURT['block'], radius=10)}
```

## set_tower.py - high-rise (exterior at origin; interior + hallway at z offset APZ = 500)
| function | notes |
|---|---|
| `tower_items(t=0)` | glass tower (4 setback tiers, crown, spire with blinking red light), 3 skyline rows of lit-window blocks, moon, ONE warm lit window `TOWER['lit_window']` (-0.8, 62, 5.25). |
| `tower_push(k)` | cam lerp `ext_far` (whole tower, window small at y ~560) -> `ext_near` (window big, y ~520). Ease k yourself. |
| `tower_look()` | deep-blue night, stars, fog, bloom. |
| `apartment_items(t=0, desk=1.0, clock=(4,0), hall=True)` | white apartment: window wall onto a night city, white wall with the CLOCK, teal/yellow rug, sofa, lamp, plant, art; hallway attached on the left (doorway x -12.2). |
| `desk_items(k)` | brass standing desk + glowing laptop + mug, springy pop (k 0..1; <=0 -> []; sparkles while k < 0.6). Already inside apartment_items via `desk=`. "buys a standing desk": `desk=clamp((t - t_pop)/0.35)`. |
| `clock_items(h=4, m=0)` | big readable wall clock with "A.M." (in apartment_items). |
| `apartment_look(center=None, radius=16)` | bright interior, cool night ambient. |

Landmarks `TOWER`: `lit_window`, `apt_origin`, `clock` (6.6,6.5,APZ-10) r 1.7, `desk` (5.4,0,APZ-8.3) top 3.3,
`lunge` (2.4,0,APZ-5.2) yaw 90 (toward the desk), `rug` / `cry` (-3,0,APZ-1) yaw 90 (face-down:
`toon.plank({'pos': cry, 'yaw': 90}, pitch=90, center=(x, 0.45, z))`, head at `cry_head`), `door`,
`hall_path` [(-38,0,APZ-1) -> (-14,0,APZ-1)] walking +x.
CAMS: `ext_far`, `ext_near`, `int_wide` (desk + clock + window + rug), `lunge` (clock 4:00 top-right ~y 420, desk
behind the lunge spot), `rug` (floor-level side view of the head on the rug, head ~500 px at y ~700, city window
behind), `hall` (end-on: the walk comes toward the lens), `hall_side` = `hall_track(-26)`; `hall_track(x)` = 3/4
follow cam for a subject at hallway x.

## set_montage.py - four little places (MONT['phone'|'jog'|'tape'|'cal'] at z -1000/-2000/-3000/-4000)
| function | notes |
|---|---|
| `phone_items(t=1, photo='knee', photo_items=None, chip_t=0.55, glare=True)` | big phone over a yellow->coral backdrop; t = s since the profile pops: banner 0.0, photo 0.08, name "THE RIGHT LEG" 0.2, title 0.28, "500+ connections" chip at chip_t (sync fx_s05_pop; None = hidden), "Connect" 0.42, feed 0.5. Settled by ~0.9. Chrome (status bar/app bar/nav) always on. |
| photo slot | default = built knee-in-a-tie (bare faceted knee, tiny navy tie with gold stripes, white collar, two floating smug brows). `photo=None` = empty sky-blue circle; `photo_items` = your items in PHOTO SPACE (centre 0, radius 1 = circle, +Z toward camera, keep z in 0..0.8) -> placed + popped with the photo. `photo_frame()` = that 4x4. `MONT['photo']`, `MONT['photo_r']`. |
| `phone_flash(u)` | white shutter flash over the screen, u = s since the click (0..0.18). |
| `jog_items(t)` | park: faceted grass + hills, tan S-curve path along +X, edging stones, trees (clear gap behind x~0 so the sun reads), lamps, benches, pond, HUGE orange low-poly sun (centre `MONT['jog_sun']`), pink clouds, birds. |
| `jog_track(x)` | side follow cam for a runner at path x (sun behind/above). `CAMS['jog_side']` = jog_track(0), `jog_low` (low 3/4). `MONT['jog_path']` = (start, end) along +X, y 0, z = MONT['jog'][2] (path wiggles +-1.2 in z). |
| `tape_items(t)` | plain mint hallway; two red/white striped bollards (x +-1.9) with red-and-white "KEEP OUT" tape at y 2.25 and 0.62 + one diagonal strand (upper left), fluttering with t. LEFT LEG at `MONT['tape_leg']` (1.4 behind the tape), yaw 0. CAMS `tape` (close), `tape_wide`. |
| `calendar_items(t=1, rate=10)` | wall tear-off calendar: MONDAY 11 / TUESDAY 12 / WEDNESDAY 13 pages flip off toward the camera one per 1/rate s, then THURSDAY 14 (red, circled) lands with a pop + sparkles (settled ~0.6 s at rate 10). CAMS `cal` (day header y ~160-400, big number + circle y ~560-1080, board bottom dips into the caption band). |
| looks | `phone_look()`, `jog_look()` (sunrise; warm front key so faces stay lit), `tape_look()`, `cal_look()`. |

```python
import set_montage as M
fr = {'cam': M.CAMS['phone'], 'items': M.phone_items(t - t0, chip_t=t_pop - t0) + M.phone_flash(t - t_click),
      **M.phone_look()}
fr = {'cam': M.jog_track(x), 'items': M.jog_items(t) + leg + milo_dragged, **M.jog_look()}
```

## Caveats
- The phone layout is tuned for `CAMS['phone']` (pos z +20, fov 40): name y ~818, chip y ~1030, empty white
  caption band, "Connect" y ~1440. Other cams (phone_tilt) are fine but move things.
- Podium cam: the leg's kneecap sits ~y 900 only if the leg is ~2.6 tall and stands at `podium_leg`; Milo's dragged
  body should trail behind it (+z), not between leg and camera.
- `bench_low`: the judge's arm reaches the grip only from `toon.sit` at `COURT['judge']`; the bench front fills the
  lower half of the frame (caption band) by design.
- The evidence easel faces the podium cam, so the `wide` cam sees its back (legs + white board back).
- Rug cam: face-down Milo shows the side/back of his head; turn `head_yaw` toward the lens for the sob face.
- Kit merging: per-colour merged meshes are positioned at their bounding-box centre (shadow culling works); don't
  mutate cached items - copy dicts (as desk_items / phone_items do) if you transform them.
