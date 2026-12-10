"""lookdev_apt - one setup per frame: apartment 4A (origin) and 4B (origin x=+80) with the documented CAM recipes
and pose recipes (API_NOTES.md), in every look they play in."""
import math
from blk import core as C, rig, sets, fx, looks

NAME = 'lookdev_apt'
S = {}
SETUPS = ['s05_door_chair', 's06_hand_mouth', 's07_beam_room', 's07_table', 's09_vent_dangling', 's09_duct',
          's10_phone_ear', 's11_low_vent', 's12_switch', 's12_couch_grate', 's13_leo_up', 's13_hang',
          's13_hang_close', 's10_door_bolt', 's05_door_from_room', 'couch_wide_4b_morning']
FRAMES = len(SETUPS)
OB = (80.0, 0.0, 0.0)


def build():
    S['a'] = sets.apartment('4A')
    S['b'] = sets.apartment('4B', origin=OB)
    S['leo'] = rig.Avatar('leo')
    S['hang'] = rig.Avatar('daniel_hang')
    S['beam'] = fx.PhoneBeam('beam')
    S['cam'] = C.camera(lens=30)
    P = S['props'] = {}
    try:
        from blk import props4b as PP
        P['glasses'] = PP.glasses_broken('glasses')
        P['rec'] = PP.recorder('rec')
        P['phone'] = PP.phone('phone', 'flashlight')
        P['grate'] = PP.vent_grate('couch_grate')
        P['screws'] = PP.vent_screws('screws')
    except Exception as e:
        print('[lookdev] props4b unavailable:', e)
    looks.apply('midnight', S['a'])


def _cam(r):
    C.aim(S['cam'], r['loc'], r['target'], lens=r['lens'])


def pose(t):
    f = int(round(t * 30))
    name = SETUPS[min(f, len(SETUPS) - 1)]
    a, b, leo, hang, cam, beam, P = S['a'], S['b'], S['leo'], S['hang'], S['cam'], S['beam'], S['props']
    leo.pose({'hidden': True}); hang.pose({'hidden': True})
    for p in P.values():
        C.show(p, False)
    beam.update((0, 0, -50), (0, 0, -60), k=0)
    for s in (a, b):
        s.set_door(0); s.set_vent('closed'); s.set_switch(False); s.set_bolt(0)
    looks.peephole(False)
    look, sets_ = 'midnight', [a]
    din = a.L['door_in']
    if name == 's05_door_chair':
        a.set_bolt(1.0)
        ch = a.parts.get('chair')
        if ch is not None:        # S05: chair wedged under the knob
            k = a.L['knob']
            ch.location = (k[0] + 0.1, k[1] + 1.55, 0); ch.rotation_euler = (math.radians(-14), 0, math.radians(180))
        leo.pose(dict(pos=(din[0] + 2.4, din[1] + 1.6, 0), yaw=-20, face='panic', fill=0.35, head_yaw=-35))
        _cam(a.CAM['door_close'])
    elif name == 's06_hand_mouth':
        leo.pose(dict(rig.hand_over_mouth('r'), pos=din, yaw=0, face='terror_eyes', fill=0.4))
        C.aim(cam, (din[0] + 1.2, din[1] - 2.4, 4.9), (din[0], din[1], 4.45), lens=40)
    elif name in ('s07_beam_room', 's07_table', 's09_vent_dangling', 's09_duct'):
        look, sets_ = 'flashlight', [b]
        w = b.w
        if name == 's07_beam_room':
            b.set_door(0.9)
            lp, ly = w((-4.2, -5.4, 0)), -60
            leo.pose(dict(rig.flashlight('r', up=4, out=-10), pos=lp, yaw=ly, face='dread', fill=0.15))
            beam.update(leo.hand('r'), w((8.9, -5.2, 4.6)), k=1.0, push=0.5)
            _cam(b.CAM['room_to_door'])
        elif name == 's07_table':
            tt = b.L['table_top']
            if 'glasses' in P:
                P['glasses'].location = (tt[0] - 0.6, tt[1] - 0.1, tt[2]); C.show(P['glasses'], True)
            if 'rec' in P:
                P['rec'].location = (tt[0] + 0.9, tt[1] + 0.1, tt[2] + 0.6); C.show(P['rec'], True)
            beam.update(w((0.6, -1.8, 4.8)), tt, k=1.0)
            _cam(b.CAM['table_top'])
        elif name == 's09_vent_dangling':
            b.set_vent('dangling')
            beam.update(w((2.0, 3.6, 4.6)), b.L['vent'], k=1.0)
            _cam(b.CAM['vent_up'])
        else:
            b.set_vent('open')
            beam.update(w((2.0, 6.6, 8.2)), w((2.0, 1.0, 9.5)), k=1.0, haze=0)
            _cam(b.CAM['duct_in'])
    elif name == 's10_phone_ear':
        look = 'dark_blue'
        leo.pose(dict(rig.phone_to_ear('r'), pos=din, yaw=0, face='panic_open', fill=0.15))
        if 'phone' in P:
            leo.hold(P['phone'], 'r', offset=(0, -0.2, -1.3)); C.show(P['phone'], True)
        C.aim(cam, (din[0] + 1.0, din[1] - 2.2, 5.0), (din[0], din[1], 4.3), lens=35)
    elif name == 's11_low_vent':
        look = 'dark_blue'
        a.set_vent('open')
        leo.pose(dict(rig.phone_to_ear('r'), pos=a.L['under_vent'], yaw=0, face='terror_eyes', look=(0, 1), fill=0.15))
        _cam(a.CAM['leo_low'])
    elif name == 's12_switch':
        look = 'white_snap'
        a.set_switch(True)
        sw = a.L['switch']
        lp = (sw[0] - 1.2, sw[1] + 1.7, 0)
        leo.pose(dict(rig.arm_to(lp, -10, 'l', sw), pos=lp, yaw=-10, face='panic', fill=0.1))
        _cam(a.CAM['switch_close'])
    elif name == 's12_couch_grate':
        look = 'white_snap'
        a.set_vent('open')
        cs = a.L['couch_seat']
        if 'grate' in P:
            g = P['grate']; C.show(g, True); g.rotation_mode = 'XYZ'
            g.rotation_euler = (math.radians(-90), 0, math.radians(3)); g.location = (cs[0], cs[1] - 0.3, cs[2] + 0.07)
        if 'screws' in P:
            P['screws'].location = (cs[0], cs[1] - 1.7, cs[2]); C.show(P['screws'], True)
        _cam(a.CAM['couch_center'])
    elif name in ('s13_leo_up', 's13_hang', 's13_hang_close'):
        look = 'white_snap'
        close = name == 's13_hang_close'
        a.set_vent('open', tear=0.3 if close else 0.0)
        v = a.L['vent']
        hang.pose(dict(rig.hang((v[0], v[1]), v[2], toward=a.L['under_vent'], pull=0.3 if close else 0.0),
                       face='ear_grin', mouth=2 if close else None, fill=0.2))
        if name == 's13_leo_up':
            leo.pose(dict(rig.look_up(), pos=a.L['under_vent'], yaw=0, face='horrified', fill=0.15))
            _cam(a.CAM['leo_low'])
        elif name == 's13_hang':
            _cam(a.CAM['hang_up'])
        else:
            _cam(a.CAM['hang_close'])
    elif name == 's10_door_bolt':
        look = 'dark_blue'
        a.set_bolt(1.0)
        _cam(a.CAM['door_close'])
    elif name == 's05_door_from_room':
        leo.pose(dict(pos=din, yaw=0, face='panic', fill=0.3))
        _cam(a.CAM['door_from_room'])
    elif name == 'couch_wide_4b_morning':
        look, sets_ = 'morning', [b]
        _cam(b.CAM['couch_wide'])
    looks.apply(look, *sets_, t=t)
