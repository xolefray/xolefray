"""cast.py - style dicts for every character. Avatar(key) in rig.py builds one.

Style keys: name, skin, shirt, sleeve, pants, shoes, hand (default skin), face (default face), scale,
alive (False = mimic: no breath; fx.Breath skips it), barefoot, acc (list of accessory tuples, see rig.ACC).

KEYS: noah, sam, graves, graves_mimic, claire, maya, sams_dad (mimic, barefoot), pete (mimic), miller_a,
      miller_b (mimics), rookie, worker1..worker6, silhouette (dark mimic far down the rails), noah_kid etc. via variant().
"""

SKIN = (250, 222, 190)
SKIN_PEACH = (244, 204, 168)
SKIN_TAN = (214, 168, 124)
SKIN_BROWN = (164, 112, 76)
SKIN_DARK = (112, 74, 52)
PALE = (226, 220, 214)          # mimic skin: same person, drained

DENIM = (52, 66, 98)
DARK_PANTS = (44, 44, 52)
BOOT = (58, 40, 30)
BLACK_BOOT = (30, 28, 30)

STYLES = {
    'noah': dict(name='noah', skin=SKIN_PEACH, shirt=(40, 92, 58), sleeve=(40, 92, 58), pants=DENIM, shoes=BOOT,
                 hand=(60, 56, 54), face='neutral',
                 acc=[('parka', (40, 92, 58), (150, 140, 120)), ('beanie', (128, 132, 138)), ('gloves', (60, 56, 54))]),
    'sam': dict(name='sam', skin=SKIN_TAN, shirt=(196, 156, 98), sleeve=(196, 156, 98), pants=(70, 62, 52),
                shoes=BOOT, face='neutral',
                acc=[('jacket', (196, 156, 98), (150, 112, 66)), ('earflap', (130, 60, 40)), ('backpack', (80, 96, 64)),
                     ('gloves', (90, 70, 50))]),
    'graves': dict(name='graves', skin=(232, 206, 182), shirt=(32, 40, 74), sleeve=(32, 40, 74), pants=(26, 30, 48),
                   shoes=BLACK_BOOT, hand=(28, 26, 28), face='graves_scar',
                   acc=[('coat', (32, 40, 74)), ('cap', (30, 38, 70)), ('gloves', (28, 26, 28))]),
    'claire': dict(name='claire', skin=SKIN_PEACH, shirt=(120, 30, 44), sleeve=(120, 30, 44), pants=DARK_PANTS,
                   shoes=BOOT, face='determined', fem=True,          # fem: lashes + blush on every face decal
                   acc=[('hair', (128, 64, 38), 'long_fem'), ('parka', (120, 30, 44), (214, 200, 180)),
                        ('scarf', (226, 200, 120), (180, 60, 50))]),
    'maya': dict(name='maya', skin=SKIN_PEACH, shirt=(150, 60, 230), sleeve=(150, 60, 230), pants=(70, 50, 110),
                 shoes=(240, 240, 250), face='smile', scale=0.72,
                 acc=[('hair', (92, 52, 34), 'long'), ('puffer', (150, 60, 230)), ('mittens', (255, 120, 190))]),
    'sams_dad': dict(name='sams_dad', skin=PALE, shirt=(70, 74, 80), sleeve=(70, 74, 80), pants=(60, 58, 54),
                     shoes=PALE, face='gentle_smile', alive=False, barefoot=True,
                     acc=[('hair', (90, 80, 70), 'short'), ('vest', (255, 106, 16)), ('moustache', (90, 80, 70))]),
    'pete': dict(name='pete', skin=PALE, shirt=(96, 84, 70), sleeve=(96, 84, 70), pants=(70, 66, 60), shoes=PALE,
                 face='blank_stare', alive=False, barefoot=True,
                 acc=[('hair', (224, 224, 228), 'bald'), ('beard', (224, 224, 228)), ('jacket', (96, 84, 70))]),
    'miller_a': dict(name='miller_a', skin=PALE, shirt=(60, 90, 120), sleeve=(60, 90, 120), pants=DENIM, shoes=PALE,
                     face='unblinking', alive=False, barefoot=True,
                     acc=[('hair', (200, 160, 80), 'short'), ('jacket', (60, 90, 120))]),
    'rookie': dict(name='rookie', skin=SKIN_BROWN, shirt=(200, 186, 40), sleeve=(200, 186, 40), pants=(60, 60, 66),
                   shoes=BOOT, face='panic', scale=0.85,
                   acc=[('hardhat', (240, 220, 40)), ('jacket', (200, 186, 40))]),
    'silhouette': dict(name='silhouette', skin=(30, 32, 40), shirt=(22, 24, 30), sleeve=(22, 24, 30),
                       pants=(18, 20, 26), shoes=(30, 32, 40), face='blank_stare', alive=False, barefoot=True, acc=[]),
}
STYLES['miller_b'] = dict(STYLES['miller_a'], name='miller_b')
STYLES['graves_mimic'] = dict(STYLES['graves'], name='graves_mimic', face='mimic_grin', alive=False, barefoot=True)
STYLES['sam_mimic_free'] = dict(STYLES['sam'], name='sam_mimic_free')

_WORKER = [((120, 70, 40), (240, 200, 40), SKIN), ((60, 70, 90), (240, 120, 20), SKIN_BROWN),
           ((90, 30, 30), (230, 230, 230), SKIN_TAN), ((50, 80, 60), (240, 200, 40), SKIN_DARK),
           ((100, 90, 70), (230, 90, 30), SKIN_PEACH), ((40, 50, 70), (240, 200, 40), SKIN_TAN)]
for i, (coat, hat, skin) in enumerate(_WORKER, 1):
    STYLES['worker%d' % i] = dict(name='worker%d' % i, skin=skin, shirt=coat, sleeve=coat, pants=DARK_PANTS,
                                  shoes=BOOT, face='flat',
                                  acc=[('parka', coat, (180, 170, 150)), ('hardhat', hat) if i % 2 else ('beanie', hat),
                                       ('gloves', (70, 60, 50))])
WORKERS = ['worker%d' % i for i in range(1, 7)]
MIMICS = ['sams_dad', 'pete', 'miller_a', 'miller_b', 'graves_mimic', 'silhouette']


def variant(key, **kw):
    """Copy of a style with overrides, e.g. variant('noah', name='noah2', face='panic')."""
    d = dict(STYLES[key]); d.update(kw)
    return d


def style_of(s):
    if isinstance(s, str):
        if s not in STYLES:
            raise KeyError('unknown cast key %r (have %s)' % (s, ', '.join(sorted(STYLES))))
        return STYLES[s]
    return s
