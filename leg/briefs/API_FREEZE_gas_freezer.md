# API: set_gas.py (S01-S04) + set_freezer.py (S07)

Low-poly, flat-shaded faceted sets (engine 'mesh' items: chamfered boxes, n-gon frusta, convex-hull bags /
meat / ice; products merged per shelf segment + colour). Mesh kit reused from set_launch (G, cbox_geo, frus_geo).
Sheets: `tests/gas/views.png`, `tests/freezer/views.png` (magenta ticks = caption band y 1105/1330). Re-render:
`python3 tests/gas/lookdev.py [--half] [name ...]`, `python3 tests/freezer/lookdev.py [...]` (working recipes).

## set_gas.py - gas-station store (warm: cream walls, red/yellow stripes, red/cream checker floor, dusk outside)
| function | notes |
|---|---|
| `gas_items(t, frozen=0, freeze_origin=None, doors=0, t_kick=None, soda_t=None, outside=True, blocks=True, ceiling=True)` | whole store, ~990 items warm / ~1410 frozen. Slushie drums spin with t. `doors=None` skips the doors. `soda_t` = s since the SWAT hit (None = standing pyramid). |
| frozen 0..1 | radial FLASH-FREEZE wave from `freeze_origin` (default `GAS['mouth']`): front at `frozen*46` units, 5-unit soft band. Colours -> glossy cyan ice ramp (keeps light/dark), textures iced, icicles grow (gondola tops, counter, cooler header, ceiling panels, window header), floor tiles frost, ice spikes pop from the floor, translucent faceted ICE BLOCKS grow over the 3 gondolas + counter. Outside stays warm. Full sweep from Milo: frozen 0->1 over ~0.6 s. |
| `wave_k(pos, frozen, origin=None)` | 0..1 at a point. Characters: `toon.avatar_items(st, dict(pose, frost=wave_k(pos, f)))`. |
| `ice(items, frozen, origin=None)`, `ice_item(it, k)` | freeze any extra items (props, flashbang, SWAT gear) with the same wave. |
| `frozen_block(lo, hi, k=1, seed=0)`, `cashier_block(k)` | translucent ice block over a world box (k grows it) + glints. cashier_block fits `GAS['cashier']`. |
| `doors_items(open, t_kick=None)`, `door_kick(t)` | glass double doors, leaves swing INTO the store (0..100 deg); t_kick -> glass blown out + 26 flying shards. |
| `soda_stack(t_hit=None, origin=GAS['soda_stack'], dir=None)` | 30 jumbo cans (5 rows x 2 deep) + 3 bottles + "2 FOR $3" sign; t_hit -> deterministic bowling scatter (fly, tumble, bounce, roll, lie down ~1.6 s). |
| `swat_slide_pose(k, lane=0, face='angry')` | stiff face-down head-first plank at k 0..1 along `GAS['swat_slide']` (k=1 hits the stack). |
| `flashbang_pos(k, apex=3.2)` | arc point; ends just in front of Milo. |
| `gas_look(frozen=0, center=None, radius=24)` | warm interior (dusk sky) -> cold cyan (light, ambient, grade, sky). |

Landmarks `GAS`: `milo` (8.5,0,-15.2) yaw 0 (faces the store front, slushie machine behind him), `milo_head`,
`mouth` (freeze origin), `slushie` (centre drum), `counter`, `register`, `cashier` (11.2,0,-1.5) yaw -90,
`door` (3,0,12.2), `swat_in` [4 spots, yaw 180], `swat_slide` [4 pts door->stack], `soda_stack` (-1.6,0,1.8),
`flashbang_path` (start, end), `aisles`. Store x -14..14, z -20..12, ceiling 10; gondolas x -8.5/-3/2.5, z -14..-3.
CAMS: `aisle_wide`, `milo_close` (face y ~300-650, red/blue drums glowing behind the head), `milo_medium`,
`door` (inside, SWAT kick), `slide` (low, from just inside the door down the slide path: bowling view of the stack),
`freeze_wide` (front-left high corner, whole store; wave from the back-right).

```python
import set_gas as S, toon
f = min(1, max(0, (t - t0) / 0.6))
items = S.gas_items(t, frozen=f) + toon.avatar_items('milo', {'pos': S.GAS['milo'], 'yaw': 0, 'frost': f})
k = S.wave_k(S.GAS['cashier'], f)
items += toon.avatar_items('p3', {'pos': S.GAS['cashier'], 'yaw': -90, 'frost': k}) + S.cashier_block(k)
fr = {'cam': S.CAMS['freeze_wide'], 'items': items, **S.gas_look(f)}
# kick: S.gas_items(t, 1, doors=S.door_kick(t-tk), t_kick=t-tk) + SWAT at S.GAS['swat_in'], cam 'door'
# slide: S.gas_items(t, 1, doors=1, soda_t=t-t_hit) + toon.avatar_items('swat1', S.swat_slide_pose(k)), cam 'slide'
```

## set_freezer.py - walk-in meat freezer (cold blue)
| function | notes |
|---|---|
| `freezer_items(t, frost=0, rate=0, month0=0, fog=True)` | riveted metal panels, diamond-plate floor, cold tube lights, 8 swaying faceted meat sides on rails, wire shelves, crates, heavy door + chrome handle, blender stand (+ dry-ice cooler), calendar, drifting fog. ~360 items, ~700 at frost 1. frost 0..1: whitens everything, icicles, rime spikes on wall bases, frosted floor. |
| `calendar_items(t, rate=12, month0=0, center=None)` | port of set_ss.calendar_items (same `_cal_page`); pages fly LEFT + toward camera (away from Milo), live 1.4 s. |
| `freezer_look(frost=0, center=None, radius=16)` | cold blue, whiter with frost; light fog. |
Landmarks `FREEZER`: `milo` (0,0,-4.5) yaw 0, `milo_head`, `mouth`, `calendar` (-2.9,6.1,-11.65), `blender_stand`
(2.6,2.9,-4.2) = table-top centre, `door`, `handle`. CAMS: `wide`, `medium`, `close` (face high), `calendar`.
```python
import set_freezer as F
items = F.freezer_items(t, frost=k, rate=8) + toon.avatar_items('milo', {'pos': F.FREEZER['milo'], 'yaw': 0, 'frost': k})
fr = {'cam': F.CAMS['medium'], 'items': items, **F.freezer_look(k)}
```

## Perf / caveats
- Full-res frame 0.2-0.45 s; first call ~2 s (textures + merged meshes cached).
- gas_items does NOT freeze characters: use wave_k / toon 'frost'. Keep characters out of ice-block shells (alpha)
  except the cashier block. `ice()` uses item centres, so huge items freeze all at once.
- Ice reads best with gas_look(frozen) (the cold grade); frozen=1 with the warm look looks grey.
- The slide cam sits just inside the doors: with doors open the leaves are beside it (not in view). SWAT near
  k<0.5 is very close to that lens (feet fill the bottom); use k > 0.55 or lane offsets.
- freezer: open front (no wall at z 7); cameras must stay at z < 16. Wire shelves are off-frame in the CAMS.
