"""H151 - "Sear Hearth": original heavy cast-iron griddle press.
Seven integral pressure lands, relief gutters, two supported true end bearings,
a retained horizontal rod and a smooth walnut hand grip. This is a static
cooking weight, not a striking tenderizer, tofu press or skillet.
Official functional references (original geometry, no copied mark):
https://www.lodgecastiron.com/products/grill-press
https://victoriacookware.com/products/round-cast-iron-meat-press-with-a-wire-handle-copy
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|face|use.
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H151"
XCAP=86.20
YCAP=53.30
ZAX=57.34
LAYS=tuple(j*11.67 for j in range(-3,4))
ROLES=("Plate","Stands","Eyelets","Rod","Grip","Fixings")
MATS=("H151 slate seasoned cast iron","H151 warm walnut palm bridge","H151 smoked bronze fixings")
BC={"Stands":2,"Eyelets":2,"Fixings":4}
E={"Stands":4,"Eyelets":0,"Grip":0,"Fixings":8}
def check(ok,message):
    if not ok:raise RuntimeError(message)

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

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=q[None,:],q[:,None]
    t=math.tau
    fog=.54*np.sin(t*(4.9*x+6.82*y))+.27*np.cos(t*(11.8*x-10.4*y))
    iron=.55*np.sin(t*(155*x+201*y+.21*fog))+.26*np.cos(t*(293*x-227*y))+.14*np.sin(t*(374*x+467*y))
    porous=(.5+.5*np.sin(t*(185*x+237*y+.43*fog)))**10
    scuff=.38*np.sin(t*(19*x+30*y))+.23*np.cos(t*(22*x-29*y))
    slate=material(out,MATS[0],np.array((.118,.099,.081),dtype=np.float32)*
                   (1+(.092*fog+.089*iron-.130*porous+.044*scuff)[...,None]),
                   .545+.040*iron+.066*porous,.020*(.46*iron+.23*scuff-.29*porous),113.)
    slate.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.59
    slate.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.09
    brown=.52*np.sin(t*(3.1*x+37*y+.37*fog))+.28*np.cos(t*(2.47*x+69.3*y))
    fibers=.53*np.sin(t*(2.6*x+184*y+.45*brown))+.29*np.cos(t*(4.13*x+297*y))
    cells=(.5+.5*np.sin(t*(4.8*x+211*y+.24*brown)))**13
    timber=material(out,MATS[1],np.array((.329,.152,.064),dtype=np.float32)*
                    (1+(.153*fog+.172*brown+.075*fibers-.16*cells)[...,None]),.478+.058*brown+.042*cells,
                    .015*(.38*brown+.28*fibers-.27*cells),55.)
    timber.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.136
    brass=plain(MATS[2],(.34,.237,.156),.416)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.68
    return slate,timber,brass

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
    def loop(self,R):
        j=len(self.v)
        self.v.extend(R)
        return list(range(j,len(self.v)))
    def join(self,a,b,omit=()):
        n=max(len(a),len(b))
        for i in range(n):
            if i in omit:continue
            j=(i+1)%n
            if len(a)==1:f=(a[0],b[j],b[i])
            elif len(b)==1:f=(a[i],a[j],b[0])
            else:f=(a[i],a[j],b[j],b[i])
            self.f.append(f)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring))
    def put(self,role,M,uv_fn=None,interior=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        if interior is not None:
            material,first=interior
            me.materials.append(material)
            for p in me.polygons:
                if p.index>=first:
                    p.material_index=1
        uv=me.uv_layers.new(name="Cast metal and walnut-grain charts")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                ix=me.loops[i].vertex_index
                uv.data[i].uv=uv_fn(ix,x,y,z,p,me) if uv_fn else (.5+x*4.,.5+(y+.17*z)*8.)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

























def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def sm(a):
    q=max(0.,min(1.,a))
    return q*q*(3.-2.*q)

def half_width(x):
    return YCAP*max(0.,1.-(abs(x)/XCAP)**9.4)**.385

def underside(x,y):
    d=min(abs(y-t) for t in LAYS)
    ridge=1.-sm((d-3.07)/1.56)
    land=sm((81.6-abs(x))/8.37)
    return 2.74*(1.-ridge*land)+.49*sm((abs(x)-79.)/7.2)

def top_skin(x,y):
    q=(max(0.,1.-((abs(x)/XCAP)**8+(abs(y)/YCAP)**10)))
    king=.31*math.exp(-((abs(x)-48.4)/13.6)**2-(y/14.3)**2)
    return 10.87+.16*q+king+.043*math.cos(.047*x)*math.cos(.071*y)

def lay(x,y,e):
    return (1.-e/XCAP)*x,(1.-e/YCAP)*y

def plate(m):
    M=Mesh()
    n,ny=156,164
    full=(-XCAP+.5*(2*XCAP)*(1-math.cos(j*math.pi/n)) for j in range(n+1))
    xs=list(full)
    outlines=[]
    for hi in (False,True):
        g=[]
        for i,x in enumerate(xs):
            W=half_width(x)
            rows=[0.] if i in (0,n) else [W*(2*j/ny-1.) for j in range(ny+1)]
            row=[]
            for y in rows:
                a,b=lay(x,y,.71)
                row.append((a,b,top_skin(a,b) if hi else underside(a,b)))
            g.append(M.loop(row))
        for a,b in zip(g,g[1:]):
            for j in range(ny):
                if len(a)==1:f=(a[0],b[j],b[j+1])
                elif len(b)==1:f=(a[j],b[0],a[j+1])
                else:f=(a[j],b[j],b[j+1],a[j+1])
                M.f.append(f if hi else f[::-1])
        boundary=[i[0] for i in g]+[i[-1] for i in g[-2:0:-1]]
        outlines.append(boundary)
    plan=[(x,-half_width(x)) for x in xs]+[(x,half_width(x)) for x in xs[-2:0:-1]]
    R=[outlines[0]]
    for e,z in ((.45,3.46),(.19,3.82),(.0,4.38),(.0,9.37),(.16,10.01),(.42,10.56)):
        R.append(M.loop([(*lay(x,y,e),z) for x,y in plan]))
    R.append(outlines[-1])
    for a,b in zip(R,R[1:]):
        M.join(a,b)
    def uv(ix,x,y,z,p,mesh):
        return .5+x*5.16,.50+y*7.99+.22*z
    return M.put("Plate | one seasoned cast body and seven molded pressure lands",m,uv)

def stands(m):
    M=Mesh()
    for s in (-1.,1.):
        P=((51.91,10.73,14.03,15.27,.73),(51.81,11.13,15.79,16.04,.66),(51.60,12.73,16.15,16.40,.62),
           (51.41,14.87,15.48,15.81,.64),(51.12,17.48,13.34,12.68,.65),
           (50.71,20.28,10.61,9.23,.66),(50.14,24.31,8.01,7.17,.69),
           (49.14,30.33,6.04,5.95,.73),(48.26,36.21,5.32,5.24,.77),
           (47.96,42.41,5.27,5.08,.77),(47.63,47.11,5.61,5.10,.72),
           (47.28,51.63,5.79,4.92,.70),(46.98,53.59,5.71,4.72,.71))
        M.add([[(s*(x+w*sp(math.cos(j*math.tau/84),p)),d*sp(math.sin(j*math.tau/84),p),z)
                 for j in range(84)] for x,z,w,d,p in P])
    return M.put("Stands | two real iron foot cheeks with shaped base",m)

def eyelets(m):
    M=Mesh()
    P=((-3.44,3.45),(-3.23,3.29),(-2.76,3.18),(2.76,3.18),(3.23,3.29),(3.44,3.45),
       (3.44,7.88),(3.26,8.29),(2.91,8.57),(2.27,8.68),(-2.26,8.68),
       (-2.91,8.57),(-3.25,8.29),(-3.44,7.88))
    for s in (-1.,1.):
        M.add([[(s*(47.28+x),r*math.cos(i*math.tau/112),ZAX+r*math.sin(i*math.tau/112))
                for i in range(112)] for x,r in P],close=True)
    return M.put("Eyelets | two independent full-thickness rod bearings",m)

def rod(m):
    M=Mesh()
    P=((-56.34,2.98),(-56.13,4.13),(-55.68,4.84),(-55.07,5.23),(-54.50,5.15),
       (-54.01,4.64),(-53.66,3.17),(-53.25,2.98),(-52.11,2.95),(52.11,2.95),
       (53.25,2.98),(53.66,3.17),(54.01,4.64),(54.50,5.15),(55.07,5.23),(55.68,4.84),
       (56.13,4.13),(56.34,2.98))
    M.add([[(x,r*math.cos(i*math.tau/116),ZAX+r*math.sin(i*math.tau/116)) for i in range(116)] for x,r in P])
    return M.put("Rod | central retained continuous shaft",m)

def grip(m):
    M=Mesh()
    P=((-43.33,3.48,3.48),(-43.62,3.83,3.83),(-43.70,7.95,7.67),(-43.46,10.58,10.09),
       (-42.52,11.71,10.82),(-40.84,12.49,11.66),(-37.69,13.06,12.09),
       (-30.50,13.48,12.74),(-17.59,14.06,13.31),(0.,14.31,13.60),(17.59,14.06,13.31),
       (30.50,13.48,12.74),(37.69,13.06,12.09),(40.84,12.49,11.66),(42.52,11.71,10.82),
       (43.46,10.58,10.09),(43.72,7.95,7.67),(43.65,3.83,3.83),(43.34,3.48,3.48),
       (42.66,3.21,3.21),(40.8,3.137,3.137),(-40.8,3.137,3.137),(-42.66,3.21,3.21))
    M.add([[(x,y*math.cos(i*math.tau/144),ZAX+z*math.sin(i*math.tau/144)) for i in range(144)] for x,y,z in P],close=True)
    return M.put("Grip | walnut palm bridge with true axle path",m)

def fixings(m):
    M=Mesh()
    for s in (-1.,1.):
        for t in (-1.,1.):
            x=60.65*s;y=12.20*t
            P=((2.52,9.33),(2.58,9.87),(2.58,15.82),(3.04,16.23),(3.88,16.53),
               (4.17,16.79),(4.17,17.39),(3.80,17.68),(3.37,17.81),(2.76,17.88))
            M.add([[(x+r*math.cos(j*math.tau/72),y+r*math.sin(j*math.tau/72),z)
                    for j in range(72)] for r,z in P])
    return M.put("Fixings | four characteristic flush warm metal rivets",m)

def product(root,out):
    iron,timber,brass=pbr(root,out)
    plate(iron);stands(iron);eyelets(iron);rod(brass);grip(timber);fixings(brass)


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
    product(root,out)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H151 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed seasoning and walnut 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked cast and walnut PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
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
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),euler=len(bm.verts)-len(bm.edges)+len(bm.faces),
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

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None












def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(q["lo_mm"][i] for q in V.values()) for i in range(3)]
    hi=[max(q["hi_mm"][i] for q in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(172.31<dims[0]<172.48 and 106.51<dims[1]<106.69 and 70.81<dims[2]<71.04 and
          all(q["bodies"]==BC.get(k,1) and q["euler"]==E.get(k,2) for k,q in V.items()),f"Dedicated static searing plate footprint {dims,lo,hi}")
    P=T["Plate"]
    rails=[]
    gutters=[]
    end=[]
    for i,y in enumerate(LAYS):
        for x in (-65.8,-49.91,-31.67,-7.43,12.31,31.02,49.67,66.2):
            for dy in (-1.92,.03,1.94):
                rails.append(-1.+hit(P,x,y+dy,-1.,(0,0,1.)))
        if i:
            at=.5*(y+LAYS[i-1])
            for x in (-72.5,-65.3,-31.56,-5.12,15.9,46.1,69.28,72.33):
                gutters.append(-1.+hit(P,x,at,-1.,(0,0,1.)))
            for x in (-77.6,77.6):
                check(clear(P,(x,at,.95),(math.copysign(1.,x),0.,0.),9.50),
                      "Actual relief channels empty to the short ends; no plug under the press")
                end.append(x)
    check(max(map(abs,rails))<.010 and 2.727<min(gutters) and max(gutters)<2.748,
          f"Seven truly planar pressure lands and six integral relief gutters {min(rails),max(rails),min(gutters),max(gutters)}")
    pin=T["Rod"]; b=T["Eyelets"]; wood=T["Grip"]
    journal=[]; grip=[]
    for x in (-47.23,47.20,-38.4,-7.72,18.11,38.48):
        for j in range(40):
            a=(j+.24)*math.tau/40
            u,v=polar(1.,a)
            p=hit(pin,x,0.,ZAX,(0,u,v))
            d=hit(b if abs(x)>45. else wood,x,0.,ZAX,(0,u,v))
            (journal if abs(x)>45. else grip).append(d-p)
    head=[]
    for s in (-1.,1.):
        t=T["Stands"]
        x=s*47.10
        q=80.-hit(t,x,0.,80.,(0,0,-1))
        z=41.+hit(b,x,0.,41.,(0,0,1))
        head.append(q-z)
    check(.215<min(journal) and max(journal)<.244 and .176<min(grip) and max(grip)<.199 and
          min(head)>4.69 and max(head)<5.01,"Mounted true rod bores, mechanically seated at both cast cheeks")
    knuckle=[]
    pressed=[]
    for x in (-34.62,-15.37,0.,9.21,29.13):
        z=20.+hit(wood,x,0.,20.,(0,0,1))
        p=25.-hit(P,x,0.,25.,(0,0,-1))
        knuckle.append(z-p)
    for s in (-1.,1.):
        for y in (-12.2,12.2):
            x=s*60.65
            d=0.+hit(T["Fixings"],x,y,0.,(0,0,1))
            h=27.-hit(P,x,y,27.,(0,0,-1))
            e=28.-hit(T["Stands"],x,y,28.,(0,0,-1))
            q=28.-hit(T["Fixings"],x,y,28.,(0,0,-1))
            pressed.append((h-d,q-e))
    weight=V["Plate"]["volume_cm3"]*7.12*.001
    check(32.12<min(knuckle)<33.37 and max(knuckle)<35.54 and
          all(1.54<a<2.06 and .61<b<2.40 for a,b in pressed) and 1.18<weight<1.48,
          f"Static mass comparable to cut rounded iron slab, genuine grip clearance and fastener seating {weight,knuckle,pressed}")
    return dict(dimensions_mm=[round(d,4) for d in dims],mesh_parts=V,
                proof=dict(land_count=len(LAYS),actual_floor_probe_count=len(rails),maximum_flat_land_gap_mm=round(max(map(abs,rails)),5),
                           open_relief_count=6,relief_depth_mm=[round(min(gutters),4),round(max(gutters),4)],relief_end_count=len(end),
                           estimated_cast_iron_plate_mass_kg_at_7_12g_cm3=round(weight,5),
                           real_axle_bearing_clearance_mm=[round(min(journal),4),round(max(journal),4)],
                           real_wood_sleeve_clearance_mm=[round(min(grip),4),round(max(grip),4)],
                           genuine_hand_lift_clearance_mm=[round(min(knuckle),4),round(max(knuckle),4)],
                           mounted_structural_rivets=len(pressed)),
                limitations="Geometric mass estimate using assumed density; no measured load, grill marks or thermal safety claim.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h151-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H151 QA",json.dumps(q),flush=True)
    return sc,q














def food_finish():
    m=plain("Temporary streaky seared bacon",(.317,.104,.056),.49)
    nt=m.node_tree
    coord=nt.nodes.new("ShaderNodeTexCoord")
    sep=nt.nodes.new("ShaderNodeSeparateXYZ")
    waves=nt.nodes.new("ShaderNodeTexNoise")
    waves.inputs["Scale"].default_value=23.
    waves.inputs["Detail"].default_value=4.2
    waves.inputs["Roughness"].default_value=.72
    mul=nt.nodes.new("ShaderNodeMath");mul.operation="MULTIPLY";mul.inputs[1].default_value=.19
    mix=nt.nodes.new("ShaderNodeMath");mix.operation="ADD"
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    cm=ramp.color_ramp
    colored=((.03,(.397,.144,.071)),(.14,(.278,.065,.043)),(.24,(.622,.351,.187)),
             (.30,(.492,.229,.113)),(.40,(.292,.066,.035)),(.48,(.445,.157,.071)),
             (.54,(.699,.454,.281)),(.63,(.389,.131,.055)),(.71,(.232,.055,.027)),
             (.84,(.565,.303,.151)),(.93,(.326,.104,.051)))
    cm.elements[0].position=colored[0][0]
    cm.elements[0].color=(*colored[0][1],1)
    cm.elements[1].position=colored[-1][0]
    cm.elements[1].color=(*colored[-1][1],1)
    for p,c in colored[1:-1]:
        cm.elements.new(p).color=(*c,1)
    bump=nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.31
    bump.inputs["Distance"].default_value=.0022
    sh=nt.nodes["Principled BSDF"]
    for a,b in ((coord.outputs["UV"],sep.inputs[0]),(coord.outputs["UV"],waves.inputs["Vector"]),
                (waves.outputs["Fac"],mul.inputs[0]),(mul.outputs[0],mix.inputs[0]),(sep.outputs["Y"],mix.inputs[1]),
                (mix.outputs[0],ramp.inputs["Fac"]),(ramp.outputs["Color"],sh.inputs["Base Color"]),
                (waves.outputs["Fac"],bump.inputs["Height"]),(bump.outputs["Normal"],sh.inputs["Normal"])):
        nt.links.new(a,b)
    return m

def temporary_cookware():
    iron=plain("Set muted teal stove pan | temporary",(.055,.124,.134),.51)
    iron.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.17
    clay=plain("Set small umber pan handle | temporary",(.30,.10,.064),.51)
    M=Mesh()
    P=((0.,.08),(62.,.08),(94.5,.12),(103.88,.41),(109.97,1.74),(113.91,4.69),
       (117.88,10.94),(121.42,19.51),(123.08,24.60),(122.93,26.52),(122.15,27.27),
       (120.79,27.31),(120.06,26.54),(119.73,25.01),(118.91,22.01),(116.19,15.23),
       (112.66,10.05),(108.01,7.35),(102.14,6.02),(89.32,5.71),(52.84,5.71),(0.,5.71))
    M.add([[(0.,0.,z)] if r==0. else [(*polar(r,k*math.tau/192),z) for k in range(192)] for r,z in P])
    M.put("Set shallow skillet, flat usable base | temporary",iron)
    H=Mesh()
    theta=math.radians(137.)
    Q=[]
    for u,w,z,h in ((119.3,6.61,20.34,3.58),(126.7,10.31,24.27,4.47),
                    (141.14,11.72,28.87,5.37),(164.73,12.34,34.65,5.64),
                    (186.4,11.75,38.21,5.43),(206.,9.37,40.32,4.79),(215.70,5.11,41.37,2.75)):
        R=[]
        for j in range(72):
            t=j*math.tau/72
            v=w*sp(math.cos(t),.70)
            R.append((u*math.cos(theta)-v*math.sin(theta),u*math.sin(theta)+v*math.cos(theta),
                      z+h*sp(math.sin(t),.73)))
        Q.append(R)
    H.add(Q)
    H.put("Set clay cookware handle | temporary",clay)

def witness_floor(r):
    P=((0.,5.71),(89.32,5.71),(102.14,6.02),(108.01,7.35),(112.66,10.05),(116.19,15.23))
    for (a,b),(c,d) in zip(P,P[1:]):
        if r<=c:
            return b+(d-b)*(r-a)/(c-a)
    return P[-1][1]

def temporary_food():
    m=food_finish()
    for s,cy in enumerate((-34.3,-11.7,12.2,34.6,-64.6)):
        Q=Mesh()
        L=(104.,102.,103.,104.,83.)[s]
        verts=[]
        n=160
        k=42
        for j in range(n+1):
            t=j/n
            x=(2*t-1.)*L
            taper=1.-.26*sm((abs(x)-L+11.2)/11.2)
            wave=.91*math.sin(x*.108+.973*s)+.56*math.sin(x*.237+.58*s)
            broad=8.14*taper*(1.+.086*math.sin(x*.151+.23*s)+.046*math.sin(x*.309+s))
            # Real lobed food strips flatten on the underside lands. Only
            # their exposed tips rise and curl, away from the pressure face.
            flare=sm((abs(x)-83.)/19.) if s<4 else 1.
            top=9.21+flare*(.72+.51*math.sin(.15*x+1.55*s))
            low=5.734+flare*.23*(.5+.5*math.sin(.241*x+.46*s))
            R=[]
            for i in range(k):
                t0=i*math.tau/k
                y=cy+wave+broad*sp(math.cos(t0),.74)
                z=.5*(top+low)+.5*(top-low)*sp(math.sin(t0),.78)
                z+=witness_floor(math.hypot(x,y))-5.71
                R.append((x,y,z))
            verts.append(R)
        Q.add(verts)
        def uv(ix,x,y,z,p,mesh):
            i,j=divmod(ix,k)
            a=j*math.tau/k
            return i/n,.50+.46*math.cos(a)
        Q.put("Set streaky bacon strip "+str(s+1)+" | temporary",m,uv)

def stage_pose(sc,view):
    if view=="face":
        q=Matrix.Rotation(math.radians(139.),4,"X")
        obs=[part(sc,k) for k in ROLES]
        low=min((q@o.matrix_world@v.co).z for o in obs for v in o.data.vertices)
        raise_=Matrix.Translation(Vector((0.,0.,-low)))
        for o in obs:
            o.matrix_world=raise_@q@o.matrix_world
    elif view=="use":
        temporary_cookware()
        temporary_food()
        for k in ROLES:
            part(sc,k).location.z+=.00921


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00004
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary cool slate and clay tabletop",(.138,.143,.137),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.186,-.187,.264),35,.312,.172,(1,.954,.894)),
        ((.165,.118,.193),23,.197,.154,(.905,.952,1)),
        ((.089,-.127,.081),4.7,.088,.066,(1,.950,.887))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.033))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0.,0.,.032),(.133,-.201,.202),.234),
        "detail": ((.039,-.006,.041),(.091,-.100,.084),.111),
        "face": ((0.,.004,.038),(.081,.176,.198),.244),
        "use": ((-.014,.011,.041),(.142,-.263,.248),.362),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
    if view=="hero":
        orient=orient @ Quaternion((0,0,1),math.radians(7.2))
    camera.rotation_euler=orient.to_euler()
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
    scene.view_settings.exposure=-1.02
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h151-render-",dir=out) as tmpdir:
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
    print("H151 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","face","use"),nargs="?",default="hero")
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


# END H151 RECIPE
