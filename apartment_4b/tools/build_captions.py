"""Director: build captions_data.py from audio/words.json + SCRIPT_CUT.md (Apartment 4B, Part 1).

Style (bible): ALL CAPS, 2-3 words a chunk, the ACTIVE (spoken) word in yellow. Each chunk expands into one entry
per word state (start, end, text with *WORD*, chunk_start); frame.caption_at uses chunk_start for the pop-in so the
highlight moves without re-popping. Chunks never cross a cut; the last chunk of a shot clears 0.45 s after its last
word; the final chunk holds to END. Digits for counts/measures: 2, DAY 4, 4B, 4A, 911, and "one percent" -> 1% (one
caption word spanning the two spoken words "one percent").
"""
import json, os, re
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json'))
cuts = json.load(open(f'{D}/audio/cuts.json'))
END = cuts['end']
shots = cuts['shots']

# script tokens with punctuation, split like the aligner (em dashes split words)
txt = open(f'{D}/SCRIPT_CUT.md', encoding='utf-8').read().replace("'", "’").replace('’', "'")
toks = []
for raw in txt.split():
    parts = raw.split('—')
    for k, p in enumerate(parts):
        if not p:
            continue
        p = p + ('—' if k < len(parts) - 1 else '')
        if not re.sub(r"[^A-Za-z0-9]", '', p) and toks:       # bare punctuation (e.g. the quote after "kitchen—")
            toks[-1] += p
            continue
        toks.append(p)
assert len(toks) == len(W), (len(toks), len(W))
core = lambda s: re.sub(r"[^a-z0-9']", '', s.lower()).strip("'")
for i, (t, w) in enumerate(zip(toks, W)):
    assert core(t) == core(w['w']), (i, t, w['w'])

DIG = {'two': '2', 'four': '4'}
DIG_CTX = {}
MERGE = {('one', 'percent'): '1%'}            # two spoken words -> one caption word


def disp(i):
    t = toks[i]
    c = core(t)
    pre = ''
    m = re.match(r"^(\W*)", t); pre = m.group(1).replace("'", '')
    post = re.sub(r"^[\w']*", '', t[len(m.group(1)):]).replace("'", '')
    word = t[len(m.group(1)):len(t) - len(re.search(r"(\W*)$", t).group(1))] if True else c
    nxt = core(toks[i + 1]) if i + 1 < len(toks) else ''
    if c in DIG:
        word = DIG[c]
    if (c, nxt) in DIG_CTX:
        word = DIG_CTX[(c, nxt)]
    return (pre + word + post).upper()


def shot_of(i):
    return W[i]['shot']


# caption units: one per spoken word, except MERGE pairs ("one percent" -> "1%")
units, i = [], 0
while i < len(W):
    pair = (core(toks[i]), core(toks[i + 1])) if i + 1 < len(W) else None
    if pair in MERGE:
        units.append([i, i + 1])
        i += 2
    else:
        units.append([i])
        i += 1


def udisp(u):
    if len(u) == 1:
        return disp(u[0])
    t = toks[u[-1]]
    post = re.sub(r"^[\w']*", '', t)
    return (MERGE[(core(toks[u[0]]), core(toks[u[1]]))] + post).upper()


# chunking over caption units: break after strong punctuation or at 3 words; never cross a shot
US = lambda u: W[u[0]]['s']
UE = lambda u: W[u[-1]]['e']
phrases, cur = [], []
for k, u in enumerate(units):
    cur.append(u)
    t = toks[u[-1]]
    end_punct = bool(re.search(r"[.,!?—]['\"]?$", t))
    last = k + 1 == len(units) or shot_of(units[k + 1][0]) != shot_of(u[0])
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
    for sz in sizes:
        chunks.append(p[k:k + sz]); k += sz
# merge a 1-word chunk into its neighbour when it is short (< 0.3 s), in the same shot AND beat, and the neighbour
# does not end a sentence
merged = []
for c in chunks:
    dur = UE(c[-1]) - US(c[0])
    ends_sent = merged and re.search(r"[.?!]['\"]?$", toks[merged[-1][-1][-1]])
    same_beat = merged and W[c[0][0]]['beat'] == W[merged[-1][-1][-1]]['beat']
    if merged and len(c) == 1 and dur < 0.3 and shot_of(c[0][0]) == shot_of(merged[-1][0][0]) and len(merged[-1]) < 4 \
            and not ends_sent and same_beat:
        merged[-1] = merged[-1] + c
    else:
        merged.append(c)
chunks = merged

shot_rng = {s['id'] if 'id' in s else s.get('shot'): (s['start'], s['end']) for s in shots}
out = []
for k, c in enumerate(chunks):
    sid = shot_of(c[0][0])
    a, b = shot_rng[sid]
    s0 = 0.0 if k == 0 else US(c[0])
    if k + 1 < len(chunks) and shot_of(chunks[k + 1][0][0]) == sid:
        e = US(chunks[k + 1][0])
        if e - UE(c[-1]) > 1.0:                 # long silent hold: clear the band
            e = UE(c[-1]) + 0.6
    elif k + 1 == len(chunks):
        e = END
    else:
        e = min(b, UE(c[-1]) + 0.45)
    words = [udisp(u) for u in c]
    for j, u in enumerate(c):
        ws = s0 if j == 0 else US(u)
        we = US(c[j + 1]) if j + 1 < len(c) else e
        parts = [('*%s*' % x if jj == j else x) for jj, x in enumerate(words)]
        out.append((round(ws, 3), round(we, 3), ' '.join(parts), round(s0, 3)))

with open(f'{D}/captions_data.py', 'w', encoding='utf-8') as f:
    f.write('# Caption states (start, end, text, chunk_start); *WORD* = yellow active word. Built by tools/build_captions.py\nCHUNKS = [\n')
    for c in out:
        f.write(f'    {c!r},\n')
    f.write(']\n')

# checks: every spoken word shown exactly once, in order (one caption word per spoken word, except "1%" = "one
# percent"); chunks never cross a cut; the last state holds to END
flat = [i for c in chunks for u in c for i in u]
assert flat == list(range(len(W))), 'caption units do not cover the spoken words one-for-one'
for c in chunks:
    assert all(shot_of(u[0]) == shot_of(c[0][0]) for u in c)
assert out[-1][1] == round(END, 3), (out[-1], END)
for k in range(len(out) - 1):
    assert out[k][1] <= out[k + 1][0] + 1e-9 and out[k][0] < out[k][1], (out[k], out[k + 1])
shown = [udisp(u) for c in chunks for u in c]
print(len(chunks), 'chunks,', len(out), 'states,', len(shown), 'caption words for', len(W),
      'spoken words; shortest chunk %.2f s' % min(UE(c[-1]) - US(c[0]) for c in chunks))
print('digits:', [(' '.join(W[i]['w'] for i in u), udisp(u)) for u in units if re.search(r'\d', udisp(u))])
for c in chunks[:12]:
    print(' ', ' '.join(udisp(u) for u in c))
