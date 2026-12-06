from chars import *
reset(sky="#070a16", ambient=0.15)
living_room("00:04")
t = theo((-0.9, 1.3, 0), rot_z=0, lying=True, expression="asleep")
box((0.08, 0.15, 0.015), (-0.5, 2.55, 0.45), "#151515")
plane((0.065, 0.12), (-0.5, 2.55, 0.459), "#9fd4ff", kind="emit", emit=3)
point_light((-0.6, 2.9, 0.9), "#9fd4ff", 10, 0.05)
cam((-0.9, 2.55, 1.35), (-0.9, 3.2, 0.5), lens=24)
render()
