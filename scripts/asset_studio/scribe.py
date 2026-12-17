"""Scribe I02, a four-row mechanical typewriter. Tabletop study, no internal action rig."""
from pathlib import Path
from math import sin,cos,pi,atan
import bpy
import numpy as np
import sys

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from carriage import plate,block,rect,carriage,ribbon,basket,basket_angles,SIDE,FACING
from keyfield import board
from worsted import plain
from hide import lattice
from camera_finish import material
from meridian import metal,turn

ASSET="Scribe-I02"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def powder(out):
    rng=np.random.default_rng(11343)
    peel=.69*lattice(rng,242)+.236*lattice(rng,615)+.119*lattice(rng,977)
    haze=lattice(rng,12)
    enamel=np.array((.442,.616,.589),np.float32)
    pigment=enamel*(1.+(.012*peel+.005*haze)[...,None])
    return material(out,"Sea glass enamel",pigment,.349+.046*peel+.023*haze,.0123*peel,117.)


def finish(obj):
    # Triplanar box projection at constant physical grain, baked into loop UVs.
    mesh=obj.data
    xyz=np.asarray([v.co[:] for v in mesh.vertices])
    uv=[]
    for face in mesh.polygons:
        normal=np.abs(face.normal[:])
        u,v=((1,2),(0,2),(0,1))[np.argmax(normal)]
        for j in face.vertices:
            uv.append((xyz[j,u]/.117,xyz[j,v]/.117))
    mesh.uv_layers.active.data.foreach_set("uv",np.asarray(uv,np.float32).ravel())


def roundrect(w,d,r):
    return [(x+r*cos(a+u*pi/2),y+r*sin(a+u*pi/2))
            for u,(x,y) in enumerate(((w/2-r,d/2-r),(-w/2+r,d/2-r),(-w/2+r,-d/2+r),(w/2-r,-d/2+r)))
            for a in np.linspace(0,pi/2,15)]


def shell(out,gum,slate,bronze,steel):
    paint=powder(out)
    for x in (-115.,115.):
        for y in (-106.,108.):
            turn("Isolator",[(10.9,0),(12.,1.65),(12.,8.)],gum,origin=(x,y,0))
    plate("Skirt",roundrect(295,262,21),11,(0.,1.,6.5),slate,3.71)
    plate("Pinstripe",roundrect(295,262,21),1.75,(0.,1.,16.61),bronze,.434)
    finish(plate("Casework",roundrect(297,264,21),7.,(0.,1.,18.11),paint,2.88))
    plate("Key well",rect(249,110),3.2,(0.,-55.,38.1),gum,1.3,(atan(.357),0,0))
    finish(plate("Front apron",roundrect(284.,13.,6.),8.,(0.,-122.6,23.5),paint,2.35))
    shape=[(-123,22),(-121,28),(-101,32),(-62,40),(-24,52),(-7,58),(4,66),(16,71),
           (28,72),(66,72),(77,69),(86,58),(94,45),(119,41),(124,35),(124,22)]
    for side in (-1,1):
        finish(plate("Side runner",shape,21.,(135.*side-10.5,0.,0.),paint,1.79,SIDE))
        for y,z in ((-73,30),(34,51),(68,51),(111,32)):
            turn("Screw head",[(2.75,145.19),(2.75,145.71),(2.5,146.18),(1.,146.31)],
                 bronze,axis=(side,0,0),origin=(0,y,z),count=40)
            plate("Slot",rect(3.04,.677),.29,(side*146.267-.145,y,z),gum,.067,SIDE)
        finish(plate("Spool deck",roundrect(64.,82.,8.),47.8,(98.*side,36.,23.6),paint,3.53))
        turn("Seat bead",[(23.4,71.14),(24.62,71.14),(24.44,71.89),(23.86,72.26),(23.5,72.1)],
             bronze,hollow=True,origin=(106.*side,51.,0.))
        for i in range(4):
            plate("Vent",roundrect(22.,2.,.96),.355,(side*99.,i*4.+5.,71.26),slate,.125)
        turn("Space post",[(2.64,20.),(2.64,37.2)],steel,origin=(side*57.,-102.,0.),count=40)
    ivory=plain("Ivory spacebar",(.716,.649,.495),.337)
    plate("Space mount",roundrect(154.,15.,7.),3.6,(0.,-102.,34.),slate,1.35)
    plate("Spacebar",roundrect(156.,16.,7.),5.4,(0.,-102.,37.2),ivory,2.29)
    finish(plate("Carriage ledge",roundrect(272,39.,8.),23.9,(0.,111.5,23.5),paint,3.3))
    finish(plate("Key escutcheon",roundrect(246.,17.,7.),42.,(0.,3.,23.3),paint,3.96))
    plate("Beaded rim",roundrect(240.,1.84,.88),.84,(0.,6.,65.05),bronze,.27)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bronze=metal("Aged brass",(.732,.447,.218),.31)
    steel=metal("Chrome",(.682,.692,.662),.211)
    slate=metal("Black japan",(.054,.082,.091),.409)
    gum=plain("Black rubber",(.016,.019,.023),.512)
    shell(out,gum,slate,bronze,steel)
    board(out,bronze,steel)
    basket(out,steel,slate,bronze)
    ribbon(bronze,steel,slate)
    carriage(out,bronze,steel,gum,slate)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",ASSET,flush=True)


def verify(out,mode):
    """Sample one moving member at a time; the printing ribbon is parked, not animated."""
    from mathutils import Matrix
    from mathutils.bvhtree import BVHTree
    from lookdev import load
    scene=load(out,ASSET,mode)
    bpy.context.view_layer.update()
    mesh={o.name:o for o in scene.objects if o.type=="MESH"}
    points,faces,boxes={},{},{}
    for key,obj in mesh.items():
        m=np.asarray(obj.matrix_world)
        local=np.array([v.co[:] for v in obj.data.vertices])
        points[key]=local@m[:3,:3].T+m[:3,3]
        faces[key]=[tuple(f.vertices) for f in obj.data.polygons]
        boxes[key]=(points[key].min(axis=0),points[key].max(axis=0))

    def tree(name,vertices):
        return BVHTree.FromPolygons(vertices.tolist(),faces[name])

    static={k:tree(k,p) for k,p in points.items()}
    for key in static:
        if not key.startswith("Car "):
            continue
        lo,hi=boxes[key]
        other=[k for k,(l,h) in boxes.items() if not k.startswith(("Car ","Guide rod"))
               and np.all(lo[1:]<h[1:]) and np.all(hi[1:]>l[1:])]
        if not other:
            continue
        for offset in range(-40,41):
            body=tree(key,points[key]+(.00254*offset,0.,0.))
            for k in other:
                if body.overlap(static[k]):
                    raise ValueError((key,k,"carriage pitch",offset))
    targets=[]
    for i,u in enumerate(basket_angles()):
        pivot=.001*np.array((55.*sin(u),89.,98.-55.*cos(u)))
        axis=cos(u),0.,sin(u)
        pair="Typebar %02d"%i,"Slug %02d"%i
        assert static[pair[0]].overlap(static[pair[1]])
        assert static[pair[0]].overlap(static["Felt bed"])
        other=[k for k in static if k not in pair and k not in ("Felt bed","Pivot arc","Fulcrum segment")]
        for degree in range(91):
            rot=np.asarray(Matrix.Rotation(-degree*pi/180.,3,axis))
            for key in pair:
                body=tree(key,(points[key]-pivot)@rot.T+pivot)
                for k in other:
                    if body.overlap(static[k]):
                        raise ValueError((key,k,"stroke angle",degree))
        m=np.asarray(mesh[pair[1]].matrix_world)
        center=m[:3,:3]@np.array((0.,.00155,.00535))+m[:3,3]
        targets.append((rot@(center-pivot)+pivot)*1000.)
        assert np.max(np.abs(rot@m[:3,0]-(1.,0.,0.)))<1e-5
    err=np.max(np.abs(np.array(targets)-(0.,93.8,98.)))
    if err>.001:
        raise ValueError(("primary die error mm",err))
    print("MOTION",mode,len(targets),"bars, 81 carriage stops; max axis error mm",err,flush=True)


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
    if sys.argv[-1]=="verify":
        for mode in ("blend","glb"):
            verify(output,mode)
    else:
        output.mkdir(parents=True,exist_ok=False)
        build(output)
