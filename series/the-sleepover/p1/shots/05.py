from chars import *
reset(sky="#05070f", ambient=0.12)
room(1.8, 8, 2.6, wall="#8a6a5a", wall2="#7a5c50", floor="#5a3a26", trim="#2d3e35", ceiling_light=False)
door((0, 6.95, 0), open_deg=lerp(-18, -48), color="#5a2a22", frame="#c9b9a0")
box((0.7, 0.05, 2.0), (0.0, 7.05, 1.0), "#000000", bevel=0)  # darkness behind door
# night light in the outlet
ball(0.05, (-0.86, 3.2, 0.35), "#ffcf7a", kind="emit", emit=5); point_light((-0.7, 3.2, 0.4), "#ffcf7a", 12, 0.05)
for y in (2, 4.5): box((0.04, 0.5, 0.4), (0.88, y, 1.5), "#d6c09a")  # picture frames
cam_pov(eye=(0, 0, 1.55), look=(0, 6, 1.2), fisheye=True)
pov_arms(sleeve=YOU_SLEEVE, skin=YOU_SKIN, holding="flashlight")
render()
