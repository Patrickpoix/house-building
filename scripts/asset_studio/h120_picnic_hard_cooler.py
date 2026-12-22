"""H120 - "Fern Trail": passive hard-shell picnic cooler.
Original domestic picnic chest with continuous insulated-form walls,
a genuinely usable lined basin, gasket, outside-axis hinged lid,
separate front pull tabs, side grab loops and a padded base.
No powered cooling, foam simulation, packaging, food or trademarks.
Scale and general consumer use only:
https://www.yeti.com/coolers/hard-coolers/roadie/10033020000.html
https://www.igloocoolers.com/collections/hard-coolers/products/playmate-elite-16-qt-cooler
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|hinge.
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

ASSET="H120"
YH=158.2
ZH=301.8
PIVOTS=(-124.,124.)
FEET=[(x,y) for x in (-165,165) for y in (-99,99)]
CASE=[
 (194.0,128.0,27.0,5.4),(198,131,29.5,5.4),(200.8,133.7,31,6.3),(202.7,136,32.1,8.88),
 (204.0,137.54,33,13.1),(204.5,138.1,33.1,18.5),(204.80,138.2,33.1,28.),
 (205.4,139.28,33.3,51),(206.1,140.21,33.55,94),(207.30,141.31,34.1,142),
 (208.62,142.57,34.45,197),(210.11,144.25,34.7,238),(210.87,145.71,34.8,253),
 (211.04,146.19,34.9,267),(211.56,146.81,34.8,276.8),(213.23,148.43,34.8,281.1),
 (214.60,149.80,34.9,284.2),(214.62,149.82,35,286.03),(213.98,149.28,34.7,287.7),
 (212.92,148.15,33.8,289.34),(211.48,146.82,33.1,289.6),
 (191.13,127.92,26.44,289.6),(189.34,126.06,26.02,289.11),
 (187.80,124.56,25.7,287.79),(187.01,123.79,25.4,285.64),(186.86,123.6,25.2,280.88),
 (186.63,123.41,25,266),(186.22,122.75,24.8,235),
 (185.56,121.41,24.6,191),(184.56,120.05,24.4,141),(183.31,118.98,24.1,91),
 (181.91,118.2,24,58),(180.30,116.61,24.13,46),(177.99,114.71,24.34,40),
 (174.30,111.98,24.99,35),(170.59,108.86,26.40,32.79),(166.15,104.32,28.1,32.1)]
LID=[
 (191.44,128.00,25.66,293),(199.66,135.95,29.4,293),(207.21,143.72,32.4,293.05),
 (211.70,148.31,34.8,293.14),(214.61,150.90,35.9,293.90),
 (215.90,152.00,36.4,295.25),(216.5,152.6,36.4,297.75),(216.47,152.58,36.4,306.20),
 (215.90,151.97,36.1,311.71),(214.16,150.32,34.7,315.96),(211.11,147.48,33.4,318.80),
 (207.00,143.37,32.3,320.75),(201.77,138.24,30.56,321.67),(193.56,130.42,28.22,322.84),
 (185.90,123.13,26.55,324.43),(181.15,118.72,25.2,324.70)]
SEAL=[
 (197.70,134.43,28.1,289.6),(201.31,138.03,30.1,289.6),(202.18,138.94,30.63,290.06),
 (202.60,139.28,31.0,290.76),(202.38,139.04,30.9,292.42),
 (201.74,138.46,30.40,293),(197.36,134.03,27.9,293),(196.72,133.38,27.48,292.47),
 (196.35,133.03,27.44,291.42),(196.91,133.62,27.81,290.13)]
SOLE=[(16.4,12.5,7,0),(17.36,13.33,7.5,.29),(18.2,14.21,8.07,.96),
      (18.33,14.32,8.10,3.67),(17.64,13.56,7.71,5.04),(16.5,12.42,7,5.4)]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(p,t):
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(t)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    haze=.4*np.cos(t*(2*x+4*y))+.3*np.sin(t*(7*x-3*y))+.22*np.cos(t*(11*x-15*y))
    micro=.41*np.sin(t*(189*x+144*y))+.36*np.cos(t*(167*x-215*y))+.15*np.cos(t*(157*x+204*y))
    pr=(.5+.5*np.sin(t*(247*x+338*y)))**9
    def mat(name,col,r,scale,rel):
        return material(out,name,np.array(col,dtype=np.float32)*(1+(
            .058*haze+.041*micro-.032*pr)[...,None]),r+.032*haze+.032*micro,
            rel*(.19*haze+.36*micro-.11*pr),scale)
    sage=mat("H120 moulded fern sage",(.210,.333,.287),.515,430.,.028)
    liner=mat("H120 ivory inner liner",(.554,.502,.433),.423,391.,.022)
    lid=mat("H120 honey oat shell",(.602,.456,.315),.506,434.,.030)
    rust=mat("H120 warm brick latch pull",(.346,.132,.101),.589,64.,.016)
    dark=plain("H120 deep walnut structural trim",(.075,.062,.054),.545)
    pin=plain("H120 subdued nickel small fastener",(.395,.351,.286),.392)
    pin.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.77
    return sage,liner,lid,rust,dark,pin

def rounded(a,b,r,n=14):
    out=[]
    for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(n):
            t=(i+j/(n-1))*math.pi/2
            out.append((x+r*math.cos(t),y+r*math.sin(t)))
    return out

def trays(P,x=0,y=0):
    return [[(xx+x,yy+y,z) for xx,yy in rounded(a,b,r)] for a,b,r,z in P]

def bracket(a,b,r,ya,yb,cx,cz):
    return [[(cx+x,y,cz+z) for x,z in rounded(a-e,b-e,r-e,8)] for y,e in
            ((ya,.75),(ya+.7,.42),(ya+2.,0),(yb-1.7,0),(yb-.6,.36),(yb,.62))]

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.I=[];self.flat=set()
    def add(self,rows,close=False,mat_index=None):
        rings=[]
        for row in rows:
            s=len(self.v)
            self.v.extend(row)
            rings.append(list(range(s,len(self.v))))
        n=max(map(len,rows))
        for j in range(len(rows) if close else len(rows)-1):
            k=(j+1)%len(rows)
            a,b=rings[j],rings[k]
            z=rows[j][0][2]
            for i in range(n):
                h=(i+1)%n
                if len(a)==1:face=(a[0],b[h],b[i])
                elif len(b)==1:face=(a[i],a[h],b[0])
                else:face=(a[i],a[h],b[h],b[i])
                self.f.append(face)
                self.I.append(0 if mat_index is None else mat_index(j))
        if not close:
            for j,r in enumerate((rings[0][::-1],rings[-1])):
                if len(r)>1:
                    self.flat.add(len(self.f))
                    self.I.append(0 if mat_index is None else mat_index(0 if j==0 else len(rows)-1))
                    self.f.append(tuple(r))
    def put(self,name,materials):
        m=bpy.data.meshes.new(name)
        v=[(x*.001,y*.001,z*.001) for x,y,z in self.v]
        m.from_pydata(v,[],self.f)
        check(not m.validate(),name+" invalid topology")
        m.update()
        for mat in materials:m.materials.append(mat)
        uv=m.uv_layers.new(name="Molded surfaces and wrapping texture coordinates")
        for i,p in enumerate(m.polygons):
            p.material_index=self.I[i]
            p.use_smooth=i not in self.flat
            nx,ny,nz=map(abs,p.normal)
            for j in p.loop_indices:
                x,y,z=v[m.loops[j].vertex_index]
                if nz>.79:
                    u,w=.5+x/1.00,.5+y/.75
                elif ny>nx:
                    u,w=.5+x/1.00,.13+z/.621
                else:
                    u,w=.5+y/.75,.13+z/.621
                uv.data[j].uv=(u,w)
        bm=bmesh.new()
        try:
            bm.from_mesh(m)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.to_mesh(m)
        finally:
            bm.free()
        ob=bpy.data.objects.new(name,m)
        bpy.context.scene.collection.objects.link(ob)
        return ob

def put(role,rows,material,closed=False):
    v=Mesh()
    v.add(rows,closed)
    return v.put("H120 "+role,(material,))

def barrel(P,cx):
    # x,r, around the exact common rear X pivot
    return [[(cx+x,YH+r*math.cos(a),ZH+r*math.sin(a)) for a in (i*math.tau/96 for i in range(96))]
             if r else [(cx+x,YH,ZH)] for x,r in P]

def sleeve(a,b):
    return [(a,3.60),(a+.36,3.425),(b-.36,3.425),(b,3.60),
            (b,7.10),(b-.62,7.85),(a+.62,7.85),(a,7.10)]

def hinge_fixed(m):
    gear=Mesh()
    for cx in PIVOTS:
        for a,b in ((-22.4,-8.95),(8.95,22.4)):
            gear.add(barrel(sleeve(a,b),cx),True)
        gear.add(bracket(22.05,15.37,5.1,141,150.5,cx,277.26))
        for a in (-16.1,16.1):
            gear.add(bracket(5.85,10.15,3.12,146,154.4,cx+a,294.01))
    return gear.put("H120 Fixed hinge | dual outer knuckles",(m,))

def hinge_lid(m):
    gear=Mesh()
    for cx in PIVOTS:
        gear.add(barrel(sleeve(-8.59,8.59),cx),True)
        gear.add(bracket(7.6,7.1,2.9,143.85,154.4,cx,303.2))
    return gear.put("H120 Lid hinge | central moving knuckles",(m,))

def handle(sign):
    out=[]
    for k in range(49):
        t=k/48
        a=math.pi*t
        X=sign*(207.0+37.6*math.sin(a)**.83)
        y=51.8-(103.6*t)
        z=241.6+16.4*math.sin(a)
        # Local coordinates follow a fixed oval strap section with
        # an outward opening between it and the side of the chest.
        out.append([(X+sign*6.2*math.cos(b),y+.13*7.25*math.sin(b)*math.cos(a),z+7.25*math.sin(b))
                    for b in (i*math.tau/24 for i in range(24))])
    return out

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
    sage,liner,wheat,rust,dark,pin=pbr(root,out)
    v=Mesh();v.add(trays(CASE),mat_index=lambda j:int(j>=20))
    v.put("H120 Case | filled-wall shell with continuous liner",(sage,liner))
    v=Mesh()
    for x,y in FEET:v.add(trays(SOLE,x,y))
    v.put("H120 Feet | four anti-slip pads",(dark,))
    lid=put("Lid | insulated molded cap",trays(LID),wheat)
    gasket=put("Gasket | continuous compressed rim",trays(SEAL),dark,True)
    lower=hinge_fixed(dark)
    upper=hinge_lid(dark)
    p=Vector((0,YH*.001,ZH*.001))
    lid.data.transform(Matrix.Translation(-p))
    lid.location=p
    bpy.context.view_layer.update()
    v=Mesh()
    for cx in PIVOTS:
        v.add(barrel([(-24.0,0),(-24.0,4.59),(-23.56,4.66),(-22.66,4.66),(-22.62,3.21),
                      (22.62,3.21),(22.66,4.66),(23.56,4.66),(24.0,4.59),(24.0,0)],cx))
    v.put("H120 Pins | twin protected hinge pins",(pin,))
    v=Mesh()
    for cx in (-91,91):
        v.add(bracket(14.19,7.74,4.88,-164.7,-150.6,cx,302.7))
    keepers=v.put("H120 Keepers | lid side catches",(dark,))
    for child in (gasket,upper,keepers):
        child.parent=lid
        child.matrix_parent_inverse=lid.matrix_world.inverted()
    lid["Display motion"]="Rotate local X in negative direction. Verify −104° as open. Use released front tab pose."
    v=Mesh()
    for i in (-1,1):
        v.add(handle(i))
    v.put("H120 Carry | two fixed molded grab loops",(dark,))
    v=Mesh()
    for cx in (-91,91):
        v.add(bracket(12.35,18.65,6.58,-161.5,-149.4,cx,277.43))
        v.add(bracket(10.1,7.5,5.1,-166.1,-160.8,cx,291.20))
    v.put("H120 Pull tabs | two brick toggle grips",(rust,))
    v=Mesh()
    for cx in (-91,91):
        v.add(bracket(12.8,8.4,3.9,-156.4,-145.2,cx,260.3))
    v.put("H120 Mounts | front lower tab anchors",(dark,))
    bpy.context.view_layer.update()
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H120 built; open/reimport both formats",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve packed 2K shell, liner and latch maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==6 and len(doc["images"])>=10 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded finishes")
        expected=("Case","Feet","Lid","Gasket","Fixed hinge","Lid hinge","Pins","Keepers","Carry","Pull tabs","Mounts")
        nodes=doc.get("nodes",[])
        check(len(nodes)==len(doc.get("meshes",[]))==len(expected) and
              all(sum(p.get("name","").startswith(ASSET+" "+role+" |") and "mesh" in p
                      for p in nodes)==1 for role in expected) and
              not doc.get("cameras") and "KHR_lights_punctual" not in doc.get("extensions",{}),
              "Exported file contains exclusively the eleven product geometry nodes")
        tex=[m for m in doc["materials"] if ("structural trim" not in m["name"] and "nickel" not in m["name"])]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual PBR texture bindings")
        # Clear only exact startup placeholders from the fresh in-memory
        # verification scene. The raw H120 GLB was already proven to contain
        # no Cube, Camera, Light or unrelated node.
        preset={("Cube","MESH"),("Light","LIGHT"),("Camera","CAMERA")}
        starter=tuple(bpy.context.scene.objects)
        check(all((ob.name,ob.type) in preset for ob in starter),
              "Unexpected pre-import contents: "+str([(ob.name,ob.type) for ob in starter]))
        for ob in starter:
            bpy.data.objects.remove(ob,do_unlink=True)
        check(not len(bpy.context.scene.objects),"Verification scene failed to clear startup placeholders")
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    mesh_objs=[ob for ob in sc.objects if ob.type=="MESH"]
    helper_empties=[ob.name for ob in sc.objects if ob.type=="EMPTY"]
    check(len(mesh_objs)==11 and all(ob.type in ("MESH","EMPTY") for ob in sc.objects) and
          (mode=="glb" or not helper_empties),
          "Product meshes or unexpected scene items after import: "+str([(ob.name,ob.type) for ob in sc.objects]))
    if helper_empties:
        print("H120 generated non-rendering glTF importer controls",helper_empties,flush=True)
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
    hits=[ob for ob in sc.objects if ob.type=="MESH" and ob.name.startswith(ASSET+" "+role+" |")]
    check(len(hits)==1,"Missing or repeated component "+role)
    return hits[0]

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def threshold_tree(ob,M):
    w=ob.matrix_world
    P=[M@(w@v.co) for v in ob.data.vertices]
    return BVHTree.FromPolygons(P,[tuple(f.vertices) for f in ob.data.polygons],all_triangles=False)

def lid_rotation(deg):
    V=Vector((0,YH*.001,ZH*.001))
    return Matrix.Translation(V)@Matrix.Rotation(math.radians(deg),4,"X")@Matrix.Translation(-V)

def fit(sc):
    names=("Case","Feet","Lid","Gasket","Fixed hinge","Lid hinge","Pins","Keepers","Carry","Pull tabs","Mounts")
    G={k:surface(part(sc,k)) for k in names}
    case,feet,lid,gasket,sleeves,upper,pin,keepers,handles,tabs,mounts=[G[k][0] for k in names]
    m={k:v[1] for k,v in G.items()}
    dims=[max(q["hi_mm"][i] for q in m.values())-min(q["lo_mm"][i] for q in m.values()) for i in range(3)]
    check(501.58<dims[0]<501.62 and 332.10<dims[1]<332.19 and 324.68<dims[2]<324.72,
          f"Cooler carrying envelope {dims}")
    counts=(1,4,1,1,10,4,2,2,2,4,2)
    check(all(m[k]["bodies"]==v for k,v in zip(names,counts)),"Closed hulls, gasket, pads, tabs and reinforced knuckle counts")
    base_support=[]
    for x,y in FEET:
        for dx,dy in ((0,0),(8,0),(0,6)):
            shoe=-4+hit(feet,x+dx,y+dy,-4,(0,0,1))
            pad=7-hit(feet,x+dx,y+dy,7,(0,0,-1))
            hull=4+hit(case,x+dx,y+dy,4,(0,0,1))
            base_support.append(max(abs(shoe),abs(hull-pad)))
    check(max(base_support)<.019,"Four supported and grounded non-slip pads")
    body_floor=41-hit(case,0,0,41,(0,0,-1))
    outside_floor=-4+hit(case,0,0,-4,(0,0,1))
    angles=[i*math.tau/120 for i in range(120)]
    capacity=0.
    for z in range(34,290,4):
        r=[hit(case,0,0,z,(*polar(1,t),0)) for t in angles]
        capacity+=.5*math.sin(math.tau/len(angles))*sum(a*b for a,b in zip(r,r[1:]+r[:1]))*4.e-6
    check(20.5<capacity<24.7 and abs(body_floor-32.1)<.02 and abs(outside_floor-5.4)<.02,
          f"Real open cavity, body bottom and indicated gross volume {capacity:.4f} L")
    wall=[]
    for z in (47.0,91.,132.,177.,218.,257.):
        for t in angles[::6]:
            u,v=polar(1,t)
            r=hit(case,0,0,z,(u,v,0))
            thickness=.025+hit(case,(r+.025)*u,(r+.025)*v,z,(u,v,0))
            wall.append(thickness)
    check(min(wall)>18.0 and max(wall)<37.1,
          f"Geometrically real insulation-form walls {min(wall),max(wall)}")
    gap=[]
    for x,y in ((199.5,0),(-199.5,0),(199.5,62),(-199.5,-62),(104,136.6),(-104,136.6),
                (104,-136.6),(-104,-136.6),(0,136.6),(0,-136.6)):
        ra=291-hit(case,x,y,291,(0,0,-1))
        gb=289+hit(gasket,x,y,289,(0,0,1))
        gt=294-hit(gasket,x,y,294,(0,0,-1))
        la=292+hit(lid,x,y,292,(0,0,1))
        gap.extend((gb-ra,la-gt))
    check(max(map(abs,gap))<.020,"Continuous loaded gasket bridges the true body/underside gap")
    hinge_rad=[]
    end=[]
    for cx in PIVOTS:
        for k,x in ((sleeves,cx-15.5),(upper,cx),(sleeves,cx+15.5)):
            for t in angles[::5]:
                u,v=polar(1,t)
                hinge_rad.append(hit(k,x,YH,ZH,(0,u,v))-hit(pin,x,YH,ZH,(0,u,v)))
        for s in (-1,1):
            x=cx+s*8.77
            u=hit(upper,x,YH+6.05,ZH,(-s,0,0))
            l=hit(sleeves,x,YH+6.05,ZH,(s,0,0))
            end.append(u+l)
    check(min(hinge_rad)>.207 and max(hinge_rad)<.222 and all(.352<g<.370 for g in end),
          f"Independent sleeve gaps must remain open: radial {min(hinge_rad),max(hinge_rad)}, axial {end}")
    grip=[]
    for s in (-1.,1.):
        for y in (-20,-13,0,13,20):
            x=s*225.
            stop=hit(case,x,y,255.5,(-s,0,0))
            loop=hit(handles,x,y,255.5,(s,0,0))
            grip.append(stop+loop)
    check(min(grip)>21.7 and max(grip)<29.9,
          f"Full hand access through both carry loops: measured {min(grip),max(grip)} mm")
    ob=part(sc,"Lid")
    check(all(part(sc,k).parent==ob for k in ("Gasket","Lid hinge","Keepers")) and
          max(abs(ob.matrix_world.translation.y*1000-YH),abs(ob.matrix_world.translation.z*1000-ZH))<.015,
          "Editable rear hinge pose and correctly parented parts survive export/reopen")
    positions=(10,20,35,50,65,80,95,104)
    for n in positions:
        M=lid_rotation(-n)
        for k in ("Lid","Gasket","Keepers"):
            moving=threshold_tree(part(sc,k),M)
            for target,t in (("case",case),("front lower tab mounts",mounts)):
                check(not moving.overlap(t),f"{k} strikes {target} in the released lid state at {n} degrees")
    return dict(dimensions_mm=[round(z,3) for z in dims],meshes=m,
                approximate_gross_basin_volume_L=round(capacity,4),bottom_nominal_thickness_mm=round(body_floor-outside_floor,3),
                radial_wall_samples=len(wall),wall_shell_minmax_mm=[round(min(wall),3),round(max(wall),3)],
                max_contact_error_body_gasket_lid_mm=round(max(map(abs,gap)),5),
                hinge_radial_running_gap_mm=[round(min(hinge_rad),4),round(max(hinge_rad),4)],
                hinge_axial_running_gap_mm=[round(min(end),4),round(max(end),4)],
                carry_loop_clearance_range_mm=[round(min(grip),3),round(max(grip),3)],
                released_lid_collision_free_positions_degrees=list(positions),
                limitations="Rigid product display and approximate empty basin volume. No insulation performance, leak seal, durability, load rating or material certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h120-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H120 QA",json.dumps(qa),flush=True)
    return sc,qa

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view!="hero":
        lim=104 if view=="detail" else 47
        lid=part(scene,"Lid")
        lid.rotation_euler.x-=math.radians(lim)
        p=Vector((0,-.1488,.2603))
        rot=Matrix.Translation(p)@Matrix.Rotation(math.radians(32),4,"X")@Matrix.Translation(-p)
        tabs=part(scene,"Pull tabs")
        tabs.matrix_world=rot@tabs.matrix_world
        bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary earthen caramel studio floor",(.176,.119,.097),.83))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.49,.46,.415,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.26
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.51,-.64,.83),136,.71,.52,(1,.944,.873)),
        ((.75,.58,.69),114,.57,.43,(.89,.948,1)),
        ((.29,-.58,.33),39,.43,.36,(1,.957,.913))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.210))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.163),(-.430,-.659,.396),.674),
        "detail": ((0,.073,.310),(.415,-.667,.470),.960),
        "hinge": ((-.094,.144,.307),(-.290,.576,.271),.340),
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
    scene.view_settings.exposure=-1.10
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h120-render-",dir=out) as tmpdir:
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
    print("H120 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","hinge"),nargs="?",default="hero")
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
