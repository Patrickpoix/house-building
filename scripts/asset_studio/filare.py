"""Filare M03. Enamelled hand-wheel sewing machine, atelier display model."""
from pathlib import Path
from math import pi,cos,sin
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn,metal
from casting import body,casting,enamel
from shuttle import bed,flywheel
from silk_path import line,needle,reel,guides,threading
from worsted import plain
from carriage import FACING,plate
from scribe import roundrect
from keyfield import ALPHA


ASSET="Filare-M03"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def contour(name,x,z,brass,r,side=-1):
    # Bed the raised trim in the same isosurface as the casting.
    lo,hi=np.zeros_like(x),np.full_like(x,56.)
    for _ in range(16):
        y=.5*(lo+hi)
        inside=casting(x,y,z)<0.
        lo=np.where(inside,y,lo)
        hi=np.where(inside,hi,y)
    line(name,np.column_stack((x,side*(lo-.041),z)),r,brass,10)


def gilding(brass):
    for i,letter in enumerate("FILARE"):
        for stroke in ALPHA[letter]:
            for a,b in zip(stroke,stroke[1:]):
                px=-38.24+9.4*i
                p=np.linspace(a,b,18)
                contour("Letter",px+p[:,0]*1.15,172.+p[:,1]*1.07,brass,.429)
    for side in (-1,1):
        for j in (-1,1):
            x=np.linspace(-71.,59.,143)
            centre=176.+7.4*((x+122.)/244.)**2
            z=centre+j*(9.+2.*np.sin(pi*(x+71.)/130.))
            contour("Cartouche rule",x,z,brass,.271,side)
            t=np.linspace(.0,1.,103)
            for s in (-1.,1.):
                c=-6.+s*49.
                xx=c+s*(13.*t+3.*np.sin(2.*pi*t))
                zz=177.42+.033*(xx+12.)+j*(7.43*(1.-t)+1.85*np.sin(2.*pi*t))
                contour("Arabesque",xx,zz,brass,.353,side)
            # Gold line tapering into the foot of the standard.
            z=np.linspace(58.,147.,112)
            x=99.+5.7*np.sin((z-55.)*.018)+j*(16.7+3.9*np.cos(z*.048))
            contour("Fluting",x,z,brass,.28,side)
    for side in (-1.,1.):
        t=np.linspace(0.,1.,81)
        x=-125.+side*(8.3+2.73*np.sin(pi*t)-5.2*t)
        z=111.+77.21*t
        contour("Cheek rule",x,z,brass,.251,-1)
        x=-125.+side*(6.34+3.48*np.sin(1.5*pi*t))
        contour("Flourish",x,118.+14.7*t,brass,.28,-1)
    for k in range(7):
        t=np.linspace(0.,2.*pi-.062,76)
        a=2.*pi*k/7.
        x=-6.+10.*np.cos(t)+6.*cos(a)
        z=178.+2.92*np.sin(t)+4.*sin(a)
        contour("Seat filigree",x,z,brass,.226,1)


def trim(ink,brass,steel):
    # Ridge-mounted oval badge with no brand or serial copied from a reference.
    centre=(102.,0.,177.)
    def disk(name,profile,mat,hollow=False):
        turn(name,profile,mat,origin=centre,axis=(0.,-1.,0.),hollow=hollow)
    disk("Badge seat",[(15.8,29.),(16.23,38.5),(15.84,39.47),(14.9,40.55)],brass)
    disk("Medallion",[(13.7,40.11),(13.42,40.8),(12.72,41.5)],ink)
    disk("Ring",[(10.33,41.36),(11.12,41.36),(10.78,41.89),(10.58,41.89)],brass,True)
    disk("Button",[(3.66,41.26),(3.71,42.14),(3.,42.55)],brass)
    for j in range(12):
        t=2.*pi*j/12.
        turn("Star",[(1.03,41.36),(.98,41.81),(.56,42.)],brass,
             origin=(102.+7.1*cos(t),0.,177.+7.1*sin(t)),axis=(0.,-1.,0.),count=24)
    plate("Regulator",roundrect(17.1,55.,8.),6.,(103.,-26.,103.),steel,.54,FACING)
    plate("Register",roundrect(5.9,38.,2.85),.54,(103.,-31.83,103.),ink,.26,FACING)
    turn("Regulator stem",[(2.15,31.8),(2.15,42.)],brass,origin=(103.,0.,110.),axis=(0.,-1.,0.))
    turn("Stop nut",[(6.41,40.),(6.6,41.,.465),(6.63,44.21,.465),(5.81,45.41)],steel,
         knurl=34,origin=(103.,0.,110.),axis=(0.,-1.,0.))
    for level in (81.,125.):
        turn("Plate screw",[(1.91,31.9),(1.95,32.61),(1.6,32.87)],brass,
             origin=(103.,0.,level),axis=(0.,-1.,0.))
    for k in range(13):
        z=87.+2.66*k
        turn("Short scale",[(.207,0.),(.207,3.8 if k%3==0 else 2.02)],ink,
             origin=(106.54,-32.,z),axis=(1.,0.,0.),count=12)
    turn("Pressure nut",[(7.,201.),(7.78,205.),(7.33,206.),(4.42,206.68),
                         (4.44,212.),(6.28,212.9,.389),(6.24,217.,.391),(5.91,217.42)],
         steel,knurl=36,origin=(-120.,8.,0.))


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    ink=enamel(out)
    steel=metal("Nickel",(.623,.651,.637),.263)
    brass=metal("Champagne",(.788,.468,.148),.318)
    black=plain("Ebonite",(.022,.019,.016),.269)
    _,dark=bed(out,ink,brass,steel,black)
    body(ink)
    gilding(brass)
    trim(black,brass,steel)
    flywheel(ink,steel,brass,dark)
    needle(steel,brass)
    yarn=reel(out,steel,brass)
    guides(brass,steel,black)
    threading(yarn,steel)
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
