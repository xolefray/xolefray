"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "What if everyone's"), (3, "*social battery*"), (5, "floated above"), (7, "their head?"),
 (9, "Hit *0* percent,"), (12, "and you instantly"), (15, "*freeze* like a statue—"),
 (19, "people literally"), (21, "carry you around"), (24, "like *furniture.*"),
 (26, "*Milo* was already"), (29, "down to *18* percent"), (33, "when *Maya* texted him"), (37, "to meet outside."),
 (40, "One problem—"), (42, "the hallway"), (44, "was *packed.*"),
 (46, "Eye contact"), (48, "cost *3* percent."), (51, "Small talk"), (53, "cost *10.*"),
 (55, "So Milo went"), (58, "full *stealth mode.*"),
 (61, "He *army-crawled*"), (63, "past his"), (65, "chatty teacher—"), (67, "down to *12.*"),
 (70, "Then he hid"), (73, "inside a"), (75, "*cardboard box*"), (77, "and shuffled"), (79, "past the crowd—"), (82, "down to *8.*"),
 (85, "*3 feet* from"), (88, "the exit doors."), (91, "Almost *free.*"),
 (93, "Until his"), (95, "best friend *Kevin*"), (98, "*ripped* the box"), (101, "clean off his head."),
 (105, "\"Everybody sing"), (107, "*happy birthday*"), (109, "to Milo!\""), (111, "It wasn't even"), (114, "*his* birthday."),
 (116, "*20 kids*"), (118, "stared and sang."), (121, "*6* percent."), (123, "*3* percent."), (125, "Flashing red"), (127, "at *1* percent."),
 (130, "Milo *sprinted*"), (132, "out the doors"), (135, "and skidded up"), (138, "to Maya's bench."),
 (141, "\"Hey Maya,"), (143, "sorry I'm—\""), (145, "*0* percent."),
 (147, "He shut down"), (150, "mid-sentence"), (151, "and froze solid"), (154, "like a *plastic statue.*"),
 (158, "Maya looked at him,"), (162, "laughed softly,"), (164, "and whispered,"), (166, "\"Honestly..."), (167, "*same.*\""),
 (168, "One second later,"), (171, "her badge"), (173, "hit *0* too—"), (176, "and she stiffly"), (179, "*tipped sideways*"), (181, "right beside him."),
 (184, "*0 words* spoken."), (187, "*Best hangout* ever."),
]
NUM = {'0': 'zero', '3': 'three', '6': 'six', '8': 'eight', '10': 'ten', '12': 'twelve', '18': 'eighteen', '20': 'twenty', '1': 'one'}
assert len(W) == 190, len(W)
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
def norm(x): return re.sub(r"[^a-z0-9'-]", '', x.lower())
capw = []
for i, txt in C:
    for w in txt.replace('*', '').replace('—', ' ').replace('...', ' ').split():
        w = norm(w)
        if w: capw.append(NUM.get(w, w))
spw = [norm(w['w']) for w in W]
assert capw == spw, [(a, b) for a, b in zip(capw, spw) if a != b][:5]
print('caption words == spoken words:', len(capw))
