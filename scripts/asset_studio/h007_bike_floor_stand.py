"""H007 Sumi: single front-wheel parking stand, asset-only Blender generator.
Physical precedents (not geometry copies): fixed adjacent guides (MINOURA)
https://en.minoura.jp/product/ds-151/
and bike stand that touches rubber rather than rim/spokes (Feedback Sports)
https://feedbacksports.com/collections/bike-storage/products/rakk-2-0
Original static hardwood cheeks, shallow entry channel and molded stop shoe.
Only a geometric witness for one nominal 676 x 42 mm inflated tire. No claims
about real loads, stability, fender compatibility or certified safe use.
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
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim, collection, finish_edges, mat, solid
from h002_boot_jack import bezier, blank, close, flat, material_beech, ray, rounded
from h003_mailbox import coat_rect
from h004_house_number import circle, punch
from h005_raincoat_valet import sweep

ID="H007"
EXPECTED=23
CY=27.
CZ=364.
R=338.
TIRE_HALF=21.
REFS=("https://en.minoura.jp/product/ds-151/",
      "https://feedbacksports.com/collections/bike-storage/products/rakk-2-0")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","use","back"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected actual project checkout")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain within local Studio")
    return a

def part(c,n,v,f,u,m,ed=0.):
    o=solid(n,v,f,u,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.46)
    return o

def side(c,n,yz,x0,x1,m,ed=0.):
    v,f,u=blank(yz,flat(x0),flat(x1))
    if "formed_beech_cheek" in n:
        u=[[(b,a) for a,b in values] for values in u]
    return part(c,n,[(d,a,b) for a,b,d in v],f,u,m,ed)

def edge(c,n,coords,m,ed=0.):
    return part(c,n,*coords,m,ed)

def recess_stop(z):
    return CY+math.sqrt(R**2-(z-CZ)**2)

def channel():
    xs=(-60.,-43.,-26.,-10.,0.,10.,26.,43.,60.)
    ys=(-253.,-215.,-177.,-151.,-80.,0.,98.,150.,192.,242.)
    def bottom(y):
        return 2.3 + 14.7*min(max((y+253.)/68.,0.),1.)
    def height(x,y):
        central=4.2+21.8*min(max((y+253.)/70.,0.),1.)
        outer=12.4*(max(0.,abs(x)-17.)/43.)**1.48
        return central+outer*min(1.,.25+(y+253.)/67.)
    n=len(xs);m=len(ys);layer=n*m
    vs=[(x,y,(bottom(y) if i==0 else height(x,y))) for i in (0,1) for y in ys for x in xs]
    faces=[]
    for b in (0,layer):
        for j in range(m-1):
            for i in range(n-1):
                q=b+j*n+i
                faces.append((q,q+1,q+n+1,q+n))
    for k in (0,m-1):
        for i in range(n-1):
            j=k*n+i
            faces.append((j,j+1,j+1+layer,j+layer))
    for i in (0,n-1):
        for j in range(m-1):
            q=j*n+i
            faces.append((q,q+n,q+n+layer,q+layer))
    uv=[[(.5+vs[i][0]/120.,.5+vs[i][1]/507.) for i in f] for f in faces]
    return vs,faces,uv

def cheek_outline():
    p=bezier((-161.,28.),(-147.,48.),(-132.,72.),(-101.,89.),14)
    p+=bezier((-101.,89.),(-44.,108.),(62.,130.),(143.,146.),24)[1:]
    p+=bezier((143.,146.),(185.,153.),(218.,145.),(224.,126.),14)[1:]
    p+=bezier((224.,126.),(229.,108.),(226.,77.),(217.,29.),17)[1:]
    p.extend(((179.,25.),(156.,26.),(-112.,26.),(-148.,31.)))
    return p

def stop_profile():
    # Curved stopping surface touches the rubber witness and not the rim.
    zz=[72.+28.*i/24 for i in range(25)]
    return [(recess_stop(z)-.16,z) for z in zz]+[(245.,101.),(258.,96.),(259.,38.),
                                                (251.,27.1),(205.,27.1),(203.,52.1)]

def fastener(c,name,x0,x1,y,z,m):
    v,f,u=blank(circle(y,z,5.0,40),flat(x0),flat(x1))
    ob=part(c,name,[(d,a,b) for a,b,d in v],f,u,m,.30)
    direct=1 if x0>0 else -1
    face=x1 if direct==1 else x0
    p,q=sorted((face-direct*.68,face+direct*1.8))
    tool=side(c,"temporary fastener driver socket",circle(y,z,1.86,6),p,q,m)
    punch(ob,tool)
    return ob

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC";scene.unit_settings.length_unit="MILLIMETERS"
    c=collection("H007 • Sumi single front wheel dock",scene.collection)
    c["references"]=list(REFS)
    c["wheel_witness"]="Nominal 676 x 42 mm inflated tire; guide touches rubber only in lean by design, not a load rating."
    c["asset_function"]="Roll in from negative Y, shallow captive pocket and padded hardwood cheeks. Wheel shown only by use render, not exported."
    base=collection("01 Stabilizers and live ramp",c)
    guide=collection("02 Shaped padded guide cheeks",c)
    stop=collection("03 Soft radial tire stop",c)
    frame,_=mat("Warm graphite sage • powder coat",.445,(.200,.228,.192))
    bollard,_=mat("Warm iron • recessed saddle",.42,(.116,.112,.098),.45)
    rubber,_=mat("Cocoa rubber • smooth contact",.724,(.079,.064,.051))
    bolt,_=mat("Brushed basan bronze • fasteners",.38,(.39,.319,.218),.76)
    wood=material_beech(a.out);wood.name="Satin honey beech • shaped parking cheek"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech"):im.name=im.name.replace("H002 Beech","H007 Beech")
    for n,y in (("Entry",-144.),("Nose",177.)):
        coat_rect(base,n+"_floor_outrigger",-192.,192.,y-24.,y+24.,6.5,17.,frame,r=8.,ed=.91)
        for hand,x in (("L",-163.),("R",163.)):
            coat_rect(base,n+"_rubber_pad_"+hand,x-21.,x+21.,y-17.5,y+17.5,0,6.5,rubber,r=6.9,ed=.72)
        for hand,x in (("L",-51.),("R",51.)):
            edge(base,n+"_saddle_rivet_"+hand,blank(circle(x,y,4.1,36),flat(34.),flat(37.95)),bolt,.29)
    surf=edge(base,"Wide_roll_in_channel",channel(),bollard,.67)
    surf["surface_profile"]="26 mm datum at tire center, flared entry at 4.2 mm"
    for hand,x0,x1 in (("L",-52.,-29.),("R",29.,52.)):
        ob=side(guide,hand+"_formed_beech_cheek",cheek_outline(),x0,x1,wood,2.25)
        ob["construction"]="CNC outer form, soft padding isolated to rim-free tire zone"
        for i,(y,z) in enumerate(((-69.,66.),(94.,83.)),1):
            bounds=(-29.15,-25.2) if hand=="L" else (25.2,29.15)
            side(guide,f"{hand}_recessed_tire_pad_{i}",rounded(y-39.,y+39.,z-14.,z+21.,8.2),
                 bounds[0],bounds[1],rubber,.94)
        for i,(y,z) in enumerate(((-106.,53.),(156.,66.)),1):
            bounds=(-53.4,-51.4) if hand=="L" else (51.4,53.4)
            fastener(guide,f"{hand}_side_fastener_{i}",bounds[0],bounds[1],y,z,bolt)
    side(stop,"Molded_radial_tire_stop",stop_profile(),-25.5,25.5,rubber,.93)
    coat_rect(stop,"Stop_heel_mount",-35.,35.,204.,249.,17.,27.1,frame,r=3.2,ed=.64)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                              export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type in {"CAMERA","LIGHT"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} asset-only parts; got {len(obs)} {list(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":
                bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            degen=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or degen or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{n} open={op} degenerate={degen} volume={vol}")
            rows.append({"part":n,"volume_m3":vol,"raw_open":raw,"validated_open":op})
        finally:bm.free()
    channel=obs["Wide_roll_in_channel"]
    for n,y in (("Entry",-144.),("Nose",177.)):
        for side,x in (("L",-163.),("R",163.)):
            o=obs[n+"_rubber_pad_"+side]
            close(ray(o,(x,y,-5),(0,0,1)).z,0.,.07,"shoe ground")
            close(ray(o,(x,y,18),(0,0,-1)).z,
                  ray(obs[n+"_floor_outrigger"],(x,y,-7),(0,0,1)).z,.055,"floor isolator")
        close(ray(channel,(0,y,5),(0,0,1)).z,ray(obs[n+"_floor_outrigger"],(0,y,27),(0,0,-1)).z,.05,"outrigger/channel bearing")
    floor=ray(channel,(0,CY,63),(0,0,-1)).z
    close(floor,CZ-R,.04,"nominal tire bottom seats on holding channel")
    lip=ray(channel,(0,-244,62),(0,0,-1)).z
    if lip>8:raise ValueError("low entry ramp missing")
    for x in (-50.,50.):
        if ray(channel,(x,27,64),(0,0,-1)).z<=floor+6.0:raise ValueError("channel shoulders missing")
    lateral=[]
    for i,(y,z) in enumerate(((-69.,68.),(94.,90.)),1):
        contact_x=[]
        for side,k in (("L",-1.),("R",1.)):
            o=obs[f"{side}_recessed_tire_pad_{i}"]
            contact_x.append(ray(o,(0,y,z),(k,0,0)).x)
        gap=contact_x[1]-contact_x[0]
        close(gap,50.4,.13,"pad-to-pad width")
        lateral.append(round((gap-2*TIRE_HALF)/2,3))
    nose=obs["Molded_radial_tire_stop"]
    clearance=[]
    for z in (75.,81.,87.,93.,98.):
        y=ray(nose,(0,170,z),(0,1,0)).y
        close(y,recess_stop(z)-.16,.17,"rolled front stop curvature")
        clearance.append(round(y-recess_stop(z),3))
    return {"format":label,"passed":True,"parts":rows,"feet":4,
            "ramp_lip_mm":round(lip,3),"nominal_tire_diameter_and_width_mm":[2*R,2*TIRE_HALF],
            "clearance_per_side_mm":lateral,"radial_bumper_witness_mm":clearance,
            "scope":"Static geometry, not real bike stability/fender or load testing"}

def audit(a):
    load(a)
    d=verify(a.format)
    if a.format=="blend":
        imgs=[i for i in bpy.data.images if i.name.startswith("H007 Beech")]
        if len(imgs)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in imgs):
            raise ValueError("three packed PBR tiles required")
        d["packed_maps"]=3
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as b:
            magic,v,n=struct.unpack("<4sII",b.read(12))
            m,k=struct.unpack("<I4s",b.read(8))
            if magic!=b"glTF" or v!=2 or n!=f.stat().st_size or k!=b"JSON":raise ValueError("bad GLB header")
            info=json.loads(b.read(m))
        maps=info.get("images",[])
        if len(info.get("meshes",[]))!=EXPECTED or len(maps)<3 or any("bufferView" not in im for im in maps):
            raise ValueError("expected individual parts and inlined textures")
        d["embedded_maps"]=len(maps)
    print("H007 QA "+json.dumps(d),flush=True)

def witness_mat():
    return (mat("Staging only / rubber",.64,(.062,.057,.052))[0],
            mat("Staging only / wheel metal",.44,(.34,.31,.27),.76)[0])

def witness_wheel():
    """Belongs to the render stage never to exported asset."""
    rubber,gray=witness_mat()
    for name,major,minor,xscale,m in (
       ("Temporary tire",R-20.5,20.5,21./20.5,rubber),("Temporary rim",R-36.8,8.3,1.5,gray)):
        bpy.ops.mesh.primitive_torus_add(major_segments=128,minor_segments=26,location=(0,CY*.001,CZ*.001),
             rotation=(0,math.pi/2,0),major_radius=major*.001,minor_radius=minor*.001)
        o=bpy.context.object;o.name=name
        # Torus local Z maps to world X.
        o.scale.z=xscale
        o.data.materials.append(m)
        for f in o.data.polygons:f.use_smooth=True
    for j in range(24):
        t=math.tau*j/24
        center=Vector((.009 if j%2 else -.009,CY*.001,CZ*.001))
        landing=Vector((0.,(CY+301*math.sin(t))*.001,(CZ+301*math.cos(t))*.001))
        vec=landing-center
        bpy.ops.mesh.primitive_cylinder_add(vertices=7,radius=.0012,depth=vec.length,location=(center+landing)*.5)
        ob=bpy.context.object;ob.rotation_euler=vec.to_track_quat("Z","Y").to_euler()
        ob.data.materials.append(gray)
    bpy.ops.mesh.primitive_cylinder_add(vertices=42,radius=.015,depth=.060,
                                      location=(0,CY*.001,CZ*.001),rotation=(0,math.pi/2,0))
    bpy.context.object.data.materials.append(gray)

def render(a):
    out=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if out.exists():raise FileExistsError(out)
    load(a)
    if a.view=="use":witness_wheel()
    sc=bpy.context.scene
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=(d.type=="OPTIX")
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.24
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00006))
    neutral,_=mat("Photo only • medium clay-gray flooring",.79,(.334,.307,.254))
    bpy.context.object.data.materials.append(neutral)
    sc.world=bpy.data.worlds.new("Photo only • soft balance")
    sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.481,.525,.57,1.);b.inputs["Strength"].default_value=.38
    for loc,pow_,size,col in (((-.58,-.71,.98),42,.72,(1.,.937,.852)),
                               ((.60,.61,.68),32,.52,(1.,.975,.923)),
                               ((.52,-.38,.39),19,.44,(.886,.937,1.))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        o=bpy.context.object;o.data.energy=pow_;o.data.shape="DISK";o.data.size=size;o.data.color=col
        aim(o,(0,0,.07))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero":pos,focus,scale=(.51,-.63,.48),(0,0,.071),.749
    elif a.view=="back":pos,focus,scale=(-.50,.66,.44),(0,.012,.071),.738
    elif a.view=="use":pos,focus,scale=(.76,-.82,.60),(0,0,.34),1.01
    else:pos,focus,scale=(.29,-.53,.46),(0,.115,.075),.385
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(out);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
