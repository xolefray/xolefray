

# =====================================================================================================
# 2-4. TIGHTEN, SPEED UP, TIMELINE
# =====================================================================================================
def find_seq(seq, start=0):
    for k in range(start, NWORD - len(seq) + 1):
        if NW[k:k + len(seq)] == seq:
            return k
    raise ValueError(seq)


def ws(word, shot, nth=0):
    """index of the nth occurrence of word inside shot index `shot`"""
    hits = [k for k in range(SHOT_FIRST[shot], SHOT_LAST[shot] + 1) if NW[k] == word]
    return hits[nth]


# ---- beats (brief): first words of each beat, per shot (b1 = first word of the shot)
BEAT_TXT = {
    0: ['you touch a doorknob', 'shocked'],
    1: ['so you being', 'slap a metal pole'],
    2: ['a bolt of lightning', 'kills power', 'a cop grabs you', 'launched'],
    3: ['swat pulls up', 'you raise your hands', 'fuck'],
    4: ['wait i know', 'you get hired', 'wool socks', 'touch a wire', 'free electricity', 'genius'],
    5: ['wait fuck', 'perfect'],
    6: ['so you put carpet', 'wrap yourself', 'and shuffle', 'your house catches fire', 'good'],
    7: ['one year later', 'they wheel you out', 'you tap the wire', 'boom', 'lightning hits the moon'],
    8: ['every phone', "you're floating", 'fucking genius'],
}


def parse_beats():
    out = {}
    for k in range(NSHOT):
        start, res = SHOT_FIRST[k], []
        for b, q in enumerate(BEAT_TXT[k], 1):
            toks = q.split()
            idx = find_seq(toks, start)
            assert SHOT_OF[idx] == k, (k, b, q)
            if q == 'fuck':
                assert idx == SHOT_LAST[k]
            res.append((b, idx, q))
            start = idx + 1
        assert res[0][1] == SHOT_FIRST[k], k
        out[k] = res
    return out


BEATS = parse_beats()
BEAT_OF = [0] * NWORD
for _k in range(NSHOT):
    for _b, _idx, _q in BEATS[_k]:
        for _j in range(_idx, SHOT_LAST[_k] + 1):
            BEAT_OF[_j] = _b


def beat_i(k, b):
    return BEATS[k][b - 1][1]


# named words
I_FUCK4 = beat_i(3, 3)                  # S04 "Fuck."
I_GENIUS5 = beat_i(4, 6)
I_PERFECT = beat_i(5, 2)
I_GOOD = beat_i(6, 5)
I_FGENIUS = beat_i(8, 3)                 # S09 "Fucking genius."
I_BOOM8 = beat_i(7, 4)
PUNCH = {I_FUCK4: 0.25, I_GENIUS5: 0.25, I_PERFECT: 0.25, I_GOOD: 0.26, I_FGENIUS: 0.26,
         SHOT_FIRST[4]: 0.30}     # room for the record scratch before "Wait — I know"
LEAD = 0.075        # b1 cuts land this far before the first word (0.06-0.09 window after snapping)


def boundary_class(i):
    """gap between word i and i+1 -> (kind, final target seconds)"""
    if (i + 1) in PUNCH:
        return 'punch', PUNCH[i + 1]
    if SHOT_OF[i + 1] != SHOT_OF[i]:
        return 'shot', 0.20
    tail = WORDS[i][2]
    if re.search(r'[.?!]', tail):
        return 'sent', 0.14
    if '—' in tail:
        return 'dash', 0.12
    return 'in', 0.08


def silence_runs(db, a, b, th=-46.0, minlen=4):
    f0, f1 = int(a * 100), int(b * 100)
    sil = db[f0:f1] < th
    runs, k = [], 0
    while k < len(sil):
        if sil[k]:
            j = k
            while j < len(sil) and sil[j]:
                j += 1
            if j - k >= minlen:
                runs.append(((f0 + k) / 100, (f0 + j) / 100))
            k = j
        else:
            k += 1
    return runs


def plan_gaps(W, db, extra_final):
    """For each word boundary decide an edit in ORIGINAL-speed time. extra_final: {boundary i: extra final s}.
    Returns sorted edits (pos, delta) (delta<0 delete [pos, pos-delta), delta>0 insert silence at pos) + log."""
    edits, glog = [], []
    for i in range(NWORD - 1):
        kind, tgt = boundary_class(i)
        tgt = tgt + extra_final.get(i, 0.0)
        tgt_pre = tgt * SPEED
        mid_a = (W[i]['s'] + W[i]['e']) / 2
        mid_b = (W[i + 1]['s'] + W[i + 1]['e']) / 2
        runs = silence_runs(db, max(mid_a, W[i]['e'] - 0.12), min(mid_b, W[i + 1]['s'] + 0.12))
        if not runs:
            if kind != 'in' or i in extra_final:
                p = (W[i]['e'] + W[i + 1]['s']) / 2
                edits.append((p, tgt_pre))
                glog.append((i, kind, 0.0, tgt, 'insert-nosil'))
            else:
                glog.append((i, kind, 0.0, tgt, 'nosil'))
            continue
        r0, r1 = max(runs, key=lambda r: r[1] - r[0])
        L = r1 - r0
        d = L - tgt_pre
        if d > 0.004:
            c0 = r0 + (L - d) / 2
            edits.append((c0, -d))
            glog.append((i, kind, L / SPEED, tgt, 'cut'))
        elif d < -0.004 and (kind != 'in' or i in extra_final):
            edits.append(((r0 + r1) / 2, -d))
            glog.append((i, kind, L / SPEED, tgt, 'insert'))
        else:
            glog.append((i, kind, L / SPEED, tgt, 'keep'))
    return sorted(edits), glog


def map_time(t, edits, lead_cut):
    """original-speed time -> final timeline seconds"""
    off = 0.0
    for p, d in edits:
        if d < 0:
            if t >= p - d:
                off += d
            elif t > p:
                off += (p - t)
        else:
            if t >= p:
                off += d
    return (t - lead_cut + off) / SPEED


def snap(t):
    return round(t * FPS) / FPS


def cut_before(t):
    """frame-grid cut 0.06-0.09 s before a word onset"""
    return np.floor((t - 0.06) * FPS + 1e-9) / FPS


# ---- payoff holds: (name, fn(fs, fe) -> payoff time, index of the word whose setup cut follows, need)
HOLDS = [
    ('fx_s03_bush', lambda fs, fe: fs[ws('bush', 2)] + 0.16, SHOT_FIRST[3], 0.5),        # bush crash
    ('fx_s04_sizzle', lambda fs, fe: fs[ws('van', 3)], I_FUCK4, 0.5),                    # van fry sizzle
    ('fx_s08_boom', lambda fs, fe: fs[I_BOOM8], beat_i(7, 5), 0.5),                      # the pinky BOOM
]


def stage_timeline(realign=False):
    decode()
    AL = align_all(force=realign)
    flags, arows = verify_alignment(AL)
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    PAD = 0.12
    x48 = np.concatenate([np.zeros(nsamp(PAD)), x48])
    W = [{'w': w['w'], 's': w['s'] + PAD, 'e': w['e'] + PAD} for w in AL['words']]
    db = env_db(x48)
    lead_cut = W[0]['s'] - LEAD * SPEED
    assert lead_cut >= 0
    extra = {}
    changed = True
    for it in range(30):
        edits, glog = plan_gaps(W, db, extra)
        fs = [map_time(W[i]['s'], edits, lead_cut) for i in range(NWORD)]
        fe = [map_time(W[i]['e'], edits, lead_cut) for i in range(NWORD)]
        starts = [0.0] + [cut_before(fs[SHOT_FIRST[k]]) for k in range(1, NSHOT)]
        changed = False
        for nm_, fn, ci, need in HOLDS:
            have = cut_before(fs[ci]) - fn(fs, fe)
            if have < need - 1e-6:
                extra[ci - 1] = extra.get(ci - 1, 0.0) + (need - have) + 0.01
                changed = True
        for k in range(1, NSHOT):          # keep the b1 lead inside 0.06-0.09
            lead = fs[SHOT_FIRST[k]] - starts[k]
            if lead > 0.0899:
                extra[SHOT_FIRST[k] - 1] = extra.get(SHOT_FIRST[k] - 1, 0.0) + (1 / FPS - lead + 0.06) + 0.002
                changed = True
        if not changed:
            break
    assert not changed, 'timeline did not converge'
    freeze = fe[-1] + 1.0
    END = snap(fe[-1] + 1.4)
    # ---- render the tightened audio (cuts only inside silence, 5 ms crossfades) ----
    N = 240
    pos = nsamp(lead_cut)
    y = []
    for p, d in edits:
        ps = int(round(p * SR))
        ds = int(round(abs(d) * SR))
        if d < 0:
            y.append(x48[pos:ps])
            fo = np.linspace(1, 0, N)
            y.append(x48[ps:ps + N] * fo + x48[ps + ds:ps + ds + N] * (1 - fo))
            pos = ps + ds + N
        else:
            y.append(x48[pos:ps])
            y.append(np.zeros(ds))
            pos = ps
    y.append(x48[pos:])
    y = np.concatenate(y)
    sf.write(TMP + '/tight48.wav', y.astype(np.float32), SR, subtype='FLOAT')
    # pitch-preserving speed change (WSOLA); asetrate would raise the pitch
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', TMP + '/tight48.wav', '-af',
                    f'atempo={SPEED}', '-c:a', 'pcm_f32le', TMP + '/speed48.wav'], check=True)
    ys, _ = sf.read(TMP + '/speed48.wav', dtype='float64')
    # lag of the atempo output vs the ideal t/SPEED mapping, measured on 10 ms energy envelopes in 4 s windows
    ref = resample_poly(y, 10, 13) if abs(SPEED - 1.3) < 1e-9 else resample_poly(y, 100, int(round(SPEED * 100)))
    ea, eb = env_db(ys, 96), env_db(ref, 96)        # 2 ms hops
    lags = []
    for a0 in np.arange(1.0, len(ref) / SR - 4, 4.0):
        i0, i1 = int(a0 * 500), int((a0 + 4) * 500)
        A, B = np.maximum(ea[i0:i1], -60), np.maximum(eb[i0:i1], -60)
        best = max(range(-25, 26), key=lambda L_: np.dot(A - A.mean(), np.roll(B, L_) - B.mean()))
        lags.append(best * 2)
    log(f'\nspeed-up (atempo {SPEED}): len {len(ys)} vs expected {len(y) / SPEED:.0f}; local lag vs ideal mapping '
        f'(ms, +: atempo later) per 4 s window: {lags}')
    # word ends on the final voice: extend through audible tails (5 ms env > -40 dB) up to the next onset
    db5 = env_db(ys, 240)
    for i in range(NWORD):
        lim = int((fs[i + 1] if i + 1 < NWORD else freeze) * 200) - 1
        j = int(fe[i] * 200)
        while j < min(lim, len(db5)) and db5[j] > -40:
            j += 1
        fe[i] = max(fe[i], j / 200)
    shots = [{'id': SHOT_IDS[k], 'start': starts[k], 'end': starts[k + 1] if k < NSHOT - 1 else END,
              'line': SHOT_LINE[k]} for k in range(NSHOT)]
    return dict(AL=AL, W=W, fs=fs, fe=fe, edits=edits, glog=glog, extra=extra, starts=starts, END=END,
                freeze=freeze, shots=shots, voice=ys, flags=flags, arows=arows, lead_cut=lead_cut, lags=lags)
