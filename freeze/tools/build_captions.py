"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "YOU TAKE ONE *SIP*"), (4, "OF A *SLUSHIE*"), (7, "AND GET A *BRAIN FREEZE*"), (12, "SO *F###ING* SHARP"),
 (15, "YOU *SEE GOD.*"),
 (18, "SO YOU,"), (20, "BEING A *SEMIGENIUS,*"), (23, "*CHUG* THE WHOLE *GALLON*"),
 (27, "TO *NUMB* THE NERVE *PERMANENTLY.*"),
 (32, "YOUR HEAD HITS"), (35, "*ABSOLUTE ZERO.*"), (37, "YOU *EXHALE*"), (39, "AND *FLASH-FREEZE*"),
 (41, "THE ENTIRE *GAS STATION.*"), (45, "*SWAT* KICKS"), (47, "THE DOOR IN"), (50, "AND SLIDES INTO"),
 (53, "A *F###ING BOWLING STRIKE.*"),
 (57, "THEY THROW A *FLASHBANG—*"), (61, "YOU *BLOW* ON IT"), (65, "AND TURN IT INTO"), (69, "AN *ICE CUBE.*"),
 (72, "*F###.*"),
 (73, "WAIT— I KNOW."), (76, "THE *UN* HIRES YOU"), (80, "TO *REFREEZE*"), (82, "THE *ICE CAPS.*"),
 (85, "ONE *ICED LATTE,*"), (88, "BIG *EXHALE—*"), (90, "*BOOM.*"), (91, "*GLACIER'S BACK.*"),
 (93, "*POLAR BEARS* ARE *THRIVING.*"), (97, "*GENIUS.*"),
 (98, "WAIT, *F###—*"), (100, "IT'S *JULY*"), (102, "AND IT *MELTS*"), (105, "IN *TEN MINUTES.*"),
 (108, "*PERFECT.*"), (109, "*COLDER* DRINK"), (111, "MEANS *BIGGER FREEZE.*"),
 (114, "SO YOU *LOCK* YOURSELF"), (118, "IN A *MEAT FREEZER*"), (122, "EATING *DRY-ICE SMOOTHIES*"),
 (125, "FOR A *F###ING YEAR.*"), (129, "YOUR *TONGUE* FREEZES"), (132, "TO THE *BLENDER?*"), (135, "*GOOD—*"),
 (136, "MORE *SURFACE AREA.*"),
 (139, "*ONE YEAR* LATER,"), (142, "RECORD *HEATWAVE.*"), (144, "THEY *DANGLE* YOU"), (147, "OVER THE *PACIFIC*"),
 (150, "AND *CROWBAR*"), (152, "THE BLENDER OFF."), (155, "*WHOOSH.*"), (156, "ONE *EXHALE* TURNS"),
 (159, "THE ENTIRE *PLANET*"), (162, "INTO A *F###ING*"), (165, "*CUE BALL.*"),
 (167, "WELCOME BACK,"), (169, "*ICE AGE.*"), (171, "AT LEAST THE *HEADACHE'S GONE.*"),
 (176, "*F###ING GENIUS.*"),
]
NUM = {'f###ing': 'fucking', 'f###': 'fuck'}
assert len(W) == 178, len(W)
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
    for w in txt.replace('*', '').replace('—', ' ').replace('...', ' ').split():
        w = norm(w).replace(',', '')
        if w: capw.extend(NUM.get(w, w).split())
spw = [norm(w['w']) for w in W]
assert capw == spw, [(a, b) for a, b in zip(capw, spw) if a != b][:5]
print('caption words == spoken words:', len(capw))
