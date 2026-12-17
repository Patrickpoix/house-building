"""A two-sided atlas for sword-fern pinnae; no alpha cut-outs or photographs."""
from math import pi
import numpy as np
from texture_a019_study import RESOLUTION,save_image
from hide import lattice
from saddler import unit
from worsted import plain


def atlas(out):
    rng=np.random.default_rng(931)
    a=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    u=a[None,:]
    v=a[:,None]
    # Three stages of growth by two faces. Each island has an eight-pixel guard.
    band=(6*v).astype(int)
    back=band%2
    age=band//2
    y=(v*6-band-.5)/.462
    x=(u-.02)/.96
    t=np.abs(y)
    fold=.026*lattice(rng,31)
    var=.87*lattice(rng,12)+.62*lattice(rng,25)+.32*lattice(rng,82)
    speck=lattice(rng,463)
    p=14.*x-1.15*t+.21*x*t+.073*var+.38*(y>0)
    split=np.clip((t-.27)/.38,0.,1.)**1.1
    q=np.abs(p-np.floor(p+.5))-.212*split
    branch=np.exp(-(q/.064)**2)*np.clip(1.-t**4,0.,1.)
    mid=np.exp(-((y+fold*.18)/.053)**2)*(1.-.73*x)
    lit=np.maximum(mid,branch*.42)
    low=np.array([[.215,.395,.126],[.164,.331,.105],[.329,.496,.154]],np.float32)
    high=np.array([[.381,.515,.244],[.334,.483,.241],[.463,.573,.276]],np.float32)
    base=(1.-back[...,None])*low[age]+back[...,None]*high[age]
    color=base*(1.+.074*var+.038*speck+.066*x-.071*t)[...,None]
    color+=lit[...,None]*np.array([.129,.104,.055],np.float32)
    color+=np.maximum(t-.919,0.)[...,None]*np.array([.517,.283,.055],np.float32)
    rough=.504+.061*back+.044*var+.037*speck-.039*branch
    h=.018*var+.003*speck+(.088+.042*back)*mid+.036*branch
    dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k))/step for k,step in
           ((1,86./(RESOLUTION*.96)),(0,132./(RESOLUTION*.924)))]
    n=unit(np.stack((dx,dy,np.ones_like(h)),axis=-1))
    mat=plain("Fern / narrow blade",(.066,.167,.024),.54)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value=.277
    for j,(kind,data) in enumerate((("Base Color",color),("Roughness",rough),("Normal",n*.5+.5))):
        node=tree.nodes.new("ShaderNodeTexImage")
        node.location=(-851,488-351*j)
        node.image=save_image("Pinnae_"+kind.replace(" ",""),np.clip(data,0.,1.),
                              kind!="Base Color",output=out,pack=True)
        value=node.outputs["Color"]
        if kind=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.inputs["Strength"].default_value=.532
            bump.location=(-420,-234)
            tree.links.new(value,bump.inputs["Color"])
            value=bump.outputs["Normal"]
        tree.links.new(value,shader.inputs[kind])
    return mat
