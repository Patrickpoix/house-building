"""Real-scale textiles for Pinna H01. Fibre relief plus a separate acoustic fabric."""
from math import pi
import numpy as np

from texture_a019_study import RESOLUTION as N,save_image
from worsted import plain
from hide import lattice


def textiles(out):
    rng=np.random.default_rng(343)
    t=(np.arange(N,dtype=np.float32)+.5)/N
    u,v=t[None,:],t[:,None]
    for kind in ("Pile","Scrim"):
        cloud=.51*lattice(rng,14)+.45*lattice(rng,68)+.32*lattice(rng,214)
        fibre=rng.normal(0,1,(N,N)).astype(np.float32)
        if kind=="Pile":
            step=75./N
            nap=fibre+.62*np.roll(fibre,(1,2),axis=(0,1))+.31*np.roll(fibre,(2,4),axis=(0,1))
            tint=np.asarray((.183,.189,.197),np.float32)
            h=.014*cloud+.0091*nap
            dye=1+.131*nap+.061*cloud
            rough=.846-.036*nap+.023*cloud
        else:
            step=36./N
            cross=np.sin(2*pi*96*u)*np.sin(2*pi*96*v)
            knit=np.sin(2*pi*48*(u+v))*np.cos(2*pi*48*(u-v))
            tint=np.asarray((.142,.149,.142),np.float32)
            h=.024*cross+.018*knit+.003*cloud+.003*fibre
            dye=1+.19*cross+.22*knit+.046*fibre
            rough=.735-.083*cross+.03*fibre
        x,y=[(np.roll(h,1,k)-np.roll(h,-1,k))/(2*step) for k in (1,0)]
        n=np.stack((x,y,np.ones_like(x)),axis=-1)
        n/=np.linalg.norm(n,axis=-1,keepdims=True)
        mat=plain(kind,(.035,.037,.042),.85,1)
        tree=mat.node_tree
        shader=tree.nodes["Principled BSDF"]
        s=.118 if kind=="Pile" else .041
        shader.inputs["Sheen Tint"].default_value=(s,s,s,1)
        for j,(channel,data) in enumerate((("Base Color",tint*dye[...,None]),("Roughness",rough),
                                            ("Normal",n*.5+.5))):
            node=tree.nodes.new("ShaderNodeTexImage")
            node.location=(-810,422-330*j)
            node.image=save_image(kind+"_"+channel.replace(" ",""),np.clip(data,0,1),
                                  channel!="Base Color",output=out,pack=True)
            source=node.outputs["Color"]
            if channel=="Normal":
                bump=tree.nodes.new("ShaderNodeNormalMap")
                bump.location=(-376,-250)
                tree.links.new(source,bump.inputs["Color"])
                source=bump.outputs["Normal"]
            tree.links.new(source,shader.inputs[channel])
        yield mat
