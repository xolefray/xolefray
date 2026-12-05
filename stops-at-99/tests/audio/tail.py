

# =====================================================================================================
# 6c. NEW SOUNDS for this film (only where nothing above fitted), same layered style: transient + body + tail
# =====================================================================================================
def cake_jiggle(d=1.4, seed=401):
    """NEW jelly wobble: low sine 'wub' with a decaying 6.5 Hz wobble + squishy low-passed noise + tiny tray
    rattle ticks on the wobble peaks; starts on its first sample (4 ms ramp)"""
    t = tt(d)
    wob = np.sin(2 * np.pi * 6.5 * t)
    f = 150 * (1 + 0.18 * wob * np.exp(-t / 0.6))
    s = np.sin(osc_phase(f)) * (0.55 + 0.45 * np.abs(wob)) * np.exp(-t / (0.45 * d))
    sq = lp(rng.standard_normal(len(t)), 600) * (0.5 + 0.5 * wob) * np.exp(-t / (0.3 * d))
    o = s + 0.5 * sq
    r = np.random.default_rng(seed)
    for k in range(int(d * 4)):
        tk = (k + 0.25) / 6.5
        m = modes([2900 * r.uniform(.95, 1.05), 4400, 6100], [1, .5, .3], [0.03, 0.02, 0.015], 0.12)
        add_at(o, m, tk, 0.08 * np.exp(-tk / (0.35 * d)))
    o *= np.minimum(1, t / 0.004)
    return reverb(peaknorm(o), 0.4, 0.12)


def bird_flutter(pre=0.42):
    """NEW little bird: soft wing-flap puffs (~17 Hz) for `pre` s, a tiny landing tap, then three tweets"""
    o = np.zeros((nsamp(pre + 0.9), 2))
    r = np.random.default_rng(411)
    nf = int(pre * 17)
    for k in range(nf):
        L = nsamp(0.04)
        fl = bp(r.standard_normal(L), 500, 3000) * np.hanning(L)
        add_at(o, pan_st(fl, 0.5 - 0.5 * k / nf), k / 17, 0.6 * (0.5 + 0.5 * k / nf))
    add_at(o, pan_st(modes([2300, 3900], [1, .4], [0.02, 0.01], 0.06), 0), pre, 0.5)
    for t0, fa, fb in [(pre + 0.08, 3200, 4800), (pre + 0.24, 3600, 5200), (pre + 0.37, 3400, 4600)]:
        d = 0.07
        tq = tt(d)
        tw = np.sin(osc_phase(fa + (fb - fa) * np.sin(np.pi * tq / d))) * np.sin(np.pi * tq / d) ** 1.5
        add_at(o, pan_st(tw, 0.1), t0, 0.8)
    return stereo_reverb(o, 0.5, 0.15)


def cake_splat():
    """NEW big wet SPLAT: heavy soft thud + slap transient + resonant squelch sweeping down + gloppy secondary
    bloops + frosting droplet grains"""
    o = np.zeros((nsamp(1.6), 2))
    add_at(o, pan_st(thud(0.6, 120, 45, 0.16, 0.02, 1.0, 500, 2.2, mid=0.6), 0), 0.0, 1.0)
    sq = noise_sweep(0.35, 1400, 250, q=3.0, curve=0.6) * np.exp(-tt(0.35) / 0.12)
    sq += 0.6 * bp(rng.standard_normal(nsamp(0.35)), 200, 900) * np.exp(-tt(0.35) / 0.08)
    add_at(o, pan_st(sq, 0), 0.005, 1.1)
    add_at(o, pan_st(bp(rng.standard_normal(nsamp(0.03)), 800, 6000) * np.exp(-tt(0.03) / 0.006), 0), 0, 0.8)
    r = np.random.default_rng(421)
    for k in range(9):
        tk = 0.08 + r.uniform(0, 0.7)
        dq = r.uniform(0.04, 0.09)
        tq = tt(dq)
        pl = np.sin(osc_phase(r.uniform(180, 420) * (1 + 1.2 * tq / dq))) * np.sin(np.pi * tq / dq)
        add_at(o, pan_st(pl, r.uniform(-0.7, 0.7)), tk, r.uniform(0.15, 0.45) * (1 - tk))
    dr = grains(0.8, 120, 600, 4000, (0.004, 0.015), lambda u: np.exp(-3 * u), 422)
    add_at(o, pan_st(dr, 0.2), 0.05, 0.25)
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 0.6, 0.18)


def vending_rattle(d=1.4, seed=431):
    """NEW vending machine shaken: cabinet thumps + sheet-metal rattle modes + glass-front tinkle + snacks
    shuffling, ~11 shakes/s"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.5), 2))
    t, k = 0.0, 0
    while t < d:
        if k % 2 == 0:
            add_at(o, pan_st(thud(0.18, 150, 80, 0.04, 0.01, 0.6, 700, 1.4), -0.1), t, 0.7)
        b = r.uniform(380, 520)
        m = modes([b, b * 2.13, b * 3.41, b * 5.02], [1, .7, .5, .3], [0.05, 0.04, 0.03, 0.02], 0.15, 0.02)
        add_at(o, pan_st(m, r.uniform(-.4, .4)), t + r.uniform(0, 0.01), 0.6)
        g = r.uniform(2400, 3600)
        gl = modes([g, g * 1.61, g * 2.37], [1, .6, .4], [0.04, 0.03, 0.02], 0.1, 0.02)
        add_at(o, pan_st(gl, r.uniform(-.6, .6)), t + 0.012, 0.35)
        add_at(o, pan_st(grains(0.06, 600, 1500, 6000, seed=seed + k), 0.2), t, 0.25)
        t += 1 / 11.0 * r.uniform(0.85, 1.15)
        k += 1
    o *= (0.6 + 0.4 * np.sin(np.pi * np.clip(np.arange(len(o)) / SR / d, 0, 1)))[:, None]
    return stereo_reverb(o / np.max(np.abs(o)), 0.5, 0.15)


def glitch_bzzt(d=0.75, seed=441):
    """NEW electrical glitch: distorted 110 Hz buzz under a random stutter gate + crackle + a zap on the front"""
    r = np.random.default_rng(seed)
    t = tt(d)
    f = 110 * (1 + 0.02 * np.sin(2 * np.pi * 7 * t))
    buzz = np.tanh(3 * (bl_saw(f, 40, 8000) + 0.5 * bl_square(2 * f, 20, 8000)))
    g = np.zeros(len(t))
    i = 0
    while i < len(t):
        L = nsamp(r.uniform(0.015, 0.06))
        g[i:i + L] = r.choice([0.0, 0.4, 1.0], p=[0.3, 0.2, 0.5])
        i += L
    g[:nsamp(0.06)] = 1.0
    g = uniform_filter1d(g, nsamp(0.003))
    s = bp(buzz, 150, 5000) * g
    s += 0.5 * grains(d, 300, 2000, 9000, (0.001, 0.004), seed=seed)[:len(t)]
    z = np.sin(osc_phase(2000 * np.exp(-tt(0.05) / 0.01) + 300)) * np.exp(-tt(0.05) / 0.02)
    s[:len(z)] += 0.8 * z
    s *= adsr(len(t), 0.002, 0.08)
    return stereo_reverb(pan_st(peaknorm(s), 0), 0.5, 0.15)


def strain_snap():
    """NEW bar straining toward 100 and snapping back: rising whine, then a downward blip + glitch click"""
    t = tt(0.45)
    f = 500 * 2 ** (1.2 * (t / 0.45) ** 2)
    w = np.sin(osc_phase(f * (1 + 0.01 * np.sin(2 * np.pi * 30 * t)))) * np.minimum(1, t / 0.3)
    o = np.zeros(nsamp(1.0))
    add_at(o, 0.6 * w, 0)
    tq = tt(0.15)
    add_at(o, np.sin(osc_phase(1500 * np.exp(-tq / 0.03) + 200)) * np.exp(-tq / 0.05), 0.45)
    add_at(o, click(0.005, 1000, 10000, 0.001), 0.45, 1.0)
    add_at(o, 0.5 * glitch_bzzt(0.25, 442).mean(1), 0.45)
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.5, 0.15)


def brick_bounce():
    """NEW toy brick fumbled: four small plastic ticks, bouncing lower and faster"""
    o = np.zeros((nsamp(1.0), 2))
    r = np.random.default_rng(451)
    for k, t0 in enumerate([0.0, 0.22, 0.38, 0.49]):
        b = r.uniform(2600, 3400)
        m = modes([b, b * 1.52, b * 2.4], [1, .5, .3], [0.02, 0.015, 0.01], 0.08)
        m[:nsamp(0.002)] += 0.5 * click(0.002, 2000, 12000, 0.0004)
        add_at(o, pan_st(m, -0.3 + 0.2 * k), t0, 0.9 * 0.75 ** k)
    return stereo_reverb(o, 0.3, 0.1)


def brick_drain():
    """NEW plastic brick clink-clink on the grate, then a hollow 'plop' far down the drain"""
    o = np.zeros((nsamp(1.5), 2))
    for k, (t0, b) in enumerate([(0.0, 3100), (0.09, 3500)]):
        m = modes([b, b * 1.47, b * 2.31, b * 3.2], [1, .6, .4, .2], [0.025, 0.02, 0.015, 0.01], 0.12, 0.02)
        m[:nsamp(0.002)] += 0.7 * click(0.002, 2000, 12000, 0.0004)
        add_at(o, pan_st(m, 0.1 - 0.2 * k), t0, 1.0 - 0.25 * k)
    tq = tt(0.12)
    pl = np.sin(osc_phase(300 + 900 * (tq / 0.12) ** 0.5)) * np.sin(np.pi * tq / 0.12) ** 0.8
    plo = np.zeros(nsamp(0.8))
    add_at(plo, pl, 0)
    plo += 0.4 * bp(rng.standard_normal(len(plo)), 300, 2000) * np.exp(-tt(0.8) / 0.03)
    plo = reverb(plo, 0.9, 0.45, 3000, 0.02)
    add_at(o, pan_st(plo, 0), 0.42, 0.8)
    return stereo_reverb(o, 0.3, 0.1)


def metal_groan(d=1.8):
    """NEW heavy metal groan: low bowed-steel partials with stick-slip roughness + film 6 creak + weight thud"""
    t = tt(d)
    f = 62 * (1 + 0.08 * np.sin(2 * np.pi * 0.9 * t) - 0.06 * t / d)
    ph = osc_phase(f)
    body = sum(a * np.sin(h * ph + 0.3 * h) for h, a in
               [(1, 1.0), (2, 0.6), (3, 0.5), (4.2, 0.35), (5.9, 0.25), (7.3, 0.15)])
    rough = np.clip(1 + 4 * lp(rng.standard_normal(len(t)), 40), 0.2, 2.0)
    s = lp(body * rough, 2500) * np.sin(np.pi * t / d) ** 0.6
    o = peaknorm(s) + 0.6 * peaknorm(creak(d)[:len(t)])
    o += 0.3 * thud(d, 70, 45, 0.3, 0.05, 0.3, 200, 1.4)
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.9, 0.25, 3000)


def claw_whirr(d):
    """NEW claw-machine gantry motor: buzzy 95 Hz motor + 23 Hz gear flutter + gear-tooth grains"""
    t = tt(d)
    f = 95 * (1 + 0.03 * np.sin(2 * np.pi * 3 * t))
    m = bl_square(f, 30, 5000) * 0.4 + bl_saw(2 * f, 20, 5000) * 0.3
    m = bp(m, 120, 2500) * (1 + 0.3 * np.sin(2 * np.pi * 23 * t))
    o = m + 0.5 * grains(d, 90, 1500, 5000, (0.002, 0.005), seed=471)[:len(t)]
    o *= adsr(len(t), 0.06, 0.05)
    return stereo_reverb(pan_st(peaknorm(o), 0.1), 0.4, 0.1)


def sad_drop_blip():
    """NEW claw lets go: release click + descending square 'bwoop' + film 6 flop (plush lands on the heap)"""
    o = np.zeros(nsamp(1.1))
    add_at(o, click(0.004, 1500, 8000, 0.001), 0, 0.8)
    tq = tt(0.35)
    f = 700 * (220 / 700) ** (tq / 0.35)
    add_at(o, lp(bl_square(f, 6, 4000) * 0.5 * adsr(len(tq), 0.005, 0.08), 2500), 0.02, 1.0)
    add_at(o, f6_s12_flop(), 0.33, 0.7)
    return stereo_reverb(pan_st(peaknorm(o), 0.05), 0.5, 0.15)


def glass_crash(big=False, seed=481):
    """NEW glass CRASH: thump + bright crack + many short inharmonic high shard rings (dense, then sparse falling
    pieces) + tinkle shower grains. big=True: 2x the shards, longer, bigger room"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(3.0 if big else 1.8), 2))
    add_at(o, pan_st(thud(0.4, 140, 60, 0.08, 0.01, 0.5, 900, 1.6), 0), 0, 1.2 if big else 0.8)
    add_at(o, pan_st(hp(rng.standard_normal(nsamp(0.12)), 1500) * np.exp(-tt(0.12) / 0.02), 0), 0, 1.4)
    n, span = (140, 2.2) if big else (70, 1.2)
    for k in range(n):
        tk = span * r.uniform() ** 2.2
        b = r.uniform(2200, 7500)
        m = modes([b, b * 1.37, b * 1.93, b * 2.71], [1, .7, .5, .3], [r.uniform(.03, .12)] * 4, 0.3)
        add_at(o, pan_st(m, r.uniform(-.9, .9)), tk, r.uniform(0.15, 0.6) * (1 - 0.6 * tk / span))
    sh = grains(span, 500, 3000, 11000, (0.001, 0.005), lambda u: np.exp(-2.5 * u), seed + 1)
    add_at(o, pan_st(sh, 0), 0.01, 0.6)
    o = np.tanh(1.2 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 1.6 if big else 0.9, 0.3 if big else 0.2, 7000)


def plush_thumps():
    """three teddies shoved out onto the pavement: film 6 s12_flop x3"""
    o = np.zeros(nsamp(1.4))
    for k, t0 in enumerate([0.0, 0.21, 0.37]):
        add_at(o, f6_s12_flop(), t0, 1 - 0.2 * k)
    return pan_st(peaknorm(o), -0.1)


def whistle_tune(bpm=118.0):
    """NEW cheerful whistling, 2 bars in F major pentatonic at the town theme's tempo: sine with glides, 5.5 Hz
    vibrato, a little 2nd harmonic and breath noise"""
    B = 60 / bpm
    mel = [(0, 79, .5), (.5, 81, .5), (1, 84, 1), (2, 81, .5), (2.5, 79, .5), (3, 77, 1),
           (4, 79, .5), (4.5, 81, .5), (5, 84, .5), (5.5, 86, .5), (6, 84, 1.5)]
    d = 7.5 * B + 0.4
    t = tt(d)
    n = len(t)
    f = np.zeros(n)
    a = np.zeros(n)
    for b0, m, du in mel:
        i0, i1 = nsamp(b0 * B), min(n, nsamp((b0 + du) * B))
        f[i0:] = mtof(m)
        a[i0:i1] = np.maximum(a[i0:i1], adsr(i1 - i0, 0.025, 0.05))
    f = uniform_filter1d(f, nsamp(0.025))
    f *= 1 + 0.012 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.3, 0, 1)
    s = np.sin(osc_phase(f)) + 0.04 * np.sin(2 * osc_phase(f))
    br = bp(rng.standard_normal(n), 900, 3000) * 0.05 + 0.08 * hp(rng.standard_normal(n), 5000)
    o = (s + br) * uniform_filter1d(a, nsamp(0.01))
    return stereo_reverb(pan_st(peaknorm(o), -0.15), 0.6, 0.2)


def slowmo_whoosh(d=1.3):
    """NEW epic slow-motion whoosh: slow low noise sweep + pitched 'vwoooom' hum + airy top, panned across"""
    t = tt(d)
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.4
    w = noise_sweep(d, 180, 900, q=1.0, curve=0.7) * env
    hum = np.sin(osc_phase(70 * (1 + 0.5 * np.sin(np.pi * t / d)))) * env * 0.5
    o = peaknorm(w) + hum
    o += 0.3 * noise_sweep(d, 1200, 3000, q=2, curve=1.0) * env ** 2
    return stereo_reverb(pan_st(peaknorm(o), np.linspace(-0.5, 0.5, len(t))), 1.4, 0.35, 4000)


def rim_hit():
    """NEW ball slammed onto a small rim: rim ring modes + rubber ball 'bomp' + click"""
    o = 0.6 * modes([620, 1490, 2580, 3720], [1, .6, .4, .2], [0.18, 0.12, 0.08, 0.05], 1.0, 0.01)
    o += 0.9 * thud(1.0, 170, 90, 0.07, 0.01, 0.5, 900, 1.6)
    o[:nsamp(0.004)] += 0.6 * click(0.004, 1000, 8000, 0.001)
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.6, 0.18)


def rim_rattle(d, r0=3.0, r1=12.0, seed=491):
    """NEW ball circling a plastic rim: rim knocks at a rate gliding r0 -> r1 per s (accelerating wobble, or
    slowing when r1 < r0) + rolling noise pulsing at the same rate, pan circling"""
    r = np.random.default_rng(seed)
    t = tt(d)
    n = len(t)
    rate = r0 + (r1 - r0) * (t / d) ** 1.5
    ph = np.cumsum(rate) / SR
    o = np.zeros(n + nsamp(0.3))
    for i in np.where(np.diff(np.floor(ph)) > 0)[0]:
        b = r.uniform(560, 680)
        m = modes([b, b * 2.4, b * 4.1], [1, .5, .25], [0.05, 0.03, 0.02], 0.12)
        m += 0.6 * thud(0.12, 200, 120, 0.03, 0.005, 0.3, 900, 1.2)
        add_at(o, m, i / SR, r.uniform(0.6, 1.0))
    o[:n] += 0.35 * bp(rng.standard_normal(n), 300, 1800) * (0.5 + 0.5 * np.sin(2 * np.pi * ph))
    o *= adsr(len(o), 0.02, 0.1)
    pn = np.sin(2 * np.pi * pad_to(ph, len(o))) * 0.4
    return stereo_reverb(pan_st(peaknorm(o), pn), 0.4, 0.12)


def sad_boing():
    """NEW sad cartoon BOING: spring sine falling 330 -> 150 Hz with a decaying 13 Hz wobble + rim tick + the ball
    landing on the grass"""
    d = 0.9
    t = tt(d)
    f = 330 * (150 / 330) ** (t / d) * (1 + 0.22 * np.sin(2 * np.pi * 13 * t) * np.exp(-t / 0.35))
    s = (np.sin(osc_phase(f)) + 0.3 * np.sin(2 * osc_phase(f))) * np.exp(-t / 0.35) * np.minimum(1, t / 0.004)
    o = np.zeros(nsamp(1.2))
    add_at(o, s, 0)
    add_at(o, modes([620, 1490], [1, .5], [0.08, 0.05], 0.2), 0, 0.5)
    add_at(o, thud(0.25, 150, 90, 0.05, 0.01, 0.4, 800, 1.3), 0.45, 0.35)
    return stereo_reverb(pan_st(peaknorm(o), 0.1), 0.5, 0.15)


def ball_dribble(n=5):
    """NEW basketball dribbling away on grass: decaying, quickening bounces + a short roll"""
    o = np.zeros(nsamp(2.0))
    t, gap = 0.0, 0.34
    for k in range(n):
        add_at(o, thud(0.25, 190, 110, 0.05, 0.008, 0.5, 1000, 1.3, mid=0.5), t, 0.85 ** k)
        t += gap
        gap *= 0.72
    add_at(o, lp(rng.standard_normal(nsamp(0.6)), 500) * np.linspace(1, 0, nsamp(0.6)) * 0.1, t)
    return reverb(peaknorm(o), 0.4, 0.12)


def plank_thud():
    """heavy cartoon THUD of Milo landing face-down: film 6 lawn_thud + film 6 s12_flop dust puff"""
    o = pad_to(lawn_thud(), nsamp(1.6))
    add_at(o, pan_st(f6_s12_flop(), 0), 0.02, 0.4)
    return o


def dunk_slam():
    """NEW bass dunk SLAM: deep sub thud + rim_hit + net swish + film 6 echo_tail boom"""
    o = np.zeros((nsamp(2.2), 2))
    add_at(o, pan_st(thud(1.2, 95, 30, 0.4, 0.03, 0.9, 300, 2.6, mid=0.8), 0), 0, 1.3)
    add_at(o, rim_hit(), 0.0, 0.7)
    sw = noise_sweep(0.35, 3000, 900, q=1.2) * np.sin(np.pi * tt(0.35) / 0.35)
    add_at(o, pan_st(sw, 0.2), 0.03, 0.5)
    add_at(o, echo_tail(), 0.0, 0.6)
    o = np.tanh(1.4 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 0.8, 0.2, 3500)


def plastic_crunch(seed=501):
    """NEW plastic backboard CRUNCH: hard snap + dull plastic body modes (lower/shorter than glass) + thump +
    40 plastic shards clattering + crunch grains"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(1.8), 2))
    add_at(o, pan_st(hp(rng.standard_normal(nsamp(0.05)), 600) * np.exp(-tt(0.05) / 0.008), 0), 0, 1.5)
    add_at(o, pan_st(modes([410, 970, 1630, 2350], [1, .7, .5, .3], [0.06, 0.04, 0.03, 0.02], 0.4, 0.02), 0),
           0, 0.9)
    add_at(o, pan_st(thud(0.5, 130, 60, 0.1, 0.01, 0.6, 700, 1.8), 0), 0, 0.9)
    for k in range(40):
        tk = 0.03 + 1.1 * r.uniform() ** 1.8
        b = r.uniform(1200, 4200)
        m = modes([b, b * 1.6, b * 2.5], [1, .5, .3], [0.02, 0.015, 0.01], 0.08)
        add_at(o, pan_st(m, r.uniform(-.9, .9)), tk, r.uniform(0.2, 0.7) * (1 - 0.5 * tk))
    add_at(o, pan_st(grains(0.4, 900, 800, 6000, (0.002, 0.008), lambda u: np.exp(-4 * u), seed + 1, body=0.5),
                     0), 0.005, 0.8)
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 0.7, 0.2)


def achievement_ding():
    """NEW achievement DING: two bright bell notes A6 -> D7 (with a soft octave below) + long sparkle tail"""
    o = np.zeros((nsamp(2.4), 2))
    for f, t0, pn in [(1760, 0.0, -0.15), (2349, 0.11, 0.15)]:
        b = bell(f, 1.8, 0.7, ratios=(1, 2.0, 3.0, 4.2), amps=(1, .35, .15, .08))
        b += 0.4 * bell(f / 2, 1.8, 0.5, ratios=(1, 2.0), amps=(1, .2))
        add_at(o, pan_st(b, pn), t0, 1.0)
    o += 0.7 * pad_to(sparkle(1.3, 24, 5000, 11000, decay=0.8, seed=511), len(o))
    return stereo_reverb(o, 1.8, 0.35, 8000, 0.02)


def huge_shatter():
    """huge glass shatter: glass_crash(big) + film 6 echo_tail boom + film 6 sparkle glitter rain"""
    o = pad_to(glass_crash(True, 485), nsamp(4.0))
    add_at(o, echo_tail(), 0.0, 0.7)
    add_at(o, sparkle(2.0, 30, 5000, 11000, decay=1.2, seed=486), 0.2, 0.5)
    return o


def vend_booms(small_glass):
    """NEW vending BOOM x3 (staggered 0 / 0.2 / 0.42 s): sub thud + blast noise + film 6 clank + glass front"""
    o = np.zeros((nsamp(2.4), 2))
    for k, (t0, pn) in enumerate([(0.0, -0.3), (0.2, 0.35), (0.42, 0.0)]):
        b = np.zeros((nsamp(1.6), 2))
        add_at(b, pan_st(thud(1.0, 85 + 8 * k, 32, 0.3, 0.03, 1.0, 400, 2.6, mid=0.7), 0), 0, 1.2)
        add_at(b, pan_st(bp(rng.standard_normal(nsamp(0.4)), 200, 5000) * np.exp(-tt(0.4) / 0.06), 0), 0, 0.9)
        add_at(b, pan_st(clank(260 + 30 * k, 520 + k), 0.2), 0.0, 0.4)
        add_at(b, small_glass[:nsamp(1.2)], 0.01, 0.35)
        b = np.tanh(1.3 * b / np.max(np.abs(b)))
        add_at(o, b * np.array([1 - 0.4 * max(0, pn), 1 + 0.4 * min(0, pn)]), t0, 1.0 - 0.15 * k)
    return stereo_reverb(o, 1.0, 0.25, 4000)


def chip_avalanche(d=3.0, seed=521):
    """NEW chip-bag crinkle avalanche: dense foil crinkle grains (per channel) + bag rustle/thump grains + low
    rumble, swelling in fast and rolling on"""
    env = lambda u: min(1.0, u * 5) * (1 - 0.55 * u)          # noqa
    ch = []
    for c in range(2):
        cr = grains(d, 1400, 2000, 9000, (0.001, 0.006), env, seed + 2 * c)
        cr2 = grains(d, 500, 700, 3000, (0.004, 0.02), env, seed + 2 * c + 1, body=0.4)
        L = min(len(cr), len(cr2))
        ch.append(cr[:L] + 0.8 * cr2[:L])
    L = min(len(ch[0]), len(ch[1]))
    o = np.stack([ch[0][:L], ch[1][:L]], 1)
    u = np.arange(L) / max(1, L)
    rum = lp(rng.standard_normal(L), 200) * np.minimum(1, u * 5) * (1 - 0.55 * u) * 2.5
    o += rum[:, None]
    o *= adsr(L, 0.01, 0.3)[:, None]
    return stereo_reverb(o / np.max(np.abs(o)), 0.8, 0.2)


def hurricane_achoo(pre=0.32):
    """NEW hurricane 'ah-CHOO': formant 'ah' rising (pre s) -> 'ch' noise burst -> formant 'oo' falling, then a
    big wind blast (noise sweep + rumble + film 6 wind gust). The CHOO lands at `pre`."""
    o = np.zeros((nsamp(pre + 2.6), 2))
    n1 = nsamp(0.30)
    t = tt(0.30)
    src = bl_saw(170 + 110 * (t / 0.30) ** 1.5, 40, 7000)
    ah = sum(a * bp(src, fc * 0.88, fc * 1.12) for fc, a in [(800, 1), (1200, .6), (2500, .25)])
    ah += 0.3 * bp(rng.standard_normal(n1), 600, 3000) * np.max(np.abs(ah))
    ah *= adsr(n1, 0.08, 0.04) * np.linspace(0.5, 1, n1)
    add_at(o, pan_st(peaknorm(ah) * 0.6, 0), pre - 0.31, 1)
    chh = bp(rng.standard_normal(nsamp(0.08)), 2000, 7000) * adsr(nsamp(0.08), 0.003, 0.03)
    add_at(o, pan_st(peaknorm(chh), 0), pre - 0.04, 0.9)
    t2 = tt(0.28)
    src2 = bl_saw(320 * (200 / 320) ** (t2 / 0.28), 40, 7000)
    oo = sum(a * bp(src2, fc * 0.88, fc * 1.12) for fc, a in [(350, 1), (800, .5), (2300, .2)])
    add_at(o, pan_st(peaknorm(oo) * adsr(len(t2), 0.01, 0.1), 0), pre, 1.0)
    d = 2.0
    tw = tt(d)
    wnd = noise_sweep(d, 500, 1500, q=1.2, curve=0.5) * np.minimum(1, tw / 0.05) * np.exp(-tw / 0.7)
    wnd = peaknorm(wnd) + 0.6 * peaknorm(lp(rng.standard_normal(len(tw)), 180)) * np.exp(-tw / 0.5)
    add_at(o, pan_st(peaknorm(wnd), np.linspace(0, 0.7, len(tw))), pre, 1.1)
    add_at(o, f6_s09_wind(2.0), pre + 0.2, 0.5)
    return stereo_reverb(np.tanh(1.2 * o / np.max(np.abs(o))), 1.0, 0.25)


def rack_clang():
    """metal rack CLANG: film 6 shovel_clang + a low film 6 clank + weight thud"""
    o = pad_to(shovel_clang(), nsamp(2.4))
    add_at(o, pan_st(clank(150, 541), 0), 0.0, 0.6)
    add_at(o, pan_st(thud(0.8, 110, 40, 0.2, 0.02, 0.8, 400, 2.2), 0), 0.0, 0.6)
    return o


def arms_roll(d, seed=531):
    """NEW two blocky arms tumbling down a concrete driveway: alternating hollow plastic knocks per arm (slowing),
    plus a faint scrape"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.4), 2))
    for arm, pn in ((0, -0.35), (1, 0.35)):
        t, rate = 0.16 * arm, 7.0
        while t < d:
            b = r.uniform(700, 950)
            m = modes([b, b * 1.7, b * 2.6], [1, .5, .3], [0.04, .03, .02], 0.12)
            m += 0.6 * thud(0.12, 240, 150, 0.03, 0.006, 0.3, 1200, 1.2)
            add_at(o, pan_st(m, pn), t, r.uniform(0.5, 1.0) * (1 - 0.5 * t / d))
            t += r.uniform(0.85, 1.15) / rate
            rate *= 0.97
    o += pan_st(0.1 * bp(rng.standard_normal(len(o)), 800, 3000) * np.linspace(1, 0.3, len(o)), 0)
    return stereo_reverb(o, 0.4, 0.12)


def pitch_up(s, num=10, den=9):
    """resample a finished sound up ~11 % (pop2)"""
    return resample_poly(s, den, num, axis=0)


# sound key -> source (for the SHOTLIST and the report)
SOURCE = {
    'jiggle': 'new (jelly wobble)', 'jiggle_s': 'new (jelly wobble, short)', 'bird': 'new (flutter + tweets)',
    'whoosh_s': 'film 6: s13_snatch', 'splat': 'new (thud + squelch + bloops + droplets)',
    'buzz': 'film 7: phone_bzzt', 'rattle': 'new (cabinet thumps + metal + glass + snacks)',
    'glitch': 'new (stutter buzz + crackle + zap)', 'strain': 'new (rising whine + snap + glitch)',
    'bounce': 'new (plastic ticks)', 'drain': 'new (plastic clink-clink + drain plop)',
    'groan': 'new (bowed steel partials) + film 6 creak + thud', 'creak_d2': 'film 6: creak',
    'whirr': 'new (motor + gears)', 'blip': 'new (release click + bwoop) + film 6 s12_flop',
    'crash': 'new (glass_crash)', 'plush': 'film 6: s12_flop x3', 'whistle': 'new (whistled tune)',
    'slowmo': 'new (slow-mo whoosh)', 'rimhit': 'new (rim modes + ball bomp)',
    'rattle_rim': 'new (rim_rattle accelerating)', 'rattle_slow': 'new (rim_rattle slowing)',
    'boing': 'new (sad spring boing)', 'dribble': 'new (ball bounces)', 'thud': 'film 6: lawn_thud + s12_flop',
    'plod': 'film 6: s14_plod', 'chomp': 'film 6: chomp', 'slam': 'new (sub thud + rim_hit + swish) + film 6 echo_tail',
    'crunch': 'new (plastic_crunch)', 'sparkle': 'film 6: s05_sparkle', 'ding': 'new (two-note bells + sparkle)',
    'shatter': 'new glass_crash(big) + film 6 echo_tail + sparkle', 'whoosh_big': 'film 6: s01_whoosh',
    'boom': 'new (3 staggered booms: thud + blast + film 6 clank + glass)', 'chips': 'new (crinkle grains)',
    'achoo': 'new (formant ah-CHOO + wind blast) + film 6 s09_wind', 'clang': 'film 6: shovel_clang + clank + thud',
    'pop': 'film 7: crisp_pop', 'pop2': 'film 7: crisp_pop (+11 % pitch)', 'roll': 'new (tumbling plastic knocks)',
}


def prepare(T):
    fs, fe, st = T['fs'], T['fe'], T['starts']
    D = T['drops']
    ev = {
        's01_bird': fs[ws('everything', 0)], 's01_inch': fs[ws('inch', 0)], 's01_splat': D[0]['end'],
        's02_minds': fs[ws('minds', 1)], 's02_buzz': fs[ws('freeze', 1)], 's02_rattle': fs[ws('vending', 1)],
        's02_corner': fs[ws('corner', 1)], 's02_2021': fs[ws('twentytwentyone', 1)],
        's03_glitch': fs[ws('finish', 2)], 's03_hundred': fs[ws('hundred', 2)], 's03_breaks': fs[ws('breaks', 2)],
        's04_clink': fs[ws('drain', 3)], 's04_groan': fs[ws('benchpressing', 3)], 's04_days': fs[ws('four', 3)],
        's05_drop': fs[ws('drop', 4)], 's05_kick': fs[ws('kicked', 4)], 's05_crash': fs[ws('kicked', 4)] + 0.06,
        's05_whistle': fs[ws('walked', 4)],
        's06_three': fs[ws('threefoot', 5)], 's06_whoosh': fs[ws('leaped', 5)], 's06_slam': fe[ws('jordan', 5)],
        's06_boing': D[2]['end'],
        's07_thud': fe[I_COLLAPSED + 1] + 0.02,
        's08_chomp': fs[ws('chomped', 7)], 's08_slam': fs[ws('through', 7)], 's08_crunch': fs[ws('shattered', 7)],
        's09_ding': fs[ws('hundred', 8)], 's09_shatter': fs[ws('exploded', 8)],
        's10_boom': fs[ws('buried', 9)], 's10_achoo': fs[ws('sneeze', 9)], 's10_clang': fs[ws('racked', 9)],
        's10_light': fs[ws('lightweight', 9)], 's10_pop1': fs[ws('popped', 9)],
        's10_pop2': fs[ws('popped', 9)] + 0.16, 'freeze': T['freeze'],
    }
    # which word each named cue lands on (None = an SFX/event time)
    T['ev_word'] = {
        's01_bird': ws('everything', 0), 's01_inch': ws('inch', 0), 's02_minds': ws('minds', 1),
        's02_buzz': ws('freeze', 1), 's02_rattle': ws('vending', 1), 's02_corner': ws('corner', 1),
        's02_2021': ws('twentytwentyone', 1), 's03_glitch': ws('finish', 2), 's03_hundred': ws('hundred', 2),
        's03_breaks': ws('breaks', 2), 's04_clink': ws('drain', 3), 's04_groan': ws('benchpressing', 3),
        's04_days': ws('four', 3), 's05_drop': ws('drop', 4), 's05_kick': ws('kicked', 4),
        's05_whistle': ws('walked', 4), 's06_three': ws('threefoot', 5), 's06_whoosh': ws('leaped', 5),
        's08_chomp': ws('chomped', 7), 's08_slam': ws('through', 7), 's08_crunch': ws('shattered', 7),
        's09_ding': ws('hundred', 8), 's09_shatter': ws('exploded', 8), 's10_boom': ws('buried', 9),
        's10_achoo': ws('sneeze', 9), 's10_clang': ws('racked', 9), 's10_light': ws('lightweight', 9),
        's10_pop1': ws('popped', 9),
    }
    for d in D:
        k = d['k']
        ev[f'drop{k}'] = d['start']
        for j, (s, e) in enumerate(d['words']):
            ev[f'drop{k}_w{j + 1}'] = s
        ev[f'drop{k}_end'] = d['end']
    T['ev'] = ev
    T['PAY'] = {nm_: fn(fs, fe) for k, (nm_, fn, need) in PAYOFF.items()}


def make_sfx(T):
    st, fs, fe, ev, D = T['starts'], T['fs'], T['fe'], T['ev'], T['drops']
    S, PRE = {}, {}
    S['jiggle'] = cake_jiggle(1.6)
    S['jiggle_s'] = cake_jiggle(0.7, 402)
    S['bird'] = bird_flutter(0.42)
    PRE['bird'] = 0.42
    S['whoosh_s'] = f6_s13_snatch()
    S['splat'] = cake_splat()
    S['buzz'] = phone_bzzt()
    S['rattle'] = vending_rattle(max(0.8, ev['s02_corner'] - ev['s02_rattle'] + 0.3))
    S['glitch'] = glitch_bzzt()
    S['strain'] = strain_snap()
    S['bounce'] = brick_bounce()
    S['drain'] = brick_drain()
    S['groan'] = metal_groan(1.8)
    S['creak_d2'] = creak(CLIP['len'])
    S['whirr'] = claw_whirr(max(0.6, ev['s05_drop'] - st[4] - 0.1))
    S['blip'] = sad_drop_blip()
    S['crash'] = glass_crash(False, 481)
    S['plush'] = plush_thumps()
    S['whistle'] = whistle_tune()
    S['slowmo'] = slowmo_whoosh(1.3)
    S['rimhit'] = rim_hit()
    S['rattle_rim'] = rim_rattle(max(0.6, D[2]['start'] - beat_t(fs, 5, 3) + 0.1), 3.0, 12.0, 491)
    S['rattle_slow'] = rim_rattle(D[2]['words'][3][1] - D[2]['start'], 9.0, 2.5, 492)
    S['boing'] = sad_boing()
    S['dribble'] = ball_dribble()
    S['thud'] = plank_thud()
    S['plod'] = f6_s14_plod(max(2, min(8, int((ev['s08_chomp'] - st[7] - 0.1) / 0.42))))
    S['chomp'] = chomp()
    S['slam'] = dunk_slam()
    S['crunch'] = plastic_crunch()
    S['sparkle'] = f6_s05_sparkle()
    S['ding'] = achievement_ding()
    S['shatter'] = huge_shatter()
    S['whoosh_big'] = f6_s01_whoosh()
    S['boom'] = vend_booms(S['crash'])
    S['chips'] = chip_avalanche(max(1.5, ev['s10_achoo'] - ev['s10_boom'] + 0.4))
    S['achoo'] = hurricane_achoo(0.32)
    PRE['achoo'] = 0.32
    S['clang'] = rack_clang()
    S['pop'] = crisp_pop()
    S['pop2'] = pitch_up(crisp_pop())
    S['roll'] = arms_roll(max(1.0, T['freeze'] - ev['s10_pop2'] - 0.25))
    out = {}
    for k, v in S.items():
        v = np.asarray(v, float)
        if v.ndim == 1:
            v = pan_st(v, 0.0)
        a = np.abs(v).max(1)
        nz = np.where(a > 1e-4 * a.max())[0]
        v = v[:nz[-1] + 1]
        v = peaknorm(v, 1.0)
        fade = min(len(v) // 4, nsamp(0.02))
        v[-fade:] *= np.linspace(1, 0, fade)[:, None]
        out[k] = v
        sf.write(f'{SFXD}/{k}.wav', v.astype(np.float32), SR, subtype='PCM_24')
    out['_pre'] = PRE
    return out


# =====================================================================================================
# 7. MUSIC: the series' moods (M1 bouncy town theme, M1b training, M2 epic, M3 triumph) + a NEW tiptoe,
#    sections changing exactly on cuts, muted in the drops and in S07
# =====================================================================================================
def m_tiptoe(tr, t0, t1, bpm=118.0):
    """NEW 'tiptoe' (S08): staccato pizz bass sneaking in F minor + marimba tiptoes on the off-beats; builds:
    shaker from 35 %, soft kick from 60 %, string-pad crescendo + clap roll over the last bar, F major HIT on t1"""
    B = 60 / bpm
    BAR = 4 * B
    bassline = [[41, 48, 44, 48], [43, 50, 46, 47]]
    tip = [[77, 80], [79, 82]]
    dur = t1 - t0
    for b in range(int(np.ceil(dur / BAR)) + 1):
        tb = t0 + b * BAR
        if tb >= t1:
            break
        for q in range(4):
            te = tb + q * B
            if te >= t1 - 0.02:
                break
            u = (te - t0) / dur
            tr.add(i_pizz(bassline[b % 2][q], 0.18), te, 0.55, 0, 0.1)
            if te + B / 2 < t1 - 0.02:
                tr.add(i_marimba(tip[b % 2][q % 2], 0.3), te + B / 2, 0.16 * (0.6 + 0.6 * u), 0.3, 0.2)
            if u > 0.35:
                for k in range(2):
                    tr.add(i_shaker(1.0, q * 2 + k), te + k * B / 2, 0.05 + 0.08 * u, 0.4, 0.05)
            if u > 0.6:
                tr.add(i_kick(soft=True), te, 0.3 * u, 0, 0)
    pd = min(dur, 3.0)
    p = i_pad([53, 56, 60, 65], pd, 1.0, 1600, 0, pd * 0.8, 0.05)
    p *= np.linspace(0.2, 1.0, len(p)) ** 2
    tr.add(np.stack([p, p * 0.9], 1), t1 - pd, 0.35, 0, 0.3)
    k = 0
    while t1 - BAR + k * B / 4 < t1 - 0.01:
        tr.add(i_clap(), t1 - BAR + k * B / 4, 0.06 + 0.12 * k / 16, 0.0, 0.2)
        k += 1
    tr.add(i_bass(41, 0.8), t1, 0.7, 0, 0)
    tr.add(pan_st(i_brass([53, 57, 60, 65], 0.5, 1.0, 1.2), 0), t1, 0.3, 0, 0.35)
    tr.add(pan_st(i_cymbal(2.0, 1.0), 0.1), t1, 0.14, 0, 0.3)
    tr.add(i_taiko(big=True), t1, 0.45, 0, 0.3)


def music_gate(T, n):
    """1 everywhere except: 60 ms fade to 0 right before each drop, 0 until the next cut; 0 through S07"""
    st = T['starts']
    g = np.ones(n)
    for d in T['drops']:
        a, b = nsamp(d['start'] - 0.06), nsamp(st[d['shot'] + 1])
        g[a:nsamp(d['start'])] = np.minimum(g[a:nsamp(d['start'])], np.linspace(1, 0, nsamp(d['start']) - a))
        g[nsamp(d['start']):b] = 0
    g[nsamp(st[6]):nsamp(st[7])] = 0
    return g


def build_music(T):
    END = T['END']
    n = nsamp(END)
    st, fs, ev, D = T['starts'], T['fs'], T['ev'], T['drops']
    tracks = {}

    def sect(name):
        tracks[name] = Track(n + nsamp(4))
        return tracks[name]
    d1, d2, d3 = (d['start'] for d in D)
    m = sect('S01'); m1_bouncy(m, 0.0, d1)                       # noqa: E702  from sample 0
    m = sect('S02'); m1_bouncy(m, st[1], st[3])                  # noqa: E702  snaps back in on the S02 cut
    m = sect('S03rise')                                           # S03: drone + cymbal swell into "breaks"
    m.add(pan_st(i_drone(41, st[3] - st[2] + 0.3, 1.0, 250, 1200), 0), st[2], 0.45, 0, 0.3)
    m.add(pan_st(i_cymbal(max(0.3, ev['s03_breaks'] - st[2]), 1.0, swell=True), 0), st[2], 0.10, 0, 0.2)
    m.add(i_taiko(big=True), ev['s03_breaks'], 0.35, 0, 0.3)
    m = sect('S04'); m1b_training(m, st[3], d2)                  # noqa: E702  gym energy
    m = sect('S05'); m1_bouncy(m, st[4], st[5])                  # noqa: E702  grandma
    b2, b3 = beat_t(fs, 5, 2), beat_t(fs, 5, 3)
    m = sect('S06a'); m1_bouncy(m, st[5], b2)                    # noqa: E702
    m = sect('S06b'); m2_epic(m, b2, b3, 2)                      # noqa: E702  slow-mo leap
    m.add(pan_st(i_cymbal(max(0.3, ev['s06_slam'] - b2), 1.0, swell=True), 0), b2, 0.09, 0, 0.2)
    m = sect('S06c'); m2_epic(m, b3, d3, 3)                      # noqa: E702  rim tension
    m = sect('S08'); m_tiptoe(m, st[7], ev['s08_crunch'])        # noqa: E702  tiptoe, building, hit on crunch
    m = sect('M3')
    ding, freeze = ev['s09_ding'], T['freeze']
    B = 60 / 118.0
    nb = max(4, round((freeze - ding) / B))
    bpm3 = nb * 60 / (freeze - ding)
    m3_triumph(m, ding, freeze, bpm3)
    m.add(pan_st(i_cymbal(2.5, 1.0), -0.1), ev['s09_shatter'], 0.18, 0, 0.3)
    m.add(i_taiko(big=True), ev['s09_shatter'], 0.4, 0, 0.3)
    hold = sect('hold')
    dh = END - freeze + 0.5
    ph = i_pad([50, 57, 62, 66, 69, 74], dh, 1.0, 2400, 0, 0.12, 0.2)
    hold.add(np.stack([ph, ph * 0.92], 1), freeze, 0.32, 0, 0.4)
    hold.add(pan_st(i_brass([62, 66, 69], dh, 1.0, 0.8), 0), freeze, 0.10, 0, 0.3)
    rev_ir = room_ir(1.6, None, 5000, 0.02, True, 9)
    SEC_GAIN = {'S01': 1.0, 'S02': 1.0, 'S03rise': 0.8, 'S04': 0.9, 'S05': 1.0, 'S06a': 1.0, 'S06b': 0.75,
                'S06c': 0.7, 'S08': 1.0, 'M3': 0.85, 'hold': 1.0}
    WIN = {'S01': (0.0, d1 - 0.06, 0.0, 0.06), 'S02': (st[1], st[3], 0.0, 0.012),
           'S03rise': (st[2], st[3], 0.0, 0.03), 'S04': (st[3], d2 - 0.06, 0.0, 0.06),
           'S05': (st[4], st[5], 0.0, 0.012), 'S06a': (st[5], b2, 0.0, 0.012), 'S06b': (b2, b3, 0.0, 0.012),
           'S06c': (b3, d3 - 0.06, 0.0, 0.06), 'S08': (st[7], st[8], 0.0, 0.04), 'M3': (ding, END, 0.0, 0.0),
           'hold': (freeze - 0.02, END, 0.02, 0.0)}
    out = np.zeros((n, 2))
    T['music_sections'] = [
        ('S01 town theme', 0.0, d1, 'film 6: M1 m1_bouncy (from sample 0), 60 ms fade into drop1'),
        ('drop1 + splat hold', d1, st[1], 'MUTED'),
        ('S02-S03 town theme', st[1], st[3], 'film 6: M1 m1_bouncy restarted on the S02 cut'),
        ('S03 rise', st[2], st[3], 'film 6: i_drone + cymbal swell + taiko on s03_breaks (over M1)'),
        ('S04 gym', st[3], d2, 'film 6: M1b m1b_training, 60 ms fade into drop2'),
        ('drop2', d2, st[4], 'MUTED'),
        ('S05 town theme', st[4], st[5], 'film 6: M1 m1_bouncy restarted'),
        ('S06 b1', st[5], b2, 'film 6: M1 m1_bouncy restarted'),
        ('S06 b2 slow-mo leap', b2, b3, 'film 6: M2 m2_epic level 2 + cymbal swell to s06_slam'),
        ('S06 b3 rim tension', b3, d3, 'film 6: M2 m2_epic level 3, 60 ms fade into drop3'),
        ('drop3 + S07', d3, st[7], 'MUTED (S07 deadpan, no music)'),
        ('S08 tiptoe', st[7], st[8], 'NEW m_tiptoe (pizz + marimba, building), F major hit on s08_crunch'),
        ('S09 cut -> ding', st[8], ding, 'hit tail only'),
        ('S09-S10 triumph', ding, freeze, f'film 6: M3 m3_triumph ({bpm3:.1f} bpm, final hit on freeze)'),
        ('held chord', freeze, END, 'D major pad + brass (film 6 i_pad/i_brass), fades over the last 0.3 s'),
    ]
    for name, tr in tracks.items():
        wet = np.zeros_like(tr.wet)
        mm = tr.wet.mean(1)
        nz = np.where(np.abs(mm) > 0)[0]
        if len(nz):
            a0 = nz[0]
            for c in range(2):
                w = fftconvolve(mm[a0:nz[-1] + 1], rev_ir[:, c])
                wet[a0:a0 + len(w), c] += w[:len(wet) - a0]
        s = (tr.dry + wet)[:n] * SEC_GAIN[name]
        a, b, fi, fo = WIN[name]
        out += s * window(n, a, b, fi, fo)[:, None]
    out *= music_gate(T, n)[:, None]
    return out


# =====================================================================================================
# 5/6. PLACEMENTS + CUES
# =====================================================================================================
def placements(T, S):
    """-> list of (cue id, sound key, t, level dB, mode, until).  mode 'pk': peak re voice peak; 'rms': rms re
    voice speech rms.  until: hard end (25 ms fade) or None."""
    fs, fe, st, ev, D = T['fs'], T['fe'], T['starts'], T['ev'], T['drops']
    P = [('sfx_s01_jiggle', 'jiggle', 0.0, -12, 'pk', None),
         ('sfx_s01_bird', 'bird', ev['s01_bird'], -10, 'pk', None),
         ('sfx_s01_arrow', 'whoosh_s', beat_t(fs, 0, 2) - 0.03, -17, 'pk', None),
         ('sfx_s01_inch', 'whoosh_s', ev['s01_inch'] - 0.05, -15, 'pk', None)]
    for j in (2, 3, 4):
        P.append((f'sfx_drop1_lurch{j - 1}', 'jiggle_s', ev[f'drop1_w{j}'], -20, 'pk', None))
    P += [('sfx_s01_splat', 'splat', ev['s01_splat'], -1, 'pk', None)]
    P += [('sfx_s02_buzz', 'buzz', ev['s02_buzz'], -4, 'pk', None),
          ('sfx_s02_rattle', 'rattle', ev['s02_rattle'], -5, 'pk', beat_t(fs, 1, 4)),
          ('sfx_s02_corner', 'whoosh_s', ev['s02_corner'] - 0.05, -15, 'pk', None),
          ('sfx_s02_2021', 'whoosh_s', ev['s02_2021'] - 0.05, -14, 'pk', None)]
    P += [('sfx_s03_glitch', 'glitch', ev['s03_glitch'], -6, 'pk', None),
          ('sfx_s03_strain', 'strain', ev['s03_hundred'], -10, 'pk', None),
          ('sfx_s03_breaks', 'whoosh_s', ev['s03_breaks'] - 0.05, -12, 'pk', None)]
    P += [('sfx_s04_bounce', 'bounce', fs[SHOT_FIRST[3]] + 0.25, -13, 'pk', None),
          ('sfx_s04_drain', 'drain', ev['s04_clink'], -5, 'pk', None),
          ('sfx_s04_groan', 'groan', ev['s04_groan'], -4, 'pk', None),
          ('sfx_s04_days', 'whoosh_s', ev['s04_days'] - 0.05, -15, 'pk', None),
          ('sfx_drop2_creak', 'creak_d2', D[1]['start'] + 0.05, -20, 'pk', st[4])]
    P += [('sfx_s05_whirr', 'whirr', st[4] + 0.1, -13, 'pk', None),
          ('sfx_s05_blip', 'blip', ev['s05_drop'], -6, 'pk', None),
          ('sfx_s05_crash', 'crash', ev['s05_crash'], -1, 'pk', None),
          ('sfx_s05_plush', 'plush', beat_t(fs, 4, 3) + 0.05, -12, 'pk', None),
          ('sfx_s05_whistle', 'whistle', ev['s05_whistle'], -8, 'pk', st[5])]
    P += [('sfx_s06_three', 'whoosh_s', ev['s06_three'] - 0.05, -16, 'pk', None),
          ('sfx_s06_whoosh', 'slowmo', ev['s06_whoosh'] - 0.15, -6, 'pk', None),
          ('sfx_s06_slam', 'rimhit', ev['s06_slam'], -3, 'pk', None),
          ('sfx_s06_rattle', 'rattle_rim', beat_t(fs, 5, 3), -9, 'pk', D[2]['start'] + 0.06),
          ('sfx_drop3_rattle', 'rattle_slow', D[2]['start'], -17, 'pk', D[2]['end']),
          ('sfx_s06_boing', 'boing', ev['s06_boing'], -3, 'pk', None)]
    P += [('sfx_s07_dribble', 'dribble', st[6] + 0.05, -9, 'pk', None),
          ('sfx_s07_thud', 'thud', ev['s07_thud'], -1, 'pk', None)]
    P += [('sfx_s08_plod', 'plod', st[7] + 0.1, -16, 'pk', None),
          ('sfx_s08_chomp', 'chomp', ev['s08_chomp'], -3, 'pk', None),
          ('sfx_s08_flight', 'slowmo', beat_t(fs, 7, 2) - 0.1, -9, 'pk', None),
          ('sfx_s08_slam', 'slam', ev['s08_slam'], -1, 'pk', None),
          ('sfx_s08_crunch', 'crunch', ev['s08_crunch'], -1, 'pk', None),
          ('sfx_s08_bar100', 'sparkle', ev['s08_crunch'] + 0.06, -11, 'pk', None)]
    P += [('sfx_s09_ding', 'ding', ev['s09_ding'], -2, 'pk', None),
          ('sfx_s09_shatter', 'shatter', ev['s09_shatter'], -1, 'pk', None),
          ('sfx_s09_zoomout', 'whoosh_big', ev['s09_shatter'] + 0.05, -10, 'pk', None)]
    P += [('sfx_s10_boom', 'boom', ev['s10_boom'], -1, 'pk', None),
          ('sfx_s10_chips', 'chips', ev['s10_boom'] + 0.15, -7, 'pk', None),
          ('sfx_s10_achoo', 'achoo', ev['s10_achoo'], -2, 'pk', None),
          ('sfx_s10_clang', 'clang', ev['s10_clang'], -1, 'pk', None),
          ('sfx_s10_pop1', 'pop', ev['s10_pop1'], -2, 'pk', None),
          ('sfx_s10_pop2', 'pop2', ev['s10_pop2'], -2, 'pk', None),
          ('sfx_s10_whip', 'whoosh_s', ev['s10_pop2'] + 0.1, -13, 'pk', None),
          ('sfx_s10_roll', 'roll', ev['s10_pop2'] + 0.25, -12, 'pk', None)]
    return P


def build_cues(T, P, S):
    fs, ev = T['fs'], T['ev']
    C = []
    for k in range(NSHOT):
        C.append({'id': SHOT_IDS[k], 't': T['starts'][k], 'kind': 'cut', 'idx': None})
        for b, idx, q in BEATS[k]:
            C.append({'id': 's%02d_b%d' % (k + 1, b), 't': fs[idx], 'kind': 'beat', 'idx': idx})
    for cid, t in ev.items():
        idx = T['ev_word'].get(cid)
        kind = 'word' if idx is not None else ('drop' if cid.startswith('drop') else 'event')
        C.append({'id': cid, 't': t, 'kind': kind, 'idx': idx})
    for cid, key, t, g, mode, until in P:
        C.append({'id': cid, 't': t, 'kind': 'sfx', 'idx': None})
    ids = [c['id'] for c in C]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    for c in C:
        c['t'] = round(c['t'], 3)
        c['shot'] = shot_of(T, c['t'])
    C.sort(key=lambda c: (c['t'], c['id']))
    # every `code` cue id named in DIRECTION.md must exist (+ the drop cues)
    txt = open(BRIEFS + '/DIRECTION.md', encoding='utf-8').read()
    need = re.findall(r'`(s\d\d_[a-z0-9_]+|freeze|drop\d(?:_end)?)`', txt)
    for pre, a, b in re.findall(r'`((?:s\d\d|drop\d)_[a-z]+)(\d)\.\.(?:[a-z]*)(\d)`', txt):
        need += [f'{pre}{j}' for j in range(int(a), int(b) + 1)]
    need += [f'drop{k}{s}' for k in (1, 2, 3) for s in ('', '_w1', '_w2', '_w3', '_w4', '_end')]
    need = sorted(set(need))
    have = set(ids)
    missing = [x for x in need if x not in have]
    log(f'DIRECTION named cues: {len(need)} required, missing: {missing}')
    assert not missing, missing
    return C


def shot_of(T, t):
    st = T['starts']
    return SHOT_IDS[max(k for k in range(NSHOT) if t >= st[k] - 1e-6)]

