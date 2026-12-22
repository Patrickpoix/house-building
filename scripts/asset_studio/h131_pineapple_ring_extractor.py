"""H131 - "Gold Rind": pineapple ring-extracting turn tool.
Original stainless open centered food tube, one full pitched slicing flight
and a separate short peel-separating heel, with walnut cross grip and removable
bronzed double-D mount. It lifts an annular fruit spiral; it is neither an apple
core-only punch nor a countertop vegetable-noodle disc.
Mechanism references only:
https://www.oxo.com/stainless-steel-ratcheting-pineapple-slicer-489.html
https://www.gefu.com/en/Pineapple-Slicer-PROFESSIONAL/13500
Pineapple and rind witnesses appear only in temporary use presentation.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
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

ASSET="H131"
N=240
PHI=-.76
PITCH=11.05
ROLES=("Tube","Flight","Peel","Socket","Grip")
K={"Tube":0,"Flight":2,"Peel":2,"Socket":0,"Grip":2}
TO=[(16.25,0.),(16.60,.19),(16.89,.52),(16.97,.96),(16.99,1.52),(16.99,4.23),
    (16.98,8.79),(16.97,14.85),(16.96,24.55),(16.92,44.83),(16.87,68.21),
    (16.83,92.43),(16.79,119.44),(16.75,146.87),(16.73,172.97),(16.71,187.06),
    (16.70,189.95),(16.70,190.55),(16.70,192.65),(16.70,194.25),(16.70,197.13),(16.70,204.21),(16.69,213.44),
    (16.62,215.05),(16.45,215.56),(16.05,215.83)]
TI=[(15.89,0.),(15.59,.23),(15.42,.54),(15.34,1.00),(15.33,1.59),
    (15.33,4.43),(15.32,10.02),(15.31,20.59),(15.28,43.21),(15.23,69.27),
    (15.18,94.28),(15.13,119.04),(15.08,147.05),(15.06,173.10),(15.04,185.87),
    (14.83,188.89),(14.33,191.32),(13.92,193.42),(13.72,196.62),
    (13.70,203.07),(13.70,212.45),(13.72,214.55),(13.87,215.42),(14.32,215.83)]
# A continuous hollow receiving collar. Bore is keyed to the same true flat planes as the main steel stem.
SO=[(17.44,190.55),(18.40,190.55),(19.01,190.73),(19.61,191.17),(19.98,191.81),
    (20.10,192.69),(20.10,194.21),(19.84,194.59),(19.38,194.84),(19.20,195.06),
    (19.30,195.23),(19.77,195.50),(20.02,195.97),(20.14,197.27),(20.14,210.54),
    (20.02,212.55),(19.71,214.71),(19.21,216.48),(18.59,218.12),(18.11,218.43),
    (17.71,218.46),(17.13,218.46),(17.08,218.20),(17.052,216.84),(17.052,212.11),
    (17.052,205.02),(17.062,198.33),(17.072,194.25),(17.073,192.65),(17.13,191.37)]
G=[(-60.4,0.,229.03,229.03),(-60.26,3.77,225.70,232.54),(-59.72,7.34,223.61,235.88),
   (-58.75,10.31,222.19,237.80),(-57.05,12.17,221.77,239.10),(-54.24,13.57,221.66,240.54),
   (-51.29,14.59,221.38,241.15),(-45.73,16.04,220.82,241.76),(-37.74,17.67,219.33,242.34),
   (-28.40,19.06,218.49,242.55),(-20.07,20.12,218.46,242.56),(-11.81,21.04,218.46,242.73),
   (0.,21.34,218.46,242.80),(12.86,21.13,218.46,242.79),(20.33,20.33,218.46,242.65),
   (28.32,19.41,218.48,242.51),(37.55,17.83,219.17,242.09),(45.98,16.45,220.09,241.45),
   (50.71,14.98,220.63,240.89),(54.34,13.85,221.02,240.11),(56.83,12.41,221.37,239.15),
   (58.59,10.37,221.96,237.72),(59.69,7.37,223.33,235.71),
   (60.28,3.79,225.42,232.33),(60.43,0.,228.8,228.8)]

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
    c=.55*np.cos(t*(2.1*x+4.1*y))+.22*np.sin(t*(8.14*x-6.2*y))+.16*np.cos(t*(13.2*x+17*y))
    satin=.42*np.sin(t*(228*x+2.1*y))+.29*np.cos(t*(385*x-1.2*y))+.25*np.sin(t*(489*x+7.33*y))
    mark=np.zeros((RESOLUTION,RESOLUTION),dtype=np.float32)
    for i,z in enumerate((39.,57.,75.,93.,111.,129.,147.,165.)):
        lx=.025 if i%2 else .042
        mx=np.exp(-((x-.25)/lx)**10)
        my=np.exp(-((y-z/230.)/.00225)**4)
        mark=np.maximum(mark,mx*my)
    silver=material(out,"H131 warm brushed sterling with depth graduations",
                    np.array((.545,.510,.460),dtype=np.float32)*
                    (1+(.056*c+.072*satin-.64*mark)[...,None]),
                    .327+.038*c+.064*satin+.071*mark,
                    .013*(.39*satin+.09*c-.082*mark),217.)
    silver.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.82
    warm=plain("H131 muted tobacco-bronze detachable socket",(.405,.225,.105),.371)
    warm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.70
    f=.52*np.sin(t*(x*1.43+y*24.1+.31*c))+.27*np.cos(t*(2.89*x+41.2*y))
    p=(.5+.5*np.sin(t*(3.29*x+188*y+.27*f)))**16
    fibre=.54*np.sin(t*(2.77*x+149*y+.14*f))+.28*np.cos(t*(3.93*x+203*y))
    wood=material(out,"H131 oiled sugar-walnut grain",
                  np.array((.354,.165,.068),dtype=np.float32)*
                  (1+(.142*f+.076*c+.060*fibre-.177*p)[...,None]),
                  .485+.044*f+.042*p,.018*(.35*f+.32*fibre-.27*p),128.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.145
    return silver,warm,wood

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def sm(x):
    a=max(0.,min(1.,x))
    return a*a*(3.-2.*a)

def lead(u):
    return 3.54+PITCH*u

def reach(u):
    return 39.43+1.40*sm(u/.124)-.18*sm((u-.87)/.13)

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
        uv=me.uv_layers.new(name="Steel barrel, walnut grain and cutter chart")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            az=[(math.atan2(V[me.loops[i].vertex_index][1],V[me.loops[i].vertex_index][0])+math.pi)/math.tau for i in p.loop_indices]
            seam=max(az)-min(az)>.5
            for i,a in zip(p.loop_indices,az):
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith("Grip"):
                    uv.data[i].uv=(.50+x/.129,.50+(y+.27*(z-.228))/.058)
                else:
                    uv.data[i].uv=(a+(1. if seam and a<.5 else 0.),max(0,z/.230))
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



def capped(M,sections,axes):
    loops=[M.loop(P) for P in sections]
    for a,b in zip(loops,loops[1:]):
        M.join(a,b)
    for ring in (loops[0][::-1],loops[-1]):
        def p(v):
            return tuple(M.v[v][i] for i in axes)
        def turn(a,b,c):
            A,B,C=map(p,(a,b,c))
            return (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
        area=sum(p(a)[0]*p(b)[1]-p(a)[1]*p(b)[0] for a,b in zip(ring,ring[1:]+ring[:1]))
        s=math.copysign(1,area)
        L=list(ring)
        while len(L)>3:
            for j,b in enumerate(L):
                a,c=L[j-1],L[(j+1)%len(L)]
                if s*turn(a,b,c)<=1.e-10:continue
                if any(all(s*turn(u,v,w)>=-1.e-10 for u,v in ((a,b),(b,c),(c,a)))
                       for w in L if w not in (a,b,c)):
                    continue
                M.flat.add(len(M.f)); M.f.append((a,b,c)); del L[j]
                break
            else:
                raise RuntimeError("Cannot triangulate a section cap")
        M.flat.add(len(M.f)); M.f.append(tuple(L))

def key(z):
    return max(14.85,17.00-.50*max(0.,z-189.95))

def tube(m):
    seq=[]
    # Both the lower beveled mouth and the upper anti-rotation flats are part of one real through wall.
    for outer,P in ((True,TO),(False,TI[::-1])):
        for r,z in P:
            ring=[]
            for i in range(N):
                t=(i+.5)*math.tau/N
                u,v=polar(1.,t)
                R=min(r,key(z)/max(abs(u),1.e-20)) if outer else r
                leading=.244*max(0.,1.-z/1.39)**1.35*(.5+.5*math.cos(12*t))**2
                ring.append((R*u,R*v,z+leading))
            seq.append(ring)
    M=Mesh(); M.add(seq,True)
    return M.put("Tube | real through core bore and keyed upper barrel",m)

def flight(m):
    M=Mesh(); S=[]
    for i in range(257):
        u=i/256.
        R=reach(u)
        Z=lead(u)
        t=PHI+math.tau*u
        section=[(16.62,-.665),(17.20,-.710),(19.05,-.665),(24.5,-.60),(31.6,-.510),
                 (37.43,-.43),(R-.75,-.34),(R-.14,-.154),(R+.035,.015),
                 (R+.006,.155),(R-.32,.34),(R-1.30,.47),(36.70,.54),
                 (31.0,.57),(23.0,.580),(18.52,.630),(17.31,.660),(16.62,.560)]
        S.append([(*polar(r,t),Z+y) for r,y in section])
    capped(M,S,(0,2))
    return M.put("Flight | one continuous pitched annular slicing ribbon",m)

def peel(m):
    M=Mesh(); S=[]
    for i in range(75):
        u=.027+.159*i/74
        R=reach(u)-.54
        Z=lead(u)
        H=1.32+9.63*sm((u-.032)/.042)*(1.-sm((u-.107)/.079))
        t=PHI+math.tau*u
        Q=[(R,.06),(R-.038,.52),(R+.07,H*.83),(R+.19,H),(R+.38,H+.145),
           (R+.55,H*.85),(R+.65,.91),(R+.60,.26),(R+.40,-.095)]
        S.append([(*polar(r,t),Z+y) for r,y in Q])
    capped(M,S,(0,2))
    return M.put("Peel | curved upright rind-separating section",m)

def socket(m):
    M=Mesh();Q=[]
    for j,(r,z) in enumerate(SO):
        P=[]
        for i in range(N):
            u,v=polar(1.,(i+.5)*math.tau/N)
            R=min(r,(key(z)+.363)/max(abs(u),1.e-20)) if j>=21 else r
            P.append((R*u,R*v,z))
        Q.append(P)
    M.add(Q,True)
    return M.put("Socket | removable hollow double-D drive",m)

def grip(m):
    M=Mesh(); seq=[]
    for x,w,a,b in G:
        if w==0.:
            seq.append([(x,0,a)])
            continue
        sec=[]
        for j in range(152):
            t=j*math.tau/152
            plane=-.47-.36*sm((abs(x)-20)/40.)
            y=w*sp(math.cos(t),.91)
            z=a+(b-a)*max(0.,(math.sin(t)-plane)/(1.-plane))**.96
            sec.append((x,y,z))
        seq.append(sec)
    M.add(seq)
    return M.put("Grip | double-palm walnut cross handle",m)

def product(root,out):
    silver,bronze,wood=pbr(root,out)
    tube(silver)
    flight(silver)
    peel(silver)
    socket(bronze)
    grip(wood)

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
    print("H131 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K graduated steel and wood maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==3 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("sterling with depth graduations","sugar-walnut grain"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked graduated steel and wood PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only five intended product meshes")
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
    lo=[min(p["lo_mm"][i] for p in V.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in V.values()) for i in range(3)]
    dims=[hi[i]-lo[i] for i in range(3)]
    check(120.75<dims[0]<120.93 and 80.45<dims[1]<81.77 and 242.73<dims[2]<242.87,
          f"Upright pineapple ring extractor size {dims}")
    check(abs(lo[2])<.016 and all(V[k]["euler"]==K[k] and V[k]["bodies"]==1 for k in ROLES),
          "Real tube and socket bores; separate continuous flight and rind heel")
    angular=[(j+.31)*math.tau/48 for j in range(48)]
    foundation=[]
    ejection=0
    slip=0
    for t in angular:
        x,y=polar(16.08,t)
        foundation.append(-.25+hit(T["Tube"],x,y,-.25,(0,0,1)))
        for r in (0.,3.1,7.2,10.43,13.33):
            x,y=polar(r,t)
            check(clear(T["Tube"],(x,y,-.40),(0,0,1),217.0),"Through path for the stationary fruit core")
            ejection+=1
        for r in (17.39,17.82,19.0):
            x,y=polar(r,t)
            check(clear(T["Tube"],(x,y,16.23),(0,0,1),201.),"Edible ring stack releases up the bare shaft")
            slip+=1
    check(min(foundation)<.031 and max(foundation)<.267,"Scalloped mouth has a real common ground plane")
    heights=[]
    width=[]
    root_joint=[]
    for u in (.041,.071,.123,.179,.241,.319,.405,.498,.603,.715,.816,.907,.963):
        t=PHI+u*math.tau
        x,y=polar(28.33,t)
        Z=19.0-hit(T["Flight"],x,y,19.0,(0,0,-1))
        heights.append((u,Z))
        v,w=polar(1.,t)
        x,y=polar(46,t)
        edge=46-hit(T["Flight"],x,y,lead(u)+.066,(-v,-w,0))
        width.append(edge)
        z=lead(u)+.001
        first=hit(T["Tube"],0,0,z,(v,w,0))
        shaft=first+.035+hit(T["Tube"],(first+.035)*v,(first+.035)*w,z,(v,w,0))
        root=hit(T["Flight"],0,0,z,(v,w,0))
        root_joint.append(shaft-root)
    pitch=[(b-a)/(v-u) for ((u,a),(v,b)) in zip(heights,heights[1:])]
    check(max(abs(q-PITCH) for q in pitch)<.026,
          f"The cutting face actually rises continuously by one pitch per turn {pitch}")
    check(39.59<min(width)<40.10 and 40.79<max(width)<40.91 and .31<min(root_joint) and max(root_joint)<.42,
          f"Cutting flight reaches the outer fruit and truly seats on the tube {min(width),max(width),min(root_joint),max(root_joint)}")
    peel_rise=[]
    peel_seat=[]
    for u in (.057,.076,.091,.110,.123,.137):
        t=PHI+u*math.tau
        x,y=polar(reach(u)-.30,t)
        Z=lead(u)
        blade=17.70-hit(T["Flight"],x,y,17.70,(0,0,-1))
        low=Z-.43+hit(T["Peel"],x,y,Z-.43,(0,0,1))
        hi=19.0-hit(T["Peel"],x,y,19.0,(0,0,-1))
        peel_rise.append(hi-blade)
        peel_seat.append(blade-low)
    check(10.31<max(peel_rise)<11.40 and .18<min(peel_seat) and max(peel_seat)<.47,
          f"Raised heel separates the rind and actually joins the cutting sheet {peel_rise,peel_seat}")
    socket_gap=[]
    socket_engagement=[]
    for xh in (192.98,195.37,199.54,205.90,213.41):
        for t in angular:
            v,w=polar(1.,t)
            si=hit(T["Tube"],0,0,xh,(v,w,0))
            shaft=si+.02+hit(T["Tube"],(si+.02)*v,(si+.02)*w,xh,(v,w,0))
            bore=hit(T["Socket"],0,0,xh,(v,w,0))
            socket_gap.append(bore-shaft)
        def exterior(d):
            Q=hit(T["Tube"],0,0,xh,d)
            return Q+.025+hit(T["Tube"],.0+(Q+.025)*d[0],(Q+.025)*d[1],xh,d)
        socket_engagement.append(exterior((0,1,0))-exterior((1,0,0)))
    check(.208<min(socket_gap) and max(socket_gap)<.57 and min(socket_engagement[1:])>1.77,
          f"The grip removes axially but actual opposing flats transmit rotation {min(socket_gap),max(socket_gap)}")
    seat=[]
    for j in range(32):
        t=(j+.27)*math.tau/32
        x,y=polar(17.54,t)
        A=218.70-hit(T["Socket"],x,y,218.7,(0,0,-1))
        B=218.10+hit(T["Grip"],x,y,218.10,(0,0,1))
        seat.append(B-A)
    check(max(abs(v) for v in seat)<.060,"Walnut saddle actually sits on the removable socket")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(cored_fruit_diameter_gauge_mm=26.66,clear_centre_rays=ejection,
                           exposed_shaft_fruit_release_rays=slip,
                           tested_pitch_mm=[round(min(pitch),4),round(max(pitch),4)],
                           effective_annular_fruit_cut_diameter_mm=round(2*max(width),4),
                           flight_into_tube_radial_min_overlap_mm=round(min(root_joint),4),
                           active_peel_separating_tooth_height_max_mm=round(max(peel_rise),4),
                           socket_radial_clearance_mm=[round(min(socket_gap),4),round(max(socket_gap),4)],
                           real_tube_key_flat_depth_mm=[round(min(socket_engagement[1:]),4),round(max(socket_engagement[1:]),4)],
                           grip_socket_seat_gap_max_mm=round(max(abs(v) for v in seat),4)),
                limitations="Geometric verification of an annular whole-fruit slicer, not verified cutting performance, materials, or sharpness certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h131-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H131 QA",json.dumps(q),flush=True)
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


def fruit_color(name,a,b,rough,surface_detail=True):
    m=plain(name,a,rough)
    nt=m.node_tree; sh=nt.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.135 if surface_detail else .05
    if surface_detail:
        sh.inputs["Subsurface Weight"].default_value=.148
        sh.inputs["Subsurface Scale"].default_value=.0025
        sh.inputs["Subsurface Radius"].default_value=(1.,.68,.39)
    n=nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value=11.2
    n.inputs["Detail"].default_value=3.1
    n.inputs["Roughness"].default_value=.71
    c=nt.nodes.new("ShaderNodeValToRGB")
    c.color_ramp.elements[0].position=.14
    c.color_ramp.elements[0].color=(*a,1)
    c.color_ramp.elements[1].position=.85
    c.color_ramp.elements[1].color=(*b,1)
    nt.links.new(n.outputs["Fac"],c.inputs["Fac"])
    nt.links.new(c.outputs["Color"],sh.inputs["Base Color"])
    bq=nt.nodes.new("ShaderNodeBump")
    bq.inputs["Strength"].default_value=.15 if surface_detail else .27
    bq.inputs["Distance"].default_value=.001
    nt.links.new(n.outputs["Fac"],bq.inputs["Height"])
    nt.links.new(bq.outputs["Normal"],sh.inputs["Normal"])
    return m

def ring_witness(m):
    # Cored edible annulus, carried on the shaft with the cutter's own feed pitch.
    # Give the upright peel knife reserved space before starting the visible specimen.
    M=Mesh()
    seq=[]
    for i in range(786):
        u=.195+4.35*i/785
        t=PHI+math.tau*u
        z=lead(u)+1.36
        a=17.83+.16*math.sin(t*3+u)+.10*math.cos(t*7)
        b=39.82+.28*math.sin(t*5+.2*u)+.10*math.cos(t*11)
        Q=[(a+.47,0.),(a+.14,.17),(a,.43),(a,8.78),(a+.17,9.29),(a+.59,9.52),
           (b-.62,9.52),(b-.18,9.32),(b,8.81),(b,.52),(b-.17,.22),(b-.53,.02)]
        seq.append([(*polar(r,t),z+h) for r,h in Q])
    M.add(seq)
    M.put("Temporary intact edible pineapple spiral",m)

def cut_husk(cx,cy,skin,eye,fruit):
    M=Mesh(); seq=[]
    P=[(0.,0.,False),(42.8,0.,False),(46.1,.42,False),(48.1,1.35,False)]
    for i in range(76):
        z=2.1+81.09*i/75
        u=z/83.2
        R=48.6+7.6*math.sin(u*math.pi*.75)**.76-.50*u
        P.append((R,z,True))
    P += [(53.53,84.17,False),(51.33,84.34,False),(46.1,84.29,False),(42.22,84.05,False),
          (41.43,83.23,False),(41.35,81.28,False),(41.18,73.07,False),
          (40.99,57.8,False),(40.86,39.1,False),(40.88,21.6,False),(40.81,13.43,False),
          (39.89,10.90,False),(37.73,9.63,False),(33.80,9.12,False),(0.,9.02,False)]
    for r,z,pat in P:
        if r==0.:
            seq.append([(cx,cy,z)]);continue
        ring=[]
        for i in range(196):
            t=math.tau*i/196
            v=.43*math.cos(t*4+.011*z)+.21*math.sin(t*9+.023*z)
            if pat:
                w=max(0.,math.cos(10*t-.212*z))*max(0.,math.cos(10*t+.212*z))
                v+=.86*w**2
            x,y=polar(r+v,t)
            ring.append((cx+x,cy+y,z))
        seq.append(ring)
    M.add(seq)
    ob=M.put("Temporary separate pineapple rind cup",skin)
    ob.data.materials.append(eye)
    ob.data.materials.append(fruit)
    for f in ob.data.polygons:
        v=f.center*1000
        x,y,z=v.x-cx,v.y-cy,v.z
        phi=math.atan2(y,x)
        if math.hypot(x,y)<44.0 or z>83.25:
            f.material_index=2
        elif 3.2<z<82.42 and max(0.,math.cos(10*phi-.212*z))*max(0.,math.cos(10*phi+.212*z))>.35:
            f.material_index=1

def witness_use():
    yellow=fruit_color("Temporary bright pineapple flesh",(.584,.313,.055),(.866,.632,.165),.412)
    green=fruit_color("Temporary olive-brown rough pineapple eye rind",(.132,.098,.045),(.276,.198,.073),.782,False)
    copper=fruit_color("Temporary warmer golden husk scales",(.227,.145,.068),(.39,.293,.120),.706,False)
    ring_witness(yellow)
    cut_husk(110.,6.5,green,copper,yellow)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        witness_use()

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.132,.140,.113),.85))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.146,-.232,.262),31,.281,.165,(1,.949,.876)),
        ((.142,.147,.246),19,.201,.143,(.902,.951,1)),
        ((.122,-.165,.119),6.6,.142,.082,(1,.954,.894))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.098))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.120),(.105,-.261,.115),.370),
        "detail": ((0,0,.030),(.092,-.151,.112),.136),
        "use": ((.041,0,.119),(.123,-.285,.132),.391),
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
        orient=orient @ Quaternion((0,0,1),math.radians(-3.1))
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
    scene.view_settings.exposure=-1.19
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h131-render-",dir=out) as tmpdir:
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
    print("H131 PNG SAVED",dest,flush=True)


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

# END H131 RECIPE

# END H131 RECIPE

# END H131 RECIPE
