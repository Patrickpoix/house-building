"""Petal epidermis with fan veins and separate lip pigmentation; original textures."""
from pathlib import Path
import sys
import numpy as np

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from texture_a019_study import RESOLUTION as N,save_image
from worsted import plain
from hide import lattice


def petal_set(out):
    rng=np.random.default_rng(8673)
    p=(np.arange(N,dtype=np.float32)+.5)/N
    u=(2*p-1)[None,:]
    t=p[:,None]
    grain=.38*lattice(rng,48)+.37*lattice(rng,173)+.29*lattice(rng,608)
    pore=rng.normal(0,1,(N,N)).astype(np.float32)
    spread=(.79+.18*np.sin(np.pi*t)+.075*t)*u
    fan=spread+.032*np.sin(13*spread+2*t)*np.sin(t*np.pi)
    strand=np.cos(fan*21.99+np.sin(15*fan+11*t)*.303)
    vein=np.exp(-((1-strand)*17)**1.2)
    network=np.exp(-((1-np.cos(fan*98+.49*np.sin(41*t+19*u)+.042*grain))*3.3)**1.2)
    rib=np.exp(-(u/(.048-.029*t))**2)*(1-t**3)
    height=(.064*vein+.014*network+.107*rib)*(1-.64*t)+.0051*grain+.0028*pore
    y,x=np.gradient(height,42/N,38/N)
    normal=np.stack((-x,-y,np.ones_like(x)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    rough=np.clip(.518+.021*grain+.035*pore-.046*vein-.054*rib,.36,.65)
    # White perianth is warm at insertion, cooler at the outer edge.
    field=np.clip(.5*vein+.85*rib+.17*network,0,1)*(1-t*.66)
    root=np.exp(-(t/.292)**2)
    milk=np.array((.923,.913,.873),np.float32)+np.array((.031,.035,.068),np.float32)*t[...,None]
    skin=milk-np.array((.08,.049,.14),np.float32)*(root+.32*field)[...,None]
    skin*=1.+(.0065*grain+.0076*pore-.014*network)[...,None]
    cream=np.array((.954,.912,.789),np.float32)
    edge=np.clip(1.69*np.abs(u)**7+.65*root+.19*(1-t)+.071*grain,0,1)
    gold=cream+edge[...,None]*np.array((.031,-.287,-.713),np.float32)
    # Speckling near the callus stays off the outer white segments.
    pattern=np.zeros((N,N),np.float32)
    for i in range(37):
        a,b=rng.uniform(-.83,.83),rng.uniform(.10,.52)
        radius=rng.uniform(.014,.038)
        tx,ty=int((a+1)*N*.5),int(b*N)
        sl=slice(ty-53,ty+53),slice(tx-53,tx+53)
        d=((u[:,sl[1]]-a)/radius)**2+((t[sl[0]]-b)/(.69*radius))**2
        pattern[sl]=np.maximum(pattern[sl],np.clip(3.4*(1.-d),0,1))
    gold=gold*(1-pattern[...,None])+pattern[...,None]*np.array((.49,.138,.062),np.float32)
    maps={}
    for name,value in (("Ivory",skin),("Nectar",gold),("Roughness",rough),("Normal",.5+.5*normal)):
        maps[name]=save_image("Lepal_"+name,np.clip(value,0,1),
                              name in ("Roughness","Normal"),output=out,pack=True)
    def material(name):
        m=plain(name,(.837,.795,.685),.53)
        tree=m.node_tree
        bs=tree.nodes["Principled BSDF"]
        bs.inputs["IOR"].default_value=1.435
        for j,channel in enumerate(("Base Color","Roughness","Normal")):
            tex=tree.nodes.new("ShaderNodeTexImage")
            tex.image=maps[name if channel=="Base Color" else channel]
            tex.extension="EXTEND"
            tex.location=(-820,440-j*317)
            y=tex.outputs["Color"]
            if channel=="Normal":
                bump=tree.nodes.new("ShaderNodeNormalMap")
                bump.location=(-433,-211)
                bump.inputs["Strength"].default_value=.69
                tree.links.new(y,bump.inputs["Color"])
                y=bump.outputs["Normal"]
            tree.links.new(y,bs.inputs[channel])
        return m
    # Mint unopened buds darken along the three joined sepal margins.
    seam=np.exp(-np.sin(3*np.pi*(.5*u+.5)+.24*np.sin(4*t))**2*66.)
    tint=np.clip(.15+.76*t-.22*seam+.018*grain+.011*pore,0,1)
    base=np.array([.407,.523,.224],np.float32)
    tip=np.array([.886,.872,.682],np.float32)
    bud=plain("Bud / celadon",(.401,.546,.22),.527)
    tree=bud.node_tree
    node=tree.nodes.new("ShaderNodeTexImage")
    node.image=save_image("Lepal_Bud",base+(tip-base)*tint[...,None],False,output=out,pack=True)
    node.location=(-536,283)
    tree.links.new(node.outputs["Color"],tree.nodes["Principled BSDF"].inputs["Base Color"])
    return dict(white=material("Ivory"),lip=material("Nectar"),
                wax=plain("Porcelain column",(.84,.781,.632),.35),
                yellow=plain("Ochre tips",(.969,.482,.021),.463),
                green=plain("Flower spike",(.087,.143,.042),.53),
                bract=plain("Bract",(.234,.311,.104),.594),
                bud=bud)
