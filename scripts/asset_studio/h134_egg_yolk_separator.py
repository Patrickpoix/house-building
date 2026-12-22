"""H134 - "Harbor Yolk": nesting gravity egg separator.
Original crescent-slotted satin almond stoneware cradle over a separate tinted
glass egg-white cup with pouring lip. No food or shell in either product file.
Primary references only for holding the yolk while letting white drain:
https://www.westmark.de/en-us/egg-separator-10862260
https://www.mot.be/resource/Tool/egg-separator?lang=en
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

ASSET="H134"
ROLES=("Catcher","Separator")
K={"Catcher":2,"Separator":-4}
N=240
T0=-math.pi
J0,J1=5,9
SLOTS=((24,68),(104,148),(184,228))
SEAT_Z=37.76
R=[0.,7.56,11.28,14.46,16.36,17.70,18.77,20.26,22.02,23.61,25.20,27.56,
   30.42,33.92,37.07,40.52,41.62]
U=[29.73,29.78,30.03,30.74,31.19,31.67,32.035,32.762,33.574,34.399,35.224,
   36.334,37.90,38.94,39.53,40.18,40.61]
L=[27.37,27.43,27.66,28.36,28.80,29.22,29.55,30.27,31.02,31.87,32.62,33.65,
   34.68,35.53,36.09,36.64,37.29]
SKIRT=[(42.39,40.84),(43.52,40.85),(44.55,40.78),(45.20,40.48),(45.53,40.02),
       (45.61,39.45),(45.47,38.85),(45.24,38.26),(44.72,37.76),
       (43.58,37.76),(42.02,37.76),(41.56,37.56),(41.39,37.32)]
CATCH=[(0.,0.),(28.16,0.),(29.71,0.),(30.98,.18),(31.88,.53),(32.49,.96),
       (32.78,1.59),(33.10,3.17),(34.00,5.93),(35.52,9.17),(37.31,13.43),
       (39.30,18.49),(40.91,22.97),(42.18,27.82),(43.18,32.31),(43.57,34.86),
       (44.02,36.00),(44.75,36.68),(45.13,37.02),(45.19,37.42),
       (44.98,37.66),(44.37,37.76),(42.74,37.76),(42.16,37.68),(41.82,37.44),
       (41.68,36.91),(41.26,35.10),(40.67,31.97),(39.85,28.16),(38.66,23.52),
       (37.30,19.47),(35.43,14.68),(33.54,10.99),(31.62,7.43),(29.70,5.24),
       (27.66,3.98),(25.35,3.64),(21.73,3.55),(0.,3.55)]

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
    c=.49*np.cos(t*(3.07*x+2.61*y))+.24*np.sin(t*(6.22*x-5.77*y))+.20*np.cos(t*(13.13*x+17.76*y))
    p=(.5+.5*np.sin(t*(200*x+234*y))*.86*np.sin(t*(247*x-196*y)))**12
    r=.51*np.sin(t*(245*x+247*y))+.31*np.cos(t*(341*x-311*y))+.18*np.sin(t*(425*x+393*y))
    glaze=material(out,"H134 toasted-almond freckled ceramic satin",
                   np.array((.524,.382,.245),dtype=np.float32)*(1+(.074*c+.025*r-.183*p)[...,None]),
                   .419+.048*c+.025*r+.035*p,.015*(.48*r-.37*p+.12*c),107.)
    sh=glaze.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.22
    sh.inputs["Coat Roughness"].default_value=.365
    # Plain Principled transmission is portable to glTF without a custom shader.
    glass=plain("H134 smoked bay-leaf translucent collecting cup",(.207,.414,.332),.13)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.748
    sh.inputs["IOR"].default_value=1.479
    sh.inputs["Coat Weight"].default_value=.214
    return glaze,glass

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sm(v):
    x=max(0.,min(1.,v))
    return x*x*(3.-2.*x)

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
        uv=me.uv_layers.new(name="Ceramic and formed glass UV chart")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                uv.data[i].uv=(.5+x/.111,.5+(y+.261*z)/.104)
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



def spout(t):
    return (.5+.5*math.cos(t+math.pi*.5))**22

def catch(m):
    M=Mesh(); S=[]
    for r,z in CATCH:
        if r==0:
            S.append([(0.,0.,z)])
            continue
        a=sm((z-27.)/9.6)
        b=sm((z-31.)/5.6)
        P=[]
        for i in range(N):
            t=i*math.tau/N
            q=spout(t)
            x,y=polar(r+6.31*a*q,t)
            P.append((x,y,z-1.32*b*q))
        S.append(P)
    M.add(S)
    return M.put("Catcher | tinted glass whites cup with eased pouring lip",m)

def twisted(r,t,z):
    if r>40.3:
        r+=7.18*sm((r-40.3)/5.30)*abs(math.cos(t))**24*sm((z-37.57)/.28)
    x,y=polar(r,t)
    return (x,y,z)

def angled(j,i):
    t=T0+i*math.tau/N
    r=R[j]
    for a,b in SLOTS:
        if i in (a,a+1,b-1,b) and j in (J0,J0+1,J1-1,J1):
            s=1 if i<=a+1 else -1
            if j in (J0,J1):
                t+=s*(.085 if i in (a,b) else .019)
                if i in (a,b):
                    r+=.60 if j==J0 else -.57
            elif i in (a,b):
                t+=s*.029
            break
    return r,t

def separator(m):
    M=Mesh()
    banned={i for a,b in SLOTS for i in range(a,b)}
    both=[]
    for top,Z in ((False,L),(True,U)):
        rings=[]
        for j,z in enumerate(Z):
            if j==0: rings.append(M.loop([(0.,0.,z)])); continue
            P=[]
            for i in range(N):
                r,t=angled(j,i)
                P.append(twisted(r,t,z))
            rings.append(M.loop(P))
        start=len(M.f)
        for j in range(len(rings)-1):
            M.join(rings[j],rings[j+1],banned if J0<=j<J1 else ())
        if top:
            M.f[start:]=[tuple(reversed(f)) for f in M.f[start:]]
        both.append(rings)
    A,B=both
    skirt=[B[-1]]
    for r,z in SKIRT:
        skirt.append(M.loop([twisted(r,T0+i*math.tau/N,z) for i in range(N)]))
    skirt.append(A[-1])
    for k,l in zip(skirt,skirt[1:]):
        M.join(l,k)
    for a,b in SLOTS:
        rim=[(J0,i) for i in range(a,b+1)]+[(j,b) for j in range(J0+1,J1+1)]+[
             (J1,i) for i in range(b-1,a-1,-1)]+[(j,a) for j in range(J1-1,J0,-1)]
        P=[A[j][i] for j,i in rim]
        Q=[B[j][i] for j,i in rim]
        u,v=polar(.5*(R[J0]+R[J1]),T0+.5*(a+b)*math.tau/N)
        layers=[P]
        for alpha,inset in ((.12,.11),(.29,.22),(.70,.22),(.87,.12)):
            strip=[]
            for s,t in zip(P,Q):
                x,y,z=M.v[s]
                X,Y,Z=M.v[t]
                a1,b1=x+(X-x)*alpha,y+(Y-y)*alpha
                dx,dy=u-a1,v-b1
                H=math.hypot(dx,dy)
                strip.append((a1+inset*dx/H,b1+inset*dy/H,z+(Z-z)*alpha))
            layers.append(M.loop(strip))
        layers.append(Q)
        for k,l in zip(layers,layers[1:]):
            M.join(k,l)
    keep=sorted({i for face in M.f for i in face})
    remap={q:i for i,q in enumerate(keep)}
    M.v=[M.v[i] for i in keep]
    M.f=[tuple(remap[j] for j in face) for face in M.f]
    return M.put("Separator | rolled three-slot bowl with lifting ears",m)

def product(root,out):
    spice,glass=pbr(root,out)
    catch(glass)
    separator(spice)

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
    print("H134 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K glaze maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==2 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("freckled ceramic satin",))]
        check(len(tex)==1 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked ceramic PBR")
        glass=next(m for m in doc["materials"] if "translucent collecting cup" in m["name"])
        check(glass.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0)>.70,
              "Egg-white cup retains actual optical transmission in GLB")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only two intended product meshes")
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
    V={k:p[1] for k,p in P.items()}
    lo=[min(s["lo_mm"][i] for s in V.values()) for i in range(3)]
    hi=[max(s["hi_mm"][i] for s in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(105.45<dims[0]<105.75 and 97.03<dims[1]<97.20 and 40.80<dims[2]<40.89,
          f"White-catcher and separator dimensions {dims}")
    check(abs(lo[2])<.018 and all(s["bodies"]==1 and s["euler"]==K[k] for k,s in V.items()),
          "Two genuinely closed parts; three notches must be actual through-slots")
    base=[]
    for x in (-21.,-13.6,-5.32,0.,10.78,23.4):
        for y in (-11.6,0.,13.3):
            base.append(-.51+hit(T["Catcher"],x,y,-.51,(0,0,1)))
    check(max(map(abs,base))<.016,"Flat stool foot on egg-white cup")
    fit_gap=[]
    flange=[]
    for j in range(64):
        t=(j+.29)*math.tau/64
        if spout(t)>.021:
            continue
        u,v=polar(1.,t)
        for z in (37.34,37.46):
            k=hit(T["Separator"],0.,0.,z,(u,v,0))
            h=k+.022+hit(T["Separator"],(k+.022)*u,(k+.022)*v,z,(u,v,0))
            c=hit(T["Catcher"],0.,0.,z,(u,v,0))
            fit_gap.append(c-h)
        x,y=polar(43.25,t)
        low=37.54+hit(T["Separator"],x,y,37.54,(0,0,1))
        hi=38.06-hit(T["Catcher"],x,y,38.06,(0,0,-1))
        flange.append(low-hi)
    check(.16<min(fit_gap) and max(fit_gap)<.58 and max(map(abs,flange))<.029,
          f"Insert skirt keys safely within catch rim and bears outside it {min(fit_gap),max(fit_gap)}")
    high=38.05-hit(T["Catcher"],0.,43.10,38.05,(0,0,-1))
    low=38.05-hit(T["Catcher"],0.,-50.50,38.05,(0,0,-1))
    pour_step=high-low
    check(1.29<pour_step<1.35,"A genuine lowered glass pour lip forms part of the cup")
    drains=[]
    slot_width=[]
    solid=[]
    for a,b in SLOTS:
        O=T0+a*math.tau/N
        W=(b-a)*math.tau/N
        for f in (.16,.24,.35,.48,.57,.71,.83):
            t=O+W*f
            for r in (18.45,19.38,20.80,21.49,22.76):
                x,y=polar(r,t)
                check(clear(T["Separator"],(x,y,26.35),(0,0,1),11.1),
                      "Crescent gap is true drainage, not a groove or opacity")
                drains.append((r,t))
        for f in (.24,.48,.69):
            t=O+W*f
            def open_vertical(r):
                x,y=polar(r,t)
                return clear(T["Separator"],(x,y,26.20),(0,0,1),12.01)
            def border(r0,r1,first_open):
                for _ in range(12):
                    mid=.5*(r0+r1)
                    if open_vertical(mid)==first_open: r0=mid
                    else: r1=mid
                return .5*(r0+r1)
            check(not open_vertical(16.3) and open_vertical(20.40) and not open_vertical(25.2),
                  "Bracketed vertical through-gap across the sloped retainer")
            inside=border(16.3,20.4,False)
            outside=border(20.4,25.2,True)
            slot_width.append(outside-inside)
        t=T0+(b+16.0)*math.tau/N
        for r in (18.55,20.80,22.8):
            x,y=polar(r,t)
            up=36.1-hit(T["Separator"],x,y,36.1,(0,0,-1))
            low=28.5+hit(T["Separator"],x,y,28.5,(0,0,1))
            solid.append(up-low)
    check(4.9<min(slot_width) and max(slot_width)<6.48 and min(solid)>2.20,
          f"Working arc and inter-slot rib dimensions {slot_width,solid}")
    qy=16.80
    qz=11.30
    YC=0.
    for i in range(29):
        r=.553*i
        for j in range(16):
            x,y=polar(r,(j+.3)*math.tau/16)
            z=38.1-hit(T["Separator"],x,y,38.1,(0,0,-1))
            YC=max(YC,z+qz*math.sqrt(1.-(r/qy)**2))
    check(40.98<YC<41.12,"An intact nominal yolk stays on the solid central cradle, inward of all three slots")
    water=0.
    for j in range(12):
        h=3.59+(26.30-3.59)*(j+.5)/12
        for i in range(48):
            u,v=polar(1.,(i+.31)*math.tau/48)
            R=hit(T["Catcher"],0,0,h,(u,v,0))
            water+=.5*R*R*(math.tau/48)*(26.30-3.59)/12*.001
    check(75.<water<97. and V["Separator"]["lo_mm"][2]>26.30,
          f"Room for egg white below the suspended ceramic cradle {water}")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(real_crescent_count=3,true_crescent_open_rays=len(drains),
                           solid_separating_rib_checks=len(solid),
                           operating_slot_width_mm=[round(min(slot_width),4),round(max(slot_width),4)],
                           yolk_fit_gauge_mm=[33.60,33.60,22.60],nominal_yolk_centre_mm=round(YC,4),
                           seating_skirt_radial_clearance_mm=[round(min(fit_gap),4),round(max(fit_gap),4)],
                           catcher_lip_saddle_gap_max_mm=round(max(map(abs,flange)),4),
                           real_pour_lip_drop_mm=round(pour_step,4),
                           available_white_capacity_ml_before_cradle=round(water,1)),
                limitations="Mesh and volume inspection; no fluid separation efficacy or food-contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h134-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H134 QA",json.dumps(q),flush=True)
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


def food_material(name,rgb,rough,tint):
    m=plain(name,rgb,rough)
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.20
    sh.inputs["Coat Roughness"].default_value=.27
    sh.inputs["Subsurface Weight"].default_value=tint
    if tint:
        sh.inputs["Subsurface Radius"].default_value=(1.,.60,.32)
        sh.inputs["Subsurface Scale"].default_value=.0022
    return m

def yolk(m,z):
    M=Mesh()
    seq=[[(0.,0.,z-11.27)]]
    for i in range(1,45):
        a=math.pi*(i/45-.5)
        R=16.80*math.cos(a)
        P=[]
        for j in range(N):
            t=j*math.tau/N
            y=1+.011*math.cos(4*t+.1)*math.cos(a)+.009*math.sin(7*t-.2*a)
            x,yy=polar(R*y,t)
            Z=z+11.27*math.sin(a)+.115*math.cos(3*t+.4)*math.cos(a)**3
            P.append((x,yy,Z))
        seq.append(P)
    seq.append([(0.,0.,z+11.27)])
    M.add(seq)
    M.put("Temporary unbroken yolk sitting in the cradle",m)

def albumen(m):
    M=Mesh()
    R=[(0.,3.91),(26.2,3.91),(29.07,4.40),(29.81,5.11),(30.38,6.06),
       (30.75,7.80),(30.73,8.07),(30.42,8.18),(30.03,7.97),(25.4,7.86),(0.,7.86)]
    S=[]
    for r,z in R:
        if r==0.:
            S.append([(0.,0.,z)])
        else:
            S.append([(x,y,z) for x,y in (polar(r,i*math.tau/176) for i in range(176))])
    M.add(S)
    M.put("Temporary collected whites in the lower glass",m)
    a,b=SLOTS[0]
    tx,ty=polar(20.58,T0+.51*(a+b)*math.tau/N)
    R=[(0.,21.8),(.45,21.96),(.68,22.97),(.76,23.97),(.60,25.36),(.48,26.81),
       (.55,28.24),(.79,29.34),(1.02,30.81),(1.13,31.97),(0.,32.19)]
    S=[]
    for r,z in R:
        cx,cy=tx+.11*(z-26),ty-.045*(z-26)
        if r==0.: S.append([(cx,cy,z)])
        else: S.append([(cx+x,cy+y,z) for x,y in (polar(r,i*math.tau/48) for i in range(48))])
    M=Mesh(); M.add(S)
    M.put("Temporary narrow albumen drainage during separation",m)

def shell_fragment(m,mat):
    # One ready-cracked shell half is styling only. The wall itself is still a closed mesh.
    X,Y=-65.3,-35.7
    R=[(0.,.03),(7.3,.03),(10.2,.19),(12.81,.85),(15.01,2.23),(16.53,4.68),
       (17.85,7.83),(18.72,11.05),(19.17,13.07),(19.34,15.73),(19.22,16.23),
       (18.72,16.20),(18.65,15.66),(18.60,13.05),(18.13,11.16),(17.25,8.39),
       (15.95,5.33),(14.45,2.91),(12.14,1.62),(9.32,.94),(0.,.59)]
    P=[]
    for r,z in R:
        if r==0.: P.append([(X,Y,z)]);continue
        seq=[]
        for j in range(156):
            t=j*math.tau/156
            f=math.cos(7*t+.12)*.85+math.sin(13*t+.35)*.34+math.cos(31*t)*.20
            L=r*(1.+.023*math.cos(2*t-.32)+.009*math.sin(5*t))
            u,v=polar(L,t)
            seq.append((X+u,Y+v,z+f*sm((z-10.2)/6.)*.74))
        P.append(seq)
    M=Mesh(); M.add(P)
    ob=M.put("Temporary cracked hen eggshell",m)
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        if f.index>10*156:
            f.material_index=1

def witnesses(q):
    sunny=food_material("Temporary yolk orange satin",(.812,.328,.024),.282,.14)
    clear_white=food_material("Temporary lightly ambered liquid albumen",(.82,.702,.446),.097,.0)
    w=clear_white.node_tree.nodes["Principled BSDF"]
    w.inputs["Transmission Weight"].default_value=.857
    w.inputs["IOR"].default_value=1.345
    eggshell=food_material("Temporary warm buff eggshell",(.408,.243,.139),.657,.04)
    shell_membrane=food_material("Temporary interior eggshell glaze",(.735,.594,.445),.589,.03)
    yolk(sunny,q["nominal_yolk_centre_mm"])
    albumen(clear_white)
    shell_fragment(eggshell,shell_membrane)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,q=audit(out,mode,record=False)
    if view=="detail":
        witnesses(q["actual_fit"]["proof"])

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.131,.115,.094),.848))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.120,-.145,.214),21,.198,.126,(1,.942,.865)),
        ((.115,.119,.178),15,.176,.108,(.900,.954,1)),
        ((.042,-.151,.100),4.7,.109,.084,(1,.955,.893))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.004,0,.023))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.022),(.105,-.158,.141),.167),
        "detail": ((-.019,-.009,.025),(.089,-.188,.127),.192),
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
        orient=orient @ Quaternion((0,0,1),math.radians(4.5))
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
    scene.view_settings.exposure=-1.15
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h134-render-",dir=out) as tmpdir:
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
    print("H134 PNG SAVED",dest,flush=True)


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

# END H134 RECIPE

# END H134 RECIPE

# END H134 RECIPE

# END H134 RECIPE
