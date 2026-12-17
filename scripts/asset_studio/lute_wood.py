"""Quartered tonewood with periodic lengthwise pores and crossing ribbons."""
import numpy as np
from texture_a019_study import RESOLUTION,save_image
from hide import lattice
from worsted import plain
from saddler import unit

SPAN=311.
WIDTH=138.


def strips(rng,nx,ny):
    # Wrap both axes for use on the bent sides.
    u=np.arange(RESOLUTION,dtype=np.float32)/RESOLUTION
    def lerp(a,y):
        i=y.astype(np.int32)
        t=y-i
        return a[:,i]*(1-t)+a[:,(i+1)%a.shape[1]]*t
    seeds=rng.standard_normal((ny,nx),dtype=np.float32)
    return lerp(lerp(seeds,u*nx).T,u*ny).T


def tonewood(out):
    rng=np.random.default_rng(3931)
    axis=np.arange(RESOLUTION,dtype=np.float32)/RESOLUTION
    u=axis[None,:]
    v=axis[:,None]
    wave=lattice(rng,4)
    ring=2*np.pi*(83*v+2.24*wave+.49*lattice(rng,12)+.097*strips(rng,15,63)
                  +.82*strips(rng,3,17))
    latewood=(.5+.5*np.cos(ring))**5
    cloud=.81*strips(rng,4,23)+.34*strips(rng,8,110)
    grain=strips(rng,36,1024)
    pores=np.clip((strips(rng,235,1321)-1.09)*1.4,0,1)
    curl=np.sin(2*np.pi*(22*u+2*v+.57*lattice(rng,7)+.18*lattice(rng,21)))
    figure=.48*np.sin(2*np.pi*(39*u+v+.52*lattice(rng,8)))+.52*curl
    variation=(1.+.126*cloud-.147*latewood-.28*pores+.079*grain+.138*figure
               +.061*wave+.037*strips(rng,319,1388))
    tint=np.array([.551,.282,.133],np.float32)
    color=variation[...,None]*tint
    rough=.418+.037*cloud+.031*latewood-.054*figure+.088*pores
    h=.0078*grain-.027*pores+.018*figure-.009*latewood
    dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k))*RESOLUTION/(2*d) for k,d in ((1,SPAN),(0,WIDTH))]
    normal=unit(np.stack((dx,dy,np.ones_like(h)),axis=-1))
    wood=plain("Ribbon / bookmatch",(.395,.121,.035),.4)
    tree=wood.node_tree
    shader=tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value=.138
    shader.inputs["Coat Roughness"].default_value=.253
    for j,(kind,data) in enumerate((("Base Color",color),("Roughness",rough),("Normal",normal*.5+.5))):
        node=tree.nodes.new("ShaderNodeTexImage")
        node.location=(-851,488-351*j)
        node.image=save_image("Ribbon_"+kind.replace(" ",""),np.clip(data,0.,1.),
                              kind!="Base Color",output=out,pack=True)
        value=node.outputs["Color"]
        if kind=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.inputs["Strength"].default_value=.72
            bump.location=(-420,-234)
            tree.links.new(value,bump.inputs["Color"])
            value=bump.outputs["Normal"]
        tree.links.new(value,shader.inputs[kind])
    dark=wood.copy()
    dark.name="Smoked / fingerboard"
    ebony=variation[...,None]*np.array([.212,.135,.097],np.float32)
    for node in dark.node_tree.nodes:
        if node.type=="TEX_IMAGE" and node.image.name.startswith("Ribbon_Base"):
            node.image=save_image("Smoked_BaseColor",np.clip(ebony,0.,1.),False,
                                  output=out,pack=True)
    dark.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.023
    return wood,dark
