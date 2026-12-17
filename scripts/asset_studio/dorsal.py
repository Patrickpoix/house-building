"""Dorsal D01: open quarters over a creased vamp. One left dress shoe."""
from pathlib import Path
from math import pi
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from last import TAIL,frame,quarters,vamp,floor,layers,sole_shape,shell
from meridian import turn,metal
from worsted import plain
from saddler import arc,unit,saddle,edging
from camera_finish import material
from hide import cell_edges,lattice
from lune import surface

ASSET="Dorsal-D01"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def cordovan(out):
    rng=np.random.default_rng(128)
    lines=np.exp(-(cell_edges(rng)/.094)**1.35)
    burnish=.62*lattice(rng,8)+.21*lattice(rng,30)+.17*lattice(rng,93)
    pores=np.maximum(0.,lattice(rng,772)-.92)
    h=.021*burnish-.012*lines-.015*pores+.0028*lattice(rng,880)
    dye=np.array((.337,.154,.115),np.float32)*(1.+.119*burnish-.059*lines-.13*pores)[...,None]
    return material(out,"Cacao",dye,.356+.035*lines+.036*burnish+.057*pores,h,148.)


def wax_loop(control,thread):
    # Chaikin rounding followed by a periodic moving frame for the braid.
    path=np.array(control)
    for _ in range(4):
        nxt=np.roll(path,-1,axis=0)
        path=np.stack((.75*path+.25*nxt,.25*path+.75*nxt),axis=1).reshape(-1,3)
    path=np.vstack((path,path[0]))
    d=arc(path)
    m,n=640,24
    c=np.stack([np.interp(d[-1]*np.arange(m)/m,d,axis) for axis in path.T],axis=1)
    tangent=unit(np.roll(c,-1,axis=0)-np.roll(c,1,axis=0))
    u=[unit(np.cross(tangent[0],(0.,1.,0.)))]
    for direction in np.roll(tangent,-1,axis=0):
        u.append(unit(u[-1]-direction*np.dot(direction,u[-1])))
    v=np.cross(tangent,u[:-1])
    residual=np.arctan2(np.dot(u[-1],v[0]),np.dot(u[-1],u[0]))
    s=np.arange(m)[:,None]/m
    a=np.arange(n)[None,:]*(2.*pi/n)-s*residual
    normal=np.cos(a)[:,:,None]*np.array(u[:-1])[:,None,:]+np.sin(a)[:,:,None]*v[:,None,:]
    radius=1.113+.044*np.cos(6.*np.arange(n)*(2.*pi/n)+2.*pi*98*s)
    positions=c[:,None,:]+radius[:,:,None]*normal
    ids=np.arange(m*n).reshape(m,n)
    b=np.roll(ids,-1,axis=1)
    f=np.stack((ids,b,np.roll(b,-1,axis=0),np.roll(ids,-1,axis=0)),axis=-1).reshape(-1,4)
    return surface("Elastic bar",(.001*positions.reshape(-1,3)).tolist(),
                   f.tolist(),np.tile([(0,0),(1,0),(1,1),(0,1)],(len(f),1)),thread)


def lacing(eyes,brass,wax):
    profile=((2.28,-2.),(2.8,-2.),(3.15,-1.85),(3.16,-1.62),(2.59,-1.42),
             (2.55,-.3),(3.37,-.14),(3.56,.07),(3.55,.31),(3.43,.55),
             (3.22,.66),(2.4,.66),(2.16,.59),(2.02,.39),(2.,-1.72),(2.11,-1.93))
    for p,n,t,d in eyes:
        turn("Eyelet",profile,brass,origin=p,axis=n,hollow=True,count=56)

    def bridge(j):
        runs=[]
        for side,id in ((1,j),(-1,j+4)):
            p,n,t,d=eyes[id]
            toward=unit(np.array((-side,0.,side*n[0]/n[2])))
            anchor=p+.859*toward
            along=t*(1.-2.*(j%2))
            phi=np.linspace(0.,pi/2,15)[:,None]
            inside=anchor-2.08*n+1.72*((1.-np.cos(phi))*along-np.sin(phi)*n)
            outside=anchor+.18*n+1.985*((1.-np.cos(phi))*toward+np.sin(phi)*n)
            runs.append([*(inside[::-1]),*outside,anchor+2.67*n+8.5*toward])
        return runs[0]+runs[1][::-1]
    for j in (0,2):
        wax_loop(bridge(j)+bridge(j+1)[::-1],wax)


def counter(leather,thread):
    # Wrap a second pattern piece around the heel; the lower edge is lasted in.
    k,t=np.meshgrid(np.linspace(-1.,1.,215),np.linspace(0.,1.,77))
    u=TAIL*.5+k*(82.+9.*t)
    v=t+(1.-t)*(.207+.49*k*k)
    p,n,_,_=frame(u,v)
    outer=p+1.12*n
    inner=p-.12*n
    idx=np.arange(k.size).reshape(k.shape)
    cells=np.stack((idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]),axis=-1)
    uv=np.stack((u,v*68.),axis=-1)/148.+(.37,.26)
    shell("Counter",outer.reshape(-1,3),inner.reshape(-1,3),uv.reshape(-1,2),
          cells.reshape(-1,4),leather,leather)
    path=[]
    for margin in (2.,4.33):
        i,j=np.gradient(outer,axis=(0,1))
        pitch=np.linalg.norm(np.cross(i,unit(j)),axis=-1)
        along=np.cumsum(pitch,axis=0)-pitch
        k=np.arange(3,outer.shape[1]-3)
        row=(along[:,k]<margin).sum(axis=0)
        mix=((margin-along[row-1,k])/(along[row,k]-along[row-1,k]))[:,None]
        centre=(1.-mix)*outer[row-1,k]+mix*outer[row,k]
        path.append((centre,n[row,k]))
    saddle(path,thread,pitch=2.87)


def edge_finish(out):
    from lute_wood import strips
    rng=np.random.default_rng(101)
    growth=.5*strips(rng,8,290)+.32*strips(rng,72,739)
    pores=lattice(rng,655)
    dye=np.array((.343,.206,.134),np.float32)*(1.+.115*growth+.054*pores)[...,None]
    return material(out,"CutLeather",dye,.446+.037*growth+.034*pores,.017*growth+.005*pores,102.)


def sole_uv(obj):
    # Follow the long edges by arc length instead of projecting through the heel.
    m=obj.data
    points=np.asarray([tuple(v.co) for v in m.vertices])*1000.
    guides=points[:-2].reshape(-1,24,3)
    edges=guides[:,(5,17),:2]
    along=np.column_stack([arc(path) for path in edges.transpose(1,0,2)])
    arc_uv=np.repeat(along,12,axis=1)
    xy=np.c_[np.r_[arc_uv.reshape(-1),0.,0.],points[:,2]+.028*points[:,0]]
    ids=np.empty(len(m.loops),np.int32)
    m.loops.foreach_get("vertex_index",ids)
    uv=xy[ids]
    xyz=points[ids]
    coords=np.asarray([tuple(f.normal) for f in m.polygons])
    cap=np.repeat(abs(coords[:,2])>.64,[f.loop_total for f in m.polygons])
    uv[cap]=xyz[cap,:2]
    m.uv_layers.active.data.foreach_set("uv",(uv/102.).astype(np.float32).ravel())


def outsole(out,lining,thread):
    dark=plain("Crepe",(.016,.011,.009),.62)
    edge=plain("Cut hide",(.135,.058,.024),.48)
    toast=edge_finish(out)
    layers("Insole",lining,-2.93,lambda s:floor(s)-.41,lambda s:floor(s)+.84)
    sole_uv(layers("Welt",toast,5.22,lambda s:floor(s)-3.4,floor))
    layers("Midsole",edge,5.36,lambda s:floor(s)-7.5,lambda s:floor(s)-3.36)
    layers("Outsole",dark,5.4,lambda s:floor(s)-12.,lambda s:floor(s)-7.45)
    sole_uv(layers("Block",toast,4.,4.65,18.06,True))
    for z in (8.,11.4,14.8):
        layers("Lift joint",edge,4.06,z,z+.42,True)
    layers("Heel pad",dark,4.,0.,4.71,True)
    runs=[]
    for sign in (1.,-1.):
        t=np.linspace(.008,pi-.008,400)
        a=-2.95
        s=a+(.5-.5*np.cos(t))*(293.78+2.95-a)
        c,w=sole_shape(s,2.95)
        p=np.c_[c+sign*w,s-146.,floor(s)]
        n=np.c_[0.*s,-np.gradient(floor(s),s),1.+0.*s]
        runs.append((p,unit(n)))
    saddle(runs,thread,pitch=3.52)


def finish(thread,piping):
    seam=[]
    u=np.linspace(103.,TAIL-103.,801)
    p,n,_,_=frame(u,0.*u)
    edging("Binding",p-.42*n,n,.82,piping,16)
    seam.append(frame(u[4:-4],0.*u[4:-4]+.033)[:2])
    v=np.linspace(.068,.966,145)
    for i in (1.,-1.):
        for margin in (2.1,4.48):
            x=103.+margin if i>0 else TAIL-103.-margin
            seam.append(frame(v*0.+x,v)[:2])
    saddle(seam,thread,pitch=2.97)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    dye=cordovan(out)
    lining=plain("Lining",(.253,.124,.061),.58)
    thread=plain("Flax",(.245,.119,.052),.55)
    vamp(dye,lining)
    eyes=quarters(dye,lining)
    finish(plain("Seam",(.143,.058,.031),.49),plain("Piping",(.052,.018,.01),.42))
    lacing(eyes,metal("Brushed bronze",(.413,.208,.078),.318),plain("Wax",(.021,.009,.005),.462))
    counter(dye,bpy.data.materials["Seam"])
    outsole(out,lining,thread)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",ASSET,flush=True)


if __name__=="__main__":
    tag=sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdigit()
    assert (PROJECT/"scripts"/"texture_a019_study.py").is_file()
    ROOT.mkdir(exist_ok=True,parents=True)
    marker=ROOT/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as guard:
            guard.write("*\n")
    if marker.read_text(encoding="ascii").strip()!="*":
        raise ValueError("Expected local-only asset namespace")
    output=ROOT/tag
    output.mkdir(parents=True,exist_ok=False)
    build(output)
