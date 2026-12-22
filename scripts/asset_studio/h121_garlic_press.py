"""H121 - "Sage Mill": a hand garlic press with a genuine removable sieve.
Two molded grips, a lapped rear hinge, swept cast upper arm with an
integral motion datum, and a separate rounded compression puck in a
cylindrical chamber. Thirty-seven actual stepped open sieve bores.
No crushed garlic, packaging or logos included in exported files.
Use/photo references only: https://www.roesle.com/en/garlic-press-18-cm-71-in/
https://www.oxo.com/oxo-good-grips-garlic-press.html
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|sieve.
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

ASSET="H121"
CX=9.4
PX=-17.0
PZ=8.9
# The annular chamber is open right through the centre under the sieve.
CUP=[(13.65,0),(16.61,0),(17.36,.38),(17.85,1.08),(18.13,2.16),
     (18.25,4.19),(18.31,8.69),(18.50,11.90),(19.34,14.3),
     (20.28,16.1),(21.28,17.96),(21.83,19.58),(21.91,21.45),(21.88,22.78),
     (21.69,23.72),(21.31,24.28),(20.60,24.56),(19.93,24.60),
     (19.57,24.16),(19.43,23.64),(19.42,19.84),(19.35,18.76),(19.21,17.53),
     (18.74,16.45),(17.57,14.93),(16.52,13.44),(15.94,11.90),(15.94,5.02),
     (15.91,3.43),(15.80,2.60),(15.62,2.23),(15.31,2.0),(13.84,2.0),(13.55,1.77),(13.55,.45)]
SIEVE=[(0,2),(14.70,2),(15.22,2.0),(15.52,2.13),(15.64,2.35),
       (15.65,4.02),(15.60,4.34),(15.40,4.55),(15.05,4.6),(0,4.6)]
PUCK=[(0,5.45),(13.45,5.45),(14.07,5.54),(14.45,5.76),(14.60,6.19),
      (14.62,7.52),(14.43,8.03),(14.02,8.28),(13.30,8.36),
      (4.91,8.36),(4.53,8.58),(4.21,9.21),(4.08,11.38),(3.92,26.35),
      (3.82,29.91),(3.63,30.91),(0,30.91)]
PIN=[(-17.2,0),(-17.2,4.42),(-17.0,4.65),(-16.65,4.75),(-16.06,4.63),
     (-15.94,4.22),(-15.90,2.72),(15.90,2.72),(15.94,4.22),(16.06,4.63),
     (16.65,4.75),(17.0,4.65),(17.2,4.42),(17.2,0)]
UPPER=[
 (-12.03,10.21,5.28,1.83),(-12.43,11.63,5.65,2.23),(-14.10,14.79,6.05,2.45),
 (-15.97,18.52,6.59,2.74),(-16.66,22.01,6.95,2.98),(-15.83,25.49,7.28,3.23),
 (-13.24,28.88,7.73,3.41),(-9.53,31.25,8.1,3.65),(-3.54,32.60,8.73,3.89),
 (4.30,33.05,9.56,4.04),(12.65,33.1,10.38,4.13),(24,32.9,10.5,4.0),
 (39.6,31.34,9.77,4.21),(59,29.3,8.64,4.04),(79,27.5,8.35,4.05),
 (102,25.24,8.53,4.09),(125,23.4,8.87,4.14),(146,22.02,8.22,4.10),
 (163,21.83,7.56,3.96),(169.50,21.66,5.72,3.49),(172.06,21.58,2.97,2.40)]
BASE=[
 (26.12,10.,7.05,3.7),(27.01,10.27,9.18,4.21),(29.1,10.43,10.56,4.35),
 (34.00,10.82,9.78,4.11),(47.5,11.07,9.10,3.98),(68.,10.31,8.55,4.07),
 (92.5,9.6,8.54,4.16),(118.,9.1,8.85,4.45),(143.,8.82,8.47,4.53),
 (159.4,8.16,7.82,4.15),(169.26,7.72,5.73,3.82),(171.91,7.74,2.67,2.54)]
GTOP=[(48.2,30.32,7.66,3.05),(50.18,30.25,8.10,3.49),(55.06,29.68,8.93,4.70),
 (60,29.19,9.27,4.97),(76,27.88,9.31,5.20),(102,25.36,9.58,5.22),
 (125,23.62,9.90,5.17),(147,22.22,9.58,5.12),(164,22.04,8.66,4.81),
 (171.58,21.77,5.75,4.06),(173.72,21.57,3.90,3.41),(174.45,21.51,1.79,1.59)]
GBOT=[(48.2,10.79,8.06,3.23),(50.13,10.77,8.55,3.88),(55.12,10.1,9.27,4.62),
 (62,10.0,9.69,5.15),(80,9.93,9.71,5.48),(100,9.45,9.69,5.37),
 (125,8.20,9.70,5.49),(146,6.69,9.38,5.65),(159,5.88,8.80,5.88),
 (168,5.80,6.73,5.80),(171.32,5.92,5.37,5.28),(173.72,6.06,3.46,3.96),
 (174.35,6.21,1.83,2.24)]
HOLES=[(CX+3.54*(q+.5*r),3.54*math.sqrt(.75)*r)
       for q in range(-3,4) for r in range(-3,4) if max(abs(q),abs(r),abs(q+r))<=3]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(p,t):
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(t)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True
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
    haze=.46*np.cos(t*(3*x+6*y))+.33*np.sin(t*(4*x-7*y))
    brush=.48*np.sin(t*(.71*x+181*y))+.34*np.cos(t*(.64*x+247*y))+.17*np.sin(t*(1.12*x+310*y))
    pits=(.5+.5*np.sin(t*(163*x+217*y)))**10
    shell=.4*np.sin(t*(139*x-159*y))+.32*np.cos(t*(210*x+187*y))+.24*np.sin(t*(229*x+207*y))
    steel=material(out,"H121 warm satin pressed stainless",np.array((.494,.461,.400),dtype=np.float32)*
                   (1+(.081*haze+.076*brush)[...,None]),.349+.046*haze+.043*brush,
                   .011*(.29*brush+.15*haze),180.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.76
    grip=material(out,"H121 muted olive tactile sheath",np.array((.240,.302,.204),dtype=np.float32)*
                  (1+(.068*shell+.066*haze-.071*pits)[...,None]),.605+.051*shell+.035*haze,
                  .028*(.23*shell-.28*pits),135.)
    pin=plain("H121 isolated muted brass pin",(.360,.253,.137),.352)
    pin.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.71
    return steel,grip,pin

def corners(a,b,r,steps=7):
    P=[]
    for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(steps):
            t=(i+j/(steps-1))*math.pi/2
            P.append((x+r*math.cos(t),y+r*math.sin(t)))
    return P

def body_cross(P,follow=False):
    R=[]
    for i,(X,Z,Y,H) in enumerate(P):
        a,b=P[max(0,i-1)],P[min(len(P)-1,i+1)]
        U,V=b[0]-a[0],b[1]-a[1]
        L=math.hypot(V,U)
        n=(V/L,-U/L) if follow else (0.,1.)
        R.append([(X+w*n[0],y,Z+w*n[1]) for y,w in corners(Y,H,min(Y*.72,H*.66,3.85))])
    return R

def lathe_z(P,cx=CX,cy=0,n=144):
    return [[(cx+r*math.cos(t),cy+r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))]
            if r else [(cx,cy,z)] for r,z in P]

def lathe_y(P,n=96):
    return [[(PX+r*math.cos(t),y,PZ+r*math.sin(t)) for t in (i*math.tau/n for i in range(n))]
            if r else [(PX,y,PZ)] for y,r in P]

def bearing(a,b,R):
    return [(a,3.15),(a+.31,3.05),(b-.31,3.05),(b,3.15),
            (b,R-.48),(b-.42,R),(a+.42,R),(a,R-.48)]

def brace(y):
    s=1 if y>0 else -1
    return [[(x,Y+y+s*w,z) for Y,z in corners(a,b,min(b*.76,2.3))]
            for x,a,b,w in ((-13.33,2.82,3.65,0),(-11.01,2.84,4.15,0),(-7.48,3.0,4.37,0),
                            (-4.21,3.10,4.66,.5),(-1.72,3.11,4.68,3.15),(2.43,2.95,4.22,6.55))]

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
    def put(self,name,material):
        me=bpy.data.meshes.new(name)
        v=[tuple(w*.001 for w in p) for p in self.v]
        me.from_pydata(v,[],self.f)
        check(not me.validate(),name+" invalid mesh")
        me.update()
        if material:me.materials.append(material)
        unwrap(me,self.flat)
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

def unwrap(mesh,flat=()):
    uv=mesh.uv_layers.get("Brushed-surface chart") or mesh.uv_layers.new(name="Brushed-surface chart")
    for i,p in enumerate(mesh.polygons):
        p.use_smooth=i not in flat and abs(p.normal.z)<.9995
        for l in p.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[l].vertex_index].co
            uv.data[l].uv=(.20+x/.23,.50+(y+.32*z)/.051)

def put(role,rows,m,closed=False):
    S=Mesh();S.add(rows,closed)
    return S.put(ASSET+" "+role,m)

def sieve_geometry(triangulator):
    # One explicit triangulated surface. Reuse each cap boundary vertex
    # on its neighbouring sleeve or the exterior rim, with no Boolean
    # cutter/plane intersections, coincident triangles or repair weld.
    v=[]; f=[]; flat=set()
    def loop(cx,cy,r,z,n):
        o=len(v)
        for j in range(n):
            a=j*math.tau/n
            v.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
        return list(range(o,o+n))
    def join(a,b):
        for i in range(len(a)):
            j=(i+1)%len(a)
            f.extend(((a[i],a[j],b[j]),(a[i],b[j],b[i])))
    outer=[loop(CX,0,r,z,144) for r,z in SIEVE[2:-1]]
    for a,b in zip(outer,outer[1:]):join(a,b)
    low=[outer[0]]; high=[outer[-1]]
    for x,y in HOLES:
        W=[loop(x,y,r,z,24) for r,z in ((1.179,2.0),(1.057,2.28),(1.04,2.54),
                                       (1.04,3.98),(1.078,4.23),(1.167,4.60))]
        for a,b in zip(W,W[1:]):join(a,b)
        low.append(W[0]); high.append(W[-1])
    def cap(cycles,rad):
        loc=[]; E=[]
        for C in cycles:
            start=len(loc)
            loc.extend(C)
            E.extend((start+i,start+(i+1)%len(C)) for i in range(len(C)))
        P=[v[g][:2] for g in loc]
        tests=[]
        for record,(x,y) in zip(cycles[1:],HOLES):
            tests.append((x,y,[(v[a],v[b]) for a,b in zip(record,record[1:]+record[:1])]))
        for tri in triangulator(P,E):
            a,b,c=[P[i] for i in tri]
            x,y=(a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3
            # CDL includes the inside of each constrained loop; discard
            # only triangles whose centroids lie inside the actual polygon.
            if any((x-u)**2+(y-w)**2<=rad*rad and all(
                   (B[0]-A[0])*(y-A[1])-(B[1]-A[1])*(x-A[0])>=-1.e-9 for A,B in sides)
                   for u,w,sides in tests):
                continue
            flat.add(len(f))
            f.append(tuple(loc[i] for i in tri))
    cap(low,1.179); cap(high,1.167)
    links={}
    smallest=float("inf")
    for i,j,k in f:
        a,b,c=v[i],v[j],v[k]
        u=tuple(q-p for p,q in zip(a,b)); w=tuple(q-p for p,q in zip(a,c))
        ux=(u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0])
        area=.5*math.sqrt(sum(t*t for t in ux))
        smallest=min(smallest,area)
        for A,B in ((i,j),(j,k),(k,i)):
            key=min(A,B),max(A,B)
            links[key]=links.get(key,0)+1
    check(set(links.values())=={2} and len(v)-len(links)+len(f)==2-2*len(HOLES),
          "Sieve must be one closed genus-37 mesh with exact port loops")
    check(smallest>1.e-5,f"All plate triangles are well formed; min area {smallest} mm squared")
    return v,f,flat,smallest

def make_sieve(steel):
    from mathutils.geometry import delaunay_2d_cdt
    def triangulator(points,edges):
        verts,_,faces,orig,_,_=delaunay_2d_cdt([Vector(q) for q in points],edges,[],0,1.e-7,True)
        check(len(verts)==len(points) and all(len(s)==1 for s in orig) and
              all(len(t)==3 for t in faces),"Sieve cap vertices and constrained triangles")
        return [tuple(orig[i][0] for i in tri) for tri in faces]
    S=Mesh()
    S.v,S.f,S.flat,min_area=sieve_geometry(triangulator)
    ob=S.put("H121 Sieve | removable perforated plate",steel)
    ob["Hole count"]=len(HOLES)
    ob["Min authored triangle area mm squared"]=min_area
    return ob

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
    steel,grip,pin=pbr(root,out)
    put("Cup | smooth removable-sieve chamber",lathe_z(CUP),steel,True)
    D=Mesh()
    D.add(body_cross(BASE))
    for a,b,c in ((-15.8,-8.70,-12.15),(8.70,15.8,12.15)):
        D.add(lathe_y(bearing(a,b,5.55)),True)
        D.add([[(x,y,z+PZ) for x,y,z in row] for row in brace(c)])
    D.put("H121 Base | lower handle and fork",steel)
    # Distinct fixed fork has five individually closed shells; the handles
    # are represented as overlapping overmolds over their support blanks.
    put("Lower grip | olive molded insert",body_cross(GBOT),grip)
    put("Pin | separate brass hinge rivet",lathe_y(PIN),pin)
    make_sieve(steel)
    D=Mesh();D.add(body_cross(UPPER,True));D.add(lathe_y(bearing(-8.34,8.34,5.63)),True)
    lever=D.put("H121 Lever | upper moving swan",steel)
    P=Vector((PX*.001,0,PZ*.001))
    lever.data.transform(Matrix.Translation(-P))
    lever.location=P
    bpy.context.view_layer.update()
    upper=put("Upper grip | olive molded insert",body_cross(GTOP),grip)
    ram=put("Ram | rounded compression puck",lathe_z(PUCK),steel)
    for b in (upper,ram):
        b.parent=lever
        b.matrix_parent_inverse=lever.matrix_world.inverted()
    lever["Motion"]="Select Lever and rotate local Y negative to open; Ram and Upper grip follow."
    bpy.context.view_layer.update()
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H121 built; audit perforations and cup clearance",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six internally packed 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==3 and len(doc["images"])>=5 and
              all("bufferView" in x and "uri" not in x for x in doc["images"]),"Embedded finishes")
        tex=[m for m in doc["materials"] if "brass hinge" not in m["name"] and "brass pin" not in m["name"]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
            for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual glTF PBR occupancy")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==8 and all(ob.type=="MESH" for ob in sc.objects),
          "Only eight intended tool component meshes")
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

def move(yaw):
    p=Vector((PX*.001,0,PZ*.001))
    return Matrix.Translation(p)@Matrix.Rotation(math.radians(yaw),4,"Y")@Matrix.Translation(-p)

def rigid(ob,M):
    W=ob.matrix_world
    P=[M@(W@v.co) for v in ob.data.vertices]
    return BVHTree.FromPolygons(P,[tuple(f.vertices) for f in ob.data.polygons],all_triangles=False)

def open_ray(tree,x,y):
    _,_,_,d=tree.ray_cast(Vector((x*.001,y*.001,.0016)),Vector((0,0,1)),.0034)
    return d is None

def fit(sc):
    order=("Cup","Base","Lower grip","Pin","Sieve","Lever","Upper grip","Ram")
    names={k:part(sc,k) for k in order}
    G={k:surface(v) for k,v in names.items()}
    cup,base,foot,pin,sieve,lever,grip,ram=[G[k][0] for k in order]
    M={k:v[1] for k,v in G.items()}
    dims=[max(s["hi_mm"][i] for s in M.values())-min(s["lo_mm"][i] for s in M.values()) for i in range(3)]
    check(196.9<dims[0]<197.1 and 43.81<dims[1]<43.83 and 37.15<dims[2]<37.30,
          f"Garlic press envelope {dims}")
    check(all(v["bodies"]==(5 if k=="Base" else 2 if k=="Lever" else 1) for k,v in M.items()),
          "True bowl, separate sieve, two moving and fixed frames, grips and pin")
    a=names["Lever"]
    check(all(names[k].parent==a for k in ("Upper grip","Ram")) and
          max(abs(a.matrix_world.translation.x*1000-PX),abs(a.matrix_world.translation.z*1000-PZ))<.016,
          "The editable pivot and pusher relationship survive both formats")
    A=[i*math.tau/64 for i in range(64)]
    contact=[-3+hit(cup,CX+15.2*math.cos(t),15.2*math.sin(t),-3,(0,0,1)) for t in A]
    foot_z=-3+hit(foot,159.0,0,-3,(0,0,1))
    check(max(map(abs,contact))<.018 and abs(foot_z)<.018,"Grounded bowl ring and handle heel")
    act=[]
    for X,Y in HOLES:
        check(all(open_ray(sieve,X+x,Y+y) for r in (0,.78) for x,y in (polar(r,t) for t in A[::8])),
              "Blocked hole in the physical perforation array")
        act.extend(2*hit(sieve,X,Y,3.2,(*polar(1,t),0)) for t in A[::8])
    check(all(not open_ray(sieve,CX+12.26*math.cos(t),12.26*math.sin(t)) for t in A[::4]),
          "Solid web outside the pin-hole grid")
    check(len(HOLES)==37 and 2.06<min(act)<2.10 and max(act)<2.10,
          f"Thirty-seven actual round bores, diameters range {min(act),max(act)}")
    seat=[]
    for t in A:
        x,y=polar(14.7,t)
        z0=2.08-hit(cup,CX+x,y,2.08,(0,0,-1))
        z1=1.65+hit(sieve,CX+x,y,1.65,(0,0,1))
        seat.append(z1-z0)
    check(max(map(abs,seat))<.013,"Real lower shoulder seating around removable sieve")
    out_margin=[]
    for t in A:
        u,v=polar(1,t)
        # Start just inward of the outer rim (past all perforations).
        s=12.71+hit(sieve,CX+12.71*u,12.71*v,3.61,(u,v,0))
        c=hit(cup,CX,0,10.6,(u,v,0))
        out_margin.append(c-s)
    check(.276<min(out_margin)<.302 and max(out_margin)<.309,"Sieve fits back through the open mouth")
    active=[]
    for t in A:
        u,v=polar(1,t)
        gap=hit(cup,CX,0,6.9,(u,v,0))-hit(ram,CX,0,6.9,(u,v,0))
        active.append(gap)
    check(min(active)>1.28 and max(active)<1.35,"Platen fits inside the cylindrical chamber")
    sieve_top=5.-hit(sieve,CX+12.31,0,5.,(0,0,-1))
    piston_floor=4.99+hit(ram,CX+12.31,0,4.99,(0,0,1))
    check(.84<piston_floor-sieve_top<.86,"The bottom of the working piston cannot strike the sieve")
    P=0.
    for z in range(5,24):
        r=[hit(cup,CX,0,z,(*polar(1,t),0)) for t in A[::2]]
        P+=.5*math.sin(math.tau/len(r))*sum(a*b for a,b in zip(r,r[1:]+r[:1]))/1000
    check(16.8<P<21.3,f"Garlic well serving volume {P:.4f} mL")
    hinge=[]
    for y,b in ((-12.25,base),(0,lever),(12.25,base)):
        hinge.extend(hit(b,PX,y,PZ,(u,0,v))-hit(pin,PX,y,PZ,(u,0,v)) for u,v in (polar(1,t) for t in A))
    check(.319<min(hinge) and max(hinge)<.338,"A real open hinge and running fit")
    poses=(0,7,14,21,28,35,42,50)
    for n in poses:
        motion=move(-n)
        r=rigid(names["Ram"],motion)
        ell=rigid(names["Lever"],motion)
        rubber=rigid(names["Upper grip"],motion)
        for k,b in (("basket",cup),("sieve",sieve),("fixed fork and handle",base),("pin",pin),("lower grip",foot)):
            check(not r.overlap(b) and not ell.overlap(b) and not rubber.overlap(b),
                  f"Moving tool interference with {k} at {n} degrees")
    return dict(dimensions_mm=[round(w,3) for w in dims],meshes=M,
                chamber_volume_sampled_mL=round(P,3),sieve_hole_count=len(HOLES),
                measured_hole_bore_mm=[round(min(act),4),round(max(act),4)],
                measured_sieve_seat_error_max_mm=round(max(map(abs,seat)),5),
                min_sieve_lift_clearance_mm=round(min(out_margin),4),
                min_platen_cup_running_clearance_mm=round(min(active),4),
                compression_bottom_to_sieve_mm=round(piston_floor-sieve_top,4),
                min_hinge_running_clearance_mm=round(min(hinge),4),
                checked_kinematic_open_positions_degrees=list(poses),
                limitations="Static displayed geometry and sampled hinge sweep. Not food contact, force, strain or performance testing.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h121-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H121 QA",json.dumps(qa),flush=True)
    return sc,qa

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view!="hero":
        part(scene,"Lever").rotation_euler.y-=math.radians(48 if view=="detail" else 50)
        if view=="sieve":
            s=part(scene,"Sieve")
            s.location=(.008,-.052,.001)
        bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary grey faded apricot paper",(.183,.161,.151),.86))
    world=bpy.data.worlds.new("Temporary neutral diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.47,.46,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.24
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.11,-.226,.258),24,.30,.17,(1,.946,.848)),
        ((.205,.193,.230),22,.22,.15,(.87,.952,1)),
        ((.19,-.169,.112),8,.164,.117,(1,.967,.895))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((.051,0,.032))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.069,0,.016),(.114,-.249,.154),.241),
        "detail": ((.047,0,.071),(.091,-.271,.148),.292),
        "sieve": ((.017,-.019,.022),(-.092,-.180,.143),.127),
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
    scene.view_settings.exposure=-.93
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h121-render-",dir=out) as tmpdir:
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
    print("H121 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","sieve"),nargs="?",default="hero")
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
