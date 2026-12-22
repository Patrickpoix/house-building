"""H132 - "Sage Pocket": graduated handheld herb and leafy-green stripper.
Original rounded stainless carry card, warm olivewood pads and bronzed hanging
eye. Seven progressively sized and directional, smoothly beveled through bores.
Reference only for general pull-through destemming, not silhouette or branding:
https://www.chefn.com/products/looseleaf-kale-and-greens-stripper
https://www.oxo.com/kitchen-and-herb-scissors-361.html
Only the product goes in BLEND/GLB; the herb witness exists only in detail.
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

ASSET="H132"
ROLES=("Plate","Crown","Heel","Eye")
K={"Plate":-14,"Crown":0,"Heel":0,"Eye":0}
XS=(-47.5,-35.0,-20.2,-3.0,16.3,46.6)
YS=(-16.8,0.,16.8)
SUB=10
TH=1.72
WC=33.06
EYE=(37.81,.48,6.38,4.84)
# (grid column,grid row): center x, center y, working bore radius.
HOLES={(0,0):(-42.2,-8.28,.88),(1,0):(-27.88,-8.52,1.24),
       (2,0):(-12.46,-9.06,1.66),(3,0):(5.91,-8.86,2.23),
       (0,1):(-42.03,8.67,2.83),(1,1):(-27.34,8.71,3.62),(2,1):(-11.46,8.58,5.22)}
WOOD_TOP=[(16.20,17.45,6.55,1.72),(16.92,18.43,7.15,1.74),(17.41,19.09,7.44,1.89),
          (17.48,19.26,7.51,2.21),(17.38,19.23,7.57,2.49),(17.27,19.05,7.59,3.11),
          (17.08,18.97,7.49,3.83),(16.87,18.80,7.44,4.26),(16.44,18.41,7.43,4.59),
          (15.64,17.49,7.31,4.76),(-6.70,5.15,0.,4.76),(-6.47,4.94,0.,4.63),
          (-6.41,4.89,0.,4.49),(-6.40,4.89,0.,3.03),(-6.40,4.88,0.,1.93),(-6.45,4.92,0.,1.72)]
WOOD_LOW=[(16.24,17.54,6.59,0.),(16.83,18.43,7.03,.153),(17.23,18.76,7.18,.397),
          (17.45,19.05,7.42,.791),(17.43,19.19,7.51,1.35),(17.38,19.12,7.50,1.78),
          (17.24,18.96,7.43,2.20),(16.82,18.45,7.04,2.55),(-6.44,4.92,0.,2.55),
          (-6.42,4.9,0.,2.1),(-6.41,4.88,0.,1.1),(-6.41,4.88,0.,.24),
          (-6.48,4.96,0.,.055),(-6.65,5.12,0.,0.)]
# radius a,b and world z. Small end flare is an intentional seat into outer palm pads.
GROMMET=[(4.31,3.46,.032),(4.51,3.61,.032),(6.73,5.04,.032),(7.05,5.31,.110),
         (7.10,5.37,.228),(6.97,5.24,.356),(6.67,4.96,.467),(6.20,4.67,.582),
         (6.20,4.67,1.25),(6.20,4.67,2.33),(6.20,4.67,4.58),(6.20,4.67,6.72),
         (6.45,4.82,7.12),(6.86,5.15,7.21),(7.06,5.30,7.28),(7.11,5.36,7.40),
         (6.97,5.27,7.525),(6.75,5.04,7.565),(4.52,3.62,7.565),(4.35,3.48,7.51),
         (4.22,3.37,7.29),(4.19,3.34,7.10),(4.19,3.34,4.65),(4.19,3.34,2.12),
         (4.19,3.34,.45),(4.21,3.37,.14)]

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
    c=.52*np.cos(t*(3.2*x+5.6*y))+.31*np.sin(t*(7.3*x-5.9*y))+.13*np.cos(t*(13*x+22*y))
    s=.51*np.sin(t*(2.3*x+199*y))+.33*np.cos(t*(3.6*x+288*y))+.14*np.sin(t*(3.29*x+351*y))
    steel=material(out,"H132 warm satin grain across stamped steel",np.array((.476,.444,.397),dtype=np.float32)*
                   (1+(.077*c+.062*s)[...,None]),.33+.055*s+.035*c,.008*(.42*s+.13*c),115.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.795
    wave=.42*np.sin(t*(1.38*x+12.9*y+.30*c))+.34*np.cos(t*(1.04*x+24.5*y+.47*c))
    strip=(.5+.5*np.sin(t*(2.4*x+24.8*y+.39*c)))**12
    fibres=.56*np.sin(t*(1.8*x+141*y+.34*wave))+.27*np.cos(t*(1.93*x+211*y))
    wood=material(out,"H132 dark figuring in honey olivewood",np.array((.505,.268,.112),dtype=np.float32)*
                  (1+(.201*wave+.09*c+.054*fibres-.31*strip)[...,None]),
                  .465+.051*wave+.027*strip,.014*(.35*wave+.24*fibres-.20*strip),40.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.15
    brass=plain("H132 snug old bronze carrying eye",(.371,.194,.076),.379)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    return steel,wood,brass

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sm(v):
    q=max(0.,min(1.,v))
    return q*q*(3.-2.*q)

def zz(x):
    return 2.10+.008*x-1.645*sm((-x-43)/12.)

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
        uv=me.uv_layers.new(name="Drawn steel and olivewood grain atlas")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith(("Crown","Heel")):
                    uv.data[i].uv=(.50+(x-.033)/.042,.50+(y+.13*z)/.043)
                else:
                    uv.data[i].uv=(.5+x/.112,.5+(y+.24*z)/.061)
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

def edge_loop(i,j,w,h):
    return [(i+k,j) for k in range(w)]+[(i+w,j+k) for k in range(h)]+[
           (i+k,j+h) for k in range(w,0,-1)]+[(i,j+k) for k in range(h,0,-1)]

def interp(p,i):
    j=min(len(p)-2,i//SUB)
    a=(i-j*SUB)/SUB
    return p[j]+a*(p[j+1]-p[j])

def desc(i,j):
    return interp(XS,i),interp(YS,j)

def steel_outline(u,v,k):
    x,y=outline(54.57*k,25.24*k,13.7*k,u,v)
    return (x-.57+.605*v**3+.38*u*v*v,y*(.979+.059*u)+.60*u*v*v)

def sheet(m):
    M=Mesh()
    B=edge_loop(0,0,5*SUB,2*SUB)
    angles=[]
    inboard=[]
    for i,j in B:
        x,y=desc(i,j)
        a,b=x+.57,y
        d=math.hypot(a,b)
        angles.append((a/d,b/d))
        inboard.append((x,y))
    rim=[]
    for k,dz in ((.989,0.),(.996,.078),(1.,.196),(1.,1.525),(.997,1.636),(.990,TH)):
        P=[]
        for u,v in angles:
            x,y=steel_outline(u,v,k)
            P.append((x,y,zz(x)+dz))
        rim.append(M.loop(P))
    for a,b in zip(rim,rim[1:]):
        M.join(a,b)
    grids=[{},{}]
    lower=[]
    upper=[]
    partitions=[(i,j,SUB) for j in (0,1) for i in range(4)]+[(4,0,2*SUB)]
    for i,j,ny in partitions:
        box=edge_loop(SUB*i,SUB*j,SUB,ny)
        links=[]
        for side,dz in enumerate((0.,TH)):
            q=grids[side]
            P=[]
            for a,b in box:
                if (a,b) not in q:
                    x,y=desc(a,b)
                    q[a,b]=M.loop([(x,y,zz(x)+dz)])[0]
                P.append(q[a,b])
            links.append(P)
        if i!=4 and (i,j) not in HOLES:
            x0,y0=desc(i*SUB,j*SUB)
            x1,y1=desc((i+1)*SUB,(j+1)*SUB)
            x,y=(x0+x1)*.5,(y0+y1)*.5
            C,D=[M.loop([(x,y,zz(x)+dz)]) for dz in (0.,TH)]
            M.join(C,links[0]); M.join(links[1],D)
            continue
        if i==4:
            cx,cy,a,b=EYE
            slopes=[(.080,0.),(.027,.147),(0.,.283),(0.,1.387),(.030,1.571),(.09,TH)]
        else:
            cx,cy,a=HOLES[i,j]
            b=a
            bias=.112+.027*a
            slopes=[(.066+.014*a,0.),(.027,.112),(0.,.235),(0.,1.104),(bias*.63,1.512),(bias,TH)]
        throat=[]
        for d,dz in slopes:
            P=[]
            for k,l in box:
                x0,y0=desc(k,l)
                t=math.atan2(y0-cy,x0-cx)
                x=cx+(a+d)*math.cos(t)
                y=cy+(b+d)*math.sin(t)
                P.append((x,y,zz(x)+dz))
            throat.append(M.loop(P))
        M.join(throat[0],links[0])
        M.join(links[1],throat[-1])
        for a,b in zip(throat,throat[1:]):
            M.join(b,a)
    M.join([grids[0][i,j] for i,j in B],rim[0])
    M.join(rim[-1],[grids[1][i,j] for i,j in B])
    return M.put("Plate | seven graduated stems plus separate carry aperture",m)

def wood(top,m):
    profile=WOOD_TOP if top else WOOD_LOW
    Q=[]
    M=Mesh()
    for a,b,r,z in profile:
        P=[]
        for j in range(176):
            t=math.tau*j/176
            u,v=polar(1.,t)
            if a<0:
                x,y=EYE[0]+(-a)*u,EYE[1]+b*v
            else:
                ox,oy=outline(a,b,r,u,v)
                x=WC+ox+.41*v*v
                y=oy+.58*u*v*v
            h=zz(x)+z if top else zz(x)*z/2.55
            P.append((x,y,h))
        Q.append(P)
    M.add(Q,True)
    return M.put(("Crown" if top else "Heel")+" | polished oiled olivewood palm scale",m)

def eye(m):
    cx,cy,_,_=EYE
    M=Mesh()
    Q=[]
    for a,b,z in GROMMET:
        P=[]
        for i in range(180):
            u,v=polar(1.,i*math.tau/180)
            P.append((cx+a*u,cy+b*v,z))
        Q.append(P)
    M.add(Q,True)
    return M.put("Eye | rolled old-bronze through grommet",m)

def product(root,out):
    steel,palm,rim=pbr(root,out)
    sheet(steel)
    wood(True,palm)
    wood(False,palm)
    eye(rim)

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
    print("H132 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K steel and olivewood maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==3 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("satin grain across stamped","figuring in honey olivewood"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked steel and olivewood PBR")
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
    S={k:p[1] for k,p in P.items()}
    lo=[min(row["lo_mm"][i] for row in S.values()) for i in range(3)]
    hi=[max(row["hi_mm"][i] for row in S.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(108.97<dims[0]<109.36 and 51.83<dims[1]<52.02 and 7.54<dims[2]<7.59,
          f"Rounded carry-card size {dims}")
    check(abs(lo[2])<.016 and all(row["bodies"]==1 and row["euler"]==K[k] for k,row in S.items()),
          "Seven distinct working bores plus one independent eye; no concealed or flat-shaded aperture")
    proof=[]
    for key in ((0,0),(1,0),(2,0),(3,0),(0,1),(1,1),(2,1)):
        cx,cy,R=HOLES[key]
        A=[(i+.284)*math.tau/24 for i in range(24)]
        bore=[]
        lips=[]
        rays=0
        for t in A:
            for s in (.0,.35,.69,.94):
                x,y=polar(s*R,t)
                check(clear(T["Plate"],(cx+x,cy+y,1.23),(0,0,1),4.3),
                      "Every graduated cylindrical stem gauge stays clear")
                rays+=1
            u,v=polar(1.,t)
            bore.append(hit(T["Plate"],cx,cy,zz(cx)+.63,(u,v,0)))
            x,y=polar(R+.059+.004*R,t)
            x+=cx;y+=cy
            plate_top=zz(x)+3.05-hit(T["Plate"],x,y,zz(x)+3.05,(0,0,-1))
            lips.append(zz(x)+TH-plate_top)
        check(max(abs(q-R) for q in bore)<.067 and min(lips)>.165 and max(lips)<.65,
              f"Actual beveled pulling bore {key}, r{R}, observed {min(bore),max(bore)}, lip {min(lips),max(lips)}")
        proof.append(dict(nominal_bore_mm=2*R,checked_largest_axial_gauge_mm=round(1.88*R,4),
                          actual_bore_mm=[round(2*min(bore),4),round(2*max(bore),4)],
                          entry_bevel_depth_range_mm=[round(min(lips),4),round(max(lips),4)],
                          axial_rays=rays))
    tooth=[]
    wood=[]
    ground=[]
    for x in (21.1,25.72,30.47,46.6,48.08):
        for y in (-6.67,-.4,7.12):
            q=zz(x)
            l=q+.25-hit(T["Heel"],x,y,q+.25,(0,0,-1))
            a=q-.35+hit(T["Plate"],x,y,q-.35,(0,0,1))
            b=q+TH+.31-hit(T["Plate"],x,y,q+TH+.31,(0,0,-1))
            c=q+TH-.32+hit(T["Crown"],x,y,q+TH-.32,(0,0,1))
            tooth.append(a-l)
            wood.append(c-b)
    for x,y in ((33.,11.),(28.,-8.4),(23.0,0.),(41.4,10.08),(45.6,-3.2)):
        ground.append(-.35+hit(T["Heel"],x,y,-.35,(0,0,1)))
    for y in (-.62,0.,.62):
        ground.append(-.35+hit(T["Plate"],-54.49,y,-.35,(0,0,1)))
    check(max(abs(q) for q in ground)<.039 and max(abs(q) for q in tooth+wood)<.026,
          f"Flat palm rest plus downturned toe; both woods are seated on actual stamped steel {ground,wood,tooth}")
    cx,cy,aa,bb=EYE
    clearance=[]
    axial=0
    grommet_bottom=[]
    grommet_top=[]
    for t in ((j+.17)*math.tau/32 for j in range(32)):
        for s in (.0,.39,.71,.92):
            x=cx+4.17*s*math.cos(t)
            y=cy+3.32*s*math.sin(t)
            q=(x,y,-.17)
            check(all(clear(T[k],q,(0,0,1),7.9) for k in ROLES),
                  "Separate carry-through passage passes all four components")
            axial+=1
        u,v=polar(1.,t)
        for z,host in ((.99,"Heel"),(1.78,"Heel"),(2.77,"Plate"),(3.48,"Plate"),(4.71,"Crown"),(5.85,"Crown"),(6.58,"Crown")):
            actual=hit(T["Eye"],cx,cy,z,(u,v,0))
            ext=actual+.02+hit(T["Eye"],cx+(actual+.02)*u,cy+(actual+.02)*v,z,(u,v,0))
            seat=hit(T[host],cx,cy,z,(u,v,0))
            clearance.append(seat-ext)
        x,y=cx+6.62*math.cos(t),cy+5.08*math.sin(t)
        t1=7.77-hit(T["Eye"],x,y,7.77,(0,0,-1))
        t0=7.70-hit(T["Crown"],x,y,7.70,(0,0,-1))
        grommet_top.append(t1-t0)
        b1=-.24+hit(T["Eye"],x,y,-.24,(0,0,1))
        b0=-.23+hit(T["Heel"],x,y,-.23,(0,0,1))
        grommet_bottom.append(b1-b0)
    check(.116<min(clearance) and max(clearance)<.29 and .27<min(grommet_top) and max(grommet_top)<.56
          and min(grommet_bottom)>-.026 and max(grommet_bottom)<.22,
          f"Separate riveted carrying eye holds both palm pads over open aperture {min(clearance),max(clearance),min(grommet_top),max(grommet_top)}")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=S,
                working_bores=proof,independent_eye_axial_rays=axial,
                bronze_eye_clearance_mm=[round(min(clearance),4),round(max(clearance),4)],
                palm_gap_max_mm=round(max(map(abs,wood+tooth)),4),
                limitations="Geometric audit only; not measured leaf throughput, dishwasher or food-contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h132-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H132 QA",json.dumps(q),flush=True)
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


def rosemary_leaf(base,bend,tip,width,mat):
    P=Vector(base); Q=Vector(bend); R=Vector(tip)
    M=Mesh(); seq=[[tuple(P)]]
    for j in range(1,18):
        f=j/18.
        c=(1-f)**2*P+2*(1-f)*f*Q+f*f*R
        tan=(Q-P)*(1-f)+(R-Q)*f
        side=tan.cross(Vector((0.06,.07,1.0))).normalized()
        up=side.cross(tan).normalized()
        s=math.sin(f*math.pi)**.79*(1.-.22*f)
        A=width*s
        ring=[]
        for h in range(14):
            t=h*math.tau/14
            ring.append(tuple(c+side*(A*math.cos(t))+up*(A*.26*math.sin(t)+.14*s*math.cos(t)**2)))
        seq.append(ring)
    seq.append([tuple(R)])
    M.add(seq)
    M.put("Temporary narrow rosemary leaf",mat)

def witnesses():
    stalk=plain("Temporary natural green-brown rosemary stem",(.143,.174,.066),.558)
    herbs=tuple(plain("Temporary rosemary leaf",q,.472) for q in
                ((.087,.168,.065),(.102,.194,.078),(.136,.218,.097)))
    for m in herbs:
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Subsurface Weight"].default_value=.113
        sh.inputs["Subsurface Scale"].default_value=.0009
    pts=[(-12.57,-8.98,.76),(-12.51,-9.00,2.22),(-12.42,-9.10,4.47),(-12.23,-9.23,6.18),
         (-10.85,-6.88,8.74),(-8.38,-4.57,11.01),(-5.35,-1.40,13.05),(-1.6,.77,14.58),
         (2.82,3.38,15.93),(7.4,7.24,17.46),(12.14,10.07,17.79),
         (16.84,12.35,17.1),(20.6,13.73,16.0)]
    V=[Vector(p) for p in pts]
    M=Mesh()
    seq=[[pts[0]]]
    for j,p in enumerate(V):
        tangent=V[min(len(V)-1,j+1)]-V[max(0,j-1)]
        u=tangent.cross(Vector((0.,1.,0.))).normalized()
        v=tangent.normalized().cross(u)
        r=.68-.40*(j/(len(V)-1))**1.38
        seq.append([tuple(p+u*(r*math.cos(t))+v*(r*math.sin(t))) for t in (i*math.tau/20 for i in range(20))])
    seq.append([pts[-1]])
    M.add(seq)
    M.put("Temporary rosemary stem threaded through 3.32 mm bore",stalk)
    for j in range(4,len(V)-1):
        C=V[j]
        tangent=V[j+1]-V[j-1]
        d=Vector((tangent.x,tangent.y,.0)).normalized()
        Q=Vector((-d.y,d.x,0.))
        L=13.66-.58*(j-4)
        for sign in (-1,1):
            s=sign*(1.05+.10*math.sin(j*1.55))
            B=C+.18*sign*Q
            C1=C+d*L*.31+Q*(L*.41*s)+Vector((0,0,3.5))
            R=C+d*L*.64+Q*(L*.63*s)+Vector((0,0,2.2+.55*math.cos(j*.77+sign)))
            rosemary_leaf(B,C1,R,.79+.17*math.cos(j*.71+sign),herbs[(j+(sign>0))%3])
    for i,(x,y,phi,L) in enumerate(((-39.,-29.8,-.30,12.6),(-30.0,-32.16,.92,9.5),(-24.7,-34.4,.41,12.0))):
        rosemary_leaf((x,y,.29),(x+L*.46*math.cos(phi),y+L*.53*math.sin(phi),1.03),
                      (x+L*math.cos(phi),y+L*math.sin(phi),.24),.83,herbs[i])


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        witnesses()

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.126,.132,.109),.845))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.106,-.126,.176),17,.221,.132,(1,.945,.855)),
        ((.096,.114,.155),13,.184,.102,(.912,.954,1)),
        ((.064,-.102,.069),3.8,.094,.069,(1,.952,.880))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.003))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.003),(.044,-.146,.163),.140),
        "detail": ((-.015,-.004,.008),(.072,-.142,.139),.122),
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
        orient=orient @ Quaternion((0,0,1),math.radians(13.9))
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
    scene.view_settings.exposure=-1.06
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h132-render-",dir=out) as tmpdir:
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
    print("H132 PNG SAVED",dest,flush=True)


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

# END H132 RECIPE

# END H132 RECIPE

# END H132 RECIPE
