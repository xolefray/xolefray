"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "YOU TOUCH A *DOORKNOB*"), (4, "AND GET *SHOCKED*"), (7, "SO *F###ING* HARD"), (10, "YOUR *SKELETON* FLASHES"),
 (13, "SO YOU,"), (15, "BEING A *SEMIGENIUS,*"), (18, "SLAP A *METAL POLE*"), (22, "TO DRAIN IT"), (25, "ALL AT ONCE"),
 (28, "A BOLT OF *LIGHTNING*"), (32, "SHOOTS OUT YOUR HAND"), (36, "AND *KILLS POWER*"), (39, "TO THE WHOLE BLOCK"),
 (43, "A *COP* GRABS YOU"), (47, "AND GETS *LAUNCHED*"), (50, "INTO A *BUSH*"),
 (53, "*SWAT* PULLS UP"), (56, "IN *RUBBER SUITS*"), (59, "YOU RAISE YOUR HANDS"), (63, "AND FRY THEIR"), (66, "*F###ING VAN*"),
 (68, "*F###.*"),
 (69, "WAIT— I KNOW."), (72, "YOU GET HIRED"), (75, "AS THE CITY'S"), (78, "*POWER PLANT*"),
 (80, "*WOOL SOCKS,*"), (82, "*SHAG RUG,*"), (84, "TOUCH A WIRE—"), (87, "*BOOM*"),
 (88, "*FREE* ELECTRICITY"), (90, "FOR EVERYONE"), (92, "*GENIUS.*"),
 (93, "WAIT, *F###—*"), (95, "THE SOCKS *DISINTEGRATE*"), (98, "IN *10* SECONDS"),
 (101, "*PERFECT.*"), (102, "MORE *FRICTION*"), (104, "MEANS MORE *VOLTAGE*"),
 (107, "SO YOU PUT *CARPET*"), (111, "ON A *TREADMILL,*"), (114, "WRAP YOURSELF IN"), (117, "*12* FLEECE BLANKETS,"),
 (120, "AND SHUFFLE"), (122, "FOR A *F###ING YEAR*"),
 (126, "YOUR HOUSE CATCHES *FIRE?*"), (130, "*GOOD—*"), (131, "DRIER AIR"),
 (133, "*1 YEAR* LATER,"), (136, "*GLOBAL BLACKOUT*"), (138, "THEY WHEEL YOU OUT"), (142, "IN A *GLASS BOX*"),
 (146, "YOU TAP THE WIRE"), (150, "WITH ONE *PINKY—*"), (153, "*BOOM*"),
 (154, "*LIGHTNING* HITS"), (156, "THE *MOON*"), (158, "AND POWERS *EARTH*"), (161, "FOR A *1,000* YEARS"),
 (165, "EVERY *PHONE*"), (167, "ON THE PLANET"), (170, "*EXPLODES*"), (171, "FROM *OVERCHARGING*"),
 (173, "YOU'RE *FLOATING*"), (175, "*6 FEET*"), (177, "OFF THE GROUND"),
 (180, "*F###ING GENIUS.*"),
]
NUM = {'10': 'ten', '12': 'twelve', '1': 'one', '1000': 'thousand', '6': 'six', 'f###ing': 'fucking', 'f###': 'fuck'}
assert len(W) == 182, len(W)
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
