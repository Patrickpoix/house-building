"""Maris G01. Closed presentation study of a framed overnight case; dimensions in mm."""
from math import pi
from pathlib import Path
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn,profile,metal
from worsted import plain
from saddler import panels,edging,saddle,aniline,unit

ASSET="Maris-G01"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def barrel():
    # Section runs from the centre of the gusset to the middle of the long panel.
    # Distribute vertices on straight runs and rounded corners independently.
    t=np.linspace(0.,1.,157)[:,None]
    h=8.+178.*t
    a=163.+6.2*np.sin(pi*t)-9.3*t*t
    b=66.+6.5*np.sin(pi*t)-55.3*t**2.74
    rx=22.-13.*t**2
    ry=.285*b
    gather=np.sin(pi*t)**.68
    pinch=34.*np.sin(pi*t**1.52)**.8
    def quadrant(s,j):
        g=(np.arange(36)[None,:]+.5)/36
        r=np.arange(22)[None,:]*pi/44
        q=(np.arange(88)[None,:]+.5)/88
        drop=pinch*np.exp(-(g/.52)**2.32)*np.cos(g*pi/2)**2
        x=np.hstack((a-drop,a-rx*(1-np.cos(r)),(a-rx)*(1-q)))
        y=np.hstack(((b-ry)*g,b-ry*(1-np.sin(r)),b+0.*q))
        dy=y/b
        edge=np.exp(-((a-x-31.)/33.)**2)
        sway=.72*np.sin(4.3*pi*t+2.*j+2.7*x/165.)+.47*np.cos(3.8*pi*t-s*4.*x/165.)
        trough=14.+(a-x)*.54
        dirx=(h-trough+5.*np.sin(x*.063+j*s))
        tuck=2.4*np.exp(-(dirx/8.)**2)-2.1*np.exp(-((dirx-9.)/5.5)**2)
        y+=dy**3*gather*(1.4*sway+edge*tuck*(1.61+.25*j*s))
        x+=.85*gather*np.sin(dy*7.+.8*s+5.*t)*(x/a)**3
        z=h+gather*.95*np.sin(2*pi*t+.014*x)*dy**4
        return np.stack((s*x,j*y,z),axis=2)
    quads=[]
    for s,j in ((1,1),(-1,1),(-1,-1),(1,-1)):
        section=quadrant(s,j)
        if s*j<0:
            section=section[:,::-1]
        quads.append(section)
    return np.concatenate(quads,axis=1)


def body(m,paths):
    shell=barrel()
    n=shell.shape[1]
    cuts=(54,n//2-55,n//2+54,n-55)
    panels("Gusseted shell",shell,m["hide"],cuts)
    normals=unit(np.cross(np.roll(shell,-1,axis=1)-np.roll(shell,1,axis=1),np.gradient(shell,axis=0)))
    for i in cuts:
        a=shell[:,i]
        b=normals[:,i]
        edging("Rolled vertical piping",a+.31*b,b,1.22,m["edge"])
        j=i+(6 if i in (54,n//2+54) else -6)
        paths.append((shell[7:147,j],normals[7:147,j]))
    for row in (6,147):
        for start in (61,n//2+61):
            end=start+n//2-122
            paths.append((shell[row,start:end],normals[row,start:end]))
    for row in (1,154):
        for start in (0,n//2):
            idx=np.arange(start,start+n//2+1)%n
            a=shell[row,idx]
            b=normals[row,idx]
            edging("Welt",a+.32*b,b,1.24,m["edge"])

    for i in (-1,1):
        for j in (-1,1):
            turn("Base stud",[(3.,0),(4.71,0),(5.,.46),(6.43,5.69),(6.43,6.88),(5.,7.)],
                 m["brass"],origin=(136*i,46*j,0),count=72)
    plinth=np.stack([shell[0]*np.array((u,v,0))+np.array((0.,0.,h)) for u,v,h in
                      ((.974,.955,6.),(.99,.978,6.),(.995,.988,6.56),
                       (1.,.999,7.64),(1.,.999,8.24),(.997,.992,8.74))])
    panels("Turned base",plinth,m["edge"])


def plate(name,x,y,z,w,d,h,mat,bevel):
    coords=[(x+u*w/2,y+v*d/2) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
    return profile(name,coords,h,z,mat,bevel)


def frame(m):
    for j in (-1,1):
        plate("Rail lip",0,j*6.25,184.,313.,12.,3.46,m["dark"],1.19)
        plate("Crown rail",0,j*6.25,186.,311.,12.,9.,m["brass"],1.76)
        plate("Enamel face",0,j*12.03,188.23,292.,1.22,4.32,m["edge"],.482)
        for s in (-1,1):
            turn("Rail screw",[(1.08,12.54),(1.14,12.79),(1.04,13.18),(.55,13.28)],
                 m["brass"],origin=(141.*s,0,190.42),axis=(0,j,0),count=40)
    for s in (-1,1):
        turn("Pivot plate",[(7.49,153.8),(8.24,154.),(8.24,156.73),(7.58,157.44)],
             m["brass"],origin=(0,0,186.),axis=(s,0,0))
        turn("Pivot inset",[(6.14,157.16),(6.58,157.38),(6.04,157.75),(5.,157.86)],
             m["dark"],origin=(0,0,186.),axis=(s,0,0))
        turn("Pivot",[(2.71,157.7),(3.03,157.83),(2.92,158.36),(2.,158.7)],
             m["brass"],origin=(0,0,186.),axis=(s,0,0))
    plate("Latch plate",0,-12.,183.73,40.,5.,12.35,m["brass"],1.42)
    plate("Latch receiver",0,6.,194.2,33.5,11.,2.8,m["brass"],.86)
    plate("Flip clasp",0,-2.6,195.83,25.,22.,2.82,m["brass"],.87)
    plate("Thumb tab",0,-14.,189.,25.,3.76,9.65,m["brass"],1.1)
    turn("Catch pin",[(1.11,-15.6),(1.74,-15.6),(1.74,15.6),(1.11,15.6)],
         m["dark"],origin=(0,5.,197.6),axis=(1,0,0),count=72)
    for j in (-1,1):
        plate("Knuckle",j*14.47,5.,196.5,3.56,5.54,3.,m["brass"],.93)
    for z in (191.,193.,195.):
        plate("Grip fluting",0,-15.86,z,19.62,.53,.71,m["dark"],.158)

def grip(m,paths):
    # The handle sits on the rear half, clear of the narrow opening across the crown.
    r=72.
    for j in (-1,1):
        plate("Handle footing",j*r,6.1,194.56,27.26,11.5,4.69,m["brass"],1.35)
        plate("Handle ferrule",j*r,6.3,197.64,15.6,12.3,14.6,m["dark"],1.76)
        plate("Inlaid collar",j*r,6.3,209.68,15.8,12.5,2.16,m["brass"],.65)
        turn("Button",[(2.11,5.96),(2.66,6.06),(2.68,6.33),(2.08,6.89),(1.,6.93)],
             m["brass"],origin=(j*r,6.3,203.09),axis=(0,-1,0),count=72)
    t=np.linspace(-pi/2,pi/2,183)
    center=np.stack((r*np.sin(t),np.full_like(t,6.3),210.+54.*np.cos(t)),axis=1)
    side=np.tile((0.,1.,0.),(len(t),1))
    out=unit(np.cross(np.gradient(center,axis=0),side))
    u=np.arange(60)*pi/30
    def rounded(x):
        return np.sign(x)*np.abs(x)**.67
    a=5.4+2.45*np.cos(t)**1.8
    b=5.21+1.13*np.cos(t)**2
    rings=(center[:,None,:]+(side*a[:,None])[:,None,:]*rounded(np.cos(u))[None,:,None]
           +(out*b[:,None])[:,None,:]*rounded(np.sin(u))[None,:,None])
    panels("Arched grip",rings,m["hide"])
    for i in (0,30):
        sign=1 if i==0 else -1
        edging("Handle seam",rings[:,i],side*sign,.56,m["edge"])
        for k in ((i+3)%60,(i-3)%60):
            paths.append((rings[4:-4,k],side[4:-4]*sign))


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    m=dict(hide=aniline(out),edge=plain("Burnished edge",(.011,.022,.017),.394),
           thread=plain("Waxed linen",(.432,.282,.152),.654),
           brass=metal("Soft brass",(.546,.329,.148),.335),
           dark=metal("Oxide",(.074,.068,.061),.381))
    paths=[]
    body(m,paths)
    frame(m)
    grip(m,paths)
    saddle(paths,m["thread"])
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
