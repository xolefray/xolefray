def _lot_windows(lot_x=0.0):
    H = _HOUSE0
    return [((lot_x + x, y, H['front'] + 0.2), (w, h)) for (x, y, w, h) in H['windows']]


def _lot_roof(lot_x=0.0):
    H = _HOUSE0
    y, z = H['wall_h'] - 0.15, H['front'] + 0.75
    return ((lot_x - H['W'] / 2 + 0.8, y, z), (lot_x + H['W'] / 2 - 0.8, y, z))


def _wbasis(c, n):
    """Frame at window centre c with +Z = outward normal n (horizontal), +Y up."""
    n = _unit((n[0], 0.0, n[2]))
    x = np.cross((0.0, 1.0, 0.0), n)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, (0, 1, 0), n, _v(c)
    return M


def house_fire(t, k=1.0, windows=None, roof=None, lot_x=0.0, smoke=None):
    """A building on fire. windows = [(centre xyz, (w, h)) or (centre, (w, h), outward normal)] - centre on the
    glass surface; normal default (0,0,1). roof = (a, b) world points of the burning roof edge (or None for
    none when windows are given). smoke = xyz base of the smoke column (default: above roof / top window).
    No windows -> set_town's Milo house at lot_x (windows + front eave + roof slope + chimney).
    k 0..1 = spread: 0-0.3 windows ignite, 0.25-0.75 roof, smoke from 0.1."""
    t = float(t)
    k = _clamp(float(k))
    if k <= 0:
        return []
    town = windows is None
    if town:
        windows = _lot_windows(lot_x)
        roof = _lot_roof(lot_x)
    out = []
    kw = _clamp(k / 0.3)
    kr = _clamp((k - 0.25) / 0.5)
    tops = []
    for wi, win in enumerate(windows):
        c, (w, h) = win[0], win[1]
        n = win[2] if len(win) > 2 else (0.0, 0.0, 1.0)
        Mw = _wbasis(c, n)
        nn = Mw[:3, 2]
        fl = 0.85 + 0.15 * math.sin(t * 11 + wi * 2) * math.sin(t * 7.3 + wi)
        top = _mix((255, 120, 30), (255, 180, 60), fl - 0.7)
        out.append({'kind': 'box', 'size': (w, h * 0.55, 0.06), 'color': (255, 226, 110), 'm': Mw @ trans(0, -h * 0.22, 0.05),
                    'unlit': True, 'emit': 1.0, 'cast': False})
        out.append({'kind': 'box', 'size': (w, h * 0.47, 0.06), 'color': top, 'm': Mw @ trans(0, h * 0.26, 0.05),
                    'unlit': True, 'emit': 1.0, 'cast': False})
        out.append({'kind': 'box', 'size': (w + 0.7, 2.4, 0.05), 'color': (40, 34, 40), 'alpha': 0.55 * kw,
                    'm': Mw @ trans(0, h / 2 + 1.45, -0.16), 'decal': True, 'cast': False})
        sz = (1.5 + 0.4 * (wi == 0)) * (0.4 + 0.6 * kw) * min(1.0, w / 2.8 + 0.2)
        lean = (nn[0] * 0.55, nn[2] * 0.55)
        for j, dx in enumerate((-w * 0.3, 0.0, w * 0.3)):
            out += _flames(_pt(Mw, dx, h * 0.18, 0.55), sz * (1.15 if j == 1 else 0.9), t, seed=40 + wi * 3 + j,
                           lean=lean, n=5 if j != 1 else 7, embers=(j == 1), glow=(j == 1))
        out.append(_sprite(_pt(Mw, 0, 1.0, 1.4), 7.5, ORANGE, 0.45 * kw))
        tops.append(_pt(Mw, 0, h / 2, 0.5))
    if roof is not None and kr > 0:
        a, b = _v(roof[0]), _v(roof[1])
        L = float(np.linalg.norm(b - a))
        nx = max(2, int(round(L / 2.3)) + 1)
        for i in range(nx):
            q = a + (b - a) * (i / (nx - 1))
            out += _flames(q, (1.6 + 0.5 * (i % 2)) * (0.4 + 0.6 * kr), t + i * 0.37,
                           seed=90 + i, lean=(0.0, 0.25 if town else 0.0), n=5, embers=(i % 3 == 0), glow=(i % 2 == 0))
        out.append(_sprite((a + b) / 2 + np.array([0.0, 1.5, 2.5]), max(14.0, L * 1.3), ORANGE, 0.3 * kr))
    if town and kr > 0:
        H = _HOUSE0
        fz = H['front']
        rise = H['D'] / 2 * H['k']
        for i in range(4):     # flames on the slope
            x = lot_x - 5.5 + 3.7 * i
            out += _flames((x, H['wall_h'] + rise * 0.55, fz - H['D'] * 0.25), 2.0 * kr, t + i * 0.23,
                           seed=120 + i, n=5, embers=False, glow=(i % 2 == 0))
        out += _flames((lot_x + H['chimney'], H['wall_h'] + rise + 1.4, fz - H['D'] * 0.62), 1.6 * kr, t, seed=140, n=5)
    ks = _clamp((k - 0.1) / 0.6)
    if ks > 0:
        if smoke is not None:
            base = _v(smoke)
        elif town:
            H = _HOUSE0
            base = _v((lot_x + 0.5, H['wall_h'] + 4.0, H['front'] - 4.0))
        elif roof is not None:
            base = (_v(roof[0]) + _v(roof[1])) / 2 + np.array([0.0, 2.5, -2.0])
        else:
            base = max(tops, key=lambda p: p[1]) + np.array([0.0, 2.0, 0.0])
        out += _smoke_column(base, t, ks)
        if tops:
            hi = max(tops, key=lambda p: p[1])
            out += _smoke_column(hi + np.array([0.0, 1.5, 0.3]), t, ks * 0.6, seed=9, n=6, height=10.0, drift=(2.0, 1.0),
                                 r0=0.6, r1=1.8)
    cen = np.mean([_v(w[0]) for w in windows], axis=0)
    out.append(_sprite(cen + np.array([0.0, 0.0, 6.0]), 26.0, (255, 140, 50), 0.22 * k))
    return out


