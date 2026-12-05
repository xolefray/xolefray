"""Resumable final render (director-owned).

  python3 render_film.py run [--budget 330] [S01 S02 ...]   render missing 90-frame segments (start 2 of these in parallel)
  python3 render_film.py status                             what is done / missing
  python3 render_film.py clean S05 S06                      delete those shots' segments (after a fix)
  python3 render_film.py join                               concat all segments -> out/video.mp4 (checks frame counts)
  python3 render_film.py mux                                + audio -> out/final.mp4
Segments: out/seg/<SID>_<k>.mp4 = frames [k*SEG, (k+1)*SEG) of that shot. Workers claim a segment with a lock file.
"""
import os, sys, time, subprocess
import timing

D = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(D, 'out'); SEGD = os.path.join(OUT, 'seg')
SEG = 90


def shot_frames(sid):
    s, e = timing.CUT[sid]
    return round(s * 30), round(e * 30)


def segments(sids=None):
    out = []
    for sid in (sids or timing.ORDER):
        f0, f1 = shot_frames(sid)
        k = 0
        while f0 + k * SEG < f1:
            a = f0 + k * SEG
            out.append((sid, k, a, min(a + SEG, f1)))
            k += 1
    return out


def seg_path(sid, k):
    return f'{SEGD}/{sid}_{k:02d}.mp4'


def nframes(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v', '-show_entries',
                        'stream=nb_read_frames', '-of', 'csv=p=0', path], capture_output=True, text=True)
    try:
        return int(r.stdout.strip())
    except ValueError:
        return -1


def render_seg(sid, k, a, b):
    import frame
    tmp = seg_path(sid, k) + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920',
                          '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p',
                          '-g', '30', tmp], stdin=subprocess.PIPE)
    for fi in range(a, b):
        img, _, _ = frame.compose(fi / 30 + 1e-4)
        p.stdin.write(img.convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    os.replace(tmp, seg_path(sid, k))


def run(sids, budget):
    os.makedirs(SEGD, exist_ok=True)
    t0 = time.time(); done = 0
    for sid, k, a, b in segments(sids):
        if time.time() - t0 > budget:
            break
        path = seg_path(sid, k); lock = path + '.lock'
        if os.path.exists(path):
            continue
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if time.time() - os.path.getmtime(lock) < 900:
                continue                      # another worker has it
            fd = os.open(lock, os.O_WRONLY)   # stale lock: take over
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
        t1 = time.time()
        try:
            render_seg(sid, k, a, b)
            done += 1
            print(f'{sid}_{k:02d} {b - a} frames {time.time() - t1:.0f}s ({(time.time() - t1) / (b - a):.2f} s/frame)', flush=True)
        finally:
            if os.path.exists(lock):
                os.remove(lock)
    print(f'worker done: {done} segments in {time.time() - t0:.0f}s', flush=True)


def status():
    miss = [(s, k) for s, k, a, b in segments() if not os.path.exists(seg_path(s, k))]
    tot = len(segments())
    print(f'{tot - len(miss)}/{tot} segments done; missing: ' + ' '.join(f'{s}_{k:02d}' for s, k in miss))
    return miss


def join():
    segs = segments(); bad = []
    for sid, k, a, b in segs:
        p = seg_path(sid, k)
        if not os.path.exists(p) or nframes(p) != b - a:
            bad.append(f'{sid}_{k:02d}')
    if bad:
        print('NOT JOINED, bad/missing segments:', ' '.join(bad)); sys.exit(1)
    with open(f'{OUT}/list.txt', 'w') as f:
        for sid, k, a, b in segs:
            f.write(f"file 'seg/{sid}_{k:02d}.mp4'\n")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{OUT}/list.txt', '-c', 'copy',
                    f'{OUT}/video.mp4'], check=True)
    print('joined', nframes(f'{OUT}/video.mp4'), 'frames; expected', round(timing.END * 30))


def mux():
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/video.mp4', '-i', f'{D}/audio/final_mix.wav', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', f'{OUT}/final.mp4'], check=True)
    print('muxed', f'{OUT}/final.mp4')


if __name__ == '__main__':
    a = sys.argv[1:]
    cmd = a[0] if a else 'status'
    if cmd == 'run':
        budget = 330.0
        if '--budget' in a:
            i = a.index('--budget'); budget = float(a[i + 1]); del a[i:i + 2]
        run(a[1:] or None, budget)
    elif cmd == 'clean':
        for sid in a[1:]:
            for s, k, _, _ in segments([sid]):
                for p in (seg_path(s, k), seg_path(s, k) + '.lock'):
                    if os.path.exists(p):
                        os.remove(p)
        status()
    elif cmd == 'join':
        join()
    elif cmd == 'mux':
        mux()
    else:
        status()
