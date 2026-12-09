# Asset catalog: check here BEFORE commissioning anything new

Everything below already exists in the latest film folder (copied forward by `tools/new_film.sh`). Re-dressing an
existing set (new colours, props, a look preset) is ~10x cheaper than a new set agent. Sheets to look at are in
`tests/<set>/views*.png` and `tests/cast|props/*.png`; API digests in `briefs/API_*.md`.

## Sets (module: what it is | main item/look functions)
| module | place | key functions |
|---|---|---|
| set_bath | small home BATHROOM, day + night looks, toilet, tub, door that kicks off | bath_items, bath_look('day'/'night'), door_items, phone_items |
| set_street | sunny CITY STREET with curb + shop fronts; CAFE interior with counter | street_items, street_look, cafe_items, cafe_look, track_cam |
| set_court | COURTROOM: judge bench, podium, easel, aisle, pews | court_items, court_look, gavel_items, easel_items |
| set_tower | night glass HIGH-RISE exterior; APARTMENT with standing desk + wall clock | tower_items, tower_push, apartment_items, desk_items |
| set_montage | mini-sets: phone profile screen, sunrise jog park, caution tape, wall calendar | phone_items, jog_items, tape_items, calendar_items |
| set_gas | GAS-STATION convenience store (aisles, counter, doors) | gas_items, gas_look |
| set_freezer | walk-in MEAT FREEZER, calendar | freezer_items, freezer_look |
| set_arctic | ARCTIC sea, raft, glacier, sun | arctic_items, arctic_look, heat_look |
| set_ice_age | heatwave Pacific + helicopter, frozen city, Earth as a cue ball, ice throne | pacific_items, frozen_city_items, earth_look |
| set_church | FUNERAL CHURCH nave + exterior, casket | church_items, church_exterior_items, church_look |
| set_launch | NASA LAUNCHPAD, stadium launchpad, rocket probe | launchpad_items, stadium_items, launch_look |
| set_space | Mars, Earth, Moon, Sun, stars, Milky Way | mars_items, galaxy_items, space_look |
| set_ss | POWER STATION, night SUBSTATION, LIVING ROOM with fire | power_items, substation_items, living_items |
| set_city | downtown street (older, brick + stone) | city_items |
| set_town | toy-like SUBURB, houses, pond, mailboxes | town_items |
| set_school / set_yard | school HALLWAY; school COURTYARD with bench | hall_items, yard_items |
| set_bedroom | kid's BEDROOM with mirror | bedroom_items |
| set_shop | park ITEM SHOP exterior + interior | shop items |
| set_storm / set_sky | storm wall, twilight; sky presets, clouds, mansion, blimp, moon | storm_look, sky helpers |

## Cast (`toon.STYLES`, the faceted rig; never avatar.py for new films)
milo (+ milo_boxers, milo_robe, milo_socks, milo_black), barista, cashier, cop, judge, bailiff, diplomat, tech,
hazmat1-2, swat1-4, parka1-2, worker1-3, street1-3, mourner1-6, p1-p8 (generic people).
Rig extras: living-leg mode (leg_root drag, kneecap face/brows, tie, glasses), sneeze/freeze poses and faces.
See `briefs/API_LEG_cast.md`, `API_FREEZE_cast_props.md`, `API_SNEEZE_cast_props.md`.

## Props + FX modules
- props_leg: smartphone (+in hand, on floor), espresso mug + pour + splash, business card, green bottle, gavel,
  handcuffs, caution tape, wall clock, alarm flash, tiny tie/glasses, tear cubes, zzz, dust puff, splinters,
  glow rays, speed lines, gavel impact.
- props_fz: icicle, slushie (cup, jug), iced latte, blender, crowbar, flashbang, harness, ice throne, halo, frost
  jet/breath, polar bear, woolly mammoth.
- props_sn: duct tape, vise clamp, jets, nostril blast, shockwave ring, pepper pile, pollen clouds, ice cube/sheet.
- props / props_misc / props_ss / fx_ss / creatures: ropes, loot, tinfoil hat, corkboard, SWAT van, lightning,
  sparks, x-ray flash, turtle, seagulls.
- overlay.py: 2D punches, flashes, speed lines, stars, pops (sheet: `ref/sheets/overlay_fx.jpg`).

## SFX library (ElevenLabs, already paid for; `audio/sfx_lib/` in a scaffolded film)
aircannon alarm_buzzer app_chime asphalt_scrape balloon bass_pulse billiard blender bless_you blizzard_boom bonk
bowling brass cafe_bell calendar_flips calm_sip cannon_boom choir chopper church_amb coffee_pour crowbar
crowd_cheer cube_clink cuffs deflate_whistle door_crash door_kick doors flash_freeze frost_gust gavel glass glug
ice_crackle icy_wind inhale jet lunges notif_pop phone_scroll phone_slide pin_pull ping powerup probe_whoosh puff
ratchet record_scratch riser rocket rumble sad_trombone shutter siren_doppler sizzle slurp sneeze snort sob
soda_crash sprint stomps tape_slap tickle tub_thud valve_spin van_tumble whoosh
Generic hits (whoosh, bonk, pop, riser, record_scratch, brass, sad_trombone, shutter, gavel...) should be reused;
generate only story-specific sounds. Each new SFX is ~17 credits.
