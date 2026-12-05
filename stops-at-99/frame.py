"""Compose one final frame at global time g: 3D render + 2D overlays + caption. Director-owned glue."""
from PIL import Image, ImageDraw
import timing

_R = {}


def renderer(w, h):
    if (w, h) not in _R:
        from engine import Renderer
        _R[(w, h)] = Renderer(w=w, h=h)
    return _R[(w, h)]


def caption_at(g, sid):
    """-> (text, age) or None. Chunks never cross a cut."""
    try:
        import captions_data
    except ImportError:
        return None
    a, b = timing.CUT[sid]
    for s, e, txt in captions_data.CHUNKS:
        if s <= g < e and a - 1e-6 <= s < b:      # a chunk belongs to the shot it starts in (never carries over a cut)
            return txt, g - s
    return None


def draw_all(img, ovs, g):
    """Kit overlays (overlay.py), cards.py and bar99.py overlays, in list order."""
    import overlay
    mods = []
    for name in ('cards', 'bar99'):
        try:
            m = __import__(name)
            mods.append((m.KINDS, m))
        except ImportError:
            pass
    run = []
    for o in ovs:
        if not o:
            continue
        mod = next((m for kinds, m in mods if o.get('kind') in kinds), None)
        if mod is not None:
            if run:
                img = overlay.draw_overlays(img, run, g); run = []
            img = mod.draw(img, o, g)
        else:
            run.append(o)
    if run:
        img = overlay.draw_overlays(img, run, g)
    return img


def compose(g, w=1080, h=1920, captions=True, overlays=True):
    import shots, overlay
    fz = timing.CUE.get('freeze', timing.CUE.get('s18_freeze'))
    if fz is not None and g > fz:            # final freeze: every frame after the cue is identical
        g = fz
    sid, t = timing.shot_at(g)
    fr = shots.SHOTS[sid](t, g)
    if 'placeholder' in fr:
        img = Image.new('RGB', (1080, 1920), (90, 90, 110))
        ImageDraw.Draw(img).multiline_text((60, 800), fr['placeholder'], fill='white')
    else:
        img = renderer(1080, 1920).render(fr)
        if overlays and fr.get('overlay'):
            img = draw_all(img, fr['overlay'], g)
    if captions:
        c = caption_at(g, sid)
        if c:
            img = overlay.draw_caption(img, c[0], age=c[1])
    if (w, h) != (1080, 1920):
        img = img.resize((w, h), Image.LANCZOS)
    return img, sid, t
