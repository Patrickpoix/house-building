"""Millimetre-scale panel work, rounded edge dye and two-needle stitch relief."""
from math import pi
import numpy as np

from hide import cell_edges, lattice
from texture_a019_study import RESOLUTION, save_image
from worsted import plain
from lune import surface
from orbifolia import sweep

PITCH=156.


def aniline(out):
    rng=np.random.default_rng(76)
    channels=np.exp(-(cell_edges(rng)/.155)**1.43)
    bloom=.55*lattice(rng,6)+.31*lattice(rng,33)+.24*lattice(rng,104)
    marks=lattice(rng,511)
    pores=np.maximum(0.,marks-.83)
    h=.029*bloom-.045*channels-.037*pores+.005*lattice(rng,883)
    s=PITCH/RESOLUTION
    dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k))/(2*s) for k in (1,0)]
    n=unit(np.stack((dx,dy,np.ones_like(h)),axis=-1))
    dye=np.array([.139,.245,.225],np.float32)*(1+.087*bloom-.071*channels-.132*pores)[...,None]
    roughness=.431+.072*channels+.035*bloom+.017*marks
    mat=plain("Lagoon / dyed grain",(.018,.049,.042),.46)
    tree=mat.node_tree
    inputs=tree.nodes["Principled BSDF"].inputs
    inputs["Coat Weight"].default_value=.064
    inputs["Coat Roughness"].default_value=.373
    inputs["Specular IOR Level"].default_value=.342
    for j,(kind,data) in enumerate((("Base Color",dye),("Roughness",roughness),("Normal",n*.5+.5))):
        node=tree.nodes.new("ShaderNodeTexImage")
        node.location=(-851,488-351*j)
        node.image=save_image("Lagoon_"+kind.replace(" ",""),np.clip(data,0.,1.),
                              kind!="Base Color",output=out,pack=True)
        value=node.outputs["Color"]
        if kind=="Normal":
            bump=tree.nodes.new("ShaderNodeNormalMap")
            bump.inputs["Strength"].default_value=.692
            bump.location=(-420,-234)
            tree.links.new(value,bump.inputs["Color"])
            value=bump.outputs["Normal"]
        tree.links.new(value,inputs[kind])
    return mat


def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)


def arc(points):
    return np.r_[0.,np.linalg.norm(np.diff(points,axis=0),axis=1).cumsum()]


def panels(name,rings,mat,cuts=()):
    """Loft cross sections. Place the longitudinal UV seam at the first vertex."""
    obj=sweep(name,.001*rings,mat)
    m,n=rings.shape[:2]
    lengths=np.linalg.norm(np.roll(rings,-1,axis=1)-rings,axis=2)
    u=np.c_[np.zeros(m),np.cumsum(lengths,axis=1)]
    u-=.5*u[:,-1,None]
    dz=np.linalg.norm(np.diff(rings,axis=0),axis=2)
    v=np.vstack((np.zeros(n),np.cumsum(dz,axis=0)))
    atlas=np.stack((u,np.c_[v,v[:,0]]),axis=2)
    quads=np.stack((atlas[:-1,:-1],atlas[:-1,1:],atlas[1:,1:],atlas[1:,:-1]),axis=2)
    # Each panel has a fixed grain centre. Hide UV boundaries under its piping;
    # contractions at the side folds must not shear the leather on the face.
    for start,stop in zip(cuts,cuts[1:]+cuts[:1]):
        idx=np.arange(start,stop if stop>start else n+stop)%n
        x=np.c_[np.zeros(m),np.cumsum(lengths[:,idx],axis=1)]
        x-=.5*x[:,-1,None]
        # Equalize row height across the cut to prevent UV foldovers at the pinch.
        points=rings[:,np.r_[idx,stop]]
        span=np.gradient(points,axis=1)
        along=unit(span[:-1]+span[1:])
        rise=np.linalg.norm(np.cross(along,np.diff(points,axis=0)),axis=2)
        y=np.r_[0.,np.cumsum(rise.mean(axis=1))]
        quads[...,0][:,idx,:]=np.stack((x[:-1,:-1],x[:-1,1:],x[1:,1:],x[1:,:-1]),axis=2)
        quads[...,1][:,idx,:]=np.stack((y[:-1],y[:-1],y[1:],y[1:]),axis=1)[:,None,:]
    quads/=PITCH
    uv=np.empty(len(obj.data.loops)*2,np.float32)
    layer=obj.data.uv_layers.active
    layer.data.foreach_get("uv",uv)
    uv[:quads.size]=quads.ravel()
    layer.data.foreach_set("uv",uv)
    return obj


def edging(name,path,normal,radius,mat,n=12):
    t=unit(np.gradient(path,axis=0))
    a=unit(np.cross(normal,t))
    b=np.cross(t,a)
    u=np.arange(n)*2*pi/n
    rings=path[:,None,:]+radius*(a[:,None,:]*np.cos(u)[None,:,None]
                                +b[:,None,:]*np.sin(u)[None,:,None])
    return sweep(name,.001*rings,mat)


def saddle(paths,thread,pitch=3.85):
    # Retain a single watertight thread with a shallow two-ply profile.
    runs=[]
    for path,normal in paths:
        d=arc(path)
        count=int((d[-1]-2.)/pitch)
        centers=np.linspace(0,d[-1]-pitch,count)+.5*pitch
        t=np.linspace(-.5,.5,17)
        x=centers[:,None]+t*(pitch-.135)
        locus=np.stack([np.interp(x,d,c) for c in path.T],axis=2)
        face=unit(np.stack([np.interp(x,d,c) for c in normal.T],axis=2))
        drift=unit(np.cross(face,np.gradient(locus,axis=1)))
        locus+=drift*(.52*t)[None,:,None]+face*(.123-.46*np.abs(2*t)**9)[None,:,None]
        tangent=unit(np.gradient(locus,axis=1))
        a=unit(np.cross(face,tangent))
        b=np.cross(tangent,a)
        u=(np.arange(10)*pi/5)[None,None,:,None]
        radius=.212+.029*np.cos(2*u-6.7*x[:,:,None,None])
        runs.append(locus[:,:,None,:]+radius*(a[:,:,None,:]*np.cos(u)+b[:,:,None,:]*np.sin(u)))
    verts=.001*np.concatenate(runs,axis=0)
    ids=np.arange(verts.size//3).reshape(verts.shape[:-1])
    lo,hi=ids[:,:-1],ids[:,1:]
    faces=np.stack((lo,np.roll(lo,-1,axis=2),np.roll(hi,-1,axis=2),hi),axis=-1).reshape(-1,4)
    uv=[np.tile([(0,0),(1,0),(1,1),(0,1)],(len(faces),1))]
    faces=faces.tolist()
    for end,sign in ((0,-1),(-1,1)):
        tri=[(0,i,i+1) for i in range(1,9)]
        faces.extend(ids[:,end,::sign][:,tri].reshape(-1,3).tolist())
        uv.append(np.tile([(0,0),(1,0),(0,1)],(len(verts)*8,1)))
    print("STITCHES",len(verts),flush=True)
    return surface("Waxed linen / saddle stitch",verts.reshape(-1,3).tolist(),faces,
                   np.vstack(uv),thread)
