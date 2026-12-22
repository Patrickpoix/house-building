"""H138 - "Dinner Linen": compact dual-face kitchen meat tenderizing mallet.
Original low rounded food texture, opposite flat culinary surface, shaped
olivewood handle and burnt-bronze neck sleeve. No sharp blades or pointy feet.
Manufacturer references only for the opposing flat and textured cooking faces:
https://www.oxo.com/steel-meat-tenderizer.html
https://www.zwilling.com/us/zwilling-pro-tools-meat-tenderizer-1002548/37160-039-0.html
No packaging, food, kitchen scene or logo in the two deliverable formats.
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
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H138"
XH=-77.20
ZC=22.36
H0=-27.76
HT=25.44
PAT=6.42
RELIEF=1.74
NQ=60
ROLES=("Head","Neck","Ferrule","Grip")
K={"Head":2,"Neck":2,"Ferrule":0,"Grip":2}
# Front and back working surfaces bracket one single forged warm satin head.
# (width, height, corner radius, location along the working axis)
HEAD=[(20.49,20.54,5.77,H0),(21.08,21.10,6.35,H0+.03),(21.79,21.89,6.72,H0+.31),
      (22.25,22.24,7.18,H0+.77),(22.59,22.38,7.39,H0+1.37),
      (22.66,22.38,7.40,H0+2.20),(22.58,22.38,7.40,-22.83),
      (22.32,22.20,7.19,-19.14),(21.94,21.77,7.09,-13.93),
      (21.54,21.21,6.99,-7.82),(21.39,21.01,6.92,-3.99),
      (21.32,20.89,6.88,0.),(21.36,20.93,6.89,4.11),
      (21.62,21.32,7.04,7.87),(22.03,21.87,7.21,12.56),
      (22.58,22.32,7.58,17.72),(22.83,22.38,7.76,20.89),
      (22.84,22.38,7.77,22.16),(22.78,22.29,7.70,23.32),
      (22.56,22.08,7.55,24.10),(22.26,21.78,7.40,24.77),
      (21.81,21.34,7.04,25.24),(21.07,20.74,6.55,HT)]
# Hollow serial neck sleeve is fitted over a small olivewood shoulder, no decorative screws.
G=[(-31.20,4.68,3.83,17.88),(-30.94,4.72,3.88,17.82),(-29.78,4.86,4.03,17.64),
   (-27.89,5.15,4.32,17.34),(-24.65,5.79,4.83,16.94),(-21.00,6.57,5.44,16.33),
   (-15.53,7.61,6.37,15.53),(-8.17,8.78,7.31,14.60),(1.54,10.08,8.17,13.57),
   (12.23,11.13,8.91,12.03),(25.8,12.07,9.63,10.81),(36.62,12.59,9.84,10.15),
   (50.85,12.79,9.91,9.91),(63.19,12.84,9.72,9.72),(75.31,12.69,9.31,9.31),
   (87.24,12.30,8.78,8.92),(96.52,11.77,8.12,9.10),(103.81,11.02,7.34,9.50),
   (109.04,9.98,6.35,9.87),(113.05,8.62,5.31,10.21),(115.52,6.90,4.05,10.51),
   (117.06,4.74,2.92,10.65),(117.67,2.45,1.59,10.69),(117.85,0.,0.,10.70)]
F=[(-31.16,.393,.350),(-30.98,.548,.480),(-30.59,.619,.533),(-30.01,.641,.567),
   (-29.28,.622,.543),(-28.91,.571,.492),(-28.61,.481,.418),(-28.31,.531,.463),
   (-27.99,.600,.520),(-27.00,.627,.553),(-25.63,.605,.525),(-24.30,.559,.490),
   (-23.65,.435,.383),(-23.51,.220,.191),(-23.57,.114,.117),(-23.91,.095,.101),
   (-25.51,.102,.100),(-27.22,.106,.099),(-28.79,.102,.103),(-30.04,.102,.104),
   (-30.99,.098,.102),(-31.12,.144,.143)]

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

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    c=.56*np.cos(t*(2.91*x+4.14*y))+.23*np.sin(t*(8.52*x-6.07*y))+.15*np.cos(t*(13.31*x+19.87*y))
    brushed=.49*np.sin(t*(1.42*x+211*y))+.28*np.cos(t*(2.8*x+358*y))+.17*np.sin(t*(9.41*x+218*y))
    steel=material(out,"H138 softly brushed warm silver food faces",np.array((.528,.482,.410),dtype=np.float32)*
                   (1+(.062*c+.049*brushed)[...,None]),.343+.049*brushed+.034*c,
                   .010*(.46*brushed+.13*c),137.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.77
    wave=.51*np.sin(t*(1.34*x+18.78*y+.45*c))+.29*np.cos(t*(2.51*x+31.61*y))
    fibre=.54*np.sin(t*(2.72*x+142.10*y+.24*wave))+.21*np.cos(t*(3.32*x+211.2*y))
    pores=(.5+.5*np.sin(t*(3.17*x+189.52*y+.35*wave)))**17
    wood=material(out,"H138 honey olivewood with narrow figure",np.array((.411,.210,.089),dtype=np.float32)*
                  (1+(.188*wave+.065*c+.072*fibre-.211*pores)[...,None]),
                  .483+.061*wave+.046*pores,.016*(.38*wave+.30*fibre-.30*pores),153.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.17
    bronze=plain("H138 subdued burnt-bronze grip ferrule",(.282,.139,.060),.402)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.69
    return steel,wood,bronze

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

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
    def put(self,role,M):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Turned head and lengthwise olive grain")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith("Head"):
                    uv.data[i].uv=(.50+(x-.001*XH)/.055,.50+(z-.001*ZC+.17*y)/.058)
                else:
                    uv.data[i].uv=(.44+x/.188,.50+(y+.21*z)/.037)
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



def outline(a,b,r,dx,dy):
    x,y=abs(dx),abs(dy)
    t=min(a/x if x>1.e-15 else 1.e40,b/y if y>1.e-15 else 1.e40)
    if t*x>a-r and t*y>b-r:
        X,Y=a-r,b-r
        p=x*X+y*Y
        t=p+math.sqrt(max(0.,p*p-X*X-Y*Y+r*r))
    return dx*t,dy*t

def squareborder(n):
    return [(i,0) for i in range(n)]+[(n,j) for j in range(n)]+[
           (i,n) for i in range(n,0,-1)]+[(0,j) for j in range(n,0,-1)]

def xy_grid(i,j):
    return (5.*PAT*(i/NQ-.5),5.*PAT*(j/NQ-.5))

def relief(u,v):
    def curve(q):
        w=abs(q-PAT*math.floor(q/PAT+.5))
        return max(0.,math.cos(w*math.pi/PAT))**1.91
    return RELIEF*curve(u)*curve(v)

def wrought_head(m):
    M=Mesh()
    B=squareborder(NQ)
    D=[]
    for i,j in B:
        x,z=xy_grid(i,j)
        L=math.hypot(x,z)
        D.append((x/L,z/L))
    Q=[]
    for a,b,r,y in HEAD:
        P=[]
        for u,v in D:
            x,z=outline(a,b,r,u,v)
            P.append((XH+x,y,max(0.,ZC+z)))
        Q.append(M.loop(P))
    for a,b in zip(Q,Q[1:]):
        M.join(a,b)
    cap=M.loop([(XH,H0,ZC)])
    M.join(cap,Q[0])
    # Each pillow on the textured side is a true region of the same closed head.
    V={}
    for j in range(NQ+1):
        for i in range(NQ+1):
            x,z=xy_grid(i,j)
            V[i,j]=M.loop([(XH+x,HT+relief(x,z),ZC+z)])[0]
    for j in range(NQ):
        for i in range(NQ):
            f=(V[i,j],V[i+1,j],V[i+1,j+1],V[i,j+1])
            M.f.append(f)
    M.join(Q[-1],[V[i,j] for i,j in B])
    return M.put("Head | flat cooking face and 25 rounded texture pillows",m)

def wood_profile(x):
    for P,Q in zip(G,G[1:]):
        if P[0]<=x<=Q[0]:
            t=(x-P[0])/(Q[0]-P[0])
            return tuple(P[i]+t*(Q[i]-P[i]) for i in range(1,4))
    return G[0][1:] if x<G[0][0] else G[-1][1:]

def head_a(y):
    for P,Q in zip(HEAD,HEAD[1:]):
        if P[3]<=y<=Q[3]:
            t=(y-P[3])/(Q[3]-P[3])
            return P[0]+t*(Q[0]-P[0])
    raise RuntimeError("neck outside the palm-surface midsection")

def neck(m):
    end=XH+head_a(0.)-.225
    P=[(end,6.61,6.81,22.12,1.),(end+.29,6.68,6.84,22.11,.78),
       (end+.92,6.70,6.80,22.06,.57),(end+1.72,6.57,6.66,21.87,.26),
       (end+3.57,6.18,6.12,21.66,0.),(end+6.20,5.79,5.62,21.32,0.),
       (end+9.55,5.45,5.22,20.86,0.),(end+13.73,5.01,4.73,20.17,0.),
       (end+17.95,4.76,4.45,19.52,0.),(-35.08,4.60,4.19,18.86,0.),
       (-32.91,4.59,3.98,18.22,0.),(-31.84,4.60,3.86,17.99,0.),
       (-31.20,4.60,3.79,17.88,0.)]
    M=Mesh()
    seq=[[(end,0.,22.12)]]
    for x,a,b,z,r in P:
        Q=[]
        for i in range(160):
            t=i*math.tau/160
            y=a*sp(math.cos(t),.93)
            Z=z+b*sp(math.sin(t),.95)
            X=x+r*(head_a(y)-head_a(0.))
            Q.append((X,y,Z))
        seq.append(Q)
    seq.append([(-31.20,0.,17.88)])
    M.add(seq)
    return M.put("Neck | fitted smooth culinary shoulder",m)

def grip(m):
    M=Mesh(); S=[[(G[0][0],0,G[0][-1])]]
    for x,a,b,z in G:
        if a==0.:
            S.append([(x,0,z)])
            continue
        P=[]
        k=.014*max(0.,min(1.,(x+20.)/18.,(112-x)/17.))
        for i in range(176):
            t=i*math.tau/176
            y=a*sp(math.cos(t),.91)*(1.+k*math.cos(3*t+.6))
            h=z+b*sp(math.sin(t),.97)
            P.append((x,y,h))
        S.append(P)
    M.add(S)
    return M.put("Grip | contoured warm olivewood palm handle",m)

def ferrule(m):
    M=Mesh(); seq=[]
    for x,da,db in F:
        a,b,z=wood_profile(x)
        H=[]
        for i in range(144):
            t=i*math.tau/144
            H.append((x,(a+da)*sp(math.cos(t),.91),z+(b+db)*sp(math.sin(t),.97)))
        seq.append(H)
    M.add(seq,True)
    return M.put("Ferrule | slim fitted dark bronze finishing sleeve",m)

def product(root,out):
    steel,wood,bronze=pbr(root,out)
    wrought_head(steel)
    neck(steel)
    grip(wood)
    ferrule(bronze)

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
    print("H138 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K kitchen metals and wood maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==3 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("warm silver food faces","honey olivewood"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked steel and wood PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only four intended product meshes")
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
    T={k:p[0] for k,p in P.items()}
    V={k:p[1] for k,p in P.items()}
    lo=[min(r["lo_mm"][i] for r in V.values()) for i in range(3)]
    hi=[max(r["hi_mm"][i] for r in V.values()) for i in range(3)]
    dims=[b-a for a,b in zip(lo,hi)]
    check(217.63<dims[0]<218.40 and 54.78<dims[1]<55.06 and 44.59<dims[2]<44.80,
          f"Compact kitchen working geometry dimensions {dims}")
    check(abs(lo[2])<.017 and all(v["bodies"]==1 and v["euler"]==K[k] for k,v in V.items()),
          "Four closed culinary handle and head components; one connected textured kitchen face")
    flat=[]
    crests=[]
    valleys=[]
    ease=[]
    for x in (-16.6,-14.5,-10.8,-6.83,-3.06,0.,5.19,10.4,13.1,16.4):
        for z in (-14.52,-9.3,-3.6,0.,3.7,8.8,13.8):
            q=-29.1+hit(T["Head"],XH+x,-29.1,ZC+z,(0,1,0))
            flat.append(q)
    for j in range(-2,3):
        for i in range(-2,3):
            x,z=i*PAT,j*PAT
            h=28.20-hit(T["Head"],XH+x,28.20,ZC+z,(0,-1,0))
            crests.append(h)
            for dx,dz in ((PAT*.50,0.),(-PAT*.5,0.),(0.,PAT*.50),(0.,-PAT*.50)):
                v=28.20-hit(T["Head"],XH+x+dx,28.20,ZC+z+dz,(0,-1,0))
                valleys.append(v)
            for dx,dz in ((.61,0.),(0.,.61),(-.61,0.),(0.,-.61)):
                w=28.20-hit(T["Head"],XH+x+dx,28.20,ZC+z+dz,(0,-1,0))
                ease.append(h-w)
    check(max(abs(v-H0) for v in flat)<.025,"Actually planar flat culinary face over useful central area")
    check(min(crests)-max(valleys)>1.70 and max(crests)-min(valleys)<1.79 and
          .13<min(ease) and max(ease)<.165,
          f"All 25 smooth low-relief kitchen pads exist and have rounded crowns {min(crests),max(valleys),min(ease),max(ease)}")
    weld=[]
    mount=[]
    hoop=[]
    ground=[]
    for y in (-22.42,-22.1,20.45,21.78):
        ground.append(-.44+hit(T["Head"],XH,y,-.44,(0,0,1)))
    for x in (52.44,57.,63.38,69.7,74.30):
        ground.append(-.44+hit(T["Grip"],x,0.,-.44,(0,0,1)))
    for y in (-3.8,-1.9,0.,1.9,3.8):
        for z in (20.10,21.11,22.22,23.33,24.40):
            head_x=-53.80-hit(T["Head"],-53.80,y,z,(-1,0,0))
            neck_x=-56.71+hit(T["Neck"],-56.71,y,z,(1,0,0))
            weld.append(head_x-neck_x)
    for j in range(36):
        t=(j+.19)*math.tau/36
        y,z=polar(2.62,t)
        z+=17.88
        front=-31.0-hit(T["Neck"],-31.0,y,z,(-1,0,0))
        back=-31.56+hit(T["Grip"],-31.56,y,z,(1,0,0))
        mount.append(back-front)
        u,v=polar(1.,t)
        for x in (-30.58,-29.4,-28.17,-26.63,-25.29,-24.17):
            a,b,c=wood_profile(x)
            g=hit(T["Grip"],x,0.,c,(0,u,v))
            f=hit(T["Ferrule"],x,0.,c,(0,u,v))
            hoop.append(f-g)
    check(max(map(abs,ground))<.044 and .134<min(weld) and max(weld)<.29 and
          max(map(abs,mount))<.026 and .071<min(hoop) and max(hoop)<.151,
          f"True rest, head/neck weld seating, grip and sleeve fit {ground,min(weld),max(weld),min(hoop),max(hoop)}")
    return dict(dimensions_mm=[round(x,4) for x in dims],mesh_parts=V,
                proof=dict(flat_face_plane_error_max_mm=round(max(abs(v-H0) for v in flat),5),
                           flat_face_area_sample_checks=len(flat),rounded_pad_count=len(crests),
                           lowest_pad_relief_mm=round(min(crests)-max(valleys),4),
                           highest_pad_relief_mm=round(max(crests)-min(valleys),4),
                           largest_rest_surface_gap_mm=round(max(map(abs,ground)),4),
                           neck_head_actual_weld_mate_mm=[round(min(weld),4),round(max(weld),4)],
                           wood_ferrule_clearance_mm=[round(min(hoop),4),round(max(hoop),4)]),
                limitations="Culinary shape and assembly only; no fabricated test of meat texture, food contact or impact.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h138-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H138 QA",json.dumps(q),flush=True)
    return sc,q

def fruit_material(name,deep,light):
    m=plain(name,deep,.395)
    nt=m.node_tree; sh=nt.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.145
    sh.inputs["Coat Roughness"].default_value=.337
    sh.inputs["Subsurface Weight"].default_value=.133
    sh.inputs["Subsurface Scale"].default_value=.0022
    sh.inputs["Subsurface Radius"].default_value=(1.,.61,.35)
    t=nt.nodes.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value=8.3
    t.inputs["Detail"].default_value=3.4
    t.inputs["Roughness"].default_value=.71
    f=nt.nodes.new("ShaderNodeValToRGB")
    f.color_ramp.elements[0].position=.13
    f.color_ramp.elements[0].color=(*deep,1)
    f.color_ramp.elements[1].position=.88
    f.color_ramp.elements[1].color=(*light,1)
    nt.links.new(t.outputs["Fac"],f.inputs["Fac"])
    nt.links.new(f.outputs["Color"],sh.inputs["Base Color"])
    s=nt.nodes.new("ShaderNodeTexNoise")
    s.inputs["Scale"].default_value=83.
    s.inputs["Detail"].default_value=2.5
    b=nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value=.16
    b.inputs["Distance"].default_value=.00062
    nt.links.new(s.outputs["Fac"],b.inputs["Height"])
    nt.links.new(b.outputs["Normal"],sh.inputs["Normal"])
    return m

def fruit_ball(cx,cy,R,m,phase):
    seq=[[(cx,cy,.025)]]
    for j in range(1,53):
        a=-math.pi*.5+math.pi*j/53
        A=math.cos(a)
        ring=[]
        for i in range(92):
            t=i*math.tau/92
            F=1+.019*A*math.cos(3*t-.8*a+phase)+.011*math.sin(11*t+3*a)*A
            x,y=polar(R*A*F,t)
            z=.025+R*(1+math.sin(a))+.028*R*A*math.sin(3*t+.4*phase+a)*math.sin(a)
            ring.append((cx+x,cy+y,z))
        seq.append(ring)
    seq.append([(cx,cy,.025+2*R)])
    M=Mesh(); M.add(seq)
    M.put("Temporary fruit ball witness",m)

def witnesses():
    orange=fruit_material("Temporary juicy cantaloupe",(.424,.116,.024),(.821,.348,.074))
    green=fruit_material("Temporary pale honeydew",(.376,.436,.123),(.666,.715,.299))
    fruit_ball(-64.,-34.5,14.56,orange,.45)
    fruit_ball(-32.,-36.1,10.64,green,1.83)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)


    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.119,.134,.112),.85))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.154,-.179,.218),23,.252,.149,(1,.941,.860)),
        ((.113,.169,.188),17,.203,.122,(.918,.952,1)),
        ((.093,-.139,.085),5.4,.116,.080,(1,.951,.889))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.011,0,.016))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.006,0,.018),(-.050,.217,.158),.252),
        "detail": ((-.048,-.004,.019),(-.066,-.173,.110),.163),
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
        orient=orient @ Quaternion((0,0,1),math.radians(-13.5))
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
    scene.view_settings.exposure=-1.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h138-render-",dir=out) as tmpdir:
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
    print("H138 PNG SAVED",dest,flush=True)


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

# END H138 RECIPE

# END H138 RECIPE

# END H138 RECIPE

# END H138 RECIPE
