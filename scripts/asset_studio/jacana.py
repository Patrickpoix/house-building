"""Jacana B06. An original Strelitzia reginae cut stem, first open bloom."""
from pathlib import Path
from math import sin,cos,pi
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from carina import spathe,sepals,keel,epidermis
from corol import lamina,grid,reed
from saddler import unit
from worsted import plain
from orbifolia import sweep

ASSET="Jacana-B06"
ROOT=PROJECT/"assets"/"Studio"/ASSET
X=np.array((1.,0.,0.))
Y=np.array((0.,1.,0.))
Z=np.array((0.,0.,1.))


def folded(name,p,thickness,mat,band=None):
    a,b=np.gradient(p,axis=(0,1))
    lamina(name,p,unit(np.cross(a,b)),np.asarray(thickness)[...,None],mat,band)


def stalkpath(t):
    return np.stack((-16.1*np.sin(3.39*t)+3.4*t-14.62*t**11+7.2*t**35,4.1*np.sin(pi*t),401.*t),axis=-1)


def stalk_radius(t):
    return 6.22+.34*np.sin(3.03*t)+4.48*t**14


def scape(green):
    t=np.linspace(0.,.957,173)
    a=np.arange(88)*2*pi/88.
    r=stalk_radius(t[:,None])*(1.+.005*np.cos(19.*a)-.006*np.cos(11.*a))
    y=r*np.sin(a)
    x=.948*r*np.cos(a)
    p=stalkpath(t)[:,None,:]+np.stack((x,y,np.zeros_like(y)),axis=-1)
    p[0,:,2]=.131*(x[0]-np.min(x[0]))
    stem=sweep("Scape",p*.001,green)
    uv=stem.data.uv_layers.active.data
    coords=np.empty((len(uv),2),np.float32)
    uv.foreach_get("uv",coords.ravel())
    coords[:172*88*4]=coords[:172*88*4,::-1]*(.017,1.)
    uv.foreach_set("uv",coords.ravel())
    # Partially clasping sheath; the emerging seam follows the stem, not world Z.
    for k,(base,reach) in enumerate(((.123,.212),(.585,.246),(.797,.096))):
        u,v=grid(72,68)
        f=base+u*reach
        angle=.71+k*pi+.57*u+v*(3.044-2.84*u**1.97)
        radius=stalk_radius(f)+.032+.29*u**1.71+.47*u**9
        x=.948*radius*np.cos(angle)
        y=radius*np.sin(angle)
        lam=stalkpath(f)+np.stack((x,y,np.zeros_like(y)),axis=-1)
        folded("Sheath",lam,.213-.068*u,green)


def bract(mat):
    # Sweep a rolled sheet continuously around the neck of the scape. The lip begins
    # as a narrow seam, opens around the emerging ovary, then closes at the beak.
    u,v=grid(283,127)
    seed=22.*(.5+.5*np.cos(3.05*v+.68))
    s=236.*u+seed*(1.-u)**7
    hook=np.maximum(s-32.,0.)
    bend=np.clip(hook/21.,0.,pi/2.)
    run=np.maximum(hook-pi*10.5,0.)
    f=run/(236.-32.-pi*10.5)
    ease=(1.-np.cos(bend))**1.44*(1.+1.44*np.cos(bend))
    along=(349.6+np.minimum(s,32.))/401.
    path=stalkpath(along)
    path[:,:,0]+=21.*(1.-np.cos(bend))+run
    path[:,:,2]+=21.*np.sin(bend)+2.7*np.sin(5.8*f)**2-7.64*f**1.7+4.06*f**10
    path[:,:,1]+=1.15*np.sin(9.41*f)-.55*f
    tangent=unit(np.gradient(path,axis=0))
    normal=unit(np.cross(tangent,Y))
    growth=1.-np.exp(-u*35.)
    widen=stalk_radius(along)-.47+.58*growth+5.88*ease
    radius=widen*(1.-.986*f**1.22)
    angle=v*(3.105-1.081*ease*np.exp(-((f-.071)/.298)**2))
    back=.952+.143*ease-.035*f
    side=radius*np.sin(angle)*(1.-.027*growth*v)
    bottom=radius*(-back*np.cos(angle)+.032*v*ease+.026*np.cos(2.*angle)*growth)
    # Broaden the inside of the bend; avoid a circular plumbing-elbow silhouette.
    bottom-=1.12*np.exp(-((s-55.)/13.8)**2)*np.maximum(np.cos(angle),0.)**3
    p=path+Y*side[...,None]+normal*bottom[...,None]
    thick=(.042+.882*(radius/14.))*(1.-.47*abs(v)**4)*(.33+.67*growth)
    folded("Spathe",p,thick,mat)


def successor(skin,tip):
    # Only a narrow glimpse of the next, tightly rolled flower is visible.
    t=np.linspace(0.,1.,101)
    spine=np.stack((24.+82.*t,1.84*np.sin(pi*t),401.+6.68*np.sin(pi*t)+.84*t),axis=-1)
    reed("Closed bud",spine,3.1*(1.-t)+2.28*np.sin(pi*t)+.17,tip)
    u,v=grid(105,68)
    x=23.+81.*u
    y=1.84*np.sin(pi*u)
    z=401.+6.68*np.sin(pi*u)+.84*u
    a=v*(3.044-.59*np.sin(pi*u)**2)+.53*np.sin(3.61*u)
    r=3.24*(1.-u)+2.39*np.sin(pi*u)+.289
    points=np.stack(np.broadcast_arrays(x,y+r*np.sin(a),z-r*np.cos(a)),axis=-1)
    folded("Furled bract",points,.126,skin)


def crown(t):
    return np.stack((14.+19.73*t+2.4*np.sin(pi*t),-.77*t,392.31+29.44*t),axis=-1)


def standards(mat):
    # A cupped surface can fold back over the offset along its normal near a sharp
    # ridge. Instead give each section its own thickness axis in the local frame.
    org=crown(1.)
    for k,(ax,ay,length,radius,roll) in enumerate(((-.536,-.072,108.,10.38,.32),
                                                   (-.051,.192,121.,11.47,-.27),
                                                   (.397,-.345,99.,8.02,-.06))):
        u,v=grid(161,59)
        bend=np.sin(pi*u)
        contour=.016+.204*(1.-u)+np.sin(pi*u**.812)**.846
        turn=roll+.831*u+.193*np.sin(6.48*u+k)+.144*np.sin(17.*u+k)*u**3
        side=np.cos(turn)[...,None]*X+np.sin(turn)[...,None]*Y
        normal=np.cross(Z,side)
        x=(-5.5,1.,2.2)[k]+length*ax*u+(1.38,-2.2,2.2)[k]*bend+4.73*np.sin(u*2.*pi+k)*u
        y=(-1.27,4.85,-5.14)[k]+length*ay*u+(-3.35,6.82,-9.36)[k]*bend+3.4*np.sin(4.92*u+k)*u
        z=length*(1.-ax**2-ay**2)**.5*u-4.67
        mid=org+np.stack((x,y,z),axis=-1)
        height=(.553+.12*k)*v*v-.119*np.exp(-(v/.137)**2)
        height=height+.047*np.sin(10.8*v+4.6*u+k)*u+.021*np.sin(19.*v+4.*u)*u
        width=contour*radius*(1.+.058*np.sin(19.*u+k)*u+.125*v)
        f=mid+(v*width)[...,None]*side+(width*height)[...,None]*normal
        # For advancing Z and lateral side, their cross product is normal.
        lamina("Sepal "+str(k),f,normal,(.059+.359*contour*(1.-.61*abs(v)**3))[...,None],mat,k)


def beam(t):
    return np.stack((34.+88.*t,-.44-4.32*t+2.81*np.sin(pi*t),
                     419.9+44.2*t+11.21*np.sin(2.27*t)),axis=-1)


def arrow(mat,straw,ivory,violet):
    # Paired wings delimit a physical channel. Keep the pale style visible along its axis.
    for side in (-1.,1.):
        u,v=grid(129,58)
        t=(v+1.)*.5
        p=beam(u)
        tangent=unit(np.gradient(p,axis=0))
        normal=unit(np.cross(tangent,Y))
        wing=.15+1.83*(1.-u)+8.42*np.exp(-((u-.448)/.268)**2)
        wing*=1.+.32*np.exp(-((u-.358)/.065)**2)
        depth=(.755+3.91*np.sin(pi*(.106+.891*u))**.741)
        # Inner edge stands proud, then curls under into the lateral pennant.
        offset=.13+(.16+1.09*np.sin(pi*u))*np.sin(pi*t)+(.13+wing)*t*t
        offset+=1.67*(1.-np.exp(-13.7*t))*(1.-.75*u**15)
        height=depth*(.78-2.31*t+.26*np.sin(2.*pi*t))
        height+=.29*np.sin(12.8*u+side)*t
        ear=10.52*np.exp(-((u-.369)/.138)**2)*t**3
        p=p+Y*(offset*side)[...,None]+normal*height[...,None]-tangent*ear[...,None]
        folded("Wing",p,.11+.157*np.sin(pi*u),mat)
    t=np.linspace(0.,1.,90)
    reed("Style",beam(t),.386-.126*t,violet)
    for j in range(5):
        u=t*(.869+.016*cos(2.*j))
        off=(j-2)*.495*Y-(.96-.062*(j-2)**2)*Z
        p=beam(u)+off
        reed("Filament",p,.098+.053*t,straw)
        w=t*.277+u[-1]-.214
        q=beam(w)+off+.122*np.sin(pi*t[:,None])*Z
        reed("Anther",q,.076+.135*np.sin(pi*t)**.59,ivory)
    s=np.linspace(.994,1.306,52)
    v=np.linspace(0.,1.,len(s))
    tip=beam(s)
    tip+=((s-1.)**2)[:,None]*(76.*Z+32.*Y)
    for j in (-1,0,1):
        p=tip+(v[:,None]**1.32)*(2.46*j*Y+(.82-1.4*j*j)*Z+.93*j*X)
        reed("Stigma",p,.147+.124*np.sin(pi*v)**.736,ivory)
    u,v=grid(59,42)
    width=4.16*(.072+np.sin(pi*u)**.73)
    p=beam(0.)+np.stack(np.broadcast_arrays(15.*u+v*v*width,
                                           width*v,
                                           24.6*u),axis=-1)
    lamina("Nectary",p,-X,.153,mat)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    green=epidermis(out)
    skin=plain("Pale sheath",(.169,.265,.079),.467)
    straw=plain("Filaments",(.837,.559,.165),.482)
    violet=plain("Style",(.041,.017,.186),.341)
    ivory=plain("Anther ivory",(.862,.723,.443),.493)
    scape(green)
    bract(spathe(out))
    # Attach to the inner floor, not an assumed height on the outside surface.
    bpy.context.view_layer.update()
    cup=bpy.data.objects["Spathe"]
    found,point,normal,_=cup.ray_cast((.014,0.,.425),(0.,0.,-1.))
    if not found or normal.z<.6:
        raise ValueError("Missing inner spathe floor")
    t=np.linspace(0.,1.,74)
    path=crown(t)
    path[:,2]+=(point.z*1000.-.054-path[0,2])*(1.-t)**4
    r=7.03+1.17*np.sin(pi*t)-2.96*t**9-6.34*(1.-t)**8
    reed("Ovary",path,r,skin)
    successor(skin,plain("Folded corolla",(.637,.251,.047),.54))
    standards(sepals(out))
    arrow(keel(out),straw,ivory,violet)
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
