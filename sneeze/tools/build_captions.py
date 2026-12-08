"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "YOU'RE AT A *DEAD-SILENT*"), (4, "*FUNERAL*"), (5, "AND FEEL A *SNEEZE* COMING,"),
 (10, "SO YOU *PINCH* YOUR NOSE"), (15, "TO HOLD IT IN."),
 (19, "THEN YOU,"), (21, "BEING A *SEMIGENIUS,*"), (24, "SLAP *DUCT TAPE*"), (27, "OVER YOUR MOUTH TOO"),
 (31, "SO *ZERO* SOUND ESCAPES."),
 (35, "YOUR HEAD *INFLATES*"), (38, "LIKE A *F###ING*"), (41, "*BEACH BALL*"), (43, "AND VENTS STRAIGHT"),
 (46, "OUT YOUR *EARS.*"), (49, "TWO *AIR JETS*"), (52, "LAUNCH THE *CASKET*"), (55, "THROUGH THE *STAINED-GLASS*"), (58, "*WINDOW.*"),
 (59, "*SWAT* KICKS IN"), (62, "THE CHURCH DOORS."), (65, "YOU UNPLUG"), (67, "ONE *NOSTRIL*"),
 (69, "AND BLOW THEIR"), (72, "*F###ING VAN*"), (74, "INTO THE NEXT *COUNTY.*"), (78, "*F###.*"),
 (79, "WAIT— I KNOW."), (82, "*NASA* HIRES YOU"), (85, "AS A REUSABLE"), (88, "*ROCKET BOOSTER.*"),
 (90, "STRAP A *SATELLITE*"), (93, "TO YOUR FACE,"), (96, "WAVE A *FEATHER—*"), (99, "*ACHOO!*"),
 (100, "STRAIGHT TO *MARS.*"), (103, "*ZERO* FUEL."), (105, "*GENIUS.*"),
 (106, "WAIT, *F###—*"), (108, "THEY NEED TO LAUNCH"), (112, "A *DEEP-SPACE PROBE.*"), (115, "*PERFECT.*"),
 (116, "THE *LONGER* YOU HOLD IT,"), (121, "THE *BIGGER* THE BLAST."),
 (125, "SO YOU *SNORT*"), (128, "A POUND OF *BLACK PEPPER,*"), (133, "*CLAMP* YOUR NOSE"),
 (136, "WITH A *VISE GRIP,*"), (140, "AND HOLD ONE SNEEZE"), (144, "FOR A *F###ING YEAR.*"),
 (148, "*ALLERGY SEASON* HITS?"), (151, "*GOOD—*"), (152, "EXTRA *THRUST.*"),
 (154, "*ONE YEAR* LATER,"), (157, "*LAUNCH DAY.*"), (159, "THEY AIM YOUR FACE"), (163, "AT THE SKY"),
 (166, "AND *UNSCREW* THE CLAMP."), (170, "*BOOM!*"),
 (171, "THE *PROBE* LEAVES"), (174, "THE *MILKY WAY*"), (177, "AND *EARTH* GETS"), (180, "KNOCKED BACKWARDS"),
 (182, "OUT OF *ORBIT.*"),
 (185, "EVERYONE'S *FREEZING*"), (187, "IN DEEP SPACE."), (190, "SOMEBODY STILL SAYS"), (193, '"*BLESS YOU.*"'),
 (195, "*F###ING GENIUS.*"),
]
NUM = {'f###ing': 'fucking', 'f###': 'fuck'}
assert len(W) == 197, len(W)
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
