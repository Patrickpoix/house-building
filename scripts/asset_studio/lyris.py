"""Lyris B03. Alternating closed pinnae on a rosette of arched fronds."""
from pathlib import Path
from math import pi,sin,cos
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn
from worsted import plain
from lune import surface
from orbifolia import sweep
from saddler import unit
from fern_skin import atlas

ASSET="Lyris-B03"
ROOT=PROJECT/"assets"/"Studio"/ASSET
Z=np.array((0.,0.,1.))


def axes(k,t):
    tier=0 if k<8 else (1 if k<16 else 2)
    j=k-(0,8,16)[tier]
    azimuth=2.*pi*j/(8,8,5)[tier]+(0.,.389,.21)[tier]+.065*sin(4.73*k+.56)
    if tier==1:
        azimuth=2.*pi*(j+.5)/8.+.0325*(sin(4.73*j+.56)+sin(4.73*((j+1)%8)+.56))
    L=(639.,572.,519.)[tier]+(61.,49.,33.)[tier]*sin(3.436*k+.13)
    start=(1.092,1.268,1.378)[tier]+(.081,.072,.043)[tier]*cos(3.92*k)
    end=(-.731,-.074,.606)[tier]+(.196,.247,.181)[tier]*sin(1.91*k)
    angle=start+(end-start)*t
    u=np.array((cos(azimuth),sin(azimuth),0.))
    v=np.array((-u[1],u[0],0.))
    r=(19.6,13.2,6.7)[tier]+L/(start-end)*(sin(start)-np.sin(angle))
    z=17.+L/(start-end)*(np.cos(angle)-cos(start))
    bend=(33.,24.,17.)[tier]
    sway=bend*np.sin(t*5.+k)*t*t
    loc=r[...,None]*u+z[...,None]*Z+sway[...,None]*v
    forward=unit(np.cos(angle)[...,None]*u+np.sin(angle)[...,None]*Z+
                 ((2.*bend*t*np.sin(t*5.+k)+5.*bend*t*t*np.cos(t*5.+k))/L)[...,None]*v)
    normal=unit(np.cross(forward,v))
    lateral=np.cross(normal,forward)
    # Keep low pinnae near their tier while neighbouring stipes separate.
    twist=np.clip((t-.32)/.33,0.,1.)
    roll=(.472*np.sin(5.2*t+1.83*k)+.303*cos(2.1*k))*(.09+.91*twist**2*(3.-2.*twist))
    side=lateral*np.cos(roll)[...,None]+normal*np.sin(roll)[...,None]
    up=np.cross(forward,side)
    return L,loc,forward,side,up


def stem(k,mat):
    t=np.linspace(0.,1.,157)
    L,p,f,w,n=axes(k,t)
    radius=1.38*(1.-t)**.62+.36
    a=np.arange(16)[None,:,None]*pi/8
    rings=p[:,None,:]+radius[:,None,None]*(w[:,None,:]*np.cos(a)+n[:,None,:]*np.sin(a))
    return sweep("Rachis %02d"%k,.001*rings,mat)


def blades(k,mat):
    rng=np.random.default_rng(331+k)
    count=67 if k<8 else (61 if k<16 else 53)
    m,n=37,7
    indices=np.arange(count)
    t=.178+.808*(indices+rng.uniform(-.042,.042,count))/(count-1)
    t=np.r_[t,.992,.9966,.99935]
    L,p,f,w,b=axes(k,t)
    count=len(t)
    indices=np.arange(count)
    hand=np.where(indices%2==0,1.,-1.)[:,None,None]
    a=np.minimum(1.,indices/(count-4))[:,None,None]
    tip=np.asarray([1.]*(count-3)+[.685,.438,.248])[:,None,None]
    u=np.linspace(0.,1.,m)[None,:,None]
    v=np.array([[-1.,-.68,-.21,0.,.21,.68,1.]])[None,:,:]
    s=-hand*v
    x=np.clip((a-.084)/.916,0.,1.)
    extent=(.262+.738*np.minimum(1.,a/.245)**.96)*(1.-.793*x**4)
    length=tip*extent*(45.2 if k<8 else (42.1 if k<16 else 34.))*rng.uniform(.94,1.06,(count,1,1))
    along=length*u
    reach=.186+.282*x**2+.074*np.cos(9.*a+k)
    sweep=reach*along+.054*length*u**3
    taper=.049+.963*np.sin(pi*u**.66)**.57
    teeth=(1.-.046*(np.sin(pi*8.5*u)**8)*np.sqrt(np.sin(pi*u)))
    ear=1.+np.clip(s,0.,1.)*.31*np.exp(-((u-.106)/.094)**2)
    half=tip*(.86+4.77*np.sqrt(extent))*taper*teeth
    lateral=half*s*ear
    rib=tip*.23*np.exp(-(s/.138)**2)*taper
    pitch=rng.uniform(-.079,.086,(count,1,1))+.097*np.sin(17.*a+k)
    lift=length*(.18*u-.279*u*u+.043*np.sin(pi*u*1.87)+pitch*u)
    lift=lift+rib+taper*(.61*s*s+s*(.48*u+.31*np.sin(13.*a+2.*u)))
    lift+=taper*(.14*s*s*np.sin(27.*u+7.*a+k))
    face=(p[:,None,None,:]+hand[...,None]*along[...,None]*w[:,None,None,:]+
          (sweep+lateral)[...,None]*f[:,None,None,:]+lift[...,None]*b[:,None,None,:])
    base=face-(.129+.052*rib)[...,None]*b[:,None,None,:]
    verts=.001*np.stack((face,base),axis=1)
    # Texture islands keep the underside paler; edge faces use a narrow margin.
    variant=rng.choice([0,1,2],size=(count,1,1),p=([.52,.41,.07] if k<8 else [.44,.14,.42]))
    uv=[]
    for rev in (0,1):
        uv.append(np.stack(np.broadcast_arrays(.02+.96*u,(2.*variant+rev+.5+.462*s)/6),axis=3))
    atlas=np.stack(uv,axis=1).reshape(-1,2)
    ids=np.arange(verts.size//3).reshape(count,2,m,n)
    quads=np.stack((ids[:,:,:-1,:-1],ids[:,:,1:,:-1],ids[:,:,1:,1:],ids[:,:,:-1,1:]),axis=-1)
    a=quads[:,0].reshape(-1,4)
    b=quads[:,1,:,:,::-1].reshape(-1,4)
    border=np.concatenate((ids[:,:,:-1,0],ids[:,:,-1,:-1],ids[:,:,1:,-1][:,:,::-1],
                           ids[:,:,0,1:][:,:,::-1]),axis=2)
    j=np.roll(border,-1,axis=2)
    edge=np.stack((border[:,0],border[:,1],j[:,1],j[:,0]),axis=-1).reshape(-1,4)
    faces=np.vstack((a,b,edge))
    coords=atlas[faces]
    coords[-len(edge):,1,:]=coords[-len(edge):,0,:]+(.00082,.0006)
    coords[-len(edge):,2,:]=coords[-len(edge):,3,:]+(.00082,.0006)
    surface("Pinnae %02d"%k,verts.reshape(-1,3).tolist(),faces.tolist(),coords.reshape(-1,2),mat)

def crown_scales(mat):
    angle=np.arange(10)[None,:,None]*.2*pi
    t=np.linspace(0.,1.,17)[:,None,None]
    for j in range(23):
        az=2.*pi*j/23.+.019*sin(1.42*j)
        d=np.array([cos(az),sin(az),0.])
        w=np.cross(Z,d)
        tip=(15.+2.63*sin(1.71*j))*t
        mid=(21.9+5.67*np.sin(t*1.72))*d+(.41*t+sin(j)*t*t)*w+(7.+tip)*Z
        half=(.071+.94*np.sin(pi*t**.75)**.82)
        section=(.47*np.cos(angle)+.65*np.sin(angle)**2)*d+2.12*np.sin(angle)*w
        sweep("Crown scale %02d"%j,.001*(mid+half*section),mat)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    leaves=atlas(out)
    vein=plain("Rachis / straw green",(.079,.127,.022),.593)
    rhizome=plain("Crown / russet",(.104,.048,.018),.757)
    turn("Basal crown",[(11.,0.),(17.,.21),(22.,4.),(25.2,12.2),(23.4,19.),
                        (18.,24.6),(8.,27.3)],rhizome,count=84)
    crown_scales(plain("Crown / straw scales",(.187,.082,.032),.737))
    for k in range(21):
        stem(k,vein)
        blades(k,leaves)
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
