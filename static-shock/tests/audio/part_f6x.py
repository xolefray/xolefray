def f6_s01_whoosh():
    d = 1.6
    t = tt(d)
    w = noise_sweep(d, 350, 2600, q=1.2, curve=0.8) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.2
    w += 0.25 * noise_sweep(d, 180, 700, q=0.8) * np.sin(np.pi * np.clip(t / d, 0, 1))
    shimmer = np.sin(osc_phase(520 * 2 ** (1.2 * t / d))) * 0.08 * np.sin(np.pi * t / d) ** 2
    w = w * np.minimum(1, t / 0.12) + shimmer       # starts on sample 0, 120 ms swell (no click)
    return stereo_reverb(pan_st(peaknorm(w), np.linspace(-0.6, 0.6, len(w))), 0.8, 0.25)

def clank(base, seed):
    r = np.random.default_rng(seed)
    fr = [base * x for x in (1, 2.33, 3.71, 5.12, 6.9, 8.85)]
    m = modes(fr, [1, .8, .7, .5, .35, .2], [0.22, 0.15, 0.11, 0.08, 0.06, 0.04], 0.9, 0.01)
    o = 0.55 * m + 0.9 * thud(0.9, 120, 50, 0.12, 0.015, 0.6, 500, 2.0)
    o[:nsamp(0.006)] += 0.8 * click(0.006, 1500, 9000, 0.0015)
    return reverb(peaknorm(o * adsr(len(o), 0.0005, 0.1)), 0.5, 0.18)

def f6_s04_chest():
    o = thud(0.5, 160, 90, 0.09, 0.02, 0.6, 900, 1.3)
    o += 0.5 * modes([240, 560, 910], [1, .6, .3], [0.07, 0.05, 0.03], 0.5)
    o[:nsamp(0.004)] += 0.3 * click(0.004, 800, 5000, 0.001)
    return reverb(peaknorm(o), 0.4, 0.15)

def f6_s12_thunk():
    o = thud(0.6, 110, 45, 0.16, 0.015, 0.5, 400, 2.2)
    o += 0.4 * modes([262, 618, 990, 1410], [1, .7, .4, .2], [0.25, 0.15, 0.1, 0.06], 0.6, 0.01)
    o[:nsamp(0.004)] += 0.6 * click(0.004, 1000, 8000, 0.001)
    return reverb(peaknorm(o), 0.6, 0.2)

def f6_s12_flop():
    t = tt(0.45)
    o = lp(rng.standard_normal(len(t)), 700) * np.exp(-t / 0.06) * np.minimum(1, t / 0.008)
    o += 0.6 * np.sin(osc_phase(110 * np.exp(-t / 0.1) + 60)) * np.exp(-t / 0.07)
    return reverb(peaknorm(o), 0.4, 0.15)

def f6_s13_snatch():
    t = tt(0.22)
    return pan_st(peaknorm(noise_sweep(0.22, 1500, 6000, q=1.5) * np.sin(np.pi * t / 0.22) ** 2),
                  np.linspace(0.5, -0.5, len(t)))

def f6_s15_ding():
    o = np.zeros((nsamp(2.2), 2))
    for k, (f, pn) in enumerate([(2349, -0.2), (3520, 0.3), (4699, 0.0)]):
        add_at(o, pan_st(bell(f, 1.6, 0.6, ratios=(1, 2.0, 3.0), amps=(1, .3, .1)), pn), k * 0.04, 1 - 0.25 * k)
    o += 0.6 * pad_to(sparkle(1.0, 18, 4000, 10000, seed=151), len(o))
    return stereo_reverb(o, 1.8, 0.35, 7000, 0.02)

def door_slam():
    """film 6 s12_thunk (heavy thud + modes) + film 6 clank for the latch + film 6 creak rattle"""
    o = pan_st(f6_s12_thunk(), 0.15)
    o = pad_to(o, nsamp(1.4))
    add_at(o, pan_st(clank(420, 331), 0.2), 0.0, 0.25)
    return o

def crisp_pop():
    """NEW crisp POP (cork/bubble): sharp transient + fast-falling sine blip + air burst + low thump"""
    o = np.zeros(nsamp(0.8))
    add_at(o, click(0.006, 1500, 14000, 0.0012), 0.0, 1.6)
    t = tt(0.12)
    pl = np.sin(osc_phase(320 + 1100 * np.exp(-t / 0.012))) * np.exp(-t / 0.03)
    add_at(o, pl, 0.0, 1.0)
    add_at(o, bp(rng.standard_normal(nsamp(0.08)), 2500, 12000) * np.exp(-tt(0.08) / 0.012), 0.002, 0.5)
    add_at(o, thud(0.3, 180, 70, 0.05, 0.01, 0.5, 800, 1.6), 0.0, 0.9)
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.8, 0.2)

