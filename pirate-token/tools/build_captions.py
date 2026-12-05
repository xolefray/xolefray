"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "In this town,"), (3, "every chest has"), (6, "a *1-in-137,500*"), (16, "chance of dropping"), (19, "the *Pirate Token.*"),
 (22, "Whoever finds it"), (25, "gets the entire store"), (29, "for *free.*"),
 (31, "See *that guy?*"), (34, "His squad is"), (37, "getting *jumped*"), (39, "right behind him."),
 (42, "He doesn't care—"), (45, "he's still"), (47, "opening chests"), (49, "in the *storm.*"),
 (52, "My name is *Milo,*"), (56, "and if one"), (59, "teammate pulls it,"), (62, "the whole"), (64, "*squad* wins."),
 (66, "So nobody"), (68, "*fights* anymore."),
 (70, "We're basically"), (72, "*coal miners.*"),
 (74, "*Rich kids*"), (76, "demolish whole"), (78, "*skyscrapers*"), (79, "just to break"), (82, "chests faster."),
 (84, "My neighbor"), (86, "opened *50,000,*"), (89, "got *nothing,*"),
 (91, "and now yells"), (94, "that everyone"), (96, "who owns it"), (99, "is a *paid actor.*"),
 (103, "My *grandma*"), (105, "tried once,"), (107, "pulled a *loading screen,*"),
 (111, "and said her *knees*"), (115, "don't do"), (117, "those odds."),
 (119, "And me?"), (121, "*4 days* straight"), (124, "with my squad—"), (127, "*40,000* chests,"), (130, "*0* tokens."),
 (132, "Meanwhile,"), (133, "my turtle *Kevin*"), (136, "just chewed"), (138, "on *rocks.*"),
 (140, "Then came"), (142, "the final"), (144, "*Treasure Hour.*"),
 (146, "We ran routes"), (149, "until *2 minutes* left."),
 (153, "*Nothing.*"),
 (154, "Finally,"), (155, "my whole squad"), (158, "*snapped,*"), (159, "gave up,"),
 (161, "and *left* the party."),
 (165, "*3 seconds*"), (167, "after they left,"), (170, "*Kevin* tripped"), (172, "into one"), (174, "*rusty* leftover chest"), (177, "in the storm."),
 (180, "*Pop.*"),
 (181, "Out floated"), (183, "the glowing"), (185, "*Pirate Token.*"),
 (187, "Now I own"), (190, "the *entire store,*"),
 (193, "Kevin has a"), (196, "*golden bandana*—"),
 (198, "and my squad"), (201, "*blocked* my number."),
]
NUM = {'1-in-137500': 'one in one hundred thirty seven thousand five hundred', '50000': 'fifty thousand',
       '40000': 'forty thousand', '4': 'four', '0': 'zero', '2': 'two', '3': 'three'}
assert len(W) == 204, len(W)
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
def norm(x): return re.sub(r"[^a-z0-9'-]", '', x.lower()).strip('-')
capw = []
for i, txt in C:
    for w in txt.replace('*', '').replace('—', ' ').replace('...', ' ').split():
        w = norm(w).replace(',', '')
        if w: capw.extend(NUM.get(w, w).split())
spw = [norm(w['w']) for w in W]
assert capw == spw, [(a, b) for a, b in zip(capw, spw) if a != b][:5]
print('caption words == spoken words:', len(capw))
