# Copper Narrows

A six-second wingsuit pass through a fictional high-desert canyon. The camera descends between sandstone walls, banks through a natural arch and opens out above a silver river. The shot spans frames 1–144 at 24 fps.

## Build and render

Run these commands from this directory in a clean working copy. The tested build uses Blender 5.2.3 LTS with bundled NumPy and FFmpeg 8.1 with libx264. Cycles tries OptiX, then CUDA, then CPU. The finished shot used OptiX with ten samples and denoising.

```powershell
blender -b --factory-startup --python-exit-code 2 -P copper.py -- -w 1920 -a 10 --render
ffmpeg -loglevel error -y -framerate 24 -start_number 1 -i "frames/%04d.png" -vf "scale=1920:864:flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_trc=bt709:colorspace=bt709:color_primaries=bt709" -pix_fmt yuv420p -c:v libx264 -crf 15 -preset fast -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart flight.mp4
```

The first command writes `Copper.blend` and a PNG sequence under `frames/`. It skips existing numbered PNGs to resume an interrupted render. After changing the scene, use a fresh output directory by moving the old `frames/` aside. Both commands replace their named output files. The MP4 is silent for the final sound mix.

To build the editable scene alone, or render a few quick previews to `still/`, run the corresponding command below.

```powershell
blender -b --factory-startup --python-exit-code 2 -P copper.py -- -w 1920 -a 10 --build-only
blender -b --factory-startup --python-exit-code 2 -P copper.py -- -w 960 -a 5 -f 4 38 76 95 103 113 142
```

## Scene layout

- `copper.py` creates 3,427,738 triangles across the cliff faces, rock arch, 85 buttes and spires, valley floor, river surface and stylized juniper stands. Units are metres, with Z up and Y along the flight. A seeded generator supplies the terrain noise.
- `light.py` builds the procedural material nodes, atmospheric perspective and late sun. The sky and surface textures are generated in Blender.
- `settings.py` chooses the render device, motion blur and AgX display transform.

The camera uses baked transforms. The build checks the distance between the camera centre and the nearest rock triangle at each sampled frame. The closest approach is approximately 3.76 m at frame 76. Frame 95 is the default inspection view.
