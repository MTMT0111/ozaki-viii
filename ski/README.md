# The Couloir

The ski descent and camera are retained from the earlier cut. Run `python build.py ski` from the root. The first stage downloads the northern Norway height tile. The builder modifies the landscape and fits two animated ski meshes to the snow, writing The Couloir.blend. It also evaluates both bases at and between keyframes. The next stage reopens the project to measure line-of-sight clearance, and exports animated transforms to poses.npy. Finally spindrift.py adds powder and lens effects to the rendered frames and encodes ski.mp4.

See the top-level README for the source terrain credits. The altered slope and the simulated path are fictional.
