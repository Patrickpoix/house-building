"""H182 | 'Almond Script': precision milk-steaming and latte-art pitcher.
Original cacao-copper exterior, brushed stainless inside, and open
ribbon grip. The drawn belly, open wand access, integral calibrated
volume reliefs and narrow petal pouring point are real geometry.
Milk, coffee and the latte cup are staging only; neither
steaming nor flowing liquid is simulated or performance-tested.
https://fellowproducts.com/products/eddy-steaming-pitcher
https://baristahustletools.com/products/pitcher-2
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

ASSET="H182"
N=480
ROLES=("Pitcher","Grip")
MATS=("H182 roasted cinnabar satin outer metal","H182 brushed stainless food-side model finish")
# Dense depth stations around each subtle embossed line. The first values
# below are the geometric calibration depths, not a physical guarantee.
MARKS=((26.15,100,.123),(48.91,200,.164),(72.56,300,.202))
LEAN=math.radians(48.)
POUR_TARGET=(-11.7,.28,51.3)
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
    w=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=w[None,:],w[:,None]
    t=math.tau
    cloud=.51*np.sin(t*(5.7*x-5.2*y))+.25*np.cos(t*(12.82*x+2.31*y))
    powder=.53*np.sin(t*(170.4*x+321.1*y))+.29*np.cos(t*(253.9*x-166.21*y))
    silk=.44*np.cos(t*(19.2*x+142.1*y+.17*cloud))+.38*np.sin(t*(5.3*x+296.4*y))
    pg=np.clip(.66*np.cos(t*(177.2*x-118.3*y))+.54*np.sin(t*(315.7*x+68.1*y))-.92,0.,1.)
    paint=material(out,MATS[0],np.array((.265,.103,.066),dtype=np.float32)*
           (1+(.108*cloud+.055*powder-.088*pg)[...,None]),
           .362+.057*cloud+.028*powder,.0053*(.46*powder+.37*silk-.24*pg),69.)
    sh=paint.node_tree.nodes["Principled BSDF"]
    sh.inputs["Metallic"].default_value=.76
    sh.inputs["Coat Weight"].default_value=.162
    sh.inputs["Coat Roughness"].default_value=.361
    grain=.5*np.sin(t*(167.*y+8.3*x+.168*cloud))+.34*np.cos(t*(377.*y+20.91*x))
    steel=material(out,MATS[1],np.array((.432,.456,.464),dtype=np.float32)*
           (1+(.070*grain+.035*cloud)[...,None]), .303+.058*grain+.041*silk,
           .0043*(.78*grain+.063*powder),73.)
    st=steel.node_tree.nodes["Principled BSDF"]
    st.inputs["Metallic"].default_value=.976
    aniso=st.inputs.get("Anisotropic IOR Level")
    if aniso is not None:aniso.default_value=.44
    return paint,steel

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
    return r*math.cos(t), r*math.sin(t)

def ease(a):
    q=min(1.,max(0.,a))
    return q*q*(3.-2.*q)

def interp(z,P):
    for (a,x),(b,y) in zip(P,P[1:]):
        if z<=b:return x+(y-x)*(z-a)/(b-a)
    return P[-1][1]

OUT=((10.9,40.56),(13.83,40.73),(16.94,40.68),(22.75,40.29),(29.29,39.83),
     (38.12,39.07),(48.56,38.39),(56.49,37.99),(62.73,37.73),(70.91,37.55),
     (76.75,37.57),(81.95,37.62),(85.92,37.74),(86.72,37.85))
INS=((4.41,31.8),(4.81,34.16),(5.58,35.69),(6.57,36.98),(8.24,37.88),(10.60,38.46),
     (13.69,39.04),(17.20,38.99),(22.62,38.60),(29.22,38.12),
     (37.99,37.37),(48.33,36.69),(56.21,36.29),(62.48,36.02),(70.74,35.87),
     (76.56,35.91),(81.75,35.97),(85.88,36.03),(86.65,36.07))

def emboss(t,z):
    w=(t-1.127+math.pi)%math.tau-math.pi
    for level,_,a in MARKS:
        u=(z-level)/.59
        if abs(u)<1. and abs(w)<a:
            return .244*(1.-u*u)**2*ease((a-abs(w))/.021)
    return 0.

def section(r,z,t,inside=False):
    # Front is +X. The smoothly constricted central floor drops relative to
    # both tips of the surrounding wide petal. Neither a full-circle lip
    # drop nor a concealed center tube can satisfy the actual shape.
    a=abs((t+math.pi)%math.tau-math.pi)
    b=math.exp(-.5*(a/.204)**2)
    c=math.exp(-.5*(a/.094)**2)
    h=ease((z-59.11)/27.77);v=ease((z-63.12)/24.19)
    k=ease((z-9.2)/45.)*math.exp(-.5*(a/.121)**2)
    s=1.63*math.exp(-.5*((a-.22)/.079)**2)
    e=.78*ease((r-14.)/17.)*ease((z-1.1)/8.7)*math.cos(2*t)
    if inside:r-=emboss(t,z)
    x,y=rad(r+18.33*h*b+1.92*k+e,t)
    return x,y,z+v*(s-8.9*c)

def vessel():
    m=Mesh();T=[j*math.tau/N for j in range(N)]
    base=((0.,.412),(11.8,.412),(24.37,.39),(30.86,.37),(33.50,.20),(36.24,.14),
          (37.72,.14),(38.71,.32),(39.39,.82),(39.91,1.69),(40.26,2.91),
          (40.46,4.23),(40.64,6.20),(40.69,8.51))
    Z=sorted(set([z for z,r in OUT]+[11.11+j*.623 for j in range(122) if 11.11+j*.623<86.72]))
    outer=base+tuple((interp(z,OUT),z) for z in Z)
    rim=((37.78,86.94),(37.63,87.13),(37.32,87.32),(36.96,87.34),(36.57,87.25),
         (36.29,87.10),(36.12,86.91))
    # Keep original fitted corner control points plus adaptive stations around
    # the embossed bands; no almost-coincident loops after glTF triangulation.
    z=sorted(set([z for z,r in INS]+[4.64+j*.827 for j in range(100) if 4.64+j*.827<86.65]+
                 [p[0]+u for p in MARKS for u in (-.61,-.46,-.32,-.14,0.,.14,.32,.46,.61)]))
    z=tuple(q for i,q in enumerate(z) if i==0 or q-z[i-1]>.037)
    inner=tuple((interp(q,INS),q) for q in reversed(z))+((24.31,4.24),(12.01,4.18),(0.,4.18))
    def rings(P,inside=False):
        return [[section(r,z,t,inside) for t in T] if r else [(0.,0.,z)] for r,z in P]
    m.add(rings(outer+rim[:3])+rings(rim[3:]+inner,True))
    return m,(len(outer)+2)*N

def grip():
    def curve(P,t):
        u=1.-t
        return tuple(u**3*a+3.*u*u*t*b+3.*u*t*t*c+t**3*d for a,b,c,d in zip(*P))
    curves=(((-37.31,74.49),(-48.18,75.63),(-62.31,78.68),(-68.91,69.20)),
            ((-68.91,69.20),(-75.34,60.10),(-75.45,44.52),(-69.30,35.52)),
            ((-69.30,35.52),(-63.90,27.62),(-53.91,23.83),(-40.04,22.68)))
    P=[curve(C,j/44.) for k,C in enumerate(curves) for j in range(45) if j or k==0]
    R=[]
    for i,(x,z) in enumerate(P):
        p=P[max(0,i-1)];q=P[min(len(P)-1,i+1)]
        dx,dz=q[0]-p[0],q[1]-p[1]
        d=math.hypot(dx,dz);nx,nz=-dz/d,dx/d
        f=i/(len(P)-1)
        sy=8.42+2.13*math.sin(math.pi*f)**.95
        sn=1.28+.56*math.sin(math.pi*f)**.7
        Q=[]
        for a in (u*math.tau/48 for u in range(48)):
            c,s=math.cos(a),math.sin(a)
            y=sy*math.copysign(abs(c)**.59,c)
            w=sn*math.copysign(abs(s)**.64,s)
            Q.append((x+nx*w,y,z+nz*w))
        R.append(Q)
    m=Mesh();m.add(R)
    return m

def product(root,out):
    flame,steel=pbr(root,out)
    m,i=vessel()
    m.put("Pitcher | one drawn shell with wand access, calibrated milk bands, and narrow petal tip",flame,
          lambda _,x,y,z,p,me:(.5+x*7.18+z*.65,.5+y*8.53+z*7.91),interior=(steel,i))
    grip().put("Grip | flattened opposing weld strip with a genuine open pinch-hold",flame,
               lambda _,x,y,z,p,me:(.58+x*4.44+z*2.,.48+y*17.17+z*3.68))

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
    print("H182 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K outer metal and stainless surface maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Embedded painted metal and brushed steel diffuse, roughness and normal")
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
def calibrate(C):
    V=[]
    # Measure the real interior floor from above.
    floor=25.-hit(C,.032,.011,25.,(0.,0.,-1.))
    for z,mili,_ in MARKS:
        level=0.
        for i in range(32):
            h=floor+(z-floor)*(i+.5)/32.
            L=[hit(C,0.,0.,h,(*rad(1.,j*math.tau/36+.059),0.)) for j in range(36)]
            # Shoelace on measured radii with exact angular correction for a circle.
            # Using 36 angles keeps the small departure from the true oval bounded.
            level+=math.pi*sum(a*b for a,b in zip(L,L[1:]+L[:1]))/len(L)*(z-floor)/32.
        estimate=level*1.e-3
        check(abs(estimate-mili)<5.2,f"Internal band {mili} mL => sampled {estimate:.5f} mL")
        V.append(round(estimate,5))
    return V

def fit(sc):
    P={k:surface(part(sc,k)) for k in ROLES}
    Q={k:v for k,(_,v) in P.items()}
    check(all(v["euler"]==2 and v["bodies"]==1 for v in Q.values()),"One solid stamped body and one solid curved handle")
    C=P["Pitcher"][0];B=P["Grip"][0];U,D=(0.,0.,1.),(0.,0.,-1.)
    lift=[];thick=[];mouth=[]
    for j in range(44):
        a=.014+j*math.tau/44;c,s=rad(1.,a)
        for h in (13.69,32.77,54.19,66.91,73.04):
            inn=hit(C,0.,0.,h,(c,s,0.))
            out=63.-hit(C,63.*c,63.*s,h,(-c,-s,0.))
            check(1.26<out-inn<3.9,f"Thin formed shell wall even around the petal: {out-inn:.5f}")
            thick.append(out-inn)
        for r in (0.,7.1,18.7,24.81,28.20):
            x,y=r*c,r*s
            b=10.0-hit(C,x,y,10.,D);d=-.45+hit(C,x,y,-.45,U)
            check(3.5<b-d<4.4,"Continuous heavy lidless bottom, no fictitious outlet")
            lift.append(b-d)
        x,y=rad(28.7,a)
        check(clear(C,(x,y,27.),U,73.),"Steam wand can reach the side of a true deep open cavity")
        mouth.append(1)
    petals=[]
    for a in (0.,-.115,.115,-.178,.178,-.216,.216):
        x,y,z=section(36.96,87.34,a,True)
        h=103.-hit(C,x,y,103.,D)
        check(abs(h-z)<.28,f"Actual spout crest at {a:.3f}: {h:.6f} rather than {z:.6f} mm")
        petals.append(h)
    check(min(petals[3:])-petals[0]>6.4,"Focused low centre and high fluted shoulders")
    slot=[]
    for h in (33.51,36.65,43.88,51.20,59.92,65.93):
        to_wall=hit(C,0.,0.,h,(-1.,0.,0.))
        outside=51.-hit(C,-51.,0.,h,(1.,0.,0.))
        to_handle=hit(B,-52.,0.,h,(-1.,0.,0.))+52.
        check(to_handle-outside>18.4 and to_handle-to_wall>19.8,f"Actual lateral clearance for precision grip at {h}: {to_handle-outside:.6f}, {to_handle-to_wall:.6f}")
        slot.append(to_handle-outside)
        for x in (-48.,-51.,-54.):
            check(clear(B,(x,-14.,h),(0.,1.,0.),28.),"Handle is a real open pinch-through frame")
    joints=[]
    for z in (22.68,74.49):
        shell=hit(C,0.,0.,z,(-1.,0.,0.))
        outside=52.-hit(C,-52.,0.,z,(1.,0.,0.))
        pad=hit(B,0.,0.,z,(-1.,0.,0.))
        check(.16<pad-shell<1.5 and .24<outside-pad<1.68,f"Both weld pads are buried in the body skin, not the milk cavity at {z}: {pad-shell:.6f}, {outside-pad:.6f}")
        joints.append((pad-shell,outside-pad))
    raised=[]
    for z,v,w in MARKS:
        for a in (1.067,1.127,1.177):
            hit_r=hit(C,0.,0.,z,(*rad(1.,a),0.))
            x,y,qz=section(interp(z,INS),z,a)
            r=math.hypot(x,y)-hit_r
            check(.19<r<.275,"Internal graduations are genuine integrated embossing")
            raised.append(r)
    va=calibrate(C)
    return dict(parts=Q,measured_working_volume_marks_ml=va,inside_grade_relief_mm=[round(min(raised),6),round(max(raised),6)],
                spout_web_centre_z_mm=round(petals[0],5),shoulder_raise_min_mm=round(min(petals[3:])-petals[0],5),
                steel_sidewall_mm=[round(min(thick),5),round(max(thick),5)],base_thickness_mm=[round(min(lift),5),round(max(lift),5)],
                operational_cavity_access_rays=len(mouth),grip_hold_minimum_clear_mm=round(min(slot),5),
                clear_weld_padding_to_milk_and_burial_mm=joints)

def temporary_radial(P,mat,name,origin=(0.,0.,0.),n=180):
    m=Mesh();x,y,z=origin
    Q=[[(x+r*math.cos(t),y+r*math.sin(t),z+h) for t in (j*math.tau/n for j in range(n))] if r else [(x,y,z+h)] for r,h in P]
    m.add(Q)
    return m.put(name,mat)

def latte(cup,coffee,foam):
    O=(11.1,0.,.0)
    temporary_radial(((0.,.11),(22.08,.11),(25.46,.19),(26.53,.75),(27.43,1.68),
                      (28.02,3.78),(30.41,5.51),(34.79,10.21),(38.32,15.06),(41.01,23.19),
                      (42.34,31.52),(42.68,36.93),(42.40,38.75),(41.73,39.35),(40.54,39.43),
                      (39.76,38.99),(39.49,37.47),(38.97,32.11),(37.89,25.21),(35.62,16.14),
                      (32.17,11.34),(26.78,7.03),(18.91,6.10),(0.,6.07)),cup,"TMP burnt plum coffee bowl",O)
    temporary_radial(((0.,20.01),(31.53,20.01),(35.5,22.19),(38.52,32.10),
                      (39.03,33.22),(38.82,33.46),(36.76,33.59),(27.21,33.63),(0.,33.64)),coffee,
                     "TMP warm espresso crema field",O)
    # Contiguous bevelled rosetta leaves, growing away from the pour contact.
    m=Mesh()
    for k,(d,l,w) in enumerate(((4.11,9.21,3.38),(9.8,12.48,3.22),(15.34,13.62,3.64),(21.54,11.08,3.04),(26.04,7.24,2.67))):
        for s in (-1.,1.):
            Q=[]
            for j in range(35):
                f=j/34.
                Y=(.25+l*f)*s
                X=d-9.82*f+5.35*f*f
                ww=w*(.15+.85*math.sin(math.pi*(f+.010)/1.02)**.66)
                Q.append([(O[0]+X+ww*math.cos(a),Y,s*.019+33.72+.16*math.sin(a)) for a in
                          (g*math.tau/20 for g in range(20))])
            m.add(Q)
    m.put("TMP actual cream rosetta petal surfaces",foam)
    m=Mesh();Q=[]
    for j in range(41):
        f=j/40.
        Q.append([(O[0]+.69+29.5*f,.42*math.sin(math.pi*f)+(.63-.22*f)*math.cos(a),33.71+.157*math.sin(a))
                  for a in (h*math.tau/18 for h in range(18))])
    m.add(Q);m.put("TMP cream rosetta spine",foam)

def pour_tip():
    return section(36.96,87.34,0.,True)

def stream(foam):
    m=Mesh();Q=[]
    for j in range(59):
        f=j/58.
        x=POUR_TARGET[0]-.73+12.25*f-2.83*f*f
        y=POUR_TARGET[1]+.13*math.sin(math.pi*f)
        z=POUR_TARGET[2]+.58-18.25*f
        r=(.97-.49*f)*(.985+.06*math.sin(17.5*f))
        Q.append([(x+r*math.cos(a),y+r*math.sin(a),z) for a in (i*math.tau/28 for i in range(28))])
    m.add(Q);m.put("TMP illustrated fine-scale milk pour",foam)

def milk_pool(foam):
    a=math.cos(LEAN);b=math.sin(LEAN);tx,ty,tz=POUR_TARGET
    ox,oy,oz=pour_tip()
    cx,cy=-62.8,.28
    def inside(x,y,z):
        u=a*(x-tx)-b*(z-tz)+ox
        v=y-ty+oy
        w=b*(x-tx)+a*(z-tz)+oz
        if not 4.43<w<87.17:return False
        theta=math.atan2(v,u)
        lo,hi=4.41,86.65
        for _ in range(17):
            h=.5*(lo+hi)
            if section(0.,h,theta)[2]<w:lo=h
            else:hi=h
        if w>section(0.,86.65,theta)[2]-.24:return False
        r=interp(.5*(lo+hi),INS)
        q=section(r,.5*(lo+hi),theta,True)
        return math.hypot(u,v)<math.hypot(*q[:2])-.38
    R=[]
    for z in (50.76,51.22,51.29):
        Q=[]
        for a0 in (i*math.tau/216 for i in range(216)):
            c,s=rad(1.,a0);lo,hi=0.,120.
            for _ in range(19):
                r=.5*(lo+hi)
                if inside(cx+r*c,cy+r*s,z):lo=r
                else:hi=r
            r=lo-(.19 if z>51.26 else 0.)
            Q.append((cx+r*c,cy+r*s,z))
        R.append(Q)
    m=Mesh();m.add([[(cx,cy,50.76)]]+R+[[(cx,cy,51.29)]])
    m.put("TMP level milk surface clipped inside the tilted pitcher",foam)

def use_stage():
    cup=plain("TMP warm raisin stoneware",(.164,.067,.075),.401)
    coffee=plain("TMP golden chestnut espresso",(.325,.119,.046),.386)
    foam=plain("TMP pale almond milk foam",(.579,.472,.325),.535)
    for m,n,a in ((cup,115.,.108),(coffee,152.,.266),(foam,172.,.124)):
        t=m.node_tree
        q=t.nodes.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=n
        b=t.nodes.new("ShaderNodeBump");b.inputs["Strength"].default_value=a
        b.inputs["Distance"].default_value=.00016
        t.links.new(q.outputs["Fac"],b.inputs["Height"]);t.links.new(b.outputs["Normal"],t.nodes["Principled BSDF"].inputs["Normal"])
    latte(cup,coffee,foam)
    milk_pool(foam)
    stream(foam)

SHOTS={
    "hero":((-.004,.000,.042),(.149,-.235,.150),.192),
    "detail":((.025,.000,.074),(.133,-.141,.114),.090),
    "use":((-.038,.000,.086),(.119,-.220,.159),.289),
    "scale":((.002,.005,.059),(.052,-.148,.269),.130),
}

def stage_pose(sc,view):
    if view=="use":
        P=Matrix.Translation(tuple(p*.001 for p in POUR_TARGET))@Matrix.Rotation(LEAN,4,"Y")
        P=P@Matrix.Translation(tuple(-p*.001 for p in pour_tip()))
        for k in ROLES:
            o=part(sc,k)
            o.matrix_world=P@o.matrix_world
        use_stage()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h182-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H182 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.069,.060,.053),.835))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.153,-.148,.241),25.8,.193,.105,(1,.940,.859)),
        ((.169,.143,.227),16.2,.198,.144,(.908,.949,1)),
        ((.110,-.174,.117),4.8,.158,.189,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,-.007,.055))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.28
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h182-render-",dir=out) as tmpdir:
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
    print("H182 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","scale"),nargs="?",default="hero")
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


# END H182 RECIPE
