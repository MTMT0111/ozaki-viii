"""Sample the actual animated mesh on both edges, across the base, and between keyframes."""
import bpy,os,sys,json
from pathlib import Path
import numpy as np
def grid_for(bottom):
    a=np.array([tuple(v.co) for v in bottom.data.vertices]).reshape((-1,12,3))
    # Take the two actual edge vertices and include seven intermediate longitudinal rows
    w=np.linspace(0,1,9)[None,:,None]
    sample=a[:,0:1,:]*(1-w)+a[:,3:4,:]*w
    return sample.reshape((-1,3)).T
def audit(scene,field,pair,cam,location):
    data=[grid_for(b) for b in pair]
    mins=[];grounded=[];framing=[];ep=[];camz=[]
    from mathutils import Vector
    # Blender F-curves are already baked; evaluate their actual channels
    def evaluate(obj):
        ac=obj.animation_data
        curves=ac.action.layers[0].strips[0].channelbag(ac.action_slot).fcurves
        bykey={(a.data_path,a.array_index):a for a in curves}
        loc=[bykey['location',j] for j in range(3)]
        quat=[bykey['rotation_quaternion',j] for j in range(4)]
        from mathutils import Quaternion
        def at(f):
            p=np.array([v.evaluate(f) for v in loc])
            q=Quaternion(tuple(v.evaluate(f) for v in quat)).normalized()
            return p,np.array(q.to_matrix())
        return at
    fs=[evaluate(b) for b in pair]
    eye=evaluate(cam)
    for n in range(7,1154):
        fr=n/8
        t=(fr-.5)/24
        pos,r=eye(fr)
        camz.append(float(pos[2]-field(*pos[:2])))
        for j in range(2):
            b,m=fs[j](fr)
            pts=b[:,None]+m@data[j]
            gap=np.min(pts[2]-field(pts[0],pts[1]))
            mins.append([float(gap),fr,j])
            if t<1.012 or t>1.712:grounded.append(float(gap))
            v=r.T@(pts[:,-5]-pos)
            frac=.5+v[1]*cam.data.lens/(-v[2]*36*.45)
            framing.append([float(frac),fr,j])
            if fr%1==0:ep.append([fr,j,float(gap),float(frac)])
    report={'test_frames':144,'times_evaluated':len(mins)//2,'ski_probes_per_time':sum(a.shape[1] for a in data),'minimum_gap_m_frame_ski':min(mins),'min_camera_height_m':min(camz),'median_nonflight_nearest_contact_m':float(np.median(grounded)),'largest_nonflight_nearest_contact_m':float(max(grounded)),'negative_gap_count':sum(g[0]<0 for g in mins),'min_visible_tip_fraction_frame_ski':min(framing),'max_visible_tip_fraction_frame_ski':max(framing),'tip_outside_count':sum(g[0]<0 for g in framing)}
    location.write_text(json.dumps(report,indent=2))
    print('FIT',report,flush=True)
    np.savetxt(location.with_suffix('.csv'),np.array(ep),fmt=['%.0f','%.0f','%.5f','%.5f'],delimiter=',',header='frame,side,base_to_snow_m,tip_from_bottom')
    return report
