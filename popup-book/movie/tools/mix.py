#!/usr/bin/env python3
"""Mix the movie soundtrack from cues.json and mux it with video.mp4.

  python3 movie/tools/mix.py <render-outdir>

Music: assets/audio/music.mp3 (Elgar, Salut d'Amour) played from 0, looped with a 3 s crossfade, faded out at the end.
SFX: each cue {t, s, v, r} places assets/audio/<s>.mp3 at time t with gain v and playback-rate r.
Master: two-pass loudnorm to -14 LUFS, true peak -1 dBTP. Output: <dir>/movie.mp4 (+ soundtrack.wav).
"""
import json, subprocess, sys, pathlib
import numpy as np

SR = 48000
ROOT = pathlib.Path(__file__).resolve().parents[2]
AUD = ROOT / 'assets' / 'audio'
FILES = {'turn': 'page-turn.mp3', 'open': 'book-open.mp3', 'pop': 'pop.mp3', 'sparkle': 'sparkle.mp3', 'whoosh': 'whoosh.mp3'}


def decode(path, ch=2):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, ch).copy()


def resample(x, rate):
    if abs(rate - 1) < 1e-3:
        return x
    n = int(len(x) / rate)
    idx = np.arange(n) * rate
    i0 = np.floor(idx).astype(int); fr = (idx - i0)[:, None]
    i1 = np.minimum(i0 + 1, len(x) - 1)
    return x[i0] * (1 - fr) + x[i1] * fr


def main():
    d = pathlib.Path(sys.argv[1])
    meta = json.loads((d / 'cues.json').read_text())
    t0, t1 = meta['from'], meta['to']
    total = int(round((t1 - t0) * SR))
    mix = np.zeros((total, 2), np.float32)

    # music, looped with crossfade, starting at movie time 0
    m = decode(AUD / 'music.mp3') * 0.62
    xf = int(3.0 * SR)
    need = int(round(t1 * SR)) + SR
    track = m.copy()
    while len(track) < need:
        ramp = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
        head = track[:-xf]; tail = track[-xf:] * (1 - ramp) + m[:xf] * ramp
        track = np.concatenate([head, tail, m[xf:]])
    seg = track[int(t0 * SR): int(t0 * SR) + total]
    mix[:len(seg)] += seg
    fade = int(4.5 * SR)
    if t1 >= meta['duration'] - 0.01:
        mix[-fade:] *= np.linspace(1, 0.0, fade, dtype=np.float32)[:, None] ** 1.5

    cache = {}
    for c in meta['cues']:
        name = c['s']
        if name not in FILES or not (t0 <= c['t'] < t1):
            continue
        if name not in cache:
            cache[name] = decode(AUD / FILES[name])
        x = resample(cache[name], c.get('r', 1)) * c.get('v', 1)
        a = int(round((c['t'] - t0) * SR)); b = min(total, a + len(x))
        if a < total:
            mix[a:b] += x[: b - a]

    peak = np.abs(mix).max()
    if peak > 0.98:
        mix *= 0.98 / peak
    pcm = (np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes()
    raw = d / 'soundtrack_raw.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', str(raw)], input=pcm, check=True)

    # two-pass loudnorm to -14 LUFS / -1 dBTP
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(raw), '-af', 'loudnorm=I=-14:TP=-1.6:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    af = ('loudnorm=I=-14:TP=-1.6:LRA=11:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:'
          'measured_thresh={input_thresh}:offset={target_offset}:linear=true').format(**js)
    wav = d / 'soundtrack.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', af, '-ar', str(SR), str(wav)], check=True)
    out = d / 'movie.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(d / 'video.mp4'), '-i', str(wav), '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(out)], check=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
