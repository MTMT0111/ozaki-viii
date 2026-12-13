"""Extract actual animated poses. Confirm that neither the terrain nor loose rocks obscure either shovel."""
from pathlib import Path
import os,bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
root=Path(__file__).resolve().parent
os.chdir(root)
bpy.ops.wm.open_mainfile(filepath=str(root/'The Couloir.blend'))
sc=bpy.context.scene
skis=[bpy.data.objects[n+' • 189'] for n in ['Port','Starboard']]
deps=bpy.context.evaluated_depsgraph_get()
meshes=['01  / Wind-carved couloir','05  / Talus and bedding planes']
world=[BVHTree.FromObject(bpy.data.objects[n],deps) for n in meshes]
poses=[];hits=[];vis=[];gaps=[]
for i in range(145):
    sc.frame_set(i)
    eye=sc.camera.matrix_world
    pair=[b.matrix_world for b in skis]
    poses.append([np.asarray(a).copy() for a in [eye,*pair]])
    if i==0:continue
    for j,b in enumerate(skis):
        p=pair[j]
        for q in [Vector((0.,1.04,.104)),Vector((-.035,.90,.042)),Vector((.035,.90,.042))]:
            ray=p@q-eye.translation
            if any(m.ray_cast(eye.translation,ray.normalized(),ray.length-.002)[0] is not None for m in world):hits.append((i,j))
            loc=eye.inverted()@(p@q)
            vis.append(.5+loc.y*sc.camera.data.lens/(-loc.z*36*.45))
        for v in list(b.data.vertices)[::12]:
            co=p@v.co
            h=world[0].ray_cast(co+Vector((0,0,2)),Vector((0,0,-1)),6.)[0]
            if h is not None:gaps.append(co.z-h.z)
np.save('poses.npy',np.array(poses))
log={'rays':len(vis),'occlusions':len(hits),'outside_frame':sum(1 for v in vis if v<0 or v>1),'edge_samples':len(gaps),'minimum_gap_m':min(gaps)}
print(log)
Path('visibility.json').write_text(json.dumps(log,indent=2))
