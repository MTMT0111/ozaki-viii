"""Production utilities shared by camera-negative passes, Blender 5.2."""
import bpy,math,sys,time,os
from pathlib import Path
from mathutils import Vector,Matrix
def init(name,focal,transparent=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    p=bpy.context.preferences.addons['cycles'].preferences
    for method in ['OPTIX','CUDA']:
        try:p.compute_device_type=method;p.refresh_devices()
        except Exception:continue
        if any(d.type==method for d in p.devices):
            for d in p.devices:d.use=d.type==method
            sc.cycles.device='GPU';sc.cycles.denoiser='OPTIX';break
    sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2
    sc.cycles.sample_clamp_indirect=4.
    sc.cycles.use_denoising=True
    sc.cycles.adaptive_threshold=.05
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.234
    sc.render.film_transparent=transparent
    sc.render.fps=24;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA' if transparent else 'RGB'
    sc.render.image_settings.compression=12
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    bpy.context.preferences.filepaths.save_version=0
    cam=bpy.data.cameras.new(name);cam.lens=focal;cam.clip_start=.025;cam.clip_end=60000.
    eye=obj('POV',cam)
    sc.camera=eye
    return sc,eye
def obj(name,data):
    ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob)
    return ob
def geo(name,v,f,mat,smooth=False):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f);mesh.update()
    if mat:mesh.materials.append(mat)
    if smooth:
        for p in mesh.polygons:p.use_smooth=True
    return obj(name,mesh)
def material(name,col,metal=.0,rough=.51,wear=None):
    m=bpy.data.materials.new(name);m.use_nodes=True
    sh=m.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(*col,1.)
    sh.inputs['Roughness'].default_value=rough;sh.inputs['Metallic'].default_value=metal
    if wear:
        tr=m.node_tree;tex=tr.nodes.new('ShaderNodeTexNoise');tex.location=(-530,80)
        coord=tr.nodes.new('ShaderNodeTexCoord');coord.location=(-790,60)
        tr.links.new(coord.outputs['Object'],tex.inputs['Vector'])
        tex.inputs['Scale'].default_value=wear[0];tex.inputs['Detail'].default_value=4.
        bump=tr.nodes.new('ShaderNodeBump');bump.location=(-210,-260)
        bump.inputs['Strength'].default_value=.39;bump.inputs['Distance'].default_value=wear[1]
        tr.links.new(tex.outputs[0],bump.inputs['Height']);tr.links.new(bump.outputs[0],sh.inputs['Normal'])
        ramp=tr.nodes.new('ShaderNodeValToRGB');ramp.location=(-270,220)
        ramp.color_ramp.elements[0].position=.27;ramp.color_ramp.elements[1].position=.74
        ramp.color_ramp.elements[0].color=tuple(x*.31 for x in col)+(1.,)
        ramp.color_ramp.elements[1].color=tuple(min(x*1.45,1.) for x in col)+(1.,)
        tr.links.new(tex.outputs[0],ramp.inputs[0]);tr.links.new(ramp.outputs[0],sh.inputs[0])
    m.diffuse_color=(*col,1.)
    return m
def emit(name,col,watts,loc,typ='POINT',size=.3,aim=None):
    src=bpy.data.lights.new(name,typ)
    src.color=col;src.energy=watts
    if typ=='AREA':src.shape='DISK';src.size=size
    elif typ=='POINT':src.shadow_soft_size=size
    elif typ=='SUN':src.angle=size
    ob=obj(name,src);ob.location=loc
    if aim is not None:ob.rotation_euler=Vector(aim).to_track_quat('-Z','Y').to_euler()
    return ob
def world(sc,col,light):
    w=bpy.data.worlds.new('Atmosphere');sc.world=w;w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(*col,1.)
    w.node_tree.nodes['Background'].inputs[1].default_value=light
def curve(name,pts,r,mat):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=1;c.use_fill_caps=True
    s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for p,v in zip(s.points,pts):p.co=tuple(v)+(1.,)
    c.materials.append(mat)
    return obj(name,c)
def key(o,frame,pos,mat):
    o.location=pos
    q=Matrix(mat).to_quaternion()
    if q.dot(o.rotation_quaternion)<0:q.negate()
    o.rotation_mode='QUATERNION';o.rotation_quaternion=q
    for k in ['location','rotation_quaternion']:o.keyframe_insert(k,frame=frame)
def execute(sc,title,frames,preview=False,w=1920,samples=12):
    sc.render.resolution_x=w;sc.render.resolution_y=round(w*.45)
    sc.cycles.samples=samples
    folder=Path(('pre' if preview else 'frames')+('Island' if title=='Reef' else ''));folder.mkdir(exist_ok=True)
    if not preview:
        sc.frame_set(11);sc.render.filepath='//frames/'
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(title+'.blend').resolve()),compress=True)
    start=time.monotonic()
    for f in frames:
        path=folder/f'{f:04d}.png'
        if path.exists() and not preview:continue
        sc.frame_set(f);sc.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
        print('FRAME',f,round(time.monotonic()-start,2),flush=True)
