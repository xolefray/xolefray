#!/usr/bin/env python3
""""In This Town, Everything Stops at 99%" -- complete audio build.

narration_raw.mp3 (one take, only the 8 [MILO VO] paragraphs) -> paragraph-wise pocketsphinx alignment, pause
tightening on the original-speed take, 1.15x speed WITH PITCH PRESERVED (ffmpeg atempo), three meme drops of
src/ahh-almost-pt2.mp3 (unmodified speed/pitch, trailing near-silence trimmed), synthesised SFX + music (the
series' palette/moods ported from the previous film's build, which ported film 6; new sounds only where nothing
fitted), ducking/carving mix, master, and the timing contract for the picture
(words.json / cuts.json / cues.json / meme_env.json / SHOTLIST.md).

    python3 <project root>/audio/build/build.py            # full rebuild (alignment cached in audio/work)
    python3 <project root>/audio/build/build.py --realign  # also redo the alignment
    python3 <project root>/audio/build/build.py --timeline # alignment + timeline only

Everything is synthesised with numpy/scipy (no samples except the supplied meme clip, no network). Work files
live in audio/work.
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
SPEED = 1.15                                # "Adam at 1.15x speed": atempo (pitch preserved)
FPS = 30
CLIP_SRC = ROOT + '/src/ahh-almost-pt2.mp3'
DROP_AFTER = (0, 3, 5)                      # meme drops at the ends of S01, S04, S06
DROP_LEAD = 0.065                           # clip starts this long after the last VO word ends (interruption)
rng = np.random.default_rng(2026)          # film 6's seed (its sounds draw from this global generator)


def log(*a):
    print(*a, flush=True)


# =====================================================================================================
# 0. SCRIPT (BIBLE_99 section 4, only the [MILO VO] paragraphs), tokens, shots
# =====================================================================================================
COMPOUND = {}        # joined norm word -> parts (hyphenated words and the year), pronounced as the parts


def read_script():
    txt = open(BRIEFS + '/BIBLE_99.md', encoding='utf-8').read()
    s = txt.split('```text')[1].split('```')[0].strip()
    paras = []
    for p in s.split('\n\n'):
        p = p.strip()
        if 'ON-SCREEN' in p:
            continue                                   # meme lines are not in the take
        paras.append(re.sub(r'^\[MILO VO\]:\s*', '', p))
    assert len(paras) == 8, len(paras)
    return paras


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace('’', "'").replace('-', '')).strip("'")


def tokenize(p):
    """-> list of (display_word, norm_word, trailing_punct)."""
    p = p.replace('—', '— ').replace('...', '... ')
    out = []
    for raw in p.split():
        raw = raw.replace('’', "'").replace('“', '"').replace('”', '"')
        core = re.sub(r'^[^A-Za-z0-9]+', '', raw)
        m = re.match(r'^(\d{4})(.*)$', core)
        if m:                                          # the take says "2021" as "twenty twenty-one" (free ASR)
            assert m.group(1) == '2021'
            COMPOUND['twentytwentyone'] = ['twenty', 'twenty', 'one']
            out.append(('2021', 'twentytwentyone', m.group(2)))
            continue
        n = norm(raw)
        if not n:
            continue
        disp = re.sub(r"[^A-Za-z'\-]", '', core).strip("'-")
        m = re.match(r"[A-Za-z'\-]+", core)
        tail = core[m.end():] if m else ''
        if '-' in disp:
            COMPOUND[n] = [norm(x) for x in disp.split('-')]
        out.append((disp, n, tail))
    return out


PARAS = read_script()            # 8 alignment segments (the take's paragraphs)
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
# 10 shots: paragraph 7 splits at "Five seconds later,", paragraph 8 at "every vending machine"
_I7 = [i for i in range(PARA_FIRST[6], PARA_LAST[6] + 1) if NW[i] == 'five'][0]
_I9 = [i for i in range(PARA_FIRST[7], PARA_LAST[7]) if NW[i] == 'every' and NW[i + 1] == 'vending'][0]
SHOT_OF = []
for i in range(NWORD):
    p = PARA_OF[i]
    SHOT_OF.append(p if p < 6 else (6 if i < _I7 else 7) if p == 6 else (8 if i < _I9 else 9))
NSHOT = 10
SHOT_FIRST = [SHOT_OF.index(k) for k in range(NSHOT)]
SHOT_LAST = [len(SHOT_OF) - 1 - SHOT_OF[::-1].index(k) for k in range(NSHOT)]
SHOT_IDS = ['S%02d' % (k + 1) for k in range(NSHOT)]
_p7a, _p7b = PARAS[6].split(' Five seconds later, ')
_p8a, _p8b = PARAS[7].split('—every vending machine')
SHOT_LINE = PARAS[:6] + [_p7a, 'Five seconds later, ' + _p7b, _p8a + '—', 'every vending machine' + _p8b]
assert len(SHOT_LINE) == NSHOT

# =====================================================================================================
# 1. DECODE + FORCED ALIGNMENT (pocketsphinx, paragraph by paragraph)
# =====================================================================================================
EXTRA_DICT = {
    # pinned so a dictionary change cannot break the build; chomped / dunking are not in cmudict
    'milo': 'M AY L OW', 'kevin': 'K EH V IH N', 'lego': 'L EH G OW', 'grandma': 'G R AE N D M AA',
    'jordan': 'JH AO R D AH N', 'lightweight': 'L AY T W EY T', 'chomped': 'CH AA M P T',
    'dunking': 'D AH NG K IH NG', 'neighbor': 'N EY B ER',
}


def decode():
    if not os.path.exists(TMP + '/narr48.wav'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ROOT + '/narration_raw.mp3', '-ar', '48000',
                        '-ac', '1', '-c:a', 'pcm_f32le', TMP + '/narr48.wav'], check=True)
    if not os.path.exists(TMP + '/narr16.wav'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ROOT + '/narration_raw.mp3', '-ar', '16000',
                        '-ac', '1', '-c:a', 'pcm_s16le', TMP + '/narr16.wav'], check=True)
    if not os.path.exists(TMP + '/meme48.wav'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', CLIP_SRC, '-ar', '48000', '-ac', '2',
                        '-c:a', 'pcm_f32le', TMP + '/meme48.wav'], check=True)
    if not os.path.exists(TMP + '/meme16.wav'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', CLIP_SRC, '-ar', '16000', '-ac', '1',
                        '-c:a', 'pcm_s16le', TMP + '/meme16.wav'], check=True)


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
    for w in sorted(set(NW) | set(COMPOUND)):
        if d.lookup_word(w) is None:
            parts = COMPOUND.get(w)
            assert parts, f'no pronunciation for "{w}"'
            ph = ' '.join(EXTRA_DICT.get(p) or d.lookup_word(p) for p in parts)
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
        c = json.load(open(cache))
        if [w['w'] for w in c['words']] == NW:
            return c
    x16, _ = sf.read(TMP + '/narr16.wav', dtype='int16')
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    dur = len(x16) / 16000
    # pass A: global alignment, only used to locate the 7 paragraph gaps (= the long pauses)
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
        # pause to this word: start after the run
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
    # repair: a word whose 40 ms onset is quiet (< -42 dB), or with speech energy in the gap before it, starts at
    # the first frame > -35 dB after the first dip (< -45 dB) following the previous word's end (e.g. "exploded"
    # aligned at its p-closure, "and" given a breath); only moves within -0.40 .. +0.15 s
    db10 = env_db(x48)
    repairs = []
    for i in range(1, NWORD):
        s, pe = res[i][0], res[i - 1][1]
        f = int(round(s * 200))
        quiet = db5[f:f + 8].max() < -42
        gap = s - pe > 0.04 and db10[int(pe * 100) + 1:int(s * 100)].max(initial=-200) > -35
        if not (quiet or gap):
            continue
        j = int(pe * 200)
        while j < len(db5) and db5[j] >= -45 and j < int((s + 0.15) * 200):
            j += 1
        while j < len(db5) and db5[j] <= -35 and j < int((s + 0.15) * 200):
            j += 1
        new = j / 200
        if -0.40 <= new - s <= 0.15 and abs(new - s) > 0.03 and new < res[i][1] - 0.08 \
                and db5[j:j + 6].max() > -30:
            repairs.append((NW[i], round(s, 3), round(new, 3)))
            res[i][0] = new
            j = int(res[i - 1][1] * 200)                   # the previous word keeps its tail (e.g. the s of "curse")
            while j < int((new - 0.01) * 200) and db5[j] > -45:
                j += 1
            res[i - 1][1] = max(res[i - 1][1], j / 200)
    log(f'onset repairs (word, aligned, repaired): {repairs}')
    out = {'bnd': bnd, 'method': method, 'hyps': hyps, 'repairs': repairs,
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
        log(f'-- P{k + 1} [{AL["method"][k]}] audio {ls:.2f}-{le:.2f}  first "{W[i0]["w"]}" {W[i0]["s"]:.2f} '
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
        rows.append(('P%d' % (k + 1), AL['method'][k], i1 - i0 + 1, round(W[i0]['s'] - ls, 2),
                     round(W[i1]['e'] - le, 2), nfl))
    log('\nalignment verification table: para | method | words | first-onset vs energy onset | last-offset vs '
        'energy offset | flagged words')
    for r in rows:
        log('   %s | %s | %d | %+.2f | %+.2f | %d' % r)
    log(f'alignment flags: {len(flags)} {flags}')
    return flags, rows


# =====================================================================================================
# 1b. THE MEME CLIP: word timing inside the clip, trim, mouth envelope
# =====================================================================================================
CLIP_WORDS = ['AH!', 'ALMOST,', 'ALMOST,', 'ALMOST!']
CLIP = {}


def load_clip():
    """-> CLIP dict: x (stereo, trailing near-silence trimmed with a 50 ms fade, start intact), len, words
    [(s, e)] in clip time, speech_end, method, env (mouth 0..1 at 5 ms hop in clip time)."""
    x, sr = sf.read(TMP + '/meme48.wav', dtype='float64')
    assert sr == SR and x.ndim == 2
    x16, _ = sf.read(TMP + '/meme16.wav', dtype='int16')
    m = x.mean(1)
    band = sosfilt(butter(4, [250, 3500], btype='band', fs=SR, output='sos'), m)
    db = env_db(band, 480)                       # 10 ms
    hi = np.percentile(db, 92)
    thr = hi - 11.0                              # speech frames (the clip has a constant bed ~13 dB under the yell)
    method = 'sphinx'
    try:
        d = make_decoder()
        d.set_align_text('ah almost almost almost')
        d.start_utt()
        d.process_raw(x16.tobytes(), full_utt=True)
        d.end_utt()
        on = [s.start_frame / 100 for s in d.seg() if s.word in ('ah', 'almost')]
        assert len(on) == 4
    except Exception:                            # noqa
        method = 'energy'
        loud = db > thr
        runs, k = [], 0
        while k < len(loud):
            if loud[k]:
                j = k
                while j < len(loud) and (loud[j] or loud[j:j + 10].any()):
                    j += 1
                if j - k > 15:
                    runs.append(k / 100)
                k = j
            else:
                k += 1
        on = runs[-4:]
    # refine onsets: first speech frame at/after (sphinx onset - 60 ms)
    ons = []
    for t in on:
        f = max(0, int(t * 100) - 6)
        while db[f] < thr:
            f += 1
        ons.append(f / 100)
    words = []
    for j in range(4):
        lim = int(ons[j + 1] * 100) - 2 if j < 3 else min(len(db) - 1, int(ons[j] * 100) + 90)
        f = lim
        while f > int(ons[j] * 100) and db[f] < thr:
            f -= 1
        words.append((ons[j], (f + 1) / 100))
    speech_end = words[-1][1]
    L = speech_end + 0.10
    n = nsamp(L)
    y = x[:n].copy()
    fo = nsamp(0.05)
    y[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo)))[:, None]
    fi = nsamp(0.003)                            # 3 ms de-click only (the clip starts on a noise bed)
    y[:fi] *= np.linspace(0, 1, fi)[:, None]
    # mouth envelope: speech-band loudness, 5 ms hop, ~35 ms smoothing, normalised so syllables hit ~1 and
    # the gaps between words fall to ~0.1
    e5 = np.sqrt(uniform_filter1d(band ** 2, nsamp(0.035)))[::240]
    e5 = 20 * np.log10(e5 + 1e-9)
    tt5 = np.arange(len(e5)) * 0.005
    inw = np.zeros(len(e5), bool)
    for s, e in words:
        inw |= (tt5 >= s) & (tt5 < e)
    top = np.percentile(e5[inw], 80)
    gaps = np.zeros(len(e5), bool)
    for j in range(3):
        gaps |= (tt5 >= words[j][1] + 0.02) & (tt5 < words[j + 1][0] - 0.02)
    floor = np.percentile(e5[gaps], 30) if gaps.sum() > 3 else top - 14
    v = np.clip((e5 - floor) / (top - floor), 0, 1)
    env = 0.1 + 0.9 * v
    pre = tt5 < words[0][0] - 0.03
    env[pre] = 0.5 * env[pre]                   # sound before the AH (gasp / bed): small mouth only
    post = tt5 > speech_end
    env[post] *= np.exp(-(tt5[post] - speech_end) / 0.03)
    env[tt5 >= L] = 0.0
    rms = np.sqrt(np.mean(y[nsamp(words[0][0]):nsamp(speech_end)] ** 2))
    CLIP.update(x=y, len=n / SR, words=words, speech_end=speech_end, method=method, env=env, env_hop=0.005,
                thr=thr, raw_len=len(x) / SR, rms=rms)
    log(f'\nMEME CLIP: raw {len(x) / SR:.3f} s, trimmed to {n / SR:.3f} s (speech end {speech_end:.3f} + 0.10, '
        f'50 ms fade); words [{method}]: ' +
        ', '.join(f'{CLIP_WORDS[j]} {s:.2f}-{e:.2f}' for j, (s, e) in enumerate(words)) +
        f'; mouth env floor {floor:.1f} dB top {top:.1f} dB')
    return CLIP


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


def parse_beats():
    """DIRECTION.md: '- **b<k>** "quoted narration" — ...' (no quote = the shot's first word)."""
    txt = open(BRIEFS + '/DIRECTION.md', encoding='utf-8').read()
    parts = re.split(r'\n### S(\d\d) ', txt)
    beats = {}
    for j in range(1, len(parts), 2):
        k = int(parts[j]) - 1
        body = parts[j + 1].split('\n## ')[0]
        lst = []
        for m in re.finditer(r'^- \*\*b(\d+)\*\*(?: "(.*?)")?', body, re.M):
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
BEAT_START = set()
for _k in range(NSHOT):
    for _b, _idx, _q in BEATS[_k]:
        if _b > 1:
            BEAT_START.add(_idx)
        for _j in range(_idx, SHOT_LAST[_k] + 1):
            BEAT_OF[_j] = _b


def beat_t(fs, k, b):
    return fs[BEATS[k][b - 1][1]]


# named comedic beats: pause (final-timeline seconds) BEFORE these words
I_COLLAPSED = find_seq(['i', 'collapsed'])
I_ONEHUNDRED = SHOT_FIRST[8]
I_BOTH = find_seq(['and', 'both', 'of', 'his', 'arms'])
PUNCH = {I_COLLAPSED: 0.24, I_ONEHUNDRED: 0.24, I_BOTH: 0.24}
GAP = {'in': 0.07, 'sent': 0.13, 'beat': 0.16, 'shot': 0.20}


def boundary_class(i):
    """gap between word i and i+1 -> (kind, final target seconds)"""
    if (i + 1) in PUNCH:
        return 'punch', PUNCH[i + 1]
    if SHOT_OF[i + 1] != SHOT_OF[i]:
        return 'shot', GAP['shot']
    if (i + 1) in BEAT_START:
        return 'beat', GAP['beat']
    tail = WORDS[i][2]
    if re.search(r'[.?!—]', tail):
        return 'sent', GAP['sent']
    return 'in', GAP['in']


def silence_runs(db, a, b, th=-44.0, minlen=4):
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


# v2 (Brian): the fail comes FIRST (cake splats / ball pops out), THEN the clip plays as the reaction.
DROP_PRE = {0: 0.65, 3: 0.0, 5: 0.15}       # event -> clip start (S01: 0.55 s fall + 0.10; S06: boing + 0.15)
S01_FALL = 0.55                             # cake starts tipping at event_t, splat this long after


def event_t(k, fe):
    """the moment the narrator is cut off after shot index k (old drop start): cake tips / ball pops out"""
    return fe[SHOT_LAST[k]] + DROP_LEAD


def drop_t(k, fe):
    """meme drop (clip) start after shot index k"""
    return event_t(k, fe) + DROP_PRE[k]


# ---- payoff sounds at the ends of shots: shot index -> (cue id, fn(fs, fe) -> payoff time, required gap to cut)
PAYOFF = {
    0: ('drop1_clip_end', lambda fs, fe: drop_t(0, fe) + CLIP['len'], 0.35),  # clip end -> cut (same cut as v1)
    3: ('drop2_speech_end', lambda fs, fe: drop_t(3, fe) + CLIP['speech_end'], 0.25),   # cut ~0.25 s after
    5: ('drop3_clip_end', lambda fs, fe: drop_t(5, fe) + CLIP['len'], 0.35),  # clip end -> cut (same cut as v1)
    6: ('s07_thud', lambda fs, fe: fe[I_COLLAPSED + 1] + 0.02, 0.70),         # thud, Milo dead still
    7: ('s08_backboard', lambda fs, fe: fe[ws('backboard', 7)], 0.70),        # shatter + bar 100% hold
}


def stage_timeline(realign=False):
    decode()
    load_clip()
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
    # ---- 1.15x, pitch preserved (atempo); never re-aligned: word times are the tight times / 1.15 ----
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', TMP + '/tight48.wav', '-af', f'atempo={SPEED}',
                    '-ar', '48000', '-c:a', 'pcm_f32le', TMP + '/speed48.wav'], check=True)
    ys, _ = sf.read(TMP + '/speed48.wav', dtype='float64')
    log(f'\nspeed-up (atempo {SPEED}): ffmpeg len {len(ys)} vs expected {len(y) / SPEED:.0f} samples')
    # global lag check: 5 ms energy envelopes, tight envelope resampled by 1/SPEED vs the sped envelope
    e_t = env_db(y, 240)
    e_s = env_db(ys, 240)
    tq = np.arange(len(e_s)) * 0.005
    e_ti = np.interp(tq * SPEED, np.arange(len(e_t)) * 0.005, e_t)
    lags = []
    for c0 in np.arange(2.0, len(ys) / SR - 6, 8.0):
        a, b = int(c0 * 200), int((c0 + 4) * 200)
        A, B_ = np.maximum(e_s[a:b], -60), np.maximum(e_ti[a:b], -60)
        best = max(range(-8, 9), key=lambda L_: np.dot(A - A.mean(), np.roll(B_, L_) - B_.mean()))
        lags.append(best * 5)
    log(f'speed-up time map: envelope lag sped vs tight/1.15 per 8 s chunk (ms): {lags}')
    shots = [{'id': SHOT_IDS[k], 'start': starts[k], 'end': starts[k + 1] if k < NSHOT - 1 else END,
              'line': SHOT_LINE[k]} for k in range(NSHOT)]
    drops = []
    for j, k in enumerate(DROP_AFTER):
        t0 = drop_t(k, fe)
        drops.append({'id': f'drop{j + 1}', 'k': j + 1, 'shot': k, 'start': t0, 'end': t0 + CLIP['len'],
                      'mute': event_t(k, fe),
                      'speech_end': t0 + CLIP['speech_end'],
                      'words': [(t0 + s, t0 + e) for s, e in CLIP['words']]})
    return dict(AL=AL, W=W, fs=fs, fe=fe, edits=edits, glog=glog, extra=extra, starts=starts, END=END,
                freeze=freeze, shots=shots, voice=ys, tight=y, flags=flags, arows=arows, lead_cut=lead_cut,
                drops=drops, speed_lags=lags)


def verify_speed_onsets(T):
    """energy onsets on the SPED file vs the predicted fs (= tight time / 1.15), for every word that follows a
    clean silence (>= 80 ms below -50 dB before it), so the onset is measurable"""
    db = env_db(T['voice'], 240)
    out = []
    for i in range(NWORD):
        f = int(T['fs'][i] * 200)
        if f < 40 or db[f - 30:f - 8].max() > -50:
            continue
        f = int(T['fs'][i] * 200)
        a = max(0, f - 16)
        seg = db[a:f + 16]
        j = np.where(seg > -42)[0]
        on = (a + j[0]) / 200 if len(j) else float('nan')
        out.append((WORDS[i][0], round(T['fs'][i], 3), round(float(on - T['fs'][i]), 3)))
    dv = np.array([o[2] for o in out if o[2] == o[2]])
    log(f'sped-file onset check on {len(out)} words after silence (energy onset > -42 dB minus predicted): '
        f'mean {dv.mean() * 1000:+.1f} ms, max |d| {np.abs(dv).max() * 1000:.1f} ms, '
        f'{int(np.sum(np.abs(dv) > 0.03))} beyond 30 ms: {[o for o in out if not abs(o[2]) <= 0.03]}')
    return out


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


# =====================================================================================================
# 6a. FILM 6 SOUNDS that lived inline in film 6's make_sfx(): bodies copied VERBATIM (only wrapped in a function,
#     `D[...] =` turned into `return`, and film-6 timeline lengths turned into a parameter where noted)
# =====================================================================================================
def f6_s01_whoosh():
    d = 1.6
    t = tt(d)
    w = noise_sweep(d, 350, 2600, q=1.2, curve=0.8) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.2
    w += 0.25 * noise_sweep(d, 180, 700, q=0.8) * np.sin(np.pi * np.clip(t / d, 0, 1))
    shimmer = np.sin(osc_phase(520 * 2 ** (1.2 * t / d))) * 0.08 * np.sin(np.pi * t / d) ** 2
    w = w * np.minimum(1, t / 0.12) + shimmer       # starts on sample 0, 120 ms swell (no click)
    return stereo_reverb(pan_st(peaknorm(w), np.linspace(-0.6, 0.6, len(w))), 0.8, 0.25)


def coin(f1, f2, gap=0.07, dur=0.9):
    o = np.zeros(nsamp(dur))
    add_at(o, bell(f1, 0.2, 0.05, ratios=(1, 2, 3), amps=(1, .3, .15)), 0)
    add_at(o, bell(f2, dur - gap, 0.28, ratios=(1, 2, 3, 4.2), amps=(1, .35, .2, .1)), gap)
    return o


def f6_s02_diamonds():
    c = np.zeros((nsamp(1.2), 2))
    for k, f in enumerate([1568, 1976, 2349, 3136]):
        add_at(c, pan_st(bell(f, 0.8, 0.25, ratios=(1, 2.01, 3.0), amps=(1, .3, .1)), -0.4 + 0.27 * k), k * 0.045, 0.8)
    c += 0.6 * pad_to(sparkle(0.9, 16, 5000, 11000, seed=12), len(c))
    return stereo_reverb(c, 1.0, 0.25)


def f6_s02_chests():
    c = pan_st(coin(784, 1175, 0.09, 1.1), 0.25)
    c += 0.7 * pad_to(sparkle(0.9, 14, 3000, 8000, seed=13), len(c))
    return stereo_reverb(c, 1.0, 0.25)


def f6_s02_up():
    t = tt(0.22)
    f = 320 * (1400 / 320) ** ((t / 0.16).clip(0, 1) ** 0.7)
    up = (np.sin(osc_phase(f)) + 0.25 * np.sin(2 * osc_phase(f))) * adsr(len(t), 0.004, 0.08)
    return reverb(peaknorm(up), 0.4, 0.15)


def f6_s02_down():
    t = tt(0.32)
    f = 1100 * (180 / 1100) ** ((t / 0.26).clip(0, 1) ** 1.3)
    dn = (np.sin(osc_phase(f)) + 0.2 * np.sin(2 * osc_phase(f))) * adsr(len(t), 0.004, 0.06)
    o = np.zeros(nsamp(0.7))
    add_at(o, dn, 0)
    add_at(o, thud(0.35, 140, 55, 0.08, 0.02, 0.5, 600, 1.4), 0.27, 1.0)
    return reverb(peaknorm(o), 0.4, 0.15)


def clank(base, seed):
    r = np.random.default_rng(seed)
    fr = [base * x for x in (1, 2.33, 3.71, 5.12, 6.9, 8.85)]
    m = modes(fr, [1, .8, .7, .5, .35, .2], [0.22, 0.15, 0.11, 0.08, 0.06, 0.04], 0.9, 0.01)
    o = 0.55 * m + 0.9 * thud(0.9, 120, 50, 0.12, 0.015, 0.6, 500, 2.0)
    o[:nsamp(0.006)] += 0.8 * click(0.006, 1500, 9000, 0.0015)
    return reverb(peaknorm(o * adsr(len(o), 0.0005, 0.1)), 0.5, 0.18)


def f6_s04_coinrain():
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
    return stereo_reverb(o * 0.6, 0.6, 0.2)


def f6_s04_chest():
    o = thud(0.5, 160, 90, 0.09, 0.02, 0.6, 900, 1.3)
    o += 0.5 * modes([240, 560, 910], [1, .6, .3], [0.07, 0.05, 0.03], 0.5)
    o[:nsamp(0.004)] += 0.3 * click(0.004, 800, 5000, 0.001)
    return reverb(peaknorm(o), 0.4, 0.15)


def f6_s05_sparkle():
    return stereo_reverb(sparkle(0.9, 22, 3500, 9500, seed=31), 1.2, 0.3)


def f6_s07_crunch():
    return rock_crunch(0.55, 72, slow=True)


def f6_s09_wind(d=2.0):
    """film 6 s09_wind (d = 2.0 there)"""
    t = tt(d)
    wnd = noise_sweep(d, 400, 1300, q=3.0, curve=1.0) * np.sin(np.pi * t / d) ** 1.5
    wnd += 0.4 * noise_sweep(d, 900, 500, q=4.0) * np.sin(np.pi * t / d) ** 2
    return pan_st(peaknorm(wnd), np.linspace(-0.5, 0.5, len(t)))


def f6_s10_shimmer(d):
    """film 6 s10_shimmer (d = time to the next beat there, min 1.5 s)"""
    t = tt(d)
    sh = np.zeros(len(t))
    for k in range(9):
        f0 = 300 * 2 ** (k * 0.5)
        sh += np.sin(osc_phase(f0 * 2 ** (1.5 * t / d))) * (0.5 + 0.5 * np.sin(2 * np.pi * (3 + k) * t)) / (1 + k * .3)
    sh += 0.3 * noise_sweep(d, 1500, 8000, q=2, curve=1)
    sh *= (t / d) ** 1.5 * adsr(len(t), 0.2, 0.15)
    return stereo_reverb(pan_st(peaknorm(sh), np.sin(2 * np.pi * 0.5 * t) * 0.5), 1.5, 0.35)


def f6_s10_chaching():
    o = np.zeros(nsamp(1.2))
    add_at(o, grains(0.06, 1200, 800, 5000, seed=101) * 1.2, 0.0)            # "cha" (drawer slam)
    add_at(o, thud(0.15, 200, 120, 0.04, 0.01, 0.3, 900), 0.0, 0.4)
    for f, a in [(2637, 0.6), (3951, 0.5), (5274, 1.0)]:
        add_at(o, bell(f, 0.8, 0.22, ratios=(1, 2.0, 3.0), amps=(1, .25, .1)), 0.11, a)
    st = stereo_reverb(peaknorm(o), 0.8, 0.2)
    return st + 0.5 * pad_to(sparkle(0.7, 12, 4000, 9000, seed=102), len(st))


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


def f6_s13_grab():
    return stereo_reverb(sparkle(0.7, 14, 3000, 8000, seed=131), 1.0, 0.25)


def f6_s13_snatch():
    t = tt(0.22)
    return pan_st(peaknorm(noise_sweep(0.22, 1500, 6000, q=1.5) * np.sin(np.pi * t / 0.22) ** 2),
                  np.linspace(0.5, -0.5, len(t)))


def f6_s14_plod(nsteps):
    """film 6 s14_plod (nsteps from the beat length there)"""
    o = np.zeros(nsamp(0.42 * nsteps + 0.4))
    for k in range(nsteps):
        st = thud(0.25, 150 + 15 * (k % 2), 90, 0.05, 0.01, 0.7, 700, 1.2)
        add_at(o, st, k * 0.42, 0.9 - 0.04 * k)
    return reverb(peaknorm(o), 0.3, 0.1)


def f6_s15_ding():
    o = np.zeros((nsamp(2.2), 2))
    for k, (f, pn) in enumerate([(2349, -0.2), (3520, 0.3), (4699, 0.0)]):
        add_at(o, pan_st(bell(f, 1.6, 0.6, ratios=(1, 2.0, 3.0), amps=(1, .3, .1)), pn), k * 0.04, 1 - 0.25 * k)
    o += 0.6 * pad_to(sparkle(1.0, 18, 4000, 10000, seed=151), len(o))
    return stereo_reverb(o, 1.8, 0.35, 7000, 0.02)


# =====================================================================================================
# 6b. LAYERS built from film-6 functions, and NEW sounds (only where film 6 had nothing), same layered style
# =====================================================================================================
def pickaxe_clink(base, seed, wood=0.5):
    """film 6 clank() (metal modes + thud + click) + film 6 s04_chest wood knock: pickaxe into a wooden chest"""
    m = clank(base, seed)
    w = f6_s04_chest()
    n = max(len(m), len(w))
    return pad_to(m, n) + wood * pad_to(w, n)


def squad_clink():
    """four pickaxes in sync: four film-6 clanks a few ms apart + chest wood = one heavy CLINK"""
    o = np.zeros((nsamp(1.4), 2))
    for k, (b, dt, pn) in enumerate([(205, 0.0, -0.5), (188, 0.006, 0.5), (221, 0.011, -0.2), (196, 0.017, 0.2)]):
        add_at(o, pan_st(clank(b, 40 + k), pn), dt, 1.0)
    add_at(o, pan_st(f6_s04_chest(), 0), 0.0, 1.6)
    return o


def chest_smash(base, seed):
    """film 6 clank + s04_chest (louder wood) + film 6 s12_flop: lid bursting open, empty"""
    o = pan_st(pickaxe_clink(base, seed, 1.0), 0.0)
    add_at(o, pan_st(f6_s12_flop(), 0.0), 0.05, 0.5)
    return o


def crash():
    """NEW layered building collapse: film 6 thunder() crack/rumble + film 6 lawn_thud() + new rubble grains +
    film 6 clank girders"""
    o = np.zeros((nsamp(3.2), 2))
    add_at(o, thunder(2.4), 0.0, 0.8)
    add_at(o, lawn_thud(), 0.0, 1.0)
    r = np.random.default_rng(301)
    rub = grains(2.2, 900, 300, 6000, (0.002, 0.012), lambda u: np.exp(-2.2 * u) * (0.5 + 0.5 * np.sin(9 * u) ** 2),
                 302, body=0.9)
    add_at(o, pan_st(rub, 0.0), 0.05, 0.9)
    for k in range(9):                       # big blocky chunks landing
        add_at(o, pan_st(thud(0.5, r.uniform(90, 160), 40, 0.12, 0.02, 0.8, 500, 2.0), r.uniform(-0.7, 0.7)),
               0.15 + r.uniform(0, 1.6), r.uniform(0.3, 0.8))
    add_at(o, pan_st(clank(140, 303), -0.3), 0.25, 0.5)
    o = np.tanh(1.4 * o / np.max(np.abs(o)))
    return stereo_reverb(o, 1.4, 0.3, 4000)


def chest_rain(d, seed=311):
    """chests thudding onto the street: film 6 s04_chest at random times + film 6 s04_coinrain glitter"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 0.8), 2))
    ch = f6_s04_chest()
    t = 0.0
    while t < d:
        add_at(o, pan_st(ch, r.uniform(-0.8, 0.8)), t, r.uniform(0.4, 1.0) * (1 - 0.4 * t / d))
        t += r.uniform(0.11, 0.3)
    add_at(o, f6_s04_coinrain(), 0.1, 0.35)
    return o


def marker_scribble(d=0.75, seed=321):
    """NEW: frantic felt marker on cork/paper: fast stroke bursts (band noise) + squeaks"""
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(d + 0.2))
    t = 0.0
    while t < d:
        sd = r.uniform(0.05, 0.11)
        tq = tt(sd)
        nz = r.standard_normal(len(tq))
        s = bp(nz, 2500, 7000) * 0.6 + bp(nz, 700, 1600) * 0.35
        f = r.uniform(2200, 3400) * (1 + 0.15 * np.sin(np.pi * tq / sd))
        s += 0.25 * np.sin(osc_phase(f)) * (r.uniform() < 0.6)
        s *= np.sin(np.pi * tq / sd) ** 0.7
        add_at(o, s, t, r.uniform(0.6, 1.0))
        t += sd + r.uniform(0.005, 0.03)
    add_at(o, click(0.004, 1500, 8000, 0.001), 0.0, 0.8)     # marker tip tap
    return stereo_reverb(pan_st(peaknorm(o), 0.15), 0.4, 0.12)


def sad_trombone():
    """NEW: wah-wah-wah-waaah, built with film 6 brass(): G3 F#3 F3 E3 with a plunger-mute 'wah' filter"""
    notes = [(0.0, 0.30, 55), (0.36, 0.30, 54), (0.72, 0.30, 53), (1.08, 0.95, 52)]
    o = np.zeros(nsamp(2.4))
    for t0, du, m in notes:
        n = nsamp(du + 0.1)
        env = adsr(n, 0.04, 0.12)
        s = brass(mtof(m), du + 0.1, env, nh=14, vib=0.02 if du > 0.5 else 0.004, scoop=0.03, bright=1.0)
        tq = tt(du + 0.1)
        # plunger mute: closed -> open -> closed on each note (wobbling on the last)
        op = np.sin(np.pi * np.clip(tq / (du + 0.05), 0, 1)) if du < 0.5 else 0.5 + 0.5 * np.sin(2 * np.pi * 5 * tq)
        s = lp(s, 700) * (1 - 0.6 * op) + s * 0.6 * op
        add_at(o, s, t0)
    return stereo_reverb(pan_st(peaknorm(o), 0.1), 0.9, 0.22)


def door_slam():
    """film 6 s12_thunk (heavy thud + modes) + film 6 clank for the latch + film 6 creak rattle"""
    o = pan_st(f6_s12_thunk(), 0.15)
    o = pad_to(o, nsamp(1.4))
    add_at(o, pan_st(clank(420, 331), 0.2), 0.0, 0.25)
    return o


def counter_tickup(d=0.9):
    """NEW: tally counter rolling up fast: accelerating mechanical ticks with rising pitch blips"""
    o = np.zeros(nsamp(d + 0.4))
    t, k = 0.0, 0
    while t < d:
        u = t / d
        f = 1300 + 1500 * u
        tq = tt(0.03)
        b = np.sin(osc_phase(np.full(len(tq), f))) * np.exp(-tq / 0.008)
        b[:nsamp(0.002)] += 0.6 * click(0.002, 2000, 9000, 0.0005)
        add_at(o, b, t, 0.6 + 0.4 * u)
        t += 0.07 - 0.045 * u
        k += 1
    for f, a in [(1760, 0.8), (2637, 0.5)]:          # tiny "done" ding
        add_at(o, bell(f, 0.4, 0.12, ratios=(1, 2.0, 3.0), amps=(1, .3, .1)), d, a)
    return stereo_reverb(pan_st(peaknorm(o), -0.1), 0.4, 0.12)


def clock_ticks(times):
    """NEW: urgent ticking countdown clock: tick/tock wood-block clicks (alternating pitch) at the given times"""
    end = times[-1] + 0.4
    o = np.zeros((nsamp(end), 2))
    for k, t0 in enumerate(times):
        f = 2400 if k % 2 == 0 else 1900
        m = modes([f, f * 1.51, f * 2.3], [1, .5, .25], [0.025, 0.015, 0.01], 0.12)
        m[:nsamp(0.002)] += 0.8 * click(0.002, 1500, 9000, 0.0005)
        m += 0.4 * thud(0.12, 300, 200, 0.02, 0.005, 0.3, 1500, 1.2)
        add_at(o, pan_st(m, 0.25 if k % 2 else -0.25), t0, 1.0)
    return stereo_reverb(o, 0.5, 0.15)


def leave_bloop():
    """party-leave: film 6 s02_up bloop + film 6 sparkle (teleport glitter) + a tiny zap"""
    o = pan_st(f6_s02_up(), 0.0)
    o = pad_to(o, nsamp(0.9))
    add_at(o, sparkle(0.35, 8, 5000, 11000, decay=0.3, seed=341), 0.04, 0.35)
    zap = bp(rng.standard_normal(nsamp(0.05)), 4000, 10000) * np.exp(-tt(0.05) / 0.01)
    add_at(o, pan_st(zap, 0), 0.0, 0.3)
    return o


def wind_bed(d, seed=351):
    """storm wind bed: film 6 s09_wind gusts (verbatim recipe, 2 s each) tiled every 0.8 s + a low rumble"""
    r = np.random.default_rng(seed)
    o = np.zeros((nsamp(d + 2.5), 2))
    t = -1.0
    while t < d:
        g = f6_s09_wind(2.0)
        if r.uniform() < 0.5:
            g = g[:, ::-1]
        add_at(o, g, t, r.uniform(0.6, 1.0))
        t += 0.8
    rum = lp(rng.standard_normal(len(o)), 160, 2) * 2.0
    o += pan_st(rum, 0.0) * 0.5
    o = o[:nsamp(d)]
    o *= adsr(len(o), 0.004, 0.05)[:, None]
    return o


def soft_bonk():
    """soft turtle bonk: film 6 bonk() softened (low-passed) + film 6 s12_flop body + lid rattle (film 6 s04_chest)"""
    b = bonk()
    b = lp(b, 2200, 2)
    o = pad_to(b, nsamp(0.9))
    add_at(o, pan_st(f6_s12_flop(), 0), 0.0, 0.6)
    add_at(o, pan_st(f6_s04_chest(), 0.1), 0.09, 0.25)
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


def phone_bzzt():
    """NEW blunt phone-error BZZT: gritty low square buzz (98 Hz + 196 Hz) with a click and a short dull error tone"""
    o = np.zeros(nsamp(0.9))
    d = 0.42
    t = tt(d)
    f = 98 * (1 + 0.01 * np.sin(2 * np.pi * 37 * t))
    s = bl_square(f, 30, 6000) * 0.8 + 0.4 * bl_saw(2 * f, 20, 6000)
    s = np.tanh(2.5 * s) * adsr(len(t), 0.004, 0.05)
    s = lp(s, 3500) + 0.5 * lp(s, 300)
    add_at(o, s, 0.0, 1.0)
    add_at(o, click(0.004, 1000, 8000, 0.001), 0.0, 1.0)
    tq = tt(0.25)
    er = (np.sin(osc_phase(np.full(len(tq), 233.0))) + 0.3 * np.sin(osc_phase(np.full(len(tq), 466.0)))) * \
        adsr(len(tq), 0.005, 0.08)
    add_at(o, er, 0.0, 0.35)
    return stereo_reverb(pan_st(peaknorm(o), 0.1), 0.4, 0.1)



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
        tk = 0.06 + r.uniform(0, 0.3)
        dq = r.uniform(0.04, 0.09)
        tq = tt(dq)
        pl = np.sin(osc_phase(r.uniform(180, 420) * (1 + 1.2 * tq / dq))) * np.sin(np.pi * tq / dq)
        add_at(o, pan_st(pl, r.uniform(-0.7, 0.7)), tk, r.uniform(0.15, 0.45) * (1 - 2 * tk))
    dr = grains(0.4, 160, 600, 4000, (0.004, 0.015), lambda u: np.exp(-4 * u), 422)
    add_at(o, pan_st(dr, 0.2), 0.04, 0.25)
    o = np.tanh(1.3 * o / np.max(np.abs(o)))
    o *= np.exp(-np.maximum(0, np.arange(len(o)) / SR - 0.35) / 0.08)[:, None]   # settles: dead still after
    return stereo_reverb(o, 0.4, 0.12)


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
        's01_bird': fs[ws('everything', 0)], 's01_inch': fs[ws('inch', 0)], 's01_fall': D[0]['mute'], 's01_splat': D[0]['mute'] + S01_FALL,
        's02_minds': fs[ws('minds', 1)], 's02_buzz': fs[ws('freeze', 1)], 's02_rattle': fs[ws('vending', 1)],
        's02_corner': fs[ws('corner', 1)], 's02_2021': fs[ws('twentytwentyone', 1)],
        's03_glitch': fs[ws('finish', 2)], 's03_hundred': fs[ws('hundred', 2)], 's03_breaks': fs[ws('breaks', 2)],
        's04_clink': fs[ws('drain', 3)], 's04_groan': fs[ws('benchpressing', 3)], 's04_days': fs[ws('four', 3)],
        's05_drop': fs[ws('drop', 4)], 's05_kick': fs[ws('kicked', 4)], 's05_crash': fs[ws('kicked', 4)] + 0.06,
        's05_whistle': fs[ws('walked', 4)],
        's06_three': fs[ws('threefoot', 5)], 's06_whoosh': fs[ws('leaped', 5)], 's06_slam': fe[ws('jordan', 5)],
        's06_boing': D[2]['mute'],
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
    S['creak_d2'] = creak(CLIP['len'] + 0.4)
    S['whirr'] = claw_whirr(max(0.6, ev['s05_drop'] - st[4] - 0.1))
    S['blip'] = sad_drop_blip()
    S['crash'] = glass_crash(False, 481)
    S['plush'] = plush_thumps()
    S['whistle'] = whistle_tune()
    S['slowmo'] = slowmo_whoosh(1.3)
    S['rimhit'] = rim_hit()
    S['rattle_rim'] = rim_rattle(max(0.6, D[2]['mute'] - beat_t(fs, 5, 3) + 0.1), 3.0, 12.0, 491)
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
    ring = i_pad([53, 57, 60, 65, 69], 2.6, 1.0, 2200, 0, 0.05, 1.2)
    tr.add(np.stack([ring, ring * 0.92], 1), t1, 0.22, 0, 0.4)


def music_gate(T, n):
    """1 everywhere except: 60 ms fade to 0 right before each drop, 0 until the next cut; 0 through S07"""
    st = T['starts']
    g = np.ones(n)
    for d in T['drops']:
        a, b = nsamp(d['mute'] - 0.06), nsamp(st[d['shot'] + 1])
        g[a:nsamp(d['mute'])] = np.minimum(g[a:nsamp(d['mute'])], np.linspace(1, 0, nsamp(d['mute']) - a))
        g[nsamp(d['mute']):b] = 0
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
    d1, d2, d3 = (d['mute'] for d in D)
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
    P.append(('sfx_s01_fall', 'whoosh_s', ev['s01_fall'] + 0.12, -12, 'pk', None))      # the cake goes over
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
          ('sfx_s05_whistle', 'whistle', ev['s05_whistle'], -18, 'pk', st[5])]
    P += [('sfx_s06_three', 'whoosh_s', ev['s06_three'] - 0.05, -16, 'pk', None),
          ('sfx_s06_whoosh', 'slowmo', ev['s06_whoosh'] - 0.15, -6, 'pk', None),
          ('sfx_s06_slam', 'rimhit', ev['s06_slam'], -5, 'pk', None),
          ('sfx_s06_rattle', 'rattle_rim', beat_t(fs, 5, 3), -9, 'pk', D[2]['mute'] + 0.06),
          ('sfx_s06_boing', 'boing', ev['s06_boing'], -3, 'pk', None),
          ('sfx_s06_dribble', 'dribble', ev['s06_boing'] + 0.83, -12, 'pk', None)]   # ball lands off-screen
    P += [('sfx_s07_thud', 'thud', ev['s07_thud'], -1, 'pk', None)]
    P += [('sfx_s08_plod', 'plod', st[7] + 0.1, -16, 'pk', None),
          ('sfx_s08_chomp', 'chomp', ev['s08_chomp'], -3, 'pk', None),
          ('sfx_s08_flight', 'slowmo', beat_t(fs, 7, 2) - 0.1, -9, 'pk', None),
          ('sfx_s08_slam', 'slam', ev['s08_slam'], -1, 'pk', None),
          ('sfx_s08_crunch', 'crunch', ev['s08_crunch'], -1, 'pk', None),
          ('sfx_s08_bar100', 'sparkle', ev['s08_crunch'] + 0.06, -11, 'pk', None),
          ('sfx_s08_rollout', 'dribble', T['PAY']['s08_backboard'] + 0.08, -15, 'pk', st[8])]
    P += [('sfx_s09_ding', 'ding', ev['s09_ding'], -2, 'pk', None),
          ('sfx_s09_shatter', 'shatter', ev['s09_shatter'], -1, 'pk', None),
          ('sfx_s09_zoomout', 'whoosh_big', ev['s09_shatter'] + 0.05, -10, 'pk', None)]
    P += [('sfx_s10_boom', 'boom', ev['s10_boom'], -1, 'pk', None),
          ('sfx_s10_chips', 'chips', ev['s10_boom'] + 0.15, -7, 'pk', None),
          ('sfx_s10_achoo', 'achoo', ev['s10_achoo'], -7, 'pk', None),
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
        c['t'] = round(c['t'], 6 if c['kind'] == 'cut' else 3)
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
    return SHOT_IDS[max(k for k in range(NSHOT) if t >= st[k] - 1e-3)]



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
            for j in range(3, -1, -1):
                s, e = d['words'][j]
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
        if i < NWORD - 1 and fs[i + 1] - fe[i] > 0.07:          # +-20 ms atempo jitter allowed at both edges
            g = db[int(fe[i] * 200) + 4:int(fs[i + 1] * 200) - 4]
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
