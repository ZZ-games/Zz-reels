from chars import *
reset(sky="#0b0f20", ambient=0.2)
# close-up of your phone: a big phone in front of the camera
box((3, 3, 0.05), (0, 2, 0), "#3f8a4a", bevel=0)  # sleeping bag below
g = empty((0, 1.0, 1.0)); g.rotation_euler = (math.radians(70), 0, math.radians(-4))
box((0.62, 1.15, 0.06), (0, 0, 0), "#1d1f22", parent=g, bevel=0.03)
plane((0.54, 1.0), (0, 0, 0.031), "#eef2f6", kind="emit", emit=1.3, parent=g)
box((0.54, 0.16, 0.002), (0, 0.42, 0.034), "#cfd8e0", kind="emit", emit=1.0, parent=g)
text("Theo", (0, 0.42, 0.037), 0.085, "#111111", rot=(0, 0, 0), parent=g, font="Montserrat")
box((0.48, 0.26, 0.002), (0, 0.12, 0.034), "#3a7bf0", kind="emit", emit=1.0, parent=g)
text("it can see", (0, 0.165, 0.037), 0.062, "#ffffff", rot=(0, 0, 0), parent=g, font="Montserrat", kind="emit", emit=1.2)
text("your screen", (0, 0.075, 0.037), 0.062, "#ffffff", rot=(0, 0, 0), parent=g, font="Montserrat", kind="emit", emit=1.2)
box((0.42, 0.14, 0.002), (-0.03, 0.335, 0.034), "#d9dee3", kind="emit", emit=1.0, parent=g)
text("don't look at the window", (-0.03, 0.335, 0.037), 0.03, "#333333", rot=(0, 0, 0), parent=g, font="Montserrat")
text("00:00", (0, -0.36, 0.037), 0.05, "#7a8794", rot=(0, 0, 0), parent=g, font="Montserrat")
for sx in (-1, 1):
    ball(0.13, (sx * 0.36, 0.86, 0.75), YOU_SKIN, scale=(0.8, 0.9, 1.4))
    limb((sx * 0.4, 0.6, 0.35), (sx * 0.37, 0.85, 0.7), 0.12, YOU_SLEEVE)
point_light((0, 0.6, 1.4), "#dfe8ff", 40)
cam((0, 0.05, 1.45), (0, 1.0, 0.95), lens=22)
render()
