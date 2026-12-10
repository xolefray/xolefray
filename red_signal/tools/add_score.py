#!/usr/bin/env python3
"""add_score.py - lay a music score under the finished mix: audio/final_mix.wav + music -> audio/final_mix_score.wav.

The mix has no stems here, so the narration is found from audio/words.json: the score ducks under every spoken
word (fast attack, slow release) and opens up in the gaps. Story holds are kept: near-silence under "The snow sealed
flat over him" -> "I threw myself", and the dead silence before "Graves had none." The score fades out at the film's
end (assemble.END_T). The result is re-mastered to -14 LUFS with a -1 dBTP ceiling.

    python tools/add_score.py audio/score/take3.mp3 --jump 75.8:8.61

--level: overall trim on the RIDES table, LU (-7 = the table as written). Loudness is K-weighted, so the
  score's sub-bass, which phones can't play, doesn't count as 'loud'.
--offset: seconds into the music file that line up with film time 0.
--jump T:D: from film time T on, the music runs D s later (a hidden edit, 0.6 s crossfade; put T inside a hold).
  Used to land the score's last surge on "The train screeched" (99.76) and its peak on "unlock" (105.6).
"""
import argparse, json, os, subprocess, sys
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import resample_poly, butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import timing  # noqa: E402

SR = 48000
DUCK_DB = 6.0          # extra dip under each spoken word
HOLDS = [              # (start, end, music gain dB, fade down s, fade back s): story beats where the score gets out of the way
    (74.41, 77.15, -22.0, 0.35, 0.8),   # "The snow sealed flat over him" ... hold ... "I threw myself"
    (92.70, 94.00, -60.0, 0.06, 1.2),   # dead silence + "Graves had none." voice only (as in the original mix)
]
RIDES = [              # (start, end, score loudness re narration+sfx in LU): the score is ridden to this per section
    (0.0, 20.0, -10.0),            # cold open
    (20.0, 35.6, -11.0),           # flashback (Claire)
    (35.6, 74.4, -6.0),            # the chase
    (77.15, 92.7, -8.0),           # caboose, creeping dread
    (94.0, 104.1, -6.0),           # smoke from his ear, the train screeches in
    (104.1, 106.7, -4.0),          # "slammed the override switch to unlock every door" - peak, smash cut
]
RIDE_XF = 1.5          # crossfade between ride levels, s
MAX_BOOST = 14.0
END_FADE = 0.12        # the score smash-cuts with the picture


def load_music(path):
    try:
        a, sr = sf.read(path, always_2d=True)
    except Exception:
        wav = os.path.splitext(path)[0] + '.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ar', str(SR), '-ac', '2', wav], check=True)
        a, sr = sf.read(wav, always_2d=True)
    if a.shape[1] == 1:
        a = np.repeat(a, 2, 1)
    if sr != SR:
        a = resample_poly(a, SR, sr, axis=0)
    return a[:, :2]


def phone_eq(x):
    """make a bass-heavy score audible on phone/laptop speakers: cut the rumble under 70 Hz, add ~+5 dB of
    300 Hz - 4 kHz (strings, piano, drum attack) in parallel"""
    hp = butter(2, 70, 'highpass', fs=SR, output='sos')
    mid = butter(2, [300, 4000], 'bandpass', fs=SR, output='sos')
    y = sosfilt(hp, x, axis=0)
    return y + 0.8 * sosfilt(mid, y, axis=0)


def env_from_spans(n, spans, att, rel):
    """0/1 activity from (start, end) spans, smoothed: attack att s, release rel s"""
    g = np.zeros(n)
    for a, b in spans:
        g[max(0, int(a * SR)):min(n, int(b * SR))] = 1.0
    g = maximum_filter1d(g, int(rel * SR) * 2 + 1, origin=-int(rel * SR) + 1)   # hold through short gaps
    k = int(att * SR) | 1
    return np.clip(uniform_filter1d(g, k), 0, 1)


def ramp_gain(n, holds):
    db = np.zeros(n)
    for a, b, gdb, fin, fout in holds:
        i0, i1, k0, k1 = int(a * SR), int(b * SR), int(fin * SR), int(fout * SR)
        db[i0:i1] = np.minimum(db[i0:i1], gdb)
        db[i0 - k0:i0] = np.minimum(db[i0 - k0:i0], np.linspace(0, gdb, k0))
        db[i1:i1 + k1] = np.minimum(db[i1:i1 + k1], gdb * (1 - np.linspace(0, 1, k1)) ** 2)
    return 10 ** (db / 20)


def limiter(x, ceil_db=-1.0, look=0.004, rel=0.08):
    c = 10 ** (ceil_db / 20)
    pk = maximum_filter1d(np.abs(x).max(1), int(look * SR) * 2 + 1)
    g = np.minimum(1.0, c / np.maximum(pk, 1e-9))
    # hold each dip for the release window, then smooth: no pumping, no overshoot past the ceiling
    out = -maximum_filter1d(-g, int(rel * SR) | 1, origin=-(int(rel * SR) // 2))
    out = uniform_filter1d(out, int(look * SR) | 1)
    return x * out[:, None], 20 * np.log10(out.min())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('music')
    ap.add_argument('--level', type=float, default=-7.0)
    ap.add_argument('--offset', type=float, default=0.0)
    ap.add_argument('--jump', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'audio', 'final_mix_score.wav'))
    args = ap.parse_args()

    import assemble
    end_t = min(assemble.END_T, timing.END)

    mix, sr = sf.read(os.path.join(ROOT, 'audio', 'final_mix.wav'), always_2d=True)
    assert sr == SR, sr
    n = len(mix)
    src = phone_eq(load_music(args.music))

    def place(delay):           # music aligned so music time = film time - delay
        d = int(round(delay * SR))
        m = src[-d:] if d < 0 else np.pad(src, ((d, 0), (0, 0)))
        return np.pad(m, ((0, max(0, n - len(m))), (0, 0)))[:n]

    mus = place(-args.offset)
    if args.jump:
        jt, jd = map(float, args.jump.split(':'))
        xf = np.clip((np.arange(n) / SR - (jt - 0.3)) / 0.6, 0, 1)[:, None]
        mus = mus * np.sqrt(1 - xf) + place(jd - args.offset) * np.sqrt(xf)

    words = json.load(open(os.path.join(ROOT, 'audio', 'words.json')))
    spans = [(w['s'] - 0.04, w['e'] + 0.02) for w in words]
    talk = env_from_spans(n, spans, 0.03, 0.30)
    duck = 10 ** (-DUCK_DB * talk / 20)

    g = duck * ramp_gain(n, HOLDS)
    t = np.arange(n) / SR
    g *= np.clip((end_t - t) / END_FADE, 0, 1)

    # level: per section, K-weighted loudness of the (ducked, held) score re the mix, ridden to RIDES + --level+7
    meter = pyln.Meter(SR)
    mus_g = mus * g[:, None]
    ride_db = np.full(n, np.nan)
    for a, b, lu in RIDES:
        i0, i1 = int(a * SR), int(min(b, end_t) * SR)
        d = meter.integrated_loudness(mix[i0:i1]) + lu + (args.level + 7.0) - meter.integrated_loudness(mus_g[i0:i1])
        ride_db[i0:i1] = min(d, MAX_BOOST)
        print(f'  ride {a:6.2f}-{b:6.2f}: {lu + args.level + 7.0:+.1f} LU -> score gain {min(d, MAX_BOOST):+.1f} dB')
    idx = np.arange(n)                                   # holds between rides keep the neighbouring level
    ok = ~np.isnan(ride_db)
    ride_db = np.interp(idx, idx[ok], ride_db[ok])
    ride_db = uniform_filter1d(ride_db, int(RIDE_XF * SR) | 1, mode='nearest')
    k = 10 ** (ride_db / 20)
    out = mix + mus_g * k[:, None]
    seg = out[:int(end_t * SR)]
    lufs = meter.integrated_loudness(seg)
    out *= 10 ** ((-14.0 - lufs) / 20)
    out, gr = limiter(out, -1.2)
    seg = out[:int(end_t * SR)]
    print(f'score rides at RIDES {args.level + 7.0:+.1f} LU '
          f'(ducks {DUCK_DB:.0f} dB under words); limiter max GR {gr:.1f} dB; '
          f'final {meter.integrated_loudness(seg):.2f} LUFS, sample peak {20 * np.log10(np.abs(seg).max()):.2f} dBFS')
    sf.write(args.out, out.astype(np.float32), SR, subtype='PCM_24')
    print('wrote', args.out)


if __name__ == '__main__':
    main()
