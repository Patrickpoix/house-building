"""H119 - "Morrow Fold": dining-table individual place card holder.
Original warm almond limestone pebble with a bronze inlay at the heel,
a cocoa soft sole, and a functional end-to-end blind-bottom angled slit.
The card is a presentation witness only; no printed copy or paper ships.
Use/scale references only:
https://www.crateandbarrel.com/travertine-round-placecard-holders-set-of-4/s197213
https://happybungalow.com/shop/place-card-holder-maple-or-walnut/
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail.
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

ASSET="H119"
SLOPE=.208
CARD_T=.55
def centre(z):
    return .15+SLOPE*(z-9.)

# y,z section around the continuous case. All slot points use an actual
# shared tilted datum. Fine bronze inlay is assigned to one surface band.
def section():
    base=[(-10.91,1.2),(-12.66,1.2),(-13.98,1.46),(-14.85,2.11),
          (-15.18,2.74),(-15.29,3.39),(-15.35,4.18),(-15.36,5.57),
          (-15.21,7.24),(-14.70,8.88),(-13.87,10.24),(-12.23,12.01),
          (-10.10,13.67),(-7.71,15.08),(-4.89,16.11),(-2.09,16.66),
          (-.19,16.93)]
    a=[(centre(z)-w,z) for z,w in ((17.01,1.22),(16.92,.99),(16.58,.87),
          (15.98,.815),(7.69,.815),(7.04,.805),(6.72,.700),(6.60,.520))]
    z0=6.55
    floor=[(centre(z0)+w,z0) for w in (-.39,0,.39)]
    b=[(centre(z)+w,z) for z,w in ((6.60,.520),(6.72,.700),(7.04,.805),
          (7.69,.815),(18.67,.815),(19.18,.853),(19.52,.972),(19.70,1.19))]
    back=[(3.78,19.75),(5.35,19.75),(7.33,19.41),(9.35,18.65),(11.15,17.33),
          (12.78,15.57),(14.01,13.43),(14.85,10.97),(15.31,8.20),(15.45,5.82),
          (15.41,4.25),(15.31,3.40),(15.13,2.74),(14.78,2.12),(14.06,1.56),
          (12.98,1.27),(11.75,1.2),(10.45,1.2)]
    return base+a+floor+b+back
PR=section()
X=[-29.,-28.89,-28.57,-28.06,-27.35,-26.48,-25.40,-24.03,-22.21,-20.,-16.,-10.,
   -5.,0.,5.,10.,16.,20.,22.21,24.03,25.40,26.48,27.35,28.06,28.57,28.89,29.]

def body_rows():
    out=[]
    for x in X:
        ratio=max(0,min(1,(abs(x)-19)/10))
        f=1-math.sqrt(max(0,1-ratio*ratio))
        fz=1-.20*f
        fy=1-.23*f
        out.append([(x,centre(1.20+(z-1.20)*fz)+fy*(y-centre(z)),1.20+(z-1.20)*fz) for y,z in PR])
    return out

def rounded(a,b,r,k=11):
    out=[]
    for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(k):
            t=(i+j/(k-1))*math.pi/2
            out.append((x+r*math.cos(t),y+r*math.sin(t)))
    return out

def pad_rows():
    p=[(23.25,8.82,5.85,0),(23.75,9.32,6.18,.13),(24.10,9.71,6.49,.49),
       (24.12,9.72,6.50,.91),(23.98,9.50,6.35,1.20)]
    return [[(x,y,z) for x,y in rounded(a,b,r)] for a,b,r,z in p]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def material_set(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    v=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=v[None,:],v[:,None]
    t=math.tau
    grain=.36*np.cos(t*(3.1*x+12.5*y+.49*np.cos(t*(2*x+1.14*y))))+.31*np.cos(t*(1.1*x+4*y))
    blot=.42*np.sin(t*(13*x+19*y))+.39*np.sin(t*(16*x-3*y))+.17*np.cos(t*(31*x-17*y))
    pore=(.5+.5*np.sin(t*(33*x+57*y+.25*np.cos(t*(3*x+6*y)))))**16
    pore*=(.5+.5*np.cos(t*(67*x-45*y+.21*np.sin(t*(17*x-4*y)))))**18
    micro=.33*np.sin(t*(199*x+278*y))+.44*np.sin(t*(243*x-161*y))+.26*np.cos(t*(102*x+199*y))
    stone=np.array((.545,.385,.268),dtype=np.float32)*(1+(
        .12*grain+.087*blot-.42*pore+.039*micro)[...,None])
    m=material(out,"H119 honed almond limestone",stone,.512+.048*grain+.060*pore+.021*micro,
               .050*(.20*grain-.65*pore+.13*micro),60.)
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.07
    sh.inputs["Coat Roughness"].default_value=.42
    hairs=.42*np.sin(t*(y*204+x*1.6))+.29*np.sin(t*(y*269+x*1.10))+.21*np.cos(t*(y*163-x*.93))
    tint=np.array((.397,.220,.108),dtype=np.float32)*(1+(
        .082*hairs+.067*grain+.042*blot)[...,None])
    br=material(out,"H119 warm turned bronze seam",tint,.403+.052*hairs+.028*grain,
                .008*(.32*hairs+.16*blot),60.)
    br.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.74
    pad=plain("H119 quiet cocoa soft sole",(.106,.067,.046),.77)
    return m,br,pad

def make_mesh(name,rows,mats,body=False):
    p=[v for row in rows for v in row]
    n=len(rows[0])
    faces=[]
    IDs=[]
    # Body rows are at X stations; both end caps retain the open channel notch.
    for k in range(len(rows)-1):
        for j in range(n):
            a=(j+1)%n
            faces.append((k*n+j,k*n+a,(k+1)*n+a,(k+1)*n+j))
            if body:
                z,z1=PR[j][1],PR[a][1]
                IDs.append(1 if min(z,z1)>=2.73 and max(z,z1)<3.41 else 0)
            else:IDs.append(0)
    faces.extend((tuple(reversed(range(n))),tuple((len(rows)-1)*n+i for i in range(n))))
    IDs.extend((0,0))
    me=bpy.data.meshes.new(name)
    me.from_pydata([tuple(w*.001 for w in v) for v in p],[],faces)
    check(not me.validate(),name+" bad topology")
    me.update()
    for m in mats:me.materials.append(m)
    uv=me.uv_layers.new(name="Continuous finish projection")
    for i,poly in enumerate(me.polygons):
        poly.use_smooth=i<len(faces)-2
        poly.material_index=IDs[i]
        for l in poly.loop_indices:
            x,y,z=me.vertices[me.loops[l].vertex_index].co
            uv.data[l].uv=(.50+x/.066+.20*z/.046,.50+y/.035+.24*z/.030)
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

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    ignore=out.parent/".gitignore"
    if not ignore.exists():
        write_new(ignore,"*\n")
    check(ignore.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    stone,br,pad=material_set(root,out)
    ob=make_mesh("H119 Stone | slotted table weight",body_rows(),(stone,br),True)
    ob["Use"]="One seated guest card, inserted upward-facing in the inclined top channel."
    ob["Card tilt degrees from vertical"]=math.degrees(math.atan(SLOPE))
    make_mesh("H119 Sole | soft cork-brown pad",pad_rows(),(pad,))
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H119 built; separate sectioned card fit and photographic witness available",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K stone and bronze surface maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==3 and len(doc["images"])>=5 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded finishes")
        tex=[m for m in doc["materials"] if "soft sole" not in m["name"]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
              for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual PBR channels")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==2 and all(ob.type=="MESH" for ob in sc.objects),
          "Only the card holder body and sole, no sample lettering/paper")
    return sc

def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        bm.normal_update()
        check(all(e.is_manifold for e in bm.edges),ob.name+" must be manifold")
        check(all(f.calc_area()>1.e-13 for f in bm.faces),ob.name+" degeneracy")
        check(bm.calc_volume(signed=True)>0 and bool(ob.data.uv_layers),ob.name+" positive closed UV solid")
        unseen=set(bm.verts)
        chunks=[]
        while unseen:
            seed=unseen.pop()
            todo=[seed]
            size=0
            while todo:
                v=todo.pop()
                size+=1
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in unseen:
                        unseen.remove(w)
                        todo.append(w)
            chunks.append(size)
        coords=[v.co for v in bm.verts]
        stats=dict(faces=len(bm.faces),uv_seam_edges_before_weld=raw,bodies=len(chunks),
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),
                   lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                   hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
        return BVHTree.FromBMesh(bm),stats
    finally:
        bm.free()

def part(sc,role):
    hits=[ob for ob in sc.objects if ob.name.startswith(ASSET+" "+role+" |")]
    check(len(hits)==1,"Missing or repeated component "+role)
    return hits[0]

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def fit(sc):
    body,info=surface(part(sc,"Stone"))
    sole,pad=surface(part(sc,"Sole"))
    size=[max(x,q)-min(y,p) for x,y,q,p in zip(info["hi_mm"],info["lo_mm"],pad["hi_mm"],pad["lo_mm"])]
    check(57.99<size[0]<58.01 and 30.6<size[1]<31.0 and 19.72<size[2]<19.78,
          f"Holder optical envelope {size}")
    check(info["bodies"]==pad["bodies"]==1,"Two independently editable solid bodies")
    shoe=[]
    stone=[]
    for x in (-19.,-12.,0,12.,19.):
        for y in (-5.,0,5.):
            shoe.append(-2+hit(sole,x,y,-2,(0,0,1)))
            s=4-hit(sole,x,y,4,(0,0,-1))
            b=.75+hit(body,x,y,.75,(0,0,1))
            stone.append(b-s)
    check(max(map(abs,shoe))<.016 and max(map(abs,stone))<.022,"Flat support and actual sole seat")
    widths=[]
    angles=[]
    floor=[]
    rays=0
    tilt=math.atan(SLOPE)
    direct=(0.,-math.sin(tilt),-math.cos(tilt))
    for x in (-28.5,-26.1,-23.,-18.,-12.,-6.,0.,6.,12.,18.,23.,26.1,28.5):
        centres=[]
        # Sample the guiding walls below the asymmetric mouth chamfer
        # where the leaned paper is actually constrained, even at the ends.
        for z in (9.0,11.05,13.10):
            y=centre(z)
            la=hit(body,x,y,z,(0,-1,0))
            lb=hit(body,x,y,z,(0,1,0))
            widths.append((la+lb)*math.cos(tilt))
            centres.append(y+(lb-la)/2)
        angles.append(math.degrees(math.atan((centres[-1]-centres[0])/4.10)))
        stop=26-hit(body,x,centre(26),26,direct)*math.cos(tilt)
        floor.append(stop)
        for ds in (-CARD_T/2,0.,CARD_T/2):
            offset=ds/math.cos(tilt)
            arg=(x*.001,(centre(26)+offset)*.001,.026)
            _,_,_,d=body.ray_cast(Vector(arg),Vector(direct),.001*(26-6.74)/math.cos(tilt))
            check(d is None,f"The .55 mm paper test section cannot be inserted at X{x}, q{ds}")
            rays+=1
    check(1.28<min(widths)<1.45 and 1.58<max(widths)<1.62,"True thin slotted guide measured normal to the card")
    check(max(abs(a-math.degrees(tilt)) for a in angles)<.06,"Real lean repeats across the whole slot")
    check(5.52<min(floor)<6.0 and 6.53<max(floor)<6.59,"Rounded blind seat with end clearance")
    z=11.
    q=(.0305,centre(z)*.001,z*.001)
    _,_,_,slide=body.ray_cast(Vector(q),Vector((-1,0,0)),.061)
    check(slide is None,"Slot not actually open from end to end")
    return dict(dimensions_mm=[round(x,3) for x in size],meshes=dict(body=info,sole=pad),
                protected_sole_contact_rays=len(shoe),max_sole_seat_error_mm=round(max(map(abs,stone)),4),
                measured_slot_width_range_mm=[round(min(widths),4),round(max(widths),4)],
                rear_lean_degree_range=[round(min(angles),4),round(max(angles),4)],
                measured_card_feet_z_range_mm=[round(min(floor),4),round(max(floor),4)],
                inserted_card_gauge_thickness_mm=CARD_T,inserted_card_gauge_obstruction_rays=rays,
                full_slot_open_x_mm=58.,
                limitations="Static digital fit for a blank .55 mm cardstock gauge; no friction/compression or manufacturing tolerances asserted.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h119-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H119 QA",json.dumps(qa),flush=True)
    return sc,qa

def witness():
    beta=math.atan(SLOPE)
    c=math.cos(beta)
    geometry=[]
    for y in (-CARD_T/2,CARD_T/2):
        row=[]
        for x,v in rounded(36.5,20.4,2.8):
            Z=6.57+c*(v+20.4)
            row.append((x,centre(Z)+y/c,Z))
        geometry.append(row)
    paper=plain("Temporary uncoated oatmeal laid cardstock",(.603,.466,.328),.82)
    make_mesh("Temporary paper card",geometry,(paper,))
    ink=plain("Temporary deep oxide ink",(.060,.027,.023),.87)
    for msg,size,Z in (("MIRA",.011,30.6),("TABLE   04",.0027,23.2)):
        curve=bpy.data.curves.new("Temporary stamped typography","FONT")
        curve.body=msg
        curve.size=size
        curve.align_x="CENTER"
        card=bpy.data.objects.new("Temporary paper lettering",curve)
        bpy.context.scene.collection.objects.link(card)
        card.rotation_euler.x=math.pi/2-beta
        card.location=(0.,.001*(centre(Z)-CARD_T/2/c-.017),.001*Z)
        card.data.materials.append(ink)

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    sc,_=audit(out,mode,record=False)
    if view=="detail":
        witness()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00005))
    bpy.context.object.data.materials.append(plain("Temporary dark warm indigo-clay stage",(.137,.156,.174),.82))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.46,.437,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.24
    sc.world=world
    for loc,power,sx,sy,tint in (
        ((-.095,-.082,.126),9.6,.14,.083,(1,.943,.863)),
        ((.079,.103,.083),8.1,.115,.059,(.893,.955,1)),
        ((.063,-.108,.043),2.6,.097,.051,(1,.959,.911))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.016))-ob.location).to_track_quat("-Z","Y").to_euler()
    scene=sc
    shot_specs={
        "hero": ((0,0,.010),(-.063,-.121,.095),.078),
        "detail": ((0,0,.025),(.052,-.139,.080),.091),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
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
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.03
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h119-render-",dir=out) as tmpdir:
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
    print("H119 PNG SAVED",dest,flush=True)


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
