"""Boucle cloth. Rasterize overlapping loops in one wrapped tile, then derive PBR maps."""
from math import pi
import numpy as np
from hide import lattice
from worsted import plain
from texture_a019_study import RESOLUTION,save_image
from saddler import unit

TILE=172.8


def boucle(out):
    rng=np.random.default_rng(1063)
    n=RESOLUTION
    step=TILE/n
    axis=np.arange(n,dtype=np.float32)/n
    u=axis[None,:]
    v=axis[:,None]
    yarn=np.sin(2*pi*216*u)*np.cos(2*pi*108*v)
    h=.087*yarn+.068*lattice(rng,218)
    # A clipped ellipse with its ends buried in the warp is a visible yarn loop.
    # Sparse second pass raises irregular clumps above the lower layer.
    grid=np.arange(-32,33,dtype=np.float32)
    for count,layer in ((71,.08),(62,.196)):
        for j in range(count):
            def sample(a,b):
                return rng.uniform(a,b,(count,1,1)).astype(np.float32)
            ax=(np.arange(count,dtype=np.float32)[:,None,None]+sample(.09,.91))*n/count
            ay=(j+sample(.12,.88))*n/count
            x=grid[None,None,:]+np.floor(ax)
            y=grid[None,:,None]+np.floor(ay)
            angle=sample(-1.,1.)+(-1)**j*.22
            dx=(x-ax)*step
            dy=(y-ay)*step
            s=dx*np.cos(angle)+dy*np.sin(angle)
            t=dy*np.cos(angle)-dx*np.sin(angle)
            major=sample(.79,1.59)
            minor=sample(.43,1.13)
            q=np.arctan2(t/minor,s/major)
            d=np.hypot(s/major,t/minor)-1.+.117*np.sin(3*q+angle)
            arch=.46*np.sqrt(np.maximum(0.,1.-(d/sample(.32,.58))**2))
            ridge=layer+arch+sample(-.16,.24)+.13*np.cos(q+angle)-.12*np.cos(q*2)
            mask=arch>0.
            index=np.nonzero(mask)
            np.maximum.at(h,((y[index[0],index[1],0]%n).astype(int),
                             (x[index[0],0,index[2]]%n).astype(int)),ridge[mask])
    fibre=lattice(rng,1307)
    dye=.47*lattice(rng,53)+.46*lattice(rng,182)+.27*fibre
    h=(4*h+sum(np.roll(h,j,axis=i) for i in (0,1) for j in (-1,1)))/8
    h+=.035*fibre
    dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k))/(2*step) for k in (1,0)]
    normal=unit(np.stack((dx,dy,np.ones_like(h)),axis=-1))
    tint=np.array([.718,.581,.405],np.float32)
    color=tint*(.84+.31*h+.086*dye+.04*yarn)[...,None]
    rough=np.clip(.825+.048*dye-.08*h,.57,.96)
    mat=plain("Flax / loop pile",(.448,.289,.14),.84,1.)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    shader.inputs["Sheen Tint"].default_value=(.159,.128,.103,1.)
    shader.inputs["Sheen Roughness"].default_value=.646
    for j,(kind,data) in enumerate((("Base Color",color),("Roughness",rough),("Normal",normal*.5+.5))):
        node=tree.nodes.new("ShaderNodeTexImage")
        node.location=(-851,488-351*j)
        node.image=save_image("Loop_"+kind.replace(" ",""),np.clip(data,0.,1.),
                              kind!="Base Color",output=out,pack=True)
        value=node.outputs["Color"]
        if kind=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.inputs["Strength"].default_value=.735
            bump.location=(-420,-234)
            tree.links.new(value,bump.inputs["Color"])
            value=bump.outputs["Normal"]
        tree.links.new(value,shader.inputs[kind])
    return mat
