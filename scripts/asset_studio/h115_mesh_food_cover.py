"""H115 - "Bramble Halo": rigid dining-table insect screen.
Original 334 mm domed dish cover: tea-bronze rolled hem, true radial/hoop
metal screen, eight reinforced ribs, shallow crown, and a walnut arch
with 25 mm finger lift. No plates, food, logos, or stage in the asset.
Reference for visible construction and use:
https://www.kela.de/en/cover-grey/11447
https://www.hendi.eu/en/mesh-food-cover-654351.html
The wire families are two separately editable welded meshes, not alpha.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
"""
import argparse
import bisect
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

ASSET="H115"
NW=608
NR=8
WIRE=.110
CROWN_Z=143.5
FORM=[(2.95,161.4),(10,160.65),(20,159.88),(30,158.64),(42,156.06),(53,152.35),
      (64,147.15),(75,140.49),(86,131.75),(97,121.30),(108,108.24),
      (118,93.15),(127,75.86),(134,58.24),(138.55,40.37),(139.43,33.60)]
RIM=[(156.0,.60),(156.22,.17),(157.16,0),(165.45,0),(166.33,.27),(166.82,.81),
     (167,1.68),(166.99,3.68),(166.70,4.92),(165.91,5.76),(164.44,6.14),
     (162.79,6.15),(162.30,5.9),(161.98,5.29),(161.82,4.65),(161.62,4.04),
     (160.96,3.90),(160.83,4.29),(160.53,4.80),(157.73,5.01),(156.74,4.63),
     (156.27,3.98),(155.93,2.64),(155.91,1.38)]
CROWN=[(0,138.22),(27.72,138.22),(33.46,138.24),(34.80,138.64),(35.40,139.31),
       (35.50,140.18),(35.20,141.29),(34.35,142.11),(33.05,142.84),(30.82,143.42),
       (29.20,143.50),(0,143.50)]
Z=[z for z,r in FORM]
D=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(FORM,FORM[1:])]
S=[D[0]]+[0 if a*b<=0 else 2/(1/a+1/b) for a,b in zip(D,D[1:])]+[D[-1]]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def baseform(z):
    j=max(0,min(len(Z)-2,bisect.bisect_right(Z,z)-1))
    a,b=FORM[j:j+2]
    k=b[0]-a[0]
    u=(z-a[0])/k
    H1=2*u**3-3*u*u
    rad=(H1+1)*a[1]-H1*b[1]+(u**3-2*u*u+u)*k*S[j]+(u**3-u*u)*k*S[j+1]
    slope=(6*u*u-6*u)*(a[1]-b[1])/k+(3*u*u-4*u+1)*S[j]+(3*u*u-2*u)*S[j+1]
    return rad,slope

def arclen():
    zz=[Z[0]+(Z[-1]-Z[0])*i/2500 for i in range(2501)]
    r=[baseform(z)[0] for z in zz]
    a=[0.]
    for i in range(2500):
        a.append(a[-1]+math.hypot(zz[i+1]-zz[i],r[i+1]-r[i]))
    return zz,a

ZZ,AR=arclen()
NH=math.ceil(AR[-1]/1.40)

def z_at(f):
    s=f*AR[-1]
    j=max(1,min(len(AR)-1,bisect.bisect_left(AR,s)))
    w=(s-AR[j-1])/(AR[j]-AR[j-1])
    return ZZ[j-1]*(1-w)+ZZ[j]*w

def cent(z,off):
    r,s=baseform(z)
    d=math.hypot(1,s)
    return r+off/d,z-off*s/d,s

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def finish(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    w=.28*np.cos(t*(x*77+y*3))+.40*np.sin(t*(y*164+x*2.1))+.22*np.cos(t*(y*96+x*3.9))
    haze=.37*np.sin(t*(4*x+5*y))+.45*np.cos(t*(3*x-3.2*y))
    metal=material(out,"H115 satin russet brass",np.array((.419,.238,.124),dtype=np.float32)*
                   (1+(.080*w+.055*haze)[...,None]),.415+.047*haze+.039*w,.018*(.23*w+.14*haze),272.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.73
    drift=.41*np.sin(t*(1.56*x+1.49*y))+.12*np.cos(t*(4*x-2*y))
    late=np.cos(t*(x*.31+y*13+drift))
    stripes=.46*np.sin(t*(x*2.1+y*108+drift))+.33*np.cos(t*(2*x+183*y))
    pores=(.5+.5*np.sin(t*(.92*x+y*157+drift)))**14
    wood=material(out,"H115 lightly oiled walnut",np.array((.385,.185,.080),dtype=np.float32)*
                  (1+(.089*late+.066*stripes-.135*pores)[...,None]),
                  .45+.045*late+.055*pores,.017*(.27*stripes+.25*late-.31*pores),61.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.12
    screen=plain("H115 smoked bronze ultrafine wires",(.161,.118,.080),.345)
    screen.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.58
    return metal,wood,screen

class Mesh:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.flat=set()
        self.uv=[]
    def build(self,name,m):
        me=bpy.data.meshes.new(name)
        me.from_pydata([(x*.001,y*.001,z*.001) for x,y,z in self.v],[],self.f)
        check(not me.validate(),name+" invalid topology")
        me.update()
        me.materials.append(m)
        uv=me.uv_layers.new(name="Continuous surface chart")
        charts=self.uv
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            points=charts[p.index]
            for i,xy in zip(p.loop_indices,points):
                uv.data[i].uv=xy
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
    def knit(self,rows,closed,chart=0):
        start=len(self.v)
        rings=[]
        for row in rows:
            off=len(self.v)
            self.v.extend(row)
            rings.append(list(range(off,len(self.v))))
        n=max(map(len,rings))
        for j in range(len(rows) if closed else len(rows)-1):
            k=(j+1)%len(rows)
            a,b=rings[j],rings[k]
            for i in range(n):
                g=(i+1)%n
                if len(a)==1:
                    f=(a[0],b[g],b[i])
                elif len(b)==1:
                    f=(a[i],a[g],b[0])
                else:
                    f=(a[i],a[g],b[g],b[i])
                self.f.append(f)
                u,v,w,h=i/n,(i+1)/n,j/len(rows),(j+1)/len(rows)
                if chart==1:
                    self.uv.append(tuple((.5+self.v[ii][0]/58,.50+(self.v[ii][2]-156)/41) for ii in f))
                elif chart==2:
                    self.uv.append(tuple((.5+self.v[ii][0]/340,.5+self.v[ii][1]/340) for ii in f))
                else:
                    self.uv.append(((u,w),(v,w),(v,h),(u,h))[:len(f)])
        if not closed and len(rings[0])>1 and len(rings[-1])>1:
            for order in (rings[0][::-1],rings[-1]):
                self.flat.add(len(self.f))
                self.f.append(tuple(order))
                self.uv.append(tuple((.5+self.v[ii][0]/340,.5+self.v[ii][1]/340) for ii in order))

def disk_rows(profile,n=192):
    return [[(r*math.cos(t),r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))]
            if r else [(0,0,z)] for r,z in profile]

def meridian(a,off,radius,count,radial=6):
    sa,ca=math.sin(a),math.cos(a)
    rows=[]
    for j in range(count):
        z=z_at(j/(count-1))
        r,zz,s=cent(z,off)
        d=math.hypot(1,s)
        ring=[]
        for k in range(radial):
            t=k*math.tau/radial
            n=radius*math.cos(t)/d
            tangent=radius*math.sin(t)
            ring.append(((r+n)*ca-tangent*sa,(r+n)*sa+tangent*ca,zz-s*n))
        rows.append(ring)
    return rows

def hoop(f,off,radius,radial=6):
    r,z,_=cent(z_at(f),off)
    n=max(108,math.ceil(201*math.sqrt(r/162.)))
    return [[((r+radius*math.cos(k*math.tau/radial))*math.cos(a),
              (r+radius*math.cos(k*math.tau/radial))*math.sin(a),z+radius*math.sin(k*math.tau/radial))
             for k in range(radial)] for a in (i*math.tau/n for i in range(n))]

def handle():
    rows=[]
    for j in range(49):
        t=math.pi*j/48
        x,z=22.8*math.cos(t),CROWN_Z+26.2*math.sin(t)
        tx,tz=-22.8*math.sin(t),26.2*math.cos(t)
        L=math.hypot(tx,tz)
        rows.append([(x+3.3*math.cos(a)*tz/L,4.8*math.sin(a),z-3.3*math.cos(a)*tx/L)
                     for a in (k*math.tau/24 for k in range(24))])
    return rows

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
    metal,wood,wire=finish(root,out)
    m=Mesh(); m.knit(disk_rows(RIM),True,2); m.build("H115 Hem | rolled sealed base",metal)
    m=Mesh(); m.knit(disk_rows(CROWN),False,2); m.build("H115 Crown | brass clip plate",metal)
    m=Mesh(); m.knit(handle(),False,1); m.build("H115 Handle | walnut arch",wood)
    m=Mesh()
    for i in range(NR):
        m.knit(meridian(i*math.tau/NR,.53,.84,77,10),False,2)
    m.build("H115 Reinforcement | eight ribs",metal)
    m=Mesh()
    for i in range(NW):
        m.knit(meridian(i*math.tau/NW,.05,WIRE,38),False,0)
    ob=m.build("H115 Warp | real meridian wires",wire)
    ob["Wires"]=NW
    ob["Join"]="Physically intersected spot contacts with the hoop wires within wire radii; no opacity texture."
    del m
    m=Mesh()
    for i in range(NH+1):
        m.knit(hoop(i/NH,-.05,WIRE),True)
    weft=m.build("H115 Weft | real hoop wires",wire)
    weft["Hoops"]=NH+1
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H115 built; re-open and audit the metal screen in both formats",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K wood and brass maps; wires are actual metal geometry")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==3 and len(doc["images"])>=5 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded finishes")
        tex=[m for m in doc["materials"] if "ultrafine wires" not in m["name"]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
                  for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),
              "Actual glTF PBR texture mappings")
        check(all(m.get("alphaMode","OPAQUE")=="OPAQUE" for m in doc["materials"]),
              "Screen pass-through must be true aperture geometry, not material alpha")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==6 and all(ob.type=="MESH" for ob in sc.objects),
          "Only six intended independent artifact meshes")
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

def screen_ray(tree,z,a,off=0):
    r,zz,s=cent(z,off)
    d=math.hypot(1,s)
    u,w=math.cos(a),math.sin(a)
    n=(u/d,w/d,-s/d)
    p=(r*u+1.55*n[0],r*w+1.55*n[1],zz+1.55*n[2])
    _,_,_,dist=tree.ray_cast(Vector([k*.001 for k in p]),Vector([-k for k in n]),.0031)
    return dist is not None

def open_span(bits,span):
    m=best=0
    for seen in bits:
        if seen:
            m=0
        else:
            m+=1
            best=max(best,m)
    return max(0,best-1)*span/(len(bits)-1)

def fit(sc):
    roles=("Hem","Crown","Handle","Reinforcement","Warp","Weft")
    G={k:surface(part(sc,k)) for k in roles}
    hem,top,grip,ribs,warp,weft=[G[k][0] for k in roles]
    m={k:v[1] for k,v in G.items()}
    dims=[max(s["hi_mm"][i] for s in m.values())-min(s["lo_mm"][i] for s in m.values()) for i in range(3)]
    check(all(abs(a-b)<.026 for a,b in zip(dims,(334,334,173))),f"Serving screen overall dimensions {dims}")
    count=(1,1,1,NR,NW,NH+1)
    check(all(m[k]["bodies"]==n for k,n in zip(roles,count)),"Exact counts of independently closed strands and rails")
    A=[i*math.tau/48 for i in range(48)]
    floor=[-4+hit(hem,*polar(162.0,a),-4,(0,0,1)) for a in A]
    check(max(map(abs,floor))<.015,"Continuous no-gap tabletop hem")
    deck=[]
    for j in range(NR):
        t=j*math.tau/NR
        deck.extend([hit(ribs,0,0,z,(*polar(1,t),0)) for z in (12,33,54)])
    check(min(deck)>150.,"Secure free diameter over an ordinary service plate")
    seats=[]
    for x in (-22.8,22.8):
        seats.append((141.8+hit(grip,x,0,141.8,(0,0,1)))-(145-hit(top,x,0,145,(0,0,-1))))
    check(max(map(abs,seats))<.015,"The arched handle must actually seat onto the crown")
    # A 24 mm-wide rectangular finger witness fits to Z160.5;
    # across the narrowing top flare use a separate 12 mm-wide section.
    grip_passage=[(x,z) for x in (-12,-6,0,6,12) for z in (148.5,153.5,158.5,160.5)]
    grip_passage.extend((x,163.5) for x in (-6,0,6))
    for x,z in grip_passage:
        _,_,_,d=grip.ray_cast(Vector((.001*x,-.008,.001*z)),Vector((0,1,0)),.016)
        check(d is None,f"The arched handle finger passage is obstructed at {x},{z}")
    center_z=143.9+hit(grip,0,0,143.9,(0,0,1))
    free= center_z-CROWN_Z
    check(22.8<free<23.1,"Centre arch height after accounting for the real wood thickness")
    tangential=[]
    along=[]
    local_pitch_checks=[]
    pitch=AR[-1]/NH
    dimA=math.tau/NW
    rays=0
    for i in (22,38,54,70,86,102,118,134):
        f=i/NH
        j=i%73
        for k in (j,j+111,j+263,j+419):
            a=dimA*(k+.50)
            z=z_at(f+.50/NH)
            check(not screen_ray(warp,z,a) and not screen_ray(weft,z,a),
                  f"No genuine aperture at cell {i},{k}")
            check(screen_ray(warp,z,dimA*k) and screen_ray(weft,z_at(f),a),
                  f"Missing welded wire family around cell {i},{k}")
            ar=[screen_ray(warp,z,dimA*(k+.05+.90*u/24)) for u in range(25)]
            wr=[screen_ray(weft,z_at(f+(.05+.90*u/24)/NH),a) for u in range(25)]
            tp=dimA*baseform(z)[0]
            tangential.append(open_span(ar,.90*tp))
            along.append(open_span(wr,.90*pitch))
            local_pitch_checks.append(tangential[-1]/(tp-2*WIRE))
            rays+=54
    check(min(local_pitch_checks)>.68 and max(local_pitch_checks)<1.18 and
          max(tangential)<1.65 and min(along)>.96 and max(along)<1.32,
          f"Actual apertures must be fine and open: warp {min(tangential),max(tangential)}, hoop {min(along),max(along)}")
    return dict(dimensions_mm=[round(x,3) for x in dims],meshes=m,crown_finger_gap_mm=round(free,3),
                min_plate_diameter_clear_up_to_54mm=round(2*min(deck),3),
                full_table_contact_max_error_mm=round(max(map(abs,floor)),5),
                geometric_wire_diameter_mm=2*WIRE,angular_warp_pitch_max_mm=round(dimA*max(r for z,r in FORM),4),
                arcwise_weft_pitch_mm=round(pitch,4),
                aperture_polled_ray_count=rays,
                sampled_tangential_slot_open_mm=[round(min(tangential),4),round(max(tangential),4)],
                sampled_meridional_slot_open_mm=[round(min(along),4),round(max(along),4)],
                limitations="Actual apertures and clearances in the editable meshes; no species-exclusion, food safety, weld strength or material compliance claim.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h115-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H115 QA",json.dumps(qa),flush=True)
    return sc,qa

def use_props():
    plate=[(28,3),(56,3),(58,1.2),(65,0),(70,0),(72,1.04),(82,2.5),
           (96,4.8),(113,8.1),(128,14.4),(132,17.8),(131,19.9),(127,20.14),
           (116,16),(100,10),(83,8),(0,8)]
    plate=[(0,3)]+plate
    m=Mesh(); m.knit(disk_rows(plate,n=112),False,2)
    m.build("Temporary witness stoneware serving plate",plain("Temporary almond plate",(.56,.453,.311),.47))
    for x,y,r in ((-.037,-.026,.024),(.015,-.046,.021),(.056,-.015,.023),
                  (-.031,.026,.026),(.031,.023,.025)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=16,radius=r,location=(x,y,r+.008))
        ob=bpy.context.object
        ob.scale=(1.,.92,.92)
        ob.data.materials.append(plain("Temporary massing fruit",(.541,.237,.087),.51))
        for p in ob.data.polygons:
            p.use_smooth=True

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        use_props()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary almond-green plaster",(.341,.355,.275),.84))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.57,.56,.60,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.38
    scene.world=world
    aimz=.047 if view=="detail" else .075
    for loc,power,sx,sy,tint in (
        ((-.43,-.48,.64),141,.59,.40,(1,.957,.886)),
        ((.43,.35,.41),94,.46,.26,(.83,.924,1.)),
        ((.15,-.42,.23),38,.30,.28,(1,.95,.90))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,aimz))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.080),(.305,-.485,.249),.429),
        "detail": ((.096,-.123,.038),(.117,-.174,.054),.104),
        "use": ((0,0,.075),(.270,-.478,.255),.437),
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
    scene.view_settings.exposure=-.27
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h115-render-",dir=out) as tmpdir:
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
    print("H115 PNG SAVED",dest,flush=True)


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
