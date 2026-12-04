"""Director: build captions_data.py from audio/words.json. Chunks are the narrator's exact words, 2-4 at a time.
*word* = yellow. Digits are mapped back to spoken words for the word-for-word check; hyphens split tokens."""
import json, os, re
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
CUE = {c['id']: c['t'] for c in json.load(open(f'{D}/audio/cues.json'))}
C = [
 # S01
 "In this town,", "the sun is a", "giant *battery icon*", "in the sky.", "And right now,", "it's *dropping.*",
 "See that guy", "sprinting home", "with groceries?", "Yesterday it hit", "*1* percent,", "and the whole town",
 "went *pitch black*", "mid-sentence.",
 # S02
 "My name is *Milo,*", "and nobody here", "controls the sun.", "We don't even know", "who *owns* it.",
 # S03
 "At *100* percent,", "life is paradise.", "Bright blue sky,", "birds singing,", "everybody's happy.",
 # S04
 "At *20* percent,", "the entire sky", "flashes *red*", "and a giant", "*yellow warning*", "pops over the clouds.",
 "Half the town", "runs inside.",
 # S05
 "My neighbor bought", "*400* flashlights.", "Now he has", "*no walls.*",
 # S06
 "See that guy", "moving in", "*slow motion?*", "Somebody turned on", "*Low Power Mode.*", "He's been pouring",
 "that coffee", "since *lunch.*",
 # S07
 "And my *grandma?*", "She doesn't", "even care.", "When the sky dims", "at *5* percent,", "she just *yells* at it",
 "until the brightness", "goes back up.",
 # S08
 "The worst part", "is *Airplane Mode.*", "Whenever that little", "plane icon shows up,", "every bird",
 "*drops* straight", "out of the sky.", "Our mayor", "had to buy them", "*tiny helmets.*",
 # S09
 "Then every night,", "the sky goes", "completely *black*", "for *8* hours.", "And when it wakes up—", "*boom.*",
 "*100* percent again,", "with a giant", "*white cord*", "plugged into", "the horizon.",
 # S10
 "Nobody questioned it—", "until last Tuesday.", "The sun hit", "*12* percent", "right during", "my birthday.",
 "So I grabbed", "a *telescope*", "and looked past", "the battery icon.",
 # S11
 "There wasn't", "a real sky", "up there.", "There was a *clock.*", "A *Wi-Fi* symbol.", "And *4* little",
 "signal bars.",
 # S12
 "Then the entire town", "suddenly", "*tilted sideways.*", "Houses slid", "into the lake.", "Cars rolled",
 "into the park.", "Sorry, *Steve.*", "Whoever owns our sky", "just turned", "their screen", "*horizontal.*",
 # S13
 "That's when", "it hit me.", "Our whole town", "lives inside", "a *phone.*", "*Your* phone.",
 # S14
 "Hold on—", "look up at the", "*top corner*", "of your screen", "right now.", "Seriously,", "*check it.*",
 "What percent", "are we at?",
 # S15
 "If you're above", "*50* percent,", "thank you.", "You're our *hero.*", "We just built", "a *statue* of you",
 "in the park.",
 # S16
 "If you're under", "*20* percent—", "bro, please", "find a *charger.*", "The streetlights", "are flickering.",
 "My dog", "just *froze*", "in Low Power Mode.",
 # S17
 "Wait—", "*don't lock*", "your screen!", "Last time somebody", "closed the app,", "my uncle", "got stuck",
 "*mid-jump*", "for *6* hours.",
 # S18
 "Leave a *comment*", "with your", "battery percentage", "right now", "so we know", "how long our town",
 "has left to live.",
 # S19
 "Wait...", "did it just drop", "to *1* percent?", "No, no,", "grab the cable—", "plug it in—", "oh no,",
 "the sky's going—",
]
NUM = {'1': ['one'], '4': ['four'], '5': ['five'], '6': ['six'], '8': ['eight'], '12': ['twelve'], '20': ['twenty'],
       '50': ['fifty'], '100': ['one', 'hundred'], '400': ['four', 'hundred']}
MIN = 0.30


def norm(x):
    return re.sub(r"[^a-z0-9']", '', x.lower().replace('’', "'"))


def toks(text):
    out = []
    for w in re.split(r"[\s\-—]+", text.replace('*', '').replace('...', ' ')):
        w = norm(w)
        if w:
            out += NUM.get(w, [w])
    return out


sp = []                                   # spoken tokens with a back-pointer to the word index
for i, w in enumerate(W):
    for tk in toks(w['w']):
        sp.append((tk, i))
ct = [toks(c) for c in C]
flat = [t for c in ct for t in c]
assert flat == [t for t, _ in sp], [(a, b) for a, b in zip(flat, [t for t, _ in sp]) if a != b][:6] + [len(flat), len(sp)]
first = []; pos = 0
for c in ct:
    first.append(sp[pos][1]); pos += len(c)
shots = [(s['start'], s['end']) for s in cuts['shots']]
off = CUE.get('s19_off', cuts['end'])
out = []
for k, txt in enumerate(C):
    i = first[k]
    s = 0.0 if k == 0 else W[i]['s']                       # caption on frame 0
    a, b = [(a, b) for a, b in shots if a <= W[i]['s'] < b][0]
    last_i = (first[k + 1] - 1) if k + 1 < len(C) else len(W) - 1
    if k + 1 < len(C) and W[first[k + 1]]['s'] < b:        # next chunk in the same shot
        e = W[first[k + 1]]['s']
    elif k + 1 == len(C):
        e = off                                            # the last words vanish when the lights go out
    else:
        e = min(b, W[last_i]['e'] + 0.45)                  # last chunk of a shot: clear the screen for the payoff hold
    out.append([round(s, 3), round(e, 3), txt])
# merge any chunk shorter than MIN into its neighbour inside the same shot
k = 0
while k < len(out):
    s, e, txt = out[k]
    if e - s < MIN and len(out) > 1:
        sh = [(a, b) for a, b in shots if a <= max(s, a) < b and a - 1e-6 <= s < b]
        nxt_same = k + 1 < len(out) and sh and out[k + 1][0] < sh[0][1]
        if nxt_same:
            out[k + 1] = [s, out[k + 1][1], txt + ' ' + out[k + 1][2]]; del out[k]; continue
        if k > 0:
            out[k - 1] = [out[k - 1][0], e, out[k - 1][2] + ' ' + txt]; del out[k]; continue
    k += 1
with open(f'{D}/captions_data.py', 'w') as f:
    f.write('# Caption chunks (start, end, text) on the final timeline; *word* = yellow. Built by tools/build_captions.py\nCHUNKS = [\n')
    for c in out:
        f.write(f'    {tuple(c)!r},\n')
    f.write(']\n')
for s, e, txt in out:
    n = len(txt.replace('*', '').split())
    print(f"{s:7.2f}-{e:7.2f} {e - s:4.2f}s  {txt}" + ('   LONG' if n > 5 else ''))
print(len(out), 'chunks; shortest', round(min(e - s for s, e, _ in out), 3))
print('caption words == spoken words:', len(flat), 'tokens,', len(W), 'words')
