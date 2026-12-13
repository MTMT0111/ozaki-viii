import bpy,math
import numpy as np
from mathutils import Vector
SUNDIR=Vector((-.107,1.,.317)).normalized()
def const(node,key,v):
    p=node.inputs[key]
    if isinstance(v,bpy.types.NodeSocket):
        node.id_data.links.new(v,p)
    else:p.default_value=v
class Nodes:
    def __init__(self,block):
        block.use_nodes=True
        self.tree=block.node_tree
        self.tree.nodes.clear()
    def node(self,kind,*args,**kw):
        nd=self.tree.nodes.new('ShaderNode'+kind)
        for k,a in enumerate(args):
            if a is not None:const(nd,k,a)
        for key,a in kw.items():const(nd,key,a)
        return nd
    def math(self,op,*args,clamp=False):
        n=self.node('Math');n.operation=op
        for k,a in enumerate(args):const(n,k,a)
        n.use_clamp=clamp
        return n.outputs[0]
    def vec(self,op,a,b):
        n=self.node('VectorMath');n.operation=op
        const(n,0,a);const(n,1,b)
        return n.outputs[1 if op=='DOT_PRODUCT' else 0]
    def split(self,p):return self.node('SeparateXYZ',p).outputs
    def mul(self,a,b):return self.math('MULTIPLY',a,b)
    def add(self,a,b):return self.math('ADD',a,b)
    def sub(self,a,b):return self.math('SUBTRACT',a,b)
    def mix(self,f,a,b):return self.node('MixRGB',f,a,b).outputs[0]
    def remap(self,x,a,b):return self.math('MULTIPLY',self.sub(x,a),1/(b-a),clamp=True)
    def noise(self,p,size,detail=3.,rough=.63,warp=.0):
        return self.node('TexNoise',Vector=p,Scale=size,Detail=detail,Roughness=rough,Distortion=warp).outputs[0]
    def arrange(self,last):
        visited={}
        def walk(n,i):
            if n in visited and visited[n]>=i:return
            visited[n]=i
            for s in n.inputs:
                for l in s.links:walk(l.from_node,i+1)
        walk(last,0);rows={}
        for n,i in visited.items():
            r=rows.get(i,0);rows[i]=r+1;n.location=(380-286*i,260-r*496)
def atmosphere(scene):
    w=bpy.data.worlds.new('Dusk  /  Blue Narrows')
    scene.world=w
    g=Nodes(w)
    ray=g.node('TexCoord').outputs['Generated']
    alt=g.split(ray)[2]
    dot=g.vec('DOT_PRODUCT',ray,SUNDIR)
    col=g.mix(g.remap(alt,-.18,.028),(.291,.45,.663,1),(.953,.496,.298,1))
    col=g.mix(g.remap(alt,.025,.41),col,(.247,.425,.738,1))
    col=g.mix(g.remap(alt,.19,.49),col,(.146,.322,.617,1))
    pos=g.vec('MULTIPLY',ray,(3.1,2.5,14.8))
    v=g.noise(pos,1.85,6,.68,.23)
    f=g.mul(g.remap(v,.455,.684),g.remap(alt,.92,.131))
    col=g.mix(f,col,g.mix(g.remap(v,.44,.625),(1.5,.72,.425,1),(.522,.483,.649,1)))
    glow=g.mul(g.math('POWER',g.math('MAXIMUM',dot,0.),12.), .54)
    glow=g.add(glow,g.mul(g.math('POWER',g.math('MAXIMUM',dot,0.),165.),2.57))
    glow=g.add(glow,g.mul(g.remap(dot,.99980,.99995),53.))
    col=g.vec('ADD',col,g.vec('MULTIPLY',glow,(1.,.565,.222)))
    lp=g.node('LightPath')
    sky=g.mix(lp.outputs['Is Camera Ray'],(.286,.37,.559,1),col)
    bg=g.node('Background',sky,g.mix(lp.outputs['Is Camera Ray'],(.72,)*4,(1.36,)*4))
    g.arrange(g.node('OutputWorld',bg.outputs[0]))
    sun=bpy.data.lights.new('Late Sun','SUN')
    sun.angle=.033;sun.color=(1.,.739,.493);sun.energy=4.7
    ob=bpy.data.objects.new('Late Sun',sun)
    scene.collection.objects.link(ob);ob.location=(0,0,48)
    ob.rotation_euler=(-SUNDIR).to_track_quat('-Z','Y').to_euler()
