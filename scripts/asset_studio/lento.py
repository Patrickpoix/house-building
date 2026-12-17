"""Lento S03: high-backed rocker, staggered tufting and an open bent-ash frame."""
from pathlib import Path
from math import pi
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from cant import X,ash,undercarriage
from meridian import turn,metal
from worsted import plain
from saddler import arc,unit,saddle
from cove import closed_cord
from camera_finish import material,plane
from hide import cell_edges,lattice
from lune import surface

ASSET="Lento-S03"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def sienna(out):
    rng=np.random.default_rng(915)
    fissure=np.exp(-(cell_edges(rng)/.137)**1.62)
    shade=.043*lattice(rng,8)+.019*lattice(rng,29)+.026*lattice(rng,92)
    pores=np.maximum(0.,lattice(rng,704)-1.)
    wax=.7*lattice(rng,128)+.23*lattice(rng,32)
    h=.068*shade-.025*fissure-.018*pores+.004*lattice(rng,887)
    dye=np.array((.434,.211,.141),np.float32)*(1.+shade-.077*fissure-.108*pores)[...,None]
    return material(out,"Sienna",dye,.432+.057*fissure+.031*wax+.047*pores,h,156.)


def pad(back,hide,roll,stitches):
    m=273 if back else 151
    t=np.linspace(-1.,1.,m)
    u,v=np.meshgrid(t,t)
    x=(249. if back else 268.)*u*np.sqrt(1.-.162*v**8)
    y=(287. if back else 245.)*v*np.sqrt(1.-.162*u**8)
    a,b=np.cos(.321),np.sin(.321)
    centre=np.array((0.,289.,699.) if back else (0.,-53.,389.))
    along=np.array((0.,b,a) if back else (0.,.99734,-.0729))
    face=np.cross(X,along)
    def shape(dx,dy,height):
        if back:
            height=height+41.*(dx/268.)**2+5.*np.sin(dy/88.)-6.
        else:
            height=height+2.4*np.sin(dy/101.)
        return centre+dx[...,None]*X+dy[...,None]*along+height[...,None]*face
    span=np.minimum((1.-abs(u))*268.,(1.-abs(v))*(287. if back else 245.))
    pressure=(1.-u**8)*(1.-v**8)
    creases=(.44*np.sin(.111*x+.123*y+1.91*np.cos(.031*x))+
             .26*np.cos(.094*x-.163*y+.97*np.sin(.044*y))+
             .19*np.sin(.221*x-.191*y+.41*np.sin(.073*y)))
    bands=.64+.18*np.cos(.062*x+.032*y)+.18*np.sin(.054*y+.04*x)
    wrinkling=creases*bands*np.exp(-((span-16.)/25.)**2)
    ripple=10.*pressure**.49
    strength=1.-.38*np.exp(-((y-11.)/126.)**2) if not back else 1.
    top=(27. if back else 29.)+ripple+(13. if back else 14.)*strength*pressure+wrinkling
    lower=-(25. if back else 22.)-11.5*pressure**.61
    if back:
        tufts=[]
        for j,vv in enumerate((-153.,-49.,55.,159.)):
            for uu in (np.arange(4)*128.-192. if j%2==0 else np.arange(3)*128.-128.):
                dx,dy=x-uu,y-vv
                r=np.hypot(dx,dy)
                top-=26.*np.exp(-(r/32.)**1.59)
                for sign in (-1.,1.):
                    d=dy-sign*1.625*dx+1.71*np.sin(.096*dx+uu*.71)
                    width=4.2+.051*r
                    top-=4.6*np.exp(-(d/width)**2-(r/50.)**2)
                tufts.append((uu,vv))
        height=(shape(x,y,top)-centre)@face
        for uu,vv in tufts:
            # Keep the entire crown above the fold; only the shank enters the cushion.
            contact=height[np.hypot(x-uu,y-vv)<11.6].max()
            at=centre+uu*X+vv*along+(contact+.65)*face
            dome=turn("Dimple",[(4.,-28.),(4.,-2.),(8.2,-.44),(9.83,.19),(10.2,.91),
                      (10.2,1.88),(9.76,2.74),(7.22,3.81),(3.,4.36)],
                      hide,axis=tuple(face),origin=tuple(at),count=56)
            plane(dome,156.)
    ix=np.arange(m*m).reshape(m,m)
    edge=np.r_[ix[0,:-1],ix[:-1,-1],ix[-1,:0:-1],ix[:0:-1,0]]
    ii=ix[:-1,:-1].ravel()
    F=np.stack((ii,ii+1,ii+m+1,ii+m),axis=-1)
    coordinates=[shape(x,y,top).reshape(-1,3),shape(x,y,lower).reshape(-1,3)]
    uv=np.stack((x,y),axis=-1).reshape(-1,2)/156.
    faces=[F,F[:,::-1]+m*m]
    maps=[uv[F],uv[F[:,::-1]]]
    outline=np.c_[x.ravel()[edge],y.ravel()[edge]]
    tangent=np.roll(outline,-1,axis=0)-np.roll(outline,1,axis=0)
    outer=unit(tangent[:,::-1]*[1.,-1.])
    before=edge
    path0=coordinates[0][edge]
    length=arc(np.vstack((path0,path0[0])))[:,None]
    band=np.zeros_like(length)
    flange=[]
    for k,z in enumerate(np.linspace(0.,pi,29)[1:]):
        delta=15.6*np.sin(z)
        xx,yy=(outline+outer*delta).T
        w=.5-.5*np.cos(z)
        pos=shape(xx,yy,top.ravel()[edge]*(1.-w)+lower.ravel()[edge]*w)
        if k==27:
            ids=edge+m*m
        else:
            ids=np.arange(len(edge))+2*m*m+k*len(edge)
            coordinates.append(pos)
        faces.append(np.stack((np.roll(before,-1),before,ids,np.roll(ids,-1)),axis=-1))
        new=band+np.mean(np.linalg.norm(pos-path0,axis=-1))
        layer0=np.hstack((length,band))
        layer1=np.hstack((length,new))
        maps.append(np.stack((layer0[1:],layer0[:-1],layer1[:-1],layer1[1:]),axis=1)/156.)
        if k in (3,4,5):
            flange.append(pos)
        if k in (7,19):
            normal=outer[:,:1]*X+outer[:,1:]*along
            closed_cord("Welt",pos+normal*.93,normal,2.12,roll)
        before,path0,band=ids,pos,new
    row=flange[1]
    normal=unit(np.cross(flange[2]-flange[0],np.roll(row,-1,axis=0)-np.roll(row,1,axis=0)))
    stitches.append((np.vstack((row,row[0])),np.vstack((normal,normal[0]))))
    surface("Quilt" if back else "Bench",(.001*np.vstack(coordinates)).tolist(),
            np.vstack(faces).tolist(),np.vstack(maps),hide)



def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    undercarriage(ash(out),metal("Satin bronze",(.55,.344,.123),.342))
    hide=sienna(out)
    welt=plain("Cinnamon welt",(.121,.029,.012),.449)
    stitches=[]
    for back in (True,False):
        pad(back,hide,welt,stitches)
    saddle(stitches,plain("Ochre flax",(.272,.096,.029),.51),pitch=4.81)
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
