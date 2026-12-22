"""H104 - "Table Arch", an original textile napkin ring.

Scale and product photography:
https://fermliving.com/products/orrith-napkin-rings-set-of-4-rustic-bronze
  Ceramic, 72 x 21 x 65 mm; reference for a subdued ceramic glaze.
https://www.westelm.com/products/alabaster-napkin-ring-sets-d16895/
  Alabaster, about 51 mm diameter and 25 mm axial depth; photo reference
  for the proportion of ring mouth, sleeve and a rolled cloth at the table.
The broad D-arch, flared bore, rolled lip, continuous detail and slab foot
are original; no jewelry dimensions, copied imagery or branding.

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

ASSET="H104"
# Y, X half-width, Z lower/upper boundaries, radii upper/lower. One
# cyclic sleeve-wall loop, never capped across either end of the bore.
PROFILE=[
    ( 16.28,29.06, 3.65,52.89,21.3,12.15),
    ( 16.14,30.42, 2.37,54.13,22.4,12.65),
    ( 15.71,31.62, 1.44,55.03,23.5,13.10),
    ( 14.90,32.54,  .64,55.81,24.2,13.56),
    ( 13.77,33.02,  .18,56.32,24.5,13.90),
    ( 12.18,33.23, 0.0,56.56,24.8,14.05),
    ( 10.20,33.39, 0.0,56.69,25.1,14.10),
    (  7.02,33.39, 0.0,56.64,25.2,14.2),
    (  2.98,33.23, 0.0,56.47,25.1,14.1),
    ( -1.02,33.13, 0.0,56.33,25.0,14.0),
    ( -4.44,33.25, 0.0,56.47,24.9,13.9),
    ( -6.15,33.34, 0.0,56.60,24.9,13.9),
    ( -6.69,33.22, 0.0,56.46,24.65,13.8),
    ( -7.10,32.98, 0.0,56.18,24.42,13.6),
    ( -7.49,32.93, 0.0,56.11,24.38,13.6),
    ( -7.94,32.99, 0.0,56.18,24.44,13.62),
    ( -8.38,33.23, 0.0,56.46,24.7,13.8),
    ( -8.88,33.34, 0.0,56.59,24.85,13.9),
    (-11.76,33.22, 0.0,56.53,24.7,13.8),
    (-13.48,32.96,  .18,56.25,24.23,13.7),
    (-14.67,32.51,  .60,55.81,23.83,13.44),
    (-15.60,31.64, 1.43,55.01,23.07,13.08),
    (-16.07,30.45, 2.30,54.18,22.1,12.57),
    (-16.29,29.12, 3.53,53.10,20.9,11.96),
    (-16.36,27.66, 4.94,51.79,19.34,11.47),
    (-16.24,26.34, 6.12,50.62,18.24,10.90),
    (-15.91,25.33, 6.98,49.82,17.7,10.55),
    (-15.23,24.50, 7.61,49.17,17.23,10.20),
    (-14.26,24.01, 8.12,48.65,16.91, 9.91),
    (-12.92,23.68, 8.45,48.29,16.75,9.61),
    (-10.76,23.50, 8.66,48.08,16.60,9.50),
    ( -7.68,23.41, 8.77,47.91,16.50,9.44),
    ( -4.04,23.35, 8.87,47.81,16.44,9.40),
    (  0.00,23.33, 8.92,47.76,16.42,9.40),
    (  4.04,23.35, 8.87,47.81,16.44,9.40),
    (  7.68,23.41, 8.77,47.91,16.50,9.44),
    ( 10.76,23.50, 8.66,48.08,16.60,9.50),
    ( 12.92,23.68, 8.45,48.29,16.75,9.61),
    ( 14.29,24.01, 8.14,48.63,16.91,9.91),
    ( 15.27,24.53, 7.62,49.15,17.23,10.2),
    ( 15.93,25.37, 6.98,49.84,17.7,10.55),
    ( 16.22,26.35, 6.10,50.65,18.28,10.9),
    ( 16.36,27.67, 4.91,51.81,19.34,11.44),
]
CENTRE_Z=28.36

def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)




def perimeter(row):
    y,a,z_b,z_t,r_t,r_b=row
    rr=((a-r_t,z_t-r_t,r_t),(-a+r_t,z_t-r_t,r_t),
        (-a+r_b,z_b+r_b,r_b),(a-r_b,z_b+r_b,r_b))
    result=[]
    for k,(x,z,r) in enumerate(rr):
        for i in range(26):
            t=math.pi*.5*(k+i/25)
            result.append((x+r*math.cos(t),y,z+r*math.sin(t)))
        n=rr[(k+1)%4]
        p1=result[-1]
        t=math.pi*.5*((k+1)%4)
        p2=(n[0]+n[2]*math.cos(t),y,n[1]+n[2]*math.sin(t))
        for i in range(1,13):
            u=i/13
            result.append(tuple((1-u)*v+u*w for v,w in zip(p1,p2)))
    return result


def body(mats):
    rings=[perimeter(p) for p in PROFILE]
    n=len(rings[0])
    verts=[tuple(i*.001 for i in p) for r in rings for p in r]
    faces=[]
    tex=[]
    geom_y=[0.]
    arcs=[]
    for j,rs in enumerate(rings):
        mm=[0.]
        for i in range(n):
            mm.append(mm[-1]+math.dist(rs[i],rs[(i+1)%n]))
        arcs.append(mm)
        if j:
            a=PROFILE[j-1]
            b=PROFILE[j]
            geom_y.append(geom_y[-1]+math.dist((a[0],a[1]),(b[0],b[1])))
    total=geom_y[-1]+math.dist(PROFILE[-1][:2],PROFILE[0][:2])
    marks=[]
    for j in range(len(rings)):
        b=(j+1)%len(rings)
        v1=geom_y[j]/213.
        v2=(geom_y[b] if b else total)/213.
        for i in range(n):
            k=(i+1)%n
            faces.append((j*n+i,j*n+k,b*n+k,b*n+i))
            tex.append(((arcs[j][i]/213.,v1),(arcs[j][i+1]/213.,v1),
                        (arcs[b][i+1]/213.,v2),(arcs[b][i]/213.,v2)))
            clayed=(5<=j<=17 and all(rings[q][s][2]<.06 for q,s in ((j,i),(j,k),(b,k),(b,i))))
            detail=(13<=j<=15 and min(rings[j][i][2],rings[j][k][2])>4.)
            marks.append(int(clayed or detail))
    mesh=bpy.data.meshes.new("Table Arch closed sleeve surface")
    mesh.from_pydata(verts,[],faces)
    check(not mesh.validate(),"Invalid sleeve loop")
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    uv=mesh.uv_layers.new(name="Stoneware sleeve mm")
    for i,(p,chart) in enumerate(zip(mesh.polygons,tex)):
        p.use_smooth=True
        p.material_index=marks[i]
        for l,xy in zip(p.loop_indices,chart):
            uv.data[l].uv=xy
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    obj=bpy.data.objects.new("H104 - Table Arch",mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def finishes(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=q[None,:],q[:,None]
    t=math.tau
    alve=.48*np.cos(t*(8*x-5*y))+.36*np.sin(t*(4*x+13*y))
    lean=.44*np.cos(t*(17*x+43*y)+alve)+.32*np.sin(t*(33*x+68*y)-.5*alve)
    silk=.45*np.sin(t*(137*x+212*y))+.32*np.cos(t*(159*x-257*y))
    dots=(np.maximum(np.random.default_rng(1042713).random((RESOLUTION,RESOLUTION),dtype=np.float32)-.996,0.)*210)**1.5
    mats=[]
    for name,col,r,baseamp in (
        ("H104 glazed pale sienna",(.762,.501,.388),.342,.0134),
        ("H104 earthen burnt-sienna accent",(.569,.311,.223),.55,.018)):
        rgb=np.array(col,dtype=np.float32)*(1+(.030*alve+.020*lean+.010*silk-.117*dots)[...,None])
        rough=r+.024*alve+.016*silk+.102*dots
        h=baseamp*(.22*alve+.28*lean+.14*silk-.16*dots)
        m=material(out,name,rgb,rough,h,212.)
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=.14 if r<.4 else .058
        sh.inputs["Coat Roughness"].default_value=.30 if r<.4 else .48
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
    obj["Use"]="Keeps a rolled table napkin bundled; bore runs along Y"
    obj["Units"]="m; +Z up; ground centre origin"
    obj["Material"]="Warm sienna-pink slip-cast stoneware, soft lip and fired base accent"
    obj["References"]="Ferm Living Orrith; West Elm Alabaster"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H104 build saved; verified reopen/import and visuals still required",flush=True)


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
          "Only the ceramic ring belongs in the asset; no textile or photo studio")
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



def cast_maybe(tree, xyz, direction, mm=150.):
    _,_,_,d=tree.ray_cast(Vector(tuple(a*.001 for a in xyz)),Vector(direction),mm*.001)
    return None if d is None else d*1000


def fit(tree,geom):
    dims=[round(b-a,3) for a,b in zip(geom["lo_mm"],geom["hi_mm"])]
    check(66<dims[0]<67.2 and 32<dims[1]<33 and 56<dims[2]<57,"Not napkin-ring dimensions")
    check(abs(geom["lo_mm"][2])<.015,"Ground origin")
    foot=[shot(tree,x,y,-5,(0,0,1))-5 for x in (-17,-8,0,8,17) for y in (-10,-5,0,5,10)]
    check(max(map(abs,foot))<.05,"Foot does not lie flat")
    angles=[(math.cos(t*math.tau/72),math.sin(t*math.tau/72)) for t in range(72)]
    depths=[-15.+i*1.25 for i in range(25)]
    bundle=(20.50,16.20)
    margins=[]
    for y in depths:
        for a,b in angles:
            dist=shot(tree,0,y,CENTRE_Z,(a,0,b))
            envelope=1/math.sqrt((a/bundle[0])**2+(b/bundle[1])**2)
            margins.append(dist-envelope)
    check(min(margins)>2.0,"A 41 x 32.4 mm cloth bundle does not clear all sampled sleeve sections")
    axial=[]
    for scale in (0,.25,.50,.75,.99):
        for a,b in angles[::2]:
            p=(scale*bundle[0]*a,-32.,CENTRE_Z+scale*bundle[1]*b)
            axial.append(cast_maybe(tree,p,(0,1,0),70.))
    check(all(d is None for d in axial),"Obstruction through the nominal bundle envelope")
    # Probe thickness along corresponding side of the inner and outer
    # surface. The outer cast starts well outside and returns first hit.
    thickness=[]
    for y in (-12,-8,-4,0,4,8,12):
        for a,b in angles:
            inner=shot(tree,0,y,CENTRE_Z,(a,0,b))
            outer=92.-shot(tree,92*a,y,CENTRE_Z+92*b,(-a,0,-b))
            thickness.append(outer-inner)
    check(3.6<min(thickness)<13.,"Unphysical sleeve wall")
    # Axially outside of either mouth there is an actual rounded lead-in.
    centre_side=shot(tree,0,0,CENTRE_Z,(1,0,0))
    front=shot(tree,0,-15.8,CENTRE_Z,(1,0,0))
    back=shot(tree,0,15.8,CENTRE_Z,(1,0,0))
    check(min(front,back)-centre_side>1.15,"Missing both rounded bore entrances")
    return dict(dimensions_mm=dims,foot_contacts=len(foot),foot_max_gap_mm=round(max(map(abs,foot)),5),
                witness_bundle_mm=[41.,32.4],axial_clear_rays=len(axial),radial_rays=len(margins),
                bundle_min_radial_clearance_mm=round(min(margins),3),
                narrow_bore_mm=[round(2*centre_side,3),round(shot(tree,0,0,CENTRE_Z,(0,0,1))+shot(tree,0,0,CENTRE_Z,(0,0,-1)),3)],
                sampled_wall_min_mm=round(min(thickness),3),
                front_back_lead_in_increase_mm=[round(front-centre_side,3),round(back-centre_side,3)],
                disclaimer="Dimensioned rigid bundle surrogate and ground plane; no laundering, textile compression, food contact, or manufacture claim.")


def audit(out,mode,record=True):
    scene,ob=load(out,mode)
    tree,geom=surface(ob)
    data={"asset":ASSET,"format":mode,"mesh":geom,"actual_fit":fit(tree,geom)}
    if record:
        write_new(out/f"h104-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H104 QA",json.dumps(data),flush=True)
    return scene,data


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m




def drape():
    # A continuous rolled ribbon for scale only. The outer turn is flared
    # and softly folded where it exits the ceramic sleeve; never exported.
    m=plain("Temporary warm linen napkin",(.64,.55,.397),.69)
    nt=m.node_tree
    bs=nt.nodes["Principled BSDF"]
    bs.inputs["Sheen Weight"].default_value=.23
    tex=nt.nodes.new("ShaderNodeTexCoord")
    weave=nt.nodes.new("ShaderNodeTexNoise")
    weave.inputs["Scale"].default_value=110
    weave.inputs["Detail"].default_value=2.
    nt.links.new(tex.outputs["UV"],weave.inputs["Vector"])
    br=nt.nodes.new("ShaderNodeValToRGB")
    br.color_ramp.elements[0].color=(.39,.321,.218,1)
    br.color_ramp.elements[1].color=(.79,.706,.551,1)
    nt.links.new(weave.outputs["Fac"],br.inputs["Fac"])
    nt.links.new(br.outputs["Color"],bs.inputs["Base Color"])
    bm=nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value=.28
    bm.inputs["Distance"].default_value=.00013
    nt.links.new(weave.outputs["Fac"],bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"],bs.inputs["Normal"])
    verts,points,faces=[],[],[]
    ny,na=105,256
    for j in range(ny+1):
        p=j/ny
        y=-91.+187*p
        over=smooth((abs(y)-18.)/74.)
        for i in range(na+1):
            u=i/na
            t=.51+u*(math.tau*2.64)
            r=.12+.88*u
            wave=math.sin(6*t+.060*y)+.48*math.sin(9*t-.043*y)
            phase=t+.07*over*math.sin(y*.119)
            a=19.+15.*over
            b=14.8+9.6*over
            extra=(.145+1.92*over)*wave*r**2
            x=(a*r+extra)*math.cos(phase)+(3.2*over)*math.sin(.055*y)
            z=CENTRE_Z-8.1*over+(b*r+extra)*math.sin(phase)
            # Rounded emergence and small gather at the hem; never through the table.
            z=.8+(.5*((z-.8)+math.sqrt((z-.8)**2+.27)))
            hem=over*1.5*math.sin(3.5*t+.29*p)*abs(2*p-1)**6
            verts.append((x*.001,(y+hem)*.001,z*.001))
            points.append((u*2.64,p))
    stride=na+1
    for j in range(ny):
        for i in range(na):
            k=j*stride+i
            faces.append((k,k+1,k+1+stride,k+stride))
    me=bpy.data.meshes.new("Temporary spiral roll")
    me.from_pydata(verts,[],faces)
    me.update()
    uv=me.uv_layers.new(name="Flax weave mm")
    for l in me.loops:
        uv.data[l.index].uv=points[l.vertex_index]
    for f in me.polygons:
        f.use_smooth=True
    ob=bpy.data.objects.new("Temporary folded linen witness, not an asset",me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(m)
    mod=ob.modifiers.new("Linen edge thickness","SOLIDIFY")
    mod.thickness=.00038


def smooth(t):
    u=min(1.,max(0.,t))
    return u*u*(3.-2.*u)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    if view=="detail":
        drape()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.375,.344,.292),.84))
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
        ob.rotation_euler=(Vector((0,0,.029))-ob.location).to_track_quat("-Z","Y").to_euler()
    aim=Vector((0,0,.028) if view=="hero" else (0,-.009,.023))
    pos=Vector((.11,-.18,.103) if view=="hero" else (.23,-.19,.171))
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.103 if view=="hero" else .205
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
    with tempfile.TemporaryDirectory(prefix=".h104-render-",dir=out) as tmpdir:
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
    print("H104 PNG SAVED",dest,flush=True)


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
