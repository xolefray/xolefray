"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "YOU *SCROLL* ON THE *TOILET*"), (5, "FOR *FORTY MINUTES*"), (8, "AND YOUR *RIGHT LEG*"),
 (12, "FALLS COMPLETELY *ASLEEP.*"), (15, "NOT MILD *TINGLING—*"), (18, "STRAIGHT-UP *DEAD MEAT.*"),
 (21, "YOU'RE *LATE* FOR WORK,"), (25, "SO INSTEAD OF"), (28, "*WALKING* IT OFF,"), (31, "YOU DUMP A *QUADRUPLE ESPRESSO*"), (36, "DIRECTLY ONTO YOUR *KNEECAP.*"),
 (40, "*HUGE MISTAKE.*"), (42, "IT DOESN'T JUST *WAKE UP—*"), (47, "IT HITS PURE"), (50, "*F###ING ENLIGHTENMENT.*"),
 (52, "IT *KICKS* THE BATHROOM *DOOR*"), (57, "OFF THE *HINGES*"), (60, "AND *DRAGS* YOUR LIMP *TORSO*"),
 (65, "INTO THE *STREET.*"),
 (68, "YOUR UPPER HALF"), (71, "IS STILL IN *BOXERS,*"), (75, "*SCRAPING* FACE-DOWN"), (77, "ACROSS THE *ASPHALT,*"),
 (80, "WHILE YOUR RIGHT LEG"), (84, "RUNS A *FOUR-MINUTE MILE*"), (88, "AND *NETWORKS*"), (90, "AT A *COFFEE SHOP.*"),
 (94, "BY *THURSDAY*"), (96, "IT'S GOT A *LINKEDIN,*"), (100, "A *MORNING ROUTINE,*"), (103, "AND A *RESTRAINING ORDER*"),
 (107, "AGAINST YOUR *LEFT LEG*"), (111, "FOR *\"HOLDING IT BACK.\"*"),
 (115, "YOU TRY *DRUGGING* IT"), (119, "WITH *NYQUIL,*"), (121, "SO IT DRAGS YOU"), (125, "TO *COURT,*"),
 (127, "PROVES YOU'RE A"), (130, "*TOXIC ROOMMATE,*"), (132, "AND WINS *FULL CUSTODY*"), (136, "OF YOUR *PELVIS.*"),
 (139, "NOW YOU'RE LEGALLY"), (142, "A *PASSENGER.*"), (144, "IT MOVES YOU"), (147, "TO A *HIGH-RISE,*"),
 (150, "BUYS A *STANDING DESK,*"),
 (154, "AND MAKES YOU DO *LUNGES*"), (159, "AT *4 AM*"), (162, "WHILE YOU *CRY*"), (165, "INTO THE *CARPET.*"),
 (168, "THERE'S ONLY *ONE WAY*"), (172, "TO END THIS."), (175, "YOU JUST GOTTA *TRICK* IT BACK"),
 (181, "ONTO A *F###ING TOILET.*"),
]
NUM = {'f###ing': 'fucking', 'f###': 'fuck', '4': 'four'}
assert len(W) == 185, len(W)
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
