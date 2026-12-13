"""Read-only shot checks. Run in a fresh Blender background process.

blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P verify_blends.py
"""
from pathlib import Path
import math

import bpy

ROOT = Path(__file__).resolve().parent
# The two aerial scenes are overlapping layers. The two cliff scenes are consecutive.
SHOTS = {
    "sea/Inside the Break.blend": (1, 144, ("Standing wave / animated cross-sections",)),
    "air/Green Light.blend": (1, 288, ("Fuselage", "Jump platform", "Jump signal", "Pressure cell 18")),
    "air/Reef.blend": (1, 288, ("Volcanic rock and beach", "Tide", "Far ocean")),
    "abyss/Sunshaft.blend": (1, 216, ("01  /  Karst caldera", "02  /  Rim vegetation", "Ram-air cells")),
    "river/The Narrows.blend": (1, 144, ("01 / Fjell sides", "03 / Boulder train", "05 / The river")),
    "flight/Copper.blend": (1, 144, ("West slot", "East slot", "Sun window", "Narrows")),
    "ski/The Couloir.blend": (1, 144, ("01  / Wind-carved couloir", "02  / Ofotfjorden", "Port", "Starboard", "Spindrift")),
    "mountain/Knife Edge.blend": (1, 192, ("Khumbu", "Static line", "Ice stake", "Blown crystals")),
    "coast/Blue Narrows.blend": (1, 180, ("Departure ledge", "The great vault", "Sea", "Wave-cut stack")),
    "coast/Subsurface.blend": (181, 216, ("Underside", "Rising ribbons")),
}


def check(name, start, end, required):
    path = ROOT / name
    if not path.is_file():
        raise FileNotFoundError(name)
    status = bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    if 'FINISHED' not in status or Path(bpy.data.filepath).resolve() != path.resolve():
        raise RuntimeError("could not load requested project")
    sc = bpy.context.scene
    r = sc.render
    errors = []
    if (sc.frame_start, sc.frame_end) != (start, end) or sc.frame_step != 1:
        errors.append(f"expected frames {start}-{end} step 1")
    if r.engine != 'CYCLES':
        errors.append("expected Cycles")
    if (r.resolution_x, r.resolution_y, r.resolution_percentage) != (1920, 864, 100):
        errors.append("resolution mismatch")
    if not math.isclose(r.fps / r.fps_base, 24):
        errors.append("frame rate mismatch")

    external = set(bpy.utils.blend_paths(absolute=True, packed=False, local=False))
    for dep in sorted(external):
        if not Path(dep).exists():
            errors.append(f"missing external dependency {dep}")
    for item in bpy.data.libraries:
        if item.is_missing:
            errors.append(f"missing library {item.filepath}")
    visible = [o for o in sc.objects if not o.hide_render and (
        (o.type == 'MESH' and len(o.data.polygons)) or
        (o.type == 'CURVE' and len(o.data.splines)))]
    for prefix in required:
        if not any(o.name.startswith(prefix) for o in visible):
            errors.append(f"missing or empty geometry {prefix}")

    cam = sc.camera
    if not cam or cam.type != 'CAMERA' or cam.name not in sc.objects:
        errors.append("missing active camera")
    else:
        action = cam.animation_data and cam.animation_data.action
        if not action or action.frame_range[0] > start or action.frame_range[1] < end:
            errors.append("camera action does not cover shot")
        # Evaluate actual scene animation at nine points, including both ends.
        poses = set()
        for j in range(9):
            f = start + round((end - start) * j / 8)
            sc.frame_set(f)
            pose = tuple(round(v, 6) for row in cam.matrix_world for v in row)
            if not all(math.isfinite(v) for v in pose) or not 0 < cam.data.clip_start < cam.data.clip_end:
                errors.append(f"invalid camera at frame {f}")
            poses.add(pose)
        if len(poses) < 2:
            errors.append("static camera")
    print(f"{'FAIL' if errors else 'OK':4}  {name:32} {sc.frame_start:3}-{sc.frame_end:<3} "
          f"{r.engine}  geometry={len(visible):3}  external={len(external)}  "
          f"camera={cam.name if cam else '-'}", flush=True)
    return errors


def main():
    failures = []
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.glob("*/*.blend")}
    for extra in sorted(actual - SHOTS.keys()):
        failures.append(f"unexpected project {extra}")
    good = 0
    for name, spec in SHOTS.items():
        try:
            errors = check(name, *spec)
        except Exception as exc:
            errors = [f"{type(exc).__name__} {exc}"]
        failures.extend(f"{name} | {e}" for e in errors)
        good += not errors
    print(f"Verified {good}/{len(SHOTS)} projects. Found {len(actual)} files in "
          f"{len({Path(p).parent for p in actual})} directories.", flush=True)
    if failures:
        raise RuntimeError("\n".join(failures))


if __name__ == "__main__":
    main()
