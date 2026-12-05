#!/usr/bin/env python3
""""In This Town, Every Chest Has a 1-in-137,500 Pirate Token" -- complete audio build.

narration_raw.mp3 -> segment-wise pocketsphinx alignment (one segment per shot), pause tightening on the
original-speed take, 1.3x speed+pitch, synthesised SFX + music (sound palette and music PORTED VERBATIM from the
series' earlier film "In This Town, Every Lie Makes You Float Higher" = ref/film6/audio_build.py; new sounds only
where film 6 had nothing), ducking/carving mix, master, and the timing contract for the picture
(words.json / cuts.json / cues.json / SHOTLIST.md).

    python3 <project root>/audio/build/build.py            # full rebuild (alignment cached in audio/work)
    python3 <project root>/audio/build/build.py --realign  # also redo the alignment
    python3 <project root>/audio/build/build.py --timeline # alignment + timeline only

Everything is synthesised with numpy/scipy (no samples, no network). Work files live in audio/work.
"""
import json, os, re, sys, subprocess
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly, lfilter
from scipy.ndimage import minimum_filter1d, uniform_filter1d, maximum_filter1d
import pyloudnorm as pyln

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # <project>/audio
BRIEFS = os.path.join(os.path.dirname(ROOT), 'briefs')
TMP = ROOT + '/work'
SFXD = TMP + '/sfx'
for d in (TMP, SFXD):
    os.makedirs(d, exist_ok=True)
SPEED = 1.3
FPS = 30
rng = np.random.default_rng(2026)          # film 6's seed (its sounds draw from this global generator)


def log(*a):
    print(*a, flush=True)


# =====================================================================================================
# 0. SCRIPT (BIBLE section 4), tokens, shots
# =====================================================================================================
# what the take actually says for the odds (free recognition: "one in one hundred thirty seven thousand five
# hundred"); written as words for the aligner and for words.json
NUMBER_SPOKEN = 'one in one hundred thirty seven thousand five hundred'


def expand(txt):
    return txt.replace('one-in-137,500', NUMBER_SPOKEN)


def read_script():
    txt = open(BRIEFS + '/BIBLE.md', encoding='utf-8').read()
    s = txt.split('```text')[1].split('```')[0].strip()
    paras = [expand(p.strip()) for p in s.split('\n\n')]
    assert len(paras) == 8, len(paras)
    # 10 shots: paragraph 6 splits at "Finally,", paragraph 7 at "Pop."
    p6a, p6b = paras[5].split(' Finally, ')
    p7a, p7b = paras[6].split(' Pop. ')
    shots = paras[:5] + [p6a, 'Finally, ' + p6b, p7a, 'Pop. ' + p7b, paras[7]]
    assert len(shots) == 10
    return shots


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace('’', "'").replace('-', '')).strip("'")


def tokenize(p):
    """-> list of (display_word, norm_word, trailing_punct)."""
    p = expand(p).replace('—', '— ').replace('...', '... ')
    out = []
    for raw in p.split():
        raw = raw.replace('’', "'")
        n = norm(raw)
        if not n:
            continue
        core = re.sub(r"^[^A-Za-z]+", '', raw)
        disp = re.sub(r"[^A-Za-z'\-]", '', core).strip("'-")
        m = re.match(r"[A-Za-z'\-]+", core)
        tail = core[m.end():] if m else ''
        out.append((disp, n, tail))
    return out


PARAS = read_script()            # one alignment segment per shot
NPARA = len(PARAS)
TOK = [tokenize(p) for p in PARAS]
WORDS, PARA_OF = [], []
for pi, tk in enumerate(TOK):
    for t in tk:
        WORDS.append(t)
        PARA_OF.append(pi)
NWORD = len(WORDS)
NW = [w[1] for w in WORDS]
PARA_FIRST = [PARA_OF.index(k) for k in range(NPARA)]
PARA_LAST = [len(PARA_OF) - 1 - PARA_OF[::-1].index(k) for k in range(NPARA)]
SHOT_PARAS = [[p] for p in range(NPARA)]
NSHOT = len(SHOT_PARAS)
assert NSHOT == 10
SHOT_OF = list(PARA_OF)
SHOT_FIRST = list(PARA_FIRST)
SHOT_LAST = list(PARA_LAST)
SHOT_IDS = ['S%02d' % (k + 1) for k in range(NSHOT)]
SHOT_LINE = list(PARAS)

# =====================================================================================================
# 1. DECODE + FORCED ALIGNMENT (pocketsphinx, segment by segment)
# =====================================================================================================
EXTRA_DICT = {
    # all in cmudict, pinned so a dictionary change cannot break the build
    'milo': 'M AY L OW', 'kevin': 'K EH V IH N', 'bandana': 'B AE N D AE N AH', 'squad': 'S K W AA D',
    'skyscrapers': 'S K AY S K R EY P ER Z', 'leftover': 'L EH F T OW V ER', 'teammate': 'T IY M EY T',
    'grandma': 'G R AE N D M AA',
}


def decode():
    if not os.path.exists(TMP + '/narr48.wav'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ROOT + '/narration_raw.mp3', '-ar', '48000',
                        '-ac', '1', '-c:a', 'pcm_f32le', TMP + '/narr48.wav'], check=True)
    if not os.path.exists(TMP + '/narr16.wav'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ROOT + '/narration_raw.mp3', '-ar', '16000',
                        '-ac', '1', '-c:a', 'pcm_s16le', TMP + '/narr16.wav'], check=True)


def env_db(x, hop=480):
    n = len(x) // hop
    return 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)


def make_decoder(lm=False):
    from pocketsphinx import Decoder
    if lm:
        return Decoder(samprate=16000, loglevel='FATAL')
    d = Decoder(samprate=16000, lm=None, bestpath=False, loglevel='FATAL')
    for w, ph in EXTRA_DICT.items():
        if d.lookup_word(w) is None:
            d.add_word(w, ph, True)
    return d


def sphinx_align(x16, words, a, b):
    d = make_decoder()
    d.set_align_text(' '.join(words))
    seg = x16[int(a * 16000):int(b * 16000)]
    d.start_utt()
    d.process_raw(seg.tobytes(), full_utt=True)
    d.end_utt()
    out = []
    for s in d.seg():
        if s.word in ('<s>', '</s>', '<sil>', '(NULL)', '[NOISE]') or s.word.startswith('+'):
            continue
        out.append([a + s.start_frame / 100.0, a + (s.end_frame + 1) / 100.0])
    return out


def sphinx_recognise(x16, a, b):
    """free recognition (default LM) of one segment: a sanity check that the take says the script"""
    d = make_decoder(lm=True)
    seg = x16[int(a * 16000):int(b * 16000)]
    d.start_utt()
    d.process_raw(seg.tobytes(), full_utt=True)
    d.end_utt()
    h = d.hyp()
    return h.hypstr if h else ''


def syllables(w):
    return max(1, len(re.findall(r'[aeiouy]+', w)))


def fallback_para(db, words, a, b):
    """energy phrase segmentation + syllable-proportional timing inside each phrase"""
    f0, f1 = int(a * 100), int(b * 100)
    loud = db[f0:f1] > -45
    idx = np.where(loud)[0]
    runs, s = [], idx[0]
    for j in range(1, len(idx)):
        if idx[j] - idx[j - 1] > 12:
            runs.append((s, idx[j - 1] + 1))
            s = idx[j]
    runs.append((s, idx[-1] + 1))
    syl = np.array([syllables(w) for w in words], float)
    tot = sum(r1 - r0 for r0, r1 in runs)
    c = np.concatenate([[0], np.cumsum(syl)]) / syl.sum() * tot

    def at(v):
        acc = 0
        for r0, r1 in runs:
            if v <= acc + (r1 - r0) + 1e-9:
                return (f0 + r0 + v - acc) / 100
            acc += r1 - r0
        return (f0 + runs[-1][1]) / 100
    return [[at(c[i]), at(c[i + 1])] for i in range(len(words))]


def longest_silence_mid(db, e, s, th=-50):
    f0, f1 = int(e * 100) - 10, int(s * 100) + 10
    sil = db[f0:f1] < th
    best, k0 = (0, 0, 0), None
    for j in range(len(sil) + 1):
        if j < len(sil) and sil[j]:
            k0 = j if k0 is None else k0
        elif k0 is not None:
            if j - k0 > best[0]:
                best = (j - k0, k0, j)
            k0 = None
    return (f0 + (best[1] + best[2]) / 2) / 100 if best[0] else (e + s) / 2


def align_all(force=False):
    cache = TMP + '/words_orig.json'
    if os.path.exists(cache) and not force:
        return json.load(open(cache))
    x16, _ = sf.read(TMP + '/narr16.wav', dtype='int16')
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    dur = len(x16) / 16000
    # pass A: global alignment, only used to locate the 9 segment gaps (= the long pauses between shots)
    g = sphinx_align(x16, NW, 0, dur)
    log(f'global alignment: {len(g)} / {NWORD} words')
    assert len(g) == NWORD, (len(g), NWORD)
    bnd = [0.0]
    for k in range(NPARA - 1):
        bnd.append(longest_silence_mid(db, g[PARA_LAST[k]][1], g[PARA_FIRST[k + 1]][0]))
    bnd.append(dur)
    res, method, hyps = [], [], []
    for k in range(NPARA):
        ws_ = NW[PARA_FIRST[k]:PARA_LAST[k] + 1]
        why = ''
        try:
            a = sphinx_align(x16, ws_, bnd[k], bnd[k + 1])
            ok = len(a) == len(ws_)
            why = '' if ok else f'{len(a)} words'
        except Exception as ex:          # noqa
            ok, why = False, str(ex)
        if ok:
            f0, f1 = int(bnd[k] * 100), int(bnd[k + 1] * 100)
            li = np.where(db[f0:f1] > -45)[0]
            ls, le = (f0 + li[0]) / 100, (f0 + li[-1] + 1) / 100
            ok = abs(a[0][0] - ls) < 0.12 and abs(a[-1][1] - le) < 0.12
            why = '' if ok else f'edges {a[0][0] - ls:+.2f} {a[-1][1] - le:+.2f}'
            ok = ok and all(a[i][1] > a[i][0] for i in range(len(a))) and \
                all(a[i + 1][0] >= a[i][0] for i in range(len(a) - 1))
        if not ok:
            a = fallback_para(db, ws_, bnd[k], bnd[k + 1])
            method.append('fallback(' + why + ')')
        else:
            method.append('sphinx')
        res.extend(a)
        hyps.append(sphinx_recognise(x16, bnd[k], bnd[k + 1]))
    # refine onsets/offsets against a 5 ms energy envelope
    db5 = env_db(x48, 240)
    for i in range(NWORD):
        s, e = res[i]
        f = int(round(s * 200))
        lim = int((s + 0.4 * (e - s)) * 200)
        if db5[f] < -50:
            j = f
            while j < lim and db5[j] < -50:
                j += 1
            res[i][0] = j / 200
        f, lim = int(round(res[i][0] * 200)), int((s + 0.3 * (e - s)) * 200)
        dips = [j for j in range(f, lim) if db5[j] < -60]
        if dips and db5[f:dips[-1] + 1].max() < -40:
            res[i][0] = (dips[-1] + 1) / 200
        f = int(e * 200) - 1
        if db5[f] < -72:
            j = f
            while j > int(res[i][0] * 200) and db5[j] < -70:
                j -= 1
            res[i][1] = (j + 1) / 200
        prv = res[i - 1][1] if i > 0 else 0.0
        j = int(round(res[i][0] * 200)) - 1
        if j > int(prv * 200) and db5[j] > -50:
            while j - 1 > int(prv * 200) and db5[j - 1] > -50:
                j -= 1
            res[i][0] = j / 200
        nxt = res[i + 1][0] if i + 1 < NWORD else len(db5) / 200
        j = int(res[i][1] * 200)
        if j < len(db5) and db5[j] > -40:
            while j < int(nxt * 200) - 2 and db5[j] > -45:
                j += 1
            res[i][1] = j / 200
    out = {'bnd': bnd, 'method': method, 'hyps': hyps,
           'words': [{'w': NW[i], 's': res[i][0], 'e': res[i][1]} for i in range(NWORD)], 'global': g}
    json.dump(out, open(cache, 'w'), indent=0)
    return out


def verify_alignment(AL):
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    W = AL['words']
    log('\n=== ALIGNMENT (original-speed times; on = max dB first 80 ms; flags: QUIET word body < -40 dB, '
        'LOUDGAP gap > 40 ms with energy > -35 dB, G = disagreement with the global pass) ===')
    flags = []
    rows = []
    for k in range(NPARA):
        a, b = AL['bnd'][k], AL['bnd'][k + 1]
        f0, f1 = int(a * 100), int(b * 100)
        li = np.where(db[f0:f1] > -45)[0]
        ls, le = (f0 + li[0]) / 100, (f0 + li[-1] + 1) / 100
        i0, i1 = PARA_FIRST[k], PARA_LAST[k]
        log(f'-- {SHOT_IDS[k]} [{AL["method"][k]}] audio {ls:.2f}-{le:.2f}  first "{W[i0]["w"]}" {W[i0]["s"]:.2f} '
            f'(d{W[i0]["s"] - ls:+.2f})  last "{W[i1]["w"]}" {W[i1]["e"]:.2f} (d{W[i1]["e"] - le:+.2f})')
        log(f'   heard (free ASR): "{AL["hyps"][k]}"')
        line = []
        nfl = 0
        for i in range(i0, i1 + 1):
            s, e = W[i]['s'], W[i]['e']
            on = db[int(s * 100):int(s * 100) + 8].max()
            body = db[int(s * 100):max(int(e * 100), int(s * 100) + 1)].max()
            gd = AL['global'][i][0] - s
            fl = ''
            if body < -40:
                fl += '!QUIET'
            if i < i1:
                gs, ge = e, W[i + 1]['s']
                if ge - gs > 0.04 and db[int(gs * 100) + 1:int(ge * 100)].max(initial=-200) > -35:
                    fl += '!LOUDGAP%.2f' % (ge - gs)
            if abs(gd) > 0.10:
                fl += f'!G{gd:+.2f}'
            if fl:
                flags.append((W[i]['w'], round(s, 2), fl))
                nfl += 1
            line.append(f'{W[i]["w"]}[{s:.2f}-{e:.2f} {on:.0f}dB{fl}]')
        for j in range(0, len(line), 6):
            log('   ' + ' '.join(line[j:j + 6]))
        rows.append((SHOT_IDS[k], AL['method'][k], i1 - i0 + 1, round(W[i0]['s'] - ls, 2), round(W[i1]['e'] - le, 2),
                     nfl))
    log('\nalignment verification table: shot | method | words | first-onset vs energy onset | last-offset vs energy '
        'offset | flagged words')
    for r in rows:
        log('   %s | %s | %d | %+.2f | %+.2f | %d' % r)
    log(f'alignment flags: {len(flags)} {flags}')
    return flags, rows


# =====================================================================================================
# 2-4. TIGHTEN, SPEED UP, TIMELINE
# =====================================================================================================
def find_seq(seq, start=0):
    for k in range(start, NWORD - len(seq) + 1):
        if NW[k:k + len(seq)] == seq:
            return k
    raise ValueError(seq)


def wi(word, nth=0, after=0):
    hits = [k for k in range(after, NWORD) if NW[k] == word]
    return hits[nth]


def ws(word, shot, nth=0):
    """index of the nth occurrence of word inside shot index `shot`"""
    hits = [k for k in range(SHOT_FIRST[shot], SHOT_LAST[shot] + 1) if NW[k] == word]
    return hits[nth]


# named comedic beats: pause (final-timeline seconds) BEFORE these words
I_NOTHING = ws('nothing', 5)
I_POP = SHOT_FIRST[8]
I_BLOCKED = find_seq(['and', 'my', 'squad', 'blocked'])
PUNCH = {I_NOTHING: 0.26, I_POP: 0.26, I_BLOCKED: 0.26}
HOLE = 0.20          # S08 -> S09: exactly 0.2 s of dead silence (all buses) right before "Pop."
HOLE_GUARD = 0.012   # the hole ends 12 ms before the aligned onset of "Pop" (plosive burst may start early)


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
        return 'dash', 0.14
    return 'in', 0.08


def silence_runs(db, a, b, th=-50.0, minlen=4):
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


def parse_beats():
    """DIRECTION.md: '- **b<k>** "quoted narration" — ...' (or no quote = the shot's first word)."""
    txt = open(BRIEFS + '/DIRECTION.md', encoding='utf-8').read()
    parts = re.split(r'\n### S(\d\d) ', txt)
    beats = {}
    for j in range(1, len(parts), 2):
        k = int(parts[j]) - 1
        body = parts[j + 1].split('\n## ')[0]
        lst = []
        for m in re.finditer(r'^- \*\*b(\d+)\*\*(?: "(.*?)" —| —)', body, re.M):
            q = m.group(2)
            if q is None:
                q = SHOT_LINE[k]
            toks = [t[1] for t in tokenize(q)]
            lst.append((int(m.group(1)), q, toks))
        beats[k] = lst
    out = {}
    for k in range(NSHOT):
        start = SHOT_FIRST[k]
        res = []
        for b, q, toks in beats[k]:
            idx = find_seq(toks[:3], start)
            assert SHOT_OF[idx] == k, (k, b, toks[:3])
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


def beat_t(fs, k, b):
    return fs[BEATS[k][b - 1][1]]


# ---- payoff sounds at the ends of shots: shot index -> (cue id, fn(fs, fe) -> payoff time, required gap to cut)
def t_leave3(fs, fe):
    return fe[ws('party', 6)] + 0.10


def t_bonk(fs, fe):
    return fe[ws('storm', 7)] + 0.10


PAYOFF = {
    2: ('s03_paid', lambda fs, fe: fs[ws('paid', 2)], 0.6),                    # marker scribble on "paid"
    3: ('s04_slam', lambda fs, fe: fe[ws('odds', 3)] + 0.10, 0.6),            # door slam
    4: ('s05_crunch', lambda fs, fe: fe[ws('rocks', 4)] + 0.04, 0.6),         # rock crunch
    5: ('s06_b3', lambda fs, fe: fs[ws('nothing', 5)], 1.0),                  # "Nothing." silence beat >= 1 s
    6: ('s07_leave3', t_leave3, 1.0),                                          # last bloop + ~0.8 s Milo alone
    7: ('s08_bonk', t_bonk, 0.6),                                              # bonk, then the 0.2 s hole
    8: ('s09_token', lambda fs, fe: fs[ws('pirate', 8)], 0.9),                # choir >= 0.9 s before the S10 cut
}


def stage_timeline(realign=False):
    decode()
    AL = align_all(force=realign)
    flags, arows = verify_alignment(AL)
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    PAD = 0.05
    x48 = np.concatenate([np.zeros(nsamp(PAD)), x48])
    W = [{'w': w['w'], 's': w['s'] + PAD, 'e': w['e'] + PAD} for w in AL['words']]
    db = env_db(x48)
    lead_cut = W[0]['s'] - 0.03 * SPEED
    assert lead_cut >= 0
    extra = {}
    changed = True
    for it in range(16):
        edits, glog = plan_gaps(W, db, extra)
        fs = [map_time(W[i]['s'], edits, lead_cut) for i in range(NWORD)]
        fe = [map_time(W[i]['e'], edits, lead_cut) for i in range(NWORD)]
        starts = [0.0] + [snap(fs[SHOT_FIRST[k]] - 0.07) for k in range(1, NSHOT)]
        changed = False
        for k, (nm_, fn, need) in PAYOFF.items():
            have = starts[k + 1] - fn(fs, fe)
            if have < need - 1e-6:
                extra[SHOT_LAST[k]] = extra.get(SHOT_LAST[k], 0.0) + (need - have) + 0.012
                changed = True
        if not changed:
            break
    assert not changed, 'payoff holds did not converge'
    freeze = fe[-1] + 0.15
    END = snap(freeze + 1.4)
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
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', TMP + '/tight48.wav', '-af',
                    'asetrate=48000*1.3,aresample=48000', '-c:a', 'pcm_f32le', TMP + '/speed48.wav'], check=True)
    ys, _ = sf.read(TMP + '/speed48.wav', dtype='float64')
    ref = resample_poly(y, 10, 13)
    a0 = int(10 * SR)
    cc = fftconvolve(ys[a0:a0 + SR * 4], ref[a0:a0 + SR * 4][::-1])
    lag = int(np.argmax(cc)) - (SR * 4 - 1)
    log(f'\nspeed-up: ffmpeg len {len(ys)} vs expected {len(y) / SPEED:.0f}; lag vs polyphase {lag} samples')
    if lag != 0:
        ys = np.roll(ys, -lag)
    shots = [{'id': SHOT_IDS[k], 'start': starts[k], 'end': starts[k + 1] if k < NSHOT - 1 else END,
              'line': SHOT_LINE[k]} for k in range(NSHOT)]
    return dict(AL=AL, W=W, fs=fs, fe=fe, edits=edits, glog=glog, extra=extra, starts=starts, END=END,
                freeze=freeze, shots=shots, voice=ys, flags=flags, arows=arows, lead_cut=lead_cut)



# ===================== FILM 6 (ref/film6/audio_build.py) VERBATIM: DSP helpers, lines 368-512 =====================
# =====================================================================================================
# DSP helpers
# =====================================================================================================
def tt(dur):
    return np.arange(int(round(dur * SR))) / SR


def nsamp(dur):
    return int(round(dur * SR))


def bq(kind, f, order=2):
    return butter(order, f, btype=kind, fs=SR, output='sos')


def hp(s, f, o=2):
    return sosfilt(bq('high', f, o), s, axis=0)


def lp(s, f, o=2):
    return sosfilt(bq('low', f, o), s, axis=0)


def bp(s, lo, hi, o=2):
    return sosfilt(bq('band', [lo, hi], o), s, axis=0)


def wn(dur):
    return rng.standard_normal(nsamp(dur))


def adsr(n, a=0.005, r=0.02, hold=None):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    na, nr = min(na, n), min(nr, n)
    e[:na] *= np.linspace(0, 1, na) ** 1.5
    e[n - nr:] *= np.linspace(1, 0, nr) ** 1.5
    return e


def expdec(n, tau):
    return np.exp(-np.arange(n) / SR / tau)


def osc_phase(freq):
    """freq array (Hz) -> phase (radians)"""
    return 2 * np.pi * np.cumsum(freq) / SR


def peaknorm(s, p=1.0):
    return s / (np.max(np.abs(s)) + 1e-12) * p


def pad_to(s, n):
    if len(s) >= n:
        return s[:n]
    return np.concatenate([s, np.zeros((n - len(s),) + s.shape[1:])])


def add_at(buf, s, t, gain=1.0):
    i = int(round(t * SR))
    if i < 0:
        s = s[-i:]
        i = 0
    n = min(len(s), len(buf) - i)
    if n > 0:
        buf[i:i + n] += gain * s[:n]


def bl_saw(freq, n_harm_max=40, fmax=9000.0):
    """band-limited sawtooth with time-varying freq (array) by additive synthesis"""
    ph = osc_phase(freq)
    f0 = float(np.max(freq))
    nh = int(max(1, min(n_harm_max, fmax // max(f0, 1))))
    s = np.zeros_like(ph)
    for h in range(1, nh + 1):
        s += np.sin(h * ph) / h
    return s * (2 / np.pi)


def bl_square(freq, n_harm_max=25, fmax=8000.0):
    ph = osc_phase(freq)
    f0 = float(np.max(freq))
    nh = int(max(1, min(n_harm_max, fmax // max(f0, 1))))
    s = np.zeros_like(ph)
    for h in range(1, nh + 1, 2):
        s += np.sin(h * ph) / h
    return s * (4 / np.pi)


_IR_CACHE = {}


def room_ir(rt=0.5, dur=None, bright=6000, pre=0.008, stereo=False, seed=0):
    key = (rt, dur, bright, pre, stereo, seed)
    if key in _IR_CACHE:
        return _IR_CACHE[key]
    dur = dur or rt * 1.2
    r = np.random.default_rng(seed)
    n = nsamp(dur)
    ch = 2 if stereo else 1
    ir = r.standard_normal((n, ch)) * np.exp(-np.arange(n) / SR / (rt / 6.9))[:, None]
    ir = lp(ir, bright)
    ir = np.concatenate([np.zeros((nsamp(pre), ch)), ir])
    ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    ir = ir if stereo else ir[:, 0]
    _IR_CACHE[key] = ir
    return ir


def reverb(s, rt=0.5, wet=0.2, bright=6000, pre=0.008, seed=0):
    ir = room_ir(rt, None, bright, pre, False, seed)
    w = fftconvolve(s, ir)
    out = np.zeros(len(w))
    out[:len(s)] += s
    return out + wet * w


def pluck_ks(f, dur, damp=0.996, bright=0.5, amp=1.0, seed=0):
    """Karplus-Strong plucked string via lfilter comb (fast). damp: loop gain; bright: excitation brightness"""
    n = nsamp(dur)
    L = SR / f
    Li = int(L)
    frac = L - Li
    r = np.random.default_rng(seed)
    exc = r.uniform(-1, 1, Li + 1)
    exc = lfilter([bright, 1 - bright], [1], exc)       # soften excitation
    x = np.zeros(n)
    x[:len(exc)] = exc[:n]
    # y[n] = x[n] + damp*(w0*y[n-Li] + w1*y[n-Li-1]); the 2-tap average is the loop low-pass, the tap
    # weights also approximate the fractional delay (w1 grows with frac)
    w1 = 0.5 * (0.5 + frac) if frac < 0.5 else 0.5 + 0.5 * (frac - 0.5)
    w1 = min(max(w1, 0.25), 0.75)
    a = np.zeros(Li + 2)
    a[0] = 1
    a[Li] = -damp * (1 - w1)
    a[Li + 1] = -damp * w1
    y = lfilter([1.0], a, x)
    y *= adsr(n, 0.001, 0.03)
    return amp * y / (np.max(np.abs(y)) + 1e-9)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ===================== FILM 6 VERBATIM: sound-design primitives, lines 633-772 =====================
# =====================================================================================================
# 6. SOUND DESIGN  (every function returns mono or (n,2) stereo float arrays at SR, peak ~1)
# =====================================================================================================
def pan_st(s, p):
    """constant-power pan, p in [-1, 1] scalar or array"""
    if s.ndim == 2:
        return s
    p = np.asarray(p, float)
    a = (p + 1) * np.pi / 4
    return np.stack([s * np.cos(a), s * np.sin(a)], axis=1) * np.sqrt(2)


def modes(freqs, amps, taus, dur, detune=0.0, pitch_env=None):
    """sum of decaying sinusoidal modes (metal, wood, bells). pitch_env: multiplier array or None"""
    t = tt(dur)
    out = np.zeros(len(t))
    pe = np.ones(len(t)) if pitch_env is None else pitch_env
    for f, a, tau in zip(freqs, amps, taus):
        ph = osc_phase(f * pe * (1 + detune * rng.uniform(-1, 1)))
        out += a * np.sin(ph + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    return out


def click(dur=0.004, lo=2000, hi=12000, tau=0.0008):
    n = nsamp(dur)
    c = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / tau)
    return bp(c, lo, min(hi, 23000))


def noise_sweep(dur, f0, f1, q=1.5, curve=1.0, seed=None):
    """noise through a band-pass whose centre moves f0->f1 (processed in short blocks)"""
    n = nsamp(dur)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    B = 960
    zi = None
    for b0 in range(0, n, B):
        fr = (b0 / max(1, n)) ** curve
        fc = f0 * (f1 / f0) ** fr
        lo, hi = fc / (1 + 0.5 / q), min(fc * (1 + 0.5 / q), SR / 2 - 100)
        sos = bq('band', [lo, hi])
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        out[b0:b0 + B], zi = sosfilt(sos, x[b0:b0 + B], zi=zi)
    return out


def thud(dur=0.5, f0=110, f1=40, tau=0.18, drop=0.04, noise=0.4, nlp=400, sat=1.8, mid=0.35):
    """low impact.  'mid' adds a 150-600 Hz knock + 2nd/3rd harmonics so it still reads on phone speakers"""
    t = tt(dur)
    f = f1 + (f0 - f1) * np.exp(-t / drop)
    ph = osc_phase(f)
    s = np.sin(ph) * np.exp(-t / tau)
    s += mid * (0.5 * np.sin(2 * ph + 0.3) + 0.3 * np.sin(3 * ph + 0.7)) * np.exp(-t / (tau * 0.5))
    s += mid * 1.2 * bp(rng.standard_normal(len(t)), 150, 600) * np.exp(-t / min(0.06, tau * 0.4))
    s += noise * lp(rng.standard_normal(len(t)), nlp) * np.exp(-t / (tau * 0.35))
    s = np.tanh(sat * s) / np.tanh(sat)
    s *= adsr(len(t), 0.001, 0.03)
    return s


def bell(f, dur=1.2, tau=0.6, bright=1.0, ratios=(1, 2.0, 2.76, 4.07, 5.4), amps=(1, .45, .35, .2, .12)):
    taus = [tau / (1 + 0.6 * k) for k in range(len(ratios))]
    s = modes([f * r for r in ratios], [a * (bright if k else 1) for k, a in enumerate(amps)], taus, dur)
    return s * adsr(len(s), 0.0015, 0.05)


def sparkle(dur=0.9, n=18, lo=3000, hi=9000, decay=0.5, seed=1):
    lo, hi = max(lo, 4800), max(hi, 10000)     # keep the glitter above the 1-4 kHz voice band
    r = np.random.default_rng(seed)
    out = np.zeros((nsamp(dur) + nsamp(0.3), 2))
    for k in range(n):
        t0 = (k / n) ** 1.3 * dur * 0.8 + r.uniform(0, 0.03)
        f = r.uniform(lo, hi)
        b = bell(f, 0.25, 0.06 + 0.06 * r.uniform(), ratios=(1, 2.4), amps=(1, .3))
        g = (1 - k / n * 0.7) * r.uniform(0.4, 1.0) * np.exp(-t0 / decay)
        add_at(out, pan_st(b, r.uniform(-0.7, 0.7)), t0, g)
    return out


def stereo_reverb(s, rt=1.0, wet=0.25, bright=5000, pre=0.012, seed=3):
    """mono or stereo in -> stereo with decorrelated tail"""
    st = s if s.ndim == 2 else pan_st(s, 0.0)
    ir = room_ir(rt, None, bright, pre, True, seed)
    n = len(st) + len(ir)
    out = pad_to(st.copy(), n)
    m = st.mean(1)
    for c in range(2):
        w = fftconvolve(m, ir[:, c])[:n]
        out[:len(w), c] += wet * w
    return out


def brass(f, dur, amp_env=None, nh=14, vib=0.0, scoop=0.0, bright=1.0, detune=0.0, fmax=7000):
    """additive brass: harmonic brightness follows the amplitude envelope"""
    t = tt(dur)
    n = len(t)
    if amp_env is None:
        amp_env = adsr(n, 0.06, 0.12)
    fr = f * (1 + scoop * np.exp(-t / 0.04) * -1) * (1 + vib * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.4, 0, 1))
    fr = fr * (1 + detune)
    ph = osc_phase(fr)
    out = np.zeros(n)
    for h in range(1, nh + 1):
        if f * h > fmax:
            break
        # higher harmonics only appear when the note is loud -> brassy "blat"
        w = (amp_env ** (1 + 0.35 * (h - 1) / bright)) / h ** 0.9
        out += w * np.sin(h * ph)
    return out / 2.2


def formant_blip(f0, dur, vowel='a', amp=1.0):
    F = {'a': (800, 1200, 2500), 'e': (500, 1900, 2600), 'o': (500, 900, 2400), 'i': (320, 2300, 3000),
         'u': (350, 800, 2300)}[vowel]
    t = tt(dur)
    f = f0 * (1 + 0.15 * np.sin(np.pi * t / dur))
    src = bl_saw(f, 60, 7000)
    out = np.zeros(len(t))
    for k, fc in enumerate(F):
        out += bp(src, fc * 0.88, fc * 1.12) * (1.0, 0.6, 0.25)[k]
    return amp * out * adsr(len(t), 0.01, 0.03)


def grains(dur, rate, lo=1200, hi=6000, gl=(0.003, 0.012), amp_env=None, seed=5, body=0.0):
    r = np.random.default_rng(seed)
    n = nsamp(dur)
    out = np.zeros(n + nsamp(0.05))
    t = 0.0
    while t < dur:
        g = nsamp(r.uniform(*gl))
        gr = r.standard_normal(g) * np.hanning(g) ** 0.5 * r.uniform(0.2, 1.0) ** 2
        a = 1.0 if amp_env is None else amp_env(t / dur)
        add_at(out, gr, t, a)
        t += r.exponential(1 / rate)
    out = bp(out, lo, hi)
    if body:
        out += body * lp(out * 3, 500)
    return out


# ===================== FILM 6 VERBATIM: named SFX functions, lines 1089-1338 =====================
def trumpet_sting():
    # "ta-ta-taaaa" in F major: C5 C5 F5 with a third below (A4 A4 C5) and a low F root on the last note
    notes = [(0.0, 0.14, [72, 69]), (0.17, 0.14, [72, 69]), (0.34, 1.1, [77, 72, 65])]
    o = np.zeros((nsamp(1.8), 2))
    for t0, du, ms in notes:
        for j, m_ in enumerate(ms):
            n = nsamp(du + 0.1)
            env = adsr(n, 0.025, 0.12)
            if du > 0.5:
                env = env * (0.85 + 0.15 * np.minimum(1, np.arange(n) / SR / 0.3))
            s = brass(mtof(m_), du + 0.1, env, nh=16, vib=0.006 if du > 0.5 else 0, scoop=0.03, bright=1.3,
                      detune=0.002 * j)
            add_at(o, pan_st(s, (-0.3, 0.3, 0.0)[j]), t0, (1.0, 0.7, 0.6)[j])
    return stereo_reverb(o, 1.3, 0.2, 5000, 0.02)


def bonk():
    # hollow coconut: two woody cavity modes with a small downward pitch blip, sharp click, low knock
    d = 0.6
    t = tt(d)
    pe = 1 + 0.12 * np.exp(-t / 0.015)
    o = modes([430, 1120, 1730], [1.0, 0.55, 0.25], [0.11, 0.05, 0.03], d, 0.0, pitch_env=pe)
    o += 0.6 * thud(d, 180, 95, 0.06, 0.01, 0.2, 800, 1.5)
    o[:nsamp(0.003)] += 0.9 * click(0.003, 2000, 10000, 0.0006)
    # cartoon "boing" tail, quiet
    tb = tt(0.35)
    boing = np.sin(osc_phase(330 * (1 + 0.25 * np.sin(2 * np.pi * 14 * tb) * np.exp(-tb / 0.12)))) * np.exp(-tb / 0.12)
    add_at(o, 0.18 * boing, 0.03)
    o = np.tanh(1.6 * o / np.max(np.abs(o)))
    return stereo_reverb(peaknorm(o), 0.5, 0.18)


def rock_crunch(dur, seed, slow=True, mono=False, soft=False):
    # slow crunch: bursts of grains under a squeezing envelope, plus low body
    env = (lambda u: (np.sin(np.pi * u) ** 0.6) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * u) ** 2)) if slow else \
        (lambda u: np.exp(-3 * u))
    g = grains(dur, 650 if slow else 900, 600 if not soft else 1200, 7000, (0.002, 0.009), env, seed, body=0.6)
    t = np.arange(len(g)) / SR
    g += 0.4 * lp(rng.standard_normal(len(g)), 250) * np.exp(-t / (dur * 0.5))
    g = peaknorm(g)
    if mono:
        return g
    return stereo_reverb(g, 0.3, 0.1)


def squawk(pf=1.0):
    d = 0.3
    t = tt(d)
    f = pf * (900 + 700 * np.sin(np.pi * np.clip(t / 0.22, 0, 1)) ** 0.7 - 250 * (t / d))
    src = bl_saw(f, 15, 9000) * (1 + 0.6 * np.sin(2 * np.pi * 75 * t))
    o = bp(src, 1200, 3200) + 0.4 * bp(src, 2800, 4500)
    return peaknorm(o * adsr(len(t), 0.01, 0.08) * (1 - 0.4 * t / d))


def thunder(d):
    t = tt(d)
    crack = bp(rng.standard_normal(nsamp(0.25)), 400, 9000) * np.exp(-tt(0.25) / 0.03)
    rum = lp(rng.standard_normal(len(t)), 160, 4) * 3
    am = uniform_filter1d(np.abs(rng.standard_normal(len(t))), nsamp(0.05))
    rum *= (0.5 + am) * np.exp(-t / 0.7) * np.minimum(1, t / 0.04)
    o = rum
    add_at(o, crack, 0.0, 1.4)
    o += 0.5 * bp(rng.standard_normal(len(t)), 300, 2000) * np.exp(-t / 0.15)
    return stereo_reverb(peaknorm(np.tanh(1.5 * peaknorm(o))), 2.0, 0.35, 3000, 0.03)


def epic_horn():
    d = 4.0
    t = tt(d)
    n = len(t)
    env = np.minimum(1, t / 0.12) ** 1.3 * np.exp(-np.maximum(0, t - 0.25) / 1.4)
    env = env * (1 + 0.15 * np.exp(-((t - 0.15) / 0.07) ** 2))
    env *= adsr(n, 0.001, 0.5)
    o = np.zeros(n)
    for m_, a, dt in [(38, 1.0, 0.0), (38, 0.8, 0.004), (45, 0.7, -0.003), (50, 0.55, 0.002), (53, 0.3, 0.0),
                      (26, 0.6, 0.0)]:
        o += a * brass(mtof(m_), d, env, nh=28, vib=0.0, scoop=0.05, bright=0.9, detune=dt, fmax=4500)
    sub = np.sin(osc_phase(mtof(26) * (1 + 0.1 * np.exp(-t / 0.08)))) * env
    o = np.tanh(1.8 * o / np.max(np.abs(o))) + 0.8 * sub
    o = lp(o, 3800)
    st = stereo_reverb(pan_st(peaknorm(o), 0), 3.0, 0.5, 3500, 0.03)
    # widen: slightly detuned copy delayed in the right channel
    return st


def choir_pad():
    d = 3.2
    t = tt(d)
    o = np.zeros(len(t))
    for m_ in (62, 66, 69, 74, 78):            # D major: heavenly lift after the minor horn
        for dt in (-0.004, 0.0, 0.004):
                o += bl_saw(
                mtof(m_) * (1 + dt) * (1 + 0.003 * np.sin(2 * np.pi * 5 * t + dt * 900)), 20, 6000)
    v = np.zeros(len(t))
    for fc, a in [(750, 1.0), (1150, 0.6), (2600, 0.25)]:
        v += a * bp(o, fc * 0.85, fc * 1.15)
    v = v * adsr(len(t), 0.5, 1.4)
    for k, m_ in enumerate([86, 90, 93, 98]):
        add_at(v, 0.2 * np.max(np.abs(v)) * bell(mtof(m_), 1.5, 0.6, ratios=(1, 2.0, 3.0), amps=(1, .2, .06)),
               0.3 + 0.15 * k)
    return stereo_reverb(pan_st(peaknorm(v), 0), 2.5, 0.5, 6000, 0.03)


def crowd(d):
    o = np.zeros((nsamp(d + 0.3), 2))
    r = np.random.default_rng(113)
    for v in range(14):
        f0 = r.uniform(150, 330)
        pn = r.uniform(-0.8, 0.8)
        tc = r.uniform(0, 0.15)
        while tc < d:
            du = r.uniform(0.06, 0.16)
            add_at(o, pan_st(formant_blip(f0 * r.uniform(0.9, 1.25), du, r.choice(list('aeoiu'))), pn), tc,
                   r.uniform(0.3, 1.0))
            tc += du + r.uniform(0.01, 0.12)
    o *= adsr(len(o), 0.08, 0.25)[:, None]
    return stereo_reverb(o, 0.8, 0.25)


def creak(d):
    t = tt(d)
    rate = 40 - 25 * (t / d) + 6 * np.sin(2 * np.pi * 1.3 * t)
    ph = np.cumsum(rate) / SR
    imp = np.zeros(len(t))
    idx = np.where(np.diff(np.floor(ph)) > 0)[0]
    imp[idx] = rng.uniform(0.5, 1.0, len(idx))
    o = np.zeros(len(t))
    for fc, a in [(330, 1.0), (720, 0.7), (1450, 0.4), (2600, 0.15)]:
        o += a * bp(imp, fc * 0.93, fc * 1.07)
    o += 0.2 * bp(rng.standard_normal(len(t)), 200, 900) * (0.5 + 0.5 * np.sin(np.pi * t / d))
    o *= np.sin(np.pi * t / d) ** 0.5
    return reverb(peaknorm(o), 0.5, 0.15)


def zoom_by(f, pdir, d, seed):
    t = tt(d)
    x = (t - d * 0.45) / (d * 0.18)      # pass-by
    dop = 1 + 0.12 * (-np.tanh(x))
    amp = 1 / (1 + x ** 2) ** 0.7
    s = np.sin(osc_phase(f * dop)) + 0.3 * np.sin(2 * osc_phase(f * dop))
    s += 0.8 * bp(rng.standard_normal(len(t)), 600, 4000)
    s *= amp * adsr(len(t), 0.02, 0.05)
    return stereo_reverb(pan_st(peaknorm(s), np.tanh(x) * 0.8 * pdir), 0.6, 0.15)


def shovel_clang():
    d = 1.6
    t = tt(d)
    fr = [523, 1191, 1865, 2610, 3420, 4280, 5160]
    o = modes(fr, [1, .9, .7, .55, .4, .3, .2], [0.45, 0.3, 0.22, 0.15, 0.11, 0.08, 0.06], d, 0.004)
    o *= 1 + 0.15 * np.sin(2 * np.pi * 6.5 * t) * np.exp(-t / 0.4)          # shovel wobble
    o += 1.2 * thud(d, 150, 60, 0.12, 0.01, 0.8, 1500, 2.0)
    o[:nsamp(0.008)] += 1.5 * click(0.008, 1500, 14000, 0.002)
    o = np.tanh(1.4 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), -0.15), 1.2, 0.3, 6000, 0.015)


def echo_tail():
    # thunderous echo: a dark boom and three decaying, darker repeats
    d = 1.4
    base = thud(0.6, 80, 38, 0.25, 0.03, 0.9, 300, 2.0)
    base += 0.5 * lp(rng.standard_normal(len(base)), 600) * np.exp(-np.arange(len(base)) / SR / 0.15)
    o = np.zeros((nsamp(d), 2))
    for k, (dt, g, pn) in enumerate([(0, 1.0, 0), (0.24, 0.55, -0.6), (0.48, 0.33, 0.6), (0.72, 0.2, -0.4)]):
        add_at(o, pan_st(lp(base, 1200 / (1 + k)), pn), dt, g)
    return stereo_reverb(o, 1.5, 0.4, 2000, 0.03)


def chomp():
    d = 0.5
    t = tt(d)
    o = np.zeros(len(t))
    # teeth click (two jaw plates)
    o[:nsamp(0.004)] += 1.2 * click(0.004, 2000, 12000, 0.0008)
    add_at(o, 0.8 * click(0.004, 1500, 9000, 0.001), 0.012)
    # mouth body "CHOMP": formant-filtered noise burst
    body = rng.standard_normal(nsamp(0.18)) * np.exp(-tt(0.18) / 0.05)
    mb = bp(body, 350, 900) + 0.5 * bp(body, 1100, 1800)
    add_at(o, 1.3 * mb, 0.0)
    add_at(o, grains(0.22, 700, 1500, 7000, (0.002, 0.006), lambda u: np.exp(-u * 4), 141), 0.01, 0.8)
    add_at(o, thud(0.3, 140, 70, 0.06, 0.01, 0.4, 600, 1.8), 0.0, 0.9)
    o = np.tanh(1.5 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), 0.0), 0.4, 0.12)


def strap_snap():
    d = 1.0
    o = np.zeros((nsamp(d), 2))
    crack = bp(rng.standard_normal(nsamp(0.05)), 800, 12000) * np.exp(-tt(0.05) / 0.006)
    add_at(o, pan_st(crack, 0), 0, 1.3)
    t = tt(0.4)
    tw = np.sin(osc_phase(260 * np.exp(-t / 0.15) + 70)) * np.exp(-t / 0.12)
    add_at(o, pan_st(tw, 0), 0.005, 0.6)
    r = np.random.default_rng(142)
    for k in range(6):       # chain links scattering
        fb = r.uniform(1800, 3600)
        ln = modes([fb, fb * 1.53, fb * 2.21], [1, .6, .3], [0.06, 0.04, 0.03], 0.25)
        add_at(o, pan_st(ln, r.uniform(-.8, .8)), 0.06 + 0.07 * k + r.uniform(0, 0.03), 0.5 * (1 - k / 7))
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 0.7, 0.2)


def firework_whoosh():
    d = 2.2
    t = tt(d)
    whistle = np.sin(osc_phase(1300 * 2 ** (1.3 * (1 - np.exp(-t / 0.6))) * (1 + 0.004 * np.sin(2 * np.pi * 9 * t))))
    roar = noise_sweep(d, 300, 2500, q=0.9, curve=0.5)
    env = np.minimum(1, t / 0.04) * np.exp(-t / 0.5)
    o = (0.3 * whistle + roar) * env
    o += 0.9 * lp(rng.standard_normal(len(t)), 200) * np.exp(-t / 0.25) * np.minimum(1, t / 0.01)
    o += 0.4 * grains(d, 180, 2000, 9000, (0.001, 0.004), lambda u: np.exp(-u * 2.5), 152)[:len(t)]   # sparks
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), np.linspace(0, 0.35, len(t))), 1.4, 0.3)


def record_scratch():
    # a short loud "record" (chord + drum noise) read with a fast forward/back hand motion
    src_d = 2.0
    ts = tt(src_d)
    src = np.zeros(len(ts))
    for m_ in (50, 57, 62, 65, 69):
        src += bl_saw(np.full(len(ts), mtof(m_)), 20, 6000)
    src += 0.6 * rng.standard_normal(len(ts))
    src = lp(src, 5000)
    d = 0.34
    t = tt(d)
    # playback rate: push forward fast, pull back, push again
    rate = 2.8 * np.sin(2 * np.pi * t / 0.17) + 0.6
    pos = 0.8 * SR + np.cumsum(rate)
    pos = np.clip(pos, 0, len(src) - 2)
    i0 = pos.astype(int)
    fr = pos - i0
    o = src[i0] * (1 - fr) + src[i0 + 1] * fr
    o *= np.abs(rate) / 3 + 0.1
    o = bp(o, 300, 6000) * adsr(len(t), 0.003, 0.03)
    o += 0.15 * grains(d, 60, 2000, 8000, seed=161)[:len(t)]         # vinyl crackle
    return pan_st(peaknorm(o), 0.0)


def lawn_thud():
    d = 1.2
    t = tt(d)
    o = thud(d, 95, 32, 0.35, 0.03, 0.9, 350, 2.6, mid=0.7)
    o += 0.5 * bp(rng.standard_normal(len(t)), 150, 1200) * np.exp(-t / 0.12)       # earth/dirt
    r = np.random.default_rng(171)
    for k in range(7):     # clods falling back
        add_at(o, 0.25 * thud(0.15, 220, 120, 0.03, 0.01, 0.8, 1500, 1.2), 0.18 + k * 0.07 + r.uniform(0, 0.05),
               1 - k / 8)
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.9, 0.18, 3000)

# ===================== FILM 6 VERBATIM: music instruments + moods M1/M1b/M2/M3, lines 1341-1771 =====================
# =====================================================================================================
# 7. MUSIC (all synthesised)
# =====================================================================================================
_NOTE_CACHE = {}


def cached(key, fn):
    if key not in _NOTE_CACHE:
        _NOTE_CACHE[key] = fn()
    return _NOTE_CACHE[key]


def i_marimba(m, dur=0.6, vel=1.0):
    def mk():
        f = mtof(m)
        d = max(dur, 0.5)
        tau = 0.55 * (440 / f) ** 0.5
        s = modes([f, f * 3.93, f * 9.2], [1.0, 0.35, 0.08], [tau, tau * 0.22, tau * 0.08], d)
        s[:nsamp(0.003)] += 0.12 * click(0.003, 800, 6000, 0.0008)
        return s * adsr(len(s), 0.001, 0.05)
    return vel * cached(('mar', m, round(dur, 2)), mk)


def i_pizz(m, dur=0.4, vel=1.0):
    def mk():
        s = pluck_ks(mtof(m), max(dur, 0.3), damp=0.985, bright=0.35, seed=m)
        return lp(s, 4500) * adsr(nsamp(max(dur, 0.3)), 0.001, 0.06)
    return vel * cached(('pz', m, round(dur, 2)), mk)


def i_bass(m, dur=0.4, vel=1.0):
    def mk():
        d = max(dur, 0.25)
        f = mtof(m)
        s = 0.8 * pluck_ks(f, d, damp=0.995, bright=0.6, seed=m + 7)
        t = tt(d)
        s += 0.7 * np.sin(osc_phase(np.full(len(t), f))) * np.exp(-t / 0.35)
        s = lp(s, 1400)
        return s * adsr(len(s), 0.004, 0.05)
    return vel * cached(('bs', m, round(dur, 2)), mk)


def i_lead(m, dur, vel=1.0):
    """soft square lead (game-y) + glock doubling an octave up"""
    def mk():
        d = dur + 0.15
        t = tt(d)
        f = mtof(m) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) / 0.2, 0, 1))
        sq = bl_square(f, 9, 5000)
        env = adsr(len(t), 0.012, 0.12) * (0.75 + 0.25 * np.exp(-t / 0.15))
        env[nsamp(dur):] *= np.exp(-np.arange(len(t) - nsamp(dur)) / SR / 0.04)
        s = lp(sq * env, 2600) * 0.6
        g = bell(mtof(m + 12), d, 0.3, ratios=(1, 2.76, 5.4), amps=(1, .2, .05))
        return s + 0.35 * g
    return vel * cached(('ld', m, round(dur, 3)), mk)


def i_kick(vel=1.0, soft=False):
    def mk():
        d = 0.32
        t = tt(d)
        f = 48 + 100 * np.exp(-t / 0.03)
        s = np.sin(osc_phase(f)) * np.exp(-t / (0.12 if soft else 0.16))
        s[:nsamp(0.003)] += (0.08 if soft else 0.25) * click(0.003, 1000, 6000, 0.0006)
        return np.tanh(1.5 * s) * adsr(len(t), 0.001, 0.03)
    return vel * cached(('kick', soft), mk)


def i_shaker(vel=1.0, seed=0):
    def mk():
        d = 0.07
        t = tt(d)
        s = bp(np.random.default_rng(seed).standard_normal(len(t)), 5000, 11000) * \
            (np.minimum(1, t / 0.012) * np.exp(-t / 0.02))
        return s
    return vel * cached(('shk', seed % 6), mk)


def i_hat(vel=1.0, seed=0, open_=False):
    def mk():
        d = 0.25 if open_ else 0.05
        t = tt(d)
        s = hp(np.random.default_rng(seed + 50).standard_normal(len(t)), 7500) * np.exp(-t / (0.08 if open_ else 0.012))
        return s
    return vel * cached(('hat', seed % 4, open_), mk)


def i_clap(vel=1.0):
    def mk():
        d = 0.3
        o = np.zeros(nsamp(d))
        r = np.random.default_rng(77)
        for k, dt in enumerate([0, 0.011, 0.022]):
            b = bp(r.standard_normal(nsamp(0.02)), 900, 2600) * np.exp(-tt(0.02) / 0.004)
            add_at(o, b, dt, 0.8)
        t = tt(d - 0.03)
        add_at(o, bp(r.standard_normal(len(t)), 800, 3000) * np.exp(-t / 0.06), 0.03, 0.6)
        return reverb(o, 0.4, 0.2)[:nsamp(d)]
    return vel * cached('clap', mk)


def i_taiko(vel=1.0, big=False):
    def mk():
        d = 1.2
        t = tt(d)
        f = 62 + 70 * np.exp(-t / 0.04)
        s = np.sin(osc_phase(f)) * np.exp(-t / (0.45 if big else 0.3))
        s += 0.35 * np.sin(osc_phase(f * 1.6)) * np.exp(-t / 0.15)
        s += 0.35 * lp(rng.standard_normal(len(t)), 900) * np.exp(-t / 0.05)
        s[:nsamp(0.004)] += 0.3 * click(0.004, 500, 4000, 0.001)
        s = np.tanh(1.6 * s)
        return reverb(s * adsr(len(t), 0.001, 0.1), 1.2, 0.25, 2500)[:nsamp(d + 0.6)]
    return vel * cached(('taiko', big), mk)


def i_strings_pulse(ms, dur, vel=1.0, cutoff=1800):
    """supersaw chord pulse (strings-like): 3 detuned voices per note, low-passed"""
    def mk():
        d = dur + 0.08
        t = tt(d)
        s = np.zeros(len(t))
        for m in ms:
            for dt in (-0.006, 0.0, 0.0055):
                s += bl_saw(np.full(len(t), mtof(m) * (1 + dt)), 30, cutoff * 2)
        s = lp(s, cutoff, 2)
        return s * adsr(len(t), 0.012, 0.07) / len(ms)
    return vel * cached(('sp', tuple(ms), round(dur, 3), cutoff), mk)


def i_pad(ms, dur, vel=1.0, cutoff=1500, trem=0.0, att=0.4, rel=0.6):
    t = tt(dur)
    s = np.zeros(len(t))
    for m in ms:
        for dt in (-0.004, 0.003):
            f = mtof(m) * (1 + dt) * (1 + 0.003 * np.sin(2 * np.pi * 5 * t + 1000 * dt))
            s += bl_saw(f, 30, cutoff * 2.5)
    s = lp(s, cutoff, 2) / len(ms)
    if trem:
        s *= 1 - 0.5 * (0.5 + 0.5 * np.sin(2 * np.pi * trem * t))
    return vel * s * adsr(len(t), att, rel)


def i_brass(ms, dur, vel=1.0, bright=1.0):
    n = nsamp(dur + 0.15)
    env = adsr(n, 0.03, 0.15) * (0.8 + 0.2 * np.exp(-np.arange(n) / SR / 0.1))
    s = np.zeros(n)
    for j, m in enumerate(ms):
        s += brass(mtof(m), dur + 0.15, env, nh=14, vib=0.004 if dur > 0.6 else 0, scoop=0.02, bright=bright,
                   detune=0.002 * j)
    return vel * s / max(1, len(ms)) ** 0.7


def i_cymbal(dur=2.5, vel=1.0, swell=False):
    t = tt(dur)
    s = hp(rng.standard_normal(len(t)), 4000) + 0.3 * bp(rng.standard_normal(len(t)), 2500, 6000)
    if swell:
        e = (t / dur) ** 2.5 * adsr(len(t), 0.01, 0.03)
    else:
        e = np.exp(-t / (dur * 0.35)) * np.minimum(1, t / 0.002)
    return vel * s * e


def i_drone(m, dur, vel=1.0, open_from=300, open_to=900):
    t = tt(dur)
    s = np.zeros(len(t))
    for mm, a in [(m, 1.0), (m + 12, 0.6), (m + 7, 0.4)]:
        for dt in (-0.003, 0.003):
            s += a * bl_saw(np.full(len(t), mtof(mm) * (1 + dt)), 30, 4000)
    # slowly opening filter, block-wise
    out = np.zeros(len(t))
    B = 4800
    zi = np.zeros((1, 2))
    for b0 in range(0, len(t), B):
        fc = open_from * (open_to / open_from) ** (b0 / max(1, len(t)))
        sos = bq('low', fc)
        out[b0:b0 + B], zi = sosfilt(sos, s[b0:b0 + B], zi=zi)
    return vel * out * adsr(len(t), 0.3, 0.3) / 3


class Track:
    def __init__(self, n):
        self.dry = np.zeros((n, 2))
        self.wet = np.zeros((n, 2))       # reverb send

    def add(self, s, t, gain=1.0, pan=0.0, send=0.15):
        st = pan_st(s, pan) if s.ndim == 1 else s
        add_at(self.dry, st, t, gain)
        if send:
            add_at(self.wet, st, t, gain * send)


def m1_bouncy(tr, t0, t1, bpm=118.0, intensity=1.0):
    """M1 'bouncy simulator' in F major: marimba arps, pizz offbeats, bouncy bass, shaker, soft kick, lead."""
    B = 60.0 / bpm
    BAR = 4 * B
    prog = ['F', 'Dm', 'Bb', 'C', 'F', 'Dm', 'Bb', 'C', 'Bb', 'C', 'Am', 'Dm', 'Bb', 'C', 'F', 'C7']
    CH = {'F': [53, 57, 60], 'Dm': [50, 53, 57], 'Bb': [46, 50, 53], 'C': [48, 52, 55], 'Am': [45, 48, 52],
          'C7': [48, 52, 58]}
    ROOT = {'F': 41, 'Dm': 38, 'Bb': 34, 'C': 36, 'Am': 33, 'C7': 36}
    MEL = {
        0: [(0, 72, .5), (.5, 69, .5), (1, 72, .5), (2, 77, 1), (3, 76, .5), (3.5, 74, .5)],
        1: [(0, 72, 1.5), (2, 69, .5), (2.5, 70, .5), (3, 72, 1)],
        2: [(0, 74, .5), (.5, 72, .5), (1, 70, .5), (2, 74, 1), (3, 77, 1)],
        3: [(0, 76, 1.5), (2, 74, .5), (2.5, 72, .5), (3, 67, 1)],
        8: [(0, 77, .5), (.5, 79, .5), (1, 81, 1), (2, 77, .5), (3, 74, 1)],
        9: [(0, 76, .5), (.5, 77, .5), (1, 79, 1), (2, 76, 1), (3, 72, 1)],
        10: [(0, 76, .5), (.5, 77, .5), (1, 76, .5), (1.5, 72, .5), (2, 69, 1), (3, 72, 1)],
        11: [(0, 74, 1.5), (2, 77, .5), (2.5, 76, .5), (3, 74, 1)],
        12: [(0, 74, .5), (.5, 77, .5), (1, 81, 1), (2, 79, .5), (2.5, 77, .5), (3, 74, 1)],
        13: [(0, 76, 1), (1, 79, 1), (2, 84, 1), (3, 82, 1)],
        14: [(0, 81, 2), (2, 77, 1), (3, 72, 1)],
        15: [(0, 77, 2.5)],
    }
    MEL[4], MEL[5], MEL[6], MEL[7] = MEL[0], MEL[1], MEL[2], [(0, 76, 1), (1, 79, 1), (2, 77, 2)]
    ARP = [0, 1, 2, 1, 0, 2, 1, 2]
    nbar = int(np.ceil((t1 - t0) / BAR)) + 1
    for b in range(nbar):
        tb = t0 + b * BAR
        if tb >= t1:
            break
        ci = b % 16
        ch = prog[ci]
        notes = CH[ch]
        # marimba 8th arpeggio (two octaves up), accent on beats
        for e in range(8):
            te = tb + e * B / 2
            if te >= t1:
                break
            m = notes[ARP[e]] + 24 + (12 if (e >= 4 and ci % 2) else 0)
            tr.add(i_marimba(m, 0.5), te, 0.30 * (1.0 if e % 2 == 0 else 0.72), -0.35, 0.18)
        # pizzicato chord stabs on the off-beats 2& and 4&
        for e in (3, 7):
            te = tb + e * B / 2
            if te < t1:
                for j, m in enumerate(notes):
                    tr.add(i_pizz(m + 12, 0.3), te + 0.004 * j, 0.10, 0.4, 0.15)
        # bouncy bass: root on 1, octave pop on 2&, fifth on 3, root on 4&  ("oom-pa" bounce)
        r = ROOT[ch]
        for bt, m, v in [(0, r, 1.0), (1.5, r + 12, 0.6), (2, r + 7, 0.85), (3.5, r + 12, 0.55)]:
            te = tb + bt * B
            if te < t1:
                tr.add(i_bass(m, 0.35), te, 0.55 * v, 0.0, 0.03)
        # soft kick on 1 and 3
        for bt in (0, 2):
            if tb + bt * B < t1:
                tr.add(i_kick(soft=True), tb + bt * B, 0.45 * intensity, 0, 0.0)
        # shaker 16ths with accents on the off-beat 8ths
        for k in range(16):
            te = tb + k * B / 4
            if te < t1:
                v = (0.55 if k % 4 == 2 else 0.25 if k % 2 == 0 else 0.15) * intensity
                tr.add(i_shaker(1.0, k), te, 0.18 * v, 0.45, 0.05)
        # lead melody (enters bar 2: bar 1 is the "title" bar)
        if b >= 1:
            for bp_, m, du in MEL.get(ci, []):
                te = tb + bp_ * B
                if te < t1:
                    tr.add(i_lead(m, du * B * 0.9), te, 0.17, 0.12, 0.3)
    return B


def m1b_training(tr, t0, t1, bpm=118.0):
    """M1b 'training': same key, four-on-the-floor kick + clap, 16th hats, pumping bass, ascending riff."""
    B = 60.0 / bpm
    BAR = 4 * B
    prog = ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'C', 'C']
    CH = {'F': [53, 57, 60], 'Dm': [50, 53, 57], 'Bb': [46, 50, 53], 'C': [48, 52, 55]}
    ROOT = {'F': 41, 'Dm': 38, 'Bb': 34, 'C': 36}
    nbar = int(np.ceil((t1 - t0) / BAR)) + 1
    for b in range(nbar):
        tb = t0 + b * BAR
        if tb >= t1:
            break
        ch = prog[b % 8]
        notes = CH[ch]
        for bt in range(4):
            te = tb + bt * B
            if te < t1:
                tr.add(i_kick(), te, 0.55, 0, 0.0)
                if bt in (1, 3):
                    tr.add(i_clap(), te, 0.28, 0.05, 0.2)
        for k in range(16):
            te = tb + k * B / 4
            if te < t1:
                tr.add(i_hat(1.0, k, open_=(k % 4 == 2)), te, (0.07 if k % 4 == 2 else 0.05 if k % 2 == 0 else 0.03),
                       -0.35, 0.05)
        r = ROOT[ch]
        for e in range(8):
            te = tb + e * B / 2
            if te < t1:
                tr.add(i_bass(r + (12 if e % 2 else 0), 0.22), te, 0.5 if e % 2 == 0 else 0.35, 0, 0.02)
        # ascending riff: 16th arpeggio that climbs one chord tone per beat, a step higher every bar
        base = [m + 24 for m in notes]
        seq = []
        for o in range(3):
            seq += [n_ + 12 * o for n_ in base]
        start = (b % 4) * 1
        for k in range(16):
            te = tb + k * B / 4
            if te < t1:
                m = seq[min(len(seq) - 1, start + k // 2 + (k % 2))]
                tr.add(i_pizz(m, 0.2), te, 0.13 * (1.0 if k % 4 == 0 else 0.7), 0.35, 0.2)
        # marimba chord on 1 to keep the family sound
        for m in notes:
            tr.add(i_marimba(m + 24, 0.5), tb, 0.18, -0.3, 0.2)
    return B


def m2_epic(tr, t0, t1, level, bpm=118.0, melody=False, scratch_end=False):
    """M2 'epic' in D minor, half-time feel.  level 0..4 adds layers (drone, pulses, taiko, high strings, brass)."""
    B = 60.0 / bpm
    BAR = 4 * B
    prog = ['Dm', 'Bb', 'Gm', 'A']
    CH = {'Dm': [50, 53, 57], 'Bb': [46, 50, 53], 'Gm': [43, 50, 55], 'A': [45, 49, 52]}
    ROOT = {'Dm': 26, 'Bb': 22, 'Gm': 31, 'A': 33}
    MEL = [[(0, 62, 1.5), (2, 69, 2)], [(0, 65, .5), (.5, 67, .5), (1, 69, 1), (2, 70, 1), (3, 69, 1)],
           [(0, 67, 1), (1, 65, 1), (2, 62, 2)], [(0, 64, 1.5), (2, 61, 1), (3, 64, 1)]]
    dur = t1 - t0
    # drone under everything
    tr.add(pan_st(i_drone(26, dur + 0.3, 1.0, 250 + 100 * level, 600 + 400 * level), 0), t0, 0.5, 0, 0.3)
    if level == 0:
        # S10: the sky turns gold -> a slow Dm(add9) string swell over the drone, rising into the horn
        sw = i_pad([50, 57, 62, 64, 65], dur + 0.3, 1.0, 1300, 0, dur * 0.6, 0.4)
        sw *= np.linspace(0.4, 1.0, len(sw))
        tr.add(np.stack([sw, sw * 0.9], 1), t0, 0.35, 0, 0.4)
        tr.add(i_taiko(big=True), t0, 0.3, 0, 0.3)
    nbar = int(np.ceil(dur / BAR)) + 1
    for b in range(nbar):
        tb = t0 + b * BAR
        if tb >= t1:
            break
        ch = prog[b % 4]
        notes = CH[ch]
        # pulsing strings: 8ths
        if level >= 1:
            for e in range(8):
                te = tb + e * B / 2
                if te < t1:
                    cut = 1200 + 500 * level
                    acc = 1.0 if e % 2 == 0 else 0.7
                    s = i_strings_pulse([m + 12 for m in notes], B / 2 * 0.8, 1.0, cut)
                    tr.add(np.stack([s * 0.9, s * 1.0], 1), te, 0.33 * acc, 0, 0.25)
        # low string pad when level >= 1
        if level >= 1:
            tr.add(np.stack([i_pad(notes, BAR + 0.3, 1, 900, 0, 0.3, 0.3)] * 2, 1) * np.array([1.0, 0.85]), tb,
                   0.30, 0, 0.3)
        # taiko: half-time (beat 1 big, beat 3 "and" small), more hits at higher levels
        if level >= 1:
            tr.add(i_taiko(big=True), tb, 0.55 if level >= 2 else 0.35, 0, 0.2)
        if level >= 2:
            tr.add(i_taiko(), tb + 2.5 * B, 0.35, -0.2, 0.2)
            tr.add(i_taiko(), tb + 3 * B, 0.4, 0.2, 0.2)
            tr.add(i_bass(ROOT[ch] + 12, B * 1.5), tb, 0.5, 0, 0)
        if level >= 3:
            for e in range(16):        # high string ostinato (16ths)
                te = tb + e * B / 4
                if te < t1:
                    m = notes[[0, 1, 2, 1][e % 4]] + 24
                    tr.add(i_pizz(m, 0.18), te, 0.10, (-0.4 if e % 2 else 0.4), 0.2)
            tr.add(i_taiko(), tb + 1.5 * B, 0.25, 0.3, 0.2)
        if level >= 4:
            # brass stabs on the downbeat + the "and" of 2
            for bt in (0, 1.5):
                if tb + bt * B < t1:
                    tr.add(pan_st(i_brass([m + 12 for m in notes], 0.25), 0), tb + bt * B, 0.35, 0, 0.3)
            tr.add(i_hat(1.0, b, True), tb + 2 * B, 0.08, 0.3, 0.2)
        if melody:
            for bp_, m, du in MEL[b % 4]:
                te = tb + bp_ * B
                if te < t1:
                    tr.add(pan_st(i_brass([m + 12, m], du * B * 0.95, 1.0, 1.2), 0.05), te, 0.45, 0, 0.35)
    return B


def m3_triumph(tr, t0, t1, bpm):
    """M3 'triumph' in D major: brass fanfare melody, bouncy bass, marimba, shaker, timpani-taiko; ends on t1
    with a D major hit (t1 is a downbeat)."""
    B = 60.0 / bpm
    BAR = 4 * B
    prog = ['D', 'G', 'A', 'D', 'G', 'A', 'D', 'D']
    CH = {'D': [50, 54, 57], 'G': [43, 47, 50], 'A': [45, 49, 52]}
    ROOT = {'D': 38, 'G': 31, 'A': 33}
    MEL = [[(0, 74, .5), (.5, 78, .5), (1, 81, 1.5), (3, 78, .5), (3.5, 81, .5)],
           [(0, 83, 1), (1, 81, .5), (1.5, 79, .5), (2, 78, 1), (3, 74, 1)],
           [(0, 76, .5), (.5, 78, .5), (1, 79, 1), (2, 81, .5), (2.5, 79, .5), (3, 76, 1)],
           [(0, 78, 1.5), (2, 74, .5), (2.5, 76, .5), (3, 78, 1)]]
    nbar = int(round((t1 - t0) / BAR + 0.49)) + 1
    for b in range(nbar):
        tb = t0 + b * BAR
        if tb >= t1 - 1e-6:
            break
        ch = prog[b % 8]
        notes = CH[ch]
        r = ROOT[ch]
        for bt, m, v in [(0, r, 1.0), (1.5, r + 12, 0.6), (2, r + 7, 0.85), (3.5, r + 12, 0.55)]:
            if tb + bt * B < t1 - 0.01:
                tr.add(i_bass(m, 0.35), tb + bt * B, 0.55 * v, 0, 0.03)
        for e in range(8):
            te = tb + e * B / 2
            if te < t1 - 0.01:
                tr.add(i_marimba(notes[[0, 1, 2, 1, 0, 2, 1, 2][e]] + 24, 0.5), te, 0.26, -0.35, 0.2)
        for k in range(16):
            te = tb + k * B / 4
            if te < t1 - 0.01:
                tr.add(i_shaker(1.0, k), te, 0.18 * (0.55 if k % 4 == 2 else 0.25 if k % 2 == 0 else 0.15), 0.45,
                       0.05)
        for bt in (0, 2):
            if tb + bt * B < t1 - 0.01:
                tr.add(i_kick(soft=True), tb + bt * B, 0.4, 0, 0)
        tr.add(i_taiko(), tb, 0.3, 0, 0.2)
        # brass pad + fanfare melody
        tr.add(pan_st(i_brass([m + 12 for m in notes], min(BAR, t1 - tb) * 0.95, 1.0, 0.8), 0), tb, 0.18, 0, 0.3)
        for bp_, m, du in MEL[b % 4]:
            te = tb + bp_ * B
            if te < t1 - 0.01:
                tr.add(pan_st(i_brass([m, m - 4 if m - 4 not in (73, 75, 80, 82) else m - 3],
                                      min(du * B * 0.92, t1 - te), 1.0, 1.3), 0.08), te, 0.42, 0, 0.35)
        # pizz arpeggio up top for sparkle
        for e in (1, 3, 5, 7):
            te = tb + e * B / 2
            if te < t1 - 0.01:
                tr.add(i_pizz(notes[e % 3] + 36, 0.25), te, 0.08, 0.4, 0.2)
    # final resolution hit on t1: D major tutti, short natural decay
    fin = 1.3
    for m in (50, 57, 62, 66, 69, 74):
        tr.add(pan_st(i_brass([m + 12], 0.35, 1.0, 1.2), 0), t1, 0.22, 0, 0.35)
        tr.add(i_marimba(m + 12, 0.8), t1, 0.2, -0.3, 0.3)
    tr.add(i_bass(38, 0.8), t1, 0.7, 0, 0)
    tr.add(i_taiko(big=True), t1, 0.5, 0, 0.3)
    tr.add(pan_st(i_cymbal(fin, 1.0), 0.1), t1, 0.12, 0, 0.3)
    return B

# ===================== FILM 6 VERBATIM: window(), lines 1887-1897 =====================
def window(n, a, b, fin, fout):
    g = np.zeros(n)
    i0, i1 = nsamp(a), min(n, nsamp(b))
    g[i0:i1] = 1
    if fin > 0:
        k = nsamp(fin)
        g[i0:i0 + k] *= np.linspace(0, 1, k)
    if fout > 0 and i1 < n:
        k = nsamp(fout)
        g[i1:min(n, i1 + k)] = np.linspace(1, 0, k)[:min(n, i1 + k) - i1]
    return g

