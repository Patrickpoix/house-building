"""Zephyr B09 | an interrupted clock of Taraxacum officinale."""
from pathlib import Path
import sys
from math import pi
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from orbifolia import sweep
from worsted import plain
from anemochory import CENTER,FRUIT_BASE,frame,seeds,pappus,hairs_mesh
from floret import scape,collar,globe,pigment,chart,stipple,medallion

ASSET="Zephyr-B09"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def fruit(j,d,others,skin,ivory,straw,down):
    rng=np.random.default_rng(4087+j)
    a,b=frame(d)
    # Compressed body, with longitudinal valleys and ascending rows
    # of teeth toward the beak. Relief and pigment share a meridian.
    n=65
    u=np.arange(n)*2.*pi/n
    t=np.linspace(0.,1.,65)[:,None]
    v=a*np.cos(u[:,None])+.789*b*np.sin(u[:,None])
    length=rng.uniform(2.915,3.166)
    r=rng.uniform(.394,.444)*np.interp(t,[0.,.07,.275,.537,.682,.788,.854,.932,1.],
                                      [.32,.49,.85,.958,1.,.914,.691,.433,.252])
    moving=u+.044*np.sin(5.3*t+1.567*j)+.02*np.sin(.9*j+12.*t)
    groove=(.5+.5*np.cos(5.*moving))**8
    ridge=(.5+.5*np.cos(13.*moving))**1.81
    tooth=(.5+.5*np.cos(2.*pi*13.41*t+.66*np.sin(5.*u+.836*j)))**1.7
    gate=np.clip((t-.507)*12.,0.,1.)*np.clip((.862-t)*12.,0.,1.)
    spines=tooth*gate*ridge
    reach=r*(.91-.118*groove+.108*ridge)+.073*spines
    place=CENTER+(FRUIT_BASE+length*t+.046*spines)[...,None]*d
    body=sweep("Fruit %03d"%j,.001*(place+reach[...,None]*v),skin)
    chart(body,n,.019+.962*t[:,0])
    hub=FRUIT_BASE+length+rng.uniform(7.62,8.99)
    start=FRUIT_BASE+length-.067
    v=np.cos(u[:,None])*a+np.sin(u[:,None])*b
    rings=[CENTER+x*d+y*v for x,y in [(start,.063),(start+.08,.089),(start+.271,.076),
                                        (start+1.4,.054),(hub-.54,.047),(hub-.183,.051),
                                        (hub-.121,.082),(hub-.065,.11)]]
    sweep("Beak %03d"%j,.001*np.asarray(rings)[:,::5],ivory)
    profile=[(-.115,.087),(-.082,.224),(-.052,.321),(-.021,.354),(.019,.351),
             (.043,.292),(.059,.19),(.074,.132),(.068,.108),(.062,.079),(.092,.059),(.106,.029),(.093,.024)]
    relief=np.sin(8.*u+2.7*j)+.71*np.cos(12.*u+1.78*j)
    rings=[CENTER+(hub+x+.006*relief*(.3 if y>.288 else 1.))[:,None]*d+
           y*(1.+.014*relief[:,None])*v for x,y in profile]
    seat=sweep("Seat %03d"%j,.001*np.asarray(rings),straw)
    medallion(seat,rings,CENTER+hub*d,a,b)
    hair=pappus(d,others,hub,rng.integers(91,105),rng)
    hairs_mesh("Pappus %03d"%j,hair,down,rng)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    plant,bracts,core,skin=pigment(out)
    ivory=plain("Straw beak",(.724,.582,.342),.634)
    straw=stipple(out)
    down=plain("Silver",(.831,.795,.696),.621)
    shader=down.node_tree.nodes["Principled BSDF"].inputs
    shader["Sheen Weight"].default_value=1.
    shader["Sheen Tint"].default_value=(.242,.237,.216,1.)
    shader["Sheen Roughness"].default_value=.593
    rays,keep=seeds()
    scape(plant)
    globe(core,rays,keep)
    collar(bracts)
    live=rays[keep]
    for i,d in enumerate(live):
        fruit(i,d,np.delete(live,i,axis=0),skin,ivory,straw,down)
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
