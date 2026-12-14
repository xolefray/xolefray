"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "YOU FELL ASLEEP"), (3, "WITH *WET HAIR*"), (6, "AND WOKE UP"), (9, "WITH A *COWLICK*"), (12, "*HARDER* THAN"),
 (14, "*REBAR.*"), (15, "YOU *TRY* TO"), (18, "*COMB* IT —"), (20, "THE COMB *SNAPS.*"), (23, "YOU *SMACK* IT"),
 (26, "WITH A *HAMMER —*"), (29, "THE HAMMER"), (31, "*SHATTERS.*"),
 (32, "SO YOU,"), (34, "BEING A"), (36, "*SEMI-GENIUS,*"), (38, "OPEN A *BUSINESS.*"), (41, "YOU *JACK UP*"),
 (44, "A *HONDA CIVIC*"), (47, "WITH YOUR *BANGS.*"), (50, "YOU *PRY OPEN*"), (53, "AN *ATM*"),
 (55, "WITH YOUR *FOREHEAD.*"), (58, "YOU *HAUL* A"), (61, "*FRIDGE* UP"), (63, "FOUR *FLIGHTS*"),
 (65, "*BALANCED* ON"), (67, "ONE *STRAND.*"), (69, "*GENIUS.*"),
 (70, "*WAIT —*"), (71, "*F###.*"), (72, "YOUR *LANDLORD*"), (74, "SEES YOUR"), (76, "CEILING *SAGGING.*"),
 (78, "HE OFFERS YOU"), (81, "*TWENTY BUCKS*"), (83, "TO PROP IT UP"), (87, "FOR A *SECOND,*"), (90, "THEN *POURS*"),
 (92, "WET *CONCRETE*"), (94, "OVER YOUR *SHOES*"), (97, "AND *BOLTS*"), (99, "YOUR *COWLICK*"),
 (101, "STRAIGHT INTO"), (103, "THE *BEAM.*"),
 (105, "I KNOW —"), (107, "JUST *YANK*"), (109, "YOURSELF *FREE.*"), (111, "YOU *PULL.*"), (113, "*BOOM.*"),
 (114, "THE WHOLE *BUILDING*"), (117, "*SHIFTS* TWO"), (119, "*INCHES*"), (120, "AND YOUR"), (122, "*UPSTAIRS*"),
 (123, "*NEIGHBOR* DROPS"), (125, "THROUGH THE *CEILING,*"), (128, "STILL SITTING"), (130, "ON THE *TOILET.*"),
 (133, "A CITY"), (135, "*INSPECTOR* TAPS"), (137, "YOUR *HAIRLINE*"), (139, "*SLAPS* A"), (141, "*GREEN PERMIT*"),
 (143, "ON YOUR *NOSE*"), (146, "AND *DECLARES*"), (148, "YOU *LEGALLY*"), (150, "*LOAD-BEARING.*"),
 (152, "YOU *CAN'T* LEAVE"), (155, "THE *LIVING ROOM*"), (158, "FOR *THIRTY* YEARS"),
 (161, "*GOOD NEWS:*"), (163, "YOU *CAN'T*"), (165, "GET *EVICTED.*"), (167, "*BAD NEWS:*"), (169, "*RENT'S*"),
 (170, "STILL GOING UP."), (173, "*F###ING*"), (174, "*GENIUS.*"),
]
NUM = {'f###': 'fuck', 'f###ing': 'fucking'}   # '#' = literal asterisk in overlay.py (censored)
assert len(W) == 175, len(W)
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
