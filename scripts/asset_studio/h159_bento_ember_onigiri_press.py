"""H159 | "Bento Ember": hand-pressed, rounded triangle onigiri mold.
A tapered moulded open casing, removable solid ejector base, pressure
stamp with a cherry grip, and real low-contact relief. Props and
exploded positions are staged only. Not a volume or food-contact certification.
Functional precedents: https://www.taiwanlotus.com.tw/en/product_1102061.html
https://tikusan.net/products/tikusan-onigiri-mold-musubi-maker-japanese-rice-ball-press-with-lid-bpa-free-made-in-japan-kanto-style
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

ASSET="H159"
NA=24
NS=24
RS=3*(NA+NS)
ZBOTTOM=8.7
ZPRESS=37.7
RACE=((1.41,32.5,5.87),(2.04,32.54,5.68),(5.57,32.55,5.68),(5.98,32.55,5.94),
      (6.22,32.55,6.89),(7.19,32.59,7.02),(8.7,32.64,7.08),(17.6,33.12,7.38),
      (29.4,33.9,7.82),(40.31,34.32,8.27),(42.77,34.55,8.37),(43.37,34.64,8.57))
ROLES=("Housing","Ejector","Stamp","Palm","Stops")
MATS=("H159 cinnamon matte housing","H159 oat stone matte press plate",
      "H159 olive ejector polymer","H159 cherry palm button","H159 dark cork feet")
C={"Stops":3}
E={"Housing":0,"Stops":6}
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
    cloud=.52*np.cos(t*(4.22*x-4.63*y))+.31*np.sin(t*(8.1*x+9.72*y))
    dust=.52*np.cos(t*(178*x+217*y))+.34*np.sin(t*(319*x-455*y))
    p=(.5+.5*np.sin(t*(192*x+279*y+.26*cloud)))**11
    fiber=.57*np.sin(t*(37.7*x+3.21*y+.41*cloud))+.27*np.cos(t*(78.65*x+5.35*y))
    grain=(.5+.5*np.sin(t*(172.9*x+25.6*y+.33*fiber)))**13
    def resin(i,rgb,rough,outscale):
        return material(out,MATS[i],np.array(rgb,dtype=np.float32)*
               (1+(.058*cloud+.046*dust-.032*p)[...,None]),rough+.033*cloud+.032*p,
               .010*(.51*dust-.25*p+.12*cloud),outscale)
    red=resin(0,(.429,.136,.088),.456,95.)
    oat=resin(1,(.607,.451,.308),.43,90.)
    olive=resin(2,(.151,.173,.078),.475,91.)
    wood=material(out,MATS[3],np.array((.367,.153,.067),dtype=np.float32)*
                  (1+(.167*cloud+.158*fiber-.105*grain+.025*dust)[...,None]),
                  .461+.038*fiber+.044*grain,.013*(.49*fiber-.25*grain+.14*dust),83.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    cork=plain(MATS[4],(.062,.041,.026),.744)
    return red,oat,olive,wood,cork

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
        uv=me.uv_layers.new(name="Mold and cherry grain charts")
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





def triangle(c,r,z,scale=1.):
    if not r:return [(0.,0.,z)]
    Q=[]
    for i in range(3):
        a=math.pi/2+i*math.tau/3
        b=a+math.tau/3
        u,v=c*math.cos(a),c*math.sin(a)
        for k in range(NA):
            t=a-math.pi/3+k*math.tau/3/NA
            Q.append((scale*(u+r*math.cos(t)),scale*(v+r*math.sin(t)),z))
        t=a+math.pi/3
        x,y=u+r*math.cos(t),v+r*math.sin(t)
        X,Y=c*math.cos(b)+r*math.cos(t),c*math.sin(b)+r*math.sin(t)
        Q.extend((scale*(x+(X-x)*k/NS),scale*(y+(Y-y)*k/NS),z) for k in range(NS))
    return Q

def section(P,z):
    for (a,c0,r0),(b,c1,r1) in zip(P,P[1:]):
        if a<=z<=b and b>a:
            f=(z-a)/(b-a)
            return c0+(c1-c0)*f,r0+(r1-r0)*f
    return P[0 if z<P[0][0] else -1][1:]

def roundz(z,r,n=96,x=0.,y=0.,h=1.):
    return [(x+r*math.cos(t),y+r*h*math.sin(t),z) for t in (math.tau*i/n for i in range(n))] if r else [(x,y,z)]

def relief(x,y):
    # Actual discrete low-contact pockets, not baked dots. Lattice near the rim fades out.
    step=4.50
    r=round(y/(.8660254*step))
    py=(.8660254*step)*r
    off=(r%2)*.5*step
    px=round((x-off)/step)*step+off
    d=math.hypot(x-px,y-py)
    return .27*(.5+.5*math.cos(math.pi*d/1.68)) if d<1.68 else 0.

def quilt(c,r,z,sign):
    Q=[]
    for k in range(1,47):
        a=k/46.
        Q.append([(x,y,z+sign*relief(x,y)*(1-max(0.,(a-.86)/.14))**2) for x,y,z in triangle(c,r,z,a)])
    return [[(0.,0.,z+sign*relief(0,0))]]+Q

def housing(red):
    m=Mesh()
    outer=((1.41,36.2,8.83),(1.72,37.31,9.65),(2.46,37.51,10.0),(4.17,37.83,10.3),
           (6.49,37.63,10.39),(8.00,37.12,10.06),(11.14,36.88,9.56),(18.3,36.81,9.51),
           (28.5,36.93,9.82),(34.3,37.28,10.12),(37.62,37.83,10.55),(39.97,38.14,10.87),
           (41.63,38.19,10.92),(42.99,37.73,10.51),(43.64,37.29,10.06),(43.72,36.43,9.56),
           (43.66,35.27,8.84))
    m.add([triangle(c,r,z) for z,c,r in outer+tuple(reversed(RACE))],close=True)
    return m.put("Housing | rounded, tapered, true through-mold",red,
                 lambda _,x,y,z,p,me:(.51+x*8.3+.14*z,.5+y*7.6+z*.9))

def ejector(olive):
    m=Mesh()
    P=[triangle(c,r,z) for z,c,r in ((2.65,0.,0.),(2.65,.8,12.59),(3.16,1.23,13.5),(3.5,17.62,9.28),
       (4.44,31.35,5.14),(5.77,32.51,5.53),(5.98,32.51,5.891),(6.22,32.51,6.35),
       (6.42,32.51,6.48),(8.35,32.51,6.48),(8.55,32.49,6.41),(ZBOTTOM,32.47,6.30))]
    m.add(P[:-1]+list(reversed(quilt(32.47,6.30,ZBOTTOM,-1.))))
    m.put("Ejector | olive lift-out base plate with shallow anti-stick pockets",olive)

def press(oat,wood):
    # Stamp's working lower face relief opens downward. Shoulder beyond
    # the triangular rim is a positive stop, not a second forming ring.
    m=Mesh()
    P=quilt(33.74,7.57,ZPRESS,1.)
    P.extend(triangle(c,r,z) for z,c,r in ((37.89,33.83,7.67),(38.33,33.89,7.71),(42.72,33.9,7.70),
            (43.34,33.94,7.72),(43.75,34.16,8.11),(43.75,36.25,9.45),(43.93,36.61,9.53),
            (44.35,36.72,9.55),(45.73,36.59,9.31),(46.83,35.81,8.60),(47.20,33.13,7.87)))
    P.extend(roundz(z,r,n=RS,x=0,y=1.7,h=.89) for z,r in ((47.41,14.17),(48.01,11.99),
            (49.20,11.82),(49.57,10.83),(49.57,0.)))
    m.add(P);m.put("Stamp | removable press lid with stop rim and true underside release texture",oat)
    m=Mesh()
    m.add([roundz(z,r,x=0,y=1.7,h=.83) for z,r in ((49.32,0.),(49.32,10.35),(50.16,13.07),
       (52.36,14.48),(55.54,15.23),(57.81,14.96),(59.83,12.87),(60.96,8.49),(61.4,0.))])
    m.put("Palm | rounded cherry thumb rest",wood,lambda _,x,y,z,p,me:(.47+y*19.4+z*.8,.52+x*12.))

def feet(cork):
    m=Mesh()
    for i in range(3):
        t=math.pi/2+i*math.tau/3
        m.add([roundz(z,r,64,42.6*math.cos(t),42.6*math.sin(t)) for z,r in
             ((.17,3.42),(.48,3.79),(1.14,3.86),(1.59,3.49))])
    m.put("Stops | three slip-resistant base pads",cork)

def product(root,out):
    red,oat,olive,wood,cork=pbr(root,out)
    housing(red);ejector(olive);press(oat,wood);feet(cork)

def prism_area(c,r):
    return 3.*math.sqrt(3.)*.25*c*c+3.*math.sqrt(3.)*c*r+math.pi*r*r

def poly_volume(low,high,f):
    n=96
    z=tuple(low+(high-low)*j/n for j in range(n+1))
    v=[prism_area(*f(h)) for h in z]
    return (v[0]+v[-1]+4*sum(v[1:-1:2])+2*sum(v[2:-1:2]))*(high-low)/n/3000.

def body_rice(Coord=(0.,0.),D=0.):
    x,y=Coord
    m=Mesh()
    Q=[triangle(a,b,z+D) for z,a,b in ((8.86,0.,0.),(8.86,29.6,6.14),(9.26,31.25,6.43),
        (10.86,31.94,6.48),(15.3,32.02,6.53),(29.15,32.68,6.89),
        (35.17,33.08,7.15),(36.54,32.49,7.0),(37.04,31.69,6.71),
        (37.23,20.1,5.52),(37.4,0.,0.))]
    m.add([[(X+x,Y+y,z) for X,Y,z in q] for q in Q])
    return m

def add_grain(m,o,normal,t):
    X,Y,Z=o
    nx,ny,nz=normal
    ang=t*1.0
    if abs(nz)>.5:
        A=(math.cos(ang),math.sin(ang),0.);B=(-math.sin(ang),math.cos(ang),0.)
    else:
        base=(-ny,nx,0.)
        A=(base[0]*math.cos(ang),base[1]*math.cos(ang),math.sin(ang))
        B=(-base[0]*math.sin(ang),-base[1]*math.sin(ang),math.cos(ang))
    w=.77+.12*math.sin(t*7.1)
    d=1.76+.19*math.cos(t*11.7)
    P=[]
    for j in range(7):
        u=math.pi*j/6.
        a=d*math.cos(u)
        f=math.sin(u)**.89
        S=[]
        for k in range(12 if j not in (0,6) else 1):
            b=w*f*math.cos(math.tau*k/12)
            c=.61*f*math.sin(math.tau*k/12)*(1+.14*math.cos(t))
            S.append(tuple(v+aa*a+bb*b+cc*c for v,aa,bb,cc in zip(o,A,B,normal)))
        P.append(S)
    m.add(P)

def grain_rice(Coord,D):
    # Separate low-opacity-looking grains are actual micro geometry.
    m=Mesh();x,y=Coord
    for j in range(460):
        i=(j*79)%RS
        a=2.399963*j
        r=.91*math.sqrt((j+.5)/460.)
        u,v,_=triangle(31.69,6.71,0.,r)[i]
        z=36.94+.11*math.sin(j*1.7)
        add_grain(m,(x+u,y+v,z+D),(0.,0.,1.),a)
    for row,z in enumerate((10.9,13.15,15.84,18.33,20.78,23.33,25.76,28.53,31.05,33.63,35.25)):
        f=(z-10.86)/(35.17-10.86)
        Q=triangle(31.92+1.16*f,6.44+.70*f,z)
        for j in range(58):
            k=(2*j+2*row+int(8*math.sin(j*.134+row)))%RS
            u,v,_=Q[k]
            P=Q[(k+1)%RS];A=Q[k-1]
            du,dv=P[0]-A[0],P[1]-A[1]
            h=math.hypot(du,dv)
            add_grain(m,(x+u-.05*dv/h,y+v+.05*du/h,z+D+.46*math.sin(j*1.9+row)),
                      (dv/h,-du/h,0.),2.399963*(j+row*14.))
    return m

def nori(dark,coord,D):
    # Slight rippled thin seaweed wrap at the broad foot of the finished rice only.
    x,y=coord
    m=Mesh()
    qt=triangle(32.34,7.32,0.)
    sel=qt[43:108]
    Q=[]
    for z,r in ((9.14,1.),(11.34,1.011),(19.21,1.018),(22.03,1.011),(21.99,1.004),(11.3,1.004),(9.10,.994)):
        Q.append([(x+u*r,y+v*r,z+D+.17*math.sin(i*.78)) for i,(u,v,_) in enumerate(sel)])
    # Use longitudinal cross-section strips to retain the solid paper thickness.
    P=list(zip(*Q))
    m.add(P)
    m.put("TMP dusky nori fold on finished rice ball",dark)

def stage_pose(sc,view):
    if view=="hero":return
    for k in ("Stamp","Palm"):
        ob=part(sc,k)
        ob.location.x+=.097
        ob.location.y+=.019 if view=="use" else .006
        ob.location.z-=.0366
    if view=="detail":
        part(sc,"Ejector").location.z+=.018
    if view=="use":
        part(sc,"Ejector").location.z+=.018
        rice=plain("TMP warm off-white rice grains",(.749,.635,.440),.711)
        dark=plain("TMP dark nori",(.048,.074,.039),.673)
        for j,(o,d) in enumerate((((0.,0.),18.),((68.,-64.),-8.67))):
            body_rice(o,d).put("TMP coherent triangular rice core "+str(j),rice)
            g=grain_rice(o,d)
            g.put("TMP real rice grains "+str(j),rice)
            if j:nori(dark,o,d)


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
    print("H159 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve packed tint, roughness and normal 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual moulded polymers and cherry PBR inputs")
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
    P={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in P.items():
        check(s["euler"]==E.get(k,2) and s["bodies"]==C.get(k,1),"Real positive solid geometry "+k)
    H=P["Housing"][0]
    EJ=P["Ejector"][0]
    S=P["Stamp"][0]
    D=(0,0,-1);U=(0,0,1);N=(0,1,0);B=(0,-1,0)
    for a in (0.,math.tau/3,2*math.tau/3.):
        x=14.*math.cos(a);y=14.*math.sin(a)
        check(clear(H,(x,y,-1.5),U,69.),"Housing genuinely open at both ends")
    cavity=[]
    for z in (5.57,5.98,6.22,8.7,14.3,21.7,33.2,37.7,41.0,42.77):
        n=hit(H,0,0,z,N);s=hit(H,0,0,z,B)
        c=2*(n-s); r=n-c
        a,b=section(RACE,z)
        check(abs(c-a)<.018 and abs(r-b)<.016,"Draft and rounded triangular cavity retained")
        cavity.append((z,c,r))
    # Real clearance witnesses around a captured floor and matched upper pressing surface.
    seat=[]
    for t in (math.pi/2,math.pi/2+math.pi/3,math.pi/2+2*math.pi/3):
        D2=(math.cos(t),math.sin(t),0.)
        op=hit(H,0,0,5.98,D2);ep=hit(EJ,0,0,5.98,D2)
        lip=hit(H,0,0,5.57,D2)
        step=hit(EJ,0,0,6.42,D2)
        seat.append(op-ep)
        check(.035<op-ep<.12 and step-lip>.65,"Captured bottom press with genuine catch flange")
        n=hit(H,0,0,40.,D2)-hit(S,0,0,40.,D2)
        check(.58<n<1.20,"Fitted lid inserts without dragging on the real cavity")
    z0=52.-hit(EJ,0,0,52.,D)
    z1=52.-hit(EJ,2.25,0,52.,D)
    check(abs((z1-z0)-.27)<.026,"Actual rice contact dimples carried in both materials")
    h0=36.+hit(S,0,0,36.,U)
    h1=36.+hit(S,2.25,0,36.,U)
    check(abs((h0-h1)-.27)<.024,"True pressure-face pits, not bump-map only")
    for a in (0,1,2):
        t=math.pi/2+a*math.tau/3
        x=42.6*math.cos(t);y=42.6*math.sin(t)
        check(abs(hit(P["Stops"][0],x,y,-1.,U)-1.17)<.005,"Three base resting points are coplanar")
    V=poly_volume(ZBOTTOM,ZPRESS,lambda z:section(RACE,z))
    check(81.<V<100.,"Consistent single-serving pressed rice space")
    return dict(open_sided_housing=True,nominal_pressing_space_ml=round(V,3),press_height_mm=ZPRESS-ZBOTTOM,
                bottom_capture_clearance_mm=[round(min(seat),4),round(max(seat),4)],
                true_contact_pocket_depth_mm=[round(z1-z0,4),round(h0-h1,4)],cavity_cross_sections=cavity,
                components={k:s for k,(_,s) in P.items()})


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h159-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H159 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary roasted clay studio base",(.085,.064,.057),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.128,-.172,.203),15,.172,.115,(1,.951,.892)),
        ((.131,.117,.188),12.1,.121,.084,(.912,.951,1)),
        ((.103,-.114,.086),2.5,.093,.071,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.020,-.006,.027))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.001,.004,.030),(.111,-.124,.135),.158),
        "detail": ((.044,.009,.027),(.121,-.122,.165),.228),
        "use": ((.043,-.018,.024),(.111,-.131,.150),.248),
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
    with tempfile.TemporaryDirectory(prefix=".h159-render-",dir=out) as tmpdir:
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
    print("H159 PNG SAVED",dest,flush=True)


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


# END H159 RECIPE
