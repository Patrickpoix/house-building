"""H193 | 'Orchard Arc': Hawthorne-style spring ice strainer.
Original continuous pressed pour plate with two rests, an open spring
mount, eight genuine drain outlets, two physical keeper slots, and a
warm cherry grip. Continuous 62-turn coil on an actual curved mounting
wire. A shaker-sized witness tin, ice, soft drink and stream are temporary.
Geometry only: no measured straining, fluid, elasticity or food claims.
https://cocktailkingdom.com/products/koriko-hawthorne-strainer-stainless-steel
https://www.oxo.com/shop/coffee-beverage/barware/steel-cocktail-strainer.html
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

ASSET="H193"
ROLES=("Plate","Coil","Keeper","Grip")
MATS=("H193 pale brass satin stainless","H193 toasted cherry grip")
N=576
R0=40.31
H0=5.36
COILS=62
COIL_R=4.01
WIRE=.459
ANG=2.51
DCK=140.625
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
    x,y=q[None,:],q[:,None];t=math.tau
    fog=.55*np.sin(t*(4.87*x-2.95*y))+.28*np.cos(t*(8.69*x+11.4*y))
    grit=.49*np.sin(t*(147.67*x+232.8*y))+.37*np.cos(t*(312.6*x-168.7*y))
    metal=.52*np.cos(t*(186.3*y+13.71*x+.23*fog))+.38*np.sin(t*(328.76*y-9.87*x))
    drift=.58*np.sin(t*(2.71*x-1.39*y))+.25*np.cos(t*(4.61*x+1.43*y))
    grain=.53*np.sin(t*(76.18*y+1.29*x+.72*drift))+.29*np.cos(t*(142.37*y-5.63*x))
    dots=np.clip(.63*np.cos(t*(173.71*y-6.01*x))+.47*np.sin(t*(192.89*x-80.29*y))-.848,0.,1.)
    M=material(out,MATS[0],np.array((.431,.369,.282),dtype=np.float32)*
               (1+(.055*metal+.056*fog+.039*grit)[...,None]),
               .326+.051*metal+.047*grit,.0069*(.66*metal+.19*grit),70.)
    b=M.node_tree.nodes["Principled BSDF"];b.inputs["Metallic"].default_value=.963
    b.inputs["Coat Weight"].default_value=.149;b.inputs["Coat Roughness"].default_value=.408
    W=material(out,MATS[1],np.array((.209,.094,.051),dtype=np.float32)*
               (1+(.184*grain+.106*drift+.089*fog-.207*dots)[...,None]),
               .422+.051*grain+.073*dots,.0133*(.65*grain+.18*grit-.70*dots),73.)
    b=W.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value=.192;b.inputs["Coat Roughness"].default_value=.382
    return M,W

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

def ease(q):
    x=min(1.,max(0.,q));return x*x*(3.-2.*x)

def ang(a):
    return (a+math.pi)%math.tau-math.pi

def ton(t):
    def bump(d,w,p):return max(0.,1.-(d/w)**2)**p
    xv=54.69*bump(ang(t-math.pi),.208,2.41)
    wings=6.69*(bump(ang(t-.934),.227,3.2)+bump(ang(t+.934),.227,3.2))
    leaf=.66*math.cos(2*t+.24)+.23*math.cos(4*t-.42)
    return 45.83+xv+wings+leaf

def panel(r,t,lower=False):
    rr=r+ease((r-33.0)/12.83)*(ton(t)-45.83)
    x,y=rad(rr,t)
    p=ease((r-29.5)/15.9)
    lip=.61*p*max(0.,math.cos(t))**8
    marker=.28*p*math.cos(3*t+.83)
    shoulder=.21*ease((-x-39.)/50.)
    z=11.42+lip+marker+shoulder-.13*(r/45.83)**2
    if lower:z-=1.269+.091*ease((r-35)/11.)
    return x,y,z

def disk():
    n=N;m=Mesh()
    P=(0.,5.91,11.91,15.56,17.15,18.55,20.12,21.71,22.74,24.93,
       26.8,29.06,30.62,32.07,33.69,34.79,36.52,38.29,39.35,40.52,41.60,
       42.84,44.03,44.72,45.21,45.51,45.83)
    A0=[j*math.tau/n for j in range(n)]
    def ring(r,flag):return [(0.,0.,panel(0.,0.,flag)[2])] if r==0. else [panel(r,t,flag) for t in A0]
    T=[m.loop(ring(r,False)) for r in P]
    B=[m.loop(ring(r,True)) for r in P]
    slots=[]
    for band in ((4,8),(11,15)):
        for a in (-.683,-.235,.235,.683):slots.append((*band,round(a*n/math.tau),10))
    for a in (-2.535,2.535):slots.append((18,20,round(a*n/math.tau),5))
    for i in range(len(P)-1):
        omit=[j%n for lo,hi,k,w in slots if lo<=i<hi for j in range(k-w,k+w)]
        m.join(T[i],T[i+1],omit);m.join(B[i+1],B[i],omit)
    S=[]
    for r,w in ((45.91,.185),(45.92,.532),(45.92,.966),(45.89,1.189)):
        S.append(m.loop([(x,y,z-w) for x,y,z in (panel(r,t) for t in A0)]))
    U=[T[-1]]+S+[B[-1]]
    for a,b in zip(U,U[1:]):m.join(a,b)
    for lo,hi,k,w in slots:
        indices=[j%n for j in range(k-w,k+w+1)]
        def border(Q):
            return ([Q[lo][i] for i in indices]+[r[indices[-1]] for r in Q[lo+1:hi]]
                    +[Q[hi][i] for i in reversed(indices)]+[r[indices[0]] for r in Q[hi-1:lo:-1]])
        d,e=border(T),border(B);rings=[d]
        r0=(P[lo]+P[hi])*.5;t0=k*math.tau/n
        ri=[P[lo]]*len(indices)+[P[k] for k in range(lo+1,hi)]+[P[hi]]*len(indices)+[P[k] for k in range(hi-1,lo,-1)]
        ti=[A0[i] for i in indices]+[A0[indices[-1]]]*(hi-lo-1)+[A0[i] for i in reversed(indices)]+[A0[indices[0]]]*(hi-lo-1)
        for depth in (.17,.99):
            Q=[]
            for r,t in zip(ri,ti):
                rp=r0+(r-r0)*.928;tp=t0+ang(t-t0)*.949
                x,y,z=panel(rp,tp)
                Q.append((x,y,z-depth))
            rings.append(m.loop(Q))
        rings.append(e)
        for a,b in zip(rings,rings[1:]):m.join(a,b)
    used=sorted({v for f in m.f for v in f});R={k:j for j,k in enumerate(used)}
    m.v=[m.v[i] for i in used];m.f=[tuple(R[k] for k in reversed(f)) for f in m.f]
    return m

def spring_curve(f):
    a=ANG*(2*f-1.)
    b=math.tau*COILS*f+.438
    return (*rad(R0+COIL_R*math.cos(b),a),H0+COIL_R*math.sin(b))

def swept(fun,r,n,facets=16):
    def unit(q):
        w=math.sqrt(sum(a*a for a in q));return tuple(a/w for a in q)
    def cross(A,B):return (A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0])
    Q=[]
    for i in range(n+1):
        f=i/n;P=fun(f)
        p=fun(max(0.,f-.000015));q=fun(min(1.,f+.000015))
        w=unit(tuple(b-a for a,b in zip(p,q)))
        o=(P[0],P[1],0.)
        u=unit(cross(w,o));v=cross(w,u)
        Q.append([tuple(p+r*(a*math.cos(t)+b*math.sin(t)) for p,a,b in zip(P,u,v))
                  for t in (j*math.tau/facets for j in range(facets))])
    m=Mesh();m.add(Q);return m

def coil():
    # A frame near vertical tangents uses the radial baseline to avoid
    # phase jumps between two unrelated cross-section coordinate choices.
    def unit(q):
        w=math.sqrt(sum(a*a for a in q));return tuple(a/w for a in q)
    def cross(A,B):return (A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0])
    R=[]
    n=3072
    for i in range(n+1):
        f=i/n;a=ANG*(2*f-1.);P=spring_curve(f)
        A=spring_curve(f-.000017);B=spring_curve(f+.000017)
        t=unit(tuple(v-u for u,v in zip(A,B)))
        u=unit(cross(t,(*rad(1.,a),0.)));v=cross(t,u)
        R.append([tuple(p+WIRE*(b*math.cos(w)+c*math.sin(w)) for p,b,c in zip(P,u,v))
                  for w in (j*math.tau/14 for j in range(14))])
    m=Mesh();m.add(R);return m

def keeper():
    # A U cradle terminating in two vertical legs that pass into the real
    # shoulder slots. Swept first and last stations are closed metal.
    def crv(f):
        if .043<f<.957:
            p=(f-.043)/.914
            return (*rad(R0,-2.51+p*5.02),H0)
        v=f/.043 if f<=.043 else (1.-f)/.043
        d=1.-v
        x,y=rad(R0+.15*d,(-1. if f<=.043 else 1.)*(2.51+.025*ease(d)))
        return x,y,H0+6.93*d*d
    return swept(crv,.618,560,16)

def grip():
    m=Mesh();Q=[]
    for j in range(74):
        f=j/73.
        x=-95.12+45.18*f
        w=.68+4.26*math.sin(math.pi*f)**.66+1.42*f
        def row(a):
            y=w*math.cos(a)
            p=math.hypot(x,y);t=math.atan2(y,x)
            # Invert the physical r-map to seat the grip on the drawn tongue.
            lo,hi=0.,45.83
            for _ in range(18):
                r=.5*(lo+hi);X,Y,Z=panel(r,t)
                if math.hypot(X,Y)<p:lo=r
                else:hi=r
            z=panel(.5*(lo+hi),t)[2]
            rr=(.5+.5*math.sin(a))*(1.96+1.19*math.sin(math.pi*f)**1.23)
            return x,y,z+.056+rr
        Q.append([row(i*math.tau/40) for i in range(40)])
    m.add(Q);return m

def product(root,out):
    s,w=pbr(root,out)
    for k,q,m,n in (
        ("Plate",disk(),s,"continuous scooped press plate, two cup rests, eight outlets and two true keeper sockets"),
        ("Coil",coil(),s,"independent 62-turn wire blocker around the working crescent"),
        ("Keeper",keeper(),s,"real U spring support thread and two shoulder hooks"),
        ("Grip",grip(),w,"contoured cherry finger saddle on integral spatula"),
    ):
        q.put(k+" | "+n,m,lambda _,x,y,z,p,me:(.5+x*6.17+z*.98,.5+y*9.12+z*3.52))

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
    print("H189 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K rose bronze and wool maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded bronze metal and wool PBR diffuse, roughness and normal")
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
    T={k:surface(part(sc,k)) for k in ROLES}
    Q={k:v for k,(_,v) in T.items()}
    for k,q in Q.items():
        gt=-18 if k=="Plate" else 2
        check(q["bodies"]==1 and q["euler"]==gt,k+" wholly closed multi-opening topology")
    P,C,K,W=(T[k][0] for k in ROLES)
    U,D=(0.,0.,1.),(0.,0.,-1.)
    holes=0;keepers=[];coilslots=0;mouth=[];seat=[];pad=[]
    for qa in (-.683,-.235,.235,.683):
        a=round(qa*N/math.tau)*math.tau/N
        for h in (-.056,.0,.056):
            u=a+h
            for r1,r2 in ((17.63,22.14),(29.53,34.21)):
                for r in (r1,(r1+r2)/2.,r2):
                    x,y=rad(r,u)
                    check(clear(P,(x,y,7.4),U,8.08),"Each of eight actual draining windows traverses the formed plate")
                    holes+=1
        for r in (14.97,24.05,27.33,36.59):
            x,y=rad(r,a)
            check(not clear(P,(x,y,7.4),U,8.08),"Functioning structural webs separate drain windows")
    for d in (-1.,1.):
        # Each end wire lies inside one actual stamped keeper port.
        a=d*2.535
        for j in (-.024,0.,.024):
            x,y=rad(40.49,a+j)
            check(clear(P,(x,y,8.2),U,6.2),"Two physically punched spring mounting slots")
        x,y=rad(R0+.149,a)
        q=14.4-hit(K,x,y,14.4,D)
        check(11.93<q<12.58,"Spring keeper leg really stands through the plate")
        keepers.append(q)
    for j in range(1,COILS):
        f=(j-.438/math.tau)/COILS
        x,y,z=spring_curve(f);r=math.hypot(x,y);a,b=x/r,y/r
        # Outside tangent slices through the physical outer arcs at all turns.
        rn=50.-hit(C,50.*a,50.*b,H0,(-a,-b,0.))
        check(44.52<rn<44.85,"Real independent side-wall spring metal")
        mouth.append(rn)
        f=(j+.25-.438/math.tau)/COILS
        a=ANG*(2*f-1.)
        x,y=rad(1.,a)
        check(clear(C,(46.2*x,46.2*y,H0),(-x,-y,0.),12.8),
              "Adjacent major axial spring gaps are real openings")
        coilslots+=1
        z=H0
        k=43.1-hit(K,43.1*x,43.1*y,z,(-x,-y,0.))
        check(R0+.601<k<R0+.63,"Independent curved core supports actual spring")
    for a in (-.982,-.934,-.889,.889,.934,.982):
        x,y=rad(46.04,a)
        z=6.0+hit(P,x,y,6.,U)
        check(.075<DCK+z-150.25<.79,f"Real twin rim rests above the mixing-tin roll: {a:.3f} and {DCK+z-150.25:.6f}mm")
        seat.append(DCK+z-150.25)
    for x in (-91.33,-84.31,-76.28,-68.72,-59.31,-54.32):
        for y in (-.43,.014,.43):
            a=17.4-hit(P,x,y,17.4,D)
            b=7.1+hit(W,x,y,7.1,U)
            check(.047<b-a<.092,f"Cherry finger insert fitted on actual integral tang at {x:.3f} {y:.3f}: {b-a:.6f} mm")
            pad.append(b-a)
    return dict(parts=Q,clear_drain_port_rays=holes,real_keeper_end_heights_mm=[round(z,6) for z in keepers],
                coil_pitch_turns=COILS,clear_coil_channel_count=coilslots,
                actual_outer_spring_radius_range_mm=[round(min(mouth),6),round(max(mouth),6)],
                seated_tin_prong_vertical_mm=[round(min(seat),6),round(max(seat),6)],
                soft_wood_pad_seat_mm=[round(min(pad),6),round(max(pad),6)])

def turning(P,mat,label,origin=(0.,0.,0.),n=220):
    m=Mesh();Q=[];x,y,z=origin
    for r,h in P:
        Q.append([(x,y,z+h)] if not r else [(x+r*math.cos(a),y+r*math.sin(a),z+h) for a in
                                            (j*math.tau/n for j in range(n))])
    m.add(Q);return m.put(label,mat)

def witness_tin(metal):
    return turning(((0.,.19),(26.72,.19),(32.04,.19),(34.19,.69),(35.47,2.58),(35.74,5.96),
        (35.49,9.53),(35.89,14.91),(36.41,22.34),(37.81,41.23),(39.24,59.77),(40.87,80.92),
        (42.66,103.66),(43.69,115.57),(44.64,126.16),(45.39,134.61),(45.94,140.86),(46.31,145.04),
        (46.50,147.27),(46.65,148.15),(46.87,148.62),(47.06,149.12),(47.04,149.58),(46.83,149.96),
        (46.46,150.22),(45.99,150.25),(45.60,150.17),(45.31,149.91),(45.18,149.53),(45.13,149.04),
        (45.02,148.21),(44.97,146.96),(44.85,145.23),(44.71,143.56),(44.57,141.97),(44.34,139.28),
        (44.04,135.73),(43.81,133.08),(43.29,127.13),(42.38,116.71),(41.42,104.73),(39.65,81.92),
        (38.00,60.01),(36.57,41.48),(35.18,23.40),(34.74,17.06),(33.85,9.02),(32.71,6.13),
        (30.47,4.76),(23.88,4.45),(14.41,4.45),(0.,4.45)),metal,"TMP matching H192 nominal mixing tin")

def cup(glass):
    return turning(((0.,.18),(17.47,.18),(23.06,.19),(26.01,.23),(28.30,.54),(29.13,1.08),
        (29.80,2.41),(29.97,4.90),(30.13,8.21),(30.69,17.93),(31.10,25.51),(31.69,33.88),
        (32.42,43.87),(33.15,54.73),(33.72,64.29),(34.14,72.31),(34.28,77.92),(34.15,79.41),
        (33.81,80.27),(33.30,80.51),(32.82,80.37),(32.55,79.91),(32.42,78.93),
        (32.29,73.63),(31.91,66.92),(31.36,56.17),(30.77,46.83),(30.01,36.29),
        (29.51,27.97),(29.00,20.03),(28.58,13.14),(27.92,8.96),(27.21,7.75),(25.72,7.20),
        (19.01,7.15),(11.31,7.14),(0.,7.14)),glass,"TMP clean low glass below the strainer",(-22.4,4.1,0.))

def level(drink):
    return turning(((0.,7.55),(20.42,7.55),(25.44,8.86),(27.12,12.24),(28.01,19.54),
        (28.37,26.54),(28.81,32.64),(29.06,36.72),(28.81,37.43),(28.25,37.56),
        (25.91,37.41),(17.75,37.34),(0.,37.28)),drink,"TMP faintly rose soda in glass",(-22.4,4.1,0.))

def ice(mat,pose):
    m=Mesh()
    for i,(x,y,z,r) in enumerate(((15.7,13.2,126.7,9.42),(9.9,-15.78,125.1,10.19),
             (24.1,1.67,110.43,9.43),(-8.62,6.77,133.1,9.55))):
        Q=[[(x,y,z-r)]]
        def pw(q):return math.copysign(abs(q)**.447,q)
        for j in range(1,24):
            a=j*math.pi/24.;A=pw(math.sin(a));B=pw(math.cos(a))
            Q.append([(x+r*A*pw(math.cos(t)),y+r*A*pw(math.sin(t)),z-r*B+.23*math.cos(4*t+.23))
                          for t in (k*math.tau/40 for k in range(40))])
        Q.append([(x,y,z+r)])
        m.add(Q)
    q=m.put("TMP four retained ice pieces inside the mixing tin",mat)
    q.matrix_world=pose

def theme():
    return (Matrix.Translation((-.0812,.0083,.157))@Matrix.Rotation(.519,4,"Y")@
            Matrix.Translation((0.,0.,-.1497)))

def small_pour(pose,mat):
    A=pose@Vector((.04648,-.00612,.15075))
    m=Mesh();R=[]
    x,y,z=A
    for j in range(93):
        f=j/92.
        r=(.67-.22*f)*(1.+.05*math.cos(15.7*f))
        x1=1000*x+19.8*f-.92*f*f
        y1=1000*y+.62*f
        z1=1000*z+(37.20-1000*z)*f
        R.append([(x1+r*math.cos(t),y1+r*math.sin(t),z1) for t in (k*math.tau/24 for k in range(24))])
    m.add([r[::-1] for r in R]);m.put("TMP illustrated pour staying in glass",mat)

def use_stage():
    metal=plain("TMP muted copper olive mixing tin",(.177,.216,.146),.41)
    glass=plain("TMP clear temperature-neutral short glass",(.956,.978,.999),.106)
    drink=plain("TMP pale persimmon soda",(.564,.255,.104),.232)
    cubes=plain("TMP translucent chilled ice",(.689,.797,.873),.169)
    S=metal.node_tree.nodes["Principled BSDF"];S.inputs["Metallic"].default_value=.77
    for M,w,i in ((glass,.951,1.463),(drink,.421,1.333),(cubes,.597,1.309)):
        S=M.node_tree.nodes["Principled BSDF"]
        S.inputs["Transmission Weight"].default_value=w;S.inputs["IOR"].default_value=i
    P=theme();witness_tin(metal).matrix_world=P
    cup(glass);level(drink);ice(cubes,P);small_pour(P,drink)

SHOTS={
    "hero":((-.028,.001,.009),(.094,-.167,.147),.181),
    "detail":((.020,.000,.009),(.078,-.092,.102),.117),
    "use":((-.0862,.00481,.10024),(.136,-.195,.145),.348),
    "underside":((-.019,.002,.013),(.096,-.157,.121),.178),
}

def stage_pose(sc,view):
    if view=="use":
        P=theme()@Matrix.Translation((0.,0.,.001*DCK))
        for k in ROLES:
            o=part(sc,k);o.matrix_world=P@o.matrix_world
        use_stage()
    elif view=="underside":
        P=Matrix.Translation((0.,0.,.016))@Matrix.Rotation(math.pi,4,"X")
        for k in ROLES:
            o=part(sc,k);o.matrix_world=P@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h193-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H193 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.118,.084,.057),.846))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.163,-.141,.199),19.92,.162,.114,(1,.940,.859)),
        ((.169,.140,.228),19.77,.146,.145,(.908,.949,1)),
        ((.112,-.147,.097),4.61,.122,.145,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.065,-.007,.079) if view=="use" else (-.020,-.004,.010))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.16
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h193-render-",dir=out) as tmpdir:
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
    print("H193 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","underside"),nargs="?",default="hero")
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


# END H193 RECIPE
