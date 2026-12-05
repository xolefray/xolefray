"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "In this town,"), (3, "everything stops"), (5, "at *99%.*"),
 (8, "See that guy"), (11, "with the *10-tier cake?*"), (15, "*1 inch*"), (17, "from the table—"),
 (20, "*AH!*"), (21, "*ALMOST,*"), (22, "*ALMOST,*"), (23, "*ALMOST!*"),
 (24, "My name is *Milo,*"), (28, "and we're losing"), (31, "our *minds.*"),
 (33, "Downloads"), (34, "*freeze* forever."),
 (36, "Every vending machine"), (39, "snack gets stuck"), (42, "hanging by"), (44, "*one corner.*"),
 (46, "That guy's been"), (49, "*mid-sneeze*"), (50, "since *2021.*"),
 (52, "Finish one thing"), (55, "to a *100%,*"), (59, "and the curse"), (62, "*breaks.*"),
 (63, "*Rich kids*"), (65, "dropped their last"), (68, "*Lego brick*"), (70, "down a *drain.*"),
 (73, "My neighbor tried"), (76, "bench-pressing"), (77, "*2 pickup trucks*"), (80, "on his lawn—"),
 (83, "he's been stuck"), (86, "*1 inch*"), (88, "from the rack"), (91, "for *4 days.*"),
 (94, "*AH!*"), (95, "*ALMOST,*"), (96, "*ALMOST,*"), (97, "*ALMOST!*"),
 (98, "*Claw machines*"), (100, "drop prizes"), (102, "at *99%* too."),
 (106, "*Grandma* got annoyed,"), (109, "*kicked* the glass out,"), (113, "crawled inside,"),
 (115, "and walked home"), (118, "with *40 giant*"), (121, "*teddy bears.*"),
 (123, "So I tried"), (126, "dunking on a"), (129, "*3-foot* toddler hoop."),
 (132, "I leaped"), (134, "like *Jordan,*"), (136, "and the ball"), (139, "just kept *spinning*"), (142, "on the rim—"),
 (145, "*AH!*"), (146, "*ALMOST,*"), (147, "*ALMOST,*"), (148, "*ALMOST!*"),
 (149, "It popped"), (151, "right out."), (153, "I *collapsed.*"),
 (155, "*5 seconds* later,"), (158, "my turtle *Kevin*"), (161, "*chomped* the ball,"),
 (164, "*belly-flopped*"), (165, "through the hoop,"), (168, "and *shattered*"), (170, "the backboard."),
 (172, "*100%.*"), (175, "The curse"), (177, "*exploded*—"),
 (178, "every vending machine"), (181, "*buried* Main Street"), (184, "in *3 years*"), (187, "of stuck chips,"),
 (190, "that guy unleashed"), (193, "a *5-year sneeze,*"),
 (196, "and my neighbor"), (199, "finally *racked*"), (201, "the trucks,"), (203, 'yelled *"lightweight,"*'),
 (205, "and both of"), (208, "his *arms*"), (210, "*popped off*"), (212, "and rolled"), (214, "down the driveway."),
]
NUM = {'99': ['ninety-nine percent'], '100': ['hundred percent', 'one hundred percent'], '10-tier': ['ten-tier'],
       '1': ['one'], '2': ['two'], '4': ['four'], '40': ['forty'], '3-foot': ['three-foot'], '5': ['five'],
       '3': ['three'], '5-year': ['five-year']}
assert len(W) == 217, len(W)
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
        if W[C[k+1][0]].get('drop') and not W[i].get('drop'):   # narrator cut off by a meme drop: clear early
            e = min(e, W[last_i]['e'] + 0.4)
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
spw = [norm(w['w']) for w in W]
k = 0
for i, txt in C:
    assert k == i, (k, i, txt)
    for w in txt.replace('*', '').replace('—', ' ').replace('...', ' ').split():
        w = norm(w)
        if not w:
            continue
        for alt in NUM.get(w, [w]):
            a = alt.split()
            if spw[k:k + len(a)] == a:
                k += len(a); break
        else:
            raise AssertionError((i, txt, w, spw[k:k + 3]))
assert k == len(spw), (k, len(spw))
print('caption words == spoken words:', k)
