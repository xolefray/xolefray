#!/usr/bin/env python3
""""Everyone Can See Your Social Battery" -- complete audio build.

narration_raw.mp3 -> paragraph-wise pocketsphinx alignment, pause tightening on the original-speed take,
1.3x speed+pitch ("squeaky" narrator), synthesised SFX + music + ambience, ducking/carving mix, master, and the
timing contract for the picture (words.json / cuts.json / cues.json / SHOTLIST.md).

    python3 /home/user/xolefray/social-battery/audio/build/build.py            # full rebuild
    python3 /home/user/xolefray/social-battery/audio/build/build.py --realign  # also redo the alignment
    python3 /home/user/xolefray/social-battery/audio/build/build.py --timeline # alignment + timeline only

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
rng = np.random.default_rng(2027)


def log(*a):
    print(*a, flush=True)


# =====================================================================================================
# 0. SCRIPT (BIBLE section 4, verbatim), tokens, shots
# =====================================================================================================
def read_script():
    txt = open(BRIEFS + '/BIBLE.md', encoding='utf-8').read()
    s = txt.split('```text')[1].split('```')[0].strip()
    paras = [p.strip() for p in s.split('\n\n')]
    assert len(paras) == 17, len(paras)
    return paras


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace('’', "'").replace('-', '')).strip("'")


def tokenize(p):
    """-> list of (display_word, norm_word, trailing_punct). Hyphenated words stay one token (army-crawled)."""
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
# 15 shots: S01 = paragraphs 1+2, S12 = paragraphs 13+14, every other shot one paragraph
SHOT_PARAS = [[0, 1]] + [[p] for p in range(2, 12)] + [[12, 13]] + [[14], [15], [16]]
NSHOT = len(SHOT_PARAS)
assert NSHOT == 15 and sum(len(s) for s in SHOT_PARAS) == NPARA
SHOT_OF_PARA = {p: k for k, ps in enumerate(SHOT_PARAS) for p in ps}
SHOT_OF = [SHOT_OF_PARA[PARA_OF[i]] for i in range(NWORD)]
SHOT_FIRST = [PARA_FIRST[ps[0]] for ps in SHOT_PARAS]
SHOT_LAST = [PARA_LAST[ps[-1]] for ps in SHOT_PARAS]
SHOT_IDS = ['S%02d' % (k + 1) for k in range(NSHOT)]
SHOT_LINE = [' '.join(PARAS[p] for p in ps) for ps in SHOT_PARAS]

# =====================================================================================================
# 1. DECODE + FORCED ALIGNMENT (pocketsphinx, paragraph by paragraph)
# =====================================================================================================
EXTRA_DICT = {
    'armycrawled': 'AA R M IY K R AO L D',
    "maya's": 'M AY AH Z',
    'midsentence': 'M IH D S EH N T AH N S',
    # in cmudict, pinned so a dictionary change cannot break the build
    'milo': 'M AY L OW', 'maya': 'M AY AH', 'kevin': 'K EH V IH N', 'hangout': 'HH AE NG AW T',
    'stealth': 'S T EH L TH', 'skidded': 'S K IH D IH D', 'texted': 'T EH K S T IH D',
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


# punchline pauses (final-timeline seconds) BEFORE these words
PUNCH = {find_seq(['it', "wasn't", 'even']): 0.25,
         find_seq(['zero', 'percent', 'he']): 0.26,
         find_seq(['honestly', 'same']): 0.25,
         find_seq(['best', 'hangout']): 0.25}
I_ZERO12 = find_seq(['zero', 'percent', 'he'])
HOLE = 0.15          # total silence before the S12 chime
HOLE_GUARD = 0.012   # the hole ends 12 ms before the aligned onset of "Zero" (the Z fricative starts early)


def boundary_class(i):
    """gap between word i and i+1 -> (kind, final target seconds)"""
    if (i + 1) in PUNCH:
        return 'punch', PUNCH[i + 1]
    if SHOT_OF[i + 1] != SHOT_OF[i] or PARA_OF[i + 1] != PARA_OF[i]:
        return 'para', 0.20
    tail = WORDS[i][2]
    if '...' in tail:
        return 'ellip', 0.18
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


# payoff sounds at the end of shots: shot index -> (cue id, fn(fs, fe) -> payoff start time)
def t_thump(fs, fe):
    tip = fs[ws('stiffly', 13)]
    return float(np.clip(fe[ws('sideways', 13)], tip + 0.45, tip + 0.55))


PAYOFF = {
    0: ('sfx_s01_furniture', lambda fs, fe: fe[ws('furniture', 0)] + 0.04),
    7: ('s08_yank', lambda fs, fe: fs[ws('ripped', 7)]),
    9: ('s10_one', lambda fs, fe: fs[ws('one', 9)]),
    11: ('s12_tonk', lambda fs, fe: fs[ws('plastic', 11)]),
    13: ('s14_thump', t_thump),
}


def stage_timeline(realign=False):
    decode()
    AL = align_all(force=realign)
    flags = verify_alignment(AL)
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    # the take starts 30 ms in; the first word must sit at 0.03 s AFTER the 1.3x speed-up -> pad a little
    # digital silence in front and shift every time by the pad
    PAD = 0.05
    x48 = np.concatenate([np.zeros(nsamp(PAD)), x48])
    W = [{'w': w['w'], 's': w['s'] + PAD, 'e': w['e'] + PAD} for w in AL['words']]
    db = env_db(x48)
    lead_cut = W[0]['s'] - 0.03 * SPEED
    assert lead_cut >= 0
    extra = {}
    changed = True
    for it in range(12):
        edits, glog = plan_gaps(W, db, extra)
        fs = [map_time(W[i]['s'], edits, lead_cut) for i in range(NWORD)]
        fe = [map_time(W[i]['e'], edits, lead_cut) for i in range(NWORD)]
        starts = [0.0] + [snap(fs[SHOT_FIRST[k]] - 0.07) for k in range(1, NSHOT)]
        changed = False
        for k, (nm, fn) in PAYOFF.items():
            have = starts[k + 1] - fn(fs, fe)
            if have < 0.6 + 1e-6:
                extra[SHOT_LAST[k]] = extra.get(SHOT_LAST[k], 0.0) + (0.6 - have) + 0.012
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
                freeze=freeze, shots=shots, voice=ys, flags=flags, lead_cut=lead_cut)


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
# 6. SOUND DESIGN (layered: transient + body + tail). Each returns mono or (n,2) float, any scale.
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


def power_chime(seed=1):
    """ORIGINAL power-down jingle: soft mallet + glassy air partials + warm pad, five notes falling
    E5 - C5 - G4 - D4 -> C4 (down M3, P4, P4, M2), then a tape-stop pitch drop.  Body < 1 kHz, air > 4 kHz,
    almost nothing in the 1-4 kHz speech band."""
    D = 2.2
    o = np.zeros((nsamp(D), 2))
    seq = [(0.00, 76, 0.95, 0.30), (0.15, 72, 0.85, -0.15), (0.30, 67, 0.85, 0.15), (0.47, 62, 0.85, -0.1),
           (0.68, 60, 1.0, 0.0)]
    for k, (t0, m, v, pn) in enumerate(seq):
        f = mtof(m)
        last = k == len(seq) - 1
        d = 1.5 if last else 0.9
        t = tt(d)
        trem = 1 + 0.12 * np.sin(2 * np.pi * 5.2 * t + k)            # vibraphone-ish motor shimmer
        tau = 0.9 if last else 0.45
        mal = (np.sin(osc_phase(np.full(len(t), f))) * np.exp(-t / tau) +
               0.22 * np.sin(osc_phase(np.full(len(t), 2 * f))) * np.exp(-t / (tau * 0.4)) +
               0.05 * np.sin(osc_phase(np.full(len(t), 4.0 * f))) * np.exp(-t / 0.08))
        mal = lp(mal * trem, 1100) * adsr(len(t), 0.004, 0.08)
        # soft felt "tok" of the mallet (low-mid, below the voice band)
        tok = lp(np.random.default_rng(seed + k).standard_normal(nsamp(0.02)), 700) * np.exp(-tt(0.02) / 0.004)
        # glass air partial high above the voice band
        hm = 8 if f * 8 > 4100 else 16
        air = np.sin(osc_phase(np.full(len(t), f * hm))) * np.exp(-t / (0.35 if last else 0.18)) * 0.16
        air = hp(air, 4000)
        s = mal + 0.08 * pad_to(tok, len(mal)) + air
        add_at(o, pan_st(s, pn * 0.6), t0, v)
    # warm pad: C2 sine + C3/G3/E4 soft saws, swelling under the notes
    t = tt(1.9)
    pad = 0.5 * np.sin(osc_phase(np.full(len(t), mtof(36))))
    for m, a in [(48, 0.5), (55, 0.4), (64, 0.25), (62, 0.18)]:
        for dt in (-0.003, 0.003):
            pad += a * bl_saw(np.full(len(t), mtof(m) * (1 + dt)), 12, 3000) * 0.5
    pad = lp(pad, 750, 4) * (np.minimum(1, t / 0.45) ** 1.5) * np.exp(-np.maximum(0, t - 0.9) / 0.7)
    o[:len(t)] += np.stack([pad, pad * 0.92], 1) * 0.30
    o = stereo_reverb(o, 1.6, 0.30, 4500, 0.02, seed=seed)
    o = tape_stop(o, 0.98, 0.52, 1.4)
    return o


def lowbatt_blip(soft=False):
    """two falling mallet tones (C6 -> G5) with a tiny downward bend: 'battery low'"""
    o = np.zeros(nsamp(0.6))
    for k, (t0, m) in enumerate([(0.0, 84), (0.11, 79)]):
        d = 0.35
        t = tt(d)
        f = mtof(m) * (1 - 0.03 * np.clip((t - 0.04) / 0.1, 0, 1))
        s = np.sin(osc_phase(f)) * np.exp(-t / 0.09) + 0.2 * np.sin(2 * osc_phase(f)) * np.exp(-t / 0.04)
        add_at(o, s * adsr(len(t), 0.002, 0.05), t0, 1.0 if k == 0 else 0.85)
    o = lp(o, 2600 if soft else 5000)
    return stereo_reverb(o, 0.6, 0.18)


def drain(u=0.0, double=False):
    """power-drain bweep: zap transient + falling square body + low sub; u = urgency 0..1"""
    d = 0.42
    t = tt(d)
    f_hi = 820 * (1 + 0.25 * u)
    f = 230 + (f_hi - 230) * np.exp(-t / (0.07 - 0.02 * u))
    body = bl_square(f, 5, 2400) * 0.35 + np.sin(osc_phase(f)) * 0.8
    body = lp(body, 1300, 4) * adsr(len(t), 0.003, 0.08) * np.exp(-t / 0.16)
    zap = bp(np.random.default_rng(31).standard_normal(len(t)), 4800, 11000) * np.exp(-t / 0.012) * 0.5
    sub = np.sin(osc_phase(90 * np.exp(-t / 0.15) + 45)) * np.exp(-t / 0.1) * (0.5 + 0.4 * u)
    s = body + zap + sub
    if u > 0.5:
        s = np.tanh((1 + 2 * u) * s) / np.tanh(1 + 2 * u)
    o = np.zeros(nsamp(0.9))
    add_at(o, s, 0)
    if double:
        add_at(o, s, 0.13, 0.8)
    return stereo_reverb(o, 0.5, 0.15)


def phone_buzz():
    """vibrate motor BZZT-BZZT on a hand-held phone (two pulses), then a two-note notification ding"""
    o = np.zeros((nsamp(1.4), 2))
    for t0 in (0.0, 0.2):
        d = 0.15
        t = tt(d)
        f = 155 * (1 + 0.02 * np.sin(2 * np.pi * 31 * t))
        sq = bl_square(f, 15, 4000)
        rattle = bp(np.random.default_rng(41).standard_normal(len(t)), 150, 1100) * (0.5 + 0.5 * np.sign(np.sin(osc_phase(f))))
        s = (0.8 * sq + 0.35 * rattle) * adsr(len(t), 0.006, 0.02)
        s = lp(s, 1100, 4) + 0.3 * lp(sq, 400)
        add_at(o, pan_st(s, 0.1), t0)
    for k, (t0, m) in enumerate([(0.44, 79), (0.53, 86)]):       # G5 -> D6 ding
        b = bell(mtof(m), 0.9, 0.3, ratios=(1, 2.0, 3.0, 4.2), amps=(1, .3, .12, .05), seed=42 + k)
        add_at(o, pan_st(b, 0.15), t0, 0.9 if k else 0.7)
    return stereo_reverb(o, 0.6, 0.15)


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


def crowd_bed(d, nv=16, seed=300, rate=6.0):
    """hallway chatter: many formant voices panned around + a babble-shaped noise floor + hall reverb"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d), 2))
    for v in range(nv):
        child = r.uniform() < 0.7
        f0 = r.uniform(190, 300) if child else r.uniform(110, 160)
        s = babble_voice(d, f0, seed + v, rate * r.uniform(0.8, 1.2), child)
        s = lp(s, 4500)
        add_at(o, pan_st(s, r.uniform(-0.85, 0.85)), 0, r.uniform(0.4, 1.0))
    # laughs: a few "ha-ha-ha" bursts
    for k in range(int(d / 2.5)):
        tl = r.uniform(0, d - 0.8)
        f0 = r.uniform(230, 330)
        lg = np.zeros(nsamp(0.7))
        for j in range(r.integers(3, 6)):
            tb = tt(0.09)
            s = naive_saw(np.full(len(tb), f0 * (1 - 0.04 * j))) + 0.4 * r.standard_normal(len(tb))
            s = bp(s, 700, 1400) + 0.5 * bp(s, 1600, 2600)
            add_at(lg, s * np.sin(np.pi * tb / 0.09), j * 0.13)
        add_at(o, pan_st(lg, r.uniform(-0.8, 0.8)), tl, 0.5)
    fl = r.standard_normal(nsamp(d))
    am = uniform_filter1d(np.abs(r.standard_normal(nsamp(d))), nsamp(0.08))
    fl = bp(fl, 250, 2500) * am * 0.8
    o += pan_st(fl, 0.0) * 0.25
    o = hp(o, 120)
    return stereo_reverb(o, 1.3, 0.45, 4000, 0.02, seed=7)[:nsamp(d)]


def price_sting():
    """label gun ka-CHUNK + bright cha-ching"""
    o = np.zeros((nsamp(1.2), 2))
    add_at(o, pan_st(click(0.006, 1500, 9000, 0.0012, seed=51), 0), 0.0, 1.0)
    k = thud(0.2, 260, 140, 0.04, 0.008, 0.4, 2000, 1.2, mid=0.6)
    add_at(o, pan_st(k, 0), 0.045, 0.9)
    add_at(o, pan_st(click(0.005, 1200, 7000, 0.001, seed=52), 0), 0.05, 0.7)
    for f, a, pn in [(2637, 0.45, -0.2), (3951, 0.35, 0.2), (5274, 0.7, 0.0), (6272, 0.5, 0.1)]:
        add_at(o, pan_st(bell(f, 0.8, 0.25, ratios=(1, 2.0, 3.0), amps=(1, .25, .1), seed=int(f)), pn), 0.13, a)
    return stereo_reverb(o, 0.7, 0.2)


def stealth_hit():
    """reverse-whoosh punch into a spy upright-bass pluck (D2 with a slide up into it). anchor at 0.30 s"""
    A = 0.30
    o = np.zeros((nsamp(A + 1.6), 2))
    t = tt(A)
    w = noise_sweep(A, 500, 3500, q=1.2, curve=0.7, seed=61) * (t / A) ** 2.2
    w += 0.4 * lp(np.random.default_rng(62).standard_normal(len(t)), 300) * (t / A) ** 3
    add_at(o, pan_st(w, np.linspace(-0.5, 0.2, len(t))), 0)
    # pluck: KS bass with a pitch slide (resample the string)
    d = 1.4
    pl = pluck_ks(mtof(38), d, damp=0.997, bright=0.75, seed=63)
    tb = tt(d)
    pl += 0.8 * np.sin(osc_phase(mtof(38) * (1 - 0.06 * np.exp(-tb / 0.03)))) * np.exp(-tb / 0.5)
    pl = lp(pl, 1800) * adsr(len(pl), 0.002, 0.2)
    hit = thud(0.4, 140, 60, 0.1, 0.02, 0.5, 700, 2.0, mid=0.5)
    add_at(o, pan_st(pl, 0), A, 1.0)
    add_at(o, pan_st(hit, 0), A, 0.7)
    add_at(o, pan_st(click(0.004, 1000, 6000, 0.001, seed=64), 0), A, 0.4)
    return stereo_reverb(o, 0.9, 0.22), A


def locker_slam():
    d = 0.9
    fr = [180, 410, 655, 980, 1430, 2050]
    m = modes(fr, [1, .8, .6, .4, .25, .15], [0.25, 0.18, 0.12, 0.09, 0.06, 0.04], d, 0.01, seed=71)
    o = 0.5 * m + thud(d, 120, 55, 0.12, 0.015, 0.7, 600, 2.0, mid=0.6)
    o[:nsamp(0.006)] += 0.6 * click(0.006, 1500, 9000, 0.0015, seed=72)
    o *= 1 + 0.2 * np.sin(2 * np.pi * 9 * tt(d)) * np.exp(-tt(d) / 0.2)      # door rattle
    return stereo_reverb(pan_st(peaknorm(o), 0.2), 1.0, 0.25, 5000)


def tile_squeak(seed):
    """one army-crawl stroke: cloth swish on tile + rubber squeak"""
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(0.5))
    d = 0.28
    t = tt(d)
    sw = bp(r.standard_normal(len(t)), 400, 3000) * np.sin(np.pi * t / d) ** 1.5 * 0.5
    add_at(o, sw, 0)
    d2 = r.uniform(0.09, 0.14)
    t2 = tt(d2)
    f0 = r.uniform(950, 1250)
    f = f0 * (1 + 0.35 * np.sin(np.pi * t2 / d2)) * (1 + 0.06 * np.sin(2 * np.pi * 55 * t2))
    sq = np.sin(osc_phase(f)) + 0.35 * np.sin(2 * osc_phase(f)) + 0.15 * np.sin(3 * osc_phase(f))
    sq *= np.sin(np.pi * t2 / d2) ** 0.8 * (1 + 0.3 * r.standard_normal(len(t2)) * 0.2)
    add_at(o, sq, 0.08, 0.6)
    return reverb(o, 0.6, 0.18)


def teacher_wah(d, seed=81):
    """muffled 'wah-wah' adult babble: muted-trombone source with a talking 'wah' filter"""
    r = np.random.default_rng(seed)
    n = nsamp(d)
    env = np.zeros(n)
    f = np.zeros(n)
    tracks = np.zeros((n // 240 + 1, 3))
    t = 0.05
    while t < d:
        sd = r.uniform(0.12, 0.3)
        i0, i1 = nsamp(t), min(n, nsamp(t + sd))
        if i1 <= i0:
            break
        u = np.linspace(0, 1, i1 - i0)
        env[i0:i1] = np.sin(np.pi * u) ** 0.5 * r.uniform(0.6, 1.0)
        f[i0:i1] = r.uniform(150, 210) * (1 + 0.12 * np.sin(np.pi * u) - 0.1 * u)
        b0, b1 = i0 // 240, i1 // 240 + 1
        for b in range(b0, min(b1, len(tracks))):
            a = (b - b0) / max(1, b1 - b0)
            op = np.sin(np.pi * min(1, a * 1.4)) ** 0.7          # 'w' closed -> 'ah' open -> closed
            tracks[b] = [300 + 450 * op, 700 + 500 * op, 2300]
        t += sd + (r.uniform(0.02, 0.08) if r.uniform() < 0.8 else r.uniform(0.2, 0.35))
    f[f == 0] = 170
    tracks[tracks[:, 0] == 0] = [300, 700, 2300]
    src = naive_saw(uniform_filter1d(f, nsamp(0.02)))
    v = formant_track(src, tracks, 240, bws=(0.25, 0.2, 0.1), gains=(1.0, 0.7, 0.1))
    v = lp(v * uniform_filter1d(env, nsamp(0.012)), 1500, 4)
    return stereo_reverb(pan_st(v, 0.25), 0.9, 0.25, 3000)


def cardboard(dur, seed, density=900, thump=True):
    """cardboard: boxy low-mid knock + crinkly grains"""
    o = np.zeros(nsamp(dur + 0.3))
    if thump:
        k = modes([170, 330, 610], [1, .6, .3], [0.05, 0.035, 0.02], 0.3, seed=seed)
        add_at(o, k + 0.6 * thud(0.3, 150, 90, 0.05, 0.01, 0.6, 900, 1.5, mid=0.6), 0)
    g = grains(dur, density, 400, 5000, (0.002, 0.01), lambda u: np.exp(-2.5 * u) * (0.6 + 0.4 * np.sin(17 * u) ** 2),
               seed, body=0.5)
    add_at(o, g, 0.005, 0.8)
    return reverb(o, 0.5, 0.15)


def tiptoe(times, notes, seed=91):
    """pizzicato/xylophone tiptoe steps + soft cardboard scuffs"""
    end = times[-1] + 0.6
    o = np.zeros((nsamp(end), 2))
    r = np.random.default_rng(seed)
    for k, (t0, m) in enumerate(zip(times, notes)):
        x = modes([mtof(m), mtof(m) * 3.93, mtof(m) * 9.2], [1, 0.3, 0.06], [0.12, 0.03, 0.01], 0.3, seed=seed + k)
        x[:nsamp(0.002)] += 0.15 * click(0.002, 800, 6000, 0.0005, seed=seed + k)
        sc = bp(r.standard_normal(nsamp(0.06)), 500, 3500) * np.exp(-tt(0.06) / 0.015) * 0.25
        add_at(o, pan_st(x + pad_to(sc, len(x)), 0.3 if k % 2 else -0.3), t0, r.uniform(0.75, 1.0))
    return stereo_reverb(o, 0.6, 0.18)


def happy_hop():
    o = np.zeros((nsamp(1.0), 2))
    d = 0.35
    t = tt(d)
    f = 300 * (1 + 0.8 * (1 - np.exp(-t / 0.08))) * (1 + 0.05 * np.sin(2 * np.pi * 16 * t) * np.exp(-t / 0.15))
    s = (np.sin(osc_phase(f)) + 0.3 * np.sin(2 * osc_phase(f))) * np.exp(-t / 0.15) * adsr(len(t), 0.004, 0.05)
    add_at(o, pan_st(s, 0), 0, 0.8)
    add_at(o, pan_st(cardboard(0.12, 95, 500), 0), 0.30, 0.5)
    r = np.random.default_rng(96)
    for k in range(7):
        b = bell(r.uniform(5000, 9000), 0.3, 0.07, ratios=(1, 2.4), amps=(1, .3), seed=96 + k)
        add_at(o, pan_st(b, r.uniform(-0.7, 0.7)), 0.05 + 0.05 * k, 0.3)
    return stereo_reverb(o, 0.8, 0.22)


def record_scratch():
    src_d = 2.0
    ts = tt(src_d)
    src = np.zeros(len(ts))
    for m_ in (50, 57, 62, 65, 69):
        src += bl_saw(np.full(len(ts), mtof(m_)), 20, 6000)
    src += 0.6 * np.random.default_rng(101).standard_normal(len(ts))
    src = lp(src, 5000)
    d = 0.36
    t = tt(d)
    rate = 2.8 * np.sin(2 * np.pi * t / 0.18) + 0.5
    pos = np.clip(0.8 * SR + np.cumsum(rate), 0, len(src) - 2)
    i0 = pos.astype(int)
    fr = pos - i0
    o = src[i0] * (1 - fr) + src[i0 + 1] * fr
    o *= np.abs(rate) / 3 + 0.1
    o = bp(o, 300, 6000) * adsr(len(t), 0.002, 0.04)
    o += 0.15 * grains(d, 60, 2000, 8000, seed=102)[:len(t)]
    return stereo_reverb(pan_st(peaknorm(o), 0.0), 0.5, 0.12)


def box_yank():
    """loud cardboard YANK: air whoosh up + dense tearing crackle + boxy pop + flap rattle"""
    o = np.zeros((nsamp(1.2), 2))
    d = 0.45
    t = tt(d)
    wh = noise_sweep(d, 300, 5000, q=1.0, curve=0.6, seed=111) * np.minimum(1, t / 0.02) * np.exp(-t / 0.18)
    add_at(o, pan_st(wh, np.linspace(0.0, -0.5, len(t))), 0.0, 1.0)
    tear = grains(0.28, 2600, 500, 7000, (0.001, 0.005), lambda u: (1 - u) ** 0.7, 112, body=0.8)
    add_at(o, pan_st(tear, 0.1), 0.0, 1.1)
    pop = modes([160, 300, 560], [1, .6, .35], [0.07, 0.04, 0.025], 0.4, seed=113) + \
        thud(0.4, 180, 70, 0.08, 0.012, 0.8, 1200, 2.0, mid=0.8)
    add_at(o, pan_st(pop, 0), 0.0, 1.0)
    fl = cardboard(0.3, 114, 700, thump=False)
    add_at(o, pan_st(fl, -0.4), 0.15, 0.5)
    o = np.tanh(1.5 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 0.9, 0.2)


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


def party_horn():
    """blown paper party horn: buzzy reed toot with an unrolling pitch rise"""
    d = 0.6
    t = tt(d)
    f = 330 * (1 + 0.12 * np.clip(t / 0.15, 0, 1)) * (1 + 0.01 * np.sin(2 * np.pi * 23 * t))
    s = naive_saw(f) + 0.6 * bl_square(f, 12, 6000)
    s = bp(s, 400, 3500) + 0.25 * np.random.default_rng(141).standard_normal(len(t)) * 0.3
    s *= np.minimum(1, t / 0.02) * np.where(t < d - 0.1, 1, np.clip((d - t) / 0.1, 0, 1))
    s = np.tanh(2 * s)
    # paper unroll rustle
    s += 0.3 * bp(np.random.default_rng(142).standard_normal(len(t)), 2000, 7000) * np.exp(-t / 0.15)
    return stereo_reverb(pan_st(s, -0.2), 0.8, 0.2)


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


def doors_bang():
    """glass double doors burst: push-bar clack + big body slam + glass/metal rattle + outdoor slap echo"""
    o = np.zeros((nsamp(1.6), 2))
    add_at(o, pan_st(click(0.01, 1200, 9000, 0.002, seed=171), 0), 0, 1.0)
    body = thud(0.8, 130, 48, 0.22, 0.02, 1.0, 900, 2.5, mid=0.8)
    add_at(o, pan_st(body, 0), 0.008, 1.2)
    met = modes([340, 760, 1240, 1980, 2870], [1, .7, .5, .3, .2], [0.25, 0.15, 0.1, 0.07, 0.05], 0.9, 0.01, seed=172)
    add_at(o, pan_st(met, -0.3), 0.01, 0.35)
    gl = modes([3100, 4400, 5900, 7600], [1, .8, .6, .4], [0.12, 0.09, 0.07, 0.05], 0.6, 0.02, seed=173)
    gl *= 1 + 0.6 * np.sin(2 * np.pi * 23 * tt(0.6))
    add_at(o, pan_st(gl, 0.4), 0.01, 0.25)
    add_at(o, pan_st(thud(0.6, 120, 50, 0.15, 0.02, 0.8, 700, 2.0), 0), 0.07, 0.6)   # second door
    o = np.tanh(1.4 * o / np.max(np.abs(o)))
    o = stereo_reverb(o, 0.7, 0.18)
    ec = np.zeros_like(o)
    add_at(ec, lp(o, 2500), 0.16, 0.18)
    return o + ec


def sneaker_patter(times, seed=181):
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(times[-1] + 0.3), 2))
    for k, t0 in enumerate(times):
        st = thud(0.12, 200, 120, 0.025, 0.008, 0.7, 1800, 1.3, mid=0.6)
        sc = bp(r.standard_normal(nsamp(0.05)), 1500, 6000) * np.exp(-tt(0.05) / 0.012) * 0.4
        add_at(o, pan_st(st + pad_to(sc, len(st)), 0.25 if k % 2 else -0.25), t0, r.uniform(0.7, 1.0))
    return stereo_reverb(o, 0.5, 0.12)


def gravel_skid():
    """sneakers skidding on gravel: SKRRT (falling scrape + crunch grains + rubber chirp + dust)"""
    d = 0.75
    t = tt(d)
    o = np.zeros((nsamp(1.2), 2))
    scr = noise_sweep(d, 3200, 700, q=1.2, curve=0.8, seed=191) * np.minimum(1, t / 0.015) * (1 - t / d) ** 0.8
    cr = grains(d, 1400, 600, 7000, (0.001, 0.006), lambda u: (1 - u) ** 1.2, 192, body=0.7)[:len(t)]
    f = 1700 * (1 - 0.35 * t / d)
    ch = (np.sin(osc_phase(f)) + 0.3 * np.sin(2 * osc_phase(f))) * np.exp(-t / 0.12) * 0.25
    s = scr + 0.9 * cr + ch
    s += 0.5 * lp(np.random.default_rng(193).standard_normal(len(t)), 250) * np.exp(-t / 0.2)
    add_at(o, pan_st(s, np.linspace(-0.3, 0.3, len(t))), 0)
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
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


def plastic_tonk():
    """hollow plastic TONK (knuckle on a toy shell) + the statue rocking as one piece (two small clacks)"""
    o = np.zeros((nsamp(1.1), 2))
    d = 0.5
    t = tt(d)
    pe = 1 + 0.08 * np.exp(-t / 0.01)
    shell = modes([392, 905, 1460, 2210], [1.0, 0.55, 0.3, 0.15], [0.14, 0.06, 0.04, 0.025], d, pitch_env=pe, seed=211)
    cav = np.sin(osc_phase(175 * pe)) * np.exp(-t / 0.07) * 0.6
    s = shell + cav
    s[:nsamp(0.003)] += 0.7 * click(0.003, 1500, 9000, 0.0006, seed=212)
    s = np.tanh(1.3 * s / np.max(np.abs(s)))
    add_at(o, pan_st(s, 0.0), 0)
    for k, (t0, g) in enumerate([(0.19, 0.28), (0.33, 0.16), (0.42, 0.08)]):
        c = modes([620, 1350], [1, .5], [0.03, 0.02], 0.12, seed=213 + k)
        c[:nsamp(0.002)] += 0.3 * click(0.002, 1500, 8000, 0.0005, seed=220 + k)
        add_at(o, pan_st(c, 0.1 * (-1) ** k), t0, g)
    return stereo_reverb(o, 0.6, 0.15)


def wood_creak(d, seed=231):
    """wooden creak of a rigid body tipping on a bench: stick-slip impulse train through wood resonances,
    rate slowing then speeding as she falls"""
    r = np.random.default_rng(seed)
    t = tt(d)
    rate = 55 - 30 * np.sin(np.pi * np.clip(t / d, 0, 1)) + 8 * np.sin(2 * np.pi * 2.1 * t)
    ph = np.cumsum(rate) / SR
    imp = np.zeros(len(t))
    idx = np.where(np.diff(np.floor(ph)) > 0)[0]
    imp[idx] = r.uniform(0.4, 1.0, len(idx))
    o = np.zeros(len(t))
    for fc, a in [(240, 1.0), (520, 0.8), (1050, 0.45), (1900, 0.18)]:
        o += a * bp(imp, fc * 0.94, fc * 1.06)
    o += 0.15 * bp(r.standard_normal(len(t)), 150, 700) * np.sin(np.pi * t / d)
    o *= np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.4 * adsr(len(t), 0.03, 0.04)
    return stereo_reverb(pan_st(peaknorm(o), 0.15), 0.6, 0.15)


def bench_thump():
    """soft body THUMP on a wooden bench + one tiny rigid bounce + dust"""
    o = np.zeros((nsamp(1.2), 2))
    b = thud(0.7, 105, 45, 0.16, 0.02, 0.7, 600, 2.0, mid=0.7)
    w = modes([210, 470, 860, 1320], [1, .6, .35, .15], [0.1, 0.07, 0.04, 0.03], 0.5, seed=241)
    s = pad_to(b, len(b))
    add_at(s, 0.5 * w, 0)
    add_at(o, pan_st(s, 0.1), 0)
    bn = thud(0.25, 150, 80, 0.05, 0.01, 0.4, 900, 1.5, mid=0.6) + 0.4 * pad_to(
        modes([480, 900], [1, .5], [0.04, 0.03], 0.25, seed=242), nsamp(0.25))
    add_at(o, pan_st(bn, 0.1), 0.13, 0.32)
    dust = bp(np.random.default_rng(243).standard_normal(nsamp(0.5)), 800, 6000) * np.exp(-tt(0.5) / 0.12)
    add_at(o, pan_st(dust, -0.2), 0.01, 0.15)
    return stereo_reverb(o, 0.7, 0.15)


def chirp(f0, d=0.09, up=True, seed=0):
    t = tt(d)
    r = np.random.default_rng(seed)
    k = r.uniform(0.3, 0.7)
    f = f0 * (1 + (k if up else -k * 0.6) * (t / d) ** 1.2) * (1 + 0.05 * np.sin(2 * np.pi * r.uniform(40, 80) * t))
    s = np.sin(osc_phase(f)) * np.sin(np.pi * t / d) ** 1.5
    return s


def bird_call(seed):
    """a little songbird phrase: 2-5 chirps"""
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(1.0))
    t = 0.0
    base = r.uniform(2600, 4600)
    for k in range(r.integers(2, 6)):
        d = r.uniform(0.04, 0.11)
        add_at(o, chirp(base * r.uniform(0.85, 1.2), d, r.uniform() < 0.6, seed * 10 + k), t, r.uniform(0.6, 1.0))
        t += d + r.uniform(0.02, 0.09)
    return o


def ambience(d, seed=251, birds_per_s=0.9, breeze=1.0):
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
        add_at(o, pan_st(bird_call(int(r.integers(1, 10 ** 6))), r.uniform(-0.9, 0.9)), t, r.uniform(0.25, 0.7))
        t += r.exponential(1 / birds_per_s)
    return stereo_reverb(o, 1.2, 0.3, 7000)[:n]


def bird_flutter_land(pre=0.6):
    """bird flies in (wing-beat flutter, ~18 Hz, slowing) -> lands (tiny tick) -> two chirps. anchor = landing"""
    r = np.random.default_rng(261)
    o = np.zeros((nsamp(pre + 1.2), 2))
    t = 0.0
    while t < pre:
        u = t / pre
        g = bp(r.standard_normal(nsamp(0.025)), 600, 5000) * np.hanning(nsamp(0.025))
        add_at(o, pan_st(g, 0.6 - 0.6 * u), t, 0.4 + 0.6 * u)
        t += 1 / (20 - 8 * u)
    add_at(o, pan_st(click(0.003, 2000, 9000, 0.0006, seed=262), 0), pre, 0.5)
    for k, (dt, f) in enumerate([(0.14, 3800), (0.30, 4300), (0.42, 3600)]):
        add_at(o, pan_st(chirp(f, 0.08, k != 1, 263 + k), 0), pre + dt, 0.9)
    return stereo_reverb(o, 0.8, 0.2), pre


def furniture_gag():
    """the friend tips the statue over and hauls it like furniture: plastic tonk + swoosh + set-down clonk"""
    o = np.zeros((nsamp(1.3), 2))
    d = 0.35
    t = tt(d)
    sw = noise_sweep(d, 600, 2200, q=1.2, seed=271) * np.sin(np.pi * t / d) ** 1.5
    add_at(o, pan_st(sw, np.linspace(-0.4, 0.4, len(t))), 0, 0.5)
    tk = plastic_tonk()
    add_at(o, tk[:nsamp(0.6)], 0.22, 0.8)
    add_at(o, pan_st(thud(0.3, 140, 80, 0.06, 0.01, 0.4, 900, 1.5, mid=0.6), 0.2), 0.22, 0.6)
    return o


def freeze_lock():
    """a person locks solid: quick ice-ish 'fssk' + plastic lock click"""
    o = np.zeros((nsamp(0.7), 2))
    d = 0.18
    t = tt(d)
    fs_ = hp(np.random.default_rng(281).standard_normal(len(t)), 5000) * np.exp(-t / 0.05) * 0.4
    add_at(o, pan_st(fs_, 0), 0)
    add_at(o, plastic_click()[:nsamp(0.3)], 0.02, 1.0)
    return o


# =====================================================================================================
# 7. MUSIC (all synthesised)
# =====================================================================================================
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


def heist(tr, t0, sections, bpm=124.0):
    """sneaky heist / school-comedy groove in D minor on a continuous beat grid from t0.
    sections: list of (a, b, mode) with mode in 'full', 'tiptoe'; events are gated by their onset."""
    B = 60.0 / bpm
    BAR = 4 * B

    def mode_at(t):
        for a, b, m in sections:
            if a - 1e-6 <= t < b - 0.02:
                return m
        return None
    # 2-bar bass riff (8ths): sneaky chromatic climb
    BASS = [['D2', None, 'D2', 'F2', None, 'G2', 'G#2', 'A2'],
            ['A#1', None, 'A#1', 'D2', 'A1', None, 'C#2', 'A1']]
    # catchy lead riff (beats, note, length in beats)
    LEAD = [[(0, 'A4', .25), (.5, 'D5', .25), (1, 'C5', .25), (1.5, 'A4', .25), (2, 'F4', .5), (3, 'G#4', .25),
             (3.5, 'A4', .25)],
            [(0, 'D5', .25), (.75, 'D5', .25), (1, 'E5', .25), (1.5, 'F5', .5), (2.5, 'E5', .25), (3, 'C#5', .75)]]
    CH = [[nm('D4'), nm('F4'), nm('A4')], [nm('A#3'), nm('D4'), nm('F4')]]
    CH2 = [nm('A3'), nm('C#4'), nm('E4')]
    end = max(b for a, b, m in sections)
    nbar = int(np.ceil((end - t0) / BAR)) + 1
    for b in range(nbar):
        tb = t0 + b * BAR
        if tb >= end:
            break
        ph = b % 2
        for e, note in enumerate(BASS[ph]):
            te = tb + e * B / 2
            md = mode_at(te)
            if note is None or md is None:
                continue
            if md == 'tiptoe' and e % 2:
                continue
            v = 1.0 if e % 2 == 0 else 0.8
            tr.add(i_ubass(nm(note), B * 0.42), te, 0.55 * v * (0.85 if md == 'tiptoe' else 1.0), 0.0, 0.05)
        for bt in (1, 3):                              # finger snaps on 2 and 4
            te = tb + bt * B
            if mode_at(te):
                tr.add(i_snap(1.0, b * 2 + bt), te, 0.22, 0.25 * (1 if bt == 1 else -1), 0.2)
        for k in range(8):
            te = tb + k * B / 2
            md = mode_at(te)
            if md == 'full':
                tr.add(i_hat(1.0, k), te, 0.05 if k % 2 else 0.035, -0.35, 0.05)
                if k in (0, 5):
                    tr.add(i_kick(), te, 0.45, 0.0, 0.0)
        chord = CH[ph] if ph == 0 else (CH[1] if True else CH2)
        for bt in (1.5, 3.5):                          # pizz chord stabs on the off-beats
            te = tb + bt * B
            md = mode_at(te)
            if md == 'full' or (md == 'tiptoe' and bt == 1.5):
                for j, m in enumerate(chord if bt == 1.5 or ph == 0 else CH2):
                    tr.add(i_pizz(m), te + 0.006 * j, 0.10 if md == 'full' else 0.08, 0.35, 0.15)
        for bp_, note, du in LEAD[ph]:
            te = tb + bp_ * B
            md = mode_at(te)
            if md == 'full' and b >= 1:
                tr.add(i_marimba(nm(note)), te, 0.20, -0.2, 0.2)
                tr.add(i_pizz(nm(note) + 12), te, 0.07, 0.25, 0.2)
            elif md == 'tiptoe' and bp_ in (0, 2, 3) and b % 2 == 0:
                tr.add(i_pizz(nm(note)), te, 0.09, -0.2, 0.25)
    return B


def hopeful_lift(tr, a, b):
    """S07: hopeful major lift (F -> Bb -> C) pad swell + glockenspiel arpeggio, crescendo into the S08 cut"""
    d = b - a
    pad = i_pad([nm('F3'), nm('A3'), nm('C4'), nm('F4')], d * 0.5 + 0.1, 1.0, 1600, 0.25, 0.08)
    pad2 = i_pad([nm('A#2'), nm('D4'), nm('F4'), nm('A#4')], d * 0.5 + 0.1, 1.0, 2000, 0.05, 0.03)
    tr.add(np.stack([pad, pad * 0.9], 1), a, 0.32, 0, 0.4)
    tr.add(np.stack([pad2 * 0.9, pad2], 1), a + d * 0.5, 0.40, 0, 0.4)
    tr.add(i_ubass(nm('F2'), d * 0.5), a, 0.5, 0, 0.05)
    tr.add(i_ubass(nm('A#1'), d * 0.5), a + d * 0.5, 0.55, 0, 0.05)
    arp = [nm(x) for x in ['F5', 'A5', 'C6', 'F6', 'A#5', 'D6', 'F6', 'A#6']]
    step = d / 10
    for k in range(10):
        tr.add(i_glock(arp[k % len(arp)]), a + 0.05 + k * step, 0.12 + 0.01 * k, 0.3 * (-1) ** k, 0.35)
    sw = hp(np.random.default_rng(5).standard_normal(nsamp(d)), 5000) * (tt(d) / d) ** 3
    tr.add(pan_st(sw, 0), a, 0.05, 0, 0.2)


# Happy Birthday to You (traditional, public domain), key of G. (beats, midi, length) in 3/4
HB = [(0, 'D4', .75, 'a'), (.75, 'D4', .25, 'i'), (1, 'E4', 1, 'r'), (2, 'D4', 1, 'e'), (3, 'G4', 1, 'u'),
      (4, 'F#4', 2, 'u'),
      (6, 'D4', .75, 'a'), (6.75, 'D4', .25, 'i'), (7, 'E4', 1, 'r'), (8, 'D4', 1, 'e'), (9, 'A4', 1, 'u'),
      (10, 'G4', 2, 'u'),
      (12, 'D4', .75, 'a'), (12.75, 'D4', .25, 'i'), (13, 'D5', 1, 'r'), (14, 'B4', 1, 'e'), (15, 'G4', 1, 'a'),
      (16, 'F#4', 1, 'i'), (17, 'E4', 2, 'o')]


def choir_voice(t0, bpm, d, detune_c, late, octave, seed, child=True):
    """one kid singing the melody on 'ha-pi ber-dei tu yu' vowels, formant synth"""
    r = np.random.default_rng(seed)
    B = 60 / bpm
    n = nsamp(d)
    f = np.zeros(n)
    env = np.zeros(n)
    block = 240
    nb = n // block + 1
    tracks = np.tile(np.array(VOWELS['a'], float), (nb, 1))
    scale = 1.15 if child else 1.0
    for k, (bt, note, ln, vw) in enumerate(HB):
        a = t0 + late + bt * B + r.uniform(-0.015, 0.03)
        e_ = a + ln * B * 0.93
        i0, i1 = max(0, nsamp(a)), min(n, nsamp(e_))
        if i0 >= n:
            break
        if i1 <= i0:
            continue
        fr = mtof(nm(note) + 12 * octave) * 2 ** (detune_c / 1200)
        # scoop up into the note (sloppy singing)
        u = np.arange(i1 - i0) / SR
        f[i0:i1] = fr * (1 - r.uniform(0.02, 0.06) * np.exp(-u / 0.05)) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * u + k))
        ee = np.minimum(1, u / 0.03) * np.minimum(1, (u[-1] - u + 1e-3) / 0.04)
        env[i0:i1] = ee * r.uniform(0.75, 1.0)
        tracks[i0 // block:i1 // block + 1] = np.array(VOWELS[vw], float) * scale
    f[f == 0] = mtof(62)
    # hold pitch through gaps so the glide is smooth
    last = f[0]
    for i in range(0, n, 240):
        if env[i] == 0:
            f[i:i + 240] = last
        else:
            last = f[i]
    src = naive_saw(f) + 0.08 * r.standard_normal(n)
    v = formant_track(src, uniform_filter1d(tracks, 3, axis=0), block)
    # a soft fundamental + 2nd harmonic so the melody line reads clearly (formants alone blur the pitch)
    fund = np.sin(osc_phase(f)) + 0.3 * np.sin(2 * osc_phase(f))
    v = v / (np.sqrt(np.mean(v ** 2)) + 1e-9) + 0.5 * fund / np.sqrt(np.mean(fund ** 2))
    return v * uniform_filter1d(env, nsamp(0.015))


def birthday_choir(tr, a, b, bpm=184.0):
    """S10: rowdy off-key crowd singing Happy Birthday + hand claps on every beat"""
    d = b - a + 0.05
    r = np.random.default_rng(500)
    voices = []
    for v in range(11):
        detune = r.normal(0, 18)
        if v in (3, 7):
            detune -= r.uniform(45, 80)                      # a couple of flat ones
        late = r.uniform(0.0, 0.05) + (r.uniform(0.07, 0.14) if v in (2, 5, 9) else 0)
        octave = -1 if v == 6 else 0
        voices.append((detune, late, octave))
    o = np.zeros((nsamp(d), 2))
    for v, (dt, late, octv) in enumerate(voices):
        s = choir_voice(0.0, bpm, d, dt, late, octv, 510 + v, child=octv == 0)
        s = lp(hp(s, 180), 6000)
        add_at(o, pan_st(s, r.uniform(-0.8, 0.8)), 0, r.uniform(0.55, 1.0))
    # crowd claps on every beat
    B = 60 / bpm
    k = 0
    while k * B < d - 0.02:
        for j in range(9):
            c = i_clap1(600 + 9 * k + j)
            add_at(o, pan_st(c, r.uniform(-0.9, 0.9)), k * B + r.normal(0, 0.012) + 0.01, r.uniform(0.3, 0.7) * 1.4)
        k += 1
    o = stereo_reverb(o, 1.1, 0.35, 5000, 0.015, seed=11)[:nsamp(d)]
    tr.add(o, a, 1.0, 0, 0.0)


def chase_burst(tr, a, b, bpm=168.0):
    """S11 b1: short frantic chase: driving 16th bass, snare rolls, staccato string stabs rising"""
    B = 60 / bpm
    k = 0
    notes = ['D2', 'D2', 'D3', 'D2', 'F2', 'D2', 'G#2', 'A2']
    while a + k * B / 4 < b - 0.02:
        te = a + k * B / 4
        tr.add(i_ubass(nm(notes[k % 8]), B / 4 * 0.8), te, 0.55, 0, 0.0)
        tr.add(i_snare(1.0, k), te, 0.10 + 0.12 * ((k % 4) == 0) + 0.15 * (te - a) / (b - a), 0.1, 0.1)
        if k % 4 == 0:
            tr.add(i_kick(), te, 0.5, 0, 0.0)
        if k % 2 == 0:
            m = nm('D5') + [0, 3, 5, 6, 7, 10, 12, 13][(k // 2) % 8]
            st = i_pad([m - 12, m], B / 4, 1.0, 3500, 0.005, 0.03)
            tr.add(np.stack([st, st], 1), te, 0.35, 0, 0.15)
        k += 1


def guitar_strum(tr, t, chord, vel=1.0, up=False, dur=2.5, seed=0, spread=0.016):
    ms = chord[::-1] if up else chord
    for j, m in enumerate(ms):
        g = i_guitar(m, dur, 1.0, seed + j)
        tr.add(g, t + j * spread, vel * (0.75 if up else 1.0) * (0.9 + 0.1 * j / len(ms)), -0.15 + 0.3 * j / len(ms),
               0.25)


def build_music(T):
    END = T['END']
    n = nsamp(END)
    st = T['starts']
    fs, fe = T['fs'], T['fe']
    tracks = {}

    def sect(name):
        tracks[name] = Track(n + nsamp(4))
        return tracks[name]
    m_on = T['M_ON']
    # ---- M1: heist groove S01-S03 (full), S04-S06 (tiptoe), S07 hopeful lift; dead stop on the S08 cut
    m1 = sect('M1')
    heist(m1, m_on, [(m_on, st[3], 'full'), (st[3], st[6], 'tiptoe')])
    lift = sect('lift')
    hopeful_lift(lift, st[6], st[7])
    # ---- S10: birthday choir + claps (the 'music' of S10)
    ch = sect('choir')
    birthday_choir(ch, st[9], st[10])
    # ---- S11 b1 chase burst, hard cut at s11_skid
    t_skid = T['t_skid']
    cz = sect('chase')
    chase_burst(cz, st[10], t_skid)
    # ---- S15 guitar
    gt = sect('guitar')
    C1 = [nm(x) for x in ['F2', 'C3', 'F3', 'A3', 'C4', 'E4']]       # Fmaj7
    C2 = [nm(x) for x in ['G2', 'B2', 'D3', 'G3', 'D4', 'G4']]       # G
    C3 = [nm(x) for x in ['C3', 'G3', 'C4', 'D4', 'E4', 'G4']]       # Cadd9 (home)
    s15 = st[14]
    b2 = beat_t(fs, 14, 2)
    guitar_strum(gt, s15 + 0.02, C1, 0.9, dur=2.6, seed=10)
    guitar_strum(gt, s15 + 0.02 + (b2 - s15) * 0.55, C1[2:], 0.45, up=True, dur=1.6, seed=20, spread=0.012)
    guitar_strum(gt, b2 - 0.03, C2, 0.8, dur=2.0, seed=30)
    guitar_strum(gt, T['freeze'], C3, 0.95, dur=2.2, seed=40, spread=0.022)
    rev_ir = room_ir(1.5, None, 5000, 0.02, True, 9)
    out = np.zeros((n, 2))
    GAIN = {'M1': 1.0, 'lift': 1.0, 'choir': 0.15, 'chase': 0.9, 'guitar': 0.65}
    stems = {}
    for name, tr in tracks.items():
        wet = np.zeros_like(tr.wet)
        m = tr.wet.mean(1)
        nz = np.where(np.abs(m) > 0)[0]
        if len(nz):
            a0 = nz[0]
            for c in range(2):
                w = fftconvolve(m[a0:nz[-1] + 1], rev_ir[:, c])
                wet[a0:a0 + len(w), c] += w[:len(wet) - a0]
        s = (tr.dry + wet)[:n] * GAIN[name]
        if name == 'M1':
            g = window(n, 0.0, st[6], 0.0, 0.015)
        elif name == 'lift':
            g = window(n, st[6], st[7], 0.0, 0.006)
        elif name == 'choir':
            g = window(n, st[9], st[10], 0.0, 0.012)
        elif name == 'chase':
            g = window(n, st[10], t_skid, 0.0, 0.010)
        else:
            g = window(n, st[14], END, 0.0, 0.0)
            i0 = nsamp(END - 0.45)
            g[i0:] *= np.linspace(1, 0, n - i0) ** 2
        stems[name] = s * g[:, None]
        out += stems[name]
    return out, stems


# =====================================================================================================
# 5/6. PLACEMENTS + CUES
# =====================================================================================================
HERO = {'sfx_chime0', 'sfx_s12_chime', 'sfx_s14_chime', 'sfx_s02_buzz', 'sfx_s08_yank', 'sfx_scratch',
        'sfx_s11_bang', 'sfx_s11_skid', 'sfx_s12_tonk', 'sfx_s14_thump', 'sfx_s12_click'}


def placements(T, S):
    """-> list of (cue id, sound key, t, level dB, mode).  mode 'pk': peak re voice peak; 'rms': rms re voice
    speech rms.  t is the sound's ANCHOR (sounds with pre-roll carry their anchor offset in S['_pre'])."""
    fs, fe, st = T['fs'], T['fe'], T['starts']
    P = []
    P += [('sfx_chime0', 'chime', 0.0, -5, 'pk'),
          ('sfx_hall_murmur', 'murmur', 0.9, -30, 'rms'),
          ('sfx_s01_drain', 'drain_s', fs[ws('zero', 0)], -10, 'pk'),
          ('sfx_s01_freeze', 'freeze', fs[ws('freeze', 0)], -7, 'pk'),
          ('sfx_s01_furniture', 'furniture', T['PAY']['sfx_s01_furniture'], -3, 'pk')]
    P += [('sfx_s02_blip', 'blip', fs[ws('eighteen', 1)], -11, 'pk'),
          ('sfx_s02_buzz', 'buzz', fs[ws('texted', 1)], -4, 'pk')]
    P += [('sfx_s03_crowd', 'crowd', st[2], -17, 'rms'),
          ('sfx_s03_drain', 'drain0', fs[ws('three', 2)], -5, 'pk'),
          ('sfx_s03_sticker', 'sticker', fs[ws('ten', 2)], -5, 'pk')]
    P += [('sfx_s04_slam', 'slam', st[3] + 0.01, -6, 'pk'),
          ('sfx_s04_stealth', 'stealth', fs[ws('stealth', 3)], -3, 'pk')]
    # S05 crawl strokes: every ~0.36 s through the shot
    a, b = st[4] + 0.05, st[5] - 0.15
    k = 0
    while a + k * 0.36 < b:
        P.append((f'sfx_s05_squeak{k + 1}', f'squeak{k % 4}', a + k * 0.36, -10, 'pk'))
        k += 1
    P += [('sfx_s05_teacher', 'teacher', st[4], -22, 'rms'),
          ('sfx_s05_drain', 'drain1', fs[ws('twelve', 4)], -5, 'pk')]
    P += [('sfx_s06_box', 'box', beat_t(fs, 5, 1) - 0.04, -7, 'pk'),
          ('sfx_s06_tiptoe', 'tiptoe', beat_t(fs, 5, 2), -10, 'pk'),
          ('sfx_s06_drain', 'drain2', fs[ws('eight', 5)], -5, 'pk'),
          ('sfx_s06_scuttle', 'scuttle', fe[ws('eight', 5)] + 0.02, -10, 'pk')]
    P += [('sfx_s07_steps', 'softsteps', st[6] + 0.05, -16, 'pk'),
          ('sfx_s07_hop', 'hop', fs[ws('free', 6)], -9, 'pk')]
    t_yank = fs[ws('ripped', 7)]
    P += [('sfx_scratch', 'scratch', st[7], -4, 'pk'),
          ('sfx_s08_yank', 'yank', t_yank, -1, 'pk'),
          ('sfx_s08_drain', 'drain_s', t_yank + 0.2, -12, 'pk'),
          ('sfx_s08_gasp', 'gasp', fe[ws('head', 7)] + 0.02, -6, 'pk')]
    P += [('sfx_s09_pop', 'pop', beat_t(fs, 8, 1), -4, 'pk'),
          ('sfx_s09_horn', 'horn', beat_t(fs, 8, 1) + 0.06, -9, 'pk'),
          ('sfx_s09_flutter', 'flutter', beat_t(fs, 8, 1) + 0.3, -26, 'rms')]
    t6, t3, t1 = fs[ws('six', 9)], fs[ws('three', 9)], fs[ws('one', 9)]
    P += [('sfx_s10_six', 'drain_u1', t6, -4, 'pk'),
          ('sfx_s10_alarm', 'alarm', t6 + 0.05, -14, 'pk'),
          ('sfx_s10_three', 'drain_u2', t3, -3, 'pk'),
          ('sfx_s10_one', 'drain_u3', t1, -2, 'pk'),
          ('sfx_s10_pulse', 'pulse', t1 + 0.05, -10, 'pk')]
    P += [('sfx_s11_bang', 'bang', beat_t(fs, 10, 1), -1, 'pk'),
          ('sfx_s11_run', 'patter', beat_t(fs, 10, 1) + 0.14, -14, 'pk'),
          ('sfx_s11_skid', 'skid', T['t_skid'], -3, 'pk'),
          ('sfx_s11_birds', 'amb', T['t_skid'] + 0.05, -27, 'rms')]
    z = T['t_zero12']
    P += [('sfx_s12_click', 'click', z, -4, 'pk'),
          ('sfx_s12_chime', 'chime', z + 0.04, -3, 'pk'),
          ('sfx_s12_tonk', 'tonk', fs[ws('plastic', 11)], -2, 'pk')]
    P += [('sfx_s13_blip', 'blip_soft', fs[ws('honestly', 12)], -14, 'pk')]
    t_tip = fs[ws('stiffly', 13)]
    P += [('sfx_s14_chime', 'chime', fs[ws('zero', 13)], -5, 'pk'),
          ('sfx_s14_click', 'click', fs[ws('zero', 13)], -12, 'pk'),
          ('sfx_s14_creak', 'creak', t_tip, -9, 'pk'),
          ('sfx_s14_thump', 'thump', T['PAY']['s14_thump'], -2, 'pk')]
    P += [('sfx_s15_flutter', 'bird', fs[ws('ever', 14)], -9, 'pk')]
    return P


def build_cues(T, P, S):
    fs, fe = T['fs'], T['fe']
    C = []
    for k in range(NSHOT):
        for b, idx, q in BEATS[k]:
            C.append({'id': 's%02d_b%d' % (k + 1, b), 't': fs[idx], 'kind': 'beat', 'idx': idx})
    named = [('s01_zero', ws('zero', 0)), ('s01_freeze', ws('freeze', 0)), ('s02_eighteen', ws('eighteen', 1)),
             ('s02_buzz', ws('texted', 1)), ('s03_three', ws('three', 2)), ('s03_ten', ws('ten', 2)),
             ('s04_stealth', ws('stealth', 3)), ('s05_twelve', ws('twelve', 4)), ('s06_eight', ws('eight', 5)),
             ('s07_free', ws('free', 6)), ('s08_yank', ws('ripped', 7)), ('s09_wasnt', ws("wasn't", 8)),
             ('s10_six', ws('six', 9)), ('s10_three', ws('three', 9)), ('s10_one', ws('one', 9)),
             ('s11_bang', SHOT_FIRST[10]), ('s11_skid', ws('skidded', 10)), ('s12_zero', ws('zero', 11)),
             ('s12_tonk', ws('plastic', 11)), ('s13_reveal', ws('honestly', 12)), ('s13_same', ws('same', 12)),
             ('s14_zero', ws('zero', 13)), ('s14_tip', ws('stiffly', 13))]
    for cid, idx in named:
        C.append({'id': cid, 't': fs[idx], 'kind': 'word', 'idx': idx})
    C.append({'id': 's14_thump', 't': T['PAY']['s14_thump'], 'kind': 'event', 'idx': None})
    C.append({'id': 's15_bird', 't': fs[ws('ever', 14)], 'kind': 'word', 'idx': ws('ever', 14)})
    for cid, key, t, g, mode in P:
        if cid == 'sfx_s15_flutter':          # the flutter starts before the landing on "ever"
            t = t - S['_pre']['bird']
        if cid == 'sfx_s04_stealth':
            pass
        C.append({'id': cid, 't': t, 'kind': 'sfx', 'idx': None})
    C.append({'id': 'sfx_s15_chirp', 't': fs[ws('ever', 14)] + 0.14, 'kind': 'sfx', 'idx': None})
    C.append({'id': 'sfx_s12_hole', 't': T['t_zero12'] - HOLE - HOLE_GUARD, 'kind': 'event', 'idx': None})
    C.append({'id': 'sfx_music_stop', 't': T['starts'][7], 'kind': 'event', 'idx': None})
    C.append({'id': 'freeze', 't': T['freeze'], 'kind': 'event', 'idx': None})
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


def make_sfx(T):
    st, fs, fe = T['starts'], T['fs'], T['fe']
    D, PRE = {}, {}
    D['chime'] = power_chime()
    D['murmur'] = crowd_bed(st[2] - 0.9 + 0.1, nv=8, seed=700, rate=5.0)
    D['drain_s'] = drain(0.0) * 0.8
    D['freeze'] = freeze_lock()
    D['furniture'] = furniture_gag()
    D['blip'] = lowbatt_blip()
    D['blip_soft'] = lowbatt_blip(soft=True)
    D['buzz'] = phone_buzz()
    # crowd bed S03 -> S08 cut, levels: S03 full roar, S04 0.45, S05-S07 0.32, hard stop on the S08 cut
    d = st[7] - st[2]
    cb = crowd_bed(d + 0.05, nv=20, seed=300)
    lv = np.ones(len(cb))
    for a, b, g in [(st[3], st[4], 0.42), (st[4], st[7], 0.30)]:
        i0, i1 = nsamp(a - st[2]), nsamp(b - st[2])
        lv[i0:i1] = g
    lv = uniform_filter1d(lv, nsamp(0.12))
    lv[nsamp(d) - nsamp(0.02):] *= np.linspace(1, 0, len(lv) - nsamp(d) + nsamp(0.02))
    lv[nsamp(d):] = 0
    D['crowd'] = cb * lv[:, None]
    D['drain0'] = drain(0.0)
    D['drain1'] = drain(0.15)
    D['drain2'] = drain(0.25)
    D['sticker'] = price_sting()
    D['slam'] = locker_slam()
    D['stealth'], PRE['stealth'] = stealth_hit()
    for k in range(4):
        D[f'squeak{k}'] = tile_squeak(400 + k)
    D['teacher'] = teacher_wah(st[5] - st[4] - 0.1)
    D['box'] = cardboard(0.35, 410, 900)
    t0 = beat_t(fs, 5, 2)
    t_end = fs[ws('eight', 5)] - 0.1
    times, notes, t, k = [], [], 0.0, 0
    pat = [74, 77, 74, 77, None, 76, 79, 76, 79, None]          # groups of 4 with little freezes
    while t0 + t < t_end:
        m = pat[k % len(pat)]
        if m is not None:
            times.append(t)
            notes.append(m)
        t += 0.16
        k += 1
    D['tiptoe'] = tiptoe(times, notes, 91)
    sc_t = [0.11 * k for k in range(int((st[6] - fe[ws('eight', 5)] - 0.1) / 0.11))]
    D['scuttle'] = tiptoe(sc_t or [0.0], [81 if j % 2 else 79 for j in range(max(1, len(sc_t)))], 92)
    D['softsteps'] = cardboard(0.6, 420, 120, thump=False)
    D['hop'] = happy_hop()
    D['scratch'] = record_scratch()
    D['yank'] = box_yank()
    D['gasp'] = crowd_gasp()
    D['pop'] = party_pop()
    D['horn'] = party_horn()
    D['flutter'] = confetti_flutter(st[9] - beat_t(fs, 8, 1) - 0.3, dens=25)
    D['drain_u1'] = drain(0.5)
    D['drain_u2'] = drain(0.75, double=True)
    D['drain_u3'] = drain(1.0, double=True)
    D['alarm'], _ = alarm_bed(st[10] - fs[ws('six', 9)] - 0.05)
    D['pulse'] = red_pulse(st[10] - fs[ws('one', 9)] - 0.05)
    D['bang'] = doors_bang()
    t_run0 = beat_t(fs, 10, 1) + 0.14
    D['patter'] = sneaker_patter([0.12 * k for k in range(int((T['t_skid'] - t_run0 - 0.05) / 0.12))])
    D['skid'] = gravel_skid()
    D['amb'] = ambience(T['END'] - T['t_skid'])
    D['click'] = plastic_click()
    D['tonk'] = plastic_tonk()
    D['creak'] = wood_creak(T['PAY']['s14_thump'] - fs[ws('stiffly', 13)] + 0.05)
    D['thump'] = bench_thump()
    D['bird'], PRE['bird'] = bird_flutter_land(0.6)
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
    vo = pad_to(T['voice'], n).copy()
    vo[nsamp(T['freeze']):] = 0
    vo = hp(vo, 70, 2)
    # gentle presence lift for the squeaky voice on phone speakers
    vo = vo + 0.15 * bp(vo, 2500, 5500)
    vo, gr_v = compress(vo, -20, 2.5, 0.003, 0.1)
    act = voice_activity(vo)
    v_peak = np.max(np.abs(vo))
    v_rms = np.sqrt(np.mean(vo[act > 0.5] ** 2))
    # ---- SFX bus ----
    sfx = np.zeros((n + nsamp(6), 2))
    rows = []
    for cid, key, t, gdb, mode in P:
        s = S[key]
        t_on = t - S['_pre'].get(key, 0.0)
        if mode == 'pk':
            g = v_peak * 10 ** (gdb / 20) / (np.max(np.abs(s)) + 1e-12)
        else:
            nzs = s[np.abs(s).max(1) > 1e-4 * np.abs(s).max()]
            g = v_rms * 10 ** (gdb / 20) / (np.sqrt(np.mean(nzs ** 2)) + 1e-12)
        add_at(sfx, s, t_on, g)
        rows.append((cid, key, t_on, t, gdb, mode, g))
    sfx = sfx[:n]
    sfx = carve(sfx, act)
    # ---- music bus: static voice pocket + sidechain duck ----
    mus = MUS[:n].copy()
    mus = mus - 0.3 * bp(mus, 1200, 4000, 2)
    mus = carve(mus, act, depth=0.6, overall=0.0)
    duck_ctl = smooth_gate(act, 0.015, 0.29)
    duck = 10 ** (-6 * duck_ctl / 20)
    mus_d = mus * duck[:, None]
    # reference: the S01-S03 heist groove sits 17 dB under the voice while talking
    sp = act > 0.5
    sp[:nsamp(T['M_ON'] + 0.5)] = False
    sp[nsamp(T['starts'][3]):] = False
    m_rms = np.sqrt(np.mean((mus_d[sp] ** 2).mean(1)))
    MUS_REL = -17.0
    mg = v_rms * 10 ** (MUS_REL / 20) / m_rms
    mus_d *= mg
    # ---- the S12 hole: 0.15 s of TOTAL silence before s12_zero (all buses) ----
    z = T['t_zero12']
    a0, a1 = nsamp(z - HOLE - HOLE_GUARD), nsamp(z - HOLE_GUARD)
    g = np.ones(n)
    g[a0 - nsamp(0.02):a0] = np.linspace(1, 0, nsamp(0.02))
    g[a0:a1] = 0
    sfx *= g[:, None]
    mus_d *= g[:, None]
    seg = vo[a0:a1]
    log(f'S12 hole: voice max {20 * np.log10(np.max(np.abs(seg)) / v_peak + 1e-12):.1f} dB re peak')
    assert np.max(np.abs(seg)) < 10 ** (-50 / 20) * v_peak, 'speech inside the S12 hole'
    vo[a0:a1] = 0.0
    # ---- clean ending exactly at END ----
    tail = np.ones(n)
    i0 = nsamp(END - 0.3)
    tail[i0:] = np.linspace(1, 0, n - i0) ** 2
    sfx *= tail[:, None]
    mus_d *= tail[:, None]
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
                v_peak=v_peak, v_rms=v_rms, gain=gain, lim_g=g2, mg=mg, gr_v=gr_v, gate=g * tail)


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
                f'and SFX cues are exact times (snap them yourself). freeze = {T["freeze"]:.3f} (last word end + '
                f'0.15 s; hold to END). S12 hole of total silence: {T["t_zero12"] - HOLE - HOLE_GUARD:.3f}-{T["t_zero12"] - HOLE_GUARD:.3f}.\n\n')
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
    for i in range(NWORD):
        if fs[i] - 0.02 <= t <= fe[i] + 0.02:
            return f'{c["kind"]}, during "{WORDS[i][0]}"'
    prev = [i for i in range(NWORD) if fe[i] < t]
    return f'{c["kind"]}, gap after "{WORDS[prev[-1]][0]}"' if prev else c['kind']


def run_checks(T, C, MX, P, S):
    END = T['END']
    out = MX['out']
    log('\n================ CHECKS ================')
    meter = pyln.Meter(SR)
    log(f'final_mix: integrated {meter.integrated_loudness(out):.2f} LUFS, true peak {tp_db(out):.2f} dBTP (4x), '
        f'samples {len(out)} = END {END} s -> {nsamp(END)} ({"OK" if len(out) == nsamp(END) else "MISMATCH"}), '
        f'last sample {out[-1]}')
    gl = 20 * np.log10(MX['lim_g'] + 1e-12)
    log(f'limiter: max GR {gl.min():.2f} dB, {np.mean(gl < -1) * 100:.2f}% samples >1 dB GR, '
        f'{np.mean(gl < -3) * 100:.2f}% >3 dB; voice comp max GR {np.min(MX["gr_v"]):.1f} dB; music gain '
        f'{20 * np.log10(MX["mg"]):.1f} dB')
    vrms = np.sqrt(np.mean(MX['vo'].mean(1)[MX['act'] > 0.5] ** 2))
    log(f'voice speech RMS {20 * np.log10(vrms):.1f} dBFS')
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
    log(f'0.5 s windows below -40 dBFS: {[(round(i * 0.5, 1), round(v, 1)) for i, v in enumerate(rms) if v < -40]}')
    w2 = nsamp(0.05)
    fine = [round(i * 0.05, 2) for i in range(len(out) // w2)
            if 20 * np.log10(np.sqrt(np.mean(out[i * w2:(i + 1) * w2] ** 2)) + 1e-9) < -60]
    log(f'50 ms windows below -60 dBFS: {fine}  (intended: S12 hole {T["t_zero12"] - HOLE - HOLE_GUARD:.3f}-{T["t_zero12"] - HOLE_GUARD:.3f})')
    z = T['t_zero12']
    hole = out[nsamp(z - HOLE - HOLE_GUARD):nsamp(z - HOLE_GUARD)]
    log(f'S12 hole max |sample| = {np.max(np.abs(hole)):.2e}')
    log('\npayoff -> next cut:')
    for k, (nm_, fn) in sorted(PAYOFF.items()):
        t = fn(T['fs'], T['fe'])
        gap = T['starts'][k + 1] - t
        log(f'  {nm_:18s} at {t:8.3f}  next cut {T["starts"][k + 1]:8.3f}  gap {gap:.3f} s {"OK" if gap >= 0.6 - 1e-6 else "SHORT"}')
    # SFX level vs voice: peak of each SFX (as it sits in the master, carved) relative to the narration peak,
    # and its 1-4 kHz energy vs the voice's in the 300 ms after the cue
    vo = MX['vo'].mean(1)
    vpk = np.max(np.abs(vo))
    sfx = MX['sfx']
    log('\nSFX in the master: peak re narration peak (dB), voice overlap %, and in the first 300 ms: sfx 1-4k energy '
        're voice 1-4k (dB, should be < -6 while talking)')
    vb = bp(vo, 1000, 4000)
    for cid, key, t_on, t, gdb, mode, g in sorted(MX['rows'], key=lambda r: r[2]):
        s = S[key]
        i0 = max(0, nsamp(t_on))
        i1 = min(len(vo), i0 + len(s))
        alone = np.zeros((len(out), 2))
        add_at(alone, s, t_on, g * MX['gain'])
        alone = carve(alone[i0:i1], MX['act'][i0:i1]) * MX['gate'][i0:i1, None]
        pk = 20 * np.log10(np.max(np.abs(alone)) / vpk + 1e-12)
        ov = MX['act'][i0:i1].mean()
        j0 = max(i0, nsamp(t))
        j1 = min(i1, j0 + nsamp(0.3))
        a_ = bp(alone[j0 - i0:j1 - i0].mean(1), 1000, 4000)
        ev = np.mean(vb[j0:j1] ** 2)
        ratio = 10 * np.log10((np.mean(a_ ** 2) + 1e-14) / (ev + 1e-14)) if ev > 1e-9 else float('nan')
        log(f'  {cid:20s} {t:7.2f}  {gdb:+4.0f}{mode:>3s}  pk {pk:+6.1f}  ov {ov * 100:3.0f}%  band {ratio:+6.1f}'
            f'{"  HERO" if cid in HERO else ""}')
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
    log(f'\nper-word energy check on the final narration: {len(bad)} issues {bad}')
    return bad


def spectrograms(T, MX, C):
    from PIL import Image, ImageDraw
    from scipy.signal import stft
    st = T['starts']
    cue = {c['id']: c['t'] for c in C}
    wins = [('open_0-4s', 0.0, 4.0), ('S08-S10', st[7], st[10]), ('s12_zero', cue['s12_zero'] - 1.5, cue['s12_zero'] + 1.5),
            ('s14_tip_thump', cue['s14_zero'] - 0.5, st[14]), ('last_3s', T['END'] - 3.0, T['END'])]
    paths = []
    for tag, a, b in wins:
        rows = []
        for lab, sig in [('mix', MX['out'].mean(1)), ('voice', MX['vo'].mean(1)),
                         ('music+sfx', (MX['mus'] + MX['sfx']).mean(1))]:
            seg = sig[max(0, nsamp(a)):nsamp(b)]
            f, t, Z = stft(seg, SR, nperseg=2048, noverlap=2048 - 240)
            Zdb = 20 * np.log10(np.abs(Z) + 1e-7)
            # log-frequency rows 40 Hz .. 16 kHz
            fr = np.geomspace(40, 16000, 220)
            idx = np.searchsorted(f, fr)
            im = Zdb[np.clip(idx, 0, len(f) - 1)][::-1]
            im = np.clip((im + 110) / 90, 0, 1)
            rgb = np.stack([im ** 0.7, im ** 1.6, (1 - im) * 0.4 * im + im ** 3], -1)
            img = (rgb * 255).astype(np.uint8)
            # mark 1 kHz and 4 kHz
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
                if a <= c['t'] <= b and (c['id'].startswith('s') and not c['id'].startswith('sfx')):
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


def centroid_track(MX, T):
    """spectral centroid of music+sfx per 0.5 s (sanity: no harsh/hissy spots)"""
    x = (MX['mus'] + MX['sfx']).mean(1)
    w = nsamp(0.5)
    vals = []
    for i in range(len(x) // w):
        seg = x[i * w:(i + 1) * w]
        S_ = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        f = np.fft.rfftfreq(len(seg), 1 / SR)
        vals.append(int((S_ * f).sum() / (S_.sum() + 1e-12)))
    log('\nmusic+sfx spectral centroid (Hz) per 0.5 s:')
    for r0 in range(0, len(vals), 20):
        log(f'{r0 * 0.5:6.1f}s ' + ' '.join(f'{v:5d}' for v in vals[r0:r0 + 20]))


def run_rest(T):
    fs, fe = T['fs'], T['fe']
    T['t_skid'] = fs[ws('skidded', 10)]
    T['t_zero12'] = fs[I_ZERO12]
    T['M_ON'] = 1.12                     # groove kicks in as the opening chime tape-stops
    T['PAY'] = {nm_: fn(fs, fe) for k, (nm_, fn) in PAYOFF.items()}
    S = make_sfx(T)
    log('sfx built: ' + ', '.join(k for k in S if not k.startswith('_')))
    MUS, stems = build_music(T)
    P = placements(T, S)
    C = build_cues(T, P, S)
    MX = mix_all(T, S, MUS, P)
    write_outputs(T, C, MX)
    run_checks(T, C, MX, P, S)
    alignment_energy_check(T)
    band_snr(T, MX)
    centroid_track(MX, T)
    paths = spectrograms(T, MX, C)
    log('spectrograms: ' + ', '.join(paths))
    log('\ncues:')
    for c in C:
        log(f'  {c["id"]:20s} {c["t"]:8.3f}  {c["shot"]}  {lands_on(T, c)}')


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
