"""H196 | 'Apricot Flurry': original manual countertop ice shaver.
Desktop design model with open drop passage, clear lift-out guard,
warm satin enamel, independent ceramic serving bowl and two benign
external adjustment poses. Local shape checks are not working blade,
guarding, torque, freezing, food safety or shaving-performance tests.
Form references only (no logos or replication):
https://www.doshisha.co.jp/dcs/wp-content/uploads/2020/06/200617.pdf
https://www.kai-group.com/wp-content/themes/KAI20R/image/support/pdf/DL7521.pdf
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

ASSET="H196"
ROLES=("Plinth","Feet","Column","Housing","Trim","Guard","Rim","Lid","Spindle","Pusher",
       "Crank","Knob","Collar","Dial","Index","Gauge","Bowl")
MATS=("H196 roasted apricot satin enamel","H196 warm kiln sand stoneware","H196 champagne directional metal",
      "H196 smoked brown non-slip elastomer","H196 fine warm transparent guard")
N=192
Y=-22.
GATE_SHIFT=-7.8
DIAL_TURN=math.radians(48.)
LOADED=("Lid","Spindle","Pusher","Crank","Knob")
ADJUSTED=("Dial","Index","Gauge")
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
    a=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=a[None,:],a[:,None];t=math.tau
    cloud=.55*np.sin(t*(5.39*x-4.21*y))+.31*np.cos(t*(12.96*x+6.53*y))
    fleck=.52*np.sin(t*(149.41*x+230.79*y))+.28*np.cos(t*(389.86*x-191.54*y))
    satin=.54*np.cos(t*(168.45*y+6.14*x+.38*cloud))+.32*np.sin(t*(376.19*y+13.83*x))
    pits=np.clip(.66*np.sin(t*(167.53*x-83.31*y))+.51*np.cos(t*(143.81*x+284.993*y))-.872,0.,1.)
    def mat(i,c,rough,h,delta,metal=0.,coat=.15):
        m=material(out,MATS[i],np.array(c,dtype=np.float32)*(1.+delta[...,None]),rough,h,71.)
        w=m.node_tree.nodes["Principled BSDF"];w.inputs["Metallic"].default_value=metal
        w.inputs["Coat Weight"].default_value=coat;w.inputs["Coat Roughness"].default_value=.402
        return m
    apricot=mat(0,(.407,.159,.100),.416+.043*cloud+.051*fleck,
             .0085*(.57*fleck+.27*pits),.156*cloud+.058*fleck-.18*pits,.148)
    oat=mat(1,(.334,.218,.161),.455+.047*cloud+.026*fleck,.0112*(.54*fleck+.29*pits),
            .092*cloud+.056*fleck-.181*pits,.11,.12)
    steel=mat(2,(.468,.377,.269),.338+.066*satin+.041*cloud,.0068*(.76*satin+.21*fleck),
              .075*satin+.053*cloud+.032*fleck,.934)
    slate=mat(3,(.046,.038,.035),.593+.052*fleck+.032*cloud,.0082*(.66*fleck+.31*pits),
              .131*cloud+.056*fleck-.134*pits,.03)
    bottle=plain(MATS[4],(.837,.864,.855),.125)
    w=bottle.node_tree.nodes["Principled BSDF"]
    w.inputs["Transmission Weight"].default_value=.868
    w.inputs["IOR"].default_value=1.47
    return apricot,oat,steel,slate,bottle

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
        uv=me.uv_layers.new(name="Satin baked shell and glazed serveware")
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

def xy(r,a):
    return r*math.cos(a),r*math.sin(a)

def oval(x,y,z,rx,ry,p=1.,n=N,sc=0.,harm=12):
    if not rx:return [(x,y,z)]
    def point(a):
        c,s=xy(1.,a)
        k=1.+sc*math.cos(harm*a)
        return x+rx*math.copysign(abs(c)**p,c)*k,y+ry*math.copysign(abs(s)**p,s)*k,z
    return [point(j*math.tau/n) for j in range(n)]

def stack(defs,x=0.,y=Y,n=N):
    m=Mesh();m.add([oval(x,y,z,r,r,1.,n,h) for z,r,h in defs])
    return m

def plinth():
    m=Mesh()
    m.add([oval(0.,-4.,z,rx,ry,p) for z,rx,ry,p in (
        (4.05,0.,0.,1.),(4.05,101.,86.,.831),(4.19,106.,90.,.828),
        (5.11,109.,92.,.822),(7.23,111.,93.2,.824),(12.05,112.,94.,.825),
        (16.3,110.6,92.6,.833),(20.3,106.,88.4,.851),(21.88,101.,84.6,.859),
        (22.31,89.4,73.,.879),(22.43,0.,0.,1.))])
    return m

def feet():
    m=Mesh()
    for x in (-71.,71.):
        for y in (-60.,50.):
            m.add([oval(x,y,z,r,r,.9,64) for z,r in ((0,0),(.0,12.1),(.71,13.84),(2.,14.1),(4.6,13.67),(5.22,0))])
    return m

def col():
    # Rear stoneware-like crescent spine, clear space from bowl up to the serving mouth.
    m=Mesh()
    m.add([oval(0.,y,z,rx,ry,.838,144) for z,y,rx,ry in (
        (18.2,54.1,0,0),(18.2,54.1,43.2,17.6),(22.0,55.6,44.7,17.73),
        (31.3,57.68,43.2,16.4),(47.0,61.36,39.8,15.6),(67.6,66.6,35.5,15.1),
        (89.3,69.45,32.4,14.6),(110.1,68.95,30.9,14.2),(128.1,65.44,31.7,14.6),
        (141.84,60.62,34.8,15.7),(151.55,53.1,38.2,18.7),(158.4,45.76,39.92,21.2),
        (163.71,39.47,40.8,24.1),(166.62,36.1,39.2,26.4),(168.31,33.,36.1,27.6),
        (169.48,33.,0,0))])
    return m

def housing():
    # Closed annular casting; different elliptical centers at either end form the through funnel.
    m=Mesh()
    m.add([oval(0.,y,z,rx,ry,p) for y,z,rx,ry,p in (
        (Y,150.58,54.42,56.13,.969),(Y,151.02,59.27,60.22,.963),
        (Y,152.77,65.47,64.89,.964),(Y,155.80,70.64,69.37,.965),
        (Y,160.72,74.11,72.77,.971),(Y,166.91,75,73.45,.977),
        (Y,173.31,74.18,73.14,.979),(Y,176.71,71.33,71.42,.986),
        (Y,178.1,69.29,68.61,.992),(Y,178.19,64.0,63.93,1.),
        (Y,177.34,63.41,63.34,1.),(Y,175.40,63.0,62.9,1.),
        (-25.1,174.99,46.2,29.5,1.),(-29.6,174.83,42.77,22.6,.786),
        (-30.05,173.62,41.8,21.1,.791),(-30.17,170.5,40.71,20.35,.8),
        (-30.66,166.97,39.85,19.45,.835),(-31.14,162.13,38.66,18.42,.864),
        (-31.8,154.4,37.87,17.5,.883),(-31.9,151.12,37.98,17.58,.884),
        (-31.87,150.57,39.76,18.87,.9),(Y,150.42,48.08,43.86,.964))],True)
    return m

def trim():
    m=Mesh()
    m.add([oval(0.,Y,z,r,r) for z,r in ((177.94,66.78),(177.94,69.11),(178.41,70.32),
           (179.29,70.39),(180.42,69.73),(181.04,68.42),(181.05,65.01),(180.31,64.29),
           (179.21,64.29),(178.78,64.93))],True)
    return m

def guard():
    m=Mesh()
    m.add([oval(0.,Y,z,r,r,1.,N,w,32) for z,r,w in (
        (176.1,61.04,.0003),(176.28,62.31,.0003),(178.88,62.72,.0006),
        (181.46,63.59,.0012),(185.97,66.21,.0014),(192.71,67.42,.0022),
        (210.68,67.63,.0034),(239.78,68.10,.0038),(255.53,67.76,.003),
        (262.30,67.12,.0024),(264.42,66.18,.001),(266.02,65.22,.0003),
        (266.18,63.19,.0003),(265.41,62.79,.0003),(262.64,62.89,.0003),
        (257.29,63.79,.0003),(244.38,64.34,.0003),(210.50,63.53,.0003),
        (192.63,63.24,.0003),(187.55,63.00,.0003),(184.10,60.83,.0003),
        (180.12,60.12,.0003),(177.12,60.3,.0003))],True)
    return m

def rim():
    m=Mesh()
    m.add([oval(0.,Y,z,r,r) for z,r in ((261.21,67.48),(261.32,68.06),(262.16,68.59),
      (264.93,68.46),(266.76,67.72),(267.81,66.13),(268.08,63.23),(267.72,62.85),
      (266.47,62.85),(265.92,65.66),(264.47,66.43),(262.47,67.42))],True)
    return m

def lid():
    m=Mesh()
    m.add([oval(0.,Y,z,r,r) for z,r in ((266.61,61.69),(266.74,62.16),(267.91,62.44),
         (268.71,66.41),(270.74,67.19),(273.61,66.18),(277.14,61.66),
         (279.61,54.12),(281.38,43.66),(282.4,30.85),(284.30,17.76),(286.82,13.69),
         (289.96,12.83),(291.99,10.3),(291.5,8.1),(288.41,7.85),(278.05,7.85),
         (276.81,8.27),(274.51,30.21),(272.24,48.75),(269.6,59.97),(267.25,60.89))],True)
    return m

def spindle():
    return stack(((234.0,0,0),(234.0,6.94,0),(234.7,7.13,0),(240.13,7.19,0),
       (242.64,7.41,0),(289.3,7.41,0),(291.44,7.21,0),(298.4,7.21,0),(299.34,6.95,0),(299.34,0,0)),n=96)

def pusher():
    return stack(((232.88,0,0),(232.91,19.12,0),(233.19,38.1,0),(233.49,47.19,0),
       (234.46,50.67,0),(236.12,51.73,0),(238.03,51.82,0),(239.25,50.84,0),
       (240.65,48.6,0),(241.09,14.87,0),(242.69,12.41,0),(243.45,11.46,0),(243.63,0,0)))

def crank():
    # This nonmanufacturing appearance part is a rounded asymmetrical sweep.
    m=Mesh()
    theta=-.382
    R=[]
    for s,z,fy,fz in (
        (-10.18,297.01,0.,0.),(-9.71,297.055,5.22,3.29),(-6.37,297.15,8.12,4.31),
        (2.25,297.8,9.6,4.55),(13.62,298.2,9.25,4.27),(26.48,299.9,8.26,4.18),
        (39.33,303.75,7.36,4.26),(50.95,309.46,6.75,4.53),(63.68,315.65,6.51,4.67),
        (74.55,320.02,7.15,4.35),(82.59,321.09,8.16,4.56),(90.14,320.79,8.65,4.54),
        (96.44,320.71,7.69,4.),(100.08,320.65,4.86,2.53),(100.77,320.59,0.,0.)):
        x,y=xy(s,theta);y+=Y
        if fy==0.:R.append([(x,y,z)]);continue
        R.append([(x+fy*math.sin(theta)*math.cos(j*math.tau/72),
                   y-fy*math.cos(theta)*math.cos(j*math.tau/72),z+fz*math.sin(j*math.tau/72)) for j in range(72)])
    m.add([r[::-1] for r in R])
    return m

def knob():
    x,y=xy(90.09,-.382);y+=Y
    return stack(((321.86,0,0),(321.86,6.89,0),(322.83,8.1,0),(325.7,9.29,.009),
        (329.87,11.11,.016),(334.1,11.82,.017),(340.72,12.03,.015),
        (346.51,11.49,.015),(349.24,10.73,.01),(351.88,9.26,.005),(353.28,6.81,0),
        (354.18,2.97,0),(354.37,0,0)),x,y,96)

def onx(x,r,sy=0.,n=96):
    return [(x,-34.,165.8)] if not r else [
        (x,-34.+(1.+sy*math.cos(12*a))*r*math.cos(a),165.8+(1.+sy*math.cos(12*a))*r*math.sin(a))
        for a in (k*math.tau/n for k in range(n))]

def collar():
    m=Mesh();m.add([onx(x,r) for x,r in ((72.11,10.71),(74.1,11.24),(75.7,12.07),
        (77.09,12.24),(78.8,11.6),(79.58,10.76),(79.83,5.26),(78.77,4.91),
        (74.28,4.87),(72.11,5.14))],True)
    return m

def dial():
    m=Mesh();m.add([onx(x,r,w) for x,r,w in ((74.11,0,0),(74.11,4.43,0),(76.81,4.49,0),
        (79.29,4.51,0),(79.93,8.42,0),(80.33,12.88,.017),(81.53,14.38,.022),
        (83.65,14.63,.024),(87.18,14.51,.024),(88.87,14.08,.02),
        (89.88,12.8,.009),(90.11,9.32,.003),(90.2,0,0))])
    return m

def index():
    m=Mesh()
    for a,r in ((1.076,9.01),(1.204,11.22),(1.35,12.51)):
        y=-34.+r*math.cos(a);z=165.8+r*math.sin(a)
        R=[]
        for x,k in ((89.59,0),(89.59,.66),(89.94,.86),(90.22,.82),(90.45,.49),(90.52,0)):
            R.append([(x,y,z)] if not k else [(x,y+k*math.cos(j*math.tau/32),z+k*math.sin(j*math.tau/32)) for j in range(32)])
        m.add(R)
    return m

def gauge():
    # Oversized visibly rounded artistic thickness selector. No functional blade or hidden drive.
    m=Mesh()
    m.add([oval(x,y,z,rx,ry,p,128) for x,y,z,rx,ry,p in (
        (1.2,-29.32,168.67,0,0,1.),(1.2,-29.32,168.72,27.2,8.1,.819),
        (1.4,-29.38,169.04,28.0,8.84,.811),(1.55,-29.45,169.61,28.53,9.24,.8),
        (1.74,-29.51,170.57,28.93,9.44,.797),(1.85,-29.69,171.98,28.71,9.25,.796),
        (1.93,-29.83,172.62,27.97,8.77,.801),(1.97,-29.95,172.97,26.68,7.64,.832),
        (1.97,-30.02,173.04,0,0,1.))])
    return m

def bowl():
    m=Mesh()
    m.add([oval(0.,-27.6,z,r,r,1.,N,w,52) for z,r,w in (
        (23.09,0,0),(23.08,30.15,0),(23.06,35.57,0),(22.96,37.61,0),
        (23.49,40.3,0),(25.16,40.83,0),(28.41,40.96,.0004),(30.64,42.29,.0014),
        (34.62,46.52,.0031),(40.19,52.3,.0041),(47.78,58.91,.0045),
        (56.13,64.7,.0038),(64.01,69.2,.0014),(68.26,70.82,.0004),
        (69.9,70.43,0),(71.0,69.19,0),(70.74,67.71,0),(69.31,66.27,0),
        (65.3,64.48,0),(56.67,58.59,0),(50.03,52.86,0),(44.23,46.4,0),
        (39.83,39.72,0),(37.2,32.38,0),(36.00,22.05,0),(35.72,0,0))])
    return m

def adjust(k):
    if k=="Gauge":return Matrix.Translation((GATE_SHIFT*.001,0.,0.))
    q=Vector((.086,-.034,.1658))
    return Matrix.Translation(q)@Matrix.Rotation(DIAL_TURN,4,"X")@Matrix.Translation(-q)

def edit(o,k):
    o.shape_key_add(name="Basis")
    key=o.shape_key_add(name="Coarser aperture display" if k in ADJUSTED else "Upper group lifted for load")
    trans=adjust(k) if k in ADJUSTED else Matrix.Translation((.000,.000,.045))
    for u,v in zip(key.data,o.data.vertices):
        u.co=trans@v.co
    key.value=0.

def product(root,out):
    coral,stone,metal,dark,clear_m=pbr(root,out)
    for k,g,m,title in (
        ("Plinth",plinth(),stone,"Oat satin organically squared low plinth"),
        ("Feet",feet(),dark,"four independent dark rubber ground pads"),
        ("Column",col(),coral,"arcing rear spine permitting free bowl approach"),
        ("Housing",housing(),coral,"continuous casing and true downward open collector passage"),
        ("Trim",trim(),metal,"recessed top landing accent ring"),
        ("Guard",guard(),clear_m,"transmitting open through guard with shaped lower foot"),
        ("Rim",rim(),metal,"open warm formed upper guard surround"),
        ("Lid",lid(),coral,"lift-off crown and real through spindle guide"),
        ("Spindle",spindle(),metal,"smooth inert axial appearance stem"),
        ("Pusher",pusher(),metal,"rounded inert upper ice locator underside"),
        ("Crank",crank(),coral,"rounded asymmetrical hand crank cover"),
        ("Knob",knob(),dark,"fluted dark semi-soft tall turning grip"),
        ("Collar",collar(),metal,"side dial journal with true open centre"),
        ("Dial",dial(),dark,"removable finger-scalloped thickness scale knob"),
        ("Index",index(),metal,"three raised knurled setting witness dots"),
        ("Gauge",gauge(),metal,"broad fully blunt movable thickness aperture model"),
        ("Bowl",bowl(),stone,"matching open removable catch bowl with footed geometry"),
    ):
        o=g.put(k+" | "+title,m,lambda _,x,y,z,p,v:(.5+x*5.49+z*.44,.51+y*6.79+z*1.71))
        if k in ADJUSTED or k in LOADED:edit(o,k)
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
    print("H196 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Four packed 2K apron enamel, stoneware, metal and rubber materials")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:4]]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
        clear=[m for m in doc["materials"] if m["name"]==MATS[4]]
        check(len(clear)==1 and clear[0]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]>.83,
              "Transmitting guard instead of opaque material posing as glass")
        check(sum("weights" in m for m in doc["meshes"])==8,"Exactly eight intentionally editable pose parts")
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
def motion(scene):
    worst=0.
    for k in LOADED+ADJUSTED:
        o=part(scene,k)
        keys=o.data.shape_keys
        check(keys is not None and len(keys.key_blocks)==2,k+" actual editable shape key in both files")
        move=adjust(k) if k in ADJUSTED else Matrix.Translation((0.,0.,.045))
        key=keys.key_blocks[1]
        for u,v in zip(keys.key_blocks[0].data,key.data):
            a=o.matrix_world@u.co;b=o.matrix_world@v.co
            worst=max(worst,((move@a)-b).length)
    check(worst<.000035,f"Full-fidelity editing key audit {worst:.7f}")
    return round(1000*worst,7)

def fit(scene):
    A={k:surface(part(scene,k)) for k in ROLES}
    P={k:v for k,(_,v) in A.items()}
    for k,p in P.items():
        n={"Feet":4,"Index":3}.get(k,1)
        chi={"Feet":8,"Index":6,"Housing":0,"Trim":0,"Guard":0,"Rim":0,"Lid":0,"Collar":0}.get(k,2)
        check((p["bodies"],p["euler"])==(n,chi),k+" intentional real closed component or bore")
    H,G,C,S,W,F,B,Ft,L,D,R,I=(A[k][0] for k in ("Housing","Guard","Collar","Spindle","Gauge","Column",
                                                    "Bowl","Feet","Lid","Dial","Rim","Index"))
    u=(0.,0.,1.);v=(0.,0.,-1.);xplus=(1.,0.,0.);xminus=(-1.,0.,0.)
    drains=[];sleeve=[];axle=[];guard_fit=[];lid_fit=[];dial_fit=[];bowl_use=[];bowl_back=[];difference=[]
    # Collector aperture actually opens into the catch bowl, not a painted slot or a blind void.
    for y in (-42.5,-38.21,-32.44,-25.78,-21.02):
        for x in (-29.33,-21.77,-8.33,4.61,16.91,25.72,29.19):
            check(clear(H,(x,y,149.72),u,29.7),"Through collector clear in the actual housing")
            z=83.-hit(B,x,y,83.,v)
            check(35.7<z<47.1,f"Real open bowl directly beneath passage {z}")
            drains.append(z)
    # The solid fully asymmetric art slider physically changes the uncovered window by GATE_SHIFT.
    for y in (-33.75,-32.53,-30.55,-28.57,-25.82):
        r=hit(H,0.,y,170.1,xplus)
        edge=42.-hit(W,42.,y,170.1,xminus)
        fine=r-edge;coarse=r-(edge+GATE_SHIFT)
        check(8.7<fine<12.9 and 16.5<coarse<20.7,"Visible opening genuinely differs between the two settings")
        for t in (0.,.25,.5,.75,1.):
            a=min(39.1,edge+GATE_SHIFT*t+1.31)
            check(clear(W,(a-GATE_SHIFT*t,y,166.8),u,7.) and clear(H,(a,y,166.8),u,7.),
                  "In-between pose retains open drop at the moving edge")
        difference.append([fine,coarse])
    for j in range(64):
        t=.019+j*math.tau/64;x,y=xy(1.,t)
        for z in (176.75,177.32,177.87):
            inn=hit(H,0.,Y,z,(x,y,0.))
            out=66.-hit(G,66.*x,Y+66.*y,z,(-x,-y,0.))
            check(.78<inn-out<2.6,f"Actual removable transparent base near tray lands independently {inn-out}")
            guard_fit.append(inn-out)
        for z in (189.4,209.72,233.1,259.8):
            width=hit(G,0.,Y,z,(x,y,0.))
            check(62.8<width<65.1,"Open ice passage inside transmitting surface")
            sleeve.append(width)
        for z in (280.15,283.32,286.64,289.09):
            width=hit(L,0.,Y,z,(x,y,0.))
            r2=8.3-hit(S,8.3*x,Y+8.3*y,z,(-x,-y,0.))
            check(.39<width-r2<.55,"Independent rounded spindle inside actual guide opening")
            axle.append(width-r2)
        for z in (266.95,267.58):
            width=hit(R,0.,Y,z,(x,y,0.))
            r2=67.-hit(L,67.*x,Y+67.*y,z,(-x,-y,0.))
            check(.14<width-r2<1.9,"Crown register locates inside the upper metal ring rather than intersects it")
            lid_fit.append(width-r2)
        for x0 in (75.1,76.54,78.12):
            y,z=xy(1.,t)
            c=hit(C,x0,-34.,165.8,(0.,y,z))
            d=5.1-hit(D,x0,-34.+5.1*y,165.8+5.1*z,(0.,-y,-z))
            check(.32<c-d<.55,f"Real radial thickness dial journal fit {c-d}")
            dial_fit.append(c-d)
    for z in (39.81,46.72,55.19,64.01,67.84):
        for x in (-22.33,-12.47,0.73,14.25,22.7):
            y0=45.-hit(B,x,45.,z,(0.,-1.,0.))
            y1=hit(F,x,0.,z,(0.,1.,0.))
            check(3.3<y1-y0<26.5,f"Actual serving bowl slides entirely forward without clipping rear spine {y1-y0}")
            bowl_back.append(y1-y0)
    for x in (-26.84,-14.91,0.32,14.2,26.61):
        z=22.6+hit(B,x,-27.6,22.6,u)
        below=24.78-hit(A["Plinth"][0],x,-27.6,24.78,v)
        check(.5<z-below<1.2,"Separate clean bowl foot above support")
        bowl_use.append(z-below)
    for x in (-71.,71.):
        for y in (-60.,50.):
            check(.0001>1.27-hit(Ft,x,y,1.27,v) > -.001,"Actual ground contact on 4 pads")
    for a,b in zip(P["Pusher"]["hi_mm"],P["Guard"]["hi_mm"]):check(a<b,"Contained appearance press")
    for k in range(3):
        a=1.076+.134*k
        e=13.*math.cos(a);f=13.*math.sin(a)
        check(91.-hit(D,91.,-34.+e,165.8+f,xminus)>88.7,"Knob modeled in full, not tiny plaque")
    return dict(parts=P,measured_through_collector_to_open_bowl_rays=len(drains),
        receiving_bowl_interior_landing_z_mm_range=[round(min(drains),5),round(max(drains),5)],
        fine_coarse_window_mm=[[round(i,5) for i in q] for q in difference],
        optical_guard_mouth_min_diameter_mm=round(2.*min(sleeve),5),
        drop_guard_to_open_deck_min_radial_gap_mm=round(min(guard_fit),5),
        top_register_min_radial_gap_mm=round(min(lid_fit),5),
        spindle_to_open_guide_min_radial_gap_mm=round(min(axle),5),
        dial_to_open_journal_min_radial_gap_mm=round(min(dial_fit),5),
        bowl_to_spine_min_gap_mm=round(min(bowl_back),5))
def ice_stage(mode):
    rind=plain("TMP frost teal lens",(.499,.753,.793),.214)
    p=rind.node_tree.nodes["Principled BSDF"]
    p.inputs["Transmission Weight"].default_value=.56
    p.inputs["IOR"].default_value=1.31
    snow=plain("TMP ivory white ice petals",(.78,.90,.92),.458)
    blush=plain("TMP rhubarb fruit-shave blush",(.476,.122,.111),.493)
    if mode=="load":
        m=Mesh()
        for x,y,s,z in ((-21.,-35.1,15.7,201.3),(10.1,-36.,14.76,198.8),(3.,-9.7,18.,201.6),
                         (-28.9,-14.8,10.91,212.9),(18.2,-26.1,9.2,224.6),(-8.7,-30.13,11.9,226.37)):
            m.add([oval(x,y,z+k*s,r*s,r*s*.91,.785,20,.023,5) for k,r in
                   ((-.9,0),(-.8,.72),(-.41,1.),(.64,.91),(.86,.64),(.88,0))])
        m.put("TMP irregular pale ice chunks inside unpowered cup",rind)
        return
    mound=Mesh()
    mound.add([oval(-2.,-32.05,z,r,r*.95,.966,144,.018,7) for z,r in (
       (36.21,0),(36.74,18.4),(39.5,30.58),(43.05,41.6),(48.94,48.8),(53.65,50.72),
       (58.21,49.47),(67.65,45.96),(76.37,39.26),(85.23,31.79),(91.87,20.97),
       (96.11,13.79),(98.42,6.6),(98.95,0))])
    mound.put("TMP fragment-frost interior snow remnant",snow)
    shell,shade=Mesh(),Mesh()
    for j in range(232):
        a=j*2.39996322
        u=(j+.49)/232.
        r=52.*math.sqrt(u)*(.88+.11*(.5+.5*math.sin(4.*a)))
        x,y=xy(r,a);x-=2.;y+=-32.
        z=96.72-43.95*(r/50.)**1.53+3.1*math.sin(7.21*j)
        s=2.45+2.16*(.5+.5*math.sin(4.173*j+1.))
        m=shade if math.cos(a+.093*j)>.35 and r<32. and j%4!=1 else shell
        m.add([oval(x,y,z+k*s,w*s,w*s*.87,.81,12,.018,6) for k,w in (
             (-.65,0),(-.38,1.),(.16,.83),(.57,.47),(.72,0))])
    shell.put("TMP snow flecks above the removable receiving bowl",snow)
    shade.put("TMP small rhubarb frost flecks",blush)

SHOTS={
    "hero":((.008,.003,.172),(.312,-.495,.181),.553),
    "detail":((.073,-.037,.171),(.220,-.117,.077),.176),
    "use":((.003,-.018,.174),(.161,-.493,.143),.543),
    "load":((.037,-.022,.209),(.265,-.433,.259),.658),
    "adjust":((.036,-.032,.166),(.207,-.245,.259),.237),
}

def stage_pose(sc,view):
    if view in ("detail","adjust"):
        for k in ADJUSTED:part(sc,k).data.shape_keys.key_blocks[-1].value=1.
    if view=="use":
        ice_stage(view)
    if view=="load":
        for k in LOADED:
            ob=part(sc,k)
            ob.data.shape_keys.key_blocks[-1].value=1.
            ob.matrix_world=Matrix.Translation((.123,.027,.006))@ob.matrix_world
        ice_stage(view)
    if view=="adjust":
        for k in LOADED+("Guard","Rim"):
            ob=part(sc,k);ob.hide_render=True
def audit(out,mode,record=True):
    sc=load(out,mode)
    err=motion(sc)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc),"editable_pose_max_error_mm":err}
    if record:
        write_new(out/f"h196-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H196 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.081,.065,.059),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.349,-.374,.477),103.28,.325,.400,(1,.940,.859)),
        ((.356,.327,.499),115.21,.318,.448,(.908,.949,1)),
        ((.214,-.315,.256),36.78,.258,.317,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.001,-.011,.177) if view not in ("detail","adjust") else (.055,-.032,.173))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.16
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h196-render-",dir=out) as tmpdir:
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
    print("H196 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","load","adjust"),nargs="?",default="hero")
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


# END H196 RECIPE
