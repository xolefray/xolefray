"""cast.py - style dicts for every character of "Apartment 4B". Avatar(key) in rig.py builds one.

Style keys: name, skin, shirt, sleeve, pants, shoes, shoe_r / shoe_l (per-foot colour), sock_r / sock_l (True: that
foot is a slimmer bare sock in its shoe colour), hand (default skin), face (default face), scale, alive (False = mimic:
no breath), barefoot, acc (list of accessory tuples, see rig.ACC).

KEYS
  leo            narrator: dark gray hoodie, jeans, dark sneakers, messy dark hair. Default face 'tired'.
  leo_pack       same + navy backpack (S03-S04).
  daniel_real    S01-S02: tan cardigan, thick black glasses, ONE brown loafer (his RIGHT foot) + one bare gray
                 sock (LEFT foot). Default face 'panic_sweat'.
  daniel_mimic   S03 on: same man, pristine, BOTH loafers, default face 'warm_smile', never blinks (alive=False).
  daniel_hang    S13: the mimic with pale gray-white hands, default face 'ear_grin'. Use with rig.hang().
  silhouette     dark featureless figure (far-away / blackout stand-in).
"""

SKIN_LEO = (240, 202, 168)
SKIN_DAN = (236, 208, 178)
PALE = (222, 218, 212)

HOODIE = (66, 68, 76)
JEANS = (44, 54, 78)
SNEAKER = (36, 36, 42)
CARDIGAN = (198, 164, 112)
SLACKS = (92, 80, 66)
LOAFER = (112, 64, 34)
SOCK = (150, 150, 158)

STYLES = {
    'leo': dict(name='leo', skin=SKIN_LEO, shirt=HOODIE, sleeve=HOODIE, pants=JEANS, shoes=SNEAKER, face='tired',
                acc=[('hair', (48, 36, 30), 'messy'), ('hoodie', HOODIE), ('sneakers', (226, 226, 230))]),
    'daniel_real': dict(name='daniel_real', skin=SKIN_DAN, shirt=CARDIGAN, sleeve=CARDIGAN, pants=SLACKS,
                        shoes=LOAFER, shoe_l=SOCK, sock_l=True, face='panic_sweat',
                        acc=[('hair', (98, 64, 40), 'side_part'), ('cardigan', CARDIGAN), ('glasses', (16, 16, 18)),
                             ('loafers', (84, 46, 24), 'r')]),
    'silhouette': dict(name='silhouette', skin=(30, 32, 40), shirt=(22, 24, 30), sleeve=(22, 24, 30),
                       pants=(18, 20, 26), shoes=(30, 32, 40), face='dead_stare', alive=False, acc=[]),
}
STYLES['leo_pack'] = dict(STYLES['leo'], name='leo_pack',
                          acc=STYLES['leo']['acc'] + [('backpack', (44, 60, 92), None)])
STYLES['daniel_mimic'] = dict(STYLES['daniel_real'], name='daniel_mimic', shoe_l=LOAFER, sock_l=False,
                              face='warm_smile', alive=False,
                              acc=[('hair', (98, 64, 40), 'side_part'), ('cardigan', CARDIGAN),
                                   ('glasses', (16, 16, 18)), ('loafers', (84, 46, 24), 'rl')])
STYLES['daniel_hang'] = dict(STYLES['daniel_mimic'], name='daniel_hang', hand=PALE, face='ear_grin')

MIMICS = ['daniel_mimic', 'daniel_hang', 'silhouette']


def variant(key, **kw):
    """Copy of a style with overrides, e.g. variant('leo', name='leo2', face='panic')."""
    d = dict(STYLES[key]); d.update(kw)
    return d


def style_of(s):
    if isinstance(s, str):
        if s not in STYLES:
            raise KeyError('unknown cast key %r (have %s)' % (s, ', '.join(sorted(STYLES))))
        return STYLES[s]
    return s
