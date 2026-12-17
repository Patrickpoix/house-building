"""A single mature Monstera deliciosa cutting. Physical perforations, no alpha cards."""
from pathlib import Path
from math import pi,cos,sin
import numpy as np
import bpy
import sys

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from hide import lattice
from texture_a019_study import RESOLUTION as N
from camera_finish import material
from orbifolia import sweep
from saddler import unit
from lune import surface
from fenestra import cut_mesh,blank,triangulate,pattern,flat_atlas

ASSET="Fenestra-B05"
ROOT=PROJECT/"assets"/"Studio"/ASSET
BASE=np.array((0.,0.,566.))
TILT=.478
FRAME=np.array(((1.,0.,0.),(0.,sin(TILT),-cos(TILT)),(0.,cos(TILT),sin(TILT))))


def skin(out,table):
    rng=np.random.default_rng(601)
    t=(np.arange(N,dtype=np.float32)+.5)/N
    u,v=table[:,:,0],table[:,:,1]
    a=np.abs(u)
    field=pattern(u,v)
    mid=600.*t[None,:]-300.-14.*((600.*t[:,None]-140.)/435.)**5
    rib=np.exp(-(mid/(3.89-2.7*v))**2)*(1.-v**7)
    coarse=(1.-a**2)*np.exp(-(np.cos(pi*field)/.144)**2)
    fine=np.exp(-(np.sin(8*pi*field+.09*np.sin(23.*a))/.241)**2)
    texture=.59*lattice(rng,19)+.33*lattice(rng,74)+.246*lattice(rng,232)
    grain=lattice(rng,654)
    pigment=1.+.11*texture+.032*grain+.068*np.cos(2.*pi*field)-.057*a
    veins=np.clip(.64*rib+.394*coarse+.091*fine,0.,1.)
    relief=.059*texture+.009*grain+.177*coarse+.026*fine+.22*rib
    m=[]
    for k,(tone,base) in enumerate((((.11,.29,.156),.463),((.254,.398,.213),.54))):
        c=np.array(tone,np.float32)*pigment[...,None]
        c+=veins[...,None]*np.array((.327,.296,.127),np.float32)
        rough=base+.039*grain+.045*texture-.024*rib
        m.append(material(out,("Forest","Sage")[k],c,rough,relief,600.))
    return m


def stalk(out):
    t=np.linspace(0.,1.,138)
    x=-30.+29.*t+11.*np.sin(t*2.*pi)
    y=8.1+103.*(1.-t)**.84+15.*np.sin(pi*t)
    z=565.*t
    p=np.stack((x,y,z),axis=-1)
    p[-4:,1]-=np.linspace(0.,2.5,4)
    u=np.arange(56)*pi/28.
    T=unit(np.gradient(p,axis=0))
    V=unit(np.cross(T,np.array((1.,0.,0.))))
    X=np.cross(V,T)
    q=X[:,None,:]*np.cos(u)[None,:,None]+V[:,None,:]*np.sin(u)[None,:,None]
    knuckle=np.exp(-((t-.947)/.034)**2)
    r=7.66-2.62*t+2.84*knuckle+.99*np.exp(-(t/.038)**2)
    r+=.316*np.sin(516.*t)*knuckle
    contour=1.-.107*np.maximum(0.,-np.sin(u))**9+.034*np.cos(11.*u)
    rings=p[:,None,:]+r[:,None,None]*q*contour[None,:,None]
    from lute_wood import strips
    rng=np.random.default_rng(242)
    s=(np.arange(N,dtype=np.float32)+.5)/N
    pale=strips(rng,247,8)
    ridge=.5+.5*np.sin(22.*pi*s[None,:]+.21*strips(rng,14,6))
    freckles=np.maximum(0.,lattice(rng,148)-1.25)
    hue=.068*pale+.18*ridge-.104*freckles
    dye=np.array((.232,.347,.122),np.float32)*(1.+hue[...,None])
    green=material(out,"Stem",dye,.47+.048*pale,.011*pale+.026*ridge-.014*freckles,58.)
    ob=sweep("Petiole",.001*rings,green)
    layer=ob.data.uv_layers.active.data
    uv=np.empty(len(layer)*2,np.float32)
    layer.foreach_get("uv",uv)
    uv[1::2]*=11./(len(t)-1)
    layer.foreach_set("uv",uv)
    ob.location.z=-min(v.co.z for v in ob.data.vertices)


def blade(out):
    xy,q,rim=cut_mesh()
    u,v=xy.T
    p=blank(u,v)
    tri=triangulate(xy,p,q)
    vein=np.exp(-(np.cos(pi*pattern(u,v))/.244)**2)*(1.-u**2)
    midrib=5.21*np.exp(-(p[:,0]/(4.78-2.8*v))**2)*(1.-v)**.65
    top=p.copy()
    low=p.copy()
    top[:,2]+=.217+.49*vein+.46*np.cos(2.*pi*pattern(u,v))*u**2
    low[:,2]=top[:,2]-.463-.64*vein-midrib
    verts=.001*(BASE+np.vstack((top,low))@FRAME.T)
    n=len(xy)
    a,b=rim.T
    side=np.stack((b,a,a+n,b+n),axis=-1)
    faces=np.vstack((tri,tri[:,::-1]+n)).tolist()+side.tolist()
    atlas,table=flat_atlas(xy,p,tri,N)
    materials=skin(out,table)
    front=atlas[tri].reshape(-1,2)
    rear=atlas[tri[:,::-1]].reshape(-1,2)
    cut=atlas[side%n]
    step=unit(atlas[b]-atlas[a])
    cut[:,2:,:]+=step[:,None,::-1]*np.array([-.00081,.00081])
    uv=np.vstack((front,rear,cut.reshape(-1,2)))
    ob=surface("Window",verts.tolist(),faces,uv,materials[0])
    ob.data.materials.append(materials[1])
    for f in ob.data.polygons:
        if f.index>=len(tri):
            f.material_index=1
    # Avoid alternating bright and dark facets where thin cut edges share vertices
    # with differently sized face triangles. Retain one normal per vertex for glTF.
    smooth=[]
    for side,vertices in ((1.,top),(-1.,low)):
        p0,p1,p2=vertices[tri].transpose(1,0,2)
        cross=np.cross(p1-p0,p2-p0)*side
        avg=np.zeros_like(vertices)
        for idx in tri.T:
            np.add.at(avg,idx,cross)
        normal=unit(avg)
        tangent=np.zeros_like(vertices)
        tangent[a]=vertices[b]-vertices[a]
        tangent[b]+=vertices[b]-vertices[a]
        normal[a]+=.146*side*unit(np.cross(tangent[a],normal[a]))
        smooth.append(unit(normal)@FRAME.T)
    ob.data.normals_split_custom_set_from_vertices(np.vstack(smooth).tolist())
    print("CHECK PERFORATIONS",1-n+(4*len(q)+len(rim))//2-len(q))


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    blade(out)
    stalk(out)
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
