# API: set_grocery.py - SUPERMARKET (S01-S04 b1) + PARKING LOT (S04 b2-b5)

Low-poly, flat-shaded, faceted (set_launch kit, goods merged per colour with set_gas.Bucket), bright toy palette,
generic signage only (GROCERY, aisle numbers 1-4, MILK / YOGURT / DAIRY, PRODUCE, BANANAS!). Sheet:
`tests/grocery/views.png` (magenta ticks = caption band). Re-render: `python3 tests/grocery/lookdev.py [--full]
[--bare] [name ...]` (holds stand-in pose recipes; `--full --bare` prints set-only timings + a set_street reference).
Units: Y up, avatar 5.3 tall, yaw 0 faces +Z. Interior and lot are ONE world (the doors connect them).

| function | notes |
|---|---|
| `grocery_items(t=0, doors=0.0, t_crash=None, cam=None, outside=True, ceiling=True)` | store interior (~1500 items uncull'd). ALWAYS pass `cam=` = the frame's cam: frustum-culled to 100-560 items. `doors` 0..1 slide open. `t_crash` = ABSOLUTE time of the yogurt-fridge impact: from then the hit door (x 2..4) loses its glass and `yogurt_burst(t - t_crash)` is added. `outside` adds the lot (seen through the glass). |
| `parking_items(t=0, doors=0.0, cam=None, inside=True)` | exterior: facade + big GROCERY sign, canopy, sliding doors, sidewalk + red curb, bollards, painted stalls, 15 parked toy cars, CARTS corral, lamps, trees, backdrop. `inside` = store shell + its front half seen through the glass. |
| `doors_k(t, t_open=None, t_close=None, dur=0.45)` | 0..1 for the automatic doors (2 glass leaves slide apart behind fixed sidelites; sensor light red->green). |
| `yogurt_burst(tau, origin=GROCERY['impact'])` | 46 yogurt cups explode toward +Z (into the store), bounce + rest on the floor, splats grow on the glass + floor, 22 glass shards, flash. tau = s since impact. (Included automatically by `t_crash`.) |
| `car_items(pos, yaw=0, color, kind='sedan'/'suv', M=None)` | toy faceted car, front = local +Z. sedan 11 x 5 x 4.2; suv 12.4 x 5.6 x 5.6, dark glass, door seams/handles. Black SUV for S04 b5: `car_items(p, PARKING['suv_yaw'], (22,22,26), kind='suv')`. Geometry cached: cheap to move per frame (or pass `M`). |
| `aisle_cam(z, x=None)` | cam ahead of a walker at z in aisle 3 walking -Z (yaw 180), looking back at him (S02 b1). |
| `missile_cam(k)` | high side track along the cop -> fridge line, k 0..1 (S03 b3). `CAMS['missile']` = k 0.5. |
| `grocery_look(center, radius=11)` / `parking_look(center, radius=40)` | bright cool-white interior (high ambient, bloom on the light strips) / sunny day with haze. Put `center` at the subject's feet: the shadow box is small on purpose (perf). |
| `cull(items, cam)` | frustum cull for any extra item list. |

Layout (interior x -22..22, z -32 (back) .. 14 (front), ceiling 11, glossy white/ice-blue tile floor with light
reflections). Back wall: DAIRY fridge wall x -20..8, glass plane z -29.6 (14 doors, 2 wide): MILK x -20..-4 (jugs +
cartons), YOGURT x -4..8 (cups); PRODUCE greens rack x 8..22. Gondolas (top 7.2, 6 shelves of colourful facings)
at x -16 / -9 / -2, z -21..-2; left wall shelving. Aisles: 1 x -19, 2 x -12.5, **3 x -5.5 (main aisle)**, 4 x 2.4
(signs hang at y 8.7). BANANA stand (4 wooden tiers) x 5..11, z -27.6..-22.4; produce bins x 13..22, z -27..-7.
Front: 3 checkout lanes x -18/-12/-6 (z 2.5..8.5), energy-drink can display (-1, 9.5) (neon green, no brand),
carts + red baskets by the doors. Entrance doors x 6..12 at z 14 (inner GROCERY sign above them).
Outside: sidewalk z 14.5..20.5 (top y 0.35), red fire-lane curb at the doors, drive lane z 21..33 (crosswalk at
x 4.5..13.5), stall rows z 33..45 and 58..70, corral at (-3.5, 0, 39).

Landmarks `GROCERY`: `milo_entry` (9,0,9) yaw 180 (just inside the doors, facing in); `aisle` (-5.5) +
`aisle_mid` (-5.5,0,-11.5) + `aisle_walk` (start, end) yaw 180; `milo_dairy` (-5,0,-22.2) yaw 200 (aisle end, faces
the biker); `biker_spot` (-8,0,-27) yaw 20 (MILK doors behind, `milk_door`); `cop_spot` (3.5,0,-22.2) yaw -110
(faces Milo; spear direction yaw 180 = -Z); `banana_guy_spot` (3.5,0,-26.4) yaw 90 (faces the bananas, yogurt glass
3.2 behind him); `bananas`; `yogurt_fridge`; `impact` (3.5,3.4,-29.6); `missile` = (cop, fridge) line at body
height y 2.4, **7.4 units, clear**; `doors`; `checkout`; `riot_area` (open floor box for flailing shoppers).
`PARKING`: `milo_exit` (9,0.35,18.6) yaw 0 (sidewalk, faces the lot); `exit_path` (inside -> sidewalk);
`suv_stop` (8,0,25.6) + `suv_yaw` 90 (drives +X; its RIGHT/door side faces Milo); `suv_path` (start, stop);
`suv_door` (8,3.2,22.8); `sidewalk_y`, `curb_z`, `corral`.

CAMS (one per DIRECTION beat): S01 b1 `entrance` (Milo + closed doors + GROCERY sign + lot) | S01 b2
`entrance_face` | S02 b1 `aisle_walk` (= aisle_cam(-7)), `aisle_wide` (aisle 3 down to the dairy wall) | S02 b2
`two_shot` (over Milo's shoulder to the biker at MILK) | S02 b3-b4 `biker_close` (head ~(-8, 6.4, -27): use a
1.35x biker) | S03 b1 `milo_face` | S03 b2 `cop_medium` (yogurt + bananas behind) | S03 b3 `missile`,
`yogurt_impact` | S04 b1 `riot_wide` (dairy, aisles, bananas, produce) | S04 b2 `door_inside`, `door_exit` (from
the lot: GROCERY sign + doors) | S04 b3 `tape_close` | S04 b4 `parking_low` (low hero angle, sign above him) |
S04 b5 `suv_two` (SUV + Milo on the sidewalk), `parking_wide`.

```python
import set_grocery as S
cam = S.CAMS['entrance']
fr = {'cam': cam, 'items': S.grocery_items(t, cam=cam) + milo, **S.grocery_look(S.GROCERY['milo_entry'])}
# missile: cam = S.missile_cam(k); items = S.grocery_items(t, cam=cam, t_crash=T_YOGURT) + cop + banana_guy
# exit: d = S.doors_k(t, t_open=T0 - 0.3); S.parking_items(t, doors=d, cam=S.CAMS['door_exit']) + milo
# SUV skid: p = lerp(*S.PARKING['suv_path'], ease(k)); S.car_items(p, 90 + skid_yaw, (22,22,26), kind='suv')
```

## Perf / gotchas
- 1080x1920, set only, min of 3 (4 shared cores): 0.16-0.32 s wall for every cam (set_street reference frame
  measured 0.21 s in the same run). First frame of a process ~0.7 s (static build + texture upload).
- Cost is FRAGMENTS (shelf goods + shadow lookups), not item count: keep `grocery_look(center=feet, radius~11)`.
- Static lists are cached and shared: never mutate returned items (copy with `dict(it)`).
- The glass is alpha 0.14-0.24; characters behind the fridge glass/doors are fine. Keep cams inside the store
  away from gondola volumes (x +-1.3 of -16/-9/-2, z -21.6..-1.4).
- The SUV and suited arms are not part of the set (car_items gives a usable black SUV body; no opening door).
- Stand-ins in the sheet: milo, p3 (biker), cop, p5 (banana guy) at plain scale; the film looks come from toon.
