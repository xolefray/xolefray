#!/usr/bin/env python3
""""Why does your leg fall asleep on the toilet?" (leg) -- complete audio build.

narration_raw.mp3 (ElevenLabs "Adam") -> segment-wise pocketsphinx alignment (one segment per shot = paragraph of
audio/narration.txt), pause tightening on the original-speed take, 1.3x speed-up WITHOUT pitch change (ffmpeg atempo),
27 ElevenLabs sound effects (audio/sfx_el/*.mp3: trimmed / faded / levelled here), NO music, carving/ducking mix,
-14 LUFS master, and the timing contract for the picture (words.json / cuts.json / cues.json / SHOTLIST.md).
Adapted from ref/freeze/audio_build.py (brain-freeze film).

    python3 <project root>/audio/build/build.py            # full rebuild (alignment cached in audio/work)
    python3 <project root>/audio/build/build.py --realign  # also redo the alignment
    python3 <project root>/audio/build/build.py --timeline # alignment + timeline only

No network. Work files live in audio/work (gitignored). Outputs: audio/final_mix.wav (render_film.py mux input),
audio/final_mix.m4a (AAC 192k), words.json, cuts.json, cues.json, SHOTLIST.md.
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
    'fucking': 'F AH K IH NG', 'nyquil': 'N AY K W IH L', 'straightup': 'S T R EY T AH P',
    'fourminute': 'F AO R M IH N AH T', 'amalias': 'EY EH M',
}
ALIAS = {'am': 'amalias'}          # "A.M." is spelled out; the dictionary's "am" is AE M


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
    d.set_align_text(' '.join(ALIAS.get(w, w) for w in words))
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


def fix_breath_onsets(AL):
    """vowel-initial word whose first 80 % holds a >= 80 ms run below -40 dB (5 ms env) followed by a >= 15 dB rise:
    the aligner gave a breath / murmur to the word ("routine, [breath] and a restraining") -> onset after the run"""
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db5 = env_db(x48, 240)
    W = AL['words']
    moved = []
    for i, w in enumerate(W):
        if w['w'][0] not in 'aeiou':
            continue
        f0, f1 = int(round(w['s'] * 200)), int(min(w['s'] + 0.8 * (w['e'] - w['s']), w['e'] - 0.06) * 200)
        run, end = 0, None
        for j in range(f0, f1):
            run = run + 1 if db5[j] < -40 else 0
            if run >= 16 and j + 1 < len(db5) and db5[j + 1:j + 5].max() > db5[j] + 15:
                end = j + 1
        if end is not None:
            moved.append((w['w'], round(w['s'], 3), end / 200))
            w['s'] = end / 200
    log(f'breath-onset fixes (word, aligner onset, new onset): {moved}')
    AL['breath_fixes'] = moved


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


# ---- beats (briefs/DIRECTION.md): first words of each beat, per shot (b1 = first word of the shot)
BEAT_TXT = {
    0: ['you scroll on the toilet', 'and your right leg falls', 'not mild tingling', 'straightup dead meat'],
    1: ["you're late for work", 'so instead of walking', 'you dump a quadruple espresso', 'directly onto your kneecap'],
    2: ['huge mistake', "it doesn't just wake up", 'it hits pure fucking enlightenment',
        'it kicks the bathroom door', 'and drags your limp torso'],
    3: ['your upper half', 'scraping facedown', 'while your right leg runs', 'and networks at'],
    4: ['by thursday', "it's got a linkedin", 'a morning routine', 'and a restraining order', 'for holding it back'],
    5: ['you try drugging', 'so it drags you', "proves you're a toxic", 'and wins full custody'],
    6: ["now you're legally", 'it moves you', 'buys a standing desk'],
    7: ['and makes you do lunges', 'while you cry'],
    8: ["there's only one way", 'you just gotta trick', 'onto a fucking toilet'],
}


def parse_beats():
    out = {}
    for k in range(NSHOT):
        start, res = SHOT_FIRST[k], []
        for b, q in enumerate(BEAT_TXT[k], 1):
            toks = q.split()
            idx = find_seq(toks, start)
            assert SHOT_OF[idx] == k, (k, b, q)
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
I_MEAT = ws('meat', 0)                   # S01 impact: faceplant into the tub
I_HINGES = ws('hinges', 2)               # S03 impact: door off the hinges
I_ENLIGHT = ws('enlightenment', 2)
I_CUSTODY = ws('custody', 5)             # S06 impact: gavel
I_PELVIS = ws('pelvis', 5)
I_BACK5 = SHOT_LAST[4]                   # S05 "...holding it back."
# extra breath before the gavel; "dead meat", "door off" and "hinges and" are run together in the take (no
# silence to open), so those impacts get their room from the holds below instead
PUNCH = {I_CUSTODY: 0.15}                # "wins full | CUSTODY"
THUD_AFTER = 0.28    # fx_s01_thud impact lands this far after the onset of "meat" (on its final t)
TAIL = 0.80          # END = last word end + this (chime tail over the freeze frame)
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
            # no silence = connected, voiced speech ("dead meat", "four A.M. while"): never chop silence into it
            f0, f1 = int((W[i]['e'] - 0.03) * 100), int((W[i + 1]['s'] + 0.03) * 100) + 1
            jm = f0 + int(np.argmin(db[f0:f1]))
            if (kind != 'in' or i in extra_final) and db[jm] < -40:
                p = (jm + 0.5) / 100
                edits.append((p, tgt_pre))
                glog.append((i, kind, 0.0, tgt, 'insert-nosil'))
            else:
                glog.append((i, kind, 0.0, tgt, 'nosil' if kind == 'in' else 'nosil-connected'))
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
    ('fx_s01_thud', lambda fs, fe: fs[I_MEAT] + THUD_AFTER, SHOT_FIRST[1], 0.55),        # faceplant in the tub
    ('fx_s03_powerup', lambda fs, fe: fs[I_ENLIGHT], beat_i(2, 4), 0.85),                # neon leg + brows
    ('fx_s05_trombone', lambda fs, fe: fe[I_BACK5], SHOT_FIRST[5], 0.45),                # trombone tail
    ('fx_s06_cuffs', lambda fs, fe: fe[I_PELVIS], SHOT_FIRST[6], 0.50),                  # cuffs after the gavel
]
SHOT_LEAD = {}          # extra lead of a shot cut before its first word (none in this film)


def shot_cut(fs, k):
    return 0.0 if k == 0 else cut_before(fs[SHOT_FIRST[k]] - SHOT_LEAD.get(k, 0.0))


def stage_timeline(realign=False):
    decode()
    AL = align_all(force=realign)
    fix_breath_onsets(AL)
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
        starts = [shot_cut(fs, k) for k in range(NSHOT)]
        changed = False
        for nm_, fn, ci, need in HOLDS:
            have = cut_before(fs[ci]) - fn(fs, fe)
            if have < need - 1e-6:
                extra[ci - 1] = extra.get(ci - 1, 0.0) + (need - have) + 0.01
                changed = True
        for k in range(1, NSHOT):          # keep the b1 lead inside 0.06-0.09
            lead = fs[SHOT_FIRST[k]] - starts[k] - SHOT_LEAD.get(k, 0.0)
            if lead > 0.0899:
                extra[SHOT_FIRST[k] - 1] = extra.get(SHOT_FIRST[k] - 1, 0.0) + (1 / FPS - lead + 0.06) + 0.002
                changed = True
        if not changed:
            break
    assert not changed, 'timeline did not converge'
    END = snap(fe[-1] + TAIL)
    freeze = max(snap(END - 1.0), snap(fs[-1]))     # final freeze frame: the last ~1 s (from inside "toilet")
    # ---- render the tightened audio (cuts only inside silence, 5 ms crossfades) ----
    N = 240
    NF = 288          # 6 ms fades around inserted silences
    x48 = x48.copy()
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
            seg = x48[pos:ps].copy()
            seg[-NF:] *= np.linspace(1, 0, NF) ** 2
            y.append(seg)
            y.append(np.zeros(ds))
            x48[ps:ps + NF] *= np.linspace(0, 1, NF) ** 2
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
        lim = int((fs[i + 1] if i + 1 < NWORD else END - 0.05) * 200) - 1
        j = int(fe[i] * 200)
        while j < min(lim, len(db5)) and db5[j] > -40:
            j += 1
        # a word-final stop release ("meat", "street", "enlightenment"): closure dip <= 60 ms, then a burst > -35 dB
        nxt = min(lim, len(db5)) - 6
        burst = [m for m in range(j, min(j + 12, nxt)) if db5[m] > -35]
        if burst:
            j = burst[0]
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


def pan_st(s, p):
    """constant-power pan, p in [-1, 1] scalar or array"""
    if s.ndim == 2:
        return s
    p = np.asarray(p, float)
    a = (p + 1) * np.pi / 4
    return np.stack([s * np.cos(a), s * np.sin(a)], axis=1) * np.sqrt(2)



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


DUCK = (0.9, 0.33)      # default per-sound carve: 1-4 kHz depth, whole-sound dip while the voice talks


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
    vo = hp(vo, 70, 2)
    vo = vo + 0.15 * bp(vo, 2500, 5500)          # presence lift for phone speakers
    vo, gr_v = compress(vo, -20, 2.5, 0.003, 0.1)
    act = voice_activity(vo)
    v_peak = np.max(np.abs(vo))
    v_rms = np.sqrt(np.mean(vo[act > 0.5] ** 2))
    sfx = np.zeros((n + nsamp(6), 2))
    rows = []
    act_p = np.concatenate([act, np.zeros(nsamp(6) + n - len(act))])
    for row in P:
        cid, key, t, gdb, mode = row[:5]
        depth, overall = row[5] if len(row) > 5 else DUCK
        s = S[key]
        if mode == 'pk':
            g = v_peak * 10 ** (gdb / 20) / (np.max(np.abs(s)) + 1e-12)
        else:
            nzs = s[np.abs(s).max(1) > 1e-3 * np.abs(s).max()]
            g = v_rms * 10 ** (gdb / 20) / (np.sqrt(np.mean(nzs ** 2)) + 1e-12)
        # speech stays clear: per sound, 1-4 kHz carved and the whole sound turned down wherever the voice talks
        i0 = nsamp(t)
        clip = carve(g * s, act_p[i0:i0 + len(s)], depth=depth, overall=overall)
        add_at(sfx, clip, t)
        rows.append((cid, key, t, t + ONSET[key], gdb, mode, g, depth, overall, clip))
    sfx = sfx[:n]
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
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ROOT + '/final_mix.wav', '-c:a', 'aac', '-b:a', '192k',
                    '-ar', str(SR), '-movflags', '+faststart', ROOT + '/final_mix.m4a'], check=True)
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
        f.write(f'END = {END:.4f} s ({round(END * FPS)} frames @ {FPS} fps). Narration = one ElevenLabs take (Adam), '
                f'pauses tightened, sped up {SPEED}x with ffmpeg atempo (pitch unchanged). NO music: voice + ElevenLabs '
                f'SFX only. Shot cuts are on the 1/30 s grid, 0.06-0.09 s before the shot\'s first word; beat, word and '
                f'SFX cues are exact times (snap them yourself). Impact frames: fx_s01_thud_peak, fx_s03_door_peak, '
                f'fx_s06_gavel_peak. freeze = {T["freeze"]:.3f}: final freeze frame, held to END (the last word '
                f'"toilet" ends {T["fe"][-1]:.3f}; the app-chime tail plays over the freeze).\n\n')
        f.write('Cue naming: `sNN_bK` = beat K starts (= its first word onset; a new camera setup); `w_<word>` = '
                'onset of a word a picture event must hit; `fx_sNN_<name>` = where a sound effect starts (sync the '
                'picture event to it); `fx_*_peak` = loudest moment of a big hit (impact frame); `freeze` = '
                'hold frame.\n\n')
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
        for row in T['P']:
            cid, key, t, gdb, mode = row[:5]
            t = t + ONSET[key]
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
    for cid, key, t_on, t, gdb, mode, g, depth, overall, clip in sorted(MX['rows'], key=lambda r: r[2]):
        i0 = max(0, nsamp(t_on))
        i1 = min(len(vo), i0 + len(clip))
        alone = clip[:i1 - i0] * MX['gain'] * MX['gate'][i0:i1, None] * MX['lim_g'][i0:i1, None]
        pk = 20 * np.log10(np.max(np.abs(alone)) / vpk + 1e-12)
        ov = MX['act'][i0:i1].mean()
        j0 = max(i0, nsamp(t))
        j1 = min(i1, j0 + nsamp(0.3))
        a_ = bp(alone[j0 - i0:j1 - i0].mean(1), 1000, 4000)
        ev = np.mean(vb[j0:j1] ** 2) if j1 > j0 else 0
        ratio = 10 * np.log10((np.mean(a_ ** 2) + 1e-14) / (ev + 1e-14)) if ev > 1e-9 else float('nan')
        T['sfxrows'].append((cid, ratio))
        log(f'  {cid:20s} {t:7.2f}  {gdb:+4.0f}{mode:>3s} duck {depth:.2f}/{overall:.2f}  pk {pk:+6.1f}  ov {ov * 100:3.0f}%  '
            f'band {ratio:+6.1f}')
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
        j0, j1 = nsamp(wt_), nsamp(wt_ + 0.1)
        cul = []
        for r in MX['rows']:
            a0, clip = nsamp(r[2]), r[9]
            if a0 < j1 and a0 + len(clip) > j0:
                seg = clip[max(0, j0 - a0):j1 - a0].mean(1) * MX['gain']
                if len(seg) > 50:
                    cul.append((10 * np.log10(np.mean(bp(seg, 1000, 4000) ** 2) + 1e-14), r[0]))
        cul = ', '.join(f'{c} {e:.0f}' for e, c in sorted(cul, reverse=True)[:3])
        log(f'  {SHOT_IDS[k]}: {10 * np.log10(ev / eb):5.1f} dB   worst {worst:5.1f} dB at {wt_:.2f}  '
            f'"{words_near(T, wt_, 0.05)}"  sfx there (1-4k dB): {cul}')


def words_near(T, t, r):
    fs, fe = T['fs'], T['fe']
    return ' '.join(WORDS[i][0] for i in range(NWORD) if fe[i] > t - r and fs[i] < t + r)


def spot_listen(T, MX):
    """listening proxy: for every SFX, the words around it and its loudest 100 ms (master level) vs the voice's
    loudest 100 ms in the same +-0.6 s window"""
    vo = MX['vo'].mean(1)
    log('\nSPOT-LISTEN proxy: cue | t | words -0.4..+0.8 s | SFX max 100 ms RMS dBFS | voice max 100 ms RMS dBFS (same '
        'window) | diff')
    T['spot'] = []
    h = nsamp(0.1)
    for r in sorted(MX['rows'], key=lambda r: r[3]):
        cid, t0, t, clip = r[0], r[2], r[3], r[9] * MX['gain']
        k = len(clip) // h
        if k == 0:
            continue
        cr = 20 * np.log10(np.sqrt((clip[:k * h].mean(1).reshape(k, h) ** 2).mean(1)).max() + 1e-12)
        a, b = max(0, nsamp(t - 0.6)), min(len(vo), nsamp(t + 0.6))
        kk = (b - a) // h
        vr = 20 * np.log10(np.sqrt((vo[a:a + kk * h].reshape(kk, h) ** 2).mean(1)).max() + 1e-12) if kk else -99
        T['spot'].append((cid, cr - vr))
        log(f'  {cid:20s} {t:7.2f}  "{words_near(T, t + 0.2, 0.6)}"  sfx {cr:6.1f}  voice {vr:6.1f}  diff {cr - vr:+5.1f}')


def cue_sanity(T, C):
    """cuts contiguous 0..END on the frame grid; every cue inside the shot its name claims; all cues in [0, END)"""
    sh = T['shots']
    ok = abs(sh[0]['start']) < 1e-9 and abs(sh[-1]['end'] - T['END']) < 1e-9 and \
        all(abs(sh[k]['end'] - sh[k + 1]['start']) < 1e-9 for k in range(NSHOT - 1)) and \
        all(abs(x * FPS - round(x * FPS)) < 1e-6 for s_ in sh for x in (s_['start'], s_['end']))
    bad = []
    for c in C:
        m = re.match(r'(?:fx_)?s(\d\d)_', c['id'])
        want = SHOT_IDS[int(m.group(1)) - 1] if m else None
        if c['id'].startswith('w_'):
            want = SHOT_IDS[SHOT_OF[c['idx']]]
        if (want and c['shot'] != want) or not (0 <= c['t'] < T['END']):
            bad.append((c['id'], c['t'], c['shot'], want))
    log(f'\ncue sanity: cuts contiguous on frame grid 0 -> END: {"OK" if ok else "FAIL"}; cues outside their shot / '
        f'range: {bad if bad else "none"}')
    T['cue_bad'] = bad
    assert ok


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
    spot_listen(T, MX)
    cue_sanity(T, C)
    log(f'\ncues ({len(C)}):')
    for c in C:
        log(f'  {c["id"]:20s} {c["t"]:8.3f}  {c["shot"]}  {lands_on(T, c)}')


# =====================================================================================================
# 5/6. SFX (ElevenLabs files in audio/sfx_el), PLACEMENTS + CUES
# =====================================================================================================
SFX_EL = ROOT + '/sfx_el'
SRCD = TMP + '/sfx_src'
os.makedirs(SRCD, exist_ok=True)
SOURCE = {}      # key -> human description (file + region used)
ONSET = {}       # key -> audible onset inside the prepared clip (s); cue time = placement + ONSET[key]


def el_load(name):
    w = f'{SRCD}/{name}.wav'
    if not os.path.exists(w) or os.path.getmtime(w) < os.path.getmtime(f'{SFX_EL}/{name}.mp3'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{SFX_EL}/{name}.mp3', '-ac', '2', '-ar', str(SR),
                        '-c:a', 'pcm_f32le', w], check=True)
    x, sr = sf.read(w, dtype='float64', always_2d=True)
    assert sr == SR
    return x


def fades(s, fi, fo):
    n = len(s)
    ni, no = min(n, max(1, nsamp(fi))), min(n, max(1, nsamp(fo)))
    s = s.copy()
    s[:ni] *= (np.linspace(0, 1, ni) ** 2)[:, None]
    s[n - no:] *= (np.linspace(1, 0, no) ** 2)[:, None]
    return s


def el(key, name, t0, t1, dur=None, from_end=False, fi=0.003, fo=0.06, hpf=None, lpf=None, note=''):
    """region [t0, t1] of sfx_el/<name>.mp3; dur: keep only `dur` s of it (from its start, or its end if from_end)"""
    x = el_load(name)
    a, b = t0, min(t1, len(x) / SR)
    if dur is not None and dur < b - a:
        a, b = (b - dur, b) if from_end else (a, a + dur)
    s = x[nsamp(a):nsamp(b)]
    if hpf:
        s = hp(s, hpf, 2)
    if lpf:
        s = lp(s, lpf, 2)
    s = fades(s, fi, fo)
    SOURCE[key] = f'sfx_el/{name}.mp3 {a:.2f}-{b:.2f} s' + (f', hp {hpf}' if hpf else '') + \
        (f', lp {lpf}' if lpf else '') + (f'; {note}' if note else '')
    return s


def el_loop(key, name, t0, t1, dur, xf=0.5, fi=0.4, fo=0.8, note=''):
    """loop region [t0, t1] with equal-power crossfades to `dur` s"""
    x = el_load(name)[nsamp(t0):nsamp(t1)]
    n, nx = nsamp(dur), nsamp(xf)
    out = np.zeros((n + len(x), 2))
    pos, up = 0, np.sin(np.linspace(0, np.pi / 2, nx)) ** 2
    while pos < n:
        seg = x.copy()
        if pos:
            seg[:nx] *= up[:, None]
        seg[-nx:] *= up[::-1, None]
        out[pos:pos + len(seg)] += seg
        pos += len(seg) - nx
    SOURCE[key] = f'sfx_el/{name}.mp3 {t0:.2f}-{t1:.2f} s looped to {dur:.2f} s' + (f'; {note}' if note else '')
    return fades(out[:n], fi, fo)


def audible_onset(s, rel_db=-20.0):
    """first 5 ms frame whose RMS is within rel_db of the clip's loudest 5 ms frame"""
    m = s.mean(1)
    h = SR // 200
    k = len(m) // h
    r = 20 * np.log10(np.sqrt((m[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-12)
    return float(np.argmax(r > r.max() + rel_db)) * h / SR


def peak_time(s, win=0.01):
    m = s.mean(1)
    h = nsamp(win)
    k = len(m) // h
    return float(np.argmax(np.sqrt((m[:k * h].reshape(k, h) ** 2).mean(1)))) * h / SR + win / 2


def prepare(T):
    I = {}
    for key, word, k in [('not', 'not', 0), ('late', 'late', 1), ('espresso', 'espresso', 1),
                         ('kneecap', 'kneecap', 1), ('asphalt', 'asphalt', 3), ('mile', 'mile', 3),
                         ('coffee', 'coffee', 3), ('thursday', 'thursday', 4), ('linkedin', 'linkedin', 4),
                         ('holding', 'holding', 4), ('nyquil', 'nyquil', 5), ('highrise', 'highrise', 6),
                         ('standing', 'standing', 6), ('cry', 'cry', 7), ('trick', 'trick', 8),
                         ('toilet9', 'toilet', 8)]:
        I[key] = ws(word, k)
    T['I'] = I


def slow(s, up, down):
    """varispeed (pitch AND time) by up/down: used to make the ice crackle deep"""
    return resample_poly(s, up, down, axis=0)


def make_sfx(T):
    st, fs, fe, I, END = T['starts'], T['fs'], T['fe'], T['I'], T['END']
    D = {}
    D['scroll'] = el('scroll', 'phone_scroll', 0.05, 2.0, dur=fs[beat_i(0, 2)] + 0.10, fi=0.01, fo=0.15,
                     note='thumb flicks on glass, under S01 b1')
    D['deflate'] = el('deflate', 'deflate_whistle', 0.0, 1.48, fo=0.25, note='deflating whistle: the leg folds')
    D['thud'] = el('thud', 'tub_thud', 0.12, 1.0, fo=0.2, note='body into the bathtub (impact 0.18 s in)')
    D['whoosh'] = el('whoosh', 'whoosh', 0.17, 1.0, fo=0.15, note='snap-zoom whoosh')
    D['alarm'] = el('alarm', 'alarm_buzzer', 0.03, 0.90, fo=0.06, note='alarm buzzer, one burst')
    D['pour'] = el('pour', 'coffee_pour', 0.15, 1.45, fi=0.02, fo=0.25)
    D['sizzle'] = el('sizzle', 'sizzle', 0.55, 8.0, dur=st[2] + 0.25 - (fs[I['kneecap']] - 0.03), fi=0.02, fo=0.3,
                     note='hot coffee on skin, fades under "Huge mistake"')
    D['powerup'] = el('powerup', 'powerup', 0.0, 1.48, fo=0.3)
    D['door'] = el('door', 'door_crash', 0.0, 2.0, fo=0.4, note='door blasts off its hinges (transient at 0)')
    D['stomps'] = el('stomps', 'stomps', 0.0, 3.0, dur=st[3] + 0.05 - (fs[beat_i(2, 5)] - 0.02), fo=0.12,
                     note='stiff marching stomps')
    D['scrape'] = el_loop('scrape', 'asphalt_scrape', 0.45, 2.30, dur=fs[beat_i(3, 3)] - st[3], xf=0.4, fi=0.15,
                          fo=0.3, note='face dragged across asphalt')
    D['bonk'] = el('bonk', 'bonk', 0.0, 1.0, fo=0.3, note='head bonks off the curb')
    D['sprint'] = el('sprint', 'sprint', 0.80, 2.48, dur=min(1.6, st[4] - fs[I['mile']] + 0.02), fi=0.02, fo=0.2,
                     note='sprinting footfalls')
    D['bell'] = el('bell', 'cafe_bell', 0.0, 1.48, fo=0.3, note='cafe door bell')
    D['whoosh5'] = el('whoosh5', 'whoosh', 0.17, 1.0, fo=0.15, note='calendar whoosh')
    D['shutter'] = el('shutter', 'shutter', 0.12, 0.70, fo=0.1, note='camera shutter (profile photo)')
    D['pop'] = el('pop', 'notif_pop', 0.0, 0.45, fo=0.05, note='notification pop (+500 connections)')
    D['trombone'] = el('trombone', 'sad_trombone', 0.0, 2.0, dur=st[5] + 0.12 - (fs[I['holding']] - 0.02), fo=0.25,
                       note='sad trombone, tail faded under the S06 cut')
    D['scratch'] = el('scratch', 'record_scratch', 0.15, 0.62, fo=0.06)
    D['gavel'] = el('gavel', 'gavel', 0.0, 1.48, fo=0.3, note='gavel slam (transient at 0)')
    D['cuffs'] = el('cuffs', 'cuffs', 0.0, 0.70, fo=0.15, note='handcuffs snap')
    D['whoosh7'] = el('whoosh7', 'whoosh', 0.17, 1.0, fo=0.15, note='push-in whoosh')
    D['brass'] = el('brass', 'brass', 0.0, 2.0, dur=st[7] + 0.25 - (fs[I['standing']] - 0.02), fo=0.3,
                    note='brass stab (desk pops in)')
    D['lunges'] = el('lunges', 'lunges', 0.40, 3.0, dur=fs[beat_i(7, 2)] + 0.15 - st[7], fi=0.01, fo=0.15,
                     note='rapid lunge grunts / thumps')
    D['sob'] = el('sob', 'sob', 0.0, 2.48, dur=st[8] + 0.10 - (fs[I['cry']] - 0.03), fo=0.25)
    D['pulse'] = el('pulse', 'bass_pulse', 0.0, 3.0, dur=fs[beat_i(8, 2)] + 0.30 - st[8], fo=0.3,
                    note='low scheming bass pulse')
    D['riser'] = el('riser', 'riser', 0.17, 2.90, dur=fs[I['toilet9']] - fs[beat_i(8, 2)] + 0.05, from_end=True,
                    fi=0.3, fo=0.03, note='quiet swell into the chime on "toilet"')
    D['slide'] = el('slide', 'phone_slide', 0.05, 1.48, dur=fs[I['toilet9']] - (fs[I['trick']] - 0.03), fo=0.12,
                    note='phone slid across the tiles')
    D['chime'] = el('chime', 'app_chime', 0.0, 1.0, fo=0.25, note='generic app chime (the bait)')
    out = {}
    for k, v in D.items():
        a = np.abs(v).max(1)
        nz = np.where(a > 1e-4 * a.max())[0]
        v = v[:nz[-1] + 1]
        out[k] = v
        ONSET[k] = audible_onset(v)
        sf.write(f'{SFXD}/{k}.wav', v.astype(np.float32), SR, subtype='PCM_24')
    T['peak'] = {k: peak_time(out[k]) for k in ('thud', 'door', 'gavel', 'whoosh5', 'whoosh7')}
    return out


HARD = (0.97, 0.6)      # carve for big sounds under running speech
BED = (0.95, 0.55)      # carve for long beds under running speech
IMPACT = (0.95, 0.35)   # the three impacts: voice band carved, whole-sound dip lighter so the hit stays a hit


def placements(T, S):
    """-> list of (cue id, sound key, t = clip start on the timeline, level dB, mode).  mode 'pk': peak re voice
    peak; 'rms': rms re voice speech rms.  The cue is exposed at t + ONSET[key] (audible onset)."""
    fs, fe, st, I, END, pk = T['fs'], T['fe'], T['starts'], T['I'], T['END'], T['peak']
    P = [('fx_s01_scroll', 'scroll', 0.0, -13, 'rms', BED),
         ('fx_s01_deflate', 'deflate', fs[I['not']] - 0.02 - ONSET['deflate'], -11, 'pk', BED),
         ('fx_s01_thud', 'thud', fs[I_MEAT] + THUD_AFTER - pk['thud'], 2, 'pk', IMPACT)]
    P += [('fx_s02_whoosh', 'whoosh', st[1] - ONSET['whoosh'], -6, 'pk'),
          ('fx_s02_alarm', 'alarm', fs[I['late']] - 0.02 - ONSET['alarm'], -13, 'pk', HARD),
          ('fx_s02_pour', 'pour', fs[I['espresso']] - 0.03 - ONSET['pour'], -8, 'pk', BED),
          ('fx_s02_sizzle', 'sizzle', fs[I['kneecap']] - 0.03 - ONSET['sizzle'], -7, 'rms', BED)]
    P += [('fx_s03_powerup', 'powerup', fs[I_ENLIGHT] - 0.02 - ONSET['powerup'], -4, 'pk', HARD),
          ('fx_s03_door', 'door', fs[I_HINGES] - 0.01 - pk['door'], -3, 'pk', IMPACT),
          ('fx_s03_stomps', 'stomps', fs[beat_i(2, 5)] - 0.02, -9, 'rms', BED)]
    P += [('fx_s04_scrape', 'scrape', st[3], -13, 'rms', BED),
          ('fx_s04_bonk', 'bonk', fs[I['asphalt']] - 0.02 - ONSET['bonk'], -4, 'pk', HARD),
          ('fx_s04_sprint', 'sprint', fs[I['mile']] - 0.02 - ONSET['sprint'], -9, 'rms', BED),
          ('fx_s04_bell', 'bell', fs[I['coffee']] - 0.02 - ONSET['bell'], -6, 'pk')]
    P += [('fx_s05_whoosh', 'whoosh5', st[4] + 0.01 - ONSET['whoosh5'], -6, 'pk'),
          ('fx_s05_shutter', 'shutter', fs[I['linkedin']] - 0.01 - ONSET['shutter'], -5, 'pk'),
          ('fx_s05_pop', 'pop', fe[I['linkedin']] + 0.01 - ONSET['pop'], -6, 'pk'),
          ('fx_s05_trombone', 'trombone', fs[I['holding']] - 0.02 - ONSET['trombone'], -9, 'pk', BED)]
    P += [('fx_s06_scratch', 'scratch', fs[I['nyquil']] - 0.02 - ONSET['scratch'], -9, 'pk', HARD),
          ('fx_s06_gavel', 'gavel', fs[I_CUSTODY] - 0.01 - pk['gavel'], 0, 'pk', IMPACT),
          ('fx_s06_cuffs', 'cuffs', fe[I_PELVIS] + 0.03 - ONSET['cuffs'], -3, 'pk')]
    P += [('fx_s07_whoosh', 'whoosh7', fs[I['highrise']] - pk['whoosh7'], -7, 'pk'),
          ('fx_s07_brass', 'brass', fs[I['standing']] - 0.02 - ONSET['brass'], -6, 'pk', HARD)]
    P += [('fx_s08_lunges', 'lunges', st[7], -9, 'rms', BED),
          ('fx_s08_sob', 'sob', fs[I['cry']] - 0.03 - ONSET['sob'], -9, 'rms', BED)]
    P += [('fx_s09_pulse', 'pulse', st[8], -7, 'pk', BED),
          ('fx_s09_riser', 'riser', fs[I['toilet9']] + 0.05 - len(S['riser']) / SR, -16, 'pk', BED),
          ('fx_s09_slide', 'slide', fs[I['trick']] - 0.03 - ONSET['slide'], -9, 'rms', BED),
          ('fx_s09_chime', 'chime', fs[I['toilet9']] - 0.01 - ONSET['chime'], -5, 'pk', (0.95, 0.4))]
    return P


NAMED = [  # (cue id, word, shot index, nth occurrence in that shot)
    ('w_scroll', 'scroll', 0, 0), ('w_toilet1', 'toilet', 0, 0), ('w_forty', 'forty', 0, 0),
    ('w_minutes', 'minutes', 0, 0), ('w_leg1', 'leg', 0, 0), ('w_asleep', 'asleep', 0, 0),
    ('w_tingling', 'tingling', 0, 0), ('w_dead', 'dead', 0, 0), ('w_meat', 'meat', 0, 0),
    ('w_late', 'late', 1, 0), ('w_work', 'work', 1, 0), ('w_walking', 'walking', 1, 0), ('w_dump', 'dump', 1, 0),
    ('w_quadruple', 'quadruple', 1, 0), ('w_espresso', 'espresso', 1, 0), ('w_directly', 'directly', 1, 0),
    ('w_kneecap', 'kneecap', 1, 0),
    ('w_huge', 'huge', 2, 0), ('w_mistake', 'mistake', 2, 0), ('w_wake', 'wake', 2, 0), ('w_hits', 'hits', 2, 0),
    ('w_fucking3', 'fucking', 2, 0), ('w_enlightenment', 'enlightenment', 2, 0), ('w_kicks', 'kicks', 2, 0),
    ('w_door', 'door', 2, 0), ('w_hinges', 'hinges', 2, 0), ('w_drags3', 'drags', 2, 0), ('w_limp', 'limp', 2, 0),
    ('w_torso', 'torso', 2, 0), ('w_street', 'street', 2, 0),
    ('w_upper', 'upper', 3, 0), ('w_boxers', 'boxers', 3, 0), ('w_scraping', 'scraping', 3, 0),
    ('w_facedown', 'facedown', 3, 0), ('w_asphalt', 'asphalt', 3, 0), ('w_runs', 'runs', 3, 0),
    ('w_mile', 'mile', 3, 0), ('w_networks', 'networks', 3, 0), ('w_coffee', 'coffee', 3, 0),
    ('w_shop', 'shop', 3, 0),
    ('w_thursday', 'thursday', 4, 0), ('w_linkedin', 'linkedin', 4, 0), ('w_morning', 'morning', 4, 0),
    ('w_routine', 'routine', 4, 0), ('w_restraining', 'restraining', 4, 0), ('w_left', 'left', 4, 0),
    ('w_holding', 'holding', 4, 0), ('w_back5', 'back', 4, 0),
    ('w_drugging', 'drugging', 5, 0), ('w_nyquil', 'nyquil', 5, 0), ('w_drags6', 'drags', 5, 0),
    ('w_court', 'court', 5, 0), ('w_proves', 'proves', 5, 0), ('w_toxic', 'toxic', 5, 0),
    ('w_roommate', 'roommate', 5, 0), ('w_wins', 'wins', 5, 0), ('w_custody', 'custody', 5, 0),
    ('w_pelvis', 'pelvis', 5, 0),
    ('w_legally', 'legally', 6, 0), ('w_passenger', 'passenger', 6, 0), ('w_moves', 'moves', 6, 0),
    ('w_highrise', 'highrise', 6, 0), ('w_buys', 'buys', 6, 0), ('w_standing', 'standing', 6, 0),
    ('w_desk', 'desk', 6, 0),
    ('w_lunges', 'lunges', 7, 0), ('w_four8', 'four', 7, 0), ('w_am', 'am', 7, 0), ('w_cry', 'cry', 7, 0),
    ('w_carpet', 'carpet', 7, 0),
    ('w_only', 'only', 8, 0), ('w_end', 'end', 8, 0), ('w_trick', 'trick', 8, 0), ('w_back9', 'back', 8, 0),
    ('w_fucking9', 'fucking', 8, 0), ('w_toilet9', 'toilet', 8, 0),
]


def build_cues(T, P, S):
    fs = T['fs']
    C = []
    for k in range(NSHOT):
        for b, idx, q in BEATS[k]:
            C.append({'id': 's%02d_b%d' % (k + 1, b), 't': fs[idx], 'kind': 'beat', 'idx': idx})
    for cid, word, k, nth in NAMED:
        idx = ws(word, k, nth)
        C.append({'id': cid, 't': fs[idx], 'kind': 'word', 'idx': idx})
    for row in P:
        cid, key, t = row[:3]
        C.append({'id': cid, 't': t + ONSET[key], 'kind': 'sfx', 'idx': None})
    # loudest moments of the big hits (impact frames for the picture)
    for cid, key in [('fx_s01_thud_peak', 'thud'), ('fx_s03_door_peak', 'door'), ('fx_s06_gavel_peak', 'gavel')]:
        t0 = [r[2] for r in P if r[1] == key][0]
        C.append({'id': cid, 't': t0 + T['peak'][key], 'kind': 'event', 'idx': None})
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
