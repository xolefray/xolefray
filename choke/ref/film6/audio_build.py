#!/usr/bin/env python3
"""Film 2 audio build: narration_raw.mp3 -> aligned, tightened, 1.3x squeaky narration, synthesised SFX + music,
mix, master, and the timing contract (words.json / cuts.json / cues.json / SHOTLIST.md).

    python3 <project>/audio/build/build.py            # full rebuild (alignment cached in audio/tmp)
    python3 <project>/audio/build/build.py --realign  # also redo the pocketsphinx alignment

Everything is synthesised with numpy/scipy. No network.
"""
import json, os, re, sys, subprocess
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly, lfilter
from scipy.ndimage import minimum_filter1d, uniform_filter1d, maximum_filter1d
import pyloudnorm as pyln

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # <project>/audio, wherever the kit was copied
BRIEFS = os.path.join(os.path.dirname(ROOT), 'briefs')
TMP = ROOT + '/tmp'
SFXD = ROOT + '/sfx'
BUILD = ROOT + '/build'
for d in (TMP, SFXD, BUILD):
    os.makedirs(d, exist_ok=True)
SPEED = 1.3
FPS = 30
rng = np.random.default_rng(2026)


def log(*a):
    print(*a, flush=True)


# =====================================================================================================
# 0. SCRIPT (BIBLE section 4, verbatim) and tokens
# =====================================================================================================
def read_script():
    txt = open(BRIEFS + '/BIBLE.md', encoding='utf-8').read()
    s = txt.split('```text')[1].split('```')[0].strip()
    paras = [p.strip() for p in s.split('\n\n')]
    assert len(paras) == 18, len(paras)
    return paras


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace('’', "'")).strip("'")


def tokenize(p):
    """-> list of (display_word, norm_word, trailing_punct)."""
    p = p.replace('3 AM', 'three A M')
    p = p.replace('—', '— ')          # keep dash attached to the word before it
    p = re.sub(r'(?<=\w)-(?=\w)', ' ', p)        # forty-pound -> forty pound
    out = []
    for raw in p.split():
        n = norm(raw)
        if not n:
            continue
        disp = re.sub(r"[^A-Za-z']", '', raw.replace('’', "'"))
        tail = re.sub(r"^.*?[A-Za-z']+", '', raw.replace('’', "'"))   # punctuation after the word
        out.append((disp, n, tail))
    return out


PARAS = read_script()
TOK = [tokenize(p) for p in PARAS]
WORDS = []          # global token list
PARA_OF = []
for pi, tk in enumerate(TOK):
    for t in tk:
        WORDS.append(t)
        PARA_OF.append(pi)
NWORD = len(WORDS)
NW = [w[1] for w in WORDS]
PARA_FIRST = [PARA_OF.index(k) for k in range(18)]
PARA_LAST = [len(PARA_OF) - 1 - PARA_OF[::-1].index(k) for k in range(18)]
SHOT_IDS = ['S%02d' % (k + 1) for k in range(18)]

# =====================================================================================================
# 1. DECODE + FORCED ALIGNMENT (pocketsphinx, paragraph by paragraph)
# =====================================================================================================
EXTRA_DICT = {
    'outflew': 'AW T F L UW',
    'thundercloud': 'TH AH N D ER K L AW D',
    'a_letter': 'EY',
    # present in cmudict but pinned here so a dictionary change cannot break the build
    'milo': 'M AY L OW', 'vince': 'V IH N S', 'kevin': 'K EH V IH N', 'mythic': 'M IH TH IH K',
    'blimps': 'B L IH M P S', 'seagulls': 'S IY G AH L Z', 'toothbrush': 'T UW TH B R AH SH',
    'wham': 'W AE M',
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


def make_decoder():
    from pocketsphinx import Decoder
    d = Decoder(samprate=16000, lm=None, bestpath=False, loglevel='FATAL')
    for w, ph in EXTRA_DICT.items():
        if d.lookup_word(w) is None:
            d.add_word(w, ph, True)
    return d


def sphinx_align(x16, words, a, b):
    d = make_decoder()
    ws = []
    for i, w in enumerate(words):
        if w == 'a' and 0 < i < len(words) - 1 and words[i - 1] == 'three' and words[i + 1] == 'm':
            ws.append('a_letter')
        else:
            ws.append(w)
    d.set_align_text(' '.join(ws))
    seg = x16[int(a * 16000):int(b * 16000)]
    d.start_utt()
    d.process_raw(seg.tobytes(), full_utt=True)
    d.end_utt()
    out = []
    for s in d.seg():
        if s.word in ('<s>', '</s>', '<sil>', '(NULL)', '[NOISE]'):
            continue
        out.append([a + s.start_frame / 100.0, a + (s.end_frame + 1) / 100.0])
    return out


def syllables(w):
    return max(1, len(re.findall(r'[aeiouy]+', w)))


def fallback_para(db, words, a, b):
    """energy phrase segmentation + syllable-proportional timing inside each phrase (used only if sphinx fails)."""
    f0, f1 = int(a * 100), int(b * 100)
    loud = db[f0:f1] > -45
    idx = np.where(loud)[0]
    s0, s1 = (f0 + idx[0]) / 100, (f0 + idx[-1] + 1) / 100
    syl = np.array([syllables(w) for w in words], float)
    c = np.concatenate([[0], np.cumsum(syl)]) / syl.sum()
    return [[s0 + c[i] * (s1 - s0), s0 + c[i + 1] * (s1 - s0)] for i in range(len(words))]


def align_all(force=False):
    cache = TMP + '/words_orig.json'
    if os.path.exists(cache) and not force:
        return json.load(open(cache))
    import soundfile as _sf
    x16, _ = _sf.read(TMP + '/narr16.wav', dtype='int16')
    x48, _ = _sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    dur = len(x16) / 16000
    # pass A: global alignment, only used to locate the 17 paragraph gaps
    g = sphinx_align(x16, NW, 0, dur)
    assert len(g) == NWORD, (len(g), NWORD)
    bnd = [0.0]
    for k in range(17):
        e, s = g[PARA_LAST[k]][1], g[PARA_FIRST[k + 1]][0]
        # snap the paragraph boundary to the middle of the silence run between the two words
        f0, f1 = int(e * 100) - 10, int(s * 100) + 10
        sil = db[f0:f1] < -50
        best, k0 = (0, 0, 0), None
        for j in range(len(sil) + 1):
            if j < len(sil) and sil[j]:
                k0 = j if k0 is None else k0
            elif k0 is not None:
                if j - k0 > best[0]:
                    best = (j - k0, k0, j)
                k0 = None
        bnd.append((f0 + (best[1] + best[2]) / 2) / 100 if best[0] else (e + s) / 2)
    bnd.append(dur)
    # pass B: per paragraph
    res, method = [], []
    for k in range(18):
        ws = NW[PARA_FIRST[k]:PARA_LAST[k] + 1]
        try:
            a = sphinx_align(x16, ws, bnd[k], bnd[k + 1])
            ok = len(a) == len(ws)
        except Exception as ex:          # noqa
            ok = False
        if ok:
            # sanity: first/last word must sit at the paragraph's audio boundaries (+-0.12 s)
            f0, f1 = int(bnd[k] * 100), int(bnd[k + 1] * 100)
            li = np.where(db[f0:f1] > -45)[0]
            ls, le = (f0 + li[0]) / 100, (f0 + li[-1] + 1) / 100
            ok = abs(a[0][0] - ls) < 0.12 and abs(a[-1][1] - le) < 0.12
            # words must be monotonic, non-degenerate
            ok = ok and all(a[i][1] > a[i][0] for i in range(len(a))) and \
                all(a[i + 1][0] >= a[i][0] for i in range(len(a) - 1))
        if not ok:
            a = fallback_para(db, ws, bnd[k], bnd[k + 1])
            method.append('fallback')
        else:
            method.append('sphinx')
        res.extend(a)
    # refine onsets: a word whose first 5 ms frames are near-silent (< -50 dB: a pause or a stop closure the
    # aligner gave to the word) starts at the first frame above -50 dB (never past 40 % of the word)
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
        f = int(e * 200) - 1
        if db5[f] < -72:   # word end in silence: pull back to last sound
            j = f
            while j > int(res[i][0] * 200) and db5[j] < -70:
                j -= 1
            res[i][1] = (j + 1) / 200
    out = {'bnd': bnd, 'method': method, 'words': [{'w': NW[i], 's': res[i][0], 'e': res[i][1]} for i in range(NWORD)],
           'global': g}
    json.dump(out, open(cache, 'w'), indent=0)
    return out


def verify_alignment(AL):
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    W = AL['words']
    log('\n=== ALIGNMENT (original-speed times; on=max dB in first 80 ms, pre=mean dB 30 ms before) ===')
    nflag = 0
    for k in range(18):
        a, b = AL['bnd'][k], AL['bnd'][k + 1]
        f0, f1 = int(a * 100), int(b * 100)
        li = np.where(db[f0:f1] > -45)[0]
        ls, le = (f0 + li[0]) / 100, (f0 + li[-1] + 1) / 100
        i0, i1 = PARA_FIRST[k], PARA_LAST[k]
        log(f'-- P{k + 1:02d} [{AL["method"][k]}] audio {ls:.2f}-{le:.2f}  first "{W[i0]["w"]}" {W[i0]["s"]:.2f} '
            f'(d{W[i0]["s"] - ls:+.2f})  last "{W[i1]["w"]}" {W[i1]["e"]:.2f} (d{W[i1]["e"] - le:+.2f})')
        line = []
        for i in range(i0, i1 + 1):
            s, e = W[i]['s'], W[i]['e']
            on = db[int(s * 100):int(s * 100) + 8].max()
            body = db[int(s * 100):max(int(e * 100), int(s * 100) + 1)].max()
            gd = AL['global'][i][0] - s
            fl = ''
            if body < -40:
                fl += '!QUIET'
            if abs(gd) > 0.10:
                fl += f'!G{gd:+.2f}'
            if fl:
                nflag += 1
            line.append(f'{W[i]["w"]}[{s:.2f}-{e:.2f} {on:.0f}dB{fl}]')
        for j in range(0, len(line), 6):
            log('   ' + ' '.join(line[j:j + 6]))
    log(f'alignment flags (quiet word body or >0.10 s disagreement with global pass): {nflag}')
    return nflag


# =====================================================================================================
# 2-4. TIGHTEN, SPEED UP, TIMELINE
# =====================================================================================================
COMEDIC_BEFORE = [['forty', 'pounds'], ['did', 'nothing'], ['only', 'ate', 'rocks'], ['huge', 'mistake'],
                  ['honestly', "i'm", 'completely'], ['did', 'you', 'spot']]


def find_seq(seq, start=0):
    for k in range(start, NWORD - len(seq) + 1):
        if NW[k:k + len(seq)] == seq:
            return k
    raise ValueError(seq)


def wi(word, nth=0, after=0):
    hits = [k for k in range(after, NWORD) if NW[k] == word]
    return hits[nth]


COMEDIC_IDX = [find_seq(s) for s in COMEDIC_BEFORE]


def boundary_class(i):
    """gap between word i and i+1 -> (kind, final target seconds)"""
    if (i + 1) in COMEDIC_IDX:
        return 'beat', 0.26
    if PARA_OF[i + 1] != PARA_OF[i]:
        return 'para', 0.20
    tail = WORDS[i][2]
    if re.search(r'[.?!]', tail):
        return 'sent', 0.14
    if '—' in tail:
        return 'dash', 0.14
    return 'in', 0.08


def silence_runs(db, a, b, th=-50.0, minlen=5):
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
    """For each word boundary, decide an edit (delete or insert) in ORIGINAL-speed time.
    extra_final: {boundary i: extra seconds (final timeline) added to the target}.  Returns list of edits
    (pos_orig_s, delta_orig_s) with delta<0 delete [pos, pos-delta), delta>0 insert silence at pos, and a log."""
    edits, glog = [], []
    for i in range(NWORD - 1):
        kind, tgt = boundary_class(i)
        tgt = tgt + extra_final.get(i, 0.0)
        tgt_pre = tgt * SPEED
        mid_a = (W[i]['s'] + W[i]['e']) / 2
        mid_b = (W[i + 1]['s'] + W[i + 1]['e']) / 2
        runs = silence_runs(db, max(mid_a, W[i]['e'] - 0.12), min(mid_b, W[i + 1]['s'] + 0.12))
        if not runs:
            if kind in ('beat', 'para') or i in extra_final:
                # no measurable silence: insert at the alignment boundary (rare)
                p = (W[i]['e'] + W[i + 1]['s']) / 2
                edits.append((p, tgt_pre))
                glog.append((i, kind, 0.0, tgt, 'insert-nosil'))
            continue
        r0, r1 = max(runs, key=lambda r: r[1] - r[0])
        L = r1 - r0
        d = L - tgt_pre
        if d > 0.004:
            c0 = r0 + (L - d) / 2
            edits.append((c0, -d))
            glog.append((i, kind, L / SPEED, tgt, 'cut'))
        elif d < -0.004 and (kind in ('beat', 'para', 'sent', 'dash') or i in extra_final):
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
                off += (p - t)          # inside a deleted range: clamp to p
        else:
            if t >= p:
                off += d
    return (t - lead_cut + off) / SPEED


def snap(t):
    return round(t * FPS) / FPS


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


# =====================================================================================================
# BEATS from DIRECTION.md
# =====================================================================================================
def parse_beats():
    txt = open(BRIEFS + '/DIRECTION.md', encoding='utf-8').read()
    shots = re.split(r'\n### S(\d\d) ', txt)
    beats = {}
    for j in range(1, len(shots), 2):
        k = int(shots[j]) - 1
        body = shots[j + 1]
        lst = []
        for m in re.finditer(r'^- b(\d+) "(.+)$', body, re.M):
            q = m.group(2).split('"  ')[0].strip('"')
            ws = [norm(w) for w in re.sub(r'(?<=\w)-(?=\w)', ' ', q.replace('3 AM', 'three A M')
                                          .replace('—', ' ')).split()]
            ws = [w for w in ws if w]
            lst.append((int(m.group(1)), q, ws))
        beats[k] = lst
    out = {}
    for k in range(18):
        start = PARA_FIRST[k]
        res = []
        for b, q, ws in beats[k]:
            seq = ws[:3]
            idx = find_seq(seq, start)
            assert PARA_OF[idx] == k, (k, b, seq)
            res.append((b, idx, q))
            start = idx + 1
        assert res[0][1] == PARA_FIRST[k], k
        out[k] = res
    return out


def stage_timeline(realign=False):
    decode()
    AL = align_all(force=realign)
    nflag = verify_alignment(AL)
    W = AL['words']
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    BEATS = parse_beats()
    lead_cut = W[0]['s'] - 0.03 * SPEED
    assert lead_cut >= 0
    I = dict(head=wi('head'), rocks=wi('rocks'), m=PARA_LAST[7], universe=wi('universe'), strap=wi('strap'),
             hands=wi('hands'), broke=wi('broke'), moon2=wi('moon', 1))
    # payoff sounds at the end of shots: (shot index, function(fs, fe) -> payoff start time)
    PAYOFF = {
        5: ('s06_bonk', lambda fs, fe: fe[I['head']] - 0.02),
        6: ('s07_crunch', lambda fs, fe: fe[I['rocks']] + 0.04),
        7: ('s08_ceiling', lambda fs, fe: fe[I['m']] + 0.03),
        12: ('s13_echo', lambda fs, fe: fe[I['universe']] + 0.02),
        13: ('s14_snap', lambda fs, fe: fe[I['strap']] + 0.03),
        14: ('s15_thump', lambda fs, fe: fe[I['hands']] + 0.03),
        15: ('s16_drop', lambda fs, fe: fe[I['broke']] + 0.03 + 0.35),
        16: ('s17_twinkle', lambda fs, fe: fs[I['moon2']]),
    }
    extra = {}
    for it in range(12):
        edits, glog = plan_gaps(W, db, extra)
        fs = [map_time(W[i]['s'], edits, lead_cut) for i in range(NWORD)]
        fe = [map_time(W[i]['e'], edits, lead_cut) for i in range(NWORD)]
        starts = [0.0] + [snap(fs[PARA_FIRST[k]] - 0.07) for k in range(1, 18)]
        changed = False
        for k, (nm, fn) in PAYOFF.items():
            have = starts[k + 1] - fn(fs, fe)
            if have < 0.6 + 1e-6:
                extra[PARA_LAST[k]] = extra.get(PARA_LAST[k], 0.0) + (0.6 - have) + 0.012
                changed = True
        if not changed:
            break
    assert not changed, 'payoff holds did not converge'
    freeze = fe[-1] + 0.15
    END = snap(freeze + 1.4)
    # ---- render tightened audio ----
    N = 240
    segs, pos = [], nsamp(lead_cut)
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
    # verify the ffmpeg speed-up against an exact polyphase resample (lag must be ~0)
    ref = resample_poly(y, 10, 13)
    a0 = int(10 * SR)
    seg_a, seg_b = ys[a0:a0 + SR * 4], ref[a0:a0 + SR * 4]
    cc = fftconvolve(seg_a, seg_b[::-1])
    lag = int(np.argmax(cc)) - (len(seg_b) - 1)
    log(f'\nspeed-up: ffmpeg len {len(ys)} vs expected {len(y) / SPEED:.0f}; lag vs polyphase {lag} samples')
    if lag != 0:
        ys = np.roll(ys, -lag)
    # ---- tables ----
    shots = []
    for k in range(18):
        shots.append({'id': SHOT_IDS[k], 'start': starts[k], 'end': starts[k + 1] if k < 17 else END,
                      'line': PARAS[k]})
    BEAT_OF = [0] * NWORD
    for k in range(18):
        for b, idx, q in BEATS[k]:
            for j in range(idx, PARA_LAST[k] + 1):
                BEAT_OF[j] = b
    return dict(AL=AL, W=W, fs=fs, fe=fe, edits=edits, glog=glog, extra=extra, starts=starts, END=END,
                freeze=freeze, shots=shots, BEATS=BEATS, BEAT_OF=BEAT_OF, voice=ys, I=I, PAYOFF=PAYOFF,
                nflag=nflag, lead_cut=lead_cut)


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


SFX = {}


def make_sfx(T):
    D = {}
    # ---------- S01 ----------
    d = 1.6
    t = tt(d)
    w = noise_sweep(d, 350, 2600, q=1.2, curve=0.8) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.2
    w += 0.25 * noise_sweep(d, 180, 700, q=0.8) * np.sin(np.pi * np.clip(t / d, 0, 1))
    shimmer = np.sin(osc_phase(520 * 2 ** (1.2 * t / d))) * 0.08 * np.sin(np.pi * t / d) ** 2
    w = w * np.minimum(1, t / 0.12) + shimmer       # starts on sample 0, 120 ms swell (no click)
    D['s01_whoosh'] = stereo_reverb(pan_st(peaknorm(w), np.linspace(-0.6, 0.6, len(w))), 0.8, 0.25)
    # quadcopter: 4 rotors, blade-pass ~190 Hz, beating, doppler as it flies in from the right and stops
    d = max(1.5, T['starts'][1] - T['fs'][T['I']['b5']] + 0.1)
    t = tt(d)
    dop = 1 + 0.06 * np.exp(-t / 0.5) - 0.025 * (1 - np.exp(-t / 0.5)) * np.exp(-np.maximum(0, t - 1.2) / 0.4)
    hum = np.zeros(len(t))
    for k, f in enumerate([186, 191, 197, 203]):
        ph = osc_phase(f * dop * (1 + 0.004 * np.sin(2 * np.pi * (0.7 + 0.3 * k) * t)))
        hum += (np.sin(ph) + 0.55 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph) + 0.18 * np.sin(5 * ph)) / 4
    hum += 0.25 * bp(rng.standard_normal(len(t)), 1500, 5000) * (0.6 + 0.4 * np.sin(2 * np.pi * 190 * dop * t))
    hum = lp(hum, 3500) * np.minimum(1, t / 0.6) * adsr(len(t), 0.01, 0.25)
    D['s01_drone'] = pan_st(peaknorm(hum), np.linspace(0.8, 0.15, len(t)) ** 1)
    # ---------- S02 ----------
    def coin(f1, f2, gap=0.07, dur=0.9):
        o = np.zeros(nsamp(dur))
        add_at(o, bell(f1, 0.2, 0.05, ratios=(1, 2, 3), amps=(1, .3, .15)), 0)
        add_at(o, bell(f2, dur - gap, 0.28, ratios=(1, 2, 3, 4.2), amps=(1, .35, .2, .1)), gap)
        return o
    c = pan_st(coin(988, 1319), -0.25)
    c = pad_to(c, len(c) + nsamp(0.3)) + 0.5 * pad_to(sparkle(0.6, 10, 4000, 9000, seed=11), len(c) + nsamp(0.3))
    D['s02_cash'] = stereo_reverb(c, 0.9, 0.2)
    c = np.zeros((nsamp(1.2), 2))
    for k, f in enumerate([1568, 1976, 2349, 3136]):
        add_at(c, pan_st(bell(f, 0.8, 0.25, ratios=(1, 2.01, 3.0), amps=(1, .3, .1)), -0.4 + 0.27 * k), k * 0.045, 0.8)
    c += 0.6 * pad_to(sparkle(0.9, 16, 5000, 11000, seed=12), len(c))
    D['s02_diamonds'] = stereo_reverb(c, 1.0, 0.25)
    c = pan_st(coin(784, 1175, 0.09, 1.1), 0.25)
    c += 0.7 * pad_to(sparkle(0.9, 14, 3000, 8000, seed=13), len(c))
    D['s02_chests'] = stereo_reverb(c, 1.0, 0.25)
    t = tt(0.22)
    f = 320 * (1400 / 320) ** ((t / 0.16).clip(0, 1) ** 0.7)
    up = (np.sin(osc_phase(f)) + 0.25 * np.sin(2 * osc_phase(f))) * adsr(len(t), 0.004, 0.08)
    D['s02_up'] = reverb(peaknorm(up), 0.4, 0.15)
    t = tt(0.32)
    f = 1100 * (180 / 1100) ** ((t / 0.26).clip(0, 1) ** 1.3)
    dn = (np.sin(osc_phase(f)) + 0.2 * np.sin(2 * osc_phase(f))) * adsr(len(t), 0.004, 0.06)
    o = np.zeros(nsamp(0.7))
    add_at(o, dn, 0)
    add_at(o, thud(0.35, 140, 55, 0.08, 0.02, 0.5, 600, 1.4), 0.27, 1.0)
    D['s02_down'] = reverb(peaknorm(o), 0.4, 0.15)
    # ---------- S03 ----------
    def clank(base, seed):
        r = np.random.default_rng(seed)
        fr = [base * x for x in (1, 2.33, 3.71, 5.12, 6.9, 8.85)]
        m = modes(fr, [1, .8, .7, .5, .35, .2], [0.22, 0.15, 0.11, 0.08, 0.06, 0.04], 0.9, 0.01)
        o = 0.55 * m + 0.9 * thud(0.9, 120, 50, 0.12, 0.015, 0.6, 500, 2.0)
        o[:nsamp(0.006)] += 0.8 * click(0.006, 1500, 9000, 0.0015)
        return reverb(peaknorm(o * adsr(len(o), 0.0005, 0.1)), 0.5, 0.18)
    D['s03_clank1'] = clank(205, 1)
    D['s03_clank2'] = clank(188, 2)
    d = 1.3
    t = tt(d)
    rw = noise_sweep(d, 300, 3200, q=1.0, curve=0.5) * (np.minimum(1, t / 0.05) * np.exp(-t / 0.55))
    rw += 0.5 * lp(rng.standard_normal(len(t)), 220) * np.exp(-t / 0.3)
    wh = 0.18 * np.sin(osc_phase(900 * (2.2 ** (t / d)))) * np.exp(-t / 0.5)
    D['s03_launch'] = stereo_reverb(pan_st(peaknorm(rw + wh), np.linspace(0, -0.5, len(t))), 0.9, 0.2)
    def twinkle(seed, base=2093):
        o = np.zeros((nsamp(2.0), 2))
        r = np.random.default_rng(seed)
        for k, m_ in enumerate([0, 7, 12, 16, 19]):
            add_at(o, pan_st(bell(base * 2 ** (m_ / 12), 1.4, 0.5, ratios=(1, 2.0, 3.01), amps=(1, .25, .1)),
                             r.uniform(-.6, .6)), k * 0.07, 0.8 - 0.1 * k)
        return stereo_reverb(o, 2.2, 0.45, 7000, 0.03)
    D['s03_twinkle'] = twinkle(4, 4186)
    # ---------- S04 ----------
    d = 1.5
    t = tt(d)
    f = np.where(t < 0.42, 1175 * (1 + 0.04 * np.minimum(1, t / 0.05) - 0.04), 0)
    f2 = 880 + (1175 - 880) * np.exp(-(t - 0.42).clip(0) / 0.05)
    f = np.where(t < 0.42, 1175, f2) * (1 + 0.012 * np.sin(2 * np.pi * 6 * t) * (t > 0.5))
    a = np.where(t < 0.42, adsr(len(t), 0.03, 0.01), 1.0)
    a = np.minimum(np.where(t < 0.40, 1, np.clip(1 - (t - 0.40) / 0.03, 0.55, 1)), 1) * adsr(len(t), 0.03, 0.4)
    a *= 1 + 0.25 * np.sin(2 * np.pi * 6 * t) * (t > 0.6)       # "wah" amplitude vibrato
    ws = np.sin(osc_phase(f)) + 0.08 * np.sin(2 * osc_phase(f))
    breath = bp(rng.standard_normal(len(t)), 900, 2600) * 0.06
    D['s04_whistle'] = stereo_reverb(peaknorm((ws + breath) * a), 2.0, 0.45, 5000, 0.06)
    d = 1.7
    o = np.zeros((nsamp(d + 0.6), 2))
    r = np.random.default_rng(21)
    tc = 0.0
    while tc < d:
        dens = 7 + 18 * np.sin(np.pi * min(1, tc / d)) ** 0.8
        base = r.uniform(2400, 4200)
        cl = modes([base, base * 1.48, base * 2.11, base * 2.83], [1, .7, .5, .3], [0.09, 0.06, 0.05, 0.03], 0.35,
                   0.01)
        cl[:nsamp(0.002)] += 0.5 * click(0.002)
        add_at(o, pan_st(cl, r.uniform(-0.6, 0.6)), tc, r.uniform(0.35, 1.0))
        tc += r.exponential(1 / dens)
    for k, tb in enumerate([0.35, 0.8, 1.25]):     # heavier coins landing in the bucket
        cl = modes([1350, 2040, 3210, 4400], [1, .8, .5, .3], [0.25, 0.18, 0.12, 0.08], 0.6, 0.01)
        add_at(o, pan_st(cl, 0.1), tb, 0.8)
    D['s04_coinrain'] = stereo_reverb(o * 0.6, 0.6, 0.2)
    o = thud(0.5, 160, 90, 0.09, 0.02, 0.6, 900, 1.3)
    o += 0.5 * modes([240, 560, 910], [1, .6, .3], [0.07, 0.05, 0.03], 0.5)
    o[:nsamp(0.004)] += 0.3 * click(0.004, 800, 5000, 0.001)
    D['s04_chest'] = reverb(peaknorm(o), 0.4, 0.15)
    # ---------- S05 ----------
    D['s05_trumpet'] = trumpet_sting()
    D['s05_sparkle'] = stereo_reverb(sparkle(0.9, 22, 3500, 9500, seed=31), 1.2, 0.3)
    # ---------- S06 ----------
    t = tt(0.32)
    f = 700 * (1500 / 700) ** np.clip(t / 0.12, 0, 1) * (1 - 0.15 * np.clip((t - 0.15) / 0.15, 0, 1))
    f *= 1 + 0.03 * np.sin(2 * np.pi * 28 * t)
    D['s06_bwoop'] = reverb(peaknorm(np.sin(osc_phase(f)) * adsr(len(t), 0.01, 0.1)), 0.3, 0.1)
    p_ = modes([3150, 4630, 6820, 8100], [1, .5, .3, .15], [0.18, 0.1, 0.06, 0.04], 0.6, 0.005)
    p_[:nsamp(0.002)] += 0.4 * click(0.002)
    D['s06_penny'] = reverb(peaknorm(p_), 0.6, 0.2)
    o = np.zeros(nsamp(0.9))
    for k in range(6):
        f0 = 520 - 28 * k + (30 if k % 2 == 0 else 0)
        add_at(o, formant_blip(f0, 0.085, 'a'), k * 0.125, 1.0 - 0.06 * k)
    D['s06_laugh'] = pan_st(reverb(peaknorm(o), 0.4, 0.15), 0.0)
    D['s06_bonk'] = bonk()
    # ---------- S07 ----------
    o = thud(0.9, 90, 34, 0.3, 0.03, 0.5, 300, 2.4, mid=0.7)
    crack = grains(0.25, 300, 800, 5000, seed=71, amp_env=lambda u: np.exp(-u * 4))
    o = pad_to(o, len(o))
    add_at(o, crack, 0.005, 0.35)
    D['s07_thud'] = reverb(peaknorm(o), 0.5, 0.15)
    D['s07_crunch'] = rock_crunch(0.55, 72, slow=True)
    # ---------- S08 ----------
    for k, f in enumerate([880, 1109, 1319]):
        o = bell(f, 1.0, 0.45, ratios=(1, 2.0, 3.0, 4.2), amps=(1, .4, .15, .08))
        o[:nsamp(0.002)] += 0.2 * click(0.002)
        D['s08_ding%d' % (k + 1)] = reverb(peaknorm(o), 0.7, 0.2)
    o = thud(0.5, 170, 90, 0.07, 0.015, 0.8, 1200, 1.6)
    add_at(o, grains(0.12, 400, 1500, 6000, seed=81, amp_env=lambda u: np.exp(-u * 6)), 0.0, 0.15)   # plaster
    D['s08_ceiling'] = reverb(peaknorm(o), 0.35, 0.12)
    # ---------- S09 ----------
    d = 2.0
    t = tt(d)
    wnd = noise_sweep(d, 400, 1300, q=3.0, curve=1.0) * np.sin(np.pi * t / d) ** 1.5
    wnd += 0.4 * noise_sweep(d, 900, 500, q=4.0) * np.sin(np.pi * t / d) ** 2
    D['s09_wind'] = pan_st(peaknorm(wnd), np.linspace(-0.5, 0.5, len(t)))
    o = np.zeros((nsamp(0.9), 2))
    add_at(o, pan_st(squawk(1.0), -0.4), 0.0)
    add_at(o, pan_st(squawk(1.12), 0.45), 0.28, 0.85)
    D['s09_squawk'] = stereo_reverb(o, 0.6, 0.15)
    D['s09_thunder_sfx'] = thunder(2.2)
    o = np.zeros(nsamp(1.0))
    o[:nsamp(0.05)] += grains(0.05, 900, 1000, 6000, seed=91)[:nsamp(0.05)]
    add_at(o, bell(2637, 0.8, 0.3, ratios=(1, 2, 3), amps=(1, .3, .1)), 0.06, 0.6)
    add_at(o, bell(3520, 0.7, 0.25, ratios=(1, 2, 3), amps=(1, .3, .1)), 0.06, 0.5)
    o2 = pad_to(D['s04_coinrain'][:nsamp(0.4)].mean(1) * np.linspace(1, 0, nsamp(0.4)), len(o))
    D['s09_cash'] = reverb(peaknorm(o + 0.5 * o2), 0.5, 0.15)
    o = np.zeros(nsamp(1.0))
    for k, tb in enumerate([0.0, 0.26, 0.5]):
        add_at(o, rock_crunch(0.14, 92 + k, slow=False, mono=True), tb, 0.8 - 0.15 * k)
    D['s09_crunch'] = peaknorm(o)
    # ---------- S10 ----------
    d = max(1.5, T['fs'][T['BEATS'][9][1][1]] - T['starts'][9] + 0.3)
    t = tt(d)
    sh = np.zeros(len(t))
    for k in range(9):
        f0 = 300 * 2 ** (k * 0.5)
        sh += np.sin(osc_phase(f0 * 2 ** (1.5 * t / d))) * (0.5 + 0.5 * np.sin(2 * np.pi * (3 + k) * t)) / (1 + k * .3)
    sh += 0.3 * noise_sweep(d, 1500, 8000, q=2, curve=1)
    sh *= (t / d) ** 1.5 * adsr(len(t), 0.2, 0.15)
    D['s10_shimmer'] = stereo_reverb(pan_st(peaknorm(sh), np.sin(2 * np.pi * 0.5 * t) * 0.5), 1.5, 0.35)
    D['s10_horn'] = epic_horn()
    D['s10_choir'] = choir_pad()
    o = np.zeros(nsamp(1.2))
    add_at(o, grains(0.06, 1200, 800, 5000, seed=101) * 1.2, 0.0)            # "cha" (drawer slam)
    add_at(o, thud(0.15, 200, 120, 0.04, 0.01, 0.3, 900), 0.0, 0.4)
    for f, a in [(2637, 0.6), (3951, 0.5), (5274, 1.0)]:
        add_at(o, bell(f, 0.8, 0.22, ratios=(1, 2.0, 3.0), amps=(1, .25, .1)), 0.11, a)
    st = stereo_reverb(peaknorm(o), 0.8, 0.2)
    D['s10_chaching'] = st + 0.5 * pad_to(sparkle(0.7, 12, 4000, 9000, seed=102), len(st))
    # ---------- S11 ----------
    b1d = T['fs'][T['BEATS'][10][1][1]] - T['fs'][PARA_FIRST[10]]
    D['s11_shout'] = crowd(b1d + 0.2)
    o = np.zeros((nsamp(1.6), 2))
    r = np.random.default_rng(111)
    for k in range(5):
        dd = r.uniform(0.5, 0.8)
        t = tt(dd)
        s_ = noise_sweep(dd, r.uniform(400, 700), r.uniform(2500, 4500), q=1.5, curve=0.6) * np.exp(-t / 0.25)
        s_ *= np.minimum(1, t / 0.02)
        s_ += 0.25 * np.sin(osc_phase(r.uniform(1300, 2000) * 2 ** (t / dd))) * np.exp(-t / 0.2)
        add_at(o, pan_st(s_, np.linspace(r.uniform(-.8, .8), r.uniform(-.3, .3), len(t))), k * 0.22 + r.uniform(0, .05),
               r.uniform(.6, 1))
    D['s11_launches'] = stereo_reverb(o, 0.9, 0.2)
    d = 1.3
    t = tt(d)
    s_ = noise_sweep(d, 250, 4000, q=1.2, curve=0.4) * np.minimum(1, t / 0.03) * np.exp(-t / 0.45)
    s_ += 0.6 * lp(rng.standard_normal(len(t)), 180) * np.exp(-t / 0.35)
    s_ += 0.22 * np.sin(osc_phase(1400 * (1.0 + 0.5 * (1 - np.exp(-t / 0.2))))) * np.exp(-t / 0.35)
    D['s11_vince'] = stereo_reverb(pan_st(peaknorm(s_), np.linspace(-0.2, 0.3, len(t))), 1.0, 0.2)
    D['s11_creak'] = creak(1.0)
    # ---------- S12 ----------
    for k, (f, pdir) in enumerate([(1250, 1), (1500, -1), (1050, 1)]):
        D['s12_zoom%d' % (k + 1)] = zoom_by(f, pdir, 0.8, seed=120 + k)
    o = thud(0.6, 110, 45, 0.16, 0.015, 0.5, 400, 2.2)
    o += 0.4 * modes([262, 618, 990, 1410], [1, .7, .4, .2], [0.25, 0.15, 0.1, 0.06], 0.6, 0.01)
    o[:nsamp(0.004)] += 0.6 * click(0.004, 1000, 8000, 0.001)
    D['s12_thunk'] = reverb(peaknorm(o), 0.6, 0.2)
    t = tt(0.45)
    o = lp(rng.standard_normal(len(t)), 700) * np.exp(-t / 0.06) * np.minimum(1, t / 0.008)
    o += 0.6 * np.sin(osc_phase(110 * np.exp(-t / 0.1) + 60)) * np.exp(-t / 0.07)
    D['s12_flop'] = reverb(peaknorm(o), 0.4, 0.15)
    # ---------- S13 ----------
    D['s13_grab'] = stereo_reverb(sparkle(0.7, 14, 3000, 8000, seed=131), 1.0, 0.25)
    D['s13_clang'] = shovel_clang()
    t = tt(0.22)
    D['s13_snatch'] = pan_st(peaknorm(noise_sweep(0.22, 1500, 6000, q=1.5) * np.sin(np.pi * t / 0.22) ** 2),
                             np.linspace(0.5, -0.5, len(t)))
    D['s13_echo'] = echo_tail()
    # ---------- S14 ----------
    b2s = T['fs'][T['BEATS'][13][1][1]]
    b3s = T['fs'][T['BEATS'][13][2][1]]
    nsteps = max(3, int((b3s - b2s - 0.1) / 0.42))
    o = np.zeros(nsamp(0.42 * nsteps + 0.4))
    for k in range(nsteps):
        st = thud(0.25, 150 + 15 * (k % 2), 90, 0.05, 0.01, 0.7, 700, 1.2)
        add_at(o, st, k * 0.42, 0.9 - 0.04 * k)
    D['s14_plod'] = reverb(peaknorm(o), 0.3, 0.1)
    D['s14_chomp'] = chomp()
    D['s14_snap'] = strap_snap()
    # ---------- S15 ----------
    d = max(1.2, T['fs'][T['BEATS'][14][1][1]] - T['fs'][PARA_FIRST[14]] + 0.1)
    t = tt(d)
    f = 180 * 2 ** (3.2 * (t / d) ** 1.4)
    ch = bl_saw(f, 20, 6000) * 0.5 + np.sin(osc_phase(f * 2.003)) * 0.4
    ch *= 1 + 0.5 * np.sin(osc_phase(4 + 18 * (t / d) ** 2))
    ch = ch * (0.2 + 0.8 * (t / d) ** 1.5) * adsr(len(t), 0.1, 0.04)
    ch += 0.3 * noise_sweep(d, 800, 7000, q=2, curve=1.5) * (t / d) ** 2
    D['s15_charge'] = stereo_reverb(peaknorm(lp(ch, 7000)), 0.8, 0.2)
    D['s15_whoosh'] = firework_whoosh()
    o = np.zeros((nsamp(2.2), 2))
    for k, (f, pn) in enumerate([(2349, -0.2), (3520, 0.3), (4699, 0.0)]):
        add_at(o, pan_st(bell(f, 1.6, 0.6, ratios=(1, 2.0, 3.0), amps=(1, .3, .1)), pn), k * 0.04, 1 - 0.25 * k)
    o += 0.6 * pad_to(sparkle(1.0, 18, 4000, 10000, seed=151), len(o))
    D['s15_ding'] = stereo_reverb(o, 1.8, 0.35, 7000, 0.02)
    o = thud(0.6, 120, 55, 0.12, 0.02, 0.6, 500, 2.0)
    add_at(o, 0.3 * modes([700, 1130, 1690], [1, .6, .4], [0.12, 0.08, 0.05], 0.4), 0.0)
    add_at(o, 0.35 * D['s04_coinrain'][:nsamp(0.4)].mean(1) * np.linspace(1, 0, nsamp(0.4)), 0.02)
    D['s15_thump'] = reverb(peaknorm(o), 0.5, 0.15)
    # ---------- S16 ----------
    d = max(1.5, T['fs'][T['BEATS'][15][2][1]] - T['fs'][PARA_FIRST[15]] + 0.2)
    t = tt(d)
    f = 85 * 2 ** (1.0 * t / d)
    h = np.sin(osc_phase(f)) + 0.5 * np.sin(2 * osc_phase(f)) + 0.25 * np.sin(3 * osc_phase(f * 1.003))
    h *= (1 + 0.3 * np.sin(2 * np.pi * (3 + 4 * t / d) * t))
    h = lp(h, 900) * (0.3 + 0.7 * t / d) * adsr(len(t), 0.4, 0.08)
    D['s16_hum'] = pan_st(peaknorm(h), 0.0)
    D['s16_scratch'] = record_scratch()
    d = 1.1
    t = tt(d)
    g = noise_sweep(d, 3500, 180, q=1.2, curve=0.7) * np.minimum(1, t / 0.03) * np.exp(-t / 0.5)
    g += 0.3 * np.sin(osc_phase(1600 * (0.15 ** (t / d)))) * np.exp(-t / 0.5)
    g += 0.5 * lp(rng.standard_normal(len(t)), 150) * np.sin(np.pi * t / d)
    D['s16_drop'] = stereo_reverb(peaknorm(g), 0.8, 0.2)
    # ---------- S17 ----------
    d = max(1.2, T['fs'][T['BEATS'][16][1][1]] - T['fs'][PARA_FIRST[16]] + 0.1)
    t = tt(d)
    f = 2100 * (650 / 2100) ** (t / d)
    fw = np.sin(osc_phase(f)) * (0.3 + 0.7 * t / d) * adsr(len(t), 0.05, 0.05)
    fw += 0.3 * noise_sweep(d, 600, 1500, q=2) * (0.4 + 0.6 * t / d)
    D['s17_fall'] = stereo_reverb(peaknorm(fw), 0.6, 0.15)
    D['s17_thud'] = lawn_thud()
    o = np.zeros(nsamp(1.2))
    t = tt(0.12)
    pl = np.sin(osc_phase(500 * (1 + 3 * (1 - np.exp(-t / 0.02))))) * np.exp(-t / 0.035)
    add_at(o, pl, 0.0)
    t = tt(0.6)
    add_at(o, bp(rng.standard_normal(len(t)), 900, 6000) * np.exp(-t / 0.12) * np.minimum(1, t / 0.01), 0.01, 0.6)
    for k in range(5):
        add_at(o, bell(2000 + 600 * k, 0.5, 0.12, ratios=(1, 2.4), amps=(1, .2)), 0.08 + 0.06 * k + rng.uniform(0, 0.03),
               0.25)
    D['s17_splash'] = stereo_reverb(peaknorm(o), 0.6, 0.2)
    D['s17_twinkle'] = twinkle(5, 4699)
    # ---------- S18 ----------
    o = np.zeros((nsamp(1.6), 2))
    for k, m_ in enumerate([0, 4, 8, 10]):          # whole-tone "question" figure
        add_at(o, pan_st(bell(1046.5 * 2 ** (m_ / 12), 1.0, 0.35, ratios=(1, 2.0, 3.0, 4.1),
                              amps=(1, .35, .12, .06)), -0.3 + 0.2 * k), k * 0.12, 0.9)
    D['s18_chime'] = stereo_reverb(o, 1.2, 0.3)
    D['s18_bite'] = rock_crunch(0.2, 181, slow=False, mono=True, soft=True)
    o = np.zeros((nsamp(2.0), 2))
    add_at(o, pan_st(bell(1760, 1.6, 0.55, ratios=(1, 2.0, 3.0, 4.2), amps=(1, .4, .15, .06)), 0), 0)
    add_at(o, pan_st(bell(2637, 1.4, 0.4, ratios=(1, 2.0, 3.0), amps=(1, .3, .1)), 0.2), 0.0, 0.5)
    o += 0.4 * pad_to(sparkle(0.8, 14, 4000, 10000, seed=182), len(o))
    o[:nsamp(0.003)] += 0.2 * pan_st(click(0.003), 0)
    D['s18_ding'] = stereo_reverb(o, 1.0, 0.25)
    out = {}
    for k, v in D.items():
        v = np.asarray(v, float)
        # trim trailing near-silence, normalise peak to 1
        a = np.abs(v) if v.ndim == 1 else np.abs(v).max(1)
        nz = np.where(a > 1e-4 * a.max())[0]
        v = v[:nz[-1] + 1]
        v = peaknorm(v, 1.0)
        fade = min(len(v) // 4, nsamp(0.02))
        fe_ = np.linspace(1, 0, fade)
        if v.ndim == 2:
            v[-fade:] *= fe_[:, None]
        else:
            v[-fade:] *= fe_
        out[k] = v
        sf.write(f'{SFXD}/{k}.wav', v.astype(np.float32), SR, subtype='PCM_24')
    return out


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


def build_music(T):
    END = T['END']
    n = nsamp(END)
    st = T['starts']
    fs, fe = T['fs'], T['fe']
    tracks = {}
    gates = []      # (t, kind) hard stops

    def sect(name):
        tracks[name] = Track(n + nsamp(3))
        return tracks[name]
    # M1: S01-S06, starts on sample 0
    m1 = sect('M1')
    m1_bouncy(m1, 0.0, st[6])
    # S07 silence, soft pickup on the last beat before S08 (two marimba 16ths + soft shaker)
    pk = sect('pickup')
    B = 60 / 118
    for k, m in enumerate([72, 74, 76, 77]):
        pk.add(i_marimba(m, 0.4), st[7] - B + k * B / 4, 0.16 + 0.03 * k, -0.2, 0.2)
    # M1b: S08-S09
    m1b = sect('M1b')
    m1b_training(m1b, st[7], st[9])
    # M2: S10 build .. S13
    m2 = sect('M2')
    t_huge = fs[PARA_FIRST[13]]
    sil0 = t_huge - 0.15
    m2_epic(m2, st[9], st[10], 0)
    m2_epic(m2, st[10], st[11], 1)
    m2_epic(m2, st[11], st[12], 2)
    m2_epic(m2, st[12], sil0, 4)
    # swell into the S13 cut
    m2.add(pan_st(i_cymbal(1.2, 1.0, swell=True), 0), st[12] - 1.2, 0.10, 0, 0.2)
    # S14: thin tension pad after the silence
    m2t = sect('M2_tension')
    d14 = st[14] - t_huge
    pad = i_pad([57, 69, 70], d14 + 0.2, 1.0, 1100, trem=7.5, att=0.8, rel=0.2)
    m2t.add(np.stack([pad, pad * 0.9], 1), t_huge, 0.30, 0, 0.4)
    for k in range(int(d14 / (2 * B))):       # soft low heartbeat pulse
        m2t.add(i_taiko(), t_huge + 0.4 + k * 2 * B, 0.18, 0, 0.1)
        m2t.add(i_taiko(), t_huge + 0.4 + k * 2 * B + 0.22, 0.10, 0, 0.1)
    # S15: biggest
    m2b = sect('M2_big')
    m2_epic(m2b, st[14], st[15], 4, melody=True)
    m2b.add(pan_st(i_cymbal(2.5, 1.0), 0.15), st[14], 0.22, 0, 0.3)
    m2b.add(i_taiko(big=True), st[14], 0.6, 0, 0.3)
    m2b.add(pan_st(i_cymbal(1.0, 1.0, swell=True), 0), st[15] - 1.0, 0.08, 0, 0.2)
    # S16: thin rising tension until the record scratch
    t_scr = fe[T['I']['broke']] + 0.03
    m2r = sect('M2_rise')
    d16 = t_scr - st[15]
    tt16 = tt(d16 + 0.05)
    riser = bl_saw(mtof(57) * 2 ** (1.0 * tt16 / d16), 20, 4000) * 0.5 + bl_saw(mtof(50) * 2 ** (1.0 * tt16 / d16),
                                                                                 20, 4000) * 0.5
    riser = lp(riser, 1800) * (0.25 + 0.75 * (tt16 / d16) ** 1.5) * (1 - 0.4 * (0.5 + 0.5 * np.sin(
        2 * np.pi * (4 + 8 * tt16 / d16) * tt16)))
    m2r.add(np.stack([riser, riser * 0.92], 1), st[15], 0.22, 0, 0.3)
    m2r.add(pan_st(i_drone(26, d16 + 0.05, 1.0, 300, 900), 0), st[15], 0.45, 0, 0.2)
    for k in range(int(d16 / B)):
        m2r.add(i_taiko(), st[15] + k * B, 0.12 + 0.2 * k * B / d16, 0, 0.1)
    # M3: soft re-entry after the S17 thud, full fanfare from S17 b3, resolve on s18_freeze
    m3 = sect('M3')
    t_thud = fs[T['I']['landed']]
    b3 = fs[T['BEATS'][16][2][1]]
    freeze = T['freeze']
    nb = max(4, round((freeze - b3) / (60 / 118)))
    bpm3 = nb * 60 / (freeze - b3)
    soft0 = t_thud + 0.35
    dsoft = b3 - soft0
    padD = i_pad([62, 66, 69, 74], dsoft + 0.3, 1.0, 2200, 0, 0.6, 0.3)
    m3.add(np.stack([padD, padD * 0.9], 1), soft0, 0.22, 0, 0.4)
    for k in range(int(dsoft / (60 / bpm3 / 2))):
        m3.add(i_marimba([74, 78, 81, 86][k % 4], 0.5), soft0 + 0.2 + k * 60 / bpm3 / 2, 0.14, -0.3, 0.3)
    m3_triumph(m3, b3, freeze, bpm3)
    # ---- combine, reverb, gates ----
    rev_ir = room_ir(1.6, None, 5000, 0.02, True, 9)
    SEC_GAIN = {'M1': 1.0, 'pickup': 1.0, 'M1b': 0.95, 'M2': 0.75, 'M2_tension': 1.0, 'M2_big': 0.62,
                'M2_rise': 1.0, 'M3': 0.85}
    out = np.zeros((n, 2))
    for name, tr in tracks.items():
        wet = np.zeros_like(tr.wet)
        m = tr.wet.mean(1)
        nz = np.where(np.abs(m) > 0)[0]
        if len(nz):
            a0, a1 = nz[0], min(len(m), nz[-1] + len(rev_ir))
            for c in range(2):
                w = fftconvolve(m[a0:nz[-1] + 1], rev_ir[:, c])
                wet[a0:a0 + len(w), c] += w[:len(wet) - a0]
        s = (tr.dry + wet)[:n] * SEC_GAIN[name]
        # per-section windows (hard stops land on cuts)
        g = np.ones(n)
        if name == 'M1':
            g = window(n, 0.0, st[6], 0.0, 0.012)
        elif name == 'M1b':
            g = window(n, st[7], st[9], 0.0, 0.08)
        elif name == 'M2':
            g = window(n, st[9], sil0, 0.0, 0.01)
        elif name == 'M2_tension':
            g = window(n, t_huge, st[14], 0.01, 0.05)
        elif name == 'M2_big':
            g = window(n, st[14], st[15], 0.0, 0.08)
        elif name == 'M2_rise':
            g = window(n, st[15], t_scr + 0.02, 0.0, 0.015)
        elif name == 'M3':
            g = window(n, soft0, END, 0.15, 0.0)
            # natural ring-out after the final hit, guaranteed silent by END
            i0, i1 = nsamp(freeze + 0.9), n
            g[i0:i1] *= np.linspace(1, 0, i1 - i0) ** 2
        out += s * g[:, None]
    # protect the 0.15 s total silence before "Huge mistake." (music and all)
    out[nsamp(sil0):nsamp(t_huge)] = 0
    return out, dict(sil0=sil0, t_huge=t_huge, t_scr=t_scr, soft0=soft0, b3=b3, bpm3=bpm3)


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


# =====================================================================================================
# 5/6. CUES + SFX PLACEMENT
# =====================================================================================================
HERO = {'s06_bonk', 's07_thud', 's07_crunch', 's10_horn', 's13_clang', 's14_chomp', 's14_snap', 's15_whoosh',
        's16_drop', 's17_thud'}


def placements(T):
    fs, fe, st, BE = T['fs'], T['fe'], T['starts'], T['BEATS']

    def w(word, k, nth=0):
        """index of the nth occurrence of word inside paragraph k"""
        idx = wi(word, nth, PARA_FIRST[k])
        assert PARA_OF[idx] == k, (word, k)
        return idx

    def b(k, j):
        return fs[BE[k][j - 1][1]]
    P = []   # (sfx name, time, peak dB relative to voice peak, pan override or None)
    P += [('s01_whoosh', 0.0, -8), ('s01_drone', b(0, 5), -14)]
    P += [('s02_cash', fs[w('cash', 1)], -9), ('s02_diamonds', fs[w('diamonds', 1)], -9),
          ('s02_chests', fs[w('treasure', 1)], -9), ('s02_up', fs[w('float', 1)], -8),
          ('s02_down', fs[w('drop', 1)], -7)]
    P += [('s03_clank1', fs[w('iron', 2)], -4), ('s03_clank2', fs[w('boots', 2)], -4),
          ('s03_launch', fs[w('without', 2)], -6), ('s03_twinkle', fs[w('moon', 2)], -10)]
    P += [('s04_whistle', b(3, 2), -8), ('s04_coinrain', fs[w('coins', 3)], -10), ('s04_chest', fs[w('scared', 3)], -7)]
    P += [('s05_trumpet', b(4, 1), -6), ('s05_sparkle', fs[w('gold', 4)], -10)]
    P += [('s06_bwoop', fs[w('floated', 5)], -8), ('s06_penny', fs[w('penny', 5)], -8),
          ('s06_laugh', fs[w('laughed', 5)], -13), ('s06_bonk', fe[w('head', 5)] - 0.02, -1)]
    P += [('s07_thud', fs[w('forty', 6)], -2), ('s07_crunch', fe[w('rocks', 6)] + 0.04, -2)]
    P += [('s08_ding1', b(7, 2), -7), ('s08_ding2', b(7, 3), -7), ('s08_ding3', b(7, 4), -7),
          ('s08_ceiling', fe[PARA_LAST[7]] + 0.03, -5)]
    P += [('s09_wind', b(8, 1), -10), ('s09_squawk', fs[w('seagulls', 8)], -8),
          ('s09_thunder_sfx', fs[w('thundercloud', 8)], -5), ('s09_cash', fs[w('blimps', 8)], -8),
          ('s09_crunch', fs[w('gravel', 8)], -9)]
    t_horn = fs[w('mythic', 9)]
    P += [('s10_shimmer', b(9, 1), -12), ('s10_horn', t_horn, -2), ('s10_choir', t_horn + 1.3, -11),
          ('s10_chaching', fs[w('ten', 9)], -8)]
    P += [('s11_shout', b(10, 1), -14), ('s11_launches', max(b(10, 1) + 0.6, b(10, 2) - 1.0), -9),
          ('s11_vince', fs[w('blasted', 10)], -4), ('s11_creak', fs[w('dragged', 10)], -7)]
    P += [('s12_zoom1', fs[w('everyone', 11)], -7), ('s12_zoom2', fs[w('shot', 11)], -7),
          ('s12_zoom3', fs[w('orbit', 11)], -7), ('s12_thunk', fs[w('only', 11)], -4),
          ('s12_flop', fs[find_seq(['i', 'made'])], -7)]
    P += [('s13_grab', b(12, 1), -10), ('s13_clang', fs[w('wham', 12)] - 0.03, -1),
          ('s13_snatch', fs[w('snatched', 12)], -8), ('s13_echo', fe[w('universe', 12)] + 0.02, -3)]
    P += [('s14_plod', b(13, 2), -13), ('s14_chomp', fs[w('bit', 13)], -1), ('s14_snap', fe[w('strap', 13)] + 0.03, -2)]
    t_fw = fs[w('blasted', 14)]
    P += [('s15_charge', b(14, 1), -11), ('s15_whoosh', t_fw, -2), ('s15_ding', t_fw + 1.0, -6),
          ('s15_thump', fe[w('hands', 14)] + 0.03, -3)]
    t_scr = fe[w('broke', 15)] + 0.03
    P += [('s16_hum', b(15, 1), -13), ('s16_scratch', t_scr, -3), ('s16_drop', t_scr + 0.35, -2)]
    P += [('s17_fall', b(16, 1), -9), ('s17_thud', fs[w('landed', 16)], -1), ('s17_splash', fs[w('pond', 16)], -7),
          ('s17_twinkle', fs[w('moon', 16)], -9)]
    P += [('s18_chime', b(17, 1), -7), ('s18_bite', (b(17, 2) + b(17, 3)) / 2, -9), ('s18_ding', T['freeze'], -4)]
    return P


def shot_of(T, t):
    st = T['starts']
    return SHOT_IDS[max(k for k in range(18) if t >= st[k] - 1e-6)]


def build_cues(T, P):
    fs = T['fs']
    C = []
    for k in range(18):
        for b, idx, q in T['BEATS'][k]:
            C.append({'id': 's%02d_b%d' % (k + 1, b), 't': round(fs[idx], 3), 'shot': SHOT_IDS[k], 'kind': 'beat',
                      'text': ' '.join(w[0] for w in WORDS[idx:idx + 5])})
    named = [('s02_cash', find_seq(['cash'])), ('s02_diamonds', find_seq(['diamonds'])),
             ('s02_chests', find_seq(['treasure', 'chests'])), ('s09_thunder', find_seq(['outflew'])),
             ('s09_blimp', find_seq(['and', 'raided']))]
    for cid, idx in named:
        C.append({'id': cid, 't': round(fs[idx], 3), 'shot': SHOT_IDS[PARA_OF[idx]], 'kind': 'word',
                  'text': WORDS[idx][0]})
    for name, t, g in P:
        cid = name if name not in [c['id'] for c in C] else name + '_sfx'
        C.append({'id': cid, 't': round(t, 3), 'shot': shot_of(T, t), 'kind': 'sfx'})
    C.append({'id': 's14_silence', 't': round(T['music_info']['sil0'], 3), 'shot': shot_of(T, T['music_info']['sil0']),
              'kind': 'event'})
    C.append({'id': 's07_music_out', 't': round(T['starts'][6], 3), 'shot': 'S07', 'kind': 'event'})
    C.append({'id': 's16_music_stop', 't': round(T['music_info']['t_scr'], 3), 'shot': 'S16', 'kind': 'event'})
    C.append({'id': 's18_freeze', 't': round(T['freeze'], 3), 'shot': 'S18', 'kind': 'event'})
    C.sort(key=lambda c: (c['t'], c['id']))
    return C


# =====================================================================================================
# 8. MIX + MASTER
# =====================================================================================================
def env_follow(x, att, rel):
    """one-pole envelope follower on a 1 kHz control rate; returns per-sample envelope"""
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
    a = np.concatenate([a[sh:], np.zeros(sh)])
    return a


def smooth_gate(a, att, rel):
    """attack/release smoothing of a 0..1 control signal (1 kHz control rate)"""
    hop = SR // 1000
    n = len(a) // hop + 1
    xs = pad_to(a, n * hop).reshape(n, hop).max(1)
    a_a, a_r = np.exp(-1 / (att * 1000)), np.exp(-1 / (rel * 1000))
    y = np.zeros(n)
    v = 0.0
    for i in range(n):
        c = xs[i]
        v = a_a * v + (1 - a_a) * c if c > v else a_r * v + (1 - a_r) * c
        y[i] = v
    return np.repeat(y, hop)[:len(a)]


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


def carve(sfx_st, act):
    """dip 1-4 kHz by ~9 dB and the whole SFX by ~2 dB wherever the voice is talking"""
    from scipy.signal import sosfiltfilt
    k = smooth_gate(act, 0.008, 0.10)
    band = sosfiltfilt(bq('band', [900, 4500], 2), sfx_st, axis=0)     # zero-phase -> clean subtraction
    out = sfx_st - (0.9 * k)[:, None] * band          # ~ -20 dB in the voice band while talking
    out *= (1 - 0.3 * k)[:, None]                      # and -3 dB overall
    return out


def mix_all(T, S, MUS, P):
    END = T['END']
    n = nsamp(END)
    vo = pad_to(T['voice'], n)
    vo[nsamp(T['freeze']):] *= 0                              # nothing after the last word tail
    vo = hp(vo, 70, 2)
    vo, gr_v = compress(vo, -20, 2.5, 0.003, 0.1)
    act = voice_activity(vo)
    v_peak = np.max(np.abs(vo))
    v_rms = np.sqrt(np.mean(vo[act > 0.5] ** 2))
    # ---- SFX bus ----
    sfx = np.zeros((n + nsamp(4), 2))
    rows = []
    sil0_t = T['music_info']['sil0']
    for name, t, gdb in P:
        s = S[name]
        st_ = (pan_st(s, 0.0) if s.ndim == 1 else s).copy()
        if t < sil0_t < t + len(st_) / SR:
            # anything ringing into the S14 silence is cut for good (15 ms fade ending at the silence)
            k1 = nsamp(sil0_t - t)
            k0 = max(0, k1 - nsamp(0.015))
            st_[k0:k1] *= np.linspace(1, 0, k1 - k0)[:, None]
            st_[k1:] = 0
        g = v_peak * 10 ** (gdb / 20) / (np.max(np.abs(st_)) + 1e-12)
        add_at(sfx, st_, t, g)
        rows.append((name, t, gdb))
    sfx = sfx[:n]
    sfx_raw = sfx.copy()
    sfx = carve(sfx, act)
    # ---- music bus with sidechain duck ----
    mus = MUS[:n]
    mus = mus - 0.3 * bp(mus, 1200, 4000, 2)           # static ~ -3 dB pocket for the voice
    duck_ctl = smooth_gate(act, 0.015, 0.29)
    duck = 10 ** (-6 * duck_ctl / 20)
    mus_d = mus * duck[:, None]
    # reference: the M1 section (S01-S06) sits 18 dB under the voice while talking; other sections keep their
    # designed offsets (S14 thin, S15 biggest, ...)
    sp = act > 0.5
    sp[nsamp(T['starts'][6]):] = False
    m_rms = np.sqrt(np.mean((mus_d[sp] ** 2).mean(1)[np.abs(mus_d[sp]).max(1) > 1e-5]))
    MUS_REL = -18.0
    mg = v_rms * 10 ** (MUS_REL / 20) / m_rms
    mus_d *= mg
    # ---- silence windows / end fades ----
    mi = T['music_info']
    g = np.ones(n)
    a0, a1 = nsamp(mi['sil0']), nsamp(mi['t_huge'])
    g[a0 - nsamp(0.015):a0] = np.linspace(1, 0, nsamp(0.015))
    g[a0:a1] = 0
    sfx *= g[:, None]
    sfx_raw *= g[:, None]
    mus_d *= g[:, None]
    fz = nsamp(T['freeze'] + 0.6)
    tail = np.ones(n)
    tail[fz:] = np.linspace(1, 0, n - fz) ** 1.5
    sfx *= tail[:, None]
    mus_d *= tail[:, None]
    a1v = a1 - nsamp(0.025)                # leave the first word's soft breathy onset ramp alone
    seg = vo[a0:a1v]
    log(f'S14 silence window: voice max {20 * np.log10(np.max(np.abs(seg)) / v_peak + 1e-12):.1f} dB re peak at +{np.argmax(np.abs(seg)) / SR:.3f} s')
    assert np.max(np.abs(seg)) < 10 ** (-50 / 20) * v_peak, 'speech inside the S14 silence window'
    vo[a0:a1v] = 0.0
    voice_st = np.stack([vo, vo], 1)
    mix = voice_st + mus_d + sfx
    # ---- master ----
    meter = pyln.Meter(SR)
    gain = 1.0
    for it in range(6):
        L = meter.integrated_loudness(mix * gain)
        gain *= 10 ** ((-14.0 - L) / 20)
        lim, g2 = limit_tp(mix * gain, -1.6)
        L2 = meter.integrated_loudness(lim)
        if abs(L2 + 14.0) < 0.02:
            break
        gain *= 10 ** ((-14.0 - L2) / 20)
    out, g2 = limit_tp(mix * gain, -1.6)
    k = 0
    while tp_db(out) > -1.5 and k < 20:
        out *= 0.995
        k += 1
    L_final = meter.integrated_loudness(out)
    return dict(gate=(g * tail)[:, None] * np.ones((1, 2)), out=out, vo=vo * gain, mus=mus_d * gain, sfx=sfx * gain, act=act, rows=rows, v_peak=v_peak,
                gain=gain, lim_gr=20 * np.log10(np.min(g2) + 1e-12), lim_g=g2, L=L_final, mg=mg, sfx_raw=sfx_raw * gain,
                gr_v=gr_v)


# =====================================================================================================
# OUTPUTS + CHECKS
# =====================================================================================================
def write_outputs(T, C, MX):
    END = T['END']
    n = nsamp(END)
    out = MX['out']
    assert len(out) == n
    sf.write(ROOT + '/final_mix.wav', out.astype(np.float32), SR, subtype='PCM_24')
    sf.write(ROOT + '/narration_final.wav', MX['vo'].astype(np.float32), SR, subtype='PCM_24')
    sf.write(ROOT + '/music_only.wav', MX['mus'].astype(np.float32), SR, subtype='PCM_24')
    sf.write(ROOT + '/sfx_only.wav', MX['sfx'].astype(np.float32), SR, subtype='PCM_24')
    fs, fe = T['fs'], T['fe']
    words = [{'w': WORDS[i][0], 's': round(fs[i], 3), 'e': round(fe[i], 3), 'shot': SHOT_IDS[PARA_OF[i]],
              'beat': T['BEAT_OF'][i], 'i': i} for i in range(NWORD)]
    json.dump(words, open(ROOT + '/words.json', 'w'), indent=0)
    shots = [{'id': s['id'], 'start': round(s['start'], 6), 'end': round(s['end'], 6), 'line': s['line']}
             for s in T['shots']]
    json.dump({'fps': FPS, 'end': round(END, 6), 'shots': shots}, open(ROOT + '/cuts.json', 'w'), indent=1,
              ensure_ascii=False)
    json.dump([{'id': c['id'], 't': c['t'], 'shot': c['shot']} for c in C], open(ROOT + '/cues.json', 'w'), indent=1)
    with open(ROOT + '/SHOTLIST.md', 'w') as f:
        f.write('# SHOTLIST (audio timeline, generated by audio/build/build.py)\n\n')
        f.write(f'END = {END:.4f} s ({round(END * FPS)} frames @ {FPS} fps). Cuts are on the 1/30 s grid; beat and SFX '
                f'cues are exact times (snap them yourself if needed). s18_freeze = {T["freeze"]:.3f}.\n\n')
        for k, s in enumerate(T['shots']):
            f.write(f'## {s["id"]}  {s["start"]:.3f} -> {s["end"]:.3f}  ({s["end"] - s["start"]:.3f} s, '
                    f'frames {round(s["start"] * FPS)}-{round(s["end"] * FPS) - 1})\n')
            f.write(f'> {s["line"]}\n\n')
            f.write('| cue | time | in-shot | what |\n|---|---|---|---|\n')
            for c in C:
                if c['shot'] != s['id']:
                    continue
                what = ('beat: "' + c.get('text', '') + ' ..."') if c['kind'] == 'beat' else \
                    ('word: "' + c.get('text', '') + '"') if c['kind'] == 'word' else c['kind']
                f.write(f'| {c["id"]} | {c["t"]:.3f} | +{c["t"] - s["start"]:.3f} | {what} |\n')
            f.write('\n')


def run_checks(T, C, MX, P):
    END = T['END']
    out = MX['out']
    log('\n================ CHECKS ================')
    meter = pyln.Meter(SR)
    log(f'final_mix: integrated {meter.integrated_loudness(out):.2f} LUFS, true peak {tp_db(out):.2f} dBTP (4x), '
        f'limiter max GR {MX["lim_gr"]:.2f} dB, samples {len(out)} = END {END} s * 48000 -> {nsamp(END)} '
        f'({"OK" if len(out) == nsamp(END) else "MISMATCH"})')
    gl = 20 * np.log10(MX['lim_g'] + 1e-12)
    log(f'limiter: {np.mean(gl < -1) * 100:.2f}% of samples with >1 dB GR, {np.mean(gl < -3) * 100:.2f}% with >3 dB')
    log(f'voice compressor max GR {np.min(MX["gr_v"]):.1f} dB; music gain {20 * np.log10(MX["mg"]):.1f} dB')
    # shots and beats
    log('\nshot   start    end     dur   beats (id start dur)')
    short = []
    for k, s in enumerate(T['shots']):
        bl = T['BEATS'][k]
        bs = [T['fs'][i] for _, i, _ in bl] + [s['end']]
        items = []
        for j, (b, i, q) in enumerate(bl):
            d = bs[j + 1] - bs[j]
            items.append(f'b{b} {bs[j]:.2f} {d:.2f}{"!" if d < 0.7 else ""}')
            if d < 0.7:
                short.append((s['id'], b, round(d, 3)))
        log(f'{s["id"]}  {s["start"]:7.3f} {s["end"]:7.3f} {s["end"] - s["start"]:5.2f}  ' + ' | '.join(items))
    log('beats shorter than 0.7 s: ' + (str(short) if short else 'none'))
    # RMS per 0.5 s
    w = nsamp(0.5)
    nwin = int(np.ceil(len(out) / w))
    rms = [20 * np.log10(np.sqrt(np.mean(out[i * w:(i + 1) * w] ** 2)) + 1e-9) for i in range(nwin)]
    log('\nRMS dBFS per 0.5 s window (row = 10 s):')
    for r0 in range(0, nwin, 20):
        log(f'{r0 * 0.5:6.1f}s ' + ' '.join(f'{v:4.0f}' for v in rms[r0:r0 + 20]))
    holes = [(round(i * 0.5, 1), round(v, 1)) for i, v in enumerate(rms) if v < -40]
    log(f'windows below -40 dBFS: {holes if holes else "none"}')
    # finer: 0.1 s windows below -50 (excluding the intended S14 silence and the final ring-out)
    w2 = nsamp(0.1)
    fine = []
    for i in range(len(out) // w2):
        v = 20 * np.log10(np.sqrt(np.mean(out[i * w2:(i + 1) * w2] ** 2)) + 1e-9)
        if v < -50:
            fine.append(round(i * 0.1, 1))
    log(f'0.1 s windows below -50 dBFS: {fine}  (intended: S14 silence {T["music_info"]["sil0"]:.2f}-'
        f'{T["music_info"]["t_huge"]:.2f}, ring-out after {T["freeze"] + 1.0:.2f})')
    # payoff gaps
    log('\npayoff SFX -> next cut:')
    PT = {name: t for name, t, g in P}
    for k, (nm, fn) in sorted(T['PAYOFF'].items()):
        t = PT[nm]
        log(f'  {nm:14s} at {t:8.3f}  next cut {T["starts"][k + 1]:8.3f}  gap {T["starts"][k + 1] - t:.3f} s'
            f'{"  OK" if T["starts"][k + 1] - t >= 0.6 - 1e-6 else "  SHORT"}')
    # sfx table: peak level relative to the voice peak (after carving, in the master)
    vo = MX['vo']
    vpk = np.max(np.abs(vo))
    log(f'\nSFX peak levels in the master (relative to the narration peak; voice overlap -> carved):')
    log('  name               time    target  actual  overlap-voice')
    PT_list = sorted(P, key=lambda r: r[1])
    for name, t, gdb in PT_list:
        s_ = SFX_CACHE[name]
        st_ = pan_st(s_, 0.0) if s_.ndim == 1 else s_
        i0 = nsamp(t)
        i1 = min(len(vo), i0 + len(st_))
        g = MX['v_peak'] * 10 ** (gdb / 20) / (np.max(np.abs(st_)) + 1e-12) * MX['gain']
        alone = carve(st_[:i1 - i0] * g, MX['act'][i0:i1]) * MX['gate'][i0:i1]
        pk = 20 * np.log10(np.max(np.abs(alone)) / vpk + 1e-12)
        ov = MX['act'][i0:i1].mean()
        log(f'  {name:17s} {t:7.2f}  {gdb:+5.0f}  {pk:+6.1f}   {ov * 100:3.0f}%  {"HERO" if name in HERO else ""}')
    return rms


def spectrograms(T, MX):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from scipy.signal import stft
    st = T['starts']
    paths = []
    for tag, a, b in [('S10', st[9], st[10]), ('S13-S15', st[12], st[15])]:
        fig, axs = plt.subplots(3, 1, figsize=(16, 11), sharex=True)
        for ax, (lab, sig) in zip(axs, [('final mix (L+R)', MX['out'].mean(1)), ('voice only', MX['vo']),
                                        ('music + sfx', (MX['mus'] + MX['sfx']).mean(1))]):
            seg = sig[nsamp(a):nsamp(b)]
            f, t, Z = stft(seg, SR, nperseg=2048, noverlap=1536)
            Zdb = 20 * np.log10(np.abs(Z) + 1e-7)
            ax.pcolormesh(t + a, f, Zdb, vmin=-110, vmax=-20, shading='auto', cmap='magma')
            ax.set_yscale('symlog', linthresh=500)
            ax.set_ylim(40, 16000)
            ax.axhspan(1000, 4000, color='cyan', alpha=0.06)
            ax.set_ylabel(lab + '\nHz')
            for k in range(18):
                if a <= st[k] <= b:
                    ax.axvline(st[k], color='w', lw=1)
        # voice-band SNR per 100 ms: voice energy 1-4 kHz vs music+sfx energy 1-4 kHz
        axs[0].set_title(f'{tag}: spectrogram (cyan band = 1-4 kHz voice-intelligibility band; white = cuts)')
        plt.tight_layout()
        p = f'{TMP}/spec_{tag}.png'
        plt.savefig(p, dpi=70)
        plt.close(fig)
        paths.append(p)
    # numeric: voice vs background in the 1-4 kHz band during speech, per shot
    vb = bp(MX['vo'], 1000, 4000)
    bb = bp((MX['mus'] + MX['sfx']).mean(1), 1000, 4000)
    mb = bp(MX['mus'].mean(1), 1000, 4000)
    xb = bp(MX['sfx'].mean(1), 1000, 4000)
    act = MX['act'] > 0.5
    log('\nvoice-band (1-4 kHz) speech-to-background ratio per shot during speech (dB, higher = clearer): '
        'all background / music only / sfx only; worst 100 ms window (all):')
    for k in range(18):
        i0, i1 = nsamp(st[k]), nsamp(T['shots'][k]['end'])
        m = act[i0:i1]
        ev = np.mean(vb[i0:i1][m] ** 2)
        eb = np.mean(bb[i0:i1][m] ** 2) + 1e-14
        em = np.mean(mb[i0:i1][m] ** 2) + 1e-14
        ex = np.mean(xb[i0:i1][m] ** 2) + 1e-14
        worst = 99
        w = nsamp(0.1)
        for j in range(i0, i1 - w, w):
            if act[j:j + w].mean() > 0.8:
                r = 10 * np.log10(np.mean(vb[j:j + w] ** 2) / (np.mean(bb[j:j + w] ** 2) + 1e-14))
                if r < worst:
                    worst, wt_ = r, j / SR
        log(f'  {SHOT_IDS[k]}: {10 * np.log10(ev / eb):5.1f} / {10 * np.log10(ev / em):5.1f} / {10 * np.log10(ev / ex):5.1f} dB'
            f'   worst {worst:5.1f} dB at {wt_:.2f}')
    return paths


SFX_CACHE = {}


def main():
    realign = '--realign' in sys.argv
    T = stage_timeline(realign)
    T['I']['b5'] = T['BEATS'][0][4][1]
    T['I']['landed'] = wi('landed')
    log('\nGAPS (boundary, kind, natural final s, target final s, action) for non-trivial boundaries:')
    for g in T['glog']:
        if g[1] != 'in' or g[4] != 'cut':
            log(f'  {NW[g[0]]:>12s} | {NW[g[0] + 1]:<12s} {g[1]:5s} {g[2]:.3f} -> {g[3]:.3f} {g[4]}')
    log('payoff hold extras (s, final timeline): ' + ', '.join(f'{NW[k]}: +{v:.3f}' for k, v in T['extra'].items()))
    S = make_sfx(T)
    SFX_CACHE.update(S)
    MUS, info = build_music(T)
    T['music_info'] = info
    log(f'music: M3 tempo {info["bpm3"]:.2f} BPM so the final hit lands on s18_freeze')
    P = placements(T)
    C = build_cues(T, P)
    MX = mix_all(T, S, MUS, P)
    write_outputs(T, C, MX)
    run_checks(T, C, MX, P)
    paths = spectrograms(T, MX)
    log('spectrograms: ' + ', '.join(paths))
    log('\nwords on the final timeline:')
    for k in range(18):
        log(f'{SHOT_IDS[k]}: ' + ' '.join(f'{WORDS[i][0]}@{T["fs"][i]:.2f}' for i in range(PARA_FIRST[k],
                                                                                          PARA_LAST[k] + 1)))


if __name__ == '__main__':
    main()
