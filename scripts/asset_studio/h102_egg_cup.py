"""H102 - original soft-boiled egg cup, not a general serving bowl.

Manufacturer scale and construction references (photos viewed):
https://www.lecreuset.co.uk/en_GB/p/stoneware-egg-cup/71702004080099.html
https://www.rosendahl.com/en/intl/products/table-settings/dining-table-accesories/egg-cups
Le Creuset: 53 mm width, 58.6 mm height, 50.5 mm base diameter.
Lyngby and Rosendahl: 50 and 55 mm product diameters. Original design
uses a lower flared foot, integral finger waist and quiet oat/iron slip
finish rather than existing trade dress. No borrowed imagery or meshes.
Blender CLI: -- build r01; -- audit r01 blend|glb;
-- render r01 blend|glb hero|detail [--device OPTIX|CPU] [--size 1600].
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET = "H102"
PART = "H102 - Fired continuous ceramic cup"
N = 240
PROFILE = [
    (0.50,1.25), (14.00,1.25), (21.80,1.25), (22.70,1.16),
    (23.18,0.79), (23.57,0.25), (23.99,0.06), (24.34,0.00),
    (26.02,0.00), (26.53,0.09), (27.04,0.36), (27.58,0.91),
    (27.87,1.65), (28.15,2.67), (28.25,3.67), (28.22,4.65),
    (27.99,5.63), (27.54,6.55), (26.84,7.35), (25.96,8.09),
    (24.78,8.75), (23.01,9.53), (21.23,10.28), (19.75,11.06),
    (18.62,11.92), (17.82,13.01), (17.45,14.25), (17.36,15.54),
    (17.45,16.88), (17.74,18.29), (18.19,19.58), (18.75,20.84),
    (19.43,22.12), (20.51,24.28), (21.51,26.48), (22.47,28.81),
    (23.32,31.13), (24.05,33.49), (24.68,35.83), (25.17,38.13),
    (25.56,40.42), (25.78,42.34), (25.75,43.69), (25.55,44.69),
    (25.16,45.41), (24.60,45.89), (23.89,46.15), (23.07,46.27),
    (22.32,46.23), (21.52,46.05), (20.81,45.68), (20.21,45.12),
    (19.78,44.39), (19.40,43.20), (18.99,41.69), (18.44,39.82),
    (17.25,38.11), (15.83,36.41), (14.00,34.62), (12.30,32.95),
    (10.12,31.31), (8.23,29.79), (6.55,28.40), (4.97,27.06),
    (3.62,25.95), (2.56,25.13), (1.80,24.58), (1.15,24.27),
    (0.50,24.17),
]
# mm cross-sections start below the turned bearing foot, then climb the
# exterior and wrap down into the actual supporting seat.
EGGS = ((40,53),(43,58),(47,64))    # analytical dimensions, never exported
AZIMUTHS = tuple((math.cos(i*math.tau/24+.004),math.sin(i*math.tau/24+.004)) for i in range(24))


def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)


def radial(name, profile, mats, part=True):
    vertices, faces, charts, path_v = [], [], [], [0.0]
    arc_u = []
    for j,(rad,z) in enumerate(profile):
        if j:
            path_v.append(path_v[-1]+math.dist(profile[j-1],profile[j]))
        flare = (.24*math.sin(math.pi*(z-4.75)/12.95)**2
                 if part and j<35 and 4.75<z<17.7 else 0.)
        for i in range(N):
            a=math.tau*i/N
            r=rad + flare*(.72*math.cos(20*a)+.28*math.cos(40*a))
            vertices.append((.001*r*math.cos(a),.001*r*math.sin(a),.001*z))
        arc_u.append(tuple((rad*math.tau*i/N)/145 for i in range(N+1)))
    for j in range(len(profile)-1):
        low=j*N
        high=low+N
        v0=path_v[j]/145
        v1=path_v[j+1]/145
        for i in range(N):
            k=(i+1)%N
            faces.append((low+i,low+k,high+k,high+i))
            charts.append(((arc_u[j][i],v0),(arc_u[j][i+1],v0),
                           (arc_u[j+1][i+1],v1),(arc_u[j+1][i],v1)))
    for j in (0,len(profile)-1):
        order=list(range(N)) if j else list(reversed(range(N)))
        faces.append(tuple(j*N+i for i in order))
        charts.append(tuple((.5+vertices[j*N+i][0]*1000/145,
                             .5+vertices[j*N+i][1]*1000/145) for i in order))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    check(not mesh.validate(),f"Invalid surface {name}")
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    uv=mesh.uv_layers.new(name="Millimetre slip bands")
    total=(len(profile)-1)*N
    for idx,(face,chart) in enumerate(zip(mesh.polygons,charts)):
        j=idx//N
        face.use_smooth=idx<total
        if part:
            # Below the wheel-trim break, oxide slip; all mouth/inside the
            # same oat glaze, even at the actual contact zone.
            face.material_index=1 if idx==total or j<30 else 0
        for li,xy in zip(face.loop_indices,chart):
            uv.data[li].uv=xy
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def finish(root, out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION as S
    axis=(np.arange(S,dtype=np.float32)+.5)/S
    x,y=axis[None,:],axis[:,None]
    T=math.tau
    broad=.44*np.sin(T*(4*x+3*y))+.38*np.cos(T*(2*x-11*y))
    grain=.38*np.sin(T*(187*x+135*y)+broad)+.49*np.cos(T*(211*x-148*y)-broad)
    flow=.6*np.sin(T*(x+43*y)+.7*np.sin(T*4*x))+.31*np.cos(T*(11*x+63*y))
    rng=np.random.default_rng(10241)
    grain_field=rng.random((S,S),dtype=np.float32)
    oxide=np.square(np.maximum(grain_field-.9968,0)*280)
    mats=[]
    for name,col,r,a,disp in (
        ("H102 oatmeal glaze",(.842,.722,.558),.365,.075,.0058),
        ("H102 toasted iron slip",(.353,.255,.181),.56,.20,.014)):
        variation=.021*broad+.011*flow+.012*grain-a*oxide
        base=(1.+variation[...,None])*np.array(col,dtype=np.float32)
        rough=r+.04*flow+.017*grain+.11*oxide
        height=disp*(.19*broad+.25*flow+.16*grain-.15*oxide)
        mat=material(out,name,base,rough,height,145.)
        sh=mat.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=.115 if r<.4 else .035
        sh.inputs["Coat Roughness"].default_value=.33 if r<.4 else .5
        mats.append(mat)
    return mats


def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Project root must be the original local checkout, not the text clone")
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
    model=radial(PART,PROFILE,finish(root,out))
    model["Use"]="Soft-boiled egg support, tip down"
    model["Units"]="metres; +Z up; centre of ground plane"
    model["Material"]="Single ceramic casting with satin oat glaze and brushed toasted iron slip"
    model["References"]="Le Creuset Stoneware Egg Cup; Rosendahl/Lyngby Eggcups"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),
                                     compress=True,relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
                                    export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H102 build saved; audited reopen/import and images still required",flush=True)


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
          "Only the cup belongs in the asset; no egg or photo studio")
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


def egg_r(w,u):
    # Calibrated width: maximum sqrt(1-u²)×(1+.145u) is 1.01025.
    return w*.5*math.sqrt(max(0,1-u*u))*(1+.145*u)/1.01025


def fit(tree,geom):
    top=geom["hi_mm"][2]
    floor=64-shot(tree,0,0,64,(0,0,-1))
    feet=[-3+shot(tree,25*x,25*y,-3,(0,0,1)) for x,y in AZIMUTHS]
    check(max(abs(z) for z in feet)<.035,"Bearing foot must stand on its ring")
    check(45.9 < top < 46.45 and 23.9 < floor < 24.4,"Real lip and cavity bottom")
    count=440
    heights=[floor+.05+(top-floor-.1)*i/(count-1) for i in range(count)]
    sampled=[(z,min(shot(tree,0,0,z,(x,y,0)) for x,y in AZIMUTHS)) for z in heights]
    check(all(q[1]>=p[1]-.005 for p,q in zip(sampled,sampled[1:])),"Insertion path must continuously open upward")
    wall=[]
    for z in (28,32,36,40,43):
        for x,y in AZIMUTHS[::3]:
            bore=shot(tree,0,0,z,(x,y,0))
            ext=45-shot(tree,45*x,45*y,z,(-x,-y,0))
            wall.append(ext-bore)
    check(3.9<min(wall)<13.,"Unreal ceramic wall thickness")
    rows=[]
    for width,height in EGGS:
        def at(h):
            if h<floor:
                return -200.,floor
            return min((r-egg_r(width,2*(z-h)/height-1),z)
                        for z,r in sampled if h<=z<=h+height) if h < top-.05 else (200.,top)
        lo,hi=floor-.1,top
        for _ in range(36):
            h=(lo+hi)*.5
            if at(h)[0]<0:
                lo=h
            else:
                hi=h
        g,z=at(hi)
        h2=at(hi-.22)[0]
        # Around the limiting throat, all azimuths should furnish almost
        # one ring of support. Probe a radial translation at the actual lip.
        polar=[shot(tree,0,0,z,(x,y,0)) for x,y in AZIMUTHS]
        slop=max(polar)-min(polar)
        e=egg_r(width,2*(z-hi)/height-1)
        lateral=min(shot(tree,0,0,z,(x,y,0))-e-.35 for x,y in AZIMUTHS)
        check(25.4<hi<29.8 and 28.6<z<33.8 and -1e-7<=g<.008 and h2<-.058
              and slop<.055 and lateral<-.24, f"Unseated egg witness: {width}: seat {hi} contact {z}")
        rows.append(dict(width_mm=width,height_mm=height,point_height_mm=round(hi,3),
                         ring_height_mm=round(z,3),ring_radius_mm=round(e,3),
                         shell_above_lip_mm=round(hi+height-top,3),support_ring_slop_mm=round(slop,4),
                         signed_radial_gap_if_egg_shifted_0p35_mm=round(lateral,3)))
    # A plan-view teaspoon head (18 x 25 mm) sweeps down centered to z=36
    # in the empty vessel. This measures the opening, not a claim about
    # a specific actual spoon or how the top of a shell is opened.
    spoon=[]
    for z in (36,37.5,39,40.5,42,43.5,45):
        for x,y in AZIMUTHS:
            ellipse=1/math.sqrt((x/9)**2+(y/12.5)**2)
            spoon.append(shot(tree,0,0,z,(x,y,0))-ellipse)
    check(min(spoon)>2.8,"The reference teaspoon head does not clear cavity on a centred entry")
    return dict(foot_support_rays=len(feet),foot_max_gap_mm=round(max(map(abs,feet)),5),
                cavity_depth_mm=round(top-floor,3),wall_min_mm=round(min(wall),3),
                mouth_clear_diameter_at_44mm=round(2*min(shot(tree,0,0,44,(x,y,0)) for x,y in AZIMUTHS),3),
                empty_spoon_access_rays=len(spoon),empty_spoon_min_radial_mm=round(min(spoon),3),
                test_egg_envelopes=rows,rays_per_slice=len(AZIMUTHS),depth_slices=count,
                disclaimer="Test shapes only; no friction, fracture, food-safety or spoon-under-load claim.")


def audit(out,mode,record=True):
    scene,ob=load(out,mode)
    tree,geom=surface(ob)
    data={"asset":ASSET,"format":mode,"mesh":geom,"actual_fit":fit(tree,geom)}
    if record:
        write_new(out/f"h102-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H102 QA",json.dumps(data),flush=True)
    return scene, data


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m


def reference_egg(z0):
    # Simple intact egg for communicating scale/use in the hero only.
    # No prop geometry, lights or materials are saved to the asset.
    z0+=.025
    w,h=EGGS[1]
    pr=[(egg_r(w,-math.cos(i*math.pi/100)),z0+.5*h*(1-math.cos(i*math.pi/100)))
        for i in range(1,100)]
    m=plain("Temporary hens' eggshell",(.69,.478,.328),.48)
    ns=m.node_tree.nodes
    ls=m.node_tree.links
    no=ns.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value=78
    no.inputs["Roughness"].default_value=.76
    no.inputs["Detail"].default_value=2.
    ramp=ns.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.19
    ramp.color_ramp.elements[0].color=(.56,.352,.217,1)
    ramp.color_ramp.elements[1].position=.77
    ramp.color_ramp.elements[1].color=(.77,.558,.394,1)
    bs=ns["Principled BSDF"]
    bs.inputs["Subsurface Weight"].default_value=.03
    ls.new(no.outputs["Fac"],ramp.inputs["Fac"])
    ls.new(ramp.outputs["Color"],bs.inputs["Base Color"])
    bump=ns.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.15
    bump.inputs["Distance"].default_value=.000024
    ls.new(no.outputs["Fac"],bump.inputs["Height"])
    ls.new(bump.outputs["Normal"],bs.inputs["Normal"])
    radial("Temporary reference egg - 43 by 58 mm",pr,[m],part=False)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    if view=="hero":
        reference_egg(result["actual_fit"]["test_egg_envelopes"][1]["point_height_mm"])
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.00006))
    bpy.context.object.data.materials.append(plain("Temporary matte almond photo surface",(.382,.318,.245),.84))
    world=bpy.data.worlds.new("Temporary soft studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.33,.40,.44,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.26
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.19,-.12,.25),9.8,.23,.135,(1,.933,.828)),
        ((.19,.13,.17),6.1,.15,.17,(.866,.924,1)),
        ((.065,-.05,.12),.75,.085,.07,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.036))-ob.location).to_track_quat("-Z","Y").to_euler()
    aim=Vector((0,0,.043 if view=="hero" else .022))
    pos=Vector((.133,-.154,.092) if view=="hero" else (.17,-.195,.26))
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.141 if view=="hero" else .0835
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
    scene.cycles.adaptive_threshold=.012
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h102-render-",dir=out) as tmpdir:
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
    print("H102 PNG SAVED",dest,flush=True)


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
