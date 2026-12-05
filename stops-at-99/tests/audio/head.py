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


def drop_t(k, fe):
    """meme drop start after shot index k"""
    return fe[SHOT_LAST[k]] + DROP_LEAD


# ---- payoff sounds at the ends of shots: shot index -> (cue id, fn(fs, fe) -> payoff time, required gap to cut)
PAYOFF = {
    0: ('s01_splat', lambda fs, fe: drop_t(0, fe) + CLIP['len'], 0.70),       # splat at drop1_end, then hold
    3: ('drop2_speech_end', lambda fs, fe: drop_t(3, fe) + CLIP['speech_end'], 0.25),   # cut ~0.25 s after
    5: ('s06_boing', lambda fs, fe: drop_t(5, fe) + CLIP['len'], 0.50),       # boing at drop3_end, hold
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
                      'speech_end': t0 + CLIP['speech_end'],
                      'words': [(t0 + s, t0 + e) for s, e in CLIP['words']]})
    return dict(AL=AL, W=W, fs=fs, fe=fe, edits=edits, glog=glog, extra=extra, starts=starts, END=END,
                freeze=freeze, shots=shots, voice=ys, tight=y, flags=flags, arows=arows, lead_cut=lead_cut,
                drops=drops, speed_lags=lags)


def verify_speed_onsets(T):
    """energy onsets of the shot-first and punch words on the SPED file vs the predicted fs"""
    db = env_db(T['voice'], 240)
    out = []
    for i in sorted(set(SHOT_FIRST + list(PUNCH))):
        f = int(T['fs'][i] * 200)
        a = max(0, f - 16)
        seg = db[a:f + 16]
        j = np.where(seg > -42)[0]
        on = (a + j[0]) / 200 if len(j) else float('nan')
        out.append((WORDS[i][0], round(T['fs'][i], 3), round(on - T['fs'][i], 3)))
    log('sped-file onset check (word, predicted, energy onset - predicted; window +-80 ms): ' + str(out))
    return out

