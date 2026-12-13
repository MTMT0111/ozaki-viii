"""A 6 second POV run over a sculpted high-desert valley. Metres, Z up, Y downstream."""

import argparse
import os
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0, str(root))
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from numpy import cos, exp, pi, sin

import light
import settings

rng = np.random.default_rng(84923)
U = rng.uniform
table = U(-1.0, 1.0, (257, 257))


def mix(a, b, w):
    return a * (1 - w) + b * w


def cubic(a):
    return a * a * (3.0 - 2.0 * a)


def sat(x):
    return np.clip(x, 0.0, 1.0)


def ss(a, b, p):
    return cubic(sat((p - a) / (b - a)))


def noise(x, y):
    a = np.floor(x).astype("i4")
    b = np.floor(y).astype("i4")
    u = cubic(x - a)
    v = cubic(y - b)
    a &= 255
    b &= 255
    return mix(mix(table[b, a], table[b, a + 1], u), mix(table[b + 1, a], table[b + 1, a + 1], u), v)


def fb(x, y, n=5):
    v = 0.0
    w = 1.0
    for j in range(n):
        v += w * noise(x, y)
        x, y = 1.86 * x - 1.04 * y + 18.0, 1.04 * x + 1.86 * y - 17.0
        w *= 0.51
    return v


def mesh(name, vertices, tri, m, sm=True):
    ob = bpy.data.meshes.new(name)
    v = np.array(vertices, dtype="f4").reshape(-1, 3)
    f = np.array(tri, dtype="i4").reshape(-1, 3)
    ob.vertices.add(len(v))
    ob.vertices.foreach_set("co", v.ravel())
    ob.loops.add(f.size)
    ob.loops.foreach_set("vertex_index", f.ravel())
    ob.polygons.add(len(f))
    ob.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype="i4"))
    if sm:
        ob.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    ob.update(calc_edges=True)
    ob.materials.append(m)
    obj = bpy.data.objects.new(name, ob)
    bpy.context.collection.objects.link(obj)
    return obj


def grid(x, y, z, flip=False):
    v = np.stack(np.broadcast_arrays(x, y, z), axis=2)
    k = v.shape[1]
    q = np.arange(v.size // 3, dtype="i4").reshape(v.shape[:2])[:-1, :-1]
    f = np.stack([q, q + 1, q + k + 1, q, q + k + 1, q + k], axis=-1).reshape(-1, 3)
    return v.reshape(-1, 3), f[:, ::-1] if flip else f


def slot(y):
    return 9.3 * sin(0.027 * y + 0.24) - 5.7 * sin(0.046 * y - 1.5)


def line(y):
    return (
        slot(y) + 9.57 * exp(-(((y - 84.0) * 0.041) ** 2)) - 8.31 * exp(-(((y - 176.0) * 0.038) ** 2))
    )


def elev(y):
    return 346.0 - 0.38 * y + 0.117 * np.maximum(0.0, y - 204.0)


def bends(y):
    v = (
        61.0 * sin(0.0132 * y - 3.33)
        + 38.0 * cos(0.018 * y + 0.45)
        + 19.8
        + 4.19 * sin(0.0492 * y + 1.89)
    )
    return v - 54.0 * exp(-(((y - 278.0) * 0.0193) ** 2)) + 24.0 * exp(-((y - 573.0) * 0.017))


def striation(x, y, z):
    layer = 0.076 * x + 0.129 * y + z + 1.6 * noise(x * 0.026 + y * 0.091, z * 0.006)
    return (
        0.81 * noise(layer * 0.331, (x + y) * 0.022)
        + 0.41 * noise(layer * 1.37, (x + y) * 0.221)
        + 0.58 * np.tanh(sin(0.529 * layer) * 2.47)
    )


def face(sign, rock):
    """Displace each wall in strata defined by a sloping geological datum."""
    # The resolution grows toward the flight path. Back of the cliffs wraps around the slot's exit.
    sk = np.r_[
        np.linspace(-26.0, 51.0, 121, endpoint=False),
        np.linspace(51.0, 191.0, 545, endpoint=False),
        np.linspace(191.0, 245.0, 96),
    ]
    dh = np.r_[
        np.linspace(-480.0, -53.0, 101, endpoint=False),
        np.linspace(-53.0, 53.0, 274, endpoint=False),
        np.linspace(53.0, 269.0, 78),
    ]
    y, u = np.meshgrid(sk, dh)
    z = elev(y) + u
    y += ss(191.0, 245.0, y) * (5.8 * noise(0.043 * z, 0.37 * y) + sign * 17.0 - 14.9)
    bend = slot(y)
    width = (
        24.1
        + 0.051 * (z - 267.0)
        + 4.5 * cos(y * 0.042 + 1.6 * sign)
        + 3.3 * sin(y * 0.071 + 0.95 * sign)
    )
    if sign > 0:
        width -= 18.85 * exp(-(((y - 84.0) * 0.067) ** 2))
    else:
        width -= 11.2 * exp(-(((y - 176.0) * 0.054) ** 2))
    rib = fb(y * 0.056 + sign * 42.0, z * 0.0132) + 0.486 * noise(y * 0.225 + sign * 3.0, z * 0.031)
    xx = bend + sign * width
    layer = z + 0.098 * y - 0.07 * xx
    width += 4.39 * rib + 1.57 * fb(y * 0.16, z * 0.061) + 0.383 * fb(y * 0.83, z * 0.17)
    width += striation(xx, y, z)
    width += 3.49 * ss(306.0, 309.0, layer) * (1.0 - ss(319.0, 327.0, layer)) - 3.34 * ss(
        272.0, 276.0, layer
    ) * (1.0 - ss(281.0, 284.0, layer))
    width += 0.22 * fb(y * 1.24, z * 2.64)
    scalar = width - sign * (line(y) - bend)
    width += np.logaddexp(0.0, (3.62 - scalar) * 1.26) / 1.26
    width += ss(191.0, 224.0, sk)[None, :] * 5.12
    x = bend + sign * width
    # Rim, parapet and folded cliff at the mouth.
    roof = 445.0 + 35.0 * fb(y * 0.031, x * 0.03, 3) - 0.18 * abs(x)
    z = np.minimum(z, roof) + 0.001 * z
    edge = np.linspace(0.0, 1.0, 74)[None, :]
    extension = (edge**1.32) * 147.0
    ex = x[:, -1:] + sign * extension
    ey = (
        y[:, -1:]
        - 0.071 * extension
        + ss(0.0, 9.0, extension)
        * (6.7 * fb(ex * 0.089, z[:, -1:] * 0.026) + 1.34 * striation(ex, y[:, -1:], z[:, -1:]))
    )
    ez = z[:, -1:] - 0.51 * extension + 0.71 * noise(ex * 0.13, ey * 0.15) * ss(0.0, 7.0, extension)
    x = np.c_[x, ex[:, 1:]]
    y = np.c_[y, ey[:, 1:]]
    z = np.c_[z, ez[:, 1:]]
    return mesh("East slot" if sign > 0 else "West slot", *grid(x, y, z, sign > 0), rock)


def window(rock):
    # Continuous shell following the trajectory of a natural slickrock arch.
    h = np.r_[
        np.linspace(-250.0, 0.0, 194, endpoint=False),
        np.linspace(0.0, np.pi, 214, endpoint=False),
        np.linspace(np.pi, 253.0, 189),
    ]
    a, t = np.meshgrid(np.linspace(0.0, 2.0 * pi, 94), h)
    b = np.clip(t, 0.0, pi)
    back = t - b
    y0 = np.maximum(0.0, 64.0 * sin(b)) + 218.0 - abs(back)
    x0 = 11.0 - 59.0 * cos(b) + 0.066 * (y0 - 220.0)
    r = 15.0 + 4.3 * cos(2.0 * b) + 4.34 * noise(t * 0.083 + 5.0, x0 * 0.016)
    r += 1.66 * sin(x0 * 0.15) + 2.01 * sin(y0 * 0.043)
    r += 0.02 * abs(back) - 0.51
    x = x0 - cos(b) * r * sin(a)
    z = y0 + sin(b) * r * sin(a)
    y = 273.0 + 0.26 * (x - 11.0) - 0.135 * (z - 218.0) + 12.41 * cos(a)
    weight = (
        fb(x * 0.073 + 0.013 * y, z * 0.113 + 0.06 * y)
        + 0.46 * fb(y * 0.16 + x * 0.061, z * 0.031)
        + 0.33 * striation(x, y, z)
    )
    x -= 2.65 * cos(b) * weight
    z += 2.42 * sin(b) * weight
    y += 3.19 * fb(x * 0.063, z * 0.047) + 1.07 * striation(x, y, z)
    v, f = grid(x, y, z, False)
    return mesh("Sun window • 81 m throat", v, f, rock)


def towers(rock):
    items = [
        (-95, 392, 221, 39, 16, -8),
        (-129, 411, 173, 46, 22, 11),
        (182, 367, 298, 27, 13, 9),
        (192, 399, 186, 33, 21, -1),
        (97, 495, 142, 28, 11, 4),
        (-112, 535, 247, 37, 13, -5),
        (-137, 552, 205, 38, 21, 2),
    ]
    for j in range(78):
        y = U(461, 2980)
        side = rng.choice([-1, 1])
        x = side * U(172.0, 0.82 * y + 161.0)
        x += side * 67.0 * ss(950.0, 470.0, y)
        w = U(51, 134)
        height = U(112, 426) * mix(0.589, 1.0, ss(538.0, 950.0, y))
        tip = w * U(0.34, 0.91)
        items.append((x, y, height, w, tip, U(-22, 22)))
    vt = []
    tri = []
    idx = 0
    for k, (px, py, height, base, cap, lean) in enumerate(items):
        na, nr = (97, 188) if k < 7 else (45, 72)
        t, h = np.meshgrid(np.linspace(0.0, pi * 2, na), np.linspace(-0.14, 1.02, nr))
        z = height * np.minimum(h, 1.0)
        phase = U(0, 2 * pi)
        x0 = px + lean * (h - 0.23)
        y0 = py + 4.36 * sin(phase + h * 5.8)
        r = (base - cap) * (1.0 - ss(0.03, 0.87, h)) * 0.873 + cap * 1.12
        r += base * 0.416 * ss(0.244, 0.018, h) + 5.1 * ss(0.346, 0.331, h) + 2.16 * ss(0.747, 0.73, h)
        r *= (
            1.0 + 0.114 * sin(5 * t + phase) + 0.093 * cos(3 * t - phase) + 0.047 * sin(8.0 * t + phase)
        )
        ax = U(0.86, 1.21)
        x = x0 + r * cos(t)
        y = y0 + ax * r * sin(t)
        r += (
            7.41 * fb((x + y) * 0.064 + px, z * 0.009, 4)
            + 0.659 * striation(x, y, z)
            + 0.445 * fb(x * 0.15 + y * 0.08, z * 0.31)
        )
        r = np.maximum(1.3, r) * ss(1.02, 0.999, h)
        x = x0 + r * cos(t)
        y = y0 + ax * r * sin(t)
        z += ss(0.928, 1.0, h) * (13.0 * fb(x * 0.031, y * 0.053) + 5.6 * noise(0.13 * x, 0.14 * y))
        if k < 7:
            # Keep the river valley free of intrusive talus.
            shore = np.maximum(0.0, 24.0 - np.abs(bends(y) - x))
            x += ss(77.0, 31.0, z) * shore * np.sign(px - bends(y))
        v, f = grid(x, y, z)
        vt.append(v)
        tri.append(f + idx)
        idx += len(v)
    return mesh("Eroded buttes and hoodoos", np.vstack(vt), np.vstack(tri), rock)


def ground(x, y):
    step = abs(x - bends(y)) - 13.1 - 3.51 * sin(0.042 * y) + 1.89 * noise(x * 0.124, y * 0.109)
    h = 5.3 * fb(x * 0.023, y * 0.023) + 1.82 * fb(x * 0.115, y * 0.126) + 3.88
    h += 1.04 * noise(x * 0.47, y * 0.65) + 13.1 * ss(46.0, 71.0, step) + 23.2 * ss(96.0, 186.0, step)
    h += ss(210.0, 358.0, step) * (54.0 + 29.0 * fb(x * 0.008, y * 0.008))
    return mix(-3.0, np.maximum(0.57, h), ss(0.0, 16.0, step))


def valley(clay, water, sage):
    x = np.r_[
        np.linspace(-3520.0, -410.0, 66, endpoint=False),
        np.linspace(-410.0, 410.0, 520),
        np.geomspace(423.0, 3520.0, 69),
    ]
    y = np.r_[np.linspace(0.0, 952.0, 570, endpoint=False), np.geomspace(952.0, 3550.0, 171)]
    x, y = np.meshgrid(x, y)
    z = ground(x, y)
    mesh("Silt and talus", *grid(x, y, z), clay)
    x, y = np.meshgrid([-4000.0, 4000.0], [-40.0, 3830.0])
    mesh("Narrows • silver reach", *grid(x, y, x * 0.0), water)
    # Tens of thousands of small juniper stands.
    n = 25604
    y = U(207, 1214, n)
    x = bends(y) + np.sign(U(-1, 1, n)) * (21 + U(0.0, 1.0, n) ** 2 * 312)
    z = ground(x, y)
    r = U(0.58, 1.97, n)
    base = np.array([[0, -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [-0.21, -0.17, 1.74]])
    verts = np.stack([x, y, z - 0.217], axis=1)[:, None, :] + base * r[:, None, None]
    faces = 5 * np.arange(n)[:, None, None] + np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    mesh("Juniper", verts, faces, sage, True)


def shotcam(scene, walls):
    """Bake the head-mounted lens and check every sampled camera centre against rock."""
    camera = bpy.data.cameras.new("Wide angle • Copper narrows")
    camera.lens = 0.793 * 36.0 * 0.45
    camera.clip_end = 10000.0
    ob = bpy.data.objects.new("Over the river", camera)
    bpy.context.collection.objects.link(ob)
    scene.camera = ob
    ob.rotation_mode = "QUATERNION"
    deps = bpy.context.evaluated_depsgraph_get()
    trees = [BVHTree.FromObject(o, deps) for o in walls]
    minimum = [1e4, 0]
    for i in range(-1, 147):
        sec = (i - 0.5) / 24
        y = 52.0 * sec + 0.82 * sec * sec
        z = elev(y)
        x = line(y)
        yaw = 0.805 * np.arctan((line(y + 24.0) - x) / 24.0) + 0.038 * cos(3.58 * sec)
        pitch = (
            -0.334
            + 0.163 * ss(2.99, 4.26, sec)
            - 0.194 * ss(4.73, 6.0, sec)
            + 0.031 * sin(3.09 * sec)
            + 0.006 * sin(21.0 * sec)
        )
        roll = (
            0.33 * sin(1.42 * sec - 0.74)
            - 0.16 * cos(2.67 * sec)
            + 0.29 * exp(-(((sec - 3.2) * 2.09) ** 2))
        )
        f = np.array([sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), sin(pitch)])
        r = np.array([cos(yaw), -sin(yaw), 0.0])
        u = np.cross(r, f)
        q = Matrix(
            np.stack(
                [r * cos(roll) + u * sin(roll), u * cos(roll) - r * sin(roll), -f], axis=1
            ).tolist()
        ).to_quaternion()
        if q.dot(ob.rotation_quaternion) < 0:
            q.negate()
        ob.rotation_quaternion = q
        ob.location = (x, y, z)
        ob.keyframe_insert("location", frame=i)
        ob.keyframe_insert("rotation_quaternion", frame=i)
        gap = min(tr.find_nearest(ob.location)[3] for tr in trees)
        if gap < minimum[0]:
            minimum = [gap, i]
    print("Clearance and frame", minimum, flush=True)
    if minimum[0] < 1.08:
        raise RuntimeError("Camera too close to rock")


def prepare_viewport():
    """Open in the hero shot. Keep workbench previews inexpensive on laptops."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 8
            space.clip_end = 10000
            space.overlay.show_overlays = False
            space.shading.color_type = "MATERIAL"


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("-f", "--frames", type=int, nargs="*")
    arg.add_argument("-r", "--render", action="store_true")
    arg.add_argument("--build-only", action="store_true", help="Save the editable shot and exit")
    arg.add_argument("-w", type=int, default=960)
    arg.add_argument("-a", type=int, default=4)
    args = arg.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    settings.setup(sc, args.w, args.a)
    sc.frame_end = 144
    light.atmosphere(sc)
    rock = light.material("Iron oxide", 0)
    arches = [face(-1, rock), face(1, rock), window(rock)]
    arches.append(towers(rock))
    valley(light.material("Alluvium", 1), light.material("River", 2), light.material("Juniper", 3))
    shotcam(sc, arches)
    sc.frame_set(95)
    folder = root / ("frames" if args.render else "still")
    folder.mkdir(exist_ok=True)
    if args.render or args.build_only:
        prepare_viewport()
        sc.render.filepath = "//frames/"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(root / "Copper.blend"), compress=True)
    if args.build_only:
        return
    clock = time.time()
    for frame in args.frames or range(1, 145):
        path = folder / f"{frame:04d}.png"
        if args.render and path.is_file():
            continue
        sc.frame_set(frame)
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print(frame, "elapsed", round(time.time() - clock, 2), flush=True)


if __name__ == "__main__":
    main()
