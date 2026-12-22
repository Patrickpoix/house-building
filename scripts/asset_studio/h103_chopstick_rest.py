"""H103: original "Two Banks" ceramic chopstick rest, an individual category.

Official references, photographs viewed:
https://kinto-usa.com/products/26891 (HIBI porcelain; 45 x 40 x 13 mm)
https://www.astierdevillatte.com/en/platters-salad-bowls-stands/2252-knifechopsticks-rest.html
(Setsuko glazed ceramic; published 55 mm length and 15 mm height).

Inspired by their small scale and hand-rounded finishes, not their shapes:
this original has two true continuous saddles, bevelled sculptural sidewall,
and a relieved unglazed bearing foot. No copied imagery, models or marks.
Temporary chopsticks are not part of either deliverable.

Blender -- build r01; -- audit r01 blend|glb;
-- render r01 blend|glb hero|detail [--size 1600] [--samples 68].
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

ASSET="H103"
NX,NY=144,80
SADDLES=(-10.6,10.6)
TIP_Y,END_Y,BEARING_Y=-55.,175.,174.
def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)



def crown(x,y):
    wells=sum(math.exp(-((x-u)/3.15)**2) for u in SADDLES)
    return (8.6+4.7*math.exp(-((y+1.5)/11)**2-(x/26)**4)
            +.9*math.cos(math.pi*x/62)+.23*x/30
            -3.75*wells*(.70+.30*math.exp(-(y/13)**2)))


def outline(u,v,a,b):
    # A scalable rounded oblong without pinched meridians or duplicate caps.
    return a*u*math.sqrt(1-.36*v**8), b*v*math.sqrt(1-.36*u**8)


def smoothstep(x):
    s=min(1.,max(0.,x))
    return s*s*(3-2*s)


def underside(u,v):
    w=max(abs(u),abs(v))
    return 1.20*(1-smoothstep((w-.62)/.18)) + .32*smoothstep((w-.92)/.08)


def body(mats):
    verts, faces, material_ids = [], [], []
    uv_params = [(2*i/NX-1,2*j/NY-1) for j in range(NY+1) for i in range(NX+1)]
    grid_size=len(uv_params)
    def face(ids,m):
        faces.append(tuple(ids))
        material_ids.append(m)
    def node(i,j):
        return j*(NX+1)+i
    for upper in (True,False):
        for u,v in uv_params:
            x,y=outline(u,v,29.25,15.05) if upper else outline(u,v,24.35,11.85)
            z=crown(x,y) if upper else underside(u,v)
            verts.append((x,y,z))
        off=0 if upper else grid_size
        for j in range(NY):
            for i in range(NX):
                ids=[off+node(i,j),off+node(i+1,j),off+node(i+1,j+1),off+node(i,j+1)]
                face(ids if upper else ids[::-1],0 if upper else 1)
    perimeter=([node(i,0) for i in range(NX)]+[node(NX,j) for j in range(NY)]
               +[node(i,NY) for i in range(NX,0,-1)]+[node(0,j) for j in range(NY,0,-1)])
    def seam(old,new,mat):
        for i in range(len(old)):
            k=(i+1)%len(old)
            face((old[k],old[i],new[i],new[k]),mat)
    prev=perimeter
    side=((29.85,15.63,.035,2.5),(30.25,16.02,.103,2.5),
          (30.32,16.09,.194,2.5),(30.10,15.96,.326,2.4),
          (29.64,15.60,.451,2.4),(28.86,15.02,.587,2.4),
          (27.76,14.32,.720,2.3),(26.52,13.55,.827,2.3),
          (25.61,12.89,.919,2.2),(25.09,12.42,1.,2.02),
          (24.63,12.10,1.,1.34),(24.38,11.89,1.,.69))
    for k,(a,b,f,base) in enumerate(side):
        start=len(verts)
        new=[]
        for i,j in enumerate(perimeter):
            u,v=uv_params[j]
            x,y=outline(u,v,a,b)
            z=(1-f)*verts[j][2]+f*base
            verts.append((x,y,z))
            new.append(start+i)
        seam(prev,new,int(k>=10))
        prev=new
    seam(prev,[grid_size+j for j in perimeter],1)
    mesh=bpy.data.meshes.new("Two Banks continuous saddle and relieved sole")
    mesh.from_pydata([tuple(c*.001 for c in p) for p in verts],[],faces)
    check(not mesh.validate(),"Form validation from edge loop")
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    uv=mesh.uv_layers.new(name="Ceramic face and perimeter millimetre atlas")
    bottom_start=NX*NY
    side_start=bottom_start*2
    for i,f in enumerate(mesh.polygons):
        f.material_index=material_ids[i]
        f.use_smooth=True
        for l in f.loop_indices:
            xyz=verts[mesh.loops[l].vertex_index]
            if i<side_start:
                u,v=(.5+xyz[0]/80,.5+xyz[1]/80)
            else:
                angle=math.atan2(xyz[1]/16.,xyz[0]/30.)/math.tau+.5
                u,v=(angle,.6+.04*xyz[2])
            uv.data[l].uv=(u,v)
        if i>=side_start:
            uvals=[uv.data[l].uv.x for l in f.loop_indices]
            if max(uvals)-min(uvals)>.5:
                for l in f.loop_indices:
                    if uv.data[l].uv.x<.5:
                        uv.data[l].uv.x+=1
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    ob=bpy.data.objects.new("H103 - Two Banks stoneware",mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def finishes(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=q[None,:],q[:,None]
    t=math.tau
    blend=.44*np.cos(t*(2*x+5*y))+.37*np.sin(t*(6*x-4*y))
    hand=.53*np.cos(t*(11*x+19*y)+blend)+.31*np.sin(t*(53*x+11*y)-.5*blend)
    tooth=.39*np.cos(t*(292*x+191*y))+.32*np.sin(t*(161*x-247*y))
    sand=np.maximum(np.random.default_rng(103271).random((RESOLUTION,RESOLUTION),dtype=np.float32)-.9969,0.)
    sand=(sand*275)**1.5
    mats=[]
    for name,col,r,depth,coat in (
        ("H103 fog-sage satin glaze",(.636,.696,.564),.355,.0084,.13),
        ("H103 unglazed almond clay",(.704,.557,.413),.68,.023,.022)):
        pigment=.038*blend+.02*hand+.010*tooth-.119*sand
        rgb=(1+pigment[...,None])*np.array(col,dtype=np.float32)
        rough=r+.024*hand+.024*tooth+.13*sand
        h=depth*(.24*blend+.24*hand+.19*tooth-.14*sand)
        m=material(out,name,rgb,rough,h,80.)
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=coat
        sh.inputs["Coat Roughness"].default_value=.32 if r<.5 else .56
        mats.append(m)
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
    obj["Use"]="Holds one pair of chopsticks in separate transverse saddles"
    obj["Units"]="m; +Z up; ground centre origin"
    obj["Material"]="Original warm fog-sage glazed stoneware; unglazed clay foot"
    obj["References"]="KINTO HIBI; Astier de Villatte Setsuko"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H103 build saved; verified reopen/import and visuals still required",flush=True)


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
          "Only the holder belongs in the asset; no utensils or photo studio")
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


def rad(y):
    return 1.45+1.85*max(0.,(y+55.)/230.)**.84


def placed(tree,x):
    # Centreline pitch is solved around a fixed table-bearing rear.
    # Scan below the actual section envelope, not just its bottom centre.
    base=rad(BEARING_Y)
    poss=[]
    for i in range(117):
        y=-14.5+i*.25
        r=rad(y)
        for k in range(49):
            a=math.pi*k/48
            u=x+r*math.cos(a)
            surf=45-shot(tree,u,y,45,(0,0,-1))
            candidate=(surf+r*math.sin(a)-base)/(BEARING_Y-y)
            poss.append((candidate,y,u,surf))
    result=max(poss)
    return result


def fit(tree,geom):
    check(60.<geom["hi_mm"][0]-geom["lo_mm"][0]<61.,"Holder X size")
    check(31.8<geom["hi_mm"][1]-geom["lo_mm"][1]<32.4,"Holder Y size")
    check(abs(geom["lo_mm"][2])<.001,"Holder not based at table plane")
    foot_xy=[(-21,0),(21,0),(0,-10),(0,10),(-21,-8),(-21,8),(21,-8),(21,8),
             (-12,-10),(-12,10),(12,-10),(12,10)]
    feet=[-5+shot(tree,x,y,-5,(0,0,1)) for x,y in foot_xy]
    recess=-5+shot(tree,0,0,-5,(0,0,1))
    check(max(map(abs,feet))<.032 and recess>1.1,"Relieved foot not planar")
    evidence=[]
    for x in SADDLES:
        rim_heights=[45-shot(tree,x+dx,0,45,(0,0,-1)) for dx in (-4,0,4)]
        dlow=min(rim_heights[0],rim_heights[2])-rim_heights[1]
        check(dlow>2.4,"The saddle must have both shoulders, not just decorative lines")
        slope,y,u,h=placed(tree,x)
        # Check lateral retention with the exact same rear contact. In the
        # named ±2.6 mm poses the stick has to rise, or it penetrates ceramic.
        side_slope=[placed(tree,x+d)[0] for d in (-2.6,2.6)]
        side_lift=[(s-slope)*(BEARING_Y-y) for s in side_slope]
        check(.043<slope<.061 and abs(y)<5.5 and min(side_lift)>1.6,"Unstable reference chopstick seat")
        tip=rad(BEARING_Y)+slope*(BEARING_Y-TIP_Y)-rad(TIP_Y)
        min_food=min(rad(BEARING_Y)+slope*(BEARING_Y-v)-rad(v) for v in range(-55,-34))
        check(min_food>11.7,"Actual geometry-derived tips insufficiently clear of table")
        # A uniform-density tapered reference has its centre of mass
        # between ceramic and rear bearing. This does not model friction.
        mass_cm=(sum(v*rad(v)**2 for v in range(-55,176))/sum(rad(v)**2 for v in range(-55,176)))
        check(y<mass_cm<BEARING_Y,"Reference mass not between bearing positions")
        evidence.append(dict(saddle_x_mm=x,saddle_min_shoulder_mm=round(dlow,3),
                             tangency_approx_xy_mm=[round(u,3),round(y,3)],
                             ceramic_contact_z_mm=round(h,3), slope=slope,
                             lateral_lift_at_plus_minus_2p6_mm=[round(v,3) for v in side_lift],
                             tip_floor_clearance_mm=round(tip,3),
                             least_clearance_in_first_20mm_mm=round(min_food,3),
                             tapered_reference_balance_y_mm=round(mass_cm,3)))
    return dict(saddles=evidence,tip_end_chopstick_length_mm=230,
                minimum_reference_pair_surface_gap_mm=round(SADDLES[1]-SADDLES[0]-2*rad(175),3),
                foot_probe_count=len(feet),foot_max_gap_mm=round(max(map(abs,feet)),5),
                centre_recess_mm=round(recess,3),
                support_surface_rays_each_pose=117*49,
                limitations="Geometric reference (fixed tapered sticks, datum and sampled rays); not friction, strength, finish safety, or manufacture.")


def audit(out,mode,record=True):
    scene,ob=load(out,mode)
    tree,geom=surface(ob)
    data={"asset":ASSET,"format":mode,"mesh":geom,"actual_fit":fit(tree,geom)}
    if record:
        write_new(out/f"h103-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H103 QA",json.dumps(data),flush=True)
    return scene,data


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m



def temp_sticks(data):
    m=plain("Temporary clean maple chopsticks",(.458,.260,.117),.44)
    nt=m.node_tree
    sh=nt.nodes["Principled BSDF"]
    uv=nt.nodes.new("ShaderNodeTexCoord")
    mapped=nt.nodes.new("ShaderNodeVectorMath")
    mapped.operation="MULTIPLY"
    mapped.inputs[1].default_value=(6.,.45,6.)
    nt.links.new(uv.outputs["Generated"],mapped.inputs[0])
    n=nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value=8
    n.inputs["Detail"].default_value=2.4
    nt.links.new(mapped.outputs[0],n.inputs["Vector"])
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color=(.317,.171,.074,1)
    ramp.color_ramp.elements[1].color=(.638,.390,.172,1)
    nt.links.new(n.outputs["Fac"],ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"],sh.inputs["Base Color"])
    for side in data["actual_fit"]["saddles"]:
        x=side["saddle_x_mm"]
        sl=side["slope"]
        q=52
        steps=[(-55,.72),(-54.65,.90),(-54.1,.99)]+[(i,1.) for i in range(-54,175,2)]+[(174,1.),(174.57,.97),(175,.87)]
        steps=sorted(set(steps))
        verts=[]
        for y,s in steps:
            cy=rad(BEARING_Y)+sl*(BEARING_Y-y)+.019
            for i in range(q):
                a=math.tau*i/q
                r=s*rad(y)
                verts.append((.001*(x+r*math.cos(a)),.001*y,.001*(cy+r*math.sin(a))))
        faces=[(j*q+i,j*q+(i+1)%q,(j+1)*q+(i+1)%q,(j+1)*q+i)
               for j in range(len(steps)-1) for i in range(q)]
        faces.extend([list(reversed(range(q))), list(range(len(verts)-q,len(verts)))])
        name="Temporary maple reference 230 mm"
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        ob=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(ob)
        mesh.materials.append(m)
        for f in mesh.polygons:
            f.use_smooth=f.index<len(faces)-2


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    if view=="detail":
        temp_sticks(result)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.36,.299,.229),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.14,-.15,.20),6.6,.18,.092,(1,.94,.84)),
        ((.08,.09,.15),3.4,.13,.12,(.88,.937,1)),
        ((.12,-.042,.082),.36,.076,.066,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.008))-ob.location).to_track_quat("-Z","Y").to_euler()
    aim=Vector((0,0,.006) if view=="hero" else (0,-.021,.013))
    pos=Vector((.11,-.17,.135) if view=="hero" else (.105,-.14,.127))
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.084 if view=="hero" else .115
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
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h103-render-",dir=out) as tmpdir:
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
    print("H103 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=68)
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
