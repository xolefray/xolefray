"""world.py - director-owned shared world: standard looks and standard placements, so every act matches.

    from world import look, W, town_sky, kid_cloud_items
    fr = {'cam': cam, 'items': items, **look('day', center=subject_feet, radius=30)}

look(name, center=None, radius=30, strength=None, **override) -> {'sky','light','post','fog','shadows'}
    names: 'day', 'gold', 'night', 'space', 'room', 'hall' (school hallway interior, from set_school.HALL_LOOK),
           'yard' (sunny school courtyard = 'day'), 'yard_late' (S15: slightly warm late afternoon).  Override any key, e.g. look('day', post={...}) or shadows=None.
    blend(look_a, look_b, k) -> blended look (sky/light/post/fog via set_sky.mix; shadows from a if k<0.5 else b).
W: standard world placements (world xyz) used by more than one shot.
town_sky(mansion=True, layers=(0,1,2)) -> cached items: the white cloud layers over the town (+ Vince's mansion).
gold_sky_layers() -> cached items: the two golden cloud layers at y 160 / 250.
kid_cloud_items() -> the Toothbrush Kid's home cloud (S01 and S18 use the same one).
nocast(items) -> copies with 'cast': False (use it on any extra set_sky.cloud(...) you add yourself).
"""
import set_sky as S

_LOOKS = {
    'day':   (S.SKY_DAY, S.LIGHT_DAY, S.POST_DAY, S.FOG_DAY, 0.36),
    'gold':  (S.SKY_GOLD, S.LIGHT_GOLD, S.POST_GOLD, S.FOG_GOLD, 0.38),
    'night': (S.SKY_NIGHT, S.LIGHT_NIGHT, S.POST_NIGHT, None, 0.30),
    'space': (S.SKY_SPACE, S.LIGHT_SPACE, S.POST_SPACE, S.FOG_SPACE, 0.34),
}


def look(name, center=None, radius=30, strength=None, **override):
    if name in ('shop', 'storm', 'twilight'):
        if name == 'shop':
            import set_shop as SH
            L = SH.SHOP_LOOK
            d = {k: (dict(v) if isinstance(v, dict) else v) for k, v in L.items()}
            sh = dict(d.get('shadows') or {})
            if strength is not None:
                sh['strength'] = strength
            if center is not None:
                sh['center'] = tuple(center)
            if radius != 30 or 'radius' not in sh:
                sh['radius'] = radius
            d['shadows'] = sh
        else:
            import set_storm as ST
            d = ST.storm_look(1.0, center=center, radius=radius) if name == 'storm' else ST.twilight_look(center=center, radius=radius)
            if strength is not None and d.get('shadows'):
                d['shadows'] = dict(d['shadows'], strength=strength)
    elif name == 'hall':
        import set_school as H
        L = H.HALL_LOOK
        d = {k: (dict(v) if isinstance(v, dict) else v) for k, v in L.items()}
        sh = dict(d.get('shadows') or {})
        if strength is not None:
            sh['strength'] = strength
        if center is not None:
            sh['center'] = tuple(center)
        if radius != 30 or 'radius' not in sh:
            sh['radius'] = radius
        d['shadows'] = sh
    elif name in ('yard', 'yard_late'):
        if name == 'yard_late':
            import set_yard as Y
            d = Y.look_final(center=center, radius=radius)
        else:
            d = look('day', center=center, radius=radius, strength=strength)
    elif name == 'room':
        import set_bedroom as B
        d = {'sky': (150, 200, 245), 'light': dict(B.ROOM_LIGHT), 'post': dict(S.POST_DAY),
             'shadows': {'strength': 0.30 if strength is None else strength, 'center': (0, 3, -1), 'radius': 16}}
    else:
        sky, light, post, fog, st = _LOOKS[name]
        d = {'sky': dict(sky), 'light': dict(light), 'post': dict(post)}
        if fog:
            d['fog'] = dict(fog)
        sh = {'strength': st if strength is None else strength, 'radius': radius}
        if center is not None:
            sh['center'] = tuple(center)
        d['shadows'] = sh
    for k, v in override.items():
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    return d


def blend(a, b, k):
    k = max(0.0, min(1.0, k))
    out = {}
    for key in ('sky', 'light', 'post', 'fog'):
        if key in a and key in b:
            out[key] = S.mix(a[key], b[key], k)
        elif key in (a if k < 0.5 else b):
            out[key] = (a if k < 0.5 else b)[key]
    src = a if k < 0.5 else b
    if 'shadows' in src:
        out['shadows'] = src['shadows']
    return out


SW = S.STANDARD_WORLD
W = {
    'mansion': SW['mansion_pos'],            # Vince's floating mansion (lawn-top centre); S05, S06 b4
    'island': SW['island_pos'],              # golden cloud island (surface y = 400); S10, S12-S16
    'blimp': SW['blimp_pos'],                # S09
    'storm': SW['storm_pos'],                # S09
    'moon_night': SW['moon_night'],          # ((x,y,z), radius)  S03 b3
    'moon_day': SW['moon_day'],              # ((x,y,z), radius)  S17 b4
    'loot_center': SW['loot_center'], 'loot_size': SW['loot_size'],   # S02 b2 (props.loot_field)
    'kid': (-14.0, 66.0, -46.0),             # Toothbrush Kid's feet when floating by his cloud (S01 b2-b5, S18)
    'kid_cloud': (-21.5, 62.5, -49.0),       # base centre of his cloud (to his screen-left, slightly behind)
}

_C = {}


def _nocast(items):
    """Clouds never cast shadow-map shadows (they would darken the town and the characters)."""
    return [dict(i, cast=False) for i in items]


def town_sky(mansion=True, layers=(0, 1, 2)):
    key = (mansion, tuple(layers))
    if key not in _C:
        items = []
        for i in layers:
            L = SW['cloud_layers_town'][i]
            items += _nocast(S.cloud_layer(L['y'], L['seed'], L['area'], L['n'], size=L.get('size', (1.0, 1.8))))
        if mansion:
            items += S.mansion_items(W['mansion'])
        _C[key] = items
    return _C[key]


def gold_sky_layers():
    if 'gold' not in _C:
        items = []
        for L in SW['cloud_layers_gold']:
            items += _nocast(S.cloud_layer(L['y'], L['seed'], L['area'], L['n'], tint=L['tint'], size=L['size']))
        _C['gold'] = items
    return _C['gold']


def kid_cloud_items():
    if 'kid' not in _C:
        _C['kid'] = _nocast(S.cloud(W['kid_cloud'], size=1.25, seed=7) + S.cloud((-4.0, 71.0, -60.0), size=0.9, seed=11))
    return _C['kid']


nocast = _nocast


# ---------------------------------------------------------------- Social Battery film: shared placements
# The box stops (S07), Kevin rips it off (S08), the birthday ambush (S09) and the singing ring (S10) ALL happen
# at this one spot in the lobby, 6.5 units in front of the glass exit doors (doors at z = -104).
AMBUSH = (0.0, 0.0, -97.5)       # Milo's feet (faces the doors: yaw 180; turn him toward the camera as needed)
AMBUSH_YAW = 180.0
KEVIN_SPOT = (2.6, 0.0, -97.0)   # Kevin beside him (on Milo's left = world +X)
KEVIN_YAW = -165.0


def singers():
    """-> [(pos, yaw)] x 20: set_school.HALL['singers'] shifted so the ring is centred on AMBUSH (open toward the doors)."""
    import set_school as H
    a = H.HALL['ambush']
    d = (AMBUSH[0] - a[0], 0.0, AMBUSH[2] - a[2])
    ys = H.HALL['yaw']['singers']
    return [((p[0] + d[0], p[1], p[2] + d[2]), ys[i]) for i, p in enumerate(H.HALL['singers'])]


# ---------------------------------------------------------------- Pirate Token film: shared cast + placements
# look('shop') = set_shop.SHOP_LOOK, look('storm') = inside the purple storm (day), look('twilight') = S07-S09.
GUY = 'blondie'                              # "that guy" in S01 (face 'deadpan', never 'off')
GUY_SQUAD = ('stu1', 'stu5', 'stu8')         # his teammates getting jumped
SQUAD = ('carry1', 'stu6', 'stu10')          # Milo's squad (helmets + pickaxes in S02, S06, S07)
RICH = 'vince'
PILE_C = (1.0, 0.0, -5.6)                    # S05: centre of the chest mountain on Milo's front lawn (radius 6)


# =========================================================================== "Everything Stops at 99%" (film 9)
import json as _json, os as _os
_ENV = None


def _meme():
    global _ENV
    if _ENV is None:
        p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'audio', 'meme_env.json')
        try:
            with open(p) as f:
                _ENV = _json.load(f)
        except (OSError, ValueError):
            _ENV = {'fps': 30, 'env': [], 'drops': []}
    return _ENV


def yell(g):
    """Mouth-open amount 0..1 at global time g: loudness of the meme clip ("AH! Almost, almost, almost!") during
    the three drops, 0 elsewhere. Pure function of g (linear interpolation of audio/meme_env.json)."""
    d = _meme()
    env = d['env']
    x = g * d.get('fps', 30)
    i = int(x)
    if i < 0 or i >= len(env) - 1:
        return 0.0
    k = x - i
    return float(env[i] * (1 - k) + env[i + 1] * k)


# ---- lip sync for the meme clip (v3, Brian: "make the mouths match").  Syllable boundaries measured from the clip
# itself (20 ms band energies: vowels = low/mid band, M = mid-band dip, ST = high-band hiss), seconds from the clip
# start: (start, mouth kind, open amount at start, open amount at end).  The mouth leads the sound by LIP_LEAD.
LIP_LEAD = 0.03
_LIPS = (
    (1.00, 'lip_ah', 1.00, 0.90),        # AH!  (0.93 s scream)
    (1.93, 'lip_ah', 0.80, 0.55),        # AL-
    (2.13, 'lip_m', 0.0, 0.0),           # -M-
    (2.20, 'lip_o', 1.00, 0.60),         # -O-
    (2.42, 'lip_s', 0.0, 0.0),           # -ST
    (2.57, 'lip_ah', 0.80, 0.55),        # AL-
    (2.73, 'lip_m', 0.0, 0.0),
    (2.80, 'lip_o', 1.00, 0.60),
    (3.03, 'lip_s', 0.0, 0.0),
    (3.15, 'lip_ah', 0.80, 0.55),        # AL-
    (3.27, 'lip_m', 0.0, 0.0),
    (3.35, 'lip_o', 1.00, 0.60),
    (3.53, 'lip_s', 0.0, 0.0),
    (3.68, 'lip_m', 0.0, 0.0),           # the last word is over: mouth shut to the end of the clip
    (3.80, None, 0.0, 0.0),
)


def viseme(g):
    """(mouth kind, open amount) for the clip syllable sounding at global time g, or None outside the yelled words."""
    for d in _meme().get('drops', []):
        u = g - d['start'] + LIP_LEAD
        if _LIPS[0][0] <= u < _LIPS[-1][0]:
            for (t0, kind, a0, a1), nxt in zip(_LIPS, _LIPS[1:]):
                if t0 <= u < nxt[0]:
                    k = (u - t0) / (nxt[0] - t0)
                    return kind, a0 + (a1 - a0) * k
    return None


def yell_face(g, open_='scream', shut='strain', th=0.38):
    """Face name for a character yelling the meme clip: the lip-sync mouth for the syllable sounding at g
    ('lip_ah' / 'lip_m' / 'lip_o' / 'lip_s', same eyes throughout); outside the words `shut` (or `open_` if loud)."""
    v = viseme(g)
    if v:
        return v[0]
    return open_ if yell(g) >= th else shut


def yell_mouth(g):
    """Mouth-open amount 0..1 to pass as pose['mouth'] with yell_face(g) (None outside the yelled words)."""
    v = viseme(g)
    return v[1] if v else None


def yell_shake(g, amp=1.0, f=23.0):
    """Small deterministic tremble (dx, dy) scaled by the yell loudness, for bodies / cameras during a drop."""
    import math
    a = amp * (0.35 + 0.65 * yell(g))
    return (a * math.sin(g * f * 6.283), a * math.sin(g * f * 6.283 * 1.31 + 1.7))
