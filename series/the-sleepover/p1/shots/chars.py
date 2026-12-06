# Series characters: keep identical across every part of "The Sleepover"
import sys, os, math
from toon3d import *
YOU_SLEEVE = "#7a2e3a"; YOU_SKIN = "#e0a47a"
def theo(loc, rot_z=0, expression="neutral", pose="stand", lying=False, phone_glow=False):
    g = person(loc, rot_z, shirt="#3a6fd8", pants="#2a2a35", skin="#8d5a3b", hair="#1a120c",
               hair_style="curly", expression=expression, pose=pose, glasses=True)
    if lying:
        g.rotation_euler = (math.radians(-88), 0, math.radians(rot_z)); g.location.z += 0.32
    return g
def living_room(clock="23:58"):
    room(5.5, 7, 2.6, wall="#b9824f", wall2="#a87446", floor="#5e3a22", ceiling="#7a5a40", trim="#2f4a3c", ceiling_light=False, right_hole=(2.6, 1.45, 1.3, 1.2))
    # TV glow corner
    box((1.4, 0.4, 0.5), (-1.6, 4.6, 0.25), "#5a3a24")
    box((1.2, 0.08, 0.7), (-1.6, 4.6, 0.9), "#111111")
    plane((1.1, 0.6), (-1.6, 4.555, 0.9), "#7fb8ff", rot=(90, 0, 0), kind="emit", emit=2.0)
    point_light((-1.6, 4.0, 1.0), "#7fb8ff", 90, 0.5)
    # couch
    box((2.4, 0.9, 0.45), (1.4, 5.3, 0.25), "#8a3b3b"); box((2.4, 0.25, 0.6), (1.4, 5.7, 0.7), "#8a3b3b")
    for x in (0.25, 2.55): box((0.25, 0.9, 0.6), (x, 5.3, 0.4), "#7a3333")
    # rug + sleeping bags
    box((3.4, 2.6, 0.02), (0, 2.4, 0.01), "#b8463a", bevel=0)
    box((0.9, 2.0, 0.18), (-0.9, 2.3, 0.09), "#2f6fa8"); box((0.9, 2.0, 0.18), (0.6, 1.7, 0.09), "#3f8a4a")
    box((0.5, 0.35, 0.14), (-0.9, 3.15, 0.2), "#f2f2f2")
    # snacks
    cyl(0.12, 0.2, (0.2, 3.3, 0.1), "#e8b23a"); box((0.25, 0.08, 0.32), (0.55, 3.4, 0.16), "#d6402e")
    window((2.73, 2.6, 1.45), rot_z=90, w=1.3, h=1.2, see_through=True)
    # sleepover mess: pizza box, cups, controller
    box((0.5, 0.5, 0.05), (0.9, 3.2, 0.04), "#e0c9a0"); box((0.42, 0.42, 0.01), (0.9, 3.2, 0.07), "#d9a441")
    cyl(0.05, 0.12, (1.3, 3.0, 0.07), "#e33b3b"); cyl(0.05, 0.12, (-0.1, 3.7, 0.07), "#3bb0e3")
    box((0.22, 0.12, 0.05), (0.35, 2.75, 0.04), "#222222")
    clock_sign(clock, (-2.72, 3.4, 2.0), rot_z=-90)
    sun(rot=(70, 0, 40), color="#7c8fd6", power=0.35)

def outside_yard(figure=None):
    """Front yard seen through the living-room window. figure: None | "lamp" (far, under lamp) | "glass" (pressed to the window)."""
    ground("#1f3a28", z=-0.02)
    streetlight((7.5, 1.5, 0))
    fence((4.5, -3, 0), (4.5, 8, 0))
    tree((9, 5, 0), 4.5); bush((5.5, 0.2, 0), 0.7)
    house((14, 3, 0), rot_z=90, lit=False)
    night_sky(80)
    if figure == "lamp":
        person((6.2, 2.7, 0), rot_z=-90, shirt="#0b0b0e", pants="#0b0b0e", skin="#0b0b0e", hair="#050505", eyes="dot", height=1.08)
        ball(0.035, (5.93, 2.62, 1.78), "#ffffff", kind="emit", emit=6); ball(0.035, (5.93, 2.8, 1.78), "#ffffff", kind="emit", emit=6)
    elif figure == "glass":
        person((3.25, 2.6, 0), rot_z=-90, shirt="#0b0b0e", pants="#0b0b0e", skin="#0b0b0e", hair="#050505", eyes="dot", height=1.05)
        ball(0.045, (2.98, 2.5, 1.74), "#ffffff", kind="emit", emit=6); ball(0.045, (2.98, 2.7, 1.74), "#ffffff", kind="emit", emit=6)
        ball(0.1, (2.8, 2.25, 1.55), "#0b0b0e", scale=(0.4, 1, 1.3))
def curtains():
    box((0.08, 0.5, 1.6), (2.68, 1.75, 1.45), "#d9b44a"); box((0.08, 0.5, 1.6), (2.68, 3.45, 1.45), "#d9b44a")
