from harness import *
import harness as Hn
ims = []
def one(name, items, tgt, dist, yaw, pitch, fov=30, lab=None):
    cam = orbit(tgt, dist, yaw, pitch, fov)
    t0 = time.time()
    im = render(cam, floor_items() + items, center=tgt, radius=8)
    print(lab or name, len(items), 'items', '%.2fs' % (time.time() - t0))
    ims.append(label(im, lab or name))
one('phone', P.prop('phone', pos=(0, 0.6, 0)), (0, 1.0, 0), 4.5, 15, 8, lab='phone msg')
one('phone', P.prop('phone', pos=(0, 0.6, 0), screen='on', color='coral'), (0, 1.0, 0), 4.5, -30, 8, lab='phone on')
one('phone', P.prop('phone', pos=(0, 0.6, 0), rot=(160, 0, 0), screen='off'), (0, 1.0, 0), 4.5, 0, 8, lab='phone back')
one('box', P.prop('box', pos=(0, 0, 0), eyes=(0.6, 0.0)), (0, 2.1, 0), 16, 20, 8, lab='box eyes R')
one('box', P.prop('box', pos=(0, 0, 0), eyes=(-0.6, 0.2), blink=0.0, flaps=0.7), (0, 2.1, 0), 16, -35, 15, lab='box flaps')
one("box", P.prop("box", pos=(0, 0, 0), eyes=None, crumple=0.8), (0, 2.1, 0), 16, 70, 10, lab='box crumple back')
one('clip', P.prop('clipboard', pos=(0, 0.3, 0), rot=(15, -10, 0)), (0, 1.0, 0), 4.5, 10, 8, lab='clipboard')
one('bird', P.prop('bird', pos=(0, 0, 0), perched=True, look=20), (0, 0.3, 0), 2.2, 35, 10, lab='bird perched')
one('bird', P.prop('bird', pos=(0, 0.5, 0), flap=0.25), (0, 0.7, 0), 2.2, 60, 15, lab='bird flap')
one('horn', P.prop('party_horn', pos=(0, 1, 0), rot=(70, 0, 0), blow=0.0) + P.prop('party_horn', pos=(0, 0.4, 0.5), rot=(70, 0, 0), blow=1.0), (0.5, 0.8, 0), 4.0, 0, 8, lab='horn')
one('hat', P.prop('party_hat', pos=(0, 0, 0)), (0, 0.6, 0), 3.5, 20, 10, lab='hat')
c = P.confetti((0, 2, 0), 0.5, floor=0.0)
one('conf', c, (0, 2.5, 0), 14, 0, 6, lab='confetti .5')
sheet(ims, 6, OUT + '/pass2.png')
