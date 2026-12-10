"""assemble.py - final film: rendered shot frames + captions + freeze -> delivery/red_signal.mp4 (with final_mix.wav).

    python3 tools/assemble.py                 # full film (fails listing missing frames)
    python3 tools/assemble.py --check         # only list missing frames per shot
    python3 tools/assemble.py --stills 12.3 45.6 --out x.png   # composed stills (global seconds) tiled at half size
Global frame G (30 fps) -> shot by audio/cuts.json, local frame G - round(start*30); after `freeze` the freeze frame holds.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PIL import Image  # noqa: E402
import timing  # noqa: E402
import overlay  # noqa: E402

FR = os.path.join(ROOT, 'out', 'frames')
# The film ends on "...to unlock every door" ("door" ends 106.604, "and spoke" starts 106.707; the mix is silent
# in between): frame 3200 = 106.667 s. The Claire's-voice line after it is cut.
END_T = 106.667
NF = round(min(END_T, timing.END) * timing.FPS)
# with the score laid in by tools/add_score.py when present, else the original mix
AUDIO = next(p for p in (os.path.join(ROOT, 'audio', f) for f in ('final_mix_score.wav', 'final_mix.wav'))
             if os.path.exists(p))
FREEZE_F = int(timing.CUE['freeze'] * timing.FPS)


def caption_at(g, sid):
    import captions_data
    a, b = timing.CUT[sid]
    for c in captions_data.CHUNKS:
        s, e, txt = c[:3]
        s0 = c[3] if len(c) > 3 else s
        if s <= g < e and a - 1e-6 <= s0 < b:
            return txt, g - s0
    return None


def src(G):
    """global frame -> (shot id, png path, caption time g)"""
    G = min(G, FREEZE_F)
    g = G / timing.FPS
    sid, _ = timing.shot_at(g + 1e-6)
    f = G - round(timing.CUT[sid][0] * timing.FPS)
    return sid, os.path.join(FR, sid, '%05d.png' % f), g


def compose(G):
    sid, p, g = src(G)
    img = Image.open(p).convert('RGB')
    if img.size != (1080, 1920):
        img = img.resize((1080, 1920), Image.LANCZOS)
    c = caption_at(g, sid)
    if c:
        img = overlay.draw_caption(img, c[0], age=c[1])
    return img


def missing():
    miss = {}
    for G in range(NF):
        sid, p, _ = src(G)
        if not os.path.exists(p):
            miss.setdefault(sid, []).append(G)
    return miss


def main():
    a = sys.argv[1:]
    if '--stills' in a:
        out = a[a.index('--out') + 1]
        ts = [float(x) for x in a[a.index('--stills') + 1:a.index('--out')]]
        ims = [compose(round(t * timing.FPS)).resize((540, 960)) for t in ts]
        sheet = Image.new('RGB', (540 * len(ims), 960))
        for k, im in enumerate(ims):
            sheet.paste(im, (540 * k, 0))
        sheet.save(out)
        return
    miss = missing()
    for sid, v in miss.items():
        print('missing %s: %d frames (global %d..%d)' % (sid, len(v), v[0], v[-1]))
    if '--check' in a or miss:
        sys.exit(1 if miss else 0)
    os.makedirs(os.path.join(ROOT, 'delivery'), exist_ok=True)
    dst = os.path.join(ROOT, 'delivery', 'red_signal.mp4')
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920',
                           '-r', str(timing.FPS), '-i', '-', '-i', AUDIO,
                           '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
                           '-pix_fmt', 'yuv420p', '-af', 'afade=t=out:st=%.3f:d=0.03' % (NF / timing.FPS - 0.03),
                           '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart',
                           '-shortest', dst], stdin=subprocess.PIPE)
    for G in range(NF):
        ff.stdin.write(compose(G).tobytes())
        if G % 300 == 0:
            print('frame', G, '/', NF, flush=True)
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == '__main__':
    main()
