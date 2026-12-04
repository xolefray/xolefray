# ----------------------------------------------------------------- NEW PROPS (film 7: social battery)
# phone, box (wearable cardboard box), clipboard, bird, party_horn, party_hat, confetti fx
# (dev copy; merged into props.py)

# ---- phone
PHONE_W, PHONE_H, PHONE_D = 0.75, 1.35, 0.14
PHONE_GRIP = 0.45          # origin sits this far above the phone's bottom edge (lower third)
PHONE_CASES = {'teal': (40, 190, 205), 'coral': (255, 112, 120), 'lilac': (176, 140, 240),
               'lime': (150, 214, 60), 'yellow': (255, 200, 50), 'navy': (50, 70, 140)}


def _ss(N):
    """Supersampled canvas helper: returns (img, draw, k) at 4x; downscale with _ss_done."""
    k = 4
    im = Image.new('RGBA', (N[0] * k, N[1] * k), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), k


def _ss_done(im, N):
    return im.resize(N, Image.LANCZOS)


def _heart(d, cx, cy, s, fill):
    r = s * 0.3
    d.ellipse([cx - 2 * r, cy - r * 1.6, cx, cy + r * 0.4], fill=fill)
    d.ellipse([cx, cy - r * 1.6, cx + 2 * r, cy + r * 0.4], fill=fill)
    d.polygon([(cx - 2 * r + r * 0.12, cy - r * 0.35), (cx + 2 * r - r * 0.12, cy - r * 0.35), (cx, cy + s * 0.62)],
              fill=fill)


def _smiley(d, cx, cy, r, k):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 206, 40, 255), outline=(200, 130, 20, 255),
              width=max(1, int(r * 0.12)))
    e = r * 0.16
    for sx in (-1, 1):
        d.ellipse([cx + sx * r * 0.36 - e, cy - r * 0.32 - e * 1.4, cx + sx * r * 0.36 + e, cy - r * 0.32 + e * 1.4],
                  fill=(60, 36, 20, 255))
    d.arc([cx - r * 0.58, cy - r * 0.45, cx + r * 0.58, cy + r * 0.6], 20, 160, fill=(60, 36, 20, 255),
          width=max(2, int(r * 0.14)))


def _phone_screen_img(kind):
    key = ('phone_screen', kind)
    im = _TEX.get(key)
    if im is not None:
        return im
    N = (150, 260)
    im, d, k = _ss(N)
    W, H = N[0] * k, N[1] * k
    rr = 16 * k
    if kind == 'off':
        d.rounded_rectangle([0, 0, W - 1, H - 1], rr, fill=(26, 30, 40, 255))
        d.polygon([(W * 0.55, 0), (W * 0.85, 0), (W * 0.15, H), (0, H), (0, H * 0.82)], fill=(48, 54, 70, 255))
    else:
        # bright gradient background
        top, bot = (120, 200, 255), (200, 160, 255)
        for y in range(0, H, k):
            c = _lerp(top, bot, y / H)
            d.rectangle([0, y, W, y + k], fill=c + (255,))
        mask = Image.new('L', im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], rr, fill=255)
        # status strip (no text): little dots
        d.rectangle([0, 0, W, 22 * k], fill=(255, 255, 255, 90))
        for i in range(3):
            d.ellipse([(12 + 10 * i) * k, 8 * k, (18 + 10 * i) * k, 14 * k], fill=(255, 255, 255, 255))
        d.rectangle([W - 32 * k, 8 * k, W - 14 * k, 15 * k], fill=(255, 255, 255, 255))
        if kind == 'msg':
            # contact bubble (avatar circle) at the top
            d.ellipse([W / 2 - 20 * k, 32 * k, W / 2 + 20 * k, 72 * k], fill=(255, 150, 200, 255))
            d.ellipse([W / 2 - 9 * k, 40 * k, W / 2 + 9 * k, 58 * k], fill=(255, 225, 200, 255))
            d.pieslice([W / 2 - 16 * k, 56 * k, W / 2 + 16 * k, 84 * k], 180, 360, fill=(120, 70, 50, 255))
            # incoming chat bubble with fake text bars + tail
            bx0, by0, bx1, by1 = 12 * k, 96 * k, W - 14 * k, 176 * k
            d.rounded_rectangle([bx0, by0, bx1, by1], 18 * k, fill=(255, 255, 255, 255))
            d.polygon([(bx0 + 10 * k, by1 - 14 * k), (bx0 - 4 * k, by1 + 12 * k), (bx0 + 34 * k, by1 - 2 * k)],
                      fill=(255, 255, 255, 255))
            for i, w in enumerate((0.78, 0.55)):
                y = by0 + (18 + 22 * i) * k
                d.rounded_rectangle([bx0 + 14 * k, y, bx0 + 14 * k + (bx1 - bx0 - 28 * k) * w, y + 10 * k], 5 * k,
                                    fill=(150, 160, 190, 255))
            _smiley(d, bx0 + 14 * k + (bx1 - bx0 - 28 * k) * 0.55 + 22 * k, by0 + 47 * k, 13 * k, k)
            # big heart + smiley reactions under the bubble
            _heart(d, W * 0.34, 214 * k, 34 * k, (255, 70, 120, 255))
            _smiley(d, W * 0.7, 206 * k, 21 * k, k)
            # reply bar at the bottom
            d.rounded_rectangle([12 * k, H - 30 * k, W - 12 * k, H - 12 * k], 9 * k, fill=(255, 255, 255, 200))
        else:   # 'on': generic home screen with coloured tiles
            cols = [(255, 110, 120), (255, 200, 60), (90, 210, 120), (70, 170, 255), (180, 120, 255),
                    (255, 150, 70), (60, 200, 200), (255, 120, 200), (130, 220, 90)]
            for i in range(9):
                cx = 26 + (i % 3) * 49
                cy = 52 + (i // 3) * 52
                d.rounded_rectangle([cx * k - 17 * k, cy * k - 17 * k, cx * k + 17 * k, cy * k + 17 * k], 9 * k,
                                    fill=cols[i] + (255,))
                d.ellipse([cx * k - 6 * k, cy * k - 6 * k, cx * k + 6 * k, cy * k + 6 * k], fill=(255, 255, 255, 220))
            d.rounded_rectangle([14 * k, H - 50 * k, W - 14 * k, H - 16 * k], 14 * k, fill=(255, 255, 255, 120))
        im.putalpha(mask)
    im = _ss_done(im, N)
    _TEX[key] = im
    return im


def _rrect(B, w, h, d, z, col, r, emit=None, **extra):
    """Rounded rectangle slab in the local XY plane centred at (0, 0, z) (two boxes + 4 corner cylinders)."""
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    B.box((w, h - 2 * r, d), (0, 0, z), col, bevel=False, emit=emit, **extra)
    B.box((w - 2 * r, h, d), (0, 0, z), col, bevel=False, emit=emit, **extra)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.cyl(r, d, (sx * (w / 2 - r), sy * (h / 2 - r), z), col, rot=(0, 90, 0), seg=10, emit=emit, **extra)


def phone_held(fwd=70.0, side='r', screen='msg', turn=None, scale=1.0, **kw):
    """prop_r / prop_l dict for a phone held up in front of the chest with the screen toward the holder's
    face. fwd = the arm's forward angle (pose arm_r[0]); the tilt compensates so the screen keeps facing
    the eyes. turn = spin about the phone's long axis toward the head (default ~25 deg inward)."""
    if turn is None:
        turn = 25.0 if side == 'r' else -25.0
    d = {'name': 'phone', 'rot': (180.0, -(25.0 + float(fwd)), 0.0), 'offset': (0.0, -0.1, 0.3),
         'screen': screen, 'turn': float(turn), 'scale': scale}
    d.update(kw)
    return d


def _phone(B, t, kw):
    screen = kw.get('screen', 'msg')
    case = kw.get('color', 'teal')
    case = PHONE_CASES.get(case, case) if isinstance(case, str) else tuple(case)
    case_lo = _lerp(case, (20, 30, 50), 0.3)
    W, H, D = PHONE_W, PHONE_H, PHONE_D
    S = B.sub(rot_y(float(kw.get('turn', 0.0))) @ trans(0, H / 2 - PHONE_GRIP, 0))   # phone centre frame
    _rrect(S, W, H, D, 0.0, case, 0.16)                   # chunky case
    _rrect(S, W + 0.03, H + 0.03, D * 0.45, 0.0, case_lo, 0.17)   # darker seam band round the edge
    _rrect(S, W - 0.1, H - 0.12, 0.02, D / 2 + 0.005, (24, 26, 34), 0.1)   # black bezel
    on = screen != 'off'
    img = _phone_screen_img(screen if screen in ('msg', 'on', 'off') else 'on')
    S._add({'kind': 'quad', 'size': (W - 0.16, H - 0.2), 'img': img, 'tex_key': ('phone_screen', screen),
            'unlit': on, 'cast': False, 'm': S.M @ trans(0, 0.0, D / 2 + 0.018)}, emit=0.9 if on else 0.0)
    S.box((0.16, 0.03, 0.02), (0, H / 2 - 0.1, D / 2 + 0.01), (60, 64, 76), bevel=False)   # speaker slot
    # back: camera bump, side buttons
    S.box((0.3, 0.3, 0.05), (-W / 2 + 0.24, H / 2 - 0.24, -D / 2 - 0.02), case_lo)
    S.cyl(0.075, 0.04, (-W / 2 + 0.24, H / 2 - 0.24, -D / 2 - 0.05), (30, 32, 40), rot=(0, 90, 0), seg=12)
    S.cyl(0.035, 0.05, (-W / 2 + 0.24, H / 2 - 0.24, -D / 2 - 0.055), (120, 160, 220), rot=(0, 90, 0), seg=8)
    S.box((0.04, 0.24, 0.06), (W / 2 + 0.02, 0.25, 0), case_lo, bevel=False)
    S.box((0.04, 0.14, 0.06), (-W / 2 - 0.02, 0.32, 0), case_lo, bevel=False)
    g = float(kw.get('glow', 0.0))
    if on and g > 0:
        B.items.append(glow(_xf(S.M, (0, 0, D / 2 + 0.15)), 0.75 * (1 + 0.3 * g), (190, 220, 255), strength=0.5 * g))


# ---- wearable cardboard box
BOX_W, BOX_H, BOX_D = 4.4, 4.2, 2.8
BOX_T = 0.1                       # wall thickness
BOX_WEAR_Y = 1.7                  # place the box origin at the avatar's feet pos + (0, BOX_WEAR_Y, 0)
BOX_HOLE_Y = 2.92                 # eye-hole height above the box origin (= Milo's eye line when worn)
BOX_HOLE_X = 0.46
KRAFT = (204, 150, 94)
KRAFT_HI = (226, 178, 120)
KRAFT_LO = (164, 112, 64)
KRAFT_EDGE = (232, 200, 150)
KRAFT_IN = (72, 48, 30)
INK = (96, 60, 34)
TAPE = (236, 206, 150)


def box_lifted(hand_m, yaw=0.0, tilt=60.0, roll=0.0, scale=1.0):
    """4x4 for prop('box', m=...) held up high by one fist gripping the BACK bottom rim (ripped off and
    shown off): the box leans back over the holder's head so its open bottom faces the camera in front
    (+Z of yaw) and down. hand_m = avatar.hand_matrix(holder, pose, side); yaw = the holder's facing."""
    p = _v(np.asarray(hand_m, float)[:3, 3])
    G = (0.0, 0.55, -BOX_D / 2 + 0.6)        # fist inside the opening, against the back wall
    return (trans(*p) @ rot_y(yaw) @ rot_x(-tilt) @ rot_z(roll) @ scale_m(scale)
            @ trans(-G[0], -G[1], -G[2]))


def box_offset(scale=1.0):
    """Local offset from an avatar's feet pos to the box origin when worn (rotate with the avatar's yaw)."""
    return (0.0, BOX_WEAR_Y * float(scale), 0.0)


def _box_M(pos, rot, m, scale, crumple=0.0):
    M = _place(m, pos, rot, scale)
    return M @ _crumple_m(crumple)


def _crumple_m(c):
    c = _clamp(float(c))
    if c <= 0:
        return np.eye(4)
    Sh = np.eye(4)
    Sh[0, 1] = 0.16 * c              # x shifts with height (leaning)
    Sh[2, 1] = -0.06 * c
    return rot_z(-7 * c) @ Sh @ scale_m(1 + 0.05 * c, 1 - 0.16 * c, 1 + 0.04 * c)


def box_top(pos=None, rot=(0, 0, 0), m=None, scale=1.0, crumple=0.0):
    """World xyz of the top centre of a 'box' placed with the same pos/rot/m/scale(/crumple)."""
    return tuple(float(x) for x in _xf(_box_M(pos, rot, m, scale, crumple), (0, BOX_H, 0)))


def _corrugate(d, W, H, k, col, step=10, vertical=True, alpha=40):
    for i in range(0, W if vertical else H, step * k):
        if vertical:
            d.rectangle([i, 0, i + k * 2, H], fill=col + (alpha,))
        else:
            d.rectangle([0, i, W, i + k * 2], fill=col + (alpha,))


def _arrow_pair(d, x, y, s, k, down=True):
    """Two chunky 'this side up' arrows (pointing down on an upside-down box) above a bar."""
    sg = 1 if down else -1
    for i in (-1, 1):
        cx = x + i * s * 0.36
        sh = s * 0.11
        d.rectangle([cx - sh, y - sg * s * 0.42, cx + sh, y + sg * s * 0.05], fill=INK + (255,))
        d.polygon([(cx - s * 0.27, y + sg * s * 0.02), (cx + s * 0.27, y + sg * s * 0.02), (cx, y + sg * s * 0.42)],
                  fill=INK + (255,))
    yb = y + sg * s * 0.52
    d.rectangle([x - s * 0.66, min(yb, yb + sg * s * 0.1), x + s * 0.66, max(yb, yb + sg * s * 0.1)],
                fill=INK + (255,))


def _glass_icon(d, x, y, s, k):
    """Fragile icon: a wine glass with a crack (plain shapes, no text)."""
    w = int(max(3, s * 0.07))
    d.rectangle([x - s * 0.5, y - s * 0.62, x + s * 0.5, y + s * 0.62], outline=INK + (255,), width=w)
    # bowl
    d.chord([x - s * 0.3, y - s * 0.62, x + s * 0.3, y + s * 0.08], 0, 180, fill=INK + (255,))
    d.rectangle([x - s * 0.3, y - s * 0.46, x + s * 0.3, y - s * 0.28], fill=INK + (255,))
    d.rectangle([x - s * 0.04, y - s * 0.05, x + s * 0.04, y + s * 0.36], fill=INK + (255,))
    d.rectangle([x - s * 0.22, y + s * 0.34, x + s * 0.22, y + s * 0.44], fill=INK + (255,))
    # crack (light zigzag through the bowl)
    d.line([(x + s * 0.06, y - s * 0.46), (x - s * 0.06, y - s * 0.3), (x + s * 0.08, y - s * 0.18),
            (x - s * 0.02, y - s * 0.04)], fill=KRAFT + (255,), width=max(2, int(s * 0.05)))


def _dent(d, x, y, s, k, ang=0.3):
    """Crease: darker V with a lighter highlight edge."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(-1.0, 0.0), (-0.2, 0.18), (0.3, -0.1), (1.0, 0.12)]
    P = [(x + s * (px * ca - py * sa), y + s * (px * sa + py * ca)) for px, py in pts]
    d.line(P, fill=KRAFT_LO + (255,), width=max(3, int(s * 0.09)), joint='curve')
    d.line([(px + 3 * k, py + 4 * k) for px, py in P], fill=KRAFT_HI + (200,), width=max(2, int(s * 0.05)))
    d.polygon([P[1], P[2], (P[2][0] + s * 0.1, P[2][1] + s * 0.35), (P[1][0], P[1][1] + s * 0.3)],
              fill=KRAFT_LO + (90,))


def _box_face_img(face, crumpled=False):
    """Outer face textures of the box: 'front', 'back', 'side', 'flap_f', 'flap_b', 'inner'."""
    key = ('cbox', face, bool(crumpled))
    im = _TEX.get(key)
    if im is not None:
        return im
    if face in ('front', 'back'):
        N = (352, 336)
        Wu, Hu = BOX_W, BOX_H
    elif face == 'side':
        N = (224, 336)
        Wu, Hu = BOX_D, BOX_H
    elif face in ('flap_f', 'flap_b'):
        N = (352, 112)
        Wu, Hu = BOX_W, BOX_D / 2
    else:
        N = (128, 128)
        Wu, Hu = 1, 1
    base = KRAFT if face != 'inner' else KRAFT_IN
    if face in ('flap_f', 'flap_b'):
        base = KRAFT_HI
    im, d, k = _ss(N)
    W, H = N[0] * k, N[1] * k
    d.rectangle([0, 0, W, H], fill=base + (255,))
    ppu = W / Wu                    # pixels per world unit
    if face == 'inner':
        _corrugate(d, W, H, k, (40, 26, 16), step=12, alpha=50)
        im = _ss_done(im, N)
        _TEX[key] = im
        return im
    _corrugate(d, W, H, k, KRAFT_LO, step=11, vertical=face not in ('flap_f', 'flap_b'), alpha=34)
    # soft darker border (worn edges)
    bw = int(0.12 * ppu)
    for i in range(6):
        a = int(70 * (1 - i / 6))
        d.rectangle([i * bw / 6, i * bw / 6, W - i * bw / 6, H - i * bw / 6], outline=KRAFT_LO + (a,),
                    width=int(bw / 6) + 1)
    if face in ('front', 'back'):
        # tape tail running down from the top edge (top of the image = top of the box)
        tw = 0.5 * ppu
        d.rectangle([W / 2 - tw / 2, 0, W / 2 + tw / 2, 0.62 * ppu], fill=TAPE + (255,))
        d.rectangle([W / 2 - tw / 2, 0.62 * ppu - 2 * k, W / 2 + tw / 2, 0.62 * ppu + 2 * k], fill=(200, 170, 120, 255))
        d.rectangle([W / 2 - tw / 2 + 4 * k, 0, W / 2 - tw / 2 + 9 * k, 0.6 * ppu], fill=(250, 232, 190, 255))
        # 'this way up' arrows (upside-down box -> pointing down) and the fragile glass, top corners
        if face == 'front':
            _arrow_pair(d, 0.85 * ppu, 0.95 * ppu, 0.95 * ppu, k, down=True)
            _glass_icon(d, W - 0.8 * ppu, 0.95 * ppu, 0.95 * ppu, k)
            _dent(d, W - 0.9 * ppu, H - 1.1 * ppu, 0.5 * ppu, k, ang=-0.5)
            _dent(d, 0.75 * ppu, H * 0.62, 0.38 * ppu, k, ang=0.9)
        else:
            _arrow_pair(d, W - 0.9 * ppu, 0.95 * ppu, 0.95 * ppu, k, down=True)
            # blank shipping label (lines + bars, no text)
            lx, ly = 0.45 * ppu, 1.75 * ppu
            d.rectangle([lx, ly, lx + 1.5 * ppu, ly + 1.0 * ppu], fill=(250, 248, 240, 255))
            for i in range(3):
                d.rectangle([lx + 0.12 * ppu, ly + (0.14 + 0.16 * i) * ppu, lx + (0.9 - 0.2 * i) * ppu,
                             ly + (0.22 + 0.16 * i) * ppu], fill=(150, 150, 160, 255))
            for i in range(14):
                bx = lx + (0.14 + 0.085 * i) * ppu
                d.rectangle([bx, ly + 0.66 * ppu, bx + (0.03 if i % 3 else 0.05) * ppu, ly + 0.9 * ppu],
                            fill=(40, 40, 48, 255))
            _dent(d, W * 0.62, H * 0.7, 0.55 * ppu, k, ang=0.2)
    elif face == 'side':
        # hand-hold slot (dark), label patch, dent
        sx, sy = W / 2, 0.75 * ppu
        d.rounded_rectangle([sx - 0.45 * ppu, sy - 0.13 * ppu, sx + 0.45 * ppu, sy + 0.13 * ppu], int(0.13 * ppu),
                            fill=(46, 30, 18, 255))
        d.rounded_rectangle([sx - 0.45 * ppu, sy - 0.13 * ppu, sx + 0.45 * ppu, sy - 0.07 * ppu], int(0.06 * ppu),
                            fill=(26, 16, 10, 255))
        d.arc([sx - 0.45 * ppu, sy - 0.18 * ppu, sx + 0.45 * ppu, sy + 0.2 * ppu], 20, 160,
              fill=KRAFT_LO + (255,), width=3 * k)
        _arrow_pair(d, W / 2, 1.9 * ppu, 0.8 * ppu, k, down=True)
        _dent(d, W * 0.35, H * 0.78, 0.45 * ppu, k, ang=-0.3)
    else:   # top flaps: tape along the meeting edge (flap_f: image top edge = seam; flap_b: image bottom = seam)
        tw = 0.26 * ppu
        y0, y1 = (0, tw) if face == 'flap_f' else (H - tw, H)
        d.rectangle([0, y0, W, y1], fill=TAPE + (255,))
        d.rectangle([0, y0 + (tw - 4 * k if face == 'flap_f' else 0), W, y0 + (tw if face == 'flap_f' else 4 * k)],
                    fill=(200, 170, 120, 255))
        d.rectangle([0, (y0 + 5 * k) if face == 'flap_f' else y0 + 9 * k, W,
                     (y0 + 10 * k) if face == 'flap_f' else y0 + 14 * k], fill=(250, 232, 190, 255))
        # tape tails folding over the front/back edges
        d.rectangle([W / 2 - 0.25 * ppu, 0 if face == 'flap_b' else H - 0.22 * ppu, W / 2 + 0.25 * ppu,
                     0.22 * ppu if face == 'flap_b' else H], fill=TAPE + (255,))
        if face == 'flap_f':
            _dent(d, W * 0.25, H * 0.55, 0.35 * ppu, k, ang=0.1)
    if crumpled:
        for (x, y, s, a) in ((0.3, 0.4, 0.7, 0.6), (0.7, 0.3, 0.6, -0.8), (0.55, 0.75, 0.8, 0.2), (0.2, 0.8, 0.5, -0.4)):
            _dent(d, W * x, H * y, s * ppu, k, ang=a)
    im = _ss_done(im, N)
    _TEX[key] = im
    return im


def _q(x, n):
    return round(float(x) * n) / n


def _hole_img(side, eyes, blink):
    """Jagged dark eye-hole decal (+ a white comic eye peeking out). side -1 left hole, +1 right hole."""
    if eyes is None:
        dx = dy = None
        key = ('cbox_hole', side, None)
    else:
        dx, dy = _clamp(_q(eyes[0], 8), -1, 1), _clamp(_q(eyes[1], 8), -1, 1)
        blink = _clamp(_q(blink, 10))
        key = ('cbox_hole', side, dx, dy, blink)
    im = _TEX.get(key)
    if im is not None:
        return im, key
    N = (128, 104)
    im, d, k = _ss(N)
    W, H = N[0] * k, N[1] * k
    cx, cy = W / 2, H / 2
    # jagged hole outline (hand-cut with scissors): fixed irregular zigzag, different per side
    rng = random.Random(41 if side < 0 else 43)
    pts = []
    n = 11
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.25, 0.25)) / n
        r = 1.0 + (0.13 if i % 2 else -0.1) + rng.uniform(-0.06, 0.06)
        pts.append((cx + math.cos(a) * W * 0.42 * r, cy + math.sin(a) * H * 0.4 * r))
    # torn lighter rim (raw corrugated edge) then the dark hole, darkest at the centre
    rim = [(cx + (px - cx) * 1.1, cy + (py - cy) * 1.12) for px, py in pts]
    d.polygon(rim, fill=KRAFT_EDGE + (255,))
    d.polygon(pts, fill=(22, 14, 10, 255))
    inner = [(cx + (px - cx) * 0.8, cy + (py - cy) * 0.78) for px, py in pts]
    d.polygon(inner, fill=(8, 5, 4, 255))
    if dx is not None:
        ew, eh = W * 0.19, H * 0.2
        ex, ey = cx + dx * W * 0.1, cy - dy * H * 0.08
        op = 1.0 - blink
        if op > 0.06:
            e = Image.new('RGBA', im.size, (0, 0, 0, 0))
            de = ImageDraw.Draw(e)
            de.ellipse([ex - ew, ey - eh * op, ex + ew, ey + eh * op], fill=(255, 255, 255, 255))
            pr = ew * 0.55
            px, py = ex + dx * ew * 0.42, ey - dy * eh * 0.4
            de.ellipse([px - pr, py - pr * 1.08, px + pr, py + pr * 1.08], fill=(20, 16, 24, 255))
            de.ellipse([px - pr * 0.62 + pr * 0.1, py - pr * 0.75, px - pr * 0.1 + pr * 0.1, py - pr * 0.22],
                       fill=(255, 255, 255, 255))
            # keep the pupil inside the white
            m = Image.new('L', im.size, 0)
            ImageDraw.Draw(m).ellipse([ex - ew, ey - eh * op, ex + ew, ey + eh * op], fill=255)
            e.putalpha(Image.fromarray(np.minimum(np.asarray(e.split()[3]), np.asarray(m))))
            im.alpha_composite(e)
        else:
            d.line([(ex - ew, ey), (ex + ew, ey)], fill=(230, 230, 230, 255), width=4 * k)
    im = _ss_done(im, N)
    _TEX[key] = im
    return im, key


def _wall(B, size, Ml, outer_img, outer_key, inner=True):
    """Thin box wall; its +Z face is the outside (textured), -Z face the dark inside, edges raw cardboard."""
    tex = {'front': outer_img}
    if inner:
        tex['back'] = _box_face_img('inner')
    return B._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': KRAFT_EDGE, 'bevel': False,
                   'tex': tex, 'tex_key': outer_key, 'm': B.M @ Ml})


def _cbox(B, t, kw):
    W, H, D, T = BOX_W, BOX_H, BOX_D, BOX_T
    c = _clamp(float(kw.get('crumple', 0.0)))
    fl = _clamp(float(kw.get('flaps', 0.0)))
    cr = c > 0.3
    S = B.sub(_crumple_m(c))
    fimg, bimg, simg = _box_face_img('front', cr), _box_face_img('back', cr), _box_face_img('side', cr)
    bow = 5.0 * c
    _wall(S, (W, H, T), trans(0, H / 2, D / 2 - T / 2) @ rot_x(-bow), fimg, ('cbox_front', cr))
    _wall(S, (W, H, T), trans(0, H / 2, -D / 2 + T / 2) @ rot_y(180) @ rot_x(bow * 0.6), bimg, ('cbox_back', cr))
    for sx in (-1, 1):
        _wall(S, (D - 2 * T, H, T), trans(sx * (W / 2 - T / 2), H / 2, 0) @ rot_y(90 * sx) @ rot_x(bow * 0.8 * sx),
              simg, ('cbox_side', cr))
    # darker chunky vertical corner edges + bottom rim lip (raw cut edge)
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.box((0.16, H - 0.02, 0.16), (sx * (W / 2 - 0.05), H / 2, sz * (D / 2 - 0.05)), KRAFT_LO, bevel=True)
    # top: two flaps hinged at the front and back top edges, meeting in the middle (taped seam)
    ang = 125.0 * fl - 4.0 * c
    for sz, face in ((1, 'flap_f'), (-1, 'flap_b')):
        a = ang * (1.0 if sz > 0 else 0.92)
        Mh = trans(0, H - T / 2, sz * (D / 2)) @ rot_x(sz * a) @ trans(0, 0, -sz * D / 4)
        img = _box_face_img(face, cr)
        S._add({'kind': 'box', 'size': (W, T, D / 2), 'color': KRAFT_EDGE, 'bevel': False,
                'tex': {'top': img, 'bottom': _box_face_img('inner')}, 'tex_key': ('cbox_' + face, cr),
                'm': S.M @ Mh})
    for sz in (-1, 1):       # top edges along X
        S.box((W - 0.02, 0.16, 0.16), (0, H - 0.05, sz * (D / 2 - 0.05)), KRAFT_LO, bevel=True)
    for sx in (-1, 1):       # top edges along Z
        S.box((0.16, 0.16, D - 0.02), (sx * (W / 2 - 0.05), H - 0.05, 0), KRAFT_LO, bevel=True)
    if fl > 0.02:
        # short side flaps lift a little too, and the dark inside shows
        for sx in (-1, 1):
            Mh = trans(sx * (W / 2 - T / 2), H - T / 2, 0) @ rot_z(-sx * 70 * fl) @ trans(-sx * 0.45, 0, 0)
            S.box((0.9, T * 0.9, D - 0.3), (0, 0, 0), KRAFT_HI, bevel=False).update({'m': S.M @ Mh})
        S.box((W - 2 * T - 0.02, 0.02, D - 2 * T - 0.02), (0, H - T - 0.02, 0), KRAFT_IN, bevel=False)
    # eye holes on the front (decals: jagged dark hole, optional peeking eyes)
    eyes = kw.get('eyes', None)
    blink = float(kw.get('blink', 0.0))
    hw, hh = 0.86, 0.7
    for side in (-1, 1):
        img, key = _hole_img(side, eyes, blink)
        Ml = trans(0, H / 2, D / 2) @ rot_x(-bow) @ trans(side * BOX_HOLE_X, BOX_HOLE_Y - H / 2, 0.004)
        S._add({'kind': 'quad', 'size': (hw, hh), 'img': img, 'tex_key': key, 'decal': True, 'cast': False,
                'm': S.M @ Ml}, emit=0.12)


# ---- clipboard
CLIP_W, CLIP_H, CLIP_D = 1.0, 1.36, 0.07


def _clip_paper_img():
    key = ('clip_paper',)
    im = _TEX.get(key)
    if im is not None:
        return im
    N = (160, 200)
    im, d, k = _ss(N)
    W, H = N[0] * k, N[1] * k
    d.rectangle([0, 0, W, H], fill=(252, 252, 246, 255))
    d.rectangle([0, 34 * k, W, 40 * k], fill=(120, 170, 230, 255))
    d.rounded_rectangle([14 * k, 12 * k, 90 * k, 24 * k], 5 * k, fill=(60, 70, 100, 255))   # heading bar
    for i in range(7):
        y = (54 + 20 * i) * k
        d.rectangle([16 * k, y, 30 * k, y + 13 * k], outline=(90, 100, 120, 255), width=2 * k)   # checkbox
        if i in (0, 1, 2, 4):
            d.line([(17 * k, y + 6 * k), (22 * k, y + 12 * k), (34 * k, y - 4 * k)], fill=(225, 50, 60, 255),
                   width=3 * k)
        d.rounded_rectangle([38 * k, y + 3 * k, (38 + 60 + (i * 37) % 50) * k, y + 10 * k], 3 * k,
                            fill=(150, 156, 172, 255))
    im = _ss_done(im, N)
    _TEX[key] = im
    return im


def _clipboard(B, t, kw):
    W, H, D = CLIP_W, CLIP_H, CLIP_D
    board = tuple(kw.get('color', (176, 120, 62)))
    S = B.sub(trans(0, H / 2, 0))
    _rrect(S, W, H, D, 0.0, board, 0.1)
    _rrect(S, W + 0.02, H + 0.02, D * 0.4, 0.0, _lerp(board, (60, 30, 10), 0.3), 0.11)
    S.box((W - 0.14, H - 0.24, 0.02), (0, -0.07, D / 2 + 0.01), (240, 240, 232), bevel=False)   # paper stack edge
    S._add({'kind': 'quad', 'size': (W - 0.16, H - 0.26), 'img': _clip_paper_img(), 'tex_key': ('clip_paper',),
            'cast': False, 'm': S.M @ trans(0, -0.07, D / 2 + 0.022) @ rot_z(-1.5)})
    met, met_hi, met_lo = (196, 202, 214), (236, 240, 248), (130, 136, 150)
    y = H / 2 - 0.12
    S.box((0.5, 0.2, 0.06), (0, y, D / 2 + 0.04), met_lo)
    S.box((0.42, 0.26, 0.1), (0, y - 0.02, D / 2 + 0.08), met, rot=(0, -10, 0))
    S.cyl(0.07, 0.46, (0, y + 0.08, D / 2 + 0.1), met_hi, rot=(0, 0, 90), seg=12)
    S.box((0.2, 0.08, 0.04), (0, y + 0.16, D / 2 + 0.07), met_hi)
    for sx in (-1, 1):
        S.sph(0.035, (sx * 0.19, y - 0.06, D / 2 + 0.08), met_lo)
    S.cyl(0.045, 0.04, (0, H / 2 - 0.05, 0), (40, 26, 16), rot=(0, 90, 0), seg=10)    # hang hole


# ---- bird
BIRD_Y = (255, 212, 40)
BIRD_Y_HI = (255, 236, 120)
BIRD_Y_LO = (232, 166, 20)
BIRD_ORANGE = (255, 128, 30)


def _bird(B, t, kw):
    flap = kw.get('flap', None)
    perched = bool(kw.get('perched', flap is None))
    hop = _clamp(float(kw.get('hop', 0.0)))
    look = float(kw.get('look', 0.0))
    tilt = float(kw.get('tilt', 0.0))
    col = tuple(kw.get('color', BIRD_Y))
    hi = _lerp(col, (255, 255, 255), 0.35)
    lo = _lerp(col, (200, 100, 0), 0.25)
    hy = 0.3 * math.sin(math.pi * hop)
    sq = 1.0 - 0.12 * math.sin(math.pi * hop * 2) if hop > 0 else 1.0
    flying = flap is not None
    leg = 0.1 if not flying else 0.05
    # legs + feet (or tucked in flight)
    for sx in (-1, 1):
        if not flying:
            B.box((0.03, leg + 0.04, 0.03), (sx * 0.06, leg / 2 + hy, 0.0), BIRD_ORANGE, bevel=False)
            B.box((0.06, 0.025, 0.12), (sx * 0.06, 0.012 + hy, 0.03), BIRD_ORANGE, bevel=False)
        else:
            B.box((0.03, 0.05, 0.08), (sx * 0.05, 0.08, -0.06), BIRD_ORANGE, rot=(0, -40, 0), bevel=False)
    S = B.sub(trans(0, leg + hy, 0) @ scale_m(1.0, sq, 1.0) @ rot_x(-8 if not flying else 6))
    # body: chunky rounded block + belly
    S.box((0.3, 0.27, 0.36), (0, 0.15, 0), col)
    S.box((0.24, 0.16, 0.2), (0, 0.1, 0.1), hi)
    # tail: two fanned slats angled up at the back
    for sx in (-1, 1):
        S.box((0.09, 0.03, 0.2), (sx * 0.04, 0.24, -0.24), lo, rot=(sx * 10, -28, 0), bevel=False)
    # head (look = yaw, tilt = roll)
    Hd = S.sub(trans(0, 0.3, 0.1) @ rot_y(look) @ rot_z(tilt))
    Hd.box((0.25, 0.23, 0.23), (0, 0.1, 0.03), col)
    Hd.box((0.12, 0.04, 0.07), (0, 0.24, -0.0), lo, rot=(0, -20, 0), bevel=False)      # tuft
    Hd.box((0.08, 0.06, 0.14), (0, 0.08, 0.19), BIRD_ORANGE, bevel=False)              # beak
    Hd.box((0.05, 0.03, 0.06), (0, 0.06, 0.27), (230, 100, 20), bevel=False)
    for sx in (-1, 1):
        Hd.sph(0.04, (sx * 0.085, 0.13, 0.14), (24, 20, 28), sc=(1, 1.15, 0.6))
        Hd.sph(0.013, (sx * 0.085 + 0.012, 0.148, 0.165), (255, 255, 255), unlit=True)
        Hd.sph(0.028, (sx * 0.12, 0.06, 0.1), (255, 140, 120), sc=(0.5, 1, 1))       # cheek blush
    # wings
    if flying:
        a = -15.0 + 70.0 * math.sin(2 * math.pi * float(flap))
    else:
        a = 0.0
    for sx in (-1, 1):
        W_ = S.sub(trans(sx * 0.15, 0.24, 0.0) @ rot_z(sx * a))
        if flying:
            W_.box((0.26, 0.035, 0.2), (sx * 0.13, 0, 0), lo, bevel=False)
            W_.box((0.1, 0.036, 0.13), (sx * 0.25, 0, -0.04), _lerp(lo, (180, 90, 0), 0.25), bevel=False)
        else:
            W_.box((0.04, 0.16, 0.26), (sx * 0.01, -0.07, -0.03), lo, rot=(0, 10, 0), bevel=False)


def arm_perch(hand_m, along=0.6):
    """World xyz on the upward-facing surface of an avatar's arm block, for standing a 'bird' on it.
    hand_m = avatar.hand_matrix(...). along = distance from the fist centre toward the shoulder (0 .. 1.5);
    ignored when the fist's end face is the top (arm pointing up)."""
    H = np.asarray(hand_m, float)
    up = _v((0, 1, 0))
    cands = [((1, 0, 0), 0.5), ((-1, 0, 0), 0.5), ((0, 0, 1), 0.5), ((0, 0, -1), 0.5), ((0, -1, 0), 0.5)]
    best = max(cands, key=lambda c: float(np.dot(H[:3, :3] @ _v(c[0]), up)))
    n = _v(best[0])
    p = n * best[1]
    if n[1] == 0:
        p = p + _v((0, float(along), 0))
    return tuple(float(x) for x in _xf(H, p))


# ---- party horn (blower) and party hat
PARTY_COLS = [(255, 80, 140), (255, 214, 50), (60, 196, 240), (110, 214, 100), (180, 110, 250), (255, 140, 40)]


def _party_horn(B, t, kw):
    """Origin = mouthpiece tip (at the lips); the horn points along +Z. kw blow=0..1 unrolls the paper tongue."""
    blow = _clamp(float(kw.get('blow', 0.0)))
    c1 = tuple(kw.get('color', (255, 80, 140)))
    c2 = tuple(kw.get('color2', (255, 230, 90)))
    B.cyl(0.07, 0.14, (0, 0, 0.07), (250, 250, 250), rot=(0, 90, 0), seg=12)          # mouthpiece
    n = 6
    for i in range(n):
        r = 0.07 + 0.012 * i
        B.cyl(r, 0.1, (0, 0, 0.18 + 0.1 * i), c1 if i % 2 == 0 else c2, rot=(0, 90, 0), seg=14)
    z0 = 0.18 + 0.1 * n - 0.05
    # paper tongue: segments, curled tight when blow=0, straight when blow=1
    L = 1.6
    m = 18
    seg = L / m
    curl = (1 - blow) * 3.2 * math.pi       # total turn angle
    p = _v((0, 0, z0))
    ang = 0.0
    for i in range(m):
        k = i / m
        dang = curl / m * (0.4 + 1.2 * k)  # tighter toward the tip
        q = p + _v((0, -math.sin(ang), math.cos(ang))) * seg
        mid = (p + q) / 2
        Ml = trans(*mid) @ rot_x(math.degrees(ang))
        B.boxm((0.2 - 0.03 * k, 0.025, seg * 1.12), Ml, c1 if (i // 2) % 2 == 0 else c2, bevel=False)
        p = q
        ang += dang
    if blow > 0.6:   # fringe at the tip
        for j in range(3):
            B.boxm((0.05, 0.02, 0.2), trans(*p) @ rot_x(math.degrees(ang)) @ rot_y(-20 + 20 * j) @ trans(0, 0, 0.1),
                   PARTY_COLS[(j + 2) % 6], bevel=False)


def _party_hat(B, t, kw):
    """Cone hat, origin = centre of the brim (sit it on the head top). kw color, tilt."""
    c1 = tuple(kw.get('color', (60, 196, 240)))
    tilt = float(kw.get('tilt', 0.0))
    Hh, R = 1.15, 0.5
    S = B.sub(rot_z(tilt))
    S._add({'kind': 'cone', 'radius': R, 'height': Hh, 'segments': 20, 'color': c1, 'm': S.M @ trans(0, Hh / 2, 0)})
    # stripes: rings of small boxes hugging the cone (spiral feel)
    for j, f in enumerate((0.18, 0.42, 0.66)):
        y = Hh * f
        r = R * (1 - f) + 0.012
        n = max(6, int(18 * (1 - f)))
        col = PARTY_COLS[(j * 2 + 1) % 6]
        for i in range(n):
            a = 2 * math.pi * i / n
            S.boxm((2 * math.pi * r / n * 1.1, 0.1, 0.03),
                   rot_y(-math.degrees(a) + 90) @ trans(0, y, r) @ rot_x(-math.degrees(math.atan2(R, Hh))), col,
                   bevel=False)
    # polka dots between stripes
    for j, f in enumerate((0.3, 0.54)):
        r = R * (1 - f) + 0.01
        for i in range(6):
            a = 2 * math.pi * (i + 0.5 * j) / 6
            S.sph(0.045, (r * math.cos(a), Hh * f, r * math.sin(a)), (255, 255, 255), sc=(1, 1, 0.5),
                  rot=(-math.degrees(a) + 90, 0, 0))
    # fluffy fringe brim + pom-pom
    for i in range(14):
        a = 2 * math.pi * i / 14
        S.sph(0.06, ((R + 0.01) * math.cos(a), 0.03, (R + 0.01) * math.sin(a)), PARTY_COLS[i % 6])
    S.sph(0.12, (0, Hh + 0.06, 0), (255, 214, 50))          # fluffy pom-pom
    for i in range(5):
        a = 2 * math.pi * i / 5
        S.sph(0.075, (0.08 * math.cos(a), Hh + 0.08 + 0.03 * (i % 2), 0.08 * math.sin(a)), (255, 236, 120))


def on_head(style, pose, sink=0.28):
    """4x4 matrix at the top of an avatar's head (hair top - sink), +Y = head up, +Z ~ facing. For party_hat."""
    import avatar as _A
    top = _v(_A.head_top(style, pose))
    hc = _v(_A.head_center(style, pose))
    up = _unit(top - hc)
    yaw = math.radians(float((pose or {}).get('yaw', 0.0)) + float((pose or {}).get('head_yaw', 0.0)))
    return _frame_y(top - up * sink, up, ref=(math.sin(yaw), 0, math.cos(yaw)))


# ---- confetti fx
CONFETTI_COLS = ((255, 76, 140), (255, 210, 40), (50, 190, 245), (100, 214, 90), (170, 100, 250),
                 (255, 140, 40), (250, 250, 250))


def confetti(pos, t, n=40, seed=1, spread=3.0, colors=None, floor=None, size=1.0):
    """Deterministic paper-confetti burst at pos; t = seconds since the burst.
    Pieces shoot up and out, tumble, then flutter down (gravity + strong air drag, side sway).
    Each piece i has its own RNG seeded from (seed, i) with a fixed number of draws: identity never changes.
    floor: optional ground y (pieces come to rest flat on it). size scales the paper pieces."""
    t = float(t)
    if t < 0:
        return []
    cols = list(colors) if colors else list(CONFETTI_COLS)
    p0 = _v(pos)
    g = 9.0
    out = []
    if t < 0.18:     # pop flash
        k = 1 - t / 0.18
        out.append(_bb(p0, spread * 0.7 * (0.6 + 0.4 * (1 - k)), _radial('glow', (255, 240, 200)), ('fx_glow', (255, 240, 200)),
                       alpha=0.8 * k))
    for i in range(int(n)):
        rng = np.random.default_rng([int(seed) & 0xFFFFFFFF, i, 7919])
        r = rng.random(16)               # all draws, unconditional
        az = 2 * math.pi * r[0]
        el = math.radians(35 + 50 * r[1])
        kd = 3.4 + 1.8 * r[2]            # drag (1/s): terminal fall speed g/kd ~ 1.7 .. 2.6 u/s (paper)
        sp = spread * kd * (0.75 + 0.6 * r[3])
        v0 = _v((math.cos(el) * math.cos(az) * 1.3, math.sin(el) * 1.2, math.cos(el) * math.sin(az) * 1.3)) * sp
        ci = int(r[4] * len(cols)) % len(cols)
        strip = r[5] < 0.18
        w = (0.1 if strip else 0.24 + 0.1 * r[6]) * size
        h = (0.6 if strip else 0.16 + 0.06 * r[7]) * size
        spin = _v((r[8] - 0.5, r[9] - 0.5, r[10] - 0.5)) * 1400 + _v((0, 0, 200 * (1 if r[11] > 0.5 else -1)))
        ph = 2 * math.pi * r[12]
        sw = (0.35 + 0.45 * r[13]) * spread / 3.0
        fw = 3.0 + 2.5 * r[14]
        rot0 = _v((r[15], r[0] * 0.7 + r[3] * 0.3, r[6])) * 360
        e = 1 - math.exp(-kd * t)
        x = v0[0] / kd * e
        z = v0[2] / kd * e
        y = (v0[1] + g / kd) / kd * e - g / kd * t
        settle = 1 - math.exp(-1.2 * t)        # sway grows once the burst has slowed
        x += sw * settle * math.sin(fw * t + ph)
        z += sw * settle * math.cos(fw * 0.8 * t + ph * 1.3)
        q = p0 + _v((x, y, z))
        ang = rot0 + spin * (1 - math.exp(-1.5 * t)) / 1.5 + _v((90, 40, 60)) * t * (0.5 + r[13])
        if floor is not None and q[1] <= floor + 0.012:
            q[1] = floor + 0.012
            ang = _v((ang[0], 0.0, 0.0))
            rotv = (float(ang[0]), 90.0, 0.0)
        else:
            rotv = (float(ang[0]), float(ang[1]), float(ang[2]))
        out.append({'kind': 'box', 'size': (w, h, 0.012), 'color': cols[ci], 'bevel': False, 'cast': False,
                    'emit': 0.15, 'm': mat_trs(tuple(q), rotv)})
    return out


# ---- holding helpers (world-oriented grips)
def euler_of(R):
    """(yaw, pitch, roll) degrees of a rotation (3x3 or 4x4) in the engine order Ry @ Rx @ Rz."""
    R = np.asarray(R, float)[:3, :3]
    b = math.asin(_clamp(-R[1, 2], -1.0, 1.0))
    a = math.atan2(R[0, 2], R[2, 2])
    c = math.atan2(R[1, 0], R[1, 1])
    return (math.degrees(a), math.degrees(b), math.degrees(c))


def held_m(hand_m, rot=(0, 0, 0), offset=(0, 0, 0)):
    """4x4 placing a prop at the fist with a WORLD orientation rot=(yaw,pitch,roll); offset in that rotated
    frame. Use as prop(name, m=held_m(A.hand_matrix(st, pose, side), ...)) when the hand-relative rot of
    prop_r/prop_l is awkward (props that must stay upright or face the camera whatever the arm does)."""
    p = np.asarray(hand_m, float)[:3, 3]
    return trans(*p) @ mat_trs((0, 0, 0), rot) @ trans(*offset)


def hand_rot(hand_m, rot=(0, 0, 0)):
    """The prop_r/prop_l 'rot' that gives a held prop the WORLD orientation rot=(yaw,pitch,roll) for this
    hand matrix (recompute per pose: the spec is relative to the fist)."""
    H = np.asarray(hand_m, float)[:3, :3]
    Rw = mat_trs((0, 0, 0), rot)[:3, :3]
    return euler_of(H.T @ Rw)
