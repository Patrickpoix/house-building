"""Serein T03: a crimped twill square with a rolled edge and continuous print."""
from pathlib import Path
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from bias import fall,ease,distribute,refine,SIDE
from lune import surface
from worsted import plain
from saddler import unit
from nightfall import silk_print

ASSET="Serein-T03"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def catches(p,lift):
    m=len(p)
    ids=np.arange(m*m).reshape(m,m)
    path=np.r_[ids[0,:-1],ids[:-1,-1],ids[-1,:0:-1],ids[:0:-1,0]]
    mid=p.reshape(-1,3)[path]
    tangent=unit(np.roll(mid,-1,axis=0)-np.roll(mid,1,axis=0))
    du,dv=np.gradient(p,axis=(1,0))
    n=unit(np.cross(du,dv)).reshape(-1,3)[path]
    outer=np.cross(tangent,n)
    # Slightly oblique catches enter the sheet and leave through the rolled lip.
    s=np.arange(len(path))*(450./(m-1))
    phase=s/4.68+.19*np.cos(s*.0932)+.27*np.sin(s*.041)
    u=np.interp(np.arange(1,np.max(phase)),phase,np.arange(len(path)))
    u=u[np.minimum(u%(m-1),m-1-u%(m-1))>1.25]
    def sample(a):
        i=u.astype(int)
        return a[i]+(u-i)[:,None]*(a[i+1]-a[i])
    T=unit(sample(tangent))
    V=unit(sample(n))
    W=unit(sample(outer))
    base=sample(mid)
    base[:,2]-=lift
    h=np.array([[-.54,.011],[-.508,.12],[-.413,.183],[-.178,.203],[.004,.286],
                [.134,.445],[.248,.558],[.359,.602],[.483,.578],[.587,.41]])
    lean=.43+.13*np.cos(u*.519)
    along=(h[:,0]+.003)*lean[:,None]
    centres=base[:,None,:]+.001*(T[:,None,:]*along[...,None]+
            V[:,None,:]*h[None,:,1:]+W[:,None,:]*h[None,:,0:1])
    A=unit(np.gradient(centres,axis=1))
    B=unit(np.cross(T[:,None,:],A))
    C=np.cross(A,B)
    count=8
    a=np.arange(count)*2.*np.pi/count
    rings=centres[:,:,None,:]+.000052*(B[:,:,None,:]*np.cos(a)[None,None,:,None]+
                                        C[:,:,None,:]*np.sin(a)[None,None,:,None])
    verts=rings.reshape(-1,3)
    faces=[]
    uv=[]
    for k in range(len(centres)):
        start=k*len(h)*count
        for j in range(len(h)-1):
            for i in range(count):
                b=start+count*j+i
                c=start+count*j+(i+1)%count
                faces.append((b,c,c+count,b+count))
                uv.extend(((i,j),(i+1,j),(i+1,j+1),(i,j+1)))
        for offset,step in ((start,-1),(start+count*(len(h)-1),1)):
            faces.append(tuple(offset+i for i in range(count))[::step])
            uv.extend(zip(np.cos(a)[::step],np.sin(a)[::step]))
    surface("Catches",verts.tolist(),faces,uv,plain("Copper yarn",(.719,.177,.064),.405))
    print("CHECK CATCHES",len(centres))


def silk(p,mat):
    # One closed, real-thickness shell. Both faces follow the same developed square.
    m=len(p)
    n=m*m
    ix=np.arange(n).reshape(m,m)
    edge=np.r_[ix[0,:-1],ix[:-1,-1],ix[-1,:0:-1],ix[:0:-1,0]]
    cells=ix[:-1,:-1].ravel()
    quads=np.stack((cells,cells+1,cells+m+1,cells+m),axis=-1)
    tri=np.vstack((quads[:,[0,1,2]],quads[:,[2,3,0]]))
    faces=[tri,tri[:,::-1]+n]
    du,dv=np.gradient(p,axis=(1,0))
    up=unit(np.cross(du,dv)).reshape(n,3)
    a,b=unit(du).reshape(n,3),unit(dv).reshape(n,3)
    e=np.linspace(0.,1.,m)
    uv=np.stack(np.meshgrid(e,e),axis=-1).reshape(n,2)
    direction=((uv[edge]==1.).astype(float)-(uv[edge]==0.).astype(float))
    radial=a[edge]*direction[:,:1]+b[edge]*direction[:,1:]
    mid=p.reshape(n,3)
    coords=[mid+.000084*up,mid-.000084*up]
    # The roll transitions from the slim sheet into an asymmetric rounded cord.
    path=np.array([(0.,.084),(.19,.16),(.25,.35),(.36,.49),(.53,.56),(.76,.59),
                   (.99,.55),(1.22,.44),(1.36,.27),(1.41,.056),(1.37,-.13),
                   (1.21,-.251),(.97,-.322),(.71,-.31),(.41,-.255),(.18,-.13),(0.,-.084)])
    run=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    def wind(w):
        return (w+(SIDE*1000-2*w)*uv)/(SIDE*1000)
    maps=[wind(1.8),wind(1.8)]
    s=np.arange(len(edge))*(450./(m-1))
    phase=s/4.68+.19*np.cos(s*.0932)+.27*np.sin(s*.041)
    slack=1.+.071*np.sin(.329*s)+.017*np.cos(1.12*s)-.12*(.5+.5*np.cos(2.*np.pi*phase))**5
    previous=edge
    for i,(d,h) in enumerate(path[1:],start=1):
        if i==len(path)-1:
            ids=edge+n
        else:
            ids=n*2+(i-1)*len(edge)+np.arange(len(edge))
            ring=mid[edge]+.001*slack[:,None]*(radial*d+h*up[edge])
            coords.append(ring)
            maps.append(wind(1.8-1.62*(1.-abs(2*run[i]/run[-1]-1.)))[edge])
        a0=np.roll(previous,-1)
        a1=np.roll(ids,-1)
        faces.extend((np.stack((a0,previous,ids),axis=-1),np.stack((a0,ids,a1),axis=-1)))
        previous=ids
    faces=np.vstack(faces)
    points=np.vstack(coords)
    catches(p,points[:,2].min())
    points[:,2]-=points[:,2].min()
    obj=surface("Nightfall",points.tolist(),faces.tolist(),np.vstack(maps)[faces],mat)
    tile=obj.data.uv_layers.new(name="Ply")
    tile.data.foreach_set("uv",(np.vstack(maps)[faces]*12.).astype(np.float32).ravel())
    obj.data.uv_layers["Cut"].active_render=True
    obj.data.uv_layers.active_index=0
    return obj


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=distribute(refine(ease(fall()),8))[::2,::2]
    for i in (0,1):
        delta=np.linalg.norm(np.diff(p,axis=i),axis=-1)*(len(p)-1)/SIDE
        print("CHECK SPACE",i,np.round(np.percentile(delta,[0,5,50,95,100]),4))
    bpy.context.scene.unit_settings.system="METRIC"
    silk(p,silk_print(out))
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
