"""H152 - "Seamwell": original upright countertop lid parking cradle.
One removable saddled insert with a real slot, a drip-retaining ceramic basin,
and a socketed metal support with two real sleeved top contacts.
Temporary flat lid is a separate witness shown only in-use, not part of the
deliverable. This is not a pot-rim prop or cabinet storage rack.
Official reference for the distinct one-lid countertop drip-rest category:
https://www.yamazakihome.com/en-au/products/h10117
https://theyamazakihome.com/collections/kitchen/products/tower-lid-and-ladle-stand-large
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

ASSET="H152"
ROLES=("Tray","Saddle","Sockets","Arch","Bumpers")
MATS=("H152 Delft almond glaze","H152 browned champagne metal","H152 dark cinnamon seat silicone")
BC={"Sockets":2,"Bumpers":2}
E={"Sockets":0,"Bumpers":0}
WF=104.5
TILT=math.radians(78.7)
YFOOT=-21.50
ZFOOT=17.43
CY=YFOOT+WF*math.cos(TILT)
CZ=ZFOOT+WF*math.sin(TILT)
BACK_Z=96.4
BUMP_R=3.65
BACK_Y=CY+(math.cos(TILT)/math.sin(TILT))*(BACK_Z-CZ)+BUMP_R/math.sin(TILT)
AX=47.5
AY=28.33
SADDLE=((-10.09,6.31),(9.76,6.31),(10.55,6.87),(10.89,7.66),(10.65,10.78),
        (9.84,16.71),(8.88,20.07),(7.71,21.82),(6.37,22.48),(5.26,22.29),
        (4.57,21.47),(3.93,19.61),(2.82,17.82),(1.88,17.43),
        (-1.92,17.43),(-2.85,17.84),(-4.16,19.76),(-5.57,22.61),(-6.61,23.57),
        (-7.72,23.81),(-8.87,23.27),(-9.49,22.14),(-10.36,19.60),(-10.97,16.12),
        (-11.38,10.49),(-11.36,8.20),(-10.90,7.08))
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
    d=.51*np.sin(t*(3.94*x+5.18*y))+.28*np.cos(t*(8.7*x-7.9*y))
    g=.54*np.sin(t*(189*x+229*y))+.25*np.cos(t*(267*x-371*y))+.12*np.sin(t*(448*x+419*y))
    dark=(.5+.5*np.cos(t*(311*x+196*y+.29*d)))**16
    glaze=material(out,MATS[0],np.array((.527,.342,.223),dtype=np.float32)*
                   (1+(.077*d+.042*g-.066*dark)[...,None]),
                   .379+.042*d+.051*dark,.0103*(.44*g-.24*dark+.13*d),81.)
    glaze.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.17
    hair=.53*np.sin(t*(3.21*x+431*y+.22*d))+.26*np.cos(t*(5.66*x+617*y))
    champagne=material(out,MATS[1],np.array((.349,.230,.139),dtype=np.float32)*
                       (1+(.056*d+.049*hair)[...,None]),.378+.041*hair+.031*d,
                       .0035*(.55*hair+.15*d),39.)
    champagne.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.82
    pad=plain(MATS[2],(.227,.091,.048),.63)
    return glaze,champagne,pad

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
        uv=me.uv_layers.new(name="Almond ceramic and champagne metal")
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

def bowl(m):
    M=Mesh()
    n=192
    P=((0.,0.,0.),(53.65,42.31,0.),(63.08,50.92,0.),(68.79,54.87,.12),
         (72.49,57.11,.52),(75.02,59.28,1.49),(76.31,60.14,3.31),(76.9,60.73,6.12),
         (77.43,61.01,11.08),(77.69,61.24,16.87),(77.77,61.42,20.15),
         (77.61,61.30,21.68),(77.16,61.02,22.50),(76.51,60.45,23.07),
         (75.61,59.64,23.31),(74.34,58.54,23.31),(73.09,57.41,23.02),
         (71.84,56.32,22.26),(70.98,55.49,21.04),(70.27,54.83,19.33),
         (69.59,54.16,17.01),(68.06,52.85,13.36),(66.58,51.06,10.32),
         (64.58,49.19,8.55),(61.81,46.67,7.16),(57.79,43.29,6.37),(54.62,39.59,6.31),
         (47.73,31.74,6.31),(34.15,23.51,6.31),(18.70,12.84,6.31),(0.,0.,6.31))
    M.add([[(0.,0.,z)] if x==0. else [(x*sp(math.cos(j*math.tau/n),.62),y*sp(math.sin(j*math.tau/n),.62),z)
            for j in range(n)] for x,y,z in P])
    return M.put("Tray | watertight one-piece almond ceramic condensation bowl",m)

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def cap_faces(P):
    order=list(range(len(P)))
    sign=1. if sum(x*b-y*a for (x,y),(a,b) in zip(P,P[1:]+P[:1]))>0 else -1.
    F=[]
    while len(order)>3:
        for i,b in enumerate(order):
            a,c=order[i-1],order[(i+1)%len(order)]
            if sign*cross(P[a],P[b],P[c])<=1.e-9:continue
            if any(min(sign*cross(P[r],P[s],P[j]) for r,s in ((a,b),(b,c),(c,a)))>=-1.e-10
                   for j in order if j not in (a,b,c)):continue
            F.append((a,b,c))
            order.remove(b)
            break
        else:
            raise RuntimeError("Non-simple saddle cross section")
    F.append(tuple(order))
    return F

def saddle_center(x):
    return WF-math.sqrt(max(0.,WF*WF-x*x))

def saddle(m):
    M=Mesh()
    n=66
    rings=[]
    for i in range(n+1):
        t=2.*i/n-1.
        x=t*35.91
        sag=saddle_center(x)
        scale=1.-.19*math.exp(-(abs(t)-1.)**2/.0042)
        face=[]
        for y,z in SADDLE:
            k=max(0.,min(1.,(z-10.)/7.43))
            zw=z+k*math.sin(TILT)*sag
            yw=YFOOT+y*scale+math.cos(TILT)*sag
            face.append((x,yw,zw))
        rings.append(M.loop(face))
    for a,b in zip(rings,rings[1:]):M.join(a,b)
    # YZ profile is triangulated explicitly; no fan over the concave slot.
    for f in cap_faces(SADDLE):
        M.flat.add(len(M.f));M.f.append(tuple(rings[0][k] for k in reversed(f)))
        M.flat.add(len(M.f));M.f.append(tuple(rings[-1][k] for k in f))
    return M.put("Saddle | removable full-length rim-retaining elastomer V-seat",m)

def sockets(m):
    M=Mesh()
    P=((3.38,6.23),(3.24,6.52),(3.22,7.18),(3.22,19.32),(3.28,19.75),(3.39,20.18),(3.66,20.33),
       (6.51,20.33),(6.92,20.16),(7.09,19.64),(7.09,18.49),(6.75,17.37),(6.59,15.84),
       (6.57,9.36),(7.14,8.42),(7.73,7.95),(7.82,7.33),(7.62,6.67),(7.14,6.23))
    for s in (-1.,1.):
        M.add([[(s*AX+r*math.cos(j*math.tau/112),AY+r*math.sin(j*math.tau/112),z)
                for j in range(112)] for r,z in P],close=True)
    return M.put("Sockets | pair of real cylindrical arch insertion wells",m)

def bez(P,n,skip=False):
    return [tuple((1.-t)**3*a+3*t*(1.-t)**2*b+3*t*t*(1.-t)*c+t**3*d
                  for a,b,c,d in zip(*P)) for j in range(int(skip),n+1) for t in (j/n,)]

def arch_axis():
    A=bez(((-AX,AY,6.43),(-AX,AY,9.53),(-AX,AY,15.13),(-AX,AY,20.67)),18)
    A+=bez((A[-1],(-AX,AY,28.18),(-AX,25.12,37.03),(-AX,19.03,49.74)),30,True)
    A+=bez((A[-1],(-AX,12.74,64.03),(-AX,5.61,79.73),(-46.16,-.18,92.07)),24,True)
    A+=bez((A[-1],(-43.91,BACK_Y,96.4),(-40.49,BACK_Y,BACK_Z),(-34.61,BACK_Y,BACK_Z)),20,True)
    return A+[(3.9*j,BACK_Y,BACK_Z) for j in range(-8,9)]+[(-x,y,z) for x,y,z in A[::-1]]

def arch(m):
    M=Mesh()
    P=arch_axis()
    Q=[]
    pre=(1.,0.,0.)
    for i,p in enumerate(P):
        a,b=P[max(0,i-1)],P[min(len(P)-1,i+1)]
        q=tuple(v-u for u,v in zip(a,b))
        length=math.sqrt(sum(w*w for w in q))
        t=tuple(w/length for w in q)
        dot=sum(a*b for a,b in zip(pre,t))
        U=tuple(v-dot*x for v,x in zip(pre,t))
        n=math.sqrt(sum(w*w for w in U))
        U=tuple(w/n for w in U)
        pre=U
        V=(t[1]*U[2]-t[2]*U[1],t[2]*U[0]-t[0]*U[2],t[0]*U[1]-t[1]*U[0])
        rad=2.70 if i in (0,len(P)-1) else 2.89
        Q.append([tuple(x+rad*(u*math.cos(j*math.tau/52)+v*math.sin(j*math.tau/52)) for x,u,v in zip(p,U,V))
                  for j in range(52)])
    M.add(Q)
    return M.put("Arch | bronze open counter stand with real socket insertion legs",m)

def bumpers(m):
    M=Mesh()
    P=((-5.14,3.03),(-4.58,2.972),(4.58,2.972),(5.14,3.03),(5.14,3.34),
       (4.73,3.59),(4.02,BUMP_R),(-4.02,BUMP_R),(-4.73,3.59),(-5.14,3.34))
    for s in (-1.,1.):
        M.add([[(s*26.67+x,BACK_Y+r*math.cos(j*math.tau/104),BACK_Z+r*math.sin(j*math.tau/104))
                for j in range(104)] for x,r in P],close=True)
    return M.put("Bumpers | two soft continuous sleeves on the upright backrest",m)

def product(root,out):
    glaze,bronze,pad=pbr(root,out)
    bowl(glaze);saddle(pad);sockets(bronze);arch(bronze);bumpers(pad)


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
    print("H152 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed glaze and champagne metal 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked glaze and bronze PBR")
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













def basin_ml(H):
    A=[]
    for i in range(29):
        z=6.51+i*(21.9-6.51)/28.
        curve=[]
        for j in range(80):
            t=(j+.14)*math.tau/80
            u,v=polar(1.,t)
            r=hit(H,0.,0.,z,(u,v,0.))
            curve.append(polar(r,t))
        A.append(.5*sum(x*b-y*a for (x,y),(a,b) in zip(curve,curve[1:]+curve[:1])))
    return (21.9-6.51)/28*.001*sum(.5*(a+b) for a,b in zip(A,A[1:]))

def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    low=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    high=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[b-a for a,b in zip(low,high)]
    check(155.48<dims[0]<155.63 and 122.75<dims[1]<122.96 and 99.96<dims[2]<100.09 and abs(low[2])<.014 and
          all(q["bodies"]==BC.get(k,1) and q["euler"]==E.get(k,2) for k,q in V.items()),
          f"One countertop bowl, a socketed rear support and one true removable seat {dims,low,high}")
    H=T["Tray"]; S=T["Saddle"]; A=T["Arch"]; M=T["Sockets"]; G=T["Bumpers"]
    foot=[]; floor=[]
    for j in range(72):
        t=(j+.31)*math.tau/72
        x,y=polar(29.,t)
        foot.append(-1.+hit(H,x,y,-1.,(0,0,1.)))
        floor.append(42.-hit(H,x,y,42.,(0,0,-1.)))
    check(max(map(abs,foot))<.015 and max(abs(z-6.31) for z in floor)<.015,
          "Stable uninterrupted bottom and actual drainage basin without a through-hole")
    arc=[]
    jaw=[]
    for i in range(33):
        x=-29.8+1.88*i
        h=saddle_center(x)
        y=YFOOT+h*math.cos(TILT)
        z=ZFOOT+h*math.sin(TILT)
        a=41.-hit(S,x,y,41.,(0,0,-1.))
        b=44.-hit(S,x,y-7.24,44.,(0,0,-1.))
        d=45.-hit(S,x,y+6.84,45.,(0,0,-1.))
        arc.append(a-z)
        jaw.extend([b-a,d-a])
    check(max(map(abs,arc))<.031 and min(jaw)>4.10 and max(jaw)<6.63,
          f"Actual round-rim seat follows the curved bottom and both flanks retain lid {min(arc),max(arc),min(jaw),max(jaw)}")
    seats=[];bore=[];back=[]
    c,s=math.cos(TILT),math.sin(TILT)
    for sign in (-1.,1.):
        for z in (7.83,11.43,15.92,18.69):
            for j in range(20):
                t=(j+.18)*math.tau/20
                u,v=polar(1.,t)
                a=hit(M,sign*AX,AY,z,(u,v,0.))
                b=hit(A,sign*AX,AY,z,(u,v,0.))
                seats.append(a-b)
        for x in (24.41,26.67,29.07):
            x*=sign
            for j in range(28):
                t=(j+.29)*math.tau/28
                u,v=polar(1.,t)
                a=hit(G,x,BACK_Y,BACK_Z,(0.,u,v))
                b=hit(A,x,BACK_Y,BACK_Z,(0.,u,v))
                bore.append(a-b)
            py=BACK_Y-8.*s;pz=BACK_Z+8.*c
            d=hit(G,x,py,pz,(0.,s,-c))
            y=py+d*s;z=pz-d*c
            back.append(-s*(y-CY)+c*(z-CZ))
    check(.315<min(seats) and max(seats)<.348 and .069<min(bore) and max(bore)<.095 and
          max(map(abs,back))<.012,"Two real peg sockets, clear sleeved support rod and two simultaneous flat-lid contacts")
    V0=basin_ml(H)
    check(165.<V0<211. and 40.<42.3-abs(CY)<43.0,
          f"Only broad catch basin and stable nominal center projection {V0,CY}")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(witness_diameter_mm=2*WF,park_angle_from_counter_deg=round(math.degrees(TILT),4),
                           empty_catch_basin_approx_ml_to_21_9=round(V0,4),
                           maximum_curved_rim_seat_error_mm=round(max(map(abs,arc)),5),
                           measured_saddle_wall_rise_mm=[round(min(jaw),4),round(max(jaw),4)],
                           arch_socket_radial_clearance_mm=[round(min(seats),4),round(max(seats),4)],
                           sleeved_arch_radial_clearance_mm=[round(min(bore),4),round(max(bore),4)],
                           maximum_lid_backstop_plane_error_mm=round(max(map(abs,back)),5),
                           centered_lid_projection_margin_mm=round(42.3-abs(CY),4)),
                limitations="Representative lid geometry and nominal basin capacity only; not a universal lid fit, heat or mechanical rating.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h152-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H152 QA",json.dumps(q),flush=True)
    return sc,q















def temporary_lid():
    teal=plain("Temporary low dome lid | dark thyme enamel",(.081,.162,.150),.405)
    sh=teal.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.161
    metal=plain("Temporary worn champagne lid rim",(.408,.335,.223),.373)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    walnut=plain("Temporary deep walnut lid knob",(.271,.118,.051),.472)
    Q=Mesh()
    P=((0.,0.),(34.76,0.),(71.49,0.),(92.72,0.),(100.21,0.),(103.34,0.),(104.50,0.),
       (104.44,.36),(104.28,.91),(103.84,1.79),(103.06,2.37),(101.91,2.65),
       (98.29,2.72),(92.54,3.37),(80.56,4.45),(68.31,6.02),(51.76,7.88),
       (37.44,9.09),(22.30,10.22),(8.70,10.54),(0.,10.56))
    n=240
    rings=[]
    for r,z in P:
        rings.append([(*polar(r,j*math.tau/n),z) for j in range(n)] if r else [(0.,0.,z)])
    Q.add(rings)
    def material_slot(k,x,y,z,p,mesh):
        return x*.0+y*.0,z*.02
    lid=Q.put("Set low-dome pot lid | temporary",teal,material_slot)
    lid.data.materials.append(metal)
    for p in lid.data.polygons:
        if min(math.hypot(Q.v[i][0],Q.v[i][1]) for i in p.vertices)>98.1:
            p.material_index=1
    K=Mesh()
    P=((5.92,10.42),(7.31,10.50),(8.87,10.86),(9.22,11.99),(9.31,14.15),
       (9.65,16.57),(10.88,17.69),(13.84,18.71),(15.96,20.17),(16.41,22.24),
       (16.10,24.18),(14.96,25.72),(12.81,26.39),(7.63,26.82),(3.68,26.89))
    K.add([[(*polar(r,j*math.tau/120),z) for j in range(120)] for r,z in P])
    pull=K.put("Set cropped walnut lid knob | temporary",walnut)
    for ob in (lid,pull):
        ob.rotation_euler.x=TILT
        ob.location=(0.,.001*CY,.001*CZ)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        temporary_lid()

    table=-.00004
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary charcoal-sage studio bench",(.100,.106,.083),.85))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.196,-.211,.266),29,.271,.171,(1,.951,.890)),
        ((.136,.117,.207),21,.183,.131,(.909,.948,1)),
        ((.086,-.130,.124),4.8,.110,.079,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.061))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0.,0.,.043),(.151,-.226,.211),.233),
        "detail": ((.010,-.009,.027),(.087,-.132,.156),.138),
        "use": ((.004,-.002,.112),(.205,-.238,.180),.384),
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
        orient=orient @ Quaternion((0,0,1),math.radians(5.4))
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
    scene.view_settings.exposure=-1.16
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h152-render-",dir=out) as tmpdir:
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
    print("H152 PNG SAVED",dest,flush=True)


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



# END H152 RECIPE
