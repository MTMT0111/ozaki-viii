import bpy,math
import numpy as np
from mathutils import Vector
SUNDIR=Vector((-.257,1.,.122)).normalized()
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
