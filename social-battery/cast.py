"""cast.py - style dicts for every on-screen character (consumed by avatar.avatar_items).

STYLES keys: milo, milo_pack, vince, grandma, tbkid, neighbor, town1..town8.

Style keys (all optional except skin/shirt/sleeve/pants/shoes/hair):
    name, skin, shirt (torso colour), sleeve (arm colour; hands are skin), pants (leg colour), shoes,
    sole (sneaker sole colour), shoe_kind ('sneaker' | 'plain'), feet ('bare' -> skin feet, no shoes),
    pants_len (2 = full, else split with 'lower'), lower,
    hair {'color', 'blocks'}: blocks relative to the head centre (head top +0.6, face toward +Z):
        {'k':'box','s':size,'p':pos,'r':(yaw,pitch,roll),'c':colour|None} or {'k':'sphere','r':radius,'p','c'},
    stripes (list of colours: 3D varsity bands near each cuff), shoulder_pad (colour),
    torso_pat / arm_pat / leg_pat: lists of printed features (see avatar._torso_feature/_limb_feature):
        ('hoodie', strings, pocket) ('varsity', col) ('jacket', lapel, inner) ('chain', col)
        ('cardigan', edge, button, collar) ('robe', trim, chest) ('belt', col, y, knot) ('overalls', denim, button)
        ('vest', vest, diamond, tie) ('collar', col) ('logo', 'star'|'heart'|'bolt'|'number', col[, n])
        ('apron', col) ('band', col, y, h) ('stripes', col, period, width) ('dots', col, r, spacing)
        ('flowers', petal, centre, r, spacing) ('plaid', col, period) ('cuff', col) ('seam', col) ('hem', col, y, h)
    hood (colour: hood block on the upper back + neck band), skirt {'color','top','bottom','flare','pat','hem'}
        (a long skirt / robe / dress block hanging from the hips; follows the mean leg swing),
    face (default expression), scale (body scale), head_scale (head size about the neck),
    boots (None | 'iron' | 'gold'), backpack (bool), shades (bool), glasses ('round'), moustache (colour).
"""

SKIN = (250, 222, 190)        # pale cream
SKIN_PEACH = (246, 204, 168)
SKIN_TAN = (222, 172, 126)
SKIN_BROWN = (176, 118, 78)
SKIN_DARK = (120, 76, 50)
SKIN_ROSY = (248, 210, 190)


def B(s, p, r=(0, 0, 0), c=None):
    return {'k': 'box', 's': s, 'p': p, 'r': r, 'c': c}


def S(radius, p, c=None):
    return {'k': 'sphere', 'r': radius, 'p': p, 'c': c}


# --------------------------------------------------------------------------- Milo
CARAMEL = (176, 106, 50)
CARAMEL_HI = (222, 152, 78)
MILO = {
    'name': 'milo', 'skin': SKIN,
    'hair': {'color': CARAMEL, 'blocks': [                                  # messy layered caramel mop
        B((1.38, 0.4, 1.38), (0, 0.6, -0.02)),                                 # cap
        B((1.32, 0.96, 0.4), (0, 0.16, -0.5)),                                 # back
        B((0.3, 0.72, 1.1), (-0.6, 0.22, -0.08), (0, 0, 6)),                   # sides
        B((0.3, 0.72, 1.1), (0.6, 0.22, -0.08), (0, 0, -6)),
        B((0.5, 0.36, 0.34), (-0.4, 0.6, 0.48), (10, -12, 26)),                 # layered bangs, sweeping
        B((0.5, 0.36, 0.34), (-0.02, 0.6, 0.52), (0, -14, 14), CARAMEL_HI),
        B((0.46, 0.34, 0.34), (0.38, 0.6, 0.5), (-10, -12, 4)),
        B((0.3, 0.4, 0.3), (0.6, 0.42, 0.42), (-20, 0, -14), CARAMEL_HI),
        B((0.5, 0.36, 0.5), (-0.3, 0.86, 0.12), (24, 0, 20), CARAMEL_HI),       # messy top tufts
        B((0.46, 0.36, 0.46), (0.26, 0.88, -0.12), (-30, 0, -22)),
        B((0.4, 0.32, 0.44), (-0.12, 0.84, -0.46), (10, -26, 8), CARAMEL_HI),
        B((0.34, 0.3, 0.36), (0.42, 0.78, 0.3), (40, 0, -34)),
    ]},
    'shirt': (226, 40, 52), 'sleeve': (250, 250, 250), 'stripes': [(226, 40, 52), (226, 40, 52)],
    'torso_pat': [('hoodie', (255, 255, 255), (200, 30, 44)), ('band', (190, 26, 40), 0.0, 0.14)],
    'arm_pat': [('cuff', (226, 40, 52))],
    'hood': (210, 34, 46),
    'pants': (44, 70, 150), 'leg_pat': [('seam', (90, 120, 200)), ('pocket', (90, 120, 200))],
    'pants_len': 2.0, 'lower': (44, 70, 150),
    'shoes': (250, 250, 250), 'sole': (226, 40, 52), 'face': 'neutral',
}
MILO_PACK = dict(MILO, name='milo_pack', backpack=True)

# --------------------------------------------------------------------------- Vince
SILVER = (214, 220, 234)
SILVER_HI = (246, 248, 255)
SILVER_SH = (160, 168, 192)
VINCE = {
    'name': 'vince', 'skin': (250, 226, 200),
    'hair': {'color': SILVER, 'blocks': [                                  # slick swept-back, widow's peak
        B((1.3, 0.2, 1.28), (0, 0.64, -0.08), (0, 0, 0), SILVER),              # thin cap
        B((0.74, 0.22, 0.9), (-0.3, 0.72, 0.12), (-16, 22, 0), SILVER_HI),     # V-peak halves sloping back
        B((0.74, 0.22, 0.9), (0.3, 0.72, 0.12), (16, 22, 0), SILVER_HI),
        B((1.24, 0.3, 0.8), (0, 0.86, -0.3), (0, 16, 0), SILVER),              # crown rising toward the back
        B((1.1, 0.24, 0.44), (0, 0.9, -0.7), (0, 36, 0), SILVER_HI),           # tail flicks up at the back
        B((1.3, 0.84, 0.3), (0, 0.22, -0.56), (0, 0, 0), SILVER_SH),           # back
        B((0.12, 0.46, 0.84), (-0.64, 0.38, -0.2), (0, 0, 0), SILVER_SH),      # tight sides
        B((0.12, 0.46, 0.84), (0.64, 0.38, -0.2), (0, 0, 0), SILVER_SH),
        B((0.14, 0.05, 0.8), (-0.3, 0.84, 0.1), (-16, 22, 0), (255, 255, 255)),  # comb streaks
        B((0.14, 0.05, 0.8), (0.3, 0.84, 0.1), (16, 22, 0), (255, 255, 255)),
    ]},
    'shirt': (26, 26, 32), 'sleeve': (26, 26, 32),
    'torso_pat': [('jacket', (255, 200, 50), (250, 250, 250)), ('chain', (255, 206, 60))],
    'arm_pat': [('cuff', (255, 200, 50))],
    'shoulder_pad': (255, 200, 50),
    'pants': (30, 30, 38), 'leg_pat': [('seam', (255, 200, 50))], 'pants_len': 2.0, 'lower': (30, 30, 38),
    'shoes': (30, 30, 38), 'face': 'smug', 'shades': True, 'boots': 'gold',
}

# --------------------------------------------------------------------------- Grandma
WHITE_HAIR = (244, 244, 250)
WHITE_HAIR_SH = (214, 214, 228)
GRANDMA = {
    'name': 'grandma', 'skin': (246, 218, 196), 'scale': 0.94,
    'hair': {'color': WHITE_HAIR, 'blocks': [
        S(0.6, (0, 0.38, -0.08)),                                              # soft rounded crown
        S(0.36, (-0.5, 0.46, 0.18)), S(0.36, (0.5, 0.46, 0.18)),                # soft side puffs
        S(0.34, (-0.48, 0.42, -0.28)), S(0.34, (0.48, 0.42, -0.28)),
        S(0.44, (-0.3, 0.28, -0.34), WHITE_HAIR_SH), S(0.44, (0.3, 0.28, -0.34), WHITE_HAIR_SH),
        S(0.46, (0, 0.44, -0.4)), S(0.4, (0, 0.62, -0.1)),
        S(0.44, (0, 1.12, -0.12)),                                            # big bun on top
        B((0.62, 0.12, 0.62), (0, 0.8, -0.12), (0, 0, 0), (170, 110, 200)),     # lilac bun ribbon
        S(0.14, (0.42, 0.86, 0.22), (255, 120, 170)),                           # tiny flower pin
    ]},
    'shirt': (128, 64, 170), 'sleeve': (128, 64, 170),
    'torso_pat': [('flowers', (240, 180, 240), (255, 220, 80), 0.07, 0.42),
                  ('cardigan', (100, 46, 140), (255, 240, 200), (255, 255, 255))],
    'arm_pat': [('flowers', (240, 180, 240), (255, 220, 80), 0.07, 0.42), ('cuff', (100, 46, 140))],
    'pants': (176, 164, 196), 'pants_len': 2.0, 'lower': (176, 164, 196),
    'skirt': {'color': (176, 164, 196), 'top': 2.2, 'bottom': 0.42, 'flare': 0.16,
              'hem': [('hem', (140, 126, 166), 0.0, 0.12)]},
    'shoes': (96, 64, 50), 'shoe_kind': 'plain',
    'glasses': 'round', 'face': 'stern',
}

# --------------------------------------------------------------------------- Toothbrush Kid
BLOND = (250, 214, 92)
BLOND_HI = (255, 238, 150)
PJ = (166, 210, 250)
PJ_STRIPE = (60, 120, 220)
TBKID = {
    'name': 'tbkid', 'skin': SKIN_PEACH, 'scale': 0.85, 'head_scale': 1.12,
    'hair': {'color': BLOND, 'blocks': [
        B((1.38, 0.44, 1.38), (0, 0.6, -0.02)),
        B((1.3, 0.86, 0.42), (0, 0.2, -0.5)),
        B((0.32, 0.6, 1.1), (-0.6, 0.3, -0.06), (0, 0, 10)),
        B((0.32, 0.6, 1.1), (0.6, 0.3, -0.06), (0, 0, -10)),
        B((0.46, 0.38, 0.46), (-0.4, 0.72, 0.42), (30, -24, 30), BLOND_HI),   # bedhead spikes
        B((0.44, 0.36, 0.44), (0.12, 0.72, 0.48), (-10, -30, -10)),
        B((0.4, 0.34, 0.4), (0.48, 0.68, 0.44), (-30, -20, -30), BLOND_HI),
        B((0.5, 0.5, 0.36), (0.08, 0.94, -0.1), (40, 0, 36)),
        B((0.44, 0.5, 0.34), (-0.42, 0.9, -0.24), (-20, 0, -40), BLOND_HI),
        B((0.38, 0.44, 0.34), (0.5, 0.86, -0.3), (20, 20, -44)),
    ]},
    'shirt': PJ, 'sleeve': PJ, 'pants': PJ,
    'torso_pat': [('stripes', PJ_STRIPE, 0.36, 0.12), ('collar', (255, 255, 255)),
                  ('band', PJ_STRIPE, 0.0, 0.08)],
    'arm_pat': [('stripes', PJ_STRIPE, 0.36, 0.12)],
    'leg_pat': [('stripes', PJ_STRIPE, 0.36, 0.12)],
    'pants_len': 2.0, 'lower': PJ, 'shoes': SKIN_PEACH, 'feet': 'bare', 'face': 'bored',
}

# --------------------------------------------------------------------------- Neighbour
ROBE = (244, 140, 60)
ROBE_TRIM = (255, 232, 200)
NEIGHBOR = {
    'name': 'neighbor', 'skin': SKIN_ROSY,
    'hair': {'color': (120, 96, 80), 'blocks': [                              # bald top, side + back fringe
        B((0.26, 0.56, 0.9), (-0.6, 0.04, -0.12)),
        B((0.26, 0.56, 0.9), (0.6, 0.04, -0.12)),
        B((1.24, 0.5, 0.3), (0, 0.02, -0.54)),
        B((0.2, 0.2, 0.3), (-0.66, 0.36, 0.0), (0, 0, 30)),                    # fluffy tufts
        B((0.2, 0.2, 0.3), (0.66, 0.36, 0.0), (0, 0, -30)),
    ]},
    'moustache': (110, 80, 62),
    'shirt': ROBE, 'sleeve': ROBE,
    'torso_pat': [('dots', (255, 168, 96), 0.035, 0.16), ('robe', ROBE_TRIM, SKIN_ROSY),
                  ('belt', ROBE_TRIM, 0.12, True)],
    'arm_pat': [('dots', (255, 168, 96), 0.035, 0.16), ('cuff', ROBE_TRIM)],
    'pants': SKIN_ROSY, 'pants_len': 2.0, 'lower': SKIN_ROSY,
    'skirt': {'color': ROBE, 'top': 2.22, 'bottom': 0.95, 'flare': 0.12,
              'pat': [('dots', (255, 168, 96), 0.035, 0.16)], 'hem': [('hem', ROBE_TRIM, 0.0, 0.14)]},
    'shoes': SKIN_ROSY, 'feet': 'bare', 'face': 'smug', 'scale': 1.02,
}

# --------------------------------------------------------------------------- townspeople (all iron boots)
TOWN1 = {   # sunny woman: afro puffs, yellow sundress with white flowers
    'name': 'town1', 'skin': SKIN_DARK,
    'hair': {'color': (40, 26, 22), 'blocks': [
        S(0.62, (0, 0.62, -0.12)), S(0.5, (-0.5, 0.5, -0.2)), S(0.5, (0.5, 0.5, -0.2)),   # big round afro
        S(0.48, (0, 0.5, -0.52)), S(0.44, (-0.56, 0.2, -0.36)), S(0.44, (0.56, 0.2, -0.36)),
        S(0.42, (-0.3, 0.86, 0.12)), S(0.42, (0.3, 0.86, 0.12)), S(0.4, (0, 0.96, -0.3)),
        B((1.3, 0.16, 0.24), (0, 0.6, 0.56), (0, -8, 0), (255, 90, 150)),          # pink headband
    ]},
    'shirt': (255, 206, 40), 'sleeve': SKIN_DARK,
    'torso_pat': [('flowers', (255, 255, 255), (255, 140, 40), 0.08, 0.5), ('belt', (255, 120, 150), 0.0, False)],
    'arm_pat': [('band', (255, 206, 40), 1.55, 0.45)],
    'pants': SKIN_DARK, 'pants_len': 2.0, 'lower': SKIN_DARK, 'shoes': (255, 120, 150),
    'skirt': {'color': (255, 206, 40), 'top': 2.2, 'bottom': 0.78, 'flare': 0.22,
              'pat': [('flowers', (255, 255, 255), (255, 140, 40), 0.08, 0.5)]},
    'boots': 'iron', 'face': 'panic',
}
TOWN2 = {   # older gent: grey hair + glasses-free moustache, green sweater vest, tie
    'name': 'town2', 'skin': SKIN_PEACH,
    'hair': {'color': (176, 176, 184), 'blocks': [
        B((1.34, 0.3, 1.34), (0, 0.6, -0.04)),
        B((1.28, 0.7, 0.36), (0, 0.18, -0.5)),
        B((0.26, 0.5, 0.9), (-0.6, 0.2, -0.1)), B((0.26, 0.5, 0.9), (0.6, 0.2, -0.1)),
        B((0.9, 0.2, 0.5), (-0.1, 0.74, 0.16), (0, 0, 10)),
    ]},
    'moustache': (150, 150, 160),
    'shirt': (250, 250, 250), 'sleeve': (250, 250, 250),
    'torso_pat': [('vest', (60, 160, 90), (240, 210, 80), (200, 40, 50))],
    'pants': (140, 100, 64), 'pants_len': 2.0, 'lower': (140, 100, 64), 'shoes': (80, 50, 34),
    'boots': 'iron', 'face': 'shocked',
}
TOWN3 = {   # kid with a backwards red cap, orange tee with a star, blue shorts
    'name': 'town3', 'skin': SKIN_TAN, 'scale': 0.86, 'head_scale': 1.1,
    'hair': {'color': (60, 36, 24), 'blocks': [
        B((1.34, 0.36, 1.34), (0, 0.6, 0), (0, 0, 0), (230, 40, 40)),             # cap
        B((1.0, 0.1, 0.7), (0, 0.5, -0.86), (0, 0, 0), (230, 40, 40)),             # brim (backwards)
        B((0.24, 0.24, 0.24), (0, 0.84, 0), (0, 0, 0), (255, 255, 255)),
        B((0.26, 0.4, 0.8), (-0.6, 0.24, 0.0)), B((0.26, 0.4, 0.8), (0.6, 0.24, 0.0)),
        B((0.8, 0.14, 0.2), (0, 0.42, 0.62), (0, 0, 0)),
    ]},
    'shirt': (255, 140, 40), 'sleeve': (255, 140, 40), 'torso_pat': [('logo', 'star', (255, 240, 90))],
    'pants': (50, 110, 230), 'pants_len': 0.9, 'lower': SKIN_TAN, 'shoes': (250, 250, 250),
    'boots': 'iron', 'face': 'smile_big',
}
TOWN4 = {   # woman: long black ponytail, pink hoodie, purple pants
    'name': 'town4', 'skin': SKIN_TAN,
    'hair': {'color': (30, 26, 34), 'blocks': [
        B((1.36, 0.42, 1.36), (0, 0.58, 0)),
        B((1.3, 0.8, 0.4), (0, 0.2, -0.5)),
        B((0.26, 0.6, 0.9), (-0.6, 0.24, -0.1)), B((0.26, 0.6, 0.9), (0.6, 0.24, -0.1)),
        B((1.1, 0.24, 0.3), (0.12, 0.66, 0.52), (0, -14, -8)),
        B((0.4, 1.1, 0.4), (0, 0.4, -0.9), (0, 22, 0)),                             # ponytail
        B((0.3, 0.16, 0.3), (0, 0.86, -0.78), (0, 0, 0), (255, 220, 60)),          # hair tie
    ]},
    'shirt': (255, 110, 170), 'sleeve': (255, 110, 170),
    'torso_pat': [('hoodie', (255, 255, 255), (240, 80, 150))], 'hood': (240, 90, 156),
    'pants': (110, 70, 190), 'pants_len': 2.0, 'lower': (110, 70, 190), 'shoes': (250, 250, 250),
    'boots': 'iron', 'face': 'talk',
}
TOWN5 = {   # big farmer: short black hair, denim overalls over a red plaid shirt, straw-yellow cap
    'name': 'town5', 'skin': SKIN_BROWN, 'scale': 1.06,
    'hair': {'color': (30, 22, 20), 'blocks': [
        B((1.36, 0.3, 1.36), (0, 0.6, 0), (0, 0, 0), (240, 196, 70)),             # cap
        B((1.0, 0.1, 0.56), (0, 0.48, 0.84), (0, 0, 0), (240, 196, 70)),            # brim forward
        B((0.26, 0.4, 0.9), (-0.6, 0.24, -0.1)), B((0.26, 0.4, 0.9), (0.6, 0.24, -0.1)),
        B((1.28, 0.5, 0.3), (0, 0.24, -0.54)),
    ]},
    'shirt': (220, 50, 50), 'sleeve': (220, 50, 50),
    'torso_pat': [('plaid', (120, 20, 30), 0.34), ('overalls', (60, 100, 190), (255, 210, 60))],
    'arm_pat': [('plaid', (120, 20, 30), 0.34)],
    'pants': (60, 100, 190), 'pants_len': 2.0, 'lower': (60, 100, 190), 'shoes': (90, 60, 40),
    'boots': 'iron', 'face': 'happy',
}
TOWN6 = {   # teen girl: ginger pigtails, green-white striped tee, white skirt
    'name': 'town6', 'skin': (252, 226, 206),
    'hair': {'color': (236, 110, 40), 'blocks': [
        B((1.36, 0.42, 1.36), (0, 0.58, 0)),
        B((1.3, 0.8, 0.4), (0, 0.2, -0.5)),
        B((1.16, 0.26, 0.3), (0, 0.62, 0.52), (0, -10, 0)),
        B((0.36, 0.8, 0.36), (-0.82, 0.0, -0.1), (0, 0, -16)),                     # pigtails
        B((0.36, 0.8, 0.36), (0.82, 0.0, -0.1), (0, 0, 16)),
        B((0.3, 0.14, 0.3), (-0.76, 0.42, -0.1), (0, 0, 0), (120, 220, 120)),
        B((0.3, 0.14, 0.3), (0.76, 0.42, -0.1), (0, 0, 0), (120, 220, 120)),
    ]},
    'shirt': (250, 250, 250), 'sleeve': (250, 250, 250),
    'torso_pat': [('stripes', (70, 200, 110), 0.32, 0.14)], 'arm_pat': [('stripes', (70, 200, 110), 0.32, 0.14)],
    'pants': (252, 226, 206), 'pants_len': 2.0, 'lower': (252, 226, 206), 'shoes': (70, 200, 110),
    'skirt': {'color': (90, 90, 200), 'top': 2.18, 'bottom': 1.1, 'flare': 0.2},
    'boots': 'iron', 'face': 'laugh', 'scale': 0.94,
}
TOWN7 = {   # granny-aged lady: grey curls, teal beanie, purple raincoat... (bright orange coat)
    'name': 'town7', 'skin': (150, 96, 64),
    'hair': {'color': (200, 200, 206), 'blocks': [
        S(0.3, (-0.5, 0.34, 0.1)), S(0.3, (0.5, 0.34, 0.1)), S(0.3, (-0.46, 0.3, -0.36)),
        S(0.3, (0.46, 0.3, -0.36)), S(0.3, (0, 0.3, -0.56)),
        B((1.4, 0.56, 1.4), (0, 0.66, -0.02), (0, 0, 0), (255, 90, 160)),          # beanie
        B((1.44, 0.18, 1.44), (0, 0.42, -0.02), (0, 0, 0), (220, 50, 120)),
        S(0.22, (0, 1.04, 0), (255, 255, 255)),
    ]},
    'shirt': (52, 96, 216), 'sleeve': (52, 96, 216),
    'torso_pat': [('cardigan', (30, 60, 160), (255, 255, 255), None)],
    'pants': (70, 60, 90), 'pants_len': 2.0, 'lower': (70, 60, 90), 'shoes': (40, 40, 50),
    'boots': 'iron', 'face': 'zen',
}
TOWN8 = {   # dad: blond quiff, cyan polo, khaki shorts
    'name': 'town8', 'skin': SKIN,
    'hair': {'color': (240, 196, 110), 'blocks': [
        B((1.34, 0.36, 1.34), (0, 0.58, -0.04)),
        B((1.28, 0.7, 0.36), (0, 0.2, -0.5)),
        B((0.26, 0.4, 0.9), (-0.6, 0.26, -0.1)), B((0.26, 0.4, 0.9), (0.6, 0.26, -0.1)),
        B((1.0, 0.5, 0.6), (0, 0.86, 0.26), (0, -24, 0)),                           # quiff
    ]},
    'shirt': (40, 200, 230), 'sleeve': (40, 200, 230),
    'torso_pat': [('collar', (255, 255, 255)), ('logo', 'number', (255, 80, 60), 7)],
    'pants': (200, 176, 120), 'pants_len': 1.0, 'lower': SKIN, 'shoes': (60, 60, 70),
    'boots': 'iron', 'face': 'wave_smile', 'scale': 1.02,
}

STYLES = {
    'milo': MILO, 'milo_pack': MILO_PACK, 'vince': VINCE, 'grandma': GRANDMA, 'tbkid': TBKID,
    'neighbor': NEIGHBOR,
    'town1': TOWN1, 'town2': TOWN2, 'town3': TOWN3, 'town4': TOWN4,
    'town5': TOWN5, 'town6': TOWN6, 'town7': TOWN7, 'town8': TOWN8,
}
