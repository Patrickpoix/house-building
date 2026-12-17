"""Meridian I01: 100-division mechanical travel indicator, built in mm, stored in metres."""
from pathlib import Path
from math import pi, sin, cos, radians
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
PROJECT=Path.cwd()
sys.path[:0]=[str(HERE),str(PROJECT/"scripts")]
from instrument_face import printed, SUB, FIELD, COUNTER
from worsted import plain
from lune import surface
from orbifolia import sweep

ASSET="Meridian-I01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
TAU=2*pi


def metal(name,color,roughness):
    mat=plain(name,color,roughness)
    shader=mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value=1
    shader.inputs["Anisotropic"].default_value=.28
    return mat


def turn(name,section,mat,*,origin=(0,0,0),axis=(0,0,1),hollow=False,knurl=0,count=128):
    n=knurl*6 if knurl else count
    angles=np.arange(n)*TAU/n
    unit=np.column_stack((np.cos(angles),np.sin(angles)))
    rings=[]
    for radius,z,*cut in section:
        r=radius if not cut else radius-cut[0]*(.5+.5*np.cos(angles*knurl))**1.5
        xy=unit*r if np.ndim(r)==0 else unit*r[:,None]
        rings.append(.001*np.column_stack((xy,np.full(n,z))))
    if hollow:
        faces,uv=[],[]
        for k in range(len(rings)):
            h=(k+1)%len(rings)
            for i in range(n):
                j=(i+1)%n
                faces.append((k*n+i,k*n+j,h*n+j,h*n+i))
                uv.extend(((i/n,k),((i+1)/n,k),((i+1)/n,k+1),(i/n,k+1)))
        obj=surface(name,np.vstack(rings).tolist(),faces,uv,mat)
    else:
        obj=sweep(name,rings,mat)
    obj.location=Vector(origin)*.001
    obj.rotation_euler=Vector((0,0,1)).rotation_difference(Vector(axis)).to_euler()
    return obj


def profile(name,pts,depth,z,mat,bevel=.026):
    # Solid sheet profile with a machined break on both edges. Origin is its pivot.
    pts=list(pts)
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1]))<0:
        pts.reverse()
    n=len(pts)
    verts=[(x*.001,y*.001,d*.001) for d in (0,depth) for x,y in pts]
    faces,uv=[],[]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,j+n,i+n))
        uv.extend(((0,0),(1,0),(1,1),(0,1)))
    for face in (tuple(reversed(range(n))),tuple(range(n,2*n))):
        faces.append(face)
        uv.extend(pts[j%n] for j in face)
    obj=surface(name,verts,faces,uv,mat)
    obj.location.z=.001*z
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new("Rolled edge","BEVEL")
    mod.width=bevel*.001
    mod.segments=3
    mod.limit_method="ANGLE"
    bpy.ops.object.modifier_apply(modifier=mod.name)
    tri=obj.modifiers.new("Resolve silhouette","TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    return obj


def case(graphite,chrome,brass,rubber):
    turn("01 / Flat caseback",[(21.8,0),(23.6,0),(23.92,.08),(24.25,.32),
         (24.41,.76),(24.41,1.25),(24.26,1.43),(23.8,1.5)],chrome)
    turn("02 / Rear gasket",[(23.7,1.41),(24.18,1.41),(24.31,1.53),(24.31,1.68),
         (24.2,1.76),(23.5,1.76)],rubber)
    turn("03 / Satin case",[(23.4,1.72),(24.78,1.72),(25.3,1.84),(25.87,2.17),
         (26.17,2.64),(26.26,3.22),(26.26,12.15),(26.2,12.34),(25.91,12.50),
         (25.2,12.55),(25.15,15.04),(24.9,15.16),(24,15.16)],chrome)
    turn("04 / Bezel carrier",[(25.19,12.55),(27.15,12.55),(27.48,12.87),(27.48,13.36),
         (27.2,13.55),(25.19,13.55)],graphite,hollow=True)
    turn("05 / Bezel shoulder",[(25.17,13.5),(27.6,13.5),(28.32,13.78),(28.6,14.07),
         (28.6,14.43),(28.4,14.62),(25.17,14.62)],chrome,hollow=True)
    turn("06 / 156-cut knurled bezel",[
        (25.19,14.62),(28.3,14.62),(28.61,14.73),(28.70,14.91,.08),
        (29,15.25,.285),(29,19.46,.285),(28.76,19.83,.09),(28.53,20.03),
        (28.15,20.25),(27.2,20.25),(26.85,20.12),(25.66,19.06),(25.19,18.97)],
        graphite,hollow=True,knurl=156)
    turn("07 / Polished chamfer",[(25.5,18.78),(26.1,19.23),(26.6,19.77),
         (26.51,19.95),(26.28,19.95),(25.91,19.68),(25.42,19.26)],
         chrome,hollow=True)
    turn("08 / Crystal seat",[(24.77,15.14),(25.12,15.14),(25.19,18.49),
         (24.91,18.55),(24.53,18.55),(24.44,18.42),(24.44,15.48)],rubber,hollow=True)
    turn("09 / Retaining wire",[(24.61,19.25),(25.49,19.25),(25.61,19.39),
         (25.51,19.55),(24.79,19.55),(24.51,19.39)],brass,hollow=True)


def instrument(out,graphite,chrome,brass,ruby,black):
    dial=turn("10 / Opal dial",[(23.8,15.15),(24.83,15.15),(24.83,15.57),
              (24.75,15.62),(24.33,15.62)],printed(out),count=256)
    for loop in dial.data.loops:
        co=dial.data.vertices[loop.vertex_index].co
        dial.data.uv_layers.active.data[loop.index].uv=(.5+co.x*1000/FIELD,.5+co.y*1000/FIELD)
    turn("11 / Subdial collar",[(.6,15.61),(.99,15.61),(1.04,15.74),(.98,15.91),(.71,15.91)],
         brass,origin=(*SUB,0),count=72)
    short=profile("12 / Millimetres",[(-.11,-1.65),(-.41,-1.4),(-.32,1.1),(-.06,5.21),
          (.06,5.21),(.32,1.1),(.41,-1.4),(.11,-1.65)],.155,15.94,ruby)
    short.location.x,short.location.y=SUB[0]*.001,SUB[1]*.001
    turn("13 / Subdial arbor",[(.22,15.76),(.38,15.76),(.48,16.12),(.48,16.25),
         (.4,16.34),(.2,16.36)],chrome,origin=(*SUB,0),count=64)
    turn("14 / Main shaft",[(.68,15.57),(1.63,15.57),(1.74,15.81),(1.58,15.99),
         (.82,16.03),(.82,16.78),(.68,16.86)],brass)
    hand=profile("15 / Hundredths",[(-.72,-3.7),(-1.02,-3.44),(-1.02,-2.69),(-.56,-1.85),
          (-.50,3.7),(-.18,19.5),(-.058,23.29),(.058,23.29),(.18,19.5),
          (.5,3.7),(.56,-1.85),(1.02,-2.69),(1.02,-3.44),(.72,-3.7)],.24,16.75,black)
    turn("16 / Arbor boss",[(.9,16.88),(1.43,16.88),(1.57,17.04),(1.54,17.29),
         (1.23,17.52),(.75,17.52)],graphite)
    turn("17 / Arbor cap",[(.38,17.50),(.67,17.5),(.68,17.61),(.53,17.73),(.15,17.76)],brass)
    glass=plain("Anti-reflection cover",(.994,.996,1),.012)
    inputs=glass.node_tree.nodes["Principled BSDF"].inputs
    inputs["Transmission Weight"].default_value=1
    inputs["IOR"].default_value=1.462
    turn("18 / Mineral window",[(23.6,18.55),(25.07,18.55),(25.27,18.68),(25.27,19.07),
         (25.06,19.26),(24.73,19.26),(23.8,19.26)],glass,count=256)
    return hand,short


def mechanics(chrome,graphite,brass,rubber):
    def shaft(name,section,mat,axis=(0,-1,0),**kwargs):
        return turn(name,section,mat,origin=(0,0,7.66),axis=axis,**kwargs)
    shaft("19 / Clamping sleeve",[(2.51,25.76),(4.19,25.76),(4.74,25.99),(4.74,27.2),
          (4.48,27.38),(4,27.38),(4,47.28),(3.79,47.5),(2.61,47.5),(2.51,47.35)],
          chrome,hollow=True)
    shaft("20 / Dust wiper",[(2.34,46.9),(2.49,46.9),(2.61,47.55),(2.5,47.73),(2.35,47.73)],
          rubber,hollow=True)
    slider=shaft("21 / Ground spindle",[(1.2,28.4),(2.34,28.4),(2.34,59.1),(2.16,59.36),
                 (1.5,59.36)],chrome)
    anvil=shaft("22 / Threaded point",[(.9,59.28),(2,59.28),(2.05,59.58,.08),
                (2.05,61,.08),(1.96,61.25),(1.28,61.78),(1.08,61.80)],graphite,knurl=32)
    tip=shaft("23 / Carbide contact",[(.82,61.76),(1.07,61.76),(1.13,61.95),
              (1.08,62.28),(.93,62.59),(.72,62.81),(.45,62.96),(.20,63.02)],chrome)
    shaft("24 / Lifter foot",[(3.2,25.82),(4.73,25.82),(4.91,26.04),(4.91,27.28),
              (4.73,27.49),(3.35,27.49)],chrome,(0,1,0))
    shaft("25 / Shock guard",[(2.7,27.44),(4.57,27.44),(4.71,27.63),(4.71,28.4),
              (4.51,28.68),(4.23,28.79),(4.23,45.33),(4.15,45.82),(3.84,46.09),
              (3.31,46.22),(2.81,46.22)],graphite,(0,1,0))
    shaft("26 / Guard finial",[(2.55,46.19),(3.45,46.19),(3.55,46.52),(3.43,46.69),
              (2.76,46.73)],brass,(0,1,0))
    theta=radians(42)
    axis=(-sin(theta),cos(theta),0)
    turn("27 / Bezel lock stem",[(.66,25.98),(1.47,25.98),(1.75,26.3),
         (1.75,29.49),(1.31,29.62)],chrome,origin=(0,0,11.6),axis=axis)
    turn("28 / Knurled lock",[(1.2,29.5),(2.85,29.5),(3.11,29.8,.1),
         (3.11,32.3,.1),(2.87,32.63),(2.5,32.67)],brass,
         origin=(0,0,11.6),axis=axis,knurl=38)
    return slider,anvil,tip


def set_travel(pointers,parts,millimetres):
    if not 0<=millimetres<=10:
        raise ValueError("Travel outside 0..10 mm")
    for needle,ratio in zip(pointers,(1,COUNTER)):
        needle.rotation_euler.z=-TAU*millimetres/ratio
    for ob in parts:
        ob.location.y=millimetres*.001


def build(out,reading=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.scene.unit_settings.length_unit="MILLIMETERS"
    chrome=metal("Honed nickel",(.638,.669,.692),.226)
    brass=metal("Champagne brass",(.74,.478,.216),.264)
    graphite=metal("Anodized slate",(.069,.087,.104),.34)
    rubber=plain("Soft seal",(.018,.02,.022),.74)
    black=plain("Ink enamel",(.007,.011,.015),.317)
    ruby=plain("Vermilion",(.558,.054,.019),.328)
    case(graphite,chrome,brass,rubber)
    needles=instrument(out,graphite,chrome,brass,ruby,black)
    moving=mechanics(chrome,graphite,brass,rubber)
    # Check both sweeps and their physical clearance throughout the indicated stroke.
    for travel in (0,.01,.99,1,2.37,9.99,10):
        set_travel(needles,moving,travel)
        main,sub=(-p.rotation_euler.z/TAU for p in needles)
        if abs(main-travel)>1e-5 or abs(sub*COUNTER-travel)>1e-5:
            raise ValueError("Dial travel mismatch")
        if any(abs(p.location.y*1000-travel)>1e-5 for p in moving):
            raise ValueError("Plunger motion mismatch")
        if not 0 <= sub < 1:
            raise ValueError("Counter wraps to zero before the travel stop")
        if 59.28-travel <= 47.73:
            raise ValueError("Tip collar contacts the dust seal")
    for invalid in (-.01,10.01):
        try:
            set_travel(needles,moving,invalid)
        except ValueError:
            continue
        raise ValueError("Overtravel accepted")
    set_travel(needles,moving,reading)
    print("Travel 0..10: 7 poses, distinct counter stops and both overtravel rejections OK",flush=True)
    bpy.context.scene["Reading_mm"]=reading
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",out,flush=True)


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
