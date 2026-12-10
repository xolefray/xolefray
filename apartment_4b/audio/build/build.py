#!/usr/bin/env python3
""""Apartment 4B" (Part 1) -- complete audio build (copy-adapted from "The Red Signal"'s build).

narration_raw.mp3 (one take, ElevenLabs Adam) -> paragraph-by-paragraph pocketsphinx forced alignment (energy
verified, energy/syllable fallback per paragraph), pause tightening on the original-speed take (incl. the horror
holds), 1.3x speed+pitch, voice treatments for the mimic lines (Tessa echo, Caleb whisper, the distorted
"You looked back." in Marcus's lower voice), synthesised horror SFX palette + ambient horror score, ducking /
carving mix, -14 LUFS master, and the timing contract for the picture (words.json / cuts.json / cues.json /
SHOTLIST.md).  Adapted in place from film 8's build (alignment, tightening, speed-up, DSP helpers and mix/master
code kept; transcript, cue table, palette and music rewritten for this film).

    venv313/Scripts/python.exe apartment_4b/audio/build/build.py            # full rebuild (alignment cached)
    venv313/Scripts/python.exe apartment_4b/audio/build/build.py --realign  # also redo the alignment
    venv313/Scripts/python.exe apartment_4b/audio/build/build.py --timeline # alignment + timeline only

Apartment 4B: SFX are ElevenLabs takes in audio/elevenlabs_sfx/ (this film's takes + copies from sfx_library/);
music, room tone and the voice treatments are synthesised here. No network. Work files live in audio/work.
"""
import json, os, re, sys, subprocess
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly, lfilter, stft, istft
from scipy.ndimage import minimum_filter1d, uniform_filter1d, maximum_filter1d
import pyloudnorm as pyln

_FF = r'C:\Users\bmart\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin'
if os.path.isdir(_FF) and _FF not in os.environ.get('PATH', ''):
    os.environ['PATH'] = _FF + os.pathsep + os.environ.get('PATH', '')

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # <project>/audio
PROJ = os.path.dirname(ROOT)
BRIEFS = os.path.join(PROJ, 'briefs')
TMP = ROOT + '/work'
SFXD = TMP + '/sfx'
for d in (TMP, SFXD):
    os.makedirs(d, exist_ok=True)
SPEED = 1.3
FPS = 30
rng = np.random.default_rng(2026)


def log(*a):
    print(*a, flush=True)


# =====================================================================================================
# 0. SCRIPT (SCRIPT_CUT.md: 8 paragraphs = alignment segments) + SHOTS/BEATS (DIRECTION.md)
# =====================================================================================================
def read_script():
    txt = open(PROJ + '/SCRIPT_CUT.md', encoding='utf-8').read().strip()
    paras = [p.strip() for p in txt.split('\n\n') if p.strip()]
    assert len(paras) == 8, len(paras)
    return paras


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace('’', "'").replace('-', '')).strip("'")


def tokenize(p):
    """-> list of (display_word, norm_word, trailing_punct, leading_punct)."""
    p = p.replace('—', '— ').replace('...', '... ')
    out = []
    for raw in p.split():
        raw = raw.replace('’', "'").replace('‘', "'")
        n = norm(raw)
        if not n:
            if out:                                   # bare punctuation (the quote after "kitchen—"): keep it
                d_, n_, t_, l_ = out[-1]
                out[-1] = (d_, n_, t_ + raw, l_)
            continue
        core = re.sub(r"^[^A-Za-z0-9]+", '', raw)
        disp = re.sub(r"[^A-Za-z0-9'\-]", '', core).strip("'-")
        m = re.match(r"[A-Za-z0-9'\-]*[A-Za-z0-9]", core)
        tail = core[m.end():] if m else ''
        lead = raw[:len(raw) - len(core)]
        out.append((disp, n, tail, lead))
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
assert NWORD == 358, NWORD      # whitespace words + em-dash joins (digits kept: 4B 4A 911)
NW = [w[1] for w in WORDS]
PARA_FIRST = [PARA_OF.index(k) for k in range(NPARA)]
PARA_LAST = [len(PARA_OF) - 1 - PARA_OF[::-1].index(k) for k in range(NPARA)]


def find_seq(seq, start=0):
    for k in range(start, NWORD - len(seq) + 1):
        if NW[k:k + len(seq)] == seq:
            return k
    raise ValueError(seq)


def parse_direction():
    """DIRECTION.md: shot headers 'Sxx — TITLE', beats ' b<k> "quoted first words..." — ...'"""
    txt = open(BRIEFS + '/DIRECTION.md', encoding='utf-8').read()
    parts = re.split(r'\n(S\d\d) — ', txt)
    shots = []
    for j in range(1, len(parts), 2):
        sid, body = parts[j], parts[j + 1]
        bl = []
        for m in re.finditer(r'^\s+b(\d+)\s+"(.+?)"\s+—', body, re.M):
            bl.append((int(m.group(1)), m.group(2), [t[1] for t in tokenize(m.group(2))]))
        shots.append((sid, body, bl))
    assert [s[0] for s in shots] == ['S%02d' % (k + 1) for k in range(13)], [s[0] for s in shots]
    beats, start = {}, 0
    for k, (sid, body, bl) in enumerate(shots):
        res = []
        for b, q, toks in bl:
            idx = find_seq(toks[:4], start)
            res.append((b, idx, q))
            start = idx + 1
        assert [r[0] for r in res] == list(range(1, len(res) + 1)), (sid, res)
        beats[k] = res
    named = re.findall(r'`([a-z][a-z0-9_]*)`', txt)
    return beats, named, txt


BEATS, DIR_NAMED, DIR_TXT = parse_direction()
NSHOT = len(BEATS)
SHOT_IDS = ['S%02d' % (k + 1) for k in range(NSHOT)]
SHOT_FIRST = [BEATS[k][0][1] for k in range(NSHOT)]
assert SHOT_FIRST[0] == 0
SHOT_LAST = [SHOT_FIRST[k + 1] - 1 for k in range(NSHOT - 1)] + [NWORD - 1]
SHOT_OF = [0] * NWORD
BEAT_OF = [0] * NWORD
for _k in range(NSHOT):
    for _j in range(SHOT_FIRST[_k], SHOT_LAST[_k] + 1):
        SHOT_OF[_j] = _k
    for _b, _idx, _q in BEATS[_k]:
        for _j in range(_idx, SHOT_LAST[_k] + 1):
            BEAT_OF[_j] = _b


def _shot_line(k):
    out = []
    for i in range(SHOT_FIRST[k], SHOT_LAST[k] + 1):
        out.append(WORDS[i][3] + WORDS[i][0] + WORDS[i][2])
    return ' '.join(out).replace('— ', '—')


SHOT_LINE = [_shot_line(k) for k in range(NSHOT)]


def ws(word, shot, nth=0):
    """index of the nth occurrence of word inside shot index `shot` (0-based shot index)"""
    hits = [k for k in range(SHOT_FIRST[shot], SHOT_LAST[shot] + 1) if NW[k] == word]
    return hits[nth]


def beat_idx(k, b):
    return BEATS[k][b - 1][1]


# horror holds: final-timeline pause BEFORE these words (s)
I_AND = beat_idx(1, 4)                       # after "Not a single word." (breaker blackout)
I_TAPE_IN = SHOT_FIRST[7]                    # after "...blinking red light." (recorder click)
I_VENT = SHOT_FIRST[8]                       # after "it's in the kitchen--" (screech + tape stop)
I_CROSS = SHOT_FIRST[6]                      # after "--listening." (he walks off, distant ding)
I_ON = SHOT_FIRST[9]                         # after "and died." (total dark)
I_NOBODY = SHOT_FIRST[10]                    # "Nobody answered." (dead silence hole before it)
I_HEY = beat_idx(4, 2)                       # "Hey... Leo," (room for knock3 after "door")
I_IT = NWORD - 6                             # "I'm in apartment 4A. Please hurry." (the creature, Leo's voice)
assert NW[I_IT:] == ["i'm", 'in', 'apartment', '4a', 'please', 'hurry'], NW[I_IT:]
assert NW[I_NOBODY:I_NOBODY + 2] == ['nobody', 'answered'] and NW[I_AND] == 'and' and NW[I_AND - 1] == 'word'
assert NW[I_VENT - 1] == 'kitchen' and NW[I_CROSS - 1] == 'listening' and NW[I_ON - 1] == 'died'
assert NW[I_TAPE_IN - 1] == 'light' and NW[I_HEY] == 'hey'
PUNCH = {I_AND: 0.5, I_TAPE_IN: 0.45, I_VENT: 0.9, I_CROSS: 1.8, I_ON: 0.6, I_NOBODY: 0.5, I_IT: 0.5, I_HEY: 0.62}
# voice-treatment word ranges (inclusive)
R_WHISPER = [(ws('tomorrow', 1), ws('word', 1))]     # Daniel: "Tomorrow, when you see me--do not speak to me..."
R_STITCH = [(ws('hey', 4), ws('leo', 4))]           # the mimic, stitched: "Hey... Leo,"
R_MORNING = [(ws('morning', 2), ws('leo', 2))]      # the mimic: "Morning, Leo," (cheerful, slightly flat)
R_TAPE = [(ws('day', 7), ws('kitchen', 7))]         # the cassette: "Day four. ... it's in the kitchen--"
R_IT = [(I_IT, NWORD - 1)]                          # the creature in Leo's exact voice
assert NW[R_WHISPER[0][0]:R_WHISPER[0][0] + 2] == ['tomorrow', 'when'] and NW[R_STITCH[0][1]] == 'leo'
assert R_STITCH[0][1] - R_STITCH[0][0] == 1 and R_MORNING[0][1] - R_MORNING[0][0] == 1
assert R_TAPE[0][1] - R_TAPE[0][0] == 23, R_TAPE


# =====================================================================================================
# 1. DECODE + FORCED ALIGNMENT (pocketsphinx, paragraph by paragraph)
# =====================================================================================================
EXTRA_DICT = {
    # names, digits and rare words pinned so a dictionary change cannot break the build
    '4b': 'F AO R B IY', '4a': 'F AO R EY', '911': 'N AY N W AH N W AH N', 'pitchblack': 'P IH CH B L AE K',
    'unscrewed': 'AH N S K R UW D', 'voicemails': 'V OY S M EY L Z', 'leo': 'L IY OW', 'daniel': 'D AE N Y AH L',
    "daniel's": 'D AE N Y AH L Z',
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


def para_bounds_energy(db, dur):
    """fallback paragraph splitter: the 6 longest silences, in time order"""
    sil = db < -50
    runs, k = [], 0
    while k < len(sil):
        if sil[k]:
            j = k
            while j < len(sil) and sil[j]:
                j += 1
            if k > 50 and j < len(sil) - 50:
                runs.append((j - k, (k + j) / 200))
            k = j
        else:
            k += 1
    runs.sort(reverse=True)
    return [0.0] + sorted(r[1] for r in runs[:NPARA - 1]) + [dur]


def align_all(force=False):
    cache = TMP + '/words_orig.json'
    if os.path.exists(cache) and not force:
        return json.load(open(cache))
    x16, _ = sf.read(TMP + '/narr16.wav', dtype='int16')
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    dur = len(x16) / 16000
    # split at the long gaps first: a global pass only locates the 6 paragraph gaps (longest silence between the
    # last word of a paragraph and the first of the next); cross-checked against the energy-only splitter
    g = sphinx_align(x16, NW, 0, dur)
    log(f'global alignment: {len(g)} / {NWORD} words')
    ebnd = para_bounds_energy(db, dur)
    if len(g) == NWORD:
        bnd = [0.0]
        for k in range(NPARA - 1):
            bnd.append(longest_silence_mid(db, g[PARA_LAST[k]][1], g[PARA_FIRST[k + 1]][0]))
        bnd.append(dur)
    else:
        g = None
        bnd = ebnd
    log('paragraph bounds: ' + ' '.join(f'{b:.2f}' for b in bnd) + '   (6 longest silences: ' +
        ' '.join(f'{b:.2f}' for b in ebnd) + ')')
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
           'words': [{'w': NW[i], 's': res[i][0], 'e': res[i][1]} for i in range(NWORD)],
           'global': g if g is not None else [[w[0], w[1]] for w in res]}
    json.dump(out, open(cache, 'w'), indent=0)
    return out


# hand fixes after listening-free energy inspection (original-speed seconds): (word, near t, field, new value)
ALIGN_FIX = [('opening', 38.03, 's', 37.82),      # sphinx put the "o" of "opening" into "silently"'s gap
             ('mouth', 39.07, 'e', 39.50),        # "th" tail
             ('smiling', 128.15, 'e', 128.82),
             ('to', 129.12, 'e', 129.27)]


def fix_alignment(AL):
    for w, t, f, v in ALIGN_FIX:
        hit = [x for x in AL['words'] if x['w'] == w and abs(x['s'] - t) < 0.05]
        assert len(hit) == 1, (w, t)
        hit[0][f] = v
    return AL


def verify_alignment(AL):
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    db = env_db(x48)
    W = AL['words']
    log('\n=== ALIGNMENT per paragraph (original-speed times; flags: QUIET word body < -40 dB, '
        'LOUDGAP gap > 40 ms with energy > -35 dB, G = disagreement with the global pass > 0.1 s) ===')
    flags, rows = [], []
    for k in range(NPARA):
        a, b = AL['bnd'][k], AL['bnd'][k + 1]
        f0, f1 = int(a * 100), int(b * 100)
        li = np.where(db[f0:f1] > -45)[0]
        ls, le = (f0 + li[0]) / 100, (f0 + li[-1] + 1) / 100
        i0, i1 = PARA_FIRST[k], PARA_LAST[k]
        log(f'-- P{k + 1} [{AL["method"][k]}] audio {ls:.2f}-{le:.2f}  first "{W[i0]["w"]}" {W[i0]["s"]:.2f} '
            f'(d{W[i0]["s"] - ls:+.2f})  last "{W[i1]["w"]}" {W[i1]["e"]:.2f} (d{W[i1]["e"] - le:+.2f})')
        log(f'   heard (free ASR): "{AL["hyps"][k]}"')
        line, nfl = [], 0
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
        for j in range(0, len(line), 7):
            log('   ' + ' '.join(line[j:j + 7]))
        rows.append((f'P{k + 1}', AL['method'][k], i1 - i0 + 1, round(W[i0]['s'] - ls, 2),
                     round(W[i1]['e'] - le, 2), nfl))
    log('\nalignment verification table: paragraph | method | words | first-onset vs energy onset | last-offset vs '
        'energy offset | flagged words')
    for r in rows:
        log('   %s | %s | %d | %+.2f | %+.2f | %d' % r)
    log(f'alignment flags: {len(flags)} {flags}')
    return flags, rows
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




# =====================================================================================================
# 2-4. TIGHTEN, SPEED UP, TIMELINE
# =====================================================================================================
def boundary_class(i):
    """gap between word i and i+1 -> (kind, final target seconds)"""
    if (i + 1) in PUNCH:
        return 'hold', PUNCH[i + 1]
    if SHOT_OF[i + 1] != SHOT_OF[i]:
        return 'shot', 0.20
    tail = WORDS[i][2]
    if re.search(r'[.?!]', tail):
        return 'sent', 0.14
    if '—' in tail:
        return 'dash', 0.14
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
    """the 1/30 s grid point 0.06-0.093 s before t (never later than t - 0.06)"""
    return max(0.0, np.floor((t - 0.06) * FPS + 1e-6) / FPS)


def beat_t(fs, k, b):
    return fs[BEATS[k][b - 1][1]]


# ---- payoff sounds at the ends of shots: shot index -> (cue id, fn(fs, fe) -> payoff time, required gap to cut)
PAYOFF = {
    5: ('ding', lambda fs, fe: fs[I_CROSS - 1] + 1.0, 0.6),               # distant chime rings before the S07 cut
    7: ('tape_stop', lambda fs, fe: fs[I_VENT - 1] + 0.6, 0.22),          # the tape dies before the S09 cut
}
LEAD = 0.15            # first word starts here (pound1 lands clean at frame 0)
MIN_BEAT = 0.62        # a beat (= a camera setup) shorter than this gets a little extra pause after it


def stage_timeline(realign=False):
    decode()
    AL = fix_alignment(align_all(force=realign))
    flags, arows = verify_alignment(AL)
    x48, _ = sf.read(TMP + '/narr48.wav', dtype='float64')
    PAD = 0.30
    x48 = np.concatenate([np.zeros(nsamp(PAD)), x48])
    W = [{'w': w['w'], 's': w['s'] + PAD, 'e': w['e'] + PAD} for w in AL['words']]
    db = env_db(x48)
    lead_cut = W[0]['s'] - LEAD * SPEED
    assert lead_cut >= 0
    extra = {}
    changed = True
    for it in range(24):
        edits, glog = plan_gaps(W, db, extra)
        fs = [map_time(W[i]['s'], edits, lead_cut) for i in range(NWORD)]
        fe = [map_time(W[i]['e'], edits, lead_cut) for i in range(NWORD)]
        starts = [0.0] + [cut_before(fs[SHOT_FIRST[k]]) for k in range(1, NSHOT)]
        changed = False
        for k, (nm_, fn, need) in PAYOFF.items():
            have = starts[k + 1] - fn(fs, fe)
            if have < need - 1e-6:
                extra[SHOT_LAST[k]] = extra.get(SHOT_LAST[k], 0.0) + (need - have) + 0.012
                changed = True
        # minimum beat length (inner beats: pause before the next beat; last beat: pause before the next cut)
        for k in range(NSHOT - 1):
            bl = BEATS[k]
            for j, (b, idx, q) in enumerate(bl):
                if j + 1 < len(bl):
                    have, bnd = fs[bl[j + 1][1]] - fs[idx], bl[j + 1][1] - 1
                else:
                    have, bnd = starts[k + 1] - fs[idx], SHOT_LAST[k]
                if have < MIN_BEAT - 1e-6:
                    extra[bnd] = extra.get(bnd, 0.0) + (MIN_BEAT - have) + 0.012
                    changed = True
        if not changed:
            break
    assert not changed, 'payoff holds did not converge'
    freeze = fe[-1] + 0.10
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
    # time-compressed WITHOUT pitch change (atempo, WSOLA): the same words at the original (= 4.5 semitones
    # lower than the 1.3x narration) pitch, used for Marcus's voice in the last line
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', TMP + '/tight48.wav', '-af', 'atempo=1.3',
                    '-c:a', 'pcm_f32le', TMP + '/tempo48.wav'], check=True)
    yt, _ = sf.read(TMP + '/tempo48.wav', dtype='float64')
    # the same 1.3x tempo one semitone LOWER (asetrate 1.3 * 2^(-1/12), then atempo back up to 1.3x): the creature's
    # "a touch lower" copy of Leo's voice for the last line
    r1 = 1.3 * 2 ** (-1 / 12)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', TMP + '/tight48.wav', '-af',
                    f'asetrate=48000*{r1:.6f},aresample=48000,atempo={1.3 / r1:.6f}', '-c:a', 'pcm_f32le',
                    TMP + '/m1_48.wav'], check=True)
    ym, _ = sf.read(TMP + '/m1_48.wav', dtype='float64')
    shots = [{'id': SHOT_IDS[k], 'start': starts[k], 'end': starts[k + 1] if k < NSHOT - 1 else END,
              'line': SHOT_LINE[k]} for k in range(NSHOT)]
    return dict(AL=AL, W=W, fs=fs, fe=fe, edits=edits, glog=glog, extra=extra, starts=starts, END=END,
                freeze=freeze, shots=shots, voice=ys, voice_low=yt, voice_m1=ym, flags=flags, arows=arows, lead_cut=lead_cut)


# =====================================================================================================
# 5. SOUND DESIGN: the Fog Horn palette (new; built on film 6's DSP primitives above). Every sound is
#    layered transient + body + tail. Functions return mono or (n,2) stereo float arrays at SR.
# =====================================================================================================
def to_st(s):
    return s if s.ndim == 2 else pan_st(s, 0.0)


def resonate(x, freqs, taus, amps):
    """bank of 2-pole resonators (modal filter): excite with impulses / noise -> metal, wood, flesh"""
    out = np.zeros(len(x))
    for f, tau, a in zip(freqs, taus, amps):
        r = np.exp(-1.0 / (tau * SR))
        w = 2 * np.pi * f / SR
        out += a * lfilter([1 - r], [1, -2 * r * np.cos(w), r * r], x)
    return out


def saw_stack(freq, env, nh=30, fmax=3000.0, tilt=1.0, bright_follow=0.0):
    """additive saw with time-varying frequency; optional brightness that follows the envelope (brassy)"""
    ph = osc_phase(freq)
    f0 = float(np.max(freq))
    out = np.zeros(len(ph))
    for h in range(1, nh + 1):
        if f0 * h > fmax:
            break
        w = 1.0 / h ** tilt
        if bright_follow:
            w = w * env ** (bright_follow * (h - 1) / 8.0)
        out += w * np.sin(h * ph)
    return out * env


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def echoes(s, taps, lpf=1500):
    """discrete echo taps [(delay s, gain dB)] (cliff slap-backs), each tap darker"""
    n = len(s) + nsamp(max(d for d, g in taps)) + 10
    out = pad_to(s.copy(), n)
    for k, (d, g) in enumerate(taps):
        e = lp(s, lpf / (1 + 0.4 * k), 2) * 10 ** (g / 20)
        add_at(out, e, d)
    return out


def trim_tail(s, th=1e-4):
    a = np.abs(s).max(1) if s.ndim == 2 else np.abs(s)
    nz = np.where(a > th * a.max())[0]
    return s[:nz[-1] + 1] if len(nz) else s


# ---------------------------------------------------------------- fog horn (BRRRMM)
def fog_horn(dur, f=73.42, seed=1, tail=3.5, grunt=0.16, chord=1.189, far=0.0):
    """diaphone fog horn: brassy saw stack (D2 + minor third) with a scooped attack, slow vibrato, reedy 31 Hz
    roughness, breath noise and the falling end 'grunt'; slap-back echoes off the cliffs + a long outdoor tail"""
    r = np.random.default_rng(seed)
    t = tt(dur + 0.25)
    n = len(t)
    env = smoothstep(t / 0.09) * (1 + 0.25 * np.exp(-((t - 0.10) / 0.05) ** 2))
    rel = 1 - smoothstep((t - dur) / 0.22)
    env = env * rel
    pitch = (1 - 0.07 * np.exp(-t / 0.05)) * (1 + 0.004 * np.sin(2 * np.pi * 3.3 * t + r.uniform(0, 6)))
    pitch *= 1 - grunt * smoothstep((t - (dur - 0.30)) / 0.42)
    o = np.zeros(n)
    for fm, a, dt in [(1.0, 1.0, 0.0), (1.0, 0.7, 0.0035), (chord, 0.55, -0.002), (0.5, 0.45, 0.0)]:
        o += a * saw_stack(f * fm * (1 + dt) * pitch, env, nh=36, fmax=2600, tilt=0.95, bright_follow=1.2)
    o *= 1 + 0.18 * np.sin(2 * np.pi * 31 * t)                      # reedy diaphone roughness
    o += 0.35 * np.sin(osc_phase(f * 0.5 * pitch)) * env             # chest-shaking sub
    o += 0.06 * bp(r.standard_normal(n), 180, 1400) * env            # air through the horn
    o = np.tanh(1.6 * peaknorm(o))
    o = lp(o, 2300 - 900 * far, 2)
    o = pad_to(o, n + nsamp(tail))
    o = echoes(o, [(0.42, -9), (0.88, -14), (1.45, -20)], 1300)
    st = stereo_reverb(pan_st(peaknorm(o), 0.0), 4.0, 0.55 + 0.3 * far, 1800, 0.04, seed=11)
    return trim_tail(st)


# ---------------------------------------------------------------- metal: chains, gears, lever, slam
_CLINKS = []


def clink_bank():
    if not _CLINKS:
        r = np.random.default_rng(77)
        for k in range(14):
            n = nsamp(0.09)
            exc = np.zeros(n)
            exc[0] = 1.0
            exc[:nsamp(0.002)] += 0.3 * r.standard_normal(nsamp(0.002))
            fr = r.uniform(1500, 6200, 5)
            c = resonate(exc, fr, r.uniform(0.008, 0.035, 5), r.uniform(0.4, 1.0, 5))
            c += 0.5 * resonate(exc, r.uniform(350, 900, 2), [0.012, 0.02], [1, 0.6])
            _CLINKS.append(peaknorm(c))
    return _CLINKS


def chain_rattle(dur, rate=55, seed=3, env_fn=None, heavy=0.5):
    """a heavy chain running over a sprocket: dense link clinks + periodic links-over-teeth clacks + low knock"""
    r = np.random.default_rng(seed)
    bank = clink_bank()
    out = np.zeros((nsamp(dur + 0.2), 2))
    t = 0.0
    while t < dur:
        a = 1.0 if env_fn is None else env_fn(t / dur)
        add_at(out, pan_st(bank[r.integers(len(bank))], r.uniform(-0.5, 0.5)), t, a * r.uniform(0.25, 1.0) ** 1.5)
        t += r.exponential(1 / rate)
    tk = tt(dur + 0.2)
    clack = np.zeros(len(tk))
    k = 0.0
    while k < dur:
        a = 1.0 if env_fn is None else env_fn(k / dur)
        clack[nsamp(k)] = a * r.uniform(0.6, 1.0)
        k += 1 / 11.0 * r.uniform(0.9, 1.1)
    knock = resonate(clack, [180, 410, 760, 1250], [0.05, 0.04, 0.03, 0.02], [1, .8, .5, .3])
    out += pan_st(heavy * peaknorm(knock) * 0.8, 0.0)
    return out


def gear_grind(dur, seed=5):
    """giant gears: teeth impacts at a slowly rising rate through steel resonances + motor rumble + grit"""
    r = np.random.default_rng(seed)
    t = tt(dur)
    rate = 16 + 10 * smoothstep(t / dur)
    ph = np.cumsum(rate) / SR
    imp = np.zeros(len(t))
    idx = np.where(np.diff(np.floor(ph)) > 0)[0]
    imp[idx] = r.uniform(0.6, 1.0, len(idx))
    teeth = resonate(imp, [140, 330, 610, 980, 1720], [0.06, 0.05, 0.04, 0.03, 0.02], [1, .9, .6, .4, .25])
    mot = lp(bl_saw(48 + 6 * smoothstep(t / dur), 20, 900), 300, 2)
    grit = bp(r.standard_normal(len(t)), 900, 4000) * (0.5 + 0.5 * uniform_filter1d(
        np.abs(r.standard_normal(len(t))), nsamp(0.02)))
    o = peaknorm(teeth) + 0.5 * peaknorm(mot) + 0.18 * peaknorm(grit)
    return o * adsr(len(t), 0.15, 0.2)


def metal_scream(dur, f0=950, f1=1500, seed=7):
    """stick-slip bowed steel: a narrow resonant squeal (+ inharmonic partials) with jittery friction AM"""
    r = np.random.default_rng(seed)
    t = tt(dur)
    f = f0 * (f1 / f0) ** smoothstep(t / dur) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
    am = 0.55 + 0.45 * np.sin(2 * np.pi * (38 + 12 * np.sin(2 * np.pi * 0.7 * t)) * t)
    am *= uniform_filter1d(r.uniform(0.3, 1.0, len(t)), nsamp(0.012))
    o = np.zeros(len(t))
    for m, a in [(1.0, 1.0), (2.13, 0.45), (3.41, 0.25), (4.9, 0.12)]:
        o += a * np.sin(osc_phase(f * m))
    o *= am
    o += 0.25 * bp(r.standard_normal(len(t)), 1500, 6000) * am
    return o * adsr(len(t), 0.25, 0.15)


def chains_tease():
    o = chain_rattle(0.75, 50, 3, lambda u: np.sin(np.pi * min(1, u * 1.15)) ** 0.6, 0.6)
    return stereo_reverb(o, 1.2, 0.3, 4000)


def chains_scream():
    """S12 b2: gears turning, chains screaming, the leaf groaning up (2.8 s)"""
    d = 2.8
    o = chain_rattle(d, 70, 4, lambda u: smoothstep(u / 0.15) * (1 - 0.3 * u), 1.0)
    o = pad_to(o, nsamp(d + 0.3))
    g = gear_grind(d, 6)
    add_at(o, pan_st(g, -0.2), 0.0, 0.9)
    sc = metal_scream(d - 0.4, 900, 1600, 8)
    add_at(o, pan_st(sc, 0.3), 0.35, 0.35)
    sc2 = metal_scream(d - 0.9, 620, 1050, 9)
    add_at(o, pan_st(sc2, -0.4), 0.8, 0.22)
    o = np.tanh(1.3 * peaknorm(o))
    return stereo_reverb(o, 2.2, 0.35, 3500, 0.03)


def lever_clunk():
    """ratchet clicks as the steel lever travels, then the heavy CLUNK into its stop (PRE 0.16 s)"""
    o = np.zeros(nsamp(1.4))
    exc = np.zeros(nsamp(0.05))
    exc[0] = 1
    for k, tk in enumerate([0.0, 0.05, 0.10]):
        c = resonate(exc, [1800, 2900, 4300], [0.01, 0.008, 0.006], [1, .7, .4])
        add_at(o, peaknorm(c), tk, 0.25 + 0.05 * k)
    body = thud(0.7, 105, 42, 0.18, 0.02, 0.45, 500, 2.2, 0.45)
    imp = np.zeros(nsamp(1.2))
    imp[0] = 1
    ring = resonate(imp, [182, 437, 811, 1290, 2210], [0.35, 0.22, 0.13, 0.08, 0.05], [1, .8, .55, .35, .2])
    add_at(o, body, 0.16, 1.0)
    add_at(o, peaknorm(ring), 0.16, 0.55)
    add_at(o, click(0.004, 1200, 9000, 0.001), 0.16, 0.6)
    return stereo_reverb(peaknorm(o), 0.9, 0.3, 4000, 0.01)


def steel_slam():
    """Eli's hands + body hitting the rising steel lip: huge low thud + ringing plate + latch clank"""
    o = thud(1.2, 88, 36, 0.32, 0.03, 0.5, 600, 2.6, 0.55)
    imp = np.zeros(nsamp(1.6))
    imp[:nsamp(0.003)] = rng.standard_normal(nsamp(0.003))
    ring = resonate(imp, [97, 233, 415, 688, 1022, 1530, 2380], [0.9, 0.7, 0.5, 0.35, 0.25, 0.15, 0.1],
                    [1, .9, .8, .6, .45, .3, .2])
    o = pad_to(o, nsamp(1.6))
    o += 0.6 * peaknorm(ring)
    add_at(o, click(0.005, 800, 9000, 0.0012), 0.0, 0.8)
    add_at(o, peaknorm(resonate(imp[:nsamp(0.3)], [1240, 1890, 3020], [0.05, 0.04, 0.03], [1, .7, .4])), 0.09, 0.3)
    o = np.tanh(1.4 * peaknorm(o))
    return stereo_reverb(pan_st(o, 0), 1.8, 0.35, 3500, 0.02)


def cage_drop():
    """wire crab cage on a wooden frame dropped on wet concrete: frame thud + wire mesh rattle + a bounce"""
    o = np.zeros((nsamp(1.2), 2))
    add_at(o, pan_st(thud(0.5, 130, 60, 0.09, 0.02, 0.6, 700, 1.8, 0.5), -0.1), 0.0, 1.0)
    add_at(o, chain_rattle(0.35, 160, 12, lambda u: np.exp(-u * 4), 0.0), 0.0, 0.55)
    add_at(o, pan_st(thud(0.3, 150, 80, 0.05, 0.01, 0.5, 900, 1.5, 0.4), 0.1), 0.19, 0.4)
    add_at(o, chain_rattle(0.2, 120, 13, lambda u: np.exp(-u * 5), 0.0), 0.19, 0.3)
    splash = hp(rng.standard_normal(nsamp(0.25)), 1800) * np.exp(-tt(0.25) / 0.05)
    add_at(o, pan_st(splash, 0.0), 0.0, 0.25)
    return stereo_reverb(o, 0.9, 0.25, 4000)


def rope_thud():
    """heavy wet rope coil slapping onto concrete"""
    o = thud(0.5, 95, 48, 0.11, 0.02, 0.7, 600, 1.6, 0.35)
    sl = bp(rng.standard_normal(nsamp(0.12)), 300, 2500) * np.exp(-tt(0.12) / 0.02)
    o = pad_to(o, nsamp(0.7))
    add_at(o, sl, 0.0, 0.6)
    add_at(o, hp(rng.standard_normal(nsamp(0.2)), 2200) * np.exp(-tt(0.2) / 0.04), 0.01, 0.25)
    add_at(o, 0.4 * thud(0.25, 110, 60, 0.05, 0.01, 0.5, 600, 1.3, 0.3), 0.09)
    return stereo_reverb(pan_st(peaknorm(o), 0.15), 0.8, 0.2, 4000)


def pier_creak(d=1.7, seed=21):
    """metallic pier creak: stick-slip impulses (rate wandering) exciting rusty steel modes + a low groan"""
    r = np.random.default_rng(seed)
    t = tt(d)
    rate = 14 + 22 * np.sin(np.pi * t / d) + 5 * np.sin(2 * np.pi * 1.7 * t)
    ph = np.cumsum(rate) / SR
    imp = np.zeros(len(t))
    idx = np.where(np.diff(np.floor(ph)) > 0)[0]
    imp[idx] = r.uniform(0.4, 1.0, len(idx))
    o = resonate(imp, [143, 311, 587, 922, 1430, 2210], [0.09, 0.07, 0.05, 0.04, 0.03, 0.02],
                 [1, .9, .7, .45, .3, .15])
    o = peaknorm(o) * np.sin(np.pi * t / d) ** 0.6
    groan = lp(bl_saw(np.full(len(t), 55.0), 20, 800), 260) * uniform_filter1d(imp, nsamp(0.03)) * 30
    o += 0.4 * peaknorm(groan) * np.sin(np.pi * t / d)
    return stereo_reverb(pan_st(peaknorm(o), -0.3), 2.0, 0.4, 3000, 0.03)


# ---------------------------------------------------------------- electric lamp THUNK (+ fizz)
def lamp_thunk(seed, dist=0.0):
    r = np.random.default_rng(seed)
    o = thud(0.4, 150, 68, 0.07, 0.012, 0.35, 700, 2.0, 0.55)
    o = pad_to(o, nsamp(0.7))
    imp = np.zeros(nsamp(0.3))
    imp[0] = 1
    add_at(o, peaknorm(resonate(imp, [260, 590, 1130], [0.05, 0.03, 0.02], [1, .6, .3])), 0.0, 0.45)
    tf = tt(0.22)
    fizz = hp(r.standard_normal(len(tf)), 3500) * (r.uniform(0, 1, len(tf)) > 0.82) * np.exp(-tf / 0.06)
    add_at(o, fizz, 0.005, 0.35)
    th = tt(0.3)
    hum = lp(bl_saw(100 * (1 - 0.25 * th / 0.3), 15, 1500), 1500) * np.exp(-th / 0.07)
    add_at(o, hum, 0.0, 0.18)
    o = lp(peaknorm(o), 7000 - 3500 * dist, 2)
    return stereo_reverb(pan_st(o, r.uniform(-0.5, 0.5)), 1.4, 0.3 + 0.25 * dist, 3500, 0.02)


# ---------------------------------------------------------------- footsteps on wet concrete
def wet_step(seed, heel=1.0, bare=False):
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(0.3))
    slap = bp(r.standard_normal(nsamp(0.06)), 250 if bare else 400, 2600) * np.exp(-tt(0.06) / (0.012 if bare else 0.008))
    add_at(o, slap, 0.0, 1.0 * heel)
    add_at(o, thud(0.12, 120, 60, 0.03, 0.008, 0.2, 400, 1.2, 0.2), 0.0, 0.5 * heel)
    sp = hp(r.standard_normal(nsamp(0.12)), 1800) * np.exp(-tt(0.12) / 0.035) * (0.5 + r.uniform(0, 1, nsamp(0.12)))
    add_at(o, lp(sp, 9000), 0.004, 0.45 if not bare else 0.6)
    toe = bp(r.standard_normal(nsamp(0.04)), 600, 3500) * np.exp(-tt(0.04) / 0.008)
    add_at(o, toe, r.uniform(0.045, 0.07), 0.35)
    return o


def run_loop(dur, seed=31, period=0.165, runners=2, env_fn=None):
    """two runners slapping down the wet causeway: interleaved steps with human jitter"""
    r = np.random.default_rng(seed)
    out = np.zeros((nsamp(dur + 0.4), 2))
    for k in range(runners):
        t = r.uniform(0, period) + k * period * 0.47
        g = 1.0 if k == 0 else 0.6
        pan = -0.25 if k == 0 else 0.35
        j = 0
        while t < dur:
            a = 1.0 if env_fn is None else env_fn(t / dur)
            s = wet_step(seed * 100 + k * 1000 + j, heel=r.uniform(0.7, 1.0))
            add_at(out, pan_st(s, pan + 0.08 * (j % 2 * 2 - 1)), t, g * a * r.uniform(0.75, 1.0))
            t += period * r.uniform(0.93, 1.07)
            j += 1
    out = out[:nsamp(dur)]
    out *= adsr(len(out), 0.01, 0.06)[:, None]
    return stereo_reverb(out, 0.7, 0.15, 5000)


def mimic_steps(d=2.2, seed=41):
    """slow stiff barefoot wet footfalls of four figures + a low presence swell"""
    r = np.random.default_rng(seed)
    out = np.zeros((nsamp(d + 0.6), 2))
    for k in range(4):
        t = r.uniform(0.0, 0.35)
        pan = [-0.6, -0.2, 0.25, 0.6][k]
        j = 0
        while t < d:
            add_at(out, pan_st(wet_step(seed * 50 + k * 20 + j, 0.6, bare=True), pan), t, r.uniform(0.5, 0.9))
            t += r.uniform(0.55, 0.7)
            j += 1
    tt_ = tt(d + 0.6)
    sw = lp(rng.standard_normal(len(tt_)), 220, 2) * smoothstep(tt_ / 1.2) * (1 - smoothstep((tt_ - d) / 0.6))
    out += pan_st(0.6 * peaknorm(sw) * np.max(np.abs(out)), 0)
    return stereo_reverb(out, 1.6, 0.35, 3000, 0.03)


def skid():
    """rubber sole skidding on wet concrete: squeal + scrape + splash"""
    d = 0.5
    t = tt(d)
    f = 1150 * (1 - 0.25 * t / d) * (1 + 0.03 * np.sin(2 * np.pi * 37 * t))
    am = uniform_filter1d(rng.uniform(0.2, 1.0, len(t)), nsamp(0.008))
    sq = (np.sin(osc_phase(f)) + 0.4 * np.sin(2 * osc_phase(f))) * am * np.sin(np.pi * t / d) ** 0.5
    sc = bp(rng.standard_normal(len(t)), 700, 5000) * am * np.exp(-t / 0.25)
    o = 0.35 * sq + 0.8 * sc
    add_at(o, hp(rng.standard_normal(nsamp(0.2)), 1500) * np.exp(-tt(0.2) / 0.05), 0.0, 0.5)
    o *= adsr(len(o), 0.005, 0.08)
    return stereo_reverb(pan_st(peaknorm(o), 0.2), 0.7, 0.2, 5000)


def slip_fall():
    """Marcus slipping flat onto his back: squeak, body slap + thud, splash"""
    o = np.zeros(nsamp(1.0))
    tq = tt(0.14)
    add_at(o, np.sin(osc_phase(1500 * (1 - 0.4 * tq / 0.14))) * np.sin(np.pi * tq / 0.14), 0.0, 0.25)
    add_at(o, thud(0.6, 100, 42, 0.13, 0.02, 0.6, 700, 2.0, 0.5), 0.12, 1.0)
    add_at(o, bp(rng.standard_normal(nsamp(0.08)), 300, 3000) * np.exp(-tt(0.08) / 0.015), 0.12, 0.7)
    add_at(o, hp(rng.standard_normal(nsamp(0.35)), 1500) * np.exp(-tt(0.35) / 0.07), 0.13, 0.45)
    return stereo_reverb(pan_st(peaknorm(o), -0.1), 0.9, 0.22, 4500)


# ---------------------------------------------------------------- body horror: crack, squelch, shriek, grab
def bone_crack():
    r = np.random.default_rng(61)
    o = np.zeros(nsamp(0.6))
    for k in range(6):
        add_at(o, click(0.006, 1200, 10000, 0.0015), k * 0.0045 + r.uniform(0, 0.002), r.uniform(0.5, 1.0))
    add_at(o, bp(r.standard_normal(nsamp(0.1)), 700, 3500) * np.exp(-tt(0.1) / 0.022), 0.0, 0.8)
    imp = np.zeros(nsamp(0.15))
    imp[0] = 1
    add_at(o, peaknorm(resonate(imp, [1240, 2380, 3710], [0.02, 0.015, 0.01], [1, .7, .4])), 0.002, 0.5)
    add_at(o, thud(0.25, 170, 80, 0.045, 0.008, 0.3, 600, 1.5, 0.5), 0.0, 0.8)
    g = grains(0.05, 700, 1000, 6000, (0.0005, 0.002), None, 62)
    add_at(o, peaknorm(g), 0.012, 0.35)
    return stereo_reverb(pan_st(np.tanh(1.5 * peaknorm(o)), 0.0), 0.5, 0.18, 6000)


def wet_squelch(d=1.3, seed=71):
    """neck stretching / jaw unhinging: gooey band-swept noise, tendon creaks, bubbles"""
    r = np.random.default_rng(seed)
    t = tt(d)
    goo = noise_sweep(d, 260, 750, q=1.3, curve=0.7)
    am = uniform_filter1d(np.abs(r.standard_normal(len(t))), nsamp(0.04)) * (
        0.6 + 0.4 * np.sin(2 * np.pi * 9 * t + 2 * np.sin(2 * np.pi * 2.3 * t)))
    o = peaknorm(goo * am)
    rate = 18 + 25 * t / d
    ph = np.cumsum(rate) / SR
    imp = np.zeros(len(t))
    idx = np.where(np.diff(np.floor(ph)) > 0)[0]
    imp[idx] = r.uniform(0.3, 1.0, len(idx))
    tend = resonate(imp, [210, 480, 900], [0.03, 0.025, 0.015], [1, .7, .4])
    o += 0.5 * peaknorm(tend)
    for k in range(22):
        tb = r.uniform(0, d - 0.06)
        db_ = r.uniform(0.015, 0.045)
        tb_ = tt(db_)
        fb = r.uniform(180, 520) * (1 + 1.8 * tb_ / db_)
        add_at(o, np.sin(osc_phase(fb)) * np.sin(np.pi * tb_ / db_) ** 2, tb, r.uniform(0.2, 0.55))
    o *= adsr(len(o), 0.06, 0.2)
    return stereo_reverb(pan_st(np.tanh(1.4 * peaknorm(o)), 0.1), 0.8, 0.2, 4000)


def shriek(d=1.15, seed=81):
    """distorted inhuman shriek: detuned formant voices + tritone growl, fast vibrato, ring-mod, noise scream"""
    r = np.random.default_rng(seed)
    t = tt(d)
    cont = 520 * (1 + 0.75 * smoothstep(t / 0.22)) * (1 - 0.3 * smoothstep((t - 0.6) / (d - 0.6)))
    vib = 1 + 0.045 * np.sin(2 * np.pi * 9.5 * t) + 0.02 * uniform_filter1d(r.standard_normal(len(t)), 400) * 8
    env = smoothstep(t / 0.05) * (1 - smoothstep((t - d + 0.35) / 0.35))
    src = np.zeros(len(t))
    for m, a in [(1.0, 1.0), (1.013, 0.8), (0.707, 0.6), (0.5, 0.4)]:
        src += a * saw_stack(cont * m * vib, env, nh=40, fmax=9000, tilt=0.8)
    o = np.zeros(len(t))
    for fc, a in [(950, 1.0), (1750, 0.8), (3100, 0.55), (4300, 0.35)]:
        o += a * bp(src, fc * 0.85, fc * 1.15)
    o += 0.45 * bp(r.standard_normal(len(t)), 2200, 7000) * env
    o = 0.7 * o + 0.3 * o * np.sin(2 * np.pi * 83 * t)
    o = np.tanh(3.0 * peaknorm(o))
    return stereo_reverb(pan_st(peaknorm(o), 0.0), 1.5, 0.35, 5000, 0.02)


def pale_grab():
    """the pale hand shooting out of the fog (whoosh, PRE 0.28 s) and clamping on: wet slap + bony clack"""
    o = np.zeros(nsamp(1.0))
    wh = noise_sweep(0.3, 300, 2600, q=1.1, curve=1.4) * smoothstep(tt(0.3) / 0.25)
    add_at(o, wh, 0.0, 0.5)
    add_at(o, wet_squelch(0.3, 72).mean(1), 0.28, 0.9)
    imp = np.zeros(nsamp(0.2))
    imp[0] = 1
    add_at(o, peaknorm(resonate(imp, [900, 1700, 2600], [0.02, 0.015, 0.01], [1, .7, .4])), 0.28, 0.5)
    add_at(o, thud(0.3, 130, 60, 0.06, 0.01, 0.4, 500, 1.5, 0.4), 0.28, 0.8)
    return stereo_reverb(pan_st(peaknorm(o), 0.3), 1.0, 0.25, 4000)


def wet_drag(d=1.6):
    """Marcus yanked backwards into the fog: body sliding on wet concrete, receding into the white"""
    t = tt(d)
    r = np.random.default_rng(91)
    sc = lp(r.standard_normal(len(t)), 900, 2) + 0.4 * bp(r.standard_normal(len(t)), 900, 4000)
    am = 0.4 + uniform_filter1d(np.abs(r.standard_normal(len(t))), nsamp(0.035)) * 1.4
    rec = np.exp(-t / 0.7)
    o = sc * am * rec
    o = sosfilt(bq('low', 4000), o)
    o = peaknorm(o)
    wh = noise_sweep(0.35, 2200, 400, q=1.0) * np.exp(-tt(0.35) / 0.15)
    add_at(o, wh, 0.0, 0.7)
    for k in range(5):
        add_at(o, hp(r.standard_normal(nsamp(0.1)), 1500) * np.exp(-tt(0.1) / 0.03), 0.1 + k * 0.22,
               0.5 * np.exp(-k * 0.4))
    o *= adsr(len(o), 0.005, 0.25)
    return stereo_reverb(pan_st(o, np.linspace(0.0, 0.7, len(o))), 2.0, 0.45, 2500, 0.03)


def shove():
    o = thud(0.35, 125, 60, 0.05, 0.01, 0.5, 600, 1.5, 0.5)
    o = pad_to(o, nsamp(0.5))
    add_at(o, bp(rng.standard_normal(nsamp(0.18)), 1500, 6000) * np.sin(np.pi * tt(0.18) / 0.18), 0.0, 0.35)
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.6, 0.15, 5000)


def yank():
    o = noise_sweep(0.22, 600, 2600, q=1.0, curve=0.8) * np.sin(np.pi * tt(0.22) / 0.22)
    o = pad_to(o, nsamp(0.45))
    add_at(o, thud(0.25, 120, 70, 0.04, 0.01, 0.4, 600, 1.3, 0.4), 0.16, 0.6)
    return stereo_reverb(pan_st(peaknorm(o), -0.2), 0.6, 0.15, 5000)


def hug_rustle():
    d = 0.5
    o = bp(rng.standard_normal(nsamp(d)), 800, 5000) * np.sin(np.pi * tt(d) / d) ** 1.5
    add_at(o, thud(0.25, 90, 55, 0.05, 0.01, 0.4, 400, 1.1, 0.2), 0.05, 0.8)
    return stereo_reverb(pan_st(peaknorm(o), 0), 0.5, 0.12, 4000)


def neck_click():
    """loud dry vertebra CLICK: soft gristle crackle lead-in (PRE 0.14 s) then a double snap"""
    o = np.zeros(nsamp(0.6))
    g = grains(0.14, 220, 1500, 6000, (0.0005, 0.002), lambda u: u ** 2, 101)
    add_at(o, peaknorm(g), 0.0, 0.12)
    for k, (dt, a) in enumerate([(0.14, 1.0), (0.152, 0.7)]):
        add_at(o, click(0.004, 1500, 11000, 0.0008), dt, a)
        imp = np.zeros(nsamp(0.06))
        imp[0] = 1
        add_at(o, peaknorm(resonate(imp, [1900, 3300, 5200], [0.008, 0.006, 0.004], [1, .6, .4])), dt, 0.6 * a)
    add_at(o, thud(0.15, 190, 90, 0.03, 0.006, 0.2, 600, 1.4, 0.5), 0.14, 0.6)
    return pan_st(np.tanh(1.3 * peaknorm(reverb(o, 0.25, 0.08, 7000))), 0)


# ---------------------------------------------------------------- tonal stingers
def piano_note(m=63, cents=-22, dur=4.5):
    """one soft, slightly out-of-tune piano note: stiff-string partials, 3 detuned strings, hammer felt"""
    f = mtof(m) * 2 ** (cents / 1200)
    t = tt(dur)
    B = 0.00035
    o = np.zeros(len(t))
    for n in range(1, 14):
        fn = n * f * np.sqrt(1 + B * n * n)
        if fn > 9000:
            break
        a = 1 / n ** 1.4 * np.exp(-n * 0.12)
        tau1, tau2 = 0.35 / (1 + 0.3 * n), 3.2 / (1 + 0.35 * n)
        e = 0.6 * np.exp(-t / tau1) + 0.4 * np.exp(-t / tau2)
        for dc in (-0.9, 0.0, 1.1):
            o += a * e * np.sin(osc_phase(np.full(len(t), fn * 2 ** (dc / 1200))) + n * dc)
    o += 0.2 * lp(rng.standard_normal(len(t)), 1800) * np.exp(-t / 0.008)
    o *= adsr(len(t), 0.002, 0.3)
    return stereo_reverb(pan_st(peaknorm(o), 0.0), 3.2, 0.55, 4000, 0.03)


def heartbeat(n_beats=2, bpm=72, soft=1.0):
    per = 60 / bpm
    o = np.zeros(nsamp(per * n_beats + 0.6))
    for k in range(n_beats):
        add_at(o, thud(0.3, 70, 42, 0.07, 0.015, 0.25, 250, 1.4, 0.18), k * per, 1.0)
        add_at(o, thud(0.25, 80, 48, 0.05, 0.012, 0.2, 250, 1.3, 0.15), k * per + 0.24, 0.6)
    o = lp(o, 600, 2)
    return pan_st(peaknorm(o), 0) * soft


def horror_sting():
    """reverse swell (PRE 0.5 s) into a dissonant stab: sub boom + low brass cluster + screeching high strings
    + bowed-metal ring"""
    pre = 0.5
    d = 2.6
    o = np.zeros(nsamp(pre + d))
    tsw = tt(pre)
    sw = lp(rng.standard_normal(len(tsw)), 2500) * (tsw / pre) ** 3
    add_at(o, sw, 0.0, 0.5)
    th = tt(d)
    boom = thud(d, 75, 32, 0.55, 0.04, 0.4, 400, 2.4, 0.4)
    add_at(o, boom, pre, 1.0)
    env = smoothstep(th / 0.015) * np.exp(-th / 0.5)
    br = np.zeros(len(th))
    for mm in (38, 39, 45):
        br += saw_stack(np.full(len(th), mtof(mm)), env, 40, 2500, 1.0, 1.0)
    add_at(o, lp(br, 1800), pre, 0.45 / 3 * 3)
    envs = smoothstep(th / 0.01) * np.exp(-th / 0.9)
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * 13 * th)
    hs = np.zeros(len(th))
    for mm in (86, 87, 92):
        hs += saw_stack(mtof(mm) * (1 + 0.006 * np.sin(2 * np.pi * 6 * th)), envs * trem, 8, 9000, 1.2)
    add_at(o, hs, pre, 0.25)
    imp = np.zeros(len(th))
    imp[:nsamp(0.004)] = rng.standard_normal(nsamp(0.004))
    ring = resonate(imp, [2213, 3517, 4890, 6377], [0.9, 0.7, 0.5, 0.4], [1, .8, .6, .4])
    add_at(o, peaknorm(ring), pre, 0.12)
    return stereo_reverb(pan_st(np.tanh(1.2 * peaknorm(o)), 0), 2.6, 0.45, 4000, 0.03)


def stare_ring(d):
    """ear-ringing tone + glassy beating partials + a sub swell; cut sharply at the next cut"""
    t = tt(d)
    e = smoothstep(t / (0.7 * d))
    o = 0.5 * np.sin(osc_phase(np.full(len(t), 6900.0))) * e
    for f in (4410, 4437, 5120, 5151):
        o += 0.18 * np.sin(osc_phase(np.full(len(t), float(f)))) * e
    o += 0.9 * np.sin(osc_phase(np.full(len(t), 36.7))) * e + 0.3 * np.sin(osc_phase(np.full(len(t), 73.4))) * e
    o += 0.15 * lp(rng.standard_normal(len(t)), 300) * e
    o *= adsr(len(t), 0.05, 0.015)
    return stereo_reverb(pan_st(peaknorm(o), 0), 1.0, 0.15, 9000)[:len(t) + nsamp(0.02)]


def realization():
    """'It was Toby.': reverse cymbal (PRE 0.6 s) into a low soft piano cluster + sub swell"""
    pre = 0.6
    o = np.zeros((nsamp(pre + 3.5), 2))
    rc = i_cymbal(pre, 1.0, swell=True)
    add_at(o, pan_st(lp(rc, 7000), 0), 0.0, 0.25)
    for mm, a in [(38, 1.0), (39, 0.8), (45, 0.6), (50, 0.4)]:
        add_at(o, piano_note(mm, 0, 3.4), pre, 0.4 * a)
    ts = tt(3.0)
    sub = np.sin(osc_phase(np.full(len(ts), 36.7))) * smoothstep(ts / 0.4) * np.exp(-ts / 1.2)
    add_at(o, pan_st(sub, 0), pre, 0.5)
    return o


def violin_screech(d):
    """rising violin screech: three bowed voices (cluster: root, +1 semitone, tritone) glissing up two octaves,
    vibrato + bow noise + tremolo growing; ends hard on the dead silence"""
    t = tt(d)
    u = t / d
    base = mtof(64) * 2 ** (2.0 * u ** 1.6)
    o = np.zeros(len(t))
    for k, (iv, a) in enumerate([(0, 1.0), (1, 0.8), (6, 0.6)]):
        vib = 1 + (0.004 + 0.012 * u) * np.sin(2 * np.pi * (5.5 + 1.5 * k) * t + k)
        f = base * 2 ** (iv / 12) * vib
        o += a * saw_stack(f, np.ones(len(t)), 30, 9000, 1.1)
    body = np.zeros(len(t))
    for fc, a in [(290, 0.6), (550, 1.0), (1200, 0.8), (2900, 0.7), (4500, 0.3)]:
        body += a * bp(o, fc * 0.8, fc * 1.25)
    bow = bp(rng.standard_normal(len(t)), 2500, 7000) * 0.15
    trem = 1 - (0.5 * u ** 2) * (0.5 + 0.5 * np.sin(2 * np.pi * (8 + 8 * u) * t))
    env = (0.15 + 0.85 * u ** 1.5) * trem
    o = (peaknorm(body) + bow) * env
    o = np.tanh(1.4 * o)
    o *= adsr(len(o), 0.3, 0.004)
    return stereo_reverb(pan_st(peaknorm(o), 0), 1.2, 0.2, 6000)[:len(o)]


def bass_boom(d=3.2):
    """massive sub boom: 50->27 Hz sine drop + distorted harmonics + impact + low brass 'braam' cluster"""
    t = tt(d)
    f = 27 + 23 * np.exp(-t / 0.12)
    s = np.sin(osc_phase(f)) * np.exp(-t / 1.3)
    s = np.tanh(2.2 * s) + 0.3 * np.sin(2 * osc_phase(f)) * np.exp(-t / 0.6)
    s += 0.5 * lp(rng.standard_normal(len(t)), 2000) * np.exp(-t / 0.04)
    s += 0.4 * bp(rng.standard_normal(len(t)), 120, 600) * np.exp(-t / 0.12)
    env = smoothstep(t / 0.02) * np.exp(-t / 1.1)
    br = np.zeros(len(t))
    for mm in (26, 27, 33, 38):
        br += saw_stack(np.full(len(t), mtof(mm)), env, 40, 1400, 1.0, 1.2)
    s += 0.5 * lp(peaknorm(br), 900)
    s *= adsr(len(t), 0.001, 0.4)
    return stereo_reverb(pan_st(peaknorm(s), 0), 3.0, 0.4, 1500, 0.03)


def snap_hit():
    """S02 b1 head snap: fast whoosh into a low dark hit + a short dissonant high stab"""
    o = np.zeros(nsamp(1.6))
    wh = noise_sweep(0.18, 500, 3200, q=1.0, curve=1.2) * smoothstep(tt(0.18) / 0.15)
    add_at(o, wh, 0.0, 0.4)
    add_at(o, thud(1.0, 85, 38, 0.3, 0.03, 0.4, 400, 2.0, 0.4), 0.16, 1.0)
    th = tt(0.6)
    st_ = np.zeros(len(th))
    for mm in (86, 87):
        st_ += saw_stack(np.full(len(th), mtof(mm)), np.exp(-th / 0.2), 6, 9000)
    add_at(o, st_, 0.16, 0.12)
    return stereo_reverb(pan_st(np.tanh(peaknorm(o) * 1.2), 0), 1.6, 0.35, 4000)


def portrait_hit(seed, low=1.0, bellm=None):
    """1-second portrait cuts: short reversed whoosh (PRE 0.25 s) -> dull thump + inharmonic dark ting"""
    r = np.random.default_rng(seed)
    o = np.zeros(nsamp(2.0))
    tw = tt(0.25)
    add_at(o, lp(r.standard_normal(len(tw)), 2500) * (tw / 0.25) ** 3, 0.0, 0.35)
    add_at(o, thud(0.6, 80 * low, 40 * low, 0.18, 0.03, 0.3, 300, 1.8, 0.35), 0.25, 1.0)
    if bellm is not None:
        add_at(o, bell(mtof(bellm), 1.6, 0.8, ratios=(1, 2.32, 3.17, 4.53), amps=(1, .5, .3, .15)), 0.25, 0.25)
    return stereo_reverb(pan_st(peaknorm(o), 0), 2.0, 0.4, 4000, 0.02)


def flash_click():
    """chunky plastic flashlight switch (press + release) with a tiny bulb ping"""
    o = np.zeros(nsamp(0.4))
    imp = np.zeros(nsamp(0.05))
    imp[0] = 1
    for dt, a in [(0.0, 1.0), (0.032, 0.6)]:
        add_at(o, click(0.003, 1500, 9000, 0.0008), dt, a)
        add_at(o, peaknorm(resonate(imp, [1300, 2600, 4100], [0.008, 0.006, 0.004], [1, .6, .4])), dt, 0.5 * a)
        add_at(o, thud(0.05, 420, 300, 0.01, 0.004, 0.1, 1200, 1.0, 0.2), dt, 0.3 * a)
    add_at(o, 0.06 * np.sin(osc_phase(np.full(nsamp(0.25), 7200.0))) * np.exp(-tt(0.25) / 0.08), 0.035)
    return reverb(peaknorm(o), 0.3, 0.08)


def rifle_bolt():
    """bolt-action cycle: handle up, slide back, slide forward, LOCK clack, handle down"""
    o = np.zeros(nsamp(0.8))
    imp = np.zeros(nsamp(0.1))
    imp[0] = 1

    def met(fr, tau, a, t0):
        add_at(o, click(0.003, 2000, 12000, 0.0007), t0, a)
        add_at(o, peaknorm(resonate(imp, fr, tau, [1, .7, .5, .3][:len(fr)])), t0, 0.6 * a)
    met([2100, 3400, 5200], [0.015, 0.012, 0.008], 0.6, 0.0)
    sl = bp(rng.standard_normal(nsamp(0.07)), 1500, 7000) * np.sin(np.pi * tt(0.07) / 0.07)
    add_at(o, sl, 0.08, 0.35)
    met([1600, 2700, 4300], [0.02, 0.015, 0.01], 0.6, 0.15)
    add_at(o, sl[::-1], 0.22, 0.35)
    met([1800, 2900, 4700, 6800], [0.03, 0.025, 0.018, 0.012], 1.0, 0.29)
    add_at(o, thud(0.1, 180, 110, 0.02, 0.006, 0.2, 900, 1.2, 0.3), 0.29, 0.5)
    met([2300, 3900], [0.012, 0.008], 0.55, 0.37)
    return stereo_reverb(pan_st(peaknorm(o), 0.1), 1.2, 0.2, 6000)


def klaxon_loop(d, hi=1040.0, lo=780.0, per=0.42):
    """shrill two-tone alarm horn (hi/lo alternating), horn-bell resonance, big plaza reverb"""
    t = tt(d)
    sel = (np.floor(t / per) % 2 == 0)
    f = np.where(sel, hi, lo)
    f = uniform_filter1d(f, nsamp(0.008))
    s = 0.7 * bl_square(f, 25, 9000) + 0.4 * bl_saw(f, 30, 9000) + 0.35 * bl_saw(f * 1.012, 30, 9000)
    s += 0.12 * bp(rng.standard_normal(len(t)), 800, 5000)
    seg = np.mod(t, per)
    gate = smoothstep(seg / 0.012) * (1 - smoothstep((seg - per + 0.03) / 0.03))
    s *= 0.75 + 0.25 * gate
    s = np.tanh(2.0 * s)
    o = bp(s, 600, 5000) + 0.5 * bp(s, 1800, 2600)
    o *= adsr(len(o), 0.02, 0.02)
    return stereo_reverb(pan_st(peaknorm(o), 0.2), 2.2, 0.45, 4500, 0.05)[:len(o)]


def flame_roar(d=2.2, seed=111):
    """flamethrower cannons: ignition whoomp + whoosh, turbulent roar, crackles, sub rumble"""
    r = np.random.default_rng(seed)
    t = tt(d)
    turb = 0.6 + 1.2 * uniform_filter1d(np.abs(r.standard_normal(len(t))), nsamp(0.06))
    roar = lp(r.standard_normal(len(t)), 700, 2) * 1.6 + 0.45 * bp(r.standard_normal(len(t)), 150, 2500)
    env = smoothstep(t / 0.12) * (1 - smoothstep((t - d + 0.7) / 0.7))
    o = peaknorm(roar * turb * env)
    wh = noise_sweep(0.45, 160, 1900, q=0.9, curve=0.6) * np.sin(np.pi * tt(0.45) / 0.45)
    add_at(o, wh, 0.0, 0.8)
    add_at(o, thud(0.6, 70, 32, 0.2, 0.03, 0.6, 300, 2.0, 0.3), 0.0, 0.8)
    cr = grains(d, 70, 1500, 7000, (0.0008, 0.003), lambda u: (1 - u) ** 0.5, seed + 1)
    o += 0.3 * peaknorm(cr[:len(o)]) * env
    o += 0.4 * lp(r.standard_normal(len(t)), 80) * 6 * env
    o = np.tanh(1.5 * peaknorm(o))
    st = stereo_reverb(pan_st(o, np.linspace(-0.3, 0.3, len(o))), 1.3, 0.28, 3500)
    return st


def fog_swallow(d=1.6):
    """the fog closing over Caleb: swelling dark breathy roar + low dissonant tone, closing with a muffled whump"""
    t = tt(d)
    sw = lp(rng.standard_normal(len(t)), 900, 2) * smoothstep(t / (0.75 * d)) ** 1.5
    tone = (np.sin(osc_phase(np.full(len(t), 73.4))) + 0.8 * np.sin(osc_phase(np.full(len(t), 77.8)))) * \
        smoothstep(t / (0.8 * d))
    o = peaknorm(sw) + 0.6 * tone
    o *= 1 - smoothstep((t - 0.85 * d) / (0.15 * d)) * 0.7
    o = pad_to(o, nsamp(d + 1.2))
    add_at(o, thud(1.0, 60, 30, 0.35, 0.04, 0.6, 250, 1.6, 0.2), 0.82 * d, 0.7)
    return stereo_reverb(pan_st(peaknorm(o), 0), 2.8, 0.5, 2000, 0.03)


def gust(d=2.4, seed=121):
    """strong wind gust for the aerial (cue `wind`)"""
    t = tt(d)
    g = noise_sweep(d, 280, 950, q=0.9, curve=0.5) * np.sin(np.pi * t / d) ** 1.3
    w = noise_sweep(d, 900, 1700, q=4.0, curve=0.6) * np.sin(np.pi * t / d) ** 2 * 0.25   # whistle
    o = peaknorm(g + w)
    return pan_st(o, np.linspace(-0.6, 0.6, len(o)))


def air_swirl(d=1.4):
    """breathy air circling the ear (under Caleb's whisper)"""
    t = tt(d)
    o = bp(rng.standard_normal(len(t)), 2500, 9000) * np.sin(np.pi * t / d) ** 2
    return pan_st(peaknorm(o), 0.8 * np.cos(2 * np.pi * t / d * 0.7))


def suck_out(pre=0.45):
    """reverse whoosh that sucks the world out into the dropout (ends on the cue)"""
    t = tt(pre)
    o = lp(rng.standard_normal(len(t)), 3500) * (t / pre) ** 2.5
    o[-nsamp(0.01):] *= np.linspace(1, 0, nsamp(0.01))
    return pan_st(peaknorm(o), 0)


def ambience_bed(d, seed=131):
    """wind + ocean bed: gusty band-passed wind, low swell + lapping water against the piers"""
    r = np.random.default_rng(seed)
    n = nsamp(d)
    t = np.arange(n) / SR
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.11 * t + 1.3) * np.sin(2 * np.pi * 0.047 * t)
    wind = np.zeros(n)
    B = 4800
    zi = None
    x = r.standard_normal(n)
    for b0 in range(0, n, B):
        fc = 420 + 260 * np.sin(2 * np.pi * 0.07 * b0 / SR) + 120 * np.sin(2 * np.pi * 0.19 * b0 / SR)
        sos = bq('band', [fc / 1.6, fc * 1.6])
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        wind[b0:b0 + B], zi = sosfilt(sos, x[b0:b0 + B], zi=zi)
    wind = peaknorm(wind) * lfo
    sea = lp(r.standard_normal(n), 380, 2)
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * t / 7.3) ** 2
    sea = peaknorm(sea) * swell
    lap = np.zeros(n)
    tk = 0.3
    while tk < d:
        lb = bp(r.standard_normal(nsamp(0.5)), 250, 1600) * np.sin(np.pi * tt(0.5) / 0.5) ** 3
        add_at(lap, lb, tk, r.uniform(0.3, 0.8))
        tk += r.uniform(0.6, 1.6)
    st = np.stack([0.8 * wind + 0.9 * sea + 0.35 * peaknorm(lap), 0.8 * np.roll(wind, 9000)
                   + 0.9 * np.roll(sea, 4000) + 0.35 * np.roll(peaknorm(lap), 21000)], 1)
    return st


# =====================================================================================================
# 6. CUE TIMES, SFX RENDER, PLACEMENTS
# =====================================================================================================
LOOKS = {'hall_night', 'morning', 'midnight', 'flashlight', 'dark_blue', 'white_snap'}   # backticked looks, not cues
W_CUES = ['w_word', 'w_listening', 'w_kitchen', 'w_died', 'w_nobody', 'w_it', 'w_hurry']


def prepare(T):
    fs, fe, st = T['fs'], T['fe'], T['starts']
    c = {}
    c['pound1'] = 0.0
    c['pound2'] = fs[ws('two', 0)]
    c['pound3'] = fs[ws('morning', 0)]
    c['door_open'] = fs[ws('neighbor', 0)]
    c['pound4'] = fs[ws('pounded', 0)]
    c['key'] = fs[ws('key', 1)]
    c['breaker'] = fs[ws('word', 1)]
    c['stair_door'] = fs[ws('stairs', 1)]
    c['hall_hum'] = fs[ws('daniel', 2)]
    c['daniel_hi'] = fs[ws('morning', 2)]
    c['elevator_doors'] = fs[ws('doors', 3)]
    c['cello'] = fs[ws('silently', 3)]
    c['elevator_shut'] = fs[ws('words', 3)]
    c['knock1'] = fs[ws('knocked', 4)]
    c['knock2'] = fs[ws('door', 4)]
    c['knock3'] = c['knock2'] + 0.5
    c['bulb_buzz'] = fs[ws('hey', 4)]
    c['heartbeat'] = fs[ws('breath', 5)]
    c['smile_drop'] = fs[ws('dropped', 5)]
    c['ear_rub'] = fs[ws('pressed', 5)]
    c['ding'] = fs[I_CROSS - 1] + 1.0                       # 1.0 s after the onset of "listening" (payoff hold)
    c['key_turn'] = fs[ws('unlocked', 6)]
    c['door_creak'] = fs[ws('slipped', 6)]
    c['rec_click'] = fe[ws('light', 6)]
    c['tape_hiss'] = fs[ws('crackled', 7)]
    c['tape_screech'] = fs[ws('kitchen', 7)]
    c['tape_stop'] = c['tape_screech'] + 0.6
    c['grate_creak'] = fs[ws('unscrewed', 8)]
    c['low_battery'] = fs[ws('percent', 8)]
    c['phone_die'] = fs[ws('died', 8)]
    c['door_slam'] = fs[ws('on', 9)]
    c['chain'] = fs[ws('instinct', 9)]
    c['click'] = fs[ws('click', 9)]
    c['silence'] = fe[I_NOBODY - 1] + 0.03                  # dead silence before "Nobody answered."
    c['breathing'] = fs[ws('breathing', 10)]
    c['switch_snap'] = fs[ws('slammed', 11)]
    c['riser'] = fs[ws('couch', 11)]
    c['silence2'] = fe[I_IT - 1] + 0.03                     # silence hole before "I'm in apartment 4A. Please hurry."
    c['boom'] = fs[NWORD - 1]
    c['freeze'] = T['freeze']
    c['w_word'] = c['breaker']
    c['w_listening'] = fs[I_CROSS - 1]
    c['w_kitchen'] = c['tape_screech']
    c['w_died'] = c['phone_die']
    c['w_nobody'] = fs[I_NOBODY]
    c['w_it'] = fs[I_IT]
    c['w_hurry'] = c['boom']
    T['cue'] = c
    T['holes'] = [(c['silence'], fs[I_NOBODY] - 0.012), (c['silence2'], fs[I_IT] - 0.012)]
    T['quiet'] = (c['silence'], beat_t(fs, 10, 2) - 0.05)    # "Nobody answered." spoken over dead silence
    T['near'] = (st[4] + 0.02, st[6])                         # S05-S06 near silence (peephole standoff)
    T['PAY'] = {nm_: fn(fs, fe) for k, (nm_, fn, need) in PAYOFF.items()}


# sound key -> take in audio/elevenlabs_sfx/ (this film's ElevenLabs takes + copies from sfx_library/)
SRC = {'pound1': 'door_pound', 'pound2': 'door_pound', 'pound3': 'door_pound', 'pound4': 'door_pound',
       'door_open': 'creak', 'key': 'key_lock', 'breaker': 'breaker', 'steps': 'run', 'stair_door': 'stair_door',
       'hall_hum': 'elec_buzz', 'elevator': 'elevator', 'lift_hum': 'elevator', 'cello': 'piano',
       'elevator_shut': 'slam', 'knock1': 'knock_slow', 'knock2': 'knock_slow', 'knock3': 'knock_slow',
       'bulb_buzz': 'elec_buzz', 'heart': 'heart', 'smile_drop': 'stare', 'ear_rub': 'yank', 'ding': 'ding',
       'key_turn': 'key_lock', 'door_creak': 'creak', 'rec_click': 'tape', 'tape_hiss': 'tape',
       'tape_screech': 'screech', 'tape_stop': 'tape', 'grate_creak': 'creak', 'low_battery': 'phone_die',
       'phone_die': 'phone_die', 'door_slam': 'stair_door', 'chain': 'deadbolt_chain', 'click': 'latch_click',
       'breathing': 'wet_breath', 'switch_snap': 'switch_clack', 'switch_tick': 'flash', 'swell': 'swallow',
       'boom': 'boom'}
SOURCE = {k: 'ElevenLabs take `%s.mp3`' % v for k, v in SRC.items()}
SOURCE['bed'] = 'synthesised room tone (brown noise + 60 Hz mains hum), room_tone()'


def auto(n, pts):
    """piecewise-linear (in dB) gain automation from [(t, dB)], dB None = silence; holds the ends"""
    ts = np.array([p[0] for p in pts], float)
    ds = np.array([(-120.0 if p[1] is None else p[1]) for p in pts], float)
    t = np.arange(n) / SR
    return 10 ** (np.interp(t, ts, ds) / 20)


# ---------------- ElevenLabs Sound Effects takes (one take each) ----------------
ELD = ROOT + '/elevenlabs_sfx'


def el_raw(name):
    f = f'{ELD}/{name}.mp3'
    if not os.path.exists(f):
        return None
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def el_load(name):
    """decode an ElevenLabs take to 48 kHz stereo float, onset-trimmed (first sample above -45 dB re peak)"""
    x = el_raw(name)
    if x is None:
        return None
    a = np.abs(x).max(1)
    on = np.where(a > a.max() * 10 ** (-45 / 20))[0]
    x = x[max(0, on[0] - nsamp(0.004)):]
    return x


def el_cut(x, a, b, fi=0.004, fo=0.03):
    """[a, b) seconds of an UNTRIMMED take (el_raw), short fades"""
    x = x[nsamp(a):nsamp(b)].copy()
    n = min(len(x) // 3, nsamp(fi))
    if n:
        x[:n] *= np.linspace(0, 1, n)[:, None]
    n = min(len(x) // 3, nsamp(fo))
    if n:
        x[-n:] *= np.linspace(1, 0, n)[:, None]
    return x


def el_fit(x, d, fo=0.06, off=0.0):
    """a d-second window of x starting at off; faded out over fo"""
    x = x[nsamp(off):nsamp(off) + nsamp(d)].copy()
    n = min(len(x) // 2, nsamp(fo))
    if n > 0:
        x[-n:] *= np.linspace(1, 0, n)[:, None]
    return x


def el_tail(x, d, fi=0.15):
    """the LAST d seconds of x (a rising sound ending at its top), faded in"""
    x = x[-nsamp(d):].copy() if len(x) > nsamp(d) else x.copy()
    n = min(len(x) // 2, nsamp(fi))
    x[:n] *= np.linspace(0, 1, n)[:, None]
    return x


def el_loop(x, d, xf=0.25, off=0.0, fo=0.1):
    """x tiled (equal-power crossfades) to d seconds, starting at off"""
    x = x[nsamp(off):] if nsamp(off) < len(x) // 2 else x
    n, k = nsamp(d), nsamp(xf)
    out = x.copy()
    ci = np.sqrt(np.linspace(0, 1, k))[:, None]
    while len(out) < n:
        out = np.concatenate([out[:-k], out[-k:] * ci[::-1] + x[:k] * ci, x[k:]])
    return el_fit(out, d, fo)


def el_pitch(x, r):
    """varispeed by ratio r (>1 higher/shorter)"""
    up, dn = int(round(1000 / r)), 1000
    return resample_poly(x, up, dn, axis=0)


def el_peak_t(x):
    e = uniform_filter1d(np.abs(x).max(1), nsamp(0.01))
    return len(e) and np.argmax(e) / SR


def tape_dive(x, d=0.22):
    """tape stop: playback speed falls 1 -> 0 over d seconds (x = what the tape is playing)"""
    n = nsamp(d)
    sp = np.linspace(1, 0, n) ** 1.3
    pos = np.cumsum(sp)
    pos = pos[pos < len(x) - 2]
    i = pos.astype(int)
    fr = (pos - i)[:, None]
    y = x[i] * (1 - fr) + x[i + 1] * fr
    return y * np.linspace(1, 0.2, len(y))[:, None]


def room_tone(d, seed=141):
    """quiet apartment-building room tone: brown noise under 220 Hz + a faint 60/120 Hz mains hum"""
    r = np.random.default_rng(seed)
    n = nsamp(d)
    t = np.arange(n) / SR
    b = np.cumsum(r.standard_normal((n, 2)), 0)
    b = hp(b - uniform_filter1d(b, nsamp(0.5), axis=0), 30, 2)
    b = lp(b, 220, 2)
    b = b / np.max(np.abs(b))
    hum = (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t + 1) + 0.15 * np.sin(2 * np.pi * 180 * t))
    return b + 0.12 * hum[:, None]


def make_sfx(T):
    """Apartment 4B: every event is an ElevenLabs take (11 new + 18 from sfx_library/); room tone is synthesised"""
    st, fs, fe, c, END = T['starts'], T['fs'], T['fe'], T['cue'], T['END']
    names = sorted(set(SRC.values()))
    R = {k: el_raw(k) for k in names}
    miss = [k for k, v in R.items() if v is None]
    assert not miss, 'ElevenLabs takes missing: %s' % miss
    E = {k: el_load(k) for k in names}
    D, PRE = {}, {}

    def fade_in(v, d=0.05):
        n = min(len(v) // 3, nsamp(d))
        v[:n] *= np.linspace(0, 1, n)[:, None]
        return v

    dp = R['door_pound']                          # frantic pounding, hits every ~0.2 s: single / double hits
    D['pound1'] = el_cut(dp, 0.455, 0.86, 0.001, 0.06)
    D['pound2'] = el_cut(dp, 0.85, 1.06, 0.002, 0.05)
    D['pound3'] = el_pitch(el_cut(dp, 1.25, 1.46, 0.002, 0.05), 0.97)
    D['pound4'] = el_cut(dp, 1.65, 2.05, 0.002, 0.08)
    D['door_open'] = el_fit(el_pitch(E['creak'], 1.12), 0.9, 0.25)
    kl = R['key_lock']
    D['key'] = el_cut(kl, 0.0, 0.62, 0.004, 0.12)            # brass key pressed into the hand
    D['breaker'] = E['breaker'].copy()
    D['steps'] = fade_in(lp(el_loop(E['run'], c['stair_door'] - fs[ws('bolted', 1)] + 0.1, fo=0.08), 2500, 2), 0.1)
    v = el_pitch(el_cut(R['stair_door'], 0.0, 0.42, 0.002, 0.1), 0.92)
    D['stair_door'] = pan_st(reverb(v.mean(1), 0.8, 0.4, 3000, 0.015, 3), 0.0)    # stairwell echo
    D['hall_hum'] = fade_in(lp(el_loop(E['elec_buzz'], c['elevator_doors'] - c['hall_hum'] + 0.6, xf=0.4, fo=0.4),
                               2500, 2), 0.4)
    D['elevator'] = E['elevator'].copy()
    D['lift_hum'] = fade_in(lp(el_loop(E['elevator'], c['elevator_shut'] - c['elevator_doors'] - 2.2, xf=0.4,
                                       off=0.8, fo=0.15), 700, 2), 0.5)
    D['cello'] = el_pitch(E['piano'], 0.84)
    D['elevator_shut'] = lp(el_pitch(E['slam'], 0.8), 1200, 2)
    ks = R['knock_slow']
    D['knock1'] = el_cut(ks, 1.86, 2.08, 0.002, 0.05)
    D['knock2'] = el_cut(ks, 2.08, 2.45, 0.002, 0.12)
    D['knock3'] = el_pitch(el_cut(ks, 1.86, 2.20, 0.002, 0.12), 0.96)
    D['bulb_buzz'] = fade_in(hp(el_loop(E['elec_buzz'], st[6] - c['bulb_buzz'] + 0.1, xf=0.4, fo=0.1), 120, 2), 0.25)
    D['heart'] = E['heart'].copy()
    D['smile_drop'] = fade_in(el_fit(E['stare'], 1.6, 0.6), 0.08)
    D['ear_rub'] = lp(el_pitch(E['yank'], 0.7), 2200, 2)
    D['ding'] = E['ding'].copy()
    D['key_turn'] = el_cut(kl, 1.2, 2.0, 0.004, 0.15)
    PRE['key_turn'] = 0.2                                   # the bolt clunk (1.4 s in the take) on "unlocked"
    D['door_creak'] = el_fit(el_pitch(E['creak'], 0.9), 1.6, 0.3)
    tp_ = R['tape']
    D['rec_click'] = el_cut(tp_, 0.55, 0.85, 0.002, 0.08)
    PRE['rec_click'] = 0.08
    hiss = el_cut(tp_, 0.8, 3.6, 0.01, 0.01)
    d_h = c['tape_stop'] - c['tape_hiss']
    D['tape_hiss'] = fade_in(el_loop(hiss, d_h, xf=0.3, fo=0.005), 0.3)
    sc = bp(np.tanh(2.5 * peaknorm(el_pitch(E['screech'], 1.25))), 500, 6000, 2)   # harsh, through the tiny speaker
    D['tape_screech'] = el_fit(sc, 0.62, 0.02, off=0.15)
    stop = np.concatenate([tape_dive(el_loop(hiss, 1.0, xf=0.3) + 0.6 * el_fit(sc, 1.0, 0.0, off=0.77), 0.24),
                           np.zeros((nsamp(0.02), 2))])
    add_at(stop, 0.5 * el_cut(tp_, 0.6, 0.8, 0.002, 0.05), 0.2)      # the mechanism clunks
    D['tape_stop'] = stop
    vv = el_cut(R['creak'], 0.0, 2.0, 0.004, 0.3)
    D['grate_creak'] = bp(el_pitch(vv, 1.6), 600, 7000, 2)
    pdie = R['phone_die']
    blip = el_pitch(el_cut(pdie, 0.0, 0.16, 0.005, 0.04), 1.5)
    lb = np.zeros((nsamp(0.45), 2))
    add_at(lb, blip, 0.0)
    add_at(lb, blip, 0.2)
    D['low_battery'] = lb
    D['phone_die'] = el_pitch(el_cut(pdie, 0.3, 2.0, 0.01, 0.2), 1.7)
    D['door_slam'] = el_cut(R['stair_door'], 0.0, 0.42, 0.002, 0.1)
    D['chain'] = el_cut(R['deadbolt_chain'], 1.0, 2.45, 0.005, 0.2)
    PRE['chain'] = 0.1
    D['click'] = bp(E['latch_click'], 250, 6000, 2)
    PRE['click'] = min(el_peak_t(D['click']), 0.3)
    D['breathing'] = fade_in(E['wet_breath'].copy(), 0.4)
    PRE['breathing'] = 0.45                                 # starts under "wet", the first loud breath on "breathing"
    D['switch_snap'] = hp(E['switch_clack'], 400, 2)
    D['switch_tick'] = E['flash'].copy()
    D['swell'] = fade_in(E['swallow'].copy(), 0.5)
    D['boom'] = E['boom'].copy()
    for key, cap in (('pound1', 0.05), ('pound2', 0.05), ('pound3', 0.05), ('pound4', 0.05), ('breaker', 0.4),
                     ('stair_door', 0.3), ('door_slam', 0.3), ('elevator_shut', 0.3), ('knock1', 0.05),
                     ('knock2', 0.05), ('knock3', 0.05), ('switch_snap', 0.2), ('switch_tick', 0.2), ('boom', 0.5),
                     ('heart', 0.3), ('key', 0.3)):
        PRE[key] = min(el_peak_t(D[key]), cap)
    PRE['pound1'] = 0.0                                     # frame 0: the slice starts on the hit
    # room tone bed: present in the halls/rooms, gone in the holes and "Nobody answered."
    bed = room_tone(END + 0.1)
    q0, q1 = T['quiet']
    n0, n1 = T['near']
    gb = auto(len(bed), [(0, -6), (st[2], -6), (st[2] + 0.1, 0), (st[4], 0), (n0, -8), (n1, -8), (st[6] + 0.1, -3),
                         (q0 - 0.02, -3), (q0, None), (q1, None), (q1 + 0.6, -3), (END, -12)])
    D['bed'] = bed * gb[:, None]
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
    log(f'SFX: {len(D)} sounds from {len(names)} takes')
    return out


def placements(T, S):
    """-> list of (cue id, sound key, t, level dB, mode, duck dB). mode 'pk': peak re voice peak; 'rms': rms re
    voice speech rms. duck: extra sidechain dip under the voice (on top of the 1-4 kHz carve)."""
    c, st, fs = T['cue'], T['starts'], T['fs']
    P = [('pound1', 'pound1', c['pound1'], -1, 'pk', 3),
         ('pound2', 'pound2', c['pound2'], -3, 'pk', 4),
         ('pound3', 'pound3', c['pound3'], -4, 'pk', 4),
         ('door_open', 'door_open', c['door_open'], -12, 'pk', 3),
         ('pound4', 'pound4', c['pound4'], -5, 'pk', 4),
         ('key', 'key', c['key'], -12, 'pk', 0),
         ('breaker', 'breaker', c['breaker'], -4, 'pk', 3),
         ('sfx_steps', 'steps', fs[ws('bolted', 1)], -17, 'pk', 3),
         ('stair_door', 'stair_door', c['stair_door'], -6, 'pk', 2),
         ('hall_hum', 'hall_hum', c['hall_hum'], -26, 'rms', 2),
         ('elevator_doors', 'elevator', c['elevator_doors'], -12, 'pk', 4),
         ('sfx_lift_hum', 'lift_hum', c['elevator_doors'] + 2.3, -26, 'rms', 2),
         ('cello', 'cello', c['cello'], -10, 'pk', 0),
         ('elevator_shut', 'elevator_shut', c['elevator_shut'], -12, 'pk', 3),
         ('knock1', 'knock1', c['knock1'], -3, 'pk', 0),
         ('knock2', 'knock2', c['knock2'], -3, 'pk', 0),
         ('knock3', 'knock3', c['knock3'], -4, 'pk', 0),
         ('bulb_buzz', 'bulb_buzz', c['bulb_buzz'], -25, 'rms', 2),
         ('heartbeat', 'heart', c['heartbeat'], -8, 'pk', 0),
         ('smile_drop', 'smile_drop', c['smile_drop'], -20, 'pk', 0),
         ('ear_rub', 'ear_rub', c['ear_rub'], -16, 'pk', 0),
         ('ding', 'ding', c['ding'], -16, 'pk', 0),
         ('key_turn', 'key_turn', c['key_turn'], -8, 'pk', 0),
         ('door_creak', 'door_creak', c['door_creak'], -10, 'pk', 3),
         ('rec_click', 'rec_click', c['rec_click'], -7, 'pk', 0),
         ('tape_hiss', 'tape_hiss', c['tape_hiss'], -24, 'rms', 0),
         ('tape_screech', 'tape_screech', c['tape_screech'], -5, 'pk', 0),
         ('tape_stop', 'tape_stop', c['tape_stop'], -10, 'pk', 0),
         ('grate_creak', 'grate_creak', c['grate_creak'], -12, 'pk', 2),
         ('low_battery', 'low_battery', c['low_battery'], -15, 'pk', 4),
         ('phone_die', 'phone_die', c['phone_die'], -12, 'pk', 6),
         ('door_slam', 'door_slam', c['door_slam'], -2, 'pk', 0),
         ('chain', 'chain', c['chain'], -8, 'pk', 2),
         ('click', 'click', c['click'], -6, 'pk', 0),
         ('breathing', 'breathing', c['breathing'], -10, 'pk', 5),
         ('switch_snap', 'switch_snap', c['switch_snap'], -4, 'pk', 0),
         ('sfx_switch_tick', 'switch_tick', c['switch_snap'], -8, 'pk', 0),
         ('sfx_swell', 'swell', c['riser'], -16, 'pk', 3),
         ('boom', 'boom', c['boom'], 1, 'pk', 0),
         ('sfx_bed', 'bed', 0.0, -32, 'rms', 2)]
    return P


def build_cues(T, P):
    fs = T['fs']
    C = []
    T['beat_t'] = {}
    for k in range(NSHOT):
        for b, idx, q in BEATS[k]:
            tb = T['starts'][k] if b == 1 else cut_before(fs[idx])
            T['beat_t'][(k, b)] = tb
            C.append({'id': 's%02d_b%d' % (k + 1, b), 't': tb, 'kind': 'beat', 'idx': idx})
    for cid, t in T['cue'].items():
        kind = 'word' if cid.startswith('w_') else 'event'
        C.append({'id': cid, 't': t, 'kind': kind, 'idx': None})
    have = {x['id'] for x in C}
    for cid, key, t, g, mode, dk in P:              # sfx-only placements without a named cue
        if cid not in have:
            C.append({'id': cid, 't': t, 'kind': 'sfx', 'idx': None})
    ids = [x['id'] for x in C]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    for x in C:
        x['t'] = round(max(0.0, x['t']), 6 if x['kind'] == 'beat' else 3)
        x['shot'] = shot_of(T, x['t'])
    C.sort(key=lambda x: (x['t'], x['id']))
    need = sorted(set(DIR_NAMED) - {'s'} - LOOKS) + W_CUES + ['freeze', 'silence', 'silence2']
    missing = [x for x in need if x not in have]
    log(f'DIRECTION named cues: {len(set(DIR_NAMED))} found in DIRECTION.md, required total {len(set(need))}, '
        f'missing: {missing}')
    assert not missing, missing
    return C


def shot_of(T, t):
    st = T['starts']
    return SHOT_IDS[max(k for k in range(NSHOT) if t >= st[k] - 1e-6)]


# =====================================================================================================
# 7. MUSIC: low ambient horror score (drone throughout, heartbeat pulse S05-S06, driving low pulse in the
#    chases, dropout S10, tension clusters, final ring)
# =====================================================================================================
class Track:
    def __init__(self, n):
        self.dry = np.zeros((n, 2))
        self.wet = np.zeros((n, 2))       # reverb send

    def add(self, s, t, gain=1.0, pan=0.0, send=0.15):
        st_ = pan_st(s, pan) if s.ndim == 1 else s
        add_at(self.dry, st_, t, gain)
        if send:
            add_at(self.wet, st_, t, gain * send)


def i_cymbal(dur=2.5, vel=1.0, swell=False):
    t = tt(dur)
    s = hp(rng.standard_normal(len(t)), 4000) + 0.3 * bp(rng.standard_normal(len(t)), 2500, 6000)
    if swell:
        e = (t / dur) ** 2.5 * adsr(len(t), 0.01, 0.03)
    else:
        e = np.exp(-t / (dur * 0.35)) * np.minimum(1, t / 0.002)
    return vel * s * e


def window(n, a, b, fin, fout):
    g = np.zeros(n)
    i0, i1 = nsamp(a), min(n, nsamp(b))
    g[i0:i1] = 1
    if fin > 0:
        k = nsamp(fin)
        g[i0:i0 + k] *= np.linspace(0, 1, k)[:len(g[i0:i0 + k])]
    if fout > 0 and i1 < n:
        k = nsamp(fout)
        g[i1:min(n, i1 + k)] = np.linspace(1, 0, k)[:min(n, i1 + k) - i1]
    return g


def drone_layer(dur, seed=7):
    """dark drone: D1/D2/A2 saws under a slowly breathing low-pass, an Eb2 sine rubbing against D2, airy noise"""
    r = np.random.default_rng(seed)
    n = nsamp(dur)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for m, a in [(26, 1.0), (38, 0.8), (45, 0.45), (50, 0.25)]:
        for dt in (-0.0025, 0.0028):
            f = np.full(n, mtof(m) * (1 + dt)) * (1 + 0.002 * np.sin(2 * np.pi * 0.13 * t + 50 * dt))
            s += a * bl_saw(f, 40, 1400)
    out = np.zeros(n)
    B = 4800
    zi = None
    for b0 in range(0, n, B):
        tc = b0 / SR
        fc = 170 + 90 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.06 * tc)) + 60 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * tc))
        sos = bq('low', fc)
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        out[b0:b0 + B], zi = sosfilt(sos, s[b0:b0 + B], zi=zi)
    out = peaknorm(out)
    out += 0.25 * np.sin(osc_phase(np.full(n, mtof(39)))) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t))
    out += 0.06 * bp(r.standard_normal(n), 300, 1200) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.09 * t + 2))
    L = out
    R = np.roll(out, 1500)
    return np.stack([L, R], 1)


def string_cluster(ms, dur, trem=0.0, cutoff=3000, att=0.6, rel=0.5, vib=0.004):
    """bowed-string cluster (dissonant sustains): detuned saws + vibrato, low-passed, optional tremolo"""
    t = tt(dur)
    s = np.zeros(len(t))
    for j, m in enumerate(ms):
        for dt in (-0.003, 0.0035):
            f = mtof(m) * (1 + dt) * (1 + vib * np.sin(2 * np.pi * (5.2 + 0.4 * j) * t + j))
            s += bl_saw(f, 30, cutoff * 2)
    s = lp(s, cutoff, 2) / len(ms)
    if trem:
        s *= 1 - 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * trem * t))
    return s * adsr(len(t), att, rel)


_PULSE = {}


def pulse_note(m, dur=0.16):
    key = (m, dur)
    if key not in _PULSE:
        t = tt(dur + 0.05)
        e = smoothstep(t / 0.004) * np.exp(-t / (dur * 0.45))
        s = saw_stack(np.full(len(t), mtof(m)), e, 30, 1600) + 0.6 * np.sin(osc_phase(np.full(len(t), mtof(m)))) * e
        _PULSE[key] = lp(s, 520, 2)
    return _PULSE[key]


def low_tom(vel=1.0):
    return vel * thud(0.45, 95, 48, 0.14, 0.02, 0.45, 300, 1.8, 0.35)


def tick(seed):
    r = np.random.default_rng(seed)
    return hp(r.standard_normal(nsamp(0.03)), 6500) * np.exp(-tt(0.03) / 0.006)


def chase_pulse(tr, t0, t1, bpm, inten=1.0, seed=0):
    """driving low pulse: 8th-note D bass ostinato with accents, low toms on 1 and 3 (+ fills), offbeat ticks,
    tremolo string cluster"""
    B = 60.0 / bpm
    E = B / 2
    k = 0
    pat = [26, 26, 38, 26, 26, 38, 27, 26]          # D1 D1 D2 D1 D1 D2 Eb1 D1
    acc = [1.0, 0.55, 0.8, 0.55, 0.9, 0.55, 0.85, 0.6]
    while t0 + k * E < t1 - 0.01:
        t = t0 + k * E
        j = k % 8
        tr.add(pulse_note(pat[j], E * 0.95), t, 0.55 * acc[j] * inten, 0, 0.05)
        if j in (0, 4):
            tr.add(low_tom(1.0), t, 0.55 * inten, 0, 0.2)
        if j == 7 and (k // 8) % 2 == 1:
            tr.add(low_tom(0.8), t, 0.35 * inten, -0.3, 0.2)
            tr.add(low_tom(0.8), t + E / 2, 0.3 * inten, 0.3, 0.2)
        if j % 2 == 1:
            tr.add(tick(seed + k), t, 0.08 * inten, 0.4 if j % 4 == 1 else -0.4, 0.1)
        k += 1
    d = t1 - t0
    sc = string_cluster([62, 63, 69], d + 0.3, trem=bpm / 60 * 4, cutoff=2400, att=0.4, rel=0.2)
    tr.add(np.stack([sc, np.roll(sc, 700)], 1), t0, 0.22 * inten, 0, 0.3)


def heart_pulse(tr, t0, t1, bpm=76):
    per = 60.0 / bpm
    hb = heartbeat(1, bpm).mean(1)
    t = t0
    while t < t1 - 0.2:
        tr.add(hb, t, 0.9, 0, 0.05)
        t += per


def build_music(T):
    """Apartment 4B score (supporting bed; a separate score may be laid over the mix later): low sparse drone
    throughout, a bowed low cello note as the elevator doors close, near silence + muted heartbeat S05-S06, dead
    silence on "Nobody answered.", horror string riser from the light switch (S12) into the final line + boom."""
    END = T['END']
    n = nsamp(END)
    st, c, fs = T['starts'], T['cue'], T['fs']
    tracks = {}

    def sect(name):
        tracks[name] = Track(n + nsamp(4))
        return tracks[name]
    q0, q1 = T['quiet']
    n0, n1 = T['near']
    h2a, h2b = T['holes'][1]
    dr = sect('drone')
    dr.add(drone_layer(END + 0.5), 0.0, 1.0, 0, 0.1)
    hb = sect('heart')                                        # muted heartbeat under the peephole standoff
    heart_pulse(hb, n0 + 0.4, n1, 64)
    ce = sect('cello')                                        # eerie low bowed note (Eb2 against the D drone)
    d_c = c['elevator_shut'] - c['cello'] + 1.5
    note = string_cluster([39], d_c, trem=0, cutoff=1400, att=0.35, rel=1.2, vib=0.006)
    sub = string_cluster([27], d_c, trem=0, cutoff=500, att=0.8, rel=1.2, vib=0.0)
    ce.add(np.stack([note + 0.5 * sub, np.roll(note, 300) + 0.5 * sub], 1), c['cello'], 0.9, 0, 0.35)
    r1 = sect('riser1')                                       # creeping string riser from the light switch
    da = h2a - c['switch_snap']
    rise = string_cluster([62, 63, 68], da + 0.2, trem=9, cutoff=3500, att=da * 0.85, rel=0.01)
    r1.add(np.stack([rise, np.roll(rise, 500)], 1), c['switch_snap'], 0.3, 0, 0.3)
    r2 = sect('riser2')                                       # screeching upper cluster joins on "couch"
    db_ = h2a - c['riser']
    rise = string_cluster([74, 75, 80], db_ + 0.2, trem=12, cutoff=6000, att=db_ * 0.9, rel=0.01, vib=0.008)
    r2.add(np.stack([rise, np.roll(rise, 500)], 1), c['riser'], 0.22, 0, 0.3)
    fin = sect('final')                                       # thin cold ring under the creature's line
    df = END - h2b + 0.3
    ring = string_cluster([86, 87], df, 0, 9000, 0.5, 0.8, 0.003)
    low = string_cluster([26, 27], df, 0, 400, 0.3, 0.8, 0.0)
    fin.add(np.stack([ring + 0.6 * low, np.roll(ring, 300) + 0.6 * low], 1), h2b, 0.12, 0, 0.4)
    rev_ir = room_ir(2.4, None, 4000, 0.02, True, 9)
    t8, t9 = st[7], st[8]
    gd = auto(n, [(0, -6), (st[2], -6), (st[2] + 0.4, -9), (st[4] - 0.3, -9), (n0, -24), (n1, -24),
                  (n1 + 0.8, -6), (t8, -6), (t8 + 0.3, -11), (t9, -11), (t9 + 0.3, -5), (q0 - 0.02, -4),
                  (q0, None), (q1, None), (q1 + 1.0, -5), (c['switch_snap'], -5), (h2a - 0.02, 0), (h2a, None),
                  (h2b, None), (h2b + 0.05, -8), (c['boom'], -8), (c['boom'] + 0.1, -3), (END - 0.4, -6),
                  (END, -30)])
    GAIN = {'drone': 1.4, 'heart': 0.55, 'cello': 1.0, 'riser1': 1.0, 'riser2': 1.0, 'final': 1.0}
    WIN = {'drone': None, 'heart': (n0, n1, 0.5, 0.3), 'cello': (c['cello'], c['cello'] + d_c, 0.02, 0.0),
           'riser1': (c['switch_snap'], h2a, 0.3, 0.0), 'riser2': (c['riser'], h2a, 0.3, 0.0),
           'final': (h2b, END, 0.05, 0.0)}
    out = np.zeros((n, 2))
    for name, tr in tracks.items():
        wet = np.zeros_like(tr.wet)
        m = tr.wet.mean(1)
        nz = np.where(np.abs(m) > 0)[0]
        if len(nz):
            a0 = nz[0]
            for ch in range(2):
                w = fftconvolve(m[a0:nz[-1] + 1], rev_ir[:, ch])
                wet[a0:a0 + len(w), ch] += w[:len(wet) - a0]
        s = (tr.dry + wet)[:n] * GAIN[name]
        g = gd if name == 'drone' else window(n, *WIN[name])
        out += s * g[:, None]
    hole_a, hole_b = T['holes'][0]
    T['music_sections'] = [
        ('low sparse drone under the pounding / key / blackout', 0.0, st[2], 'drone_layer()'),
        ('drone, lower (bright flat morning)', st[2], c['cello'], 'drone_layer()'),
        ('low bowed cello note (Eb2 + Eb1 sub) as the doors close', c['cello'], c['cello'] + d_c, 'string_cluster()'),
        ('NEAR SILENCE: drone -24 dB + muted heartbeat 64 bpm', n0, n1, 'heart_pulse() + drone'),
        ('drone back (4B, flashlight)', n1, st[7], 'drone_layer()'),
        ('tape-hiss bed (SFX tape_hiss), drone low', st[7], st[8], 'drone + tape take'),
        ('drone (vent, phone dies, the call)', st[8], hole_a, 'drone_layer()'),
        ('DEAD SILENCE (all buses)', hole_a, hole_b, 'gated'),
        ('"Nobody answered." over dead silence (voice only)', hole_b, q1, 'music + sfx + room tone gated'),
        ('drone returns under the breathing', q1, c['switch_snap'], 'drone_layer()'),
        ('horror string riser (switch -> couch -> hole)', c['switch_snap'], h2a, 'string_cluster() x2 + drone'),
        ('DEAD SILENCE (all buses)', h2a, h2b, 'gated'),
        ('the creature\'s line + boom + freeze ring', h2b, END, 'ring + sub; boom is SFX'),
    ]
    return out


# =====================================================================================================
# 8. VOICE TREATMENTS (the mimic lines), MIX + MASTER
# =====================================================================================================
def word_mask(n, ranges, fs, fe, pre=0.03, post=0.04, ramp=0.012):
    m = np.zeros(n)
    for a, b in ranges:
        m[nsamp(fs[a] - pre):nsamp(fe[b] + post)] = 1.0
    return uniform_filter1d(m, nsamp(ramp))


def delay(x, d):
    k = nsamp(d)
    return np.concatenate([np.zeros(k), x[:len(x) - k]])


def rms_of(x, m):
    sel = m > 0.5
    return np.sqrt(np.mean(x[sel] ** 2)) + 1e-12


def whisperize(x, seed=5):
    """keep the STFT magnitude, randomise the phase: removes the pitch -> breathy whisper, words stay"""
    r = np.random.default_rng(seed)
    f, t, Z = stft(x, SR, nperseg=1024, noverlap=768)
    Z = np.abs(Z) * np.exp(1j * r.uniform(0, 2 * np.pi, Z.shape))
    _, y = istft(Z, SR, nperseg=1024, noverlap=768)
    return pad_to(y, len(x))


def env_lag(a, b, hop=48, maxlag=0.25):
    """lag (samples) of b relative to a from 1 ms RMS envelopes"""
    na, nb = len(a) // hop, len(b) // hop
    ea = np.sqrt((a[:na * hop].reshape(na, hop) ** 2).mean(1))
    eb = np.sqrt((b[:nb * hop].reshape(nb, hop) ** 2).mean(1))
    n = min(na, nb)
    ea, eb = ea[:n] - ea[:n].mean(), eb[:n] - eb[:n].mean()
    L = int(maxlag * SR / hop)
    best, bl = -1e18, 0
    for l in range(-L, L + 1):
        v = np.dot(ea[max(0, -l):n - max(0, l)], eb[max(0, l):n - max(0, -l)])
        if v > best:
            best, bl = v, l
    return bl * hop


def aligned(T, key, t0, t1):
    """T[key] (another rendering of the same tightened take) lag-aligned to T['voice'] over [t0, t1]"""
    vo = T['voice']
    n = len(vo)
    other = pad_to(T[key], n)
    a0, a1 = nsamp(max(0.0, t0 - 1.0)), nsamp(min(n / SR, t1 + 1.0))
    lag = env_lag(vo[a0:a1], other[a0:a1])
    return np.roll(other, -lag), lag


def treat_voice(T):
    fs, fe = T['fs'], T['fe']
    vo = T['voice'].copy()
    n = len(vo)
    rep, lags = [], {}
    r = np.random.default_rng(11)
    # --- Daniel whispering (real Daniel, S02): breathy, close, slightly band-limited. STFT phase-randomised whisper
    #     (pitch removed) + a little of the voiced take for body, 220-6500 Hz, a touch of 150-400 Hz closeness
    m = word_mask(n, R_WHISPER, fs, fe, pre=0.03, post=0.06)
    x = vo * m
    w = whisperize(x, 5)
    w *= rms_of(x, m) / rms_of(w, m)
    y = 0.85 * w + 0.35 * x
    y = bp(y, 220, 6500, 2)
    y = y + 0.25 * bp(y, 150, 400, 2)
    y *= rms_of(x, m) / rms_of(y, m) * 0.92
    vo = vo * (1 - m) + y * m
    rep.append(('Daniel whisper', R_WHISPER))
    # --- "Morning, Leo," (the mimic, S03): cheerful but slightly flat. Subtle: a -1 semitone copy at 22 % under
    #     the voice (a faint wrong double), gentle level flattening, top above 7 kHz rolled off
    i0, i1 = R_MORNING[0]
    m1, lags['morning'] = aligned(T, 'voice_m1', fs[i0], fe[i1])
    m = word_mask(n, R_MORNING, fs, fe, pre=0.03, post=0.06)
    x = vo * m
    y = x + 0.22 * m1 * m * rms_of(x, m) / rms_of(m1 * m, m)
    y, _ = compress(y, 20 * np.log10(np.max(np.abs(x)) + 1e-9) - 10, 3.0, 0.003, 0.06)
    y = lp(y, 7000, 2)
    y *= rms_of(x, m) / rms_of(y, m)
    vo = vo * (1 - m) + y * m
    rep.append(('Morning, Leo (flat)', R_MORNING))
    # --- "Hey... Leo," (the mimic at the door, S05): STITCHED from cut-up voicemails. Each word is cut into 2
    #     fragments; every fragment gets its own small pitch jump (+-3-5 %), level jump (+-2.5 dB) and, for every
    #     other one, a phone band (300-3400 Hz); a 6-16 ms dropout and a tape-splice click at every splice
    i0, i1 = R_STITCH[0]
    a, b = nsamp(fs[i0] - 0.03), nsamp(fe[i1] + 0.05)
    seg = vo[a:b].copy()
    cuts_ = [0]
    for i in range(i0, i1 + 1):
        cuts_ += [nsamp(fs[i] - 0.03) - a, nsamp(fs[i] + 0.45 * (fe[i] - fs[i])) - a]
    cuts_ = sorted(set([max(0, k) for k in cuts_] + [len(seg)]))
    out = np.zeros(len(seg))
    ratios = [1.045, 0.965, 1.03, 0.955, 1.05, 0.97]
    gains = [1.0, -2.5, 2.0, -1.5, 2.5, -2.0]
    for j in range(len(cuts_) - 1):
        p0, p1 = cuts_[j], cuts_[j + 1]
        f = seg[p0:p1]
        rr = ratios[j % len(ratios)]
        f = resample_poly(f, 1000, int(round(1000 * rr)))       # pitch jump (and a few ms shorter/longer)
        f = pad_to(f, p1 - p0)
        if j % 2 == 1:
            f = bp(f, 300, 3400, 2) * 1.4
        f = f * 10 ** (gains[j % len(gains)] / 20)
        drop = nsamp(r.uniform(0.006, 0.016)) if j > 0 else 0
        f[:drop] = 0
        k = min(len(f) // 4, nsamp(0.003))
        if k:
            f[drop:drop + k] *= np.linspace(0, 1, k)
            f[-k:] *= np.linspace(1, 0, k)
        out[p0:p1] += f
        if j > 0:
            ck = peaknorm(click(0.004, 1500, 9000, 0.0007)) * 0.12 * np.max(np.abs(seg))
            out[p0:p0 + len(ck)] += ck[:len(out) - p0]
    out *= np.sqrt(np.mean(seg ** 2)) / (np.sqrt(np.mean(out ** 2)) + 1e-12)
    m = word_mask(n, R_STITCH, fs, fe, pre=0.03, post=0.05, ramp=0.004)
    y = vo.copy()
    y[a:b] = out
    vo = vo * (1 - m) + y * m
    T['splices'] = [round((a + k) / SR, 3) for k in cuts_[1:-1]]
    rep.append(('Hey... Leo (stitched)', R_STITCH))
    # --- the cassette (S08): Daniel whispering fast on a lo-fi tape: half-whisper, 300-3400 Hz (4th order), tape
    #     saturation, wow 0.7 Hz + flutter 7.3 Hz (variable delay), sparse crackle. The hiss bed is the tape_hiss SFX.
    m = word_mask(n, R_TAPE, fs, fe, pre=0.03, post=0.10)
    x = vo * m
    w = whisperize(x, 9)
    w *= rms_of(x, m) / rms_of(w, m)
    y = 0.7 * x + 0.5 * w
    y = bp(bp(y, 300, 3400, 2), 300, 3400, 2)
    y = np.tanh(2.2 * y / (np.max(np.abs(y)) + 1e-9))
    tm = np.arange(n) / SR
    dly = 0.004 + 0.0016 * np.sin(2 * np.pi * 0.7 * tm) + 0.00022 * np.sin(2 * np.pi * 7.3 * tm)
    y = np.interp(tm - dly, tm, y)
    crk = (r.random(n) < 0.0012) * r.uniform(-1, 1, n)
    y = y + 0.25 * bp(crk, 1200, 6000, 2) * np.max(np.abs(y))
    y *= rms_of(x, m) / rms_of(y, m) * 0.95
    vo = vo * (1 - m) + y * m
    rep.append(('the tape (cassette)', R_TAPE))
    # --- the creature (last 6 words) in Leo's exact voice: one semitone lower (same tempo), dry and close, colder
    #     (250 Hz warmth cut, 3-6 kHz edge), flatter (hard 6:1 compression), slightly wrong (12 % of the 4.5-semitone-
    #     lower WSOLA copy underneath + an 11 ms ghost double)
    i0, i1 = R_IT[0]
    m1, lags['it_m1'] = aligned(T, 'voice_m1', fs[i0], fe[i1])
    lowv, lags['it_low'] = aligned(T, 'voice_low', fs[i0], fe[i1])
    T['low_lag'] = lags['it_low']
    m = word_mask(n, R_IT, fs, fe, pre=0.03, post=0.08)
    x = vo * m
    y = m1 * m
    y = hp(y, 110, 2)
    y = y - 0.45 * bp(y, 180, 420, 2) + 0.35 * bp(y, 3000, 6000, 2)
    y = y + 0.12 * lowv * m * rms_of(y, m) / rms_of(lowv * m, m) + 0.18 * delay(y, 0.011)
    y, _ = compress(y, 20 * np.log10(np.max(np.abs(y)) + 1e-9) - 14, 6.0, 0.002, 0.05)
    y *= rms_of(x, m) / rms_of(y, m) * 1.05
    vo = vo * (1 - m) + y * m
    rep.append(('the creature (Leo\'s voice, wrong)', R_IT))
    T['treat'] = rep
    T['lags'] = lags
    log(f'voice treatments: {[r_[0] for r_ in rep]}; lags {lags}; splices {T["splices"]}')
    return vo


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


def hole_gate(T, n, fade=0.02):
    g = np.ones(n)
    for h0, h1 in T['holes']:
        a0, a1 = nsamp(h0), nsamp(h1)
        g[a0 - nsamp(fade):a0] = np.minimum(g[a0 - nsamp(fade):a0], np.linspace(1, 0, nsamp(fade)))
        g[a0:a1] = 0
    return g


NOCARVE = {'tape_hiss', 'tape_screech', 'tape_stop'}


def mix_all(T, S, MUS, P):
    END = T['END']
    n = nsamp(END)
    vo = pad_to(T['voice_tr'], n).copy()
    i_f = nsamp(T['freeze'])
    vo[i_f:i_f + nsamp(0.02)] *= np.linspace(1, 0, nsamp(0.02))
    vo[i_f + nsamp(0.02):] = 0
    vo = hp(vo, 70, 2)
    vo = vo + 0.15 * bp(vo, 2500, 5500)          # presence lift for phone speakers
    vo, gr_v = compress(vo, -20, 2.5, 0.003, 0.1)
    act = voice_activity(vo)
    v_peak = np.max(np.abs(vo))
    v_rms = np.sqrt(np.mean(vo[act > 0.5] ** 2))
    kduck = smooth_gate(act, 0.012, 0.25)
    # ---- SFX bus ----
    sfx = np.zeros((n + nsamp(6), 2))
    sfx_nc = np.zeros((n + nsamp(6), 2))         # the tape sounds: not carved / ducked (they ARE the voice source)
    rows = []
    for cid, key, t, gdb, mode, dk in P:
        s = S[key]
        t_on = t - S['_pre'].get(key, 0.0)
        if mode == 'pk':
            g = v_peak * 10 ** (gdb / 20) / (np.max(np.abs(s)) + 1e-12)
        else:
            nzs = s[np.abs(s).max(1) > 1e-3 * np.abs(s).max()]
            g = v_rms * 10 ** (gdb / 20) / (np.sqrt(np.mean(nzs ** 2)) + 1e-12)
        if dk:
            i0 = max(0, nsamp(t_on))
            seg = pad_to(kduck[i0:i0 + len(s)], len(s))
            s = s * (10 ** (-dk * seg / 20))[:, None]
        add_at(sfx_nc if key in NOCARVE else sfx, s, t_on, g)
        rows.append((cid, key, t_on, t, gdb, mode, g, dk))
    sfx = sfx[:n]
    sfx = carve(sfx, act) + sfx_nc[:n]
    # ---- music bus: static voice pocket + sidechain duck (~6 dB) ----
    mus = MUS[:n].copy()
    mus = mus - 0.3 * bp(mus, 1200, 4000, 2)
    mus = carve(mus, act, depth=0.6, overall=0.0)
    duck_ctl = smooth_gate(act, 0.015, 0.29)
    duck = 10 ** (-6 * duck_ctl / 20)
    mus_d = mus * duck[:, None]
    # reference: the score sits MUS_REL dB under the voice while talking (measured over the whole film outside
    # the dropout)
    sp = act > 0.5
    sp[nsamp(T['near'][0]):nsamp(T['near'][1])] = False
    m_rms = np.sqrt(np.mean((mus_d[sp] ** 2).mean(1)))
    MUS_REL = -16.0                      # a modest supporting bed (a separate score may be laid over it later)
    mg = v_rms * 10 ** (MUS_REL / 20) / m_rms
    mus_d *= mg
    # ---- dead silence holes (ALL buses) ----
    g = hole_gate(T, n)
    q = np.ones(n)                       # "Graves had none.": voice alone (music, sfx, wind gated)
    q0, q1 = T['quiet']
    q[nsamp(q0):nsamp(q1)] = 0
    q = uniform_filter1d(q, nsamp(0.02))
    g = g * q
    sfx *= g[:, None]
    mus_d *= g[:, None]
    g = hole_gate(T, n)
    for h0, h1 in T['holes']:
        seg = vo[nsamp(h0):nsamp(h1)]
        lv = 20 * np.log10(np.max(np.abs(seg)) / v_peak + 1e-12)
        log(f'hole {h0:.3f}-{h1:.3f}: voice max {lv:.1f} dB re peak')
        assert lv < -40, 'speech inside a hole'
    vo *= g
    # ---- clean ending exactly at END (boom tail + drone fade over the last 0.5 s) ----
    tail = np.ones(n)
    i0 = nsamp(END - 0.5)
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
                v_peak=v_peak, v_rms=v_rms, gain=gain, lim_g=g2, mg=mg, gr_v=gr_v, gate=g * tail, kduck=kduck)


# =====================================================================================================
# 9. OUTPUTS + CHECKS
# =====================================================================================================
def lands_on(T, c):
    fs, fe = T['fs'], T['fe']
    if c['kind'] == 'beat':
        i = c['idx']
        return 'beat: "' + ' '.join(w[0] for w in WORDS[i:i + 5]) + ' ..."'
    t = c['t']
    hit = [i for i in range(NWORD) if fs[i] - 0.03 <= t <= fe[i] + 0.01]
    if hit:
        i = hit[-1]
        return f'{c["kind"]}, on "{WORDS[i][0]}" (#{i}, {t - fs[i]:+.2f} s from its onset)'
    prev = [i for i in range(NWORD) if fe[i] < t]
    if prev:
        return f'{c["kind"]}, in the gap after "{WORDS[prev[-1]][0]}" (#{prev[-1]}, +{t - fe[prev[-1]]:.2f} s)'
    return c['kind']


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
              ensure_ascii=True)            # \u escapes: readable with any default encoding (Windows cp1252)
    json.dump([{'id': c['id'], 't': c['t'], 'shot': c['shot']} for c in C], open(ROOT + '/cues.json', 'w'), indent=1)
    c = T['cue']
    (h0, h1), (h2, h3) = T['holes']
    with open(ROOT + '/SHOTLIST.md', 'w', encoding='utf-8') as f:
        f.write('# SHOTLIST — "Apartment 4B" Part 1 (audio timeline, generated by audio/build/build.py)\n\n')
        f.write(f'END = {END:.4f} s ({round(END * FPS)} frames @ {FPS} fps). Cuts AND beat cues (`sNN_bK`) are on the '
                f'1/30 s grid, 0.06-0.093 s before the beat\'s first word (b1 = the cut itself); word and SFX cues are '
                f'exact times (snap them yourself). freeze = {T["freeze"]:.3f} (end of "hurry" + 0.10 s; hold that '
                f'frame to END while the bass boom rings out). "X s after word" cues are measured from the word\'s '
                f'onset (`knock3`, `ding`, `tape_stop`); `rec_click` is the END of "light".\n\n')
        q0, q1 = T['quiet']
        n0, n1 = T['near']
        f.write(f'DEAD SILENCE (all audio, true digital zero): {h0:.3f}-{h1:.3f} (cue `silence`, the hole before '
                f'"Nobody answered."; music, sfx and room tone then stay gated under "Nobody answered." until '
                f'{q1:.3f} = just before s11_b2 "Just slow, wet breathing.") and {h2:.3f}-{h3:.3f} (cue `silence2`, '
                f'before the creature\'s "I\'m in apartment 4A. Please hurry."). NEAR SILENCE (drone -24 dB, muted '
                f'heartbeat, bulb buzz) {n0:.3f}-{n1:.3f} = S05-S06. Payoff holds (no narration): after "word" '
                f'(breaker blackout), after "listening" ({T["fe"][I_CROSS - 1]:.3f} -> {T["fs"][I_CROSS]:.3f}: he '
                f'walks off, `ding` {c["ding"]:.3f}), after "light" (`rec_click`), after "kitchen" (`tape_screech` -> '
                f'`tape_stop` {c["tape_stop"]:.3f}), after "died" ({T["fe"][I_ON - 1]:.3f} -> {T["fs"][I_ON]:.3f}).'
                f'\n\n')
        f.write('Cue naming: `sNN_bK` = beat K starts (b1 = the shot\'s cut); named sound cues exactly as in '
                'DIRECTION.md; `w_*` = word starts; `sfx_*` = extra sound layers without a DIRECTION cue; `silence2` = '
                'second silence hole; `freeze` = hold frame.\n\n')
        f.write('Voice treatments (all from the one narrator take): "Tomorrow, when you see me—do not speak to me. Not a '
                'single word." = Daniel whispering (phase-randomised whisper + 35 % voiced, 220-6500 Hz, close); '
                '"Morning, Leo," = the mimic, cheerful but slightly flat (subtle: -1 semitone ghost double at 22 %, '
                'flattened dynamics); "Hey... Leo," = STITCHED (each word cut in 2, every fragment its own pitch/level '
                'jump, alternate fragments phone-band, 6-16 ms dropouts + a splice click at ' +
                ', '.join(f'{t:.3f}' for t in T['splices']) + '); the tape "Day four. ... it\'s in the kitchen—" = '
                'lo-fi cassette (half whisper, 300-3400 Hz, saturation, wow 0.7 Hz / flutter 7.3 Hz, crackle, hiss '
                'bed = `tape_hiss`), cut by `tape_screech` on "kitchen" and the tape stop; the LAST line "I\'m in '
                'apartment 4A. Please hurry." = the creature in Leo\'s exact voice (1 semitone lower, dry, colder, '
                'compressed flat, faint low ghost). The earlier "I\'m in apartment 4A—something is in my building, '
                'please hurry!" is Leo, untreated.\n\n')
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
            bs = [T['beat_t'][(k, b)] for b, i, _ in bl] + [s['end']]
            f.write('Beats: ' + ' · '.join(f'b{b} {bs[j]:.3f} ({bs[j + 1] - bs[j]:.2f} s)'
                                          for j, (b, i, q) in enumerate(bl)) + '\n\n')
            f.write('| cue | time | in-shot | frame | lands on |\n|---|---|---|---|---|\n')
            for cc in C:
                if cc['shot'] != s['id']:
                    continue
                f.write(f'| {cc["id"]} | {cc["t"]:.3f} | +{cc["t"] - s["start"]:.3f} | {int(cc["t"] * FPS)} | '
                        f'{lands_on(T, cc)} |\n')
            f.write('\n')
        f.write('## Sound list (cue -> sound -> word it lands on)\n\n| cue | t | sound | level | lands on | design |\n'
                '|---|---|---|---|---|---|\n')
        for cid, key, t, gdb, mode, dk in T['P']:
            src = SOURCE.get(key, SOURCE.get(key.rstrip('0123456789'), '?'))
            lo = lands_on(T, {'t': t, 'kind': 'sfx', 'idx': None})
            f.write(f'| {cid} | {t:.3f} | {key} | {gdb:+.1f} dB {mode}{" duck " + str(dk) if dk else ""} | {lo} | '
                    f'{src} |\n')
        f.write('\n## Music sections\n\n| section | start | end | source |\n|---|---|---|---|\n')
        for nm_, a, b, src in T['music_sections']:
            f.write(f'| {nm_} | {a:.3f} | {b:.3f} | {src} |\n')


def run_checks(T, C, MX, P, S):
    END = T['END']
    out = MX['out']
    log('\n================ CHECKS ================')
    meter = pyln.Meter(SR)
    log(f'final_mix: integrated {meter.integrated_loudness(out):.2f} LUFS, true peak {tp_db(out):.2f} dBTP (4x), '
        f'samples {len(out)} = END {END} s -> {nsamp(END)} ({"OK" if len(out) == nsamp(END) else "MISMATCH"}), '
        f'duration {len(out) / SR:.4f} s')
    gl = 20 * np.log10(MX['lim_g'] + 1e-12)
    log(f'limiter: max GR {gl.min():.2f} dB, {np.mean(gl < -1) * 100:.2f}% samples >1 dB GR, '
        f'{np.mean(gl < -3) * 100:.2f}% >3 dB; voice comp max GR {np.min(MX["gr_v"]):.1f} dB; music gain '
        f'{20 * np.log10(MX["mg"]):.1f} dB')
    act = MX['act'] > 0.5
    vo = MX['vo'].mean(1)
    vrms = np.sqrt(np.mean(vo[act] ** 2))
    log(f'voice speech RMS {20 * np.log10(vrms):.1f} dBFS; Claire line low-voice lag {T.get("low_lag")} samples')
    mus = MX['mus'].mean(1)
    sfx = MX['sfx'].mean(1)
    log('music / sfx RMS re voice RMS while talking, per shot (music target -16..-18):')
    for k, s in enumerate(T['shots']):
        i0, i1 = nsamp(s['start']), nsamp(s['end'])
        m = act[i0:i1]
        if m.sum() > 0:
            vr = np.sqrt(np.mean(vo[i0:i1][m] ** 2))
            mr = np.sqrt(np.mean(mus[i0:i1][m] ** 2)) + 1e-12
            sr_ = np.sqrt(np.mean(sfx[i0:i1][m] ** 2)) + 1e-12
            log(f'  {s["id"]}: music {20 * np.log10(mr / vr):6.1f} dB   sfx {20 * np.log10(sr_ / vr):6.1f} dB')
    log('\nshot   start    end     dur   beats (id start dur)')
    short = []
    for k, s in enumerate(T['shots']):
        bl = BEATS[k]
        bs = [T['beat_t'][(k, b)] for b, i, _ in bl] + [s['end']]
        items = []
        for j, (b, i, q) in enumerate(bl):
            d = bs[j + 1] - bs[j]
            items.append(f'b{b} {bs[j]:.2f} {d:.2f}{"!" if d < 0.7 else ""}')
            if d < 0.7:
                short.append((s['id'], b, round(d, 3)))
        log(f'{s["id"]}  {s["start"]:7.3f} {s["end"]:7.3f} {s["end"] - s["start"]:5.2f}  ' + ' | '.join(items))
    log('beats shorter than 0.7 s: ' + (str(short) if short else 'none'))
    w = nsamp(0.5)
    nwin = int(np.ceil(len(out) / w))
    rms = [20 * np.log10(np.sqrt(np.mean(out[i * w:(i + 1) * w] ** 2)) + 1e-9) for i in range(nwin)]
    log('\nRMS dBFS per 0.5 s window (row = 10 s):')
    for r0 in range(0, nwin, 20):
        log(f'{r0 * 0.5:6.1f}s ' + ' '.join(f'{v:4.0f}' for v in rms[r0:r0 + 20]))
    log(f'0.5 s windows below -35 dBFS: {[(round(i * 0.5, 1), round(v, 1)) for i, v in enumerate(rms) if v < -35]}')
    w2 = nsamp(0.05)
    fine = [round(i * 0.05, 2) for i in range(len(out) // w2)
            if 20 * np.log10(np.sqrt(np.mean(out[i * w2:(i + 1) * w2] ** 2)) + 1e-9) < -60]
    log(f'50 ms windows below -60 dBFS: {fine}  (intended: holes {[(round(a, 3), round(b, 3)) for a, b in T["holes"]]})')
    for a, b in T['holes']:
        log(f'  hole {a:.3f}-{b:.3f} ({b - a:.3f} s): max |sample| {np.max(np.abs(out[nsamp(a):nsamp(b)])):.2e}')
    c = T['cue']
    a, b = nsamp(T['near'][0] + 0.3), nsamp(T['near'][1] - 0.05)
    nb = np.sqrt(np.mean((MX['mus'] + MX['sfx'])[a:b].mean(1) ** 2)) + 1e-12
    log(f'near-silence S05-S06 {T["near"][0]:.2f}-{T["near"][1]:.2f}: music+sfx RMS re voice speech RMS = '
        f'{20 * np.log10(nb / vrms):.1f} dB')
    log('\npayoff -> next cut:')
    for k, (nm_, fn, need) in sorted(PAYOFF.items()):
        t = fn(T['fs'], T['fe'])
        gap = T['starts'][k + 1] - t
        log(f'  {nm_:8s} at {t:8.3f}  next cut {T["starts"][k + 1]:8.3f}  gap {gap:.3f} s (need {need}) '
            f'{"OK" if gap >= need - 1e-6 else "SHORT"}')
    vpk = np.max(np.abs(vo))
    log('\nSFX in the master: peak re narration peak (dB), voice overlap %, and in the first 300 ms: sfx 1-4k energy '
        're voice 1-4k (dB)')
    vb = bp(vo, 1000, 4000)
    for cid, key, t_on, t, gdb, mode, g, dk in sorted(MX['rows'], key=lambda r: r[2]):
        if key == 'bed':
            continue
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
        if j1 - j0 < nsamp(0.02):
            j0, j1 = i0, min(i1, i0 + nsamp(0.3))
        a_ = bp(alone[j0 - i0:j1 - i0].mean(1), 1000, 4000)
        ev = np.mean(vb[j0:j1] ** 2)
        ratio = 10 * np.log10((np.mean(a_ ** 2) + 1e-14) / (ev + 1e-14)) if ev > 1e-9 else float('nan')
        log(f'  {cid:16s} {t:7.2f}  {gdb:+4.0f}{mode:>3s}  pk {pk:+6.1f}  ov {ov * 100:3.0f}%  band {ratio:+6.1f}')
    return rms


def alignment_energy_check(T):
    """per-word energy on the FINAL (pitched, untreated) narration: no word on silence, no loud gaps"""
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


def spectrograms(T):
    """PNG spectrograms of the busiest parts (audio/work/spec/)"""
    outd = TMP + '/spec'
    os.makedirs(outd, exist_ok=True)
    c = T['cue']
    parts = [('full', 0, T['END']), ('s01', 0, T['starts'][1] + 1.0), ('s08_s11', T['starts'][7], T['starts'][11]),
             ('s05_s06', T['starts'][4], T['starts'][6]), ('s12_end', T['starts'][11] - 0.5, T['END'])]
    for nm_, a, b in parts:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i',
                        ROOT + '/final_mix.wav', '-lavfi',
                        'showspectrumpic=s=1600x600:mode=combined:scale=log:fscale=log:legend=1',
                        f'{outd}/spec_{nm_}.png'], check=True)


def run_rest(T):
    prepare(T)
    T['voice_tr'] = treat_voice(T)
    S = make_sfx(T)
    log('sfx built: ' + ', '.join(k for k in S if not k.startswith('_')))
    MUS = build_music(T)
    P = placements(T, S)
    T['P'] = P
    C = build_cues(T, P)
    MX = mix_all(T, S, MUS, P)
    write_outputs(T, C, MX)
    run_checks(T, C, MX, P, S)
    alignment_energy_check(T)
    band_snr(T, MX)
    spectrograms(T)
    log('\ncues:')
    for cc in C:
        log(f'  {cc["id"]:16s} {cc["t"]:8.3f}  {cc["shot"]}  {lands_on(T, cc)}')


def main():
    realign = '--realign' in sys.argv
    T = stage_timeline(realign)
    log('\nGAPS (boundary, kind, natural final s, target final s, action), non-trivial boundaries:')
    for g in T['glog']:
        if g[1] not in ('in',) or g[4] not in ('cut', 'nosil', 'keep'):
            log(f'  {NW[g[0]]:>12s} | {NW[g[0] + 1]:<12s} {g[1]:5s} {g[2]:.3f} -> {g[3]:.3f} {g[4]}')
    log('payoff / min-beat hold extras (final s): ' + ', '.join(f'{NW[k]}: +{v:.3f}' for k, v in T['extra'].items()))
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
