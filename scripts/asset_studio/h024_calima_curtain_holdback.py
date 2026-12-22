"""H024 • Calima, sculpted open curtain holdback.

First-party scale and category references, not copied geometry:
https://www.potterybarn.com/products/pb-standard-metal-drape-holdbacks-antique-bronze/
https://www.rejuvenation.com/products/universal-drapery-tieback/

Original ribbon-swept open brass arm, concealed wall rose and removable mount
assembly. Drape is photography only. No carrying-capacity or mounting claim.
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
from h001_bookends import aim,collection,finish_edges,mat,solid
from h002_boot_jack import blank,close,flat,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle,punch,upright
from h005_raincoat_valet import sweep
from h009_city_stroller import catm,panel_grid

ID="H024"
REFS=("https://www.potterybarn.com/products/pb-standard-metal-drape-holdbacks-antique-bronze/",
      "https://www.rejuvenation.com/products/universal-drapery-tieback/")
ARM="Forged_open_brass_ribbon"
EXPECT=13
PATH=((0.,8.2,45.8),(-7.,27.5,45.2),(-17.7,51.2,44.3),(-18.6,77.5,42.9),(-8.5,98.9,40.5),
      (13.1,112.3,39.7),(41.2,116.4,41.7),(69.6,108.8,45.1),(91.6,91.4,50.5),
      (104.3,68.8,58.2),(107.2,54.0,65.7))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN; size 320–3000; samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def part(c,n,vfu,m,ed=0.):
    o=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.50)
    return o

def front(c,n,pts,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(pts,flat(-y1),flat(-y0))),m,ed)

def face_ring(c,n,x,z,r1,r0,y0,y1,m):
    return part(c,n,upright(annulus(x,z,r1,r0,-y1,-y0,68)),m,.21)

def rosette(c,n,sections,m):
    rings=[[(x*(1.-.047*((z-45.5)/hh)**2),y,z) for x,z in rounded(-w,w,45.5-hh,45.5+hh,r)]
           for y,w,hh,r in sections]
    return sweep(n,rings,c,m,False)

def carved(c,m):
    p=catm(PATH);r=[]
    N=len(p)
    for j,q in enumerate(p):
        t=j/(N-1)
        q=Vector(q);v=(Vector(p[min(j+1,N-1)])-Vector(p[max(j-1,0)])).normalized()
        P=Vector((0.,0.,1.));up=(P-v*v.dot(P)).normalized();side=v.cross(up).normalized()
        broad=6.20+1.92*math.sin(math.pi*t)**.72+.75*t
        height=7.62+2.22*math.sin(math.pi*t)**2
        taper=1. if t<.92 else (.16+.84*(math.sin(math.pi*(1.-t)/.16))**.5)
        rr=[]
        for k in range(36):
            a=math.tau*k/36.;si,co=math.sin(a),math.cos(a)
            si=math.copysign(abs(si)**.88,si);co=math.copysign(abs(co)**.82,co)
            rr.append(tuple(q+taper*(broad*co*side+height*si*up)))
        r.append(rr)
    return sweep(ARM,r,c,m,True)

def screw(c,n,z,m):
    o=front(c,n,circle(0.,z,3.32,56),2.8,4.47,m,.31)
    slit=front(c,"Temporary_visible_mount_recess",rounded(-1.95,1.95,z-.46,z+.46,.33),
              3.88,5.12,m)
    punch(o,slit)
    return o

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H024 Calima • sculpted drapery holdback",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original open curved curtain retainer with two concealed fasteners. No strength, egress, fabric-fit, safety or decorative finish guarantee."
    mount=collection("01 Concealed wall fixing and escutcheon",c)
    arm=collection("02 Sculpted rolled arm and collar",c)
    brass,_=mat("Cognac bronze • soft satin forged wrap",.399,(.412,.290,.176),.61)
    bronze,_=mat("Dark smoked bronze • mounting crown",.465,(.190,.128,.081),.57)
    steel,_=mat("Dull steel • independent mounting screws",.367,(.345,.320,.266),.64)
    elast,_=mat("Bitter walnut • isolated mounting gasket",.689,(.100,.071,.044))
    base=front(mount,"Hidden_surface_bearing_plate",rounded(-21.2,21.2,15.5,75.5,9.1),-.10,3.34,bronze,.59)
    for z,n in ((24.5,"lower"),(66.5,"upper")):
        cut=front(mount,"Temporary_mount_plate_slot",rounded(-2.17,2.17,z-2.8,z+2.8,1.82),-1.,4.35,bronze)
        punch(base,cut)
        face_ring(mount,n+"_separate_bridge_washer",0.,z,4.54,1.86,2.65,3.52,steel)
        screw(mount,n+"_hidden_screw_head",z,steel)
        front(mount,n+"_full_depth_wall_shank",circle(0.,z,1.70,42),-14.6,2.95,steel,.24)
    rosette(mount,"Concealed_press_gasket",[(-.72,19.7,28.8,9.0),(.48,20.04,29.2,9.3)],elast)
    rosette(arm,"Independent_soft_rectangular_wall_rose",[(2.19,21.4,30.6,10.2),
         (4.18,22.5,31.2,10.7),(6.0,21.0,29.9,10.4),(8.54,18.2,27.5,9.4)],
         bronze)
    face_ring(arm,"Waisted_metal_collar",0.,45.8,11.6,7.44,7.92,13.84,brass)
    front(arm,"Crown_pin_shine_disc",circle(0.,45.8,5.84,56),7.64,9.42,bronze,.25)
    carved(arm,brass)
    # Vertical inset set-head on underside blends into the sculpted arm root.
    rings=[[(x,15.25+a,z) for x,a in circle(0.,0.,r,48)] for r,z in ((2.42,37.1),(2.54,37.75),(2.2,39.5))]
    sweep("Separate_under_arm_hardware_cap",rings,arm,steel,True)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def bound(o,i,fn):return 1.e3*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,vec,length):
    inv=o.matrix_world.inverted()
    hit,_,_,_=o.ray_cast(inv@(Vector(p)*.001),(inv.to_3x3()@Vector(vec)).normalized(),distance=length*.001)
    return not hit

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECT or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, {EXPECT} expected")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            if bad or not o.data.uv_layers or vol<=0 or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad}, volume={vol}")
            rows.append((n,raw,bad,round(vol,11)))
        finally:bm.free()
    plate=obs["Hidden_surface_bearing_plate"]
    arm=obs[ARM];hi=bound(arm,1,max)
    if not 120.<hi<129.:raise ValueError("insufficient projected return")
    if not all(clear(plate,(0.,-8.,z),(0,1,0),20.) for z in (24.5,66.5)):
        raise ValueError("concealed mounting plate does not have real fastener apertures")
    probes=[(35.,43.),(48.,46.),(61.,52.),(32.,76.),(59.,70.)]
    for x,y in probes:
        if not clear(arm,(x,y,-20.),(0,0,1),135.):raise ValueError("curtain space blocked")
    # The front of the curved arm must still be present to catch the model drape.
    guard=ray(arm,(45.,153.,42.),(0,-1,0)).y
    if not 116.<guard<127.:raise ValueError("missing closed front segment of J arm")
    bounds=[[min(bound(o,i,min) for o in obs.values()) for i in range(3)],
            [max(bound(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":bounds,
        "curtain_clear_samples":len(probes),"front_return_y_mm":round(guard,3),
        "scope":"Geometric checks only; no strength or installation certification"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECT or len(q.get("materials",[]))!=4:
            raise ValueError("expected independent geometry and four PBR materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV not exported")
        d["glb_materials"]=len(q["materials"])
    print("H024 QA "+json.dumps(d),flush=True)

def draped(sc):
    c=collection("Photo only • gathered linen witness",sc.collection)
    cloth,bs=mat("Photo only • de-saturated oat linen",.737,(.324,.240,.158))
    nt=cloth.node_tree;N=nt.nodes;L=nt.links
    v=N.new("ShaderNodeTexCoord");noise=N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=325.;noise.inputs["Detail"].default_value=2.28
    L.new(v.outputs["Generated"],noise.inputs["Vector"])
    bump=N.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.31;bump.inputs["Distance"].default_value=.00042
    L.new(noise.outputs["Fac"],bump.inputs["Height"]);L.new(bump.outputs[0],bs.inputs["Normal"])
    grid=[]
    for k in range(115):
        z=-169.+377.*k/114.
        spread=min(1.65,abs(z-43.)/104.)
        x0=46.+.14*(z-43.) if z>43. else 46.+.064*(43.-z)
        y0=57.-.07*(z-43.) if z>43. else 57.-.035*(43.-z)
        ar=26.3+12.1*spread;br=23.2+5.2*spread
        pp=[]
        for j in range(113):
            t=-2.89+5.9*j/112.
            wrinkle=1.+.145*math.sin(5.0*t+.013*z)+.082*math.cos(9.*t-.009*z)
            x=x0+ar*math.sin(t)*wrinkle
            y=y0+br*math.cos(t)*wrinkle+4.12*math.sin(t)*spread
            pp.append((x,y,z))
        grid.append(pp)
    panel_grid(c,"Photo partial optical fabric drape",grid,.82,cloth)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    tmp=collection("Photo only • dark warm architectural wall",sc.collection)
    back,_=mat("Photo only • warm charcoal limewash",.852,(.082,.059,.046))
    coat_rect(tmp,"Photo host wall",-472.,492.,-31.,-.79,-423.,491.,back,r=7.5,ed=.93)
    if a.view=="detail":draped(sc)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(k.type=="OPTIX" for k in pr.devices):raise RuntimeError("OptiX unavailable")
        for k in pr.devices:k.use=k.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.81);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.30
    sc.world=bpy.data.worlds.new("Photo only • soft dim fill");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.386,.428,.461,1.)
    k.inputs["Strength"].default_value=.35
    for pos,power,sz,col in (((-.177,.247,.257),24.,.127,(1.,.925,.812)),
                              ((.208,.203,.155),13.4,.116,(1.,.970,.901)),
                              ((.104,.192,-.091),8.7,.113,(.888,.936,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.038,.061,.046))
    if a.view=="hero":pos,focus,scale=(.187,.347,.263),(.043,.065,.046),.243
    else:pos,focus,scale=(.184,.336,.177),(.045,.062,.050),.236
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.0006;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
