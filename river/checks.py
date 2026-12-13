from pathlib import Path
import os,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
os.chdir(root)
bpy.ops.wm.open_mainfile(filepath=str(root/'The Narrows.blend'))
sc=bpy.context.scene
terrain=[o for o in sc.objects if o.name.startswith(('01 /','03 /'))]
trees=[BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get()) for o in terrain]
ob=bpy.data.objects['05 / The river'];keys=list(ob.data.shape_keys.key_blocks)
pts=np.empty((len(ob.data.vertices),3),'f4');ob.data.vertices.foreach_get('co',pts.ravel())
horiz=pts[:,:2]
mind=1e4;mingap=1e4
for i in range(1,145):
    sc.frame_set(i)
    p=sc.camera.matrix_world.translation.copy()
    m=min(t.find_nearest(p)[3] for t in trees)
    mind=min(m,mind)
    h=np.square(horiz-np.array(p[:2],dtype='f4')).sum(1)
    j=int(np.argmin(h));z0=pts[j,2]
    elev=z0+sum((k.data[j].co.z-z0)*k.value for k in keys[1:])
    dh=p.z-elev
    if dh<.29:print('close',i,m,dh)
    mingap=min(mingap,dh)
print('minimum camera-rock clearance',mind,'minimum camera-water at nearest grid point',mingap)
