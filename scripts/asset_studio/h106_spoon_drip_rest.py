"""H106 - "Ladle Cove" independent cooking spoon drip-rest.

Original fired one-piece form: tapered handle seat, asymmetrically flared
liquid-well and turned foot. Not A138 (a ladle), H103 (a dry two-chopstick
bridge) or an ordinary serving bowl. The temporary cooking spoon is NOT
part of the asset or counted. No heat, food safety or real-liquid claim.

Product sources, front/side photos inspected:
https://www.emilehenry.com/en/2110-3173-spoon-rest.html
https://www.lecreuset.com/signature-spoon-rest-sea-salt/71512000717005.html
Emile Henry approximately 230 x 105 x 35 mm with a raised utensil rest;
Le Creuset approximately 160 x 137 x 25 mm with a dedicated handle opening.
This original is smaller across, with low shoulders and a two-glaze pool.

Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend|glb hero|detail.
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

ASSET="H106"
N=216
# A, B, shifted X centre, Z and roll strength, millimetres.
P=[
    (2,1.3,-12.8,2.45,0), (18,10,-12.6,2.46,0), (43,23,-9.2,2.5,0),
    (49.5,27,-8.6,2.46,0), (51.3,28.3,-8.2,2.08,0), (52.25,29.05,-8.05,1.28,0),
    (52.65,29.39,-8,0.52,0), (53.15,29.8,-7.9,0.08,0), (53.8,30.1,-7.8,0,0),
    (55.65,31.42,-7.7,0,0), (56.16,31.82,-7.59,0.08,0), (56.72,32.22,-7.4,0.37,0),
    (57.06,32.55,-7.32,0.87,0), (57.71,32.93,-7.14,1.71,0), (59.88,34.15,-6.53,3.1,0),
    (63.6,36.06,-5.42,4.46,0.04), (67.67,38.53,-3.63,6.21,0.09), (70.37,40.56,-2.21,8.37,0.17),
    (72.6,42.55,-1.27,10.89,0.24), (74.78,44.35,-0.7,13.65,0.41), (76.21,45.72,-0.22,16.26,0.63),
    (77.08,46.23,0,18.43,0.81), (77.27,46.46,0.04,20.14,0.95), (76.96,46.29,0.04,21.24,1),
    (76.27,45.81,0.03,21.89,1), (75.28,45.12,-0.02,22.12,1), (74.16,44.27,-0.07,21.94,1),
    (73.23,43.56,-0.23,21.43,0.99), (72.46,42.92,-0.45,20.65,0.96), (71.54,42.17,-0.77,19.77,0.93),
    (69.84,41.13,-1.16,18.41,0.88), (67.14,39.54,-1.78,16.58,0.81), (63.63,37.11,-2.73,14.58,0.71),
    (59.3,34.91,-3.75,12.51,0.62), (54.89,32.01,-5.1,10.45,0.52), (50.56,29.65,-6.4,9,0.36),
    (45.11,26.08,-8.02,7.65,0.2), (37.85,22.46,-9.23,6.49,0.085), (31.21,18.59,-10.44,5.99,0.021),
    (25.18,14.96,-11.48,5.78,0.009), (18.9,11.5,-12.02,5.73,0.005), (12.42,7.57,-12.44,5.66,0.002),
    (6,3.8,-12.62,5.62,0), (2,1.3,-12.78,5.6,0),
]
# Temporary witness section X, half-width, lowest Z, rounded bowl lift,
# centre thickness. No utensil goes into the exported asset.
W=[
    (-62.5,2.4,10.2,0.2,1.7), (-61,8.6,8.55,2.5,1.8), (-57,15.7,6.27,5,2),
    (-50,22.5,3.4,7.1,2.3), (-42,27.1,1,8,2.6), (-33,28.1,0,8,2.7),
    (-24,26.8,0.64,7,2.6), (-14,22.3,2.2,5.9,2.5), (-4,16,5.11,4.4,2.3),
    (4,9.4,8.55,2.9,2.2), (12,6.3,11,1.7,3.4), (23,5.9,11.26,1.43,4.1),
    (38,6.2,10.95,1.38,4.5), (55,7.15,10.33,1.33,4.4), (72,7.86,9.56,1.28,4.25),
    (90,8.34,8,1.2,4.14), (112,8.56,6.57,1.19,4), (132,8.5,5.95,1.19,3.81),
    (149,8.33,5.57,1.19,3.61), (154,7.5,5.45,1.11,3.34), (157,5.8,5.72,1.01,2.52),
    (158.4,3,6.12,0.7,1.6),
]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)


def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)






def form(row,t):
    a,b,c,z,g=row
    C,S=math.cos(t),math.sin(t)
    east=math.atan2(S,C)
    return (c+a*C,b*S*(1-.165*C+.025*math.sin(2*t)),
            z+g*(.4*(1-C)+.13*S-9.4*math.exp(-((east/.31)**2))))


def body(mats):
    R=[[form(row,math.tau*i/N) for i in range(N)] for row in P]
    verts=[tuple(i*.001 for i in q) for r in R for q in r]
    stack=[0.]
    rings=[]
    for j,r in enumerate(R):
        if j:
            stack.append(stack[-1]+math.dist((P[j][0],P[j][3]),(P[j-1][0],P[j-1][3])))
        mm=[0.]
        for i in range(N):
            mm.append(mm[-1]+math.dist(r[i],r[(i+1)%N]))
        rings.append(mm)
    f,q,mat=[],[],[]
    for j in range(len(R)-1):
        for i in range(N):
            k=(i+1)%N
            lo=j*N
            hi=lo+N
            f.append((lo+i,lo+k,hi+k,hi+i))
            q.append(((rings[j][i]/211,stack[j]/211),(rings[j][i+1]/211,stack[j]/211),
                      (rings[j+1][i+1]/211,stack[j+1]/211),(rings[j+1][i]/211,stack[j+1]/211)))
            mat.append(int(j>=25))
    for j in (0,len(R)-1):
        order=list(range(N))
        if j==0:
            order.reverse()
        f.append(tuple(j*N+i for i in order))
        q.append(tuple((.5+R[j][i][0]/211,.5+R[j][i][1]/211) for i in order))
        mat.append(int(j!=0))
    me=bpy.data.meshes.new("Ladle Cove closed basin and foot")
    me.from_pydata(verts,[],f)
    check(not me.validate(),"Invalid turned basin surface")
    me.update()
    for material in mats:
        me.materials.append(material)
    uv=me.uv_layers.new(name="Turned stoneware UV")
    for k,(face,row) in enumerate(zip(me.polygons,q)):
        face.material_index=mat[k]
        face.use_smooth=k<len(f)-2
        for l,xy in zip(face.loop_indices,row):
            uv.data[l].uv=xy
    bm=bmesh.new()
    try:
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
    finally:
        bm.free()
    ob=bpy.data.objects.new("H106 - Ladle Cove",me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def finishes(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    axis=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=axis[None,:],axis[:,None]
    t=math.tau
    mineral=.48*np.sin(t*(3*x+5*y))+.27*np.cos(t*(12*x-17*y))
    whirl=.47*np.sin(t*(8*x+19*y)+mineral)+.29*np.cos(t*(16*x-45*y))
    grains=.51*np.sin(t*(176*x+234*y))+.29*np.cos(t*(213*x-174*y))
    spots=(np.maximum(np.random.default_rng(286106).random((RESOLUTION,RESOLUTION),dtype=np.float32)-.995,0.)*168)**1.65
    groups=[]
    for name,col,r,d,coat in (
        ("H106 matte warm sand",(.681,.526,.382),.501,.020,.080),
        ("H106 honey pool satin",(.619,.387,.218),.343,.012,.154)):
        rgb=(1+(.043*mineral+.024*whirl+.011*grains-.132*spots)[...,None])*np.array(col,dtype=np.float32)
        rough=r+.026*mineral+.016*grains+.11*spots
        height=d*(.20*mineral+.32*whirl+.11*grains-.16*spots)
        m=material(out,name,rgb,rough,height,211.)
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=coat
        sh.inputs["Coat Roughness"].default_value=.33 if r<.4 else .42
        groups.append(m)
    return groups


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
    obj["Use"]="Rests a cooking spoon and retains drips in a dedicated basin"
    obj["Units"]="m; +Z up; ground centre origin"
    obj["Material"]="Honey-brown pool glaze and matte warm sand stoneware"
    obj["References"]="Emile Henry Spoon Rest; Le Creuset Signature Spoon Rest"
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
              relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_extras=True,
              export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H106 build saved; verified reopen/import and visuals still required",flush=True)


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
          "Only the drip-rest belongs in the asset; no spoon or photo studio")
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


def maybe_z(tree,x,y):
    _,_,_,d=tree.ray_cast(Vector((x*.001,y*.001,.065)),Vector((0,0,-1)),.07)
    return (65-d*1000) if d is not None else None


def fit(tree,geom):
    dims=[round(b-a,3) for a,b in zip(geom["lo_mm"],geom["hi_mm"])]
    check(154<dims[0]<156 and 93<dims[1]<95 and 22<dims[2]<24,"Ladle rest scale")
    feet=[]
    for i in range(24):
        x,y,_=form((54.7,30.8,-7.75,0.,0.),math.tau*i/24)
        feet.append(shot(tree,x,y,-3,(0,0,1))-3)
    check(max(map(abs,feet))<.025,"Tray foot is not level")
    rim=[]
    for i in range(72):
        x,y,_=form(P[25],math.tau*i/72)
        rz=maybe_z(tree,x,y)
        check(rz is not None,"Rolled rim continuity")
        rim.append(rz)
    coast=min(rim)
    sample=0
    pool_witness=10.50
    vol=0.
    depths=[]
    walls=[]
    for x in range(-65,43):
        for y in range(-30,31):
            if ((x+12)/52)**2+(y/29)**2<=1:
                z=maybe_z(tree,x,y)
                check(z is not None,"Basin must exist throughout reference grid")
                depths.append(z)
                underside=-3+shot(tree,x,y,-3,(0,0,1))
                walls.append(z-underside)
                vol+=max(0.,pool_witness-z)
                sample+=1
    print(f"H106 CAVITY rim={coast:.4f} floor={min(depths):.4f} min_same_xy_wall={min(walls):.4f} mL={vol/1000:.4f}",flush=True)
    check(coast-pool_witness>1.85 and vol>15500 and min(depths)>4.9,
          "Defined shallow drip volume not present")
    check(min(walls)>3.0,"Basin thinning at a same-XY two-sided cast")
    contacts=[]
    for j in range(441):
        x=W[0][0]+(W[-1][0]-W[0][0])*j/440.
        R,z,l,th=params(x)
        for i in range(-14,15):
            u=i/14
            y=R*u
            h=maybe_z(tree,x,y)
            h=max(0.,h) if h is not None else 0.
            contacts.append((x,y,h-(z+l*(1-math.sqrt(1-u*u)))))
    basin=[v for v in contacts if -65<=v[0]<=3]
    saddle=[v for v in contacts if 45<=v[0]<=81]
    def score(points,angle):
        v=max(points,key=lambda v:v[2]-angle*v[0])
        return (v[2]-angle*v[0],v[0],v[1])
    lo,hi=-.175,.159
    check(score(basin,lo)[0]<score(saddle,lo)[0] and score(basin,hi)[0]>score(saddle,hi)[0],
          "No combined two-zone cooking spoon support exists")
    for _ in range(41):
        middle=.5*(lo+hi)
        if score(basin,middle)[0]<score(saddle,middle)[0]:
            lo=middle
        else:
            hi=middle
    pitch=.5*(lo+hi)
    b,s=score(basin,pitch),score(saddle,pitch)
    z=score(contacts,pitch)[0]
    check(z-max(b[0],s[0])<.09 and b[1]<-22 and 66<s[1]<77.5,
          "Unexpected contact outside both desired spoon seating zones")
    tip=W[-1][0]
    gap=z+pitch*tip+params(tip)[1]
    check(9.<gap<18.,"Handle low point must clear table")
    weights=[]
    for i in range(221):
        x=W[0][0]+i*(tip-W[0][0])/220
        R,_,_,th=params(x)
        weights.append((x,R*th))
    centre=sum(x*w for x,w in weights)/sum(w for _,w in weights)
    check(b[1]<centre<s[1],"Reference centre must sit between its two supports")
    return dict(dimensions_mm=dims,foot_support_points=len(feet),foot_max_gap_mm=round(max(abs(q) for q in feet),5),
                rim_rays=len(rim),lowest_rim_mm=round(coast,3),
                defined_fill_plane_mm=pool_witness,clearance_to_rim_mm=round(coast-pool_witness,3),
                conservative_drip_grid_estimate_ml=round(vol/1000,3),drip_grid_samples=sample,
                floor_min_mm=round(min(depths),3),minimum_two_sided_wall_mm=round(min(walls),3),
                wall_probes=len(walls),witness_length_mm=round(tip-W[0][0],3),
                witness_half_width_max_mm=max(v[1] for v in W),witness_probes=len(contacts),
                witness_bowl_contact_xy_mm=[round(b[1],3),round(b[2],3)],witness_saddle_contact_xy_mm=[round(s[1],3),round(s[2],3)],
                table_clearance_at_handle_end_mm=round(gap,3),witness_balance_x_mm=round(centre,3),
                pose={"z_offset":z,"linear_pitch":pitch},
                disclaimer="Static upper-bound geometry probes and a conservative sampled basin subset; no true fluid, materials, friction, stress, food-safety or thermal claims.")


def audit(out,mode,record=True):
    scene,ob=load(out,mode)
    tree,geom=surface(ob)
    data={"asset":ASSET,"format":mode,"mesh":geom,"actual_fit":fit(tree,geom)}
    if record:
        write_new(out/f"h106-fit-{mode}.json",json.dumps(data,indent=2)+"\n")
    print("H106 QA",json.dumps(data),flush=True)
    return scene,data


def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=rough
    return m






def witness(result):
    # Closed temporary spoon with a genuinely concave bowl, continuous
    # filleted neck and slender handle. Straight sections describe XY
    # witness footprint and exact lower shape used by the audit.
    p=result["actual_fit"]["pose"]
    m=plain("Temporary clean dark walnut serving spoon",(.184,.086,.038),.41)
    nt=m.node_tree
    co=nt.nodes.new("ShaderNodeTexCoord")
    div=nt.nodes.new("ShaderNodeVectorMath")
    div.operation="MULTIPLY"
    div.inputs[1].default_value=(.22,4.9,6.6)
    nt.links.new(co.outputs["Generated"],div.inputs[0])
    nt2=nt.nodes.new("ShaderNodeTexNoise")
    nt2.inputs["Scale"].default_value=7.5
    nt2.inputs["Detail"].default_value=2.3
    nt.links.new(div.outputs[0],nt2.inputs["Vector"])
    ca=nt.nodes.new("ShaderNodeValToRGB")
    ca.color_ramp.elements[0].color=(.066,.027,.012,1)
    ca.color_ramp.elements[1].color=(.30,.133,.055,1)
    nt.links.new(nt2.outputs["Fac"],ca.inputs["Fac"])
    nt.links.new(ca.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Base Color"])
    rings=73
    n=84
    V=[]
    for j in range(rings):
        x=W[0][0]+(W[-1][0]-W[0][0])*j/(rings-1)
        R,z,l,th=params(x)
        for i in range(n):
            a=math.tau*i/n
            u=math.cos(a)
            sag=l*(1-abs(math.sin(a)))
            sh=th*max(0,math.sin(a))
            V.append((x*.001,R*u*.001,.001*(p["z_offset"]+.045+p["linear_pitch"]*x+z+sag+sh)))
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
           for j in range(rings-1) for i in range(n)]
    faces.extend((list(reversed(range(n))),list(range(len(V)-n,len(V)))))
    me=bpy.data.meshes.new("Temporary contoured spoon")
    me.from_pydata(V,[],faces)
    me.update()
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    ob=bpy.data.objects.new("Temporary contoured walnut witness",me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(m)
    for f in me.polygons:
        f.use_smooth=f.index<len(faces)-2


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,result=audit(out,mode,record=False)
    if view=="detail":
        witness(result)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    bpy.context.object.data.materials.append(plain("Temporary warm plaster photography",(.109,.131,.139),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.23,-.235,.226),11.2,.31,.16,(1,.94,.84)),
        ((.15,.22,.18),6.8,.205,.11,(.88,.937,1)),
        ((.19,-.161,.14),1.7,.16,.16,(1,.97,.92))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.012))-ob.location).to_track_quat("-Z","Y").to_euler()
    aim=Vector((0,0,.010) if view=="hero" else (.036,0,.013))
    pos=Vector((.128,-.287,.24) if view=="hero" else (.151,-.286,.245))
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=.205 if view=="hero" else .266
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
    with tempfile.TemporaryDirectory(prefix=".h106-render-",dir=out) as tmpdir:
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
    print("H106 PNG SAVED",dest,flush=True)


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
