# 07 · Knife Edge

A first-person ascent in the Everest massif. The regional relief uses elevation samples. The foreground traverse, fixed line, stakes, boot tracks, snow and weather are art-directed. The route and vertical exaggeration are fictional.

Use Python 3 with NumPy, SciPy, Pillow and ModernGL, Blender 5.2.3 LTS with Cycles and OptiX, FFmpeg and curl. Run from this directory.

```
python relief.py
blender -b --factory-startup --python-exit-code 2 -P summit.py -- --full
python finish.py
```

The first command downloads four Skadi elevation tiles and builds `summit.npy`. Skip it when the cache is present. The second command produces `Knife Edge.blend`, which includes the terrain geometry, and 192 PNG files in `frames/`. Existing PNG files are skipped during a resumed render. Start in an empty frames directory when changing the scene. The last command adds lens diffusion in windblown powder, grain, sharpening and colour response, then writes the silent 8-second shot at 24 fps to `summit.mp4`.

For a quick review after loading the terrain data, run the following command.

```
blender -b --factory-startup --python-exit-code 2 -P summit.py -- --frames 1 54 91 129 153 192 --spp 9 --out preview
```

Height data courtesy of [Mapzen Terrain Tiles on AWS Open Data](https://registry.opendata.aws/terrain-tiles/). The four Skadi tiles cover N27E086, N27E087, N28E086 and N28E087. For underlying data credits including USGS and NASA SRTM see [Mapzen terrain attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). This shot uses upsampled elevation data, overlaid with procedural terrain features and atmosphere.
