"""H122 - "Willow Mill": zig-zag table-kitchen potato masher.
Original seven-land wire head with smooth return bends, two rising
shoulders, quiet bronze ferrule, warm cherry handle and a true
transverse hanging eye. This is an open mashing grid, not a ricer
or a perforated garlic press. No food, props or branding are exported.
Use and scale references:
https://www.oxo.com/wire-potato-masher.html
https://americanhistory.si.edu/collections/object/nmah_1417721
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
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H122"
WIRE=2.45
TIP=4.45
ROWS=[-33+11*j for j in range(7)]
INX=41.8
FERR=[(9.95,124.60),(10.70,124.60),(11.39,124.84),(11.79,125.38),
      (11.88,126.21),(11.88,136.12),(11.60,137.57),(11.03,138.08),
      (10.45,138.21),(10.20,137.91),(10.02,136.49),(9.97,132.90),
      (9.95,126.21),(9.77,125.56),(9.77,124.94)]
GRIP=[(0,132.85),(8.40,132.85),(9.22,133.06),(9.64,133.46),(9.74,134.80),
      (9.82,136.60),(10.02,138.52),(10.77,144.30),(11.83,154.49),
      (12.87,163.70),(13.95,174.30),(14.62,184.98),(14.79,193.46),
      (14.68,201.55),(14.12,209.08),(13.61,215.44),(13.83,222.55),
      (13.52,228.09),(12.79,232.13),(11.37,235.20),(9.82,236.69),
      (7.66,237.28),(4.53,237.46),(0,237.46)]
EYE_Z=220.5
EYE_R=3.45

def check(ok,m):
    if not ok:
        raise RuntimeError(m)

def write_new(p,t):
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(t)

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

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
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    wave=.42*np.cos(t*(2*x+4.6*y))+.27*np.sin(t*(6*x-2.3*y))+.12*np.cos(t*(12*x+8*y))
    fl=.47*np.sin(t*(x*.63+195*y))+.35*np.cos(t*(x*.84+247*y))+.18*np.cos(t*(x*1.26+117*y))
    steel=material(out,"H122 light hand-brushed stainless",np.array((.553,.516,.469),dtype=np.float32)*
                   (1+(.06*wave+.075*fl)[...,None]),.354+.036*wave+.038*fl,
                   .010*(.33*fl+.15*wave),189.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.79
    shift=.32*np.cos(t*(x*1.38-y*3.12))+.13*np.sin(t*(x*2.92+y*2.4))
    fig=.49*np.sin(t*(.7*x+y*23.+shift))+.42*np.cos(t*(3.21*x+y*48.+.23*wave))
    hair=.40*np.sin(t*(1.66*x+y*118+shift))+.23*np.cos(t*(2*x+y*204))
    pore=(.5+.5*np.cos(t*(1.87*x+189*y+.28*np.sin(t*(x*3.9+y*.73)))))**14
    wood=material(out,"H122 hand-oiled red cherry",np.array((.444,.239,.117),dtype=np.float32)*
                  (1+(.118*fig+.066*wave+.046*hair-.134*pore)[...,None]),
                  .413+.047*fig+.046*pore,.025*(.32*fig+.33*hair-.30*pore),124.)
    sh=wood.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.16
    sh.inputs["Coat Roughness"].default_value=.39
    bronze=plain("H122 warm smoked bronze ferrule",(.366,.205,.108),.397)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.73
    return steel,wood,bronze

def bez(a,b,c,d,n):
    R=[]
    for i in range(n):
        t=i/n
        w=1-t
        R.append(tuple(w**3*p+3*w*w*t*q+3*w*t*t*r+t**3*s for p,q,r,s in zip(a,b,c,d)))
    return R

def points():
    a=(-TIP,0,134.2)
    b=(-11.25,-4.5,104.)
    c=(-46.3,-30.5,21.5)
    d=(-INX,-33.,WIRE)
    shoulder=bez(a,(-TIP,0,124),(-5.5,-.4,112.88),b,28)+\
             bez(b,(-21.1,-11.50,88.8),(-40.,-24.1,65.0),c,45)+\
             bez(c,(-48.6,-33,8.0),(-48.7,-33,WIRE),d,34)
    P=shoulder[:]
    start=len(P)+8
    for j,y in enumerate(ROWS):
        sign=1 if j%2==0 else -1
        P.extend([(-sign*INX+sign*2*INX*i/40,y,WIRE) for i in range(41)])
        if j<6:
            P.extend([(sign*(INX+5.5*math.sin(t)),y+5.5*(1-math.cos(t)),WIRE)
                     for t in (k*math.pi/24 for k in range(1,24))])
    P.extend([(-x,-y,z) for x,y,z in shoulder[::-1]])
    return P,start

def add(a,b,s=1.):
    return tuple(x+s*y for x,y in zip(a,b))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    x,y,z=a
    u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u

def norm(v):
    q=math.sqrt(dot(v,v))
    check(q>1e-11,"A regular tangent is required")
    return tuple(x/q for x in v)

def pipe():
    P,k=points()
    t=[norm(add(P[min(len(P)-1,i+1)],P[max(0,i-1)],-1)) for i in range(len(P))]
    n=[None]*len(P)
    n[k]=(0,0,1)
    for step in (1,-1):
        for i in range(k+step,len(P) if step==1 else -1,step):
            old=n[i-step]
            n[i]=norm(add(old,t[i],-dot(old,t[i])))
    out=[]
    for C,T,N in zip(P,t,n):
        B=cross(T,N)
        out.append([add(add(C,N,WIRE*math.cos(a)),B,WIRE*math.sin(a))
                    for a in (i*math.tau/24 for i in range(24))])
    return out

def shell_z(P,n=192):
    return [[(r*math.cos(t),r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))]
            if r else [(0,0,z)] for r,z in P]

def outside_grip(a,z,r=None):
    if r is None:
        for (r0,z0),(r1,z1) in zip(GRIP,GRIP[1:]):
            if z1>z0 and z0-1.e-9<=z<=z1+1.e-9:
                t=(z-z0)/(z1-z0)
                r=r0+(r1-r0)*t
                break
        else:
            raise RuntimeError(f"Handle profile outside authored Z range: {z}")
    fac=.025*max(0,min(1,(z-136)/24,(234-z)/16))
    r*=1+fac*math.cos(8*a)
    return r*math.cos(a),.936*r*math.sin(a),z

def handle_geometry(triangulator):
    # Interrupt only two angular sectors at the hanger. Each bridge
    # between a patch and the true bore reuses the exact same vertices;
    # no Boolean seams or coplanar sliver pieces survive to GLB.
    N=168
    z0,z1=215.44,228.09
    active=(30,54,114,138)
    P=[];F=[];flat=set()
    zlist=[z for r,z in GRIP]
    i0,i1=zlist.index(z0),zlist.index(z1)
    rings=[]
    for r,z in GRIP:
        start=len(P)
        N1=N if r else 1
        P.extend(outside_grip(i*math.tau/N,z,r) for i in range(N1))
        rings.append(list(range(start,start+N1)))
    def add_face(t,fl=False):
        if fl:flat.add(len(F))
        F.append(t)
    def quad(a,b,c,d):
        add_face((a,b,c));add_face((a,c,d))
    for row,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(N):
            k=(j+1)%N
            if len(a)==1:add_face((a[0],b[k],b[j]))
            elif len(b)==1:add_face((a[j],a[k],b[0]))
            elif not (i0<=row<i1 and (active[0]<=j<active[1] or active[2]<=j<active[3])):
                quad(a[j],a[k],b[k],b[j])
    turn=[k*math.tau/96 for k in range(96)]
    mouths=[]
    for j0,j1 in (active[:2],active[2:]):
        a0,a1=j0*math.tau/N,j1*math.tau/N
        border=[(i0,j) for j in range(j0,j1+1)]+[(i,j1) for i in range(i0+1,i1+1)]+[
                (i1,j) for j in range(j1-1,j0-1,-1)]+[(i,j0) for i in range(i1-1,i0,-1)]
        I=[rings[i][j] for i,j in border]
        Q=[(14*j*math.tau/N,zlist[i]) for i,j in border]
        H=[]
        hid=[]
        increasing=outside_grip(a1,EYE_Z)[0]>outside_grip(a0,EYE_Z)[0]
        for t in turn:
            x,z=3.76*math.cos(t),EYE_Z+3.76*math.sin(t)
            lo,hi=a0,a1
            for i in range(45):
                mid=(lo+hi)*.5
                if (outside_grip(mid,z)[0]<x)==increasing:
                    lo=mid
                else:
                    hi=mid
            u=(lo+hi)*.5
            hid.append(len(P))
            P.append(outside_grip(u,z))
            H.append((14*u,z))
        Q+=H
        B=len(I)
        I+=hid
        E=[(k,(k+1)%B) for k in range(B)]+[(B+k,B+(k+1)%len(H)) for k in range(len(H))]
        neighbours=list(zip(H,H[1:]+H[:1]))
        for tri in triangulator(Q,E):
            u=sum(Q[j][0] for j in tri)/3
            z=sum(Q[j][1] for j in tri)/3
            # The angular transform can produce a shallow local concavity
            # where the handle radius slope changes. Use full even/odd
            # loop classification, not a convex arc assumption.
            inside=False
            for a,b in neighbours:
                if (a[1]>z)!=(b[1]>z) and u<a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]):
                    inside=not inside
            if not inside:
                add_face(tuple(I[j] for j in tri))
        mouths.append(hid)
    path=[mouths[0]]
    for r,Y in ((3.62,11.82),(3.47,10.97),(3.45,10.28),(3.45,-10.28),
                (3.47,-10.97),(3.62,-11.82)):
        j=len(P)
        path.append(list(range(j,j+len(turn))))
        P.extend((r*math.cos(t),Y,EYE_Z+r*math.sin(t)) for t in turn)
    path.append(mouths[1])
    for a,b in zip(path,path[1:]):
        for i in range(len(turn)):
            j=(i+1)%len(turn)
            quad(a[i],a[j],b[j],b[i])
    # Discard the original lattice vertices internal to the two cut-out
    # patches; all surviving patch boundary vertices remain shared.
    used=sorted({j for tri in F for j in tri})
    kept={j:i for i,j in enumerate(used)}
    P=[P[j] for j in used]
    F=[tuple(kept[j] for j in tri) for tri in F]
    links={}
    area_min=float("inf")
    for i,j,k in F:
        n=cross(add(P[j],P[i],-1),add(P[k],P[i],-1))
        area_min=min(area_min,.5*math.sqrt(dot(n,n)))
        for u,v in ((i,j),(j,k),(k,i)):
            e=min(u,v),max(u,v)
            links[e]=links.get(e,0)+1
    check(set(links.values())=={2} and len(P)-len(links)+len(F)==0,
          "Cherry handle must be a single watertight shell of genus one")
    check(area_min>1.e-5,f"All bored-handle triangles positive and regular; min {area_min:.8f} mm squared")
    return P,F,flat,area_min

def make_handle(wood):
    from mathutils.geometry import delaunay_2d_cdt
    def triangulator(q,e):
        verts,_,faces,orig,_,_=delaunay_2d_cdt([Vector(p) for p in q],e,[],0,1.e-7,True)
        check(len(verts)==len(q) and all(len(a)==1 for a in orig) and
              all(len(f)==3 for f in faces),"Regular capped wood patch boundaries")
        return [tuple(orig[j][0] for j in f) for f in faces]
    S=Mesh()
    S.v,S.f,S.flat,m=handle_geometry(triangulator)
    ob=S.put("H122 Handle | oiled cherry palm grip",wood,wood=True)
    ob["Minimum triangle area mm squared"]=m
    return ob

def plug(sign):
    R=[("hole",3.02,126.38),("hole",2.92,126.73),("hole",2.92,132.42),
       ("hole",3.04,132.85),("shell",9.56,132.85),("shell",9.70,132.42),
       ("shell",9.70,126.72),("shell",9.56,126.38)]
    rows=[]
    for w,r,z in R:
        row=[]
        for j in range(112):
            t=j*math.tau/112
            u,v=math.cos(t),math.sin(t)
            if w=="hole":
                d=r
            else:
                d=-TIP*u+math.sqrt((TIP*u)**2+r*r-TIP*TIP)
                if u<0:d=min(d,(TIP-.073)/(-u))
            row.append(((TIP+d*u)*sign,d*v,z))
        rows.append(row)
    return rows


class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
    def add(self,rows,close=False):
        rings=[]
        n=max(map(len,rows))
        for row in rows:
            o=len(self.v)
            self.v.extend(row)
            rings.append(list(range(o,len(self.v))))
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
    def put(self,name,mat,wood=False):
        m=bpy.data.meshes.new(name)
        m.from_pydata([tuple(w*.001 for w in a) for a in self.v],[],self.f)
        check(not m.validate(),name+" invalid mesh")
        m.update()
        if mat:m.materials.append(mat)
        unwrap(m,self.flat,wood)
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

def unwrap(m,flat=(),wood=False):
    uv=m.uv_layers.get("Long brushed or cherry face") or m.uv_layers.new(name="Long brushed or cherry face")
    for i,p in enumerate(m.polygons):
        p.use_smooth=i not in flat
        for j in p.loop_indices:
            x,y,z=m.vertices[m.loops[j].vertex_index].co
            uv.data[j].uv=((z-.132)/.125,.5+(x+.13*y)/.039) if wood else (
                .5+x/.124+.14*z/.161,.5+y/.107+.23*z/.192)

def put(role,rows,m,closed=False,wood=False):
    v=Mesh();v.add(rows,closed)
    return v.put(ASSET+" "+role,m,wood)

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    flag=out.parent/".gitignore"
    if not flag.exists():
        write_new(flag,"*\n")
    check(flag.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    steel,wood,br=pbr(root,out)
    put("Wire | continuous seven-land stainless head",pipe(),steel)
    put("Ferrule | smoked bronze collar",shell_z(FERR),br,True)
    v=Mesh()
    for s in (-1,1):
        v.add(plug(s),True)
    v.put("H122 Inserts | dual steel wire sockets",steel)
    make_handle(wood)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H122 built; audit both editable formats then render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K brush and wood channels")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"Header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==4 and all("mesh" in n for n in doc["nodes"]) and
              len(doc["materials"])==3 and len(doc["images"])>=5 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only real product nodes and PBR")
        tex=[m for m in doc["materials"] if "ferrule" not in m["name"]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
                for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Texture slots")
        # In this unsaved fresh background process, clear only Blender's
        # standard template items, never something from the checked GLB.
        allowed={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in allowed,"Unexpected object before isolated import")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==4 and all(o.type=="MESH" for o in sc.objects),"Only four editable tool mesh groups")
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

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None

def fit(sc):
    order=("Wire","Ferrule","Inserts","Handle")
    mats={k:surface(part(sc,k)) for k in order}
    wire,ferr,soc,wood=[mats[k][0] for k in order]
    m={k:v[1] for k,v in mats.items()}
    lo=[min(s["lo_mm"][i] for s in m.values()) for i in range(3)]
    hi=[max(s["hi_mm"][i] for s in m.values()) for i in range(3)]
    size=[b-a for a,b in zip(lo,hi)]
    check(99.38<size[0]<102.1 and 70.87<size[1]<71.02 and 237.43<size[2]<237.49,
          f"Masher upright dimensions {size}")
    check(all(v["bodies"]==(2 if k=="Inserts" else 1) for k,v in m.items()),
          "A single continuous wire tool head, wooden handle, ferrule and twin inserts")
    floors=[]
    for y in ROWS:
        for x in (-34,-22,-12,0,12,22,34):
            floors.append(-2+hit(wire,x,y,-2,(0,0,1)))
    check(max(map(abs,floors))<.017,"Planar wire spans really reach the vessel bottom")
    holes=[]
    for y,z in zip(ROWS,ROWS[1:]):
        yy=(y+z)*.5
        for x in (-31.,-23.,-11.,0.,11.,23.,31.):
            check(clear(wire,(x,yy,-2),(0,0,1),14.2),"Clear intervals between the head lands")
            holes.append(hit(wire,x,yy,WIRE,(0.,-1.,0.))+hit(wire,x,yy,WIRE,(0.,1.,0.)))
    check(min(holes)>6.08 and max(holes)<6.19,"The head is an open six-channel pressure grid")
    A=[i*math.tau/36 for i in range(36)]
    for r in (0.,1.,1.95,2.62):
        for a in A[::4]:
            u,v=polar(r,a)
            check(clear(wood,(u,-20,EYE_Z+v),(0,1,0),40.),"Hanging eye through real cherry length")
    for x in (-6,6):
        check(not clear(wood,(x,-20,EYE_Z),(0,1,0),40.),"Substantial timber both sides of the hanger")
    diam=[]
    for t in A:
        u,v=polar(1,t)
        diam.append(2*hit(wood,0,0,EYE_Z,(u,0,v)))
    check(6.88<min(diam)<6.93 and max(diam)<6.94,"A real clear cross-bore for an ordinary hanging hook")
    stepped=[]
    for z in (127.3,129.99,131.3):
        for sg in (-1,1):
            x=sg*TIP
            for t in A:
                u,v=polar(1,t)
                stepped.append(hit(soc,x,0,z,(u,v,0))-hit(wire,x,0,z,(u,v,0)))
    check(.24<min(stepped)<.60 and max(stepped)<.73,
          f"Both physical wire ends pass inside their steel sockets, {min(stepped),max(stepped)}")
    length=0.
    C,_=points()
    for a,b in zip(C,C[1:]):length+=math.dist(a,b)
    roof=[]
    for s in (-1,1):
        for x,y in ((s*7.8,0),(s*6.4,2.4),(s*2.02,4.4)):
            t=133.4-hit(soc,x,y,133.4,(0,0,-1))
            n=132.76+hit(wood,x,y,132.76,(0,0,1))
            roof.append(n-t)
    check(max(map(abs,roof))<.013,"Actual wood seating plane against the two concealed inserts")
    ring=hit(ferr,0,0,130.0,(1,0,0))
    check(9.94<ring<9.99,"A real hollow ferrule enclosing the rod sockets")
    return dict(dimensions_mm=[round(v,3) for v in size],meshes=m,continuous_rod_centreline_mm=round(length,4),
                estimated_wire_diameter_mm=4.9,surface_contact_rays=len(floors),
                true_head_lands=7,head_open_intervals=6,open_interval_tests=len(holes),
                interval_opening_mm=[round(min(holes),4),round(max(holes),4)],
                true_hanging_eye_mm=[round(min(diam),4),round(max(diam),4)],
                rod_to_socket_clearance_mm=[round(min(stepped),4),round(max(stepped),4)],
                max_foot_error_mm=round(max(map(abs,floors)),5),wood_seat_tolerance_mm=round(max(map(abs,roof)),4),
                limitations="Static visual utensil, no force, cookware scratch, heat or applied food-contact testing.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h122-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H122 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary shale grey-blue seamless",(.141,.186,.192),.87))
    world=bpy.data.worlds.new("Temporary neutral kitchen studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.505,.506,.505,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.24
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.24,-.31,.40),73,.36,.31,(1,.946,.863)),
        ((.36,.26,.349),55,.25,.22,(.886,.949,1)),
        ((.17,-.255,.136),17,.23,.131,(1,.946,.857))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx; ob.data.size_y=sy; ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.119))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.115),(.201,-.367,.155),.335),
        "detail": ((0,0,.040),(-.103,-.189,.167),.163),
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
    with tempfile.TemporaryDirectory(prefix=".h122-render-",dir=out) as tmpdir:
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
    print("H122 PNG SAVED",dest,flush=True)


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
