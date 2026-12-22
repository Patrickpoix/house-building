"""H123 - "Sunroom Slice": a tabletop wire slicer for peeled boiled eggs.
Original rose casting with cleaning access through
the real cradle slots, ten support ribs, nine tensioned steel wires,
an offset pinned lift frame and warm grip touch. No blades or contents.
Photo/scale references only:
https://www.westmark.de/en-us/egg-slicer-duplex-10202260
https://www.westmark.de/en-us/egg-slicer-justus-10402260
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
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

ASSET="H123"
YH=58.70
ZH=21.30
W=[(i-4)*5.55 for i in range(9)]
WR=.242
WZ=8.15
F=[(x,y) for x in (-25.5,25.5) for y in (-55.,49.)]
PIN_X=(-20.7,20.7)
BASE=[(34.8,66.8,14.2,2.05),(36.3,68.0,15.2,2.05),(37.50,69.17,16.11,2.48),
      (38.12,69.74,16.52,3.23),(38.5,70,16.91,4.45),(38.5,70,16.9,8.77),
      (38.14,69.6,16.35,11.92),(37.46,69.03,15.85,13.48),
      (36.60,68.02,15.20,14.45),(35.52,66.93,14.05,14.70),
      (33.11,48.03,9.30,14.70),(32.76,47.37,9.30,14.20),
      (32.51,47.04,9.08,13.40),(32.41,46.97,8.90,11.74),
      (32.40,46.91,8.35,5.34),(32.10,46.59,7.91,4.62),(31.60,46.25,7.55,4.30)]
FOOT=[(7.22,5.26,2.34,0),(8.02,6.04,2.7,.22),(8.55,6.46,2.91,.77),
      (8.60,6.52,2.98,1.58),(8.23,6.21,2.72,2.05)]
FRAME=[(35.21,60.80,15.18,18.50),(36.18,61.81,15.64,18.82),
       (36.68,62.23,16.17,19.56),(36.74,62.29,16.26,22.48),
       (36.42,62.02,16.0,23.43),(35.68,61.33,15.52,24.05),
       (33.88,59.46,14.35,24.20),(31.40,51.52,11.97,24.20),
       (30.86,50.94,11.65,23.72),(30.57,50.60,11.34,22.96),
       (30.57,50.60,11.34,19.64),(30.87,50.96,11.57,19.0),(31.48,51.59,12.01,18.50)]
THUMB=[(15.72,5.43,3.12,24.20),(17.19,6.06,3.84,24.50),(18.45,6.40,4.22,25.51),
       (18.81,6.72,4.31,26.70),(18.89,6.76,4.31,27.55),(18.74,6.56,4.26,28.25),
       (17.76,5.74,3.66,28.98),(16.58,4.43,3.41,29.20)]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(p,t):
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(t)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=(*rgb,1)
    bs.inputs["Roughness"].default_value=rough
    return m

def textures(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    v=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=v[None,:],v[:,None]
    t=math.tau
    fog=.39*np.cos(t*(3.75*x+6.21*y))+.32*np.sin(t*(9*x-2.8*y))+.18*np.cos(t*(12*x+8*y))
    fine=.37*np.cos(t*(173*x+111*y))+.35*np.sin(t*(109*x-189*y))+.22*np.sin(t*(199*x+233*y))
    sand=(.5+.5*np.cos(t*(193*x-147*y)))**13
    cast=material(out,"H123 dull coral enamel color",np.array((.494,.182,.143),dtype=np.float32)*
                  (1+(.058*fog-.044*sand+.048*fine)[...,None]),.506+.049*fog+.036*fine,
                  .018*(.22*fine-.22*sand),145.)
    cast.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.12
    cradle=material(out,"H123 oat matte molded cradle",np.array((.593,.463,.333),dtype=np.float32)*
                     (1+(.037*fog+.029*fine-.037*sand)[...,None]),.558+.050*fog+.035*fine,
                     .012*(.24*fine-.20*sand),79.)
    trace=.53*np.sin(t*(1.16*x+171*y))+.28*np.cos(t*(2.16*x+229*y))
    sh=material(out,"H123 quiet mesh-frame brushing",np.array((.472,.391,.314),dtype=np.float32)*
                (1+(.073*trace+.060*fog)[...,None]),.352+.051*trace+.038*fog,
                .012*(.27*trace+.21*fine),136.)
    sh.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.76
    pad=plain("H123 teak-brown soft feet",(.101,.062,.043),.72)
    return cast,cradle,sh,pad

def rounded(a,b,r,n=11):
    P=[]
    for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(n):
            t=(i+j/(n-1))*math.pi/2
            P.append((x+r*math.cos(t),y+r*math.sin(t)))
    return P

def tray(P,cx=0.,cy=0.):
    return [[(x+cx,y+cy,z) for x,y in rounded(a,b,r)] for a,b,r,z in P]

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
    def add(self,rows,close=False):
        rings=[]
        n=max(map(len,rows))
        for row in rows:
            j=len(self.v)
            self.v.extend(row)
            rings.append(list(range(j,j+len(row))))
        for i in range(len(rows) if close else len(rows)-1):
            a,b=rings[i],rings[(i+1)%len(rows)]
            for j in range(n):
                k=(j+1)%n
                if len(a)==1:f=(a[0],b[k],b[j])
                elif len(b)==1:f=(a[j],a[k],b[0])
                else:f=(a[j],a[k],b[k],b[j])
                self.f.append(f)
        if not close:
            for ring in (rings[0][::-1],rings[-1]):
                if len(ring)>1:
                    self.flat.add(len(self.f))
                    self.f.append(tuple(ring))
    def put(self,role,m):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(w*.001 for w in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" indexing")
        me.update()
        me.materials.append(m)
        uv=me.uv_layers.new(name="Cylindrical-wire and molded-surface chart")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for j in p.loop_indices:
                x,y,z=V[me.loops[j].vertex_index]
                uv.data[j].uv=(.50+(x+.11*z)/.091,.50+(y+.33*z)/.164)
        bm=bmesh.new()
        try:
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.to_mesh(me)
        finally:
            bm.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

def addpart(role,rows,m,closed=False):
    r=Mesh();r.add(rows,closed)
    return r.put(role,m)

def crest(x,y):
    z=32.24-21.62*math.sqrt(max(.05,1-(x/23.20)**2-((y+4)/30.7)**2))
    hi=21.45
    # Soft minimum leaves no hidden sharp crease when the outer ribs rise.
    return .5*(z+hi-math.sqrt((z-hi)**2+1.35))

def rib(a,b):
    rows=[]
    for j in range(45):
        y=-38.2+70.7*j/44
        low=4.3
        cross=[(a,low+.46),(a+.28,low+.12),(a+.60,low),(b-.60,low),
               (b-.28,low+.12),(b,low+.46)]
        for i in range(8):
            t=i/7
            x=b+(a-b)*t
            relief=.42*((abs(t-.5)*2)**7)+.50*math.exp(-min(j,44-j)*1.15)
            cross.append((x,crest(x,y)-relief))
        rows.append([(x,y,z) for x,z in cross])
    return rows

def cradle_grid():
    A=[-28.7]+[p+.85 for p in W]
    B=[p-.85 for p in W]+[28.7]
    return [rib(a,b) for a,b in zip(A,B)]

def swept_bearing(p,c):
    return [[(c+x,YH+r*math.cos(t),ZH+r*math.sin(t)) for t in (i*math.tau/84 for i in range(84))]
            if r else [(c+x,YH,ZH)] for x,r in p]

def bore(a,b):
    return [(a,1.97),(a+.26,1.785),(b-.26,1.785),(b,1.97),
            (b,4.25),(b-.38,4.71),(a+.38,4.71),(a,4.25)]

def narrow_link(cx,span,zs):
    return [[(cx+x,y+YH,z if zs else z-4.75) for x,y in rounded(span+e,4.1+e,2.2+e,7)]
            for z,e in ((17.9,0),(18.3,.22),(20.6,.28),(22,.12))]

def lift_bridge(front):
    # Built-in underside wire anchor bars with an angled rise to the lift frame.
    P=[(-45.3,7.14),(-43.9,7.16),(-43.2,8.17),(-43.55,10.17),(-45.07,11.32),
       (-47.42,14.88),(-48.14,16.52),(-51.65,18.40),(-57.68,19.77),(-61.65,20.72),(-63.37,21.1),
       (-64.27,20.63),(-64.14,19.66),(-62.48,18.34),(-57.20,16.82),
       (-53.14,16.26),(-49.08,15.32),(-48.42,12.20),(-46.44,7.70)]
    if not front:
        P=[(40.0,7.16),(41.53,7.18),(42.49,8.17),(42.50,10.90),(43.35,14.40),
           (45.08,16.37),(46.90,17.59),(48.92,19.18),(48.95,20.22),
           (47.93,20.65),(44.54,19.06),(42.41,17.62),(41.32,14.66),(40.,11.76),(39.58,8.74)]
    return [[(x,y,z) for y,z in P] for x in (-25.24,-24.3,24.3,25.24)]

def wire_tube(x):
    N=32
    return [[(x+WR*math.cos(t),y,WZ+WR*math.sin(t)) for t in (i*math.tau/N for i in range(N))]
             for y in (-44.92,-44.25,39.96,40.91)]

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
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
    coral,oat,steel,brown=textures(root,out)
    addpart("Base | rose casting with recessed pan",tray(BASE,0,-3),coral)
    v=Mesh()
    for x,y in F:v.add(tray(FOOT,x,y))
    v.put("Feet | four grip pads",brown)
    v=Mesh()
    for row in cradle_grid():v.add(row)
    v.put("Cradle | ten boiled-egg support ribs",oat)
    frame=addpart("Frame | articulated brushed ring",tray(FRAME,0,-10),steel,True)
    tab=addpart("Thumb | warm lift tab",tray(THUMB,0,-62.1),coral)
    v=Mesh()
    for b in (False,True):v.add(lift_bridge(b))
    bridge=v.put("Anchors | joined underframe wire bars",steel)
    v=Mesh()
    for x in W:v.add(wire_tube(x))
    wires=v.put("Wires | nine separate tension wires",steel)
    v=Mesh()
    for c in PIN_X:
        for s,a,b in ((-1,-11.4,-4.1),(1,4.1,11.4)):
            v.add(swept_bearing(bore(a,b),c),True)
            v.add(narrow_link(c+s*7.7,3.15,False))
    v.put("Fixed hinges | dual base leaves",steel)
    v=Mesh()
    for c in PIN_X:
        v.add(swept_bearing(bore(-3.8,3.8),c),True)
        v.add([[(c+x,YH+dy,20.07+z) for x,z in rounded(3.12,1.64,1.02,7)] for dy in (-10.30,-7.42,-4.70,-3.30)])
    upper=v.put("Moving hinges | central lift sleeves",steel)
    v=Mesh()
    for c in PIN_X:
        v.add(swept_bearing([(-12.57,0),(-12.57,2.39),(-12.20,2.70),(-11.60,2.53),
                  (-11.56,1.65),(11.56,1.65),(11.60,2.53),(12.20,2.70),(12.57,2.39),(12.57,0)],c))
    v.put("Pins | two flush hinge rivets",steel)
    P=Vector((0,YH*.001,ZH*.001))
    frame.data.transform(Matrix.Translation(-P))
    frame.location=P
    bpy.context.view_layer.update()
    for b in (tab,bridge,wires,upper):
        b.parent=frame
        b.matrix_parent_inverse=frame.matrix_world.inverted()
    frame["Use"]="Rotate local X in negative direction; wires/anchors and thumb pad follow."
    bpy.context.view_layer.update()
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H123 built; verify real wire clearance in both formats",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed 2K molded and steel-finish maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==4 and len(doc["nodes"])==10 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product and embedded PBR")
        tex=[m for m in doc["materials"] if "soft feet" not in m["name"]]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Metal/coral/oat GLB map slots")
        preset={("Cube","MESH"),("Light","LIGHT"),("Camera","CAMERA")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected clean product verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==10 and all(o.type=="MESH" for o in sc.objects),"Only ten intended model meshes")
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

def pose(angle):
    p=Vector((0,YH*.001,ZH*.001))
    return Matrix.Translation(p)@Matrix.Rotation(math.radians(angle),4,"X")@Matrix.Translation(-p)

def transformed(ob,A):
    R=A@ob.matrix_world
    return BVHTree.FromPolygons([R@v.co for v in ob.data.vertices],
                                [tuple(f.vertices) for f in ob.data.polygons],all_triangles=False)

def fit(sc):
    roles=("Base","Feet","Cradle","Frame","Thumb","Anchors","Wires","Fixed hinges","Moving hinges","Pins")
    objs={k:part(sc,k) for k in roles}
    G={k:surface(n) for k,n in objs.items()}
    base,foot,cradle,frame,thumb,wirebars,wire,fl,ml,pin=[G[k][0] for k in roles]
    stat={k:v[1] for k,v in G.items()}
    dims=[max(m["hi_mm"][i] for m in stat.values())-min(m["lo_mm"][i] for m in stat.values()) for i in range(3)]
    check(all(abs(a-b)<.018 for a,b in zip(dims,(77,140,29.2))),f"Egg slicer dimensions {dims}")
    counts=(1,4,10,1,1,2,9,8,4,2)
    check(all(stat[k]["bodies"]==n for k,n in zip(roles,counts)),"Closed ribs, anchors, wires and hinge components")
    for x,y in F:
        test=-2+hit(foot,x,y,-2,(0,0,1))
        seat=(1.7+hit(base,x,y,1.7,(0,0,1)))-(3-hit(foot,x,y,3,(0,0,-1)))
        check(abs(test)<.014 and abs(seat)<.021,"Four feet both touching table and seating beneath base")
    seat2=[]
    for x in (-25.25,-19.425,-13.875,2.775,13.875,19.425,25.25):
        for y in (-26.0,-10.0,6.0,23.0):
            seat2.append((4.00+hit(cradle,x,y,4.0,(0,0,1)))-(5.3-hit(base,x,y,5.3,(0,0,-1))))
    check(max(map(abs,seat2))<.025,"Each molded support rib sits on the recessed base floor")
    centre=24-hit(cradle,2.88,-4.,24,(0,0,-1))
    higher=24-hit(cradle,2.88,-34.,24,(0,0,-1))
    check(10.65<centre<10.92 and higher-centre>9.4,"Actual bowl-like cradle retains the egg lengthwise")
    clearwidth=[]; wires=[]
    for x in W:
        for y in (-33,-21,-9,5,16,29):
            u=hit(cradle,x,y,8.35,(1,0,0))
            d=hit(cradle,x,y,8.35,(-1,0,0))
            v=-2+hit(wire,x,y,-2,(0,0,1))
            h=11-hit(wire,x,y,11,(0,0,-1))
            clearwidth.append(u+d)
            wires.append(h-v)
            check((u+d)-(h-v)>1.20,"Receiver channel gives real clearance on both sides of the wire")
    check(all(1.69<q<1.72 for q in clearwidth) and all(.479<q<.488 for q in wires),
          "Nine actual wires match nine real receiver channels")
    carry=[]
    for x in PIN_X:
        r=[]
        for h,k in ((x-7.4,fl),(x,ml),(x+7.4,fl)):
            for i in range(48):
                t=math.tau*i/48
                u,v=polar(1,t)
                r.append(hit(k,h,YH,ZH,(0,u,v))-hit(pin,h,YH,ZH,(0,u,v)))
        carry+=r
    check(min(carry)>.130 and max(carry)<.140,f"True sleeve clearance {min(carry),max(carry)}")
    a=objs["Frame"]
    check(all(objs[k].parent==a for k in ("Thumb","Wires","Anchors","Moving hinges")) and
          max(abs(a.matrix_world.translation.y*1000-YH),abs(a.matrix_world.translation.z*1000-ZH))<.016,
          "Editable pivot hierarchy and real two-point hinge survive export")
    angles=(0,6,12,20,32,48,64,76)
    for q in angles:
        V=pose(-q)
        for role in ("Frame","Anchors","Wires","Thumb","Moving hinges"):
            R=transformed(objs[role],V)
            for target,fixed_surface in (("base",base),("egg cradle",cradle)):
                check(not R.overlap(fixed_surface),f"{role} collides with {target} at {q} degrees")
    return dict(dimensions_mm=[round(v,3) for v in dims],mesh_parts=stat,receiver_channels=len(W),
                wire_diameter_mm=round(sum(wires)/len(wires),4),wire_pitch_mm=5.55,
                actual_receiver_normal_clearance_mm=[round(min(clearwidth),4),round(max(clearwidth),4)],
                measured_egg_rest_low_z_mm=round(centre,4),
                distinct_wire_through_cradle_sections=len(wires),
                hinge_running_clearance_minmax_mm=[round(min(carry),4),round(max(carry),4)],
                motion_positions_degrees=list(angles),
                limitations="Display geometry, static wire/receiver and pose checks only; not appliance safety, slicing-force or food contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h123-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H123 QA",json.dumps(qa),flush=True)
    return sc,qa

def egg_witness():
    rows=[[(0,-32.4,30.96)]]
    for j in range(1,33):
        f=-1+2*j/33
        rx=20.83*math.sqrt(1-f*f)*(1-.102*f)
        rz=20.44*math.sqrt(1-f*f)*(1-.102*f)
        rows.append([(rx*math.cos(a),-4+28.4*f,30.96+rz*math.sin(a))
                     for a in (k*math.tau/112 for k in range(112))])
    rows.append([(0,24.4,30.96)])
    mat=plain("Temporary warm white boiled egg display witness",(.723,.662,.546),.41)
    sh=mat.node_tree.nodes["Principled BSDF"]
    sh.inputs["Subsurface Weight"].default_value=.038
    sh.inputs["Subsurface Scale"].default_value=.0014
    return addpart("Temporary peeled egg form",rows,mat)

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        part(scene,"Frame").rotation_euler.x-=math.radians(67)
        bpy.context.view_layer.update()
        egg_witness()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary blue sage-grey paper stage",(.141,.192,.189),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.50,.50,.471,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.26
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.132,-.122,.177),17,.197,.119,(1,.942,.847)),
        ((.154,.116,.178),15,.174,.137,(.89,.952,1)),
        ((.119,-.13,.082),3.9,.119,.080,(1,.957,.91))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.033))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.018),(.118,-.190,.155),.178),
        "detail": ((.004,.020,.055),(-.147,-.192,.124),.252),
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
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.13
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h123-render-",dir=out) as tmpdir:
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
    print("H123 PNG SAVED",dest,flush=True)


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
