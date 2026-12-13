"""Render surface radiance and aerosol over the moving Blender geometry. Preview with -p 1 72 144."""
from pathlib import Path
import sys,time,os,argparse,subprocess as sp
import numpy as np
from PIL import Image
import moderngl as gl
os.chdir(Path(__file__).resolve().parent)
fps=24
def file(s):return Path(s).read_text(encoding='utf8')
vs='#version 330\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*p-1.,0.,1.);}'
preamble='#version 330\nuniform sampler2D noiseTex;uniform vec2 R;uniform float T;out vec4 resultPixel;uniform vec2 J;uniform float gain;\n'
accumulate="""
void main(){
 vec2 u=(gl_FragCoord.xy+J-.5*R)/R.y;
 vec3 c=clamp(shot(u,T),vec3(.0),vec3(2.1));
 resultPixel=vec4(c*c,1.)*gain;
}
"""
def uniform(p,**values):
 for k,v in values.items():
  if k in p:p[k].value=v
def engine(w,h):
 ctx=gl.create_standalone_context()
 print("Breaker",ctx.info['GL_RENDERER'],w,h,flush=True)
 a=np.random.default_rng(291).integers(0,256,(256,256),dtype=np.uint8)
 tex=ctx.texture((256,256),2,np.stack([a,np.roll(a,(-17,-37),axis=(0,1))],axis=-1).tobytes())
 physical=ctx.texture((1920,864),4)
 physical.repeat_x=False;physical.repeat_y=False
 # Reuse Blender shape keys for a world-space position buffer in metres.
 with np.load('wave.npz') as data:
  keys=data['keys']
  ib=ctx.buffer(data['tri'].tobytes())
 vb=ctx.buffer(reserve=keys[0].nbytes)
 geo=ctx.program(vertex_shader=file('wave.vert'),fragment_shader='#version 330\nin vec3 pos;out vec4 hit;void main(){hit=vec4(pos,1.);}')
 geom=ctx.vertex_array(geo,[(vb,'3f','position')],ib)
 hit=ctx.texture((w,h),4,dtype='f4')
 hit.filter=gl.NEAREST,gl.NEAREST
 depth=ctx.framebuffer([hit],ctx.depth_renderbuffer((w,h)))
 uniform(geo,R=(w,h))
 p=ctx.program(vertex_shader=vs,fragment_shader=preamble+file('surf.glsl')+accumulate)
 v=ctx.vertex_array(p,[])
 uniform(p,R=(w,h),noiseTex=0,physical=1,worldPos=3)
 q=ctx.program(vertex_shader=vs,fragment_shader=preamble+file("print.glsl"))
 vq=ctx.vertex_array(q,[])
 uniform(q,R=(w,h),plate=2)
 acc=ctx.texture((w,h),4,dtype='f2')
 acc.repeat_x=False; acc.repeat_y=False
 layer=ctx.framebuffer([acc])
 buf=ctx.simple_framebuffer((w,h),components=4)
 ctx.blend_func=gl.ONE,gl.ONE
 def frame(f,n,shutter):
  t=(f-.5)/144
  k=t*24
  i=int(k)
  vb.write((keys[i]+(keys[i+1]-keys[i])*(k-i)).tobytes())
  uniform(geo,T=t)
  depth.use()
  depth.clear()
  ctx.enable(gl.DEPTH_TEST)
  geom.render()
  ctx.disable(gl.DEPTH_TEST)
  with Image.open(f'frames/{f:04d}.png') as im:
   physical.write(im.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
  physical.use(1)
  hit.use(3)
  tex.use(0)
  layer.use()
  layer.clear()
  ctx.enable(gl.BLEND)
  for j in range(n):
   # stratified subpixel integration, motion in world space
   x=(j+.5)/n-.5
   y=(((j*(3 if n==7 else 2 if n%2 else 3))%n)+.5)/n-.5
   uniform(p,J=(x,y),T=min(1.,max(0.,t+shutter*(((j*(n-1)+n//2)%n+.5)/n-.5)/(144))),gain=1/n)
   v.render(vertices=3)
  ctx.disable(gl.BLEND)
  acc.use(2);acc.build_mipmaps(max_level=6)
  buf.use()
  uniform(q,T=t)
  vq.render(vertices=3)
  return buf.read(components=3,alignment=1)
 return ctx,frame
def render(args):
 w=args.width;h=round(w*9/40)*2
 ctx,frame=engine(w,h)
 if args.preview:
  for moment in args.preview:
   s=time.perf_counter()
   rgb=frame(int(moment),args.aa or 2,0)
   Image.frombytes('RGB',(w,h),rgb).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save('finish_'+moment+'.jpg',quality=96)
   print(moment,round(time.perf_counter()-s,3),flush=True)
 else:
  n=144
  cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-vf','vflip,scale=1920:864:flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','15','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','barrel.mp4']
  writer=sp.Popen(cmd,stdin=sp.PIPE)
  s=time.perf_counter()
  for j in range(n):
   writer.stdin.write(frame(j+1,args.aa or 5,args.shutter))
   if j%24==0 or j==n-1:print('%d/%d %.2fs'%(j+1,n,time.perf_counter()-s),flush=True)
  writer.stdin.close()
  if writer.wait():raise RuntimeError('encode')
 ctx.release()
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('-w','--width',type=int,default=1920)
 parser.add_argument('-p','--preview',nargs='+')
 parser.add_argument('-a','--aa',type=int)
 parser.add_argument('--shutter',type=float,default=.42)
 args=parser.parse_args()
 render(args)
