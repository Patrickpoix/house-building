"""H112 - "Orchard Air": six-bay ventilated kitchen knife holder.
Original slim warm walnut cheeks with actual through windows, honey ash
graduated slot guides, a low smoked-clay removable drip catch and four feet.
No knives, digital cutting functions, logos or set dressing in the deliverables.
Form/use references:
https://wusthof.co.uk/products/classic-knife-block-slim (angled/open block)
https://www.rosle.com/media/fe/fe/1f/1673941906/ROESLE_Katalog_Kueche_2023_ENG_ohne_Preise.pdf#page=84
(open design; construction, details, measurements & finishes here are original).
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

ASSET="H112"
CHEEK=[(-74,36),(-74,57),(-70,80),(-63,104),(-50,136),(-34,171),(-14,205),
       (8,235),(24,252),(36,256),(48,253),(58,243),(62,228),(64,180),
       (64,120),(64,66),(61,44),(54,33),(42,28),(-48,28),(-60,29),(-70,31)]
ROWS=[(-58,103),(-43,136),(-27,169),(-10,196),(8,220),(27,238),(47,246)]
YSHIFT=-5.
FEET=[(x,y) for x in (-43,43) for y in (-65,56)]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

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
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:]-.5,p[:,None]-.5
    t=math.tau
    curly=.38*np.sin(t*(1.6*x+3.1*y))+.17*np.cos(t*(.67*x-1.9*y))
    early=np.sin(t*(.35*x+42*y+curly))
    late=np.sin(t*(.66*x+15.7*y+.11*np.sin(t*1.85*x)))
    streak=.53*np.sin(t*(x*.8+y*99+curly))+.37*np.cos(t*(x*1.5+y*167))
    pores=(.5+.5*np.sin(t*(x*1.4+y*225+curly)))**16
    timber=lambda rgb:np.array(rgb,dtype=np.float32)*(1+(
        .073*early+.078*late+.059*streak-.108*pores)[...,None])
    wood=material(out,"H112 rich oiled walnut",timber((.321,.147,.079)),
                  .409+.042*early+.038*pores,.024*(.34*early+.21*streak-.39*pores),275.)
    ash=material(out,"H112 warm honey ash rails",timber((.588,.371,.201)),
                 .431+.048*late+.024*pores,.020*(.35*early+.24*streak-.23*pores),203.)
    for mat in (wood,ash):
        sh=mat.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=.14
        sh.inputs["Coat Roughness"].default_value=.40
    freckle=.37*np.cos(t*(87*x+139*y))+.33*np.sin(t*(159*x-93*y))+.26*np.cos(t*(29*x-173*y))
    ashpit=(.5+.5*np.sin(t*(217*x+263*y)))**13
    flow=.47*np.cos(t*(1.7*x+3.2*y))+.41*np.cos(t*(3*x-2*y))
    clay=np.array((.329,.124,.078),dtype=np.float32)*(1+(.087*flow+.066*freckle-.080*ashpit)[...,None])
    dish=material(out,"H112 satin smoke-terracotta catch",clay,
                  .45+.043*flow+.026*freckle,.018*(.25*flow+.25*freckle-.24*ashpit),172.)
    dish.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.08
    return wood,ash,dish,plain("H112 low cocoa silicone",(.050,.037,.026),.72)

def corners(a,b,r,k=9):
    p=[]
    for i,(xc,yc) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(k):
            t=(i+j/(k-1))*math.pi/2
            p.append((xc+r*math.cos(t),yc+r*math.sin(t)))
    return p

def cheek_points():
    # Match the same count on every round by feathering 3 stations per corner.
    result=[]
    for j,at in enumerate(CHEEK):
        prior=CHEEK[j-1]; nxt=CHEEK[(j+1)%len(CHEEK)]
        near=tuple(.16*x+.84*y for x,y in zip(prior,at))
        far=tuple(.84*x+.16*y for x,y in zip(at,nxt))
        for k in range(4):
            t=k/3
            result.append(tuple((1-t)**2*a+2*(1-t)*t*b+t*t*c for a,b,c in zip(near,at,far)))
    return result

def cheek(sign):
    pts=cheek_points()
    hole=[(3+(y-3)*.78,116+(z-116)*.77) for y,z in pts]
    # Loop around the side-wall cross-section: outside at front/back,
    # then around the full vent opening and return. No blind decal.
    rows=[(45,.040),(45.20,.019),(45.72,.006),(46.30,0),(54.65,0),
          (55.35,.008),(55.82,.024),(56,.047),(56,.944),(55.81,.967),
          (55.32,.989),(54.66,1),(46.30,1),(45.72,.990),(45.19,.972),(45,.949)]
    result=[[(x*sign,(1-f)*y+f*q,(1-f)*z+f*w) for (y,z),(q,w) in zip(pts,hole)]
            for x,f in rows]
    # Flat bottom spans the rim mount at real z=28; the two broad end
    # faces retain the smallest radius around the exterior edge.
    return [[(x,y,28 if z<31 and -44<y<38 else z) for x,y,z in row] for row in result]

def rails(c,top,j):
    zlow=31.5+.62*j
    rows=[(zlow,44.21,2.74,.98),(zlow+.18,44.58,3.06,1.22),
          (zlow+.59,44.90,3.43,1.41),(zlow+1.,45,3.50,1.48),
          (top-1.14,45,3.50,1.48),(top-.68,44.87,3.37,1.38),
          (top-.23,44.53,3.02,1.13),(top,44.18,2.69,.95)]
    return [[(x,y+c,z+.09*y) for x,y in corners(a,b,r)] for z,a,b,r in rows]

CATCH=[(55.1,77.7,13.5,3.0),(57.9,80.2,15.4,3.55),(59.4,82.4,17.3,4.72),
       (60.6,83,18.7,6.30),(61,83,19.4,8),(61,83,19.4,23.5),
       (60.67,82.67,19.1,26.08),(59.68,81.76,18.2,27.47),(58.2,80.44,17.0,28),
       (47,71,13.0,28),(44.65,68.67,11.8,27.33),(43.24,67.27,10.8,25.6),
       (41.7,65.7,10.2,18.3),(39.93,63.9,9.6,11.5),(37.05,61.04,7.9,8),
       (32.8,57.4,7.1,7.4),(29.4,55.3,6.5,7.4)]

def catch():
    return [[(x,y+YSHIFT,z) for x,y in corners(a,b,r)] for a,b,r,z in CATCH]

def feet():
    H=[(4.73,5.51,2.13,0),(5.35,6.12,2.42,.21),(5.79,6.57,2.65,.81),
       (5.88,6.68,2.9,1.7),(5.77,6.6,2.9,2.6),(5.45,6.25,2.6,3)]
    return [[[(x+cx,y+cy,z) for x,y in corners(a,b,r)] for a,b,r,z in H] for cx,cy in FEET]

def unit_mesh(name,series,material,role):
    v,f=[],[]
    flat=set()
    for rows,close in series:
        start=len(v)
        n=len(rows[0])
        v.extend(tuple(a*.001 for a in p) for row in rows for p in row)
        for j in range(len(rows) if close else len(rows)-1):
            k=(j+1)%len(rows)
            for i in range(n):
                i2=(i+1)%n
                f.append(tuple(start+q for q in (j*n+i,j*n+i2,k*n+i2,k*n+i)))
        if not close:
            flat.add(len(f))
            f.append(tuple(start+i for i in reversed(range(n))))
            flat.add(len(f))
            f.append(tuple(start+(len(rows)-1)*n+i for i in range(n)))
    name=ASSET+" "+name
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f)
    check(not me.validate(),name+" invalid mesh")
    me.update()
    me.materials.append(material)
    uv=me.uv_layers.new(name="UV follows timber figure and fired finishes")
    for p in me.polygons:
        p.use_smooth=p.index not in flat
        if role=="cheek" and abs(p.normal.x)>.9998:
            p.use_smooth=False
        for li in p.loop_indices:
            x,y,z=me.vertices[me.loops[li].vertex_index].co
            if role=="cheek":
                u,w=.49+(z-.11-.3*y)/.287,.51+(y-.20*(z-.12))/.21
            elif role=="guide":
                u,w=.42+(z-.108)/.27,.51+(x+.15*y)/.127
            else:
                u,w=.5+x/.138,.5+y/.184
            uv.data[li].uv=(u,w)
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
    walnut,ash,clay,pad=finish(root,out)
    for side,sign in (("Left",-1),("Right",1)):
        ob=unit_mesh(side+" cheek | open walnut arch",[(cheek(sign),True)],walnut,"cheek")
        ob["Function"]="Permanent frame support with open side ventilation and hidden glue-face lands."
    for i,(y,top) in enumerate(ROWS):
        r=unit_mesh(f"Guide {i+1:02} | chamfered ash",[(rails(y,top,i),False)],ash,"guide")
        r["Storage"]="Seven tactile rails make six independent storage bays."
    ob=unit_mesh("Catch | smoke-terracotta",[(catch(),False)],clay,"catch")
    ob["Function"]="Shallow concave water catch with a glazed radiused interior, separate from the wooden frame."
    unit_mesh("Feet | four silicone pads",[(s,False) for s in feet()],pad,"feet")
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H112 saved both formats; re-open & audit",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine internally packed 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==4 and len(doc["images"])>=8 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded finishes")
        textured=[m for m in doc["materials"] if "silicone" not in m["name"]]
        check(len(textured)==3 and all("normalTexture" in m and all(
              k in m["pbrMetallicRoughness"] for k in ("baseColorTexture","metallicRoughnessTexture"))
              for m in textured),"Actual glTF PBR texture mappings")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==11 and all(ob.type=="MESH" for ob in sc.objects),
          "Only eleven intended editable component meshes")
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

def present_hit(tree,x,y,z,a,dist):
    _,_,_,value=tree.ray_cast(Vector((x*.001,y*.001,z*.001)),Vector(a),dist*.001)
    return value is not None

def fit(sc):
    ids=["Left cheek","Right cheek"]+[f"Guide {i+1:02}" for i in range(7)]+["Catch","Feet"]
    parts={k:surface(part(sc,k)) for k in ids}
    stat={k:v[1] for k,v in parts.items()}
    dims=[max(v["hi_mm"][i] for v in stat.values())-min(v["lo_mm"][i] for v in stat.values()) for i in range(3)]
    check(abs(dims[0]-122)<.02 and abs(dims[1]-166)<.02 and 255.<dims[2]<256.,
          "Countertop organiser dimensions")
    check(all(v["bodies"]==(4 if k=="Feet" else 1) for k,v in stat.items()),
          "All mounts, cheeks and individual guides must actually be closed shells")
    l,r=[parts[k][0] for k in ids[:2]]
    rails=[parts[k][0] for k in ids[2:9]]
    tray,feet=[parts[k][0] for k in ("Catch","Feet")]
    gl=[-4+hit(feet,x,y,-4,(0,0,1)) for a,b in FEET for x,y in ((a,b),(a+3,b),(a,b+4))]
    check(max(map(abs,gl))<.015,"Four continuous feet touch the same counter plane")
    tray_bottom=[-4+hit(tray,x,y,-4,(0,0,1)) for x,y in FEET]
    pad_tops=[7-hit(feet,x,y,7,(0,0,-1)) for x,y in FEET]
    check(max(abs(a-b) for a,b in zip(tray_bottom,pad_tops))<.02,"The catch seats on each actual pad")
    seat=[28-(-10+hit(tree,x,y,-10,(0,0,1))) for tree,x in ((l,-50),(r,50))
          for y in (-36,-20,0,20,32)]
    check(max(map(abs,seat))<.03,"Each side frame seats at the catch rim")
    catch_depth=28-(39-hit(tray,0,0,39,(0,0,-1)))
    check(20.5<catch_depth<20.7,"Physical recessed drip catch with continuous floor")
    results=[]
    for j,((a,z1),(b,z2)) in enumerate(zip(ROWS,ROWS[1:])):
        yc=(a+b)/2
        sw=[]
        for x in (-31,-19,0,19,31):
            for z in range(43,int(z1)-3,7):
                ld=hit(rails[j],x,yc,z,(0,-1,0))
                rd=hit(rails[j+1],x,yc,z,(0,1,0))
                sw.append(ld+rd)
        expect=b-a-7
        check(abs(min(sw)-expect)<.035 and abs(max(sw)-expect)<.035,"True parallel bay opening")
        coupon_width=65.
        coupon_length=(66,97,128,156,186,203)[j]
        coupon_thickness=2.4
        clear_to_floor=[]
        for x in (-32.5,-24.38,-16.25,-8.13,0,8.13,16.25,24.38,32.5):
            for dy in (-coupon_thickness/2,0,coupon_thickness/2):
                floor=270-hit(tray,x,yc+dy,270,(0,0,-1))
                check(7.35<floor<8.65,"Straight storage approach ends inside actual drip catch")
                check(not any(present_hit(t,x,yc+dy,270,(0,0,-1),270-floor-.2)
                              for t in (*rails,l,r,feet)),"A solid obstructs the intended through approach")
                clear_to_floor.append(z1-5-floor-coupon_length)
        # Test the full lateral passage through both actual window meshes,
        # at this particular bay, not just against its construction outline.
        vent=[]
        for z in range(41,135):
            if not any(present_hit(t,-70,yc,z,(1,0,0),140) for t in (l,r,*rails,tray)):
                vent.append(z)
        bands=[]
        for z in vent:
            if not bands or z!=bands[-1][-1]+1:
                bands.append([z])
            else:
                bands[-1].append(z)
        max_band=max(bands,key=len,default=[])
        check(len(max_band)>34,"Every storage bay must exchange air through both open side frames")
        check(min(clear_to_floor)>15.,"Gauge tip must clear the catch floor")
        results.append(dict(slot=j+1,width_mm=round(min(sw),3),blunt_gauge_xyz_mm=[
            coupon_width,coupon_thickness,coupon_length],gauge_approach_rays=len(clear_to_floor),
            min_available_tip_clearance_mm=round(min(clear_to_floor),3),air_channel_checked_vertical_band_mm=[
                max_band[0],max_band[-1]]))
    return dict(dimensions_mm=[round(v,3) for v in dims],mesh=stat,catch_depth_mm=round(catch_depth,3),
                outsole_contact_mm=round(max(map(abs,gl)),5),slots=results,
                limitations="Rigid display geometry and sampled clear paths for blunt sizing gauges. No airflow-rate, fluid retention, safety, load or manufacturing claim.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h112-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H112 QA",json.dumps(qa),flush=True)
    return sc,qa

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary mutegreen paper",(.161,.198,.193),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.37,.44,.45,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.32
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.36,-.42,.57),112,.64,.47,(1,.94,.852)),
        ((.38,.39,.46),71,.42,.31,(.85,.935,1)),
        ((.27,-.43,.29),40,.34,.21,(1,.94,.86))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.139))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,-.004,.133),(-.33,-.343,.188),.405),
        "detail": ((0,-.004,.174),(.267,-.188,.258),.269),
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
    scene.view_settings.exposure=-.12
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h112-render-",dir=out) as tmpdir:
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
    print("H112 PNG SAVED",dest,flush=True)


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
