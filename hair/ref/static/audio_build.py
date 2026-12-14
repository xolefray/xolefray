#!/usr/bin/env python3
""""Why do I keep getting shocked when I touch metal?" (static-shock) -- complete audio build.

narration_raw.mp3 -> segment-wise pocketsphinx alignment (one segment per shot = paragraph of audio/narration.txt),
pause tightening on the original-speed take, 1.3x speed-up WITHOUT pitch change (ffmpeg atempo), synthesised SFX
(NO music: film 8 / film 6 palette + new electric sounds), carving/ducking mix, master, and the timing contract for
the picture (words.json / cuts.json / cues.json / SHOTLIST.md).  Adapted from ref/film8/audio_build.py.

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
TMP = ROOT + '/work'
SFXD = TMP + '/sfx'
for d in (TMP, SFXD):
    os.makedirs(d, exist_ok=True)
SPEED = float(os.environ.get('SS_SPEED', '1.3'))
FPS = 30
rng = np.random.default_rng(2026)


def log(*a):
    print(*a, flush=True)


# =====================================================================================================
# 0. SCRIPT (audio/narration.txt: 9 paragraphs = 9 shots), tokens, shots
# =====================================================================================================
def read_script():
    txt = open(ROOT + '/narration.txt', encoding='utf-8').read().strip()
    paras = [re.sub(r'\s+', ' ', p.strip()) for p in re.split(r'\n\s*\n', txt) if p.strip()]
    assert len(paras) == 9, len(paras)
    return paras


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace('’', "'").replace('-', '')).strip("'")


def tokenize(p):
    """-> list of (display_word, norm_word, trailing_punct). A free-standing em-dash joins the previous tail."""
    p = p.replace('—', ' — ').replace('...', '... ')
    out = []
    for raw in p.split():
        raw = raw.replace('’', "'")
        n = norm(raw)
        if not n:
            if out:
                d_, n_, t_ = out[-1]
                out[-1] = (d_, n_, t_ + raw)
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
NSHOT = NPARA
SHOT_OF = list(PARA_OF)
SHOT_FIRST = list(PARA_FIRST)
SHOT_LAST = list(PARA_LAST)
SHOT_IDS = ['S%02d' % (k + 1) for k in range(NSHOT)]
SHOT_LINE = list(PARAS)
# =====================================================================================================
# 1. DECODE + FORCED ALIGNMENT (pocketsphinx, segment by segment)
# =====================================================================================================
EXTRA_DICT = {
    'semigenius': 'S EH M IY JH IY N Y AH S', 'swat': 'S W AA T', 'fucking': 'F AH K IH NG', 'fuck': 'F AH K',
    'doorknob': 'D AO R N AA B', "city's": 'S IH T IY Z', 'overcharging': 'OW V ER CH AA R JH IH NG',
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
        # a quiet run (>= 60 ms below -45 dB) inside the first half of the word = the aligner gave a breath /
        # pause to this word (e.g. "screen, [breath] and"): start after the run
        f = int(round(res[i][0] * 200))
        lim = int((res[i][0] + 0.5 * (res[i][1] - res[i][0])) * 200)
        run, last = 0, None
        for j in range(f, lim):
            run = run + 1 if db5[j] < -45 else 0
            if run >= 12:
                last = j
        if last is not None and NW[i][0] in 'aeiou':       # vowel-initial words only (never a soft f/s/p onset)
            j = last
            while j < int(res[i][1] * 200) - 4 and db5[j] < -45:
                j += 1
            res[i][0] = j / 200
        nxt = res[i + 1][0] if i + 1 < NWORD else len(db5) / 200
        j = int(res[i][1] * 200)
        if j < len(db5) and db5[j] > -40:
            while j < int(nxt * 200) - 2 and db5[j] > -45:
                j += 1
            res[i][1] = j / 200
    # loud gaps (> 40 ms with energy > -35 dB) = a word boundary the segment pass got wrong: (a) if the global pass
    # puts the next word's onset inside the gap, take it ("free | electricity", "planet | explodes"); (b) a loud gap
    # still left belongs to the previous word ("Wait, fuck" -- the fricative + vowel the aligner gave to the pause)
    fixes = []
    for i in range(NWORD - 1):
        e, s2 = res[i][1], res[i + 1][0]
        if s2 - e > 0.04 and db[int(e * 100) + 1:int(s2 * 100)].max(initial=-200) > -35:
            gs = g[i + 1][0]
            if res[i][0] + 0.12 < gs < s2 - 0.08:
                res[i + 1][0] = gs
                res[i][1] = min(res[i][1], gs)
                fixes.append((NW[i + 1], 'onset<-global', round(gs, 2)))
            e, s2 = res[i][1], res[i + 1][0]
            if s2 - e > 0.04 and db[int(e * 100) + 1:int(s2 * 100)].max(initial=-200) > -35:
                j = int(s2 * 100) - 1
                while j > int(e * 100) and db[j] < -45:
                    j -= 1
                res[i][1] = (j + 1) / 100
                fixes.append((NW[i], 'end->', res[i][1]))
    log(f'loud-gap fixes: {fixes}')
    out = {'bnd': bnd, 'method': method, 'hyps': hyps, 'fixes': fixes,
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



# =====================================================================================================
# 8. MIX + MASTER (voice + SFX only, no music)
# =====================================================================================================
def mix_all(T, S, P):
    END = T['END']
    n = nsamp(END)
    vo = pad_to(T['voice'], n).copy()
    vo[nsamp(T['freeze']):] = 0
    vo = hp(vo, 70, 2)
    vo = vo + 0.15 * bp(vo, 2500, 5500)          # presence lift for phone speakers
    vo, gr_v = compress(vo, -20, 2.5, 0.003, 0.1)
    act = voice_activity(vo)
    v_peak = np.max(np.abs(vo))
    v_rms = np.sqrt(np.mean(vo[act > 0.5] ** 2))
    sfx = np.zeros((n + nsamp(6), 2))
    rows = []
    for cid, key, t, gdb, mode in P:
        s = S[key]
        t_on = t
        if mode == 'pk':
            g = v_peak * 10 ** (gdb / 20) / (np.max(np.abs(s)) + 1e-12)
        else:
            nzs = s[np.abs(s).max(1) > 1e-3 * np.abs(s).max()]
            g = v_rms * 10 ** (gdb / 20) / (np.sqrt(np.mean(nzs ** 2)) + 1e-12)
        add_at(sfx, s, t_on, g)
        rows.append((cid, key, t_on, t, gdb, mode, g))
    sfx = sfx[:n]
    # speech stays clear: 1-4 kHz carved (~-20 dB) and the whole SFX bus ~-3.5 dB wherever the voice talks
    sfx = carve(sfx, act, depth=0.9, overall=0.33)
    tail = np.ones(n)
    i0 = nsamp(END - 0.35)
    tail[i0:] = np.linspace(1, 0, n - i0) ** 2
    sfx *= tail[:, None]
    voice_st = np.stack([vo, vo], 1)
    mix = voice_st + sfx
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
    return dict(out=out, vo=voice_st * gain * gl, sfx=sfx * gain * gl, act=act, rows=rows,
                v_peak=v_peak, v_rms=v_rms, gain=gain, lim_g=g2, gr_v=gr_v, gate=tail)


# =====================================================================================================
# OUTPUTS + CHECKS
# =====================================================================================================
def write_outputs(T, C, MX):
    END = T['END']
    n = nsamp(END)
    out = MX['out']
    assert len(out) == n
    sf.write(ROOT + '/final_mix.wav', out.astype(np.float32), SR, subtype='PCM_24')
    sf.write(ROOT + '/narration_fast.wav', MX['vo'][:, 0].astype(np.float32), SR, subtype='PCM_24')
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
        f.write(f'END = {END:.4f} s ({round(END * FPS)} frames @ {FPS} fps). Narration = one ElevenLabs take, pauses '
                f'tightened, sped up {SPEED}x with ffmpeg atempo (pitch unchanged). NO music: voice + SFX only. '
                f'Shot cuts are on the 1/30 s grid, 0.06-0.09 s before the shot\'s first word; beat, word and SFX cues '
                f'are exact times (snap them yourself). freeze = {T["freeze"]:.3f} (last word ends '
                f'{T["fe"][-1]:.3f}; hold that frame to END).\n\n')
        f.write('Cue naming: `sNN_bK` = beat K starts (= its first word onset; a new camera setup); `w_<word>` = '
                'onset of a word a picture event must hit; `fx_sNN_<name>` = where a sound effect starts (sync the '
                'picture event to it); `freeze` = hold frame.\n\n')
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
            f.write('| beat | start | dur | words in beat |\n|---|---|---|---|\n')
            for j, (b, i, q) in enumerate(bl):
                i_end = bl[j + 1][1] if j + 1 < len(bl) else SHOT_LAST[k] + 1
                wl = ' '.join(f'{WORDS[x][0]}@{fs[x]:.2f}' for x in range(i, i_end))
                f.write(f'| b{b} | {bs[j]:.3f} | {bs[j + 1] - bs[j]:.2f} | {wl} |\n')
            f.write('\n| cue | time | in-shot | frame | lands on |\n|---|---|---|---|---|\n')
            for c in C:
                if c['shot'] != s['id']:
                    continue
                f.write(f'| {c["id"]} | {c["t"]:.3f} | +{c["t"] - s["start"]:.3f} | {int(c["t"] * FPS)} | '
                        f'{lands_on(T, c)} |\n')
            f.write('\n')
        f.write('## Sound list (cue -> sound -> source)\n\n| cue | t | sound | len | level | source |\n'
                '|---|---|---|---|---|---|\n')
        for cid, key, t, gdb, mode in T['P']:
            f.write(f'| {cid} | {t:.3f} | {key} | {len(T["S"][key]) / SR:.2f} s | {gdb:+d} dB {mode} | '
                    f'{SOURCE.get(key, "?")} |\n')


def lands_on(T, c):
    if c.get('idx') is not None:
        i = c['idx']
        if c['kind'] == 'beat':
            return 'beat: "' + ' '.join(w[0] for w in WORDS[i:i + 5]) + ' ..."'
        return f'word "{WORDS[i][0]}" (#{i})'
    t = c['t']
    fs, fe = T['fs'], T['fe']
    hit = [i for i in range(NWORD) if fs[i] - 0.03 <= t <= fe[i] + 0.01]
    if hit:
        i = hit[-1]
        return f'{c["kind"]}, on "{WORDS[i][0]}" (#{i}, {t - fs[i]:+.2f} s from its onset)'
    prev = [i for i in range(NWORD) if fe[i] < t]
    return f'{c["kind"]}, gap after "{WORDS[prev[-1]][0]}" (#{prev[-1]})' if prev else c['kind']


def run_checks(T, C, MX, P, S):
    END = T['END']
    out = MX['out']
    log('\n================ CHECKS ================')
    meter = pyln.Meter(SR)
    T['lufs'] = meter.integrated_loudness(out)
    T['tp'] = tp_db(out)
    log(f'final_mix: integrated {T["lufs"]:.2f} LUFS, true peak {T["tp"]:.2f} dBTP (4x), '
        f'samples {len(out)} = END {END} s -> {nsamp(END)} ({"OK" if len(out) == nsamp(END) else "MISMATCH"})')
    gl = 20 * np.log10(MX['lim_g'] + 1e-12)
    log(f'limiter: max GR {gl.min():.2f} dB, {np.mean(gl < -1) * 100:.2f}% samples >1 dB GR, '
        f'{np.mean(gl < -3) * 100:.2f}% >3 dB; voice comp max GR {np.min(MX["gr_v"]):.1f} dB')
    log('\nshot   start    end     dur   beats (id start dur)')
    short = []
    for k, s in enumerate(T['shots']):
        bl = BEATS[k]
        bs = [T['fs'][i] for _, i, _ in bl] + [s['end']]
        items = []
        for j, (b, i, q) in enumerate(bl):
            d = bs[j + 1] - bs[j]
            items.append(f'b{b} {bs[j]:.2f} {d:.2f}{"!" if d < 0.5 else ""}')
            if d < 0.5:
                short.append((s['id'], b, round(d, 3)))
        lead = T['fs'][SHOT_FIRST[k]] - s['start']
        log(f'{s["id"]}  {s["start"]:7.3f} {s["end"]:7.3f} {s["end"] - s["start"]:5.2f} lead {lead:.3f}  ' +
            ' | '.join(items))
    log('beats shorter than 0.5 s: ' + (str(short) if short else 'none'))
    T['short'] = short
    log('\npayoff holds:')
    for nm_, fn, ci, need in HOLDS:
        t = fn(T['fs'], T['fe'])
        gap = cut_before(T['fs'][ci]) - t
        log(f'  {nm_:14s} at {t:8.3f}  next setup ("{WORDS[ci][0]}") cut {cut_before(T["fs"][ci]):8.3f}  gap {gap:.3f} '
            f'{"OK" if gap >= need - 1e-6 else "SHORT"}')
    log(f'  final: last word ends {T["fe"][-1]:.3f}, freeze {T["freeze"]:.3f}, END {END:.3f} '
        f'(tail {END - T["fe"][-1]:.3f})')
    w = nsamp(0.5)
    nwin = int(np.ceil(len(out) / w))
    rms = [20 * np.log10(np.sqrt(np.mean(out[i * w:(i + 1) * w] ** 2)) + 1e-9) for i in range(nwin)]
    log('\nRMS dBFS per 0.5 s window (row = 10 s):')
    for r0 in range(0, nwin, 20):
        log(f'{r0 * 0.5:6.1f}s ' + ' '.join(f'{v:4.0f}' for v in rms[r0:r0 + 20]))
    vo = MX['vo'].mean(1)
    vpk = np.max(np.abs(vo))
    log('\nSFX in the master: peak re narration peak (dB), voice overlap %, first 300 ms sfx 1-4k energy re voice '
        '1-4k (dB, should be < -6 while talking)')
    vb = bp(vo, 1000, 4000)
    T['sfxrows'] = []
    for cid, key, t_on, t, gdb, mode, g in sorted(MX['rows'], key=lambda r: r[2]):
        s = S[key]
        i0 = max(0, nsamp(t_on))
        i1 = min(len(vo), i0 + len(s))
        alone = np.zeros((len(out), 2))
        add_at(alone, s, t_on, g * MX['gain'])
        alone = carve(alone[i0:i1], MX['act'][i0:i1], 0.9, 0.33) * MX['gate'][i0:i1, None]
        pk = 20 * np.log10(np.max(np.abs(alone)) / vpk + 1e-12)
        ov = MX['act'][i0:i1].mean()
        j0 = max(i0, nsamp(t))
        j1 = min(i1, j0 + nsamp(0.3))
        a_ = bp(alone[j0 - i0:j1 - i0].mean(1), 1000, 4000)
        ev = np.mean(vb[j0:j1] ** 2) if j1 > j0 else 0
        ratio = 10 * np.log10((np.mean(a_ ** 2) + 1e-14) / (ev + 1e-14)) if ev > 1e-9 else float('nan')
        T['sfxrows'].append((cid, ratio))
        log(f'  {cid:20s} {t:7.2f}  {gdb:+4.0f}{mode:>3s}  pk {pk:+6.1f}  ov {ov * 100:3.0f}%  band {ratio:+6.1f}')
    return rms


def alignment_energy_check(T):
    """per-word energy on the FINAL narration: no word on silence, no loud gaps; beat onsets"""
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
    log('\nbeat-onset table (final narration, 5 ms env): beat | word | t | dB 40 ms before | max dB first 50 ms | rise')
    weak = []
    for k in range(NSHOT):
        for b, idx, q in BEATS[k]:
            a = int(fs[idx] * 200)
            pre = db[max(0, a - 8):a].mean() if a > 0 else -100
            post = db[a:a + 10].max()
            fl = '' if post - pre >= 10 else '  WEAK'
            if fl:
                weak.append((SHOT_IDS[k], b, WORDS[idx][0], round(float(pre), 1), round(float(post), 1)))
            log(f'   s{k + 1:02d}_b{b} | {WORDS[idx][0]:10s} | {fs[idx]:7.3f} | {pre:6.1f} | {post:6.1f} | '
                f'{post - pre:5.1f}{fl}')
    log(f'\nper-word energy check on the final narration: {len(bad)} issues {bad}')
    log(f'beat-onset check (rise >= 10 dB from the 40 ms before): {len(weak)} weak {weak}')
    T['bad'], T['weak'] = bad, weak
    return bad, weak


def band_snr(T, MX):
    vb = bp(MX['vo'].mean(1), 1000, 4000)
    bb = bp(MX['sfx'].mean(1), 1000, 4000)
    act = MX['act'] > 0.5
    st = T['starts']
    log('\nvoice-band (1-4 kHz) speech-to-SFX ratio per shot during speech (dB), worst 100 ms window:')
    T['snr'] = []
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
        T['snr'].append((SHOT_IDS[k], 10 * np.log10(ev / eb), worst, wt_))
        log(f'  {SHOT_IDS[k]}: {10 * np.log10(ev / eb):5.1f} dB   worst {worst:5.1f} dB at {wt_:.2f}')


def run_rest(T):
    prepare(T)
    S = make_sfx(T)
    T['S'] = S
    log('sfx built: ' + ', '.join(k for k in S if not k.startswith('_')))
    P = placements(T, S)
    T['P'] = P
    C = build_cues(T, P, S)
    MX = mix_all(T, S, P)
    write_outputs(T, C, MX)
    run_checks(T, C, MX, P, S)
    alignment_energy_check(T)
    band_snr(T, MX)
    log(f'\ncues ({len(C)}):')
    for c in C:
        log(f'  {c["id"]:20s} {c["t"]:8.3f}  {c["shot"]}  {lands_on(T, c)}')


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
          ('fx_s03_bush', 'bush3', fs[I['bush']] + 0.16, -3, 'pk')]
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
          ('fx_s05_boom', 'boom5', fs[I['boom5']] + 0.07, -4, 'pk'),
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


def main():
    realign = '--realign' in sys.argv
    T = stage_timeline(realign)
    log('\nGAPS (boundary, kind, natural final s, target final s, action), non-trivial boundaries:')
    for g in T['glog']:
        if g[1] != 'in' or g[4] not in ('cut',):
            log(f'  {NW[g[0]]:>12s} | {NW[g[0] + 1]:<12s} {g[1]:5s} {g[2]:.3f} -> {g[3]:.3f} {g[4]}')
    log('hold extras (final s): ' + ', '.join(f'{NW[k]}: +{v:.3f}' for k, v in T['extra'].items()))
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
