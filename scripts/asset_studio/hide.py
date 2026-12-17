"""Natural-grain leather with a wrapping plate pattern in metric space, no external images."""
import numpy as np

from texture_a019_study import RESOLUTION, save_image
from worsted import plain

TILE=.184


def lattice(rng,n):
    coords=np.arange(RESOLUTION,dtype=np.float32)*n/RESOLUTION
    i=coords.astype(np.int32)
    s=(coords-i).astype(np.float32)
    s=s*s*(3-2*s)
    values=rng.standard_normal((n,n),dtype=np.float32)
    row=values[:,i]*(1-s)+values[:,(i+1)%n]*s
    return row[i]*(1-s[:,None])+row[(i+1)%n]*s[:,None]


def cell_edges(rng):
    # Distances to the closest two nuclei meet on a grain valley. Wrap at the tile edge.
    nu,nv=102,139
    seeds=rng.uniform(.11,.89,size=(nv,nu,2)).astype(np.float32)
    axis=np.arange(RESOLUTION,dtype=np.float32)/RESOLUTION
    x=nu*axis[None,:]+.13*lattice(rng,63)+.064*lattice(rng,184)
    y=nv*axis[:,None]+.15*lattice(rng,77)+.053*lattice(rng,186)
    ix=np.floor(x).astype(np.int32)
    iy=np.floor(y).astype(np.int32)
    near=np.full((RESOLUTION,RESOLUTION),1e4,dtype=np.float32)
    far=near.copy()
    for v in (-1,0,1):
        for u in (-1,0,1):
            seed=seeds[(iy+v)%nv,(ix+u)%nu]
            delta=((x-ix-u-seed[...,0])**2 + (nu/nv*(y-iy-v-seed[...,1]))**2).astype(np.float32)
            far=np.minimum(far,np.maximum(near,delta))
            near=np.minimum(near,delta)
    return np.sqrt(far)-np.sqrt(near)


def full_grain(out):
    rng=np.random.default_rng(641)
    valley=np.exp(-(cell_edges(rng)/.102)**1.35)
    dye=.54*lattice(rng,7)+.36*lattice(rng,26)+.25*lattice(rng,48)
    pore=np.clip((lattice(rng,642)-.93)*.78,0,1)
    roll=lattice(rng,284)
    h=.000026*dye-.000057*valley-.000037*pore+.000009*roll
    step=2*TILE/RESOLUTION
    slopes=[(np.roll(h,1,axis=k)-np.roll(h,-1,axis=k))/step for k in (1,0)]
    normal=np.stack((*slopes,np.ones_like(h)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    tone=1+.048*dye-.095*valley-.091*pore+.015*roll
    tint=np.array([.477,.235,.109],dtype=np.float32)
    color=tone[...,None]*tint
    roughness=np.clip(.504+.069*valley+.023*dye+.029*roll+.048*pore,.34,.66)
    mat=plain("Chestnut / top grain",(.218,.059,.018),.51,.015)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value=.261
    shader.inputs["Coat Weight"].default_value=.029
    shader.inputs["Coat Roughness"].default_value=.403
    for row,(name,data) in enumerate((("Base Color",color),("Roughness",roughness),
                                       ("Normal",.5+.5*normal))):
        tex=tree.nodes.new("ShaderNodeTexImage")
        tex.location=(-825,450-row*320)
        tex.image=save_image("Chestnut_"+name.replace(" ",""),data,name!="Base Color",
                             output=out,pack=True)
        value=tex.outputs["Color"]
        if name=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.location=(-476,-185)
            bump.inputs["Strength"].default_value=.78
            tree.links.new(value,bump.inputs["Color"])
            value=bump.outputs["Normal"]
        tree.links.new(value,shader.inputs[name])
    return mat
