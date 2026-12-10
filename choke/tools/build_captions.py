"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "YOU'RE ON A *FANCY*"), (4, "*FIRST DATE,*"), (6, "DOING *NOTHING,*"), (8, "AND YOU *CHOKE*"), (11, "ON YOUR OWN"),
 (14, "*F###ING SPIT.*"), (16, "NOT *FOOD.*"), (18, "JUST *SALIVA.*"),
 (20, "TOO *EMBARRASSED*"), (22, "TO ADMIT YOU"), (25, "*FAILED* AT *BREATHING,*"), (28, "YOU HOLD THE"),
 (31, "*COUGH* IN."), (33, "FACE TURNS *PURPLE,*"), (36, "*TEARS* POURING,"), (38, "*WHEEZING* LIKE A"),
 (41, "DYING *LAWNMOWER.*"),
 (43, "YOUR DATE *SCREAMS,*"), (46, "*\"HE'S BEEN POISONED!\"*"), (49, "*BUSBOYS*"), (50, "*SPEAR-TACKLE*"),
 (52, "THE *WAITER.*"), (54, "YOU COULD SAY"), (57, "*\"I'M FINE\"*"), (59, "INSTEAD, YOUR"), (61, "*EGO* TAKES"),
 (63, "THE *WHEEL.*"),
 (65, "YOU POINT *WEAKLY*"), (68, "AT THE *BREADSTICKS*"), (71, "AND *CROAK,*"), (73, "*\"TELL MY MOM...*"),
 (76, "I KNEW TOO *MUCH.\"*"), (80, "*INSTANT*"), (81, "*FEDERAL CASE.*"),
 (83, "*HAZMAT* SEALS"), (85, "THE *RESTAURANT.*"), (87, "THE *CHEF* GETS"), (90, "*DRAGGED* OUT"),
 (92, "*SWEARING* IT'S"), (94, "JUST GARLIC *BUTTER,*"), (97, "WHILE YOU RIDE"), (100, "OUT ON A *STRETCHER*"),
 (104, "*SIPPING GINGER ALE.*"),
 (107, "NOW THE *FEDS*"), (110, "THINK A *CARTEL*"), (113, "WANTS YOU *DEAD.*"), (116, "WAY TOO *DEEP*"),
 (119, "TO ADMIT YOU"), (122, "*FORGOT* HOW TO"), (125, "*SWALLOW,*"), (126, "SO YOU *SIGN*"),
 (129, "*WITNESS PROTECTION.*"),
 (131, "*SIX MONTHS* LATER."), (134, "*NEW NAME,*"), (136, "FAKE *MUSTACHE,*"), (138, "HIDING IN AN"),
 (141, "*OHIO* BASEMENT."), (143, "YOUR *HANDLER*"), (145, "SETS DOWN A"), (148, "*GLASS* OF *WATER.*"),
 (151, "YOU DON'T EVEN"), (154, "*DRINK* IT"), (156, "YOU JUST *CHOKE*"), (159, "ON YOUR *SPIT*"), (162, "*AGAIN.*"),
 (163, "YOUR *HANDLER*"), (165, "PULLS A *GUN*"), (168, "ON THE *SINK.*"), (171, "*\"THEY FOUND US.\"*"),
]
NUM = {'f###ing': 'fucking', 'f###': 'fuck'}
assert len(W) == 174, len(W)
shots = [(s['start'], s['end']) for s in cuts['shots']]
out = []
for k, (i, txt) in enumerate(C):
    assert not k or i > C[k-1][0]
    s = W[i]['s']
    if k == 0:
        s = 0.0                                         # caption on frame 0
    a, b = [(a, b) for a, b in shots if a <= max(s, a) < b and a <= W[i]['s'] < b][0]
    last_i = (C[k+1][0] - 1) if k + 1 < len(C) else len(W) - 1
    if k + 1 < len(C) and W[C[k+1][0]]['s'] < b:        # next chunk in the same shot
        e = W[C[k+1][0]]['s']
    elif k + 1 == len(C):
        e = cuts['end']                                 # final caption holds through the freeze
    else:
        e = min(b, W[last_i]['e'] + 0.45)               # last chunk of a shot: clear the screen for the payoff hold
    out.append((round(s, 3), round(e, 3), txt))
with open(f'{D}/captions_data.py', 'w') as f:
    f.write('# Caption chunks (start, end, text) on the final timeline; *word* = yellow. Built by tools/build_captions.py\nCHUNKS = [\n')
    for c in out:
        f.write(f'    {c!r},\n')
    f.write(']\n')
# checks: every word index covered in order, spoken words vs caption words count
nw = 0
for k, (i, txt) in enumerate(C):
    n = ((C[k+1][0]) if k + 1 < len(C) else len(W)) - i
    spoken = [w['w'] for w in W[i:i+n]]
    cap = txt.replace('*', '').replace('"', '').split()
    print(f"{out[k][0]:7.2f}-{out[k][1]:7.2f} {out[k][1]-out[k][0]:4.2f}s  {txt:32s} <- {' '.join(spoken)}" + ('' if len(cap) <= 5 else '   LONG'))
print(len(out), 'chunks; shortest', min(e - s for s, e, _ in out))

# word-for-word check: caption words == spoken words (digits mapped back to words)
import re
def norm(x): return re.sub(r"[^a-z0-9'#-]", '', x.lower()).strip('-')
capw = []
for i, txt in C:
    for w in txt.replace('*', '').replace('—', ' ').replace('-', ' ').replace('...', ' ').split():
        w = norm(w).replace(',', '')
        if w: capw.extend(NUM.get(w, w).split())
spw = [norm(w['w']) for w in W]
assert capw == spw, [(a, b) for a, b in zip(capw, spw) if a != b][:5]
print('caption words == spoken words:', len(capw))
