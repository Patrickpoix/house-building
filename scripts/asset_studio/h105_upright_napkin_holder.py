"""H105 - "Cove" standing paper napkin holder. Original open stoneware stand.

Official construction/use references:
https://www.ikea.com/jp/en/p/liksidig-napkin-holder-white-80215718/
https://kalmarhome.com/products/vertical-napkin-holder
IKEA LIKSIDIG 160 x 40 x 160 mm, for 33/40 cm unfolded squares.
Kalmar Home catalog and product imagery for lower front, upright stack and
stable foot silhouette. No wood or patterns borrowed, no logos.
Unlike A203/A347 tissue boxes, paper is laid into and taken from a visible
open saddle; unlike H104 it holds a stack of folded sheets at a table.
The paper shown in one render is a temporary scale/use witness only.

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

ASSET="H105"
# Millimetres, around the closed side section. Start on the channel
# floor, move to the front lip and underside, then round the back lip
# and rejoin the floor. The cavity stays open on top and both ends.
SIDE=[
    (-9.5,10.42),(-12.8,10.45),(-15.10,10.72),(-16.62,11.53),(-17.58,12.82),
    (-18.00,14.52),(-18.29,17.43),(-18.57,21.75),(-18.83,27.58),
    (-19.18,34.95),(-19.66,43.21),(-20.26,50.21),(-20.78,53.70),(-21.40,56.03),
    (-22.21,57.50),(-23.46,58.28),(-24.88,58.37),(-26.23,57.84),
    (-27.23,56.55),(-27.70,54.71),(-27.78,51.17),(-27.45,43.54),(-27.10,35.96),
    (-26.94,28.26),(-27.03,21.39),(-27.39,15.90),(-27.80,11.79),(-28.13,8.08),
    (-28.20,5.66),(-28.02,3.72),(-27.54,2.32),(-26.64,1.14),(-25.37,.42),
    (-23.94,.08),(-22.39,0.),(-18.9,0.),(-16.14,.0),(-13.23,.44),(-11.20,.92),
    (-7.94,1.12),(0.0,1.16),(7.94,1.12),(11.20,.92),(13.23,.44),(16.14,.0),
    (19.10,.0),(23.00,.0),(24.87,.07),(26.04,.44),(27.13,1.24),(27.94,2.48),
    (28.39,4.04),(28.53,6.95),(28.33,12.45),(28.04,20.21),(27.76,29.04),
    (27.74,39.54),(28.08,50.31),(28.53,61.62),(28.88,73.58),(29.39,83.53),
    (30.02,91.42),(30.59,96.71),(30.79,100.34),(30.46,102.43),(29.78,103.98),
    (28.65,104.96),(27.26,105.34),(25.77,104.94),(24.58,103.84),(23.78,102.31),
    (23.44,100.35),(23.33,96.46),(23.00,91.21),(22.58,84.66),(21.88,74.58),
    (21.29,62.55),(20.83,51.56),(20.47,42.18),(20.22,35.25),(19.96,29.20),
    (19.72,24.22),(19.43,19.51),(19.04,15.86),(18.22,13.29),(17.07,11.94),
    (15.56,11.05),(13.12,10.54),(9.62,10.42),(0.0,10.42),
]
# End-panel bevel measurements: do not pinch the rounded edges into zero
# thickness. Interior Y stays wide enough to pass the useful stack.
X=[(-77.9,.77),(-77.78,.49),(-77.48,.25),(-77.10,.10),(-76.65,0.)]
X.extend((x,0.) for x in range(-76,77,2))
X.extend([(76.65,0.),(77.10,.10),(77.48,.25),(77.78,.49),(77.9,.77)])


def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)





def ease(v):
    f=min(1.,max(0.,v))
    return f*f*(3.-2.*f)


def draft_yz(y,z,j,x,roll):
    u=x/77.9
    fz=ease((z-15)/40.)
    rz=ease((z-15)/74.)
    # Lower scalloped front and taller gently asymmetric back. The
    # exterior quarry body, not just an image, carries this shape.
    front=(-5.55*math.exp(-(u/.44)**2)-9.1*abs(u)**4+1.7*u)*fz
    rear=(8.5*math.exp(-((u+.29)/.63)**2)-8.45*abs(u)**5-2.1*u)*rz
    zcal=z+(front if y<0 else rear)
    bow=ease((z-20)/44.)*0.65*math.cos((u-.14)*math.pi*.87)
    if ZONE_OUTSIDE[0]<=j<=ZONE_OUTSIDE[1]:
        relief=ease((z-17)/13.)*ease((99-z)/18.)
        ripple=.45*(.5+.5*math.cos((x+1.8*math.sin(z/21))*math.tau/15.9))**2
        bow+=ripple*relief*(1-abs(u)**8)
    ycal=y+math.copysign(bow, y or 1.)
    # Small end bevel via a transverse section contraction; leave main
    # proportions and floor unchanged across the primary span.
    yc=ycal*(1-roll*.052)
    zc=zcal*(1-roll*.017) + roll*.58
    return yc,zc


ZONE_OUTSIDE=(20,66)


def body(mats):
    nr=len(SIDE)
    verts=[]
    coords=[]
    fs=[]
    uv_data=[]
    marks=[]
    for x,roll in X:
        row=[draft_yz(y,z,j,x,roll) for j,(y,z) in enumerate(SIDE)]
        points=[(x,y,z) for y,z in row]
        verts.extend(points)
        dist=[0.]
        for j in range(nr):
            dist.append(dist[-1]+math.dist(row[j],row[(j+1)%nr]))
        coords.append(dist)
    for j in range(len(X)-1):
        off=j*nr
        n=off+nr
        for i in range(nr):
            k=(i+1)%nr
            fs.append((off+i,off+k,n+k,n+i))
            # Whole side sweep, scale held approximately in mm.
            uv_data.append(((.5+X[j][0]/230,coords[j][i]/230),
                            (.5+X[j][0]/230,coords[j][i+1]/230),
                            (.5+X[j+1][0]/230,coords[j+1][i+1]/230),
                            (.5+X[j+1][0]/230,coords[j+1][i]/230)))
            # Kept in separate materials across the soft lip, with
            # deliberately restrained complementary hue.
            marks.append(1 if i<=15 or i>=67 or 33<=i<=47 else 0)
    for k in (0,len(X)-1):
        order=tuple(reversed(range(nr))) if k==0 else tuple(range(nr))
        fs.append(tuple(k*nr+i for i in order))
        uv_data.append(tuple((.5+verts[k*nr+i][1]/230,.07+verts[k*nr+i][2]/230) for i in order))
        marks.append(0)
    me=bpy.data.meshes.new("Cove continuous channel and rolled lips")
    me.from_pydata([tuple(a*.001 for a in v) for v in verts],[],fs)
    check(not me.validate(),"Invalid surface data")
    me.update()
    for m in mats:
        me.materials.append(m)
    uv=me.uv_layers.new(name="Ceramic millimetre chart")
    for idx,(f,c,mark) in enumerate(zip(me.polygons,uv_data,marks)):
        f.use_smooth=idx < len(fs)-2
        f.material_index=mark
        for l,xy in zip(f.loop_indices,c):
            uv.data[l].uv=xy
    bm=bmesh.new()
    try:
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
    finally:
        bm.free()
    ob=bpy.data.objects.new("H105 - Cove standing holder",me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def finishes(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    broad=.47*np.sin(t*(8*x+2*y))+.28*np.cos(t*(7*x-12*y))
    flow=.48*np.cos(t*(24*x+39*y)+broad)+.31*np.sin(t*(31*x+61*y)-.7*broad)
    sugar=.51*np.cos(t*(234*x+251*y))+.28*np.sin(t*(147*x-261*y))
    speck=(np.maximum(np.random.default_rng(402105).random((RESOLUTION,RESOLUTION),dtype=np.float32)-.9964,0.)*244)**1.58
    mats=[]
    for name,rgb,rough,amp,coat in (
        ("H105 baked almond glaze",(.692,.467,.310),.452,.013,.094),
        ("H105 oat cream inner glaze",(.849,.717,.547),.426,.010,.11)):
        color=(1.+(.033*broad+.023*flow+.013*sugar-.139*speck)[...,None])*np.array(rgb,dtype=np.float32)
        roughness=rough+.027*flow+.022*sugar+.14*speck
        height=amp*(.29*broad+.25*flow+.18*sugar-.18*speck)
        mat=material(out,name,color,roughness,height,230.)
        bs=mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Coat Weight"].default_value=coat
        bs.inputs["Coat Roughness"].default_value=.38
        mats.append(mat)
    return mats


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
    obj=body(finishes(root,out))
    obj["Use"]="Supports a stack of folded paper napkins upright; accessible at the top"
    obj["Units"]="m; +Z up; ground centre origin"
    obj["Material"]="Almond-oat stoneware exterior and warmed cream inner glaze"
    obj["References"]="IKEA LIKSIDIG; Kalmar Home Vertical Napkin Holder"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H105 build saved; verified reopen/import and visuals still required",flush=True)


def load(out,mode):
    source=out/(ASSET+"."+mode)
    check(source.is_file() and source.stat().st_size>10000,str(source))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)>=6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),"Six packed 2K maps")
    else:
        with source.open("rb") as f:
            m,v,t,n,typ=struct.unpack("<4s4I",f.read(20))
            check((m,v,t,typ)==(b"glTF",2,source.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(f.read(n))
        check(len(doc["images"])>=5 and all("bufferView" in x and "uri" not in x for x in doc["images"]),"Embedded maps")
        check(len(doc["materials"])==2 and all("normalTexture" in m and
              "baseColorTexture" in m["pbrMetallicRoughness"] and
              "metallicRoughnessTexture" in m["pbrMetallicRoughness"] for m in doc["materials"]),"glTF PBR")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(source),merge_vertices=True)
    scene=bpy.context.scene
    check(len(scene.objects)==1 and len([o for o in scene.objects if o.type=="MESH"])==1,
          "Only the upright holder belongs in the asset; no napkins or photo studio")
    return scene,scene.objects[0]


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




def maybe(tree,o,d):
    _,_,_,r=tree.ray_cast(Vector(tuple(x*.001 for x in o)),Vector(d),.3)
    return None if r is None else r*1000


def fit(tree,geom):
    dims=[round(b-a,3) for a,b in zip(geom["lo_mm"],geom["hi_mm"])]
    check(155<dims[0]<157 and 57<dims[1]<63 and 111<dims[2]<117,"Asset dimensional check")
    feet=[shot(tree,x,y,-5,(0,0,1))-5 for x in (-67,-46,-23,0,23,46,67) for y in (-21,-18.4,18.4,21)]
    check(max(map(abs,feet))<.025,"Bottom rail contacts not planar")
    floors=[120-shot(tree,x,y,120,(0,0,-1)) for x in (-75,-50,-25,0,25,50,75) for y in (-11,-5,0,5,11)]
    check(min(floors)>10.35 and max(floors)<10.52,"Paper support plane missing or warped")
    clear=[]
    slots=[]
    for x in (-73,-51,-24,0,24,51,73):
        for z in (14,18,24,30,36,42,44):
            front=shot(tree,x,0,z,(0,-1,0))
            back=shot(tree,x,0,z,(0,1,0))
            slots.append(front+back)
            # 22 mm stack at bottom, leaning 6.3% to the rear.
            cy=1.0+.063*(z-10.42)
            clear.append(min(front+cy-11,back-cy-11))
    check(min(clear)>4.8,"22 mm stack envelope does not clear both retaining leaves")
    lift_nominal=[]
    for x in (-73,-52,-24,0,24,52,73):
        for y in (-9.9,-5.5,0.,5.5,12.,13.1):
            lift_nominal.append(maybe(tree,(x,y,11.1),(0,0,1)))
    check(all(d is None for d in lift_nominal),"Straight upward stack extraction envelope obstructed")
    front_max=[]
    rear=[]
    for x in (-65,-45,-25,0,25,45,65):
        front_max.append(max(180-shot(tree,x,y,180,(0,0,-1)) for y in (-27.,-26,-25,-24,-23.)))
        rear.append(max(180-shot(tree,x,y,180,(0,0,-1)) for y in (24.8,26,27,28,29.)))
    check(min(rear)-max(front_max)>37,"Lower access lip does not expose paper frontage")
    check(170.42-max(front_max)>108,"Padded paper not easy to grasp above front")
    return dict(dimensions_mm=dims,feet_probed=len(feet),foot_abs_max_mm=round(max(map(abs,feet)),5),
                floor_probes=len(floors),floor_height_mm=[round(min(floors),3),round(max(floors),3)],
                sampled_slot_width_mm=[round(min(slots),3),round(max(slots),3)],
                stack_witness_mm=[160,22,160],stack_min_side_clearance_mm=round(min(clear),3),
                upward_extraction_rays=len(lift_nominal),front_crest_range_mm=[round(min(front_max),3),round(max(front_max),3)],
                back_crest_range_mm=[round(min(rear),3),round(max(rear),3)],
                limitations="Fixed folded stack envelope only; not a friction, flex, impact, food or manufacturing test.")


def audit(out,mode,record=True):
    scene,ob=load(out,mode)
    tree,geom=surface(ob)
    data={"asset":ASSET,"format":mode,"mesh":geom,"actual_fit":fit(tree,geom)}
    if record:
        write_new(out/f"h105-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H105 QA",json.dumps(data),flush=True)
    return scene,data


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m





def napkins():
    """Temporary twelve unbranded soft-creased paper sheets; not saved."""
    shades=[(.571,.611,.472),(.695,.711,.581),(.748,.716,.580)]
    mats=[]
    for i,col in enumerate(shades):
        m=plain("Temporary dyed and embossed paper "+str(i),col,.77)
        bs=m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Sheen Weight"].default_value=.22
        nt=m.node_tree
        uv=nt.nodes.new("ShaderNodeTexCoord")
        no=nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value=166
        no.inputs["Detail"].default_value=2.2
        nt.links.new(uv.outputs["UV"],no.inputs["Vector"])
        bump=nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value=.24
        bump.inputs["Distance"].default_value=.00027
        nt.links.new(no.outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
        mats.append(m)
    nx,nz=48,46
    for j in range(12):
        pts,uv,faces=[],[],[]
        mat=mats[0] if j<3 else mats[1] if j<8 else mats[2]
        dy=-9.25+j*1.7
        for iz in range(nz+1):
            v=iz/nz
            for ix in range(nx+1):
                u=2*ix/nx-1
                t=2*v-1
                x=u*(80-.25*(j%3))*math.sqrt(1-.039*t**12)+.65*math.sin(.9*j)
                z=10.45+159.6*v*math.sqrt(1-.039*u**12)+eased(v)*(.73*(j%4)+1.3*math.sin(5*u+j*.87))
                y=dy+.063*(z-10.42)
                fold=eased(v)*(1.25*math.cos(math.pi*u)+.44*math.sin(3.8*u+j*.53))
                border=.15*math.exp(-((abs(u)-.895)/.043)**2)*math.cos(118*v) if v>.025 else 0.
                y+=fold+border
                pts.append((x*.001,y*.001,z*.001))
                uv.append((.5+.5*u,v))
        for k in range(nz):
            for i in range(nx):
                idx=k*(nx+1)+i
                faces.append((idx,idx+1,idx+nx+2,idx+nx+1))
        label="Temporary folded paper witness "+str(j+1)
        me=bpy.data.meshes.new(label)
        me.from_pydata(pts,[],faces)
        me.update()
        ch=me.uv_layers.new(name="Napkin paper fibre")
        for l in me.loops:
            ch.data[l.index].uv=uv[l.vertex_index]
        for p in me.polygons:
            p.use_smooth=True
        ob=bpy.data.objects.new(label,me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(mat)
        solid=ob.modifiers.new("Paper edge thickness","SOLIDIFY")
        solid.thickness=.00042


def eased(v):
    return v*v*(3-2*v)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    if view=="detail":
        napkins()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.132,.148,.143),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.33,-.24,.36),24.2,.40,.26,(1,.94,.84)),
        ((.17,.22,.30),15.8,.27,.21,(.88,.937,1)),
        ((.28,-.18,.21),2.5,.18,.19,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.05))-ob.location).to_track_quat("-Z","Y").to_euler()
    aim=Vector((0,0,.049) if view=="hero" else (0.,0,.093))
    pos=Vector((.23,-.31,.23) if view=="hero" else (.19,-.36,.174))
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.238 if view=="hero" else .281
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
    with tempfile.TemporaryDirectory(prefix=".h105-render-",dir=out) as tmpdir:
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
    print("H105 PNG SAVED",dest,flush=True)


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
