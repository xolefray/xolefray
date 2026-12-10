"""lookdev_hall - one setup per frame: hallway in every look it plays in (frame N = SETUPS[N])."""
import math
from blk import core as C, rig, sets, fx, looks

NAME = 'lookdev_hall'
S = {}

SETUPS = ['s01_door_pound', 's01_door_open', 's01_feet', 's02_sprint_exit', 's03_across', 's03_face',
          's04_cab_pov', 's05_peephole', 's06_peep_ear', 's07_lock', 's02_breaker_face', 'leo_close',
          's01_wide_hall']
FRAMES = len(SETUPS)


def build():
    S['h'] = sets.hallway()
    S['leo'] = rig.Avatar('leo_pack')
    S['real'] = rig.Avatar('daniel_real')
    S['mimic'] = rig.Avatar('daniel_mimic')
    S['beam'] = fx.PhoneBeam('beam')
    S['cam'] = C.camera(lens=30)
    S['props'] = {}
    try:
        from blk import props4b as P
        S['props']['key'] = P.brass_key('key')
        S['props']['env'] = P.envelopes('env')
        S['props']['phone'] = P.phone('phone', 'flashlight')
    except Exception as e:      # props agent not done yet
        print('[lookdev] props4b unavailable:', e)
    looks.apply('hall_night', S['h'])


def _cam(r, **kw):
    d = dict(r); d.update(kw)
    C.aim(S['cam'], d['loc'], d['target'], lens=d['lens'])


def pose(t):
    f = int(round(t * 30))
    name = SETUPS[min(f, len(SETUPS) - 1)]
    h, leo, real, mim, cam = S['h'], S['leo'], S['real'], S['mimic'], S['cam']
    for a in (leo, real, mim):
        a.pose({'hidden': True})
    for k in ('4A', '4B', 'exit'):
        h.set_door(k, 0)
    h.set_elevator(0)
    h.set_lock(0)
    looks.peephole(False)
    S['beam'].update((0, 0, -50), (0, 0, -60), k=0)
    P = S['props']
    for p in P.values():
        C.show(p, False)
    look = 'hall_night'
    if name == 's01_door_pound':
        h.set_door('4A', 0, rattle=0.05)
        _cam(h.CAM['door4A_tight'])
    elif name == 's01_door_open':
        h.set_door('4A', 1.0)
        real.pose(dict(rig.idle(t), pos=(-2.5, 0.2, 0), yaw=-90, face='panic_sweat', askew=12, fill=0.35,
                       arm_r=(30, 10), arm_l=(20, 14), bend=10, head_pitch=-6))
        C.aim(cam, h.w((-9.0, 0.6, 4.9)), h.w((-2.5, 0.0, 4.2)), lens=26)
    elif name == 's01_feet':
        real.pose(dict(pos=(-2.4, 0, 0), yaw=-90, face='panic_sweat', fill=0.3))
        _cam(h.CAM['feet4A'])
    elif name == 's02_sprint_exit':
        look = 'dark_blue'
        h.set_door('exit', 0.85)
        real.pose(dict(rig.stiff_sprint(t), pos=(0.4, 15.4, 0), yaw=180, face='panic_sweat', fill=0.0))
        _cam(h.CAM['hall_wide_to_exit'])
    elif name == 's03_across':
        look = 'morning'
        h.set_door('4A', 1.0)
        leo.pose(dict(pos=(-4.6, 2.0, 0), yaw=100, face='confused', fill=0.2))
        mim.pose(dict(rig.hold_front(), pos=(2.2, -0.2, 0), yaw=-90, face='warm_smile', fill=0.15))
        if 'env' in P:
            mim.hold(P['env'], 'r', offset=(0.5, -0.25, -1.35), rot=(90, 0, 0)); C.show(P['env'], True)
        C.aim(cam, h.w((-8.6, 0.9, 5.4)), h.w((2.2, -0.3, 3.4)), lens=26)
    elif name == 's03_face':
        look = 'morning'
        mim.pose(dict(pos=(2.2, 0, 0), yaw=-90, face='warm_smile', mouth=2, fill=0.15))
        C.aim(cam, h.w((-0.6, 0.0, 4.75)), h.w((2.2, 0.0, 4.62)), lens=55)
    elif name == 's04_cab_pov':
        look = 'morning'
        h.set_elevator(0.42)
        mim.pose(dict(rig.mimic_stand(t), pos=(0.0, -5.0, 0), yaw=0, face='practice_oval', fill=0.15))
        _cam(h.CAM['cab_pov'])
    elif name == 's05_peephole':
        look = 'midnight'
        mim.pose(dict(rig.mimic_stand(t), pos=(-0.3, 0.0, 0), yaw=-90, face='ear_grin', fill=0.4))
        _cam(h.CAM['peephole'])
        looks.apply(look, h, t=t)
        looks.peephole(True, cam)
    elif name == 's06_peep_ear':
        look = 'midnight'
        mim.pose(dict(rig.ear_to_door(1.0, 'r'), pos=(-2.35, 0.0, 0), yaw=-90, face='dead_stare', fill=0.3))
        _cam(h.CAM['peephole'])
        looks.apply(look, h, t=t)
        looks.peephole(True, cam)
    elif name == 's07_lock':
        look = 'flashlight'
        h.set_lock(0.6)
        lk = h.L['lock4B']
        if 'key' in P:
            k = P['key']; C.show(k, True)
            k.rotation_mode = 'XYZ'; k.rotation_euler = (math.radians(90 * 0.6), math.radians(-90), 0)
            k.location = (lk[0] - 0.6, lk[1], lk[2])
        S['beam'].update(h.w((0.6, -2.0, 4.6)), (lk[0], lk[1] + 1.0, lk[2] + 0.8), k=1.0)
        C.aim(cam, h.w((1.2, -2.9, 5.0)), (lk[0], lk[1] + 1.0, lk[2] + 0.9), lens=30)
    elif name == 's02_breaker_face':
        look = 'dark_blue'
        real.pose(dict(pos=(-1.0, 0, 0), yaw=-90, face='sweat_whisper', mouth=1, askew=10, fill=0.25,
                       head_pitch=8, bend=12))
        C.aim(cam, h.w((-4.3, -0.5, 4.8)), h.w((-2.9, 0.0, 4.6)), lens=35)
    elif name == 'leo_close':
        leo.pose(dict(pos=(-3.0, 0, 0), yaw=90, face='tired', fill=0.3))
        C.aim(cam, h.w((-0.2, 0.2, 4.7)), h.w((-3.0, 0.0, 4.55)), lens=50)
    elif name == 's01_wide_hall':
        real.pose(dict(rig.idle(t), pos=(-2.5, 0.2, 0), yaw=-90, face='panic_sweat', fill=0.35))
        _cam(h.CAM['hall_wide_to_elev'])
    if name not in ('s05_peephole', 's06_peep_ear'):
        looks.apply(look, h, t=t)
