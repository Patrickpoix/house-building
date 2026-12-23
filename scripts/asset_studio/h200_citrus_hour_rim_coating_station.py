"""H200 | 'Citrus Hour': tabletop glass rim-coating station.
Original low walnut dock with three removable glazed trays, separate
moistening ring, and two isolated dry channels. Real dock openings,
wide uninterrupted circular working planes; no mixing, food-contact,
cleaning, fluid or retention certification. Temporary drinkware and
granules are render demonstrators only, not counted or exported.
Primary type references as function checks only, not design copies:
https://www.tablecraft.com/Glass-Rimmer-with-3-Swing-Out-Trays
https://www.hendi.eu/en/3-tier-glass-rimmer-4711.html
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

ASSET="H200"
ROLES=("Dock","Feet","Primer","Salt","Sugar","Pad")
MATS=("H200 oiled quartercut smoked walnut","H200 toasted pale limewash glaze","H200 rose clay salt glaze",
      "H200 thyme sugar glaze","H200 dark olive porous wetting ring")
N=192
W=(0.,69.1)
S=(-75.2,-53.3)
G=(75.2,-53.3)
R0=56.7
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
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None];t=math.tau
    curl=.51*np.sin(t*(4.31*x+7.82*y))+.25*np.cos(t*(11.13*x-4.92*y))
    pores=np.clip(.59*np.sin(t*(163.42*x+203.11*y))+.56*np.cos(t*(234.16*x-147.2*y))-.76,0.,1.)
    real=.54*np.sin(t*(73.38*x-6.71*y+.358*curl))+.24*np.cos(t*(164.31*x+22.1*y))
    dust=.49*np.cos(t*(342.27*x+218.63*y))+.24*np.sin(t*(268.1*x-328.9*y))
    def make(i,c,r,h,b,cw,k=37.):
        m=material(out,MATS[i],np.array(c,dtype=np.float32)*(1.+b[...,None]),r,h,k)
        n=m.node_tree.nodes["Principled BSDF"]
        n.inputs["Coat Weight"].default_value=cw;n.inputs["Coat Roughness"].default_value=.408
        return m
    wood=make(0,(.232,.107,.058),.41+.052*real+.041*curl,.0112*(.69*real+.21*pores),.173*real+.131*curl-.157*pores,.20)
    clay=lambda i,c:make(i,c,.38+.046*curl+.031*dust,.008*(.48*dust+.32*pores),
                            .108*curl+.064*dust-.224*pores,.205)
    wet=clay(1,(.525,.446,.327))
    salt=clay(2,(.551,.231,.179))
    sugar=clay(3,(.154,.299,.227))
    pad=make(4,(.074,.117,.069),.692+.064*pores+.034*dust,.073*(.69*pores+.22*dust),
               .09*curl+.17*dust-.59*pores,.002,49.)
    return wood,wet,salt,sugar,pad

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
        uv=me.uv_layers.new(name="Oiled grain and reactive glazes")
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

def line(a,b,n):
    return [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)]

def shape_points(seq):
    out=[]
    for j in range(len(seq)-1):
        a=seq[max(0,j-1)];b=seq[j];c=seq[j+1];d=seq[min(len(seq)-1,j+2)]
        for k in range(12):
            t=k/12.;t2=t*t;t3=t2*t
            out.append(tuple(.5*((2*B)+(-A+C)*t+(2*A-5*B+4*C-D)*t2+(-A+3*B-3*C+D)*t3) for A,B,C,D in zip(a,b,c,d)))
    return out

def dock():
    # Three linked exact top/bottom fields. Internal straight boundaries
    # are vertex shared, never duplicated into an overlapping surface.
    m=Mesh();lookup={}
    def vert(q):
        key=tuple(round(i,7) for i in q)
        if key not in lookup:lookup[key]=m.loop([q])[0]
        return lookup[key]
    k=(-115.,29.8);l=(115.,29.8);j=(0.,-8.8);h=(0.,-123.)
    Wet=shape_points((l,(100.19,70.33),(75.42,108.76),(43.66,135.9),(2.48,143.78),
                       (-38.36,136.93),(-76.08,113.4),(-102.73,80.92),k))
    Salt=shape_points((k,(-142.14,17.93),(-163.13,-15.47),(-164.06,-57.04),
                        (-150.09,-94.92),(-117.65,-123.82),(-73.45,-134.),(-37.81,-131.26),h))
    Sugar=shape_points((h,(37.81,-131.26),(73.45,-134.),(117.65,-123.82),
                         (150.09,-94.92),(164.06,-57.04),(163.13,-15.47),(142.14,17.93),l))
    # Exterior winding is counter-clockwise in XY.
    out=Wet+Salt+Sugar
    C=[(W,Wet+line(k,j,34)+line(j,l,34)),
       (S,Salt+line(h,j,34)+line(j,k,34)),
       (G,Sugar+line(l,j,34)+line(j,h,34))]
    def outer_at(seq,z,f):
        return [vert((x*f,y*f-4.7*(1.-f),z)) for x,y in seq]
    bot=3.90;top=15.63;sf=.9811;tf=.9806
    edges=[outer_at(out,z,f) for z,f in ((bot,sf),(4.11,.9871),(4.92,.9968),(6.57,1.),
                                          (11.57,1.),(13.61,.9955),(15.01,.988),(top,tf))]
    for a,b in zip(edges,edges[1:]):m.join(a,b)
    for (cx,cy),O in C:
        a=outer_at(O,bot,sf);b=outer_at(O,top,tf)
        angles=[math.atan2(y-cy,x-cx) for x,y in O]
        rings=[]
        for z,r in ((bot,53.15),(4.6,52.64),(8.4,52.64),(9.2,53.25),(9.34,55.07),
                    (9.86,55.68),(13.43,55.82),(14.89,56.16),(top,R0)):
            rings.append([vert((cx+r*math.cos(t),cy+r*math.sin(t),z)) for t in angles])
        m.join(rings[0],a)
        for o,i in zip(rings,rings[1:]):m.join(i,o)
        m.join(b,rings[-1])
    return m

def ring(x,y,z,r,p=0.,n=N,wx=1.,wy=1.):
    if not r:return [(x,y,z)]
    return [(x+wx*r*(1.+p*math.cos(22.*a))*math.cos(a), y+wy*r*(1.+p*math.cos(22.*a))*math.sin(a),z)
            for a in (math.tau*i/n for i in range(n))]

def feet():
    m=Mesh()
    for x,y in ((0.,108.65),(-128.3,-72.18),(128.3,-72.18),(0.,-97.31)):
        m.add([ring(x,y,z,r,0,72) for z,r in ((0.,0),(0.,10.13),(.49,11.34),(1.04,11.59),
           (2.80,11.58),(4.31,10.72),(4.55,0))])
    return m

def china(C,wet=False,i=0):
    x,y=C;m=Mesh()
    path=[(8.89,0.,0),(8.91,42.71,0),(8.97,51.47,0),(9.15,51.83,0),(9.38,52.14,0),(9.50,53.4,0),(9.56,54.52,.0004),
       (9.87,54.81,.0004),(11.48,54.91,.0003),(13.14,55.11,.0003),(15.18,55.53,.0007),
       (16.01,55.98,.001),(16.81,57.48,.001),(18.50,59.16,.0014),(21.6,60.62,.0019),
       (24.31,60.68,.0019),(26.79,60.26,.001),(28.51,59.51,.0008),(29.68,58.52,.0007),
       (30.19,57.12,.0006),(29.91,55.71,.00035),(28.88,54.82,.0002)]
    if wet:
        path.extend(((26.41,54.39,0),(21.91,53.63,0),(18.54,52.64,0),(17.65,51.44,0),
          (17.18,47.52,0),(17.12,36.59,0),(17.10,23.4,0),(17.23,20.68,0),
          (17.54,19.27,0),(18.53,18.49,0),(22.81,17.89,0),(24.33,17.01,0),
          (24.86,15.39,0),(25.02,10.03,0),(25.01,0.,0)))
    else:
        path.extend(((26.91,54.39,0),(23.38,53.94,0),(21.72,52.79,0),(20.03,50.51,0),
          (19.47,48.23,0),(19.29,44.65,0),(19.28,35.22,0),(19.29,23.34,0),
          (19.49,19.57,0),(19.8,17.95,0),(21.1,16.27,0),(22.29,15.73,0),
          (23.58,14.59,0),(24.12,11.37,0),(24.20,0.,0)))
    if i==2:
        path=[(z+.12*math.sin(.34*z),r,p) if z>17. else (z,r,p) for z,r,p in path]
    m.add([ring(x,y,z,r,q) for z,r,q in path])
    return m

def pad():
    m=Mesh()
    m.add([ring(*W,z,r,w) for z,r,w in ((17.83,22.81,.0012),(17.85,45.68,.0021),
       (18.19,49.14,.0029),(19.59,51.42,.0031),(22.71,52.08,.0031),(26.41,52.25,.0032),
       (29.07,52.04,.0037),(30.27,51.,.0034),(30.79,49.65,.0032),(30.95,46.81,.0023),
       (31.04,39.45,.0014),(31.06,31.52,.0014),(30.91,24.83,.002),
       (30.44,21.61,.0029),(29.79,20.47,.0029),(28.35,20.17,.0025),
       (24.04,20.41,.0023),(19.69,20.91,.0021),(18.34,21.39,.002))],True)
    return m

def product(root,out):
    w,b,c,d,p=pbr(root,out)
    for k,g,m,n in (
        ("Dock",dock(),w,"three real joined bores and curved waxed wood edges"),
        ("Feet",feet(),p,"four short non-skid foot pads"),
        ("Primer",china(W,True,0),b,"annular deep citrus station with ceramic center guide"),
        ("Salt",china(S,False,1),c,"separate rose salt station with true broad dry lane"),
        ("Sugar",china(G,False,2),d,"separate thyme sugar station with true broad dry lane"),
        ("Pad",pad(),p,"removable porous annular rim-wetting insert"),
    ):
        g.put(k+" | "+n,m,lambda _,x,y,z,a,v:(.53+x*2.77+z*.54,.53+y*3.12+z*1.73))

def coaster_glass():
    m=Mesh()
    x,y=S
    # Inverted broad coupe. Lowest z is the lip, not a filled platform.
    outer=((25.12,45.69,0),(26.21,46.76,0),(27.97,46.93,0),(31.57,46.49,0),
      (36.32,44.31,.002),(41.67,40.27,.003),(47.16,34.7,.003),(52.59,28.66,.004),
      (58.16,21.97,.004),(63.64,15.24,.003),(70.18,9.46,.002),(74.37,5.76,.002),
      (84.3,4.67,0),(101.36,4.57,0),(109.35,5.13,0),(116.36,7.85,0),(120.34,14.88,0),
      (124.3,26.44,0),(126.7,34.24,0),(128.7,35.02,0),(131.42,32.89,0),(132.07,25.47,0),
      (132.22,0.,0))
    inside=((25.07,44.62,0),(26.0,44.02,0),(28.37,44.1,0),(31.63,43.45,0),
      (36.83,41.25,0),(42.47,36.89,0),(48.31,30.4,0),(54.03,23.34,0),
      (59.29,17.2,0),(65.1,10.88,0),(69.73,6.96,0),(70.14,0.,0))
    m.add([ring(x,y,z,r,w,216) for z,r,w in inside[::-1]+outer])
    return m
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
          export_extras=True,export_morph=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H200 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==15 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Five packed 2K walnut, glazed clay and wet-ring materials")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==5 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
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
    A={k:surface(part(sc,k)) for k in ROLES}
    P={k:t for k,(_,t) in A.items()}
    for k,p in P.items():
        n=4 if k=="Feet" else 1
        e={"Dock":-4,"Feet":8,"Pad":0}.get(k,2)
        check((p["bodies"],p["euler"])==(n,e),k+" continuous watertight topology or intentional passes")
    D,F,W0,S0,G0,P0=(A[k][0] for k in ROLES)
    up=(0.,0.,1.);down=(0.,0.,-1.)
    holes=[];seat=[];nested=[];ws=[];dh=[];wa=[];rim=[]
    for C,T in ((W,W0),(S,S0),(G,G0)):
        cx,cy=C
        for j in range(32):
            f=.018+j*math.tau/32.;u=math.cos(f);v=math.sin(f)
            for r in (0.7,12.4,28.65,49.61):
                x=cx+r*u;y=cy+r*v
                check(clear(D,(x,y,2.6),up,14.19),"Three genuine open holes in the wooden carrier")
                holes.append(r)
            for r in (53.57,53.99,54.24):
                x=cx+r*u;y=cy+r*v
                a=11.1-hit(D,x,y,11.1,down)
                b=8.25+hit(T,x,y,8.25,up)
                check(.19<b-a<.39,f"Actual insert's annular bearing shoulder lies close to true dock seat {b-a:.5f}")
                seat.append(b-a)
            for z in (10.51,12.39,14.92):
                r0=hit(D,cx,cy,z,(u,v,0.))
                r1=56.8-hit(T,cx+56.8*u,cy+56.8*v,z,(-u,-v,0.))
                check(.52<r0-r1<1.5,f"Actual removable tray stays inside the wooden bore {r0-r1:.5f}")
                nested.append(r0-r1)
            for r in ((25.45,32.19,44.63,49.37) if C==W else (24.15,36.42,44.69,47.58)):
                z1=37.25-hit(T,cx+r*u,cy+r*v,37.25,down)
                z2=37.25-hit(T,cx+58.31*u,cy+58.31*v,37.25,down)
                check((11.6 if C==W else 9.9)<z2-z1<(13.3 if C==W else 11.3),"Open genuine annular lane from inner island toward rounded keep-out rim")
                if C!=W:dh.append(z2-z1)
        # All three get a wide open working plane for different diameter rings.
        for j in range(60):
            a=.031+j*math.tau/60.
            for r in (23.54,35.8,47.73):
                x=cx+r*math.cos(a);y=cy+r*math.sin(a)
                z=37.2-hit(P0 if C==W else T,x,y,37.2,down)
                if C==W:
                    check(30.68<z<31.08,"One unbroken flat annular wetting plane")
                    wa.append(z)
                else:
                    check(19.04<z<19.56,"Continuous dry working plane accepts rim without center island")
                    rim.append(z)
    cx,cy=W
    for j in range(44):
        a=.014+j*math.tau/44.;u=math.cos(a);v=math.sin(a)
        for z in (21.55,24.9,26.91):
            r0=hit(W0,cx+33*u,cy+33*v,z,(u,v,0.))+33.
            r1=53.19-hit(P0,cx+53.19*u,cy+53.19*v,z,(-u,-v,0.))
            check(1.3<r0-r1<2.6,f"Wetting ring is removable, not intersecting the wall {z}: {r0-r1:.5f}")
            ws.append(r0-r1)
        for r in (23.53,33.67,42.21,48.36):
            x=cx+r*u;y=cy+r*v
            a0=17.13+hit(P0,x,y,17.13,up)
            z0=18.01-hit(W0,x,y,18.01,down)
            check(.41<a0-z0<.94,"Pad underside seats near the real removable well bottom")
    return dict(parts=P,real_dock_bore_pass_rays=len(holes),minimum_insert_radial_gap_mm=round(min(nested),5),
       actual_mounting_seat_gap_mm=[round(min(seat),5),round(max(seat),5)],
       real_working_plane_points=len(wa)+len(rim),dry_lane_depth_mm=[round(min(dh),5),round(max(dh),5)],
       removable_pad_min_outer_radial_gap_mm=round(min(ws),5),wet_use_pose_rim_diameters_mm=[47.08,71.60,95.46],
       not_a_food_contact_or_service_rating=True)

def grains(C,kind):
    x,y=C
    deck=Mesh()
    z0=23.8 if kind=="salt" else 23.52
    rs=[]
    for r,z,w in ((19.75,19.5,.004),(22.04,19.5,.007),(48.29,19.51,.007),(50.2,20.03,.012),
        (51.11,21.82,.015),(49.92,z0-.92,.016),(47.21,z0-.03,.021),(42.29,z0+.11,.025),
        (35.01,z0-.02,.028),(28.02,z0-.14,.028),(22.96,z0-.49,.024),(21.12,z0-.62,.028),
        (19.54,z0-1.35,.015),(19.07,20.3,.011)):
        rs.append([(x+(r*(1.+w*math.sin(7.*a+.21*r)))*math.cos(a),
                    y+(r*(1.+w*math.sin(7.*a+.21*r)))*math.sin(a),
                    z+(w>.013)*.19*math.cos(13.*a+.57*r)) for a in (k*math.tau/144 for k in range(144))])
    deck.add(rs,True)
    m=Mesh()
    j0=0. if kind=="salt" else 3.1
    for j in range(314):
        u=(j+.41)/314.
        a=(j+j0)*2.39996322
        r=math.sqrt(22.18**2+u*(50.55**2-22.18**2))
        Q=x+r*math.cos(a);T=y+r*math.sin(a)
        z=z0+.032*(49.8-r)+.33*math.sin(j*4.81)
        b=.39+.53*(.5+.5*math.sin(j*2.131))**1.4
        f=.17+.54*math.sin(j*.616+2.13)**2
        m.add([[(Q,T,z-.35*b)],[
             (Q+b*math.cos(a+j1*math.pi/2.),T+b*math.sin(a+j1*math.pi/2.),z+(.07 if j1%2==0 else -.09))
              for j1 in range(4)],
              [(Q+.13*b,T-.21*b,z+f*b)]])
    return deck,m

SHOTS={
    "hero":((.000,-.004,.015),(.313,-.413,.327),.445),
    "detail":((-.081,-.048,.033),(.142,-.229,.241),.214),
    "use":((-.010,-.008,.044),(.263,-.451,.321),.438),
    "lift":((.008,.004,.034),(.241,-.425,.387),.575),
}

def stage_pose(sc,view):
    if view=="lift":
        for k,vec in (("Pad",(.114,.081,.018)),("Salt",(-.116,-.009,.014))):
            o=part(sc,k);o.matrix_world=Matrix.Translation(vec)@o.matrix_world
    if view in ("detail","use"):
        s=plain("TMP white salt bed",(.663,.672,.674),.608)
        c=plain("TMP small light salt crumbs",(.871,.89,.891),.407)
        y=plain("TMP brown crystallized sugar bed",(.421,.205,.086),.592)
        b=plain("TMP ochre sugar grains",(.676,.346,.133),.377)
        for c0,key,a,w in ((S,"salt",s,c),(G,"sugar",y,b)):
            x,m=grains(c0,key)
            x.put("TMP annular "+key+" bed",a)
            m.put("TMP loose "+key+" grains",w)
    if view=="use":
        m=plain("TMP pale rose inverted empty cocktail coupe",(.755,.517,.477),.118)
        q=m.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.849
        q.inputs["IOR"].default_value=1.456
        coaster_glass().put("TMP gently inverted broad mouth cocktail glass",m)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h200-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H200 QA",json.dumps(q),flush=True)
    return sc,q
def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.098,.076,.063),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.217,-.247,.411),74.36,.282,.221,(1,.925,.846)),
        ((.291,.279,.363),75.02,.324,.259,(.908,.956,1)),
        ((.192,-.251,.176),31.15,.242,.227,(1,.969,.913))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.000,-.036,.036) if view!="detail" else (-.056,-.033,.037))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.03
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h200-render-",dir=out) as tmpdir:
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
    print("H200 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","lift"),nargs="?",default="hero")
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


# END H200 RECIPE
