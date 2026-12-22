"""H161 | "Amber Ginkgo", matched cookie cutter and press stamp.
An original asymmetric ginkgo profile: open cutting edge and rolled upper
grip, removable crown inset with actual tapered vein relief, and cherry handle.
Dough/cookies and face-up arrangements are photograph-only.
Functional references: https://www.nordicware.com/products/pretty-pleated-cookie-stamps/
https://birkmann.de/en/cookie-cutter-butterfly-profile-6-cm-189126.html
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

ASSET="H161"
STONE=.18
PRESS=4.83
PATTERN_Z=4.29
VEIN_DEPTH=1.17
N=16
ROLES=("Cutter","Comfort","Stamp","Handle","Veins")
MATS=("H161 champagne satin steel","H161 oiled cherry hand grip","H161 desaturated sage comfort jacket")
TRACKS=(
    (((0.,-25.8),(-.19,-16.3),(-.12,-1.6),(.26,13.72)),.88,.59),
    (((2.48,-11.94),(6.86,-8.1),(14.51,-5.2),(25.82,1.85)),.82,.34),
    (((2.62,-7.01),(7.70,-2.86),(17.38,3.76),(28.74,10.26)),.77,.37),
    (((2.72,-1.65),(6.46,3.11),(12.63,9.83),(22.66,20.11)),.73,.36),
    (((2.85,4.22),(6.06,8.99),(8.54,12.65),(12.49,21.42)),.68,.31),
    (((-2.31,-12.22),(-7.07,-7.34),(-13.62,-5.78),(-24.25,.16)),.81,.35),
    (((-2.52,-7.11),(-7.58,-2.58),(-14.27,3.59),(-26.03,8.92)),.75,.36),
    (((-2.66,-1.66),(-6.96,3.33),(-11.56,9.78),(-20.76,18.94)),.73,.35),
    (((-2.76,4.19),(-5.13,8.29),(-8.17,13.52),(-10.3,20.61)),.66,.30))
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
    cloud=.53*np.cos(t*(3.5*x-5.32*y))+.29*np.sin(t*(9.5*x+7.1*y))
    dust=.51*np.cos(t*(281*x+171*y))+.30*np.sin(t*(223*x-411*y))
    satin=.58*np.sin(t*(378*x+2.61*y+.18*cloud))+.29*np.sin(t*(664*x+4.33*y))
    g=.53*np.sin(t*(35.9*x+3.91*y+.37*cloud))+.30*np.cos(t*(67.51*x+7.21*y))
    p=(.5+.5*np.sin(t*(157.8*x+24.6*y+.37*g)))**13
    metal=material(out,MATS[0],np.array((.463,.383,.279),dtype=np.float32)*
                   (1+(.066*cloud+.041*satin+.018*dust)[...,None]),
                   .419+.042*satin+.03*cloud,.008*(.52*satin+.18*dust),95.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.78
    wood=material(out,MATS[1],np.array((.408,.184,.082),dtype=np.float32)*
                   (1+(.158*cloud+.154*g-.103*p+.031*dust)[...,None]),
                   .435+.046*g+.042*p,.014*(.49*g-.24*p+.15*dust),82.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.17
    silicone=plain(MATS[2],(.145,.184,.109),.582)
    return metal,wood,silicone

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
        uv=me.uv_layers.new(name="Directional satin and cherry grain UV")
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






def bez(P,n=N,skip=False):
    return [tuple(sum(math.comb(3,k)*t**k*(1-t)**(3-k)*P[k][i] for k in range(4)) for i in range(len(P[0])))
            for t in (j/n for j in range(1 if skip else 0,n+1))]

def perimeter():
    entries=(((0.,-33.8),(1.4,-33.8),(3.18,-33.37),(3.27,-31.83)),
             ((3.27,-31.83),(3.52,-27.28),(2.89,-21.84),(3.55,-17.3)),
             ((3.55,-17.3),(4.09,-14.09),(7.39,-12.88),(10.06,-11.55)),
             ((10.06,-11.55),(17.42,-7.81),(25.78,-5.11),(31.30,-.16)),
             ((31.30,-.16),(35.31,3.31),(36.87,7.31),(34.64,11.62)),
             ((34.64,11.62),(33.01,14.6),(28.42,15.68),(27.21,19.0)),
             ((27.21,19.0),(26.29,22.01),(22.08,23.89),(19.89,24.27)),
             ((19.89,24.27),(16.22,24.91),(15.04,28.4),(10.86,28.98)),
             ((10.86,28.98),(6.92,29.49),(4.81,24.63),(2.55,20.01)),
             ((2.55,20.01),(1.57,18.24),(.70,17.91),(0.,17.91)))
    half=[]
    for k,p in enumerate(entries):half.extend(bez(p,skip=k>0))
    return half+[(-.954*x,y-.041*x+.73*math.sin(x*.11)) for x,y in half[-2:0:-1]]

def outline(d,z,C=(0.,0.)):
    P=perimeter()
    Q=[]
    for j,(x,y) in enumerate(P):
        a=P[j-1];b=P[(j+1)%len(P)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        ll=math.hypot(dx,dy)
        Q.append((C[0]+x+d*dy/ll,C[1]+y-d*dx/ll,z))
    return Q

def contour(m,P):
    m.add([outline(d,z) for z,d in P],close=True)

def cutter(metal,silicone):
    m=Mesh()
    contour(m,((STONE,0.),(.51,-.044),(1.31,-.008),(9.41,0.),(10.48,.083),
               (11.24,.23),(11.76,.65),(11.94,1.24),(11.74,1.65),(11.26,1.77),
               (10.54,1.60),(9.84,1.28),(8.86,.91),(1.41,.68),(.47,.37),(STONE,.20)))
    m.put("Cutter | true ginkgo blade, one continuous rolled rim, open both sides",metal)
    m=Mesh()
    contour(m,((8.37,1.11),(8.44,1.45),(8.69,1.87),(9.36,2.20),(10.37,2.40),(11.07,2.29),
               (11.72,1.98),(11.85,1.78),(11.49,1.72),(10.42,1.57),(9.46,1.32),(8.60,1.04)))
    m.put("Comfort | removable sage silicone jacket around rolled upper rim",silicone)

def circle(z,r,x=0.,y=0.,h=1.,n=112):
    return [(x+r*math.cos(t),y+h*r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def press(metal,wood):
    m=Mesh()
    m.add([[(0.,-8.,PRESS)]]+[outline(d,z) for z,d in (
        (PRESS,-.72),(PRESS+.17,-.57),(PRESS+.63,-.53),(PRESS+3.15,-.53),
        (PRESS+3.65,-.66),(PRESS+3.91,-.90))]+[[(0.,-8.,PRESS+3.91)]])
    m.put("Stamp | fitted embossed cookie insert plate",metal,
          lambda _,x,y,z,p,me:(.51+x*9.27+y*.23,.5+y*9.14+z*1.2))
    m=Mesh()
    m.add([circle(z,r,0.,3.,h) for z,r,h in ((8.58,0.,1.),(8.58,7.78,.94),(9.23,8.72,.94),
          (12.88,8.89,.94),(15.17,8.61,.95),(19.71,10.28,.89),(22.85,13.18,.85),
          (26.18,15.47,.82),(29.05,15.79,.82),(31.56,14.47,.82),(33.19,11.78,.83),
          (34.28,7.93,.86),(34.6,0.,1.))])
    m.put("Handle | inviting rounded cherry palm knob",wood,
          lambda _,x,y,z,p,me:(.46+y*22.1+z*1.8,.51+z*15.1+x*2.1))

def track_geometry(t,n=40):
    P,a,b=t
    Q=bez(P,n)
    out=[]
    for i,p in enumerate(Q):
        x,y=p
        prev,nex=Q[max(0,i-1)],Q[min(len(Q)-1,i+1)]
        dx,dy=nex[0]-prev[0],nex[1]-prev[1]
        l=math.hypot(dx,dy)
        f=i/(len(Q)-1)
        taper=.59+.41*math.sin(math.pi*f)**.43
        if i in (0,n):taper=.37
        w=(a+(b-a)*f)*taper
        h=(VEIN_DEPTH-.15*f)*(.64+.36*math.sin(math.pi*f)**.58)
        out.append((x,y,-dy/l,dx/l,w,h))
    return out

def engraving(metal):
    m=Mesh()
    for tr in TRACKS:
        S=[]
        for x,y,nx,ny,w,h in track_geometry(tr):
            S.append([(x+nx*w*math.cos(t),y+ny*w*math.cos(t),PRESS-.48*h+.60*h*math.sin(t))
                      for t in (i*math.tau/56 for i in range(56))])
        m.add(S)
    m.put("Veins | nine solid branching embossing ribs",metal)

def product(root,out):
    metal,wood,silicone=pbr(root,out)
    cutter(metal,silicone);press(metal,wood);engraving(metal)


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
    print("H161 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed satin steel and cherry 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual satin steel and cherry PBR inputs")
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
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n=len(TRACKS) if k=="Veins" else 1
        e=0 if k in ("Cutter","Comfort") else 2*n
        check(s["bodies"]==n and s["euler"]==e,"Actual independent working topology "+k)
    blade=D["Cutter"][0]
    stamp=D["Stamp"][0]
    e=(0,0,1)
    for x,y in ((0.,-26.),(0.,-5.),(-10.1,5.1),(13.1,7.1)):
        check(clear(blade,(x,y,-1.),e,14.),"Aperture is truly open through the cut length")
    inner=outline(0.,0.)
    norm=outline(1.,0.)
    widths=[];gaps=[]
    for i in range(7,len(inner),19):
        x,y,_=inner[i];X,Y,_=norm[i];nx,ny=X-x,Y-y
        start=(x-1.8*nx,y-1.8*ny)
        v=(nx,ny,0.)
        q=hit(blade,*start,4.6,v)
        p=hit(stamp,*start,6.18,v)
        h=hit(blade,x+2.6*nx,y+2.6*ny,2.4,(-nx,-ny,0.))
        check(abs(q-1.8)<.01,"Authentic sharp perimeter wall through rolled handle")
        check(.50<q-p<.575,"Detached stamp seats inside authentic outline with positive clearance")
        check(.62<2.6-h<.81,"Actual robust stainless body wall behind pastry cut lip")
        gaps.append(q-p);widths.append(2.6-h)
        check(clear(blade,(x-.426*nx,y-.426*ny,1.0),e,13.),"Continuous 13 mm stamp pull-out path")
    depths=[]
    for tr in TRACKS:
        x,y,_,_,_,h=track_geometry(tr)[20]
        top=1.2+hit(D["Veins"][0],x,y,1.2,e)
        check(abs(PRESS-top-1.08*h)<.027,"Not a texture: actual raised branch contact ribs")
        depths.append(PRESS-top)
    check(abs(32.-hit(D["Stamp"][0],0.,-8.,2.,e)-29.17)<.007,"Solid strike plate, not a graphic")
    return dict(open_cutter=True,stamp_normal_clearance_mm=[round(min(gaps),4),round(max(gaps),4)],
                blade_working_wall_mm=[round(min(widths),4),round(max(widths),4)],
                carved_branch_count=len(TRACKS),relief_height_mm=[round(min(depths),4),round(max(depths),4)],
                removable_stamp_path_mm=13.,parts={k:s for k,(_,s) in D.items()})


def segments():
    G=[]
    for t in TRACKS:
        P=track_geometry(t,32)
        for a,b in zip(P,P[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            G.append((a[0],a[1],dx,dy,1./(dx*dx+dy*dy),(a[4]+b[4])*.5,(a[5]+b[5])*.54))
    return G

def impression(x,y,G):
    h=0.
    for a,b,dx,dy,q,w,p in G:
        X=x-a;Y=y-b
        t=max(0.,min(1.,(X*dx+Y*dy)*q))
        d=(X-t*dx)**2+(Y-t*dy)**2
        if d<w*w:
            h=max(h,p*math.sqrt(1.-d/(w*w)))
    return h

def cookie(baked=False,center=(0.,0.),angle=0.):
    G=segments()
    size=1.037 if baked else 1.
    r=math.radians(angle)
    cx,cy=center
    def move(Q):
        return [(cx+size*(x*math.cos(r)-y*math.sin(r)),cy+size*(x*math.sin(r)+y*math.cos(r)),z) for x,y,z in Q]
    m=Mesh()
    P=[]
    P.append([(0.,-8.,.250)])
    P.extend(outline(d,z) for z,d in ((.25,-.89),(.40,-.51),(1.11,-.42),(4.57,-.43),(5.37,-.53),(5.87,-.88)))
    Q=outline(-.90,6.12)
    for j in range(60,0,-1):
        q=j/60
        layer=[]
        for x,y,h in Q:
            X=x*q;Y=(y+8.)*q-8.
            if baked:
                gran=.095*math.cos(.61*X+.53*Y)+.049*math.sin(1.14*X-.31*Y)
            else:
                gran=.023*math.sin(.53*X+.47*Y)
            z=h-impression(X,Y,G)+gran+.18*(1-q**5)
            layer.append((X,Y,z))
        P.append(layer)
    P.append([(0.,-8.,6.30-impression(0.,-8.,G))])
    m.add([move(q) for q in P])
    return m

def stage_pose(sc,view):
    if view=="detail":
        for k in ("Stamp","Handle","Veins"):
            o=part(sc,k)
            o.rotation_euler.x=math.pi
            o.location.x+=.071
            o.location.y-=.005
            o.location.z+=.03481
    if view=="use":
        for k in ("Stamp","Handle","Veins"):
            o=part(sc,k);o.location.x-=.075;o.location.y-=.009;o.location.z-=.00348
        raw=plain("TMP honey satin shortbread dough",(.613,.402,.198),.714)
        baked=plain("TMP baked ochre shortbread and butter",(.461,.216,.082),.721)
        for mat in (raw,baked):
            nodes=mat.node_tree.nodes
            links=mat.node_tree.links
            n=nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=75.
            bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.26
            bump.inputs["Distance"].default_value=.000075
            links.new(n.outputs["Fac"],bump.inputs["Height"])
            links.new(bump.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
        cookie().put("TMP freshly cut and impressed ginkgo shortbread",raw)
        cookie(True,(77.,1.),-17.).put("TMP browned shortbread with the same impressed geometry",baked)


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h161-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H161 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary aubergine-brown pastry counter",(.085,.058,.064),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.106,-.138,.162),10,.123,.087,(1,.951,.892)),
        ((.112,.088,.141),8.7,.095,.067,(.912,.951,1)),
        ((.074,-.086,.059),1.8,.068,.060,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.002,-.006,.012))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.002,-.004,.015),(.072,-.097,.101),.106),
        "detail": ((.035,-.003,.019),(.078,-.088,.131),.171),
        "use": ((.003,-.002,.011),(.069,-.092,.154),.244),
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
        orient=orient @ Quaternion((0,0,1),math.radians(1.9))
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
    scene.view_settings.exposure=-1.21
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h161-render-",dir=out) as tmpdir:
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
    print("H161 PNG SAVED",dest,flush=True)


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


# END H161 RECIPE
