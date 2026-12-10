"""propsheet - test still of every blk/props4b.py prop: 3 columns x 6 rows on a neutral backdrop, key sun, portrait camera.
Base-origin props (glasses, screws, chair) sit on little shelves; grip-origin props hover at their row."""
import math

from blk import core as C, props4b as P

NAME = 'propsheet'
FRAMES = 1
LOOK = None
S = {}

ROW_PITCH = 4.6
COLS = (-4.2, 0.0, 4.2)
CAM_Z, CAM_D = 14.6, 44.0


def row_z(i):
    return 1.0 + ROW_PITCH * i          # shelf top for row i


def _shelf(name, x, base, w=2.8):
    C.box(name, (w, 2.2, 0.3), (150, 132, 104), loc=(x, 0, base - 0.15))


def _place(o, x, z, rot=(0, 0, 0)):
    o.location = (x, 0, z)
    o.rotation_euler = [math.radians(a) for a in rot]
    o.rotation_mode = 'XYZ'
    return o


def build():
    sc = C.scene()
    try:
        sc.world.color = (0.36, 0.36, 0.38)
    except Exception:
        pass
    C.box('backdrop_floor', (90, 90, 0.2), (112, 110, 106), loc=(0, 0, -0.1))
    C.box('backdrop_wall', (90, 0.3, 90), (92, 92, 98), loc=(0, 7, 40))
    C.light('key_sun', 'SUN', loc=(-10, -30, 40), energy=3.5, color=(255, 244, 228),
            target=(0, 0, 16), shadow=False)
    C.light('fill_pt', 'POINT', loc=(12, -22, 10), energy=2500.0, color=(190, 205, 230), radius=6.0, shadow=False)
    S['cam'] = C.camera(lens=35)

    A, B, Cc = COLS
    # row 0
    S['key'] = _place(P.brass_key('p_key'), A, row_z(0) + 1.4)
    _shelf('sh_glasses_b', B, row_z(0))
    # glasses lie flat on the shelf; tipped up 55 deg here so a level camera can read the frames
    S['glb'] = _place(P.glasses_broken('p_glasses_broken'), B, row_z(0) + 0.35, rot=(55, 0, 0))
    _shelf('sh_glasses_w', Cc, row_z(0))
    S['glw'] = _place(P.glasses_whole('p_glasses_whole'), Cc, row_z(0) + 0.35, rot=(55, 0, 0))
    # row 1
    S['rec'] = _place(P.recorder('p_recorder', blink=1.0), A, row_z(1) + 1.4)
    S['ph_batt'] = _place(P.phone('p_phone_batt', 'battery1'), B, row_z(1) + 1.4)
    S['ph_call'] = _place(P.phone('p_phone_call', 'call'), Cc, row_z(1) + 1.4)
    # row 2
    S['ph_flash'] = _place(P.phone('p_phone_flash', 'flashlight'), A, row_z(2) + 1.4)
    S['vent'] = _place(P.vent_grate('p_vent_grate'), B, row_z(2) + 1.3)
    _shelf('sh_screws', Cc, row_z(2), w=2.2)
    S['screws'] = _place(P.vent_screws('p_vent_screws'), Cc, row_z(2))
    # row 3
    S['bag'] = _place(P.black_bag('p_black_bag'), A, row_z(3) + 1.5)
    S['env'] = _place(P.envelopes('p_envelopes'), B, row_z(3) + 1.4)
    S['mir'] = _place(P.newspaper_mirror('p_mirror', 1.8, 2.6), Cc, row_z(3) + 1.6)
    # row 4
    S['ch_closed'] = _place(P.slide_chain('p_chain_closed', closed=1.0), A, row_z(4) + 1.3)
    S['ch_open'] = _place(P.slide_chain('p_chain_open', closed=0.0), B, row_z(4) + 1.3)
    _shelf('sh_chair', Cc, row_z(4), w=2.6)
    S['chair'] = _place(P.dining_chair('p_chair'), Cc, row_z(4))
    # row 5: the chair rotated 25 deg about X (tilt test)
    _shelf('sh_chair_tilt', A, row_z(5), w=2.6)
    S['chair_tilt'] = _place(P.dining_chair('p_chair_tilt'), A, row_z(5), rot=(25, 0, 0))


def pose(t):
    C.aim(S['cam'], (0, -CAM_D, CAM_Z), (0, 0, CAM_Z))
