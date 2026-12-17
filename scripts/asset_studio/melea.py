"""Melea B08. A cut snake's-head fritillary, in millimetres."""
from pathlib import Path
from math import pi,cos,sin
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from worsted import plain
from corol import grid,lamina
from nerita import tube
from saddler import unit
from orbifolia import sweep
from tessera import chequers,width,gutter,greens,pollen,wrap

ASSET="Melea-B08"
ROOT=PROJECT/"assets"/"Studio"/ASSET
BOW=.195
A=np.array([cos(BOW),0.,sin(BOW)])
B=np.array([.0,-1.,.0])
D=np.cross(A,B)
C=np.array([42.,0.,241.])


def polar(a):
    return np.cos(a)[...,None]*A+np.sin(a)[...,None]*B


def petal(k,skin):
    # A rounded rectangular shoulder. Integrate in arc length to keep
    # the mosaic spacing and the nectary independent of its inclination.
    outer=k%2==0
    s=1. if outer else -1.
    m,n=165,93
    t,v=grid(m,n)
    path=t*(47.+1.1*np.sin(2.7*k)+1.85*s)
    bend=14.66+.215*sin(k*5.05)
    direction=(.081+1.24/(1.+np.exp((path-bend)/1.69))
               +.007*s*np.sin(pi*t)+.125*np.cos(2.*pi*t+.32*k)*t**2)
    step=.5*np.diff(path,axis=0)
    def integrate(delta,origin):
        return np.vstack(([[origin]],origin+np.cumsum((delta[:-1]+delta[1:])*step,axis=0)))
    dr=np.sin(direction)
    dz=np.cos(direction)
    radius=integrate(dr,1.05)
    depth=integrate(dz,.31)
    # The outer whorl sits just clear of the inner one, along the
    # meridian normal (not a radial shift across the flat shoulders).
    spread=np.clip((t-.38)/.284,.0,1.)
    relief=s*(.427+.361*spread**2*(3.-2.*spread))-.126*v**2*np.sin(pi*t)
    across=width(t,outer)*v
    recess=gutter(48.8*t,across)
    rib=np.exp(-(across/.72)**2)
    relief+=.194*recess+.214*keel(rib,t)
    relief+=.206*np.sin(16.*t+3.*v+.757*k)*v**4*t
    swirl=.135+.023*np.sin(5.*t+k)*t
    theta=swirl+k*pi/3.+np.minimum(.711,width(t,outer)/(radius+.232))*v
    radial=polar(theta)
    normal=D*dr[...,None]-radial*dz[...,None]
    offset=-(relief[...,None]*normal)
    points=C+radius[...,None]*radial+depth[...,None]*D+offset
    thick=.191+.068*keel(rib,t)+.118*(1.-t)**2-.03*recess
    obj=lamina("Tepal %d"%k,points,normal,thick[...,None],skin)
    mesh=obj.data
    uv=mesh.uv_layers.active.data
    xy=np.empty((len(uv),2),np.float32)
    uv.foreach_get("uv",xy.ravel())
    ids=np.empty(len(uv),np.int32)
    mesh.loops.foreach_get("vertex_index",ids)
    xy[:,1]=.5*(xy[:,1]+(ids<m*n))
    end=8*(m+n-2)
    xy[-end:,1]=.976+(xy[-end:,1]>.5)*.006
    uv.foreach_set("uv",xy.ravel())


def keel(rib,t):
    return rib*(1.-.16*t)


def stalkline(t):
    return np.stack([8.*np.sin(4.*t)-2.5*t,1.8*np.sin(pi*t),233.*t],axis=-1)


def foliage(leaf,stalk):
    t=np.linspace(0.,1.,144)
    spine=stalkline(t)
    # Match the tip tangent to the floral axis. The arc is part of the
    # same mesh, so that the outer surface is unbroken at the curve.
    t2=np.linspace(0.,1.,91)[1:]
    p=spine[-1]
    a=p+np.array([-3.,-.8,35.])
    b=C-36.*D
    u=t2[:,None]
    arch=(1.-u)**3*p+3.*(1.-u)**2*u*a+3.*(1.-u)*u**2*b+u**3*(C-.6*D)
    line=np.vstack((spine,arch))
    r=np.r_[1.68-.453*t,1.227-.373*t2+1.013*t2**21]
    tube("Recurved peduncle",line,r,stalk,n=56)

    for k,(height,length) in enumerate(((.21,123.),(.37,131.),
                                                    (.59,114.),(.76,87.),
                                                    (.945,73.))):
        t,v=grid(113,27)
        a=1.63+2.398*k
        d=np.array([cos(a),sin(a),0.])
        side=np.array([-sin(a),cos(a),0.])
        angle=.51+.846*t+(.93 if k==2 else .513)*t**2
        ds=length/112.
        h=stalkline(height)
        along=np.cumsum(ds*np.sin(angle),axis=0)
        up=np.cumsum(ds*np.cos(angle),axis=0)
        centre=h+(along-along[0]+.745)*d+(up-up[0])*np.array([0.,0.,1.])
        centre+=.127*length*t*np.sin(3.2*t+1.915*k)*side
        tangent=unit(np.gradient(centre,axis=0))
        top=unit(np.cross(tangent,side))
        right=np.cross(top,tangent)
        tilt=(-1.)**k*(.928*t+.172*np.sin(10.*t))
        across=right*np.cos(tilt)+top*np.sin(tilt)
        normal=top*np.cos(tilt)-right*np.sin(tilt)
        # Spear tip and a shallow adaxial channel, broadest past mid-length.
        half=(.98+2.5*np.sin(2.3*t)**1.13)*(1.-.974*t**8)
        q=v*half
        ridge=(.31*q**2/(.15+half)-.165*np.exp(-(q/.63)**2))*(1.-t**7)
        pts=centre[:,None,:]+q[...,None]*across[:,None,:]+ridge[...,None]*normal[:,None,:]
        depth=.148+.239*np.exp(-(q/.558)**2)*(1.-t)
        ob=lamina("Glaucous leaf %d"%k,pts,normal[:,None,:],depth[...,None],leaf)
        uv=ob.data.uv_layers.active.data
        ids=np.empty(len(uv),np.int32)
        ob.data.loops.foreach_get("vertex_index",ids)
        xy=np.stack(np.broadcast_arrays(length*t/96.+k*.146,.5+q/96.),axis=-1)
        chart=xy.reshape(-1,2)[ids%(113*27)]
        chart[-8*(113+27-2):].reshape(-1,4,2)[:,1:3]+=(.00032,.00082)
        uv.foreach_set("uv",chart.ravel().astype(np.float32))


def reproductive_parts(stalk,dust):
    sage=plain("Sage",(.281,.408,.138),.468)
    streak=plain("Purple",(.162,.058,.112),.548)
    # Adnate base of the flower, then a three-ridged ovary.
    h=np.array([-.86,-.64,-.23,.49,1.28,1.61,1.93])
    r=np.array([1.64,2.25,2.59,2.68,2.41,1.98,.71])
    tube("Receptacle",C+h[:,None]*D,r,stalk,n=54)
    t=np.linspace(0.,1.,55)
    a=np.arange(72)[None,:]*2.*pi/72.
    stripe=np.exp(-(.5*(np.sin(1.5*a)/.16)**2))
    size=(1.046+.218*np.sin(pi*t)-.459*t**11)[:,None]
    spine=C+D*(1.32+5.84*t[:,None])
    rings=spine[:,None,:]+size[...,None]*(1.+.113*stripe[...,None])*polar(a)
    ob=sweep("Ovary",.001*rings,sage)
    mesh=ob.data
    mesh.materials.append(streak)
    idx=np.zeros(len(mesh.polygons),np.int32)
    idx[:-144]=np.tile(((np.arange(72)+1)%24<=1).astype(np.int32),54)
    mesh.polygons.foreach_set("material_index",idx)
    wrap(tube("Style",C+(7.+10.04*t[:,None])*D,.541-.209*t,dust,n=28),28,1)
    for k in range(3):
        radius=.147+.844*t**1.74
        points=C+(16.86+4.03*t[:,None])*D+radius[:,None]*polar(2.*pi*k/3.)
        tube("Stigma %d"%k,points,.205+.075*t**4,sage,n=17)
    for k in range(6):
        a=.121+k*pi/3.
        d=polar(a)
        b=polar(a+.5*pi)
        length=11.38+.548*cos(k*2.69)
        height=1.47+length*t
        rr=1.814+2.976*np.sin(1.753*t)+.345*cos(k)*t**2
        axis=C+height[:,None]*D+rr[:,None]*d
        wrap(tube("Filament %d"%k,axis,.325+.167*(1.-t)**1.35,dust,n=24),24,1)
        s=np.linspace(0.,1.,57)
        path=axis[-1]+(-.42+(8.42+.32*cos(2.29*k))*s[:,None])*D-.534*s[:,None]**2*d
        path+=.45*np.sin(k*1.35)*s[:,None]*b
        for side in (-1.,1.):
            spine=path+side*(.323+.24*s[:,None]**3)*b+side*.225*s[:,None]**2*D
            thick=(.077+.502*np.sin(pi*s)**.33)*(1.+.088*np.cos(2.63*pi*s))
            wrap(tube("Anther %d.%d"%(k,side>0),spine,thick,dust,n=24),24,0)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    stalk=plain("Glaucous stalk",(.153,.235,.08),.512)
    foliage(greens(out),stalk)
    reproductive_parts(stalk,pollen(out))
    for k in range(6):
        petal(k,chequers(out,k))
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
