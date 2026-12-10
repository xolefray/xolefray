"""Director: build captions_data.py from audio/words.json + SCRIPT_CUT.md (The Fog Horn).

Style (bible): ALL CAPS, 2-3 words a chunk, the ACTIVE (spoken) word in yellow. Each chunk expands into one entry
per word state (start, end, text with *WORD*, chunk_start); frame.caption_at uses chunk_start for the pop-in so the
highlight moves without re-popping. Chunks never cross a cut; the last chunk of a shot clears 0.45 s after its last
word; the final chunk holds to END. Digits for counts/measures.
"""
import json, os, re
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json'))
cuts = json.load(open(f'{D}/audio/cuts.json'))
END = cuts['end']
shots = cuts['shots']

# script tokens with punctuation, split like the aligner (em dashes split words)
txt = open(f'{D}/SCRIPT_CUT.md').read().replace("'", "’").replace('’', "'")
toks = []
for raw in txt.split():
    parts = raw.split('—')
    for k, p in enumerate(parts):
        if not p:
            continue
        toks.append(p + ('—' if k < len(parts) - 1 else ''))
assert len(toks) == len(W), (len(toks), len(W))
core = lambda s: re.sub(r"[^a-z']", '', s.lower()).strip("'")
for i, (t, w) in enumerate(zip(toks, W)):
    assert core(t) == core(w['w']), (i, t, w['w'])

DIG = {'three': '3', 'four': '4', 'ten': '10', 'ninety': '90'}
DIG_CTX = {('one', 'minute'): '1'}


def disp(i):
    t = toks[i]
    c = core(t)
    pre = ''
    m = re.match(r"^(\W*)", t); pre = m.group(1).replace("'", '')
    post = re.sub(r"^[\w']*", '', t[len(m.group(1)):]).replace("'", '')
    word = t[len(m.group(1)):len(t) - len(re.search(r"(\W*)$", t).group(1))] if True else c
    nxt = core(toks[i + 1]) if i + 1 < len(toks) else ''
    if c in DIG and not (c == 'one'):
        word = DIG[c]
    if (c, nxt) in DIG_CTX:
        word = DIG_CTX[(c, nxt)]
    return (pre + word + post).upper()


def shot_of(i):
    return W[i]['shot']


# chunking: break after strong punctuation or at 3 words; never cross a shot
phrases, cur = [], []
for i in range(len(W)):
    cur.append(i)
    t = toks[i]
    end_punct = bool(re.search(r"[.,!?—]['\"]?$", t))
    last = i + 1 == len(W) or shot_of(i + 1) != shot_of(i)
    if last or end_punct:
        phrases.append(cur); cur = []
SPLIT = {1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [3, 2], 6: [3, 3], 7: [3, 2, 2], 8: [3, 3, 2], 9: [3, 3, 3]}
chunks = []
for p in phrases:
    n = len(p)
    sizes = SPLIT.get(n) or ([3] * (n // 3) + ([n % 3] if n % 3 else []))
    if sizes[-1] == 1 and len(sizes) > 1:
        sizes[-2] -= 1; sizes[-1] = 2
    k = 0
    for s in sizes:
        chunks.append(p[k:k + s]); k += s
# merge a 1-word chunk into its neighbour when it is short (< 0.3 s) and in the same shot
merged = []
for c in chunks:
    dur = W[c[-1]]['e'] - W[c[0]]['s']
    if merged and len(c) == 1 and dur < 0.3 and shot_of(c[0]) == shot_of(merged[-1][0]) and len(merged[-1]) < 4:
        merged[-1] = merged[-1] + c
    else:
        merged.append(c)
chunks = merged

shot_rng = {s['id'] if 'id' in s else s.get('shot'): (s['start'], s['end']) for s in shots}
out = []
for k, c in enumerate(chunks):
    sid = shot_of(c[0])
    a, b = shot_rng[sid]
    s0 = 0.0 if k == 0 else W[c[0]]['s']
    if k + 1 < len(chunks) and shot_of(chunks[k + 1][0]) == sid:
        e = W[chunks[k + 1][0]]['s']
        if e - W[c[-1]]['e'] > 1.0:                 # long silent hold (e.g. the S10 transformation): clear the band
            e = W[c[-1]]['e'] + 0.6
    elif k + 1 == len(chunks):
        e = END
    else:
        e = min(b, W[c[-1]]['e'] + 0.45)
    words = [disp(i) for i in c]
    for j, i in enumerate(c):
        ws = s0 if j == 0 else W[i]['s']
        we = W[c[j + 1]]['s'] if j + 1 < len(c) else e
        parts = [('*%s*' % x if jj == j else x) for jj, x in enumerate(words)]
        out.append((round(ws, 3), round(we, 3), ' '.join(parts), round(s0, 3)))

with open(f'{D}/captions_data.py', 'w') as f:
    f.write('# Caption states (start, end, text, chunk_start); *WORD* = yellow active word. Built by tools/build_captions.py\nCHUNKS = [\n')
    for c in out:
        f.write(f'    {c!r},\n')
    f.write(']\n')

# checks
spoken = [core(w['w']) for w in W]
shown = []
for c in chunks:
    shown += [core(toks[i]) for i in c]
assert spoken == shown
for c in chunks:
    a, b = shot_rng[shot_of(c[0])]
    assert all(shot_of(i) == shot_of(c[0]) for i in c)
print(len(chunks), 'chunks,', len(out), 'states; shortest chunk %.2f s' % min(W[c[-1]]['e'] - W[c[0]]['s'] for c in chunks))
for c in chunks[:12]:
    print(' ', ' '.join(disp(i) for i in c))
