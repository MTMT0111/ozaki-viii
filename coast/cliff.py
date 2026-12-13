from pathlib import Path
import os,sys,math,time,argparse,bpy
from math import pi,cos,sin
from mathutils import Matrix,Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
os.chdir(root)
import rocks,light,optic as gpu
def ramp(t,a,b):
    v=max(0.,min((t-a)/(b-a),1.));return v*v*(3.-2.*v)
def camera(s):
    cam=bpy.data.cameras.new('The far horizon')
    cam.lens=12.67;cam.clip_start=.021;cam.clip_end=14000
    eye=bpy.data.objects.new('POV • commit',cam)
    bpy.context.collection.objects.link(eye)
    s.camera=eye
    eye.rotation_mode='QUATERNION'
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    for i in range(-1,182):
        t=(i-.5)/24
        q=max(t-1.85,0.)
        push=ramp(t,1.49,1.85)
        y=-.781+.496*ramp(t,.1,.99)-.146*ramp(t,1.02,1.48)+.741*push+4.14*q
        x=.101*sin(t*2.55)-.372*q
        z=149.397+.094*sin(t*6.17)*(1.-push)-.38*ramp(t,1.26,1.54)*(1.-push)+1.427*q-4.905*q*q
        pitch=-.917-.292*ramp(t,.04,1.05)+1.095*ramp(t,1.27,2.97)-1.334*ramp(t,3.25,6.07)+.187*ramp(t,6.24,7.5)
        yaw=-.138+.27*ramp(t,.02,1.3)-.323*ramp(t,1.57,3.07)+.431*ramp(t,3.56,6.88)
        roll=.045*cos(t*3.312)-.125*ramp(t,1.16,2.67)+.387*ramp(t,2.85,4.47)-.471*ramp(t,4.54,6.52)+.277*ramp(t,6.38,7.6)
        pitch+=.012*sin(t*7.4-.51)+.007*sin(t*17.7)
        yaw+=.01*cos(t*6.27)
        forward=Vector((sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)))
        right=Vector((cos(yaw),-sin(yaw),0))
        up=right.cross(forward)
        rot=Matrix((right*cos(roll)+up*sin(roll),up*cos(roll)-right*sin(roll),-forward)).transposed().to_quaternion()
        if eye.rotation_quaternion.dot(rot)<0.:rot.negate()
        eye.rotation_quaternion=rot;eye.location=(x,y,z)
        eye.keyframe_insert('location',frame=i);eye.keyframe_insert('rotation_quaternion',frame=i)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--frames',nargs='*',type=int,default=[])
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--w',type=int,default=900)
    parser.add_argument('--spp',type=int,default=5)
    parser.add_argument('--out',default='preview')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    gpu.setup(s,args.w,args.spp)
    if args.full:gpu.setup(s,1920,12)
    light.atmosphere(s);rocks.build();camera(s)
    s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
    s.cycles.adaptive_threshold=.043;s.render.motion_blur_shutter=.163
    s.render.filepath='//surface/';s.frame_set(68)
    if args.full or args.save:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'Blue Narrows.blend'),compress=True)
    fdir=root/('surface' if args.full else args.out)
    fdir.mkdir(exist_ok=True)
    start=time.time()
    for i in (range(1,181) if args.full else args.frames):
        target=fdir/f'{i:04d}.png'
        if args.full and target.exists():continue
        s.frame_set(i);s.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)
        print('Frame',i,round(time.time()-start,3),flush=True)
if __name__=='__main__':main()
