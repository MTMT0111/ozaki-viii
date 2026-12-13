"""Freeride pair. Metres, local +Y to the shovel, running surface at Z=0."""
import bpy
from math import cos,sin,pi,sqrt
from random import Random

def stock(name,color,metal=0.,rough=.37,coat=0.):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(*color,1.)
    sh.inputs['Roughness'].default_value=rough
    sh.inputs['Metallic'].default_value=metal
    sh.inputs['Coat Weight'].default_value=coat
    sh.inputs['Coat Roughness'].default_value=.23
    m.diffuse_color=(*color,1.)
    return m

def deck(side):
    mat=stock('Clearcoat • woven carbon and signal orange',(.025,.031,.043),.115,.31,.24)
    tree=mat.node_tree
    def new(name,x,y):
        n=tree.nodes.new('ShaderNode'+name)
        n.location=(x,y)
        return n
    def link(v,n,i):
        if isinstance(v,(tuple,int,float)): n.inputs[i].default_value=v
        else:tree.links.new(v,n.inputs[i])
    sh=tree.nodes.get('Principled BSDF')
    sh.location=(0,180)
    tree.nodes.get('Material Output').location=(275,180)
    p=new('TexCoord',-1480,330).outputs['Object']
    # A bias-cut laminate and a small, high-visibility flash on the uphill edge.
    axis=new('VectorMath',-1260,360);axis.operation='DOT_PRODUCT'
    link(p,axis,0);link((.866*side,1.,0.),axis,1)
    palette=new('ValToRGB',-1000,360)
    link(axis.outputs['Value'],palette,0)
    ramp=palette.color_ramp
    ramp.interpolation='CONSTANT'
    dark=(.013,.019,.03,1.); ivory=(.84,.805,.685,1.)
    blaze=(1.,.114,.009,1.); ash=(.065,.087,.117,1.)
    ramp.elements[0].color=dark
    ramp.elements[1].color=blaze
    for k,c in [(.422,ash),(.435,dark),(.543,blaze),(.55,dark),
                (.565,blaze),(.571,dark),(.674,ash),(.677,dark),
                (.735,ivory),(.757,dark),(.816,blaze),(.842,dark),
                (.85,blaze),(.92,(1.,.178,.009,1.))]:
        ramp.elements.new(k).color=c
    weave=new('TexChecker',-974,45)
    skew=new('VectorRotate',-1260,30);skew.rotation_type='Z_AXIS'
    link(p,skew,'Vector');link(.775,skew,'Angle')
    link(skew.outputs[0],weave,0)
    link((.52,.58,.64,1.),weave,1);link((1.,1.,1.,1.),weave,2)
    link(336.,weave,'Scale')
    tint=new('MixRGB',-563,310);tint.blend_type='MULTIPLY'
    link(.48,tint,0);link(palette.outputs[0],tint,1);link(weave.outputs[0],tint,2)
    link(tint.outputs[0],sh,'Base Color')
    stretch=new('VectorMath',-1190,-320);stretch.operation='MULTIPLY'
    link(p,stretch,0);link((21.,1.15,1.),stretch,1)
    wear=new('TexNoise',-938,-320);link(stretch.outputs[0],wear,0)
    link(25.,wear,'Scale');link(2.,wear,'Detail')
    scratch=new('Bump',-498,-345)
    link(.31,scratch,'Strength');link(.00024,scratch,'Distance')
    link(wear.outputs[0],scratch,'Height');link(scratch.outputs[0],sh,'Normal')
    return mat

def mesh(name,verts,faces,materials,idx=None,parent=None,smooth=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    for m in materials:data.materials.append(m)
    for i,f in enumerate(data.polygons):
        if idx is not None:f.material_index=idx[i]
        f.use_smooth=smooth
    data.update()
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    if parent is not None:ob.parent=parent
    return ob

def camber(y):
    return .118*(max(0.,y-.72)/.37)**2+.029*(max(0.,-y-.58)/.22)**2

def width(y):
    h=min(.081,.052+.029*(y/.95)**2)
    k=max(0.,(y-.98)/.11,(-y-.746)/.054)
    return h*sqrt(max(.00018,1.-k*k))

def make_ski(side):
    name=('Port' if side==-1 else 'Starboard')+' • 189'
    rail=stock('Honed edge',(.48,.51,.53),.85,.222)
    base=stock('Sintered polyethylene',(.013,.016,.019),0.,.41)
    amber=stock('ABS sidewall',(1.,.133,.011),.12,.36)
    boot=stock('Black anodized binding',(.026,.033,.042),.45,.335)
    alloy=stock('Anodized heel track',(.161,.179,.203),.69,.3)
    ice=stock('Powder on the shovel',(.885,.934,.978),0.,.67)
    ys=[-.8+.054*(1.-cos(i*pi/36)) for i in range(18)]
    ys+=[-.746+(1.726*i/173) for i in range(174)]
    ys+=[.98+.11*sin(i*pi/64) for i in range(1,33)]
    verts=[];faces=[];idx=[]
    for i,y in enumerate(ys):
        h=width(y);z=camber(y)
        margin=min(.002,h*.12)
        # Loop around the profile. Base, steel edge, ABS, laminate and topsheet.
        ring=[(-h,0.),(-h+margin,0.),(h-margin,0.),(h,0.),
              (h,.002),(h,.0086),(h-.4*margin,.0112),(h-margin,.013),
              (-h+margin,.013),(-h+.4*margin,.0112),(-h,.0086),(-h,.002)]
        verts.extend((x,y,z+f) for x,f in ring)
        if i:
            for j,m in enumerate([1,0,1,1,2,3,3,4,3,3,2,1]):
                a=(i-1)*12+j;b=(i-1)*12+(j+1)%12
                faces.append((a,a+12,b+12,b));idx.append(m)
    faces.extend([tuple(range(12)),tuple(reversed(range(len(verts)-12,len(verts))))]);idx.extend([3,3])
    ski=mesh(name,verts,faces,[base,rail,amber,boot,deck(side)],idx,smooth=True)
    for e in ski.data.edges:
        if abs(e.vertices[1]-e.vertices[0])==12:e.use_edge_sharp=True
    # Grip plate, adjustment rails and binding wings.
    def block(label,x,y,z,w,d,h,m,r=.002,a=0.):
        v=[]
        for k in [-1,1]:
            for u,t in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                u*=w*.5;t*=d*.5
                v.append((x+u*cos(a)-t*sin(a),y+t*cos(a)+u*sin(a),z+k*h*.5))
        f=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        ob=mesh(label,v,f,[m],parent=ski)
        bevel=ob.modifiers.new('Chamfer','BEVEL');bevel.width=r;bevel.segments=3
        ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    block('Footplate',0,.02,.017,.073,.461,.009,base)
    for k in [-1,1]:
        block('Track',k*.026,.02,.023,.008,.416,.005,alloy)
        for y in [-.18,.20]:
            block('Slider lock',k*.026,y,.026,.008,.018,.004,rail)
        block('Wing',k*.031,.167,.045,.027,.081,.041,boot,.007,-k*.183)
        block('Toe spring',k*.029,.174,.051,.029,.047,.014,alloy,.004,-k*.183)
        block('Brake arm',k*.052,-.13,.037,.007,.142,.007,rail)
        block('Brake pad',k*.052,-.187,.032,.013,.055,.015,boot,.003)
    block('Toe frame',0,.208,.041,.064,.09,.041,boot,.008)
    block('Toe wedge',0,.193,.056,.053,.049,.024,alloy,.005)
    block('Toe indicator',0,.208,.069,.019,.007,.003,amber,.001)
    block('Heel spring',0,-.148,.044,.066,.082,.052,boot,.008)
    block('Heel cap',0,-.163,.073,.048,.064,.023,alloy,.005)
    # Tiny crystals on the lacquer, baked to geometry so they retain parallax.
    rng=Random(1428+side)
    v=[];faces=[]
    for i in range(67):
        y0=rng.uniform(.248,1.075)
        x0=width(y0)*rng.choice((-1.,1.))*(1.-rng.random()**2)
        for j in range(rng.randint(1,10)):
            x=rng.gauss(x0,.005);y=rng.gauss(y0,.008)
            r=rng.uniform(.0006,.0033)
            if y>1.08 or abs(x)>width(y)-.006:continue
            b=len(v)
            for k in range(6):
                a=k*pi/3.+rng.random()*.25
                q=x+cos(a)*r;u=y+sin(a)*r
                v.append((q,u,camber(u)+.01272))
                faces.append((b+k,b+(k+1)%6,b+6))
            v.append((x,y,camber(y)+.013+r*.88))
    mesh('Spindrift',v,faces,[ice],parent=ski)
    return ski
