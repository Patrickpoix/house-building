"""H165 | "Hearth Six": a compact 3-by-2 deep-drawn muffin tin.
One uninterrupted metal shell, six real blind tapered wells, rolled perimeter
and two genuine oven-mitt grips. Muffins, paper liners and flipped pose are
temporary illustrations; not manufactured cookware or oven certification.
Functional precedents: https://www.nordicware.com/products/naturals-compact-ovenware-muffin-pan/
https://www.nordicware.com/products/naturals-jumbo-muffin-pan/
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

ASSET="H165"
TOP=32.68
UNDER=31.47
X=(-145.,-114.,-38.,38.,114.,145.)
Y=(-76.,0.,76.)
WELLS=tuple((xx,yy) for yy in (-38.,38.) for xx in (-76.,0.,76.))
GRIPS=(-129.5,129.5)
NI=24
ROLES=("Pan",)
MATS=("H165 toasted satin baking face","H165 muted rose-copper outer enamel","H165 cocoa gray well liner")
INSIDE=((TOP,32.17),(32.43,31.88),(31.98,31.49),(31.1,31.),(28.8,30.27),(23.5,28.89),
        (17.4,27.31),(10.52,25.63),(4.18,24.02),(2.68,22.93),(1.76,20.8),(1.63,19.06),(1.60,0.))
OUTSIDE=((UNDER,33.11),(30.65,32.55),(29.82,31.95),(25.5,30.88),(18.5,29.06),(11.1,27.10),
         (5.14,25.67),(2.6,24.53),(1.02,21.24),(.19,19.72),(.19,0.))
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
    cloud=.51*np.cos(t*(4.28*x-4.57*y))+.26*np.sin(t*(9.22*x+7.39*y))
    scratch=.56*np.sin(t*(409*x+2.64*y+.34*cloud))+.31*np.sin(t*(671*x+4.71*y))
    speck=.48*np.cos(t*(184*x+219*y))+.29*np.sin(t*(323*x-429*y))
    pit=(.5+.5*np.sin(t*(206*x+291*y+.29*cloud)))**13
    def coating(i,rgb,rough,amp):
        return material(out,MATS[i],np.array(rgb,dtype=np.float32)*
                        (1+(.064*cloud+.043*scratch+.034*speck-.035*pit)[...,None]),
                        rough+.039*cloud+.039*pit,.012*(.39*speck+.19*scratch-.23*pit),amp)
    top=coating(0,(.454,.300,.171),.428,87.)
    copper=coating(1,(.389,.145,.107),.463,91.)
    dark=coating(2,(.176,.127,.081),.506,89.)
    top.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    copper.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.55
    dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.36
    return top,copper,dark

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
        uv=me.uv_layers.new(name="Pressed substrate and rolled rim charts")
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










def grid_border(a,b,c,d,n=NI,k=NI):
    return ([(a+(b-a)*i/n,c) for i in range(n)]
            +[(b,c+(d-c)*i/k) for i in range(k)]
            +[(b-(b-a)*i/n,d) for i in range(n)]
            +[(a,d-(d-c)*i/k) for i in range(k)])

def softened(x,y):
    a,b=abs(x),abs(y)
    r=12.4
    u=max(0.,a-(X[-1]-r)); v=max(0.,b-(Y[-1]-r))
    if u>0 and v>0:
        f=max(u,v)/math.hypot(u,v)
        x=math.copysign(X[-1]-r+u*f,x)
        y=math.copysign(Y[-1]-r+v*f,y)
    return round(x,8),round(y,8)

def outer():
    P=[(a+(b-a)*i/NI,Y[0]) for a,b in zip(X,X[1:]) for i in range(NI)]
    P.extend((X[-1],a+(b-a)*i/NI) for a,b in zip(Y,Y[1:]) for i in range(NI))
    P.extend((b-(b-a)*i/NI,Y[-1]) for a,b in reversed(tuple(zip(X,X[1:]))) for i in range(NI))
    P.extend((X[0],b-(b-a)*i/NI) for a,b in reversed(tuple(zip(Y,Y[1:]))) for i in range(NI))
    return [softened(x,y) for x,y in P]

def profile(P,z):
    for (a,r),(b,s) in zip(P,P[1:]):
        if min(a,b)<=z<=max(a,b) and b!=a:return r+(s-r)*(z-a)/(b-a)
    return P[0 if z>P[0][0] else -2][1]

def circle(x,y,z,r,T):
    if not r:return [(x,y,z)]
    return [(x+r*math.cos(t),y+r*math.sin(t),z) for t in T]

def ellipse(x,y,z,a,b,T):
    return [(x+d*math.cos(t),y+d*math.sin(t),z) for t in T
            for d in (1./math.sqrt((math.cos(t)/a)**2+(math.sin(t)/b)**2),)]

def body(aluminum,copper,cocoa):
    m=Mesh();cache={};mats=[]
    def land(P,z):
        out=[]
        for x,y in P:
            key=(z,x,y)
            if key not in cache:cache[key]=len(m.v);m.v.append((x,y,z))
            out.append(cache[key])
        return out

    def connect(P,Q,i):
        n=len(m.f);m.join(P,Q);mats.extend([i]*(len(m.f)-n))

    def make_tile(j,k,x,y):
        P=[softened(*q) for q in grid_border(X[j],X[j+1],Y[k],Y[k+1])]
        T=[math.atan2(Y0-y,X0-x) for X0,Y0 in P]
        a=land(P,TOP)
        for z,r in INSIDE:
            b=m.loop(circle(x,y,z,r,T))
            connect(a,b,0 if z>=31.1 else 2)
            a=b
        a=land(P,UNDER)
        for z,r in OUTSIDE:
            b=m.loop(circle(x,y,z,r,T))
            connect(b,a,1)
            a=b

    for k,y in enumerate((-38.,38.)):
        for j,x in enumerate((-76.,0.,76.),1):
            make_tile(j,k,x,y)

    for j,x in zip((0,4),GRIPS):
        P=[softened(*q) for q in grid_border(X[j],X[j+1],Y[0],Y[-1],NI,2*NI)]
        T=[math.atan2(v,u-x) for u,v in P]
        Q=[land(P,TOP)]
        Q.extend(m.loop(ellipse(x,0.,z,a,b,T)) for z,a,b in ((TOP,7.50,25.82),(32.37,7.10,25.42),
                      (32.05,7.02,25.35),(31.78,7.03,25.38),(UNDER,7.49,25.85)))
        Q.append(land(P,UNDER))
        for a,b in zip(Q,Q[1:]):connect(a,b,0 if b is not Q[-1] else 1)

    P=outer()
    Q=[land(P,TOP)]
    for z,d in ((32.78,.68),(33.17,1.42),(33.89,1.91),(34.34,2.65),(34.27,3.49),(33.82,4.08),
                 (33.03,4.11),(32.14,3.71),(31.45,3.19),(31.16,2.41),(31.24,1.19)):
        U=[]
        for i,(x,y) in enumerate(P):
            p,q=P[i-1],P[(i+1)%len(P)]
            u,v=(q[0]-p[0],q[1]-p[1]);h=math.hypot(u,v)
            U.append((x+v*d/h,y-u*d/h,z))
        Q.append(m.loop(U))
    Q.append(land(P,UNDER))
    # Reverse along the outside edge; tile perimeter faces are the other side.
    for k,(a,b) in enumerate(zip(Q,Q[1:])):
        connect(b,a,0 if k<6 else 1)
    ob=m.put("Pan | continuous rolled shell, six blind wells, two true finger grips",aluminum,
             lambda _,x,y,z,p,me:(.48+x*3.35+z*.18,.52+y*5.3+z*.95))
    ob.data.materials.append(copper)
    ob.data.materials.append(cocoa)
    for p,idx in zip(ob.data.polygons,mats):p.material_index=idx

def product(root,out):
    aluminum,copper,cocoa=pbr(root,out)
    body(aluminum,copper,cocoa)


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
    print("H165 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed 2K coated baking surface maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:3]]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual rolled rim, coated cup and exterior PBR inputs")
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
def largest_gaps(v):
    T=sorted(math.atan2(y,x)%math.tau for x,y,z in v)
    return max(b-a for a,b in zip(T,T[1:]+[T[0]+math.tau]))
def fit(sc):
    V,stats=surface(part(sc,"Pan"))
    check(stats["bodies"]==1 and stats["euler"]==-2,"A single continuous metal shell with two real through-handles")
    D=(0,0,-1);U=(0,0,1)
    depth=[]
    shell=[]
    draw=[]
    volumes=[]
    mouths=[]
    for x,y in WELLS:
        z=41.-hit(V,x,y,41.,D)
        g=-2.+hit(V,x,y,-2.,U)
        check(abs(z-1.60)<.008 and abs(g-.19)<.006,"All six actual closed blind floors and coincident underside support")
        depth.append(TOP-z)
        shell.append(z-g)
        rr=hit(V,x,y,31.98,(1,0,0))
        ss=hit(V,x,y,31.98,(0,1,0))
        check(abs(rr-31.49)<.059 and abs(ss-31.49)<.059,"Round and physically separated muffin wells")
        mouths.append(2*rr)
        widths=[]
        for height in (1.70,3.25,7.71,12.59,17.21,23.17,29.56,31.99):
            a=hit(V,x,y,height,(math.sqrt(.5),math.sqrt(.5),0))
            check(abs(profile(INSIDE,height)-a)<.06,"Measured deep-drawn tapered wall not texture")
            widths.append((height,a))
        Vg=0.
        Q=[(1.6,0.)]+widths+[(TOP,32.17)]
        for (a,r),(b,s) in zip(Q,Q[1:]):
            Vg+=math.pi*(b-a)*(r*r+r*s+s*s)/3.
        volumes.append(Vg*.001)
        draw.append(widths)
    grips=[]
    for x in GRIPS:
        for y in (-20.71,0.,20.71):
            check(clear(V,(x,y,27.),U,12.),"Physical open baking-mitt slots")
        a=hit(V,x,0,32.05,(1,0,0))
        b=hit(V,x,0,32.05,(0,1,0))
        check(abs(a-7.02)<.012 and abs(b-25.35)<.018,"Real grip dimensions in working section")
        grips.append([2*a,2*b])
    rimtop=38.-hit(V,147.79,0.,38.,D)
    check(34.08<rimtop<34.40,"Actual raised smooth, fully returned rolled rim")
    check(max(volumes)-min(volumes)<.10 and 67.<min(volumes)<79.,"Uniform useful modeled capacity rather than repeated decoration")
    return dict(wells=6,width_mm=round(stats["hi_mm"][0]-stats["lo_mm"][0],4),
                common_working_depth_mm=round(min(depth),4),true_floor_thickness_mm=round(min(shell),4),
                volume_geometric_ml=[round(w,4) for w in volumes],minimum_rim_measurement_dia_mm=round(min(mouths),4),
                actual_oval_grips_mm=[[round(a,3),round(b,3)] for a,b in grips],
                separate_deep_draw_sections_mm=draw,parts=stats)


LINER=((1.74,0.),(1.74,19.59),(2.25,21.31),(3.05,22.33),(10.74,24.16),(20.40,26.40),
       (28.72,29.03),(33.45,30.34),(33.49,30.22),(33.35,30.09),(28.68,28.78),(20.36,26.15),
       (10.69,23.92),(3.03,22.10),(2.06,19.53),(2.06,0.))

def paper(x,y):
    m=Mesh()
    P=[]
    for z,r in LINER:
        f=min(.60,max(0.,(z-1.74)*.031))
        P.append([(x+(r+f*math.cos(t*42))*math.cos(t),y+(r+f*math.cos(t*42))*math.sin(t),z)
                  for t in (i*math.tau/252 for i in range(252))] if r else [(x,y,z)])
    m.add(P)
    return m

def muffin(x,y,j):
    m=Mesh()
    P=((2.18,0.,0.),(2.18,18.97,0.),(3.22,20.96,.08),(9.59,22.33,.14),(17.7,24.41,.24),
       (25.8,26.60,.30),(32.4,29.06,.42),(35.3,31.86,.74),(38.21,32.00,1.11),
       (41.31,30.89,1.72),(44.94,27.21,2.27),(48.85,21.75,2.98),
       (51.59,14.29,2.01),(53.16,7.40,1.21),(53.45,0.,0.))
    Q=[]
    for z,r,n in P:
        U=[]
        for t in (i*math.tau/(156 if r else 1) for i in range(156 if r else 1)):
            rr=r+n*(.54*math.sin(t*5.+j+.12*z)+.27*math.sin(t*9.2+.13*z+j*.8)+.14*math.cos(t*14-.19*z))
            zz=z+n*(.66*math.sin(t*5+.42*j+.14*z)+.20*math.cos(t*13.97-.17*z+j*.9))
            U.append((x+rr*math.cos(t),y+rr*math.sin(t),zz))
        Q.append(U)
    m.add(Q)
    return m

def blueberries(xs):
    m=Mesh()
    for j,(x,y) in enumerate(xs):
        for i,(dx,dy,z) in enumerate(((7.3,5.5,52.72),(-6.4,-5.76,52.33),(13.5,-11.22,50.28),
                                       (-14.1,11.66,49.90),(.12,16.99,49.33))):
            r=2.62+.42*math.sin(j*3+i*.81)
            P=[]
            for k in range(17):
                a=math.pi*k/16
                q=r*math.sin(a)
                zz=z+.84*r*math.cos(a)
                P.append([(x+dx+q*math.cos(t),y+dy+q*.93*math.sin(t),
                           zz+.15*(.5+.5*math.cos(t*6+i))**3)
                          for t in (i*math.tau/56 for i in range(56))] if k not in (0,16) else [(x+dx,y+dy,zz)])
            m.add(P)
    return m

def stage_pose(sc,view):
    if view=="detail":
        ob=part(sc,"Pan")
        ob.rotation_euler.x=math.pi
        ob.location.z=.03457
    if view=="use":
        kraft=plain("TMP warm tan pleated cupcake paper",(.366,.204,.097),.817)
        crumb=plain("TMP honey-gold gently textured baked sponge",(.504,.231,.085),.706)
        berry=plain("TMP dusky blue-black baked blueberries",(.105,.086,.141),.518)
        for mat in (kraft,crumb):
            nodes=mat.node_tree.nodes;links=mat.node_tree.links
            n=nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=110. if mat==crumb else 138.
            bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.37 if mat==crumb else .28
            bump.inputs["Distance"].default_value=.00012 if mat==crumb else .00008
            links.new(n.outputs["Fac"],bump.inputs["Height"])
            links.new(bump.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
        present=(0,2,3,4)
        for j in present+(5,):
            x,y=WELLS[j]
            paper(x,y).put("TMP fitted paper liner "+str(j+1),kraft)
        for j in present:
            x,y=WELLS[j]
            muffin(x,y,j).put("TMP baked muffin "+str(j+1),crumb)
        blueberries([WELLS[j] for j in present]).put("TMP irregular individual blueberries on four tops",berry)


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h165-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H165 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary umber-plum baking counter",(.091,.067,.069),.85))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.181,-.221,.293),35,.242,.166,(1,.951,.892)),
        ((.197,.155,.261),25,.187,.133,(.912,.951,1)),
        ((.128,-.151,.113),4.3,.130,.098,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,-.005,.016))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.001,-.001,.016),(.139,-.206,.225),.381),
        "detail": ((.002,-.003,.017),(.137,-.181,.170),.373),
        "use": ((.000,-.004,.024),(.125,-.196,.214),.390),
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
        orient=orient @ Quaternion((0,0,1),math.radians(1.9))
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
    with tempfile.TemporaryDirectory(prefix=".h165-render-",dir=out) as tmpdir:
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
    print("H165 PNG SAVED",dest,flush=True)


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


# END H165 RECIPE
