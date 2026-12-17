"""Noria V02: lantern-frame sand glass, one static pour."""
from pathlib import Path
import sys
from math import pi
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from echo import crown
from meridian import turn,metal
from worsted import plain
from lune import surface
from saddler import unit
from orbifolia import sweep
from granular import Z,wet,material_pair,banks,jet

ASSET="Noria-V02"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def glass():
    lens=crown("Clear cylinder",(.77,.962,.923),.089,.00126,.057)
    # Offset the inner meridian in its local normal direction to preserve wall thickness.
    contour=wet()
    n=unit(np.gradient(contour,axis=0))[:,::-1]*np.array((1.,-1.))
    outside=contour+1.26*n
    a=np.arange(152)*pi/76
    cs,sn=np.cos(a),np.sin(a)
    panels=[]
    uv=[]
    verts=[]
    for path in (outside,contour[::-1]):
        ids=np.arange(len(path)*len(a)).reshape(len(path),len(a))+len(verts)
        for r,z in path:
            verts.extend(np.c_[r*cs,r*sn,np.full_like(a,z+Z)])
        nxt=np.roll(ids,-1,axis=1)
        q=np.stack((ids[:-1],nxt[:-1],nxt[1:],ids[1:]),axis=-1).reshape(-1,4)
        panels.extend(q.tolist())
        u,v=np.meshgrid(np.linspace(0.,1.,len(a)+1),np.linspace(.01,.99,len(path)))
        xy=np.stack((u,v),axis=-1)
        quv=np.stack((xy[:-1,:-1],xy[:-1,1:],xy[1:,1:],xy[1:,:-1]),axis=2)
        uv.extend(quv.reshape(-1,2))
        for k,sign in ((0,-1),(-1,1)):
            pole=len(verts)
            verts.append((0.,0.,Z+path[k,1]))
            for i in range(len(a)):
                panels.append((pole,ids[k,i],ids[k,(i+sign)%len(a)]))
                uv.extend([(0.,0.),(1.,0.),(0.,1.)])
    surface("Shell",(.001*np.array(verts)).tolist(),panels,uv,lens)


def lantern():
    finish=plain("Midnight porcelain",(.011,.056,.071),.282)
    brass=metal("Champagne brass",(.68,.417,.186),.289)
    rubber=plain("Silicone",(.024,.029,.027),.644)
    cap=[(5.,.88),(28.,.88),(31.,.79),(34.,.79),(36.,1.2),(37.8,1.97),
         (38.72,2.68),(39.,3.31),(39.,4.),(38.34,4.26),(38.34,5.61),
         (39.,5.86),(39.,7.55),(38.73,8.26),(38.12,8.97),(36.92,9.52),
         (35.,9.8),(30.,9.8),(24.,9.73),(20.,10.35),(18.,10.53),
         (17.92,10.87),(17.37,11.09),(12.,11.13),(3.,11.13)]
    for facing in (1.,-1.):
        end=(0.,0.,Z*(1.-facing))
        axis=(0.,0.,facing)
        turn("End plate",cap,finish,axis=axis,origin=end,count=224)
        turn("Contact band",[(29.8,.26),(30.16,.04),(30.46,0.),(32.,0.),(32.39,.23),
                            (32.46,.46),(32.46,.97),(29.8,.97)],rubber,
             axis=axis,origin=end,count=168,hollow=True)
        turn("Inlay",[(38.12,4.2),(38.8,4.2),(38.89,4.33),(38.89,5.51),(38.8,5.64),
                     (38.12,5.64)],brass,axis=axis,origin=end,hollow=True,count=224)
        turn("Cushion",[(4.,11.),(16.3,11.),(16.66,11.24),(16.66,12.43),
                        (16.3,12.8),(8.,12.8)],rubber,origin=end,axis=axis)
        turn("Bezel",[(16.46,10.71),(17.56,10.71),(17.56,11.85),(17.38,12.05),
                      (16.46,12.05)],brass,axis=axis,origin=end,hollow=True)
        for side in (-1.,1.):
            p=(33.6*side,0.,end[2])
            turn("Socket",[(.6,9.66),(3.89,9.66),(4.14,9.88),(4.14,10.59),
                           (3.78,10.92),(3.37,11.),(3.37,11.94),(3.,12.21),
                           (2.94,13.06),(3.21,13.22),(3.11,15.43),(2.97,15.59),
                           (2.29,15.71)],brass,origin=p,axis=axis,count=96)
    t=np.linspace(0.,1.,222)
    a=np.arange(96)*pi/48
    h=np.sin(t*pi)
    for side in (1.,-1.):
        p=np.stack((side*(33.6-8.14*h*h),side*5.74*h*np.sin(2.*pi*t),
                    15.59+(2.*Z-31.18)*t),axis=-1)
        tangent=unit(np.gradient(p,axis=0))
        u=unit(np.cross(tangent,(0.,1.,0.)))
        v=np.cross(tangent,u)
        r=2.48-.561*h*h
        star=1.-.097*(.5+.5*np.cos(12.*a-3.*h[:,None]))**2
        ray=u[:,None,:]*np.cos(a)[None,:,None]+v[:,None,:]*np.sin(a)[None,:,None]
        rings=p[:,None,:]+r[:,None,None]*star[:,:,None]*ray
        sweep("Reed",.001*rings,brass)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    lantern()
    glass()
    fine,tones=material_pair(out)
    banks(fine,tones)
    jet(tones)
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
