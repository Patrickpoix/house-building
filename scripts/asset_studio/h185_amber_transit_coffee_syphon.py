"""H185 | 'Amber Transit': countertop coffee syphon.
Original transparent upper steeping cup and continuous through transfer
tube, lower serving globe, closely seated removable collar, real woven
filter, ventilated lid, and a moss-and-cherry stand. The heating deck is
an inert model; no flame, operating electronics, pressure, or glass heat
performance is simulated or claimed.
https://www.hario-usa.com/products/coffee-syphon-technica
https://www.bodum.com/gb/en/11744-01uk-01-epebo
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

ASSET="H185"
N=256
ELEVATE=104.73
ROLES=("Lower","Upper","Gasket","FilterRim","Weave","Retainer","Lid","LidGrip","Base","Deck","Column","Carry","Collar","Foot")
MATS=("H185 subtly tinted optical glass","H185 muted brass polished toe","H185 deep juniper enamel","H185 toasted cherry","H185 softened graphite silicone")
UPPER=("Upper","Gasket","FilterRim","Weave","Retainer","Lid","LidGrip")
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
    x,y=u[None,:],u[:,None];t=math.tau
    cloud=.54*np.sin(t*(8.2*x-3.21*y))+.23*np.cos(t*(12.84*x+8.37*y))
    gran=.53*np.sin(t*(141.*x+223.17*y))+.31*np.cos(t*(281.10*x-216.25*y))
    pin=np.clip(.63*np.cos(t*(231.8*x-170.9*y))+.50*np.sin(t*(244.8*x+186.1*y))-.802,0.,1.)
    grain=.58*np.cos(t*(218.3*y+17.2*x+.113*cloud))+.26*np.sin(t*(412.2*y-6.1*x))
    def coated(name,col,rough,h,contrast,metal=0.,coat=.113):
        m=material(out,name,np.array(col,dtype=np.float32)*(1+contrast[...,None]),
                   rough,h,71.)
        s=m.node_tree.nodes["Principled BSDF"];s.inputs["Metallic"].default_value=metal
        s.inputs["Coat Weight"].default_value=coat;s.inputs["Coat Roughness"].default_value=.398
        return m
    moss=coated(MATS[2],(.095,.155,.117),.506+.044*grain+.047*gran,
                .0065*(.48*gran+.21*cloud),.095*cloud+.046*gran-.153*pin,.07,.17)
    brass=coated(MATS[1],(.365,.238,.131),.379+.045*grain+.036*cloud,
                .0043*(.68*grain+.12*gran),.065*grain+.071*cloud,.84,.18)
    rubber=coated(MATS[4],(.039,.064,.042),.643+.041*gran+.023*cloud,
                .0052*(.54*gran+.29*grain),.11*cloud+.043*gran-.16*pin,.02,.065)
    glass=plain(MATS[0],(.98,.968,.909),.096)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=1.
    sh.inputs["IOR"].default_value=1.46
    wood=coated(MATS[3],(.329,.153,.078),.424+.069*grain+.061*pin,
        .0122*(.45*grain+.18*cloud-.76*pin),.234*grain+.07*cloud-.38*pin,.02,.231)
    return glass,brass,moss,wood,rubber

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

def lathe(P,n=N,x0=0.,y0=0.,asp=(1.,1.)):
    T=[i*math.tau/n for i in range(n)]
    def row(r,z):
        return [(x0,y0,z)] if not r else [(x0+asp[0]*r*math.cos(t),y0+asp[1]*r*math.sin(t),z) for t in T]
    m=Mesh();m.add([row(r,z) for r,z in P],bool(P[0][0]))
    return m

def lower():
    return lathe(((0.,88.20),(17.41,88.20),(22.37,88.25),(26.97,88.90),(31.07,90.08),
        (35.97,92.23),(41.16,95.88),(46.15,100.72),(51.18,107.01),(55.32,113.79),
        (58.61,121.41),(60.83,129.55),(61.58,138.33),(61.14,147.93),(59.21,156.93),
        (55.61,165.16),(50.85,172.85),(44.53,179.37),(37.86,184.72),(32.62,188.74),
        (28.96,192.01),(26.32,194.70),(24.94,196.69),(24.27,199.21),(24.13,202.02),
        (24.16,205.62),(24.21,208.38),(24.38,209.83),(24.76,210.40),(25.06,211.07),
        (25.12,211.53),(24.97,211.91),(24.45,212.24),(23.72,212.32),(22.86,212.29),
        (22.16,212.10),(21.62,211.62),(21.31,210.94),(21.17,209.80),(21.13,207.93),
        (21.10,205.25),(21.10,202.41),(21.27,199.78),(21.94,197.78),(23.17,195.89),
        (26.26,192.60),(29.80,189.63),(34.32,186.50),(40.57,182.12),(47.16,176.14),
        (52.32,169.35),(56.42,161.62),(58.67,153.48),(59.99,145.04),(60.09,136.43),
        (59.03,128.03),(56.99,120.46),(53.73,113.47),(49.34,107.12),(44.51,102.43),
        (39.72,98.96),(34.38,96.37),(28.01,94.73),(21.37,93.75),(17.31,93.31),(0.,93.31)))

def upper():
    return lathe(((4.623,112.91),(4.82,112.61),(5.38,112.48),(6.11,112.48),(6.62,112.71),
        (6.83,113.22),(6.84,115.26),(6.84,121.12),(6.81,135.47),(6.81,151.23),(6.81,170.43),
        (6.81,185.37),(6.86,190.61),(7.19,193.72),(8.26,195.13),(10.62,196.10),
        (13.37,197.54),(15.21,198.89),(15.92,200.11),(16.10,201.42),(16.10,204.13),
        (16.10,207.94),(16.32,209.22),(17.08,210.49),(18.86,212.23),(22.19,215.14),
        (25.68,217.81),(28.87,220.78),(31.61,223.32),(34.59,226.19),(37.20,229.49),
        (39.64,233.36),(41.87,238.26),(43.96,244.32),(45.18,250.14),(45.74,255.82),
        (46.15,263.77),(46.15,271.95),(46.03,280.84),(46.05,287.60),(46.21,291.38),
        (46.25,292.22),(46.01,292.70),(45.62,292.90),(45.22,292.84),(44.81,292.52),
        (44.59,292.09),(44.54,291.05),(44.46,286.27),(44.38,281.09),(44.53,271.96),
        (44.51,264.16),(44.11,256.36),(43.55,250.19),(42.46,244.62),(40.53,238.73),
        (38.22,233.87),(35.83,230.25),(32.67,226.19),(29.94,223.63),(27.11,221.21),
        (23.70,218.49),(20.32,216.09),(16.39,213.62),(12.46,211.56),(8.61,209.56),
        (6.26,207.77),(5.10,205.47),(4.72,202.69),(4.67,198.75),(4.66,194.34),
        (4.66,187.46),(4.66,171.12),(4.66,151.12),(4.66,131.12),(4.66,116.53),(4.62,113.75)))

def gasket():
    return lathe(((16.328,201.21),(17.49,201.21),(19.56,201.30),(20.69,201.60),(20.87,202.12),
        (20.91,203.51),(20.91,206.42),(20.91,208.47),(20.95,209.85),(21.29,211.19),
        (22.02,211.98),(22.83,212.425),(24.83,212.425),(25.43,212.68),(25.62,213.04),
        (25.61,213.52),(25.37,213.91),(24.52,214.14),(21.328,214.14),(20.992,213.84),
        (18.532,211.64),(16.940,209.74),(16.408,208.54),(16.328,208.04),(16.328,206.03),(16.328,203.61)))

def filter_seat():
    return lathe(((26.44,222.29),(26.60,222.12),(27.35,222.26),(27.87,222.53),
        (28.69,223.21),(29.26,223.61),(29.45,223.79),(29.37,224.09),
        (29.04,224.27),(27.48,224.10),(26.69,223.84),(26.42,223.51),(26.39,222.87)),192)

def woven():
    m=Mesh()
    for j in range(38):
        q=(j-18.5)*1.419
        L=math.sqrt(27.568**2-q*q)
        for k in range(2):
            rings=[]
            for i in range(113):
                h=L*(2.*i/112-1.)
                s=(1 if k==0 else -1)*(-1 if j%2 else 1)
                z=223.11+s*.218*math.sin(h*math.pi/1.419)
                def row(a):
                    u=q+.149*math.cos(a);v=z+.149*math.sin(a)
                    return (h,u,v) if k==0 else (u,h,v)
                rings.append([row(a*math.tau/10) for a in range(10)])
            m.add(rings if k==0 else [p[::-1] for p in rings])
    return m

def retainer():
    m=Mesh();K=[]
    for j in range(459):
        f=j/458.;t=11.22*math.tau*f
        r=2.24+.19*math.sin(math.pi*f)+1.13*max(0.,1.-f/.042)**2
        z=122.66+99.09*f
        K.append([((r+.198*math.cos(a))*math.cos(t),(r+.198*math.cos(a))*math.sin(t),
                   z+.198*math.sin(a)) for a in (i*math.tau/14 for i in range(14))])
    m.add([p[::-1] for p in K]);return m

def lid():
    return lathe(((3.09,294.81),(4.62,294.63),(17.72,294.15),(26.19,293.21),(34.12,292.41),
        (40.31,291.77),(43.09,291.19),(43.81,290.89),(44.14,290.99),(44.30,291.24),
        (44.30,292.16),(44.48,292.79),(45.88,293.16),(46.76,293.56),
        (47.17,294.06),(47.14,294.51),(46.75,295.02),(45.73,295.66),(43.98,296.31),
        (41.62,296.91),(37.36,297.51),(31.99,298.16),(25.27,298.86),(19.02,299.37),
        (12.64,299.77),(7.2,299.99),(4.11,299.96),(3.41,299.66),(3.11,299.11),(3.09,297.13)))

def lid_grip():
    return lathe(((0.,299.39),(5.09,299.39),(7.01,299.46),(8.17,299.58),(8.77,299.94),
        (8.97,300.49),(8.76,301.17),(7.19,301.79),(6.19,302.11),(5.71,303.12),
        (5.88,304.12),(6.73,305.06),(8.12,305.93),(9.02,306.98),(9.22,308.31),
        (8.61,309.21),(7.31,309.76),(5.32,310.11),(3.22,310.35),(0.,310.45)),96,-16.3)

def lower_base():
    return lathe(((0.,3.22),(35.77,3.22),(51.32,3.22),(61.69,3.22),(69.60,3.29),
        (73.04,3.59),(75.39,4.42),(77.16,5.98),(78.41,7.83),(79.02,10.70),
        (79.22,16.82),(79.16,23.09),(78.51,27.64),(77.14,31.13),(75.46,33.57),
        (72.88,36.33),(70.76,39.17),(68.81,42.43),(67.43,45.75),(66.52,50.28),
        (65.79,55.17),(65.25,60.61),(64.83,65.17),(64.20,67.56),(63.21,69.28),
        (61.62,70.44),(59.23,71.01),(56.81,71.22),(54.18,71.23),(49.14,71.01),
        (44.96,70.76),(40.08,70.52),(32.73,70.28),(20.19,70.25),(0.,70.25)),240,-1.43,0.,(1.18,.906))

def deck():
    return lathe(((0.,70.43),(29.31,70.43),(45.97,70.43),(49.21,70.66),(51.78,71.72),
        (53.83,73.11),(55.02,75.36),(55.17,77.39),(54.79,78.81),(53.67,80.11),
        (50.91,81.46),(47.18,82.89),(40.52,84.43),(33.43,85.88),(29.96,86.95),
        (27.77,87.47),(24.17,87.91),(22.28,88.02),(18.09,88.03),(0.,88.03)))

def foot():
    return lathe(((62.5,.16),(64.04,.14),(67.13,.14),(69.12,.17),(70.06,.51),
        (70.69,1.43),(70.72,2.17),(70.45,2.73),(69.82,3.061),(68.78,3.110),
        (66.99,3.113),(64.33,3.105),(62.58,3.10),(61.67,2.82),(61.35,2.13),
        (61.36,1.18),(61.61,.56)),240,-1.43,0.,(1.18,.906))

def bez(P,f):
    d=1.-f
    return tuple(d**3*a+3.*d*d*f*b+3.*d*f*f*c+f**3*w for a,b,c,w in zip(*P))

def swept(P,sc,sp,n=48):
    m=Mesh();T=[j*math.tau/n for j in range(n)];W=[]
    for i,(x,z) in enumerate(P):
        x0,z0=P[max(0,i-1)];x1,z1=P[min(len(P)-1,i+1)]
        dx,dz=x1-x0,z1-z0;ll=math.hypot(dx,dz)
        ox,oz=dz/ll,-dx/ll;f=i/(len(P)-1)
        u=sc(f);v=sp(f)
        W.append([(x+u*ox*math.cos(a),v*math.sin(a),z+u*oz*math.cos(a)) for a in T])
    m.add(W);return m

def column():
    P=(((-75.80,33.98),(-79.18,51.67),(-84.87,83.82),(-85.49,116.31)),
       ((-85.49,116.31),(-86.11,148.80),(-87.37,178.10),(-74.83,192.40)),
       ((-74.83,192.40),(-61.89,207.16),(-46.39,202.82),(-27.23,200.05)))
    Q=[bez(seg,i/39.) for j,seg in enumerate(P) for i in range(40) if not j or i]
    return swept(Q,lambda f:4.22+1.16*(1.-f),lambda f:7.79-2.91*f)

def carry():
    P=(((-77.57,174.13),(-92.23,174.11),(-117.56,167.14),(-119.12,148.48)),
       ((-119.12,148.48),(-119.58,133.13),(-119.42,112.81),(-100.75,106.06)),
       ((-100.75,106.06),(-94.09,103.13),(-89.52,104.49),(-85.38,107.23)))
    Q=[bez(seg,i/30.) for j,seg in enumerate(P) for i in range(31) if not j or i]
    return swept(Q,lambda f:4.59+2.93*math.sin(math.pi*f)**.9,
                 lambda f:6.61+3.73*math.sin(math.pi*f)**.85)

def collar():
    m=Mesh()
    P=((25.63,195.88),(26.37,195.88),(27.74,196.08),(28.56,196.48),
       (28.81,197.19),(28.81,201.88),(28.49,202.59),(27.87,202.99),(25.57,202.99),
       (24.86,202.78),(24.62,202.38),(24.62,200.13),(24.77,198.02),(25.07,196.67))
    m.add([[(*rad(r,a),z) for r,z in reversed(P)] for a in (j*(math.tau-.24)/222.+.12 for j in range(223))])
    return m

def product(root,out):
    g,b,e,w,f=pbr(root,out)
    for role,m,M,title in (
        ("Lower",lower(),g,"optical glass serving globe with fitted neck and deep actual cavity"),
        ("Upper",upper(),g,"transparent steeping bowl with continuous open-bottom transfer tube"),
        ("Gasket",gasket(),f,"removable stepped annular chamber interface"),
        ("FilterRim",filter_seat(),b,"removable annular screen retaining frame"),
        ("Weave",woven(),b,"76 distinct genuinely over-under drawn screen wires"),
        ("Retainer",retainer(),b,"independent continuous immersed non-occluding helix"),
        ("Lid",lid(),e,"pressed lid with actual central atmosphere vent"),
        ("LidGrip",lid_grip(),w,"off-axis cherry lid pull clear of the vent"),
        ("Base",lower_base(),e,"countertop juniper oval plinth"),
        ("Deck",deck(),b,"inert satin inset cradle below the glass globe"),
        ("Column",column(),b,"solid cast support rising to the throat"),
        ("Carry",carry(),w,"deep cherry handle with usable through grip clearance"),
        ("Collar",collar(),b,"real split shoulder collar with narrow release gap"),
        ("Foot",foot(),f,"continuous molded nonskid landing"),
    ):
        m.put(role+" | "+title,M,lambda _,x,y,z,p,me:(.5+x*5.59+z*.25,.47+y*6.31+z*3.1))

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
    print("H185 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve packed 2K metal, enamel, wood and elastomer maps; glass transmits without image fake")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[1:]]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded metal, enamel, wood and elastomer diffuse, roughness and normal")
        optic=[m for m in doc["materials"] if m["name"]==MATS[0]]
        check(len(optic)==1 and optic[0]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]>.99,
              "Actual embedded optical glass transmission and two glass chambers")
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
    P={k:v for k,(_,v) in T.items()}
    torus={"Upper","Gasket","FilterRim","Lid","Foot"}
    for k,v in P.items():
        n=76 if k=="Weave" else 1
        check(v["bodies"]==n and v["euler"]==(0 if k in torus else 2*n),k+" closed physical topology")
    B,U,G,R,W,S,L,LG,D,C,H=(T[k][0] for k in
        ("Lower","Upper","Gasket","FilterRim","Weave","Retainer","Lid","LidGrip","Deck","Column","Carry"))
    up,dn=(0.,0.,1.),(0.,0.,-1.)
    passage=0;open_mesh=0;vent=0;radius=[];seal=[];pilot=[];rest=[];support=[];grip=[];flared=[];collar_gap=[]
    for i in range(48):
        a=i*math.tau/48.+.026
        x,y=rad(1.,a)
        v=(x,y,0.);vs=(-x,-y,0.)
        for r in (3.89,4.13,4.46):
            Q=(r*x,r*y,105.)
            check(clear(U,Q,up,119.) and clear(S,Q,up,114.),
                  "True continuous axial glass bore and open annulus around spring")
            passage+=1
        for z in (116.27,145.39,172.06,188.90):
            k=hit(U,0.,0.,z,v)
            check(4.59<k<4.69,"Real narrow fluid-transfer tube, not solid rod")
            radius.append(k)
        for z in (203.56,205.85,207.88):
            lower=hit(B,0.,0.,z,v)
            outer=24.0-hit(G,24.*x,24.*y,z,vs)
            inner=hit(G,0.,0.,z,v)
            stem=18.0-hit(U,18.*x,18.*y,z,vs)
            check(.161<lower-outer<.241 and .195<inner-stem<.264,"Nested gasket and throat support without penetration")
            seal.append(lower-outer);pilot.append(inner-stem)
        for z in (208.65,209.37,209.87,210.55,211.21,212.41,213.15,213.84):
            q=hit(G,0.,0.,z,v)
            p=23.-hit(U,23.*x,23.*y,z,vs)
            check(.12<q-p<.62,f"Gasket flare clears the actual outside of the transfer tube at {z}: {q-p:.5f}")
            flared.append(q-p)
        if .19<a<math.tau-.19:
            for z in (196.13,196.67,198.49,201.12,202.11):
                p=30.-hit(B,30.*x,30.*y,z,vs)
                q=hit(T["Collar"][0],0.,0.,z,v)
                check(.068<q-p<.91,f"Split collar approaches the glass throat without penetration at {z}: {q-p:.5f}")
                collar_gap.append(q-p)
        for r in (.04,1.33,2.86):
            q=(r*x,r*y,290.)
            check(clear(L,q,up,23.0) and clear(LG,q,up,23.),"The lid remains truly atmosphere-vented beside the wooden pull")
            vent+=1
        for r in (5.7,12.9,19.37):
            lo=95.-hit(B,r*x,r*y,95.,dn)
            lower_floor=81.+hit(B,r*x,r*y,81.,up)
            top=92.-hit(D,r*x,r*y,92.,dn)
            check(5.<lo-lower_floor<5.64 and .155<lower_floor-top<.28,"Separate inert base face supports genuine thick glass floor")
            support.append(lower_floor-top)
        z=223.81
        radius_u=hit(U,0.,0.,z,v)
        ring=32.-hit(R,32.*x,32.*y,z,vs)
        check(radius_u-ring>.49,"Genuine porous filter circumference fits steeping bowl's seat")
        rest.append(radius_u-ring)
    for i in range(-16,17,2):
        for j in range(-16,17,2):
            if i*i+j*j>334:continue
            x,y=1.419*i,1.419*j
            check(clear(W,(x,y,220.91),up,4.76),"Actual regular open weave falls between crossing families")
            open_mesh+=1
    check(open_mesh>200,"Coffee infusion screen is physically porous")
    check(clear(B,(0.,0.,101.),up,112.5),"Both vessels truly communicate through the inserted lower stem")
    check(P["Upper"]["lo_mm"][2]-P["Lower"]["lo_mm"][2]>21.5,"Lower release gap exists")
    for z in (124.58,132.86,142.30,148.02,153.11,158.42):
        q=-94.21
        a=hit(C,q,0.,z,(1.,0.,0.))
        b=hit(H,q,0.,z,(-1.,0.,0.))
        check(a+b>15.5,f"Actual handle usable opening at {z}: {a+b:.5f} mm")
        grip.append(a+b)
    cap=[]
    for model,z0,z1 in ((B,93.33,157.5),(U,224.21,283.0)):
        vol=0.
        for i in range(24):
            z=z0+(z1-z0)*(i+.5)/24.
            d=[hit(model,0.,0.,z,(*rad(1.,a*math.tau/12.+.073),0.)) for a in range(12)]
            vol+=math.pi*sum(x*y for x,y in zip(d,d[1:]+d[:1]))/len(d)*(z1-z0)/24./1000.
        cap.append(round(vol,4))
    check(440.<cap[0]<770. and 234.<cap[1]<450.,"Both intended working fill cavities have modeled volume")
    return dict(parts=P,geometric_working_chamber_capacity_ml=cap,min_flare_gap_mm=round(min(flared),6),
                min_split_collar_glass_gap_mm=round(min(collar_gap),6),through_bore_diameter_mm=round(2.*min(radius),5),clear_transfer_rays=passage,
                woven_openings_proved=open_mesh,screen_circumferential_gap_mm_min=round(min(rest),6),
                joined_outer_and_inner_clearance_mm=[round(min(seal),5),round(min(pilot),5)],
                atmosphere_vent_no_hit_paths=vent,reassembly_tube_over_lip_mm=round(P["Upper"]["lo_mm"][2]+ELEVATE-P["Lower"]["hi_mm"][2],5),
                minimum_grip_open_window_mm=round(min(grip),5),stand_deck_to_lower_floor_mm_min=round(min(support),6))

def optional_liquid():
    drink=plain("TMP warm chestnut infused coffee",(.258,.092,.023),.24)
    sh=drink.node_tree.nodes["Principled BSDF"]
    sh.inputs["IOR"].default_value=1.333
    sh.inputs["Transmission Weight"].default_value=.56
    spent=plain("TMP floating grounds cap",(.088,.038,.019),.598)
    sh=spent.node_tree.nodes["Principled BSDF"]
    t=spent.node_tree
    n=t.nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=133.
    b=t.nodes.new("ShaderNodeBump");b.inputs["Distance"].default_value=.00048;b.inputs["Strength"].default_value=.63
    t.links.new(n.outputs["Fac"],b.inputs["Height"]);t.links.new(b.outputs["Normal"],sh.inputs["Normal"])
    lathe(((0.,223.65),(13.72,223.70),(25.33,225.90),(31.71,229.01),(35.26,232.56),
           (38.34,238.94),(40.77,244.81),(41.79,250.77),(42.15,253.23),
           (42.07,253.68),(40.77,253.71),(35.74,253.62),(18.94,253.53),(0.,253.48)),
          196).put("TMP warm infusion shown in the upper chamber only",drink)
    lathe(((0.,252.98),(23.83,252.98),(34.91,253.03),(40.27,253.10),(41.29,253.53),
           (40.86,254.17),(40.15,254.46),(39.19,254.40),(38.09,253.40),(37.4,253.37),(0.,253.29)),
          196).put("TMP uneven floating coffee rim",spent)

SHOTS={
    "hero":((-.011,.0,.155),(.308,-.402,.199),.502),
    "detail":((.006,-.003,.205),(.141,-.195,.122),.178),
    "use":((-.012,.002,.155),(.132,-.345,.201),.503),
    "apart":((-.012,.000,.209),(.227,-.398,.170),.641),
}

def stage_pose(sc,view):
    if view=="use":
        optional_liquid()
    if view=="apart":
        for k in UPPER:
            ob=part(sc,k);ob.matrix_world=Matrix.Translation((0.,0.,ELEVATE*.001))@ob.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h185-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H185 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.074,.063,.056),.831))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.262,-.283,.335),52.21,.197,.362,(1,.940,.859)),
        ((.147,.329,.301),54.48,.171,.406,(.908,.949,1)),
        ((.259,-.175,.141),13.3,.248,.285,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.007,-.006,.158))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-.99
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h185-render-",dir=out) as tmpdir:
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
    print("H185 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","apart"),nargs="?",default="hero")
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


# END H185 RECIPE
