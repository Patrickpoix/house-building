"""H011 • Pebble, illustrative manual pet flap. Original rounded housing.

Physical references: Sure Petcare housing/tunnel proportions
https://www.surepetcare.com/en-eu/pet-doors/microchip-cat-flap
and Closer Pets clear flap and brush return
https://closerpets.com/products/large-cat-flap
No sensor, access control, actual pet fit, force, weather seal, or installation claim.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim, collection, finish_edges, mat, solid
from h002_boot_jack import blank, close, flat, ray, rounded
from h004_house_number import annulus, circle, punch, upright
from h005_raincoat_valet import sweep

ID="H011"
EXPECTED=27
AX=(0.,0.,192.8)
FLAP=("Clear_smoky_flap","Flap_top_spine","Left_flap_knuckle","Right_flap_knuckle",
      "Flap_bottom_cap","Left_flap_steel_striker","Right_flap_steel_striker")
FIXED_AP=["Outer_warm_face","Inner_warm_face","Deep_true_tunnel","Warm_face_inset_ring","Perimeter_silicone_wiper"]
REFS=("https://www.surepetcare.com/en-eu/pet-doors/microchip-cat-flap",
      "https://closerpets.com/products/large-cat-flap")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","open","back"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected actual checkout")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must stay within local Studio revision")
    return a

def obj(c,n,g,m,e=0.):
    o=solid(n,*g,m,c,(0.,0.))
    if e:finish_edges(o,e,.49)
    return o

def rect_xz(c,n,x0,x1,z0,z1,d0,d1,r,m,e=0.):
    return obj(c,n,upright(blank(rounded(x0,x1,z0,z1,r),flat(d0),flat(d1))),m,e)

def shape(a,b,c,d,r):
    return rounded(a,b,c,d,r)

def ring_dims(w,z0,z1,r,d):
    return [(x,-d,z) for x,z in shape(-w,w,z0,z1,r)]

def casing(c,n,dimensions,m):
    # Seamless hollow ring: the inner-wall row really loops around an aperture.
    rows=[ring_dims(*row) for row in dimensions]
    ns=len(rows[0]);nr=len(rows)
    v=[p for a in rows for p in a]
    f=[]
    u=[]
    for j in range(nr):
        k=(j+1)%nr
        for i in range(ns):
            d=(i+1)%ns
            f.append((j*ns+i,j*ns+d,k*ns+d,k*ns+i))
            u.append([(i/ns,j/nr),((i+1)/ns,j/nr),((i+1)/ns,(j+1)/nr),(i/ns,(j+1)/nr)])
    o=obj(c,n,(v,f,u),m)
    for p in o.data.polygons:p.use_smooth=True
    return o

def hinge_ring(c,n,x0,x1,outer,inner,material):
    v,f,u=annulus(AX[1],AX[2],outer,inner,x0,x1,46)
    o=obj(c,n,([(d,y,z) for y,z,d in v],f,u),material,.18)
    return o

def hinge_core(c,n,x0,x1,r,material):
    v,f,u=blank(circle(AX[1],AX[2],r,48),flat(x0),flat(x1))
    return obj(c,n,([(d,y,z) for y,z,d in v],f,u),material,.18)

def front_fastener(c,n,x,z,d,m):
    v,f,u=upright(blank(circle(x,z,3.95,50),flat(d),flat(d+1.65)))
    ob=obj(c,n,(v,f,u),m,.30)
    cut=rect_xz(c,"temporary driver slot",x-2.7,x+2.7,z-.48,z+.48,d+.74,d+3.,.24,m)
    punch(ob,cut)
    return ob

def brush(c,n,side,mat_):
    # Fine comb relief around the closing edge, one editable mesh. Each tuft is a
    # short tapered bundle. There is no collision/force simulation for fibers.
    zs=range(51,184,3)
    verts=[];faces=[];uvs=[]
    for z in zs:
        x=side*77.6
        outline=[(x,z-.5),(x+side*3.35,z-.28),(x+side*3.35,z+.34),(x,z+.59)]
        v,f,u=upright(blank(outline,flat(.12),flat(1.08)))
        off=len(verts);verts+=v
        faces.extend(tuple(k+off for k in face) for face in f);uvs+=u
    return obj(c,n,(verts,faces,uvs),mat_)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.length_unit="MILLIMETERS"
    c=collection("H011 • Pebble manual pet flap",s.collection)
    c["references"]=list(REFS)
    c["geometry"]="238 mm x 236 mm clamshell, clear swinging flap. Fixed neutral pose. The direction indicators are visual only."
    rims=collection("01 Two-piece housing and true tunnel",c)
    hinged=collection("02 Removable top-hung flap",c)
    hard=collection("03 Attachment and closure details",c)
    sand,_=mat("Warm oatmeal • satin molded shell",.439,(.465,.382,.276))
    moss,_=mat("Warm fern • soft molded trim",.488,(.208,.255,.182))
    wiper,_=mat("Dusky moss • firm silicone and short bristle",.71,(.092,.105,.074))
    metal,_=mat("Brushed bronze • screws and striker",.365,(.398,.330,.222),.66)
    black,_=mat("Graphite umber • dark transverse pin",.465,(.095,.074,.057),.46)
    clear,p=mat("Smoky honey-gray transparent polymer",.145,(.826,.794,.715))
    p.inputs["Transmission Weight"].default_value=.985
    p.inputs["IOR"].default_value=1.48
    casing(rims,FIXED_AP[0],[
      (117,0,236,23,18.7),(119,0,236,24,20.5),(119,0,236,24,23.7),
      (115.2,2.4,233.6,22,28.5),(107,7.7,228,19.2,31.3),
      (89.2,30.0,207.5,15.7,30.9),(85.0,34.0,202.2,12.3,27.7),
      (84.0,35.0,201.8,11.8,23.4),(86.0,31.2,205.4,14.7,18.7)],sand)
    casing(rims,FIXED_AP[1],[
      (117,0,236,23,-18.7),(119,0,236,24,-20.5),(119,0,236,24,-23.7),
      (115.2,2.4,233.6,22,-28.5),(107,7.7,228,19.2,-31.3),
      (89.2,30.0,207.5,15.7,-30.9),(85.,34.0,202.2,12.3,-27.7),
      (84.0,35.0,201.8,11.8,-23.4),(86.0,31.2,205.4,14.7,-18.7)],sand)
    casing(rims,FIXED_AP[2],[
      (87.2,30.9,205.5,14.3,-24.3),(87.2,30.9,205.5,14.3,24.3),
      (83.8,35.5,201.5,11.5,24.3),(83.8,35.5,201.5,11.5,-24.3)],moss)
    casing(rims,FIXED_AP[3],[
      (107,7.7,228,19.2,31.02),(105.7,8.3,227.2,19.2,32.73),
      (96.2,18.7,217.3,17.6,32.85),(93.8,21.4,214.8,17.,31.17)],moss)
    casing(rims,FIXED_AP[4],[
      (84.3,35.0,200.0,11.2,-2.9),(84.3,35.0,200.0,11.2,2.9),
      (81.9,38.1,198.1,10.0,2.6),(81.9,38.1,198.1,10.0,-2.6)],wiper)
    rect_xz(hinged,FLAP[0],-77.9,77.9,41.4,190.3,-1.8,1.8,10.4,clear,.72)
    rect_xz(hinged,FLAP[1],-74,74,183.8,190.6,-3.4,3.4,3.0,moss,.67)
    rect_xz(hinged,FLAP[4],-70.,70.,41.1,47.3,-2.88,2.88,2.84,moss,.45)
    hinge_core(hard,"Hinge_axle",-83.,83.,1.89,black)
    for side,sg in (("Left",-1.),("Right",1.)):
        b0,b1=sorted((sg*46.,sg*62.5))
        hinge_ring(hinged,side+"_flap_knuckle",b0,b1,4.7,2.11,moss)
        b0,b1=sorted((sg*68.,sg*82.7))
        hinge_ring(hard,side+"_fixed_hinge_bearing",b0,b1,5.0,2.11,wiper)
        x0,x1=sorted((sg*75.5,sg*84.12))
        rect_xz(hard,side+"_hinge_return_bridge",x0,x1,192.4,201.,-3.7,3.7,2.2,moss,.5)
        x0,x1=sorted((sg*28.5,sg*47.))
        rect_xz(hinged,side+"_flap_steel_striker",x0,x1,41.5,44.8,2.70,3.22,.77,metal,.115)
        rect_xz(hard,side+"_sill_magnetic_pad",x0,x1,36.05,39.15,-2.25,3.75,1.25,black,.32)
        brush(hinged,side+"_seal_fiber_row",sg,wiper)
        for i,z in enumerate((44.,193.4),1):
            front_fastener(hard,f"{side}_trim_fastener_{i}",sg*99.4,z,32.40,metal)
    rect_xz(hard,"Thin_sill_selector_paddle",-11.,11.,14.,23.0,30.69,34.2,3.1,moss,.54)
    rect_xz(hard,"Selector_accent_waterline",-5.,5.,17.4,18.9,34.08,34.59,.6,sand,.16)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                              export_materials="EXPORT")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def move_names():
    return FLAP+("Left_seal_fiber_row","Right_seal_fiber_row")

def pose(a):
    point=Vector(AX)*.001
    x=Matrix.Translation(point)@Matrix.Rotation(math.radians(a),4,"X")@Matrix.Translation(-point)
    for n in move_names():
        o=bpy.context.scene.objects[n]
        o.matrix_world=x@o.matrix_world
    bpy.context.view_layer.update()

def reachable(o,p,n,d):
    inv=o.matrix_world.inverted()
    return o.ray_cast(inv@(Vector(p)*.001),(inv.to_3x3()@Vector(n)).normalized(),distance=d*.001)[0]

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type in {"CAMERA","LIGHT"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} asset-only parts, found {len(obs)}: {list(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            zero=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or zero or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{n}: open {op}; degenerate {zero}; volume {vol}")
            rows.append({"part":n,"raw_open":raw,"checked_open":op,"closed_m3":vol})
        finally:bm.free()
    straight=[]
    for x in (-66.,-33.,0.,33.,66.):
        for z in (53.,79.,108.):
            p=(x,-55.,z)
            if any(reachable(obs[n],p,(0,1,0),110.) for n in FIXED_AP):
                raise ValueError(f"physical tunnel obstructed at {x},{z}")
            if not reachable(obs[FLAP[0]],p,(0,1,0),110.):
                raise ValueError(f"closed flap fails to cover {x},{z}")
            straight.append((x,z))
    dims=[]
    o=obs["Deep_true_tunnel"]
    for y in (-17.,0.,17.):
        lo=ray(o,(0,y,100),(-1,0,0)).x
        hi=ray(o,(0,y,100),(1,0,0)).x
        close(hi-lo,167.6,.10,"actual liner internal width")
        dims.append(round(hi-lo,2))
    names=move_names()
    saves={n:obs[n].matrix_world.copy() for n in names}
    angles=[]
    try:
        for a in (63.,-63.):
            for n,matx in saves.items():obs[n].matrix_world=matx
            bpy.context.view_layer.update();pose(a)
            for x,z in straight:
                if any(reachable(obs[n],(x,-167.,z),(0,1,0),334.) for n in names):
                    raise ValueError(f"geometric open passage is blocked at {a}/{x}/{z}")
            angles.append(a)
    finally:
        for n,matx in saves.items():obs[n].matrix_world=matx
        bpy.context.view_layer.update()
    return {"format":label,"passed":True,"parts":rows,"actual_liner_width_mm":dims,
            "closed_and_open_ray_grid_samples":len(straight),"temporary_open_degrees":angles,
            "scope":"Geometric aperture and display pose; no testing of sealing, magnet return, lock or pet fit"}

def audit(a):
    load(a)
    d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as t:
            h,v,n=struct.unpack("<4sII",t.read(12))
            k,j=struct.unpack("<I4s",t.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("Bad GLB header")
            mesh=json.loads(t.read(k))
        if len(mesh.get("meshes",[]))!=EXPECTED or any("uri" in b for b in mesh.get("buffers",[])):
            raise ValueError("asset-only individual editable parts with embedded buffer required")
        d["embedded_buffer"]=True
    print("H011 QA "+json.dumps(d),flush=True)

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a)
    sc=bpy.context.scene
    if a.view=="open":pose(-63.)
    if a.view in ("hero","open"):
        mock=collection("Photo only • neutral cutaway jamb",sc.collection)
        wall,_=mat("Photo only • warm gray host board",.78,(.311,.282,.245))
        host=rect_xz(mock,"Photo mock host",-285.,285.,-15,361.,-18.,18.,3.8,wall,1.)
        cut=rect_xz(mock,"Photo temporary host cutout",-88.,88.,30.,206.,-22.,22.,14.2,wall)
        punch(host,cut)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pref=bpy.context.preferences.addons["cycles"].preferences;pref.compute_device_type="OPTIX";pref.refresh_devices()
        if not any(d.type=="OPTIX" for d in pref.devices):raise RuntimeError("OptiX unavailable")
        for d in pref.devices:d.use=(d.type=="OPTIX")
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.20
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.0152 if a.view in ("hero","open") else -.00004))
    mat_,_=mat("Photo only • mineral floor",.84,(.37,.338,.285));bpy.context.object.data.materials.append(mat_)
    sc.world=bpy.data.worlds.new("Photo only • calm diffuse daylight");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.43,.49,.54,1.);b.inputs["Strength"].default_value=.42
    for pos,power,sz,col in (((-.38,-.47,.61),34.,.47,(1.,.938,.858)),
                             (( .31,.49,.47),30.,.39,(1.,.979,.923)),
                             (( .38,-.39,.28),12.,.33,(.888,.940,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0,-.015,.123))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero":pos,focus,scale=(.185,-.61,.304),(0,-.006,.121),.372
    elif a.view=="open":pos,focus,scale=(.301,-.61,.332),(0,-.048,.137),.398
    elif a.view=="back":pos,focus,scale=(-.215,.58,.293),(0,.007,.12),.344
    else:pos,focus,scale=(.267,-.52,.368),(.045,-.015,.167),.229
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
