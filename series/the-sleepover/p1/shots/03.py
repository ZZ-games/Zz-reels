from chars import *
reset(sky="#0d1226", ambient=0.3)
living_room("23:59")
t = theo((-0.9, 1.3, 0), rot_z=0, lying=True, expression="asleep")
# his phone glowing in his hand
box((0.08, 0.15, 0.015), (-0.5, 2.55, 0.45), "#151515")
plane((0.065, 0.12), (-0.5, 2.55, 0.459), "#9fd4ff", kind="emit", emit=3)
point_light((-0.5, 2.55, 0.7), "#9fd4ff", 15, 0.05)
cam_pov(eye=(-0.35, 2.45, 1.45), look=(-0.9, 3.15, 0.45), fisheye=True)
pov_arms(sleeve=YOU_SLEEVE, skin=YOU_SKIN, holding="phone", phone_text="23:59", left=True)
render()
