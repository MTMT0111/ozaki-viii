# Freefall

Run `python build.py air` from the repository root. The two Cycles layers share a lens and view orientation. The jumping-off point is the door of a custom high-wing aircraft. The second local coordinate system puts the viewer in the harness. The film moves between them under a volumetric cloud layer.

- `Green Light.blend` contains the aircraft, door lights, harness, two fabric skins, eighteen pressure chambers and moving suspension lines. Only frames 1–97 and 226–288 are used. Inspect frame 253 for the inflated shape.
- `Reef.blend` contains the reef, the islands and a separate moving camera. The finish uses frames 93–245 and 259–288.
- `comp.py` combines the plates, samples cloud density and sunlight along the camera rays and applies the optical finish. Empty or transparent portions of an individual Blender render are expected. The final video is cloud.mp4.

After rendering, a preview of a revised wing can be made here with `blender -b --factory-startup --python-exit-code 2 -P exit.py -- 253` and `python comp.py 253`.
