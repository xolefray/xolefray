#!/usr/bin/env python3
"""Bundle the pop-up book into single self-contained HTML files.

  python3 build.py

Writes:
  dist/our-love-story.html  full standalone page (open it anywhere, email it, host it)
  dist/artifact.html        same content without the <html>/<head>/<body> wrapper (for claude.ai artifacts)

Every stylesheet, script, font, image and sound is inlined (fonts/images/audio as data: URIs).
"""
import base64
import mimetypes
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / 'dist'
MIME = {'.woff2': 'font/woff2', '.webp': 'image/webp', '.mp3': 'audio/mpeg', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml'}


def data_uri(path: pathlib.Path) -> str:
    mime = MIME.get(path.suffix) or mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()


def inline_assets(text: str) -> str:
    """Replace every reference to assets/<dir>/<file> (optionally prefixed ../) with a data: URI."""
    cache = {}

    def sub(m):
        rel = m.group(2)
        p = ROOT / rel
        if not p.exists():
            return m.group(0)
        if rel not in cache:
            cache[rel] = data_uri(p)
        return cache[rel]

    return re.sub(r'(\.\./)?(assets/(?:img|audio|fonts)/[A-Za-z0-9_.\-]+)', sub, text)


def main():
    html = (ROOT / 'index.html').read_text()

    def css(m):
        return '<style>\n' + (ROOT / m.group(1)).read_text() + '\n</style>'

    def js(m):
        return '<script>\n' + (ROOT / m.group(1)).read_text().replace('</script', '<\\/script') + '\n</script>'

    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', css, html)
    html = re.sub(r'<script src="([^"]+)"></script>', js, html)
    html = inline_assets(html)
    DIST.mkdir(exist_ok=True)
    (DIST / 'our-love-story.html').write_text(html)

    # artifact variant: drop doctype/html/head/body wrappers, keep everything inside
    body = html
    body = re.sub(r'<!doctype html>\s*', '', body, flags=re.I)
    body = re.sub(r'</?html[^>]*>\s*', '', body)
    body = re.sub(r'</?head>\s*', '', body)
    body = re.sub(r'<meta charset="utf-8">\s*', '', body)
    body = re.sub(r'<meta name="viewport"[^>]*>\s*', '', body)
    body = re.sub(r'</?body>\s*', '', body)
    (DIST / 'artifact.html').write_text(body)

    for f in ('our-love-story.html', 'artifact.html'):
        print(f'{f}: {(DIST / f).stat().st_size / 1e6:.2f} MB')
    left = re.findall(r'assets/(?:img|audio|fonts)/[A-Za-z0-9_.\-]+', html)
    if left:
        print('WARNING: unresolved asset references:', sorted(set(left)))


if __name__ == '__main__':
    main()
