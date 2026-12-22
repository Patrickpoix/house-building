"""H128 - "Orchard Pearl": double-ended melon baller.
Original oiled warm walnut palm grip, narrow smoked-bronze ferrules and two
genuinely spherical, vented stainless bowls. No props or logos in either export.
Product geometry reference: dual fixed bowls and true non-suction through vent:
https://www.oxouk.com/products/kitchenware/tools-and-gadgets/fruit-vegetable-tools/double-sided-melon-baller/
https://www.roesle.com/en/melon-potato-baller-oe-3-cm-12-in/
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

ASSET="H128"
N=192
ROLES=("Large","Small","NeckL","NeckS","FerruleL","FerruleS","Grip")
EULER=(0,0,2,2,0,0,2)
HEADS=((-86.20,14.60,15.56,.176,1.82,1), (84.90,10.69,11.54,-.221,1.41,-1))
GRIP=[(-55.50,3.24,2.12,10.35),(-55.23,3.35,2.17,10.31),(-53.90,3.78,2.36,10.09),
      (-51.33,4.42,2.85,9.65),(-48.12,5.17,3.46,9.12),(-43.53,6.30,4.55,8.54),
      (-38.68,7.29,5.53,7.96),(-32.70,8.16,6.52,7.62),(-28.01,8.67,7.08,7.58),
      (-21.73,9.04,7.47,7.47),(-14.52,9.27,7.55,7.55),(-5.37,9.36,7.52,7.52),
      (3.88,9.32,7.46,7.46),(12.45,9.15,7.32,7.32),(21.79,8.91,7.17,7.17),
      (28.25,8.54,6.96,6.96),(33.68,7.88,6.36,6.98),(39.43,6.78,5.35,7.23),
      (43.88,5.85,4.39,7.61),(47.53,4.92,3.46,8.06),(50.26,4.25,2.75,8.45),
      (52.90,3.65,2.33,8.68),(54.72,3.29,2.08,8.87),(55.10,3.25,2.05,8.91)]
# Ferrules are thin sleeves with shaped terminal shadowlines, neither floating nor filling the wood.
FERRULES=[(-55.50,-49.90,1),(55.10,49.92,-1)]
NX=[(-55.50,10.35,3.13,2.05,0.),
    (55.10,8.91,3.13,1.98,0.)]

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
    v=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=v[None,:],v[:,None]
    t=math.tau
    shade=.63*np.cos(t*(3.1*x+5.2*y))+.26*np.sin(t*(7.22*x-4.08*y))
    brushed=.59*np.sin(t*(1.22*x+201*y))+.24*np.cos(t*(2.65*x+319*y))+.12*np.sin(t*(7.64*x-439*y))
    steel=material(out,"H128 warm silver radial satin polish",
                   np.array((.551,.518,.474),dtype=np.float32)*(1+(.049*shade+.053*brushed)[...,None]),
                   .313+.031*shade+.050*brushed,.009*(.50*brushed+.09*shade),195.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.82
    swirl=.31*np.cos(t*(1.11*x-2.57*y))+.23*np.sin(t*(2.48*x+4.48*y))
    band=.52*np.sin(t*(1.31*x+20.8*y+swirl))+.29*np.cos(t*(2.19*x+43.1*y+swirl))
    fibres=.54*np.sin(t*(2.71*x+131*y+swirl))+.28*np.cos(t*(3.72*x+221*y))
    pores=(.5+.5*np.sin(t*(2.29*x+186*y+swirl)))**15
    wood=material(out,"H128 longitudinal warm golden walnut",
                  np.array((.353,.178,.084),dtype=np.float32)*
                  (1+(.146*band+.057*shade+.071*fibres-.175*pores)[...,None]),
                  .459+.052*band+.039*pores,.017*(.31*band+.33*fibres-.28*pores),131.)
    sh=wood.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.15
    sh.inputs["Coat Roughness"].default_value=.42
    brass=plain("H128 smoked bronze sleeve",(.267,.131,.055),.37)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.71
    return steel,wood,brass

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sign_pow(x,p):
    return math.copysign(abs(x)**p,x)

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
        uv=me.uv_layers.new(name="Formed bowls and lengthwise walnut grain")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith(("Large","Small")):
                    cx,ri,ro,a,e,s=HEADS[0 if role.startswith("Large") else 1]
                    u,w=x-cx*.001,y*math.cos(a)+(z-ro*.001)*math.sin(a)
                    r=math.hypot(u,w)
                    t=math.atan2(w,u)+.15
                    uv.data[i].uv=(.50+(r/.039)*math.cos(t),.50+(r/.039)*math.sin(t))
                else:
                    uv.data[i].uv=(.5+x/.133,.5+(y+.22*z)/.031)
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



def dlocal(dx,dy,dz,a):
    return (dx,dy*math.cos(a)-dz*math.sin(a),dy*math.sin(a)+dz*math.cos(a))

def world(h,dx,dy,dz):
    cx,ri,ro,a,vent,s=h
    x,y,z=dlocal(dx,dy,dz,a)
    return (cx+x,y,ro+z)

def sphere_z(r,R):
    return -math.sqrt(R*R-r*r)

def bowl(h,key,m):
    _,ri,ro,a,v,_=h
    r0=v+.44
    outer=[(ro*math.sin(b),-ro*math.cos(b))
           for b in (math.asin(r0/ro)+(1.485-math.asin(r0/ro))*j/43 for j in range(44))]
    inner=[(ri*math.sin(b),-ri*math.cos(b))
           for b in (math.asin(r0/ri)+(1.514-math.asin(r0/ri))*j/43 for j in range(44))]
    # Rim is a small rolled cut lip; real annular mesh continues through a smoothed ejection vent.
    lip=[(ro*.9981,-ro*.0622),(ro*.9989,-ro*.0454),(ro*.9970,-ro*.0309),
         (ro*.9925,-ro*.0236),(ro*.9808,-ro*.0283),(ri+.36,-ri*.0382),
         (ri+.17,-ri*.0481),(ri+.064,-ri*.0533)]
    a0,b0=sphere_z(r0,ro),sphere_z(r0,ri)
    vent=[(v+.19,b0-.045),(v+.052,b0-.157),(v,b0-.278),(v,a0+.295),
          (v+.052,a0+.169),(v+.18,a0+.067)]
    arr=outer+lip+inner[::-1]+vent
    M=Mesh()
    seq=[[world(h,*polar(r,math.tau*i/N),z) for i in range(N)] for r,z in arr]
    M.add(seq,True)
    return M.put(key+" | vented true spherical fruit bowl",m)

def sample(x):
    for p,q in zip(GRIP,GRIP[1:]):
        if min(p[0],q[0])<=x<=max(p[0],q[0]):
            s=(x-p[0])/(q[0]-p[0])
            return tuple(p[i]+s*(q[i]-p[i]) for i in range(1,4))
    if x<GRIP[0][0]:return GRIP[0][1:]
    return GRIP[-1][1:]

def wg(x,y,z,t):
    k=.026*max(0.,min(1.,(x+47.)/9.,(46-x)/9.))
    return (x,y*(1+k*math.cos(5*t+.42)),z)

def grip(m):
    M=Mesh()
    P=[[(GRIP[0][0],0,GRIP[0][-1])]]
    for x,a,b,z in GRIP:
        P.append([wg(x,a*sign_pow(math.cos(t),.91),z+b*sign_pow(math.sin(t),.97),t)
                  for t in (math.tau*i/N for i in range(N))])
    P.append([(GRIP[-1][0],0,GRIP[-1][-1])])
    M.add(P)
    return M.put("Grip | hand-oiled golden walnut",m)

def ferrule(k,m):
    x,y,si=FERRULES[k]
    specs=[(.035,.121,.127),(.18,.300,.271),(.52,.381,.345),(.84,.385,.335),
           (1.22,.351,.306),(1.55,.290,.249),(1.74,.300,.267),(2.07,.361,.299),
           (3.53,.375,.322),(4.72,.353,.297),(abs(y-x)-.37,.319,.264),
           (abs(y-x)-.035,.193,.171),(abs(y-x)-.067,.066,.065),
           (abs(y-x)-.41,.070,.072),(4.11,.077,.079),(2.22,.074,.082),
           (.33,.083,.083),(.070,.068,.065)]
    # Track the same taper as the wood so neither sleeve breaks through the handle.
    ring=[]
    for q,ya,za in specs:
        u=x+si*q
        a,b,z=sample(u)
        P=[]
        for i in range(128):
            t=math.tau*i/128
            P.append((u,(a+ya)*sign_pow(math.cos(t),.91),z+(b+za)*sign_pow(math.sin(t),.97)))
        ring.append(P)
    M=Mesh(); M.add(ring,True)
    return M.put(("FerruleL" if not k else "FerruleS")+" | warm bronze fitted trim",m)

def neck(h,k,m):
    cx,ri,ro,a,v,sgn=h
    x,z,yw,zw,_=NX[k]
    dz=ro-(4.92 if not k else 3.62)
    xcut=cx+sgn*(math.sqrt(ro*ro-(dz-ro)**2)-.16)
    ss=[(0.,yw,zw,z),(.055,yw-.08,zw-.055,z),
        (.182,yw-.19,zw-.102,z*.84+dz*.16),
        (.32,yw-.39,zw-.162,z*.64+dz*.36),
        (.48,yw-.62,zw-.232,z*.45+dz*.55),
        (.66,yw-.64,zw-.354,z*.27+dz*.73),
        (.80,yw-.49,zw-.44,z*.11+dz*.89),
        (.91,2.52,1.39,dz),(.979,2.45,1.31,dz),(1.,2.34,1.26,dz)]
    seq=[[(x,0,z)]]
    for u,b,c,z1 in ss:
        X=x+u*(xcut-x)
        R=[]
        for i in range(128):
            t=math.tau*i/128
            Y,Z=b*math.cos(t),z1+c*math.sin(t)
            fit=cx+sgn*(math.sqrt(ro*ro-Y*Y-(Z-ro)**2)-.16)
            # Endpoint follows spherical shell; minimum remaining clearance to inner bowl is audited below.
            X1=X+(fit-xcut)*max(0.,min(1.,(u-.91)/.09))
            R.append((X1,Y,Z))
        seq.append(R)
    for shrink in (.84,.65,.46,.27,.12):
        R=[]
        for i in range(128):
            t=math.tau*i/128
            Y,Z=2.34*shrink*math.cos(t),dz+1.26*shrink*math.sin(t)
            X=cx+sgn*(math.sqrt(ro*ro-Y*Y-(Z-ro)**2)-.16)
            R.append((X,Y,Z))
        seq.append(R)
    seq.append([(xcut,0,dz)])
    M=Mesh();M.add(seq)
    return M.put(("NeckL" if not k else "NeckS")+" | forged contoured shank",m)

def product(root,out):
    steel,wood,brass=pbr(root,out)
    for i,(h,key) in enumerate(zip(HEADS,("Large","Small"))):
        bowl(h,key,steel)
        neck(h,i,steel)
        ferrule(i,brass)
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
    print("H128 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K stainless and timber maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==3 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("radial satin polish","golden walnut"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked steel and wood PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only seven intended product meshes")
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
    lo=[min(p["lo_mm"][i] for p in S.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in S.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(197.93<dims[0]<198.45 and 30.70<dims[1]<31.24 and 17.38<dims[2]<18.68,
          f"Two-ended fruit scoop dimensions {dims}")
    check(abs(lo[2])<.018 and [(S[k]["bodies"],S[k]["euler"]) for k in ROLES]==list(zip([1]*7,EULER)),
          "Two genuine vented bowl shells, fitted rings and solid shanks")
    ground=[]
    for key,(x,ri,ro,a,vent,s) in zip(("Large","Small"),HEADS):
        for xx,yy in ((0.,0.),(.42,.12),(-.42,-.12)):
            ground.append(-1+hit(T[key],x+xx,yy,-1,(0,0,1)))
    for x in (-19.5,-10.,.15,8.5,15.1,22.):
        ground.append(-1+hit(T["Grip"],x,0,-1,(0,0,1)))
    check(max(map(abs,ground))<.045,"Two bowl soles and the grip heel support a real common rest plane")
    parts={}
    for ix,(key,nkey,h) in enumerate(zip(("Large","Small"),("NeckL","NeckS"),HEADS)):
        x,ri,ro,a,vent,sgn=h
        A=[(i+.192)*math.tau/32 for i in range(32)]
        q0=world(h,0,0,0)
        inside=[]
        wall=[]
        rays=0
        for t in A:
            for beta in (.255,.379,.537,.73,.93,1.15,1.34):
                u,v=polar(math.sin(beta),t)
                d=dlocal(u,v,-math.cos(beta),a)
                r=hit(T[key],*q0,d)
                end=tuple(b+c*(r+.018) for b,c in zip(q0,d))
                w=.018+hit(T[key],*end,d)
                inside.append(r)
                wall.append(w)
            for frac in (0.,.33,.66,.92):
                u,v=polar(vent*frac,t)
                q=world(h,u,v,-ro-1.28)
                d=dlocal(0,0,1,a)
                check(clear(T[key],q,d,4.41),"Genuine through vent; release path is not embossed")
                rays+=1
        check(max(abs(r-ri) for r in inside)<.018 and
              max(abs(r-(ro-ri)) for r in wall)<.019,
              f"True spun hemisphere wall over working arc {key} {min(inside),max(inside),min(wall),max(wall)}")
        weld=[]
        interior=[]
        Z=ro-(4.92 if not ix else 3.62)
        for y in (-1.3,-.65,0.,.65,1.30):
            for z in (Z-.52,Z-.26,Z,Z+.26,Z+.52):
                q=(x,y,z)
                d=(sgn,0,0)
                skin=hit(T[key],*q,d)
                back=(x+sgn*(skin+.02),y,z)
                surface_x=skin+.02+hit(T[key],*back,d)
                hard=hit(T[nkey],*q,d)
                weld.append(surface_x-hard)
                interior.append(hard-skin)
        check(.124<min(weld) and max(weld)<.205 and min(interior)>.64,
              f"Contoured shank mates to exterior without entering the usable bowl {key}: {weld}")
        parts[key]=dict(formed_ball_diameter_mm=round(2*sum(inside)/len(inside),4),
                        sculpted_inner_radius_range_mm=[round(min(inside),4),round(max(inside),4)],
                        bowl_wall_mm=[round(min(wall),4),round(max(wall),4)],
                        proven_release_vent_diameter_mm=round(2*vent*.92,4),vent_rays=rays,
                        actual_spherical_rays=len(inside),weld_exterior_seat_range_mm=[round(min(weld),4),round(max(weld),4)],
                        min_shank_clearance_to_bowl_interior_mm=round(min(interior),4))
    couplings=[]
    outer_gap=[]
    for i,(k,n) in enumerate((("FerruleL","NeckL"),("FerruleS","NeckS"))):
        x,y,sgn=FERRULES[i]
        a,b,z=sample(x)
        for t in (j*math.tau/24 for j in range(24)):
            u,v=polar(1.40,t)
            p=(x-.48*sgn,u,z+v)
            gap1=x-.48*sgn+sgn*hit(T["Grip"],*p,(sgn,0,0))
            q=(x+.48*sgn,u,z+v)
            gap2=x+.48*sgn-sgn*hit(T[n],*q,(-sgn,0,0))
            couplings.append(gap2-gap1)
            u,v=polar(1.,t)
            for D in (.61,1.24,2.86,4.32,5.02):
                X=x+sgn*D
                a1,b1,z1=sample(X)
                gw=hit(T["Grip"],X,0,z1,(0,u,v))
                ring=hit(T[k],X,0,z1,(0,u,v))
                outer_gap.append(ring-gw)
    check(max(map(abs,couplings))<.024 and .041<min(outer_gap) and max(outer_gap)<.15,
          f"Wood seat and two slim ferrules actually follow shanks {max(map(abs,couplings)), min(outer_gap), max(outer_gap)}")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=S,
                bowl_geometry=parts,grip_ferrule_clearance_mm=[round(min(outer_gap),4),round(max(outer_gap),4)],
                grip_shank_face_gap_max_mm=round(max(map(abs,couplings)),5),
                limitations="Geometric verification only; no physical resistance, dishwasher or food-contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h128-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H128 QA",json.dumps(q),flush=True)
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


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        witnesses()

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.127,.147,.117),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.144,-.166,.208),23,.267,.165,(1,.944,.865)),
        ((.124,.141,.207),17,.218,.124,(.906,.953,1)),
        ((.109,-.151,.099),5.1,.105,.078,(1,.948,.886))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.002,0,.012))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.004,0,.011),(-.055,-.215,.165),.229),
        "detail": ((-.050,-.014,.014),(-.039,-.130,.164),.151),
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
        orient=orient @ Quaternion((0,0,1),math.radians(18.7))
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
    scene.view_settings.exposure=-1.03
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h128-render-",dir=out) as tmpdir:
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
    print("H128 PNG SAVED",dest,flush=True)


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

# END H128 RECIPE

# END H128 RECIPE
