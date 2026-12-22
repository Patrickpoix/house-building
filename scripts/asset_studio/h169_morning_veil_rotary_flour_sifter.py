"""H169 | 'Morning Veil': domestic rotary hand-crank flour sifter.
Original gently flared terracotta and satin steel hopper, opposed physical
bearings and paired bow agitators above a woven-through steel mesh.
Hand-cranked flour preparation, not a colander, strainer or grain mill.
Food-contact and production certifications are outside this asset.
https://www.norpro.com/product/s-s-rotary-flour-sifter-3c/
https://www.jacobbromwell.com/products/legendary-flour-sifter-3-cup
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

ASSET="H169"
AXLE=45.78
PITCH=1.445
STRAND=.177
CRIMP=.253
GRID=36
SCREEN_R=52.36
ROLES=("Hopper","Bushings","UpperRim","ScreenSeat","Warp","Weft","Axle","Beaters","Crank","Knob","Handle","Anchors")
MATS=("H169 brushed champagne steel","H169 golden oiled ash","H169 warm bronze","H169 subdued clay enamel")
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
    cloud=.54*np.cos(t*(4.37*x-4.92*y))+.29*np.sin(t*(8.18*x+7.21*y))
    scratch=.56*np.sin(t*(389*x+2.76*y+.26*cloud))+.31*np.cos(t*(609*x+5.34*y))
    fleck=.49*np.sin(t*(257*x-181*y))+.27*np.cos(t*(349*x+283*y))
    g=.54*np.sin(t*(46.32*x+3.17*y+.44*cloud))+.30*np.sin(t*(98.7*x+7.42*y))
    pores=(.5+.5*np.cos(t*(172*x+25.1*y+.46*g)))**12
    metal=material(out,MATS[0],np.array((.492,.429,.342),dtype=np.float32)*
                   (1+(.065*cloud+.046*scratch+.022*fleck)[...,None]),
                   .351+.037*scratch+.021*cloud,.009*(.52*scratch+.19*fleck),90.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.87
    wood=material(out,MATS[1],np.array((.390,.214,.096),dtype=np.float32)*
                  (1+(.181*cloud+.175*g-.106*pores+.024*fleck)[...,None]),
                  .452+.039*g+.046*pores,.014*(.48*g-.26*pores+.15*fleck),86.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    dark=plain(MATS[2],(.325,.205,.089),.396)
    dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.75
    clay=plain(MATS[3],(.272,.107,.081),.395)
    glaze=clay.node_tree.nodes["Principled BSDF"]
    glaze.inputs["Coat Weight"].default_value=.23
    glaze.inputs["Coat Roughness"].default_value=.38
    return metal,wood,dark,clay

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
        uv=me.uv_layers.new(name="Long satin steel and ash grain charts")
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












def ring_z(z,r,n=192):
    return [(r*math.cos(t),r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))] if r else [(0.,0.,z)]

def ring_x(x,y,z,r,s=None,n=92):
    return [(x,y+r*math.cos(t),z+(r if s is None else s)*math.sin(t))
             for t in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def hopper(clay,steel):
    m=Mesh();N=192
    # Radius/height around one side-wall cross-section, joining both rolled ends.
    Z=(30.65,34.82,38.95,42.40,45.78,49.35,52.99,56.75,60.41)
    outer=((52.21,.06),(53.55,.12),(54.75,.90),(55.02,2.15),(54.63,3.20),(54.42,12.40))
    outer+=tuple((54.31,z) for z in Z)
    outer+=((54.59,76.17),(55.04,93.72),(55.92,109.02),(56.88,115.85),(57.48,118.02),
            (57.43,118.98),(56.94,119.66))
    inner=((56.14,120.02),(55.39,119.76),(54.96,119.23),(54.67,117.14),(53.79,111.39),
           (53.4,104.99),(52.91,94.21),(52.50,75.97))
    inner+=tuple((52.25,z) for z in Z[::-1])
    inner+=((52.28,13.06),(51.69,4.01),(51.25,2.40),(51.52,.91))
    profile=outer+inner
    loops=[m.loop(ring_z(z,r,N)) for r,z in profile]
    order1={z:loops[profile.index((54.31,z))] for z in Z}
    order2={z:loops[profile.index((52.25,z))] for z in Z}
    skip=[j%N for c in (0,N//2) for j in range(c-13,c+13)]
    first_inside=None
    for i in range(len(loops)):
        if i==len(outer)-1:first_inside=len(m.f)
        here,then=profile[i],profile[(i+1)%len(loops)]
        m.join(loops[i],loops[(i+1)%len(loops)],skip if here[0]==then[0] and here[1] in Z and then[1] in Z else ())
    for k in (0,N//2):
        # Clockwise as seen from inside, with shared boundary vertices.
        js=[j%N for j in range(k-13,k+14)]
        def border(tbl):
            return ([tbl[Z[0]][j] for j in js]+[tbl[z][js[-1]] for z in Z[1:-1]]+
                    [tbl[Z[-1]][j] for j in reversed(js)]+[tbl[z][js[0]] for z in Z[-2:0:-1]])
        O=border(order1);I=border(order2)
        origin=k*math.tau/N
        radii=[]
        for idx in O:
            x,y,z=m.v[idx]
            tau=-y if k else y
            radii.append(math.atan2(z-AXLE,tau))
        G=[]
        for base,r in ((54.31,4.99),(54.13,4.73),(52.41,4.73),(52.25,4.93)):
            L=[]
            for t in radii:
                h=origin+math.asin(r*math.cos(t)/base)
                L.append((base*math.cos(h),base*math.sin(h),AXLE+r*math.sin(t)))
            G.append(m.loop(L))
        m.join(O,G[0])
        for a,b in zip(G,G[1:]):m.join(a,b)
        m.join(G[-1],I)
    # Both open-end surfaces are metal inside; the exposed clay is only on the outer shell.
    # Per-polygon material index covers inside wrap and both matching bore throats.
    used=sorted({j for f in m.f for j in f})
    remap={j:k for k,j in enumerate(used)}
    m.v=[m.v[j] for j in used]
    m.f=[tuple(remap[j] for j in f) for f in m.f]
    return m.put("Hopper | open rolled cylinder with two through axle ports",clay,
                 lambda _,x,y,z,p,me:(.49+5.49*x+7.14*y,.12+5.12*z+.66*y),interior=(steel,first_inside))

def rimwork(steel,bronze):
    m=Mesh()
    p=((115.76,55.7),(115.74,57.32),(116.42,58.18),(117.42,58.54),(118.45,58.61),
       (119.12,58.38),(120.15,57.65),(120.49,56.42),(120.23,55.27),(119.66,54.70),
       (118.83,54.61),(118.01,54.79),(117.25,55.04))
    m.add([ring_z(z,r) for z,r in p],close=True)
    m.put("UpperRim | seated rounded satin steel collar",steel)
    m=Mesh()
    p=((16.24,50.88),(16.24,52.14),(16.61,52.79),(17.08,53.04),(20.56,53.03),
       (21.55,52.72),(22.03,52.23),(22.03,51.37),(21.83,50.98),(21.27,50.78),
       (19.93,50.76),(18.71,50.87))
    m.add([ring_z(z,r) for z,r in p],close=True)
    m.put("ScreenSeat | open pinched metal screen frame",bronze)
    m=Mesh()
    p=((50.89,3.067),(50.89,4.22),(51.42,4.60),(53.89,4.59),(54.24,4.70),
       (54.35,5.68),(54.55,6.32),(55.22,6.43),(55.76,5.96),(56.08,5.25),(56.08,3.067))
    for s in (-1.,1.):
        m.add([ring_x(x*s,0.,AXLE,r) for x,r in (p if s>0 else p[::-1])],close=True)
    m.put("Bushings | two real open ferrules give independent pivot support",bronze)

def corry(x,y):
    return 19.1+2.05*(x*x+y*y)/(SCREEN_R*SCREEN_R)

def strand_points(index,vertical):
    u=index*PITCH
    lim=math.sqrt(SCREEN_R**2-u*u)
    T=[-lim]+[j*PITCH for j in range(-GRID,GRID+1) if abs(j*PITCH)<lim-.19]+[lim]
    W=[]
    for v in T:
        x,y=(u,v) if vertical else (v,u)
        z=corry(x,y)+(1. if vertical else -1.)*CRIMP*math.cos(math.pi*(x+y)/PITCH)
        W.append((x,y,z))
    return W

def woven(steel):
    for vertical,key in ((False,"Warp"),(True,"Weft")):
        m=Mesh()
        for index in range(-GRID,GRID+1):
            table=[]
            P=strand_points(index,vertical)
            for i,(x,y,z) in enumerate(P):
                A=P[max(0,i-1)];B=P[min(len(P)-1,i+1)]
                D=(B[1]-A[1]) if vertical else (B[0]-A[0])
                grad=(B[2]-A[2])/D
                S=math.sqrt(1.+grad*grad)
                L=[]
                for t in (j*math.tau/8 for j in range(8)):
                    c,s=STRAND*math.cos(t),STRAND*math.sin(t)
                    if vertical:L.append((x-c,y-s*grad/S,z+s/S))
                    else:L.append((x-s*grad/S,y+c,z+s/S))
                table.append(L)
            m.add(table)
        m.put(f"{key} | 73 distinct bowed over-under steel wires",steel,
              lambda _,x,y,z,p,me:(.47+19.4*x+3.87*z,.49+13.1*y+.31*z))
def shift_pivot(ob):
    if ob is not None:
        ob.data.transform(Matrix.Translation((0.,0.,-.001*AXLE)))
        ob.location=(0.,0.,.001*AXLE)
    return ob

def shaft(steel):
    m=Mesh()
    S=((-61.66,0.),(-61.66,3.72),(-61.53,4.54),(-61.07,5.2),(-60.39,5.48),(-59.58,5.41),
       (-58.80,4.89),(-58.56,4.70),(-56.77,4.69),(-56.12,3.54),(-55.9,2.91),(-49.50,2.91),
       (-49.12,2.75),(-47.64,2.67),(47.61,2.67),(49.14,2.75),(49.56,2.91),(56.32,2.91),
       (56.85,3.12),(59.28,3.11),(60.88,3.06),(61.17,2.86),(64.12,2.86),(64.69,2.60),(64.69,0.))
    m.add([ring_x(x,0.,AXLE,r,n=100) for x,r in S])
    shift_pivot(m.put("Axle | end-supported journal with visible cap and crank key",steel))

def beaters(steel):
    m=Mesh()
    for j,base in enumerate((.09,1.656)):
        L=[]
        x0=.65 if j else -.31
        a=47.65 if j else 48.21
        b=21.82 if j else 22.16
        for i in range(228):
            t=i*math.tau/228
            x=x0+a*math.cos(t);y=b*math.sin(t)
            u,v=-a*math.sin(t),b*math.cos(t)
            mag=math.hypot(u,v)
            R=.98+.19*math.sin(t)**2
            P=[]
            for q in (k*math.tau/16 for k in range(16)):
                xp=x-v*R*math.cos(q)/mag
                yp=y+u*R*math.cos(q)/mag
                zp=R*math.sin(q)
                P.append((xp,yp*math.cos(base)-zp*math.sin(base),AXLE+yp*math.sin(base)+zp*math.cos(base)))
            L.append(P)
        m.add(L,close=True)
    shift_pivot(m.put("Beaters | two bowed wire agitators",steel))

GRAB=( -26.74,AXLE+21.12)

def crank(steel,wood):
    m=Mesh()
    # A softened rectangular forged link with a swept handle offset, then the exposed stub pin.
    S=((61.96,0.,AXLE,4.06,4.20),(63.28,-1.24,AXLE+1.03,4.17,4.28),
       (64.11,-4.89,AXLE+3.86,3.59,3.71),(64.66,-10.71,AXLE+8.46,3.36,3.48),
       (65.03,-17.94,AXLE+14.18,3.43,3.44),(65.92,-23.42,AXLE+18.5,3.59,3.51),
       (67.19,-26.37,AXLE+20.81,3.72,3.74),(69.02,GRAB[0],GRAB[1],3.79,3.82),
       (70.08,GRAB[0],GRAB[1],3.21,3.24),(71.49,GRAB[0],GRAB[1],2.48,2.51),
       (85.82,GRAB[0],GRAB[1],2.43,2.48),(86.08,GRAB[0],GRAB[1],2.19,2.23),
       (86.08,GRAB[0],GRAB[1],0.,0.))
    m.add([ring_x(x,y,z,u,v) for x,y,z,u,v in S])
    shift_pivot(m.put("Crank | forged offset from true journal to rotating wood knob",steel))
    m=Mesh()
    S=((89.97,0.),(89.97,2.77),(89.12,2.90),(72.05,2.92),(70.21,3.08),
       (70.21,5.02),(70.91,6.19),(73.26,6.96),(75.86,7.86),(82.77,8.39),(89.55,8.17),
       (93.58,7.56),(96.14,6.12),(97.44,4.03),(97.88,1.92),(97.97,0.))
    m.add([ring_x(x,GRAB[0],GRAB[1],r) for x,r in S])
    shift_pivot(m.put("Knob | ash thumb pull with bored captive interior",wood,
                     lambda _,x,y,z,p,me:(.47+14.7*y+9.7*z,.32+6.53*x+.51*y)))

def carry(wood,bronze):
    m=Mesh()
    # Closed ergonomic ash ring. Its back arc is embedded against the two
    # separate saddle pieces; the finger opening never crosses the hopper.
    yc,zc=-80.50,68.93
    angles=[i*math.tau/156 for i in range(156)]
    B=[]
    for x,u,v,k in ((6.83,17.58,24.61,-.61),(7.08,18.56,25.42,-.67),(7.42,28.90,33.22,-.27),
                   (6.22,32.74,36.12,0.),(0.,33.85,37.15,.162),(-6.22,32.74,36.12,0.),
                   (-7.42,28.90,33.22,-.27),(-7.08,18.56,25.42,-.67),(-6.83,17.58,24.61,-.61)):
        B.append([(x*(.97+.052*math.sin(t)),yc+.75*u*math.cos(t)+k*math.sin(t),
                   zc+v*math.sin(t)+2.13*math.cos(t)) for t in angles])
    m.add(B,close=True)
    m.put("Handle | curved ash loop for steady second-hand grip",wood,
          lambda _,x,y,z,p,me:(.52+21.4*x+5.4*y,.49+6.4*z))
    m=Mesh()
    for z in (48.5,88.7):
        L=[]
        for yy,w,h in ((-61.89,7.41,5.14),(-60.47,8.62,6.47),(-57.32,8.44,6.45),(-54.03,7.07,5.49),
                       (-53.51,6.53,4.96)):
            L.append([(w*math.cos(t),yy,z+h*math.sin(t)) for t in (i*math.tau/100 for i in range(100))])
        m.add(L)
    m.put("Anchors | two bronze saddles between body and ash handle",bronze)

def product(root,out):
    steel,wood,bronze,clay=pbr(root,out)
    hopper(clay,steel);rimwork(steel,bronze);woven(steel)
    shaft(steel);beaters(steel);crank(steel,wood);carry(wood,bronze)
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
    print("H169 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and ash maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual brushed ribbon steel and ash microtexture inputs")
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
def coordinate_bounds(ob):
    return [tuple((ob.matrix_world@v.co)*1000.) for v in ob.data.vertices]

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        expected={"Hopper":-4,"Axle":2,"Crank":2,"Knob":2,"Warp":2*(2*GRID+1),
                  "Weft":2*(2*GRID+1),"Anchors":4}.get(k,0)
        n={"Warp":2*GRID+1,"Weft":2*GRID+1,"Bushings":2,"Anchors":2,"Beaters":2}.get(k,1)
        check(s["euler"]==expected and s["bodies"]==n,
              f"{k} unexpected closed mesh topology {s['euler']} / {s['bodies']}")
    P,B,E,Wa,We,A,R,C,K,H=[D[k][0] for k in
        ("Hopper","Bushings","ScreenSeat","Warp","Weft","Axle","Beaters","Crank","Knob","Handle")]
    check(clear(P,(.13,2.17,3.),(0,0,1),117.),"Open fill mouth and open delivery end are genuine")
    check(clear(P,(-62.,.14,AXLE+.16),(1,0,0),124.),"Both opposed hopper ports align all the way across")
    fit_r=[];bearing_r=[]
    for x in (-54.87,-52.52,52.63,54.86):
        for j in range(16):
            ang=j*math.tau/16+.119
            ray=(0,math.cos(ang),math.sin(ang))
            b=hit(B,x,0.,AXLE,ray)
            a=hit(A,x,0.,AXLE,ray)
            check(3.064<b<3.069 and 2.907<a<2.912 and b-a>.152,"Actual two bushing bores clear solid journal")
            fit_r.append(b-a)
            bearing_r.append(b)
    # Actual tight fitting bore seat is larger than the bronze press-in shank,
    # measured in the middle of each constant-radius wall.
    shellhole=[]
    for x in (-53.27,53.27):
        for t in ((0.,1.,0.),(0.,0.,1.),(0.,-1.,0.),(0.,0.,-1.)):
            r=hit(P,x,0.,AXLE,t)
            check(4.65<r<4.80,"Bored ports accept bronze flanged parts")
            shellhole.append(r)
    cap=0.
    for z in (23.7+(j+.5)*87.30/56 for j in range(56)):
        r=hit(P,0.,0.,z,(0,1,0))
        cap+=math.pi*r*r*87.30/56/1000.
    check(735.<cap<810.,"Actual diameter/volume of flared dry chamber above the screen")
    check(clear(E,(.13,-.27,14.),(0,0,1),11.),"Annular mesh seat has no plugged centre")
    see=[]
    for i,j in ((-18,8),(-11,-6),(-3,21),(0,0),(0,1),(1,0),(3,11),(9,-13),(18,3),(24,-12)):
        x,y=i*PITCH,j*PITCH
        va=26.-hit(Wa,x,y,26.,(0,0,-1))
        ve=26.-hit(We,x,y,26.,(0,0,-1))
        wa,wb=(va,ve) if (i+j)%2 else (ve,va)
        check(.475<wa-wb<.540,"Real alternating weave at each exact crossing")
        see.append(wa-wb)
        for u,v in ((.29,.29),(.29,.71),(.71,.29),(.71,.71),(.5,.5)):
            a=(x+u*PITCH,y+v*PITCH,13.)
            check(clear(Wa,a,(0,0,1),14.) and clear(We,a,(0,0,1),14.),
                  "Flour passage is physically open, not an alpha map")
    rotor=coordinate_bounds(part(sc,"Beaters"))
    screen=coordinate_bounds(part(sc,"Warp"))+coordinate_bounds(part(sc,"Weft"))
    radius=max(math.hypot(y,z-AXLE) for x,y,z in rotor)
    allowance=AXLE-radius-max(z for x,y,z in screen)
    check(.64<allowance<2.8,"Unobstructed full rotor sweep conservatively above all mesh filaments")
    check(max(abs(x) for x,y,z in rotor)<49.6 and
          max(math.hypot(x,math.hypot(y,z-AXLE)) for x,y,z in rotor)<49.6,
          "Agitator sweep stays inside hopper wall throughout complete turns")
    for role in ("Axle","Beaters","Crank","Knob"):
        x,y,z=part(sc,role).matrix_world.translation
        check(abs(x)*1000.<.004 and abs(y)*1000.<.004 and abs(z*1000.-AXLE)<.004,
              "Aligned independent editable pivots: "+role)
    crank=D["Crank"][1]["lo_mm"][0]-D["Hopper"][1]["hi_mm"][0]
    check(crank>4.47,"Actuation link sweeps completely outside hopper wall")
    y0,z0=GRAB
    h=66.+hit(K,66.,y0,z0,(1,0,0))
    t=105.-hit(C,105.,y0,z0,(-1,0,0))
    gap=hit(K,77.68,y0,z0,(0.,1.,0.))-hit(C,77.68,y0,z0,(0.,1.,0.))
    check(3.86<h-t<3.92 and .44<gap<.48,"Deep bored knob fits the visible crank stub")
    check(clear(H,(-11.,-76.,68.5),(1,0,0),22.) and hit(H,0.,-76.,68.5,(0,0,1))>23.6,
          "Actual open ash carry grip can be grasped")
    check(D["Handle"][1]["hi_mm"][1]<-55.0,"Ash grip stays out of the food chamber")
    return dict(chamber_geometric_ml=round(cap,3),actual_pair_bore_mm=round(2*min(bearing_r),5),
                radial_journal_clearance_mm=round(min(fit_r),5),port_min_diameter_mm=round(2*min(shellhole),5),
                wire_count=[D["Warp"][1]["bodies"],D["Weft"][1]["bodies"]],qualified_air_paths=len(see)*5,
                crossing_height_difference_mm=[round(min(see),5),round(max(see),5)],
                safe_rotor_to_mesh_minimum_mm=round(allowance,5),crank_outside_body_mm=round(crank,5),
                knob_end_play_mm=round(h-t,5),knob_radial_play_mm=round(gap,5),
                parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.016,-.030,.059),(.187,-.251,.179),.288),
    "detail":((.006,-.012,.061),(.044,-.056,.360),.228),
    "use":((.012,-.022,.110),(.153,-.217,.121),.355),
}

def receiving_bowl(mat):
    m=Mesh()
    S=((.12,0.),(.12,34.1),(1.18,36.7),(3.96,37.3),(6.42,38.6),
       (11.76,48.6),(20.76,58.6),(33.4,68.35),(49.17,76.7),(58.24,79.01),
       (62.69,79.38),(64.28,78.54),(65.14,77.77),(65.06,76.33),(64.48,75.32),
       (61.69,74.88),(57.78,74.27),(49.80,71.48),(39.08,65.07),(30.25,58.53),
       (22.98,49.62),(16.40,39.12),(13.73,32.13),(12.69,20.19),(12.59,0.))
    m.add([ring_z(z,r,n=168) for z,r in S])
    m.put("TMP sage earthenware mixing bowl",mat)

def flour_mesh(m,mat):
    m.put("TMP morning flour falling from woven screen",mat)

def food_stage():
    bowl=plain("TMP muted moss porcelain",(.153,.205,.123),.49)
    white=plain("TMP pale warm flour powder",(.689,.606,.472),.92)
    receiving_bowl(bowl)
    # A small physical pile, with a rough oval top, and a sparse airstream
    # visible in the gap between outlet and bowl. Neither belongs to the asset.
    mound=Mesh()
    rows=[]
    for z,r in ((12.57,0.),(12.5,20.9),(12.94,23.17),(14.38,22.88),(17.25,19.68),
                (20.66,16.13),(22.03,12.10),(24.76,9.92),(26.58,7.39),(27.48,4.29),(27.96,0.)):
        if not r:rows.append([(1.11,-5.0,z)]);continue
        P=[]
        for t in (i*math.tau/108 for i in range(108)):
            rr=r*(1.+.05*math.cos(4.3*t)+.06*math.sin(6.1*t))
            P.append((1.11+rr*math.cos(t),-5.0+.84*rr*math.sin(t),z+.55*math.sin(3.9*t)+.41*math.cos(9.1*t)))
        rows.append(P)
    mound.add(rows);mound.put("TMP loose mound of sifted flour",white)
    m=Mesh()
    for j in range(269):
        u=(j*.61803398875)%1.
        v=(j*.41421356237+.109)%1.
        s=(j*.73205080757+.263)%1.
        a=math.tau*v
        z=56.5+28.9*u
        rr=(7.6+15.55*math.sqrt(s))*(.86+.23*u)
        x=rr*math.cos(a)+.33*j%2.
        y=rr*math.sin(a)*(0.79+.22*v)
        r=.14+.26*((j*.2357111317+.33)%1.)**1.31
        m.add([[ (x+r*a*math.cos(t),y+.81*r*a*math.sin(t),z+r*d) for t in (k*math.tau/8 for k in range(8)) ]
               if a else [(x,y,z+r*d)] for a,d in ((0.,-1.83),(.643,-.75),(1.,.06),(.674,.90),(0.,1.53))])
    flour_mesh(m,white)

def stage_pose(sc,view):
    if view!="use":
        return
    T=Matrix.Translation((0.,0.,.0865))
    for k in ROLES:
        o=part(sc,k)
        o.matrix_world=(T@o.matrix_world@Matrix.Rotation(math.radians(37.5),4,"X")
                        if k in ("Axle","Beaters","Crank","Knob") else T@o.matrix_world)
    food_stage()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h169-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H169 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00008
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary midnight olive-grey counter",(.081,.078,.063),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.179,-.163,.301),28.6,.246,.163,(1,.941,.866)),
        ((.208,.143,.292),20.2,.178,.134,(.902,.948,1)),
        ((.221,-.078,.166),8.7,.129,.168,(1,.961,.910))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.013,-.018,.063))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.00
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h169-render-",dir=out) as tmpdir:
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
    print("H169 PNG SAVED",dest,flush=True)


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


# END H169 RECIPE
