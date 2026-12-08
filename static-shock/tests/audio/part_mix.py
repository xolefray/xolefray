

# =====================================================================================================
# 5/6. SFX BUILD, PLACEMENTS + CUES
# =====================================================================================================
def prepare(T):
    fs, fe, st = T['fs'], T['fe'], T['starts']
    I = {}
    I['shocked'] = ws('shocked', 0)
    I['flashes'] = ws('flashes', 0)
    I['slap'] = ws('slap', 1)
    I['bolt'] = ws('bolt', 2)
    I['kills'] = ws('kills', 2)
    I['grabs'] = ws('grabs', 2)
    I['launched'] = ws('launched', 2)
    I['bush'] = ws('bush', 2)
    I['up'] = ws('up', 3)
    I['rubber'] = ws('rubber', 3)
    I['suits'] = ws('suits', 3)
    I['van'] = ws('van', 3)
    I['wool'] = ws('wool', 4)
    I['touch5'] = ws('touch', 4)
    I['wire5'] = ws('wire', 4)
    I['boom5'] = ws('boom', 4)
    I['free'] = ws('free', 4)
    I['disint'] = ws('disintegrate', 5)
    I['more'] = ws('more', 5)
    I['wrap'] = ws('wrap', 6)
    I['shuffle'] = ws('shuffle', 6)
    I['house'] = beat_i(6, 4)
    I['catches'] = ws('catches', 6)
    I['blackout'] = ws('blackout', 7)
    I['they'] = beat_i(7, 2)
    I['tap'] = beat_i(7, 3)
    I['pinky'] = ws('pinky', 7)
    I['light8'] = beat_i(7, 5)
    I['moon'] = ws('moon', 7)
    I['phone'] = ws('phone', 8)
    I['overch'] = ws('overcharging', 8)
    I['youre'] = beat_i(8, 2)
    I['ground'] = ws('ground', 8)
    T['I'] = I
    # phone pops across "Every phone on the planet explodes from overcharging", accelerating; the first lands on
    # "phone", one exactly on "explodes"
    a, b = fs[I['phone']], fe[I['overch']] + 0.05
    npop = 10
    tp = [a + (b - a) * (k / (npop - 1)) ** 0.75 for k in range(npop)]
    ix = ws('explodes', 8)
    j = int(np.argmin([abs(x - fs[ix]) for x in tp]))
    tp[j] = fs[ix]
    T['t_pops'] = sorted(tp)
    T['t_stop'] = fs[I['up']] - 0.03                        # van stops on "up"


def make_sfx(T):
    st, fs, fe, I, END = T['starts'], T['fs'], T['fe'], T['I'], T['END']
    D = {}
    c0 = crackle(0.9, 70, 7, 2000, 12000, lambda u: np.exp(-2.5 * u))
    c0[:nsamp(0.004)] += click(0.004, 2000, 12000, 0.001)          # sound starts on frame 0
    D['crackle0'] = pan_st(c0, 0.0)
    D['zap1'] = zap(0.8, 11, 95, sub=0.7)
    D['zap1b'] = zap(0.45, 12, 130, sub=0.6)
    D['buzz1'] = cartoon_buzz(max(0.8, fe[I['flashes']] - fs[I['shocked']] + 0.05))
    D['whoosh2'] = snap_whoosh(0.3)
    D['clang2'] = pole_clang()
    D['crack3'] = lightning_crack()
    D['transformer3'] = transformer_boom()
    D['powerdown3'] = power_down(1.3)
    D['grab3'] = grab_thump()
    D['stiff3'] = zap(0.7, 33, 110, sub=0.4)
    D['launch3'] = launch_whoosh(0.55)
    D['bush3'] = bush_crash()
    D['siren4'] = siren(max(1.2, fs[beat_i(3, 2)] - st[3]))
    D['screech4'] = tyre_screech_stop(max(0.3, T['t_stop'] - st[3] - 0.05))
    D['door'] = door_slam()
    D['sizzle4'] = fry_sizzle(1.3)
    D['alarm4'] = dying_alarm(max(0.4, fs[I_FUCK4] - fs[I['van']] - 0.18))
    D['sting4'] = tiny_sting()
    D['scratch5'] = short_scratch(0.26)
    D['shuffle5'] = fuzzy_shuffle(fs[I['touch5']] - fs[I['wool']])
    D['spark5'] = zap(0.35, 51, 140, sub=0.3)
    D['boom5'] = deep_boom(2.2)
    D['choir5'] = choir_stab()
    D['hum5'] = hum_swell(fs[I_GENIUS5] + 0.3 - fs[I['free']])
    D['ding5'] = f6_s15_ding()
    D['poof6'] = sad_poof()
    D['riser6'] = synth_riser(st[6] - fs[I['more']])
    d7 = fs[I['house']] - st[6]
    D['tread7'] = treadmill(d7 + 0.1)
    D['shuffle7'] = fuzzy_shuffle(fs[I['house']] - fs[I['wrap']] + 0.05, rate=6.0, seed=83)
    D['crackle7'] = pan_st(crackle(fs[I['house']] - fs[I['wrap']] + 0.05, 60, 85, 2500, 12000), 0.0)
    D['flips7'] = calendar_flips(fs[I['house']] - fs[I['shuffle']] + 0.05)
    D['fire7'] = fire_roar(st[7] - fs[I['catches']] + 0.1)
    D['blackout8'] = blackout_down(1.8)
    D['cart8'] = cart_roll(fs[I['tap']] - fs[I['they']] + 0.1)
    D['rumble8'] = rumble_build(fs[I_BOOM8] - fs[I['tap']])
    D['tink8'] = tap_tink()
    D['boom8'] = cannon_boom()
    D['beam8'] = beam_whoosh(max(0.3, fs[I['moon']] - fs[I['light8']]))
    D['moon8'] = moon_hit()
    for k in range(len(T['t_pops'])):
        D[f'pop{k + 1}'] = phone_pop(200 + k)
    D['hum9'] = hum_swell(END - fs[I['youre']] + 0.2, f=60, swell=False, seed=97)
    D['crowd9'] = crowd_cheer(END - fs[I['ground']] + 0.3)
    out = {}
    for k, v in D.items():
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
    out['_pre'] = {}
    return out


def placements(T, S):
    """-> list of (cue id, sound key, t, level dB, mode).  mode 'pk': peak re voice peak; 'rms': rms re voice
    speech rms."""
    fs, fe, st, I = T['fs'], T['fe'], T['starts'], T['I']
    P = [('fx_s01_crackle', 'crackle0', 0.0, -10, 'pk'),
         ('fx_s01_zap', 'zap1', fs[I['shocked']] - 0.02, 1, 'pk'),
         ('fx_s01_buzz', 'buzz1', fs[I['shocked']] + 0.06, -11, 'rms'),
         ('fx_s01_flash', 'zap1b', fs[I['flashes']] - 0.02, -5, 'pk')]
    P += [('fx_s02_whoosh', 'whoosh2', st[1], -6, 'pk'),
          ('fx_s02_clang', 'clang2', fs[I['slap']] - 0.01, 1, 'pk')]
    P += [('fx_s03_crack', 'crack3', fs[I['bolt']] - 0.03, -1, 'pk'),
          ('fx_s03_transformer', 'transformer3', fs[I['kills']] - 0.01, 1, 'pk'),
          ('fx_s03_powerdown', 'powerdown3', fs[I['kills']] + 0.18, -5, 'pk'),
          ('fx_s03_grab', 'grab3', fs[I['grabs']], -3, 'pk'),
          ('fx_s03_stiffzap', 'stiff3', fs[I['grabs']] + 0.12, -4, 'pk'),
          ('fx_s03_launch', 'launch3', fs[I['launched']], -9, 'pk'),
          ('fx_s03_bush', 'bush3', fs[I['bush']] + 0.16, 1, 'pk')]
    P += [('fx_s04_siren', 'siren4', st[3], -9, 'pk'),
          ('fx_s04_screech', 'screech4', st[3] + 0.05, -3, 'pk'),
          ('fx_s04_door1', 'door', fs[I['rubber']], -5, 'pk'),
          ('fx_s04_door2', 'door', fs[I['suits']] + 0.25, -6, 'pk'),
          ('fx_s04_sizzle', 'sizzle4', fs[I['van']] - 0.01, 1, 'pk'),
          ('fx_s04_alarm', 'alarm4', fs[I['van']] + 0.15, -9, 'pk'),
          ('fx_s04_sting', 'sting4', fs[I_FUCK4] + 0.02, -13, 'pk')]
    P += [('fx_s05_scratch', 'scratch5', fs[SHOT_FIRST[4]] - 0.28, -2, 'pk'),
          ('fx_s05_shuffle', 'shuffle5', fs[I['wool']], -14, 'rms'),
          ('fx_s05_spark', 'spark5', fs[I['wire5']] + 0.05, -6, 'pk'),
          ('fx_s05_boom', 'boom5', fs[I['boom5']] + 0.07, 0, 'pk'),
          ('fx_s05_choir', 'choir5', fs[I['free']] - 0.02, -3, 'pk'),
          ('fx_s05_hum', 'hum5', fs[I['free']] + 0.1, -14, 'rms'),
          ('fx_s05_ding', 'ding5', fs[I_GENIUS5], -6, 'pk')]
    P += [('fx_s06_poof1', 'poof6', fs[I['disint']], -7, 'pk'),
          ('fx_s06_poof2', 'poof6', fs[I['disint']] + 0.3, -9, 'pk'),
          ('fx_s06_riser', 'riser6', fs[I['more']], -5, 'pk')]
    P += [('fx_s07_tread', 'tread7', st[6], -14, 'rms'),
          ('fx_s07_shuffle', 'shuffle7', fs[I['wrap']], -17, 'rms'),
          ('fx_s07_crackle', 'crackle7', fs[I['wrap']], -12, 'pk'),
          ('fx_s07_flips', 'flips7', fs[I['shuffle']], -15, 'rms'),
          ('fx_s07_fire', 'fire7', fs[I['catches']] - 0.02, -1, 'pk')]
    P += [('fx_s08_blackout', 'blackout8', fs[I['blackout']] + 0.05, -6, 'pk'),
          ('fx_s08_cart', 'cart8', fs[I['they']], -13, 'rms'),
          ('fx_s08_rumble', 'rumble8', fs[I['tap']], -3, 'pk'),
          ('fx_s08_tap', 'tink8', fe[I['pinky']] - 0.01, -8, 'pk'),
          ('fx_s08_boom', 'boom8', fs[I_BOOM8] - 0.01, 3, 'pk'),
          ('fx_s08_beam', 'beam8', fs[I['light8']] - 0.02, -4, 'pk'),
          ('fx_s08_moon', 'moon8', fs[I['moon']], -2, 'pk')]
    for k, t in enumerate(T['t_pops']):
        P.append((f'fx_s09_pop{k + 1}', f'pop{k + 1}', t, -5 if k % 3 == 0 else -8, 'pk'))
    P += [('fx_s09_hum', 'hum9', fs[I['youre']], -17, 'rms'),
          ('fx_s09_crowd', 'crowd9', fs[I['ground']], -13, 'rms')]
    return P


def build_cues(T, P, S):
    fs, fe, I = T['fs'], T['fe'], T['I']
    C = []
    for k in range(NSHOT):
        for b, idx, q in BEATS[k]:
            C.append({'id': 's%02d_b%d' % (k + 1, b), 't': fs[idx], 'kind': 'beat', 'idx': idx})
    named = [('w_doorknob', ws('doorknob', 0)), ('w_shocked', I['shocked']), ('w_skeleton', ws('skeleton', 0)),
             ('w_flashes', I['flashes']), ('w_semigenius', ws('semigenius', 1)), ('w_slap', I['slap']),
             ('w_pole', ws('pole', 1)), ('w_drain', ws('drain', 1)),
             ('w_bolt', I['bolt']), ('w_hand', ws('hand', 2)), ('w_kills', I['kills']), ('w_block', ws('block', 2)),
             ('w_cop', ws('cop', 2)), ('w_grabs', I['grabs']), ('w_launched', I['launched']), ('w_bush', I['bush']),
             ('w_up', I['up']), ('w_suits', I['suits']), ('w_hands', ws('hands', 3)), ('w_fry', ws('fry', 3)),
             ('w_van', I['van']), ('w_fuck4', I_FUCK4),
             ('w_hired', ws('hired', 4)), ('w_plant', ws('plant', 4)), ('w_socks5', ws('socks', 4)),
             ('w_rug', ws('rug', 4)), ('w_wire5', I['wire5']), ('w_boom1', I['boom5']), ('w_free', I['free']),
             ('w_everyone', ws('everyone', 4)), ('w_genius5', I_GENIUS5),
             ('w_socks6', ws('socks', 5)), ('w_disintegrate', I['disint']), ('w_ten', ws('ten', 5)),
             ('w_perfect', I_PERFECT), ('w_friction', ws('friction', 5)), ('w_voltage', ws('voltage', 5)),
             ('w_carpet', ws('carpet', 6)), ('w_treadmill', ws('treadmill', 6)), ('w_twelve', ws('twelve', 6)),
             ('w_blankets', ws('blankets', 6)), ('w_year', ws('year', 6)), ('w_house', ws('house', 6)),
             ('w_fire', ws('fire', 6)), ('w_good', I_GOOD), ('w_air', ws('air', 6)),
             ('w_year8', ws('year', 7)), ('w_blackout', I['blackout']), ('w_wheel', ws('wheel', 7)),
             ('w_glass', ws('glass', 7)), ('w_box', ws('box', 7)), ('w_wire8', ws('wire', 7)),
             ('w_pinky', I['pinky']), ('w_boom2', I_BOOM8), ('w_moon', I['moon']), ('w_powers', ws('powers', 7)),
             ('w_earth', ws('earth', 7)), ('w_thousand', ws('thousand', 7)),
             ('w_phone', I['phone']), ('w_planet', ws('planet', 8)), ('w_explodes', ws('explodes', 8)),
             ('w_overcharging', I['overch']), ('w_floating', ws('floating', 8)), ('w_six', ws('six', 8)),
             ('w_ground', I['ground']), ('w_fucking9', I_FGENIUS), ('w_genius9', I_FGENIUS + 1)]
    for cid, idx in named:
        C.append({'id': cid, 't': fs[idx], 'kind': 'word', 'idx': idx})
    for cid, key, t, g, mode in P:
        C.append({'id': cid, 't': t, 'kind': 'sfx', 'idx': None})
    C.append({'id': 'fx_s04_stop', 't': T['t_stop'], 'kind': 'event', 'idx': None})
    C.append({'id': 'freeze', 't': T['freeze'], 'kind': 'event', 'idx': None})
    ids = [c['id'] for c in C]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    for c in C:
        c['t'] = round(max(0.0, c['t']), 3)
        c['shot'] = shot_of(T, c['t'])
    C.sort(key=lambda c: (c['t'], c['id']))
    return C


def shot_of(T, t):
    st = T['starts']
    return SHOT_IDS[max(k for k in range(NSHOT) if t >= st[k] - 0.002)]
