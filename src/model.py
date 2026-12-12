"""Generate the studio scene and a lower density mesh from one set of profiles.
Run from the build directory via build.py. Coordinates are in units of 40 mm.
"""

from pathlib import Path
import bpy as b, os

LITE = os.environ.get("FUJI_MESH") == "lite"

from math import sin, cos, pi, exp, tau
from mathutils import Vector
from mathutils.noise import noise

b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = int(os.getenv("AA", 6))
s.cycles.use_denoising = False
s.cycles.max_bounces = 5
s.cycles.diffuse_bounces = 2
s.cycles.sample_clamp_indirect = 3
s.render.resolution_x = int(os.getenv("W", 650))
s.render.resolution_y = round(s.render.resolution_x * 0.9)
s.render.resolution_percentage = 100
s.cycles.adaptive_threshold = 0.026
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = b.data.worlds.new("Daylight")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.32,
    0.38,
    0.47,
    1,
)
s.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.31
assets = []


def mesh(name, verts, faces, uv, mat, sub=0):
    me = b.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = b.data.objects.new(name, me)
    s.collection.objects.link(ob)
    assets.append(ob)
    if uv:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [c for xy in uv for c in xy])
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if sub:
        mod = ob.modifiers.new("Smooth", "SUBSURF")
        mod.levels = mod.render_levels = sub
    return ob


def build(name, fn, n, m, mat, sub=0, wrap=True):
    vs = []
    fs = []
    uv = []
    k = n if wrap else n + 1
    for j in range(m + 1):
        for i in range(k):
            vs.append(fn(i / n, j / m))
    for j in range(m):
        for i in range(n):
            a = j * k + i
            d = j * k + (i + 1) % k
            fs.append((a, d, d + k, a + k))
            uv.extend(
                [
                    (i / n, j / m),
                    ((i + 1) / n, j / m),
                    ((i + 1) / n, (j + 1) / m),
                    (i / n, (j + 1) / m),
                ]
            )
    if wrap:
        fs.extend([list(range(k))[::-1], list(range(m * k, (m + 1) * k))])
        uv.extend([(0, 0)] * k + [(0, 1)] * k)
    return mesh(name, vs, fs, uv, mat, sub)


def shader(name, r=0.47, color=(0.15, 0.04, 0.02, 1)):
    global nt, bs
    mat = b.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bs = nt.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = r
    bs.inputs[0].default_value = color
    return mat


def node(typ, x, y):
    nd = nt.nodes.new("ShaderNode" + typ)
    nd.location = (x, y)
    return nd


def wire(a, out, b, i):
    nt.links.new(a.outputs[out], b.inputs[i])


def tex(name, x, y, linear=False):
    nd = node("TexImage", x, y)
    nd.image = b.data.images.load(os.path.abspath(name + ".png"))
    if linear:
        nd.image.colorspace_settings.name = "Non-Color"
    return nd


def bump(nd, dist, strength):
    bu = node("Bump", -450, -425)
    bu.inputs["Strength"].default_value = strength
    bu.inputs["Distance"].default_value = dist
    wire(nd, 0, bu, "Height")
    wire(bu, 0, bs, "Normal")


def textured(name, c1, c2, scale, r, dist, stretch=(1, 1, 1)):
    mat = shader(name, r)
    tc = node("TexCoord", -1320, 50)
    mul = node("VectorMath", -1080, 50)
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = stretch
    wire(tc, "Object", mul, 0)
    no = node("TexNoise", -835, 40)
    no.inputs["Scale"].default_value = scale
    no.inputs["Detail"].default_value = 4
    no.inputs["Roughness"].default_value = 0.64
    wire(mul, 0, no, 0)
    ramp = node("ValToRGB", -525, 115)
    a, c = ramp.color_ramp.elements
    a.position = 0.27
    c.position = 0.74
    a.color = (*c1, 1)
    c.color = (*c2, 1)
    wire(no, 0, ramp, 0)
    wire(ramp, 0, bs, 0)
    bump(no, dist, 0.56)
    return mat


skin = shader("Fuji  |  cuticle")
wire(tex("Orchard", -900, 470), 0, bs, 0)
wire(tex("Bloom", -900, 140, True), 0, bs, "Roughness")
bump(tex("Pores", -900, -240, True), 0.0031, 0.58)
bs.inputs["IOR"].default_value = 1.402
bs.inputs["Subsurface Weight"].default_value = 0.079
bs.inputs["Subsurface Scale"].default_value = 0.026
prof = [list(map(float, line.split())) for line in open("profile")]


def body(u, v):
    a = (u - 0.5) * tau
    r, z = prof[round(v * 192)]
    r = max(r, 0.0002)
    lobes = (
        cos(5 * a + 0.6 * z + 0.6)
        + 0.42 * sin(3 * a - 0.7 * z)
        + 0.27 * sin(7 * a + 0.8)
    )
    f = exp(-(((z - 1.58) / 0.36) ** 2))
    g = exp(-(((z - 0.1) / 0.30) ** 2))
    # Five broad ridges fold into the crown. Make the two cheeks uneven.
    d = r * (
        1
        + (0.006 + 0.015 * f + 0.019 * g) * lobes
        + 0.016 * sin(2 * a + 0.7 * z)
        + 0.011 * cos(3 * a + z)
        + 0.008 * sin(a - 0.84) * sin(z * 4.7)
    )
    x = d * sin(a)
    y = -d * cos(a)
    p = Vector((x, y, z))
    ir = 0.013 * noise(p * 3.15) + 0.0031 * noise(p * 8.6) + 0.00068 * noise(p * 23)
    # A pair of shallow pressure marks, localized in object space.
    ir -= 0.006 * exp(-((x + 0.49) ** 2 + (y + 0.84) ** 2 + (z - 1.078) ** 2) / 0.005)
    ir -= 0.008 * exp(-((x - 0.81) ** 2 + (y - 0.52) ** 2 + (z - 0.89) ** 2) / 0.006)
    z += (
        min(1, r * 3.4) * ((f * 0.022 - g * 0.018) * lobes + 0.022 * sin(a - 1.8) * f)
        + 0.024 * x
        + ir * (z - 0.76)
    )
    return x * (1 + ir) - 0.044 * (z - 0.85), y * (1 + ir), z


apple = build("01  Fuji", body, 96 if LITE else 320, 64 if LITE else 192, skin, 0)
floor = min(p.co.z for p in apple.data.vertices) + 0.0012
wood = shader("Stem  |  bark", 0.58)
wire(tex("Bark", -900, 420), 0, bs, 0)
bump(tex("Grain", -900, -120, True), 0.0038, 0.62)


def axis(t):
    return Vector(
        (
            -0.027 - 0.194 * t**1.84 + 0.024 * sin(t * pi) + 0.005 * sin(10 * t),
            0.025 * t + 0.035 * sin(pi * t) + 0.006 * sin(17 * t),
            1.398 + 0.67 * t - 0.059 * t * t,
        )
    )


def branch(u, t):
    a = tau * u
    ridge = a + 0.37 * sin(t * 7) + 0.046 * sin(21 * t + 4 * a)
    r = (
        0.025
        + 0.024 * exp(-14 * t)
        + 0.008 * exp(-(((t - 0.737) / 0.046) ** 2))
        + 0.007 * exp(-(((1 - t) / 0.067) ** 2))
        + 0.0023 * sin(5 * ridge + t * 5)
        + 0.0012 * sin(12 * ridge + 4 * t)
        + 0.00064 * sin(23 * a + 7 * t)
    )
    split = (
        0.004 * sin(3 * a)
        + 0.002 * sin(11 * a)
        + 0.0014 * cos(19 * a)
        - 0.014 * exp(-(((a - 4.43) / 0.19) ** 2))
    )
    return axis(t) + Vector(
        (cos(a) * r, sin(a) * r, (0.53 * t * cos(a) + 0.35 * sin(a)) * r + split * t**7)
    )


twig = build("02  Stem", branch, 24 if LITE else 96, 32 if LITE else 109, wood, 0)
cut = textured(
    "Stem  |  cut", (0.082, 0.04, 0.009), (0.55, 0.32, 0.118), 151, 0.64, 0.002
)
twig.data.materials.append(cut)
twig.data.polygons[-1].material_index = 1
twig.data.polygons[-1].use_smooth = False
pet = textured(
    "Leaf  |  petiole", (0.06, 0.035, 0.005), (0.23, 0.22, 0.028), 70, 0.6, 0.002
)


def branchlet(u, t):
    a = tau * u
    r = 0.014 - 0.005 * t
    p = axis(0.735).lerp(Vector((0.049, -0.042, 1.932)), t)
    return p + Vector((0, r * cos(a), r * sin(a) - 0.018 * sin(t * pi)))


build("03  Petiole", branchlet, 15, 20, pet)
leaf = shader("Leaf  |  blade", 0.54)
L = tex("Blade", -841, 426)
wire(L, 0, bs, 0)
bump(tex("Ribs", -850, -120, True), 0.005, 0.52)
bs.inputs["IOR"].default_value = 1.35
tr = node("BsdfTranslucent", 0, -430)
wire(L, 0, tr, 0)
mix = node("MixShader", 325, 170)
mix.inputs[0].default_value = 0.22
wire(bs, 0, mix, 1)
wire(tr, 0, mix, 2)
out = nt.nodes.get("Material Output")
out.location = (595, 180)
wire(mix, 0, out, 0)


def blade(t, v):
    h = 2 * v - 1
    q = abs(h)
    n = (sin(pi * t) ** 0.78) * (1.33 - 0.67 * t)
    tooth = (33 * t + 1.3 * sin(t * 8) + 0.23 * cos(t * 28) + 0.34 * h) % 1
    cut = 1 - (0.042 + 0.022 * sin(98 * t + h)) * q**5 * (tooth**1.8)
    w = (
        (0.234 * n + 0.0008)
        * h
        * cut
        * (1 + 0.036 * sin(35 * t + 2 * h) + 0.029 * sin(16 * t - 1.8 * h) + 0.028 * h)
    )
    tilt = 0.58 + 0.28 * sin(6 * t - 0.60) - 0.42 * t + 0.125 * sin(10 * t)
    flute = (
        0.0031
        * sin(67 * t - 7 * q - 7 * q * q + 1.6 * h + 0.8 * sin(t * 13))
        * n
        * q**0.64
    )
    curl = (
        0.052 * q**1.16 * n
        + 0.012 * h * h * n * sin(24 * t + 1.8 * h)
        + 0.010 * h * sin(14 * t) * n
        + flute
        + 0.0056 * exp(-((h / 0.047) ** 2)) * (1 - t) ** 0.7
    )
    return (
        0.038 + 1.049 * t + 0.17 * w * sin(pi * t) - 0.034 * t**3,
        -0.042 - 0.103 * t + 0.082 * sin(4.91 * t) + w * cos(tilt) - curl * sin(tilt),
        1.927
        + 0.059 * sin(3.76 * t)
        + 0.029 * sin(6.81 * t)
        - 0.193 * t**2.2
        + w * sin(tilt)
        + curl * cos(tilt),
    )


bladeObj = build(
    "04  Leaf", blade, 120 if LITE else 370, 12 if LITE else 66, leaf, 0, False
)
sol = bladeObj.modifiers.new("Epidermis", "SOLIDIFY")
sol.thickness = 0.0028
sep = textured(
    "Calyx  |  dry sepals",
    (0.01, 0.003, 0.001),
    (0.088, 0.041, 0.011),
    136,
    0.72,
    0.005,
)
for k in range(5):

    def petal(t, v):
        h = 2 * v - 1
        r = 0.006 + t * (0.104 + 0.012 * sin(k * 3.2))
        a = k * tau / 5 + 0.15 * t + h * (0.53 - 0.47 * t * t)
        return (
            0.032 + r * cos(a),
            r * sin(a),
            0.143
            - 0.088 * t
            + 0.017 * t**4
            + 0.008 * sin(4 * t + k)
            + 0.018 * h * h
            + 0.003 * cos(15 * t + 5 * h),
        )

    o = build(
        "05  Calyx " + str(k),
        petal,
        9 if LITE else 26,
        4 if LITE else 12,
        sep,
        0,
        False,
    )
    o.modifiers.new("Thickness", "SOLIDIFY").thickness = 0.004
table = textured(
    "Limestone", (0.067, 0.061, 0.05), (0.151, 0.138, 0.117), 28, 0.78, 0.0028
)
b.ops.mesh.primitive_plane_add(size=180, location=(0, 0, floor))
ground = b.context.object
ground.name = "Still life  |  ground"
ground.data.materials.append(table)


def light(name, pos, aim, power, c, dim):
    d = b.data.lights.new(name, "AREA")
    d.energy = power
    d.color = c
    d.shape = "RECTANGLE"
    d.size, d.size_y = dim
    ob = b.data.objects.new(name, d)
    s.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return ob


light("Window", (-3.95, -2.6, 4.8), (0, 0, 0.8), 436, (1, 0.93, 0.85), (2.52, 3.48))
light("Sky", (2.35, 1.96, 4.1), (0, 0, 1), 269, (0.88, 0.93, 1), (1.45, 3.05))
light("Bounce", (3.65, -2.8, 1.8), (0, 0, 0.85), 52, (1, 0.93, 0.8), (3, 4))
cam = b.data.cameras.new("Portrait  |  77 mm")
co = b.data.objects.new("Camera", cam)
s.collection.objects.link(co)
s.camera = co
co.location = (0, -6.4, 3.21)
center = Vector((0.022, 0, 1.036))
co.rotation_euler = (center - Vector(co.location)).to_track_quat("-Z", "Y").to_euler()
cam.lens = 76.5
cam.dof.use_dof = True
cam.dof.focus_distance = (center - Vector(co.location)).length - 0.46
cam.dof.aperture_fstop = 1.33

# A single root controller for the eight-second turntable.
root = b.data.objects.new("Turntable  |  8 s", None)
s.collection.objects.link(root)
root.empty_display_type = "CIRCLE"
root.empty_display_size = 1.14
for ob in assets:
    ob.parent = root
s.frame_start = 1
s.frame_end = 240
s.render.fps = 30
for fr, rot in [(1, 0), (241, tau)]:
    root.rotation_euler.z = rot
    root.keyframe_insert(data_path="rotation_euler", index=2, frame=fr)
for fcu in root.animation_data.action.fcurves:
    for k in fcu.keyframe_points:
        k.interpolation = "LINEAR"
s.frame_set(1)
b.context.view_layer.update()

s.cycles.use_adaptive_sampling = True
s.unit_settings.system = "METRIC"
s.unit_settings.scale_length = 0.04
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.filepath = "//frames/fuji-"
b.ops.object.select_all(action="DESELECT")
b.context.view_layer.objects.active = apple
for area in b.context.screen.areas:
    if area.type == "VIEW_3D":
        view = area.spaces.active
        view.region_3d.view_perspective = "CAMERA"
        view.overlay.show_overlays = False
        view.shading.color_type = "TEXTURE"
s.render.use_file_extension = True
if os.getenv("FUJI_SAVE") and not LITE:
    b.ops.file.pack_all()
    for img in b.data.images:
        if img.packed_file:
            img.filepath = "//textures/" + img.name
    b.ops.wm.save_as_mainfile(filepath=os.path.abspath("Fuji-III.blend"), compress=True)
if os.getenv("FUJI_RENDER"):
    s.render.filepath = os.path.abspath(os.getenv("FUJI_RENDER"))
    b.ops.render.render(write_still=True)
if os.getenv("FUJI_EXPORT"):
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from export import export_glb

    export_glb(LITE)
