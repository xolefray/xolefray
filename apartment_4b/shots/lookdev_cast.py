"""lookdev_cast - pose/cast gallery under neutral light: one helper per frame (frame N = SETUPS[N])."""
import math
from blk import core as C, rig, sets, looks

NAME = 'lookdev_cast'
S = {}
SETUPS = ['leo', 'leo_pack_back', 'daniel_real', 'daniel_mimic', 'hand_over_mouth', 'phone_to_ear', 'flashlight',
          'hold_envelopes', 'ear_to_door', 'look_up', 'stiff_sprint', 'nod', 'hang', 'hang_side', 'feet_real']
FRAMES = len(SETUPS)


def build():
    looks.apply('morning')
    C.MB().box((40, 40, 0.2), (0, 0, -0.1), C.mat((120, 116, 110), 0.9)).build('floor')
    C.MB().box((40, 0.2, 30), (0, 8, 15), C.mat((70, 74, 84), 0.9)).build('backdrop')
    # ceiling slab with a 2.4 hole at (0, 0, 8.6) for the hang test
    cm = C.mat((214, 212, 204), 0.9)
    mb = C.MB()
    mb.box((8, 20, 0.3), (-5.2, 0, 8.75), cm); mb.box((8, 20, 0.3), (5.2, 0, 8.75), cm)
    mb.box((2.4, 8, 0.3), (0, -5.2, 8.75), cm); mb.box((2.4, 8, 0.3), (0, 5.2, 8.75), cm)
    S['ceil'] = mb.build('ceil')
    S['key'] = C.light('key', 'AREA', (-6, -10, 12), 4000, (255, 246, 236), target=(0, 0, 3))
    S['key'].data.size = 8
    for k in ('leo', 'leo_pack', 'daniel_real', 'daniel_mimic', 'daniel_hang'):
        S[k] = rig.Avatar(k)
    S['env'] = None
    try:
        from blk import props4b as P
        S['env'] = P.envelopes('env')
        S['phone'] = P.phone('phone', 'flashlight')
    except Exception as e:
        print('[lookdev] props4b unavailable:', e)
    S['cam'] = C.camera(lens=30)


def pose(t):
    f = int(round(t * 30))
    name = SETUPS[min(f, len(SETUPS) - 1)]
    for k in ('leo', 'leo_pack', 'daniel_real', 'daniel_mimic', 'daniel_hang'):
        S[k].pose({'hidden': True})
    for k in ('env', 'phone'):
        if S.get(k) is not None:
            C.show(S[k], False)
    C.show(S['ceil'], name.startswith('hang'))
    cam = S['cam']
    front = lambda z=3.2, d=11.0, lens=30, x=-3.0: C.aim(cam, (x, -d, z + 1.2), (0, 0, z), lens=lens)
    if name == 'leo':
        S['leo'].pose(dict(yaw=-15, fill=0.2)); front()
    elif name == 'leo_pack_back':
        S['leo_pack'].pose(dict(yaw=150, fill=0.2)); front()
    elif name == 'daniel_real':
        S['daniel_real'].pose(dict(yaw=-15, askew=10, fill=0.2)); front()
    elif name == 'daniel_mimic':
        S['daniel_mimic'].pose(dict(yaw=-15, fill=0.2)); front()
    elif name == 'hand_over_mouth':
        S['leo'].pose(dict(rig.hand_over_mouth('r'), yaw=-25, face='terror_eyes', fill=0.2)); front(4.2, 7, 35)
    elif name == 'phone_to_ear':
        S['leo'].pose(dict(rig.phone_to_ear('r'), yaw=-25, face='panic_open', fill=0.2))
        if S.get('phone') is not None:
            S['leo'].hold(S['phone'], 'r', offset=(0, -0.1, -1.3)); C.show(S['phone'], True)
        front(4.2, 7, 35)
    elif name == 'flashlight':
        S['leo'].pose(dict(rig.flashlight('r', up=10), yaw=-60, face='dread', fill=0.2))
        if S.get('phone') is not None:
            S['leo'].hold(S['phone'], 'r', offset=(0, 0, -1.4), rot=(90, 0, 0)); C.show(S['phone'], True)
        front()
    elif name == 'hold_envelopes':
        S['daniel_mimic'].pose(dict(rig.hold_front(), yaw=-15, fill=0.2))
        if S.get('env') is not None:
            S['daniel_mimic'].hold(S['env'], 'r', offset=(0.5, -0.25, -1.35), rot=(90, 0, 0)); C.show(S['env'], True)
        front()
    elif name == 'ear_to_door':
        S['daniel_mimic'].pose(dict(rig.ear_to_door(1.0, 'r'), yaw=0, face='dead_stare', fill=0.2))
        front(4.0, 7, 35, x=-0.5)
    elif name == 'look_up':
        S['leo'].pose(dict(rig.look_up(), yaw=-20, face='horrified', fill=0.2)); front(4.0, 7, 35)
    elif name == 'stiff_sprint':
        S['daniel_real'].pose(dict(rig.stiff_sprint(0.15), yaw=-90, fill=0.2)); front()
    elif name == 'nod':
        S['leo'].pose(dict(rig.nod(0.2, 0.0), yaw=-20, face='dread', fill=0.2)); front(4.0, 7, 35)
    elif name in ('hang', 'hang_side'):
        S['daniel_hang'].pose(dict(rig.hang((0, 0), 8.6, toward=(0, -4)), fill=0.2))
        if name == 'hang':
            C.aim(cam, (0.4, -4.0, 4.4), (0, 0, 6.6), lens=24)
        else:
            C.aim(cam, (-9.0, -1.0, 6.0), (0, 0, 7.2), lens=30)
    elif name == 'feet_real':
        S['daniel_real'].pose(dict(yaw=-15, fill=0.2)); C.aim(cam, (-1.5, -5.0, 2.6), (0, 0, 0.5), lens=35)
