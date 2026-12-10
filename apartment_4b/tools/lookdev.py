"""lookdev.py - one still per set / effect at reduced size, then a single contact sheet.

    EGL_PLATFORM=surfaceless python3 tools/lookdev.py [names...] [--pct 50]
    -> out/lookdev/sets/<name>.png, out/lookdev/sets_sheet.png; prints seconds per still (after warm-up).
Scenes: cast, wide_train, headlights, aerial, caboose, graves_turn, station, flashback, crawler, arms.
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
from blk import core as C, rig, sets, fx, looks, cast  # noqa: E402
from blk.sets import TIE_Z  # noqa: E402

OUT = os.path.join(ROOT, 'out', 'lookdev', 'sets')


def sc_cast():
    looks.apply('dusk', amb_k=1.2, moon=0.8)
    mb = C.MB().box((80, 30, 1), (0, 6, -0.5), C.mat(sets.SNOW, 0.9)).build('floor')
    keys = ['noah', 'sam', 'graves', 'graves_mimic', 'claire', 'maya', 'sams_dad', 'pete', 'miller_a', 'miller_b',
            'rookie', 'worker1', 'worker2', 'worker3', 'worker4', 'worker5', 'worker6', 'silhouette']
    for i, k in enumerate(keys):
        a = rig.Avatar(k)
        row, col = divmod(i, 6)
        a.pose({'pos': ((col - 2.5) * 3.0, row * 6.0, 0), 'yaw': -10, 'fill': 0.6})
    C.light('key', 'AREA', (0, -20, 20), 2500, target=(0, 6, 3))
    cam = C.camera(lens=40)
    C.aim(cam, (0, -48, 22), (0, 8, 3.5))


def sc_wide_train():
    looks.apply('dusk')
    sets.rail_line(-60, 300, cliff='right', seed=4)
    tr = sets.train(y=40)
    tr.set_headlights(1); tr.set_lock('red')
    sets.ridge_town((0, 230, 0), width=200, height=50)
    fx.Snow(center=(0, 40, 10), half=(30, 40, 12), n=2000, size=0.12).update(1.0)
    cam = C.camera(lens=26)
    C.aim(cam, (-9, -20, 5), (0, 60, 12))


def sc_headlights():
    looks.apply('night')
    sets.rail_line(-60, 300, seed=5)
    tr = sets.train(y=10)
    tr.set_headlights(1)
    s = fx.Snow(center=(0, 50, 8), half=(16, 30, 10), n=2200, size=0.1)
    cam = C.camera(lens=28)
    C.aim(cam, (7, 94, 3.5), (0, 68, 6.0))
    s.update(2.0, cam=cam)


def sc_aerial():
    looks.apply('dusk')
    sets.rail_line(-60, 400, seed=6, density=1.2)
    n, s = rig.Avatar('noah'), rig.Avatar('sam')
    n.pose(dict(rig.sprint(0.3), pos=(-0.8, 20, TIE_Z), yaw=180))
    s.pose(dict(rig.sprint(0.55), pos=(1.0, 16, TIE_Z), yaw=180))
    cam = C.camera(lens=30)
    C.aim(cam, (0, -10, 60), (0, 40, 0))


def sc_caboose():
    looks.apply('caboose')
    cb = sets.caboose_interior()
    cb.set_lamp(0.0); cb.set_lock('green'); cb.set_bulkhead(1.0)
    for i, k in enumerate(cast.WORKERS):
        a = rig.Avatar(k)
        s = -1 if i < 3 else 1
        a.pose(dict(rig.sit(), pos=(s * 2.6, -5 + (i % 3) * 3.4, 1.9 - 1.5), yaw=-90 * s, face='flat', fill=0.3))
    br = fx.Breath('w_breath', period=1.0)
    g = rig.Avatar('graves')
    gun = sets.shotgun()
    g.hold(gun, 'r', rot=(0, 0, 0))
    g.pose(dict(pos=(0, 8.4, 0), yaw=0, arm_r=(55, 5), arm_l=(40, -20), head_pitch=12, fill=0.2))
    noah = rig.Avatar('noah')
    noah.pose(dict(rig.sit(), pos=(0.0, -7.6, -1.5 + 0.0 + 1.5), yaw=0, face='crying', fill=0.3, bend=-10))
    br.follow(0.5, noah)
    cam = C.camera(lens=24)
    C.aim(cam, (1.5, -8.6, 6.5), (0, 4, 3.5))


def sc_graves_turn():
    looks.apply('caboose')
    cb = sets.caboose_interior()
    cb.set_lamp(0.2)
    g = rig.Avatar('graves_mimic')
    g.pose(dict(pos=(0, 1.0, 0), yaw=0, face='mimic_grin', mouth=1.0, fill=0.2))
    sm = fx.Smoke('ear')
    sm.follow(2.0, g, 'l')
    cam = C.camera(lens=45)
    C.aim(cam, (0.6, -6.0, 4.2), (0, 1, 5.2))


def sc_station():
    looks.apply('station')
    st = sets.station()
    m = rig.Avatar('maya')
    m.pose(dict(pos=(0, st.glass_y + 1.35, st.floor_in), yaw=0, arm_r=(95, 18), arm_l=(95, 18), face='smile', fill=0.3))
    fx.Snow(center=(0, -6, 6), half=(10, 8, 7), n=900, size=0.06).update(1.0)
    cam = C.camera(lens=32)
    C.aim(cam, (1.2, -7, 4.2), (0, 4, 4.0))


def sc_flashback():
    looks.apply('flashback')
    sets.rail_line(-60, 200, seed=7)
    tr = sets.train(y=6)
    tr.set_tail(1); tr.set_door(0.6); tr.set_lock('red')
    c = rig.Avatar('claire')
    c.pose(dict(rig.sprint(0.2), pos=(-2.0, 1.0, TIE_Z), yaw=200, face='determined'))
    r = rig.Avatar('rookie')
    r.pose(dict(rig.fall(1.0), pos=(1.5, -2.0, TIE_Z), yaw=90, face='panic'))
    fx.Breath('cl_b').follow(0.3, c)
    cam = C.camera(lens=28)
    C.aim(cam, (-7, -14, 4.0), (0, 4, 4))


def sc_crawler():
    looks.apply('night', amb_k=1.0)
    sets.rail_line(-60, 300, seed=8)
    d = rig.Avatar('sams_dad')
    rc = fx.RibCrawler(d)
    d.pose(dict(fx.crawler_pose(0.4), pos=(0, 14, TIE_Z), yaw=180, fill=0.4))
    rc.update(0.4, 1.0)
    sp = fx.Sparks('sp')
    sp.update(0.4, (-2.2, 12, 1.2))
    for i, k in enumerate(['pete', 'miller_a', 'miller_b']):
        a = rig.Avatar(k)
        a.pose(dict(rig.mimic_stand(0), pos=(-8 + i * 0, 24 + i * 6, 0.2), yaw=90, fill=0.3))
    fx.Smoke('ear2').update(1.0, (-8.6, 24, 5.3))
    C.light('head', 'SPOT', (0, -10, 8), 20000, (255, 246, 226), target=(0, 14, 2), spot=40)
    cam = C.camera(lens=26)
    C.aim(cam, (5, 5, 3.0), (0, 14, 2.6))


def sc_arms():
    looks.apply('night', amb_k=1.4)
    sets.rail_line(-60, 200, seed=9)
    pa = fx.PaleArms((0, 10, 0.0))
    pa.update(0.9, 0.7)
    sh = fx.SnowHole((0, 10, 0.0), 1.6)
    sh.update(1.0, 0.0)
    s = rig.Avatar('sam')
    s.pose(dict(pos=(0, 10.4, -1.0), yaw=0, face='panic', arm_r=(160, 20), arm_l=(150, 25), fill=0.3))
    C.light('head', 'SPOT', (0, -14, 9), 9000, (255, 246, 226), target=(0, 10, 1), spot=40)
    cam = C.camera(lens=30)
    C.aim(cam, (4, 1, 3.0), (0, 10, 3.0))


SCENES = dict(cast=sc_cast, wide_train=sc_wide_train, headlights=sc_headlights, aerial=sc_aerial,
              caboose=sc_caboose, graves_turn=sc_graves_turn, station=sc_station, flashback=sc_flashback,
              crawler=sc_crawler, arms=sc_arms)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    pct = 50
    if '--pct' in sys.argv:
        pct = int(sys.argv[sys.argv.index('--pct') + 1])
        args = [a for a in args if a != str(pct)]
    names = args or list(SCENES)
    os.makedirs(OUT, exist_ok=True)
    for n in names:
        C.reset(res_pct=pct)
        SCENES[n]()
        sc = bpy.context.scene
        path = os.path.join(OUT, n + '.png')
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)       # warm-up (shader compile)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        looks.post(path, sc['post'])
        tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
        print('[lookdev] %-12s %.2fs at %d%%  objects %d  faces %d' % (n, dt, pct, len(bpy.data.objects), tris), flush=True)


if __name__ == '__main__':
    main()
