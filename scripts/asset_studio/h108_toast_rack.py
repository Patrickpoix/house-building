"""H108 - "Arc Lines" four-slice upright breakfast toast rack.

Original five drawn-bronze-coloured wire dividers, two oval rails and
an independently removable clean stoneware crumb tray. Not A190's
heated toaster, A127's dish drainage rack, nor a serving-tray variant.
No toast is saved with the model. Main project root is the working dir.

Official photo / scale and function references:
https://www.portmeirion.co.uk/sophie-conran-for-portmeirion-toast-rack
  215 x 90 x 130 mm porcelain four-slice rack with crumb-catching tray.
https://www.lakeland.co.uk/products/lakeland-stainless-steel-toast-rack
  220 x 90 x 85 mm metal five-slot rack. No brand geometry reused.
Original independent wire supports, chamfered tray and dimmed champagne hue.

Blender -- build r01; -- audit r01 blend|glb;
-- render r01 blend|glb hero|detail [--size 1600] [--samples 64].
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H108"
AXES=(-48.,-24.,0.,24.,48.)
LANES=(-36.,-12.,12.,36.)
SIDE=31.2
N=144
P=[
 (2.8,2.8,2.5,2.36),(49,27,8,2.28),(59.5,34.3,10.9,2.17),
 (61.1,35,11,1.92),(61.9,35.85,11.2,.84),(62.55,36.65,11.4,.25),
 (63.7,37.74,11.9,0),(65.6,39.6,12.3,0),(66.65,40.44,12.6,.12),
 (67.55,41.10,13.0,.49),(68.46,41.81,13.45,1.60),(69.27,42.67,13.76,2.91),
 (70.45,44.03,14.25,4.85),(72.12,45.84,15.2,7.28),(73.82,47.65,15.83,9.71),
 (74.75,48.65,16.16,11.76),(75.15,49.10,16.30,13.84),(75.03,48.98,16.40,15.11),
 (74.56,48.51,16.32,15.83),(73.88,47.80,16.0,16.18),(72.84,46.79,15.88,16.18),
 (71.92,45.86,15.60,15.63),(70.88,44.79,15.35,14.65),(70.02,43.82,15.19,13.28),
 (69.04,42.47,14.9,11.90),(68.11,41.14,14.57,10.68),(66.63,39.6,14.12,9.65),
 (65.02,38.65,13.9,8.91),(63.57,37.90,13.5,8.65),(62.40,37.0,13.2,8.60),
 (60.23,35.8,13.0,8.60),(46,28.,11.,8.60),(2.8,2.8,2.55,8.6),
]


def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)








def outline(a,b,r, count=36):
    K=count//4
    return [(cx+r*math.cos(math.pi*.5*(j+i/(K-1))),
             cy+r*math.sin(math.pi*.5*(j+i/(K-1))))
            for j,(cx,cy) in enumerate(((a-r,b-r),(r-a,b-r),(r-a,r-b),(a-r,r-b)))
            for i in range(K)]


def solid(name,rings,mat,zone=None):
    n=len(rings[0])
    V=[tuple(i*.001 for i in p) for r in rings for p in r]
    faces=[]
    charts=[]
    faceslot=[]
    rs=[]
    tt=[0.]
    for j,r in enumerate(rings):
        p=[0.]
        for i in range(n):
            p.append(p[-1]+math.dist(r[i],r[(i+1)%n]))
        if j:
            tt.append(tt[-1]+math.dist(r[0],rings[j-1][0]))
        rs.append(p)
    for j in range(len(rings)-1):
        for i in range(n):
            k=(i+1)%n
            faces.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
            charts.append(((rs[j][i]/225,tt[j]/225),(rs[j][i+1]/225,tt[j]/225),
                           (rs[j+1][i+1]/225,tt[j+1]/225),(rs[j+1][i]/225,tt[j+1]/225)))
            faceslot.append(zone(j) if zone else 0)
    for j in (0,len(rings)-1):
        ix=list(range(n))
        if not j:
            ix.reverse()
        faces.append(tuple(j*n+i for i in ix))
        is_toast=name.startswith("Temporary toast")
        charts.append(tuple((.5+rings[j][i][1 if is_toast else 0]/225,
                             .5+rings[j][i][2 if is_toast else 1]/225) for i in ix))
        faceslot.append(1 if is_toast else 0)
    me=bpy.data.meshes.new(name)
    me.from_pydata(V,[],faces)
    check(not me.validate(),f"Invalid geometry: {name}")
    me.update()
    for m in mat:
        me.materials.append(m)
    uv=me.uv_layers.new(name="Form chart mm")
    for i,(f,q) in enumerate(zip(me.polygons,charts)):
        f.use_smooth=i<len(faces)-2
        f.material_index=faceslot[i]
        for l,xy in zip(f.loop_indices,q):
            uv.data[l].uv=xy
    bm=bmesh.new()
    try:
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
    finally:
        bm.free()
    ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m








def finish(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION as S
    q=(np.arange(S,dtype=np.float32)+.5)/S
    x,y=q[None,:],q[:,None]
    t=math.tau
    haze=.52*np.sin(t*(6*x+9*y))+.28*np.cos(t*(4*x-17*y))
    flow=.38*np.cos(t*(25*x+41*y)+haze)+.32*np.sin(t*(63*x-14*y))
    tooth=.44*np.sin(t*(237*x+191*y))+.27*np.cos(t*(177*x-276*y))
    freckle=(np.maximum(np.random.default_rng(108718).random((S,S),dtype=np.float32)-.9945,0)*151)**1.4
    base=(1+(.033*haze+.018*flow+.012*tooth-.134*freckle)[...,None])*np.array((.744,.647,.481),dtype=np.float32)
    rough=.403+.027*flow+.025*tooth+.115*freckle
    depth=.013*(.22*haze+.29*flow+.15*tooth-.14*freckle)
    ceramic=material(out,"H108 oat matte ceramic",base,rough,depth,224.)
    bs=ceramic.node_tree.nodes["Principled BSDF"]
    bs.inputs["Coat Weight"].default_value=.11
    bs.inputs["Coat Roughness"].default_value=.36
    metal=plain("H108 satin champagne wire",(.302,.194,.104),.316)
    sh=metal.node_tree.nodes["Principled BSDF"]
    sh.inputs["Metallic"].default_value=.89
    return ceramic,metal


def arch(x):
    # Straight limbs blend tangent-continuously into the elliptical
    # crown. End caps lie inside rails to depict a positive socket bond.
    points=[(-SIDE,11.08+j*(46-11.08)/15.) for j in range(15)]
    points += [(SIDE*math.sin(-math.pi*.5+k*math.pi/72),
                46+30*math.cos(-math.pi*.5+k*math.pi/72)) for k in range(73)]
    points += [(SIDE,46-j*(46-11.08)/15.) for j in range(1,16)]
    rings=[]
    for j,(y,z) in enumerate(points):
        a=points[max(j-1,0)]
        b=points[min(j+1,len(points)-1)]
        dy,dz=b[0]-a[0],b[1]-a[1]
        h=math.hypot(dy,dz)
        r=1.68 if 0<j<len(points)-1 else 1.57
        pts=[]
        for i in range(32):
            t=i*math.tau/32
            v=r*math.sin(t)
            pts.append((x+r*math.cos(t),y-v*dz/h,z+v*dy/h))
        rings.append(pts)
    return rings


def rail(y):
    profile=[(-59.25, .62),(-58.96,.83),(-58.46,.96),(-57.85,1.),(-47.,1.),
             (-30.,1.),(0.,1.),(30.,1.),(47.,1.),(57.85,1.),(58.46,.96),(58.96,.83),(59.25,.62)]
    return [[(x,y+3.25*a*math.cos(t),12.+3.4*a*math.sin(t))
             for t in (i*math.tau/48 for i in range(48))] for x,a in profile]


def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use the original Blender project, not the text-only copy")
    return root/"assets"/"Studio"/ASSET/rev



def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    flag=out.parent/".gitignore"
    if not flag.exists():
        write_new(flag,"*\n")
    check(flag.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    cer,bronze=finish(root,out)
    tray=solid("H108 01 Oat crumb tray",
               [[(x,y,z) for x,y in outline(a,b,r,N)] for a,b,r,z in P],[cer])
    tray["Use"]="Independently removable crumb tray with wide open shallow interior"
    tray["References"]="Portmeirion Sophie Conran Toast Rack; Lakeland Stainless Steel Toast Rack"
    for i,y in enumerate((-SIDE,SIDE)):
        ob=solid(f"H108 rail {i+1:02}",rail(y),[bronze])
        ob["Use"]="Independent wire frame attachment rail, centered y"
    for i,x in enumerate(AXES):
        ob=solid(f"H108 arch {i+1:02}",arch(x),[bronze])
        ob["Use"]="Physical divider for four independently accessible toast slices"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H108 eight editable elements built; audits and views still required",flush=True)


def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),"Ceramic 2K texture packing")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        ms=doc["materials"]
        check(len(ms)==2 and len(doc["images"])>=3 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embed ceramic maps, not external sidecars")
        cer=next(a for a in ms if "oat matte" in a["name"])
        ml=next(a for a in ms if "champagne" in a["name"])
        check("normalTexture" in cer and all(k in cer["pbrMetallicRoughness"] for k in
              ("baseColorTexture","metallicRoughnessTexture")) and ml["pbrMetallicRoughness"]["metallicFactor"]>.85,
              "Actual ceramic PBR and metallic wire")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    scene=bpy.context.scene
    check(len(scene.objects)==8 and all(o.type=="MESH" for o in scene.objects),
          "Only eight editable pieces are present, without food props or set")
    return scene


def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        unmerged=sum(not e.is_manifold for e in bm.edges)
        if unmerged:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.0e-8)
        bm.normal_update()
        coords=[v.co for v in bm.verts]
        volume=bm.calc_volume(signed=True)
        chk=dict(nonmanifold=sum(not e.is_manifold for e in bm.edges),
                 zero_faces=sum(f.calc_area()<2e-13 for f in bm.faces),
                 volume_m3=volume, faces=len(bm.faces), positions=len(coords), seam_edges_before=unmerged,
                 lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                 hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
        check(not chk["nonmanifold"] and not chk["zero_faces"] and volume>0 and bool(ob.data.uv_layers),"Closed, positive UV mesh")
        return BVHTree.FromBMesh(bm),chk
    finally:
        bm.free()


def shot(tree,x,y,z,direction):
    _,_,_,d=tree.ray_cast(Vector((x*.001,y*.001,z*.001)),Vector(direction),.2)
    check(d is not None,f"Missing surface at {x},{y},{z} direction {direction}")
    return d*1000





def params(x):
    for a,b in zip(W,W[1:]):
        if x<=b[0]:
            f=(x-a[0])/(b[0]-a[0])
            return tuple((1-f)*u+f*v for u,v in zip(a[1:],b[1:]))
    return W[-1][1:]




def fit(scene):
    trays=[o for o in scene.objects if "crumb tray" in o.name]
    arches=sorted((o for o in scene.objects if " arch " in o.name),key=lambda o:o.name)
    rails=sorted((o for o in scene.objects if " rail " in o.name),key=lambda o:o.name)
    check(len(trays)==1 and len(arches)==5 and len(rails)==2,"Missing part names/groups")
    tray,data=surface(trays[0])
    a=[surface(o) for o in arches]
    r=[surface(o) for o in rails]
    parts=[data]+[j[1] for j in r+a]
    dims=[round(max(j["hi_mm"][i] for j in parts)-min(j["lo_mm"][i] for j in parts),3) for i in range(3)]
    check(149.9<dims[0]<151 and 97.5<dims[1]<99 and 77.4<dims[2]<78.2,"Toast rack scale")
    shape=outline(64.7,38.7,12.0,36)
    feet=[-5+shot(tray,x,y,-5,(0,0,1)) for x,y in shape]
    check(max(map(abs,feet))<.06,"Insufficient planar ground foot")
    seats=[]
    overlaps=[]
    rail_tray_centres=[]
    for i,y in enumerate((-SIDE,SIDE)):
        rr=r[i][0]
        for x in (-53,-37,-23,-11,0,11,23,37,53):
            rb=2+shot(rr,x,y,2,(0,0,1))
            tf=23-shot(tray,x,y,23,(0,0,-1))
            rail_tray_centres.append(rb-tf)
        for t,x in zip(a,AXES):
            rod=t[0]
            for dy in (-.55,0,.55):
                for dx in (-.72,0,.72):
                    bottom=6+shot(rod,x+dx,y+dy,6,(0,0,1))
                    top=21-shot(rr,x+dx,y+dy,21,(0,0,-1))
                    overlaps.append(top-bottom)
        for lane in LANES:
            for dx in (-8.3,-4,0,4,8.3):
                seats.append(23-shot(rr,lane+dx,y,23,(0,0,-1)))
    check(max(map(abs,rail_tray_centres))<.065 and min(overlaps)>3.89,
          "Rail must sit on tray and wire tenons must visibly enter the mounting rail")
    check(max(seats)-min(seats)<.06 and min(seats)>15.25,"Toast bearing not level")
    # Measure across actual arch sections at upright lower sides and arch
    # crown/sides, so disappearance of an arch cannot pass as open space.
    stations=[(-SIDE,31),(-SIDE,44),(SIDE,31),(SIDE,44)]
    for t in (-.9,-.65,-.37,0,.37,.65,.9):
        stations.append((SIDE*math.sin(t),46+30*math.cos(t)))
    slots=[]
    for i,x in enumerate(LANES):
        local=[]
        for y,z in stations:
            dl=shot(a[i][0],x,y,z,(-1,0,0))
            dr=shot(a[i+1][0],x,y,z,(1,0,0))
            local.append(dl+dr)
        check(20.57<min(local)<20.9,f"Slot {i+1} geometry failed")
        slots.append([round(min(local),3),round(max(local),3)])
    # Each independent insertion witness is 16.6 mm thick, well inside
    # the tested opening, and its two supported bottom strips are
    # separated from the tray floor. Probe actual door/wall-free path.
    for i,x in enumerate(LANES):
        for dy in (-27,-14,0,14,27):
            for dx in (-8.3,0,8.3):
                for tree,_ in (a[i],a[i+1]):
                    _,_,_,hit=tree.ray_cast(Vector(((x+dx)*.001,dy*.001,.126)),Vector((0,0,-1)),.106)
                    check(hit is None,"Toast witness insertion struck an adjacent arch")
    bare_floor=23-shot(tray,0,0,23,(0,0,-1))
    check(min(seats)-bare_floor>6.6,"Toast does not clear the crumb floor")
    return dict(dimensions_mm=dims,mesh_reports=parts,foot_contacts=len(feet),foot_max_gap_mm=round(max(map(abs,feet)),5),
                rail_mount_witness_rays=len(overlaps),minimum_rod_rail_overlap_mm=round(min(overlaps),3),
                tray_seat_witnesses=len(rail_tray_centres),maximum_rail_tray_gap_mm=round(max(map(abs,rail_tray_centres)),4),
                toast_bearing_rays=len(seats),max_toast_seat_mm=round(max(seats),4),
                toast_bottom_clearance_above_crumb_floor_mm=round(min(seats)-bare_floor,3),
                open_slots_minmax_mm=slots,insertion_witness_mm=[16.6,98,98],
                insertion_ray_count=4*5*3*2,
                limitations="Rigid uniform reference and static geometric intersections; no actual food, hot contact, food safety, finish or solder load claim.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    data={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h108-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H108 QA",json.dumps(data),flush=True)
    return sc,data


def toast_surface(name,col,r,col2,md):
    m=plain(name,col,r)
    nodes=m.node_tree.nodes
    l=m.node_tree.links
    co=nodes.new("ShaderNodeTexCoord")
    vor=nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value=52
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=110
    noise.inputs["Detail"].default_value=4.1
    l.new(co.outputs["UV"],vor.inputs["Vector"])
    l.new(co.outputs["UV"],noise.inputs["Vector"])
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.18
    ramp.color_ramp.elements[0].color=(*col,1)
    ramp.color_ramp.elements[1].position=.71
    ramp.color_ramp.elements[1].color=(*col2,1)
    l.new(noise.outputs["Fac"],ramp.inputs["Fac"])
    sh=nodes["Principled BSDF"]
    l.new(ramp.outputs["Color"],sh.inputs["Base Color"])
    bm=nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value=.54
    bm.inputs["Distance"].default_value=md
    l.new(vor.outputs["Distance"],bm.inputs["Height"])
    l.new(bm.outputs["Normal"],sh.inputs["Normal"])
    sh.inputs["Subsurface Weight"].default_value=.045
    return m


def bread(z):
    # Three illustrative slices leave one slot visible in detail. Full
    # four-slot compatibility is assessed by the audit, not claimed from
    # the props. These slightly domed rye slices are not in either model.
    baked=toast_surface("Temporary golden rye crust",(.325,.136,.038),.69,(.603,.321,.093),.00085)
    cut=toast_surface("Temporary toasted rye crumb",(.531,.278,.091),.75,(.827,.605,.289),.00137)
    for k,x in enumerate((-36.,-12.,36.)):
        rings=[]
        dim=1.0-.017*k
        for j,(dx,scale) in enumerate(((-8.25,.88),(-8.23,.91),(-8.20,.95),
                                       (-8.09,.98),(-7.82,1.00),(-7.13,1.01),
                                       (-5.86,1.014),(4.72,1.01),(7.12,.999),
                                       (8.10,.975),(8.24,.94),(8.25,.895))):
            qp=outline(49.*dim,46.5*dim,12.6,112)
            pts=[]
            for a,b in qp:
                high=max(0.,b/46.5)
                dome=(7.5-1.*k)*high**2 * max(0.,1-(a/50)**2)
                irregular=(.24*math.sin(a/6+b/8+k)+.40*math.cos(a/9.4-b/5.1-k))*high
                Z=z+.02+scale*(46.5*dim+b+dome+irregular)
                Y=scale*a+.45*k*high
                pts.append((x+dx,Y,Z))
            rings.append(pts)
        solid("Temporary toast slice "+str(k+1),rings,[baked,cut],lambda j:int(j<1 or j>=10))


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    if view=="detail":
        bread(result["actual_fit"]["max_toast_seat_mm"])
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.113,.145,.135),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.23,-.18,.28),14.4,.32,.18,(1,.94,.84)),
        ((.15,.24,.21),8.8,.25,.148,(.88,.937,1)),
        ((.185,-.14,.15),1.45,.18,.16,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.036))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.035),(.164,-.236,.173),.217),
        "detail": ((0,-.001,.057),(.201,-.239,.182),.245),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.001
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h108-render-",dir=out) as tmpdir:
        tmp=Path(tmpdir)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H108 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=path(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()
