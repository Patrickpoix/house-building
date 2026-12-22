"""H136 - "Oxblood Roll": flexible silicone whole-clove garlic peeler.
Original counter-rolling through sleeve with subtle exterior grip relief,
rounded flared edges and eight paired internal soft-rib paths. No cutter,
crushing sieve, storage case, garlic, packaging or branding in either asset.
Manufacturer references for lift-off papery skin by rolling a hollow sleeve:
https://www.oxo.com/garlic-peeler.html
https://kuhnrikon.com/de/knoblauchschaeler-gruen-22167.html
Yields are not tested; geometry is not an elastomer simulation or food certification.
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

ASSET="H136"
N=216
ZC=21.90
OUT=[(-56.55,22.17,20.21),(-56.37,22.88,20.89),(-56.08,23.54,21.48),
     (-55.65,23.92,21.81),(-55.10,24.07,22.00),(-54.10,24.14,22.03),
     (-53.01,24.12,22.04),(-52.01,23.95,21.97),(-50.27,23.53,21.76),
     (-48.40,23.19,21.38),(-46.01,22.91,21.04),(-43.41,22.59,20.78),
     (-39.10,22.27,20.43),(-34.50,22.05,20.16),(-29.55,21.85,19.96),
     (-24.65,21.72,19.84),(-17.81,21.66,19.76),(-10.38,21.63,19.75),
     (-3.30,21.64,19.73),(4.84,21.66,19.74),(12.55,21.73,19.79),
     (20.32,21.84,19.95),(27.72,22.04,20.10),(34.23,22.27,20.30),
     (39.17,22.51,20.53),(43.27,22.77,20.75),(46.46,23.02,20.96),
     (48.83,23.24,21.19),(51.17,23.51,21.43),(52.78,23.74,21.67),
     (54.06,23.90,21.90),(55.31,23.98,22.01),(56.15,23.85,21.99),
     (56.60,23.48,21.81),(56.92,22.82,21.30),(57.08,22.03,20.56)]
INNER=[(-56.61,21.90,19.94),(-56.50,21.46,19.57),(-56.27,21.14,19.28),
       (-55.79,21.08,19.16),(-55.13,21.06,19.14),(-54.14,21.01,19.13),
       (-53.02,20.91,19.02),(-51.93,20.78,18.85),(-50.04,20.60,18.61),
       (-48.1,20.32,18.30),(-46.01,20.10,18.11),(-43.59,19.97,17.98),
       (-41.64,19.81,17.87),(-38.01,19.56,17.69),(-34.5,19.31,17.51),
       (-31.34,19.12,17.36),(-27.31,18.95,17.15),(-23.08,18.74,17.01),
       (-18.72,18.55,16.91),(-14.4,18.45,16.87),(-9.9,18.42,16.84),
       (-5.11,18.40,16.83),(0.0,18.39,16.83),(4.93,18.41,16.831),
       (9.37,18.43,16.845),(13.69,18.48,16.884),(17.78,18.55,16.94),
       (22.32,18.70,17.03),(27.92,18.91,17.21),(32.11,19.101,17.35),
       (35.67,19.29,17.53),(40.18,19.54,17.80),(43.24,19.80,18.06),
       (46.69,20.09,18.42),(48.75,20.31,18.63),(50.91,20.60,18.93),
       (52.32,20.77,19.04),(53.87,21.04,19.26),(55.03,21.18,19.39),
       (55.82,21.23,19.46),(56.32,21.33,19.57),(56.65,21.46,19.67),
       (56.91,21.65,19.90),(57.10,21.95,20.40)]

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
    c=.45*np.cos(t*(3.10*x+5.39*y))+.33*np.sin(t*(6.57*x-7.58*y))+.15*np.cos(t*(14.84*x+22.82*y))
    grit=.52*np.sin(t*(191*x+263*y))+.32*np.cos(t*(319*x-203*y))+.15*np.sin(t*(447*x+217*y))
    tiny=(.5+.5*np.sin(t*(139*x+177*y))*.79*np.cos(t*(191*x-225*y)))**11
    rubber=material(out,"H136 smoked oxblood silicone with soft molded matte",
                    np.array((.376,.097,.078),dtype=np.float32)*(1+(.071*c+.046*grit-.133*tiny)[...,None]),
                    .486+.041*c+.045*grit+.031*tiny,.017*(.43*grit+.20*c-.16*tiny),128.)
    sh=rubber.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.155
    sh.inputs["Coat Roughness"].default_value=.402
    sh.inputs["Subsurface Weight"].default_value=.046
    sh.inputs["Subsurface Scale"].default_value=.0014
    return rubber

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
        uv=me.uv_layers.new(name="Continuous rubber sleeve unwrap")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            uvs=[(math.atan2(V[me.loops[i].vertex_index][2]-.001*ZC,V[me.loops[i].vertex_index][1])+math.pi)/math.tau
                 for i in p.loop_indices]
            seam=max(uvs)-min(uvs)>.5
            for i,v in zip(p.loop_indices,uvs):
                x=V[me.loops[i].vertex_index][0]
                uv.data[i].uv=(.5+x/.132,v+(1. if seam and v<.5 else 0.))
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



def axial(P):
    S=[]
    for U,V in zip(P,P[1:]):
        n=max(1,int(math.ceil((V[0]-U[0])/1.35)))
        for i in range(n):
            a=i/n
            S.append(tuple(u+(v-u)*a for u,v in zip(U,V)))
    return S+[P[-1]]

def base_section(x,a,b,t):
    taper=sm((47.5-abs(x))/8.)
    blur=.0105*taper*math.cos(3.*t+.66)+.0071*taper*math.sin(t+.41)
    return a*(1.+blur)*math.cos(t),b*(1.+blur)*math.sin(t)

def inner_relief(x,t):
    f=sm((43.08-abs(x))/9.3)
    u=math.hypot(x,1.24)-1.24
    n=(.5+.5*math.cos(8*t+.154*u+.30))**5.3
    return (.773+.064*math.cos(x*.22))*f*n

def outer_relief(x,t):
    f=sm((43.85-abs(x))/10.3)
    u=math.hypot(x,1.52)-1.52
    return f*(.264+ .065*math.cos(.192*x))*(.5+.5*math.cos(18.*t-.163*u-.22))**5.4

def sleeve(m):
    M=Mesh()
    sections=[]
    for outer,R in ((True,axial(OUT)),(False,axial(INNER)[::-1])):
        for x,a,b in R:
            seq=[]
            for i in range(N):
                t=i*math.tau/N
                y,z=base_section(x,a,b,t)
                dy,dz=polar(outer_relief(x,t) if outer else -inner_relief(x,t),t)
                seq.append((x,y+dy,max(0.0,ZC+z+dz) if outer else ZC+z+dz))
            sections.append(seq)
    M.add(sections,True)
    return M.put("Sleeve | continuous silicone peel roller with inward grippers",m)

def product(root,out):
    sleeve(pbr(root,out))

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
    print("H136 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K silicone maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==1 and len(doc["materials"])==1 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("oxblood silicone",))]
        check(len(tex)==1 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked silicone PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==1 and all(o.type=="MESH" for o in sc.objects),"Only one intended product mesh")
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
    tree,M=surface(part(sc,"Sleeve"))
    lo,hi=M["lo_mm"],M["hi_mm"]
    dims=[h-l for l,h in zip(lo,hi)]
    check(113.63<dims[0]<113.78 and 48.14<dims[1]<48.47 and 43.82<dims[2]<44.10,
          f"Silicone garlic roller dimensions {dims}")
    check(abs(lo[2])<.016 and M["euler"]==0 and M["bodies"]==1,
          "One continuous open sleeve, not an opaque capped cylinder")
    angular=[(j+.22)*math.tau/48 for j in range(48)]
    axial=0
    for t in angular:
        for r in (0.,4.9,9.0,12.42,14.64):
            y,z=polar(r,t)
            check(clear(tree,(-58.3,y,z+ZC),(1,0,0),116.8),
                  "An unbroken whole-clove envelope clears both actual open lips")
            axial+=1
    contact=[]
    for x in (-55.03,-54.31,-53.76,54.84,55.29,55.72):
        for y in (-.52,0.,.53):
            contact.append(-.24+hit(tree,x,y,-.24,(0,0,1)))
    check(max(abs(a) for a in contact)<.024,"Both rounded sleeves touch an actual ground plane")
    wall=[]
    lumen=[]
    limits={}
    for x in (-47.45,-39.15,-32.67,-25.14,-16.83,-8.47,0.,9.94,22.24,35.35,46.42):
        for t in angular:
            u,v=polar(1.,t)
            a=hit(tree,x,0.,ZC,(0,u,v))
            b=a+.028+hit(tree,x,(a+.028)*u,ZC+(a+.028)*v,(0,u,v))
            lumen.append(2*a)
            wall.append(b-a)
    for k,x in (("left",-53.30),("mid",.10),("right",55.14)):
        q=[]
        for t in angular:
            u,v=polar(1.,t)
            q.append(hit(tree,x,0,ZC,(0,u,v)))
        limits[k]=[min(q),max(q)]
    check(2.21<min(wall)<2.95 and max(wall)<4.56 and
          min(limits["left"])>min(limits["mid"])+2.0 and min(limits["right"])>min(limits["mid"])+2.0,
          f"Designed wall thickness and both actual loading flares {min(wall),max(wall),limits}")
    relief=[]
    valleys=[]
    bands=0
    for x in (-32.0,-19.40,-8.38,0.,12.24,25.6,33.75):
        phase=.154*(math.hypot(x,1.24)-1.24)+.30
        q,p=next((q,p) for q,p in zip(INNER,INNER[1:]) if q[0]<=x<=p[0])
        f=(x-q[0])/(p[0]-q[0])
        A,B=(q[i]+f*(p[i]-q[i]) for i in (1,2))
        for j in range(8):
            t=(j*math.tau-phase)/8
            for tv in (t-math.pi/8,t,t+math.pi/8):
                y,z=base_section(x,A,B,tv)
                carrier=math.hypot(y,z)
                bore_radius=hit(tree,x,0,ZC,(0,y/carrier,z/carrier))
                if abs(tv-t)<.01:
                    relief.append(carrier-bore_radius)
                else:
                    valleys.append(carrier-bore_radius)
            bands+=1
    check(.674<min(relief) and max(relief)<.865 and max(map(abs,valleys))<.039,
          f"Ribs rise above the actual adjacent valleys and the same smooth elliptical carrier {min(relief),max(relief),max(map(abs,valleys))}")
    return dict(dimensions_mm=[round(x,4) for x in dims],mesh=M,
                proof=dict(open_bore_rays=axial,straight_nominal_entry_diameter_mm=29.28,
                           local_inside_diameter_range_mm=[round(min(lumen),4),round(max(lumen),4)],
                           respective_mouth_least_radial_opening_mm={
                               label:round(r[0],4) for label,r in limits.items()},
                           wall_mm=[round(min(wall),4),round(max(wall),4)],
                           moulded_interior_grip_paths=8,visualized_grip_cross_section_checks=bands,
                           inside_grip_relief_mm=[round(min(relief),4),round(max(relief),4)]),
                limitations="Actual path and mesh audit only; peeling effort, material stiffness, and stripping efficacy have not been physically measured.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h136-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H136 QA",json.dumps(q),flush=True)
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


def clove_mat(name,a,b,rough,paper=False):
    M=plain(name,a,rough)
    nt=M.node_tree; sh=nt.nodes["Principled BSDF"]
    sh.inputs["Subsurface Weight"].default_value=.075 if paper else .13
    sh.inputs["Subsurface Scale"].default_value=.0014
    sh.inputs["Subsurface Radius"].default_value=(1.,.71,.45)
    sh.inputs["Coat Weight"].default_value=.075 if paper else .17
    tex=nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value=17.4 if paper else 8.2
    tex.inputs["Detail"].default_value=3.7
    tex.inputs["Roughness"].default_value=.73
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.12
    ramp.color_ramp.elements[0].color=(*a,1)
    ramp.color_ramp.elements[1].position=.86
    ramp.color_ramp.elements[1].color=(*b,1)
    nt.links.new(tex.outputs["Fac"],ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"],sh.inputs["Base Color"])
    z=nt.nodes.new("ShaderNodeBump")
    z.inputs["Strength"].default_value=.18
    z.inputs["Distance"].default_value=.00081 if paper else .00031
    nt.links.new(tex.outputs["Fac"],z.inputs["Height"])
    nt.links.new(z.outputs["Normal"],sh.inputs["Normal"])
    return M

def clove(X,Y,L,A,M,skin=False):
    Q=Mesh(); S=[]
    P=[(0,0.,0.),(.021,4.21,2.71),(.052,5.82,4.36),(.109,7.14,5.86),(.19,8.13,6.41),
       (.296,8.31,6.63),(.401,7.91,6.31),(.533,7.00,5.72),(.666,5.63,4.86),
       (.788,4.11,3.79),(.873,2.83,2.66),(.932,1.65,1.82),(.971,.98,1.04),
       (.993,.40,.53),(1.,0.,0.)]
    for u,w,h in P:
        A0=L*(u-.5)
        B=.162*L*(math.sin(u*math.pi)**1.37)
        z=.38+h*.99+.95*u
        if not w:
            S.append([(X+A0*math.cos(A)-B*math.sin(A),Y+A0*math.sin(A)+B*math.cos(A),z)])
            continue
        R=[]
        for j in range(120):
            t=j*math.tau/120
            a=A0+.26*math.sin(t+.3)*w
            b=B+w*math.cos(t)*(1.+(.040 if skin else .023)*math.cos(5*t + 1.24*u))
            zz=z+h*math.sin(t)*(1.+.035*math.cos(3*t-.7*u))
            R.append((X+a*math.cos(A)-b*math.sin(A),Y+a*math.sin(A)+b*math.cos(A),max(.005,zz)))
        S.append(R)
    Q.add(S)
    Q.put("Temporary "+("unpeeled garlic clove" if skin else "peeled intact garlic clove"),M)

def shuck(m):
    M=Mesh(); S=[]
    cx,cy=59.2,-34.5
    for r,h in ((0.,.3),(4.13,.34),(6.34,.45),(7.40,.76),(7.33,1.09),(6.31,1.04),(4.5,1.01),(0.,.85)):
        if r==0: S.append([(cx,cy,h)]);continue
        P=[]
        for i in range(80):
            t=i*math.tau/80
            a=r*(1+.20*math.cos(3*t+.59)+.078*math.cos(11*t))
            x,y=polar(a,t)
            z=h+(r/7.5)**2*(1.80*max(0.,math.cos(t+.36))+.44*math.cos(4*t-.62))
            P.append((cx+x*1.36,cy+y*.61,z))
        S.append(P)
    M.add(S)
    M.put("Temporary thin separated garlic skin",m)

def witnesses():
    ivory=clove_mat("Temporary ivory garlic flesh",(.629,.538,.354),(.813,.722,.516),.408)
    tan=clove_mat("Temporary rose taupe garlic paper",(.359,.160,.139),(.645,.348,.287),.672,True)
    lost=clove_mat("Temporary loose blush garlic paper",(.491,.260,.202),(.692,.445,.367),.661,True)
    clove(79.,-15.,32.4,.38,ivory)
    clove(74.,12.,30.2,.77,tan,True)
    shuck(lost)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        witnesses()

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.128,.133,.109),.847))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.114,-.130,.172),17.6,.197,.126,(1,.941,.867)),
        ((.088,.105,.144),12.4,.159,.095,(.914,.953,1)),
        ((.097,-.088,.062),3.8,.089,.068,(1,.952,.891))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,0,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.022),(.103,-.164,.088),.151),
        "detail": ((.034,-.011,.021),(.136,-.147,.078),.145),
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
        orient=orient @ Quaternion((0,0,1),math.radians(8.6))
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
    scene.view_settings.exposure=-1.22
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h136-render-",dir=out) as tmpdir:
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
    print("H136 PNG SAVED",dest,flush=True)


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

# END H136 RECIPE

# END H136 RECIPE

# END H136 RECIPE

# END H136 RECIPE

# END H136 RECIPE
