"""H144 - "Tide Comb": original draining server for long cooked noodles.
Deep dished polymer head, thirteen integral rounded comb tines and six true
drain paths; satin-steel bent tang and hand-finished olivewood hanging handle.
Cooked noodle ribbons are temporary photography props, not asset content.
Official references for the functional scoop/tines and drain combination:
https://www.oxo.com/nylon-spaghetti-server.html
https://www.prestige.co.uk/products/prestige-2-in-1-tools-spaghetti-server-kitchen-utensil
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H144"
N=240
CX=55.0
SX=1.129
R=(3.52,4.14,5.22,6.71,8.18,9.93,11.49,13.46,15.55,17.66,19.59,21.52,23.34,25.12,26.71,
   28.25,29.75,31.02,32.28,33.02,33.49)
JO=5
JI=13
SLOTS=tuple((c-4,c+4) for c in (24,72,120,168,216))
T0=-math.pi
TEETH=tuple(math.radians(i*23.) for i in range(-6,7))
ROLES=("Head","Tang","Grip")
MATS=("H144 mineral greige nylon","H144 oiled olivewood","H144 satin metal tang")
E={"Head":-10,"Tang":2,"Grip":0}
GX=-193.5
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
    q=.57*np.cos(t*(2.3*x+4.51*y))+.31*np.sin(t*(4.8*x+8.49*y))
    a=.53*np.sin(t*(171*x+313*y))+.27*np.cos(t*(399*x-182*y))+.14*np.sin(t*(341*x+413*y))
    mineral=material(out,MATS[0],np.array((.156,.117,.083),dtype=np.float32)*
                     (1+(.075*q+.10*a)[...,None]),.49+.036*q+.07*a,.013*(.5*a+.16*q),75.)
    mineral.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.087
    layer=.56*np.sin(t*(3.27*x+43.7*y+.57*q))+.28*np.cos(t*(4.06*x+54.3*y-.29*q))
    fine=.58*np.sin(t*(2.2*x+177*y+.43*layer))+.29*np.cos(t*(6.15*x+259*y))
    fleck=(.5+.5*np.sin(t*(5.9*x+192*y+.56*layer)))**11
    amber=.52*np.sin(t*(1.77*x+8.9*y+.61*q))+.31*np.cos(t*(3.5*x-18.8*y))
    dark=.24*(.5+.5*np.sin(t*(3.9*x+12.3*y+.31*q)))**10
    olive=material(out,MATS[1],np.array((.471,.252,.095),dtype=np.float32)*
                   (1+(.203*amber+.145*layer+.077*fine-.132*fleck-dark)[...,None]),
                   .459+.06*layer+.036*fleck,.016*(.48*layer+.39*fine-.24*fleck),55.)
    olive.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.15
    steel=plain(MATS[2],(.44,.425,.396),.343)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    return mineral,olive,steel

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
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Mineral polymer and olivewood grain")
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

def smooth(u):
    q=max(0.,min(1.,u))
    return q*q*(3.-2.*q)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def tooth(t):
    return max((math.cos(.5*math.pi*(t-a)/.163)**2 if abs(t-a)<.163 else 0.) for a in TEETH)

def base(r):
    return 16.36*max(0.,(r-7.46)/26.5)**2.29

def surface_height(r,t,front=True):
    z=base(r)+(3.04+.0163*r if front else 0.)
    u=smooth((r-25.54)/8.12)
    return z+14.18*u*tooth(t)

def head_point(r,t,z):
    q=smooth((r-26.39)/7.65)
    bow=3.43*q*tooth(t)
    x,y=polar(r+bow,t)
    return (CX+SX*x,y,z)

def slotted(j,i):
    t=T0+i*math.tau/N
    r=R[j]
    for a,b in SLOTS:
        if i in (a,a+1,b-1,b) and j in (JO,JO+1,JI-1,JI):
            s=1. if i<=a+1 else -1.
            if j in (JO,JI):
                t+=s*(.052 if i in (a,b) else .011)
                if i in (a,b):
                    r+=.58 if j==JO else -.49
            elif i in (a,b):
                t+=s*.019
            break
    return r,t

def head(m):
    M=Mesh()
    banned={i for a,b in SLOTS for i in range(a,b)}
    both=[]
    for top in (False,True):
        rings=[]
        for j,r in enumerate(R):
            q=[]
            for i in range(N):
                u,t=slotted(j,i)
                q.append(head_point(u,t,surface_height(u,t,top)))
            rings.append(M.loop(q))
        cap=len(M.f)
        for j in range(len(R)-1):
            M.join(rings[j],rings[j+1],banned if JO<=j<JI else ())
        if top:
            M.f[cap:]=[tuple(reversed(f)) for f in M.f[cap:]]
        both.append(rings)
    A,B=both
    # Both rims are lofted and closed; the smaller one is a genuine drain.
    crown=[B[-1]]
    for r,alpha in ((33.79,.111),(34.01,.282),(34.09,.47),(34.01,.68),(33.78,.86)):
        q=[]
        for j in range(N):
            t=T0+j*math.tau/N
            z0=M.v[A[-1][j]][2]; z1=M.v[B[-1][j]][2]
            q.append(head_point(r,t,z1+alpha*(z0-z1)))
        crown.append(M.loop(q))
    crown.append(A[-1])
    for k,l in zip(crown,crown[1:]):
        M.join(l,k)
    hole=[A[0]]
    for r,z in ((3.39,.19),(3.33,.42),(3.33,2.61),(3.39,2.95)):
        hole.append(M.loop([(CX+SX*r*math.cos(j*math.tau/N-math.pi),
                             r*math.sin(j*math.tau/N-math.pi),z) for j in range(N)]))
    hole.append(B[0])
    for k,l in zip(hole,hole[1:]):
        M.join(l,k)
    for a,b in SLOTS:
        arc=[(JO,i) for i in range(a,b+1)]+[(j,b) for j in range(JO+1,JI+1)]+[
             (JI,i) for i in range(b-1,a-1,-1)]+[(j,a) for j in range(JI-1,JO,-1)]
        P=[A[j][i] for j,i in arc]
        Q=[B[j][i] for j,i in arc]
        theta=T0+.5*(a+b)*math.tau/N
        rad=.5*(R[JO]+R[JI])
        u,v=polar(rad,theta)
        cx=CX+SX*u
        layers=[P]
        for alpha,inset in ((.09,.085),(.25,.16),(.74,.16),(.91,.085)):
            group=[]
            for s,t in zip(P,Q):
                x,y,z=M.v[s]; X,Y,Z=M.v[t]
                a1,b1=x+(X-x)*alpha,y+(Y-y)*alpha
                dx,dy=cx-a1,v-b1
                norm=math.hypot(dx,dy)
                group.append((a1+inset*dx/norm,b1+inset*dy/norm,z+(Z-z)*alpha))
            layers.append(M.loop(group))
        layers.append(Q)
        for k,l in zip(layers,layers[1:]):
            M.join(k,l)
    keep=sorted({i for face in M.f for i in face})
    remap={q:i for i,q in enumerate(keep)}
    M.v=[M.v[i] for i in keep]
    M.f=[tuple(remap[j] for j in f) for f in M.f]
    return M.put("Head | one molded draining scoop with integral comb tines",m)

def tang(m):
    M=Mesh()
    prof=((-85.6,5.10,25.63,2.11,.66),(-81.5,5.98,25.55,2.30,.71),
          (-73.8,6.38,25.25,2.43,.73),(-66.3,6.87,24.80,2.54,.71),
          (-56.6,6.17,23.91,2.39,.69),(-45.7,5.94,22.64,2.29,.68),
          (-27.2,5.67,20.43,2.12,.70),(-11.3,5.73,18.06,2.12,.66),
          (4.3,6.49,15.74,2.17,.71),(12.8,7.44,14.15,2.26,.73),(19.1,8.59,12.52,2.33,.76),(21.51,8.51,10.97,1.92,.74),
          (24.8,8.08,8.83,1.84,.74),(28.96,5.82,6.68,1.23,.76))
    M.add([[(x,y*sp(math.cos(j*math.tau/72),p),z+h*sp(math.sin(j*math.tau/72),p))
            for j in range(72)] for x,y,z,h,p in prof])
    return M.put("Tang | forged satin curved steel shank",m)

def grip(m):
    M=Mesh()
    n=152
    O=[];I=[]
    for j in range(n):
        b=j*math.tau/n
        u,v=math.cos(b),math.sin(b)
        a,z=0.,151.
        for _ in range(32):
            f=.5*(a+z)
            x,y=GX+u*f,v*f
            w=11.92-2.81*math.exp(-((x+70.1)/23.1)**2)+.43*math.cos((x+148.)*.073)
            if abs((x+141.10)/74.72)**3.01+abs(y/w)**2.73<1.:
                a=f
            else:
                z=f
        O.append((GX+a*u,a*v))
        f=1./math.hypot(u/9.37,v/4.28)
        I.append((GX+f*u,f*v))
    P=((.009,.23),(0.,.43),(0.,.66),(.007,.81),(.028,.92),(.055,.98),
       (.11,1.),(.28,1.),(.67,.98),(.86,.94),(.949,.89),(.986,.81),(1.,.70),(1.,.28),
       (.988,.16),(.960,.09),(.83,.055),(.61,.027),(.27,.011),(.087,.051),(.038,.113))
    Q=[]
    for r,t in P:
        OI=[]
        for (x0,y0),(x1,y1) in zip(O,I):
            x,y=x0+r*(x1-x0),y0+r*(y1-y0)
            zmin=23.34+.015*(-90.-x)+.35*math.cos(.068*x)
            zmax=35.76+.96*math.exp(-((x+143.)/37.)**2)+.061*(x+140.)-.79*(y/13.)**2
            OI.append((x,y,zmin+t*(zmax-zmin)))
        Q.append(OI)
    M.add(Q,close=True)
    return M.put("Grip | warm open-hung olivewood grip",m)

def product(root,out):
    mineral,olive,steel=pbr(root,out)
    head(mineral)
    tang(steel)
    grip(olive)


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
    print("H144 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed mineral and olivewood 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked mineral and olivewood PBR")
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
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(313.09<dims[0]<313.28 and 74.85<dims[1]<75.08 and 39.47<dims[2]<39.63 and abs(lo[2])<.010 and
          all(q["bodies"]==1 and q["euler"]==E[k] for k,q in V.items()),f"Full scale head plus long grip {dims,lo,hi}")
    scoop=T["Head"]; tang=T["Tang"]; wood=T["Grip"]
    slots=[]
    n=0
    for a,b in SLOTS:
        t=T0+.5*(a+b)*math.tau/N
        for r in (11.19,12.85,15.45,18.81,21.51,23.64):
            for dt in (-.038,0,.037):
                x,y,z=head_point(r,t+dt,0.)
                check(clear(scoop,(x,y,-1.),(0,0,1),45.),"All actual fan vents are open through both walls")
                n+=1
        x,y,z=head_point(17.17,t,surface_height(17.17,t)-1.68)
        u,v=-SX*math.sin(t),math.cos(t)
        h=math.hypot(u,v)
        slots.append(hit(scoop,x,y,z,(u/h,v/h,0))+hit(scoop,x,y,z,(-u/h,-v/h,0)))
    center=[]
    for i in range(64):
        t=(i+.28)*math.tau/64
        x,y=polar(3.19,t)
        check(clear(scoop,(CX+SX*x,y,-1.),(0,0,1),45.),"Open low center drain through former bowl bottom")
        n+=1
        q,w=polar(1.,t)
        u,v=SX*q,w
        L=math.hypot(u,v)
        center.append(2.*hit(scoop,CX,0.,1.52,(u/L,v/L,0)))
    check(3.15<min(slots)<3.56 and max(slots)<4.10 and 6.62<min(center)<6.70 and 7.47<max(center)<7.55,
          f"Five contoured fan slots and one pierced low drain {slots,min(center),max(center)}")
    tines=[]
    for t in TEETH:
        x,y,z=head_point(32.78,t,0.)
        top=52.-hit(scoop,x,y,52.,(0,0,-1))
        l=[]
        for d in (-.192,.192):
            x,y,_=head_point(32.78,t+d,0.)
            l.append(52.-hit(scoop,x,y,52.,(0,0,-1)))
        tines.append(top-max(l))
    x,y,z=head_point(5.52,0.,0.)
    bed=44.-hit(scoop,x,y,44.,(0,0,-1))
    x,y,z=head_point(32.78,math.radians(11.5),0.)
    surround=44.-hit(scoop,x,y,44.,(0,0,-1))
    check(len(tines)==13 and min(tines)>11.6 and max(tines)<14.65 and
          14.15<surround-bed<16.1,"Deep carrier bowl and thirteen real high alternating noodle-stop teeth")
    tang_bite=[]
    cavity=[]
    wood_bite=[]
    for x,y in ((20.61,2.61),(22.76,0.),(24.75,-3.41),(27.03,.38)):
        a=46.-hit(tang,x,y,46.,(0,0,-1))
        b=-1.+hit(scoop,x,y,-1.,(0,0,1))
        tang_bite.append(a-b)
        upper=46.-hit(scoop,x,y,46.,(0,0,-1))
        cavity.append(upper-a)
    for x,y in ((-84.06,0),(-80.22,-1.63),(-76.47,1.72),(-72.29,0.)):
        a=52.-hit(tang,x,y,52.,(0,0,-1))
        b=0.+hit(wood,x,y,0.,(0,0,1))
        wood_bite.append(a-b)
    check(min(tang_bite)>1.45 and max(tang_bite)<3.63 and min(cavity)>.12 and min(wood_bite)>2.33 and max(wood_bite)<5.81,
          f"Steel inlet actually meets the mold and spans the fitted olivewood anchor {tang_bite,cavity,wood_bite}")
    widths=[]
    for i in range(40):
        t=(i+.26)*math.tau/40
        x,y=polar(1.,t)
        u,v=polar(.91,t)
        check(clear(wood,(GX+9.37*u,4.28*v,0.),(0,0,1),52.),"Full depth of actual hanging eye")
        widths.append(2*hit(wood,GX,0.,29.53,(x,y,0)))
    check(8.52<min(widths)<8.65 and 18.58<max(widths)<18.77,"Real through-hanging ellipse")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(tines=len(tines),tine_rise_over_intervals_mm=[round(min(tines),4),round(max(tines),4)],
                           usable_bowl_depth_mm=round(surround-bed,4),
                           distinct_drain_passages=6,open_ray_count=n,
                           radial_fan_slot_chord_mm=[round(a,4) for a in slots],
                           central_drain_ellipse_axes_mm=[round(min(center),4),round(max(center),4)],
                           shaft_head_engagement_mm=[round(t,4) for t in tang_bite],
                           shaft_clear_below_food_surface_mm=[round(t,4) for t in cavity],
                           shaft_olivewood_engagement_mm=[round(t,4) for t in wood_bite],
                           true_hanging_eye_axes_mm=[round(min(widths),4),round(max(widths),4)]),
                limitations="Geometry and staged demonstration, not a claim about drain rate, temperature, cookware compatibility or durability.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h144-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H144 QA",json.dumps(q),flush=True)
    return sc,q







def support_angle(head,grip):
    # Rotate only the transient display. Solve for actual dual stable contact
    # of the lower scoop heel and olivewood base rather than float either end.
    def zmin(q,a):
        c,s=math.cos(a),math.sin(a)
        return min(c*z-s*x for x,y,z in q)
    a,b=-.139,-.028
    for _ in range(38):
        q=.5*(a+b)
        if zmin(head,q)>zmin(grip,q):
            a=q
        else:
            b=q
    angle=.5*(a+b)
    level=-min(zmin(head,angle),zmin(grip,angle))
    return angle,level

def cooked_ribbons():
    matte=((.646,.335,.081),(.746,.426,.115),(.814,.491,.152))
    props=[]
    M=[Mesh() for _ in matte]
    for i in range(12):
        repeats=112
        for_k=[]
        # Broad loose curls, not a vertical portion gauge. A slight three-layer
        # spread keeps the prongs and the ends of selected drain slots visible.
        tier=i//4
        slot=i%4
        angle0=.89*slot+1.17*tier
        def path(t):
            a=angle0+(3.9+.31*math.sin(i*.63))*t
            r=7.9+3.9*slot+.64*tier+1.74*math.cos(1.83*a+i*.42)+2.78*t
            x=CX+SX*r*math.cos(a)
            y=r*math.sin(a)
            z=surface_height(r,a,True)+2.24+1.88*tier+.58*math.sin(1.75*a+.61*i)+.38*t
            return (x,y,z)
        for j in range(repeats+1):
            t=j/repeats
            x,y,z=path(t)
            p=path(max(0.,t-.004));q=path(min(1.,t+.004))
            dx,dy=q[0]-p[0],q[1]-p[1]
            k=math.hypot(dx,dy)
            u,v=-dy/k,dx/k
            width=1.52*(.79+.21*math.sin(t*math.pi))*(1.+.087*math.sin(i*.77+j*.22))
            h=.441*(1.+.094*math.sin(j*.31+i))
            for_k.append([(x+u*width*math.cos(jj*math.tau/14),y+v*width*math.cos(jj*math.tau/14),
                           z+h*math.sin(jj*math.tau/14)) for jj in range(14)])
        M[i%3].add(for_k)
    for j,c in enumerate(matte):
        mat=plain(f"Set yolk pasta surface {j} | temporary",c,.51)
        mat.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.08
        props.append(M[j].put(f"Set broad egg noodle curls {j} | temporary",mat))
    return props

def adopt_pose(scene,view):
    if view=="use":
        props=cooked_ribbons()
    else:
        props=[]
    obs=[part(scene,k) for k in ROLES]
    coords=lambda o:[tuple(o.matrix_world@v.co) for v in o.data.vertices]
    a,z=support_angle(coords(obs[0]),coords(obs[-1]))
    m=Matrix.Translation(Vector((0.,0.,z-.00001)))@Matrix.Rotation(a,4,"Y")
    for o in [*obs,*props]:
        o.matrix_world=m@o.matrix_world


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    adopt_pose(scene,view)

    table=-.00008
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary warm thyme-grey studio table",(.126,.119,.095),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.178,-.174,.295),34,.352,.181,(1,.947,.883)),
        ((.131,.145,.227),22,.253,.153,(.916,.949,1)),
        ((.128,-.129,.125),6.4,.126,.093,(1,.950,.894))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.049,-.001,.013),(.083,-.172,.224),.384),
        "detail": ((.053,-.001,.023),(.066,-.087,.113),.135),
        "use": ((-.048,-.001,.023),(.093,-.183,.214),.378),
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
        orient=orient @ Quaternion((0,0,1),math.radians(9.5))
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
    scene.view_settings.exposure=-1.10
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h144-render-",dir=out) as tmpdir:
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
    print("H144 PNG SAVED",dest,flush=True)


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






# END H144 RECIPE
