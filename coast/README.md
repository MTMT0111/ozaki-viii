# 08 · Blue Narrows

Blender 5.2.3, Cycles with NVIDIA OptiX and FFmpeg. Install Python dependencies with the collection's requirements file. Run from this directory.

```
blender -b --factory-startup --python-exit-code 2 -P cliff.py -- --full
blender -b --factory-startup --python-exit-code 2 -P beneath.py -- --full
python finish.py
```

The first command writes Blue Narrows.blend and frames 1–180 under surface/. It skips completed PNGs to permit resuming. Use an empty output directory for new takes. The second command builds Subsurface.blend and renders the remaining 36 frames in Cycles. The third pass adds caustic shafts, suspended foam, the point of impact and lens response. It exports the silent chapter to dive.mp4 at 24 fps. All 216 plates are original Blender renders. The reverse angle uses separate ocean geometry, moving shape keys, dielectric refraction and animated bubble meshes. This is fictional geology and a stylized motion path.
