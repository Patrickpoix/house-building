"""Virel M01: a direct-drive hand-cranked mechanical music box. Dimensions in mm."""
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import metal,turn,profile
from nacre import panel,stud
from sixway import heartwood,ribbon
from echo import mounting
from orin import block
from worsted import plain
from gearworks import PHRASE,AXIS,SIDE,DRUM,CRANK,Z,LANES,PITCHES,gearset,studs

ASSET="Virel-M01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
UP=(0.,0.,1.)


def stand(out,m):
    wood=heartwood(out)
    def rail(w,d,r,z,h,bevel):
        ob=panel("Resonator",w,d,r,h,(0.,-4.5,z),UP,wood,bevel)
        mesh=ob.data
        # Longitudinal grain on the faces; unfold the edges by their projection.
        for f in mesh.polygons:
            n=np.argmax(np.abs(f.normal))
            for i in f.loop_indices:
                x,y,k=mesh.vertices[mesh.loops[i].vertex_index].co
                if n==2:
                    uv=x,y
                elif n==1:
                    uv=x,y+np.sign(y)*(h*.001-k)
                else:
                    uv=x+np.sign(x)*(h*.001-k),y
                mesh.uv_layers.active.data[i].uv=(.5+uv[0]/.311,.5+uv[1]/.311)
    for x in (-42.,42.):
        for y in (-32.,23.):
            turn("Damping foot",[(3.8,0.),(4.1,.29),(4.1,1.71)],m["black"],origin=(x,y,0))
    rail(103.,74.,7.,1.6,2.35,.88)
    panel("Wire band",102.4,73.4,6.7,.61,(0.,-4.5,3.82),UP,m["honey"],.12)
    rail(104.,75.,7.5,4.34,4.82,1.37)
    panel("Flange",92.,64.,4.1,1.27,(0.,-5.,9.01),UP,m["iron"],.41)
    panel("Bedplate",91.1,63.1,3.65,.87,(0.,-5.,10.13),UP,m["brass"],.23)
    for x in (-41.,41.):
        for y in (-32.5,22.5):
            stud((x,y,11.),UP,m)


def bearing(x,y,m):
    # The bushing axis is free of the pedestal. Two narrow webs support its rim.
    for side in (-1.,1.):
        path=[(.19,10.8),(5.87,10.8),(5.51,14.21),(4.31,29.21),
              (2.97,30.12),(.42,28.23)]
        ob=profile("Web",[(y+side*u,z) for u,z in path],4.62,0.,m["brass"],.32)
        ob.rotation_euler=SIDE.to_euler()
        ob.location.x=(x-2.31)*.001
    ring=[(5.12,-2.26),(5.4,-1.92),(5.4,1.92),(5.12,2.26),(3.6,2.26),(3.6,-2.26)]
    turn("Journal",ring,m["brass"],origin=(x,y,Z),axis=AXIS,hollow=True)
    turn("Bushing",[(3.51,-2.71),(3.71,-2.5),(3.71,2.51),(3.51,2.71),
         (2.34,2.71),(2.29,2.63),(2.29,-2.63),(2.34,-2.71)],
         m["iron"],origin=(x,y,Z),axis=AXIS,hollow=True)
    panel("Foot",6.7,19.,1.35,2.13,(x,y,10.86),UP,m["brass"],.43)
    for sense in (-1.,1.):
        stud((x,y+sense*7.54,12.99),UP,m)


def cylinder(out,m):
    for side in (-1.,1.):
        bearing(side*34.,DRUM,m)
    # The turned texture wraps once; V follows the tool feed along the spindle.
    a=np.arange(192)*2.*pi/192
    rings=[]
    for x,r in ((-28.,13.07),(-27.72,13.34),(-27.57,13.4),(27.57,13.4),(27.72,13.34),(28.,13.07)):
        rings.append(np.column_stack((np.full_like(a,x),DRUM+r*np.cos(a),Z+r*np.sin(a))))
    ob=ribbon("Cylinder",np.asarray(rings),mounting(out),2.*pi*13.4)
    uv=ob.data.uv_layers.active.data
    for i in range((len(rings)-1)*len(a)*4):
        u,v=uv[i].uv
        uv[i].uv=(v,.1+u*(2.*pi*13.4/72.))
    studs(m["silver"])
    for side in (-1.,1.):
        ax=(side,0.,0.)
        def cap(name,shape,finish):
            turn(name,shape,m[finish],axis=ax,origin=(0.,DRUM,Z))
        cap("End cheek",[(13.03,27.87),(13.52,28.03),(13.52,28.6),
             (13.18,28.78),(12.74,28.78),(12.65,28.65),(12.41,28.65),
             (12.32,28.78),(11.8,28.78),(11.39,28.37)],"brass")
        cap("Cup",[(10.96,28.29),(10.64,28.41),(6.21,28.46),(5.51,28.73),
             (4.91,29.4),(4.13,30.01),(3.34,30.11)],"iron")
        cap("Retainer",[(2.72,29.99),(2.85,30.2),(2.85,30.74),(2.71,30.86)],"silver")
    turn("Drum axle",[(1.95,-38.07),(2.2,-37.8),(2.2,43.81),(1.96,44.08)],
         m["silver"],axis=AXIS,origin=(0.,DRUM,Z))
    stud((44.08,DRUM,Z),AXIS,m)
    stud((-38.07,DRUM,Z),(-1.,0.,0.),m)


def crank(m):
    bearing(34.,CRANK,m)
    gearset(m["honey"],m["iron"])
    at=(0.,CRANK,Z)
    turn("Crank arbor",[(1.99,30.08),(2.2,30.29),(2.2,45.1)],m["silver"],origin=at,axis=AXIS)
    turn("Keeper",[(2.8,30.),(3.13,30.22),(3.13,30.89),(2.94,31.08)],
         m["iron"],origin=at,axis=AXIS)
    turn("Crank boss",[(3.78,42.79),(4.06,43.12),(4.06,44.1),(3.71,44.65)],
         m["honey"],origin=at,axis=AXIS)
    reach=15.3
    path=[(3.71*cos(a),3.71*sin(a)) for a in np.linspace(.48,pi-.48,16)+pi]
    path.extend([(2.28,6.1),(2.16,10.2)])
    path.extend((2.9*cos(a),reach+2.9*sin(a)) for a in np.linspace(-.5,pi+.5,24))
    path.extend([(-2.16,10.2),(-2.28,6.1)])
    ob=profile("Crank",path,2.26,0.,m["honey"],.32)
    ob.rotation_euler=SIDE.to_euler()
    ob.location=Vector((44.45,CRANK,Z))*.001
    stud((46.71,CRANK,Z),AXIS,m)
    grip=(0.,CRANK,Z+reach)
    turn("Grip pin",[(1.46,46.49),(1.46,65.17),(1.32,65.37)],m["silver"],origin=grip,axis=AXIS)
    section=[(2.38,47.17),(2.96,47.38),(3.16,47.72),(3.21,48.1),(3.21,48.44)]
    for t in np.linspace(.01,.99,26):
        section.append((3.21+.88*t-.91*sin(pi*t)**1.45,48.44+t*14.84))
    section.extend([(4.09,63.28),(4.02,63.73),(3.68,64.09),(3.,64.19),
                    (1.56,64.19),(1.56,47.17)])
    turn("Free grip",section,m["black"],axis=AXIS,origin=grip,hollow=True)
    turn("Cap",[(2.29,64.39),(2.58,64.61),(2.58,65.24),(2.47,65.38),(1.6,65.52)],
         m["honey"],axis=AXIS,origin=grip)


def roll(m):
    # The ornament is the pin schedule itself, unfolded once, low notes at the bottom.
    face=(0.,-1.,0.)
    for z in (15.65,25.85):
        panel("Score rule",48.,.32,.14,.19,(0.,-34.89,z),face,m["honey"],.048)
    for step,chord in enumerate(PHRASE):
        for lane in chord:
            pos=((step-30.)*.739,-34.95,20.75+(lane-8.5)*.497)
            turn("Score",[(.241,-.047),(.241,.068),(.211,.106)],m["honey"],
                 origin=pos,axis=face,count=20)


def comb(m):
    roll(m)
    panel("Comb seat",56.,7.3,1.66,19.82,(0.,-31.3,10.84),UP,m["iron"],.45)
    panel("Clamp",56.,6.37,1.5,3.06,(0.,-31.3,30.51),UP,m["iron"],.31)
    for x in (-21.,0.,21.):
        stud((x,-31.3,33.57),UP,m)
    for i,(x,semitone) in enumerate(zip(LANES,PITCHES)):
        # Nominal cantilever scaling only; no attempt at acoustic calibration.
        root=-5.04-23.*2**(-semitone/24.)
        block("Heel",x,(root-29.)/2,28.98,2.93,root+29.,3.34,m["iron"],.12)
        width=1.06-.17*i/17.
        path=[(x-1.22,root-.61),(x+1.22,root-.61),(x+width,root+1.5),
              (x+width,-5.26),(x+width-.19,-5.04),(x-width+.19,-5.04),
              (x-width,-5.26),(x-width,root+1.5)]
        profile("Tine %02d"%i,path,.46,Z-.23,m["silver"],.068)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    m=dict(black=plain("Bakelite",(.015,.019,.017),.256),
           brass=metal("Cast brass",(.519,.303,.111),.324),
           honey=metal("Rolled brass",(.862,.55,.202),.227),
           iron=metal("Blued steel",(.103,.151,.201),.283),
           silver=metal("Spring steel",(.561,.628,.687),.279))
    stand(out,m)
    cylinder(out,m)
    crank(m)
    comb(m)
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
