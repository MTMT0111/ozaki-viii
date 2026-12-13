"""Physical surface shading, directional sun and distance-based aerial perspective."""

import bpy
from mathutils import Vector

SUNDIR = Vector((0.294, 1.0, 0.423)).normalized()


def const(node, key, v):
    p = node.inputs[key]
    if isinstance(v, bpy.types.NodeSocket):
        node.id_data.links.new(v, p)
    else:
        p.default_value = v


class Nodes:
    def __init__(self, block):
        block.use_nodes = True
        self.tree = block.node_tree
        self.tree.nodes.clear()

    def node(self, kind, *args, **kw):
        nd = self.tree.nodes.new("ShaderNode" + kind)
        for k, a in enumerate(args):
            if a is not None:
                const(nd, k, a)
        for key, a in kw.items():
            const(nd, key, a)
        return nd

    def math(self, op, *args, clamp=False):
        n = self.node("Math")
        n.operation = op
        for k, a in enumerate(args):
            const(n, k, a)
        n.use_clamp = clamp
        return n.outputs[0]

    def vec(self, op, a, b):
        n = self.node("VectorMath")
        n.operation = op
        const(n, 0, a)
        const(n, 1, b)
        return n.outputs[1 if op == "DOT_PRODUCT" else 0]

    def split(self, p):
        return self.node("SeparateXYZ", p).outputs

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def add(self, a, b):
        return self.math("ADD", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def mix(self, f, a, b):
        return self.node("MixRGB", f, a, b).outputs[0]

    def remap(self, x, a, b):
        return self.math("MULTIPLY", self.sub(x, a), 1 / (b - a), clamp=True)

    def noise(self, p, size, detail=3.0, rough=0.63, warp=0.0):
        return self.node(
            "TexNoise", Vector=p, Scale=size, Detail=detail, Roughness=rough, Distortion=warp
        ).outputs[0]

    def arrange(self, last):
        visited = {}

        def walk(n, i):
            if n in visited and visited[n] >= i:
                return
            visited[n] = i
            for s in n.inputs:
                for l in s.links:
                    walk(l.from_node, i + 1)

        walk(last, 0)
        rows = {}
        for n, i in visited.items():
            r = rows.get(i, 0)
            rows[i] = r + 1
            n.location = (380 - 286 * i, 260 - r * 496)


def atmosphere(scene):
    w = bpy.data.worlds.new("Desert atmosphere")
    scene.world = w
    g = Nodes(w)
    ray = g.node("TexCoord").outputs["Generated"]
    alt = g.split(ray)[2]
    dot = g.vec("DOT_PRODUCT", ray, SUNDIR)
    col = g.mix(g.remap(alt, -0.18, 0.028), (0.184, 0.276, 0.59, 1), (1.317, 0.932, 0.661, 1))
    col = g.mix(g.remap(alt, 0.019, 0.135), col, (0.291, 0.48, 0.784, 1))
    col = g.mix(g.remap(alt, 0.19, 0.49), col, (0.078, 0.235, 0.571, 1))
    pos = g.vec("MULTIPLY", ray, (3.1, 2.5, 14.8))
    v = g.noise(pos, 1.85, 6, 0.68, 0.23)
    f = g.mul(g.remap(v, 0.455, 0.684), g.remap(alt, 0.49, 0.04))
    col = g.mix(
        f, col, g.mix(g.remap(v, 0.44, 0.625), (1.51, 1.344, 1.231, 1), (0.51, 0.443, 0.427, 1))
    )
    glow = g.mul(g.math("POWER", g.math("MAXIMUM", dot, 0.0), 12.0), 1.24)
    glow = g.add(glow, g.mul(g.math("POWER", g.math("MAXIMUM", dot, 0.0), 165.0), 4.61))
    glow = g.add(glow, g.mul(g.remap(dot, 0.99980, 0.99993), 53.0))
    col = g.vec("ADD", col, g.vec("MULTIPLY", glow, (1.0, 0.565, 0.222)))
    lp = g.node("LightPath")
    sky = g.mix(lp.outputs["Is Camera Ray"], (0.342, 0.566, 0.916, 1), col)
    bg = g.node("Background", sky, g.mix(lp.outputs["Is Camera Ray"], (0.816,) * 4, (1.28,) * 4))
    g.arrange(g.node("OutputWorld", bg.outputs[0]))
    fill = bpy.data.lights.new("Blue sky", "SUN")
    fill.angle = 0.196
    fill.color = (1.0, 0.867, 0.707)
    fill.energy = 1.99
    ob = bpy.data.objects.new("Gap light", fill)
    scene.collection.objects.link(ob)
    ob.location = (0, 0, 48)
    ob.rotation_euler = Vector((-0.416, 0.314, -0.997)).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.lights.new("Late sun", "SUN")
    sun.angle = 0.026
    sun.color = (1.0, 0.728, 0.478)
    sun.energy = 5.15
    ob = bpy.data.objects.new("Late sun", sun)
    scene.collection.objects.link(ob)
    ob.location = (0, 0, 48)
    ob.rotation_euler = (-SUNDIR).to_track_quat("-Z", "Y").to_euler()


def material(name, kind):
    m = bpy.data.materials.new(name)
    m.diffuse_color = [
        (0.36, 0.112, 0.054, 1),
        (0.419, 0.218, 0.089, 1),
        (0.083, 0.248, 0.327, 1),
        (0.096, 0.153, 0.04, 1),
    ][kind]
    g = Nodes(m)
    geo = g.node("NewGeometry")
    pos = geo.outputs["Position"]
    dist = g.node("CameraData").outputs["View Distance"]
    if kind == 0:
        axis = g.vec("DOT_PRODUCT", pos, (0.093, 0.054, 1.0))
        folded = g.add(axis, g.mul(g.noise(pos, 0.045, 4), 3.72))
        q = g.node("CombineXYZ", g.split(pos)[0], g.split(pos)[1], g.mul(folded, 5.62)).outputs[0]
        bands = g.noise(q, 0.077, 4, 0.655, 0.083)
        water = g.noise(g.vec("MULTIPLY", pos, (1.0, 1.0, 0.168)), 0.217, 5, 0.69, 0.036)
        sheets = g.noise(q, 0.814, 3, 0.634, 0.126)
        grit = g.noise(pos, 6.43, 4, 0.685, 0.063)
        cracks = g.remap(g.math("ABSOLUTE", g.sub(sheets, 0.47)), 0.006, 0.032)
        color = g.mix(g.remap(bands, 0.336, 0.624), (0.111, 0.019, 0.016, 1), (0.515, 0.209, 0.106, 1))
        color = g.mix(g.remap(water, 0.506, 0.812), color, (0.034, 0.012, 0.009, 1))
        color = g.mix(g.remap(sheets, 0.59, 0.744), color, (0.609, 0.415, 0.286, 1))
        color = g.vec("MULTIPLY", color, g.add(g.add(0.114, g.mul(cracks, 0.354)), g.mul(grit, 0.945)))
        bump = g.node("Bump", Strength=0.611, Distance=0.213, Height=sheets)
        fine = g.node("Bump", Strength=0.528, Distance=0.081, Height=grit, Normal=bump.outputs[0])
        bs = g.node(
            "BsdfPrincipled", **{"Base Color": color, "Normal": fine.outputs[0], "Roughness": 0.787}
        )
    elif kind == 1:
        dunes = g.noise(pos, 0.056, 5, 0.74, 0.233)
        pebbles = g.noise(pos, 0.61, 4, 0.722)
        base = g.mix(g.remap(dunes, 0.28, 0.723), (0.173, 0.064, 0.021, 1), (0.637, 0.335, 0.134, 1))
        base = g.vec("MULTIPLY", base, g.add(0.151, g.mul(pebbles, 1.34)))
        bump = g.node("Bump", Strength=0.44, Distance=1.21, Height=pebbles)
        bs = g.node(
            "BsdfPrincipled", **{"Base Color": base, "Normal": bump.outputs[0], "Roughness": 0.86}
        )
    elif kind == 2:
        ripples = g.noise(g.vec("MULTIPLY", pos, (0.338, 0.89, 0.113)), 0.814, 4, 0.621, 0.136)
        bump = g.node("Bump", Strength=0.23, Distance=0.19, Height=ripples)
        ray = g.vec("MULTIPLY", geo.outputs["Incoming"], (1.0, 1.0, 0.0))
        normal = g.node("VectorMath")
        normal.operation = "NORMALIZE"
        const(normal, 0, ray)
        dot = g.vec("DOT_PRODUCT", normal.outputs[0], (-0.103, -0.994, 0.0))
        shine = g.math("POWER", g.math("MAXIMUM", dot, 0.0), 44.0)
        glint = g.mul(shine, g.mul(g.remap(ripples, 0.293, 0.724), 1.145))
        warm = g.vec("MULTIPLY", glint, (1.0, 0.874, 0.651))
        bs = g.node(
            "BsdfPrincipled",
            **{
                "Base Color": (0.026, 0.067, 0.109, 1),
                "Normal": bump.outputs[0],
                "Roughness": 0.21,
                "Metallic": 0.29,
                "Emission Color": warm,
                "Emission Strength": 1.21,
            },
        )
    else:
        leaf = g.noise(pos, 0.446, 3, 0.733)
        base = g.mix(g.remap(leaf, 0.249, 0.663), (0.023, 0.029, 0.006, 1), (0.149, 0.158, 0.033, 1))
        bs = g.node("BsdfPrincipled", **{"Base Color": base, "Roughness": 0.91})
    f = g.sub(1.0, g.math("EXPONENT", g.mul(dist, -0.000493)))
    dot = g.vec("DOT_PRODUCT", geo.outputs["Incoming"], tuple(-SUNDIR))
    glow = g.math("POWER", g.math("MAXIMUM", dot, 0.0), 6.0)
    c = g.mix(glow, (0.309, 0.291, 0.316, 1), (0.815, 0.497, 0.302, 1))
    air = g.node("Emission", c, 1.04)
    out = g.node(
        "MixShader",
        g.mul(f, g.node("LightPath").outputs["Is Camera Ray"]),
        bs.outputs[0],
        air.outputs[0],
    )
    g.arrange(g.node("OutputMaterial", out.outputs[0]))
    return m
