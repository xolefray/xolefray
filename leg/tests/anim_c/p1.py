EXTRA = {}
POSES = []
aw = C._awake(0.0, 'curious', vibe=0)
for nm, lr, kr in (('a', (60, 70), 30), ('b', (60, -70), 30), ('c', (100, 60), 60)):
    q = T.sit(dict(aw, pos=(0, 0, 0), yaw=0, face='scheming'), seat_y=0.45)
    q.update(leg_l=(125, 22), knee_l=125, leg_r=lr, knee_r=kr, bend=-10, arm_l=(20, 20), arm_r=(20, 20), elbow_l=10, elbow_r=10)
    POSES.append((nm, q, (0, 1.5, 0.8)))
