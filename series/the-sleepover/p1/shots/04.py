from chars import *
reset(sky="#0d1226", ambient=0.25)
living_room("00:01"); outside_yard("lamp"); curtains()
cam_pov(eye=(0.3, 2.2, 1.0), look=(4, 2.65, 1.45), fisheye=True)
pov_arms(sleeve=YOU_SLEEVE, skin=YOU_SKIN, holding="none")
render()
