"""H111 - "Saffron Orbit": rotating dining-table sharing platform.
Original continuous oiled elm tray with profiled low edge and undercut;
independent warm umber cast plinth, opposed bronze races, steel rolling
train, coaxial pilot and non-slip sole; no branding, food or scene in files.
Scale/use references, only: IKEA SNUDDA circular tabletop turntable
https://www.ikea.com/jp/en/p/snudda-lazy-susan-solid-wood-40176460/
and Lipper 16-inch Acacia Lazy Susan, with a discrete gliding turntable:
https://www.lipperinternational.com/products/acacia-lazy-susan-16/
Blender: -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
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

ASSET="H111"
N=192

# Profiles are in millimetres. Every zero radius terminates at a single pole.
DECK=[(0,27.22),(8.95,27.22),(9.27,27.12),(9.45,26.88),(9.45,23.49),
      (9.6,23.18),(10.08,23),(104,23),(125,23),(153,23.40),
      (177,24.30),(194,25.65),(202,27.05),(205,28.30),(207,30.05),
      (207.83,31.84),(208,34.25),(207.82,36.54),(207.1,38.83),
      (205.67,40.49),(203.34,41.63),(200.57,42),(197.5,41.62),
      (194.61,40.74),(191.96,39.48),(188.86,38.45),(185.14,38.08),(182,38),(0,38)]
BASE=[(0,3.4),(101,3.4),(108.2,2.7),(111.3,2.7),(122.5,2.7),
      (124.4,2.99),(125.63,3.76),(126.3,4.9),(126.44,6.07),
      (125.71,7.87),(123.78,8.8),(119.5,9.56),(110,10.2),(99,10.5),
      (9.15,10.5),(9.05,10.27),(9.05,8.13),(8.85,8),(0,8)]
SOLE=[(111.3,.46),(111.7,.15),(112.55,0),(120.82,0),
      (121.73,.18),(122.28,.65),(122.43,1.47),(122.43,2.28),(122.08,2.7),
      (111.61,2.7),(111.28,2.38),(111.17,1.51)]
PIN=[(0,8),(8.60,8),(8.8,8.19),(8.8,25.76),(8.7,26.14),
     (8.42,26.4),(7.90,26.50),(0,26.50)]
BALL_CENTER_R=87.
BALL_CENTER_Z=16.5
BALL_RAD=3.6
BALL_COUNT=16

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def make_races():
    # Continuous annular seats, following the actual ball envelope
    # with a 0.055 mm digital relief rather than a graphic groove.
    track=[(87+d,16.5-.055-math.sqrt(3.6**2-d**2)) for d in (i/10 for i in range(-31,32,2))]
    track.append((87.,12.845))
    track.sort()
    top=[(78,13.66),(78.45,14.02),(80,14.19),(82,14.48),(83.36,14.80)]+track+[
         (90.64,14.80),(92,14.48),(94,14.19),(95.55,14.02),(96,13.66)]
    lower=[(78,10.89),(78.46,10.5),(95.54,10.5),(96,10.89)]+top[::-1]
    upper=[(r,33-z) for r,z in lower]
    # The opposed ball surfaces stay mirrored about Z=16.5. Extend
    # only the upper mounting flange, not the track, to meet the tray's
    # true underside Z=23 instead of leaving it supported across air.
    upper[:4]=[(78,22.60),(78.46,23.0),(95.54,23.0),(96,22.60)]
    return lower,upper

LOWER,UPPER=make_races()

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:]-.5,p[:,None]-.5
    t=math.tau
    # Quiet bookmatched elm figure with long pores and several gently changing boards.
    sway=.36*np.sin(t*(1.22*x+1.17*y))+.11*np.cos(t*(3.07*x-3.9*y))
    rings=np.sin(t*(.36*x+29*y+sway))
    hazel=np.sin(t*(.46*x+7.0*y+.13*np.cos(t*x*1.7)))
    fibres=.57*np.sin(t*(2.4*x+176*y+1.26*sway))+.33*np.cos(t*(1.42*x+261*y))
    pores=(.5+.5*np.sin(t*(.8*x+89*y+1.47*sway)))**12
    glued=.018*np.sin(np.floor((y+.512)*10)*13.54)
    elm=np.array((.52,.276,.121),dtype=np.float32)*(1+(.069*rings+.065*hazel+.037*fibres-.105*pores+glued)[...,None])
    wood=material(out,"H111 honey-oiled elm broad face",elm,.395+.038*rings+.045*pores,
                  .020*(.35*rings-.55*pores+.21*fibres),460.)
    s=wood.node_tree.nodes["Principled BSDF"]
    s.inputs["Coat Weight"].default_value=.17
    s.inputs["Coat Roughness"].default_value=.35
    pebble=.28*np.sin(t*(79*x+26*y))+.38*np.cos(t*(31*x-109*y))+.34*np.cos(t*(171*x+142*y))
    shell=np.array((.108,.053,.034),dtype=np.float32)*(1+(.14*pebble+.025*rings)[...,None])
    base=material(out,"H111 lightly pebbled umber cast shell",shell,.53+.031*pebble,
                  .008*pebble,278.)
    rr=np.hypot(x,y)
    churn=np.sin(t*(rr*326+.115*np.sin(t*(67*x+18*y))))
    bronze=np.array((.407,.248,.124),dtype=np.float32)*(1+(.096*churn+.045*pebble)[...,None])
    br=material(out,"H111 turned satin bronze",bronze,.33+.034*churn,.006*churn,218.)
    br.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.78
    pad=np.array((.092,.077,.068),dtype=np.float32)*(1+(.122*pebble)[...,None])
    rubber=material(out,"H111 cocoa silicone sole",pad,.78+.025*pebble,.008*pebble,254.)
    steel=plain("H111 polished steel balls",(.54,.57,.59),.20)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.86
    return wood,base,br,rubber,steel

def mesh(name,profiles,material,scale,n=N):
    vertices,faces=[],[]
    flat_caps=set()
    for profile,cx,cy,closed in profiles:
        rings=[]
        for r,z in profile:
            start=len(vertices)
            if r==0:
                vertices.append((.001*cx,.001*cy,.001*z))
                rings.append([start])
            else:
                for i in range(n):
                    a=math.tau*i/n
                    vertices.append((.001*(cx+r*math.cos(a)),.001*(cy+r*math.sin(a)),.001*z))
                rings.append(list(range(start,start+n)))
        j_range=range(len(rings)) if closed else range(len(rings)-1)
        for j in j_range:
            k=(j+1)%len(rings)
            p,q=rings[j],rings[k]
            is_flat=abs(profile[j][1]-profile[k][1])<.000001
            for i in range(n):
                h=(i+1)%n
                if is_flat:
                    flat_caps.add(len(faces))
                if len(p)==1:
                    faces.append((p[0],q[h],q[i]))
                elif len(q)==1:
                    faces.append((p[i],p[h],q[0]))
                else:
                    faces.append((p[i],p[h],q[h],q[i]))
    me=bpy.data.meshes.new(name)
    me.from_pydata(vertices,[],faces)
    check(not me.validate(),name+" initial invalid mesh")
    me.update()
    me.materials.append(material)
    uv=me.uv_layers.new(name="Finished planar figure")
    for p in me.polygons:
        p.use_smooth=p.index not in flat_caps
        for li in p.loop_indices:
            v=me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv=(.5+v.x*1000/scale,.5+v.y*1000/scale)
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

def disk(role,profile,material,scale,closed=False,n=N):
    return mesh(ASSET+" "+role,[(profile,0,0,closed)],material,scale,n)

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
    wood,base,bronze,rubber,steel=pbr(root,out)
    deck=disk("Deck | oiled elm",DECK,wood,460)
    deck["Motion"]="Turn about local +Z; matched upper race has the same axis."
    deck["Reference"]="IKEA 39 cm SNUDDA and Lipper 16 in turntables, reference only, unbranded original."
    deck["Usable surface radius mm"]=182.
    disk("Base | umber casting",BASE,base,278)
    disk("Sole | cocoa silicone",SOLE,rubber,254,True)
    disk("Lower race | fixed",LOWER,bronze,218,True)
    disk("Upper race | turns with deck",UPPER,bronze,218,True)["Motion"]="Keep aligned with the deck above."
    disk("Pin | fixed pilot",PIN,bronze,36,n=96)
    sph=[(0,BALL_CENTER_Z-BALL_RAD)]+[
         (BALL_RAD*math.sin(a),BALL_CENTER_Z-BALL_RAD*math.cos(a))
         for a in (i*math.pi/24 for i in range(1,24))]+[(0,BALL_CENTER_Z+BALL_RAD)]
    arr=[(sph,BALL_CENTER_R*math.cos(a),BALL_CENTER_R*math.sin(a),False)
         for a in (i*math.tau/BALL_COUNT for i in range(BALL_COUNT))]
    mesh("H111 Ball train | 16 steel spheres",arr,steel,200,24)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H111 built; re-open each format and record QA",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve internally packed 2K material maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==5 and len(doc["images"])>=10 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded finishes")
        textured=[m for m in doc["materials"] if "polished steel balls" not in m["name"]]
        check(len(textured)==4 and all("normalTexture" in m and all(
              k in m["pbrMetallicRoughness"] for k in ("baseColorTexture","metallicRoughnessTexture"))
              for m in textured),"Actual glTF PBR texture mappings")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==7 and all(ob.type=="MESH" for ob in sc.objects),"Only seven intended editable components")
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
    hits=[ob for ob in sc.objects if ob.name.startswith("H111 "+role+" |")]
    check(len(hits)==1,"Missing or repeated component "+role)
    return hits[0]

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def fit(sc):
    roles=("Deck","Base","Sole","Lower race","Upper race","Pin","Ball train")
    parts={k:surface(part(sc,k)) for k in roles}
    d,base,sole,low,up,pin,balls=[parts[k][0] for k in roles]
    stat={k:v[1] for k,v in parts.items()}
    check(all(o["bodies"]==(16 if k=="Ball train" else 1) for k,o in stat.items()),"Wrong solid component count")
    dims=[max(v["hi_mm"][i] for v in stat.values())-min(v["lo_mm"][i] for v in stat.values()) for i in range(3)]
    check(all(abs(a-b)<.02 for a,b in zip(dims,(416,416,42))),"Not a 416 mm serving deck")
    tabletop=[-4+hit(sole,*polar(117,t),-4,(0,0,1)) for t in (i*math.tau/48 for i in range(48))]
    check(max(map(abs,tabletop))<.015,"Continuous sole must touch level tabletop")
    disk_top=[50-hit(d,*polar(r,t),50,(0,0,-1)) for r in (0,65,113,171,181)
              for t in (i*math.tau/24 for i in range(24))]
    rim=[50-hit(d,*polar(200.1,t),50,(0,0,-1)) for t in (i*math.tau/36 for i in range(36))]
    unders=[hit(d,*polar(178,t),0,(0,0,1)) for t in (i*math.tau/24 for i in range(24))]
    check(max(disk_top)-min(disk_top)<.005 and min(rim)-max(disk_top)>3.87,
          "Flat loading area and true edge roll")
    check(min(unders)>24.3,"Undercut must leave room for fingers")
    yaws=[i*math.tau/24 for i in range(24)]
    pin_gaps=[hit(d,0,0,24.7,(*polar(1,t),0))-hit(pin,0,0,24.7,(*polar(1,t+y),0))
              for y in yaws for t in yaws]
    bore_roof=hit(d,0,0,24.7,(0,0,1))+24.7
    pin_top=30-hit(pin,0,0,30,(0,0,-1))
    check(min(pin_gaps)>.60 and max(pin_gaps)<.68 and .71<bore_roof-pin_top<.73,
          "The assembled deck pilot needs actual radial and axial running relief")
    track_ball_voids=[]
    track_gaps=[]
    # Reuse the actual imported objects' surfaces while indexing the moving
    # race against fixed ball positions in 24 angular poses, geometrically.
    for j in range(BALL_COUNT):
        t=math.tau*j/BALL_COUNT
        for dr in (-2.4,-1.6,-.8,0,.8,1.6,2.4):
            r=BALL_CENTER_R+dr
            x,y=polar(r,t)
            bl=8.5+hit(balls,x,y,8.5,(0,0,1))
            bh=25.-hit(balls,x,y,25.,(0,0,-1))
            lt=BALL_CENTER_Z-hit(low,x,y,BALL_CENTER_Z,(0,0,-1))
            for yaw in yaws:
                ut=BALL_CENTER_Z+hit(up,*polar(r,t-yaw),BALL_CENTER_Z,(0,0,1))
                track_ball_voids.extend((bl-lt,ut-bh))
                track_gaps.append(ut-lt)
            if dr==0:
                check(abs((bh-bl)-7.20)<.035,"Expected real individual spherical rollers")
    bg=[16.5-hit(low,*polar(86,t),16.5,(0,0,-1)) for t in yaws]
    base_top=[13-hit(base,*polar(86,t),13,(0,0,-1)) for t in yaws]
    upper_mount=[16.5+hit(up,*polar(85,t),16.5,(0,0,1)) for t in yaws]
    seat_high=[29-hit(up,*polar(85,t),29,(0,0,-1)) for t in yaws]
    lower_seat_gaps=[]
    upper_seat_gaps=[]
    for rad in (79.,82.,85.,87.,92.,95.):
        for t in yaws:
            x,y=polar(rad,t)
            lower_seat_gaps.append((8+hit(low,x,y,8,(0,0,1)))-
                                   (13-hit(base,x,y,13,(0,0,-1))))
            upper_seat_gaps.append((19+hit(d,x,y,19,(0,0,1)))-
                                   (29-hit(up,x,y,29,(0,0,-1))))
    check(min(track_ball_voids)>.015 and max(track_ball_voids)<.27,"Rolling-track relief or a ball/race overlap")
    check(min(track_gaps)>5.3,"Actual clearance between opposed bearing faces")
    check(max(map(abs,lower_seat_gaps))<.015 and max(map(abs,upper_seat_gaps))<.015,
          f"Both races must sit on their mount planes; lower {max(map(abs,lower_seat_gaps)):.5f}, upper {max(map(abs,upper_seat_gaps)):.5f} mm")
    check(min(a-b for a,b in zip(bg,base_top))>2.4 and min(seat_high)-max(upper_mount)>2.5,
          "Bearing races must be distinct from their mounting surfaces")
    return dict(dimensions_mm=[round(v,3) for v in dims],mesh=stat,serving_flat_diameter_mm=362,
                rim_relief_mm=round(min(rim)-max(disk_top),3),
                min_finger_undercut_mm=round(min(unders),3),
                pilot_running_gap_mm=[round(min(pin_gaps),3),round(max(pin_gaps),3)],
                pilot_roof_gap_mm=round(bore_roof-pin_top,3),
                min_race_gap_mm=round(min(track_gaps),3),
                min_ball_track_relief_mm=round(min(track_ball_voids),3),
                max_ball_track_relief_mm=round(max(track_ball_voids),3),
                rotation_poses_sampled=len(yaws),sampled_ball_track_clearance_comparisons=len(track_ball_voids),
                mount_plane_pairs_per_race=len(upper_seat_gaps),
                max_abs_race_seat_gaps_mm=[round(max(map(abs,g)),5) for g in (lower_seat_gaps,upper_seat_gaps)],
                limitations="Static mesh and sampled rigid rotation only; not a bearing-load, wear, material or manufacturing analysis.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h111-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H111 QA",json.dumps(qa),flush=True)
    return sc,qa

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    s=m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value=(*rgb,1)
    s.inputs["Roughness"].default_value=rough
    return m

def use_props():
    # Small resting condiment dishes show intended scale; never save the scene.
    crema=plain("Temporary photographed wheat-glaze bowl",(.65,.504,.343),.31)
    green=plain("Temporary photographed olive-glaze bowl",(.118,.181,.088),.37)
    prof=[(0,1.6),(17,1.6),(19,0),(22,0),(24,2),(30,5),(37,14),(42,23),
          (43,25),(42,26),(40,26),(38.5,23.5),(34,15),(27,8),(19,4),(0,4)]
    for i,(x,y,s) in enumerate(((-.086,.032,1.15),(.081,.038,.98),(.009,-.091,.78))):
        ob=disk("Temporary serving witness "+str(i),[(s*r,s*z) for r,z in prof],
                (crema,green,crema)[i],115,n=96)
        ob.location=(x,y,.038)

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        # Separate in Z for an explicit exploded photograph (never saved).
        for role,dz in (("Deck",.262),("Upper race",.163),("Ball train",.113),("Lower race",.067)):
            part(scene,role).location.z+=dz
    if view=="use":
        part(scene,"Deck").rotation_euler.z=math.radians(23)
        part(scene,"Upper race").rotation_euler.z=math.radians(23)
        use_props()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary muted grey-green limestone stage",(.171,.208,.209),.80))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.35,.42,.45,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.26
    scene.world=world
    aimz=.14 if view=="detail" else .047
    for loc,power,sx,sy,tint in (
        ((-.52,-.45,.78),140,.79,.49,(1,.935,.812)),
        ((.52,.49,.46),113,.52,.34,(.87,.928,1)),
        ((.16,-.52,.30),34,.43,.23,(1,.97,.91))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,aimz))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.026),(.377,-.527,.335),.517),
        "detail": ((0,0,.159),(.36,-.66,.17),.604),
        "use": ((0,0,.048),(.335,-.458,.430),.510),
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
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.22
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h111-render-",dir=out) as tmpdir:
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
    print("H111 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?",default="hero")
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
