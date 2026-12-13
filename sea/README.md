# The Barrel

Run `python build.py sea` at the repository root. The curled, asymmetric wave is an animated mesh in Inside the Break.blend. The 25 sampled cross sections over time are represented by the basis and 24 shape keys. Its Cycles material includes a mask for the breaking lip. The camera travels 97 metres down the line during the shot.

The builder stores the same mesh and shape data in wave.npz. The finishing pass draws the animated mesh to a floating point position buffer and uses these world positions to shade the near water and attenuate the spray. The Cycles image supplies surface lighting and fine relief. The GLSL pass adds foam filaments, glints, distant sky, aerosol and lens response. The animation is art-directed. After a full render, run `python finish.py -p 1 72 144 -w 960` here to inspect three preview frames. The silent reel is barrel.mp4.
