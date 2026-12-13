# The Sinkhole

The fictional 238 m shaft, suspended platform, swift colony, light, atmosphere, camera path, risers and moving parachute are generated from code. The launch geometry and acceleration are exaggerated for the shot. The lines and canopy are animated forms, with no aerodynamic simulation. The editable file is Sunshaft.blend. The final grade is applied in FFmpeg.

Run these commands inside this folder using Blender 5.2.3 with NVIDIA OptiX and FFmpeg. The script includes its own scene generation. Use a fresh destination if changing geometry because existing frames are skipped.

~~~powershell
blender -b --factory-startup --python-exit-code 2 -P abyss.py -- --width 1920 --spp 12 --save --all --dest frames
ffmpeg -v error -y -framerate 24 -start_number 1 -i frames/%04d.png -vf "scale=out_color_matrix=bt709:out_range=tv,eq=contrast=1.054:saturation=1.13:brightness=-0.009,unsharp=5:5:0.23:3:3:0.0,format=yuv420p" -c:v libx264 -crf 15 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -preset fast -movflags +faststart cenote.mp4
~~~
