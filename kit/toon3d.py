"""
toon3d: tiny low-poly toon kit for Blender (bpy), so each shot can be scripted in ~40 lines.

Look: flat cel-shaded colors (Cycles Toon BSDF + low-sample denoise), black Freestyle outlines,
chunky toy-like characters with big googly eyes, first-person fisheye camera with your own arms.

Shot scripts do:
    import sys; sys.path.insert(0, SCRIPTS_DIR); from toon3d import *
    reset(sky="#1b2340")
    room(6, 8, 3, wall="#e8c48a", floor="#7a4a2a")
    p = person((0, 3, 0), shirt="#f07a1e", hair="#2a1a10")
    pov_arms(sleeve="#2f6b3a", holding="phone", phone_text="20:11")
    lamp((1.5, 2, 0), on=True)
    cam_pov(eye=(0, 0, 1.6), look=(0, 3, 1.3), fisheye=True)
    render()            # writes to --out (argv), size from --w/--h
Units are meters. +Y is "forward" from the default POV, +Z is up.
"""
import bpy, math, sys, os
from mathutils import Vector, Euler

# ------------------------------------------------------------ args
def _arg(name, default=None):
    a = sys.argv
    if name in a:
        return a[a.index(name) + 1]
    return default

OUT = _arg("--out", "/tmp/shot.png")
W = int(_arg("--w", 1080)); H = int(_arg("--h", 1920))
SAMPLES = int(_arg("--samples", 24))
T = float(_arg("--t", 0.0))   # animation time 0..1 when the shot has "anim" in episode.json
def lerp(a, b, t=None):
    t = T if t is None else t
    if isinstance(a, (tuple, list)): return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t

_mats = {}
def hexc(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4  # sRGB -> linear
    return (f(r), f(g), f(b), a)

# ------------------------------------------------------------ scene setup
def reset(sky="#202838", ambient=0.35, outline=True, line_px=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
    sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"   # keep flat colors flat
    sc.view_settings.look = "None"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = hexc(sky); bg.inputs[1].default_value = ambient
    if outline:
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = line_px or max(1.5, W / 420)
        vl = sc.view_layers[0]; fs = vl.freestyle_settings
        ls = fs.linesets[0] if fs.linesets else fs.linesets.new("L")
        ls.select_by_visibility = True; ls.select_by_edge_types = True
        ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
        ls.select_contour = True; ls.select_external_contour = True
        fs.crease_angle = math.radians(120)
        nl = bpy.data.collections.new("noline"); sc.collection.children.link(nl)
        ls.select_by_collection = True; ls.collection = nl; ls.collection_negation = "EXCLUSIVE"
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new("LS")
        ls.linestyle.color = (0.02, 0.02, 0.025); ls.linestyle.thickness = sc.render.line_thickness
    return sc

def mat(color, kind="toon", emit=0.0, rough=0.6, alpha=1.0):
    key = (color, kind, emit, alpha)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(f"m{len(_mats)}"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if kind == "emit":
        s = nt.nodes.new("ShaderNodeEmission"); s.inputs[0].default_value = hexc(color); s.inputs[1].default_value = emit or 3.0
        nt.links.new(s.outputs[0], out.inputs[0])
    elif kind == "beam":   # soft additive light cone
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = hexc(color); em.inputs[1].default_value = emit or 1.0
        mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    elif kind == "glass":
        s = nt.nodes.new("ShaderNodeBsdfTransparent"); s.inputs[0].default_value = hexc(color)
        nt.links.new(s.outputs[0], out.inputs[0])
    else:
        t = nt.nodes.new("ShaderNodeBsdfToon"); t.component = "DIFFUSE"
        t.inputs["Color"].default_value = hexc(color); t.inputs["Size"].default_value = 0.72; t.inputs["Smooth"].default_value = 0.04
        # flat fill so shadows never go black: mix toon with a little emission of the same color
        e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = hexc(color); e.inputs[1].default_value = 0.38 + emit
        add = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(t.outputs[0], add.inputs[0]); nt.links.new(e.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], out.inputs[0])
    _mats[key] = m
    return m

def _finish(o, color, kind="toon", emit=0.0, bevel=0.0, smooth=False, parent=None):
    o.data.materials.append(mat(color, kind, emit))
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 1
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent is not None: o.parent = parent
    return o

def _act():
    return bpy.context.active_object

# ------------------------------------------------------------ primitives
def box(size, loc, color="#cccccc", rot=(0, 0, 0), bevel=0.02, kind="toon", emit=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=[math.radians(r) for r in rot])
    o = _act(); o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, color, kind, emit, bevel, parent=parent)

def cyl(r, depth, loc, color="#cccccc", rot=(0, 0, 0), verts=12, kind="toon", emit=0.0, parent=None, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=[math.radians(x) for x in rot])
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=[math.radians(x) for x in rot])
    return _finish(_act(), color, kind, emit, parent=parent, smooth=True)

def ball(r, loc, color="#cccccc", scale=(1, 1, 1), seg=16, kind="toon", emit=0.0, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(6, seg // 2), radius=r, location=loc)
    o = _act(); o.scale = scale; bpy.ops.object.transform_apply(scale=True)
    return _finish(o, color, kind, emit, smooth=True, parent=parent)

def cone(r, depth, loc, color="#2f7a46", rot=(0, 0, 0), verts=8, parent=None):
    return cyl(r, depth, loc, color, rot, verts, parent=parent, r2=0.0)

def plane(size, loc, color="#888888", rot=(0, 0, 0), kind="toon", emit=0.0, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=[math.radians(r) for r in rot])
    o = _act(); o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    return _finish(o, color, kind, emit, parent=parent)

def text(s, loc, size=0.3, color="#111111", rot=(90, 0, 0), kind="toon", emit=0.0, align="CENTER", extrude=0.005, parent=None, font="Anton"):
    bpy.ops.object.text_add(location=loc, rotation=[math.radians(r) for r in rot])
    o = _act(); o.data.body = s; o.data.size = size; o.data.align_x = align; o.data.align_y = "CENTER"; o.data.extrude = extrude
    fp = _find_font(font)
    if fp:
        try: o.data.font = bpy.data.fonts.load(fp, check_existing=True)
        except Exception: pass
    o.data.materials.append(mat(color, kind, emit))
    if parent is not None: o.parent = parent
    return o

def _find_font(name):
    for root in [os.path.expanduser("~/.zz-reels/fonts"), "/usr/share/fonts"]:
        for dp, _, fs in os.walk(root):
            for f in fs:
                if f.lower().startswith(name.lower()) and f.endswith((".ttf", ".otf")):
                    return os.path.join(dp, f)
    return None

def limb(p0, p1, r, color, parent=None, verts=10, r2=None):
    """Cylinder from point p0 to p1 (local to parent)."""
    a, b = Vector(p0), Vector(p1); d = b - a
    o = cyl(r, d.length, tuple((a + b) / 2), color, verts=verts, parent=parent, r2=r2)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o

def ring(r, thick, loc, color="#111111", rot=(90, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=thick, major_segments=20, minor_segments=6,
                                     location=loc, rotation=[math.radians(x) for x in rot])
    return _finish(_act(), color, parent=parent, smooth=True)

def empty(loc=(0, 0, 0), rot_z=0, parent=None):
    o = bpy.data.objects.new("g", None); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (0, 0, math.radians(rot_z))
    if parent is not None: o.parent = parent
    return o

# ------------------------------------------------------------ lights + camera
def point_light(loc, color="#ffd9a0", power=300, radius=0.15):
    l = bpy.data.lights.new("p", "POINT"); l.energy = power; l.color = hexc(color)[:3]; l.shadow_soft_size = radius
    o = bpy.data.objects.new("p", l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o

def sun(rot=(50, 10, 30), color="#fff4e0", power=2.5):
    l = bpy.data.lights.new("s", "SUN"); l.energy = power; l.color = hexc(color)[:3]; l.angle = math.radians(3)
    o = bpy.data.objects.new("s", l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(r) for r in rot]; return o

def spot(loc, look, color="#ffe6a8", power=800, angle=50):
    l = bpy.data.lights.new("sp", "SPOT"); l.energy = power; l.color = hexc(color)[:3]; l.spot_size = math.radians(angle); l.spot_blend = 0.3
    o = bpy.data.objects.new("sp", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    _look(o, look); return o

def _look(o, target):
    d = Vector(target) - Vector(o.location)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

CAM = None
FISHEYE = 0.0
def cam(eye, look, lens=18, fisheye=False, fov=150, roll=0):
    """Place the camera. fisheye=True = wide 11mm lens + barrel distortion in post (the reference POV look).
    (Cycles' own fisheye can't draw Freestyle outlines, so we bend the image after rendering.)"""
    global CAM, FISHEYE
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "VERTICAL"; c.sensor_height = 36
    if fisheye:
        c.lens = 11.0; FISHEYE = 0.32
    else:
        c.lens = lens; FISHEYE = 0.0
    c.clip_start = 0.02; c.clip_end = 200
    o = bpy.data.objects.new("cam", c); bpy.context.scene.collection.objects.link(o)
    o.location = eye; _look(o, look)
    if roll: o.rotation_euler.rotate_axis("Z", math.radians(roll))
    bpy.context.scene.camera = o; CAM = o
    return o

def cam_pov(eye=(0, 0, 1.6), look=(0, 3, 1.4), fisheye=True, fov=145, roll=0):
    return cam(eye, look, fisheye=fisheye, fov=fov, roll=roll)

# ------------------------------------------------------------ environments
def _wall_x(x, y0, d, h, oz, color, hole=None):
    """Wall on the plane x=const spanning y0..y0+d. hole=(y_center, z_center, width, height) leaves an opening."""
    if not hole:
        box((0.05, d, h), (x, y0 + d / 2, oz + h / 2), color, bevel=0); return
    hy, hz, hw, hh = hole; ya, yb = hy - hw / 2, hy + hw / 2; za, zb = hz - hh / 2, hz + hh / 2
    if ya > y0: box((0.05, ya - y0, h), (x, (y0 + ya) / 2, oz + h / 2), color, bevel=0)
    if yb < y0 + d: box((0.05, y0 + d - yb, h), (x, (yb + y0 + d) / 2, oz + h / 2), color, bevel=0)
    box((0.05, hw, za), (x, hy, oz + za / 2), color, bevel=0)
    box((0.05, hw, h - zb), (x, hy, oz + (zb + h) / 2), color, bevel=0)

def room(w, d, h, wall="#e9c891", floor="#8a5a34", ceiling="#f3e3c4", origin=(0, 0, 0), back_wall=True,
         front_wall=False, wall2=None, trim="#3a5a3a", ceiling_light=True, light_color="#ffe2a6", light_power=55,
         left_hole=None, right_hole=None):
    """Box room from x=-w/2..w/2, y=-1..d-1 (camera usually near y=0), z=0..h.
    right_hole / left_hole = (y_center, z_center, width, height): a real opening for a window(see_through=True)."""
    ox, oy, oz = origin; y0 = oy - 1.0; yc = y0 + d / 2
    plane((w, d), (ox, yc, oz), floor)
    plane((w, d), (ox, yc, oz + h), ceiling, rot=(180, 0, 0))
    _wall_x(ox - w / 2, y0, d, h, oz, wall, left_hole)
    _wall_x(ox + w / 2, y0, d, h, oz, wall2 or wall, right_hole)
    if back_wall: box((w, 0.05, h), (ox, y0 + d, oz + h / 2), wall, bevel=0)
    if front_wall: box((w, 0.05, h), (ox, y0, oz + h / 2), wall, bevel=0)
    if trim:  # wainscot strip, gives the cozy "lived-in" look
        box((0.06, d, 0.9), (ox - w / 2 + 0.03, yc, oz + 0.45), trim, bevel=0)
        box((0.06, d, 0.9), (ox + w / 2 - 0.03, yc, oz + 0.45), trim, bevel=0)
    if ceiling_light:
        ball(0.28, (ox, yc, oz + h - 0.35), light_color, scale=(1, 1, 0.6), kind="emit", emit=2.5)
        cyl(0.01, 0.25, (ox, yc, oz + h - 0.12), "#222222")
        point_light((ox, yc, oz + h - 0.6), light_color, light_power)

def door(loc, rot_z=0, color="#a83a2a", frame="#efe2c8", open_deg=0, w=0.9, h=2.05, parent=None):
    g = empty(loc, rot_z, parent)
    box((0.1, 0.12, h + 0.1), (-w / 2 - 0.05, 0, h / 2), frame, parent=g); box((0.1, 0.12, h + 0.1), (w / 2 + 0.05, 0, h / 2), frame, parent=g)
    box((w + 0.2, 0.12, 0.1), (0, 0, h + 0.05), frame, parent=g)
    hinge = empty((-w / 2, 0, 0), open_deg, g)
    box((w, 0.05, h), (w / 2, 0, h / 2), color, parent=hinge); ball(0.04, (w - 0.1, -0.06, 1.0), "#e0b13a", parent=hinge)
    return g

def window(loc, rot_z=0, w=1.2, h=1.1, frame="#f2ead6", sky="#1c2a55", parent=None, glow=0.0, see_through=False):
    """see_through=True: open frame only (pair with room(right_hole=...)) so the outside is visible."""
    g = empty(loc, rot_z, parent)
    if not see_through:
        plane((w, h), (0, 0.01, 0), sky, rot=(90, 0, 0), kind="emit" if glow else "toon", emit=glow, parent=g)
    for x in (-w / 2, 0, w / 2): box((0.06, 0.08, h), (x, 0, 0), frame, parent=g)
    for z in (-h / 2, h / 2): box((w + 0.06, 0.08, 0.06), (0, 0, z), frame, parent=g)
    return g

def table(loc, w=1.4, d=0.8, h=0.75, color="#9a5b2e", rot_z=0, parent=None):
    g = empty(loc, rot_z, parent)
    box((w, d, 0.06), (0, 0, h), color, parent=g)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.06, 0.06, h), (sx * (w / 2 - 0.08), sy * (d / 2 - 0.08), h / 2), color, parent=g)
    return g

def chair(loc, rot_z=0, color="#6b3e22", parent=None):
    g = empty(loc, rot_z, parent)
    box((0.45, 0.45, 0.05), (0, 0, 0.45), color, parent=g); box((0.45, 0.05, 0.5), (0, 0.2, 0.72), color, parent=g)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.04, 0.04, 0.45), (sx * 0.19, sy * 0.19, 0.225), color, parent=g)
    return g

def lamp(loc, on=True, shade="#f6efd8", base="#2f8a6a", parent=None):
    g = empty(loc, 0, parent)
    cyl(0.12, 0.05, (0, 0, 0.025), base, parent=g); cyl(0.015, 0.4, (0, 0, 0.22), "#c8a24a", parent=g)
    cyl(0.2, 0.25, (0, 0, 0.5), shade, kind="emit" if on else "toon", emit=1.2 if on else 0, parent=g, r2=0.12, verts=16)
    if on:
        l = point_light((0, 0, 0.45), "#ffd38a", 60); l.parent = g
    return g

def bed(loc, rot_z=0, sheet="#3b5ba8", frame="#6b4426", parent=None):
    g = empty(loc, rot_z, parent)
    box((1.0, 2.0, 0.35), (0, 0, 0.2), frame, parent=g); box((0.95, 1.9, 0.18), (0, 0, 0.45), sheet, parent=g)
    box((0.7, 0.35, 0.12), (0, -0.75, 0.6), "#f2f2f2", parent=g)
    return g

def tree(loc, h=3.0, color="#2e6b45", trunk="#5a3a22", snow=False, parent=None):
    g = empty(loc, 0, parent)
    cyl(0.12, h * 0.3, (0, 0, h * 0.15), trunk, verts=6, parent=g)
    for i in range(3):
        cone(h * (0.32 - i * 0.07), h * 0.38, (0, 0, h * (0.35 + i * 0.22)), "#eef3f7" if snow and i == 2 else color, verts=7, parent=g)
    return g

def bush(loc, r=0.6, color="#24543a", parent=None):
    return ball(r, (loc[0], loc[1], loc[2] + r * 0.7), color, scale=(1, 1, 0.8), seg=10, parent=parent)

def fence(start, end, color="#f4f1ea", h=1.0, gap=0.22):
    s, e = Vector(start), Vector(end); n = max(2, int((e - s).length / gap))
    ang = math.degrees(math.atan2((e - s).y, (e - s).x))
    for i in range(n + 1):
        p = s.lerp(e, i / n); box((0.08, 0.04, h), (p.x, p.y, h / 2), color, rot=(0, 0, ang), bevel=0.01)
    mid = s.lerp(e, 0.5)
    for z in (0.3, 0.75):
        box(((e - s).length, 0.03, 0.07), (mid.x, mid.y, z * h), color, rot=(0, 0, ang), bevel=0)

def streetlight(loc, color="#ffcf7a", power=1500, h=4.5):
    g = empty(loc)
    cyl(0.07, h, (0, 0, h / 2), "#3a3f44", verts=8, parent=g)
    box((0.6, 0.12, 0.08), (0.3, 0, h), "#3a3f44", parent=g)
    ball(0.16, (0.55, 0, h - 0.12), color, scale=(1, 1, 0.6), kind="emit", emit=4, parent=g)
    s = spot((loc[0] + 0.55, loc[1], loc[2] + h - 0.2), (loc[0] + 0.55, loc[1], 0), color, power, 70)
    beam((loc[0] + 0.55, loc[1], loc[2] + h - 0.15), 2.2, h - 0.15, color)
    return g

def house(loc, rot_z=0, wall="#8a5e4a", roof="#3a3d4a", lit=True, w=6, d=5, h=3, parent=None):
    g = empty(loc, rot_z, parent)
    box((w, d, h), (0, 0, h / 2), wall, parent=g)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=w * 0.78, depth=1.8, location=(0, 0, h + 0.9), rotation=(0, 0, math.radians(45)))
    r = _act(); r.scale = (1, d / w, 1); _finish(r, roof, parent=g)
    for x in (-w / 4, w / 4):
        plane((0.9, 0.8), (x, -d / 2 - 0.01, h * 0.55), "#ffd76a" if lit else "#1b2033", rot=(90, 0, 0), kind="emit" if lit else "toon", emit=2.5 if lit else 0, parent=g)
    box((0.9, 0.05, 2.0), (0, -d / 2 - 0.02, 1.0), "#4a2a1e", parent=g)
    return g

def beam(top, radius_bottom, height, color="#ffd27a", strength=0.09):
    """Visible light cone (street lamps, flashlights, ceiling spots) like the reference videos."""
    m = mat(color, "beam", 0.5, alpha=strength)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=radius_bottom, radius2=0.05, depth=height,
                                    location=(top[0], top[1], top[2] - height / 2))
    o = _act(); o.data.materials.append(m)
    nl = bpy.data.collections.get("noline")
    if nl:
        for c in list(o.users_collection): c.objects.unlink(o)
        nl.objects.link(o)
    o.visible_shadow = False
    try: o.lineart_mask = False
    except Exception: pass
    return o

def ground(color="#2c5a34", size=200, z=0):
    return plane((size, size), (0, 0, z), color)

def night_sky(stars=120, color="#e8eefc", seed=3):
    import random; r = random.Random(seed)
    for _ in range(stars):
        a = r.uniform(0, math.pi * 2); el = r.uniform(0.15, 1.2); d = 80
        loc = (d * math.cos(a) * math.cos(el), d * math.sin(a) * math.cos(el), d * math.sin(el))
        ball(r.uniform(0.08, 0.2), loc, color, seg=4, kind="emit", emit=3)

# ------------------------------------------------------------ characters
def person(loc, rot_z=0, shirt="#e8742a", pants="#2c3a5a", skin="#c98a5e", hair="#2a1a12", hair_style="short",
           eyes="googly", glasses=False, expression="neutral", pose="stand", height=1.0, shoes="#f2f2f2",
           hat=None, number=None, parent=None):
    """Chunky low-poly person. pose: stand | sit | arms_up | point | wave | hands_on_head | hold_phone.
    expression: neutral | shock | smile | angry | scared. hair_style: short | curly | buns | long | bald | ponytail."""
    g = empty(loc, rot_z, parent); s = height
    hip = 0.85 * s if pose != "sit" else 0.5 * s
    # legs
    for sx in (-1, 1):
        if pose == "sit":
            cyl(0.1 * s, 0.45 * s, (sx * 0.12 * s, -0.22 * s, hip - 0.02), pants, rot=(90, 0, 0), parent=g)
            cyl(0.09 * s, 0.45 * s, (sx * 0.12 * s, -0.45 * s, 0.25 * s), pants, parent=g)
            box((0.14 * s, 0.24 * s, 0.08 * s), (sx * 0.12 * s, -0.5 * s, 0.04 * s), shoes, parent=g)
        else:
            cyl(0.1 * s, hip, (sx * 0.12 * s, 0, hip / 2), pants, parent=g)
            box((0.15 * s, 0.26 * s, 0.09 * s), (sx * 0.12 * s, -0.05 * s, 0.045 * s), shoes, parent=g)
    # torso (chunky, slightly tapered)
    tz = hip + 0.33 * s
    t = cyl(0.27 * s, 0.7 * s, (0, 0, tz), shirt, verts=10, r2=0.24 * s, parent=g)
    if number:
        text(str(number), (0, -0.265 * s, tz + 0.08 * s), 0.22 * s, "#ffffff", parent=g)
    # arms
    sh = tz + 0.27 * s
    def arm(side, ang_fwd, ang_side, bend=0):
        a = empty((side * 0.32 * s, 0, sh), 0, g)
        a.rotation_euler = (math.radians(ang_fwd), math.radians(side * ang_side), 0)
        cyl(0.085 * s, 0.62 * s, (0, 0, -0.3 * s), shirt, parent=a)
        ball(0.09 * s, (0, 0, -0.64 * s), skin, parent=a)
        return a
    poses = {"stand": ((0, 8), (0, 8)), "arms_up": ((0, 160), (0, 160)), "point": ((0, 8), (-80, 5)),
             "wave": ((0, 8), (0, 150)), "hands_on_head": ((-30, 130), (-30, 130)), "hold_phone": ((-55, 10), (-55, 10)),
             "sit": ((-40, 8), (-40, 8))}
    (lf, ls), (rf, rs) = poses.get(pose, poses["stand"])
    arm(-1, lf, ls); arm(1, rf, rs)
    if pose == "hold_phone":
        box((0.09 * s, 0.03 * s, 0.17 * s), (0, -0.42 * s, sh - 0.2 * s), "#151515", parent=g)
    # head
    hz = sh + 0.33 * s
    head = ball(0.27 * s, (0, 0, hz), skin, scale=(1, 0.95, 1.05), parent=g)
    _face(g, (0, -0.25 * s, hz), s, eyes, expression, glasses)
    _hair(g, (0, 0, hz), s, hair, hair_style)
    if hat == "party":
        cone(0.12 * s, 0.32 * s, (0.05 * s, 0, hz + 0.36 * s), "#3aa0e8", rot=(0, 12, 0), parent=g)
    elif hat == "cap":
        ball(0.28 * s, (0, 0, hz + 0.08 * s), "#c0392b", scale=(1, 1, 0.5), parent=g)
        box((0.3 * s, 0.22 * s, 0.03 * s), (0, -0.3 * s, hz + 0.08 * s), "#c0392b", parent=g)
    return g

def _face(g, c, s, eyes, expr, glasses):
    x, y, z = c
    if expr == "asleep":
        for sx in (-1, 1):
            box((0.1 * s, 0.02 * s, 0.018 * s), (x + sx * 0.1 * s, y - 0.01 * s, z + 0.04 * s), "#1a1a1a", parent=g)
        ball(0.025 * s, (x, y, z - 0.1 * s), "#3a1a1a", scale=(1, 0.5, 0.7), parent=g)
        if glasses:
            for sx in (-1, 1):
                ring(0.1 * s, 0.014 * s, (x + sx * 0.1 * s, y - 0.06 * s, z + 0.05 * s), "#111111", parent=g)
        return
    er = {"googly": 0.085, "small": 0.05, "dot": 0.03}.get(eyes, 0.085) * s
    if expr in ("shock", "scared"): er *= 1.25
    for sx in (-1, 1):
        ball(er, (x + sx * 0.1 * s, y - 0.01 * s, z + 0.05 * s), "#ffffff", scale=(1, 0.5, 1.1), parent=g)
        pr = er * (0.38 if expr in ("shock", "scared") else 0.5)
        ball(pr, (x + sx * 0.1 * s, y - 0.045 * s, z + 0.04 * s), "#111111", scale=(1, 0.5, 1), parent=g)
        if expr == "angry":
            box((0.12 * s, 0.02 * s, 0.025 * s), (x + sx * 0.1 * s, y - 0.04 * s, z + 0.16 * s), "#1a1a1a", rot=(0, sx * -20, 0), parent=g)
        elif expr in ("scared", "shock"):
            box((0.1 * s, 0.02 * s, 0.02 * s), (x + sx * 0.1 * s, y - 0.03 * s, z + 0.18 * s), "#1a1a1a", rot=(0, sx * 15, 0), parent=g)
        if glasses:
            ring(er * 1.3, 0.014 * s, (x + sx * 0.1 * s, y - 0.06 * s, z + 0.05 * s), "#111111", parent=g)
    if expr in ("shock", "scared"):
        ball(0.035 * s, (x, y - 0.01 * s, z - 0.11 * s), "#3a0f0f", scale=(1, 0.5, 1.4), parent=g)
    elif expr == "smile":
        box((0.12 * s, 0.02 * s, 0.025 * s), (x, y, z - 0.1 * s), "#3a0f0f", parent=g)
    else:
        box((0.07 * s, 0.02 * s, 0.018 * s), (x, y, z - 0.1 * s), "#3a1a1a", parent=g)

def _hair(g, c, s, color, style):
    x, y, z = c
    if style == "bald": return
    if style == "curly":
        import random; r = random.Random(1)
        ball(0.27 * s, (x, y + 0.05 * s, z + 0.08 * s), color, scale=(1.0, 0.95, 0.8), parent=g)
        for _ in range(18):
            a = r.uniform(-0.15, math.pi + 0.15); e = r.uniform(0.35, 1.4)   # back half + top only: never over the face
            ball(0.085 * s, (x + 0.25 * s * math.cos(a) * math.cos(e), y + 0.25 * s * math.sin(a) * math.cos(e) + 0.04 * s, z + 0.08 * s + 0.22 * s * math.sin(e)), color, seg=8, parent=g)
        return
    ball(0.285 * s, (x, y + 0.03 * s, z + 0.06 * s), color, scale=(1.02, 1.0, 0.85), parent=g)
    if style == "buns":
        for sx in (-1, 1): ball(0.11 * s, (x + sx * 0.25 * s, y + 0.04 * s, z + 0.12 * s), color, parent=g)
    elif style == "long":
        box((0.5 * s, 0.2 * s, 0.5 * s), (x, y + 0.14 * s, z - 0.2 * s), color, parent=g)
    elif style == "ponytail":
        ball(0.12 * s, (x, y + 0.3 * s, z + 0.02 * s), color, scale=(0.8, 1, 1.4), parent=g)

# ------------------------------------------------------------ first-person arms + held items
def pov_arms(sleeve="#2f6b3a", skin="#e3a77c", holding="phone", phone_text="20:11", phone_sub="", left=True, right=True,
             phone_color="#1d1f22", screen="#9fe39a"):
    """Your own arms rising from the bottom of the frame, parented to the camera (call after cam_pov).
    holding: phone | flashlight | none | both_up (hands raised) | reach (right hand forward) | key."""
    assert CAM is not None, "call cam_pov() first"
    g = empty((0, 0, 0)); g.parent = CAM
    # camera space: x right, y up, -z forward
    def arm(side, hand, shoulder=None, fist=False):
        sh = shoulder or (side * 0.24, -0.62, 0.02)
        hx, hy, hz = hand
        elbow = ((sh[0] + hx) / 2 + side * 0.03, (sh[1] + hy) / 2 - 0.04, (sh[2] + hz) / 2)
        limb(sh, elbow, 0.07, sleeve, g); limb(elbow, (hx, hy - 0.03, hz + 0.05), 0.062, sleeve, g)
        ball(0.066, elbow, sleeve, parent=g)
        cyl(0.064, 0.03, (hx, hy - 0.03, hz + 0.06), skin, parent=g)
        ball(0.05, (hx, hy, hz), skin, scale=(0.95, 1.15, 0.75), parent=g)
        if not fist and holding not in ("phone",):
            for i in range(4):
                limb((hx + side * (-0.035 + i * 0.022), hy + 0.03, hz - 0.02), (hx + side * (-0.035 + i * 0.022), hy + 0.08, hz - 0.03), 0.012, skin, g, verts=6)
        ball(0.018, (hx - side * 0.035, hy + 0.02, hz - 0.014), skin, scale=(1, 1.5, 1), parent=g)  # thumb
    if holding == "phone":
        if left: arm(-1, (-0.064, -0.315, -0.51))
        if right: arm(1, (0.064, -0.315, -0.51))
        p = empty((0, -0.235, -0.52), 0, g); p.rotation_euler = (math.radians(-14), 0, 0)
        box((0.125, 0.22, 0.02), (0, 0, 0), phone_color, parent=p, bevel=0.007)
        plane((0.105, 0.165), (0, 0.014, 0.0105), screen, kind="emit", emit=1.6, parent=p)
        if phone_text:
            text(phone_text, (0, 0.04, 0.012), 0.062, "#08240c", rot=(0, 0, 0), parent=p)
        if phone_sub:
            text(phone_sub, (0, -0.012, 0.011), 0.012, "#0d3a12", rot=(0, 0, 0), parent=p, font="Montserrat")
    elif holding == "flashlight":
        arm(1, (0.12, -0.28, -0.55), fist=True)
        limb((0.12, -0.26, -0.55), (0.12, -0.22, -0.78), 0.028, "#2a2a2a", g)
        l = bpy.data.lights.new("fl", "SPOT"); l.energy = 500; l.spot_size = math.radians(38); l.color = (1, 0.93, 0.8); l.spot_blend = 0.4
        lo = bpy.data.objects.new("fl", l); bpy.context.scene.collection.objects.link(lo); lo.parent = CAM; lo.location = (0.12, -0.2, -0.8)
        if left: arm(-1, (-0.2, -0.42, -0.45), fist=True)
    elif holding == "key":
        arm(1, (0.08, -0.25, -0.5), fist=True)
        limb((0.08, -0.2, -0.52), (0.08, -0.12, -0.56), 0.012, "#e0b13a", g, verts=6)
        ball(0.025, (0.08, -0.1, -0.57), "#e0b13a", parent=g)
    elif holding == "both_up":
        arm(-1, (-0.22, 0.05, -0.55)); arm(1, (0.22, 0.05, -0.55))
    elif holding == "reach":
        arm(1, (0.1, -0.12, -0.75))
        if left: arm(-1, (-0.22, -0.45, -0.45))
    else:
        if left: arm(-1, (-0.21, -0.47, -0.45), fist=True)
        if right: arm(1, (0.21, -0.47, -0.45), fist=True)
    return g

def clock_sign(text_s, loc, rot_z=0, color="#ff3b2f", bg="#1a0f0f"):
    g = empty(loc, rot_z)
    box((0.8, 0.06, 0.32), (0, 0, 0), bg, parent=g)
    text(text_s, (0, -0.035, 0), 0.24, color, kind="emit", emit=2.5, parent=g)
    return g

# ------------------------------------------------------------ render
def _barrel(path, k):
    import numpy as np
    from PIL import Image
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    h, w = im.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w / 2) / (h / 2); ny = (yy - h / 2) / (h / 2)
    r2 = nx * nx + ny * ny
    rmax2 = (w / h) ** 2 + 1.0
    f = (1 + k * r2) / (1 + k * rmax2)   # corners stay corners, center bulges (barrel)
    sx = nx * f * (h / 2) + w / 2; sy = ny * f * (h / 2) + h / 2
    x0 = np.clip(sx.astype(int), 0, w - 2); y0 = np.clip(sy.astype(int), 0, h - 2)
    fx = (sx - x0)[..., None]; fy = (sy - y0)[..., None]
    out = (im[y0, x0] * (1 - fx) * (1 - fy) + im[y0, x0 + 1] * fx * (1 - fy) + im[y0 + 1, x0] * (1 - fx) * fy + im[y0 + 1, x0 + 1] * fx * fy)
    Image.fromarray(np.clip(out, 0, 255).astype("uint8")).save(path)

def render(out=None, samples=None):
    sc = bpy.context.scene
    if samples: sc.cycles.samples = samples
    path = out or OUT
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    if FISHEYE:
        _barrel(path, FISHEYE)
    print("RENDERED", path)
