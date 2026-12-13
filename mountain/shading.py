import bpy,math
import numpy as np
from mathutils import Vector
SUNDIR=Vector((.826,-.226,.515)).normalized()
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

def sky(sc):
    w=bpy.data.worlds.new('Stratosphere • 8,200 m')
    sc.world=w
    g=Nodes(w)
    ray=g.node('TexCoord').outputs['Generated']
    h=g.split(ray)[2]
    d=g.math('MAXIMUM',g.vec('DOT_PRODUCT',ray,SUNDIR),0.)
    a=g.mix(g.remap(h,-.084,.046),(.847,1.,1.5,1.),(.317,.557,.952,1.))
    a=g.mix(g.remap(h,.04,.325),a,(.012,.083,.237,1.))
    a=g.mix(g.remap(h,.313,.71),a,(.00236,.0163,.075,1.))
    wind=g.vec('MULTIPLY',ray,(1.05,3.25,13.45))
    cloud=g.noise(wind,3.15,5,.647,.17)
    f=g.mul(g.remap(cloud,.457,.782),g.remap(h,.63,-.02))
    a=g.mix(f,a,(.856,1.,1.26,1.))
    glow=g.add(g.mul(g.math('POWER',d,8.),.528),g.mul(g.math('POWER',d,135.),1.182))
    glow=g.add(glow,g.mul(g.remap(d,.999841,.99996),42.))
    a=g.vec('ADD',a,g.vec('MULTIPLY',glow,(1.,.917,.822)))
    env=g.mix(g.node('LightPath').outputs['Is Camera Ray'],(.122,.236,.484,1.),a)
    bg=g.node('Background',env,.831)
    g.arrange(g.node('OutputWorld',bg.outputs[0]))
    sun=bpy.data.lights.new('Lhotse wall','SUN')
    sun.angle=.021;sun.color=(1.,.89,.774);sun.energy=5.66
    ob=bpy.data.objects.new('Lhotse wall',sun)
    bpy.context.collection.objects.link(ob)
    ob.rotation_euler=(-SUNDIR).to_track_quat('-Z','Y').to_euler()
def ground():
    m=bpy.data.materials.new('Wind crust • snow over schist')
    g=Nodes(m)
    geo=g.node('NewGeometry')
    pos=geo.outputs['Position']
    dist=g.node('CameraData').outputs['View Distance']
    nd=g.split(geo.outputs['Normal'])[2]
    low=g.noise(pos,.69,6,.64,.18)
    band=g.noise(g.vec('MULTIPLY',pos,(2.,1.47,5.)),1.56,5,.634)
    scree=g.noise(g.vec('MULTIPLY',pos,(.05,.093,.13)),1.25,4,.66)
    v=g.add(g.mul(band,.57),g.mul(scree,.43))
    face=g.add(nd,g.add(g.mul(g.sub(scree,.5),1.13),g.mul(g.sub(low,.5),.49)))
    snow=g.remap(face,.624,.739)
    pack=g.node('Attribute');pack.attribute_name='pack'
    snow=g.math('MAXIMUM',snow,pack.outputs['Fac'])
    shale=g.mix(g.remap(v,.396,.603),(.008,.009,.017,1),(.138,.117,.112,1))
    crust=g.mix(g.remap(low,.211,.714),(.353,.526,.783,1),(.946,.98,1.,1))
    base=g.mix(snow,shale,crust)
    ice=g.noise(pos,123.,2,.643,.17)
    drifts=g.noise(g.vec('MULTIPLY',pos,(.87,1.5,1.64)),20.,3,.634,.178)
    cracked=g.node('Bump',Strength=.788,Distance=.182,Height=band)
    frost=g.node('Bump',Strength=.412,Distance=.024,Height=drifts)
    bump=g.node('Bump',Strength=.286,Distance=.0036,Height=ice,Normal=frost.outputs[0])
    normal=g.mix(snow,cracked.outputs[0],bump.outputs[0])
    strata=g.noise(g.vec('MULTIPLY',pos,(.089,.059,.134)),.92,4,.643,.331)
    fractured=g.node('Bump',Strength=.671,Distance=5.8,Height=strata)
    mf=g.remap(dist,22.,191.)
    normal=g.mix(mf,normal,fractured.outputs[0])
    base=g.vec('MULTIPLY',base,g.add(.38,g.mul(1.16,strata)))
    base=g.vec('MULTIPLY',base,g.add(.518,g.add(g.mul(.516,ice),g.mul(.426,drifts))))
    bs=g.node('BsdfPrincipled',**{'Base Color':base,'Roughness':.617,'Normal':normal,'IOR':1.351,'Sheen Weight':.066})
    # Lateral haze, with clouds gathering in low canyons
    t=g.mul(dist,-.000106)
    f=g.sub(1.,g.math('EXPONENT',t))
    low=g.remap(g.split(pos)[2],-1071.,-2210.)
    p=g.vec('MULTIPLY',pos,(.00075,.00086,.0027))
    haze=g.mul(low,g.remap(g.noise(p,1.,5,.652,.313),.339,.62))
    f=g.add(f,g.mul(g.mul(.47,haze),g.sub(1.,f)))
    dot=g.vec('DOT_PRODUCT',geo.outputs['Incoming'],tuple(-SUNDIR))
    glow=g.math('POWER',g.math('MAXIMUM',dot,0.),7.)
    mist=g.mix(g.add(glow,g.mul(.64,haze)),(.264,.384,.617,1.),(.911,.966,1.,1.))
    fog=g.node('Emission',mist,1.02)
    out=g.node('MixShader',f,bs.outputs[0],fog.outputs[0])
    g.arrange(g.node('OutputMaterial',out.outputs[0]))
    return m
def stock(label,col,metal=.0,r=.52,emit=.0):
    m=bpy.data.materials.new(label);m.use_nodes=True
    s=m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value=(*col,1.)
    s.inputs['Metallic'].default_value=metal;s.inputs['Roughness'].default_value=r
    s.inputs['Emission Color'].default_value=(*col,1.);s.inputs['Emission Strength'].default_value=emit
    return m
