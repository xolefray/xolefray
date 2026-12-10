"""demo - Noah close-up on the rail line under the red signal: breath, upward snow, neutral -> panic."""
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z

NAME = 'demo'
FRAMES = 90
LOOK = 'dusk'
T_RED = 0.9          # signal snaps red
T_PANIC = 1.25       # face swap
S = {}


def build():
    looks.apply('dusk')
    sets.rail_line(-40, 240, density=0.8, seed=2)
    S['sig'] = sets.signal_post((4.6, 30.0, 0))
    S['noah'] = rig.Avatar('noah')
    S['br'] = fx.Breath('noah_breath', seed=1, period=1.9)
    S['snow'] = fx.Snow(center=(0, 6, 7), half=(12, 16, 9), n=1400, size=0.07, seed=3)
    S['snow_near'] = fx.Snow(center=(-1.0, -5.0, 5.5), half=(2.5, 2.0, 3), n=100, size=0.012, seed=4, name='snow_near')
    S['red'] = C.light('red_key', 'POINT', (4.5, -3.0, 9.0), 0.0, (255, 36, 24), radius=2.0, shadow=False)
    S['cam'] = C.camera(lens=42)


def pose(t):
    red = t >= T_RED
    k = rig.ramp(t, T_RED, T_RED + 0.08)
    S['sig'].set('red' if red else 'green')
    S['red'].data.energy = 1800.0 * k
    panic = t >= T_PANIC
    up = rig.ramp(t, T_PANIC - 0.1, T_PANIC + 0.15)
    p = dict(rig.idle(t), pos=(0, 0, TIE_Z), yaw=-32, face='panic' if panic else 'neutral',
             head_pitch=-4 - 10 * up, head_yaw=-8 + 6 * up, fill=0.45, blink=0 if panic else rig.blink(t, 2.6, 0.5))
    if panic:
        p['arm_r'] = (10 + 12 * up, 8)
        p['bend'] = -3 * up
    S['noah'].pose(p)
    S['br'].follow(t, S['noah'], strength=1.0 if not panic else 1.25, period=1.9 if not panic else 0.9)
    push = rig.ramp(t, T_RED, 3.0)
    sx, sy, sz = C.shake(t, 0.03 + 0.04 * up)
    C.aim(S['cam'], (-1.5 + sx, -8.0 + 1.2 * push + sy, 5.4 + sz), (-0.1, 0, 6.0))
    S['snow'].update(t, cam=S['cam'])
    S['snow_near'].update(t, cam=S['cam'], near=1.5)
