"""Scratch: the six in-use scenes for props2 (a)-(f), composed into in_use.png."""
import sys, os
sys.path.insert(0, '/home/user/xolefray/phone-battery')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans
import world, props, props2
import avatar as A

OUT = '/home/user/xolefray/phone-battery/tests/props2'
W = H = 540
R = Renderer(w=W, h=H)
FLOOR = {'kind': 'box', 'size': (60, 0.2, 60), 'pos': (0, -0.1, 0), 'color': (222, 216, 204)}


def render(items, target, cam_dist, path, yaw_cam=25, pitch_cam=12, extra_shadow=None):
    ty = np.array(target, float)
    d = np.array([np.sin(np.radians(yaw_cam)) * np.cos(np.radians(pitch_cam)), np.sin(np.radians(pitch_cam)),
                  np.cos(np.radians(yaw_cam)) * np.cos(np.radians(pitch_cam))])
    cam = tuple(ty + d * cam_dist)
    fr = {'cam': {'pos': cam, 'target': tuple(ty), 'fov': 30}, 'items': list(items) + [FLOOR],
          **world.look('day', center=tuple(ty))}
    R.render(fr).save(path)


def scene_a():
    pose = {'pos': (0, 0, 0), 'yaw': 0, 'arm_r': (58, 10), 'arm_l': (58, -10), 'bend': 8,
            'leg_r': (34, 0), 'leg_l': (-26, 0), 'face': 'happy'}
    items = A.avatar_items('milo', pose)
    for side, sx in (('r', 1), ('l', -1)):
        H = A.hand_matrix('milo', pose, side)
        items += props2.prop2('grocery_bag', m=props.held_m(H, (0, 0, 0), (0, -1.05, 0.15)))
    return items, (0, 2.6, 0), 13.0


def scene_b():
    pose = {'pos': (0, 0, -0.9), 'yaw': 0, 'arm_r': (92, -8), 'bend': 6, 'head_pitch': 8, 'face': 'smile_big'}
    H = A.hand_matrix('milo', pose, 'r')
    pot_m = props.held_m(H, (0, 62, 0), (0, 0, 0))
    pot = props2.prop2('coffee_pot', m=pot_m, fill=0.65)
    tip = (pot_m @ np.array([*props2.POT_SPOUT, 1.0]))[:3]
    # the spout must sit above the rim: mug top ~0.6 below the spout tip, counter just under the mug
    counter_top = round(float(tip[1]) - 1.5, 3)
    mug_xyz = (tip[0], counter_top, tip[2] + 0.05)
    mug_m = trans(*mug_xyz)
    mug = props2.prop2('mug', m=mug_m, fill=0.7)
    counter = [{'kind': 'box', 'size': (3.8, counter_top, 2.4), 'pos': (mug_xyz[0], counter_top / 2, mug_xyz[2] + 0.5),
                'color': (150, 196, 236), 'bevel': True}]
    top = np.array(mug_xyz) + np.array([0, 0.8, 0])
    stream_items = props2.stream(tip, top, frozen=True)
    items = A.avatar_items('milo', pose) + pot + mug + counter + stream_items
    print('tip', tip, 'counter', counter_top)
    return items, (tip[0] * 0.5, 2.7, 0.2), 14.0, tip


def scene_c():
    pose = {'pos': (0, 0, -2.7), 'yaw': 0, 'bend': 26, 'head_pitch': -28, 'arm_r': (95, 6), 'arm_l': (80, -14),
            'face': 'squint', 'look': (0.0, 0.2)}
    tel = props2.prop2('telescope', pos=(0, 0, 0), rot=(0, 0, 0), pitch=55)
    items = A.avatar_items('milo', pose) + tel
    eye = props2.telescope_eye(pos=(0, 0, 0), rot=(0, 0, 0), pitch=55)
    return items, (0, 3.0, -0.6), 17.0, eye


def scene_d():
    cake = props2.prop2('cake', pos=(0, props2.TABLE_TOP_Y, 0), lit=True)
    table = props2.prop2('picnic_table', pos=(0, 0, 0))
    return cake + table, (0, 1.4, 0), 14.0


def scene_e():
    pose = {'pos': (0, 0, 0), 'yaw': 0, 'arm_r': (72, -18), 'bend': 4, 'face': 'happy', 'head_yaw': -10}
    H = A.hand_matrix('milo', pose, 'r')
    plug = props2.prop2('cable', m=props.held_m(H, (0, 0, 0), (0, 0, 0)))
    return A.avatar_items('milo', pose) + plug, (0, 3.0, 0), 13.0


def scene_f():
    pose = {'pos': (0, 0, 0), 'yaw': 0, 'arm_r': (88, -6), 'arm_l': (40, -30), 'face': 'smile_big', 'bend': 4}
    H = A.hand_matrix('milo', pose, 'r')
    fl = props2.prop2('flashlight', m=props.held_m(H, (0, 0, 0), (0, 0, 0)), on=True)
    return A.avatar_items('milo', pose) + fl, (0, 3.0, 0), 13.0


if __name__ == '__main__':
    which = sys.argv[1:] or ['a', 'b', 'c', 'd', 'e', 'f']
    for k in which:
        fn = globals()['scene_' + k]
        out = fn()
        items, tgt, dist = out[0], out[1], out[2]
        yaw_cam = 25
        if k == 'c':
            yaw_cam = 60
        if k == 'b':
            yaw_cam = 20
        if k == 'f':
            yaw_cam = 70
        render(items, tgt, dist, os.path.join(OUT, 'use_%s.png' % k), yaw_cam=yaw_cam)
        print('ok', k, len(items))
