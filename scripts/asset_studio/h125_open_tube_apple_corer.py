"""H125 - "Cider Loop": open-sided apple and pear coring tube.
Original small household fruit-prep tool with a stamped stainless tube,
rounded lateral core-release window, brushed bronze ferrule and a
warm pearwood handle. No food, kitchen stage, branding or packaging in either file.
Form/use references:
https://www.brabantia.com/int_en/profile-apple-corer-matt-steel/
https://www.roesle.com/en/fruit-corer/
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
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H125"
N=240
CENTRE=2.105
YH=0.
ZH=10.18
I0,I1=71,169
XA,XB=-53.20,-7.50
FRONT=[(-76.20,9.74),(-75.96,10.01),(-75.57,10.15),(-75.00,10.18),
       (-73.72,10.18),(-70.24,10.18),(-63.59,10.18),(-57.0,10.18)]
WALL=[XA,XA+1.33,XA+2.4,-46,-40,-31,-24,-18,XB-2.4,XB-1.33,XB]
TAIL=[(-4.6,10.18),(1.05,10.17),(5.3,10.06),(9.5,9.88),(13.90,9.78),
      (17.62,9.65),(19.80,9.49),(21.28,9.43),(21.60,9.34)]
IN_F=[(-76.06,9.26),(-75.84,8.93),(-75.36,8.83),(-73.98,8.83),(-70.2,8.84),
      (-63.0,8.85),(-57.0,8.86)]
IN_T=[(-4.6,8.86),(1.05,8.84),(5.3,8.79),(9.5,8.71),(13.90,8.57),(17.62,8.44),
      (19.80,8.38),(21.25,8.38),(21.60,8.40)]
FR=[(10.02,8.5),(10.48,8.5),(10.92,8.88),(11.25,9.44),(11.48,10.22),
    (11.56,11.24),(11.56,13.14),(11.53,13.41),(11.39,13.58),(11.49,13.84),
    (11.56,14.03),(11.56,24.06),(11.52,25.23),(11.42,25.39),(11.32,25.57),
    (11.41,25.76),(11.51,25.91),(11.51,29.45),(11.32,30.41),(10.89,31.09),
    (10.45,31.41),(10.20,31.41),(10.03,30.07),(9.94,27.1),(9.77,22.30),
    (9.75,19.6),(9.80,15.20),(9.93,11.30),(9.99,9.40)]
GRIP=[(0,21.60),(8.58,21.60),(8.90,21.73),(9.02,22.11),(9.13,24.30),
      (9.27,27.75),(9.61,30.78),(9.93,32.38),(10.49,34.27),
      (11.53,38.14),(12.59,43.41),(13.23,48.35),(13.73,54.0),(14.04,60.53),
      (14.16,66.10),(14.22,72.25),(14.22,79.00),(14.14,84.97),(13.89,91.44),
      (13.56,97.15),(13.13,102.02),(12.71,106.44),(12.10,111.55),(11.35,115.04),
      (10.42,117.16),(9.29,118.62),(7.59,119.41),(5.43,119.71),(0,119.78)]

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
    cloud=.55*np.cos(t*(4.1*x+3*y))+.27*np.sin(t*(7*x-5.3*y))+.16*np.cos(t*(15*x+9*y))
    r=.44*np.sin(t*(1.13*x+209*y))+.35*np.cos(t*(2.14*x+247*y))+.17*np.sin(t*(1.9*x+116*y))
    steel=material(out,"H125 warm cylindrical brushed silver",np.array((.518,.463,.393),dtype=np.float32)*
                   (1+(.075*r+.077*cloud)[...,None]),.348+.052*r+.034*cloud,
                   .014*(.31*r+.10*cloud),174.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.78
    swirl=.34*np.cos(t*(1.39*x-3.7*y))+.19*np.sin(t*(4*x+2.8*y))
    band=.49*np.sin(t*(x*.54+y*23+swirl))+.36*np.cos(t*(x*1.88+y*41.4))
    fibres=.37*np.sin(t*(1.82*x+y*143+swirl))+.28*np.cos(t*(2.46*x+y*176))
    pore=(.5+.5*np.sin(t*(2.24*x+213*y+swirl)))**15
    wood=material(out,"H125 softly oiled pearwood",np.array((.528,.301,.152),dtype=np.float32)*
                  (1+(.105*band+.070*cloud+.061*fibres-.133*pore)[...,None]),
                  .451+.048*band+.039*pore,.018*(.29*band+.33*fibres-.31*pore),130.)
    sh=wood.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.145
    sh.inputs["Coat Roughness"].default_value=.412
    ring=plain("H125 darker old-bronze heel",(.387,.220,.103),.396)
    ring.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.73
    return steel,wood,ring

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
        uv=me.uv_layers.new(name="Long grain and smooth rolled tube chart")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                # Rephase along the continuous longitudinal tube rather
                # than modulating the bore with a mesh opacity texture.
                uv.data[i].uv=(.47+x/.237,.5+(y+.17*(z-.01018))/.043)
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

def curved_section(x,r,n=N,window=False):
    out=[]
    for i in range(n):
        g=0.;dx=0.
        if window and i in (I0,I0+1,I1-1,I1):
            a=1 if i<=I0+1 else -1
            if abs(x-XA)<.01 or abs(x-XB)<.01:
                g=a*(.78 if i in (I0,I1) else .15)
                if i in (I0,I1):dx=.62 if abs(x-XA)<.01 else -.62
            elif abs(x-(XA+1.33))<.01 or abs(x-(XB-1.33))<.01:
                g=.23*a if i in (I0,I1) else 0.
        t=CENTRE+(i+g-n/2)*math.tau/n
        lip=max(0.,min(1,(-74.75-x)/1.1))
        shape=.50*lip*(.5+.5*math.cos(11*t))**1.75
        out.append((x+dx+shape,r*math.cos(t),ZH+r*math.sin(t)))
    return out

def tube(steel):
    S=Mesh()
    ends=[]
    groups=[]
    panels=[]
    for ix,profile in enumerate((FRONT,IN_F)):
        front=profile
        back=TAIL if not ix else IN_T
        w={x:S.loop(curved_section(x,10.18 if not ix else 8.86,window=True)) for x in WALL}
        f=[S.loop(curved_section(x,r)) for x,r in front]
        g=[S.loop(curved_section(x,r)) for x,r in back]
        omit=set(range(I0,I1))
        for a,b in zip(f,f[1:]):S.join(a,b)
        S.join(f[-1],w[WALL[0]])
        for a,b in zip(WALL,WALL[1:]):S.join(w[a],w[b],omit)
        S.join(w[WALL[-1]],g[0])
        for a,b in zip(g,g[1:]):S.join(a,b)
        ends.append((f[0],g[-1]))
        groups.append(w)
    S.join(ends[0][0],ends[1][0])
    S.join(ends[1][-1],ends[0][-1])
    rim=[(XA,j) for j in range(I0,I1+1)]+[(x,I1) for x in WALL[1:]]+[
         (XB,j) for j in range(I1-1,I0-1,-1)]+[(x,I0) for x in WALL[-2:0:-1]]
    A,B=groups
    for (x,j),(y,k) in zip(rim,rim[1:]+rim[:1]):
        S.f.append((A[x][j],A[y][k],B[y][k],B[x][j]))
    keep=sorted({i for face in S.f for i in face})
    remap={q:i for i,q in enumerate(keep)}
    S.v=[S.v[i] for i in keep]
    S.f=[tuple(remap[j] for j in face) for face in S.f]
    ob=S.put("Tube | true hollow core-release window",steel)
    ob["Kitchen use"]="Open sided fruit coring tube with decorative stamped rounded end detail; no replica brand."
    return ob

def ferrule(ring):
    seq=[]
    for j,(r,x) in enumerate(FR):
        z_scale=min(1.,(10.175 if j<=20 else 9.98)/r)
        seq.append([(x,r*math.cos(t),ZH+r*z_scale*math.sin(t)) for t in (i*math.tau/180 for i in range(180))])
    M=Mesh();M.add(seq,True)
    return M.put("Ferrule | bronzed thin ring",ring)

def handle(wood):
    seq=[]
    for r,x in GRIP:
        if r==0:seq.append([(x,0,ZH)])
        else:
            zscale=min(1.,10.18/14.22+.282*max(0,min(1,(39-x)/14)))
            k=.018*max(0,min(1,(x-35)/22,(115.-x)/14))
            seq.append([(x,r*(1+k*math.cos(8*t))*math.cos(t),ZH+r*zscale*math.sin(t))
                        for t in (i*math.tau/180 for i in range(180))])
    M=Mesh();M.add(seq)
    return M.put("Handle | hand-oiled pearwood",wood)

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
    m,w,f=pbr(root,out)
    tube(m)
    ferrule(f)
    handle(w)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H125 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K metal and timber maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==3 and len(doc["materials"])==3 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if "bronze heel" not in m["name"]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual tube and wood PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==3 and all(o.type=="MESH" for o in sc.objects),"Only three intended product meshes")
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

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None

def fit(sc):
    names=("Tube","Ferrule","Handle")
    P={k:surface(part(sc,k)) for k in names}
    T,F,H=[P[k][0] for k in names]
    m={k:s[1] for k,s in P.items()}
    lo=[min(p["lo_mm"][i] for p in m.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in m.values()) for i in range(3)]
    dims=[b-a for a,b in zip(lo,hi)]
    check(195.91<dims[0]<196.02 and 28.92<dims[1]<29.0 and 20.34<dims[2]<20.38,
          f"Kitchen corer nominal bounds {dims}")
    check(all(q["bodies"]==1 for q in m.values()) and m["Tube"]["euler"]==-2 and
          m["Ferrule"]["euler"]==0 and m["Handle"]["euler"]==2,
          "A genuine open tube plus side aperture; real annular collar and closed wood body")
    ground=[]
    for tree,x in [(T,-73.7),(T,-67.),(T,-60.),(T,-40.),(T,-14.),(H,72.25),(H,77.0),(H,79.0)]:
        ground.append(-2+hit(tree,x,0,-2,(0,0,1)))
    check(max(map(abs,ground))<.019,"Raised handle and tube actually touch the same plane")
    A=[i*math.tau/96 for i in range(96)]
    dr=[]
    for r in (0.,2.2,4.5,6.55,8.15):
        for t in A[::6]:
            y,z=polar(r,t)
            check(clear(T,(-78.3,y,z+ZH),(1,0,0),99.50),"Continuous open bore for a kitchen core gauge")
            dr.append((r,t))
    wall=[]
    bore=[]
    for x in (-70.,-62.,-5.,6.5,14.9):
        for t in A[::6]:
            u,v=polar(1,t)
            first=hit(T,x,0,ZH,(0,u,v))
            wall.append(.035+hit(T,x,(first+.035)*u,ZH+(first+.035)*v,(0,u,v)))
            bore.append(2*first)
    check(16.99<min(bore)<17.42 and 17.60<max(bore)<17.80 and
          min(wall)>.91 and max(wall)<1.56,f"Real tubular thickness {min(wall),max(wall)}")
    u,v=polar(1,CENTRE)
    side_rays=0
    for x in (-49.,-44.,-39.,-34.,-29.,-24.,-19.,-14.,-11.):
        for q in (-7.65,-5.12,-2.65,0.,2.65,5.12,7.65):
            yy,zz=-v*q,ZH+u*q
            check(clear(T,(x,yy,zz),(0,u,v),15),"Open side path for releasing a fruit core")
            side_rays+=1
    for x in (-58.,-6.0,1.3):
        check(not clear(T,(x,0,ZH),(0,u,v),14),"Continuous solid tube remains beyond both window ends")
    # Bronze ring covers the whole sleeve without blocking the work tube.
    gap=[]
    for x in (11.3,14.3,17.8,20.8):
        for t in A[::4]:
            u,v=polar(1,t)
            thickness_edge=hit(T,x,0,ZH,(0,u,v))
            thickness_edge+=.025+hit(T,x,(thickness_edge+.025)*u,ZH+(thickness_edge+.025)*v,(0,u,v))
            end=hit(F,x,0,ZH,(0,u,v))
            gap.append(end-thickness_edge)
    check(.036<min(gap) and max(gap)<.50,"Separate fitted collar follows the metal shank")
    ends=[]
    for t in A:
        y,z=polar(8.48,t)
        contact_left=22.1-hit(T,22.1,y,z+ZH,(-1,0,0))
        contact_right=21.32+hit(H,21.32,y,z+ZH,(1,0,0))
        ends.append(contact_right-contact_left)
    check(max(map(abs,ends))<.016,"Wood face seats on the actual sleeve back plane")
    return dict(dimensions_mm=[round(x,3) for x in dims],mesh_parts=m,
                cylindrical_bore_range_mm=[round(min(bore),4),round(max(bore),4)],
                tested_longitudinal_gauge_diameter_mm=16.30,open_axial_rays=len(dr),
                tested_lateral_gauge_width_mm=15.30,open_lateral_rays=side_rays,
                tubular_wall_mm=[round(min(wall),4),round(max(wall),4)],
                collar_shank_radial_clearance_range_mm=[round(min(gap),4),round(max(gap),4)],
                handle_face_seat_clearance_max_mm=round(max(map(abs,ends)),5),
                limitations="Static fruit-preparation geometry and fitted gauges only; no material safety, cutting performance or sharpness certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h125-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H125 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.159,.155,.144),.87))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.496,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.174,-.203,.237),26,.31,.166,(1,.944,.857)),
        ((.126,.211,.215),19,.223,.131,(.89,.951,1)),
        ((.148,-.169,.115),6.8,.150,.098,(1,.953,.890))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,0,.014))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.019,0,.013),(.094,-.231,.169),.233),
        "detail": ((-.032,-.001,.011),(-.079,-.156,.098),.127),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-.94
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h125-render-",dir=out) as tmpdir:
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
    print("H125 PNG SAVED",dest,flush=True)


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
