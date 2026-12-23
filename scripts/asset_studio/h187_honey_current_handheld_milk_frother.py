"""H187 | 'Honey Current': handheld milk frother.
Original honey polymer handle and tactile moss button, real keyed
removable shaft, closed steel support hoop and one 33-turn spiral wire.
Two accessible inert cell wells and a matching open-front dock. Cup,
milk, and scene battery witnesses are temporary; this is a geometry-only
asset, without electronics, actual speed, electrical or food claims.
https://www.aerolatte.com/product/milk-frother-black-with-stand/
https://www.bodum.com/us/en/d3040-01-schiuma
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

ASSET="H187"
N=240
RIM=10.89
HZ=30.77
TURNS=33
COIL_R=1.265
WIRE=.205
PITCH=5.52
CELL=5.126
CELL_Z=201.87
TOOLS=("Shell","RearCap","Nose","Sleeves","Contacts","Thumb","Shaft","Hoop","Spokes","Spring")
HEAD=("Shaft","Hoop","Spokes","Spring")
ROLES=TOOLS+("DockBase","DockStem","DockRing")
MATS=("H187 raw honey molded polymer","H187 satin nickel","H187 dark soft moss","H187 warm dusk enamel")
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
    f=.56*np.sin(t*(4.73*x-1.93*y))+.23*np.cos(t*(10.18*x+7.51*y))
    grain=.52*np.sin(t*(170.3*x+221.37*y))+.31*np.cos(t*(281.57*x-161.93*y))
    spun=.54*np.cos(t*(181.41*y+4.86*x+.31*f))+.27*np.sin(t*(380.37*y+14.98*x))
    tint=np.clip(.57*np.cos(t*(118.37*x-132.01*y))+.52*np.sin(t*(281.87*x+60.9*y))-.82,0.,1.)
    def m(i,col,r,h,al,me=0.):
        ma=material(out,MATS[i],np.array(col,dtype=np.float32)*(1+al[...,None]),r,h,72.)
        p=ma.node_tree.nodes["Principled BSDF"]
        p.inputs["Metallic"].default_value=me
        p.inputs["Coat Weight"].default_value=.191 if i==0 else .092
        p.inputs["Coat Roughness"].default_value=.381
        return ma
    honey=m(0,(.478,.252,.091),.435+.068*grain+.041*f,.0065*(.49*grain+.22*tint),.104*f+.071*grain-.198*tint,.085)
    nickel=m(1,(.449,.454,.429),.315+.054*spun+.028*f,.0061*(.68*spun+.218*grain),.056*f+.069*spun,.96)
    moss=m(2,(.070,.122,.082),.568+.049*f+.053*grain,.0088*(.58*grain+.42*tint),.139*f+.056*grain-.171*tint)
    ink=m(3,(.140,.149,.182),.419+.041*f+.042*grain,.0052*(.49*grain+.22*spun),.092*f+.043*grain,.154)
    return honey,nickel,moss,ink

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

def rad(r,t):
    return r*math.cos(t),r*math.sin(t)

def lathe(P,n=N,c=(0.,0.,0.),f=None):
    m=Mesh();T=[j*math.tau/n for j in range(n)]
    x,y,h=c
    def row(r,z):
        if not r:return [(x,y,h+z)]
        R=[]
        for t in T:
            a,b=rad(r,t) if f is None else f(r,z,t)
            R.append((x+a,y+b,h+z))
        return R
    m.add([row(r,z) for r,z in P],bool(P[0][0]))
    return m

def ease(q):
    a=min(1.,max(0.,q));return a*a*(3.-2.*a)

def housing_xy(r,z,t):
    w=ease((z-154.)/11.)*ease((249.-z)/11.)
    c,s=rad(1.,t)
    q=r+.63*w*math.cos(3*t+.41)
    return q*c,q*s*(1.-.085*w)

def shell():
    P=((4.62,140.07),(6.83,140.07),(8.71,140.18),(9.82,140.55),(10.59,141.17),
       (11.08,142.09),(11.29,143.58),(11.44,146.49),(11.66,149.13),(11.82,150.74),
       (11.89,151.84),(12.16,151.93),(13.04,152.33),(13.59,152.34),(14.00,152.56),(14.26,153.41),(14.31,155.21),
       (14.77,158.61),(15.13,162.83),(15.54,168.89),(15.91,178.77),(16.18,188.43),
       (16.37,198.44),(16.52,208.21),(16.47,217.11),(16.26,226.22),(15.98,235.38),
       (15.61,242.55),(15.34,247.24),(15.21,250.22),(15.08,251.98),(14.82,252.49),
       (14.42,252.71),(13.89,252.67),(13.52,252.41),(13.30,251.88),(13.18,251.14),
       (13.18,247.11),(13.38,241.93),(13.58,234.34),(13.82,226.31),(14.13,219.05),
       (14.24,208.34),(14.18,199.35),(13.82,190.21),(13.43,183.17),(13.10,174.11),
       (12.41,164.14),(11.51,157.22),(10.29,152.68),(9.25,151.19),(8.18,149.22),
       (7.02,146.14),(5.40,144.62),(4.56,143.83),(4.31,142.71),(4.31,141.27),(4.34,140.76))
    return lathe(P,f=housing_xy)

def cap():
    return lathe(((0.,250.31),(6.46,250.31),(10.89,250.31),(12.01,250.42),(12.56,250.68),
        (12.79,251.07),(12.79,251.74),(12.98,252.36),(13.31,252.85),(14.15,253.01),
        (14.57,253.26),(14.88,253.74),(14.84,254.67),(14.54,255.58),(14.11,256.26),
        (13.28,256.87),(12.51,257.18),(10.27,257.41),(6.72,257.64),(0.,257.76)),192)

def keyed(r,k,t):
    if k==0:return r
    q=.777*r/max(.012,abs(math.cos(t)))
    return min(r,q)-math.log1p(math.exp(-20.*abs(r-q)))/20.

def drive():
    P=((0.,138.09),(.83,138.09),(1.52,138.09),(2.34,137.52),(3.34,137.33),
       (3.97,137.60),(4.33,138.11),(4.42,138.99),(4.42,140.04),(4.21,140.14),
       (4.10,140.63),(4.10,142.40),(4.06,142.83),(3.73,143.41),(3.11,143.89),
       (2.66,144.11),(2.53,145.45),(2.53,149.60),(2.51,153.29),(2.44,154.93),
       (2.16,155.45),(1.68,155.56),(1.25,155.61),(0.,155.61))
    # Rebuild the lower entrance as a genuine keyed blind pocket.
    P=((0.,154.64),(.79,154.64),(1.185,154.54),(1.348,154.23),(1.381,153.95),(1.381,150.44),
       (1.381,145.79),(1.381,140.09),(1.404,138.62),(1.522,138.09))+P[3:]
    def section(r,z,a):
        return rad(keyed(r,1. if r<1.55 and 138.3<z<154.85 else 0.,a),a)
    return lathe(P,192,f=section)

def sleeves():
    m=Mesh()
    P=((5.36,202.39),(5.59,202.40),(5.87,202.71),(5.88,203.34),(5.843,204.73),
       (5.809,216.44),(5.705,233.47),(5.68,246.77),(5.59,247.29),(5.36,247.40),
       (5.249,247.24),(5.244,245.86),(5.244,231.51),(5.244,215.28),(5.245,204.14),(5.255,202.93))
    for x in (-PITCH,PITCH):
        # Two separately formed D-shaped cell dividers share a small real gap.
        q=lathe(P,128,(x,0.,0.),lambda r,z,t:(max(-5.47,min(5.47,r*math.cos(t))),
                                             r*math.sin(t)))
        n=len(m.v);m.v+=q.v;m.f.extend(tuple(j+n for j in f) for f in q.f)
    return m

def contacts():
    m=Mesh()
    for x in (-PITCH,PITCH):
        q=lathe(((0.,200.88),(3.79,200.88),(4.62,201.01),(4.86,201.30),
               (4.73,201.55),(4.16,201.68),(3.13,201.73),(1.23,201.78),(0.,201.78)),128,(x,0.,0.))
        k=len(m.v);m.v+=q.v;m.f.extend(tuple(t+k for t in f) for f in q.f)
    return m

def button():
    m=Mesh();Q=[]
    for r,y in ((0.,-13.71),(2.62,-13.73),(4.13,-13.75),(4.82,-14.02),(5.04,-14.54),
                (5.00,-15.07),(4.79,-15.40),(4.42,-15.64),(3.55,-15.79),(2.59,-15.87),(0.,-15.93)):
        Q.append([(0.,y,226.57)] if not r else [(r*math.cos(t),y,226.57+1.43*r*math.sin(t)) for t in
                                             (j*math.tau/96 for j in range(96))])
    m.add(Q);return m

def shaft():
    P=((0.,28.49),(1.19,28.50),(1.69,28.60),(2.37,28.96),(2.62,29.39),(2.61,30.59),
       (2.34,31.42),(1.66,32.02),(1.33,32.86),(1.278,34.07),(1.265,36.64),(1.265,48.31),
       (1.263,65.03),(1.263,82.60),(1.263,103.04),(1.263,127.48),(1.265,136.42),
       (1.266,138.37),(1.266,139.95),(1.266,143.85),(1.266,149.11),(1.266,151.97),
       (1.216,152.87),(.98,153.18),(.65,153.25),(0.,153.25))
    return lathe(P,144,f=lambda r,z,t:rad(keyed(r,1. if z>137. and r>.95 else 0.,t),t))

def hoop():
    P=[(RIM+.474*math.cos(t),HZ+.474*math.sin(t)) for t in (j*math.tau/16 for j in range(16))]
    return lathe(P,288)

def spoke():
    m=Mesh()
    for side in (-1.,1.):
        Q=[]
        for j in range(49):
            f=j/48.
            Y=side*(1.94+8.96*f)
            z=29.87+.88*f*f
            rad0=.63-.221*f
            Q.append([(rad0*math.cos(t),Y,z+rad0*math.sin(t)) for t in (i*math.tau/20 for i in range(20))])
        m.add(Q if side<0 else [p[::-1] for p in Q])
    return m

def coil_curve(f):
    a=.067+(math.tau-.134)*f
    b=math.tau*TURNS*f+.49
    rr=RIM+COIL_R*math.cos(b)
    return (*rad(rr,a),HZ+COIL_R*math.sin(b))

def spring():
    Q=[];N=1520
    def cross(A,B):return (A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0])
    def unit(q):
        a=math.sqrt(sum(t*t for t in q));return tuple(t/a for t in q)
    for j in range(N+1):
        f=j/N;a=.067+(math.tau-.134)*f
        P=coil_curve(f)
        left=coil_curve(f-.000022);right=coil_curve(f+.000022)
        tan=unit(tuple(b-a for a,b in zip(left,right)))
        u=unit(cross(tan,(math.cos(a),math.sin(a),0.)))
        v=cross(tan,u)
        Q.append([tuple(p+WIRE*(x*math.cos(t)+y*math.sin(t)) for p,x,y in zip(P,u,v))
                  for t in (i*math.tau/16 for i in range(16))])
    m=Mesh();m.add(Q);return m

def base():
    return lathe(((0.,.12),(11.13,.12),(19.42,.12),(29.74,.12),(37.21,.13),(39.48,.28),
        (40.87,.73),(41.74,1.54),(42.26,2.89),(42.29,4.47),(42.04,6.04),(41.34,7.31),
        (39.76,8.34),(36.88,9.01),(31.51,9.17),(25.41,9.21),(16.81,9.18),(0.,9.15)),
        192,(0.,10.62,0.),lambda r,z,t:(1.025*r*math.cos(t),.87*r*math.sin(t)))

def dock_stem():
    m=Mesh();R=[]
    for j in range(103):
        f=j/102.
        y=23.12+6.77*math.sin(math.pi*f)-5.46*f**5
        z=6.09+142.40*f
        h=4.35+1.56*(1.-f)+1.01*f**4
        n=5.26+1.63*(1.-f)-1.08*f**2
        R.append([(h*math.cos(a),y+n*math.sin(a),z) for a in (j*math.tau/36 for j in range(36))])
    m.add(R);return m

def dock_ring():
    m=Mesh()
    P=((12.28,148.01),(12.48,147.65),(13.07,147.47),(15.94,147.47),(16.69,147.71),
        (17.12,148.22),(17.21,149.02),(17.17,150.42),(16.89,151.18),(16.34,151.58),
        (15.63,151.70),(14.44,151.71),(13.13,151.69),(12.52,151.50),(12.34,150.96),(12.28,150.31))
    m.add([[(*rad(r,t),z+.466) for r,z in reversed(P)] for t in (.205+j*(math.tau-2.768)/184. for j in range(185))])
    return m

def product(root,out):
    k,s,m,d=pbr(root,out)
    for role,M,geo,title in (
        ("Shell",k,shell(),"genuine hollow molded battery handle with lower drive entrance"),
        ("RearCap",k,cap(),"removable upper battery door and recessed locating tongue"),
        ("Nose",s,drive(),"fitted metal collar with actual keyed blind rotor bore"),
        ("Sleeves",m,sleeves(),"twin physically separate through cell wells"),
        ("Contacts",s,contacts(),"two inert formed lower terminals"),
        ("Thumb",m,button(),"outward soft tactile power button"),
        ("Shaft",s,shaft(),"detachable driven shaft and actual double-flat keyed tip"),
        ("Hoop",s,hoop(),"continuous inner spinner support ring"),
        ("Spokes",s,spoke(),"twin sweep support spokes at the rotor head"),
        ("Spring",s,spring(),"one continuous 33-turn wound milk whisk with open coil pitch"),
        ("DockBase",d,base(),"deep muted dusk base collecting a parked wand"),
        ("DockStem",d,dock_stem(),"gentle upright connecting dock and open cradle"),
        ("DockRing",m,dock_ring(),"open-front hanger with positive finger clearance"),
    ):
        geo.put(role+" | "+title,M,lambda _,x,y,z,p,me:(.5+x*13.29+y*2.16+z*.13,.4+y*13.4+z*2.876))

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
    print("H187 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve packed 2K polymer, nickel, moss and enamel maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded polymer, metal, moss and dock enamel diffuse, roughness and normal")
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
    P={k:surface(part(sc,k)) for k in ROLES}
    Q={k:v for k,(_,v) in P.items()}
    for k,v in Q.items():
        n=2 if k in ("Sleeves","Contacts","Spokes") else 1
        gt=0 if k in ("Shell","Sleeves","Hoop") else 2*n
        check(v["bodies"]==n and v["euler"]==gt,k+" correct closed surfaces or real through-ring")
    B,C,D,W,J,Y,H,S,R=(P[k][0] for k in ("Shell","RearCap","Nose","Sleeves","Contacts","Shaft","Hoop","Spring","DockRing"))
    up,dn=(0.,0.,1.),(0.,0.,-1.)
    access=0;slots=0;rotor=[];bearing=[];cell=[];seat=[];radii=[];axial=[];well=[];exit0=0
    for i in range(44):
        a=.031+i*math.tau/44;c,s=rad(1.,a)
        V=(c,s,0.); U=(-c,-s,0.)
        for z in (140.39,142.32,146.98,150.14):
            p=hit(D,0.,0.,z,V)
            q=2.91-hit(Y,2.91*c,2.91*s,z,U)
            check(.073<p-q<.143,"Actual shaft and bearing key coexist without intersection")
            bearing.append(p-q)
        # Pass band under the dome, not a painted afterthought or solid neck.
        for r in (.32,.73,1.01):
            check(clear(D,(c*r,s*r,137.85),up,15.28),"Nose has a down-facing and genuinely deep blind drive pocket")
            access+=1
        for x in (-PITCH,PITCH):
            for z in (204.52,215.14,227.42,240.76,245.13):
                p=hit(W,x,0.,z,V)
                check(.104<p-CELL<.131,"Both exact cell witnesses fit their full independent bores")
                cell.append(p-CELL)
            xx=x+c*(CELL-.036);yy=s*(CELL-.036)
            check(clear(W,(xx,yy,202.44),up,49.) and clear(B,(xx,yy,202.44),up,50.),
                  "Each physical cell can emerge up through the real removable rear opening")
            floor=211.-hit(J,x+.316*c,.316*s,211.,dn)
            check(.078<CELL_Z-floor<.123,"Both inert terminals line up under the actual battery columns")
            well.append(floor)
        if .33<a<3.57:
            x,y=rad(13.53,a)
            p=148.+hit(B,x,y,148.,up)
            q=156.-hit(R,x,y,156.,dn)
            check(.101<p-q<.238,f"Handset has actual registered dock shoulder clearance {p-q:.5f}")
            seat.append(p-q)
        if i<15:
            for z in (148.39,150.21):
                x=-10.23+20.46*i/14.
                check(clear(R,(x,0.,z),(0.,-1.,0.),20.),"Real front opening allows tool removal without dropping whisk through a closed ring")
                exit0+=1
    for i in range(1,TURNS):
        f=(i-.49/math.tau)/TURNS
        x,y,z=coil_curve(f);d=math.hypot(x,y)
        c,s=x/d,y/d
        end=14.1-hit(S,14.1*c,14.1*s,z,(-c,-s,0.))
        check(12.15<end<12.40,"Real outside helical wire measurement")
        radii.append(end)
        f=(i+.25-.49/math.tau)/TURNS
        x,y,_=coil_curve(f);d=math.hypot(x,y);c,s=x/d,y/d
        check(clear(S,(13.44*c,13.44*s,HZ),(-c,-s,0.),5.18),"True open spiral spacing")
        slots+=1
        hoop=13.8-hit(H,13.8*c,13.8*s,HZ,(-c,-s,0.))
        check(11.35<hoop<11.37,"Closed authentic hoop supports spring")
        rotor.append(hoop)
    top=135.+hit(D,0.03,0.,135.,up)
    end=160.-hit(Y,0.03,0.,160.,dn)
    check(1.25<top-end<1.51,"Keyed shaft fits its actual blind stop")
    body_cap=hit(B,0.,0.,251.24,(1.,0.,0.))
    cap_d=16.9-hit(C,16.9,0.,251.24,(-1.,0.,0.))
    check(.34<body_cap-cap_d<.51,"Removable top door actually plugs into service opening")
    return dict(parts=Q,paired_cell_seat_clearance_mm=[round(min(cell),5),round(max(cell),5)],
                actual_key_clearance_mm=[round(min(bearing),6),round(max(bearing),6)],driveshaft_axial_clearance_mm=round(top-end,6),
                verified_socket_axial_paths=access,actual_whisk_coil_turns=TURNS,open_helix_slot_checks=slots,
                actual_rotating_whisk_diameter_mm=round(2.*min(radii),6),spiral_hoop_radial_clearance_mm=round(COIL_R-WIRE-.474,5),
                dock_front_release_ray_count=exit0,minimum_dock_saddle_clearance_mm=round(min(seat),6),
                top_door_seat_clearance_mm=round(body_cap-cap_d,6))

def cell_stage():
    brass=plain("TMP muted cell sleeve",(.205,.280,.185),.404)
    for j,x in enumerate((-PITCH,PITCH)):
        z=CELL_Z+23.86+j*5.03
        lathe(((0.,.045),(4.37,.045),(4.93,.24),(5.098,.63),(5.126,1.35),(5.126,41.44),
                (5.048,42.02),(4.76,42.34),(3.52,42.49),(2.51,42.49),(1.80,42.52),
                (1.68,42.71),(1.68,43.62),(1.47,43.93),(0.,43.95)),128,(x,0.,z)).put(f"TMP ordinary nominal battery {j+1}",brass)

def use_stage():
    clay=plain("TMP burnt plum cappuccino cup",(.175,.093,.122),.449)
    foam=plain("TMP warm milk foam",(.573,.471,.353),.628)
    tree=foam.node_tree
    n=tree.nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=92.
    b=tree.nodes.new("ShaderNodeBump");b.inputs["Strength"].default_value=.37;b.inputs["Distance"].default_value=.00021
    tree.links.new(n.outputs["Fac"],b.inputs["Height"]);tree.links.new(b.outputs["Normal"],tree.nodes["Principled BSDF"].inputs["Normal"])
    lathe(((0.,.14),(23.18,.14),(27.34,.23),(29.18,1.01),(29.97,2.69),(32.08,6.11),
        (35.49,11.47),(38.63,19.42),(41.21,28.76),(42.63,41.13),(42.86,48.19),
        (42.70,53.01),(42.40,54.05),(41.64,54.60),(40.80,54.65),(40.17,54.26),
        (39.88,53.21),(39.68,49.18),(39.38,41.67),(38.17,29.31),(35.81,21.17),
        (32.69,14.11),(28.67,9.70),(23.80,6.90),(17.41,6.68),(0.,6.63)),192).put("TMP warm plum milk cup",clay)
    lathe(((0.,27.),(21.84,27.),(33.72,29.45),(37.39,41.02),(38.55,47.31),(38.68,47.94),
           (37.78,48.35),(35.31,48.61),(28.98,48.75),(20.03,48.63),(14.71,48.03),
           (9.29,47.21),(4.12,47.04),(0.,46.89)),256,
           f=lambda r,z,t:rad(r+.20*ease((r-12.)/18.)*math.sin(8*t+.29),t)).put("TMP milk surface with low central dip",foam)

SHOTS={
    "hero":((.000,.004,.131),(.116,-.231,.111),.381),
    "detail":((.000,.002,.032),(.069,-.106,.101),.047),
    "use":((-.043,.011,.141),(.142,-.226,.139),.441),
    "service":((.001,.000,.249),(.094,-.185,.187),.165),
}

def stage_pose(sc,view):
    if view=="detail":
        for k in ("DockBase","DockStem","DockRing"):
            part(sc,k).hide_render=True
    elif view=="service":
        c=part(sc,"RearCap");c.matrix_world=Matrix.Translation((-.024,.011,.037))@c.matrix_world
        cell_stage()
    elif view=="use":
        P=(Matrix.Translation((0.,0.,.01880))@Matrix.Translation((0.,0.,.03077))@
           Matrix.Rotation(-.135,4,"Y")@Matrix.Translation((0.,0.,-.03077)))
        for k in TOOLS:
            ob=part(sc,k);ob.matrix_world=P@ob.matrix_world
        for k in ("DockBase","DockStem","DockRing"):
            ob=part(sc,k);ob.matrix_world=Matrix.Translation((-.092,.029,0.))@ob.matrix_world
        use_stage()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h187-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H187 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.090,.075,.062),.840))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.200,-.205,.278),33.61,.155,.276,(1,.940,.859)),
        ((.175,.188,.305),34.15,.144,.285,(.908,.949,1)),
        ((.138,-.156,.132),6.71,.124,.203,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.004,-.007,.134))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.cycles.max_bounces=12
    scene.cycles.transmission_bounces=9
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.10
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h187-render-",dir=out) as tmpdir:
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
    print("H187 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","service"),nargs="?",default="hero")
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


# END H187 RECIPE
