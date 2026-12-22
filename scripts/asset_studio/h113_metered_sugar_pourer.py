"""H113 - "Morning Dose": configurable-pose 5 mL granulated sugar pourer.
Distinct from A144's spooned spice cellar. A closed footed stoneware jar
carries a ceramic inlet crown, actual isolated rotary measuring cavity,
ceramic outlet, and three stationary bearing clips. Two positions:
stock throat -> cavity (load) or cavity -> outlet (pour), never both.
Original assembly; dosing reorientation is user-operated, not simulated.
References as use and scale only:
https://www.evatrio.com/en/coffee-tea/accessories/sugar-dispenser-35-cl
https://www.thehomeproductsco.com/products/sugar-dispenser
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

ASSET="H113"
N=240
OFFSET=17.
LOW=132.
HIGH=143.44

# Jar's single continuous revolved profile starts underneath and turns
# around the mouth to finish at the concave cavity floor. All in mm.
JAR=[(0,2.55),(22,2.55),(26,2.42),(28,2.20),(29.2,1.41),(30.3,.44),
     (31.15,0),(32.55,0),(33.53,.35),(34.57,1.37),(36,3.35),(37.36,6.2),
     (39.11,12),(40.87,22),(42.21,36),(42.78,52),(42.69,68),(41.9,83),
     (40.54,94),(38.7,102),(36.20,108),(34.34,111),(34.00,114.5),
     (34.00,117.68),(33.67,118.62),(32.91,119.2),(30.13,119.2),(29.40,118.9),
     (29.09,118.33),(29.09,112.6),(29.48,108.18),(31.65,103.4),(34.45,97.02),
     (36.77,86.24),(38.30,72.7),(38.98,57),(38.95,42),(38.25,28),(36.78,16.2),
     (34.14,9.8),(30.36,7.67),(24.04,7.04),(17.05,6.86),(0,6.83)]

# Offset bore with contour type r=radial outer contour or h=the actual local
# cylinder. A raised spout is achieved by the z cosine term at its mouth.
INLET=[("h",10.7,119.2,0),("h",10.43,119.47,0),("h",10.33,119.91,0),
       ("h",10.33,131.22,0),("h",10.57,131.70,0),("h",10.91,131.9,0),
       ("r",39.46,131.9,0),("r",39.80,131.5,0),("r",39.79,130.60,0),
       ("r",39.11,129.71,0),("r",38.46,128.90,0),("r",37.57,126.75,0),
       ("r",36.47,124.16,0),("r",35.54,121.63,0),("r",34.85,119.95,0),
       ("r",34.01,119.45,0),("r",33.41,119.2,0)]
ROTOR=[("h",11.97,LOW,0),("h",11.83,LOW+.16,0),("h",11.80,LOW+.40,0),
       ("h",11.80,HIGH-.40,0),("h",11.83,HIGH-.16,0),("h",11.97,HIGH,0),
       ("r",37.67,HIGH,0),("r",38.21,HIGH-.42,0),("k",38.38,HIGH-1.12,0),
       ("k",38.38,LOW+1.12,0),("r",38.21,LOW+.42,0),("r",37.67,LOW,0)]
OUTLET=[("h",8.51,143.56,0),("h",8.28,143.80,0),("h",8.21,144.31,0),
        ("h",8.21,155.92,-.40),("h",8.30,159.35,-.75),("h",8.55,161.65,-.98),
        ("h",9.04,162.32,-1.11),("h",10.01,162.23,-1.11),("h",10.49,161.71,-1.09),
        ("h",11.09,160.48,-.99),("h",12.19,158.09,-.84),("h",14.17,155.35,-.74),
        ("h",16.94,152.87,-.65),("r",39.00,149.89,-.30),("r",39.42,148.71,-.20),
        ("r",39.76,147.29,0),("r",39.81,145.37,0),("r",39.68,144.18,0),
        ("r",39.35,143.56,0)]
BRIDGE=[(39.02,131.9),(40.90,131.9),(41.36,132.34),(41.54,133.02),
        (41.54,142.76),(41.32,143.28),(40.83,143.56),(39.02,143.56),
        (38.82,143.22),(38.82,132.24)]
CLIP_AZ=(math.radians(34),math.radians(154),math.radians(274))

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def finish(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    clouds=.48*np.sin(t*(3*x+2*y))+.30*np.cos(t*(2*x-5*y))+.22*np.sin(t*(8*x-4*y))
    pinholes=(.5+.5*np.sin(t*(97*x+191*y)))**16*(.5+.5*np.cos(t*(169*x-181*y)))**9
    sand=.43*np.sin(t*(179*x+117*y))+.26*np.cos(t*(223*x-145*y))+.19*np.cos(t*(92*x-173*y))
    tan=np.array((.601,.446,.302),dtype=np.float32)*(1+(.105*clouds+.064*sand-.475*pinholes)[...,None])
    pottery=material(out,"H113 oat mineral speckle glaze",tan,.45+.067*clouds+.086*pinholes,
                     .025*(.21*sand-.45*pinholes),151.)
    brass=np.array((.302,.175,.088),dtype=np.float32)*(1+(.11*clouds+.07*sand-.052*pinholes)[...,None])
    brush=.31*np.sin(t*y*129)+.17*np.cos(t*y*257)+.29*np.cos(t*(y*171+x*17))
    metal=material(out,"H113 brushed warmed bronze",brass,
                   .377+.034*sand+.028*brush,.011*(.33*brush+.25*sand),145.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.77
    c=np.array((.189,.251,.224),dtype=np.float32)*(1+(.094*clouds+.037*sand-.165*pinholes)[...,None])
    cel=material(out,"H113 satin eucalyptus ceramic",c,.31+.048*clouds+.049*pinholes,
                 .019*(.27*sand-.30*pinholes),116.)
    for m,w in ((pottery,.11),(cel,.23)):
        shader=m.node_tree.nodes["Principled BSDF"]
        shader.inputs["Coat Weight"].default_value=w
        shader.inputs["Coat Roughness"].default_value=.29
    return pottery,cel,metal

def joint_mesh(name,V,faces,material,uv,flat):
    me=bpy.data.meshes.new(name)
    me.from_pydata([(x*.001,y*.001,z*.001) for x,y,z in V],[],faces)
    check(not me.validate(),name+" mesh indices")
    me.update()
    me.materials.append(material)
    L=me.uv_layers.new(name="Kiln glaze projection")
    for p in me.polygons:
        p.use_smooth=p.index not in flat
        row=uv(p.index)
        for i,coords in zip(p.loop_indices,row):
            L.data[i].uv=coords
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

def jar(mat):
    v,f,tex,flat=[],[],[],set()
    rings=[]
    for r,z in JAR:
        if r==0:
            rings.append([len(v)])
            v.append((0,0,z))
        else:
            rings.append(list(range(len(v),len(v)+N)))
            for k in range(N):
                t=k*math.tau/N
                # Fade the low tactile ribs to a plain neck and foot.
                q=max(0,min(1,(z-6)/20,(108-z)/20))
                rr=r+.26*q*(.5+.5*math.cos(24*t))**3 if len(rings)<23 else r
                v.append((rr*math.cos(t),rr*math.sin(t),z))
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(N):
            k=(j+1)%N
            uj,uk=j/N,(j+1)/N
            va,vb=JAR[i][1]/152,JAR[i+1][1]/152
            if len(a)==1:
                f.append((a[0],b[k],b[j]))
                tex.append((((uj+uk)/2,va),(uk,vb),(uj,vb)))
            elif len(b)==1:
                f.append((a[j],a[k],b[0]))
                tex.append(((uj,va),(uk,va),((uj+uk)/2,vb)))
            else:
                f.append((a[j],a[k],b[k],b[j]))
                tex.append(((uj,va),(uk,va),(uk,vb),(uj,vb)))
    return joint_mesh("H113 Jar | ceramic oat glaze",v,f,mat,lambda i:tex[i],flat)

def circular_dist(c,r,a):
    proj=c*math.cos(a)
    return -proj+math.sqrt(proj**2+r*r-c*c)

def valve(role,P,c,mat):
    v,f,tex,flat=[],[],[],set()
    for k,r,z,w in P:
        for i in range(N):
            a=i*math.tau/N
            dist=r if k=="h" else circular_dist(c,r,a)
            x,y=c+dist*math.cos(a),dist*math.sin(a)
            if k=="k":
                rr=math.hypot(x,y)
                phi=math.atan2(y,x)
                # Very shallow finger grip wave beneath the feathered bands.
                r2=rr-.30*(.5+.5*math.cos(phi*60))**2
                x,y=x*r2/rr,y*r2/rr
            v.append((x,y,z+w*math.cos(a)))
    lowz=min(p[2] for p in P)
    for j,q in enumerate(P):
        k=(j+1)%len(P)
        for i in range(N):
            b=(i+1)%N
            f.append((j*N+i,j*N+b,k*N+b,k*N+i))
            if (q[0]==P[k][0]=="h" or role=="Rotor") and q[2]!=P[k][2]:
                tex.append(((i/N,(q[2]-lowz)/51),((i+1)/N,(q[2]-lowz)/51),
                            ((i+1)/N,(P[k][2]-lowz)/51),(i/N,(P[k][2]-lowz)/51)))
            else:
                tex.append(tuple((.5+v[ii][0]/86,.5+v[ii][1]/86) for ii in f[-1]))
            if q[2]==P[k][2] and q[3]==P[k][3]==0:
                flat.add(len(f)-1)
    return joint_mesh("H113 "+role+" | independent cartridge",v,f,mat,lambda i:tex[i],flat)

def bridges(mat):
    v,f,tex,flat=[],[],[],set()
    n=22
    for center in CLIP_AZ:
        i0=len(v)
        for j in range(n):
            t=j/(n-1)
            a=center+.22*(2*t-1)
            for r,z in BRIDGE:
                v.append((r*math.cos(a),r*math.sin(a),z))
        m=len(BRIDGE)
        for j in range(n-1):
            for k in range(m):
                q=(k+1)%m
                f.append((i0+j*m+k,i0+j*m+q,i0+(j+1)*m+q,i0+(j+1)*m+k))
        for end in (range(m-1,-1,-1),range((n-1)*m,n*m)):
            flat.add(len(f))
            f.append(tuple(i0+k for k in end))
    return joint_mesh("H113 Clips | stationary guides",v,f,mat,
                      lambda i:[(.5+v[k][0]/91,.5+v[k][1]/91) for k in f[i]],flat)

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
    oat,cel,bronze=finish(root,out)
    jar(oat)["Use"]="Reservoir for granulated sugar, no ingredients included."
    valve("Inlet",INLET,OFFSET,cel)["Use"]="The fixed inlet faces the jar. Wide open bore, not a texture."
    r=valve("Rotor",ROTOR,OFFSET,bronze)
    r["Yaw degrees"]="0 to load and 180 to pour, hand-index by geometry; turn around +Z without lifting."
    r["Nominal pocket mL"]=5.0
    valve("Outlet",OUTLET,-OFFSET,cel)
    bridges(bronze)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H113 built; reopen native and GLB",flush=True)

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
        check(len(doc["materials"])==3 and len(doc["images"])>=7 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded finishes")
        check(all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
                  for k in ("baseColorTexture","metallicRoughnessTexture")) for m in doc["materials"]),
              "Actual glTF PBR texture mappings")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==5 and all(ob.type=="MESH" for ob in sc.objects),
          "Only five intended independently editable part meshes")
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

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bsdf=m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value=(*rgb,1)
    bsdf.inputs["Roughness"].default_value=rough
    return m

def open_channel(tree,x,y,z,maxz):
    ret=tree.ray_cast(Vector((x*.001,y*.001,z*.001)),Vector((0,0,1)),maxz*.001)
    return ret[3] is None

def fit(sc):
    roles=("Jar","Inlet","Rotor","Outlet","Clips")
    objs={k:surface(part(sc,k)) for k in roles}
    jar,inn,rot,ext,clip=[objs[k][0] for k in roles]
    stat={k:b for k,(a,b) in objs.items()}
    dims=[max(s["hi_mm"][i] for s in stat.values())-min(s["lo_mm"][i] for s in stat.values())
          for i in range(3)]
    check(85.30<dims[0]<86.40 and 85.30<dims[1]<86.40 and 163.2<dims[2]<164.,
          "Countertop sugar pourer dimensions")
    check(all(v["bodies"]==(3 if k=="Clips" else 1) for k,v in stat.items()),
          "Only the three guide clips should be a combined multipart mesh")
    A=[i*math.tau/96 for i in range(96)]
    ground=[-3+hit(jar,*polar(31.8,t),-3,(0,0,1)) for t in A]
    check(max(map(abs,ground))<.016,"Real supporting foot annulus")
    jar_rim=[121-hit(jar,*polar(31.25,t),121,(0,0,-1)) for t in A]
    mount=[117+hit(inn,*polar(31.25,t),117,(0,0,1)) for t in A]
    check(max(abs(x-y) for x,y in zip(jar_rim,mount))<.012,"The intake seats on the jar")
    floor=12-hit(jar,0,0,12,(0,0,-1))
    drink_vol=0.
    for z in range(8,116):
        rad=[hit(jar,0,0,z,(*polar(1,t),0)) for t in A[::8]]
        drink_vol+=math.pi*sum(r*r for r in rad)/len(rad)/1000
    check(6.80<floor<6.89 and 380.<drink_vol<520.,"A hollow refillable granule chamber with intact bottom")
    # Cross-sections of the actual mesh sampled over the metering depth.
    bands=32
    measured=[]
    for i in range(bands):
        z=LOW+(HIGH-LOW)*(i+.5)/bands
        rr=[hit(rot,OFFSET,0,z,(*polar(1,t),0)) for t in A]
        measured.append(math.pi*sum(r*r for r in rr)/len(rr))
    dose=sum(measured)*(HIGH-LOW)/bands/1000
    check(4.99<dose<5.04,"Nominal measuring pocket should be just about 5 mL")
    # Vertical silhouette mapping directly from each evaluated mesh.
    # An overlapping pair represents an open connection. At no modelled
    # yaw shall both connections be live.
    coords=[(float(x),float(y)) for x in range(-29,30) for y in range(-28,29)
            if abs(math.hypot(x,y)-OFFSET)<12.3]
    port1=[(x,y) for x,y in coords if open_channel(inn,x,y,118.4,14.1)]
    port2=[(x,y) for x,y in coords if open_channel(ext,x,y,142.99,22)]
    connections=[]
    for i in range(37):
        t=i*math.tau/36
        c,s=math.cos(t),math.sin(t)
        def overlap(q):
            return sum(open_channel(rot,x*c+y*s,-x*s+y*c,131.54,12.54) for x,y in q)
        fin,fout=overlap(port1),overlap(port2)
        check(not (fin and fout),f"Both aperture pairs open together at rotation {i*10} degrees")
        connections.append((fin,fout))
    check(connections[0][0]>300 and connections[0][1]==0 and
          connections[18][0]==0 and connections[18][1]>195 and
          max(connections[9]+connections[27])==0,"Load, closed transition and pour aperture states")
    lower=[(131.95+hit(rot,*polar(35,t),131.95,(0,0,1)))-
           (131.95-hit(inn,*polar(35,t),131.95,(0,0,-1))) for t in A]
    upper=[(143.50+hit(ext,*polar(35,t),143.50,(0,0,1)))-
           (143.50-hit(rot,*polar(35,t),143.50,(0,0,-1))) for t in A]
    check(min(lower)>.09 and max(lower)<.11 and min(upper)>.10 and max(upper)<.14,
          "No axial intersection in the rotary assembly")
    clip_gap=[]
    for a in CLIP_AZ:
        for dt in (-.17,-.09,0,.09,.17):
            for z in (133.30,135.3,137.6,140.,142.8):
                sig=a+dt
                outward=(*polar(1,sig),0)
                inward=(*polar(-1,sig),0)
                r_out=38.5-hit(rot,*polar(38.5,sig),z,inward)
                c_in=38.5+hit(clip,*polar(38.5,sig),z,outward)
                clip_gap.append(c_in-r_out)
    check(min(clip_gap)>.38 and max(clip_gap)<.83,"Independent fixed guides must not bind the rotor")
    clips_mount=[]
    for a in CLIP_AZ:
        xy=polar(39.2,a)
        bottom=131.6+hit(clip,*xy,131.6,(0,0,1))
        top=143.95-hit(clip,*xy,143.95,(0,0,-1))
        clips_mount.extend((bottom-(132.4-hit(inn,*xy,132.4,(0,0,-1))),
                            (143.05+hit(ext,*xy,143.05,(0,0,1)))-top))
    check(max(map(abs,clips_mount))<.022,"All three guide clips must sit on stationary crown halves")
    return dict(size_mm=[round(v,3) for v in dims],meshes=stat,stock_chamber_estimate_mL=round(drink_vol,2),
                measured_pocket_volume_mL=round(dose,4),paired_ports_measured_xy_grid_counts=connections,
                grid_pitch_mm=1,rotary_states=len(connections),minimum_rotor_axial_gaps_mm=[
                round(min(lower),4),round(min(upper),4)],min_radial_clip_clearance_mm=round(min(clip_gap),4),
                max_guide_seat_error_mm=round(max(map(abs,clips_mount)),4),
                limitations="Actual mesh cavity and rigid indexed aperture tests. No granule flow, moisture seal, mass accuracy or manufactured tolerance claims.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h113-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H113 QA",json.dumps(qa),flush=True)
    return sc,qa

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        # Separate the crown for an honest exploded presentation,
        # exposing both offset apertures and the actual metering pocket.
        part(scene,"Inlet").location.z+=.025
        part(scene,"Rotor").location.z+=.060
        part(scene,"Rotor").rotation_euler.z=math.radians(35)
        part(scene,"Outlet").location.z+=.100
        part(scene,"Clips").location.y+=.034
        part(scene,"Clips").location.z+=.025
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary mauve chestnut seamless stage",(.197,.140,.137),.83))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.42,.41,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.26
    scene.world=world
    aimz=.191 if view=="detail" else .081
    for loc,power,sx,sy,tint in (
        ((-.25,-.20,.40),54,.42,.29,(1,.965,.88)),
        ((.28,.24,.29),44,.29,.22,(.88,.95,1)),
        ((.17,-.28,.13),13,.25,.21,(1,.95,.88))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,aimz))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.082),(-.192,-.274,.141),.247),
        "detail": ((0,.005,.178),(-.193,-.244,.182),.269),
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
    scene.view_settings.exposure=-.14
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h113-render-",dir=out) as tmpdir:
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
    print("H113 PNG SAVED",dest,flush=True)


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
