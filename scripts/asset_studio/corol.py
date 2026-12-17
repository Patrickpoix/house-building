"""Corol B04. A single cut stem, guard petals and a globular petaloid centre."""
from math import pi,sin,cos
from pathlib import Path
import numpy as np
import bpy
import sys

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from worsted import plain
from meridian import turn
from orbifolia import sweep
from saddler import unit
from petal_silk import blush,spring

ASSET="Corol-B04"
ROOT=PROJECT/"assets"/"Studio"/ASSET
CENTRE=np.array((4.,-3.,292.))
TILT=.489
FRAME=np.array(((1.,0.,0.),(0.,cos(TILT),-sin(TILT)),(0.,sin(TILT),cos(TILT))))


def grid(m,n):
    return np.linspace(0.,1.,m)[:,None],np.linspace(-1.,1.,n)[None,:]


def lamina(name,points,normals,thickness,mat,band=None):
    m,n=points.shape[:2]
    u,v=grid(m,n)
    y=.5+.46*v if band is None else (band+.5+.46*v)/3.
    atlas=np.stack(np.broadcast_arrays(.017+.965*u,y),axis=-1).reshape(-1,2)
    xy=np.vstack((atlas,atlas))
    h=.5*thickness*normals
    verts=.001*np.stack((points+h,points-h)).reshape(-1,3)
    i=np.arange(m*n).reshape(m,n)
    faces=np.stack((i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]),axis=-1).reshape(-1,4)
    p=np.r_[i[:-1,0],i[-1,:-1],i[:0:-1,-1],i[0,:0:-1]]
    q=np.roll(p,-1)
    edge=np.stack((p,p+m*n,q+m*n,q),axis=-1)
    # Matching diagonals stop the two skins taking opposite shortcuts
    # across a folded rim during export.
    front=np.vstack((faces[:,[0,1,2]],faces[:,[0,2,3]]))
    skin=np.vstack((front,front[:,::-1]+m*n))
    border=xy[edge]
    border[:,1:3]+=(.00083,.00052)
    coords=np.vstack((xy[skin].reshape(-1,2),border.reshape(-1,2)))
    return surface(name,verts.tolist(),skin.tolist()+edge.tolist(),coords,mat)


def polar(radius,a,b):
    return np.stack(np.broadcast_arrays(radius*np.cos(a)*np.cos(b),radius*np.sin(a)*np.cos(b),
                                         radius*np.sin(b)),axis=-1)


def petals(mat):
    rng=np.random.default_rng(1204)
    # Each layer shingles around one latitude. Warp adjacent angles together
    # so edge waves need not cut into the neighbouring layer.
    layers=[(8,.052,60.),(9,.265,55.),(14,.466,47.3),(17,.647,45.9),
            (18,.84,48.5),(15,1.017,52.),(11,1.189,54.),(8,1.351,55.),(6,1.478,54.),(4,1.543,55.)]
    for k,(n,angle,width) in enumerate(layers):
        u,v=grid(38,41 if k<2 else 30)
        for j in range(n):
            phase=rng.uniform(0.,2.*pi)
            shift=2.*pi*j/n+k*2.397+.033*sin(k+2.*j)
            reach=width*rng.uniform(.906,1.079)
            ragged=(.96*np.sin(9.*v+phase)+.63*np.sin(16.*v+2.14*phase)
                    +.33*np.sin(31.*v+phase)+.15*np.sin(53.*v+2.*phase))
            notch=2.03*np.exp(-((v-.31*sin(phase))/.119)**2)
            length=reach-10.85-(6.7 if k<2 else 4.91)*v**4+1.41*v*sin(phase)
            s=10.93+u*length+u**5*((.291 if k<2 else .519)*ragged-.71*notch)
            s+=u*u*(1.44*np.cos(4.36*v-.95*phase)+.71*np.sin(3.*v+phase))
            spread=.177+1.056*np.sin(.643*pi*u**.85)**.81
            a=shift+v*spread*pi/n
            a=a+.227*np.sin(2.*angle+.084*s)+.036*np.sin(5.*a+angle)+.015*u*np.sin(phase)
            fan=.078 if k<2 else (.057 if k<7 else .036)
            fluting=np.sin(8.7*v+phase+1.23*u)+.39*np.sin(22.*v+1.87*phase+1.35*u)
            b=angle+fan*(v+.18*v*v)+(.019*sin(phase)+.017*fluting)*u**1.6
            f=np.clip((s-11.)/49.,0.,1.)
            curve=.213*f**3-.104*np.sin(pi*f)+.039*np.sin(3.*a+.036*s)
            b=b+.021*np.sin(5.*a+2.*angle+.037*s)+(1.-angle/1.57)*curve
            if k>=8:
                # At the pole reduce the fold amplitude instead of pinching
                # the petal margins against the axis.
                gain=.027 if k==8 else .009
                b=angle+gain*(v+.17*fluting+.16*sin(phase))-.014*np.sin(3.03*f)
                a+=.822*f*f
            centre=polar(s,a,b)
            # An uneven crown rather than a circular, stencil-cut silhouette.
            x,y,z=np.moveaxis(centre,-1,0)
            centre[:,:,2]+=f*(2.32*np.sin(.127*x+.021*y)+1.24*np.cos(.117*y+.024*z))
            centre[:,:,0]+=f*1.33*np.sin(.157*y+.018*x)
            centre[:,:,1]+=f*1.29*np.cos(.097*x+.033*z)
            normals=polar(1.,a,b+pi/2.)
            lamina(("Guard" if k<2 else "Inner")+" %02d-%02d"%(k,j),
                    CENTRE+centre@FRAME.T,normals@FRAME.T,.158 if k<2 else .111,
                    mat,2 if k>=7 else int(rng.choice([0,1,2],p=(.56,.34,.1) if k<2 else (.45,.22,.33))))

def green_cup(mat):
    u,v=grid(41,25)
    for row,n in enumerate((4,3)):
        for j in range(n):
            a=2.*pi*j/n+row*.71+v*(.17+.38*np.sin(pi*u)**.631)
            b=(-.304,-.576)[row]+.102*v*v+.031*np.cos(6.*u+2.*j)
            s=10.67+u*(7.7+8.9*row+1.31*cos(2.*j))
            lamina("Sepal" if row==0 else "Bract",CENTRE+polar(s,a,b)@FRAME.T,
                    polar(1.,a,b+pi/2.)@FRAME.T,.31,mat)


def stemline(t):
    return np.stack((4.*t+6.8*np.sin(t*pi*1.73)*np.sin(t*pi),
                     -3.*t+7.3*np.sin(t*pi*2.4)*np.sin(t*pi)+14.2*t**4*(1.-t),
                     292.*t),axis=-1)


def reed(name,p,r,skin):
    normal=unit(np.gradient(p,axis=0))
    side=unit(np.cross(normal,np.array([0.,1.,0.])))
    across=np.cross(normal,side)
    a=np.arange(28)*2*pi/28
    ring=side[:,None,:]*np.cos(a)[None,:,None]+across[:,None,:]*np.sin(a)[None,:,None]
    sweep(name,.001*(p[:,None,:]+r[:,None,None]*ring),skin)


def leaves(mat,stalk):
    up=np.array([0.,0.,1.])
    for k,(h,phase) in enumerate(((.563,3.10),(.682,.27))):
        org=stemline(np.asarray(h))
        rad=np.array((cos(phase),sin(phase),0.))
        v=np.linspace(0.,1.,35)
        shaft=org+v[:,None]*(34.*rad+33.*up)+5.*np.sin(pi*v[:,None])*up
        reed("Petiole",shaft,1.39-.46*v,stalk)
        for j in (-1,0,1):
            a=phase+.735*j
            e=np.array([cos(a),sin(a),0.])
            side=np.cross(up,e)
            p=shaft[-1]+v[:,None]*(9.*e+5.*up)
            reed("Petiolule",p,.818-.24*v,stalk)
            u,x=grid(62,27)
            length=75.+12.6*(1.-j*j)+4.1*sin(j+2*k)
            contour=.009+np.sin(pi*u**.88)**.824
            width=(11.4+1.22*cos(j+2.*k))*contour*x
            crown=4.7*contour*abs(x)**1.28+.39*np.exp(-(x/.079)**2)
            tilt=.094*np.sin(18.*u+1.53*k+j)+.21*sin(3.*k+j)
            lift=length*(.44*u-.69*u**2)+crown+width*tilt+.17*x*x*np.sin(32.*u+j)
            points=(p[-1]+length*u[:,:,None]*e+width[:,:,None]*side+lift[:,:,None]*up)
            normals=up
            lamina("Leaflet",points,normals,.238,mat)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    silk=blush(out)
    green=spring(out)
    stalk=plain("Stalk",(.045,.103,.016),.521)
    t=np.linspace(0.,1.,121)
    reed("Cut stem",stemline(t),2.85-.67*t+.33*t**18,stalk)
    arc=np.linspace(-1.562,1.562,52)
    turn("Receptacle",[(11.32*cos(a),11.32*sin(a)) for a in arc],stalk,origin=CENTRE)
    leaves(green,stalk)
    green_cup(green)
    petals(silk)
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
