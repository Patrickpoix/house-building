"""Largo S05. Deep-buttoned artist's piano bench in cordovan and smoked wood."""
from pathlib import Path
from math import pi
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import metal,turn
from carriage import plate
from worsted import plain
from scribe import roundrect
from lute_wood import tonewood,SPAN,WIDTH
from dovetail import veneer
from lune import surface
from capitone import cushion,aniline

ASSET="Largo-S05"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def leg(x,y,wood,brass,rubber):
    # The moulded shoulder is part of the leg, rather than a floating band.
    profile=[(15.2,21.),(15.61,23.2),(19.54,308.),(19.33,315.7),
             (18.93,317.8),(19.,319.11),(19.8,320.82),(21.82,322.),
             (22.8,323.7),(22.99,326.3),(22.99,339.4),(22.32,340.39)]
    layers=[]
    chart=[]
    for radius,z in profile:
        path=np.array(roundrect(radius*2.,radius*2.,radius*.218))
        step=np.linalg.norm(path-np.roll(path,1,axis=0),axis=1)
        v=np.r_[0.,np.cumsum(np.roll(step,-1))]
        chart.append(np.stack((np.full(len(v),z/SPAN),v/v[-1]),axis=1))
        layers.append(np.column_stack((path+[x,y],np.full(len(path),z))))
    coords=np.array(chart)
    m,n=np.shape(layers)[:2]
    verts=np.vstack(layers)
    ids=np.arange(m*n).reshape(m,n)
    idx=np.column_stack((ids,ids[:,0]))
    grid=np.stack((idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]),axis=2)
    sides=np.stack((coords[:-1,:-1],coords[:-1,1:],coords[1:,1:],coords[1:,:-1]),axis=2)
    faces=grid.reshape(-1,4).tolist()+[ids[0,::-1].tolist(),ids[-1].tolist()]
    charts=np.vstack((sides.reshape(-1,2),verts[ids[0,::-1],:2]/WIDTH,verts[ids[-1],:2]/WIDTH))
    surface("Taper",(.001*verts).tolist(),faces,charts,wood)
    plate("Ferrule",roundrect(32.,32.,4.1),18.1,(x,y,4.1),brass,.9)
    plate("Shoe",roundrect(30.4,30.4,4.),4.47,(x,y,0.),rubber,1.14)


def adjust(s,brass,ebony,nickel):
    axis=(s,0.,0.)
    origin=(0.,0.,375.)
    def ring(name,section,mat,knurl=0):
        return turn(name,section,mat,axis=axis,origin=origin,knurl=knurl,count=192)
    ring("Axle rose",[(23.,291.),(23.63,293.),(22.61,294.1),
                      (18.2,294.45),(16.41,295.81),(15.2,296.52)],brass)
    ring("Bushing",[(12.55,295.),(13.6,296.),(12.68,301.),(11.48,302.61),
                    (9.14,303.8),(7.9,304.)],ebony)
    ring("Spindle",[(7.,303.1),(7.,321.87)],nickel)
    ring("Handwheel",[(25.7,314.2),(28.57,315.),(30.8,317.42,1.02),
                      (31.8,320.9,1.48),(31.8,335.6,1.48),
                      (30.81,338.14,1.04),(28.52,339.93),(25.8,340.2),
                      (24.07,339.77),(23.15,338.4),(22.2,337.7),(1.25,337.7)],ebony,32)
    ring("Insert",[(18.,337.41),(18.91,338.02),(18.34,338.78),
                   (16.88,339.24),(16.22,338.51),(2.77,338.51)],brass)
    ring("Badge",[(14.61,338.34),(14.61,338.7),(14.08,339.13),
                  (7.07,339.14),(6.31,338.92),(1.,338.92)],ebony)
    ring("Hub screw",[(4.94,338.7),(4.94,339.52),(4.53,340.),(.86,340.04)],nickel)


def frame(out):
    _,wood=tonewood(out)
    ebony=plain("Lacquer",(.021,.018,.017),.29)
    brass=metal("Warm brushed alloy",(.683,.429,.199),.36)
    nickel=metal("Screw",(.371,.348,.293),.318)
    rubber=plain("Felt",(.036,.028,.024),.794)
    for s in (-1.,1.):
        for k in (-1.,1.):
            leg(s*257.,k*143.,wood,brass,rubber)
        adjust(s,brass,ebony,nickel)
    def tier(name,w,d,r,z,h,mat,bevel):
        slab=plate(name,roundrect(w,d,r),h,(0.,0.,z),mat,bevel)
        if mat==wood:
            veneer(slab,w,d,r)
    tier("Reveal",566.,349.,18.,338.41,6.,ebony,1.35)
    tier("Reed",568.,351.,19.,343.75,2.3,brass,.67)
    tier("Apron",585.,364.,21.,345.7,56.,wood,2.1)
    tier("Lip",585.,364.,21.,400.98,5.41,ebony,1.11)
    tier("Slide",551.,336.,18.,406.,18.4,ebony,2.66)
    tier("Gilt line",574.,362.,19.,423.68,2.8,brass,.74)
    tier("Pan",604.,378.,27.,426.,12.4,wood,2.64)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    frame(out)
    cushion(aniline(out))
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
