#!/usr/bin/env python3
""""In This Town, Our Sun Is Your Phone Battery" -- complete audio build.

narration_raw.mp3 -> paragraph-wise pocketsphinx alignment, pause tightening on the original-speed take,
1.3x speed+pitch ("squeaky" narrator), synthesised SFX + music + ambience, ducking/carving mix, master, and the
timing contract for the picture (words.json / cuts.json / cues.json / SHOTLIST.md).

    python3 <project root>/audio/build/build.py            # full rebuild (re-uses the cached alignment)
    python3 <project root>/audio/build/build.py --realign  # also redo the alignment
    python3 <project root>/audio/build/build.py --timeline # alignment + timeline only

Everything is synthesised with numpy/scipy (no samples, no network). Work files live in audio/work.
19 shots = the 19 narration paragraphs (BIBLE section 4); beats + named cues from briefs/DIRECTION.md.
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
rng = np.random.default_rng(2028)


def log(*a):
    print(*a, flush=True)


# =====================================================================================================
# 0. SCRIPT (BIBLE section 4, verbatim), tokens, shots
# =====================================================================================================
def read_script():
    txt = open(BRIEFS + '/BIBLE.md', encoding='utf-8').read()
    s = txt.split('```text')[1].split('```')[0].strip()
    paras = [p.strip() for p in s.split('\n\n')]
    assert len(paras) == 19, len(paras)
    return paras


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace('’', "'").replace('-', '')).strip("'")


def tokenize(p):
    """-> list of (display_word, norm_word, trailing_punct). Hyphenated words stay one token (Wi-Fi, mid-jump)."""
    p = p.replace('—', '— ').replace('...', '... ')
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


PARAS = read_script()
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
# 19 shots, one per paragraph
SHOT_PARAS = [[p] for p in range(NPARA)]
NSHOT = len(SHOT_PARAS)
assert NSHOT == 19
SHOT_OF_PARA = {p: k for k, ps in enumerate(SHOT_PARAS) for p in ps}
SHOT_OF = [SHOT_OF_PARA[PARA_OF[i]] for i in range(NWORD)]
SHOT_FIRST = [PARA_FIRST[ps[0]] for ps in SHOT_PARAS]
SHOT_LAST = [PARA_LAST[ps[-1]] for ps in SHOT_PARAS]
SHOT_IDS = ['S%02d' % (k + 1) for k in range(NSHOT)]
SHOT_LINE = [' '.join(PARAS[p] for p in ps) for ps in SHOT_PARAS]

# =====================================================================================================
# 1. DECODE + FORCED ALIGNMENT (pocketsphinx, paragraph by paragraph)
# =====================================================================================================
# numbers are words in the script already ("one hundred percent", "four hundred"), so the aligner transcript is
# the script itself. Out-of-vocabulary words + names pinned so a dictionary change cannot break the build.
EXTRA_DICT = {
    'midsentence': 'M IH D S EH N T AH N S',
    'midjump': 'M IH D JH AH M P',
    'streetlights': 'S T R IY T L AY T S',
    'wifi': 'W AY F AY',
    'milo': 'M AY L OW', 'bro': 'B R OW', 'steve': 'S T IY V', 'grandma': 'G R AE N D M AA',
    "sky's": 'S K AY Z', "everybody's": 'EH V R IY B AA D IY Z', 'flashlights': 'F L AE SH L AY T S',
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
    """free recognition (default LM) of one paragraph: a sanity check that the take says the script"""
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
    # phrases = loud runs separated by >= 120 ms of quiet
    idx = np.where(loud)[0]
    runs, s = [], idx[0]
    for j in range(1, len(idx)):
        if idx[j] - idx[j - 1] > 12:
            runs.append((s, idx[j - 1] + 1))
            s = idx[j]
    runs.append((s, idx[-1] + 1))
    syl = np.array([syllables(w) for w in words], float)
    # distribute words over the concatenated speech time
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
    # pass A: global alignment, only used to locate the 16 paragraph gaps
    g = sphinx_align(x16, NW, 0, dur)
    log(f'global alignment: {len(g)} / {NWORD} words')
    assert len(g) == NWORD, (len(g), NWORD)
    bnd = [0.0]
    for k in range(NPARA - 1):
        bnd.append(longest_silence_mid(db, g[PARA_LAST[k]][1], g[PARA_FIRST[k + 1]][0]))
    bnd.append(dur)
    res, method, hyps = [], [], []
    for k in range(NPARA):
        ws = NW[PARA_FIRST[k]:PARA_LAST[k] + 1]
        why = ''
        try:
            a = sphinx_align(x16, ws, bnd[k], bnd[k + 1])
            ok = len(a) == len(ws)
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
            a = fallback_para(db, ws, bnd[k], bnd[k + 1])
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
        # a near-silent dip (< -60 dB) inside the first 40 % means the aligner gave the previous word's release
        # (or a breath) to this word: start after the dip
        # (only when everything before the dip is quiet, i.e. never a stop closure after a vowel: eigh-t-een)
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
        # word already sounding before its aligned start (soft glide/vowel onsets: "One"): move the start back
        # to the first frame above -50 dB, never before the previous word's end
        prv = res[i - 1][1] if i > 0 else 0.0
        j = int(round(res[i][0] * 200)) - 1
        if j > int(prv * 200) and db5[j] > -50:
            while j - 1 > int(prv * 200) and db5[j - 1] > -50:
                j -= 1
            res[i][0] = j / 200
        # word tail still audible at the aligned end: extend through it (never into the next word)
        nxt = res[i + 1][0] if i + 1 < NWORD else len(db5) / 200
        j = int(res[i][1] * 200)
        if j < len(db5) and db5[j] > -40:
            while j < int(nxt * 200) - 2 and db5[j] > -45:
                j += 1
            res[i][1] = j / 200
    # a word whose first >= 50 ms is near-silent (< -35/-40 dB) before its first loud frame (> -30 dB) was given a
    # pause by the aligner (P19 "the" after "oh no"): start it 15 ms before the loud part
    moved = []
    for i in range(NWORD):
        f0, f1 = int(round(res[i][0] * 200)), int(round(res[i][1] * 200))
        loud = [j for j in range(f0, f1) if db5[j] > -30]
        # (words that start with a fricative may legitimately begin quietly: stricter threshold for them)
        th = -40 if re.match(r'(f|s|h|th|v|z|sh|ch|c|j|wh)', NW[i]) else -35
        if loud and loud[0] - f0 >= 10 and db5[f0:loud[0] - 3].max() < th:
            moved.append((NW[i], res[i][0], (loud[0] - 3) / 200))
            res[i][0] = (loud[0] - 3) / 200
    # the previous word's release, then a near-silent dip (< -55 dB), then breath, then the real onset
    # (P04 "red | and"; also long stop closures): start the word after the last dip in its first 80 % and let
    # the previous word end where the quiet begins
    for i in range(NWORD):
        f0, f1 = int(round(res[i][0] * 200)), int(round(res[i][1] * 200))
        lim = f0 + int(0.8 * (f1 - f0))
        dips = [j for j in range(f0, lim) if db5[j] < -55]
        if dips and dips[-1] > f0 + 10 and db5[f0 + 10:dips[-1]].max(initial=-200) < -35:
            j = dips[-1]
            while j < f1 and db5[j] < -45:
                j += 1
            moved.append((NW[i], res[i][0], (j - 1) / 200))
            res[i][0] = (j - 1) / 200
            if i > 0:
                q = f0
                while q < j and db5[q] >= -45:
                    q += 1
                res[i - 1][1] = max(res[i - 1][1], q / 200)
    log(f'late-onset fixes: {moved}')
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
    for k in range(NPARA):
        a, b = AL['bnd'][k], AL['bnd'][k + 1]
        f0, f1 = int(a * 100), int(b * 100)
        li = np.where(db[f0:f1] > -45)[0]
        ls, le = (f0 + li[0]) / 100, (f0 + li[-1] + 1) / 100
        i0, i1 = PARA_FIRST[k], PARA_LAST[k]
        log(f'-- P{k + 1:02d} [{AL["method"][k]}] audio {ls:.2f}-{le:.2f}  first "{W[i0]["w"]}" {W[i0]["s"]:.2f} '
            f'(d{W[i0]["s"] - ls:+.2f})  last "{W[i1]["w"]}" {W[i1]["e"]:.2f} (d{W[i1]["e"] - le:+.2f})')
        log(f'   heard (free ASR): "{AL["hyps"][k]}"')
        line = []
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
            line.append(f'{W[i]["w"]}[{s:.2f}-{e:.2f} {on:.0f}dB{fl}]')
        for j in range(0, len(line), 6):
            log('   ' + ' '.join(line[j:j + 6]))
    log(f'alignment flags: {len(flags)} {flags}')
    return flags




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


# named comedic beats: final-timeline pause BEFORE these words
PUNCH = {find_seq(['now', 'he', 'has', 'no', 'walls']): 0.26,
         find_seq(['sorry', 'steve']): 0.26,
         find_seq(['your', 'phone']): 0.26,
         find_seq(['boom']): 0.26}


def boundary_class(i):
    """gap between word i and i+1 -> (kind, final target seconds)"""
    if (i + 1) in PUNCH:
        return 'punch', PUNCH[i + 1]
    if SHOT_OF[i + 1] != SHOT_OF[i] or PARA_OF[i + 1] != PARA_OF[i]:
        return 'para', 0.20
    tail = WORDS[i][2]
    if '...' in tail:
        return 'ellip', 0.20
    if re.search(r'[.?!]', tail):
        return 'sent', 0.14
    if '—' in tail:
        return 'dash', 0.12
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


def beat_cut(fs, k, b):
    """the hard cut of beat b of shot k (0.07 s before its first word, on the frame grid)"""
    return snap(fs[BEATS[k][b - 1][1]] - 0.07)


# ---- event times that are not plain word onsets (final timeline) ----
def t_slam1(fs, fe):
    i = ws('inside', 3)
    return max(fs[i], fe[i] - 0.10)


SLAM_DT = 0.22
HEY_DELAY = 0.12           # Grandma's bark starts just after the onset of "yells" so the word stays clear
FANFARE_HIT = 0.42           # the fanfare's held chord lands this long after "statue"


# PAYOFF HOLDS: (name, shot index, fn(fs, fe) -> payoff time, min gap to the next cut, boundary word index whose
# following gap gets lengthened, next-cut fn(fs) or None = the next shot's cut)
PAYOFFS = [
    ('s01_dark', 0, lambda fs, fe: fe[SHOT_LAST[0]], 0.70, SHOT_LAST[0], None),
    ('s04_slam3', 3, lambda fs, fe: t_slam1(fs, fe) + 2 * SLAM_DT, 0.60, SHOT_LAST[3], None),
    ('s05_walls', 4, lambda fs, fe: fe[SHOT_LAST[4]], 0.90, SHOT_LAST[4], None),
    ('s07_up', 6, lambda fs, fe: fs[ws('up', 6)], 0.60, SHOT_LAST[6], None),
    ('s08_helmet', 7, lambda fs, fe: max(fs[ws('helmets', 7)] + 0.10, fe[SHOT_LAST[7]]), 0.60, SHOT_LAST[7], None),
    ('s09_cord', 8, lambda fs, fe: fs[ws('cord', 8)], 0.60, SHOT_LAST[8], None),
    ('sfx_s12_sadhonk', 11, lambda fs, fe: fe[ws('steve', 11)] + 0.05, 0.60, ws('steve', 11),
     lambda fs: beat_cut(fs, 11, 5)),
    ('s13_phone_end', 12, lambda fs, fe: fe[SHOT_LAST[12]], 0.50, SHOT_LAST[12], None),
    ('s13_your', 12, lambda fs, fe: fs[ws('your', 12)], 0.60, SHOT_LAST[12], None),
    ('s15_fanfare', 14, lambda fs, fe: max(fs[ws('statue', 14)] + FANFARE_HIT, fe[SHOT_LAST[14]]), 0.60,
     SHOT_LAST[14], None),
    ('s16_froze', 15, lambda fs, fe: max(fs[ws('froze', 15)], fe[SHOT_LAST[15]]), 0.60, SHOT_LAST[15], None),
    ('sfx_s17_wind', 16, lambda fs, fe: fe[SHOT_LAST[16]] + 0.02, 0.60, SHOT_LAST[16], None),
]


def stage_timeline(realign=False):
    decode()
    AL = align_all(force=realign)
    flags = verify_alignment(AL)
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    # the first word must sit at 0.03 s AFTER the 1.3x speed-up -> pad a little digital silence in front
    PAD = 0.05
    x48 = np.concatenate([np.zeros(nsamp(PAD)), x48])
    W = [{'w': w['w'], 's': w['s'] + PAD, 'e': w['e'] + PAD} for w in AL['words']]
    db = env_db(x48)
    lead_cut = W[0]['s'] - 0.03 * SPEED
    assert lead_cut >= 0
    extra = {}
    changed = True
    for it in range(20):
        edits, glog = plan_gaps(W, db, extra)
        fs = [map_time(W[i]['s'], edits, lead_cut) for i in range(NWORD)]
        fe = [map_time(W[i]['e'], edits, lead_cut) for i in range(NWORD)]
        starts = [0.0] + [snap(fs[SHOT_FIRST[k]] - 0.07) for k in range(1, NSHOT)]
        changed = False
        for nm_, k, fn, gmin, bi, nxt in PAYOFFS:
            cut = starts[k + 1] if nxt is None else nxt(fs)
            have = cut - fn(fs, fe)
            if have < gmin - 1e-6:
                extra[bi] = extra.get(bi, 0.0) + (gmin - have) + 0.012
                changed = True
        if not changed:
            break
    assert not changed, 'payoff holds did not converge'
    s19_off = fe[-1] + 0.03
    freeze = s19_off + 0.40
    END = snap(freeze + 1.10)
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
                freeze=freeze, s19_off=s19_off, shots=shots, voice=ys, flags=flags, lead_cut=lead_cut)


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
    return sosfilt(bq('band', [lo, min(hi, SR / 2 - 200)], o), s, axis=0)


def noise(dur, seed=None):
    r = rng if seed is None else np.random.default_rng(seed)
    return r.standard_normal(nsamp(dur))


def adsr(n, a=0.005, r=0.02):
    e = np.ones(n)
    na, nr = min(max(1, int(a * SR)), n), min(max(1, int(r * SR)), n)
    e[:na] *= np.linspace(0, 1, na) ** 1.5
    e[n - nr:] *= np.linspace(1, 0, nr) ** 1.5
    return e


def osc_phase(freq):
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
        if buf.ndim == 2 and s.ndim == 1:
            buf[i:i + n] += gain * s[:n, None]
        else:
            buf[i:i + n] += gain * s[:n]


def bl_saw(freq, n_harm_max=40, fmax=9000.0):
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


def pan_st(s, p):
    if s.ndim == 2:
        return s
    p = np.asarray(p, float)
    a = (p + 1) * np.pi / 4
    return np.stack([s * np.cos(a), s * np.sin(a)], axis=1) * np.sqrt(2)


def stereo_reverb(s, rt=1.0, wet=0.25, bright=5000, pre=0.012, seed=3):
    st = s if s.ndim == 2 else pan_st(s, 0.0)
    ir = room_ir(rt, None, bright, pre, True, seed)
    n = len(st) + len(ir)
    out = pad_to(st.copy(), n)
    m = st.mean(1)
    for c in range(2):
        w = fftconvolve(m, ir[:, c])[:n]
        out[:len(w), c] += wet * w
    return out


def modes(freqs, amps, taus, dur, detune=0.0, pitch_env=None, seed=None):
    r = rng if seed is None else np.random.default_rng(seed)
    t = tt(dur)
    out = np.zeros(len(t))
    pe = np.ones(len(t)) if pitch_env is None else pitch_env
    for f, a, tau in zip(freqs, amps, taus):
        ph = osc_phase(f * pe * (1 + detune * r.uniform(-1, 1)))
        out += a * np.sin(ph + r.uniform(0, 6.28)) * np.exp(-t / tau)
    return out


def click(dur=0.004, lo=2000, hi=12000, tau=0.0008, seed=None):
    r = rng if seed is None else np.random.default_rng(seed)
    n = nsamp(dur)
    c = r.standard_normal(n) * np.exp(-np.arange(n) / SR / tau)
    return bp(c, lo, min(hi, 23000))


def noise_sweep(dur, f0, f1, q=1.5, curve=1.0, seed=None):
    n = nsamp(dur)
    x = (rng if seed is None else np.random.default_rng(seed)).standard_normal(n)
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


def thud(dur=0.5, f0=110, f1=40, tau=0.18, drop=0.04, nz=0.4, nlp=400, sat=1.8, mid=0.35):
    t = tt(dur)
    f = f1 + (f0 - f1) * np.exp(-t / drop)
    ph = osc_phase(f)
    s = np.sin(ph) * np.exp(-t / tau)
    s += mid * (0.5 * np.sin(2 * ph + 0.3) + 0.3 * np.sin(3 * ph + 0.7)) * np.exp(-t / (tau * 0.5))
    s += mid * 1.2 * bp(rng.standard_normal(len(t)), 150, 600) * np.exp(-t / min(0.06, tau * 0.4))
    s += nz * lp(rng.standard_normal(len(t)), nlp) * np.exp(-t / (tau * 0.35))
    s = np.tanh(sat * s) / np.tanh(sat)
    return s * adsr(len(t), 0.001, 0.03)


def bell(f, dur=1.2, tau=0.6, bright=1.0, ratios=(1, 2.0, 2.76, 4.07, 5.4), amps=(1, .45, .35, .2, .12), seed=None):
    taus = [tau / (1 + 0.6 * k) for k in range(len(ratios))]
    s = modes([f * r for r in ratios], [a * (bright if k else 1) for k, a in enumerate(amps)], taus, dur, seed=seed)
    return s * adsr(len(s), 0.0015, 0.05)


def grains(dur, rate, lo=1200, hi=6000, gl=(0.003, 0.012), amp_env=None, seed=5, body=0.0):
    r = np.random.default_rng(seed)
    n = nsamp(dur)
    out = np.zeros(n + nsamp(0.05))
    t = 0.0
    while t < dur:
        g = max(8, nsamp(r.uniform(*gl)))
        gr = r.standard_normal(g) * np.hanning(g) ** 0.5 * r.uniform(0.2, 1.0) ** 2
        a = 1.0 if amp_env is None else amp_env(t / dur)
        add_at(out, gr, t, a)
        t += r.exponential(1 / rate)
    out = bp(out, lo, hi)
    if body:
        out += body * lp(out * 3, 500)
    return out


def pluck_ks(f, dur, damp=0.996, bright=0.5, amp=1.0, seed=0):
    """Karplus-Strong plucked string (lfilter comb)."""
    n = nsamp(dur)
    L = SR / f
    Li = int(L)
    frac = L - Li
    r = np.random.default_rng(seed)
    exc = r.uniform(-1, 1, Li + 1)
    exc = lfilter([bright, 1 - bright], [1], exc)
    x = np.zeros(n)
    x[:len(exc)] = exc[:n]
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


def window(n, a, b, fin, fout):
    g = np.zeros(n)
    i0, i1 = max(0, nsamp(a)), min(n, nsamp(b))
    g[i0:i1] = 1
    if fin > 0:
        k = nsamp(fin)
        g[i0:i0 + k] *= np.linspace(0, 1, k)[:len(g[i0:i0 + k])]
    if fout > 0 and i1 < n:
        k = nsamp(fout)
        g[i1:min(n, i1 + k)] = np.linspace(1, 0, k)[:min(n, i1 + k) - i1]
    return g


# =====================================================================================================
# SFX helpers
# =====================================================================================================
def tape_stop(x, t0, dur, curve=1.6):
    """read x at playback rate 1 until t0, then decelerate to 0 over dur (pitch + speed drop)"""
    n_out = nsamp(t0 + dur)
    t = np.arange(n_out) / SR
    u = np.clip((t - t0) / dur, 0, 1)
    rate = (1 - u) ** curve
    pos = np.cumsum(rate) - rate[0]
    pos = np.clip(pos, 0, len(x) - 2)
    i0 = pos.astype(int)
    fr = pos - i0
    if x.ndim == 2:
        out = x[i0] * (1 - fr)[:, None] + x[i0 + 1] * fr[:, None]
        return out * ((1 - u) ** 0.6)[:, None]
    return (x[i0] * (1 - fr) + x[i0 + 1] * fr) * (1 - u) ** 0.6


def naive_saw(f):
    ph = np.cumsum(f) / SR
    return 2 * (ph - np.floor(ph)) - 1


_BP_CACHE = {}


def formant_track(src, tracks, block=240, bws=(0.10, 0.08, 0.07), gains=(1.0, 0.55, 0.28)):
    """time-varying parallel formant filter. tracks: (nblock, 3) formant freqs per block"""
    n = len(src)
    out = np.zeros(n)
    zi = [None, None, None]
    for bi, b0 in enumerate(range(0, n, block)):
        F = tracks[min(bi, len(tracks) - 1)]
        seg = src[b0:b0 + block]
        for j in range(3):
            fc = 2 ** (round(np.log2(max(F[j], 60)) * 48) / 48)        # quarter-semitone grid -> cached designs
            key = (round(fc, 2), bws[j])
            sos = _BP_CACHE.get(key)
            if sos is None:
                sos = _BP_CACHE[key] = bq('band', [fc * (1 - bws[j]), min(fc * (1 + bws[j]), SR / 2 - 300)])
            if zi[j] is None:
                zi[j] = np.zeros((sos.shape[0], 2))
            y, zi[j] = sosfilt(sos, seg, zi=zi[j])
            out[b0:b0 + block] += gains[j] * y
    return out


VOWELS = {'a': (850, 1350, 2900), 'e': (520, 2100, 2900), 'i': (380, 2500, 3300), 'o': (560, 950, 2700),
          'u': (400, 1000, 2500), 'r': (520, 1450, 1900), 'ah': (750, 1200, 2800)}


def babble_voice(d, f0, seed, rate=6.0, child=False):
    """one chattering voice: syllables with random vowels, intonation, gaps"""
    r = np.random.default_rng(seed)
    n = nsamp(d)
    block = 240
    nb = n // block + 1
    tracks = np.zeros((nb, 3))
    env = np.zeros(n)
    fcont = np.zeros(n)
    t = r.uniform(0, 0.4)
    cur = np.array(VOWELS['a'], float)
    while t < d:
        if r.uniform() < 0.12:                       # breath / pause between phrases
            t += r.uniform(0.15, 0.45)
            continue
        sd = r.uniform(0.07, 0.19) * 6.0 / rate
        v = np.array(VOWELS[r.choice(list('aeiou'))], float) * (1.12 if child else 1.0)
        i0, i1 = nsamp(t), min(n, nsamp(t + sd))
        if i1 <= i0:
            break
        e = np.sin(np.pi * np.linspace(0, 1, i1 - i0)) ** 0.6
        env[i0:i1] = np.maximum(env[i0:i1], e * r.uniform(0.5, 1.0))
        fcont[i0:i1] = f0 * r.uniform(0.9, 1.25) * np.linspace(1.05, 0.95, i1 - i0)
        b0, b1 = i0 // block, min(nb, i1 // block + 1)
        for b in range(b0, b1):
            a = (b - b0) / max(1, b1 - b0)
            tracks[b] = cur * (1 - min(1, a * 3)) + v * min(1, a * 3)
        cur = v
        t += sd + r.uniform(0.0, 0.06)
    tracks[tracks[:, 0] == 0] = VOWELS['a']
    fcont[fcont == 0] = f0
    fcont = uniform_filter1d(fcont, nsamp(0.03))
    src = naive_saw(fcont) + 0.15 * r.standard_normal(n)
    v = formant_track(src, tracks, block)
    return v * uniform_filter1d(env, nsamp(0.01))


def crowd_gasp(seed=121):
    """many kids gasp: short rising breathy 'HUH' through open vowels"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(0.9), 2))
    for v in range(14):
        d = r.uniform(0.22, 0.36)
        t = tt(d)
        nz = r.standard_normal(len(t))
        F = VOWELS[r.choice(['a', 'o', 'ah', 'e'])]
        s = bp(nz, F[0] * 0.8, F[0] * 1.2) + 0.7 * bp(nz, F[1] * 0.85, F[1] * 1.15) + 0.3 * bp(nz, F[2] * 0.9, F[2] * 1.1)
        f0 = r.uniform(250, 380) * (1 + 0.2 * t / d)
        s += 0.25 * bp(naive_saw(f0), F[0] * 0.8, F[1] * 1.1)
        e = np.minimum(1, t / 0.025) * np.exp(-t / (d * 0.45))
        add_at(o, pan_st(s * e, r.uniform(-0.85, 0.85)), r.uniform(0, 0.06), r.uniform(0.5, 1.0))
    return stereo_reverb(o, 1.2, 0.35, 5000)


def party_pop():
    """party popper POP + paper burst"""
    o = np.zeros((nsamp(1.2), 2))
    add_at(o, pan_st(click(0.008, 800, 12000, 0.0015, seed=131), 0), 0, 1.4)
    add_at(o, pan_st(thud(0.25, 220, 90, 0.04, 0.01, 1.0, 3000, 2.0, mid=0.5), 0), 0, 0.8)
    r = np.random.default_rng(132)
    for k in range(40):
        g = bp(r.standard_normal(nsamp(0.012)), 3000, 11000) * np.hanning(nsamp(0.012))
        add_at(o, pan_st(g, r.uniform(-0.9, 0.9)), 0.03 + r.exponential(0.12), r.uniform(0.1, 0.4))
    return stereo_reverb(o, 1.0, 0.25)


def confetti_flutter(d, seed=151, dens=30):
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.2), 2))
    t = 0.0
    while t < d:
        g = bp(r.standard_normal(nsamp(0.02)), 4000, 12000) * np.hanning(nsamp(0.02))
        add_at(o, pan_st(g, r.uniform(-0.9, 0.9)), t, r.uniform(0.1, 1.0) * (1 - 0.5 * t / d))
        t += r.exponential(1 / dens)
    return stereo_reverb(o, 0.8, 0.3)


def alarm_bed(d, seed=161):
    """accelerating BEEP-BEEP alarm (pairs), interval 0.42 s -> 0.16 s"""
    o = np.zeros((nsamp(d + 0.3), 2))
    t, k = 0.0, 0
    times = []
    while t < d - 0.05:
        u = t / d
        iv = 0.42 * (1 - u) + 0.16 * u
        for j in range(2):
            tb = t + j * iv * 0.35
            if tb >= d:
                break
            bd = 0.07
            tq = tt(bd)
            f = 1046.5 if j == 0 else 880.0
            s = bl_square(np.full(len(tq), f), 5, 6000) * 0.6 + np.sin(osc_phase(np.full(len(tq), f / 2))) * 0.5
            s = lp(s, 3000) * adsr(len(tq), 0.003, 0.01)
            add_at(o, pan_st(s, 0.0), tb, 0.7 + 0.3 * u)
            times.append(tb)
        t += iv
        k += 1
    return stereo_reverb(o, 0.5, 0.15), times


def red_pulse(d):
    """flashing-red alarm pulse: low sine whomps ~4 Hz with a filtered growl"""
    t = tt(d)
    ph = (t * 4.0) % 1.0
    env = np.exp(-ph / 0.09)
    s = np.sin(osc_phase(np.full(len(t), 62.0))) + 0.4 * np.sin(osc_phase(np.full(len(t), 124.0)))
    s += 0.25 * lp(naive_saw(np.full(len(t), 62.0)), 500)
    s *= env * adsr(len(t), 0.01, 0.05)
    return pan_st(s, 0.0)


def sneaker_patter(times, seed=181):
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(times[-1] + 0.3), 2))
    for k, t0 in enumerate(times):
        st = thud(0.12, 200, 120, 0.025, 0.008, 0.7, 1800, 1.3, mid=0.6)
        sc = bp(r.standard_normal(nsamp(0.05)), 1500, 6000) * np.exp(-tt(0.05) / 0.012) * 0.4
        add_at(o, pan_st(st + pad_to(sc, len(st)), 0.25 if k % 2 else -0.25), t0, r.uniform(0.7, 1.0))
    return stereo_reverb(o, 0.5, 0.12)


def plastic_click():
    """hard plastic CLICK: two snapping shells, bright short modes + small knock"""
    o = np.zeros(nsamp(0.35))
    add_at(o, click(0.004, 1500, 12000, 0.0006, seed=201), 0, 1.3)
    m = modes([1850, 2900, 4300, 6100], [1, .7, .5, .3], [0.02, 0.015, 0.01, 0.008], 0.15, seed=202)
    add_at(o, m, 0.0, 0.8)
    add_at(o, thud(0.12, 320, 200, 0.02, 0.005, 0.3, 2500, 1.2, mid=0.5), 0.0, 0.5)
    add_at(o, click(0.003, 2000, 10000, 0.0005, seed=203), 0.018, 0.6)
    return stereo_reverb(pan_st(o, 0.0), 0.5, 0.12)


def chirp(f0, d=0.09, up=True, seed=0):
    t = tt(d)
    r = np.random.default_rng(seed)
    k = r.uniform(0.3, 0.7)
    f = f0 * (1 + (k if up else -k * 0.6) * (t / d) ** 1.2) * (1 + 0.05 * np.sin(2 * np.pi * r.uniform(40, 80) * t))
    s = np.sin(osc_phase(f)) * np.sin(np.pi * t / d) ** 1.5
    return s


def bird_call(seed, lo=2600, hi=4600):
    """a little songbird phrase: 2-5 chirps"""
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(1.0))
    t = 0.0
    base = r.uniform(lo, hi)
    for k in range(r.integers(2, 6)):
        d = r.uniform(0.04, 0.11)
        add_at(o, chirp(base * r.uniform(0.85, 1.2), d, r.uniform() < 0.6, seed * 10 + k), t, r.uniform(0.6, 1.0))
        t += d + r.uniform(0.02, 0.09)
    return o


def ambience(d, seed=251, birds_per_s=0.9, breeze=1.0, lo=2600, hi=4600):
    """courtyard: breeze + distant birdsong, decorrelated stereo"""
    r = np.random.default_rng(seed)
    n = nsamp(d)
    o = np.zeros((n + nsamp(1.2), 2))
    sl = 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * tt(d + 1.2) + 1.0)
    for c in range(2):
        b = lp(r.standard_normal(len(o)), 500, 2) * 0.6 + hp(lp(r.standard_normal(len(o)), 2500), 800) * 0.08
        o[:, c] += b * sl * breeze
    t = r.uniform(0, 0.4)
    while t < d:
        add_at(o, pan_st(bird_call(int(r.integers(1, 10 ** 6)), lo, hi), r.uniform(-0.9, 0.9)), t, r.uniform(0.25, 0.7))
        t += r.exponential(1 / birds_per_s)
    return stereo_reverb(o, 1.2, 0.3, 7000)[:n]



_NOTE_CACHE = {}


def cached(key, fn):
    if key not in _NOTE_CACHE:
        _NOTE_CACHE[key] = fn()
    return _NOTE_CACHE[key]


def i_marimba(m, vel=1.0):
    def mk():
        f = mtof(m)
        tau = 0.45 * (440 / f) ** 0.5
        s = modes([f, f * 3.93, f * 9.2], [1.0, 0.3, 0.06], [tau, tau * 0.2, tau * 0.07], 0.6, seed=m)
        s[:nsamp(0.003)] += 0.1 * click(0.003, 800, 6000, 0.0008, seed=m)
        return s * adsr(len(s), 0.001, 0.05)
    return vel * cached(('mar', m), mk)


def i_pizz(m, vel=1.0):
    def mk():
        s = pluck_ks(mtof(m), 0.35, damp=0.982, bright=0.3, seed=m)
        return lp(s, 4000) * adsr(nsamp(0.35), 0.001, 0.06)
    return vel * cached(('pz', m), mk)


def i_ubass(m, dur=0.4, vel=1.0):
    """plucked upright bass"""
    def mk():
        d = max(dur, 0.25) + 0.1
        f = mtof(m)
        s = 0.8 * pluck_ks(f, d, damp=0.993, bright=0.55, seed=m + 7)
        t = tt(d)
        s += 0.8 * np.sin(osc_phase(np.full(len(t), f))) * np.exp(-t / 0.25)
        s = lp(s, 1200)
        e = np.ones(len(t))
        k = nsamp(dur)
        e[k:] = np.exp(-np.arange(len(t) - k) / SR / 0.03)
        return s * e * adsr(len(s), 0.004, 0.03)
    return vel * cached(('ub', m, round(dur, 3)), mk)


def i_kick(vel=1.0):
    def mk():
        t = tt(0.3)
        f = 50 + 90 * np.exp(-t / 0.03)
        s = np.sin(osc_phase(f)) * np.exp(-t / 0.12)
        s[:nsamp(0.003)] += 0.1 * click(0.003, 1000, 6000, 0.0006, seed=1)
        return np.tanh(1.5 * s) * adsr(len(t), 0.001, 0.03)
    return vel * cached('kick', mk)


def i_snap(vel=1.0, seed=0):
    def mk():
        t = tt(0.08)
        r = np.random.default_rng(300 + seed % 3)
        s = bp(r.standard_normal(len(t)), 1800, 6500) * np.exp(-t / 0.012)
        s[:nsamp(0.002)] += 0.6 * click(0.002, 3000, 10000, 0.0004, seed=seed % 3)
        s += 0.4 * modes([1250], [1], [0.015], 0.08, seed=seed)
        return s
    return vel * cached(('snap', seed % 3), mk)


def i_hat(vel=1.0, seed=0):
    def mk():
        t = tt(0.05)
        return hp(np.random.default_rng(seed + 50).standard_normal(len(t)), 7500) * np.exp(-t / 0.012)
    return vel * cached(('hat', seed % 4), mk)


def i_shaker(vel=1.0, seed=0):
    def mk():
        t = tt(0.07)
        return bp(np.random.default_rng(seed).standard_normal(len(t)), 5000, 11000) * \
            (np.minimum(1, t / 0.012) * np.exp(-t / 0.02))
    return vel * cached(('shk', seed % 6), mk)


def i_snare(vel=1.0, seed=0):
    def mk():
        t = tt(0.25)
        r = np.random.default_rng(400 + seed % 4)
        s = bp(r.standard_normal(len(t)), 1500, 8000) * np.exp(-t / 0.06)
        s += 0.6 * np.sin(osc_phase(180 + 60 * np.exp(-t / 0.01))) * np.exp(-t / 0.05)
        return s
    return vel * cached(('sn', seed % 4), mk)


def i_clap1(seed):
    """one hand clap (for the crowd)"""
    r = np.random.default_rng(seed)
    t = tt(0.06)
    fc = r.uniform(900, 1600)
    s = bp(r.standard_normal(len(t)), fc * 0.6, fc * 2.5) * np.exp(-t / r.uniform(0.006, 0.012))
    return s


def i_pad(ms, dur, vel=1.0, cutoff=1500, att=0.4, rel=0.6):
    t = tt(dur)
    s = np.zeros(len(t))
    for m in ms:
        for dt in (-0.004, 0.003):
            f = mtof(m) * (1 + dt) * (1 + 0.003 * np.sin(2 * np.pi * 5 * t + 1000 * dt))
            s += bl_saw(f, 30, cutoff * 2.5)
    s = lp(s, cutoff, 2) / len(ms)
    return vel * s * adsr(len(t), att, rel)


def i_glock(m, vel=1.0):
    def mk():
        return bell(mtof(m), 0.9, 0.35, ratios=(1, 2.76, 5.4), amps=(1, .2, .06), seed=m)
    return vel * cached(('gl', m), mk)


def i_guitar(m, dur, vel=1.0, seed=0):
    def mk():
        f = mtof(m)
        s = pluck_ks(f, dur, damp=0.9985 if f < 200 else 0.998, bright=0.4, seed=seed + m)
        body = bp(s, 90, 260) * 0.6 + bp(s, 380, 700) * 0.25
        s = lp(s + body, 4200)
        return s
    return vel * cached(('gt', m, round(dur, 2), seed % 3), mk)


class Track:
    def __init__(self, n):
        self.dry = np.zeros((n, 2))
        self.wet = np.zeros((n, 2))

    def add(self, s, t, gain=1.0, pan=0.0, send=0.15):
        st = pan_st(s, pan) if s.ndim == 1 else s
        add_at(self.dry, st, t, gain)
        if send:
            add_at(self.wet, st, t, gain * send)


N_ = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8,
      'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def nm(s):
    return 12 * (int(s[-1]) + 1) + N_[s[:-1]]


# =====================================================================================================
# 6. SOUND DESIGN (layered: transient + body + tail). Each returns mono or (n,2) float, any scale.
#    Everything is an ORIGINAL synthesised design (no imitation of a real OS sound).
# =====================================================================================================
def phone_tick(pitch=1.0, seed=11, low=1.0):
    """battery digit tick: crisp plastic click (transient) + tiny woody tok (body) + glassy ping above the voice
    band (tail) + a soft low 'tuk' so it reads on phone speakers"""
    o = np.zeros(nsamp(0.45))
    add_at(o, click(0.004, 2500, 12000, 0.0006, seed=seed), 0, 1.0)
    add_at(o, modes([1180 * pitch, 2650 * pitch], [1, .4], [0.018, 0.009], 0.08, seed=seed), 0.0, 0.55)
    add_at(o, low * thud(0.12, 180 * pitch, 110 * pitch, 0.03, 0.006, 0.2, 1500, 1.2, mid=0.3), 0, 0.6)
    t = tt(0.35)
    ping = np.sin(osc_phase(np.full(len(t), 5400 * pitch))) * np.exp(-t / 0.07) * adsr(len(t), 0.001, 0.02)
    add_at(o, hp(ping, 4200), 0.004, 0.22)
    return reverb(o, 0.35, 0.12)


def tick_drop():
    """41 -> 40: tick + a 'pulse' and a one-notch dim (soft low whomp + downward filtered air)"""
    o = np.zeros((nsamp(1.0), 2))
    add_at(o, pan_st(phone_tick(1.0, 12), 0), 0, 1.0)
    t = tt(0.5)
    wh = np.sin(osc_phase(70 + 60 * np.exp(-t / 0.08))) * np.exp(-t / 0.18) * adsr(len(t), 0.01, 0.05)
    add_at(o, pan_st(wh, 0), 0.01, 0.55)
    dn = noise_sweep(0.5, 2600, 400, q=1.0, curve=0.8, seed=13) * np.exp(-t / 0.2) * np.minimum(1, t / 0.03)
    add_at(o, pan_st(dn, 0), 0.02, 0.22)
    return stereo_reverb(o, 0.6, 0.15)


def power_down(big=1.0, seed=21):
    """lights out: heavy relay THUNK + CRT-style falling whine + sub drop + a tiny high zap"""
    o = np.zeros((nsamp(1.6), 2))
    add_at(o, pan_st(click(0.006, 1500, 10000, 0.001, seed=seed), 0), 0, 0.9)
    add_at(o, pan_st(thud(0.7, 120, 38, 0.2, 0.03, 0.6, 500, 2.2, mid=0.5), 0), 0.003, 1.2 * big)
    t = tt(0.55)
    f = 60 + 900 * np.exp(-t / 0.09)
    wh = (np.sin(osc_phase(f)) + 0.3 * np.sin(2 * osc_phase(f))) * np.exp(-t / 0.2) * adsr(len(t), 0.002, 0.08)
    add_at(o, pan_st(lp(wh, 2500), 0), 0.005, 0.35)
    zap = hp(np.random.default_rng(seed + 1).standard_normal(nsamp(0.05)), 6000) * np.exp(-tt(0.05) / 0.01)
    add_at(o, pan_st(zap, 0), 0, 0.3)
    return stereo_reverb(o, 1.2, 0.25, 3000)


def sparkle_chime():
    """100%: fast rising bell arpeggio (C6 E6 G6 C7 E7) + glittering grains + warm swell"""
    o = np.zeros((nsamp(1.8), 2))
    for k, m in enumerate([84, 88, 91, 96, 100]):
        b = bell(mtof(m), 1.2, 0.45, ratios=(1, 2.0, 3.0, 4.2), amps=(1, .3, .12, .05), seed=30 + k)
        add_at(o, pan_st(b, -0.5 + 0.25 * k), 0.045 * k, 0.6 + 0.08 * k)
    g = grains(1.1, 70, 5000, 14000, (0.004, 0.012), lambda u: (1 - u) ** 1.5, seed=31)
    add_at(o, pan_st(g, 0.3), 0.05, 0.5)
    pad = i_pad([nm('C4'), nm('G4'), nm('E5')], 1.2, 1.0, 1800, 0.05, 0.6)
    add_at(o, pan_st(pad, 0), 0, 0.25)
    return stereo_reverb(o, 1.5, 0.3, 7000)


def wave_swish():
    """unison wave: soft air swish + three cheesy glock blips"""
    o = np.zeros((nsamp(1.0), 2))
    d = 0.35
    t = tt(d)
    sw = noise_sweep(d, 700, 3200, q=1.3, seed=35) * np.sin(np.pi * t / d) ** 1.5
    add_at(o, pan_st(sw, np.linspace(-0.6, 0.6, len(t))), 0, 0.6)
    for k, m in enumerate([86, 91, 98]):
        add_at(o, pan_st(i_glock(m), 0.2 * (k - 1)), 0.06 + 0.07 * k, 0.5)
    return stereo_reverb(o, 0.9, 0.25)


def ding_bong():
    """ORIGINAL low-battery two-tone: bright bell DING (B5) then a rounder lower BONG (E5) with a tiny sag,
    each with a soft sub-octave body"""
    o = np.zeros((nsamp(2.0), 2))
    for k, (t0, m, tau, sag) in enumerate([(0.0, 83, 0.3, 0.0), (0.26, 76, 0.5, 0.02)]):
        f = mtof(m)
        d = 1.5
        t = tt(d)
        pe = 1 - sag * np.clip((t - 0.05) / 0.4, 0, 1)
        s = modes([f, 2.0 * f, 3.01 * f, 4.2 * f], [1, .2, .07, .03], [tau, tau * .4, tau * .2, tau * .1], d,
                  pitch_env=pe, seed=40 + k)
        s += 0.45 * np.sin(osc_phase(f / 2 * pe)) * np.exp(-t / (tau * 1.2))
        s[:nsamp(0.003)] += 0.2 * click(0.003, 2000, 9000, 0.0006, seed=42 + k)
        add_at(o, pan_st(s * adsr(len(s), 0.002, 0.1), 0.1 * (-1) ** k), t0, 1.0 if k else 0.85)
    return stereo_reverb(o, 1.1, 0.22, 6000)


def alert_pop():
    """warning card pops: rubbery POP + spring BOING (wobbling pitch)"""
    o = np.zeros((nsamp(1.0), 2))
    add_at(o, pan_st(click(0.005, 800, 8000, 0.0012, seed=51), 0), 0, 0.8)
    t = tt(0.06)
    pop = np.sin(osc_phase(300 + 900 * (t / 0.06))) * np.sin(np.pi * t / 0.06)
    add_at(o, pan_st(pop, 0), 0, 0.8)
    t = tt(0.55)
    f = 210 * (1 + 0.25 * np.sin(2 * np.pi * 14 * t) * np.exp(-t / 0.18)) * (1 + 0.3 * np.exp(-t / 0.05))
    bo = (np.sin(osc_phase(f)) + 0.25 * np.sin(2 * osc_phase(f))) * np.exp(-t / 0.2) * adsr(len(t), 0.004, 0.05)
    add_at(o, pan_st(bo, 0), 0.02, 0.8)
    return stereo_reverb(o, 0.6, 0.15)


def door_slam(seed=61, pitch=1.0):
    """wooden front door SLAM: latch click + body thud + wood panel modes + frame rattle + slap echo"""
    o = np.zeros((nsamp(1.2), 2))
    add_at(o, pan_st(click(0.006, 1200, 8000, 0.0012, seed=seed), 0), 0, 0.8)
    body = thud(0.6, 115 * pitch, 50 * pitch, 0.13, 0.015, 0.8, 700, 2.4, mid=0.7)
    add_at(o, pan_st(body, 0), 0.002, 1.2)
    w = modes([f * pitch for f in (170, 330, 610, 940, 1500)], [1, .8, .5, .3, .15],
              [0.12, 0.09, 0.06, 0.04, 0.03], 0.6, 0.01, seed=seed + 1)
    w *= 1 + 0.25 * np.sin(2 * np.pi * 11 * tt(0.6)) * np.exp(-tt(0.6) / 0.15)
    add_at(o, pan_st(w, 0), 0.002, 0.45)
    add_at(o, pan_st(click(0.004, 1500, 7000, 0.001, seed=seed + 2), 0.1), 0.09, 0.3)   # latch bounce
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
    o = stereo_reverb(o, 0.8, 0.18, 4000)
    ec = np.zeros_like(o)
    add_at(ec, lp(o, 2000), 0.14, 0.15)
    return o + ec


def flash_clicks(n=7, dt=0.075, seed=71):
    """rapid flashlight CLICK-CLICK-CLICK in a wave (L -> R), each with a tiny bulb 'whum' swelling"""
    o = np.zeros((nsamp(n * dt + 0.9), 2))
    r = np.random.default_rng(seed)
    for k in range(n):
        pn = -0.8 + 1.6 * k / max(1, n - 1)
        c = plastic_click()[:, 0] * r.uniform(0.75, 1.0)
        add_at(o, pan_st(c, pn), k * dt + r.uniform(-0.008, 0.008), 1.0)
        t = tt(0.3)
        hum = (np.sin(osc_phase(np.full(len(t), 120.0))) + 0.3 * np.sin(osc_phase(np.full(len(t), 240.0)))) * \
            np.minimum(1, t / 0.05) * np.exp(-t / 0.15)
        add_at(o, pan_st(hum, pn), k * dt + 0.01, 0.12)
    return stereo_reverb(o, 0.5, 0.12)


def cricket(d, seed=81, rate=1.0):
    """crickets: 4.4 kHz chirp trains (3-4 pulses), two insects, decorrelated"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.3), 2))
    for ins, (f0, pn, per) in enumerate([(4400, -0.4, 0.62), (4750, 0.5, 0.81)]):
        t = r.uniform(0.05, 0.3)
        while t < d:
            for p in range(r.integers(3, 5)):
                tq = tt(0.018)
                s = np.sin(osc_phase(np.full(len(tq), f0 * r.uniform(0.99, 1.01)))) * np.sin(np.pi * tq / 0.018)
                add_at(o, pan_st(s, pn), t + p * 0.032, 1.0 if ins == 0 else 0.7)
            t += per / rate * r.uniform(0.9, 1.1)
    return stereo_reverb(o, 1.0, 0.3, 8000)


def slow_clock(d, period=1.1, seed=91):
    """Low Power Mode clock: tick ... tock, slowed down (pitched low, smeared, roomy)"""
    o = np.zeros((nsamp(d + 0.8), 2))
    k = 0
    while k * period < d:
        pitch = 0.42 if k % 2 == 0 else 0.36
        tk = phone_tick(pitch, 92 + k % 2, low=1.6)
        tk = lp(tk, 2500)
        tk = np.concatenate([tk, np.zeros(nsamp(0.2))])
        tk = tk + 0.5 * np.roll(lp(tk, 900), nsamp(0.03))                 # smeared, 'slowed tape' double
        add_at(o, pan_st(tk, 0.3 * (-1) ** k), k * period, 1.0)
        k += 1
    return stereo_reverb(o, 1.4, 0.35, 3000)


def pill_pop():
    """status pill slides in: soft rounded 'blup' + tiny click"""
    o = np.zeros(nsamp(0.5))
    t = tt(0.12)
    s = np.sin(osc_phase(420 + 500 * (t / 0.12) ** 0.7)) * np.sin(np.pi * t / 0.12) ** 0.8
    add_at(o, s, 0, 1.0)
    add_at(o, click(0.003, 2000, 9000, 0.0006, seed=95), 0.0, 0.4)
    return reverb(o, 0.5, 0.15)


def clock_whirl_bloop():
    """lunch: clock hands whirl (accelerating ratchet) then an ultra-slow liquid BLOOOOP"""
    o = np.zeros((nsamp(2.6), 2))
    t, k = 0.0, 0
    while t < 0.75:
        c = click(0.003, 2500, 10000, 0.0006, seed=100 + k % 5) + \
            0.4 * modes([3100], [1], [0.006], 0.02, seed=k % 5)[:nsamp(0.003)]
        add_at(o, pan_st(c, 0.2 * np.sin(k)), t, 0.5 + 0.5 * t / 0.75)
        t += 0.06 * (1 - 0.8 * t / 0.75) + 0.008
        k += 1
    # slowed bloop: a droplet with its pitch glide stretched ~8x
    d = 1.3
    tq = tt(d)
    f = 95 + 330 * (tq / d) ** 1.6
    bl = (np.sin(osc_phase(f)) + 0.15 * np.sin(2 * osc_phase(f))) * np.sin(np.pi * np.clip(tq / d, 0, 1)) ** 0.7
    bl *= 1 + 0.15 * np.sin(2 * np.pi * 3.0 * tq)
    add_at(o, pan_st(lp(bl, 1200), 0), 0.78, 0.9)
    return stereo_reverb(o, 1.6, 0.35, 3000)


def dim_hum():
    """5%: power-down hum: mains buzz with its pitch sagging and its filter closing"""
    d = 1.4
    t = tt(d)
    f = 120 * (1 - 0.4 * (t / d) ** 0.8)
    s = bl_saw(f, 20, 3000) * 0.6 + np.sin(osc_phase(f)) * 0.8
    k = np.clip(t / d, 0, 1)
    s = lp(s, 1500, 2) * (1 - 0.2 * k)
    s = s * np.minimum(1, t / 0.04) * (1 - k) ** 1.2
    s += 0.6 * thud(d, 90, 40, 0.3, 0.05, 0.3, 300, 1.4, mid=0.2)
    return stereo_reverb(pan_st(s, 0), 0.9, 0.2, 2500)


def granny_hey():
    """Grandma's gruff 'HEY!': breathy /h/ onset + raspy shouted /eɪ/ through moving formants (older female,
    f0 ~ 255 -> 200 Hz with jitter and rasp), saturated, outdoor slap. Clearly not the narrator."""
    r = np.random.default_rng(111)
    d = 0.46
    n = nsamp(d)
    t = np.arange(n) / SR
    h = 0.07                                               # /h/ length
    u = np.clip((t - h) / (d - h), 0, 1)
    f0 = 255 * (1 + 0.12 * np.sin(np.pi * np.clip(u / 0.4, 0, 1))) * (1 - 0.25 * u ** 1.3)
    f0 *= 1 + 0.03 * np.sin(2 * np.pi * 7 * t) + 0.02 * uniform_filter1d(r.standard_normal(n), 200)
    src = naive_saw(f0)
    src *= 1 + 0.5 * np.sin(osc_phase(f0 / 2))            # sub-harmonic rasp (vocal fry growl)
    src += 0.35 * r.standard_normal(n)                     # breath
    block = 240
    nb = n // block + 1
    tr_ = np.zeros((nb, 3))
    for b in range(nb):
        x = np.clip((b * block / SR - h) / (d - h), 0, 1)
        tr_[b] = [720 - 300 * x, 1750 + 600 * x, 2650 + 300 * x]      # /e/ -> /i/ glide
    v = formant_track(src, tr_, block, bws=(0.14, 0.10, 0.08), gains=(1.0, 0.7, 0.35))
    env = np.where(t < h, 0.25 * (t / h), 1.0) * np.minimum(1, (d - t) / 0.12) ** 1.2
    v = v * uniform_filter1d(env, nsamp(0.01))
    hh = bp(r.standard_normal(n), 900, 3500) * np.clip(1 - t / h, 0, 1) * (t < h + 0.02) * 0.6
    v = v / (np.max(np.abs(v)) + 1e-9) + hh
    v = np.tanh(2.6 * v) + 0.25 * lp(v, 400)
    v = hp(v, 150)
    o = stereo_reverb(pan_st(v, -0.15), 0.7, 0.2, 5000)
    ec = np.zeros_like(o)
    add_at(ec, lp(o, 3000), 0.11, 0.12)
    return o + ec


def rise_ding(rise):
    """slider rises (whistle sliding up over `rise` s) -> bright DING + sparkle on the last word. anchor = ding"""
    o = np.zeros((nsamp(rise + 1.8), 2))
    t = tt(rise)
    f = 500 * (5.0 ** ((t / rise) ** 1.4)) * (1 + 0.012 * np.sin(2 * np.pi * 6 * t))
    w = (np.sin(osc_phase(f)) + 0.1 * np.sin(2 * osc_phase(f))) * np.minimum(1, t / 0.08) * (0.4 + 0.6 * t / rise)
    add_at(o, pan_st(w, np.linspace(-0.3, 0.3, len(t))), 0, 0.5)
    for k, (m, a) in enumerate([(96, 1.0), (103, 0.5), (108, 0.3)]):
        b = bell(mtof(m), 1.5, 0.6, ratios=(1, 2.0, 3.0, 4.1), amps=(1, .3, .12, .05), seed=120 + k)
        add_at(o, pan_st(b, 0.15 * k), rise, a)
    g = grains(0.8, 90, 6000, 15000, (0.003, 0.01), lambda q: (1 - q) ** 2, seed=121)
    add_at(o, pan_st(g, 0), rise + 0.01, 0.35)
    add_at(o, pan_st(thud(0.3, 200, 90, 0.06, 0.01, 0.2, 900, 1.2, mid=0.2), 0), rise, 0.35)
    return stereo_reverb(o, 1.3, 0.3, 8000), rise


def cabin_ding():
    """seatbelt-style single soft chime (warm two-partial bell, long ring)"""
    d = 1.6
    t = tt(d)
    f = mtof(81)
    s = np.sin(osc_phase(np.full(len(t), f))) * np.exp(-t / 0.45) + \
        0.2 * np.sin(osc_phase(np.full(len(t), 2.0 * f))) * np.exp(-t / 0.15) + \
        0.06 * np.sin(osc_phase(np.full(len(t), 3.0 * f))) * np.exp(-t / 0.06) + \
        0.4 * np.sin(osc_phase(np.full(len(t), f / 2))) * np.exp(-t / 0.5)
    s *= adsr(len(t), 0.003, 0.2)
    return stereo_reverb(pan_st(s, 0.1), 1.0, 0.25, 6000)


def falling_whistle(d):
    """cartoon falling whistle: slide 2300 -> 420 Hz over d"""
    t = tt(d)
    f = 2300 * (420 / 2300) ** ((t / d) ** 1.2) * (1 + 0.01 * np.sin(2 * np.pi * 7 * t))
    s = np.sin(osc_phase(f)) + 0.08 * np.sin(2 * osc_phase(f))
    s += 0.15 * bp(np.random.default_rng(131).standard_normal(len(t)), 1500, 5000)
    s *= np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.02)
    return stereo_reverb(pan_st(s, 0), 0.6, 0.15)


def bonk(pitch=1.0, seed=141, helmet=False):
    """cartoon BONK on the sidewalk: hollow knock (pitch drop) + woodblock modes + tiny pavement slap"""
    o = np.zeros(nsamp(0.6))
    t = tt(0.4)
    pe = 1 + 0.5 * np.exp(-t / 0.012)
    f = (560 if helmet else 430) * pitch
    s = modes([f, f * 2.3, f * 3.9], [1, .4, .15], [0.09 if helmet else 0.06, 0.03, 0.015], 0.4, pitch_env=pe,
              seed=seed)
    s[:nsamp(0.003)] += 0.5 * click(0.003, 1500, 9000, 0.0006, seed=seed)
    add_at(o, s, 0, 1.0)
    add_at(o, thud(0.2, 160, 80, 0.04, 0.01, 0.5, 1500, 1.5, mid=0.5), 0, 0.5)
    return reverb(o, 0.5, 0.14)


def helmet_bonk_boing():
    """helmeted bird lands: plastic helmet BONK + spring BOING (bounces off the pavement unharmed)"""
    o = np.zeros((nsamp(1.2), 2))
    add_at(o, pan_st(bonk(1.15, 151, helmet=True), 0), 0, 1.0)
    t = tt(0.7)
    f = 180 * (1 + 0.9 * (1 - np.exp(-t / 0.12))) * (1 + 0.18 * np.sin(2 * np.pi * 16 * t) * np.exp(-t / 0.25))
    bo = (np.sin(osc_phase(f)) + 0.3 * np.sin(2 * osc_phase(f))) * np.exp(-t / 0.28) * adsr(len(t), 0.004, 0.06)
    add_at(o, pan_st(bo, 0.1), 0.06, 0.8)
    add_at(o, pan_st(bonk(1.4, 152, helmet=True), 0.1), 0.38, 0.3)                  # small second bounce
    return stereo_reverb(o, 0.6, 0.15)


def power_on_boom(pre=0.24):
    """wake up: reverse air swell (in the punch pause) -> power-on BOOM (sub + body + bright crack) ->
    charging chime BA-DING (G5 -> D6). anchor = boom"""
    o = np.zeros((nsamp(pre + 2.4), 2))
    t = tt(pre)
    sw = noise_sweep(pre, 300, 5000, q=1.0, curve=0.8, seed=161) * (t / pre) ** 2.5
    add_at(o, pan_st(sw, 0), 0, 0.5)
    b = thud(1.4, 95, 32, 0.45, 0.04, 0.8, 400, 2.4, mid=0.6)
    add_at(o, pan_st(b, 0), pre, 1.3)
    add_at(o, pan_st(click(0.008, 1500, 12000, 0.0015, seed=162), 0), pre, 0.8)
    for k, (dt, m) in enumerate([(0.16, 79), (0.30, 86)]):
        bb = bell(mtof(m), 1.3, 0.5, ratios=(1, 2.0, 3.0, 4.2), amps=(1, .35, .15, .05), seed=163 + k)
        bb += 0.3 * np.sin(osc_phase(np.full(len(bb), mtof(m) / 2))) * np.exp(-tt(1.3) / 0.4)
        add_at(o, pan_st(bb, 0.15 * (2 * k - 1)), pre + dt, 0.35 if k == 0 else 0.45)
    return stereo_reverb(o, 1.5, 0.28, 5000), pre


def plug_clunk():
    """the colossal plug pushes home: heavy metal-plastic CLUNK + low boom + latch rattle + charge blip"""
    o = np.zeros((nsamp(1.6), 2))
    add_at(o, pan_st(click(0.008, 800, 7000, 0.0015, seed=171), 0), 0, 0.9)
    add_at(o, pan_st(thud(0.9, 85, 33, 0.25, 0.02, 0.9, 500, 2.6, mid=0.8), 0), 0.004, 1.3)
    m = modes([140, 310, 520, 790, 1180], [1, .7, .5, .3, .18], [0.2, 0.14, 0.1, 0.07, 0.05], 0.8, 0.01, seed=172)
    add_at(o, pan_st(m, 0), 0.004, 0.5)
    add_at(o, pan_st(click(0.004, 1200, 6000, 0.001, seed=173), 0.2), 0.11, 0.35)
    b = bell(mtof(91), 0.6, 0.15, ratios=(1, 2.0), amps=(1, .2), seed=174)
    add_at(o, pan_st(b, 0), 0.35, 0.18)
    o = np.tanh(1.4 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 1.8, 0.3, 3000)


def sad_horn(short=False):
    """party horn that droops: buzzy reed toot sagging in pitch (and a small sad tail)"""
    d = 0.35 if short else 0.9
    t = tt(d)
    f = 330 * (1 - (0.22 if not short else 0.15) * (t / d) ** 1.5) * (1 + 0.012 * np.sin(2 * np.pi * 9 * t))
    s = naive_saw(f) + 0.6 * bl_square(f, 12, 6000)
    s = bp(s, 300, 3200) + 0.08 * np.random.default_rng(181).standard_normal(len(t))
    s *= np.minimum(1, t / 0.03) * np.where(t < d - 0.15, 1, np.clip((d - t) / 0.15, 0, 1))
    s *= 1 - 0.3 * (t / d)
    s = np.tanh(2 * s)
    return stereo_reverb(pan_st(s, -0.15), 0.7, 0.18)


def low_tick_horn():
    o = np.zeros((nsamp(1.4), 2))
    add_at(o, pan_st(lp(phone_tick(0.6, 185, 1.5), 4000), 0), 0, 1.0)
    add_at(o, sad_horn(), 0.18, 0.9)
    return o


def focus_click(seed=191, ring=True):
    """telescope focus: two-stage lens CLICK + tiny brass ring"""
    o = np.zeros(nsamp(0.6))
    add_at(o, click(0.004, 1500, 10000, 0.0007, seed=seed), 0, 1.0)
    add_at(o, modes([2300, 3700], [1, .5], [0.015, 0.01], 0.06, seed=seed), 0, 0.5)
    add_at(o, click(0.003, 2000, 10000, 0.0006, seed=seed + 1), 0.035, 0.6)
    if ring:
        add_at(o, bell(mtof(98), 0.5, 0.12, ratios=(1, 2.7), amps=(1, .2), seed=seed), 0.035, 0.15)
    return reverb(o, 0.5, 0.12)


def synth_swell(d):
    """mysterious synth swell: detuned saw pad (Am add9) with a rising filter + airy riser"""
    t = tt(d)
    s = np.zeros(len(t))
    for m in (nm('A2'), nm('E3'), nm('B3'), nm('C4'), nm('E4')):
        for dt in (-0.005, 0.004):
            s += bl_saw(np.full(len(t), mtof(m) * (1 + dt)), 25, 5000)
    out = np.zeros(len(t))
    B = 960
    zi = None
    for b0 in range(0, len(t), B):
        fc = 300 * (8 ** ((b0 / len(t)) ** 1.3))
        sos = bq('low', fc)
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        out[b0:b0 + B], zi = sosfilt(sos, s[b0:b0 + B], zi=zi)
    out *= (t / d) ** 1.5 * adsr(len(t), 0.05, 0.05)
    air = noise_sweep(d, 800, 9000, q=1.2, curve=1.0, seed=201) * (t / d) ** 2
    o = pan_st(out / 10, 0) + pan_st(air, 0) * 0.25
    return stereo_reverb(o, 2.0, 0.4, 6000)


def focus_snap(whip=False, seed=211):
    """focus SNAP (blur-free punch-in), optionally with a whip whoosh before it (anchor = snap)"""
    pre = 0.16 if whip else 0.0
    o = np.zeros((nsamp(pre + 0.7), 2))
    if whip:
        t = tt(pre)
        w = noise_sweep(pre, 900, 5000, q=1.0, seed=seed) * (t / pre) ** 1.5
        add_at(o, pan_st(w, np.linspace(-0.7, 0.4, len(t))), 0, 0.8)
    add_at(o, pan_st(focus_click(seed + 1, ring=False), 0), pre, 1.0)
    add_at(o, pan_st(thud(0.18, 240, 120, 0.04, 0.008, 0.3, 2000, 1.4, mid=0.5), 0), pre, 0.5)
    t = tt(0.4)
    sh = np.sin(osc_phase(np.full(len(t), 6200.0))) * np.exp(-t / 0.08)
    add_at(o, pan_st(hp(sh, 5000), 0), pre + 0.005, 0.15)
    return stereo_reverb(o, 0.7, 0.18), pre


def bar_ticks(dt=0.11):
    """four signal bars pop in: rising plastic tick-blips"""
    o = np.zeros((nsamp(4 * dt + 0.6), 2))
    for k, m in enumerate([79, 83, 86, 91]):
        t = tt(0.07)
        s = (np.sin(osc_phase(np.full(len(t), mtof(m)))) + 0.2 * np.sin(osc_phase(np.full(len(t), 2 * mtof(m))))) * \
            np.exp(-t / 0.02)
        s[:nsamp(0.002)] += 0.4 * click(0.002, 2500, 10000, 0.0005, seed=220 + k)
        add_at(o, pan_st(s, -0.45 + 0.3 * k), k * dt, 0.7 + 0.1 * k)
    return stereo_reverb(o, 0.6, 0.15)


def tilt_rumble():
    """the town tips 90 degrees: deep rumble (1.6 s) + grinding creak + the screen-rotate THUNK as it settles
    (thunk at +0.55 s)"""
    d = 1.8
    t = tt(d)
    r = np.random.default_rng(231)
    rum = lp(r.standard_normal(len(t)), 120, 4) * 6 + 0.6 * lp(r.standard_normal(len(t)), 400)
    rum *= np.minimum(1, t / 0.08) * np.exp(-np.maximum(0, t - 0.5) / 0.45)
    rum *= 1 + 0.4 * np.sin(2 * np.pi * 7 * t)
    cr = noise_sweep(0.6, 500, 180, q=3.0, seed=232) * np.sin(np.pi * tt(0.6) / 0.6)
    o = np.zeros((nsamp(d + 0.4), 2))
    add_at(o, pan_st(rum, 0), 0, 1.0)
    add_at(o, pan_st(cr, np.linspace(-0.6, 0.6, len(cr))), 0.05, 0.6)
    add_at(o, pan_st(thud(0.8, 100, 35, 0.22, 0.02, 0.9, 600, 2.4, mid=0.7), 0), 0.55, 1.3)
    add_at(o, pan_st(click(0.006, 1000, 7000, 0.0012, seed=233), 0), 0.55, 0.6)
    o = np.tanh(1.2 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 1.2, 0.2, 3000)


def splash(size=1.0, seed=241):
    """SPLASH: low PLOP (sine drop) + water crash (shaped noise) + droplet grains falling back"""
    d = 1.3
    t = tt(d)
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.3), 2))
    plop = np.sin(osc_phase(60 + 200 * size ** -0.5 * np.exp(-t / 0.05))) * np.exp(-t / 0.12)
    add_at(o, pan_st(plop, 0), 0, 0.9)
    cr = bp(r.standard_normal(len(t)), 250, 7000) * np.minimum(1, t / 0.008) * np.exp(-t / (0.22 * size))
    cr += 0.5 * lp(r.standard_normal(len(t)), 900) * np.exp(-t / (0.3 * size))
    add_at(o, pan_st(cr, 0.2), 0, 0.8)
    g = grains(0.9 * size, 120, 1500, 9000, (0.002, 0.008), lambda u: (1 - u) ** 1.6, seed=seed + 1)
    add_at(o, pan_st(g, -0.2), 0.12, 0.6)
    for k in range(int(6 * size)):
        dr = np.sin(osc_phase(900 + 1500 * r.uniform() + 900 * tt(0.04) / 0.04)) * np.exp(-tt(0.04) / 0.012)
        add_at(o, pan_st(dr, r.uniform(-0.8, 0.8)), 0.25 + r.uniform(0, 0.6 * size), 0.15)
    return stereo_reverb(o, 1.0, 0.2, 6000)


def car_horn(d=0.75, slide=0.16, gain_drop=0.0, seed=251):
    """two-tone car horn (F4 + A4 reedy squares), pitch sliding down as it rolls past, panned L -> R"""
    t = tt(d)
    k = (t / d) ** 1.2
    s = np.zeros(len(t))
    for f0 in (349.2, 440.0):
        f = f0 * (1 - slide * k)
        s += bl_square(f, 9, 5000) + 0.5 * naive_saw(f)
    s = bp(s, 300, 3000) + 0.3 * lp(s, 600)
    s *= np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.05) * (1 - gain_drop * k)
    s = np.tanh(1.5 * s / np.max(np.abs(s)))
    return stereo_reverb(pan_st(s, np.linspace(-0.6, 0.6, len(t))), 0.6, 0.15)


def sad_honk():
    """tiny sad honk: one short sagging meep, quiet"""
    return car_horn(0.32, 0.12, 0.5, 252)


def rotate_blip():
    """rotate glyph blip: two quick soft rising notes + small swirl"""
    o = np.zeros((nsamp(0.8), 2))
    for k, m in enumerate([81, 88]):
        t = tt(0.12)
        s = np.sin(osc_phase(np.full(len(t), mtof(m)) * (1 + 0.04 * t / 0.12))) * np.exp(-t / 0.05)
        add_at(o, pan_st(s, 0.3 * (2 * k - 1)), 0.07 * k, 0.8)
    sw = noise_sweep(0.3, 1200, 4000, q=2.0, seed=261) * np.sin(np.pi * tt(0.3) / 0.3)
    add_at(o, pan_st(sw, np.linspace(0.5, -0.5, nsamp(0.3))), 0, 0.2)
    return stereo_reverb(o, 0.7, 0.2)


def bezel_slide():
    """the phone bezel slides in: low eerie hum swell (A1 + E2 + a high glassy partial) + a smooth slide"""
    d = 1.6
    t = tt(d)
    hum = np.sin(osc_phase(np.full(len(t), 55.0))) + 0.6 * np.sin(osc_phase(np.full(len(t), 82.4 * 1.003))) + \
        0.15 * np.sin(osc_phase(np.full(len(t), 1760.0))) * (1 + 0.5 * np.sin(2 * np.pi * 0.7 * t))
    hum *= np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.5)
    sl = noise_sweep(0.5, 400, 1800, q=1.5, seed=271) * np.sin(np.pi * tt(0.5) / 0.5) ** 2
    o = pan_st(hum, 0) * 0.8
    add_at(o, pan_st(sl, np.linspace(-0.5, 0.5, len(sl))), 0, 0.5)
    return stereo_reverb(o, 1.5, 0.3, 4000)


def camera_snap():
    """deadpan camera SNAP: shutter clack (two blades) + a short mechanical tail"""
    o = np.zeros((nsamp(0.5), 2))
    add_at(o, pan_st(click(0.005, 1200, 10000, 0.0009, seed=281), 0), 0, 1.0)
    add_at(o, pan_st(modes([1650, 2900, 4700], [1, .6, .3], [0.012, 0.008, 0.006], 0.05, seed=282), 0), 0, 0.6)
    add_at(o, pan_st(click(0.004, 1500, 9000, 0.0008, seed=283), 0), 0.055, 0.7)
    add_at(o, pan_st(thud(0.1, 300, 160, 0.02, 0.006, 0.4, 2500, 1.2, mid=0.5), 0), 0.055, 0.35)
    return stereo_reverb(o, 0.4, 0.1)


def whoosh(d=0.45, f0=500, f1=4500, seed=291):
    t = tt(d)
    s = noise_sweep(d, f0, f1, q=1.2, curve=0.7, seed=seed) * np.sin(np.pi * t / d) ** 1.2
    s += 0.25 * np.sin(osc_phase(800 * (3.5 ** (t / d)))) * np.sin(np.pi * t / d) ** 2
    return stereo_reverb(pan_st(s, np.linspace(-0.7, 0.8, len(t))), 0.6, 0.15)


def plips(n=6, dt=0.07, seed=301):
    """townspeople pop up: bubbly plips"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(n * dt + 0.5), 2))
    for k in range(n):
        d = 0.05
        t = tt(d)
        f0 = r.uniform(600, 900)
        s = np.sin(osc_phase(f0 * (1 + 1.2 * t / d))) * np.sin(np.pi * t / d) ** 0.8
        add_at(o, pan_st(s, r.uniform(-0.8, 0.8)), k * dt + r.uniform(0, 0.02), r.uniform(0.6, 1.0))
    return stereo_reverb(o, 0.6, 0.18)


def crowd_cheer(d=1.6, seed=311):
    """townspeople cheer 'YAAAY': many formant voices on open vowels with rising-falling pitch + claps"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.3), 2))
    n = nsamp(d)
    t = np.arange(n) / SR
    for v in range(14):
        f0 = r.uniform(180, 330) * (1 + 0.25 * np.sin(np.pi * np.clip(t / (d * 0.6), 0, 1)))
        f0 *= 1 + 0.02 * np.sin(2 * np.pi * r.uniform(5, 7) * t)
        src = naive_saw(f0) + 0.2 * r.standard_normal(n)
        F = np.array(VOWELS[r.choice(['a', 'ah', 'e'])], float) * r.uniform(0.95, 1.1)
        s = formant_track(src, np.tile(F, (n // 240 + 1, 1)), 240)
        env = np.minimum(1, t / r.uniform(0.04, 0.12)) * np.exp(-np.maximum(0, t - r.uniform(0.3, 0.7)) / 0.35)
        add_at(o, pan_st(s * env, r.uniform(-0.9, 0.9)), r.uniform(0, 0.08), r.uniform(0.4, 1.0))
    for k in range(int(d * 22)):
        add_at(o, pan_st(i_clap1(320 + k), r.uniform(-0.9, 0.9)), 0.1 + r.uniform(0, d - 0.2), r.uniform(0.3, 0.8) * 3)
    o = hp(o, 150)
    return stereo_reverb(o, 1.2, 0.35, 5000)


def cheer_pop():
    o = np.zeros((nsamp(2.2), 2))
    add_at(o, party_pop(), 0, 1.0)
    add_at(o, crowd_cheer() * 0.8, 0.02, 1.0)
    add_at(o, confetti_flutter(1.4, dens=30) * 0.6, 0.1, 1.0)
    return o


def i_brass(m, dur, vel=1.0, seed=0):
    """synth brass: detuned saw stack with a fast filter 'blat' + slow vibrato"""
    t = tt(dur + 0.25)
    f = mtof(m) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.2) / 0.3, 0, 1))
    f = f * (1 - 0.02 * np.exp(-t / 0.03))
    s = sum(bl_saw(f * (1 + dt), 30, 7000) for dt in (-0.004, 0.0, 0.005)) / 3
    out = np.zeros(len(t))
    B = 480
    zi = None
    for b0 in range(0, len(t), B):
        tb = b0 / SR
        fc = 900 + 3200 * np.exp(-tb / 0.12) * min(1, tb / 0.02 + 0.3) + 700
        sos = bq('low', min(fc, 9000))
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        out[b0:b0 + B], zi = sosfilt(sos, s[b0:b0 + B], zi=zi)
    e = np.minimum(1, t / 0.025) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.08))
    return vel * out * e


def fanfare():
    """heroic trumpet fanfare in C: three triplet pickups (G4 G4 G4) -> C5 E5 -> held C major chord at
    FANFARE_HIT + timpani + cymbal swell. anchor = first note on 'statue'"""
    o = np.zeros((nsamp(2.8), 2))
    seq = [(0.0, ['G4'], 0.09), (0.11, ['G4'], 0.09), (0.22, ['C5', 'G4'], 0.09), (0.32, ['E5', 'C5'], 0.08)]
    for t0, ns, du in seq:
        for j, n_ in enumerate(ns):
            add_at(o, pan_st(i_brass(nm(n_), du, 1.0, seed=j), 0.2 * j - 0.1), t0, 0.8)
    hit = FANFARE_HIT
    for j, (n_, a) in enumerate([('C4', 0.6), ('E4', 0.6), ('G4', 0.7), ('C5', 0.9), ('G5', 0.7)]):
        add_at(o, pan_st(i_brass(nm(n_), 1.15, 1.0, seed=10 + j), -0.4 + 0.2 * j), hit + 0.006 * j, a)
    tim = thud(1.2, 110, 65, 0.35, 0.03, 0.4, 500, 1.5, mid=0.3)
    add_at(o, pan_st(tim, 0), hit, 1.0)
    for k in range(4):
        add_at(o, pan_st(thud(0.3, 100, 70, 0.08, 0.02, 0.4, 500, 1.3, mid=0.3), 0), 0.0 + 0.11 * k, 0.35)
    cym = hp(np.random.default_rng(321).standard_normal(nsamp(1.6)), 5000) * np.exp(-tt(1.6) / 0.5)
    add_at(o, pan_st(cym, 0.3), hit, 0.25)
    sp = grains(1.2, 60, 6000, 15000, (0.003, 0.01), lambda u: (1 - u) ** 1.5, seed=322)
    add_at(o, pan_st(sp, -0.3), hit + 0.05, 0.4)
    return stereo_reverb(o, 1.6, 0.3, 6000)


def cable_rattle():
    """charger cable held up: plastic plug clacks + cord rattle"""
    o = np.zeros((nsamp(0.9), 2))
    r = np.random.default_rng(331)
    g = grains(0.45, 160, 1200, 8000, (0.001, 0.004), lambda u: (1 - u) ** 0.8 * (0.5 + 0.5 * np.sin(30 * u) ** 2),
               seed=332, body=0.3)
    add_at(o, pan_st(g, 0.2), 0, 0.8)
    for k in range(4):
        add_at(o, pan_st(plastic_click()[:, 0], r.uniform(-0.3, 0.3)), 0.03 + 0.09 * k + r.uniform(0, 0.03),
               0.5 * r.uniform(0.5, 1.0))
    return stereo_reverb(o, 0.5, 0.12)


def bzzt(seed=341, d=0.2):
    """electric streetlight BZZT: 100 Hz buzz with crackle, flickering amplitude"""
    r = np.random.default_rng(seed)
    t = tt(d)
    s = bl_square(np.full(len(t), 100.0), 25, 6000) * 0.5 + bl_saw(np.full(len(t), 200.0), 20, 6000) * 0.3
    cr = bp(r.standard_normal(len(t)), 2000, 9000) * (r.uniform(size=len(t)) < 0.02) * 4
    fl = (uniform_filter1d(r.uniform(size=len(t)), nsamp(0.012)) > 0.45) * 0.7 + 0.3
    s = (s + cr) * fl * adsr(len(t), 0.003, 0.02)
    s = np.tanh(1.5 * s)
    return stereo_reverb(pan_st(s, r.uniform(-0.5, 0.5)), 0.5, 0.12)


def freeze_blip():
    """ORIGINAL app-freeze error blip: two descending square blips + a stuttering glitch loop + 'hang' hum"""
    o = np.zeros((nsamp(1.2), 2))
    for k, (t0, m) in enumerate([(0.0, 76), (0.12, 69)]):
        t = tt(0.1)
        s = bl_square(np.full(len(t), mtof(m)), 9, 6000) * 0.5 + np.sin(osc_phase(np.full(len(t), mtof(m))))
        add_at(o, pan_st(lp(s, 2200) * adsr(len(t), 0.002, 0.02), 0), t0, 0.8)
    g = lp(bl_square(np.full(nsamp(0.035), mtof(69)), 9, 6000), 1800) * np.hanning(nsamp(0.035))
    for k in range(5):
        add_at(o, pan_st(g, 0.1 * (-1) ** k), 0.24 + 0.045 * k, 0.5 * (1 - 0.15 * k))
    t = tt(0.6)
    add_at(o, pan_st(np.sin(osc_phase(np.full(len(t), 110.0))) * np.exp(-t / 0.3) * np.minimum(1, t / 0.02), 0),
           0.24, 0.3)
    return stereo_reverb(o, 0.6, 0.15)


def alarm_stab():
    """'Wait!' alarm stab: dissonant brass/synth hit (D + G# + A) + low hit + short siren whoop"""
    o = np.zeros((nsamp(1.2), 2))
    for j, n_ in enumerate(['D4', 'G#4', 'A4', 'D5']):
        add_at(o, pan_st(i_brass(nm(n_), 0.18, 1.0, seed=j), -0.3 + 0.2 * j), 0.005 * j, 0.7)
    add_at(o, pan_st(thud(0.5, 120, 45, 0.12, 0.02, 0.7, 700, 2.0, mid=0.5), 0), 0, 0.9)
    t = tt(0.35)
    f = 700 + 600 * np.sin(np.pi * t / 0.35)
    add_at(o, pan_st(bl_square(f, 7, 5000) * np.exp(-t / 0.15) * 0.3, 0), 0.02, 0.6)
    return stereo_reverb(o, 0.9, 0.2)


def timelapse_whoosh():
    """six hours pass: long two-way whoosh + fast clock ticking inside it + a day/night shimmer"""
    d = 1.1
    t = tt(d)
    o = np.zeros((nsamp(d + 0.6), 2))
    s = noise_sweep(d, 300, 6000, q=1.0, curve=0.5, seed=351) * np.sin(np.pi * t / d) ** 1.2
    add_at(o, pan_st(s, np.sin(2 * np.pi * 1.3 * t) * 0.7), 0, 1.0)
    k = 0
    while k * 0.035 < d - 0.1:
        add_at(o, pan_st(click(0.003, 2500, 10000, 0.0006, seed=352 + k % 4), 0.3), k * 0.035,
               0.25 * np.sin(np.pi * k * 0.035 / d))
        k += 1
    sh = grains(d, 40, 5000, 13000, (0.004, 0.012), lambda u: np.sin(np.pi * u), seed=353)
    add_at(o, pan_st(sh, -0.3), 0, 0.3)
    return stereo_reverb(o, 1.0, 0.25)


def awkward_wind(d, seed=361):
    """awkward wind: thin lonely breeze with a faint whistle"""
    r = np.random.default_rng(seed)
    t = tt(d)
    sl = 0.6 + 0.4 * np.sin(2 * np.pi * 0.6 * t + 1)
    o = np.zeros((len(t), 2))
    for c in range(2):
        o[:, c] = bp(r.standard_normal(len(t)), 300, 1400) * sl
    wh = np.sin(osc_phase(880 * (1 + 0.04 * np.sin(2 * np.pi * 0.5 * t)))) * 0.08 * sl
    o += pan_st(wh, 0.3)
    o *= (np.minimum(1, t / 0.3) * np.minimum(1, (d - t) / 0.15))[:, None]
    return stereo_reverb(o, 1.0, 0.2, 5000)


def typing(d, seed=371):
    """comment box types: little keyboard taps"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.3), 2))
    t = 0.0
    while t < d:
        k = click(0.004, 1500, 9000, 0.0009, seed=int(r.integers(0, 50)))
        k = k + 0.4 * modes([r.uniform(900, 1400)], [1], [0.012], 0.03, seed=int(r.integers(0, 50)))[:len(k)]
        add_at(o, pan_st(k, r.uniform(-0.3, 0.3)), t, r.uniform(0.5, 1.0))
        t += r.uniform(0.06, 0.13) if r.uniform() > 0.12 else r.uniform(0.18, 0.25)
    return stereo_reverb(o, 0.4, 0.1)


def countdown_ticks(d, period=0.25, seed=381):
    """ticking countdown: tick-tock woodblock clock"""
    o = np.zeros((nsamp(d + 0.4), 2))
    k = 0
    while k * period < d:
        f = 1900 if k % 2 == 0 else 1500
        t = tt(0.06)
        s = modes([f, f * 2.4], [1, .3], [0.018, 0.008], 0.06, seed=seed + k % 2)
        s[:nsamp(0.002)] += 0.5 * click(0.002, 2500, 10000, 0.0005, seed=seed + k % 2)
        add_at(o, pan_st(s, 0.25 * (-1) ** k), k * period, 1.0)
        k += 1
    return stereo_reverb(o, 0.5, 0.12)


def cable_drag(d=0.9, seed=391):
    """heavy cable dragged across asphalt: gritty scrape + rubbery bumps"""
    r = np.random.default_rng(seed)
    t = tt(d)
    s = bp(r.standard_normal(len(t)), 300, 3000) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.5 * t) ** 2)
    s += 0.8 * grains(d, 300, 400, 4000, (0.002, 0.006), seed=seed + 1)[:len(t)]
    s *= np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.1)
    o = pan_st(s, np.linspace(-0.6, 0.4, len(t)))
    for k in range(3):
        add_at(o, pan_st(thud(0.2, 140, 80, 0.05, 0.01, 0.5, 900, 1.4, mid=0.5), 0), 0.1 + 0.27 * k, 0.5)
    return stereo_reverb(o, 0.5, 0.12)


def power_off_tiny():
    """the end: a tiny dry power-off thunk + click (then dead silence)"""
    o = np.zeros(nsamp(0.3))
    add_at(o, click(0.004, 1500, 9000, 0.0008, seed=401), 0, 0.6)
    t = tt(0.25)
    s = np.sin(osc_phase(55 + 120 * np.exp(-t / 0.02))) * np.exp(-t / 0.06)
    add_at(o, s, 0, 1.0)
    return o * adsr(len(o), 0.0005, 0.05)


# ---- M1: upbeat quirky "simulator" tune in F major (I - vi - IV - V), 126 bpm ----
SIM_CH = [['F3', 'A3', 'C4'], ['D3', 'F3', 'A3'], ['A#2', 'D3', 'F3'], ['C3', 'E3', 'G3']]
SIM_ROOT = ['F2', 'D2', 'A#1', 'C2']
SIM_FIFTH = ['C3', 'A2', 'F2', 'G2']
SIM_LEAD = [
    [(0, 'A4', .25), (.5, 'C5', .25), (1, 'F5', .5), (2, 'E5', .25), (2.5, 'C5', .25), (3, 'A4', .5)],
    [(0, 'D5', .25), (.5, 'F5', .25), (1, 'A5', .5), (2, 'G5', .25), (3, 'F5', .25), (3.5, 'D5', .25)],
    [(0, 'D5', .5), (1, 'F5', .25), (1.5, 'D5', .25), (2, 'A#4', .5), (3, 'C5', .25), (3.5, 'D5', .25)],
    [(0, 'E5', .25), (.5, 'G5', .25), (1, 'C6', .5), (2, 'A#5', .25), (2.5, 'G5', .25), (3, 'E5', .5)],
    [(0, 'A4', .25), (.5, 'C5', .25), (1, 'F5', .25), (1.5, 'G5', .25), (2, 'A5', .5), (3, 'F5', .5)],
    [(0, 'F5', .25), (.5, 'E5', .25), (1, 'D5', .5), (2, 'A4', .25), (2.5, 'D5', .25), (3, 'F5', .5)],
    [(0, 'D5', .25), (.5, 'C5', .25), (1, 'A#4', .5), (2, 'D5', .25), (2.5, 'F5', .25), (3, 'A#5', .5)],
    [(0, 'G5', .5), (1, 'E5', .25), (1.5, 'C5', .25), (2, 'E5', .25), (2.5, 'G5', .25), (3, 'C6', .5)],
]


def sim_tune(tr, t0, t1, mode_fn, bpm=126.0, bar0=0):
    """bouncy toy-simulator groove from t0 (bar grid starts there) to t1. mode_fn(t) -> 'bright' | 'full' |
    'light' | None (gated by each event's onset)"""
    B = 60.0 / bpm
    BAR = 4 * B
    nbar = int(np.ceil((t1 - t0) / BAR)) + 1
    for b in range(nbar):
        tb = t0 + b * BAR
        if tb >= t1:
            break
        bi = (b + bar0) % 8
        ch = SIM_CH[bi % 4]
        for e, (bt, note) in enumerate([(0, SIM_ROOT[bi % 4]), (1, SIM_FIFTH[bi % 4]), (2, SIM_ROOT[bi % 4]),
                                        (2.5, SIM_ROOT[bi % 4]), (3, SIM_FIFTH[bi % 4])]):
            te = tb + bt * B
            md = mode_fn(te) if te < t1 - 0.02 else None
            if md is None:
                continue
            mm = nm(note) + (12 if bt == 2.5 else 0)
            tr.add(i_ubass(mm, B * (0.4 if bt == 2.5 else 0.7)), te, 0.5 * (0.8 if bt == 2.5 else 1.0), 0.0, 0.05)
        for k in range(8):
            te = tb + k * B / 2
            md = mode_fn(te) if te < t1 - 0.02 else None
            if md is None:
                continue
            tr.add(i_shaker(1.0, k), te, 0.05 if k % 2 else 0.03, 0.4, 0.05)
            if md in ('full', 'bright'):
                if k in (0, 4) or (k == 5 and b % 2):
                    tr.add(i_kick(), te, 0.42, 0.0, 0.0)
                if k in (2, 6):
                    tr.add(i_snap(1.0, b * 2 + k), te, 0.22, 0.25 * (1 if k == 2 else -1), 0.2)
            if k % 2 == 1:                                   # pizz chord stabs on the off-beats
                for j, m in enumerate(ch):
                    tr.add(i_pizz(nm(m) + 12), te + 0.005 * j, 0.09 if md != 'light' else 0.11, -0.3, 0.15)
        for bt, note, du in SIM_LEAD[bi]:
            te = tb + bt * B
            md = mode_fn(te) if te < t1 - 0.02 else None
            if md in ('full', 'bright'):
                tr.add(i_marimba(nm(note)), te, 0.24, 0.2, 0.2)
                if md == 'bright':
                    tr.add(i_glock(nm(note) + 12), te, 0.07, -0.25, 0.3)
            elif md == 'light' and bt in (0, 1, 2):
                tr.add(i_pizz(nm(note)), te, 0.10, 0.2, 0.25)
    return B


# ---- M2: curious / eerie / mysterious (A minor) ----
def curious(tr, a, b, bpm=100.0):
    """curious tiptoe: staccato pizz motif + soft upright bass + bell sprinkles. Am | F | Dm | E"""
    B = 60 / bpm
    BAR = 4 * B
    ROOT = ['A1', 'F1', 'D2', 'E2']
    MOT = [['A3', 'C4', 'E4', 'C4'], ['A3', 'C4', 'F4', 'C4'], ['A3', 'D4', 'F4', 'D4'], ['G#3', 'B3', 'E4', 'B3']]
    k = 0
    while a + k * BAR < b - 0.02:
        tb = a + k * BAR
        bi = k % 4
        tr.add(i_ubass(nm(ROOT[bi]) + 12, B * 1.6), tb, 0.55, 0, 0.05)
        if tb + 2 * B < b - 0.02:
            tr.add(i_ubass(nm(ROOT[bi]) + 19, B * 0.8), tb + 2 * B, 0.4, 0, 0.05)
        for j in range(8):
            te = tb + j * B / 2
            if te >= b - 0.02:
                break
            tr.add(i_pizz(nm(MOT[bi][j % 4]) + (12 if j >= 4 else 0)), te, 0.12, 0.3 * (-1) ** j, 0.25)
        if k % 2 == 1 and tb + 3.5 * B < b - 0.02:
            tr.add(i_glock(nm('E6')), tb + 3.5 * B, 0.05, 0.4, 0.5)
        k += 1


def mystery(tr, a, b):
    """mysterious synth: long Am(add9) pad + slow glassy bell motif + soft sub pulse"""
    d = b - a
    pad = i_pad([nm('A2'), nm('E3'), nm('B3'), nm('C4'), nm('E4')], d + 0.6, 1.0, 1400, 0.6, 0.5)
    tr.add(np.stack([pad, pad * 0.9], 1), a, 0.35, 0, 0.5)
    mot = ['E5', 'C5', 'B4', 'A4', 'E5', 'D5', 'B4', 'G#4']
    k = 0
    while a + 0.3 + k * 0.75 < b - 0.2:
        tr.add(i_glock(nm(mot[k % 8])), a + 0.3 + k * 0.75, 0.10, 0.4 * (-1) ** k, 0.6)
        k += 1
    k = 0
    while a + k * 0.6 < b - 0.05:
        t = tt(0.5)
        s = np.sin(osc_phase(np.full(len(t), mtof(nm('A1'))))) * np.exp(-t / 0.2) * adsr(len(t), 0.02, 0.1)
        tr.add(s, a + k * 0.6, 0.35, 0, 0.0)
        k += 1


def tense(tr, a, b, bpm=132.0):
    """S12 tilt chaos: low 8th-note ostinato (A Phrygian), toms on the beat, dissonant pad"""
    B = 60 / bpm
    pat = ['A1', 'A1', 'A#1', 'A1', 'A1', 'C2', 'A#1', 'A1']
    k = 0
    while a + k * B / 2 < b - 0.02:
        te = a + k * B / 2
        tr.add(i_ubass(nm(pat[k % 8]) + 12, B * 0.4), te, 0.55, 0, 0.05)
        if k % 2 == 0:
            t = tt(0.3)
            tom = np.sin(osc_phase(90 + 60 * np.exp(-t / 0.03))) * np.exp(-t / 0.12)
            tr.add(tom, te, 0.35 if k % 8 == 0 else 0.22, 0, 0.1)
        k += 1
    pad = i_pad([nm('A2'), nm('D#3'), nm('A3'), nm('A#3')], b - a + 0.4, 1.0, 1000, 0.3, 0.3)
    tr.add(np.stack([pad, pad], 1), a, 0.25, 0, 0.4)


def eerie_hum(tr, a, b):
    """S13: quiet eerie hum: A1 drone + slow beating fifth + a high glassy whistle"""
    d = b - a + 0.5
    t = tt(d)
    s = np.sin(osc_phase(np.full(len(t), 55.0))) + 0.5 * np.sin(osc_phase(np.full(len(t), 82.6)))
    s += 0.12 * np.sin(osc_phase(np.full(len(t), 1318.5 * (1 + 0.003 * np.sin(2 * np.pi * 0.3 * t)))))
    s *= (1 + 0.25 * np.sin(2 * np.pi * 0.5 * t)) * adsr(len(t), 0.3, 0.3)
    tr.add(np.stack([s, s * 0.95], 1), a, 0.5, 0, 0.4)


# ---- M3: light and hopeful (C major, 112 bpm) ----
def hopeful(tr, a, b, claps_from, bpm=112.0):
    """C | G | Am | F: glock + marimba 8th arps, warm pad, bass, soft kick; hand claps on 2+4 from claps_from"""
    B = 60 / bpm
    BAR = 4 * B
    CH = [['C4', 'E4', 'G4', 'C5'], ['B3', 'D4', 'G4', 'B4'], ['A3', 'C4', 'E4', 'A4'], ['A3', 'C4', 'F4', 'A4']]
    RT = ['C2', 'G1', 'A1', 'F1']
    k = 0
    while a + k * BAR < b - 0.02:
        tb = a + k * BAR
        bi = k % 4
        pad = i_pad([nm(x) for x in CH[bi][:3]], BAR + 0.1, 1.0, 1800, 0.08, 0.1)
        tr.add(np.stack([pad, pad * 0.92], 1), tb, 0.22, 0, 0.35)
        for j in range(8):
            te = tb + j * B / 2
            if te >= b - 0.02:
                break
            m = nm(CH[bi][[0, 1, 2, 3, 2, 1, 2, 3][j]]) + 12
            tr.add(i_marimba(m), te, 0.13, -0.25, 0.2)
            if j % 2 == 0:
                tr.add(i_glock(m + 12), te, 0.04, 0.3, 0.3)
            if j in (0, 4):
                tr.add(i_kick(), te, 0.32, 0, 0)
                tr.add(i_ubass(nm(RT[bi]) + 12, B * 1.5), te, 0.5, 0, 0.05)
            if j in (2, 6) and te >= claps_from:
                for q in range(4):
                    tr.add(i_clap1(700 + 4 * k + q + j), te + 0.004 * q, 0.25, 0.4 * (q - 1.5) / 1.5, 0.2)
        k += 1


# ---- M4: urgent ticking countdown (D minor, 140 bpm), intensity rises per shot ----
def countdown(tr, a, b, level_fn, bpm=140.0):
    B = 60 / bpm
    BASS = ['D2', 'D2', 'D3', 'D2', 'F2', 'D2', 'E2', 'C#2']
    STAB = [['D4', 'F4', 'A4'], ['A#3', 'D4', 'F4'], ['G3', 'A#3', 'D4'], ['A3', 'C#4', 'E4']]
    k = 0
    while a + k * B / 4 < b - 0.01:
        te = a + k * B / 4
        lv = level_fn(te)
        if k % 2 == 0:                                         # woodblock clock on 8ths
            j = k // 2
            f = 1700 if j % 2 == 0 else 1300
            t = tt(0.05)
            wb = modes([f, f * 2.3], [1, .25], [0.015, 0.007], 0.05, seed=j % 2)
            tr.add(wb, te, 0.14 + 0.03 * lv, 0.3 * (-1) ** j, 0.1)
            tr.add(i_ubass(nm(BASS[j % 8]), B * 0.42), te, 0.5, 0, 0.0)
        if lv >= 1 and k % 4 == 0:
            tr.add(i_kick(), te, 0.45, 0, 0)
        if lv >= 1 and k % 8 == 4:
            tr.add(i_snare(1.0, k), te, 0.12 + 0.05 * lv, 0.1, 0.15)
        if lv >= 2:
            tr.add(i_hat(1.0, k % 4), te, 0.03 if k % 2 else 0.05, -0.3, 0.05)
        if lv >= 2 and k % 16 == 0:
            for q, m in enumerate(STAB[(k // 16) % 4]):
                st_ = i_pad([nm(m)], B * 0.5, 1.0, 3000, 0.005, 0.05)
                tr.add(np.stack([st_, st_], 1), te + 0.004 * q, 0.22, 0, 0.2)
        k += 1


# =====================================================================================================
# 5/6. NAMED CUES, SFX RENDER, PLACEMENTS
# =====================================================================================================
# word-anchored named cues (DIRECTION table): id -> (word, shot index, nth occurrence in the shot)
NAMED_WORDS = [
    ('s01_drop', 'dropping', 0, 0), ('s01_black', 'black', 0, 0), ('s02_sun', 'sun', 1, 0), ('s02_owns', 'owns', 1, 0),
    ('s03_hundred', 'hundred', 2, 0), ('s03_birds', 'birds', 2, 0), ('s03_happy', 'happy', 2, 0),
    ('s04_twenty', 'twenty', 3, 0), ('s04_red', 'red', 3, 0), ('s04_warn', 'warning', 3, 0),
    ('s05_click', 'flashlights', 4, 0), ('s06_lpm', 'low', 5, 0), ('s06_lunch', 'lunch', 5, 0),
    ('s07_dim', 'dims', 6, 0), ('s07_yell', 'yells', 6, 0), ('s07_up', 'up', 6, 0),
    ('s08_plane', 'airplane', 7, 0), ('s08_drop', 'drops', 7, 0), ('s08_helmet', 'helmets', 7, 0),
    ('s09_black', 'black', 8, 0), ('s09_boom', 'boom', 8, 0), ('s09_cord', 'cord', 8, 0),
    ('s10_twelve', 'twelve', 9, 0), ('s10_scope', 'telescope', 9, 0),
    ('s11_clock', 'clock', 10, 0), ('s11_wifi', 'wifi', 10, 0), ('s11_bars', 'four', 10, 0),
    ('s12_tilt', 'tilted', 11, 0), ('s12_splash', 'lake', 11, 0), ('s12_honk', 'cars', 11, 0),
    ('s12_steve', 'sorry', 11, 0), ('s12_horizontal', 'horizontal', 11, 0),
    ('s13_phone', 'phone', 12, 0), ('s13_your', 'your', 12, 0),
    ('s14_corner', 'corner', 13, 0), ('s14_percent', 'percent', 13, 0),
    ('s15_hero', 'hero', 14, 0), ('s15_statue', 'statue', 14, 0),
    ('s16_charger', 'charger', 15, 0), ('s16_froze', 'froze', 15, 0),
    ('s17_wait', 'wait', 16, 0), ('s17_six', 'six', 16, 0),
    ('s18_comment', 'comment', 17, 0), ('s18_live', 'live', 17, 0),
    ('s19_one', 'one', 18, 0), ('s19_cable', 'cable', 18, 0),
]
# cue ids the DIRECTION table requires (checked against cues.json at the end)
DIRECTION_IDS = ['sfx_tick0'] + [c[0] for c in NAMED_WORDS] + \
    ['s04_slam1', 's04_slam2', 's04_slam3', 's08_bonk1', 's08_bonk2', 's08_bonk3', 's11_bar1', 's11_bar2',
     's11_bar3', 's11_bar4', 's16_buzz1', 's16_buzz2', 's16_buzz3', 's19_off', 'freeze']
BAR_DT = 0.11
BUZZ_DT = 0.28
BONK_AFTER, BONK_DT = 0.45, 0.16


def named_times(T):
    fs, fe = T['fs'], T['fe']
    N, IDX = {'sfx_tick0': 0.0}, {}
    for cid, w, k, nth in NAMED_WORDS:
        i = ws(w, k, nth)
        N[cid], IDX[cid] = fs[i], i
    s1 = t_slam1(fs, fe)
    for j in range(3):
        N[f's04_slam{j + 1}'] = s1 + j * SLAM_DT
        N[f's08_bonk{j + 1}'] = N['s08_drop'] + BONK_AFTER + j * BONK_DT
        N[f's16_buzz{j + 1}'] = fs[ws('flickering', 15)] + j * BUZZ_DT
    for j in range(4):
        N[f's11_bar{j + 1}'] = N['s11_bars'] + j * BAR_DT
    N['s19_off'] = T['s19_off']
    N['freeze'] = T['freeze']
    return N, IDX


def make_sfx(T):
    st, fs, fe, N = T['starts'], T['fs'], T['fe'], T['N']
    D, PRE = {}, {}
    D['tick'] = phone_tick(1.0, 11)
    D['tick_q'] = phone_tick(0.9, 14, low=0.5)
    D['tickdrop'] = tick_drop()
    D['powerdown'] = power_down(1.0, 21)
    D['powerdown2'] = power_down(0.8, 24)
    D['sparkle'] = sparkle_chime()
    b2 = beat_cut(fs, 2, 2)
    D['birds'] = ambience(st[3] - b2, seed=251, birds_per_s=2.6, breeze=0.35, lo=4300, hi=6200)
    bc = np.zeros(nsamp(1.2))
    for k in range(3):
        add_at(bc, bird_call(9100 + k, 4400, 6400), 0.18 * k, 1.0 - 0.2 * k)
    D['birdcalls'] = stereo_reverb(pan_st(hp(bc, 3800, 4), 0.3), 1.0, 0.25, 8000)
    D['wave'] = wave_swish()
    D['dingbong'] = ding_bong()
    D['redpulse'] = red_pulse(st[4] - N['s04_red'])
    D['alertpop'] = alert_pop()
    t_run = beat_cut(fs, 3, 3)
    D['feet'] = sneaker_patter([0.11 * k for k in range(max(2, int((N['s04_slam3'] - t_run) / 0.11)))])
    for j, (sd, p) in enumerate([(61, 1.0), (64, 0.9), (67, 0.82)]):
        D[f'slam{j + 1}'] = door_slam(sd, p)
    D['flashclicks'] = flash_clicks()
    D['cricket'] = cricket(st[5] - beat_cut(fs, 4, 2), 81, 0.8)
    D['pill'] = pill_pop()
    D['slowclock'] = slow_clock(st[6] - N['s06_lpm'] - 0.3)
    D['whirlbloop'] = clock_whirl_bloop()
    D['dimhum'] = dim_hum()
    D['hey'] = granny_hey()
    D['risedng'], PRE['risedng'] = rise_ding(N['s07_up'] - (N['s07_yell'] + 0.3))
    D['cabin'] = cabin_ding()
    D['fallwhistle'] = falling_whistle(BONK_AFTER)
    for j, p in enumerate([1.0, 1.2, 0.9]):
        D[f'bonk{j + 1}'] = bonk(p, 141 + j)
    D['helmetboing'] = helmet_bonk_boing()
    D['crickets'] = cricket(N['s09_boom'] - N['s09_black'] + 0.2, 85, 1.3)
    D['boom'], PRE['boom'] = power_on_boom(0.24)
    D['clunk'] = plug_clunk()
    D['tickhorn'] = low_tick_horn()
    D['focus'] = focus_click(191)
    D['swell'] = synth_swell(N['s11_clock'] - N['s10_scope'] + 0.1)
    D['snap1'], PRE['snap1'] = focus_snap(False, 211)
    D['snapwhip'], PRE['snapwhip'] = focus_snap(True, 215)
    D['barticks'] = bar_ticks(BAR_DT)
    D['tilt'] = tilt_rumble()
    D['splash_big'] = splash(1.0, 241)
    D['splash_small'] = splash(0.5, 245)
    D['horn'] = car_horn()
    D['sadhonk'] = sad_honk()
    D['rotblip'] = rotate_blip()
    D['bezel'] = bezel_slide()
    D['snapcam'] = camera_snap()
    D['whoosh'] = whoosh()
    D['plips'] = plips()
    D['cheer'] = cheer_pop()
    D['fanfare'] = fanfare()
    D['rattle'] = cable_rattle()
    for j in range(3):
        D[f'bzzt{j + 1}'] = bzzt(341 + j, 0.2 + 0.03 * j)
    D['freezeblip'] = freeze_blip()
    D['stab'] = alarm_stab()
    D['timelapse'] = timelapse_whoosh()
    D['wind'] = awkward_wind(st[17] - T['PAYT']['sfx_s17_wind'])
    D['typing'] = typing(1.3)
    D['ticks'] = countdown_ticks(st[18] - N['s18_live'] - 0.02)
    D['alarm'], _ = alarm_bed(N['s19_off'] - N['s19_one'])
    D['drag'] = cable_drag()
    D['offtiny'] = power_off_tiny()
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
    out['_pre'] = PRE
    return out


# sounds that carry a gag on their own (flagged in the level check)
HERO = {'sfx_tick0', 'sfx_s01_black', 'sfx_s04_twenty', 'sfx_s04_slam3', 'sfx_s07_yell', 'sfx_s07_up',
        'sfx_s08_helmet', 'sfx_s09_boom', 'sfx_s09_cord', 'sfx_s12_tilt', 'sfx_s12_splash', 'sfx_s12_honk',
        'sfx_s13_your', 'sfx_s15_statue', 'sfx_s16_froze', 'sfx_s17_wait', 'sfx_s19_one'}


def placements(T, S):
    """-> list of (cue id, sound key, anchor t, level dB, mode). mode 'pk': peak re voice peak; 'rms': rms re
    voice speech rms. Sounds with pre-roll carry their anchor offset in S['_pre']."""
    fs, fe, st, N = T['fs'], T['fe'], T['starts'], T['N']
    P = [('sfx_tick0', 'tick', 0.0, -7, 'pk'),
         ('sfx_s01_drop', 'tickdrop', N['s01_drop'], -7, 'pk'),
         ('sfx_s01_black', 'powerdown', N['s01_black'], -3, 'pk'),
         ('sfx_s02_owns', 'tick_q', N['s02_owns'], -15, 'pk'),
         ('sfx_s03_hundred', 'sparkle', N['s03_hundred'], -5, 'pk'),
         ('sfx_s03_birdsong', 'birds', beat_cut(fs, 2, 2), -24, 'rms'),
         ('sfx_s03_birds', 'birdcalls', N['s03_birds'], -9, 'pk'),
         ('sfx_s03_happy', 'wave', N['s03_happy'], -11, 'pk'),
         ('sfx_s04_twenty', 'dingbong', N['s04_twenty'], -4, 'pk'),
         ('sfx_s04_red', 'redpulse', N['s04_red'], -12, 'pk'),
         ('sfx_s04_warn', 'alertpop', N['s04_warn'], -7, 'pk'),
         ('sfx_s04_feet', 'feet', beat_cut(fs, 3, 3), -14, 'pk'),
         ('sfx_s04_slam1', 'slam1', N['s04_slam1'], -5, 'pk'),
         ('sfx_s04_slam2', 'slam2', N['s04_slam2'], -4, 'pk'),
         ('sfx_s04_slam3', 'slam3', N['s04_slam3'], -2, 'pk'),
         ('sfx_s05_click', 'flashclicks', N['s05_click'], -6, 'pk'),
         ('sfx_s05_cricket', 'cricket', beat_cut(fs, 4, 2) + 0.25, -31, 'rms'),
         ('sfx_s06_lpm', 'pill', N['s06_lpm'], -11, 'pk'),
         ('sfx_s06_clock', 'slowclock', N['s06_lpm'] + 0.15, -11, 'pk'),
         ('sfx_s06_lunch', 'whirlbloop', N['s06_lunch'], -6, 'pk'),
         ('sfx_s07_dim', 'dimhum', N['s07_dim'], -6, 'pk'),
         ('sfx_s07_yell', 'hey', N['s07_yell'] + HEY_DELAY, -4, 'pk'),
         ('sfx_s07_up', 'risedng', N['s07_up'], -3, 'pk'),
         ('sfx_s08_plane', 'cabin', N['s08_plane'], -7, 'pk'),
         ('sfx_s08_drop', 'fallwhistle', N['s08_drop'], -11, 'pk')]
    P += [(f'sfx_s08_bonk{j + 1}', f'bonk{j + 1}', N[f's08_bonk{j + 1}'], -6 - j, 'pk') for j in range(3)]
    P += [('sfx_s08_helmet', 'helmetboing', N['s08_helmet'], -4, 'pk'),
          ('sfx_s09_black', 'powerdown2', N['s09_black'], -5, 'pk'),
          ('sfx_s09_crickets', 'crickets', N['s09_black'] + 0.15, -27, 'rms'),
          ('sfx_s09_boom', 'boom', N['s09_boom'], -1, 'pk'),
          ('sfx_s09_cord', 'clunk', N['s09_cord'], -3, 'pk'),
          ('sfx_s10_twelve', 'tickhorn', N['s10_twelve'], -6, 'pk'),
          ('sfx_s10_scope', 'focus', N['s10_scope'], -7, 'pk'),
          ('sfx_s10_swell', 'swell', N['s10_scope'], -12, 'pk'),
          ('sfx_s11_clock', 'snap1', N['s11_clock'], -6, 'pk'),
          ('sfx_s11_wifi', 'snapwhip', N['s11_wifi'], -6, 'pk'),
          ('sfx_s11_bars', 'barticks', N['s11_bars'], -7, 'pk'),
          ('sfx_s12_tilt', 'tilt', N['s12_tilt'], -1, 'pk'),
          ('sfx_s12_splash', 'splash_big', N['s12_splash'], -3, 'pk'),
          ('sfx_s12_splash2', 'splash_small', N['s12_splash'] + 0.35, -9, 'pk'),
          ('sfx_s12_honk', 'horn', N['s12_honk'], -5, 'pk'),
          ('sfx_s12_sadhonk', 'sadhonk', T['PAYT']['sfx_s12_sadhonk'], -11, 'pk'),
          ('sfx_s12_horizontal', 'rotblip', N['s12_horizontal'], -9, 'pk'),
          ('sfx_s13_phone', 'bezel', N['s13_phone'], -9, 'pk'),
          ('sfx_s13_your', 'snapcam', N['s13_your'], -5, 'pk'),
          ('sfx_s14_corner', 'whoosh', N['s14_corner'], -6, 'pk'),
          ('sfx_s14_percent', 'plips', N['s14_percent'], -8, 'pk'),
          ('sfx_s15_hero', 'cheer', N['s15_hero'], -5, 'pk'),
          ('sfx_s15_statue', 'fanfare', N['s15_statue'], -1, 'pk'),
          ('sfx_s16_charger', 'rattle', N['s16_charger'], -9, 'pk')]
    P += [(f'sfx_s16_buzz{j + 1}', f'bzzt{j + 1}', N[f's16_buzz{j + 1}'], -7, 'pk') for j in range(3)]
    P += [('sfx_s16_froze', 'freezeblip', N['s16_froze'], -6, 'pk'),
          ('sfx_s17_wait', 'stab', N['s17_wait'], -3, 'pk'),
          ('sfx_s17_six', 'timelapse', N['s17_six'], -6, 'pk'),
          ('sfx_s17_wind', 'wind', T['PAYT']['sfx_s17_wind'], -25, 'rms'),
          ('sfx_s18_comment', 'typing', N['s18_comment'], -11, 'pk'),
          ('sfx_s18_live', 'ticks', N['s18_live'], -10, 'pk'),
          ('sfx_s19_one', 'alarm', N['s19_one'], -11, 'pk'),
          ('sfx_s19_cable', 'drag', N['s19_cable'], -9, 'pk'),
          ('sfx_s19_off', 'offtiny', N['s19_off'], -12, 'pk')]
    return P


def build_cues(T, P, S):
    N, IDX = T['N'], T['IDX']
    C = []
    for k in range(NSHOT):
        for b, idx, q in BEATS[k]:
            C.append({'id': 's%02d_b%d' % (k + 1, b), 't': T['fs'][idx], 'kind': 'beat', 'idx': idx})
    for cid, t in N.items():
        if cid == 'sfx_tick0':
            continue
        C.append({'id': cid, 't': t, 'kind': 'word' if cid in IDX else 'event', 'idx': IDX.get(cid)})
    for cid, key, t, g, mode in P:
        t_on = t - S['_pre'].get(key, 0.0)
        C.append({'id': cid, 't': t_on, 'kind': 'sfx', 'idx': None})
    for nm_, t in T['MUSIC_EVENTS'].items():
        C.append({'id': nm_, 't': t, 'kind': 'event', 'idx': None})
    ids = [c['id'] for c in C]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    for c in C:
        c['t'] = round(c['t'], 3)
        c['shot'] = shot_of(T, c['t'])
    C.sort(key=lambda c: (c['t'], c['id']))
    return C


def shot_of(T, t):
    st = T['starts']
    return SHOT_IDS[max(k for k in range(NSHOT) if t >= st[k] - 1e-6)]


# =====================================================================================================
# 7. MUSIC MAP (sections change exactly on cuts; silences are jokes)
# =====================================================================================================
def render_track(tr, n):
    rev_ir = room_ir(1.5, None, 5000, 0.02, True, 9)
    wet = np.zeros_like(tr.wet)
    m = tr.wet.mean(1)
    nz = np.where(np.abs(m) > 0)[0]
    if len(nz):
        a0 = nz[0]
        for c in range(2):
            w = fftconvolve(m[a0:nz[-1] + 1], rev_ir[:, c])
            wet[a0:a0 + len(w), c] += w[:len(wet) - a0]
    return (tr.dry + wet)[:n]


def build_music(T):
    END = T['END']
    n = nsamp(END)
    st, fs, N = T['starts'], T['fs'], T['N']
    stems, EV = {}, {}
    pad_n = n + nsamp(6)

    def piece(name, fn, a, b, fin=0.0, fout=0.012, gain=1.0):
        tr = Track(pad_n)
        fn(tr)
        s = render_track(tr, n) * gain
        g = window(n, a, b, fin, fout)
        stems[name] = s * g[:, None]
        EV[f'mus_{name}_in'] = a
        EV[f'mus_{name}_out'] = b
        return stems[name]

    def modes_by_shot(table):
        def f(t):
            k = max(j for j in range(NSHOT) if t >= st[j] - 1e-6)
            return table.get(k)
        return f
    # M1a: S01 from sample 0, tape-stops out on s01_black (lights out), silence through the dark gag
    tb = N['s01_black']
    tr = Track(pad_n)
    sim_tune(tr, 0.0, tb + 0.6, lambda t: 'full')
    s = render_track(tr, n)
    ts = tape_stop(s[:nsamp(tb + 0.6)], tb, 0.30, 1.3)
    stems['M1a'] = pad_to(ts, n) * window(n, 0.0, tb + 0.30, 0, 0.01)[:, None]
    EV['mus_M1a_in'], EV['mus_M1a_out'] = 0.0, tb + 0.30
    # M1b: back on the S02 cut. S02 light, S03 bright, S04 full, S05 b1 light; out on the S05 b2 cut
    c5b2 = beat_cut(fs, 4, 2)
    piece('M1b', lambda tr: sim_tune(tr, st[1], c5b2, modes_by_shot({1: 'light', 2: 'bright', 3: 'full', 4: 'light'}),
                                     bar0=2), st[1], c5b2)
    # M1c: S06 b1 normal speed; M1slow: Low Power Mode from the S06 b2 cut -> the tune plays at 0.72x speed/pitch
    c6b2 = beat_cut(fs, 5, 2)
    piece('M1c', lambda tr: sim_tune(tr, st[5], c6b2, lambda t: 'full', bar0=0), st[5], c6b2)
    d = st[6] - c6b2
    RS = 0.72
    tr = Track(pad_n)
    sim_tune(tr, 0.0, d * RS + 0.3, lambda t: 'full', bar0=4)
    s = render_track(tr, nsamp(d * RS + 1.0))
    slow = resample_poly(s, 25, 18, axis=0)                                        # 25/18 = 1/0.72
    slow = lp(slow, 3000)
    stems['M1slow'] = np.zeros((n, 2))
    add_at(stems['M1slow'], slow, c6b2)
    stems['M1slow'] *= window(n, c6b2, st[6], 0.0, 0.012)[:, None]
    EV['mus_M1slow_in'], EV['mus_M1slow_out'] = c6b2, st[6]
    # M1d: S07 + S08 full, S09 b1 light, out on s09_black; S07: muffled (dimmed) from s07_dim to s07_up
    piece('M1d', lambda tr: sim_tune(tr, st[6], N['s09_black'], modes_by_shot({6: 'full', 7: 'full', 8: 'light'}),
                                     bar0=0), st[6], N['s09_black'], 0.0, 0.06)
    x = stems['M1d']
    k = window(n, N['s07_dim'], N['s07_up'], 0.15, 0.02)[:, None]
    stems['M1d'] = x * (1 - k) + lp(x, 450, 2) * 0.6 * k
    # M1e: back on s09_boom, bright, to the S10 cut
    piece('M1e', lambda tr: sim_tune(tr, N['s09_boom'], st[9], lambda t: 'bright', bar0=0), N['s09_boom'], st[9])
    # M2: curious S10 b1-b2, mysterious synth from the S10 b3 cut through S11, tense S12 b1-b3,
    # out for "Sorry, Steve" (S12 b4), quiet mystery pad S12 b5, eerie hum S13 (near silence from s13_your)
    c10b3 = beat_cut(fs, 9, 3)
    piece('M2cur', lambda tr: curious(tr, st[9], c10b3), st[9], c10b3)
    piece('M2mys', lambda tr: mystery(tr, c10b3, st[11]), c10b3, st[11], 0.05)
    c12b4, c12b5 = beat_cut(fs, 11, 4), beat_cut(fs, 11, 5)
    piece('M2tense', lambda tr: tense(tr, st[11], c12b4), st[11], c12b4)
    piece('M2b5', lambda tr: mystery(tr, c12b5, st[12]), c12b5, st[12], 0.0, 0.012, 0.7)
    piece('M2hum', lambda tr: eerie_hum(tr, st[12], st[13]), st[12], st[13], 0.0, 0.02)
    g = np.ones(n)
    i0 = nsamp(N['s13_your'] - 0.07)
    g[i0:] = 10 ** (-16 / 20)
    stems['M2hum'] *= uniform_filter1d(g, nsamp(0.02))[:, None]
    EV['mus_s13_near_silence'] = N['s13_your'] - 0.07
    # M3: hopeful S14-S15 (claps from the S15 cut), dipped under the fanfare
    piece('M3', lambda tr: hopeful(tr, st[13], st[15], st[14]), st[13], st[15])
    g = np.ones(n)
    a0, a1 = nsamp(N['s15_statue']), nsamp(min(st[15], N['s15_statue'] + 1.6))
    g[a0:a1] = 10 ** (-9 / 20)
    stems['M3'] *= uniform_filter1d(g, nsamp(0.08))[:, None]
    # M4: urgent ticking countdown S16-S19, intensity per shot, riser in S19, HARD CUT on s19_off
    off = N['s19_off']
    piece('M4', lambda tr: countdown(tr, st[15], off, modes_by_shot({15: 0, 16: 1, 17: 2, 18: 3})), st[15], off,
          0.0, 0.003)
    d = off - st[18]
    t = tt(d)
    ris = i_pad([nm('D3'), nm('A3'), nm('D4')], d, 1.0, 1200, 0.3, 0.003)
    ris = ris * (0.3 + 0.7 * (t / d) ** 1.5)
    ris = ris * (1 + 0.04 * np.sin(2 * np.pi * (3 + 6 * t / d) * t))
    r_st = np.zeros((n, 2))
    add_at(r_st, pan_st(ris, 0), st[18], 0.5)
    stems['M4rise'] = r_st * window(n, st[18], off, 0.0, 0.003)[:, None]
    EV['mus_cut_to_silence'] = off
    out = np.zeros((n, 2))
    for k_, v in stems.items():
        out += v
    return out, stems, EV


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
    """dip 1-4 kHz (~-20 dB) and the whole bus by ~3 dB wherever the voice is talking"""
    k = smooth_gate(act, 0.008, 0.10)
    band = sosfiltfilt(bq('band', [900, 4500], 2), x_st, axis=0)
    out = x_st - (depth * k)[:, None] * band
    out *= (1 - overall * k)[:, None]
    return out


def mix_all(T, S, MUS, P):
    END = T['END']
    n = nsamp(END)
    off = T['s19_off']
    end_g = np.ones(n)                     # hard cut to dead silence on s19_off (3 ms declick)
    i_off = nsamp(off)
    end_g[i_off - nsamp(0.003):i_off] = np.linspace(1, 0, nsamp(0.003))
    end_g[i_off:] = 0
    vo = pad_to(T['voice'], n).copy()
    vo = hp(vo, 70, 2)
    vo = vo + 0.15 * bp(vo, 2500, 5500)     # gentle presence lift for the squeaky voice on phone speakers
    vo, gr_v = compress(vo, -20, 2.5, 0.003, 0.1)
    vo *= end_g
    act = voice_activity(vo)
    v_peak = np.max(np.abs(vo))
    v_rms = np.sqrt(np.mean(vo[act > 0.5] ** 2))
    # ---- SFX bus (the tiny power-off thunk is the only thing allowed after s19_off) ----
    sfx = np.zeros((n + nsamp(6), 2))
    post = np.zeros((n + nsamp(6), 2))
    rows = []
    for cid, key, t, gdb, mode in P:
        s = S[key]
        t_on = t - S['_pre'].get(key, 0.0)
        if mode == 'pk':
            g = v_peak * 10 ** (gdb / 20) / (np.max(np.abs(s)) + 1e-12)
        else:
            nzs = s[np.abs(s).max(1) > 1e-4 * np.abs(s).max()]
            g = v_rms * 10 ** (gdb / 20) / (np.sqrt(np.mean(nzs ** 2)) + 1e-12)
        add_at(post if key == 'offtiny' else sfx, s, t_on, g)
        rows.append((cid, key, t_on, t, gdb, mode, g))
    sfx = carve(sfx[:n], act) * end_g[:, None] + post[:n]
    # ---- music bus: static voice pocket + 1-4 kHz carve + sidechain duck (6 dB) ----
    mus = MUS[:n].copy()
    mus = mus - 0.3 * bp(mus, 1200, 4000, 2)
    mus = carve(mus, act, depth=0.6, overall=0.0)
    duck_ctl = smooth_gate(act, 0.015, 0.29)
    duck = 10 ** (-6 * duck_ctl / 20)
    mus_d = mus * duck[:, None]
    # reference: wherever music plays under speech it sits MUS_REL dB under the voice (speech RMS)
    mrms = np.sqrt(np.maximum(0, uniform_filter1d((mus_d ** 2).mean(1), nsamp(0.5))))
    sp = (act > 0.5) & (mrms > 1e-4 * mrms.max())
    sp[nsamp(T['N']['s13_your'] - 0.07):nsamp(T['starts'][13])] = False       # the intended near-silence
    m_rms = np.sqrt(np.mean((mus_d[sp] ** 2).mean(1)))
    MUS_REL = -17.0
    mg = v_rms * 10 ** (MUS_REL / 20) / m_rms
    mus_d *= mg * end_g[:, None]
    voice_st = np.stack([vo, vo], 1)
    mix = voice_st + mus_d + sfx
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
    return dict(out=out, vo=voice_st * gain * gl, mus=mus_d * gain * gl, sfx=sfx * gain * gl, act=act, rows=rows,
                v_peak=v_peak, v_rms=v_rms, gain=gain, lim_g=g2, mg=mg, gr_v=gr_v, gate=end_g)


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
    words = [{'w': WORDS[i][0], 's': round(fs[i], 3), 'e': round(fe[i], 3), 'shot': SHOT_IDS[SHOT_OF[i]],
              'beat': BEAT_OF[i], 'i': i} for i in range(NWORD)]
    json.dump(words, open(ROOT + '/words.json', 'w'), indent=0)
    shots = [{'id': s['id'], 'start': round(s['start'], 6), 'end': round(s['end'], 6), 'line': s['line']}
             for s in T['shots']]
    json.dump({'fps': FPS, 'end': round(END, 6), 'shots': shots}, open(ROOT + '/cuts.json', 'w'), indent=1,
              ensure_ascii=False)
    json.dump([{'id': c['id'], 't': c['t'], 'shot': c['shot']} for c in C], open(ROOT + '/cues.json', 'w'), indent=1)
    with open(ROOT + '/SHOTLIST.md', 'w') as f:
        f.write('# SHOTLIST (audio timeline, generated by audio/build/build.py)\n\n')
        f.write(f'END = {END:.4f} s ({round(END * FPS)} frames @ {FPS} fps). Cuts are on the 1/30 s grid; beat, word '
                f'and SFX cues are exact times (snap them yourself). s19_off = {T["s19_off"]:.3f} (end of "going" + '
                f'0.03 s: dead silence from here), freeze = {T["freeze"]:.3f} (s19_off + 0.40 s; hold the frozen frame '
                f'to END). Beat cuts inside a shot sit ~0.07 s before the beat\'s first word. `sfx_*` = where a sound '
                f'STARTS (pre-rolls included); `mus_*` = music section in/out.\n\n')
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
            bs = [fs[i] for _, i, _ in bl] + [s['end']]
            f.write('Beats: ' + ' · '.join(f'b{b} {bs[j]:.3f} ({bs[j + 1] - bs[j]:.2f} s)'
                                          for j, (b, i, q) in enumerate(bl)) + '\n\n')
            f.write('| cue | time | in-shot | frame | lands on |\n|---|---|---|---|---|\n')
            for c in C:
                if c['shot'] != s['id']:
                    continue
                f.write(f'| {c["id"]} | {c["t"]:.3f} | +{c["t"] - s["start"]:.3f} | {int(c["t"] * FPS)} | '
                        f'{lands_on(T, c)} |\n')
            f.write('\n')


def lands_on(T, c):
    if c.get('idx') is not None:
        i = c['idx']
        if c['kind'] == 'beat':
            return 'beat: "' + ' '.join(w[0] for w in WORDS[i:i + 5]) + ' ..."'
        return f'word "{WORDS[i][0]}"'
    t = c['t']
    fs, fe = T['fs'], T['fe']
    for tol in (0.0, 0.02):
        for i in range(NWORD):
            if fs[i] - tol <= t < fe[i] + tol:
                return f'{c["kind"]}, on "{WORDS[i][0]}"'
    prev = [i for i in range(NWORD) if fe[i] < t]
    return f'{c["kind"]}, gap after "{WORDS[prev[-1]][0]}"' if prev else c['kind']


def run_checks(T, C, MX, P, S):
    END = T['END']
    out = MX['out']
    log('\n================ CHECKS ================')
    meter = pyln.Meter(SR)
    log(f'final_mix: integrated {meter.integrated_loudness(out):.2f} LUFS, true peak {tp_db(out):.2f} dBTP (4x), '
        f'samples {len(out)} = END {END} s -> {nsamp(END)} ({"OK" if len(out) == nsamp(END) else "MISMATCH"}), '
        f'channels {out.shape[1]}, last sample {out[-1]}')
    gl = 20 * np.log10(MX['lim_g'] + 1e-12)
    log(f'limiter: max GR {gl.min():.2f} dB, {np.mean(gl < -1) * 100:.2f}% samples >1 dB GR, '
        f'{np.mean(gl < -3) * 100:.2f}% >3 dB; voice comp max GR {np.min(MX["gr_v"]):.1f} dB; music gain '
        f'{20 * np.log10(MX["mg"]):.1f} dB')
    vrms = np.sqrt(np.mean(MX['vo'].mean(1)[MX['act'] > 0.5] ** 2))
    log(f'voice speech RMS {20 * np.log10(vrms):.1f} dBFS')
    # music under speech (after duck) re voice
    act = MX['act'] > 0.5
    mm = MX['mus'].mean(1)
    on = act & (np.sqrt(np.maximum(0, uniform_filter1d(mm ** 2, nsamp(0.5)))) > 1e-5)
    log(f'music under speech: {20 * np.log10(np.sqrt(np.mean(mm[on] ** 2)) / vrms):.1f} dB re voice speech RMS')
    log(f'word count: {NWORD} spoken words in words.json (script tokens {sum(len(t) for t in TOK)}), in order: '
        f'{all(T["fs"][i] < T["fs"][i + 1] for i in range(NWORD - 1))}')
    log('\nshot   start    end     dur   beats (id start dur)')
    short = []
    for k, s in enumerate(T['shots']):
        bl = BEATS[k]
        bs = [T['fs'][i] for _, i, _ in bl] + [s['end']]
        items = []
        for j, (b, i, q) in enumerate(bl):
            d = bs[j + 1] - bs[j]
            items.append(f'b{b} {bs[j]:.2f} {d:.2f}{"!" if d < 0.6 else ""}')
            if d < 0.6:
                short.append((s['id'], b, round(d, 3)))
        log(f'{s["id"]}  {s["start"]:7.3f} {s["end"]:7.3f} {s["end"] - s["start"]:5.2f}  ' + ' | '.join(items))
    log('beats shorter than 0.6 s: ' + (str(short) if short else 'none'))
    w = nsamp(0.5)
    nwin = int(np.ceil(len(out) / w))
    rms = [20 * np.log10(np.sqrt(np.mean(out[i * w:(i + 1) * w] ** 2)) + 1e-9) for i in range(nwin)]
    log('\nRMS dBFS per 0.5 s window (row = 10 s):')
    for r0 in range(0, nwin, 20):
        log(f'{r0 * 0.5:6.1f}s ' + ' '.join(f'{v:4.0f}' for v in rms[r0:r0 + 20]))
    fs, fe = T['fs'], T['fe']
    holes = []
    for i in range(nwin):
        a, b = i * 0.5, (i + 1) * 0.5
        talking = any(fs[j] < b and fe[j] > a for j in range(NWORD))
        if talking and rms[i] < -35:
            holes.append((a, round(rms[i], 1)))
    log(f'0.5 s windows with speech but RMS < -35 dBFS (holes inside speech): {holes}')
    log(f'0.5 s windows below -40 dBFS (intended silences): '
        f'{[(round(i * 0.5, 1), round(v, 1)) for i, v in enumerate(rms) if v < -40]}')
    log('\npayoff -> next cut:')
    for nm_, k, fn, gmin, bi, nxt in PAYOFFS:
        t = fn(fs, fe)
        cut = T['starts'][k + 1] if nxt is None else nxt(fs)
        gap = cut - t
        log(f'  {nm_:18s} at {t:8.3f}  next cut {cut:8.3f}  gap {gap:.3f} s (min {gmin}) '
            f'{"OK" if gap >= gmin - 1e-6 else "SHORT"}')
    vo = MX['vo'].mean(1)
    vpk = np.max(np.abs(vo))
    log('\nSFX in the master: peak re narration peak (dB), voice overlap %, and in the first 300 ms: sfx 1-4k energy '
        're voice 1-4k (dB, should be < -6 while talking)')
    vb = bp(vo, 1000, 4000)
    for cid, key, t_on, t, gdb, mode, g in sorted(MX['rows'], key=lambda r: r[2]):
        s = S[key]
        i0 = max(0, nsamp(t_on))
        i1 = min(len(vo), i0 + len(s))
        alone = np.zeros((len(out), 2))
        add_at(alone, s, t_on, g * MX['gain'])
        alone = carve(alone[i0:i1], MX['act'][i0:i1])
        if key != 'offtiny':
            alone = alone * MX['gate'][i0:i1, None]
        pk = 20 * np.log10(np.max(np.abs(alone)) / vpk + 1e-12)
        ov = MX['act'][i0:i1].mean()
        j0 = max(i0, nsamp(t))
        j1 = min(i1, j0 + nsamp(0.3))
        a_ = bp(alone[j0 - i0:j1 - i0].mean(1), 1000, 4000)
        ev = np.mean(vb[j0:j1] ** 2)
        ratio = 10 * np.log10((np.mean(a_ ** 2) + 1e-14) / (ev + 1e-14)) if ev > 1e-9 else float('nan')
        log(f'  {cid:20s} {t:7.2f}  {gdb:+4.0f}{mode:>3s}  pk {pk:+6.1f}  ov {ov * 100:3.0f}%  band {ratio:+6.1f}'
            f'{"  HERO" if cid in HERO else ""}')
    ids = {c['id'] for c in C}
    miss = [c for c in DIRECTION_IDS if c not in ids]
    log(f'\nDIRECTION cue ids: {len(DIRECTION_IDS)} required, missing from cues.json: {miss or "none"}')
    beat_ids = ['s%02d_b%d' % (k + 1, b) for k in range(NSHOT) for b, _, _ in BEATS[k]]
    log(f'beat cues: {len(beat_ids)}, missing: {[b for b in beat_ids if b not in ids] or "none"}')
    after = out[nsamp(T['s19_off']) + nsamp(0.3):]
    log(f'after s19_off + 0.3 s: max |sample| {np.max(np.abs(after)):.2e} (dead silence)')
    return rms


def alignment_energy_check(T):
    """per-word energy on the FINAL narration: no word on silence, no loud gaps"""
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
    # every beat must start on a clear onset
    weak = []
    for k in range(NSHOT):
        for b, i, q in BEATS[k]:
            a = int(fs[i] * 200)
            pre = db[max(0, a - 6):a].mean()
            on = db[a:a + 10].max()
            if on - pre < 10:
                weak.append((SHOT_IDS[k], b, WORDS[i][0], round(float(pre), 1), round(float(on), 1)))
    log(f'\nper-word energy check on the final narration: {len(bad)} issues {bad}')
    log(f'beat starts without a clear onset (< 10 dB rise in 50 ms): {weak or "none"}')
    return bad


def spectrograms(T, MX, C):
    from PIL import Image, ImageDraw
    from scipy.signal import stft
    st = T['starts']
    wins = [('open_0-4s', 0.0, 4.0), ('S04', st[3], st[4]), ('S07-S08', st[6], st[8]),
            ('S12', st[11], st[12]), ('S15-S16', st[14], st[16]), ('last_4s', T['END'] - 4.0, T['END'])]
    paths = []
    for tag, a, b in wins:
        rows = []
        for lab, sig in [('mix', MX['out'].mean(1)), ('voice', MX['vo'].mean(1)),
                         ('music+sfx', (MX['mus'] + MX['sfx']).mean(1))]:
            seg = sig[max(0, nsamp(a)):nsamp(b)]
            f, t, Z = stft(seg, SR, nperseg=2048, noverlap=2048 - 240)
            Zdb = 20 * np.log10(np.abs(Z) + 1e-7)
            fr = np.geomspace(40, 16000, 220)
            idx = np.searchsorted(f, fr)
            im = Zdb[np.clip(idx, 0, len(f) - 1)][::-1]
            im = np.clip((im + 110) / 90, 0, 1)
            rgb = np.stack([im ** 0.7, im ** 1.6, (1 - im) * 0.4 * im + im ** 3], -1)
            img = (rgb * 255).astype(np.uint8)
            for fm in (1000, 4000):
                y = 219 - int(np.searchsorted(fr, fm))
                img[y, ::4] = [0, 255, 255]
            rows.append((lab, img))
        W = rows[0][1].shape[1]
        H = sum(r[1].shape[0] + 14 for r in rows) + 16
        canvas = Image.new('RGB', (W + 70, H), (20, 20, 20))
        d = ImageDraw.Draw(canvas)
        d.text((4, 2), f'{tag}  {a:.2f}-{b:.2f} s   (cyan dots: 1 kHz / 4 kHz; white: cuts; yellow: cues)',
               fill=(255, 255, 255))
        y = 16
        for lab, img in rows:
            canvas.paste(Image.fromarray(img), (70, y))
            d.text((2, y + 100), lab, fill=(255, 255, 255))
            for k in range(NSHOT):
                if a <= st[k] <= b:
                    x = 70 + int((st[k] - a) / (b - a) * W)
                    d.line([(x, y), (x, y + img.shape[0])], fill=(255, 255, 255))
            for c in C:
                if a <= c['t'] <= b and c['id'].startswith('s') and not c['id'].startswith('sfx'):
                    x = 70 + int((c['t'] - a) / (b - a) * W)
                    d.line([(x, y), (x, y + 6)], fill=(255, 220, 0))
            y += img.shape[0] + 14
        p = f'{TMP}/spec_{tag}.png'
        canvas.save(p)
        paths.append(p)
    return paths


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
    fs, fe = T['fs'], T['fe']
    T['N'], T['IDX'] = named_times(T)
    T['PAYT'] = {nm_: fn(fs, fe) for nm_, k, fn, gmin, bi, nxt in PAYOFFS}
    S = make_sfx(T)
    log('sfx built: ' + ', '.join(k for k in S if not k.startswith('_')))
    MUS, stems, EV = build_music(T)
    T['MUSIC_EVENTS'] = EV
    P = placements(T, S)
    C = build_cues(T, P, S)
    MX = mix_all(T, S, MUS, P)
    write_outputs(T, C, MX)
    run_checks(T, C, MX, P, S)
    alignment_energy_check(T)
    band_snr(T, MX)
    paths = spectrograms(T, MX, C)
    log('spectrograms: ' + ', '.join(paths))
    log('\ncues:')
    for c in C:
        log(f'  {c["id"]:22s} {c["t"]:8.3f}  {c["shot"]}  {lands_on(T, c)}')


def main():
    realign = '--realign' in sys.argv
    T = stage_timeline(realign)
    log('\nGAPS (boundary, kind, natural final s, target final s, action), non-trivial boundaries:')
    for g in T['glog']:
        if g[1] != 'in' or g[4] not in ('cut',):
            log(f'  {NW[g[0]]:>12s} | {NW[g[0] + 1]:<12s} {g[1]:5s} {g[2]:.3f} -> {g[3]:.3f} {g[4]}')
    log('payoff hold extras (final s): ' + ', '.join(f'{NW[k]}: +{v:.3f}' for k, v in T['extra'].items()))
    log(f'END {T["END"]:.4f}  freeze {T["freeze"]:.3f}')
    for k in range(NSHOT):
        s = T['shots'][k]
        log(f'{s["id"]} {s["start"]:7.3f}-{s["end"]:7.3f} ({s["end"] - s["start"]:.2f}) ' +
            ' '.join(f'{WORDS[i][0]}@{T["fs"][i]:.2f}' for i in range(SHOT_FIRST[k], SHOT_LAST[k] + 1)))
    if '--timeline' in sys.argv:
        return
    run_rest(T)


if __name__ == '__main__':
    main()
