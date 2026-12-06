from chars import *
reset(sky="#0d1226", ambient=0.3)
living_room("23:58")
theo((-0.9, 1.3, 0), rot_z=0, lying=True, expression="asleep")
lamp((2.2, 4.6, 0), on=True)
cam_pov(eye=(0.7, 0.6, 1.0), look=(-0.6, 3.6, 0.45), fisheye=True)
pov_arms(sleeve=YOU_SLEEVE, skin=YOU_SKIN, holding="phone", phone_text="23:58")
render()
