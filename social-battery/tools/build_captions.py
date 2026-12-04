"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "In this town,"), (3, "every time you"), (6, "tell a *lie,*"), (9, "you *float higher.*"),
 (12, "See that kid"), (15, "up by the clouds?"),
 (19, "He told his mom"), (23, "he brushed his teeth."),
 (27, "That was *3 weeks* ago."),
 (32, "Now she sends him"), (36, "sandwiches *by drone.*"),
 (39, "My name is *Milo,*"), (43, "and the rules"), (46, "are simple."),
 (48, "Everything valuable"), (50, "floats in the sky—"), (54, "*cash,*"), (55, "*diamonds,*"), (56, "*treasure chests.*"),
 (58, "Tell a lie,"), (61, "*float up.*"), (63, "Tell the truth,"), (66, "*drop* back down."),
 (69, "That's why everyone wears"), (73, "*iron boots*"), (75, "and anchor ropes."),
 (78, "My neighbor"), (80, "tried lying"), (82, "*without boots.*"),
 (84, "We still wave"), (87, "at him when we"), (91, "look at *the moon.*"),
 (95, "My *grandma*"), (97, "doesn't even lie."),
 (100, "She just *glares*"), (103, "at the sky"), (106, "until the coins"), (109, "fall into her yard."),
 (113, "She says"), (115, "gravity is"), (117, "*scared* of her."),
 (120, "And the richest"), (123, "kid in town"), (126, "is *Vince.*"),
 (128, "Gold anchor boots,"), (131, "floating mansion—"),
 (133, "he hasn't told"), (136, "a *truth* since"), (139, "third grade."),
 (141, "And me?"), (143, "I was *terrible*"), (146, "at lying."),
 (148, "My first try,"), (151, "I said,"), (153, "\"I love *homework.*\""),
 (156, "I floated"), (158, "*2 inches*"), (160, "and found a penny."),
 (164, "Vince laughed"), (166, "so hard"), (168, "he dropped a *diamond*"), (172, "on my head."),
 (175, "Worse, I had a"), (179, "pet turtle"), (181, "named *Kevin.*"),
 (183, "*40 pounds.*"), (185, "Did nothing."), (187, "Only ate *rocks.*"),
 (190, "So I *trained.*"), (193, "I lied"), (195, "in the mirror"), (198, "for hours."),
 (200, "\"I'm *8 feet* tall.\""), (204, "\"I invented *pizza.*\""),
 (207, "\"I never check"), (210, "my phone"), (212, "at *3 AM.*\""),
 (216, "Soon I was"), (219, "floating past rooftops."),
 (222, "I dodged"), (224, "angry sky *seagulls,*"), (227, "outflew a"), (229, "*thundercloud,*"), (230, "and raided *blimps—*"),
 (233, "while Kevin sat"), (236, "in my backpack"), (239, "eating *gravel.*"),
 (241, "Then one night,"), (244, "the sky"), (246, "turned *gold.*"),
 (248, "A *Mythic*"), (250, "*Cloud Vault*"), (252, "spawned at"), (254, "the edge of space—"),
 (258, "worth *10 billion* dollars."),
 (262, "The whole town"), (265, "started *lying*"), (267, "at once."),
 (269, "Vince blasted"), (271, "up *first.*"),
 (273, "I was *dead last,*"), (277, "dragged down by my"), (281, "*40-pound* turtle."),
 (284, "One by one,"), (287, "everyone lied"), (289, "*too hard*"), (291, "and shot straight"), (294, "past the cloud"), (297, "*into orbit.*"),
 (299, "Only Vince and I"), (303, "made it."),
 (305, "I grabbed"), (307, "the vault—"), (309, "then *WHAM!*"),
 (311, "Vince smacked me"), (314, "with a *golden shovel,*"), (318, "snatched it,"),
 (320, "and yelled,"), (322, "\"I'm the *greatest*"), (325, "kid in the *universe!*\""),
 (329, "*Huge* mistake."),
 (331, "Before he locked"), (334, "his boots,"), (336, "*Kevin* crawled"), (338, "out of my backpack"),
 (342, "and *bit* clean"), (345, "through Vince's"), (347, "anchor strap."),
 (349, "*10 years* of lies"), (353, "hit Vince"), (355, "at once."),
 (357, "He blasted"), (359, "into space"), (361, "like a *firework,*"),
 (364, "dropping the vault"), (367, "right into"), (369, "my hands."),
 (371, "I started"), (373, "floating away too—"),
 (376, "so I told"), (379, "the *hardest truth*"), (382, "I knew."),
 (384, "\"Honestly,"), (385, "I'm completely"), (387, "*broke.*\""),
 (388, "*Gravity*"), (389, "slammed back on."),
 (392, "I landed right"), (395, "in my yard"), (398, "with *10 billion* dollars."),
 (402, "Now Kevin has"), (405, "a *gold pond,*"),
 (408, "and Vince waves"), (411, "at us from"), (414, "*the moon.*"),
 (416, "Oh, and the"), (419, "*toothbrush kid?*"),
 (421, "He was hiding"), (424, "in *3 shots*"), (427, "of this video."),
 (430, "Did you *spot him?*"),
]
assert len(W) == 434, len(W)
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
