# set_church.py — funeral church (S01-S04)

Sheet: `tests/church/views.png` (made by `python3 tests/church/lookdev.py [--half]`; per-cam PNGs in tests/church/).
Low-poly, flat-shaded: stone-block walls (alpha-cut quads), faceted pew ends / casket / pulpit / bier drape (meshes),
jittered-triangle stained glass (emissive), timber trusses, coloured additive light shafts + floor patches.

## Functions
- `church_items(t=0, broken=0, doors=0, casket=True, lid=0, door_t=None)` -> interior (cached) + altar window
  (`broken` 0..1) + back doors (`doors` open 0..1, `None` = skip) + casket on its bier + candle flicker (t). ~615 items.
- `church_mourners(t=0, cam=None, skip=None, styles=None, face='sad')` -> seated toon mourners in all
  `CHURCH['seats']` except Milo's. Pass `cam=` to cull off-frame seats. ~38 items each, 39 seats.
  `mourner_poses(...)` -> `[(style, pose)]` to tweak (head_yaw toward Milo etc.). `mourner_styles()` returns toon's
  `mourner1`-`mourner6` (picked up automatically; falls back to dark-dressed p1-p8 copies if they are absent).
- `milo_pose(extra=None)` -> Milo seated in the hero seat (toon.sit, yaw 180). `toon.avatar_items('milo', milo_pose({'face': 'eyes_shut'}))`.
- `casket_items(pos=CHURCH['casket'], rot=(0,0,0), lid=0, spray=True)` -> casket alone (pos = bottom centre, long
  axis local X 6.5, 2.5 wide, 2.1 tall). `lid` 0..1 opens it (empty satin lining + pillow). `casket_center(pos, rot)`.
- `stained_glass(broken=0)` -> altar window only. `broken` 0.35-0.45 = casket-sized jagged hole at
  `CHURCH['window_hole']`, 1.0 = only the rim left (mullions snap off too).
- `shards(t, origin=CHURCH['window_hole'], dir=(0,.25,-1), n=40, speed=14, seed=3, ground=None)` -> flying flat
  coloured glass triangles, t = s since the break, deterministic; `ground=y` makes them land flat.
- `doors_items(open=0, t_kick=None)` -> the double doors (leaves swing INTO the nave, 0..100 deg) + wood splinters
  when `t_kick` (s since kick) is given. `door_kick(t)` -> open value with a slam overshoot + bounce.
- `church_exterior_items(t=0, doors=0, van=True, t_kick=None)` -> outside (cached): facade, rose window, belfry +
  spire, steps, graves, sign "FUNERAL TODAY", road, conifer treeline, hills + doors + parked SWAT van (`van=False`
  to draw your own). ~550 items + van.
- `van_tumble(k)` -> `(pos, rot)` for `props_ss.prop('van', pos=pos, rot=rot)`: k 0..1 arcs from `EXT['van']` up
  (peak +26) over the treeline, 2 end-over-end turns, to `EXT['van_land']`.
- `church_look('in'|'out', glass=1, center=None, radius=22, strength=None)` -> look dict. 'in' = warm dim, key light
  streaming from the window (travels +Z, so seated mourners/Milo are front-lit); 'out' = world.look('day').

## Landmarks (world xyz; one building: interior and exterior share coordinates)
- Interior floor y 0; nave x +-13, altar wall z -32, door wall z +16; chancel top y 0.9 (z < -20).
- `CHURCH['seats']` [(pos, 180)] (pos = seat point under the hips, y = seat top 1.45); rows z -14,-10.9,-7.8,-4.7,-1.6;
  x +-3.1/4.95/6.8/8.65. `CHURCH['milo_seat']` = (3.1, 1.45, -7.8) (right bank, middle row, AISLE seat),
  `CHURCH['milo_index']`.
- `CHURCH['casket']` (0, 2.25, -24) casket bottom on the bier; `'stand'`, `'altar'` (0,0.9,-29.5), `'pulpit'`.
- `CHURCH['window_c']`, `CHURCH['window_hole']` (0, 12.3, -32.3) glass plane z -32.3.
- `CHURCH['doors']` (0,0,16.4), `'door_hinges'`, `'swat'` 4 spots inside the doors (face yaw 180), `'aisle'` points.
- `EXT['ground_y']` -1.0 (steps rise to the door sill y 0), `'van'` (1.5,-1,29.6) yaw 96 (nose toward the church),
  `'van_land'`, `'treeline_z'` (40,66), `'tree_top_y'` 17, `'road_z'` (26,34), `'steps_top'`, `'steps_bottom'`, `'sign'`.

## CAMS
nave_wide (pews + mourners + casket + window, from the back), milo_close (face y ~300-700, eyes on him from the
aisle in front), milo_medium (Milo + neighbours + rows behind), altar (window + casket; launch cam), doors (inside,
toward the back doors), exterior_wide (church + road van + treeline, whole van_tumble arc above y 1080),
van_close (van foreground, doors + steps behind), facade (front, doors + rose window).

## Recipes
- S01 snap-zoom: `CAMS['milo_close']`, items `church_items(t) + church_mourners(t, cam) + milo`, look
  `church_look('in', center=CHURCH['milo_seat'], radius=12)`.
- Casket launch: `church_items(t, broken=k, casket=False) + casket_items(pos, rot=(90, -35, 0))` along
  `CHURCH['casket']` -> `CHURCH['window_hole']`; on impact broken 0 -> 0.45 in 2 frames + `shards(t-t_hit,
  dir=(0,.3,-1))` (outward) + `shards(t-t_hit, dir=(0,.2,1), n=16, speed=6, seed=9, ground=0.95)` (inward, landing on
  the chancel).
- SWAT kick: `church_items(t, doors=door_kick(t-tk), door_t=t-tk) + church_exterior_items(t, doors=None)` (street +
  van through the doorway), SWAT at `CHURCH['swat']`, cam 'doors'.
- Van blown: `church_exterior_items(t, van=False)` + van at `van_tumble(k)`, cam 'exterior_wide', look 'out'.

## Perf / caveats
- Full-res render: nave_wide ~2030 items 0.46 s; milo_close 0.30 s; altar 0.19 s; exterior 0.17-0.27 s.
- Walls/roof are `cast: False` (light comes through the window); glass is emissive (bright from outside too).
- Exterior rear wall has an open hole where the big window is (draw church_items too if you see it from outside).
- altar cam: casket top sits at y ~1230 (caption band) so window + casket fit; the casket rises out of it.
- exterior_wide is far (van ~70 px); use van_close before the blast.
- Interior side walls are thin quads: no camera outside x +-13 in interior shots.
