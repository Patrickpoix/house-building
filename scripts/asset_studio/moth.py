"""Lepal B02. One arching cut flowering spike, modelled in millimetres."""
from pathlib import Path
from math import pi,cos,sin,radians
import sys

import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from orbifolia import sweep
from orchid_skin import petal_set

ASSET="Lepal-B02"
ROOT=PROJECT/"assets"/"Studio"/ASSET
TAU=2*pi
UP=np.array([0.,0.,1.])


def unit(x):
    return x/np.linalg.norm(x,axis=-1,keepdims=True)


def xyz(a,b,c):
    return np.stack(np.broadcast_arrays(a,b,c),axis=-1)


def shell(name,mat,mid,thickness,normal):
    """Closed thin membrane: independent normals, matching vein direction on both sides."""
    nr,nc,_=mid.shape
    count=nr*nc
    h=.5*np.asarray(thickness)
    offset=normal*h[...,None]
    body=np.vstack(((mid+offset).reshape(-1,3),(mid-offset).reshape(-1,3)))
    grid=np.arange(count).reshape(nr,nc)
    loop=np.r_[grid[0,:-1],grid[:-1,-1],grid[-1,:0:-1],grid[:0:-1,0]]
    i=grid[:-1,:-1].ravel()
    upper=np.stack((i,i+nc,i+nc+1,i+1),axis=-1)
    edge=np.stack((loop,np.roll(loop,-1),np.roll(loop,-1)+count,loop+count),axis=-1)
    faces=np.vstack((upper,upper[:,::-1]+count,edge))
    indices=faces%count
    uv=np.stack(((indices%nc)/(nc-1),(indices//nc)/(nr-1)),axis=-1)
    uv[-len(edge):]=[(0,.66),(.01,.66),(.01,.668),(0,.668)]
    return surface(name,(body*.001).tolist(),faces.tolist(),uv,mat)


def tendon(name,mat,points,radii,n=16,fluting=0):
    path=unit(np.gradient(points,axis=0))
    axis=np.eye(3)[np.argmin(np.abs(path[0]))]
    th=np.arange(n)*TAU/n
    rr=(1+fluting*np.cos(th*3))[:,None]
    sections=[]
    for center,direction,r in zip(points,path,radii):
        axis=unit(axis-direction*np.dot(direction,axis))
        b=np.cross(direction,axis)
        section=axis*np.cos(th[:,None])+b*np.sin(th[:,None])
        sections.append((center+r*rr*section)*.001)
    return sweep(name,sections,mat)


def seed(name,mat,center,axes,radius,n=20):
    th=np.arange(n)*TAU/n
    disk=xyz(np.cos(th),np.sin(th),0.)
    rings=[.001*(center+(radius*(cos(a)*disk+sin(a)*UP))@axes)
           for a in np.linspace(-1.52,1.52,17)]
    return sweep(name,rings,mat)


def axes(yaw,pitch,roll):
    normal=np.array([sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)])
    right=unit(np.cross(UP,normal))
    across=right*cos(roll)+sin(roll)*np.cross(normal,right)
    return np.array([across,np.cross(normal,across),normal])


def flower(index,center,basis,scale,material):
    prefix=f"Bloom {index} / "
    def world(p):
        return center+(p*scale)@basis
    def bulb(key,color,point,radius):
        seed(prefix+key,material[color],world(np.array(point)),basis,np.array(radius)*scale)
    bulb("Receptacle","bract",(0,0,.76),(3.7,3.6,3.88))
    t=np.linspace(0,1,69)[:,None]
    u=np.linspace(-1,1,41)[None,:]
    def segment(name,angle,width,length,layer):
        # Cosine spacing keeps a rounded taper at both ends without a squared tip.
        t=.5-.49981*np.cos(np.linspace(0,pi,85)[:,None])
        theta=radians(angle+1.97*sin(index*2.5+angle*.04))
        phase=1.21*index+.75*theta
        bell=np.sin(pi*t)
        if layer==2:
            w=width*(.44+1.18*t)*bell**.49
            w*=1.+.021*np.sin(17.1*t+phase)*bell+.031*np.cos(phase*3.)
            look=2.83+5.38*np.sin(2.78*t)-1.76*t+2.31*u*u*t*bell**.63
            lift=(1.22*np.sin(t*8.8+u*2.1+phase)+.89*u)*t*bell**.5
        else:
            w=width*bell**(.49 if layer==0 else .81)*(.93+.12*np.sin(t*4))
            look=-.08+.62*layer-3.2*t+2.37*u*u*np.sin(pi*t)
            lift=.79*np.cos(phase+3.4*t)*t
        ripple=.56*np.sin(8.7*u+13*t+phase)+.183*np.sin(19*u-27*t+phase)
        run=(1.25 if layer==2 else 2.32)+length*t+1.05*np.sin(phase*4.3)*t*t
        across=w*u*(1+.162*u*np.sin(phase)+.013*np.sin(44*t+phase)*u*u)+2.20*t*t*np.sin(phase)
        z=look+lift+ripple*(u**4+t**6)*bell**.68+.49*np.exp(-u*u*19.)*bell
        points=xyz(cos(theta)*run-sin(theta)*across,
                   sin(theta)*run+cos(theta)*across,z)
        shell(prefix+name,material["white"],world(points),scale*(.241+.28*(1-t)),basis[2])
    segment("Dorsal sepal",90,13.6,36.,0)
    segment("East sepal",-42.,10.3,34.3,1)
    segment("West sepal",-138.,10.3,33.8,1)
    segment("East petal",10.,21.2,42.1,2)
    segment("West petal",170.,20.7,41.6,2)
    # A single arched column and anther cap above a three-part lip.
    r=np.linspace(0,1,28)
    tendon(prefix+"Column",material["wax"],world(xyz(.0,.54+3.56*np.sin(r*1.74),2.5+9.88*r)),
           scale*(1.87+.47*r+.33*np.sin(r*2.9)),26)
    bulb("Anther cap","white",(0,4.03,12.22),(2.145,1.94,1.59))
    bulb("Throat","wax",(0,-2.49,5.44),(2.83,2.61,4.18))
    bulb("Callus","yellow",(0,-4.14,10.05),(2.44,1.74,2.58))
    for sign,side in ((-1,"West"),(1,"East")):
        width=u*(.116+3.65*np.sin(pi*t)**.60)
        flank=sign*(1.26+7.04*t-.42*width+1.78*np.sin(pi*t))
        height=-4.57+6.47*t+.86*width
        depth=7.28+(8.72+.49*sign)*t+(.78*u*u-1.84*u)*np.sin(pi*t)+.87*np.sin(pi*t)
        shell(prefix+side+" lip",material["lip"],world(xyz(flank,height,depth)),.45*scale,sign*basis[2])
        # Rolled ridges carry colour in the epidermis rather than separate raised dots.
        distance=(.55+1.24*t)*sign
        radius=(.091+.865*np.sin(pi*t)**.65)
        crest=1.06*np.cos(u*1.98)+.136*np.sin(2*pi*t)
        keel=xyz(distance+u*radius,-5.06+3.96*t+.129*np.cos(pi*u)*np.sin(pi*t),
                 11.40+crest*(.18+1.58*np.sin(pi*t)**.7)+.791*t)
        width=.46+.12*np.sin(3*pi*t)
        shell(prefix+side+" keel",material["lip"],world(keel),width*scale,-basis[2])
        q=3.0+5.27*np.sin(2.71*r)+sign*.48*np.sin(2*r)
        curl=xyz(sign*q,-16.71-1.46*np.sin(TAU*r)+5.84*r*r,
                 18.86+4.1*r+.46*sign*r)
        tendon(prefix+side+" tendril",material["yellow"],world(curl),
               scale*(.49-.28*r-.17*r**7),12)
    middle=u*(2.14+4.05*np.exp(-((t-.55)/.16)**2)+1.58*t**4)
    lip=xyz(middle,-4.61-12.71*t,7.67+10.42*np.sin(t*pi*.52)+1.04*u*u)
    shell(prefix+"Lower lip",material["white"],world(lip),scale*(.46+.23*(1-t)),basis[2])


def axis(t):
    a=np.maximum(0,t)
    return xyz(-121+207*(1-np.cos(a)),4.1*np.sin(3.*t),120+207*(np.sin(a)+np.minimum(t,0)))


def spike(m):
    steps=np.linspace(-119.95/207,2.177,169)
    tendon("Spike",m["green"],axis(steps),np.linspace(2.59,1.23,len(steps)),28)
    # Alternating branch directions at the nodes; progressively smaller terminal buds.
    opening=[(.24,-1,-35,19,8,.933),(.63,1,9,10,-4,1.),
             (1.01,-1,-12,13,12,.939),(1.398,1,25,12,-9,.934),
             (1.73,-1,48,-9,13,.718)]
    for i,(t,sign,yaw,pitch,roll,scale) in enumerate(opening+[
            (1.907,1,26,4,0,.93),(2.065,-1,48,14,0,.72),(2.172,1,69,2,0,.53)],1):
        a=axis(np.array(t))
        tangent=unit(axis(np.array(t+.003))-a)
        side=unit(np.cross(tangent,np.array([0.,1.,0.])))
        frame=axes(*map(radians,(yaw,pitch,roll)))
        reach=23.7 if i<=5 else (16 if i<8 else 2.6)
        b=a+sign*side*reach+tangent*13.-UP*(.9*sin(t))+np.array([0.,-34.,0.])*scale
        q=np.linspace(0,1,24)[:,None]
        initial=a+sign*side*reach*.77+tangent*9.
        final=b-13.2*frame[2]
        curve=(1-q)**3*a+3*q*(1-q)**2*initial+3*q*q*(1-q)*final+q**3*b
        tendon(f"Pedicel {i}",m["green"],curve,scale*(1.08+.88*q[:,0]**3),18,.055)
        # A short clasping scale at each branch socket.
        blade=np.linspace(-1,1,13)[None,:]
        vein=unit(initial-a)
        span=unit(np.cross(UP,vein))
        norm=np.cross(vein,span)
        bract=a+q[:,:,None]*10*scale*vein+blade[...,None]*(.18+1.91*np.sin(q*pi))[:,:,None]*span
        bract+=((.81+1.28*q*q-1.35*blade**2*np.sin(pi*q))[:,:,None])*norm
        shell(f"Bract {i}",m["bract"],bract,.23,norm)
        if i<=5:
            flower(i,b,frame,scale,m)
        else:
            r=np.linspace(0,1,40)
            direction=unit(.55*frame[2]+.94*tangent-.31*UP-.093*sign*side)
            points=b+direction*r[:,None]*25.1*scale+UP*(2.2*scale*np.sin(pi*r[:,None]))
            bud=tendon(f"Bud {i}",m["bud"],points,
                       scale*(.48+7.96*np.sin(pi*r)**.567*(.90+.24*r)),42,-.038)
            # Sweep uses one unit per axial ring by default; use the full closed bud.
            layer=bud.data.uv_layers.active
            uv=np.empty(2*len(layer.data),np.float32)
            layer.data.foreach_get("uv",uv)
            coords=uv.reshape(-1,2)
            coords[:39*42*4,1]/=39
            coords[39*42*4:,:]=.5+.004*coords[39*42*4:,:]
            layer.data.foreach_set("uv",uv)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    spike(petal_set(out))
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
