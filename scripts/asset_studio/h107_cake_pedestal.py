"""H107 - "Oat Bell" raised cake serving pedestal, independent new category.

Sources for proportion/material, product imagery viewed:
https://www.crateandbarrel.com/dover-white-cake-stand/s405170
https://www.ikea.com.hk/en/products/dining-and-serving/serving/arv-brollop-art-70192661
Dover: stoneware raised serving stand for 9–11 inch cakes; look at its
body-to-top proportions only. ARV BRÖLLOP: 290 mm plate and clear table
presentation; no lid, glass motifs, scalloped edges or copied branding.
The single continuous hollow bell, foot flare and two-tone finish are original.

Blender -- build r01; -- audit r01 blend|glb;
-- render r01 blend|glb hero|detail|use [--size 1600] [--samples 68].
The use-view's orange sponge cake is a temporary reference only.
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

ASSET="H107"
N=288
P=[
    (2,82.1), (15,82.02), (24,81.55), (30.4,80.55),
    (34,77.25), (35.7,72), (35.6,64), (35.1,55),
    (35.2,48), (38,39), (43,30), (48,22),
    (54,14), (59,8), (62.1,3.5), (62.6,1.15),
    (63.2,0.18), (64.1,0), (66,0), (66.8,0.2),
    (67.6,0.85), (68.1,2.3), (68.3,4.8), (67.8,7.4),
    (65,12), (61.6,17.5), (56.3,24), (51.3,31),
    (46.1,38), (42.3,46), (40.4,55), (40.1,65),
    (41.2,72), (43.7,77), (48,81), (52,83.2),
    (61,84.2), (74,85), (90,86), (106,87.3),
    (119,89.2), (130,91), (134,92.6), (136.7,94.2),
    (137.6,96), (137.38,97.7), (136.7,99.4), (135.1,100.6),
    (133.3,101), (130.9,100.68), (128.9,99.7), (126,98.46),
    (123,97.3), (120.2,96.45), (117,95.93), (113.5,95.7),
    (106,95.55), (90,95.52), (70,95.51), (40,95.52),
    (18,95.49), (2,95.48),
]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)







def ease(v):
    q=max(0.,min(1.,v))
    return q*q*(3.-2.*q)


def form(row,t,j):
    r,z=row
    # Broad restrained ribbing fades exactly into foot and supporting web.
    # Edges remain round with small thrown variation; flat platter area
    # and the physical ground ring are not warped.
    grip=ease((z-7)/9.)*ease((86.-z)/13.)
    phase=18*t+.15*math.sin(t+.024*z)
    turn=grip*(.90*math.cos(phase)+.26*math.cos(2*phase+.310))
    ox=.22*math.cos(3*t+.83)+.29*math.sin(2*t-.5)
    cove=ease((r-87.)/40)*ease((104-z)/14.)
    r+=turn*(1. if 22<=j<=38 else .28 if 4<=j<=15 else 0.) + cove*ox
    lip=(.22*math.sin(3*t+.71)+.10*math.sin(7*t+1.13))*ease((r-117.)/16.)
    return r*math.cos(t),r*math.sin(t),z+lip


def lathe(name,rings,mats,zones=None):
    n=len(rings[0])
    V=[tuple(i*.001 for i in p) for r in rings for p in r]
    faces=[]
    charts=[]
    mat=[]
    dist=[0.]
    circum=[]
    for j,r in enumerate(rings):
        if j:
            dist.append(dist[-1]+math.dist(r[0],rings[j-1][0]))
        s=[0.]
        for i in range(n):
            s.append(s[-1]+math.dist(r[i],r[(i+1)%n]))
        circum.append(s)
    for j in range(len(rings)-1):
        lo=j*n
        hi=lo+n
        for i in range(n):
            k=(i+1)%n
            faces.append((lo+i,lo+k,hi+k,hi+i))
            charts.append(((circum[j][i]/341,dist[j]/341),(circum[j][i+1]/341,dist[j]/341),
                       (circum[j+1][i+1]/341,dist[j+1]/341),(circum[j+1][i]/341,dist[j+1]/341)))
            mat.append(zones(j) if zones else 0)
    for j in (0,len(rings)-1):
        order=list(range(n))
        if j==0:
            order.reverse()
        faces.append(tuple(j*n+i for i in order))
        charts.append(tuple((.5+rings[j][i][0]/341,.5+rings[j][i][1]/341) for i in order))
        mat.append(zones(j) if zones else 0)
    me=bpy.data.meshes.new(name)
    me.from_pydata(V,[],faces)
    check(not me.validate(),"Invalid rotational surface")
    me.update()
    for m in mats:
        me.materials.append(m)
    uv=me.uv_layers.new(name="Turned pottery mm")
    for i,(f,q) in enumerate(zip(me.polygons,charts)):
        f.use_smooth=i<len(faces)-2
        f.material_index=mat[i]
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


def body(mats):
    rings=[[form(row,math.tau*i/N,j) for i in range(N)] for j,row in enumerate(P)]
    return lathe("H107 - Oat Bell pedestal",rings,mats,lambda j:int(j>=47))


def finishes(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    blooms=.51*np.cos(t*(4*x+11*y))+.31*np.sin(t*(8*x-13*y))
    streak=.38*np.cos(t*(24*x+67*y)+blooms)+.30*np.sin(t*(6*x-41*y)-.7*blooms)
    tooth=.42*np.cos(t*(211*x+229*y))+.28*np.sin(t*(143*x-253*y))
    fleck=(np.maximum(np.random.default_rng(87107).random((RESOLUTION,RESOLUTION),dtype=np.float32)-.9958,0.)*193.)**1.5
    mats=[]
    for name,rgb,r,d in (
        ("H107 toasted oat satin",(.769,.615,.428),.432,.021),
        ("H107 soft olive-sage serving glaze",(.520,.582,.424),.332,.012)):
        base=(1.+(.043*blooms+.023*streak+.012*tooth-.12*fleck)[...,None])*np.array(rgb,dtype=np.float32)
        rough=r+.021*streak+.023*tooth+.137*fleck
        relief=d*(.21*blooms+.29*streak+.11*tooth-.17*fleck)
        m=material(out,name,base,rough,relief,342.)
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=.155 if r<.4 else .105
        sh.inputs["Coat Roughness"].default_value=.32 if r<.4 else .40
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
    obj["Use"]="Raised serving platform for a 224 mm cake or tart"
    obj["Units"]="m; +Z up; ground centre origin"
    obj["Material"]="Warm oatmeal exterior, muted sage serving glaze, coherent fluted pedestal"
    obj["References"]="Crate and Barrel Dover Cake Stand and IKEA ARV BROELLOP"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H107 build saved; verified reopen/import and visuals still required",flush=True)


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
          "Only the pedestal belongs in the asset; no food or photo studio")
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





def params(x):
    for a,b in zip(W,W[1:]):
        if x<=b[0]:
            f=(x-a[0])/(b[0]-a[0])
            return tuple((1-f)*u+f*v for u,v in zip(a[1:],b[1:]))
    return W[-1][1:]



def fit(tree,geom):
    dims=[round(b-a,3) for a,b in zip(geom["lo_mm"],geom["hi_mm"])]
    check(274<dims[0]<277 and 274<dims[1]<277 and 100.7<dims[2]<102.,"Cake stand size")
    angles=[(math.cos(i*math.tau/48),math.sin(i*math.tau/48)) for i in range(48)]
    feet=[-5+shot(tree,r*x,r*y,-5,(0,0,1)) for r in (64.6,65.3) for x,y in angles]
    roof_heights=[-5+shot(tree,r*x,r*y,-5,(0,0,1)) for r in (0,14,24) for x,y in angles[::4]]
    check(max(map(abs,feet))<.02,"Ground ring not planar")
    check(80.3<min(roof_heights)<max(roof_heights)<82.4,"Hollow bell underside not continuous")
    platform=[]
    thickness=[]
    for r in (16,32,59,75,89,102,112):
        for x,y in angles:
            z=142-shot(tree,r*x,r*y,142,(0,0,-1))
            platform.append(z)
            if r>=75:
                bottom=72+shot(tree,r*x,r*y,72,(0,0,1))
                thickness.append(z-bottom)
    check(max(platform)-min(platform)<.24,"Nominal 224-mm cake support bows or tilts")
    check(min(thickness)>5.8,"Plate wall below minimum sampled thickness")
    rim=[]
    for x,y in angles:
        rim.append(max(142-shot(tree,r*x,r*y,142,(0,0,-1)) for r in (131.5,132.5,133.4,134.4,135.2)))
    check(min(rim)-max(platform)>4.9,"Raised outer lip not continuously above cake support")
    # The design datum is projected at the centre. Report the inner flat
    # foot polygon clearance to a 40-mm offset placement; no load rating.
    edge=64.6*math.cos(math.pi/48)-40
    check(edge>24.0,"Nominal offset centre projection not inside support ring")
    return dict(dimensions_mm=dims,foot_support_pts=len(feet),max_abs_ground_gap_mm=round(max(map(abs,feet)),6),
                hollow_pedestal_rays=len(roof_heights),inside_roof_mm=[round(min(roof_heights),3),round(max(roof_heights),3)],
                nominal_cake_diameter_mm=224,platform_rays=len(platform),cake_plane_max_mm=round(max(platform),4),
                flatness_range_mm=round(max(platform)-min(platform),4),
                plate_two_side_rays=len(thickness),minimum_sampled_plate_mm=round(min(thickness),4),
                free_edge_lip_rays=len(rim)*5,min_lip_above_platform_mm=round(min(rim)-max(platform),4),
                offset_40_mm_ground_polygon_margin_mm=round(edge,3),
                limitations="Geometry and projected bearing only; no strength, impact, food qualification or material safety inferred.")


def audit(out,mode,record=True):
    scene,ob=load(out,mode)
    tree,geom=surface(ob)
    data={"asset":ASSET,"format":mode,"mesh":geom,"actual_fit":fit(tree,geom)}
    if record:
        write_new(out/f"h107-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H107 QA",json.dumps(data),flush=True)
    return scene,data


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m







def cake(z):
    # Procedural food prop only: brown sponge, thin fruit preserve and
    # swirled vanilla icing, topped with blueberries. Entitled as a scale
    # witness, never saved/exported with the pedestal.
    matlist=[]
    for name,rgb,rough,stop,rgb2,dist in (
        ("Temporary orange sponge",(.302,.145,.047),.63,.37,(.723,.396,.129),.0010),
        ("Temporary thin fruit preserve",(.148,.046,.021),.47,.41,(.393,.112,.048),.00052),
        ("Temporary vanilla frosting",(.766,.644,.438),.49,.29,(.917,.817,.634),.00067),
        ("Temporary berries with bloom",(.029,.035,.049),.56,.32,(.14,.18,.25),.00022)):
        m=plain(name,rgb,rough)
        nt=m.node_tree
        tex=nt.nodes.new("ShaderNodeTexCoord")
        noise=nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=108
        noise.inputs["Detail"].default_value=3.3
        noise.inputs["Roughness"].default_value=.76
        nt.links.new(tex.outputs["Generated"],noise.inputs["Vector"])
        ramp=nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=stop
        ramp.color_ramp.elements[1].position=.73
        ramp.color_ramp.elements[0].color=(*rgb,1)
        ramp.color_ramp.elements[1].color=(*rgb2,1)
        bs=nt.nodes["Principled BSDF"]
        bs.inputs["Subsurface Weight"].default_value=.055
        nt.links.new(noise.outputs["Fac"],ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"],bs.inputs["Base Color"])
        bump=nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value=.38
        bump.inputs["Distance"].default_value=dist
        nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
        matlist.append(m)
    baked=[(2,.04),(42,.05),(98,.05),(107,1),(109,3.8),(109.5,8),(109.6,16),(109,23),
          (108,27.5),(107,29.1),(106.5,30.42),(108.0,31.7),(108.55,34.2),(107.9,35.45),
          (106.7,36.6),(108.1,40),(109.0,45),(109.2,52.8),(109.0,57.3),(108.1,59.3),
          (107.4,61.9),(108.1,64.5),(107.7,67.0),(106.1,69.3),(103.2,70.6),
          (99.0,71.2),(94,71.8),(85,71.12),(78.0,71.4),(71.8,70.83),(65,71.0),(54,71.87),
          (49,72.18),(39,71.8),(27,71.23),(19,71.38),(8,71.5),(2,71.4)]
    rings=[]
    n=160
    for j,(r,h) in enumerate(baked):
        row=[]
        for i in range(n):
            t=i*math.tau/n
            w=ease(h/8.)*(.69*math.sin(7*t+.04*h)+.52*math.sin(12*t-.034*h)+.30*math.cos(24*t+.057*h))
            d=ease((r-94.)/10)*ease((h-45.)/15)*ease((74.-h)/7.)
            drip=d*(.43*math.sin(6*t)+1.05*math.cos(11*t-.3)+1.12*math.cos(17*t+.83))
            rr=r+w*ease(r/18)
            row.append((rr*math.cos(t),rr*math.sin(t),z+h+drip))
        rings.append(row)
    lathe("Temporary citrus sponge and vanilla icing",rings,matlist[:3],lambda j:2 if j>=20 else 1 if 10<=j<=13 else 0)
    berry_mat=matlist[-1]
    for i,(x,y,r) in enumerate(((-33,-17,4.5),(-27,-28,5.2),(-17,-16,4.0),
                                 (-24,-6,4.8),(-13,-26,4.6),(-36,-7,4.1),(-19,-38,4.6))):
        baseZ=z+71.4
        B=[]
        for j in range(1,29):
            a=math.pi*j/29
            co,si=math.cos(a),math.sin(a)
            radial=r*si*(1.02-.08*co)
            heights=baseZ+r*(.84+.89*co)-.75*math.exp(-((a/.24)**2))
            B.append([(x+(radial+.18*si*math.sin(7*t+i))*math.cos(t),
                       y+(radial+.18*si*math.sin(7*t+i))*math.sin(t),heights+.14*si*math.cos(5*t))
                      for t in (k*math.tau/74 for k in range(74))])
        lathe("Temporary garden blueberry",B,[berry_mat])


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    if view=="use":
        cake(result["actual_fit"]["cake_plane_max_mm"])
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.093,.139,.150),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.41,-.27,.43),30.5,.51,.27,(1,.94,.84)),
        ((.19,.29,.30),21.5,.38,.18,(.88,.937,1)),
        ((.25,-.19,.135),3.2,.25,.16,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.066))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.052),(.235,-.41,.253),.339),
        "detail": ((.032,-.036,.041),(.22,-.34,.109),.218),
        "use": ((0,0,.082),(.205,-.419,.272),.367),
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
    with tempfile.TemporaryDirectory(prefix=".h107-render-",dir=out) as tmpdir:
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
    print("H107 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?",default="hero")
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
