

# =====================================================================================================
# 6c. NEW SOUNDS for this film (electric palette), same layered style as film 6 / film 8
# =====================================================================================================
def flicker_env(dur, seed, lo=0.25, step=(0.012, 0.035)):
    """random stepped flicker 0..1 (electric arcs), smoothed 2 ms"""
    r = np.random.default_rng(seed)
    n = nsamp(dur)
    e = np.zeros(n)
    i = 0
    while i < n:
        k = nsamp(r.uniform(*step))
        e[i:i + k] = r.uniform(lo, 1.0) if r.uniform() > 0.12 else r.uniform(0, 0.15)
        i += k
    return uniform_filter1d(e, nsamp(0.002))


def crackle(dur, rate, seed, lo=1500, hi=12000, amp_env=None):
    """sparse sharp static clicks"""
    r = np.random.default_rng(seed)
    n = nsamp(dur)
    o = np.zeros(n + nsamp(0.02))
    t = 0.0
    while t < dur:
        a = (1.0 if amp_env is None else amp_env(t / dur)) * r.uniform(0.2, 1.0) ** 2
        c = r.standard_normal(nsamp(0.004)) * np.exp(-np.arange(nsamp(0.004)) / SR / r.uniform(0.0003, 0.0012))
        add_at(o, c, t, a)
        t += r.exponential(1 / rate)
    return bp(o, lo, hi)[:n]


def zap(dur=0.6, seed=1, f0=90, sub=1.0, bright=1.0, tau=None):
    """electric ZAP: gritty FM buzz arc + crackle + noise burst + sub thump, bass heavy"""
    r = np.random.default_rng(seed)
    t = tt(dur)
    n = len(t)
    tau = tau or dur * 0.45
    jit = uniform_filter1d(r.standard_normal(n), nsamp(0.004)) * 25
    f = f0 * (1 + 0.6 * np.exp(-t / 0.05)) * (1 + 0.25 * np.clip(jit, -1, 1))
    bz = np.tanh(3.0 * (bl_saw(f, 40, 9000) + 0.6 * bl_square(f * 2.01, 20, 8000)))
    bz = bp(bz, 80, 7000) * flicker_env(dur, seed + 1)
    o = 0.9 * bz
    o += 0.8 * bright * crackle(dur, 450, seed + 2, 2000, 14000)
    o += 1.2 * bright * bp(r.standard_normal(n), 1500, 10000) * np.exp(-t / 0.03)
    env = np.minimum(1, t / 0.002) * np.exp(-t / tau)
    o *= env
    if sub:
        add_at(o, thud(min(dur, 0.5), 130, 42, 0.13, 0.012, 0.5, 400, 2.2, mid=0.4), 0.0, 1.3 * sub)
    o = np.tanh(1.6 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), 0.0), 0.5, 0.15, 7000)


def cartoon_buzz(dur, seed=21):
    """cartoon electrocution buzz: square 60 Hz + 2nd harmonic, 14 Hz flicker AM (skeleton flash rate), crackle"""
    t = tt(dur)
    f = 100 * (1 + 0.02 * np.sin(2 * np.pi * 7 * t))
    s = bl_square(f, 40, 7000) * 0.8 + 0.5 * bl_saw(f * 2, 30, 7000)
    s = s - 0.6 * lp(s, 150, 2)                  # keep it buzzy on phone speakers
    s = np.tanh(2.2 * s)
    am = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 14 * t))
    am = uniform_filter1d(am, nsamp(0.004))
    s = s * am + 0.5 * crackle(dur, 120, seed, 2500, 12000)
    s *= adsr(len(t), 0.004, 0.12)
    return stereo_reverb(pan_st(peaknorm(s), 0.0), 0.4, 0.1)


def snap_whoosh(d=0.32, up=True):
    t = tt(d)
    w = noise_sweep(d, 400 if up else 4000, 5000 if up else 500, q=1.0, curve=0.7)
    w = w * np.sin(np.pi * np.clip(t / d, 0, 1)) ** (0.6 if up else 1.5)
    w += 0.6 * lp(rng.standard_normal(len(t)), 250) * np.sin(np.pi * t / d) ** 2
    return stereo_reverb(pan_st(peaknorm(w), np.linspace(-0.5, 0.5, len(t))), 0.5, 0.15)


def pole_clang():
    """metal streetlight CLANG: palm-slap smack + inharmonic pole modes ringing ~1.6 s + low body thud"""
    d = 2.0
    t = tt(d)
    fr = [212, 583, 1141, 1886, 2817, 3934, 5230]
    o = modes(fr, [1, .9, .75, .55, .4, .25, .15], [0.9, 0.6, 0.4, 0.28, 0.18, 0.12, 0.08], d, 0.003)
    o *= 1 + 0.2 * np.sin(2 * np.pi * 4.5 * t) * np.exp(-t / 0.8)         # pole wobble
    smack = bp(rng.standard_normal(nsamp(0.06)), 500, 6000) * np.exp(-tt(0.06) / 0.008)
    add_at(o, smack, 0.0, 2.5)
    add_at(o, thud(0.5, 140, 55, 0.12, 0.012, 0.6, 600, 2.0), 0.0, 1.6)
    o = np.tanh(1.5 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), 0.1), 1.4, 0.3, 6000)


def lightning_crack():
    """close lightning: white-hot CRACK + zap arc + rolling thunder tail"""
    o = np.zeros((nsamp(2.6), 2))
    add_at(o, zap(0.7, 31, 120, sub=1.0), 0.0, 1.0)
    cr = bp(rng.standard_normal(nsamp(0.12)), 800, 14000) * np.exp(-tt(0.12) / 0.012)
    add_at(o, pan_st(cr, 0), 0.0, 1.8)
    add_at(o, thunder(2.2), 0.05, 0.8)
    return peaknorm(np.tanh(1.3 * o / np.max(np.abs(o))))


def transformer_boom():
    """transformer explosion: big low blast + metallic bang + spark shower"""
    d = 2.0
    t = tt(d)
    o = thud(d, 110, 34, 0.45, 0.03, 1.0, 400, 2.6, mid=0.6)
    o += 0.6 * bp(rng.standard_normal(len(t)), 200, 3000) * np.exp(-t / 0.12)
    add_at(o, modes([310, 795, 1460, 2380], [1, .7, .45, .25], [0.35, 0.22, 0.14, 0.09], 1.0, 0.01), 0.0, 0.5)
    add_at(o, crackle(1.4, 160, 41, 2500, 12000, lambda u: np.exp(-3 * u)), 0.05, 0.6)
    o = np.tanh(1.6 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), -0.1), 1.3, 0.3, 4000)


def power_down(d=1.2, f_from=1400, f_to=60, hum=True):
    """power-down whine: descending saw/sine whine + hum dropping out"""
    t = tt(d)
    f = f_to + (f_from - f_to) * np.exp(-t / (d * 0.33))
    s = np.sin(osc_phase(f)) + 0.35 * bl_saw(f * 0.5, 12, 6000)
    s *= np.minimum(1, t / 0.01) * (1 - t / d) ** 1.2
    if hum:
        fh = 60 * (1 - 0.6 * t / d)
        s += 0.7 * np.tanh(2 * bl_saw(fh, 20, 3000)) * (1 - t / d) ** 2
    return stereo_reverb(pan_st(peaknorm(s), 0.0), 0.8, 0.2)


def grab_thump():
    o = thud(0.4, 150, 70, 0.08, 0.01, 0.6, 900, 1.8, mid=0.6)
    add_at(o, lp(rng.standard_normal(nsamp(0.08)), 2000) * np.exp(-tt(0.08) / 0.015), 0.0, 0.7)   # cloth
    return reverb(peaknorm(o), 0.4, 0.12)


def launch_whoosh(d=0.6):
    t = tt(d)
    w = noise_sweep(d, 300, 3500, q=1.1, curve=0.5) * np.minimum(1, t / 0.03) * np.exp(-t / (d * 0.45))
    w += 0.3 * np.sin(osc_phase(900 * 2 ** (1.5 * t / d))) * np.exp(-t / (d * 0.3))          # cartoon zip
    return stereo_reverb(pan_st(peaknorm(w), np.linspace(-0.6, 0.7, len(t))), 0.6, 0.18)


def bush_crash():
    """cop into the hedge: bowling-pin strike clatter + foliage thrash + leaf/twig snaps + body thud"""
    d = 1.6
    o = np.zeros((nsamp(d), 2))
    add_at(o, pan_st(thud(0.6, 120, 50, 0.15, 0.015, 0.8, 600, 2.2, mid=0.6), 0), 0.0, 1.0)
    r = np.random.default_rng(51)
    for k in range(9):              # bowling pins: hollow woody modes, scattered
        fb = r.uniform(650, 1100)
        pin = modes([fb, fb * 2.62, fb * 4.1], [1, .5, .25], [0.09, 0.05, 0.03], 0.3)
        pin[:nsamp(0.003)] += click(0.003, 2000, 9000, 0.0006)
        add_at(o, pan_st(pin, r.uniform(-.8, .8)), 0.005 + r.exponential(0.06) + 0.02 * k, r.uniform(0.35, 0.9))
    fol = grains(1.0, 900, 600, 7000, (0.003, 0.02), lambda u: np.exp(-2.5 * u), 52, body=0.4)
    add_at(o, pan_st(fol, 0.1), 0.0, 0.9)
    add_at(o, pan_st(crackle(0.7, 60, 53, 1500, 8000, lambda u: np.exp(-3 * u)), -0.2), 0.03, 0.7)   # twigs
    o = np.tanh(1.4 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 0.7, 0.18, 5000)


def siren(d=2.0):
    """police wail (yelp) with doppler approach: 650-1450 Hz sweep, period 0.45 s"""
    t = tt(d)
    ph = (t / 0.45) % 1.0
    tri = np.where(ph < 0.7, ph / 0.7, (1 - ph) / 0.3)
    f = (650 + 800 * tri) * (1 + 0.04 * (1 - t / d))
    s = np.sin(osc_phase(f)) + 0.35 * np.sin(2 * osc_phase(f)) + 0.15 * np.sin(3 * osc_phase(f))
    s = np.tanh(1.5 * s) * np.minimum(1, t / 0.4) * (1 - 0.6 * t / d)
    s *= adsr(len(t), 0.01, 0.3)
    return stereo_reverb(pan_st(peaknorm(s), np.linspace(0.7, 0.0, len(t))), 1.2, 0.3, 5000)


def tyre_screech_stop(d=0.65):
    """tyre screech (narrow squeal + rubber noise) into a heavy van stop: suspension thunk"""
    t = tt(d)
    jit = uniform_filter1d(rng.standard_normal(len(t)), nsamp(0.01)) * 8
    f = 2100 * (1 - 0.2 * t / d) * (1 + 0.03 * jit)
    s = np.sin(osc_phase(f)) + 0.5 * np.sin(osc_phase(f * 1.51))
    s += 1.2 * bp(rng.standard_normal(len(t)), 1500, 4500)
    s *= np.minimum(1, t / 0.03) * np.clip(1 - (t / d) ** 3, 0, 1)
    o = pad_to(s, nsamp(d + 0.8))
    add_at(o, thud(0.7, 95, 40, 0.2, 0.02, 0.9, 400, 2.3, mid=0.5), d - 0.04, 2.0)
    add_at(o, modes([180, 410, 760], [1, .6, .3], [0.2, 0.1, 0.06], 0.6, 0.01), d - 0.03, 0.6)
    return stereo_reverb(pan_st(peaknorm(o), np.linspace(0.5, 0, len(o))), 0.8, 0.18)


def fry_sizzle(d=1.4):
    """frying the van: big zap + hot fat sizzle (dense hi crackle) + low electric growl"""
    o = np.zeros((nsamp(d + 0.4), 2))
    add_at(o, zap(0.5, 61, 100, sub=1.0), 0.0, 1.0)
    t = tt(d)
    sz = crackle(d, 2500, 62, 3000, 14000) + 0.5 * hp(rng.standard_normal(len(t)), 5000)
    sz *= np.minimum(1, t / 0.05) * np.exp(-t / (d * 0.5))
    add_at(o, pan_st(sz, 0.2), 0.03, 0.7)
    gr = np.tanh(2.5 * bl_saw(55 * (1 + 0.1 * np.sin(2 * np.pi * 9 * t)), 30, 3000)) * np.exp(-t / 0.3)
    add_at(o, pan_st(gr, 0), 0.0, 0.6)
    return peaknorm(np.tanh(1.3 * o / np.max(np.abs(o))))


def dying_alarm(d=1.3):
    """car alarm whoop that dies: alternating tone sliding down and slowing, wobbling out"""
    t = tt(d)
    rate = 7 * (1 - 0.6 * t / d)
    ph = np.cumsum(rate) / SR
    sq = np.sign(np.sin(2 * np.pi * ph))
    f = (1100 + 300 * sq) * (1 - 0.65 * (t / d) ** 1.4)
    s = bl_square(f, 12, 6000) * 0.6 + np.sin(osc_phase(f))
    s *= (1 - t / d) ** 0.8 * (0.6 + 0.4 * flicker_env(d, 71, 0.5, (0.02, 0.06)))
    s = bp(s, 300, 5000) * adsr(len(t), 0.01, 0.15)
    return stereo_reverb(pan_st(peaknorm(s), 0.3), 0.7, 0.2)


def tiny_sting():
    """tiny 'uh-oh' sting: two short muted-brass notes falling a semitone (Bb3 -> A3), quiet"""
    o = np.zeros((nsamp(0.9), 2))
    for t0, du, m_ in [(0.0, 0.12, 58), (0.15, 0.4, 57)]:
        n = nsamp(du + 0.08)
        s = brass(mtof(m_), du + 0.08, adsr(n, 0.015, 0.08), nh=10, bright=0.8, fmax=3000)
        s = lp(s, 1800) * (1 + 0.3 * np.sin(2 * np.pi * 5 * tt(du + 0.08)))
        add_at(o, pan_st(s, 0), t0, 1.0)
    return stereo_reverb(peaknorm(o), 0.6, 0.15)


def fuzzy_shuffle(d, rate=9.0, seed=81):
    """fast fuzzy wool-on-shag shuffling: rhythmic brushed noise strokes + static crackle"""
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(d + 0.2))
    k = 0
    t0 = 0.0
    while t0 < d:
        L = r.uniform(0.07, 0.1)
        st_ = bp(r.standard_normal(nsamp(L)), 250 if k % 2 else 400, 4500) * np.sin(np.pi * tt(L) / L) ** 1.5
        add_at(o, st_, t0, r.uniform(0.6, 1.0))
        t0 += 1 / rate * r.uniform(0.9, 1.1)
        k += 1
    o += 0.35 * pad_to(crackle(d, 90, seed + 1, 3000, 12000), len(o))
    o *= adsr(len(o), 0.03, 0.08)
    return stereo_reverb(pan_st(peaknorm(o), 0.0), 0.3, 0.1)


def deep_boom(d=2.4, big=1.0):
    """deep BOOM: long sub drop + blast noise + crack, saturated"""
    t = tt(d)
    o = thud(d, 90, 28, 0.6 * big, 0.04, 1.0, 300, 2.8, mid=0.5)
    o += 0.5 * bp(rng.standard_normal(len(t)), 150, 2500) * np.exp(-t / 0.15)
    add_at(o, bp(rng.standard_normal(nsamp(0.05)), 1000, 12000) * np.exp(-tt(0.05) / 0.006), 0.0, 1.2)
    o = np.tanh(1.8 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), 0), 1.8, 0.3, 2500)


def choir_stab():
    """triumphant choir-like chord HIT (short stab, ~1.1 s): formant-filtered detuned saws, D major + bell + sub"""
    d = 1.3
    t = tt(d)
    o = np.zeros(len(t))
    for m_ in (50, 62, 66, 69, 74, 78):
        for dt in (-0.005, 0.0, 0.005):
            o += bl_saw(mtof(m_) * (1 + dt) * (1 + 0.003 * np.sin(2 * np.pi * 5.5 * t + dt * 900)), 20, 6000)
    v = np.zeros(len(t))
    for fc, a in [(700, 1.0), (1100, 0.55), (2600, 0.2)]:
        v += a * bp(o, fc * 0.85, fc * 1.15)
    env = np.minimum(1, t / 0.025) * (0.35 + 0.65 * np.exp(-t / 0.18)) * np.clip((d - t) / 0.6, 0, 1)
    v *= env
    v += 0.6 * np.max(np.abs(v)) * thud(d, 80, 40, 0.3, 0.02, 0.3, 300, 1.5, mid=0.2)
    st_ = stereo_reverb(pan_st(peaknorm(v), 0), 2.0, 0.4, 6000, 0.02)
    st_ = pad_to(st_, nsamp(2.6))
    add_at(st_, 0.35 * sparkle(0.9, 16, 4500, 10000, seed=91), 0.02)
    return st_


def hum_swell(d, f=60, swell=True, seed=95):
    """electric mains hum: 60 Hz + harmonics, filter opening (swell) + light crackle"""
    t = tt(d)
    s = bl_saw(np.full(len(t), f), 40, 5000) + 0.5 * np.sin(osc_phase(np.full(len(t), 2 * f)))
    s = np.tanh(1.5 * s) + 0.6 * np.tanh(3 * bl_saw(np.full(len(t), 2 * f), 30, 5000))
    s = s - 0.5 * lp(s, 140, 2)                  # audible on phones: weight on 120-600 Hz harmonics
    if swell:
        e = (t / d) ** 0.7
        s = lp(s, 700) * (1 - e) + s * e * 0.8
        env = 0.25 + 0.75 * e
    else:
        env = np.ones(len(t))
    s = s * env + 0.25 * crackle(d, 40, seed, 3000, 12000)
    s *= adsr(len(t), 0.05, 0.3)
    return pan_st(peaknorm(s), 0.0)


def sad_poof():
    """sad poof: soft dust puff + little descending slide whistle"""
    d = 0.9
    t = tt(d)
    o = lp(rng.standard_normal(len(t)), 900) * np.minimum(1, t / 0.01) * np.exp(-t / 0.09)
    o += 0.5 * bp(rng.standard_normal(len(t)), 1500, 5000) * np.exp(-t / 0.04)
    tw = tt(0.55)
    wh = np.sin(osc_phase(1100 * 2 ** (-1.2 * tw / 0.55))) * np.sin(np.pi * tw / 0.55) ** 0.8
    add_at(o, wh, 0.08, 0.35)
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.5, 0.15)


def synth_riser(d):
    """dramatic synth riser: detuned saws gliding up an octave+5th, opening filter, noise sweep, ends hot"""
    t = tt(d)
    u = t / d
    f = 98 * 2 ** (1.6 * u ** 1.4)
    s = sum(bl_saw(f * (1 + dt), 25, 8000) for dt in (-0.008, 0, 0.008))
    s = lp(s, 2500) * (0.2 + 0.8 * u) + 0.3 * s * u ** 3
    s += 0.6 * noise_sweep(d, 300, 7000, q=1.0, curve=1.5) * u ** 2
    s *= np.minimum(1, t / 0.1) * (0.15 + 0.85 * u ** 1.8)
    s *= adsr(len(t), 0.05, 0.03)
    return stereo_reverb(pan_st(peaknorm(s), 0), 0.9, 0.2)


def treadmill(d, seed=101):
    """treadmill motor whir + belt rumble + seam thump (2.5 Hz)"""
    t = tt(d)
    s = 0.5 * np.sin(osc_phase(np.full(len(t), 95.0))) + 0.3 * np.sin(osc_phase(np.full(len(t), 190.0)))
    s += 0.25 * np.sin(osc_phase(np.full(len(t), 780 * (1 + 0.003 * np.sin(2 * np.pi * 3 * t)))))
    s += 0.6 * lp(np.random.default_rng(seed).standard_normal(len(t)), 300)
    for k in range(int(d * 2.5)):
        add_at(s, 0.5 * thud(0.12, 160, 90, 0.03, 0.01, 0.4, 600, 1.4, mid=0.3), k / 2.5)
    s *= adsr(len(t), 0.15, 0.2)
    return pan_st(peaknorm(s), -0.1)


def calendar_flips(d, rate=12.0, seed=111):
    """rapid calendar pages tearing/fluttering: paper ticks + flutter"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.3), 2))
    k = 0
    while k / rate < d:
        t0 = k / rate + r.uniform(-0.01, 0.01)
        L = 0.06
        tick = bp(r.standard_normal(nsamp(L)), 2500, 9000) * np.exp(-tt(L) / 0.008)
        tick += 0.5 * bp(r.standard_normal(nsamp(L)), 800, 3000) * np.exp(-tt(L) / 0.02) * \
            (1 + np.sin(2 * np.pi * 70 * tt(L)))
        add_at(o, pan_st(tick, r.uniform(-0.6, 0.6)), max(0, t0), r.uniform(0.6, 1.0))
        k += 1
    return stereo_reverb(o, 0.35, 0.1)


def fire_roar(d, seed=121):
    """house fire roar: low roaring noise with slow surges + wood crackle pops"""
    r = np.random.default_rng(seed)
    t = tt(d)
    surge = 0.6 + 0.4 * uniform_filter1d(np.abs(r.standard_normal(len(t))), nsamp(0.2)) * 1.8
    s = lp(r.standard_normal(len(t)), 500, 4) * 3 * surge + 0.4 * bp(r.standard_normal(len(t)), 500, 2500) * surge
    s += 0.6 * crackle(d, 25, seed + 1, 1200, 9000)
    s *= np.minimum(1, t / 0.12) ** 0.5
    s = pad_to(s, len(t))
    s *= adsr(len(t), 0.002, 0.25)
    whf = np.zeros(len(t))                       # ignition WHOOMPH
    add_at(whf, thud(0.6, 100, 45, 0.18, 0.02, 1.0, 500, 2.0, mid=0.4), 0.0)
    add_at(whf, noise_sweep(0.4, 300, 2000, q=0.8) * np.sin(np.pi * tt(0.4) / 0.4), 0.0, 0.8)
    s = s / np.max(np.abs(s)) * 0.8 + whf / np.max(np.abs(whf))
    return stereo_reverb(pan_st(peaknorm(s), 0.0), 0.9, 0.2, 4000)


def blackout_down(d=1.8):
    """global blackout: relay CHUNK + very deep descending power-down + sub rumble"""
    o = pad_to(pan_st(power_down(d, 700, 35, hum=True).mean(1), 0), nsamp(d + 0.6))
    add_at(o, pan_st(f6_s12_thunk(), 0), 0.0, 0.8)
    t = tt(d)
    rum = lp(rng.standard_normal(len(t)), 90, 4) * (1 - t / d) * 4
    add_at(o, pan_st(rum, 0), 0.0, 0.7)
    return peaknorm(np.tanh(1.2 * o / np.max(np.abs(o))))


def cart_roll(d, seed=131):
    """steel cart rolling (wheel thumps on joints + rumble) + vibrating glass box rattle + 120 Hz hum"""
    r = np.random.default_rng(seed)
    t = tt(d)
    s = 0.5 * lp(r.standard_normal(len(t)), 220, 4) * 3
    for k in range(int(d * 5)):
        add_at(s, 0.35 * thud(0.1, 200, 110, 0.03, 0.01, 0.5, 900, 1.3, mid=0.4), k / 5 + r.uniform(0, 0.02))
    rat = np.zeros(len(t))
    tc = 0.0
    while tc < d:
        fb = r.uniform(2500, 4800)
        add_at(rat, modes([fb, fb * 1.37], [1, .5], [0.02, 0.015], 0.05), tc, r.uniform(0.2, 0.6))
        tc += r.uniform(0.02, 0.05)
    s += 0.5 * rat
    s += 0.35 * np.tanh(2 * bl_saw(np.full(len(t), 120.0), 20, 3000)) * (0.7 + 0.3 * np.sin(2 * np.pi * 11 * t))
    s *= adsr(len(t), 0.15, 0.2)
    return stereo_reverb(pan_st(peaknorm(s), np.linspace(-0.4, 0.2, len(t))), 0.6, 0.15)


def rumble_build(d):
    """heavy rumble building to the BOOM: sub + low noise swelling exponentially, buzz on top, ends abruptly"""
    t = tt(d)
    u = t / d
    s = lp(rng.standard_normal(len(t)), 120, 4) * 4 + 0.8 * np.sin(osc_phase(36 + 20 * u))
    s += 0.35 * np.tanh(3 * bl_saw(55 + 50 * u ** 2, 30, 4000)) * u ** 2
    s += 0.25 * crackle(d, 60 + 300 * 1, 141, 2500, 12000, lambda x: x ** 2)
    s *= (0.08 + 0.92 * u ** 2.2) * adsr(len(t), 0.2, 0.01)
    return pan_st(peaknorm(np.tanh(1.3 * s / np.max(np.abs(s)))), 0.0)


def cannon_boom():
    """DEAFENING cannon-thunder BOOM: huge sub drop, blast, lightning crack, rolling thunder tail"""
    o = np.zeros((nsamp(3.6), 2))
    d = 3.0
    t = tt(d)
    sub = np.sin(osc_phase(26 + 70 * np.exp(-t / 0.08))) * np.exp(-t / 0.9) * np.minimum(1, t / 0.002)
    add_at(o, pan_st(sub, 0), 0.0, 1.4)
    add_at(o, pan_st(deep_boom(3.0).mean(1), 0), 0.0, 1.0)
    add_at(o, lightning_crack(), 0.0, 0.8)
    add_at(o, thunder(3.0), 0.12, 0.7)
    return peaknorm(np.tanh(1.6 * o / np.max(np.abs(o))))


def beam_whoosh(d):
    """lightning beam blasting off Earth: rising zap buzz + whoosh, ends into the moon hit"""
    t = tt(d)
    u = t / d
    f = 80 * 2 ** (3.0 * u)
    s = np.tanh(2.5 * bl_saw(f, 30, 9000)) * flicker_env(d, 151, 0.5)
    s = bp(s, 100, 8000) * 0.6 + noise_sweep(d, 500, 8000, q=1.0, curve=0.8)
    s += 0.4 * crackle(d, 300, 152, 3000, 13000)
    s *= np.minimum(1, t / 0.02) * (0.6 + 0.4 * u)
    s *= adsr(len(t), 0.003, 0.05)
    return stereo_reverb(pan_st(peaknorm(s), np.linspace(-0.6, 0.6, len(t))), 1.2, 0.25)


def moon_hit():
    o = np.zeros((nsamp(2.0), 2))
    add_at(o, zap(0.6, 161, 140, sub=0.8), 0.0, 1.0)
    add_at(o, pan_st(deep_boom(1.6, 0.5).mean(1), 0.3), 0.0, 0.6)
    add_at(o, sparkle(1.0, 18, 5000, 11000, seed=162), 0.05, 0.5)
    return stereo_reverb(peaknorm(o), 2.0, 0.3, 5000)


def phone_pop(seed):
    """tiny phone explosion pop: crisp pop + mini blast + glass tinkle"""
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(0.6))
    add_at(o, click(0.005, 1500, 14000, 0.001), 0.0, 1.5)
    t = tt(0.1)
    f0 = r.uniform(450, 750)
    add_at(o, np.sin(osc_phase(f0 + 1400 * np.exp(-t / 0.008))) * np.exp(-t / 0.02), 0.0, 1.0)
    add_at(o, thud(0.25, 200, 90, 0.04, 0.01, 0.7, 1200, 1.8, mid=0.6), 0.0, 0.45)
    add_at(o, bp(r.standard_normal(nsamp(0.15)), 600, 5000) * np.exp(-tt(0.15) / 0.03), 0.003, 0.6)
    fb = r.uniform(4500, 7000)
    add_at(o, modes([fb, fb * 1.41], [1, .5], [0.05, 0.03], 0.15), 0.02, 0.25)
    return stereo_reverb(pan_st(peaknorm(o), r.uniform(-0.7, 0.7)), 0.5, 0.12)


def crowd_cheer(d, seed=171):
    """distant crowd cheering, noise-shaped (no voices, no music): formant-filtered noise swarm with random
    swells + a few whistles, low-passed and roomy"""
    r = np.random.default_rng(seed)
    n = nsamp(d)
    o = np.zeros((n, 2))
    for v in range(24):
        src = r.standard_normal(n)
        F = [(700, 1150, 2500), (500, 1800, 2600), (550, 900, 2400), (650, 1350, 2500)][v % 4]
        s = sum(a * bp(src, fc * 0.9, fc * 1.1) for fc, a in zip(F, (1.0, 0.5, 0.2)))
        am = uniform_filter1d(np.maximum(0, r.standard_normal(n // 480 + 1)), 6)
        am = np.repeat(am, 480)[:n]
        add_at(o, pan_st(s * am, r.uniform(-0.9, 0.9)), 0.0, r.uniform(0.4, 1.0))
    for k in range(3):                     # whistles
        tw = tt(0.5)
        fw = r.uniform(1800, 2400) * (1 + 0.25 * np.sin(np.pi * tw / 0.5))
        add_at(o, pan_st(np.sin(osc_phase(fw)) * np.sin(np.pi * tw / 0.5) ** 2, r.uniform(-.7, .7)),
               r.uniform(0.2, d - 0.6), 0.25)
    o = lp(o, 3000, 2)
    o *= (np.minimum(1, tt(d) / 0.5) ** 1.5)[:, None]
    return stereo_reverb(peaknorm(o), 1.6, 0.45, 3000, 0.03)


def tap_tink():
    o = modes([2600, 3900, 6100], [1, .5, .25], [0.05, 0.03, 0.02], 0.2)
    o[:nsamp(0.002)] += click(0.002, 2000, 12000, 0.0004)
    return reverb(peaknorm(o), 0.4, 0.15)


def short_scratch(d=0.26):
    """record scratch squeezed into the pause before "Wait" (film 6 record_scratch, faster hand motion)"""
    src_d = 2.0
    ts = tt(src_d)
    src = np.zeros(len(ts))
    for m_ in (50, 57, 62, 65, 69):
        src += bl_saw(np.full(len(ts), mtof(m_)), 20, 6000)
    src += 0.6 * rng.standard_normal(len(ts))
    src = lp(src, 5000)
    t = tt(d)
    rate = 3.2 * np.sin(2 * np.pi * t / (d / 2)) + 0.6
    pos = np.clip(0.8 * SR + np.cumsum(rate), 0, len(src) - 2)
    i0 = pos.astype(int)
    fr = pos - i0
    o = src[i0] * (1 - fr) + src[i0 + 1] * fr
    o *= np.abs(rate) / 3 + 0.1
    o = bp(o, 300, 6000) * adsr(len(t), 0.003, 0.03)
    o += 0.15 * grains(d, 60, 2000, 8000, seed=161)[:len(t)]
    return pan_st(peaknorm(o), 0.0)


# sound key -> description (for the SHOTLIST)
SOURCE = {
    'crackle0': 'static crackle (new)', 'zap1': 'electric ZAP (new: FM buzz arc + crackle + sub)',
    'buzz1': 'cartoon electrocution buzz, 14 Hz flicker (new)', 'whoosh2': 'snap-zoom whoosh (new)',
    'clang2': 'metal pole CLANG + palm smack (new, film 6 modes/thud)', 'crack3': 'lightning crack + thunder (film 6 thunder + new zap)',
    'transformer3': 'transformer explosion (new)', 'powerdown3': 'power-down whine (new)', 'grab3': 'grab thump (new)',
    'stiff3': 'stiff-body zap (new)', 'launch3': 'launch whoosh (new)', 'bush3': 'bowling-pin + foliage crash (new)',
    'siren4': 'police siren wail (new)', 'screech4': 'tyre screech + van stop (new)', 'door': 'door slam (film 8 door_slam)',
    'sizzle4': 'zap + fry sizzle (new)', 'alarm4': 'dying car alarm (new)', 'sting4': 'tiny falling brass sting (new)',
    'scratch5': 'record scratch (film 6 record_scratch, shortened)', 'shuffle5': 'fuzzy sock shuffle (new)', 'spark5': 'small zap (new)',
    'boom5': 'deep BOOM (new)', 'choir5': 'choir chord stab (new, from film 6 choir_pad)', 'hum5': 'electric hum swell (new)',
    'ding5': 'ding (film 6 s15_ding)', 'poof6': 'sad poof + slide whistle (new)', 'riser6': 'synth riser (new)',
    'tread7': 'treadmill whir (new)', 'shuffle7': 'shuffle loop (new)', 'crackle7': 'electric crackle bed (new)',
    'flips7': 'calendar page flips (new)', 'fire7': 'fire roar + whoomph (new)', 'blackout8': 'blackout power-down (new)',
    'cart8': 'cart roll + glass rattle hum (new)', 'rumble8': 'rumble build (new)', 'tink8': 'pinky tap tink (new)',
    'boom8': 'cannon-thunder BOOM (new)', 'beam8': 'beam whoosh/zap (new)', 'moon8': 'moon hit zap (new)',
    'hum9': 'electric hum (new)', 'crowd9': 'distant crowd cheer, noise-shaped (new)', 'zapfin9': 'small zap (new)',
}
for _k in range(1, 13):
    SOURCE[f'pop{_k}'] = 'phone pop (new, after film 8 crisp_pop)'
