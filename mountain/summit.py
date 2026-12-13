"""8 seconds • summit ridge and vertigo."""
from pathlib import Path
import sys,os,argparse,math,time,bpy
from math import sin,cos,pi
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parent;os.chdir(root);sys.path.insert(0,str(root))
import optic,relief_mesh,pine,shading
def step(a,b,t):
    v=max(.0,min(1.,(t-a)/(b-a)))
    return v*v*(3.-2.*v)
def camera(s):
    cam=bpy.data.cameras.new('Summit POV')
    cam.clip_start=.021;cam.clip_end=78000.;cam.lens=12.176
    eye=bpy.data.objects.new('POV • last notch',cam)
    bpy.context.collection.objects.link(eye)
    s.camera=eye
    eye.rotation_mode='QUATERNION'
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    for i in range(-1,195):
        a=(i-.5)/24
        walk=min(a,3.6)
        c=step(.13,.77,a)+step(1.03,1.69,a)+step(1.94,2.59,a)+step(2.81,3.38,a)+.24*step(3.39,3.74,a)
        twist=step(3.1,6.94,a);phase=pi*c
        y=-1.27+walk*.264+c*.414
        x=relief_mesh.axis(y)+.113*cos(phase)+.55*step(3.1,4.91,a)
        z=y*.78+1.35*sin(y*.33)+1.56-.108*cos(6.98*walk-1.)-.133*step(3.67,5.02,a)
        yaw=.013+.119*sin(1.68*a)+twist*2.92+.008*sin(a*6.91)
        pitch=.218+.553*step(.27,2.86,a)-1.916*step(3.32,5.78,a)+.846*step(5.83,8.,a)+.029*sin(6.98*walk+.2)
        roll=.029*sin(phase+.61)+sin(twist*pi)*.168-.085*step(5.35,6.4,a)+.02*sin(a*2.)
        forward=Vector((sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)))
        right=Vector((cos(yaw),-sin(yaw),0))
        up=right.cross(forward)
        rot=Matrix((right*cos(roll)+up*sin(roll),up*cos(roll)-right*sin(roll),-forward)).transposed().to_quaternion()
        if eye.rotation_quaternion.dot(rot)<0.:rot.negate()
        eye.rotation_quaternion=rot;eye.location=(x,y,z)
        eye.keyframe_insert('location',frame=i);eye.keyframe_insert('rotation_quaternion',frame=i)
def main():
    args=argparse.ArgumentParser()
    args.add_argument('--frames',nargs='*',type=int,default=[])
    args.add_argument('--full',action='store_true')
    args.add_argument('--out',default='preview')
    args.add_argument('--spp',type=int,default=4)
    args.add_argument('--w',type=int,default=900)
    opts=args.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    optic.setup(sc,1920 if opts.full else opts.w,13 if opts.full else opts.spp)
    sc.frame_end=192;sc.render.motion_blur_shutter=.182
    sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=1
    shading.sky(sc)
    surf=relief_mesh.surface();pine.talus(surf,bpy.data.objects["Khumbu • southeast ridge"].data.materials[0]);pine.gear(surf);pine.gusts();camera(sc)
    sc.frame_set(72)
    if opts.full:
        sc.render.filepath='//frames/';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'Knife Edge.blend'),compress=True)
    start=time.time()
    fdir=root/('frames' if opts.full else opts.out)
    fdir.mkdir(exist_ok=True)
    for i in (range(1,193) if opts.full else opts.frames):
        target=fdir/f'{i:04d}.png'
        if opts.full and target.exists():continue
        sc.frame_set(i);sc.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)
        print('Frame',i,round(time.time()-start,3),flush=True)
if __name__=='__main__':main()
