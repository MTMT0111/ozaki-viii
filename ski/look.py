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
def atmosphere(scene):
    w=bpy.data.worlds.new('First light  /  68° north')
    scene.world=w
    g=Nodes(w)
    ray=g.node('TexCoord').outputs['Generated']
    alt=g.split(ray)[2]
    dot=g.vec('DOT_PRODUCT',ray,SUNDIR)
    col=g.mix(g.remap(alt,-.18,.028),(.184,.276,.59,1),(1.192,.302,.104,1))
    col=g.mix(g.remap(alt,.005,.172),col,(.364,.325,.596,1))
    col=g.mix(g.remap(alt,.19,.49),col,(.085,.239,.576,1))
    pos=g.vec('MULTIPLY',ray,(3.1,2.5,14.8))
    v=g.noise(pos,1.85,6,.68,.23)
    f=g.mul(g.remap(v,.455,.684),g.remap(alt,.49,.04))
    col=g.mix(f,col,g.mix(g.remap(v,.44,.625),(1.5,.72,.425,1),(.49,.262,.353,1)))
    glow=g.mul(g.math('POWER',g.math('MAXIMUM',dot,0.),12.),1.24)
    glow=g.add(glow,g.mul(g.math('POWER',g.math('MAXIMUM',dot,0.),165.),4.61))
    glow=g.add(glow,g.mul(g.remap(dot,.99980,.99993),53.))
    col=g.vec('ADD',col,g.vec('MULTIPLY',glow,(1.,.565,.222)))
    lp=g.node('LightPath')
    sky=g.mix(lp.outputs['Is Camera Ray'],(.193,.297,.625,1),col)
    bg=g.node('Background',sky,g.mix(lp.outputs['Is Camera Ray'],(.72,)*4,(1.36,)*4))
    g.arrange(g.node('OutputWorld',bg.outputs[0]))
    sun=bpy.data.lights.new('Alpenglow','SUN')
    sun.angle=.033;sun.color=(1.,.603,.341);sun.energy=4.7
    ob=bpy.data.objects.new('Alpenglow',sun)
    scene.collection.objects.link(ob);ob.location=(0,0,48)
    ob.rotation_euler=(-SUNDIR).to_track_quat('-Z','Y').to_euler()
def mat(name,kind):
    m=bpy.data.materials.new(name)
    g=Nodes(m)
    geo=g.node('NewGeometry')
    pos=geo.outputs['Position']
    dist=g.node('CameraData').outputs['View Distance']
    nd=g.split(geo.outputs['Normal'])[2]
    # Aerial extinction. Direct camera rays and glossy rays carry range dependent haze.
    if kind=='ocean':
        n=g.noise(g.vec('MULTIPLY',pos,(.34,.95,.61)),.137,4,.67)
        bump=g.node('Bump',Strength=.54,Distance=1.37,Height=n)
        ray=geo.outputs['Incoming']
        r=g.vec('MULTIPLY',ray,(1.,1.,0.))
        norm=g.node('VectorMath');norm.operation='NORMALIZE';const(norm,0,r)
        shine=g.vec('DOT_PRODUCT',norm.outputs[0],(.249,-.968,0.))
        glint=g.mul(g.math('POWER',g.math('MAXIMUM',shine,0.),130.),g.mul(g.remap(n,.455,.735),2.21))
        light=g.vec('MULTIPLY',glint,(1.,.472,.183))
        bs=g.node('BsdfPrincipled',**{'Base Color':(.005,.041,.114,1),'Metallic':.175,'Roughness':.159,'Normal':bump.outputs[0],'Emission Color':light,'Emission Strength':1.25})
    else:
        far=kind=='hills'
        low=g.noise(pos,.016 if far else .62,5,.658,.16)
        broken=g.noise(g.vec('MULTIPLY',pos,(.88,1.,2.6)),.137 if far else 4.44,4,.74,.026)
        cover=g.add(nd,g.add(g.mul(g.sub(low,.5),.69),g.mul(g.sub(broken,.5),.49)))
        snow=g.remap(cover,.615 if far else .545,.738 if far else .631)
        if far:
            high=g.split(pos)[2]
            snow=g.mul(snow,g.remap(g.add(high,g.mul(low,540.)),-1560.,-1122.))
        else:
            # Wind-pack is continuous on the skiable floor
            floor=g.node('Attribute');floor.attribute_name='windpack'
            snow=g.math('MAXIMUM',snow,floor.outputs['Fac'])
        rock=g.mix(g.remap(g.add(g.mul(broken,.59),g.mul(low,.41)),.287,.696),(.017,.014,.016,1),(.199,.167,.153,1))
        ice=g.mix(g.remap(low,.19,.77),(.55,.687,.874,1),(.902,.929,.949,1))
        base=g.mix(snow,rock,ice)
        if not far:
            fine=g.noise(pos,137.,1.6,.58)
            drift=g.noise(g.vec('MULTIPLY',pos,(1.6,.552,.98)),6.8,3,.643,.19)
            crag=g.node('Bump',Strength=.58,Distance=.088,Height=broken)
            frost=g.node('Bump',Strength=.33,Distance=.019,Height=drift)
            bump=g.node('Bump',Strength=.205,Distance=.0021,Height=fine,Normal=frost.outputs[0])
            norm=g.mix(snow,crag.outputs[0],bump.outputs[0])
            texture=g.mix(g.remap(g.add(g.mul(drift,.6),g.mul(fine,.4)),.32,.686),( .518,.623,.755,1),(1.2,1.17,1.15,1))
            base=g.vec('MULTIPLY',base,texture)
            bs=g.node('BsdfPrincipled',**{'Base Color':base,'Roughness':.61,'Normal':norm,'IOR':1.345,'Sheen Weight':.095})
        else:
            bs=g.node('BsdfPrincipled',**{'Base Color':base,'Roughness':.714})
    t=g.mul(dist,-.00012 if kind!='ocean' else -.000057)
    a=g.sub(1.,g.math('EXPONENT',t))
    dot=g.vec('DOT_PRODUCT',geo.outputs['Incoming'],tuple(-SUNDIR))
    glow=g.math('POWER',g.math('MAXIMUM',dot,0.),7.)
    haze=g.mix(glow,(.151,.218,.416,1),(.765,.294,.145,1))
    fog=g.node('Emission',haze,.947)
    out=g.node('MixShader',a,bs.outputs[0],fog.outputs[0])
    g.arrange(g.node('OutputMaterial',out.outputs[0]))
    return m
