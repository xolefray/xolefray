"""python3 tools/still.py <global_time> out.png [--scale 1.0] [--nocap]  -> one composed frame (overlays + caption)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frame
g = float(sys.argv[1]); out = sys.argv[2]
scale = float(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 1.0
img, sid, t = frame.compose(g, captions='--nocap' not in sys.argv)
if scale != 1.0:
    img = img.resize((int(1080 * scale), int(1920 * scale)))
os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
img.save(out); print(out, sid, f't={t:.3f}')
