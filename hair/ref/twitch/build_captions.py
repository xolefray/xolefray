"""Director: build captions_data.py from audio/words.json. Chunks = (first word index, text). *word* = yellow."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(f'{D}/audio/words.json')); cuts = json.load(open(f'{D}/audio/cuts.json'))
C = [
 (0, "TWO HOURS OF *SLEEP*"), (4, "AND FOUR *ENERGY DRINKS* LATER,"), (9, "YOUR *LEFT EYE*"), (12, "STARTS *TWITCHING*"),
 (14, "LIKE A *BROKEN*"), (17, "*TURN SIGNAL.*"),
 (19, "YOU'RE AT THE *GROCERY STORE*"), (24, "TRYING TO ACT *NORMAL,*"), (28, "ACCIDENTALLY *RAPID-FIRE*"),
 (31, "*WINKING* AT A"), (34, "MASSIVE *BIKER.*"), (36, "HE *BLUSHES,*"), (38, "DROPS HIS *MILK*"),
 (41, "AND *WHISPERS,*"), (43, "*\"MIDNIGHT.\"*"),
 (44, "YOU *PANIC*"), (46, "AND *SQUINT,*"), (48, "*SPASMING* STRAIGHT"), (50, "AT AN *UNDERCOVER COP.*"),
 (54, "HE THINKS IT'S"), (57, "THE *RAID* SIGNAL"), (60, "AND *SPEARS* A GUY"), (64, "BUYING *BANANAS*"),
 (66, "INTO THE *YOGURT.*"),
 (69, "*TOTAL RIOT.*"), (71, "YOU *SPRINT* OUTSIDE,"), (74, "*DUCT-TAPE* A BLACK"), (78, "*NAPKIN* OVER YOUR EYE"),
 (82, "AND ACCIDENTALLY"), (84, "LOOK LIKE A *F###ING*"), (88, "*CARTEL BOSS.*"), (90, "A BLACK *SUV*"),
 (93, "*SCOOPS* YOU *UP.*"),
 (96, "*SUDDENLY* YOU'RE"), (98, "RUNNING THE *MAFIA.*"), (101, "\"BOSS, SINK THE *YACHT?\"*"), (105, "*TWITCH.*"),
 (106, "*BOOM.*"), (107, "\"BRIBE THE *MAYOR?\"*"), (110, "*TWITCH.*"), (111, "\"INVADE *CANADA?\"*"),
 (113, "*DOUBLE TWITCH.*"), (115, "YOU HAVEN'T SPOKEN"), (118, "A *F###ING* WORD."),
 (121, "TEN MINUTES LATER"), (124, "YOU OWN *THREE STATES*"), (128, "AND *TORONTO.*"), (130, "YOU FINALLY *CHUG* WATER"),
 (134, "AND EAT A *BANANA.*"), (138, "THE *TWITCH* STOPS."), (141, "*DEAD F###ING SILENCE.*"),
 (144, "*FORTY ARMED MOBSTERS*"), (147, "STARE AT YOU."), (150, "YOU OPEN YOUR MOUTH"), (154, "TO *CONFESS*"),
 (156, "YOU WORK AT *TARGET\u2014*"),
 (160, "WHEN THE *BIKER*"), (163, "*KICKS* THE DOOR DOWN"), (167, "HOLDING *ROSES.*"), (169, "YOUR *RIGHT EYE* TWITCHES."),
 (173, "*\"LOCK THE DOOR.\"*"),
]
NUM = {'f###ing': 'fucking', 'f###': 'fuck'}
assert len(W) == 176, len(W)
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
