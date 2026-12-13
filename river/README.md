# The Narrows

A six-second first-person whitewater descent, in a single moving shot. The approach crosses the first wave at 1.17 s, leaves the lip at 2.65 s, hits the pool at 3.81 s and meets a second wave near 5.5 s.

## Build

Run these commands in this folder. The original render used Blender 5.2.3 LTS with Cycles and an NVIDIA OptiX GPU, Python 3.12 with NumPy, Pillow and ModernGL, and FFmpeg with libx264 on PATH. ModernGL uses a desktop OpenGL context.

```sh
blender -b --factory-startup --python-exit-code 2 -P rapids.py -- --width 1920 --spp 14 --save --all --dest frames
python spray.py
```

The first command generates the editable `The Narrows.blend`, the camera matrices in `rig.npy` and 144 RGB PNGs in `frames/`. It skips existing PNGs, so use a clean render directory after changing the scene. To render an edited Blender project, replace `--save` with `--reload`. The second command adds spray, lens effects and colour grading, then writes a silent 1920 × 864, 24 fps, BT.709 H.264 file named `river.mp4`.

## Shot construction

`rapids.py` builds the gorge, boulders, trees, animated water surface, lighting and POV camera. `tools_cyc.py` supplies shader node helpers. The water uses animated shape keys and procedural foam shading. `spray.py` projects ballistic droplets into the moving camera, so the final spray and colour pass are separate from the Blender scene. The river is an art-directed approximation without a fluid simulation cache.

To inspect the route, run `blender -b --factory-startup --python-exit-code 2 -P checks.py` with the saved project present. This checks camera distances to rock surfaces and estimates the gap to the nearest water vertex for all 144 frames. To make still previews from rendered frames, run `python spray.py 10 27 61 92 95 132`.
