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
