"""Director QA from the finished file: python3 tools/qa_final.py out/<file>.mp4
Prints frame count, black detection, dark / flat frames at 1 s steps, loudness, and saves cue stills."""
import sys, os, subprocess, json, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
import timing

path = sys.argv[1]
out_dir = sys.argv[2] if len(sys.argv) > 2 else 'tests/director/qa'
os.makedirs(out_dir, exist_ok=True)

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

p = run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
         'stream=nb_read_frames,width,height,r_frame_rate,codec_name', '-show_entries', 'format=duration,size',
         '-of', 'json', path])
info = json.loads(p.stdout)
print('video', info['streams'][0], 'format', info['format'], 'expected frames', round(timing.END * 30))

p = run(['ffmpeg', '-hide_banner', '-i', path, '-vf', 'blackdetect=d=0.03:pix_th=0.10', '-an', '-f', 'null', '-'])
bl = [l for l in p.stderr.splitlines() if 'black_start' in l]
print('blackdetect hits:', len(bl), bl[:3])

p = run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128=peak=true', '-vn', '-f', 'null', '-'])
tail = p.stderr[-900:]
m = re.search(r'I:\s+(-?[\d.]+) LUFS', tail); pk = re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail)
print('loudness I', m.group(1) if m else None, 'LUFS  true peak', pk.group(1) if pk else None, 'dBTP')

# dark / flat frames at 1 s steps
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', 'fps=1,scale=90:160', '-f', 'rawvideo', '-pix_fmt',
                      'rgb24', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 160, 90, 3).astype(float)
means = fr.mean(axis=(1, 2, 3)); stds = fr.std(axis=(1, 2, 3))
print('1 s samples', len(fr), 'min mean', round(means.min(), 1), 'at', int(means.argmin()), 's; min std',
      round(stds.min(), 1), 'at', int(stds.argmin()), 's')
print('dark (<40):', [int(i) for i in np.where(means < 40)[0]], 'flat (std<18):', [int(i) for i in np.where(stds < 18)[0]])

# stills 0.15 s after each major cue -> one sheet
names = [a for a in sys.argv[3:]]
if names:
    tiles = []
    for n in names:
        if '+' in n:
            n, off = n.split('+'); off = float(off)
        else:
            off = 0.15
        g = min(timing.CUE[n] + off, timing.END - 0.04) if n in timing.CUE else float(n)
        fp = os.path.join(out_dir, 'cue_%02d_%s.jpg' % (len(tiles), n))        # unique name: a cue may be sampled twice
        run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % g, '-i', path, '-frames:v', '1', '-vf', 'scale=270:480', fp])
        tiles.append((n, g, Image.open(fp).copy()))
    cols = 10; rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 270, rows * 500), (20, 20, 20))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for i, (n, g, im) in enumerate(tiles):
        x, y = (i % cols) * 270, (i // cols) * 500
        sheet.paste(im, (x, y + 20)); d.text((x + 4, y + 4), '%s %.2f' % (n, g), fill=(255, 230, 80))
    sheet.save(os.path.join(out_dir, 'cues.jpg'), quality=85)
    print('cue sheet', os.path.join(out_dir, 'cues.jpg'), len(tiles))
