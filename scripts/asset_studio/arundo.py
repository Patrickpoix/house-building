"""Arundo W01. Bent magazine sling with solid hexagonal cane webbing."""
from pathlib import Path
from math import pi,sin,cos
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn,metal
from orbifolia import sweep
from saddler import unit
from worsted import plain
from orin import block
from sixway import HALF_S,HALF_X,roll,straw,weave,ribbon,heartwood

ASSET="Arundo-W01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
X=np.array((1.,0.,0.))
END=roll(0.,HALF_S+5.,0.)
BREADTH=185.


def bent_path(path,rad,name,mat):
    t=unit(np.gradient(path,axis=0))
    a=np.arange(24)[None,:,None]*pi/12.
    section=X*np.cos(a)+np.cross(t,X)[:,None,:]*np.sin(a)
    return sweep(name,.001*(path[:,None,:]+rad*section),mat)


def rails(wood,bronze,brass):
    # The sling ends disappear into the two rails, with a curved edge bead.
    s=np.linspace(-HALF_S,HALF_S,226)
    for side in (-1,1):
        path=roll(side*(HALF_X+.64),s,0.)
        bent_path(path,3.91,"Binding",bronze)
        y=side*END[1];z=END[2]
        a=np.arange(64)[None,:]*pi/32.
        x=np.array([-177.,-176.7,-175.6,-174.,174.,175.6,176.7,177.])[:,None]
        r=np.array([10.5,11.3,11.68,11.8,11.8,11.68,11.3,10.5])[:,None]
        rings=np.stack(np.broadcast_arrays(x,y+r*np.cos(a),z+r*np.sin(a)),axis=2)
        ribbon("Turned top rail",rings,wood,311.,side*.273)
        for sign in (-1,1):
            axis=(sign,0,0)
            turn("End ferrule",[(12.1,167.),(12.5,167.48),(12.5,177.3),
                 (12.2,178.2),(11.37,178.7),(11.37,190.),
                 (10.9,190.9),(10.9,192.15),(10.35,192.68),(8.6,192.77)],
                 bronze,origin=(0,y,z),axis=axis)
            turn("Ferrule line",[(11.91,169.5),(12.63,169.5),(12.63,170.62),(11.91,170.62)],
                 brass,origin=(0,y,z),axis=axis,hollow=True)
            turn("Pin",[(5.41,187.6),(5.95,187.93),(5.95,188.98),(5.63,189.35),
                 (4.83,189.41),(4.27,189.63),(3.41,190.48),(2.38,190.96),(.82,191.11)],
                 brass,origin=(5.*sign,y,z),axis=axis)
    return y,z


def sled(side,y,z,metal,feet):
    x=BREADTH*side
    # Bend the foot rail and run both uprights back towards the top ferrules.
    r=23.
    height=9.
    angle=np.linspace(.079,pi*.5,28)
    bend=np.stack((np.full_like(angle,x),96.+r*np.cos(angle),
                   height+r*(1.-np.sin(angle))),axis=-1)
    half=np.vstack(([x,y,z-6.6],bend))
    path=np.vstack((half*np.array([1.,-1.,1.]),half[::-1]))
    bent_path(path,6.46,"Continuous base",metal)
    for sign in (-1,1):
        block("Floor pad",x,sign*76.,0.,11.4,25.,4.41,feet,1.08)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    cane=straw(out)
    wood=heartwood(out)
    bronze=metal("Patinated rail",(.087,.063,.048),.321)
    brass=metal("Brass / spun edge",(.713,.438,.163),.276)
    rubber=plain("Felt",(.036,.034,.03),.753)
    weave(cane)
    y,z=rails(wood,bronze,brass)
    for side in (-1,1):
        sled(side,y,z,bronze,rubber)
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
