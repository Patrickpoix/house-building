"""Sirocco W03 | scalloped open cotton rope bed, suspended pose."""
from pathlib import Path
import sys

import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from camera_finish import material
from hide import lattice
from knots import LANES,RAD,LAY,route
from saddler import unit
from worsted import plain
from lune import surface
from yoke import endpiece,ash

ASSET="Sirocco-W03"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def lint(rng):
    # Project short, differently dyed staple fibres onto a periodic UV tile.
    q=np.linspace(0.,1.,303,dtype=np.float32)[None,:]
    def column(a,b):
        return rng.uniform(a,b,size=(3950,1)).astype(np.float32)
    x0,y0=column(0.,1.),column(0.,1.)
    bend=column(.001,.007)*np.sin(np.pi*q)
    u=x0+q*column(.009,.095)+bend
    v=y0+q*((u[:,-1:]-x0)*.94+column(-.024,.021))-bend*.654
    field=np.zeros((2048,2048),np.float32)
    weight=(np.sin(np.pi*q).clip(0.)**.48)*column(-.76,1.)
    field[np.int32(v*2048)%2048,np.int32(u*2048)%2048]=weight
    for _ in range(4):
        for axis in [0,1]:
            field=(field*2.+np.roll(field,1,axis)+np.roll(field,-1,axis))*.25
    return field


def nap(i,p,t,u,v,dye):
    # Only a sparse layer on the exposed straight runs can break the silhouette.
    # Solid, tapered fibres stay local to one cord. Never use a camera-facing card.
    rng=np.random.default_rng(89345+i)
    s=np.abs(1820.*np.sinh(p[:,0]/1820.))
    exposed=((s<975.)&(np.abs((s+36.)%72.-36.)>24.))|((s>1071.)&(s<1428.))
    ids=np.nonzero(exposed&(rng.random(len(p))<.52))[0]
    ids=ids[np.r_[True,np.diff(ids)>1]]
    length=rng.uniform(1.6,3.35,len(ids))
    angle=rng.uniform(0.,2.*np.pi,len(ids))
    a=u[ids]*np.cos(angle[:,None])+v[ids]*np.sin(angle[:,None])
    b=np.cross(t[ids],a)
    d=t[ids]+b*rng.uniform(.18,.71,(len(ids),1))
    x=np.linspace(-.5,.5,6)
    height=3.168+rng.uniform(.816,1.411,(len(ids),1))*np.cos(np.pi*x)
    paths=p[ids,None,:]+(length[:,None]*x)[...,None]*d[:,None,:]+height[...,None]*a[:,None,:]
    e=unit(np.gradient(paths,axis=1))
    y=unit(np.cross(e,a[:,None,:]))
    z=np.cross(e,y)
    angle=2.*np.pi*np.arange(3)/3.
    direction=y[:,:,None,:]*np.cos(angle)[:,None]+z[:,:,None,:]*np.sin(angle)[:,None]
    hair=paths[:,:,None,:]+(.022+.012*np.cos(np.pi*x))[None,:,None,None]*direction
    faces=[]
    for j in range(3):
        for k in range(0,15,3):
            r,l=k+j,k+(j+1)%3
            faces.append([r,l,l+3,r+3])
    offsets=(np.arange(len(ids))*18)[:,None,None]
    sides=(offsets+np.array(faces)).reshape(-1,4).tolist()
    ends=(offsets+np.array([[2,1,0],[15,16,17]])).reshape(-1,3).tolist()
    uv=[[.1,.1],[.1,.9],[.9,.9],[.9,.1]]*len(sides)+[[.1,.1],[.1,.9],[.9,.9]]*len(ends)
    surface("Nap %02d"%i,(hair.reshape(-1,3)*.001).tolist(),sides+ends,uv,dye)


def cotton(out,name,tint):
    rng=np.random.default_rng(8250+len(name))
    t=np.arange(2048,dtype=np.float32)/2048.
    grain=lattice(rng,143)
    hairs=lattice(rng,461)
    a=2.*np.pi*(t[None,:]-t[:,None])
    phase=3.*a+.052*lattice(rng,13)
    groove=(.5-.5*np.cos(phase))**4
    tracks=np.cos(48.*a+2.17*np.sin(phase)+.246*lattice(rng,32))
    strands=np.sin(126.*a+4.28*np.sin(phase)+.67*lattice(rng,57))
    fleck=np.clip(1.56*(grain-1.27),0.,1.)
    haze=lattice(rng,21)
    fibre=lint(rng)
    variation=(1.-.267*groove+.109*tracks+.056*strands+.041*grain+.033*hairs
               -.288*fleck+.085*haze+.622*fibre)
    base=np.asarray(tint,np.float32)*variation[...,None]
    height=(-.368*groove+.015*tracks+.004*strands+.008*grain+.004*hairs+.067*fibre)
    dye=material(out,name,base,.768+.039*haze+.036*hairs,height,30.)
    shader=dye.node_tree.nodes["Principled BSDF"].inputs
    shader["Sheen Weight"].default_value=1.
    shader["Sheen Tint"].default_value=(*(.147*np.array(tint)+.013),1.)
    shader["Sheen Roughness"].default_value=.754
    return dye,plain(name+' / nap',tuple((np.asarray(tint)**2.2)*.846),.764)


def lay(i,mat):
    # Carry an orthogonal frame along every turn, with explicit arc-length UV.
    mat,fluff=mat
    p=route(i)
    steps=np.diff(p,axis=0)
    arc=np.r_[0.,np.cumsum(np.linalg.norm(steps,axis=-1))]
    edges=unit(steps)
    tangent=unit(np.vstack((edges[0],edges[:-1]+edges[1:],edges[-1])))
    guide=unit(np.cross(tangent,[0.,.001,1.]))
    transverse=np.cross(tangent,guide)
    # Accumulated twist between consecutive reference frames, using the
    # minimal rotation that takes the preceding tangent to the next.
    twist=np.cross(tangent[:-1],tangent[1:])
    small=np.cross(twist,guide[:-1])
    cosine=np.sum(tangent[:-1]*tangent[1:],axis=1)
    image=guide[:-1]+small+np.cross(twist,small)/(1.+cosine[:,None])
    angle=np.arctan2(np.sum(image*transverse[1:],axis=1),np.sum(image*guide[1:],axis=1))
    roll=np.r_[0.,np.cumsum(angle)]
    nap(i,p,tangent,guide,transverse,fluff)
    n=15
    u=np.arange(n)/n
    theta=roll[:,None]+2.*np.pi*u
    normal=(np.cos(theta)[...,None]*guide[:,None,:]+np.sin(theta)[...,None]*transverse[:,None,:])
    v=arc/LAY+.137*i
    # Do not alias the low-frequency profile on long straight runs.
    pitch=np.maximum(np.diff(arc,prepend=arc[0]),np.diff(arc,append=arc[-1]))
    amount=np.clip((6.-pitch)/3.,0.,1.)
    phase=6.*np.pi*(u-v[:,None])
    radius=RAD-.161*(.5-.5*np.cos(phase))**2*amount[:,None]
    shell=p[:,None,:]+radius[...,None]*normal
    rows=np.arange(len(v)-1)[:,None]*n
    col=np.arange(n)[None,:]
    a=rows+col
    b=rows+(col+1)%n
    faces=np.stack((a,b,b+n,a+n),axis=-1).reshape(-1,4).tolist()
    chart=np.zeros((len(v)-1,n,4,2),np.float32)
    chart[:,:,:,0]=u[:,None]+np.array([0.,1.,1.,0.])/n
    chart[:,:,:,1]=v[np.arange(len(v)-1)[:,None,None]+np.array([0,0,1,1])]
    uv=chart.reshape(-1,2).tolist()
    vertices=shell.reshape(-1,3).tolist()
    for k in [0,len(v)-1]:
        center=len(vertices)
        vertices.append(p[k].tolist())
        for j in range(n):
            f=[center,k*n+j,k*n+(j+1)%n]
            faces.append(f if k else f[::-1])
            uv.extend([[.478,.5],[.5,.538],[.522,.5]])
    surface("Cord %02d"%i,(np.asarray(vertices)*.001).tolist(),faces,uv,mat)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    natural=cotton(out,"Flaxen",(.849,.78,.648))
    blue=cotton(out,"Deep indigo",(.119,.262,.32))
    gold=cotton(out,"Saffron",(.775,.429,.168))
    metal=plain("Satin nickel",(.439,.431,.393),.258)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.962
    wood=ash(out)
    for i in range(LANES):
        stripe=min(i,LANES-i-1)
        lay(i,blue if stripe in (0,1,4) else gold if stripe==3 else natural)
    for end in [-1,1]:
        endpiece(end,wood,metal)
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
