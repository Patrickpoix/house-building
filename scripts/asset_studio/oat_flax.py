"""Oat flax open plain weave on a slightly flared reading shade, original mm geometry."""
from math import pi,sin,cos
import numpy as np
from ocellus import Batch
from lune import surface
from hide import lattice
from lute_wood import strips
from texture_a019_study import save_image
from camera_finish import material
from worsted import plain
N_WARP=430
N_WEFT=120
TOP=327.0
BOTTOM=181.0
R_TOP=76.7
R_BOTTOM=99.1
def radius(v):
    return R_BOTTOM+(R_TOP-R_BOTTOM)*v+.96*np.sin(pi*v)+.36*np.sin(2*pi*v)
def canvas(theta,v,offset=0.0):
    R=radius(v)+offset+.20*np.sin(3*theta+.9*v)*np.sin(pi*v)
    return np.stack((R*np.cos(theta),R*np.sin(theta),BOTTOM+(TOP-BOTTOM)*v+.21*np.sin(2*theta+.4)*np.sin(pi*v)),axis=-1)
def blonde_ash(out):
    rng=np.random.default_rng(573);n=2048;d=(np.arange(n,dtype=np.float32)+.5)/n;u=d[None,:];v=d[:,None]
    broad=lattice(rng,26);noise=lattice(rng,498);fine=strips(rng,260,505);a=19*u+1.1*np.sin(pi*v)+.19*np.sin(4*pi*v+.6)+.19*broad
    ring=np.exp(-((a%1.-.157)/.125)**2);elong=np.maximum(0.,np.cos(2*pi*(296*u+.2*fine+.023*np.sin(v*35))))**8
    pores=ring*elong*np.clip(.73+.24*noise,0,1);tone=1.+.042*broad+.054*fine-.099*ring-.058*pores
    long=material(out,'Pale ash quarter-cut grain',tone[...,None]*np.array([.734,.555,.379]),.46+.041*fine+.072*pores,.00990*broad-.042*pores-.0105*ring+.006*fine,106.)
    R=np.hypot((u-.11),.90*(v-.28));curve=19*R+.64*broad;lines=np.exp(-((curve%1.-.11)/.123)**2)
    t=1.+.038*broad+.037*noise-.085*lines
    end=material(out,'Turned ash end grain',t[...,None]*np.array([.674,.500,.331]),.505+.029*fine+.042*lines,.009*broad-.034*lines+.011*noise,102.)
    return long,end
def linen(out):
    rng=np.random.default_rng(113);n=2048;s=(np.arange(n,dtype=np.float32)+.5)/n;u=s[None,:];v=s[:,None]
    fuzz=lattice(rng,661);body=lattice(rng,109);p=np.cos(2*pi*(9*v+4*u+.037*np.sin(2*pi*(u-v))+.013*fuzz))
    shape=.006*body+.0039*p+.0013*fuzz;dy,dx=np.gradient(shape,2.24/n,8.2/n)
    norm=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1);norm/=np.linalg.norm(norm,axis=-1)[...,None]
    ni=save_image('Oat linen ply normal',norm*.5+.5,True,output=out,pack=True)
    ri=save_image('Oat linen roughness',.715+.091*body-.044*p,True,output=out,pack=True)
    mats=[]
    for c in [(.624,.505,.335),(.676,.559,.396),(.712,.612,.450),(.573,.467,.335),(.640,.544,.408)]:
        m=plain('Flax yarn %02d'%len(mats),c,.70);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Sheen Weight'].default_value=.14
        tr=m.node_tree;tex=tr.nodes.new('ShaderNodeTexImage');tex.image=ni;nm=tr.nodes.new('ShaderNodeNormalMap')
        tr.links.new(tex.outputs[0],nm.inputs['Color']);tr.links.new(nm.outputs[0],b.inputs['Normal'])
        rough=tr.nodes.new('ShaderNodeTexImage');rough.image=ri;tr.links.new(rough.outputs[0],b.inputs['Roughness']);mats.append(m)
    return mats
def braid(batch,th,v,offset,tangent_r,radial_r,color,loop):
    K=6
    p=canvas(th,v,offset);d=np.empty_like(p)
    if loop:d=np.roll(p,-1,axis=0)-np.roll(p,1,axis=0)
    else:d=np.gradient(p,axis=0)
    d/=np.linalg.norm(d,axis=1)[:,None];rough=np.stack((np.cos(th),np.sin(th),0.*th),axis=-1)
    rough-=np.einsum('ij,ij->i',rough,d)[:,None]*d;rough/=np.linalg.norm(rough,axis=1)[:,None];c=np.cross(rough,d)
    q=np.arange(K)*2*pi/K;pts=(p[:,None,:]+np.asarray(tangent_r)[:,None,None]*np.cos(q)[None,:,None]*c[:,None,:]+
         radial_r*np.sin(q)[None,:,None]*rough[:,None,:]).reshape(-1,3)
    sides=[];uv=[];gs=[];circumulative=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(np.vstack([p,p[:1]]) if loop else p,axis=0),axis=1))]
    for i in range(len(p) if loop else len(p)-1):
        nxt=(i+1)%len(p)
        for j in range(K):
            l=(j+1)%K;sides.append([i*K+j,i*K+l,nxt*K+l,nxt*K+j]);gs.append(color)
            uv.extend([(circumulative[i]/8.2,j/K),(circumulative[i]/8.2,(j+1)/K),
                      (circumulative[i+1]/8.2,(j+1)/K),(circumulative[i+1]/8.2,j/K)])
    if not loop:
        sides.extend([list(range(K-1,-1,-1)),list(range(len(pts)-K,len(pts)))]);gs.extend([color,color])
        uv.extend([(.5+.48*cos(2*pi*i/K),.5+.48*sin(2*pi*i/K)) for i in [*range(K-1,-1,-1),*range(K)]])
    batch.record(pts,sides,gs,uv)
def weave(mats):
    # Geometric crossings: warp raises on even under odd; weft takes the opposite
    # radial excursion. Thin reflective yarn faces leave genuine open light paths.
    rng=np.random.default_rng(422);v=(np.arange(3*N_WEFT+1)/3.-.15)/(N_WEFT-.30)
    for lo in range(0,N_WARP,24):
        bb=Batch()
        for j in range(lo,min(N_WARP,lo+24)):
            u=(j+.041*np.sin(j*.51+5*v)*np.sin(pi*v))/N_WARP
            z=v*(N_WEFT-.30)+.15
            rad=.182*np.cos(pi*(j+z));width=.456*(1.+.059*np.sin(2*pi*v*(j%3+2)+j*.31)+.031*np.sin(v*57+j))
            braid(bb,u*2*pi,v,rad,width,.125,int(rng.integers(0,len(mats))),False)
        bb.finish('Linen warp %03d'%lo,mats)
    u=np.arange(N_WARP*3)/3./N_WARP
    for lo in range(0,N_WEFT,10):
        bb=Batch()
        for j in range(lo,min(N_WEFT,lo+10)):
            v=(j-.15+.039*np.sin(u*2*pi*(4+j%5)+j*.63))/(N_WEFT-.30)
            rad=-.182*np.cos(pi*(j+u*N_WARP));width=.389*(1.+.071*np.sin(2*pi*u*(7+j%4)+j)+.037*np.sin(63*u+j*.2))
            braid(bb,u*2*pi,v,rad,width,.128,int(rng.integers(0,len(mats))),True)
        bb.finish('Linen weft %03d'%lo,mats)
