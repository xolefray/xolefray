"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "NINETY *HOURS* OF"), (3, "*GTA 6* LATER,"), (6, "YOU'RE *CONVINCED*"), (8, "*ROBBING* A"), (10, "*JEWELRY* STORE"),
 (12, "IS *BRAIN-DEAD*"), (15, "*EASY.*"),
 (16, "ONE *TAP* SHATTERS"), (19, "THE *CASE,* RIGHT?"), (22, "*WRONG —*"), (23, "*REINFORCED GLASS.*"),
 (25, "YOUR *HAMMER*"), (27, "*REBOUNDS* STRAIGHT"), (29, "INTO YOUR *SKULL,*"), (32, "SO YOU *PANIC*"),
 (35, "*GRAB* ONE"), (37, "*CLEARANCE* WATCH"), (39, "AND *SPRINT.*"),
 (41, "*TWO STARS?*"), (43, "*LIGHT WORK.*"), (45, "YOU *DUCK* BEHIND"), (48, "A *WENDY'S*"), (50, "AND *CROUCH* INSIDE"),
 (53, "ONE *TINY BUSH,*"), (56, "*WAITING* FOR THE"), (59, "*COPS* TO"), (61, "*FORGET* YOU"), (63, "*EXIST.*"),
 (64, "A *CHOPPER*"), (66, "*SPOTLIGHT* LOCKS"), (68, "STRAIGHT ONTO"), (70, "YOUR *ASS*"), (72, "STICKING OUT"),
 (74, "THE *LEAVES.*"), (76, "*FINE —*"), (77, "CLASSIC *RESPRAY.*"), (79, "YOU *FLOOR*"), (81, "YOUR *CIVIC*"),
 (83, "STRAIGHT THROUGH"), (85, "AN *EIGHT-DOLLAR*"), (88, "*CAR WASH.*"),
 (90, "YOU ROLL OUT"), (93, "*SPOTLESS,*"), (94, "*GRINNING —*"), (95, "STRAIGHT INTO"), (97, "*EIGHT SQUAD*"),
 (99, "*CARS.*"), (100, "*TURNS* OUT"), (102, "*HOT WAX*"), (104, "DOESN'T *CLEAR*"), (106, "A *FELONY.*"),
 (108, "YOU *BAIL* ON"), (111, "*FOOT,*"), (112, "EAT A *TASER,*"), (115, "AND *DESPERATELY*"), (117, "*CHEW* A"),
 (119, "*MELTED* POCKET"), (121, "*SNICKERS,*"), (122, "TRYING TO"), (124, "*REGEN* YOUR"), (126, "*HEALTH BAR*"),
 (128, "ON THE *PAVEMENT.*"),
 (131, "*CUFFED* IN"), (133, "THE *CRUISER,*"), (135, "YOU *CHILL —*"), (137, "*WORST CASE,*"), (139, "YOU *RESPAWN*"),
 (141, "OUTSIDE THE"), (143, "*STATION*"), (144, "MINUS *FIFTY*"), (146, "*BUCKS.*"), (147, "*SMASH CUT:*"),
 (149, "*TEN YEARS,*"), (151, "NO *PAROLE.*"), (153, "YOU'RE STILL"), (155, "*MASHING* START"), (157, "TO *RELOAD*"),
 (159, "YOUR LAST *SAVE.*"),
]
NUM = {'6': 'six'}
assert len(W) == 162, len(W)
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
