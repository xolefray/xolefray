import sys; sys.argv=['x','none','1080','1920']
exec(open('/home/user/xolefray/phone-battery/tests/setb/sheets.py').read())
import set_park as SP
items, sp, mp = park_scene(1.0)
items += [P.sparkle(p, 1.4, 0.4 + 0.2*i) for i,p in enumerate(SP.PARK['sparkles'])][0] if False else []
for i,p in enumerate(SP.PARK['sparkles']): items += P.sparkle(p, 1.6, 0.35 + 0.13*i)
for i,p in enumerate(SP.PARK['confetti'][:3]): items += P.confetti(p, 0.6, n=40, seed=i, spread=3.5, floor=0.12)
cam = SP.PARK_CAMS['statue_hero']
im = rend({'cam': cam, 'items': items, **look('day', center=(0,0,0), radius=40)}, 'FINAL park statue_hero 1080')
im.save(OUT+'final_park_statue_hero.png'); guides(im).resize((540,960)).save(OUT+'final_park_statue_hero_guides.png')
mp2 = SP.milo_hang_pose()
items = SP.tilt_items(0.45) + A.avatar_items('milo', mp2)
for (pt, sv) in SP.TILT['splash']: items += SP.splash_items(pt, (0.45 - sv) * 2.0, 1.4)
cam = SP.tilt_cam(1.0)
im = rend({'cam': cam, 'items': items, **look('day', center=(0,0,0), radius=60)}, 'FINAL tilt k1 slide .45 1080')
im.save(OUT+'final_tilt_k1.png'); guides(im).resize((540,960)).save(OUT+'final_tilt_k1_guides.png')
print('park static', len(SP.park_static()), 'cloth', len(SP.cloth_items(0.0)), 'tilt static', len(SP.tilt_static()), 'houses', [len(g) for g in SP.tilt_house_groups(0)], 'splash max', max(len(SP.splash_items((0,0,0),t/20,1)) for t in range(26)), 'trophy', len(SP.trophy_battery(pos=(0,0,0))))
