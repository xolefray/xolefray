from harness import *
import avatar as A
walk = {'pos': (0, 0, 0), 'arm_l': (0, 0), 'arm_r': (0, 0), 'leg_l': 14, 'leg_r': -14}
it = floor_items() + A.avatar_items('milo', walk) + P.prop('box', pos=(0, P.BOX_WEAR_Y, 0), eyes=(0.9, 0.1), blink=0.0)
render(orbit((0, 3.0, 0), 17, 30, 8, 32), it, w=1080, h=1920).save(OUT + '/hires_box.png')
pose = {'pos': (0, 0, 0), 'arm_r': (72, 12), 'head_pitch': 18, 'head_yaw': 18, 'face': 'happy', 'look': (0.4, -1),
        'prop_r': P.phone_held(72, screen='msg')}
it = floor_items(wall=False) + A.avatar_items('milo', pose)
render({'pos': (1.0, 8.9, -1.9), 'target': (1.3, 3.7, 1.7), 'fov': 34}, it, w=540, h=960).save(OUT + '/ots_try.png')
render(orbit((0.6, 3.9, 0.5), 12, 30, 8, 32), it, w=1080, h=1920).save(OUT + '/hires_phone.png')
