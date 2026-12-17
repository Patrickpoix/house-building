"""Dovetail M02. A beltless manual deck and a fictional LP."""
from pathlib import Path
from math import cos,sin,pi
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import metal,turn
from worsted import plain
from carriage import plate,block
from scribe import roundrect
from lute_wood import tonewood,SPAN,WIDTH
from instrument_face import Print,FIELD
from camera_finish import plane,material
from keyfield import inscribe
from lacquer import pressing
from pickup import arm,TOP

ASSET="Dovetail-M02"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def veneer(obj,w,d,r):
    # Continuous ribbon on a rounded rectangle. Close with an integer number
    # of repeats at the back; keep the edges of each UV face on the same turn.
    me=obj.data
    a,b=w*.5-r,d*.5-r
    q=.5*pi*r
    length=4.*(a+b+q)
    repeats=round(length/SPAN)

    def station(x,y):
        if -a<=x<=a:
            return a-x if y>0. else 3.*a+2.*b+2.*q+x
        if x<0.:
            if y>=b:
                return 2.*a+r*np.arctan2(-a-x,y-b)
            if y<=-b:
                return 2.*a+2.*b+q+r*np.arctan2(-b-y,-a-x)
            return 2.*a+q+b-y
        if y<=-b:
            return 4.*a+2.*b+2.*q+r*np.arctan2(x-a,-b-y)
        if y>=b:
            return 4.*a+4.*b+3.*q+r*np.arctan2(y-b,x-a)
        return 4.*a+3.*b+3.*q+y

    xyz=1000.*np.array([v.co[:] for v in me.vertices])
    u=np.array([station(x,y)/length for x,y,z in xyz])
    uv=[]
    for face in me.polygons:
        ids=list(face.vertices)
        p=xyz[ids]
        if np.ptp(p[:,2])<.0001:
            uv.extend(p[:,:2]/(SPAN,WIDTH))
        else:
            s=u[ids]
            if np.ptp(s)>.5:
                s=np.where(s<.5,s+1.,s)
            uv.extend(zip(s*repeats,p[:,2]/WIDTH))
    me.uv_layers.active.data.foreach_set("uv",np.array(uv,np.float32).ravel())


def base(out,mat):
    black,aluminium,brass,coat,rubber=mat
    wood,dark=tonewood(out)
    veneer(plate("Quartered plinth",roundrect(439.,367.,22.),33.4,(42.,6.,22.2),wood,1.9),439.,367.,22.)
    veneer(plate("Floating base",roundrect(423.,351.,18.),5.6,(42.,6.,16.8),dark,1.),423.,351.,18.)
    plate("Upper gasket",roundrect(434.,362.,19.),2.4,(42.,6.,55.4),rubber,.41)
    plate("Lacquered deck",roundrect(439.,367.,22.),6.5,(42.,6.,57.5),coat,1.)
    for x in (-138.,222.):
        for y in (-136.,147.):
            turn("Isolator",[(5.,1.34),(16.,.21),(17.,0.),(20.,0.),(21.,.75),
                 (21.35,1.87),(21.35,15.),(21.,17.34),(4.,17.34)],rubber,origin=(x,y,0.))
            turn("Foot collar",[(21.,6.44),(21.72,6.44),(22.22,7.),(22.22,14.6),
                 (21.72,15.1),(21.,15.1)],aluminium,origin=(x,y,0.),hollow=True)
    for x in (-111.,-91.,161.):
        turn("Rear socket",[(3.3,0.),(5.76,0.),(5.76,2.28),(5.32,2.57),(4.65,2.57),
            (4.65,9.3),(4.45,9.52),(3.33,9.52)],brass if x<0. else black,axis=(0,1,0),
            origin=(x,189.,38.),hollow=True)
        tone=plain("Socket ring",(.38,.023,.017) if x==-91. else (.5,.47,.4),.46)
        turn("Insulator",[(1.63,1.),(3.47,1.),(3.47,9.),(1.63,9.)],tone,axis=(0,1,0),
             origin=(x,189.,38.),hollow=True)


def table(mat):
    black,aluminium,brass,coat,rubber=mat
    turn("Bearing",[(4.,62.),(43.,62.),(43.,66.4),(41.,67.),(28.,67.),
                    (28.,71.7),(3.53,71.7),(3.53,101.2),(3.39,101.7),(2.7,102.),
                    (1.3,102.04)],aluminium)
    turn("Lower flywheel",[(3.62,71.4),(27.87,71.4),(28.13,69.6),(143.,69.6),
                   (147.,70.2),(149.,71.6),(149.,75.6),(3.62,75.6)],black,hollow=True,count=576)
    turn("Turned rim",[(3.62,75.41),(149.,75.41),(150.,76.01),(150.,88.65),
                   (149.74,89.),(148.97,89.5),(3.62,89.5)],aluminium,hollow=True,count=768)
    for z in (77.3,78.4):
        turn("Rim reveal",[(149.86,z),(150.11,z),(150.11,z+.41),(149.86,z+.41)],
             black,hollow=True,count=512)
    turn("Decoupling mat",[(3.65,89.34),(147.,89.34),(147.6,89.9),(147.6,93.6),
         (146.9,94.12),(3.65,94.12)],rubber,hollow=True,count=576)


def selector(out,mat):
    black,aluminium,brass,coat,rubber=mat
    face=Print()
    for j,label in enumerate(("0","33","45")):
        a=(j-1)*pi/3
        inscribe(face,label,18.4*sin(a),18.4*cos(a),2.42)
        face.line((15.*sin(a),15.*cos(a)),(16.2*sin(a),16.2*cos(a)),.34,j==1)
    base=np.array([.034,.043,.046])*(1.-face.ink[...,None])+face.ink[...,None]*np.array([.87,.81,.72])
    base+=face.accent[...,None]*np.array([.83,.364,.105])
    ring=material(out,"Speed plate",base,.44-.08*face.ink,-.022*face.ink,FIELD)
    origin=(-143.,-141.,64.)
    dial=turn("Speed scale",[(3.1,-.2),(21.8,-.2),(22.,.55),(21.7,.88),(3.1,.88)],
              ring,hollow=True,origin=origin,count=196)
    plane(dial)
    turn("Selector",[(2.,-.4),(3.01,-.4),(3.01,1.15),(12.8,1.15),(13.16,1.56),
         (13.16,3.1),(13.49,3.24,.357),(13.49,10.5,.357),(13.12,10.64),(13.12,11.2),
         (12.51,11.63),(2.,11.63)],aluminium,origin=origin,knurl=72)
    block("Speed index",(-143.,-132.,75.56),.697,6.1,.15,black,.044)
    turn("Power surround",[(6.,-.3),(14.,-.3),(14.,1.13),(13.52,1.48),(6.,1.48)],black,
         origin=(217.,-138.,64.),hollow=True)
    turn("Power",[(3.,1.28),(11.53,1.28),(11.53,2.33),(11.22,2.64),(2.,2.64)],
         brass,origin=(217.,-138.,64.))


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    black=metal("Charcoal",(.036,.048,.057),.328)
    metalwork=metal("Milled aluminium",(.546,.557,.548),.303)
    brass=metal("Champagne",(.618,.372,.193),.328)
    coat=plain("Eucalyptus enamel",(.126,.215,.211),.338)
    mat=(black,metalwork,brass,coat,plain("Black rubber",(.018,.019,.018),.683))
    base(out,mat)
    table(mat)
    selector(out,mat)
    tip=arm(mat)
    pressing(out,TOP,tip)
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
