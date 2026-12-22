"""H174 | 'Apricot Eave': open-centre pie crust rim shield.
One original, continuous molded ring, with a shallow overlapping roof
and rounded underside skirt. Two integrated lifting tabs have genuine
soft-edged rounded lifting-tool openings. Covers only the rim without pressing
the pie base or containing ingredients. Fixed nominal pan-fit asset,
not cookware, certification, or instrumented thermal validation.
https://www.norpro.com/product/silicone-pie-crust-shield-blue/
https://www.talismandesigns.com/products/1-piece-adjustable-pie-shield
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

ASSET="H174"
N=360
HALF=8
TABS=(0,N//2)
HOLE_R=132.17
ROLES=("Shield",)
MATS=("H174 satin burnt-apricot molded silicone",)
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
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    dust=.52*np.cos(t*(104*x+101.29*y))+.27*np.sin(t*(217*x-153.87*y))
    cloud=.57*np.cos(t*(3.53*x-6.87*y))+.34*np.sin(t*(9.72*x+7.2*y))
    d=.56*np.sin(t*(231.7*x+347.9*y+.42*cloud))+.21*np.cos(t*(373*x-412.49*y))
    m=material(out,MATS[0],np.array((.364,.104,.066),dtype=np.float32)*
               (1+(.062*cloud+.027*dust+.022*d)[...,None]),
               .473+.036*dust+.031*cloud,.0067*(.52*d+.21*dust),76.)
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.12
    sh.inputs["Coat Roughness"].default_value=.44
    sh.inputs["Subsurface Weight"].default_value=.055
    return m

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
        uv=me.uv_layers.new(name="Molded satin, rounded skirt, and lifting tabs")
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












def swelling(t):
    a=abs((t+math.pi/2.)%math.pi-math.pi/2.)
    v=max(0.,1.-(a/.232)**2)
    return v*v*v

def skirt_groove(t):
    return max(0.,math.cos(6*t+.18))**10

def rad(r,t):
    return r*math.cos(t),r*math.sin(t)

def top_xy(f,t):
    a=swelling(t)
    r=125.36+f*(3.32+9.38*a)
    z=14.61+1.34*f*a-1.41*f+.31*math.sin(math.pi*f)*(1.+a)
    return (*rad(r,t),z)

def under_xy(f,t):
    a=swelling(t)
    r=125.36+f*(3.32+9.38*a)
    z=10.24+.49*f+.53*f*a+.04*math.sin(math.pi*f)
    return (*rad(r,t),z)

def mould():
    m=Mesh()
    T=[i*math.tau/N for i in range(N)]
    def full(P):
        return [m.loop([(*rad(r+b*swelling(t),t),z+c*skirt_groove(t)) for t in T])
                for r,z,b,c in P]
    edges=[c for c in TABS]
    omit=[i%N for e in edges for i in range(e-HALF,e+HALF)]
    P=((101.34,13.07,0,0),(101.38,13.78,0,0),(101.87,14.30,0,0),(103.12,14.66,0,0),
       (106.40,14.94,0,0),(110.01,15.05,0,0),(114.24,15.09,.04,0),(118.73,15.00,.04,0),
       (121.91,14.84,.07,0),(123.76,14.74,.03,0))
    A=full(P)
    G=[i/12 for i in range(13)]
    U=[m.loop([top_xy(f,t) for t in T]) for f in G]
    L=[m.loop([under_xy(f,t) for t in T]) for f in G]
    for a,b in zip(A,A[1:]+U[:1]):m.join(a,b)
    for a,b in zip(U,U[1:]):m.join(a,b,omit)
    edgeA=m.loop([(*rad(129.06+9.51*swelling(t),t),12.60+1.12*swelling(t)) for t in T])
    edgeB=m.loop([(*rad(128.99+9.52*swelling(t),t),11.31+.72*swelling(t)) for t in T])
    m.join(U[-1],edgeA);m.join(edgeA,edgeB);m.join(edgeB,L[-1])
    for a,b in zip(L[:0:-1],L[-2::-1]):m.join(a,b,omit)
    for e in edges:
        js=[j%N for j in range(e-HALF,e+HALF+1)]
        def border(Q):
            return ([Q[0][j] for j in js]+[a[js[-1]] for a in Q[1:-1]]
                    +[Q[-1][j] for j in reversed(js)]+[a[js[0]] for a in Q[-2:0:-1]])
        outer=border(U)
        inner=border(L)
        t0=e*math.tau/N
        c,s=math.cos(t0),math.sin(t0)
        PH=[math.atan2(m.v[i][1]*c-m.v[i][0]*s,m.v[i][0]*c+m.v[i][1]*s-HOLE_R) for i in outer]
        Gs=[outer]
        for j,(a,b) in enumerate(((3.03,5.43),(2.73,5.13),(2.71,5.09),(2.97,5.38))):
            Q=[]
            for t in PH:
                x=HOLE_R+a*math.cos(t);y=b*math.sin(t)
                q=t0+math.atan2(y,x);r=math.hypot(x,y)
                f=(r-125.36)/(3.32+9.38*swelling(q))
                check(.08<f<.93,"Tool window is inside controlled ear panel")
                z=top_xy(f,q)[2] if j<2 else under_xy(f,q)[2]
                z+=(0.,-.41,.39,0.)[j]
                Q.append((c*x-s*y,s*x+c*y,z))
            Gs.append(m.loop(Q))
        Gs.append(inner)
        for a,b in zip(Gs,Gs[1:]):m.join(a,b)
    R=((126.09,9.59,.24,0),(126.38,8.77,.22,0),(126.61,7.28,.18,.05),
       (126.47,3.33,.12,.19),(126.04,1.01,.02,.53),(125.67,.26,0,.62),
       (125.12,.07,0,.70),(124.56,.25,0,.61),(124.12,.78,0,.42),
       (123.97,1.57,0,.23),(123.83,4.54,0,.07),(123.82,6.19,0,0),(123.63,7.84,0,0),
       (123.01,9.36,0,0),(121.44,10.86,0,0),(119.43,11.61,0,0),(117.21,11.67,0,0),
       (114.21,11.53,0,0),(111.09,11.28,0,0),(107.15,11.01,0,0),(103.79,10.86,0,0),
       (102.13,11.16,0,0),(101.38,12.11,0,0))
    Q=[L[0]]+full(R)+[A[0]]
    for a,b in zip(Q,Q[1:]):m.join(a,b)
    # Ring arrays inside the ear patches are intentionally open only until
    # bridged into the machined-through ear wall; discard any unused slots.
    used=sorted({i for f in m.f for i in f});idx={x:i for i,x in enumerate(used)}
    m.v=[m.v[i] for i in used]
    m.f=[tuple(idx[i] for i in f) for f in m.f]
    return m

def product(root,out):
    metal=pbr(root,out)
    mould().put("Shield | continuous peripheral eave, turned skirt, and twin through lifting tabs",metal,
                lambda _,x,y,z,p,me:(.49+x*3.39+z*11.25,.51+y*3.35+z*7.19))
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
    print("H174 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K tinted silicone surface maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==1 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded silicone diffuse, roughness and normal PBR")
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
    P,S=surface(part(sc,"Shield"))
    check(S["bodies"]==1 and S["euler"]==-4,
          "One continuous open-centre shell with two through tab openings")
    below=(0,0,1);above=(0,0,-1)
    # The pie's interior is completely open. Its protected region is only the rim.
    path=0;window=[];wing=[];skirts=[];seat=[]
    for j in range(64):
        a=j*math.tau/64+.025
        c,s=math.cos(a),math.sin(a)
        c2,s2=(c,s,0),(-c,-s,0)
        for r in (0.,17.0,47.69,81.12,100.94):
            check(clear(P,(r*c,r*s,-3.),below,23.5),
                  "Centre is completely open, never a pie base or full cover")
            path+=1
        inn=hit(P,0.,0.,12.88,c2)
        check(101.28<inn<101.39,"Unbroken rounded inner lip edge")
        window.append(inn)
        # Crimp sample from r105.0 to r121.8 is under the roof at every azimuth.
        for r in (105.0,110.41,115.61,119.28,121.80):
            top=22.-hit(P,r*c,r*s,22.,above)
            under=4.+hit(P,r*c,r*s,4.,below)
            check(top-under>2.7 and under>10.50,
                  "A true elevated radial roof, not a mould wall or a printed rim")
            wing.append(top-under)
        skirt=hit(P,0.,0.,4.71,c2)
        check(123.79<skirt<123.89,"Outer wall receives actual circular dish rim")
        skirts.append(skirt)
        base=3.0-hit(P,125.10*c,125.10*s,3.0,above)
        check(-.03<base<.84,"Lower rounded skirt with shallow molded relief intact")
        # The real skirt top remains outside a 122.7 mm pan rim witness.
        for r in (119.3,121.5,122.70):
            check(clear(P,(r*c,r*s,3.9),below,5.24),
                  "Pan rim geometry can enter the outer silicone skirt")
        seat.append(4.+hit(P,118.96*c,118.96*s,4.,below))
    E=[]
    for t in (0.,math.pi):
        c,s=math.cos(t),math.sin(t)
        p=(HOLE_R*c,HOLE_R*s)
        check(clear(P,(p[0],p[1],7.),below,13.3),"Both integrated tab tool openings actually pass through")
        a0=hit(P,p[0],p[1],12.35,(c,s,0))
        a1=hit(P,p[0],p[1],12.35,(-c,-s,0))
        b0=hit(P,p[0],p[1],12.35,(-s,c,0))
        b1=hit(P,p[0],p[1],12.35,(s,-c,0))
        check(5.325<a0+a1<5.49 and 10.05<b0+b1<10.27,"Real soft-edged tab slots have controlled axes")
        E.append((round(a0+a1,5),round(b0+b1,5)))
    return dict(clear_open_center_diameter_mm=round(2*min(window),5),
                accepted_center_rays=path,rim_roof_material_thickness_mm=[round(min(wing),4),round(max(wing),4)],
                real_radial_rim_coverage_mm=round(121.8-max(window),4),
                actual_receiving_skirt_diameter_mm=round(2*min(skirts),5),
                demonstrator_pan_diameter_mm=245.40,demonstrator_pan_radial_clearance_mm=round(min(skirts)-122.70,5),
                underside_seating_z_mm=[round(min(seat),4),round(max(seat),4)],
                actual_tab_opening_axes_mm=E,parts={"Shield":S})
def pie_radial(P,mat,name,kind=0):
    m=Mesh();Q=[]
    for z,r in P:
        if not r:Q.append([(0.,0.,z)]);continue
        A=[]
        for a in (i*math.tau/256 for i in range(256)):
            k=min(1.,max(0.,(r-105.)/12.))
            if kind==1:
                rr=r+k*(1.26*math.cos(a*26)+.38*math.sin(a*17+.82))
                zz=z+k*(.50*math.cos(a*26+.46)+.27*math.sin(a*9+.94))
            elif kind==2:
                rr=r
                zz=z+(.33*math.cos(a*7.0+.41)+.25*math.cos(a*19.0+.22))*min(1.,r/96.)
            else:rr=r;zz=z
            A.append((*rad(rr,a),zz))
        Q.append(A)
    m.add(Q);m.put(name,mat)

def baking_pan(mat):
    pie_radial(((.10,0.),(.10,82.61),(.73,84.98),(2.61,85.77),(5.71,89.68),(10.45,95.45),
                (17.45,103.3),(24.54,109.97),(33.19,116.68),(36.76,120.96),(37.14,122.70),
                (37.52,122.65),(37.83,121.89),(37.81,120.96),(37.69,120.37),(37.22,119.31),
                (36.36,118.66),(34.83,117.19),(31.13,113.98),(24.83,108.65),(20.08,104.35),
                (15.82,99.95),(12.03,93.18),(10.27,87.18),(10.08,80.74),(10.05,0.)),
                 mat,"TMP deep moss stoneware pie dish")

def savoury_shell(mat):
    pie_radial(((10.05,0.),(10.05,84.96),(11.68,91.62),(15.07,97.46),(19.89,102.17),
                (25.61,107.64),(32.11,113.11),(36.01,116.05),(37.57,118.92),(38.16,118.55),
                (38.44,117.07),(38.22,115.05),(37.45,113.86),(36.29,112.92),(34.58,111.48),
                (32.13,109.57),(27.72,105.76),(21.53,101.57),(16.54,97.36),(15.09,89.99),(14.83,0.)),
               mat,"TMP fluted shortcrust pastry lip",1)

def lattice(mat):
    m=Mesh()
    P=(-72.,-48.,-24.,0.,24.,48.,72.)
    yaw=.262
    c,s=math.cos(yaw),math.sin(yaw)
    for j,w in enumerate(P):
        for side in (-1.,1.):
            limit=math.sqrt(105.92**2-(abs(w)+4.9)**2)
            Q=[]
            for i in range(135):
                u=limit*(2.*i/134-1.)
                lift=(1. if j%2 else -1.)*side*1.17*math.cos(math.pi*u/24.)
                band=5.62*(.51+.49*math.sin(math.pi*(i+.9)/136.)**.20)
                L=[]
                for t in (k*math.tau/20 for k in range(20)):
                    v=w+band*math.cos(t)
                    z=36.01+lift+1.01*math.sin(t)+.14*math.sin(u*.107+j*.83)
                    x,y=(u,v) if side<0. else (v,u)
                    L.append((c*x-s*y,s*x+c*y,z))
                Q.append(L)
            m.add(Q)
    m.put("TMP real woven gilt pastry lattice",mat)

def use_stage():
    dish=plain("TMP moss green mineral ceramic pie pan",(.093,.160,.109),.447)
    rim=plain("TMP buttery baked shortcrust edge",(.445,.253,.110),.743)
    gold=plain("TMP golden egg-washed lattice",(.486,.255,.090),.596)
    jam=plain("TMP dark warm berry filling",(.191,.040,.049),.67)
    for a,scale,strength in ((dish,112.,.16),(gold,68.,.52),(rim,79.,.47),(jam,52.,.50)):
        n=a.node_tree.nodes;l=a.node_tree.links
        q=n.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=scale
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=strength
        b.inputs["Distance"].default_value=.00038
        l.new(q.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    baking_pan(dish);savoury_shell(rim)
    pie_radial(((15.21,0.),(15.21,93.36),(20.14,102.64),(32.22,105.34),(33.71,103.81),
                (33.88,97.12),(33.76,84.05),(33.48,54.35),(33.52,0.)),
               jam,"TMP deep berry pie centre",2)
    lattice(gold)

LIFT=27.67
SHOTS={
    "hero":((.003,.002,.006),(.104,-.211,.256),.345),
    "detail":((.115,.005,.009),(.168,-.112,.162),.098),
    "use":((.003,-.002,.022),(.106,-.184,.292),.349),
}

def stage_pose(sc,view):
    if view=="use":
        o=part(sc,"Shield");o.matrix_world=Matrix.Translation((0.,0.,.001*LIFT))@o.matrix_world
        use_stage()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h174-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H174 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00006
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.074,.060,.052),.845))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.181,-.221,.244),27.7,.184,.177,(1,.940,.859)),
        ((.215,.133,.239),19.3,.168,.137,(.908,.949,1)),
        ((.166,-.150,.114),5.0,.119,.127,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,-.013,.019))-ob.location).to_track_quat("-Z","Y").to_euler()
    focus,delta,scale=SHOTS[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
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
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.21
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h174-render-",dir=out) as tmpdir:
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
    print("H174 PNG SAVED",dest,flush=True)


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


# END H174 RECIPE
