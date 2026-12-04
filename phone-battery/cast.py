"""cast.py - style dicts for every on-screen character (consumed by avatar.avatar_items).

STYLES keys: milo, milo_pack, vince, grandma, tbkid, neighbor, town1..town8.
            social-battery: maya, kevin, teacher, blondie, carry1, carry2, stu1..stu12 (STUDENTS list).
            style keys added: lashes (bool), cheeks (rgb); leg/skirt feature ('pleats', col, spacing).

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

# =========================================================================== social-battery film
# --------------------------------------------------------------------------- Maya (the crush)
MAYA_HAIR = (78, 46, 36)
MAYA_HI = (132, 84, 62)
MAYA_SH = (58, 34, 28)
MAYA_PIN = (255, 92, 156)
LAVENDER = (196, 172, 240)
LAVENDER_DK = (150, 120, 214)
NAVY_SKIRT = (48, 50, 92)
MAYA = {
    'name': 'maya', 'skin': SKIN, 'lashes': True, 'cheeks': (255, 150, 170),
    'hair': {'color': MAYA_HAIR, 'blocks': [                               # sleek shoulder-length, side fringe
        B((1.38, 0.34, 1.38), (0, 0.62, -0.02)),                              # cap
        B((1.4, 1.46, 0.42), (0, -0.08, -0.5), (0, 0, 0), MAYA_SH),           # back curtain to the shoulders
        B((0.28, 1.36, 1.0), (-0.66, -0.06, -0.1), (0, 0, 2)),                 # side curtains
        B((0.28, 1.36, 1.0), (0.66, -0.06, -0.1), (0, 0, -2)),
        B((0.36, 0.2, 1.0), (-0.72, -0.74, -0.12), (0, 0, -16), MAYA_SH),      # little outward flicks
        B((0.36, 0.2, 1.0), (0.72, -0.74, -0.12), (0, 0, 16), MAYA_SH),
        B((0.96, 0.3, 0.3), (-0.2, 0.5, 0.54), (0, -10, 10)),                  # side-swept fringe
        B((0.5, 0.26, 0.28), (0.42, 0.56, 0.52), (0, -10, -14)),
        B((0.56, 0.05, 0.9), (-0.22, 0.8, 0.06), (0, 0, 8), MAYA_HI),          # gloss streak
        B((0.16, 0.05, 0.6), (0.3, 0.8, 0.0), (0, 0, -6), MAYA_HI),
        B((0.4, 0.11, 0.11), (0.5, 0.5, 0.58), (0, 0, 30), MAYA_PIN),          # pink X hairpin
        B((0.4, 0.11, 0.11), (0.5, 0.5, 0.58), (0, 0, -30), MAYA_PIN),
    ]},
    'shirt': LAVENDER, 'sleeve': LAVENDER,
    'torso_pat': [('jacket', LAVENDER_DK, (255, 255, 255)), ('collar', (255, 255, 255))],
    'arm_pat': [('cuff', (255, 255, 255))],
    'pants': NAVY_SKIRT, 'pants_len': 0.9, 'lower': SKIN,
    'skirt': {'color': NAVY_SKIRT, 'top': 2.24, 'bottom': 1.18, 'flare': 0.22,
              'pat': [('pleats', (32, 34, 70), 0.3)], 'hem': [('hem', (80, 84, 140), 0.0, 0.08)]},
    'shoes': (64, 44, 70), 'sole': (40, 28, 44), 'shoe_kind': 'plain', 'face': 'soft_smile',
}

# --------------------------------------------------------------------------- Kevin (instigator)
KEV_HAIR = (255, 118, 18)
KEV_HI = (255, 176, 60)
KEV_YEL = (255, 212, 36)
KEVIN = {
    'name': 'kevin', 'skin': SKIN_PEACH,
    'hair': {'color': KEV_HAIR, 'blocks': [                                # big chunky spikes
        B((1.36, 0.32, 1.36), (0, 0.6, -0.02)),
        B((1.3, 0.8, 0.36), (0, 0.18, -0.52)),
        B((0.26, 0.5, 0.96), (-0.6, 0.3, -0.1)), B((0.26, 0.5, 0.96), (0.6, 0.3, -0.1)),
        B((0.42, 0.9, 0.42), (0.0, 1.06, 0.06), (0, -8, 0), KEV_HI),            # centre spike
        B((0.4, 0.84, 0.4), (-0.42, 0.98, 0.1), (0, -6, 28)),                   # side spikes fanning out
        B((0.4, 0.84, 0.4), (0.42, 0.98, 0.1), (0, -6, -28)),
        B((0.36, 0.72, 0.36), (-0.72, 0.66, -0.06), (0, 0, 54), KEV_HI),
        B((0.36, 0.72, 0.36), (0.72, 0.66, -0.06), (0, 0, -54), KEV_HI),
        B((0.4, 0.8, 0.4), (0.0, 0.92, -0.42), (0, 36, 0)),                     # back spike
        B((0.34, 0.5, 0.34), (-0.16, 0.6, 0.6), (0, -58, 14)),                  # front flicks
        B((0.34, 0.5, 0.34), (0.22, 0.6, 0.6), (0, -58, -18), KEV_HI),
    ]},
    'shirt': KEV_YEL, 'sleeve': KEV_YEL,
    'torso_pat': [('band', (28, 26, 34), 0.66, 0.2), ('logo', 'bolt', (28, 26, 34)),
                  ('band', (28, 26, 34), 0.0, 0.12)],
    'arm_pat': [('cuff', (28, 26, 34))],
    'collar': None,
    'pants': (38, 42, 62), 'pants_len': 0.95, 'lower': SKIN_PEACH,
    'shoes': (250, 250, 250), 'sole': (255, 118, 18), 'face': 'sly_grin',
}

# --------------------------------------------------------------------------- Teacher
TEACH_HAIR = (70, 58, 62)
TEACHER = {
    'name': 'teacher', 'skin': SKIN_TAN, 'scale': 1.08, 'glasses': 'round',
    'hair': {'color': TEACH_HAIR, 'blocks': [                              # neat hair, tidy bun
        B((1.36, 0.34, 1.36), (0, 0.6, -0.02)),
        B((1.3, 0.86, 0.36), (0, 0.18, -0.52)),
        B((0.24, 0.6, 0.96), (-0.62, 0.26, -0.12)), B((0.24, 0.6, 0.96), (0.62, 0.26, -0.12)),
        B((1.2, 0.22, 0.34), (0.1, 0.62, 0.52), (0, -10, -6)),                  # neat side-swept front
        S(0.36, (0, 0.92, -0.42)),                                              # bun
        B((0.5, 0.1, 0.5), (0, 0.74, -0.42), (0, 0, 0), (200, 60, 70)),         # red bun band
    ]},
    'shirt': (150, 96, 58), 'sleeve': (150, 96, 58),
    'torso_pat': [('collar', (250, 250, 250)), ('band', (118, 72, 42), 0.0, 0.18), ('stripes', (138, 86, 50), 0.22, 0.06)],
    'arm_pat': [('cuff', (118, 72, 42))],
    'pants': (122, 126, 138), 'pants_len': 2.0, 'lower': (122, 126, 138),
    'leg_pat': [('seam', (100, 104, 116))],
    'shoes': (90, 58, 40), 'shoe_kind': 'plain', 'face': 'talk',
}

# --------------------------------------------------------------------------- frozen carried kid + carriers
BLONDIE = {
    'name': 'blondie', 'skin': SKIN_PEACH,
    'hair': {'color': (250, 212, 90), 'blocks': [
        B((1.38, 0.38, 1.38), (0, 0.6, -0.02)),
        B((1.3, 0.8, 0.4), (0, 0.2, -0.5)),
        B((0.3, 0.58, 1.06), (-0.6, 0.28, -0.08)), B((0.3, 0.58, 1.06), (0.6, 0.28, -0.08)),
        B((1.24, 0.34, 0.36), (0, 0.56, 0.5), (0, -8, 0), (255, 234, 150)),      # straight bowl fringe
        B((0.5, 0.3, 0.5), (0.26, 0.86, -0.1), (0, 0, -18), (255, 234, 150)),
    ]},
    'shirt': (58, 128, 232), 'sleeve': (58, 128, 232),
    'torso_pat': [('band', (40, 100, 200), 0.0, 0.1)],
    'pants': (96, 96, 116), 'pants_len': 2.0, 'lower': (96, 96, 116),
    'shoes': (250, 250, 250), 'sole': (58, 128, 232), 'face': 'off',
}
CARRY1 = {   # green hoodie, short black hair
    'name': 'carry1', 'skin': SKIN_BROWN,
    'hair': {'color': (34, 26, 24), 'blocks': [
        B((1.36, 0.3, 1.36), (0, 0.6, -0.02)), B((1.28, 0.66, 0.34), (0, 0.2, -0.52)),
        B((0.22, 0.44, 0.9), (-0.62, 0.34, -0.12)), B((0.22, 0.44, 0.9), (0.62, 0.34, -0.12)),
        B((1.1, 0.24, 0.3), (0, 0.66, 0.5), (0, -16, 0)),
    ]},
    'shirt': (56, 190, 96), 'sleeve': (56, 190, 96),
    'torso_pat': [('hoodie', (255, 255, 255), (40, 160, 76))], 'hood': (46, 172, 84),
    'arm_pat': [('cuff', (40, 160, 76))],
    'pants': (50, 56, 80), 'pants_len': 2.0, 'lower': (50, 56, 80),
    'shoes': (250, 250, 250), 'sole': (56, 190, 96), 'face': 'smile_big',
}
CARRY2 = {   # purple jacket over a yellow tee, curly hair
    'name': 'carry2', 'skin': SKIN_TAN,
    'hair': {'color': (96, 54, 30), 'blocks': [
        S(0.42, (-0.36, 0.5, 0.1)), S(0.42, (0.36, 0.5, 0.1)), S(0.44, (0, 0.62, -0.2)),
        S(0.4, (-0.5, 0.3, -0.34)), S(0.4, (0.5, 0.3, -0.34)), S(0.42, (0, 0.3, -0.52)),
        S(0.3, (0, 0.7, 0.36)),
    ]},
    'shirt': (138, 78, 214), 'sleeve': (138, 78, 214),
    'torso_pat': [('jacket', (104, 52, 176), (255, 214, 60))],
    'arm_pat': [('cuff', (104, 52, 176))], 'shoulder_pad': None,
    'pants': (36, 40, 56), 'pants_len': 2.0, 'lower': (36, 40, 56),
    'shoes': (255, 214, 60), 'sole': (104, 52, 176), 'face': 'happy',
}


# --------------------------------------------------------------------------- students
def _short(col, fringe=None):
    """Plain short-hair block set (5 blocks)."""
    return [B((1.36, 0.32, 1.36), (0, 0.6, -0.02)), B((1.28, 0.7, 0.36), (0, 0.2, -0.52)),
            B((0.24, 0.5, 0.92), (-0.61, 0.3, -0.1)), B((0.24, 0.5, 0.92), (0.61, 0.3, -0.1)),
            B((1.12, 0.26, 0.3), (0, 0.6, 0.52), (0, -12, 0), fringe)]


STU1 = {   # afro puffs, teal tee with a star, purple skirt
    'name': 'stu1', 'skin': SKIN_DARK,
    'hair': {'color': (36, 24, 22), 'blocks': [
        B((1.36, 0.3, 1.36), (0, 0.6, -0.02)), B((1.28, 0.6, 0.34), (0, 0.24, -0.52)),
        S(0.44, (-0.6, 0.86, -0.06)), S(0.44, (0.6, 0.86, -0.06)),
        B((1.4, 0.14, 0.2), (0, 0.66, 0.56), (0, -8, 0), (255, 214, 60)),
    ]},
    'shirt': (30, 190, 190), 'sleeve': SKIN_DARK, 'torso_pat': [('logo', 'star', (255, 230, 80))],
    'arm_pat': [('band', (30, 190, 190), 1.5, 0.5)],
    'pants': SKIN_DARK, 'pants_len': 2.0, 'lower': SKIN_DARK,
    'skirt': {'color': (150, 80, 210), 'top': 2.2, 'bottom': 1.1, 'flare': 0.2},
    'shoes': (255, 255, 255), 'sole': (150, 80, 210), 'face': 'smile_big',
}
STU2 = {   # blue cap forward, white tee with red stripes, jeans
    'name': 'stu2', 'skin': SKIN_TAN,
    'hair': {'color': (40, 28, 24), 'blocks': [
        B((1.38, 0.36, 1.38), (0, 0.62, 0), (0, 0, 0), (40, 110, 230)),
        B((1.0, 0.1, 0.6), (0, 0.5, 0.86), (0, 0, 0), (40, 110, 230)),
        B((0.26, 0.4, 0.86), (-0.6, 0.24, -0.06)), B((0.26, 0.4, 0.86), (0.6, 0.24, -0.06)),
        B((1.28, 0.5, 0.3), (0, 0.24, -0.54)),
    ]},
    'shirt': (250, 250, 250), 'sleeve': (250, 250, 250),
    'torso_pat': [('stripes', (230, 60, 70), 0.5, 0.12)],
    'pants': (60, 96, 180), 'pants_len': 2.0, 'lower': (60, 96, 180), 'leg_pat': [('seam', (100, 140, 220))],
    'shoes': (40, 40, 50), 'face': 'laugh',
}
STU3 = {   # long ginger ponytail, mint tee, denim shorts
    'name': 'stu3', 'skin': (252, 228, 210),
    'hair': {'color': (232, 104, 40), 'blocks': [
        B((1.38, 0.4, 1.38), (0, 0.58, 0)), B((1.3, 0.8, 0.4), (0, 0.2, -0.5)),
        B((0.26, 0.6, 0.9), (-0.6, 0.24, -0.1)), B((0.26, 0.6, 0.9), (0.6, 0.24, -0.1)),
        B((1.1, 0.24, 0.3), (-0.1, 0.62, 0.52), (0, -12, 8)),
        B((0.42, 1.2, 0.42), (0, 0.3, -0.92), (0, 20, 0)),
        B((0.32, 0.16, 0.32), (0, 0.86, -0.8), (0, 0, 0), (60, 200, 160)),
    ]},
    'shirt': (150, 236, 196), 'sleeve': (150, 236, 196), 'torso_pat': [('logo', 'heart', (255, 110, 140))],
    'pants': (70, 120, 210), 'pants_len': 0.9, 'lower': (252, 228, 210),
    'shoes': (255, 110, 140), 'sole': (255, 255, 255), 'face': 'happy',
}
STU4 = {   # glasses, brown curly hair, yellow polo, brown pants
    'name': 'stu4', 'skin': SKIN_BROWN, 'glasses': 'round',
    'hair': {'color': (70, 40, 24), 'blocks': [
        S(0.38, (-0.4, 0.56, 0.12)), S(0.38, (0.4, 0.56, 0.12)), S(0.42, (0, 0.66, -0.16)),
        S(0.36, (-0.52, 0.32, -0.32)), S(0.36, (0.52, 0.32, -0.32)), S(0.4, (0, 0.34, -0.5)),
    ]},
    'shirt': (255, 200, 50), 'sleeve': (255, 200, 50), 'torso_pat': [('collar', (255, 255, 255))],
    'pants': (120, 84, 56), 'pants_len': 2.0, 'lower': (120, 84, 56),
    'shoes': (60, 60, 70), 'face': 'smile_big', 'scale': 0.96,
}
STU5 = {   # black bob with blunt bangs, pink tee with a heart, blue skirt
    'name': 'stu5', 'skin': (244, 214, 182),
    'hair': {'color': (26, 24, 32), 'blocks': [
        B((1.4, 0.36, 1.4), (0, 0.6, -0.02)), B((1.42, 1.06, 0.4), (0, 0.06, -0.5)),
        B((0.28, 1.0, 1.0), (-0.66, 0.06, -0.08)), B((0.28, 1.0, 1.0), (0.66, 0.06, -0.08)),
        B((1.3, 0.32, 0.3), (0, 0.52, 0.54)),
    ]},
    'shirt': (255, 120, 180), 'sleeve': (255, 120, 180), 'torso_pat': [('logo', 'heart', (255, 255, 255))],
    'pants': (244, 214, 182), 'pants_len': 2.0, 'lower': (244, 214, 182),
    'skirt': {'color': (60, 130, 230), 'top': 2.2, 'bottom': 1.1, 'flare': 0.2},
    'shoes': (255, 255, 255), 'sole': (60, 130, 230), 'face': 'laugh', 'scale': 0.95,
}
STU6 = {   # buzz cut, orange jersey #9, green shorts
    'name': 'stu6', 'skin': SKIN_DARK,
    'hair': {'color': (24, 18, 18), 'blocks': [
        B((1.34, 0.18, 1.34), (0, 0.64, -0.02)), B((1.28, 0.5, 0.3), (0, 0.32, -0.54)),
        B((0.2, 0.34, 0.86), (-0.62, 0.4, -0.12)), B((0.2, 0.34, 0.86), (0.62, 0.4, -0.12)),
    ]},
    'shirt': (250, 130, 40), 'sleeve': (250, 130, 40),
    'torso_pat': [('logo', 'number', (40, 60, 160), 9), ('band', (40, 60, 160), 0.0, 0.12)],
    'arm_pat': [('cuff', (40, 60, 160))],
    'pants': (40, 170, 90), 'pants_len': 0.95, 'lower': SKIN_DARK,
    'shoes': (250, 250, 250), 'sole': (250, 130, 40), 'face': 'wave_smile', 'scale': 1.03,
}
STU7 = {   # blond pigtails, sky-blue overalls over a white tee
    'name': 'stu7', 'skin': SKIN_PEACH,
    'hair': {'color': (250, 206, 96), 'blocks': [
        B((1.36, 0.4, 1.36), (0, 0.58, 0)), B((1.3, 0.8, 0.4), (0, 0.2, -0.5)),
        B((1.16, 0.26, 0.3), (0, 0.62, 0.52), (0, -10, 0)),
        B((0.36, 0.84, 0.36), (-0.84, 0.0, -0.1), (0, 0, -14)),
        B((0.36, 0.84, 0.36), (0.84, 0.0, -0.1), (0, 0, 14)),
        B((0.3, 0.14, 0.3), (-0.78, 0.42, -0.1), (0, 0, 0), (255, 90, 120)),
        B((0.3, 0.14, 0.3), (0.78, 0.42, -0.1), (0, 0, 0), (255, 90, 120)),
    ]},
    'shirt': (250, 250, 250), 'sleeve': (250, 250, 250),
    'torso_pat': [('overalls', (110, 180, 250), (255, 220, 60))],
    'pants': (110, 180, 250), 'pants_len': 2.0, 'lower': (110, 180, 250),
    'shoes': (255, 90, 120), 'sole': (255, 255, 255), 'face': 'smile_big', 'scale': 0.92, 'head_scale': 1.06,
}
STU8 = {   # backwards green cap, purple striped tee, backpack
    'name': 'stu8', 'skin': SKIN_ROSY, 'backpack': False,
    'hair': {'color': (120, 70, 40), 'blocks': [
        B((1.38, 0.36, 1.38), (0, 0.62, 0), (0, 0, 0), (60, 190, 80)),
        B((1.0, 0.1, 0.6), (0, 0.5, -0.86), (0, 0, 0), (60, 190, 80)),
        B((0.26, 0.4, 0.86), (-0.6, 0.24, 0.0)), B((0.26, 0.4, 0.86), (0.6, 0.24, 0.0)),
        B((0.9, 0.16, 0.22), (0, 0.42, 0.62)),
    ]},
    'shirt': (140, 90, 220), 'sleeve': (140, 90, 220),
    'torso_pat': [('stripes', (255, 255, 255), 0.42, 0.1)], 'arm_pat': [('cuff', (255, 255, 255))],
    'pants': (60, 64, 80), 'pants_len': 2.0, 'lower': (60, 64, 80),
    'shoes': (255, 200, 40), 'face': 'laugh',
}
STU9 = {   # high bun, coral striped tee, white shorts
    'name': 'stu9', 'skin': SKIN_BROWN,
    'hair': {'color': (44, 28, 22), 'blocks': [
        B((1.36, 0.34, 1.36), (0, 0.6, -0.02)), B((1.28, 0.7, 0.36), (0, 0.22, -0.52)),
        B((0.24, 0.5, 0.9), (-0.61, 0.3, -0.1)), B((0.24, 0.5, 0.9), (0.61, 0.3, -0.1)),
        S(0.42, (0, 1.06, -0.12)), B((0.56, 0.12, 0.56), (0, 0.8, -0.12), (0, 0, 0), (255, 220, 60)),
    ]},
    'shirt': (255, 120, 100), 'sleeve': (255, 120, 100),
    'torso_pat': [('stripes', (255, 230, 220), 0.36, 0.1)],
    'pants': (246, 246, 250), 'pants_len': 0.9, 'lower': SKIN_BROWN,
    'shoes': (60, 190, 180), 'sole': (255, 255, 255), 'face': 'wave_smile',
}
STU10 = {  # short black spiky-ish hair, navy jersey #4, grey joggers
    'name': 'stu10', 'skin': SKIN,
    'hair': {'color': (30, 28, 36), 'blocks': _short(None) + [
        B((0.34, 0.4, 0.34), (-0.3, 0.84, 0.1), (0, 0, 20)), B((0.34, 0.44, 0.34), (0.1, 0.88, 0.0), (0, 0, -8)),
        B((0.3, 0.36, 0.3), (0.42, 0.8, -0.1), (0, 0, -26))]},
    'shirt': (40, 54, 130), 'sleeve': (40, 54, 130),
    'torso_pat': [('logo', 'number', (255, 214, 60), 4)], 'arm_pat': [('cuff', (255, 214, 60))],
    'pants': (150, 154, 166), 'pants_len': 2.0, 'lower': (150, 154, 166), 'leg_pat': [('seam', (250, 250, 250))],
    'shoes': (255, 70, 70), 'sole': (255, 255, 255), 'face': 'happy',
}
STU11 = {  # auburn braids, lime dress, white headband
    'name': 'stu11', 'skin': SKIN_TAN,
    'hair': {'color': (150, 60, 36), 'blocks': [
        B((1.36, 0.38, 1.36), (0, 0.6, 0)), B((1.3, 0.8, 0.4), (0, 0.2, -0.5)),
        B((0.26, 0.6, 0.9), (-0.6, 0.24, -0.1)), B((0.26, 0.6, 0.9), (0.6, 0.24, -0.1)),
        B((0.3, 1.2, 0.3), (-0.5, -0.4, -0.5), (0, 0, 4)), B((0.3, 1.2, 0.3), (0.5, -0.4, -0.5), (0, 0, -4)),
        B((1.42, 0.14, 0.22), (0, 0.66, 0.5), (0, -10, 0), (255, 255, 255)),
    ]},
    'shirt': (170, 230, 60), 'sleeve': SKIN_TAN, 'torso_pat': [('dots', (255, 255, 255), 0.05, 0.3)],
    'arm_pat': [('band', (170, 230, 60), 1.5, 0.5)],
    'pants': SKIN_TAN, 'pants_len': 2.0, 'lower': SKIN_TAN,
    'skirt': {'color': (170, 230, 60), 'top': 2.2, 'bottom': 0.95, 'flare': 0.24,
              'pat': [('dots', (255, 255, 255), 0.05, 0.3)]},
    'shoes': (255, 255, 255), 'sole': (150, 60, 36), 'face': 'smile_big',
}
STU12 = {  # blond quiff, glasses, teal plaid shirt, khaki pants
    'name': 'stu12', 'skin': SKIN_PEACH, 'glasses': 'round',
    'hair': {'color': (236, 190, 100), 'blocks': [
        B((1.34, 0.34, 1.34), (0, 0.58, -0.04)), B((1.28, 0.7, 0.36), (0, 0.2, -0.5)),
        B((0.26, 0.4, 0.9), (-0.6, 0.26, -0.1)), B((0.26, 0.4, 0.9), (0.6, 0.26, -0.1)),
        B((1.0, 0.46, 0.56), (0.08, 0.86, 0.24), (0, -24, -6)),
    ]},
    'shirt': (40, 170, 170), 'sleeve': (40, 170, 170),
    'torso_pat': [('plaid', (20, 100, 110), 0.34), ('collar', (255, 255, 255))],
    'arm_pat': [('plaid', (20, 100, 110), 0.34)],
    'pants': (206, 180, 124), 'pants_len': 2.0, 'lower': (206, 180, 124),
    'shoes': (90, 60, 40), 'face': 'smile_big', 'scale': 1.04,
}

# =========================================================================== CAST agent additions (new styles only)
# --------------------------------------------------------------------------- citizens: town1..town8 without iron boots
CIT1 = dict(TOWN1, name='cit1', boots=None, shoes=(250, 250, 250), sole=(255, 120, 150), shoe_kind='sneaker')
CIT2 = dict(TOWN2, name='cit2', boots=None, shoes=(80, 50, 34), shoe_kind='plain')
CIT3 = dict(TOWN3, name='cit3', boots=None, shoes=(250, 250, 250), sole=(230, 60, 70), shoe_kind='sneaker')
CIT4 = dict(TOWN4, name='cit4', boots=None, shoes=(250, 250, 250), sole=(240, 80, 150), shoe_kind='sneaker')
CIT5 = dict(TOWN5, name='cit5', boots=None, shoes=(90, 60, 40), shoe_kind='plain')
CIT6 = dict(TOWN6, name='cit6', boots=None, shoes=(70, 200, 110), sole=(255, 255, 255), shoe_kind='sneaker')
CIT7 = dict(TOWN7, name='cit7', boots=None, shoes=(40, 40, 50), shoe_kind='plain')
CIT8 = dict(TOWN8, name='cit8', boots=None, shoes=(60, 60, 70), sole=(255, 255, 255), shoe_kind='sneaker')
CITIZENS = ['cit1', 'cit2', 'cit3', 'cit4', 'cit5', 'cit6', 'cit7', 'cit8']

# --------------------------------------------------------------------------- grocer (panicked, sprinting home)
GROCER = {
    'name': 'grocer', 'skin': SKIN_TAN,
    'hair': {'color': (110, 70, 40), 'blocks': [                            # short brown hair, thin cap + tufts
        B((1.34, 0.2, 1.34), (0, 0.62, -0.02)),
        B((1.28, 0.7, 0.36), (0, 0.2, -0.52)),
        B((0.24, 0.5, 0.92), (-0.61, 0.3, -0.1)), B((0.24, 0.5, 0.92), (0.61, 0.3, -0.1)),
        B((1.0, 0.16, 0.3), (0.1, 0.66, 0.5), (0, -14, 8)),
        B((0.34, 0.3, 0.34), (0.4, 0.8, 0.1), (30, 0, -30)),
    ]},
    'shirt': (60, 200, 90), 'sleeve': (60, 200, 90),
    'torso_pat': [('collar', (255, 255, 255)), ('band', (255, 255, 255), 0.0, 0.1)],
    'arm_pat': [('cuff', (255, 255, 255))],
    'pants': (196, 160, 104), 'pants_len': 2.0, 'lower': (196, 160, 104),
    'shoes': (250, 250, 250), 'sole': (200, 200, 210), 'shoe_kind': 'sneaker', 'face': 'panic',
}

# --------------------------------------------------------------------------- suit (tired office man)
SUIT_CLOTH = (62, 66, 78)
SUIT = {
    'name': 'suit', 'skin': SKIN_PEACH,
    'hair': {'color': (38, 30, 30), 'blocks': [                             # neat side-parted dark hair
        B((1.36, 0.32, 1.36), (0, 0.6, -0.02)),
        B((1.28, 0.7, 0.36), (0, 0.2, -0.52)),
        B((0.24, 0.5, 0.92), (-0.61, 0.3, -0.1)), B((0.24, 0.5, 0.92), (0.61, 0.3, -0.1)),
        B((1.2, 0.2, 0.34), (-0.08, 0.66, 0.5), (0, -8, -6)),
        B((0.5, 0.14, 0.34), (0.42, 0.68, 0.46), (0, -8, 14)),
    ]},
    'shirt': (250, 250, 250), 'sleeve': SUIT_CLOTH,
    # ('vest', cloth, diamonds, tie): the cloth front with a white shirt V and a red tie in the V;
    # the diamonds share the cloth colour so they vanish. ('collar', white) gives the shirt points.
    'torso_pat': [('vest', SUIT_CLOTH, SUIT_CLOTH, (200, 40, 50)), ('collar', (250, 250, 250))],
    'arm_pat': [('cuff', (250, 250, 250))],
    'pants': (34, 36, 46), 'pants_len': 2.0, 'lower': (34, 36, 46),
    'shoes': (20, 20, 24), 'shoe_kind': 'plain', 'face': 'bored',
}

# --------------------------------------------------------------------------- mayor (stressed small-town mayor)
MAYOR_BLACK = (26, 26, 32)
MAYOR_GREY = (150, 150, 158)
MAYOR = {
    'name': 'mayor', 'skin': SKIN, 'scale': 1.04, 'moustache': MAYOR_GREY,
    'hair': {'color': MAYOR_GREY, 'blocks': [                               # short grey hair under the hat
        B((0.2, 0.4, 0.8), (-0.6, 0.16, -0.1)), B((0.2, 0.4, 0.8), (0.6, 0.16, -0.1)),
        B((1.28, 0.5, 0.3), (0, 0.22, -0.54)),
        B((1.8, 0.1, 1.8), (0, 0.62, 0), (0, 0, 0), MAYOR_BLACK),           # top hat: flat brim on the head top
        B((1.0, 0.94, 1.0), (0, 1.1, 0), (0, 0, 0), MAYOR_BLACK),           # tall crown
        B((1.02, 0.16, 1.02), (0, 0.74, 0), (0, 0, 0), (220, 40, 50)),      # red hat band
    ]},
    'shirt': MAYOR_BLACK, 'sleeve': MAYOR_BLACK,
    'torso_pat': [('jacket', (48, 48, 58), (250, 250, 250)),                # black jacket over a white shirt
                  ('band', (255, 200, 50), 1.0, 0.16)],                     # gold-yellow sash across the chest
    'arm_pat': [('cuff', (250, 250, 250))],
    'pants': (44, 44, 54), 'pants_len': 2.0, 'lower': (44, 44, 54),
    'shoes': (20, 20, 24), 'shoe_kind': 'plain', 'face': 'nervous_smile',
}

# --------------------------------------------------------------------------- steve (friendly driver)
STEVE = {
    'name': 'steve', 'skin': SKIN_TAN,
    'hair': {'color': (100, 64, 40), 'blocks': [                            # orange cap over brown hair
        B((1.38, 0.36, 1.38), (0, 0.62, 0), (0, 0, 0), (255, 140, 30)),     # cap dome
        B((1.0, 0.1, 0.62), (0, 0.5, 0.9), (0, 0, 0), (255, 140, 30)),      # peak pointing forward (+Z)
        B((0.26, 0.4, 0.86), (-0.6, 0.24, -0.06)), B((0.26, 0.4, 0.86), (0.6, 0.24, -0.06)),
        B((1.28, 0.5, 0.3), (0, 0.24, -0.54)),
    ]},
    'shirt': (120, 200, 250), 'sleeve': (120, 200, 250),
    'torso_pat': [('logo', 'star', (255, 220, 60))],
    'pants': (60, 96, 180), 'pants_len': 2.0, 'lower': (60, 96, 180), 'leg_pat': [('seam', (100, 140, 220))],
    'shoes': (250, 250, 250), 'sole': (120, 120, 130), 'shoe_kind': 'sneaker', 'face': 'happy',
}

# --------------------------------------------------------------------------- uncle (Milo's goofy uncle)
UNCLE = {
    'name': 'uncle', 'skin': SKIN, 'moustache': (120, 70, 40),
    'hair': {'color': CARAMEL, 'blocks': [                                  # Milo's mop, thinner on top
        B((1.34, 0.24, 1.34), (0, 0.6, -0.02)),
        B((1.3, 0.9, 0.4), (0, 0.16, -0.5)),
        B((0.28, 0.66, 1.08), (-0.6, 0.2, -0.08), (0, 0, 6)),
        B((0.28, 0.66, 1.08), (0.6, 0.2, -0.08), (0, 0, -6)),
        B((0.5, 0.3, 0.32), (-0.4, 0.58, 0.48), (10, -12, 26)),
        B((0.46, 0.3, 0.32), (0.36, 0.58, 0.5), (-10, -12, 4), CARAMEL_HI),
        B((0.34, 0.3, 0.36), (0.5, 0.7, 0.2), (40, 0, -34)),
        B((0.36, 0.28, 0.36), (-0.52, 0.66, -0.12), (0, 0, 30), CARAMEL_HI),
    ]},
    # loud turquoise Hawaiian shirt with pink flowers; short sleeves: skin arms, shirt-coloured sleeve top
    'shirt': (40, 200, 200), 'sleeve': SKIN,
    'torso_pat': [('flowers', (255, 70, 130), (255, 230, 60), 0.1, 0.5)],
    'arm_pat': [('band', (40, 200, 200), 1.55, 0.45)],
    'pants': (196, 168, 112), 'pants_len': 1.0, 'lower': SKIN,               # khaki shorts, bare legs
    'feet': 'bare', 'face': 'shocked',
}

# --------------------------------------------------------------------------- statue (solid gold)
GOLD = (255, 200, 50)
GOLD_DK = (236, 170, 30)
GOLD_LT = (255, 226, 110)
STATUE = {
    'name': 'statue', 'skin': (255, 214, 90),
    'hair': {'color': (250, 190, 40), 'blocks': [                           # short gold hair, thin cap + tufts
        B((1.34, 0.2, 1.34), (0, 0.62, -0.02)),
        B((1.28, 0.7, 0.36), (0, 0.2, -0.52)),
        B((0.24, 0.5, 0.92), (-0.61, 0.3, -0.1)), B((0.24, 0.5, 0.92), (0.61, 0.3, -0.1)),
        B((1.0, 0.16, 0.3), (-0.1, 0.66, 0.5), (0, 14, -8)),
        B((0.34, 0.3, 0.34), (-0.4, 0.8, 0.1), (-30, 0, 30)),
    ]},
    'shirt': GOLD, 'sleeve': GOLD_DK,
    'torso_pat': [('collar', GOLD_LT), ('band', GOLD_DK, 0.0, 0.1)],
    'arm_pat': [('cuff', GOLD_LT)],
    'pants': GOLD_DK, 'pants_len': 2.0, 'lower': GOLD_DK, 'leg_pat': [('seam', GOLD_LT)],
    'shoes': GOLD_LT, 'sole': GOLD_DK, 'shoe_kind': 'plain', 'face': 'smug',
}

STYLES = {
    'milo': MILO, 'milo_pack': MILO_PACK, 'vince': VINCE, 'grandma': GRANDMA, 'tbkid': TBKID,
    'neighbor': NEIGHBOR,
    'town1': TOWN1, 'town2': TOWN2, 'town3': TOWN3, 'town4': TOWN4,
    'town5': TOWN5, 'town6': TOWN6, 'town7': TOWN7, 'town8': TOWN8,
    # social-battery film
    'maya': MAYA, 'kevin': KEVIN, 'teacher': TEACHER, 'blondie': BLONDIE, 'carry1': CARRY1, 'carry2': CARRY2,
    'stu1': STU1, 'stu2': STU2, 'stu3': STU3, 'stu4': STU4, 'stu5': STU5, 'stu6': STU6,
    'stu7': STU7, 'stu8': STU8, 'stu9': STU9, 'stu10': STU10, 'stu11': STU11, 'stu12': STU12,
    # CAST agent additions
    'cit1': CIT1, 'cit2': CIT2, 'cit3': CIT3, 'cit4': CIT4, 'cit5': CIT5, 'cit6': CIT6, 'cit7': CIT7, 'cit8': CIT8,
    'grocer': GROCER, 'suit': SUIT, 'mayor': MAYOR, 'steve': STEVE, 'uncle': UNCLE, 'statue': STATUE,
}
STUDENTS = ['stu%d' % i for i in range(1, 13)]
