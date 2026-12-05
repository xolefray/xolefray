

# =====================================================================================================
# 8. MIX + MASTER
# =====================================================================================================
def env_follow(x, att, rel):
    hop = SR // 1000
    n = len(x) // hop + 1
    xs = pad_to(np.abs(x), n * hop).reshape(n, hop).max(1)
    a_a, a_r = np.exp(-1 / (att * 1000)), np.exp(-1 / (rel * 1000))
    y = np.zeros(n)
    v = 0.0
    for i in range(n):
        c = xs[i]
        v = a_a * v + (1 - a_a) * c if c > v else a_r * v + (1 - a_r) * c
        y[i] = v
    return np.repeat(y, hop)[:len(x)]


def voice_activity(vo, lookahead=0.02):
    hop = 480
    n = len(vo) // hop + 1
    r = np.sqrt((pad_to(vo, n * hop).reshape(n, hop) ** 2).mean(1)) + 1e-9
    db = 20 * np.log10(r / (np.max(r)))
    act = (db > -38).astype(float)
    act = maximum_filter1d(act, 3)
    a = np.repeat(act, hop)[:len(vo)]
    sh = nsamp(lookahead)
    return np.concatenate([a[sh:], np.zeros(sh)])


def smooth_gate(a, att, rel):
    return env_follow(a, att, rel)


def compress(x, th_db, ratio, att=0.004, rel=0.08, knee=6.0):
    e = env_follow(x, att, rel)
    edb = 20 * np.log10(e + 1e-9)
    over = edb - th_db
    gr = np.where(over <= -knee / 2, 0, np.where(over >= knee / 2, over * (1 / ratio - 1),
                                                 (1 / ratio - 1) * (over + knee / 2) ** 2 / (2 * knee)))
    return x * 10 ** (gr / 20), gr


def tp_db(s):
    o = resample_poly(s, 4, 1, axis=0)
    return 20 * np.log10(np.max(np.abs(o)) + 1e-12)


def limit_tp(s, ceil_db, W=192):
    lin = 10 ** (ceil_db / 20)
    o = resample_poly(s, 4, 1, axis=0)
    pk = np.abs(o).max(1) if o.ndim == 2 else np.abs(o)
    m = len(s)
    pks = pad_to(pk, 4 * m)[:4 * m].reshape(m, 4).max(1)
    req = np.minimum(1.0, lin / np.maximum(pks, 1e-12))
    g1 = minimum_filter1d(req, 2 * W + 1)
    g2 = uniform_filter1d(g1, 2 * W + 1)
    g2 = np.minimum(g2, req)
    return s * (g2[:, None] if s.ndim == 2 else g2), g2


def carve(x_st, act, depth=0.9, overall=0.3):
    """dip 1-4 kHz (~-20 dB) and the whole bus by ~3 dB wherever a voice is talking"""
    k = smooth_gate(act, 0.008, 0.10)
    band = sosfiltfilt(bq('band', [900, 4500], 2), x_st, axis=0)
    out = x_st - (depth * k)[:, None] * band
    out *= (1 - overall * k)[:, None]
    return out


def loud_of(x):
    """integrated loudness (LUFS) of a mono/stereo excerpt"""
    st = x if x.ndim == 2 else np.stack([x, x], 1)
    return pyln.Meter(SR).integrated_loudness(st)


DROP_LU_OVER_VO = 1.5      # the clip reads slightly louder than the narrator


def mix_all(T, S, MUS, P):
    END = T['END']
    n = nsamp(END)
    st = T['starts']
    vo = pad_to(T['voice'], n).copy()
    vo[nsamp(T['freeze']):] = 0
    # the narrator is silent from each drop start to the next cut (10 ms fade)
    for d in T['drops']:
        a, b = nsamp(d['start']), nsamp(st[d['shot'] + 1])
        f = nsamp(0.01)
        vo[a - f:a] *= np.linspace(1, 0, f)
        vo[a:b] = 0
    vo = hp(vo, 70, 2)
    vo = vo + 0.15 * bp(vo, 2500, 5500)          # presence lift for phone speakers
    vo, gr_v = compress(vo, -20, 2.5, 0.003, 0.1)
    act = voice_activity(vo)
    v_peak = np.max(np.abs(vo))
    v_rms = np.sqrt(np.mean(vo[act > 0.5] ** 2))
    L_vo = loud_of(vo[act > 0.5])
    # ---- meme drops bus (stereo, unmodified speed/pitch): loudness-matched DROP_LU_OVER_VO above the VO ----
    cx = CLIP['x']
    sp = cx[nsamp(CLIP['words'][0][0]):nsamp(CLIP['speech_end'])]
    L_clip = loud_of(sp)
    g_clip = 10 ** ((L_vo + DROP_LU_OVER_VO - L_clip) / 20)
    drops = np.zeros((n, 2))
    for d in T['drops']:
        add_at(drops, cx, d['start'], g_clip)
    act_d = voice_activity(drops.mean(1)) * (np.abs(drops).max(1) > 0)
    act_all = np.maximum(act, act_d)
    # ---- SFX bus ----
    sfx = np.zeros((n + nsamp(6), 2))
    rows = []
    for cid, key, t, gdb, mode, until in P:
        s = S[key]
        t_on = t - S['_pre'].get(key, 0.0)
        if mode == 'pk':
            g = v_peak * 10 ** (gdb / 20) / (np.max(np.abs(s)) + 1e-12)
        else:
            nzs = s[np.abs(s).max(1) > 1e-3 * np.abs(s).max()]
            g = v_rms * 10 ** (gdb / 20) / (np.sqrt(np.mean(nzs ** 2)) + 1e-12)
        if until is not None and until > t_on:
            L = nsamp(until - t_on)
            if L < len(s):
                s = s[:L].copy()
                f = min(L, nsamp(0.025))
                s[-f:] *= np.linspace(1, 0, f)[:, None]
        add_at(sfx, s, t_on, g)
        rows.append((cid, key, t_on, t, gdb, mode, g, len(s)))
    sfx = sfx[:n]
    sfx = carve(sfx, act_all)
    # ---- music bus: static voice pocket + sidechain duck (~6 dB under speech) ----
    mus = MUS[:n].copy()
    mus = mus - 0.3 * bp(mus, 1200, 4000, 2)
    mus = carve(mus, act, depth=0.6, overall=0.0)
    duck_ctl = smooth_gate(act, 0.015, 0.29)
    duck = 10 ** (-6 * duck_ctl / 20)
    mus_d = mus * duck[:, None]
    # reference: the S01-S05 music sits MUS_REL dB under the voice while talking
    spk = act > 0.5
    spk[nsamp(st[5]):] = False
    m_rms = np.sqrt(np.mean((mus_d[spk] ** 2).mean(1)))
    MUS_REL = -17.0
    mg = v_rms * 10 ** (MUS_REL / 20) / m_rms
    mus_d *= mg
    mus_d *= music_gate(T, n)[:, None]           # re-assert the mutes after the filters
    # ---- clean ending exactly at END (the held chord fades over the last 0.3 s) ----
    tail = np.ones(n)
    i0 = nsamp(END - 0.3)
    tail[i0:] = np.linspace(1, 0, n - i0) ** 2
    sfx *= tail[:, None]
    mus_d *= tail[:, None]
    voice_st = np.stack([vo, vo], 1)
    mix = voice_st + drops + mus_d + sfx
    # ---- master: loudness to -14 LUFS, true-peak limit ----
    meter = pyln.Meter(SR)
    gain = 1.0
    for it in range(8):
        L = meter.integrated_loudness(mix * gain)
        gain *= 10 ** ((-14.0 - L) / 20)
        lim, g2 = limit_tp(mix * gain, -1.7)
        L2 = meter.integrated_loudness(lim)
        if abs(L2 + 14.0) < 0.02:
            break
        gain *= 10 ** ((-14.0 - L2) / 20)
    out, g2 = limit_tp(mix * gain, -1.7)
    k = 0
    while tp_db(out) > -1.55 and k < 20:
        out *= 0.995
        k += 1
    out[-1] = 0
    gl = g2[:, None] * 0.995 ** k
    return dict(out=out, vo=voice_st * gain * gl, drops=drops * gain * gl, mus=mus_d * gain * gl,
                sfx=sfx * gain * gl, act=act, act_d=act_d, rows=rows, v_peak=v_peak, v_rms=v_rms, gain=gain,
                lim_g=g2, mg=mg, gr_v=gr_v, gate=tail, g_clip=g_clip, L_vo=L_vo, L_clip=L_clip)


# =====================================================================================================
# OUTPUTS + CHECKS
# =====================================================================================================
def all_words(T):
    """narrator words + drop words, in time order, running index i"""
    fs, fe = T['fs'], T['fe']
    W = [{'w': WORDS[i][0], 's': round(fs[i], 3), 'e': round(fe[i], 3), 'shot': SHOT_IDS[SHOT_OF[i]],
          'beat': BEAT_OF[i]} for i in range(NWORD)]
    for d in T['drops']:
        k = d['shot']
        for j, (s, e) in enumerate(d['words']):
            W.append({'w': CLIP_WORDS[j], 's': round(s, 3), 'e': round(e, 3), 'shot': SHOT_IDS[k],
                      'beat': len(BEATS[k]) + 1, 'drop': d['k']})
    W.sort(key=lambda w: w['s'])
    for i, w in enumerate(W):
        w['i'] = i
    return W


def meme_env(T):
    nf = int(round(T['END'] * FPS))
    env = np.zeros(nf)
    hop = CLIP['env_hop']
    for d in T['drops']:
        for f in range(nf):
            t = f / FPS
            if d['start'] <= t < d['end']:
                x = (t - d['start'] + 0.02) / hop           # 20 ms lead: the mouth opens just before the sound
                env[f] = float(np.interp(x, np.arange(len(CLIP['env'])), CLIP['env']))
    return {'fps': FPS, 'drops': [{'id': d['id'], 'start': round(d['start'], 3), 'end': round(d['end'], 3)}
                                  for d in T['drops']], 'env': [round(float(v), 3) for v in env]}


def write_outputs(T, C, MX):
    END = T['END']
    n = nsamp(END)
    out = MX['out']
    assert len(out) == n
    sf.write(ROOT + '/final_mix.wav', out.astype(np.float32), SR, subtype='PCM_24')
    sf.write(ROOT + '/narration_final.wav', (MX['vo'] + MX['drops']).astype(np.float32), SR, subtype='PCM_24')
    sf.write(ROOT + '/music_only.wav', MX['mus'].astype(np.float32), SR, subtype='PCM_24')
    sf.write(ROOT + '/sfx_only.wav', MX['sfx'].astype(np.float32), SR, subtype='PCM_24')
    json.dump(all_words(T), open(ROOT + '/words.json', 'w'), indent=0)
    shots = [{'id': s['id'], 'start': round(s['start'], 6), 'end': round(s['end'], 6), 'line': s['line']}
             for s in T['shots']]
    json.dump({'fps': FPS, 'end': round(END, 6), 'shots': shots}, open(ROOT + '/cuts.json', 'w'), indent=1,
              ensure_ascii=False)
    json.dump([{'id': c['id'], 't': c['t'], 'shot': c['shot']} for c in C], open(ROOT + '/cues.json', 'w'), indent=1)
    ME = meme_env(T)
    json.dump(ME, open(ROOT + '/meme_env.json', 'w'))
    fs = T['fs']
    with open(ROOT + '/SHOTLIST.md', 'w') as f:
        f.write('# SHOTLIST (audio timeline, generated by audio/build/build.py)\n\n')
        f.write(f'END = {END:.4f} s ({round(END * FPS)} frames @ {FPS} fps). Cuts are on the 1/30 s grid; beat, word '
                f'and SFX cues are exact times (snap them yourself). freeze = {T["freeze"]:.3f} (last word end + '
                f'0.15 s; hold that frame to END). Narration: one take, pauses tightened, 1.15x with pitch '
                f'preserved.\n\n')
        f.write('MEME DROPS (narrator silent, music muted; clip unmodified, trailing near-silence trimmed): ' +
                '; '.join(f'{d["id"]} {d["start"]:.3f}-{d["end"]:.3f} (yelled words ' +
                          ', '.join(f'{CLIP_WORDS[j]} {s:.2f}' for j, (s, e) in enumerate(d['words'])) + ')'
                          for d in T['drops']) +
                '. The clip has ~1.0 s of background/gasp before the "AH!": the yell starts at `dropK_w1`. Mouth '
                'open amount per frame: audio/meme_env.json (also `world.yell(g)`). Music is out from 60 ms '
                'before each drop to the next cut, and through all of S07.\n\n')
        f.write('Cue naming: `SNN` = cut; `sNN_bK` = beat K starts (first word); named cues from DIRECTION.md; '
                '`dropK`, `dropK_w1..w4`, `dropK_end`; `sfx_*` = where each sound effect starts; `freeze` = hold '
                'frame. words.json also holds the drop words (with "drop": K, caps).\n\n')
        f.write('| shot | start | end | dur | frames |\n|---|---|---|---|---|\n')
        for s in T['shots']:
            f.write(f'| {s["id"]} | {s["start"]:.3f} | {s["end"]:.3f} | {s["end"] - s["start"]:.3f} | '
                    f'{round(s["start"] * FPS)}-{round(s["end"] * FPS) - 1} |\n')
        f.write('\n')
        for k, s in enumerate(T['shots']):
            f.write(f'## {s["id"]}  {s["start"]:.3f} -> {s["end"]:.3f}  ({s["end"] - s["start"]:.3f} s, '
                    f'frames {round(s["start"] * FPS)}-{round(s["end"] * FPS) - 1})\n')
            f.write(f'> {s["line"]}\n\n')
            bl = BEATS[k]
            bs = [fs[i] for _, i, _ in bl]
            dd = [d for d in T['drops'] if d['shot'] == k]
            ends = bs[1:] + [dd[0]['start'] if dd else s['end']]
            f.write('Beats: ' + ' · '.join(f'b{b} {bs[j]:.3f} ({ends[j] - bs[j]:.2f} s)'
                                          for j, (b, i, q) in enumerate(bl)))
            if dd:
                f.write(f' · {dd[0]["id"]} {dd[0]["start"]:.3f} ({s["end"] - dd[0]["start"]:.2f} s incl. hold)')
            f.write('\n\n| cue | time | in-shot | frame | lands on |\n|---|---|---|---|---|\n')
            for c in C:
                if c['shot'] != s['id']:
                    continue
                f.write(f'| {c["id"]} | {c["t"]:.3f} | +{c["t"] - s["start"]:.3f} | {int(c["t"] * FPS)} | '
                        f'{lands_on(T, c)} |\n')
            f.write('\n')
        f.write('## Sound list (cue -> sound -> source)\n\n| cue | t | sound | level | source |\n|---|---|---|---|---|\n')
        for cid, key, t, gdb, mode, until in T['P']:
            f.write(f'| {cid} | {t:.3f} | {key} | {gdb:+d} dB {mode} | {SOURCE.get(key, "?")} |\n')
        f.write('\n## Music sections\n\n| section | start | end | source |\n|---|---|---|---|\n')
        for nm_, a, b, src in T['music_sections']:
            f.write(f'| {nm_} | {a:.3f} | {b:.3f} | {src} |\n')
    return ME


def lands_on(T, c):
    if c.get('idx') is not None:
        i = c['idx']
        if c['kind'] == 'beat':
            return 'beat: "' + ' '.join(w[0] for w in WORDS[i:i + 5]) + ' ..."'
        return f'word "{WORDS[i][0]}" (#{i}, {c["t"] - T["fs"][i]:+.3f})'
    t = c['t']
    if c['kind'] == 'cut':
        return 'cut'
    for d in T['drops']:
        if d['start'] - 1e-3 <= t <= d['end'] + 1e-3:
            if abs(t - d['start']) < 2e-3:
                return f'{c["kind"]}, meme clip start'
            if abs(t - d['end']) < 2e-3:
                return f'{c["kind"]}, meme clip end'
            for j, (s, e) in enumerate(d['words']):
                if s - 0.03 <= t <= e + 0.01:
                    return f'{c["kind"]}, meme word "{CLIP_WORDS[j]}" ({t - s:+.2f})'
            return f'{c["kind"]}, inside {d["id"]}'
    fs, fe = T['fs'], T['fe']
    hit = [i for i in range(NWORD) if fs[i] - 0.03 <= t <= fe[i] + 0.01]
    if hit:
        i = hit[-1]
        return f'{c["kind"]}, on "{WORDS[i][0]}" (#{i}, {t - fs[i]:+.2f} s from its onset)'
    prev = [i for i in range(NWORD) if fe[i] < t]
    return f'{c["kind"]}, gap after "{WORDS[prev[-1]][0]}" (#{prev[-1]}, +{t - fe[prev[-1]]:.2f})' if prev \
        else c['kind']


def run_checks(T, C, MX, P, S, ME):
    END = T['END']
    out = MX['out']
    st = T['starts']
    log('\n================ CHECKS ================')
    meter = pyln.Meter(SR)
    log(f'final_mix: integrated {meter.integrated_loudness(out):.2f} LUFS, true peak {tp_db(out):.2f} dBTP (4x), '
        f'samples {len(out)} = END {END} s -> {nsamp(END)} ({"OK" if len(out) == nsamp(END) else "MISMATCH"}), '
        f'duration {len(out) / SR:.4f} s, channels {out.shape[1]}')
    gl = 20 * np.log10(MX['lim_g'] + 1e-12)
    log(f'limiter: max GR {gl.min():.2f} dB, {np.mean(gl < -1) * 100:.2f}% samples >1 dB GR, '
        f'{np.mean(gl < -3) * 100:.2f}% >3 dB; voice comp max GR {np.min(MX["gr_v"]):.1f} dB; music gain '
        f'{20 * np.log10(MX["mg"]):.1f} dB')
    act = MX['act'] > 0.5
    vo = MX['vo'].mean(1)
    vrms = np.sqrt(np.mean(vo[act] ** 2))
    log(f'voice speech RMS {20 * np.log10(vrms):.1f} dBFS')
    mus = MX['mus'].mean(1)
    log('music RMS re voice RMS while talking, per shot (target -16..-18 under the voice):')
    for k, s in enumerate(T['shots']):
        i0, i1 = nsamp(s['start']), nsamp(s['end'])
        m = act[i0:i1]
        if m.sum() > 0:
            mr = np.sqrt(np.mean(mus[i0:i1][m] ** 2)) + 1e-12
            vr = np.sqrt(np.mean(vo[i0:i1][m] ** 2))
            log(f'  {s["id"]}: {20 * np.log10(mr / vr):6.1f} dB')
    # ---- drops ----
    log('\nMEME DROPS:')
    L_vo_mix = loud_of(MX['vo'][act])
    for d in T['drops']:
        a, b = nsamp(d['start']), nsamp(d['end'])
        ws0, we = nsamp(d['words'][0][0]), nsamp(d['speech_end'])
        m_rms = 20 * np.log10(np.sqrt(np.mean(MX['mus'][a:b] ** 2)) + 1e-12)
        m_pk = 20 * np.log10(np.max(np.abs(MX['mus'][a:b])) + 1e-12)
        v_pk = 20 * np.log10(np.max(np.abs(vo[a:nsamp(st[d['shot'] + 1])])) + 1e-12)
        Ld = loud_of(MX['drops'][ws0:we])
        Lm = loud_of(out[ws0:we])
        cpk = 20 * np.log10(np.max(np.abs(MX['drops'][a:b])) + 1e-12)
        lg = 20 * np.log10(MX['lim_g'][ws0:we].min() + 1e-12)
        log(f'  {d["id"]} {d["start"]:.3f}-{d["end"]:.3f} (speech end {d["speech_end"]:.3f}, next cut '
            f'{st[d["shot"] + 1]:.3f}): music in drop RMS {m_rms:.1f} dBFS / peak {m_pk:.1f} dBFS; narrator peak '
            f'{v_pk:.1f} dBFS; clip speech loudness {Ld:.1f} LUFS (mix {Lm:.1f}) vs VO speech {L_vo_mix:.1f} LUFS '
            f'-> {Ld - L_vo_mix:+.1f} LU; clip peak {cpk:.1f} dBFS; limiter max GR in clip {lg:.1f} dB')
    log(f'  clip gain {20 * np.log10(MX["g_clip"]):+.1f} dB (pre-master); words in clip: ' +
        ', '.join(f'{CLIP_WORDS[j]} {s:.3f}-{e:.3f}' for j, (s, e) in enumerate(CLIP['words'])) +
        f' [{CLIP["method"]}]')
    env = np.array(ME['env'])
    for d in T['drops']:
        f0, f1 = int(np.ceil(d['start'] * FPS)), int(d['end'] * FPS)
        e = env[f0:f1 + 1]
        wv = [env[int(round(s * FPS)) + 2] for s, _ in d['words']]
        gv = [env[int(round(((d['words'][j][1] + d['words'][j + 1][0]) / 2) * FPS))] for j in range(3)]
        log(f'  meme_env {d["id"]}: frames {f0}-{f1}, max {e.max():.2f}, words(+2f) {np.round(wv, 2).tolist()}, '
            f'gaps {np.round(gv, 2).tolist()}; non-zero outside drops: '
            f'{int(np.sum(env > 0)) - sum(int(np.sum(env[int(np.ceil(q["start"] * FPS)):int(q["end"] * FPS) + 1] > 0)) for q in T["drops"])}')
    # ---- shots + beats ----
    log('\nshot   start    end     dur   beats (id start dur)')
    short = []
    for k, s in enumerate(T['shots']):
        bl = BEATS[k]
        dd = [d for d in T['drops'] if d['shot'] == k]
        bs = [T['fs'][i] for _, i, _ in bl] + [dd[0]['start'] if dd else s['end']]
        items = []
        for j, (b, i, q) in enumerate(bl):
            d_ = bs[j + 1] - (bs[j] if j else s['start'])
            items.append(f'b{b} {bs[j]:.2f} {d_:.2f}{"!" if d_ < 0.6 else ""}')
            if d_ < 0.6:
                short.append((s['id'], b, round(d_, 3)))
        if dd:
            items.append(f'{dd[0]["id"]} {dd[0]["start"]:.2f} {s["end"] - dd[0]["start"]:.2f}')
        log(f'{s["id"]}  {s["start"]:7.3f} {s["end"]:7.3f} {s["end"] - s["start"]:5.2f}  ' + ' | '.join(items))
    log('beats shorter than 0.6 s (from the cut for b1): ' + (str(short) if short else 'none'))
    w = nsamp(0.5)
    nwin = int(np.ceil(len(out) / w))
    rms = [20 * np.log10(np.sqrt(np.mean(out[i * w:(i + 1) * w] ** 2)) + 1e-9) for i in range(nwin)]
    log('\nRMS dBFS per 0.5 s window (row = 10 s):')
    for r0 in range(0, nwin, 20):
        log(f'{r0 * 0.5:6.1f}s ' + ' '.join(f'{v:4.0f}' for v in rms[r0:r0 + 20]))
    log(f'0.5 s windows below -35 dBFS: {[(round(i * 0.5, 1), round(v, 1)) for i, v in enumerate(rms) if v < -35]}')
    w2 = nsamp(0.05)
    fine = [round(i * 0.05, 2) for i in range(len(out) // w2)
            if 20 * np.log10(np.sqrt(np.mean(out[i * w2:(i + 1) * w2] ** 2)) + 1e-9) < -50]
    log(f'50 ms windows below -50 dBFS: {fine}')
    log('\npayoff -> next cut:')
    for k, (nm_, fn, need) in sorted(PAYOFF.items()):
        t = fn(T['fs'], T['fe'])
        gap = st[k + 1] - t
        a, b = nsamp(t + 0.25), nsamp(st[k + 1])
        hr = 20 * np.log10(np.sqrt(np.mean(out[a:b] ** 2)) + 1e-12) if b > a else float('nan')
        log(f'  {nm_:18s} at {t:8.3f}  next cut {st[k + 1]:8.3f}  gap {gap:.3f} s (need {need}) '
            f'{"OK" if gap >= need - 1e-6 else "SHORT"}; mix RMS from +0.25 s to the cut {hr:.1f} dBFS')
    vpk = np.max(np.abs(vo))
    log('\nSFX in the master: peak re narration peak (dB), voice overlap %, and in the first 300 ms: sfx 1-4k energy '
        're voice 1-4k (dB, should be < -6 while talking)')
    vb = bp(vo, 1000, 4000)
    act_all = np.maximum(MX['act'], MX['act_d'])
    for cid, key, t_on, t, gdb, mode, g, L in sorted(MX['rows'], key=lambda r: r[2]):
        s = S[key][:L]
        i0 = max(0, nsamp(t_on))
        i1 = min(len(vo), i0 + len(s))
        alone = np.zeros((len(out), 2))
        add_at(alone, s, t_on, g * MX['gain'])
        alone = carve(alone[i0:i1], act_all[i0:i1]) * MX['gate'][i0:i1, None]
        pk = 20 * np.log10(np.max(np.abs(alone)) / vpk + 1e-12)
        ov = MX['act'][i0:i1].mean()
        j0 = max(i0, nsamp(t))
        j1 = min(i1, j0 + nsamp(0.3))
        a_ = bp(alone[j0 - i0:j1 - i0].mean(1), 1000, 4000)
        ev_ = np.mean(vb[j0:j1] ** 2)
        ratio = 10 * np.log10((np.mean(a_ ** 2) + 1e-14) / (ev_ + 1e-14)) if ev_ > 1e-9 else float('nan')
        log(f'  {cid:20s} {t:7.2f}  {gdb:+4.0f}{mode:>3s}  pk {pk:+6.1f}  ov {ov * 100:3.0f}%  band {ratio:+6.1f}')
    return rms


def alignment_energy_check(T):
    """per-word energy on the FINAL (sped) narration: no word on silence, no loud gaps"""
    vo = T['voice']
    db = env_db(vo, 240)
    fs, fe = T['fs'], T['fe']
    bad = []
    for i in range(NWORD):
        a, b = int(fs[i] * 200), max(int(fe[i] * 200), int(fs[i] * 200) + 1)
        if db[a:b].max() < -40:
            bad.append(('SILENT', WORDS[i][0], round(fs[i], 2)))
        if db[a:a + 6].max() < -45:
            bad.append(('QUIET_ONSET', WORDS[i][0], round(fs[i], 2), round(float(db[a:a + 6].max()), 1)))
        if i < NWORD - 1 and fs[i + 1] - fe[i] > 0.03:
            g = db[int(fe[i] * 200) + 1:int(fs[i + 1] * 200)]
            if len(g) and g.max() > -35:
                bad.append(('LOUDGAP', WORDS[i][0], WORDS[i + 1][0], round(fe[i], 2), round(float(g.max()), 1)))
    weak = []
    for k in range(NSHOT):
        for b, idx, q in BEATS[k]:
            a = int(fs[idx] * 200)
            pre = db[max(0, a - 8):a].mean() if a > 0 else -100
            post = db[a:a + 10].max()
            if post - pre < 10:
                weak.append((SHOT_IDS[k], b, WORDS[idx][0], round(float(pre), 1), round(float(post), 1)))
    log(f'\nper-word energy check on the final narration: {len(bad)} issues {bad}')
    log(f'beat-onset check (rise >= 10 dB from the 40 ms before): {len(weak)} weak {weak}')
    return bad, weak


def band_snr(T, MX):
    vb = bp(MX['vo'].mean(1), 1000, 4000)
    bb = bp((MX['mus'] + MX['sfx']).mean(1), 1000, 4000)
    act = MX['act'] > 0.5
    st = T['starts']
    log('\nvoice-band (1-4 kHz) speech-to-background ratio per shot during speech (dB), worst 100 ms window:')
    for k in range(NSHOT):
        i0, i1 = nsamp(st[k]), nsamp(T['shots'][k]['end'])
        m = act[i0:i1]
        ev = np.mean(vb[i0:i1][m] ** 2)
        eb = np.mean(bb[i0:i1][m] ** 2) + 1e-14
        worst, wt_ = 99, 0
        w = nsamp(0.1)
        for j in range(i0, i1 - w, w):
            if act[j:j + w].mean() > 0.8:
                r = 10 * np.log10(np.mean(vb[j:j + w] ** 2) / (np.mean(bb[j:j + w] ** 2) + 1e-14))
                if r < worst:
                    worst, wt_ = r, j / SR
        log(f'  {SHOT_IDS[k]}: {10 * np.log10(ev / eb):5.1f} dB   worst {worst:5.1f} dB at {wt_:.2f}')


def run_rest(T):
    prepare(T)
    S = make_sfx(T)
    log('sfx built: ' + ', '.join(k for k in S if not k.startswith('_')))
    MUS = build_music(T)
    P = placements(T, S)
    T['P'] = P
    C = build_cues(T, P, S)
    MX = mix_all(T, S, MUS, P)
    ME = write_outputs(T, C, MX)
    run_checks(T, C, MX, P, S, ME)
    alignment_energy_check(T)
    verify_speed_onsets(T)
    band_snr(T, MX)
    log('\ncues:')
    for c in C:
        if not c['id'].startswith('sfx_'):
            log(f'  {c["id"]:16s} {c["t"]:8.3f}  {c["shot"]}  {lands_on(T, c)}')


def main():
    realign = '--realign' in sys.argv
    T = stage_timeline(realign)
    log('\nGAPS (boundary, kind, natural final s, target final s, action), non-trivial boundaries:')
    for g in T['glog']:
        if g[1] != 'in' or g[4] not in ('cut',):
            log(f'  {NW[g[0]]:>16s} | {NW[g[0] + 1]:<16s} {g[1]:5s} {g[2]:.3f} -> {g[3]:.3f} {g[4]}')
    log('payoff hold extras (final s): ' + ', '.join(f'{NW[k]}: +{v:.3f}' for k, v in T['extra'].items()))
    log(f'END {T["END"]:.4f}  freeze {T["freeze"]:.3f}')
    for d in T['drops']:
        log(f'{d["id"]}: {d["start"]:.3f}-{d["end"]:.3f}  words ' +
            ' '.join(f'{CLIP_WORDS[j]}@{s:.2f}' for j, (s, e) in enumerate(d['words'])))
    for k in range(NSHOT):
        s = T['shots'][k]
        log(f'{s["id"]} {s["start"]:7.3f}-{s["end"]:7.3f} ({s["end"] - s["start"]:.2f}) ' +
            ' '.join(f'{WORDS[i][0]}@{T["fs"][i]:.2f}' for i in range(SHOT_FIRST[k], SHOT_LAST[k] + 1)))
    if '--timeline' in sys.argv:
        verify_speed_onsets(T)
        return
    run_rest(T)


if __name__ == '__main__':
    main()
