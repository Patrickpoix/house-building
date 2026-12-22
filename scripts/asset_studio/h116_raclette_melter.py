"""H116 - "Juniper Ember": tabletop swing-out quarter-wheel raclette.
Original domestic serving appliance: soft fired-clay metallic housing,
low drip saucer, offset cantilever, walnut controls and a real finite
swivel cradle. Exterior display model with a recessed cosmetic reflector;
no electrical system, energy simulation, accessories or branding exported.
Use/photo references only: https://www.ttmsa.ch/en/online-shop/ttm/party-13
https://www.boska.com/en/collections/tools-for-cheese/products/raclette-quattro-black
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
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ASSET="H116"
PX,PY=78.,6.
CX,CY=-29.,-7.
F=[(x,y) for x in (-140,140) for y in (-83,83)]
BASE=[(162,106,23,6),(167,109,26,7.2),(170,112,28,9.7),(172,114,29,13),
      (172,114,29,18.8),(170,112,27.7,21.4),(167,109.7,26,22.7),
      (164,107,25,23)]
TRAY=[(98,72,20,23),(102,76,22,23.7),(106,79.0,24,25.18),
      (107,80,25,28.6),(106.3,79.3,24.8,30.43),(105.05,78.05,24,30.96),
      (101.8,75,22.2,31),(99.35,72.5,21,30.18),(96.5,69.8,20,27.1),
      (93.5,66.8,18.2,26.18),(90.3,63.5,17,26.10)]
HOOD=[(107,59.0,18,229),(107.0,59.,18,225.8),(108.6,60.6,17.5,220.5),
      (110.6,62.7,18.7,219.4),(115,67.2,20.6,219),
      (120.4,73.1,22,219),(122,75.3,24,220.32),(123,77,25,222.8),
      (123,77,25,240.3),(122.33,76.16,24.4,244.8),
      (119.97,73.27,23.3,248.95),(115.7,69.0,22.5,251.5),
      (110.7,64.3,20.2,253),(107.8,61.3,19.5,253.2)]
PAN=[(68,48,19,92),(72.8,50.2,20.8,92.6),(75.4,52.2,22,94.4),
     (77,53,22.7,97),(77.8,53.5,23.5,103.8),(77.2,52.9,23.3,106.4),
     (76.1,51.9,22.2,107),(73.8,49.6,21.7,107),(72.3,48.1,21,105.6),
     (71.0,46.43,20.7,101.43),(68.7,44.3,18.8,97.1),(65.88,41.91,17,96.3),
     (59.1,38.3,16,96.22)]
FEET=[(10.3,8.7,4.1,0),(11.7,9.9,4.8,.36),(12.3,10.6,5.2,1.27),
      (12.4,10.6,5.2,4.5),(11.8,9.9,4.7,5.45),(10.9,9.1,4.2,6)]
PIVOT=[(0,23),(20.2,23),(22.1,23.8),(23.2,25.7),(23.2,31),(21.4,37),
       (19.4,46),(18.9,65),(18.68,76.6),(18.27,78.55),(17.2,79.88),
       (12.45,79.88),(11.78,80.62),(11.78,94.08),(11.70,94.98),
       (11.38,95.61),(10.68,95.94),(0,96)]
MOVING=("Arm","Cradle","Grip")

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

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
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    fog=.53*np.cos(t*(2*x+y))+.32*np.sin(t*(4*x-3*y))+.14*np.cos(t*(7*x+4*y))
    sand=.41*np.cos(t*(111*x+79*y))+.33*np.sin(t*(187*x-151*y))+.24*np.cos(t*(199*x+233*y))
    pit=(.5+.5*np.sin(t*(219*x+164*y)))**15
    clay=material(out,"H116 soft powder-coated paprika",np.array((.488,.173,.110),dtype=np.float32)*
                  (1+(.065*fog+.067*sand-.066*pit)[...,None]),.49+.043*fog+.038*sand,
                  .020*(.25*sand-.32*pit),325.)
    clay.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.13
    brush=.49*np.sin(t*(.73*x+y*229))+.35*np.sin(t*(.8*x+y*148))
    steel=material(out,"H116 warm pearl brushed stainless",np.array((.556,.508,.432),dtype=np.float32)*
                   (1+(.054*sand+.063*brush)[...,None]),.35+.044*brush+.034*fog,
                   .009*(.30*brush+.18*sand),280.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.77
    grain=.31*np.cos(t*(4*x-5*y))+.61*np.sin(t*(x*1.1+y*64+.41*np.sin(t*(x*1.4+y*2.1))))
    knot=(.5+.5*np.cos(t*(x*2.6+y*140+.23*np.sin(t*x*2))))**14
    wood=material(out,"H116 hand-oiled walnut controls",np.array((.298,.132,.060),dtype=np.float32)*
                  (1+(.115*grain-.09*knot+.051*fog)[...,None]),.407+.051*fog+.048*knot,
                  .016*(.32*grain-.30*knot),75.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.12
    dark=plain("H116 charcoal unlit trims",(.062,.052,.045),.54)
    return clay,steel,wood,dark

def rr(a,b,r,steps=9):
    out=[]
    for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(steps):
            t=(i+j/(steps-1))*math.pi/2
            out.append((x+r*math.cos(t),y+r*math.sin(t)))
    return out

def trays(P,cx=0,cy=0):
    return [[(x+cx,y+cy,z) for x,y in rr(a,b,r)] for a,b,r,z in P]

def roundz(P,cx,cy,N=112):
    return [[(cx+r*math.cos(t),cy+r*math.sin(t),z) for t in (i*math.tau/N for i in range(N))]
            if r else [(cx,cy,z)] for r,z in P]

class Mesh:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.flat=set()
    def add(self,rows,closed=False):
        rings=[]
        n=max(map(len,rows))
        for row in rows:
            off=len(self.v)
            rings.append(list(range(off,off+len(row))))
            self.v.extend(row)
        for j in range(len(rows) if closed else len(rows)-1):
            a,b=rings[j],rings[(j+1)%len(rows)]
            isflat=max(v[2] for v in rows[j])-min(v[2] for v in rows[j])<1e-7 and all(
                abs(v[2]-rows[j][0][2])<1e-7 for v in rows[(j+1)%len(rows)])
            for i in range(n):
                g=(i+1)%n
                if isflat:self.flat.add(len(self.f))
                if len(a)==1:self.f.append((a[0],b[g],b[i]))
                elif len(b)==1:self.f.append((a[i],a[g],b[0]))
                else:self.f.append((a[i],a[g],b[g],b[i]))
        for ring in (rings[0][::-1],rings[-1]) if not closed else ():
            if len(ring)>1:
                self.flat.add(len(self.f))
                self.f.append(tuple(ring))
    def put(self,name,material,orient="plan",factor=0):
        me=bpy.data.meshes.new(name)
        v=[(x*.001,y*.001,z*.001) for x,y,z in self.v]
        me.from_pydata(v,[],self.f)
        check(not me.validate(),name+" malformed")
        me.update()
        me.materials.append(material)
        uv=me.uv_layers.new(name="Continuous fixture finish")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                x,y,z=v[me.loops[i].vertex_index]
                if orient=="side":
                    uv.data[i].uv=(.5+(z-.13)/.29,.5+((x-.104)*.66+(y-.06)*.53)/.12)
                elif orient=="wood":
                    uv.data[i].uv=(.5+1.12*(y+factor)/.11,.5+.33*(z+x)/.09)
                else:
                    uv.data[i].uv=(.5+x/.361,.5+y/.251)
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

def put(role,rows,m,orient="plan",closed=False):
    v=Mesh()
    v.add(rows,closed)
    return v.put("H116 "+role,m,orient)

def tower():
    # Rounded rectangular extrusion along a swept post; cap lives inside the housing.
    yza=[(82,23,17.5,9),(82,24,18.5,10),(82,28,19,10),(82,61,19,10),(82,90,18.3,9.9),
         (82,144,16.4,9.25),(82,183,16.2,9.25),(81.9,202,16.1,9.25),
         (81.14,213.4,16.1,9.25),(79.35,222.38,16.12,9.25),(75.43,230.14,16.35,9.27),
         (69.00,236.50,16.54,9.4),(61.49,240.54,16.4,9.4),
         (53,242.82,16.2,9.25),(44.63,243.25,15.93,8.8),(40.3,243.28,15.2,8.3)]
    r=[]
    for i,(y,z,a,b) in enumerate(yza):
        v=yza[max(0,i-1)];w=yza[min(i+1,len(yza)-1)]
        d,e=w[0]-v[0],w[1]-v[1]
        L=math.hypot(d,e)
        r.append([(103+u,y+q*e/L,z-q*d/L) for u,q in rr(a,b,4.2,7)])
    return r

def capsule_radius(t):
    L=math.hypot(CX-PX,CY-PY)
    cx,cy=(CX-PX)/L,(CY-PY)/L
    x,y=math.cos(t),math.sin(t)
    def inside(r):
        w=max(0,min(L,r*(x*cx+y*cy)))
        return math.hypot(r*x-w*cx,r*y-w*cy)<=20.5
    a,b=0.,150.
    for i in range(30):
        q=(a+b)/2
        if inside(q):a=q
        else:b=q
    return .5*(a+b)

def arm():
    r=[(12.38,80),(12.23,80.45),(12.23,91.45),(12.4,92),
       ("flange",92),("wall",90.7),("wall",81.05),("flange",80)]
    angles=[i*math.tau/288 for i in range(288)]
    outer=[capsule_radius(t) for t in angles]
    return [[(PX+d*math.cos(t),PY+d*math.sin(t),z)
             for t,R in zip(angles,outer)
             for d in (R-.86 if v=="flange" else R if v=="wall" else v,)]
            for v,z in r]

def horizontal(P,cx,cz,N=96):
    return [[(cx+r*(1+.012*math.cos(28*t))*math.cos(t),y,cz+r*(1+.012*math.cos(28*t))*math.sin(t))
             for t in (i*math.tau/N for i in range(N))]
            if r else [(cx,y,cz)] for r,y in P]

def grip_rows():
    r=[(0,-52),(5.31,-52),(6.20,-53.3),(7.30,-54.7),(8.83,-56.9),(9.91,-60.87),
       (10.44,-68.8),(10.33,-74.3),(9.6,-80.2),(8.15,-84.15),(6.2,-86.89),
       (3,-88.05),(0,-88.24)]
    return horizontal(r,CX,98.5)

def dial_rows():
    r=[(0,73),(13.7,73),(15.1,71.6),(16.5,68.84),(16.51,61),(15.88,59.53),
       (14.1,58.55),(11.3,58.15),(0,58.15)]
    return horizontal(r,103,75.3)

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
    cast,steel,wood,trim=finish(root,out)
    put("Base | rounded enameled plinth",trays(BASE),cast)
    v=Mesh()
    for x,y in F:v.add(trays(FEET,x,y))
    v.put("H116 Feet | four charcoal pads",trim)
    put("Drip | pressed steel catch",trays(TRAY,-55,-13),steel)
    put("Column | rounded cantilever",tower(),cast,"side")
    put("Hood | curved retro enclosure",trays(HOOD,0,-19),cast)
    v=Mesh()
    v.add(trays([(103.1,54.5,16,226.4),(105.2,56.5,17,227.2),
                 (105.56,56.82,17.3,228.7),(104.9,56.2,16.8,229)],0,-19))
    for y in (-49,-34,-19,-4,11):
        # Display-only reflector flutes: no electrical system or heat source.
        v.add(trays([(90,2.7,2.2,224.8),(92,3.1,2.6,225.4),
                     (92.10,3.2,2.6,226.4)],0,y))
    v.put("H116 Reflector | inert cosmetic insert",trim)
    put("Pivot | fixed shoulder",roundz(PIVOT,PX,PY),steel)
    ob=put("Arm | capsule swivel carrier",arm(),steel,closed=True)
    axis=Vector((PX*.001,PY*.001,0))
    ob.data.transform(Matrix.Translation(-axis))
    ob.location=axis
    ob["Pose axis world mm"]=[PX,PY]
    ob["Displayed yaw range"]="0 degrees under the hood; swing +90 degrees to the serving side."
    bpy.context.view_layer.update()
    cradle=put("Cradle | pressed quarter-wedge seat",trays(PAN,CX,CY),steel)
    grip=put("Grip | walnut serving pull",grip_rows(),wood,"wood")
    for child in (cradle,grip):
        child.parent=ob
        child.matrix_parent_inverse=ob.matrix_world.inverted()
    bpy.context.view_layer.update()
    put("Dial | walnut display control",dial_rows(),wood,"wood")
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H116 built; reopen both to verify cradle and fixed parts",flush=True)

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
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded materials")
        tex=[m for m in doc["materials"] if "unlit trims" not in m["name"]]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
              for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual glTF maps")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==11 and all(ob.type=="MESH" for ob in sc.objects),
          "Only eleven intended independently editable meshes")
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

def rotate_xy(x,y,a):
    X,Y=x-PX,y-PY
    c,s=math.cos(a),math.sin(a)
    return PX+X*c-Y*s,PY+X*s+Y*c

def posed_polygon_tree(ob,yaw):
    M=ob.matrix_world
    w=[]
    for v in ob.data.vertices:
        q=M@v.co
        x,y=rotate_xy(q.x*1000,q.y*1000,yaw)
        w.append(Vector((x*.001,y*.001,q.z)))
    return BVHTree.FromPolygons(w,[tuple(f.vertices) for f in ob.data.polygons],all_triangles=False)

def pose_fit(sc):
    fixed=("Base","Drip","Column","Pivot","Hood","Reflector","Dial")
    stationary=[(name,posed_polygon_tree(part(sc,name),0)) for name in fixed]
    angles=list(range(0,91,10))
    for phi in angles:
        yaw=math.radians(phi)
        for name in MOVING:
            S=posed_polygon_tree(part(sc,name),yaw)
            for static,F in stationary:
                check(not S.overlap(F),f"{name} strikes {static} at {phi} degrees")
    return angles

def fit(sc):
    roles=("Base","Feet","Drip","Column","Hood","Reflector","Pivot","Arm","Cradle","Grip","Dial")
    G={k:surface(part(sc,k)) for k in roles}
    base,feet,drip,col,hood,insert,pivot,arm,cradle,handle,dial=[G[k][0] for k in roles]
    stat={k:v[1] for k,v in G.items()}
    view_dims=[max(s["hi_mm"][i] for s in stat.values())-min(s["lo_mm"][i] for s in stat.values()) for i in range(3)]
    check(all(abs(a-b)<.025 for a,b in zip(view_dims,(344,228,253.2))),f"Domestic footprint and height {view_dims}")
    check(all(v["bodies"]==(4 if k=="Feet" else 6 if k=="Reflector" else 1) for k,v in stat.items()),
          "Component and closed sub-shell counts")
    resting=[-3+hit(feet,x,y,-3,(0,0,1)) for a,b in F for x,y in ((a,b),(a+5,b),(a,b+5))]
    check(max(map(abs,resting))<.011,"Four coplanar table feet")
    feet_seats=[(5+hit(base,x,y,5,(0,0,1)))-(9-hit(feet,x,y,9,(0,0,-1))) for x,y in F]
    check(max(map(abs,feet_seats))<.015,"The base must rest on actual feet")
    topbase=30-hit(base,103,82,30,(0,0,-1))
    post=22+hit(col,103,82,22,(0,0,1))
    check(abs(topbase-post)<.012,"Column seat belongs on the base plinth")
    catch=34-hit(drip,-55,-13,34,(0,0,-1))
    catch_bottom=22+hit(drip,-55,-13,22,(0,0,1))
    check(26.05<catch<26.15 and abs(catch_bottom-23)<.013,
          "Real drip recess and supported underside")
    heel=81-hit(pivot,PX-16.7,PY,81,(0,0,-1))
    # This same eye has a coaxial through-hole. Seat probe
    # starts above the shoulder and below the moving arm.
    skim=79.94+hit(arm,PX-16.7,PY,79.94,(0,0,1))
    thrust=skim-heel
    check(.105<thrust<.14,f"Axial running clearance of the shoulder {thrust}")
    R=[i*math.tau/48 for i in range(48)]
    gaps=[hit(arm,PX,PY,85,(*polar(1,a),0))-hit(pivot,PX,PY,85,(*polar(1,a),0))
          for a in R]
    check(min(gaps)>.43 and max(gaps)<.46,"True through-hole and fixed swivel spindle fit")
    support_error=[]
    for x in (-38,-30,-22):
        for y in (-14,-7,1):
            arm_top=95-hit(arm,x,y,95,(0,0,-1))
            dish_floor=91+hit(cradle,x,y,91,(0,0,1))
            support_error.append(dish_floor-arm_top)
    check(max(map(abs,support_error))<.014,"Cradle seats onto actual arm surface")
    pan=112-hit(cradle,CX,CY,112,(0,0,-1))
    edge=112-hit(cradle,CX+74.8,CY,112,(0,0,-1))
    reflector=210+hit(insert,0,-19,210,(0,0,1))
    check(96.17<pan<96.27 and 10.6<edge-pan<10.9,"True hollow retaining cradle")
    model_witness_h=72.
    loaded_clearance=reflector-pan-model_witness_h
    check(54<loaded_clearance<59,"Witness wedge clears the cosmetic overhead reflector")
    yaws=pose_fit(sc)
    a=part(sc,"Arm")
    check(all(part(sc,k).parent==a for k in ("Cradle","Grip")) and
          abs(a.matrix_world.translation.x*1000-PX)<.016 and
          abs(a.matrix_world.translation.y*1000-PY)<.016,
          "Editable pivot hierarchy and true Z rotation axis survive reopen")
    return dict(dimensions_mm=[round(v,3) for v in view_dims],meshes=stat,
                drivetrain="Geometrically tested rigid cradle pivot, no power source or electrical components.",
                base_max_foot_seat_error_mm=round(max(map(abs,feet_seats)),4),
                max_cradle_seat_error_mm=round(max(map(abs,support_error)),4),
                drip_depth_mm=round(31.-catch,4),cradle_depth_mm=round(edge-pan,4),
                pivot_axial_running_gap_mm=round(thrust,4),pivot_radial_gap_range_mm=[
                round(min(gaps),4),round(max(gaps),4)],static_witness_height_mm=model_witness_h,
                witness_overhead_clearance_mm=round(loaded_clearance,3),
                collision_free_yaws_degrees=yaws,
                limitations="Static rigid interference and display geometry only; no load, temperature, wiring, appliance safety or food-contact claim.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h116-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H116 QA",json.dumps(qa),flush=True)
    return sc,qa

def witness(angle):
    # A plain unbranded quarter-wheel massing witness, absent from exports.
    x0,y0=CX-41,CY-28
    def ring(a,b,z):
        shape=[(x0,y0,z)]
        shape += [(x0+a*math.cos(t),y0+b*math.sin(t),z)
                  for t in (i*math.pi/2/35 for i in range(36))]
        return [(*rotate_xy(x,y,angle),z) for x,y,z in shape]
    rind=Mesh()
    rind.add([ring(a,b,z) for a,b,z in [(81,61,96.22),(83,63,96.7),
             (84,64,98.2),(84.15,64.15,101.3),(83.5,63.5,102.1)]])
    rind.put("Temporary quarter wheel rind",plain("Temporary russet rind",(.65,.296,.087),.57))
    curd=Mesh()
    curd.add([ring(a,b,z) for a,b,z in [(83.5,63.5,102.1),(84,64,110.5),(83,63,159.8),
              (82,62,165.8),(81.4,61.4,168),(79.9,59.9,168.22)]])
    curd.put("Temporary quarter wheel paste",plain("Temporary creamy placeholder",(.641,.48,.247),.45))

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        t=math.radians(80)
        part(scene,"Arm").rotation_euler.z+=t
        bpy.context.view_layer.update()
        witness(t)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary pale warm sage stage",(.209,.250,.231),.81))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.47,.49,.50,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.27
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.38,-.43,.55),138,.69,.44,(1,.959,.860)),
        ((.44,.32,.48),109,.53,.31,(.88,.943,1)),
        ((.31,-.41,.26),42,.35,.31,(1,.967,.918))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.119))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,-.014,.124),(-.358,-.525,.275),.471),
        "detail": ((.018,-.069,.125),(.264,-.531,.311),.500),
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
    scene.view_settings.exposure=-.29
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h116-render-",dir=out) as tmpdir:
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
    print("H116 PNG SAVED",dest,flush=True)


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
