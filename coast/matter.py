import bpy
from light import Nodes,const,SUNDIR
def mist(g,color):
    geo=g.node('NewGeometry')
    dist=g.node('CameraData').outputs['View Distance']
    elevation=g.split(geo.outputs['Position'])[2]
    t=g.mul(g.math('MAXIMUM',g.sub(dist,5.),0.),g.add(-.00141,g.mul(-.0019,g.remap(elevation,32.,0.))))
    density=g.sub(1.,g.math('EXPONENT',t))
    dot=g.vec('DOT_PRODUCT',geo.outputs['Incoming'],tuple(-SUNDIR))
    sun=g.math('POWER',g.math('MAXIMUM',dot,0.),7.)
    haze=g.mix(sun,(.128,.212,.412,1.),(.944,.584,.383,1.))
    haze=g.mix(g.remap(dist,775.,4790.),haze,(.467,.473,.562,1.))
    fog=g.node('Emission',haze,.862)
    both=g.node('MixShader',density,color,fog.outputs[0])
    g.arrange(g.node('OutputMaterial',both.outputs[0]))
def limestone():
    mat=bpy.data.materials.new('Jurassic limestone • iron ore seams')
    g=Nodes(mat);p=g.node('NewGeometry')
    loc=p.outputs['Position']
    z=g.split(loc)[2]
    grain=g.noise(loc,1.71,6,.69,.053)
    shale=g.noise(g.vec('MULTIPLY',loc,(.232,.47,2.37)),.57,5,.689,.12)
    mottled=g.noise(g.vec('MULTIPLY',loc,(.41,.38,.16)),.23,4,.642,.23)
    fault=g.noise(g.vec('MULTIPLY',loc,(1.6,1.6,.223)),1.35,4,.713,.19)
    fine=g.noise(loc,48.,2.13,.67)
    crag=g.add(g.mul(.34,mottled),g.add(g.mul(.34,grain),g.add(g.mul(.189,shale),g.mul(.131,fault))))
    clay=g.mix(g.remap(crag,.397,.563),(.022,.019,.022,1.),(.474,.314,.186,1.))
    fissure=g.mul(g.remap(shale,.54,.594),g.remap(shale,.64,.604))
    clay=g.mix(g.mul(fissure,.612),clay,(.084,.037,.019,1))
    dust=g.remap(g.add(g.split(p.outputs['Normal'])[2],g.mul(grain,.65)),1.11,1.27)
    clay=g.mix(g.mul(dust,.44),clay,(.429,.314,.229,1))
    clay=g.vec('MULTIPLY',clay,g.add(.396,g.mul(fine,1.19)))
    wet=g.remap(g.add(z,g.mul(grain,4.)),9.,4.)
    clay=g.mix(wet,clay,g.vec('MULTIPLY',clay,(.35,.427,.591)))
    nib=g.node('Bump',Strength=.64,Distance=.198,Height=grain)
    flake=g.node('Bump',Strength=.35,Distance=.032,Height=fine,Normal=nib.outputs[0])
    sheen=g.node('BsdfPrincipled',**{'Base Color':clay,'Roughness':g.sub(.724,g.mul(.365,wet)),'Normal':flake.outputs[0]})
    mist(g,sheen.outputs[0]);return mat
def sea():
    mat=bpy.data.materials.new('Cobalt • refracted shelf and streaming wash')
    g=Nodes(mat)
    geo=g.node('NewGeometry')
    world=geo.outputs['Position']
    offset=g.node('CombineXYZ')
    for i,v in enumerate([.318,-1.209,.186]):
        offset.inputs[i].default_value=0.;offset.inputs[i].keyframe_insert('default_value',frame=0)
        offset.inputs[i].default_value=v*7.5;offset.inputs[i].keyframe_insert('default_value',frame=180)
    drift=g.vec('ADD',world,offset.outputs[0])
    a=g.node('Attribute');a.attribute_name='coast'
    distance=a.outputs['Fac']
    # Shoaling, dissolved foam and small-scale wavelets are advected at separate speeds
    surge=g.noise(drift,.258,5,.67,.286)
    current=g.vec('ADD',world,g.vec('MULTIPLY',offset.outputs[0],(-.39,.43,.28)))
    swell=g.noise(g.vec('MULTIPLY',current,(.673,1.33,1.5)),.473,4,.62,.163)
    ripple=g.noise(drift,2.1,4.,.58,.36)
    lace=g.noise(g.vec('MULTIPLY',current,(3.65,2.12,1.)),1.53,4.,.67,.197)
    d=g.add(distance,g.add(g.mul(g.sub(surge,.5),21.6),g.mul(g.sub(swell,.5),8.65)))
    shelf=g.remap(d,55.,6.)
    vertical=g.remap(g.split(world)[2],-.96,1.12)
    c=g.mix(g.mul(g.mul(shelf,shelf),g.add(.36,g.mul(surge,1.004))),(.003,.027,.121,1.),(.009,.151,.384,1.))
    c=g.vec('MULTIPLY',c,g.add(.455,g.add(g.mul(vertical,.571),g.mul(swell,.418))))
    steep=g.remap(g.split(geo.outputs['Normal'])[2],1.,.883)
    foam=g.add(g.mul(g.remap(d,17.,.61),.59),g.add(g.mul(.221,vertical),g.mul(.153,steep)))
    foam=g.add(foam,g.add(g.mul(.44,lace),g.mul(.662,ripple)))
    density=g.remap(foam,1.073,1.379)
    c=g.mix(density,c,g.mix(surge,(.567,.692,.844,1.),(1.,1.,1.,1.)))
    b=g.node('Bump',Strength=.63,Distance=.078,Height=ripple)
    b2=g.node('Bump',Strength=.22,Distance=.041,Height=lace,Normal=b.outputs[0])
    water=g.node('BsdfPrincipled',**{'Base Color':c,'Roughness':g.add(.208,g.mul(.465,density)),'Normal':b2.outputs[0],'IOR':1.341,'Emission Color':c,'Emission Strength':.196})
    mist(g,water.outputs[0]);return mat
