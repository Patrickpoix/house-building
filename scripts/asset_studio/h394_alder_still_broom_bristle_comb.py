"""H394 | 'Alder Still': standalone broom-bristle cleaning comb.
Broad hand tool with eleven shallow-curved, fixed blunt teeth,
generous open slots and a separate oiled grip with a real hanging eye.
Intended to depict stripping fibers from a broom head, not combing
people/pets, clearing pipes, sweeping floors, or collecting dirt.
Temporary broom-head/fiber witnesses are not exported.
Category evidence (shape designs are original):
https://www.3m.com.hk/3M/en_HK/p/d/v100621017/
https://www.oxouk.com/products/upright-sweep-set/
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

ASSET="H394"
MATS=("H394 warm bronze bristle rake","H394 oiled clear alder wood","H394 leaf green wet-grip liner")
ROLES=("Comb","Handle","Pads","Pins")
PITCH=10.6
N=144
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
    swamp=.55*np.sin(t*(4.52*x-2.11*y))+.29*np.cos(t*(11.75*x+9.11*y))
    grain=.56*np.sin(t*(42.53*x+2.33*y+.32*swamp))+.29*np.cos(t*(122.2*x-8.35*y+.72*swamp))
    metal=.53*np.cos(t*(143.11*y+9.35*x+.27*swamp))+.27*np.sin(t*(321.47*y+4.21*x))
    rubber=.68*np.sin(t*(149.1*x+285.3*y))+.27*np.cos(t*(275.2*x-137.5*y))
    def mk(i,k,r,h,density,mtl=0.):
        g=material(out,MATS[i],np.array(k,dtype=np.float32)*(1.+density[...,None]),r,h,38.)
        sh=g.node_tree.nodes["Principled BSDF"]
        sh.inputs["Metallic"].default_value=mtl
        sh.inputs["Coat Weight"].default_value=.137
        return g
    wood=mk(1,(.382,.199,.102),.431+.059*grain+.041*swamp,.0098*(.66*grain+.24*swamp),.18*swamp+.147*grain)
    bronze=mk(0,(.438,.319,.212),.318+.076*metal+.045*swamp,.0094*(.87*metal+.12*swamp),.118*metal+.04*swamp,.84)
    soft=mk(2,(.103,.208,.144),.538+.05*rubber+.03*swamp,.0076*(.75*rubber+.2*swamp),.089*swamp+.076*rubber)
    return bronze,wood,soft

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
        uv=me.uv_layers.new(name="Raked structural satin and inset contact grain")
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
            if not role.startswith("Comb |"):
                bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.normal_update()
            if role.startswith(("Comb |","Handle |","Pads |","Pins |")):
                check(b.calc_volume(signed=True)>0,role+" requires outward product winding")
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

def polar(x,y,z,rx,ry,n=N,w=0.,p=1.):
    if not rx:return [(x,y,z)]
    def ring(a):
        c=math.cos(a);d=math.sin(a);b=1.+w*math.cos(22.*a)
        return x+rx*b*math.copysign(abs(c)**p,c),y+ry*b*math.copysign(abs(d)**p,d),z
    return [ring(k*math.tau/n) for k in range(n)]

def ear(P):
    # Actual concave section capping. No export-dependent fan triangulation.
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    ids=list(range(len(P)));Q=[]
    while len(ids)>3:
        for j,c in enumerate(ids):
            a,b=ids[j-1],ids[(j+1)%len(ids)]
            s,t,u=P[a],P[c],P[b]
            if cross(s,t,u)<1.e-9:continue
            if any(cross(s,t,P[k])>-1.e-9 and cross(t,u,P[k])>-1.e-9 and cross(u,s,P[k])>-1.e-9
                   for k in ids if k not in (a,b,c)):continue
            Q.append((a,c,b));ids.pop(j);break
        else:raise RuntimeError("Could not triangulate solid lip")
    Q.append(tuple(ids))
    return Q

def comb_outline():
    # Root, long side walls and bulbous edges are one integral planar
    # structural outline. Raised round teeth are not separate spikes.
    p=[(-61.3,-14.2),(-61.5,-5.8),(-60.6,2.3),(-58.66,7.8),(-55.2,11.76),(-50.4,13.65),
      (-43.8,15.08),(-33.6,17.77),(-23.2,20.53),(-17.13,23.11),(-14.,28.01),(-12.9,33.1),
      (-11.87,42.62),(-9.3,48.03),(-5.2,49.98),(0.,50.59),(5.2,49.98),(9.3,48.03),(11.87,42.62),
      (12.9,33.1),(14.,28.01),(17.13,23.11),(23.2,20.53),(33.6,17.77),(43.8,15.08),
      (50.4,13.65),(55.2,11.76),(58.66,7.8),(60.6,2.3),(61.5,-5.8),(61.3,-14.2),
      (60.58,-20.9),(59.49,-25.34),(58.61,-26.58)]
    for i in range(5,-6,-1):
        x=i*PITCH
        length=1.12*(i/5.)**2
        outline=((5.12,-25.63),(4.26,-25.81),(3.74,-26.51),(3.38,-28.31),(3.14,-31.43),
           (2.87,-38.12),(2.59,-45.89),(2.39,-51.78),(2.42,-55.45),(2.42,-58.89),
           (2.08,-60.2),(1.43,-61.12),(.73,-61.58),(0.,-61.77),(-.72,-61.59),
           (-1.47,-61.15),(-2.12,-60.22),(-2.43,-58.93),(-2.42,-55.49),
           (-2.38,-51.79),(-2.59,-45.91),(-2.87,-38.14),(-3.13,-31.45),
           (-3.38,-28.31),(-3.74,-26.5),(-4.27,-25.81),(-5.13,-25.62))
        p.extend([(x+a,b+length) for a,b in outline])
    p.extend(((-58.61,-26.58),(-59.49,-25.34),(-60.58,-20.9)))
    return p[::-1]

def same_shape(p,u):
    # The small inward offset gives rounded edges without stealing
    # material from even the inner corners of the comb slots.
    S=[]
    for j,(x,y) in enumerate(p):
        a,b=p[j-1];c,d=p[(j+1)%len(p)]
        la=math.hypot(x-a,y-b);lb=math.hypot(c-x,d-y)
        n=(-(y-b)/la,(x-a)/la);m=(-(d-y)/lb,(c-x)/lb)
        q=n[0]+m[0];r=n[1]+m[1]
        f=u/max(.82,(q*n[0]+r*n[1]))
        S.append((x+f*q,y+f*r))
    return S

def sweep_z(x,y):
    # A locally elevated rake head useful for interpreting real passages.
    a=max(0.,min(1.,(-y-24.7)/37.3))
    b=a*a*(3.-2.*a)
    w=max(0.,min(1.,(y-15.)/32.))
    return 4.32+5.42*b+.00034*x*x+2.11*w, 4.44-.7*b-.23*w

def comb():
    P=comb_outline()
    m=Mesh()
    C=ear(same_shape(P,.47))
    rows=[]
    for inset,side in ((.47,-1.),(.26,-.978),(.08,-.866),(0.,-.685),
                        (0.,.685),(.08,.866),(.26,.978),(.47,1.)):
        Q=[]
        for x,y in same_shape(P,inset):
            center,th=sweep_z(x,y)
            Q.append((x,y,center+.5*side*th))
        rows.append(m.loop(Q))
    for a,b in zip(rows,rows[1:]):m.join(a,b)
    for row,rev in ((rows[0],True),(rows[-1],False)):
        for t in C:
            m.flat.add(len(m.f))
            m.f.append(tuple(row[i] for i in (t[::-1] if rev else t)))
    return m

def grip():
    m=Mesh()
    def run(z,b,xr,yr,kind,offset=0.):
        def F(j):
            a=math.tau*j/N
            c=math.cos(a);s=math.sin(a);q=1.+.045*math.sin(2.*a+.4)
            return (xr*c*q,b+yr*s,z+(.35*c*c+offset)*kind)
        return [F(j) for j in range(N)]
    R=[]
    for z,b,xr,yr,kind,off in (
        (5.96,68.6,13.36,50.83,.85,-.065),(6.24,68.63,14.07,52.23,.85,-.055),
        (7.23,68.65,15.69,53.44,.91,.042),(9.44,68.67,17.33,55.10,.94,.063),
        (13.22,68.72,18.47,55.48,1.,.064),(17.13,68.76,18.63,55.37,1.,.071),
        (21.69,69.62,17.79,53.57,1.,.058),(24.58,68.94,15.89,50.21,.93,.05),
        (26.03,67.79,13.09,47.99,.7,.02),(26.03,99.7,8.12,12.43,.5,.012),
        (25.22,99.77,6.83,11.38,.37,.01),(24.14,99.9,6.21,10.73,.1,0.),
        (9.19,99.83,6.09,10.22,.1,0.),(7.31,99.79,6.63,10.66,.3,.01),
        (6.09,99.7,7.81,12.19,.74,.012)):
        R.append(run(z,b,xr,yr,kind,off))
    m.add(R,True)
    return m

def pads():
    m=Mesh()
    for x in (-9.3,9.3):
        m.add([polar(x,68.1,z,rx,ry,96,p=.70) for z,rx,ry in (
               (24.67,0.,0.),(24.69,2.59,18.49),(24.94,3.47,20.25),(25.6,4.21,21.71),
               (26.34,4.36,22.59),(26.8,4.08,22.05),(27.24,3.45,21.38),
               (27.53,2.62,19.77),(27.62,0.,0.))])
    return m

def pins():
    m=Mesh()
    for y,z in ((27.7,26.17),(39.82,26.16)):
        m.add([polar(0.,y,z+d,r,r,80) for d,r in (
            (-.66,0.),(-.65,2.41),(-.43,3.22),(.01,3.51),(.46,3.38),
            (.79,3.02),(.92,2.54),(.94,0.))])
    return m

def product(root,out):
    s,w,p=pbr(root,out)
    for k,g,m,t in (
        ("Comb",comb(),s,"continuous swept wide bristle scraper with eleven blunt fingers"),
        ("Handle",grip(),w,"solid oiled alder handle with separate open hanging eye"),
        ("Pads",pads(),p,"two formed quiet pinch surfaces separated by the center spine"),
        ("Pins",pins(),s,"two rounded furniture-grade attachment accents"),
    ):
        g.put(k+" | "+t,m,lambda _,x,y,z,a,v:(.52+x*6.18+z*1.13,.51+y*5.27+z*1.81))

def demo_head():
    m=Mesh();R=[]
    for z,b,rx,ry in ((77.49,-64.1,0.,0.),(77.49,-64.1,65.91,15.81),
          (79.06,-64.1,69.12,17.93),(82.89,-63.78,71.45,18.22),(86.64,-63.61,71.88,17.94),
          (90.05,-63.17,70.51,17.71),(94.29,-62.8,66.91,16.06),(95.94,-61.7,64.14,14.87),
          (96.47,-60.38,0.,0.)):
        R.append(polar(0.,b,z,rx,ry,144,p=.74))
    m.add(R)
    return m

def demoshaft():
    m=Mesh()
    m.add([polar(0.,-61.5-.16*d,94.1+d,r,r,112) for d,r in (
       (0.,0.),(.0,7.21),(2.87,9.94),(8.49,11.84),(18.9,10.98),(26.11,10.39),
       (37.69,10.12),(57.41,10.59),(68.37,10.67),(72.08,10.13),(73.22,0.))])
    return m

def bristles():
    m=Mesh()
    for j in range(22):
        i=j-11
        for n in range(21):
            if 1<=j<=10:
                x=(j-5.5)*PITCH
                y=-37.2
            else:
                ii=j if j<1 else j-11
                x=(ii-4.75)*PITCH*.99
                y=-68.86
            p=n*2.3999632
            q=1.25*math.sqrt((n+.2)/21)
            x+=q*math.cos(p);y+=q*math.sin(p)
            R=[]
            for k in range(14):
                t=(k/13.)**1.42
                z=4.28+75.26*t+.68*math.sin(p+.13*j)
                a=x+(.1*math.cos(j*.84+n*.91)+.041*j)*t+.23*math.sin(1.17*j+.71*p)*(1.-t)*(1.-t)
                b=y+(-64.61-y)*(t**1.64)+.13*math.cos(p+.737*j)
                rh=.24-.09*(1.-t)**2
                R.append(polar(a,b,z,rh,rh,7))
            m.add(R)
    return m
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
    print("H394 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K bronze, alder, and palm-grip materials")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:3]]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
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
    A={k:surface(part(sc,k)) for k in ROLES}
    P={k:v for k,(_,v) in A.items()}
    for k,p in P.items():
        n=2 if k in ("Pads","Pins") else 1
        e={"Pads":4,"Pins":4,"Handle":0}.get(k,2)
        check((p["bodies"],p["euler"])==(n,e),k+" intentional closed geometry")
    H,W,D,S=(A[k][0] for k in ROLES)
    up=(0.,0.,1.);down=(0.,0.,-1.);right=(1.,0.,0.);left=(-1.,0.,0.)
    slots=[];tall=[];tip=[];eye=[];front=[]
    for j in range(-5,6):
        x=j*PITCH
        for y in (-57.18,-53.01,-44.29,-35.31,-30.39):
            z=20.-hit(H,x,y,20.,down)
            under=1.9+hit(H,x,y,1.9,up)
            check(3.65<z-under<4.46,f"Rounded actual continuous tooth centre thickness {z-under:.5f}")
            tall.append(z-under)
        h=-66.72+hit(H,x,-66.72,sweep_z(x,-60.3)[0],(0.,1.,0.))
        check(-62.03<h<-60.24,"Every tooth has a real rounded tip on the scoop front")
        tip.append(h)
    for j in range(-5,5):
        x=(j+.5)*PITCH
        for y in (-53.01,-44.29,-36.31,-31.03,-28.44):
            z=sweep_z(x,y)[0]
            if y>-31.1:check(clear(H,(x,y,1.9),up,16.0),"Open coarse working slot between two rooted cleaning teeth")
            r=hit(H,x,y,z,right)+hit(H,x,y,z,left)
            check(3.65<r<5.95,f"Actual brush bundle clearance {r:.5f}")
            slots.append(r)
            if y<-32:
                for a in (-1.39,-.69,.01,.73,1.33):
                    check(clear(H,(x+a,y,1.9),up,16.0),"Contact-free open path for temporary coarse bristle fit")
                    front.append(a)
    for j in range(48):
        a=j*math.tau/48.+.037
        for r in (0.6,1.6,3.36,4.92):
            x=r*math.cos(a);y=100.09+r*math.sin(a)
            check(clear(W,(x,y,5.3),up,22.5),"Actual through hanger opening")
            eye.append(r)
    for x,y in ((-9.3,61.4),(9.3,61.4),(-9.3,75.35),(9.3,75.35)):
        u=31.-hit(D,x,y,31.,down)
        w=31.-hit(W,x,y,31.,down)
        check(1.2<u-w<2.2,f"Two quiet pads protrude visibly above the molded alder palm {u-w:.5f}")
    for y in (27.7,39.82):
        w=30.-hit(W,0.,y,30.,down)
        u=30.-hit(S,0.,y,30.,down)
        check(.17<u-w<1.6,f"Rounded attachment hardware remains visible {u-w:.5f}")
    return dict(parts=P,bristle_clearances_mm=[round(min(slots),6),round(max(slots),6)],
       fixed_tooth_center_thickness_mm=[round(min(tall),6),round(max(tall),6)],
       physically_open_bristle_route_rays=len(front),tooth_tip_y_bounds_mm=[round(min(tip),6),round(max(tip),6)],
       hanger_pass_rays=len(eye),geometric_not_scraping_efficacy_rating=True)

SHOTS={
    "hero":((.000,.026,.012),(.208,-.300,.248),.247),
    "detail":((-.006,-.044,.011),(.117,-.184,.151),.156),
    "use":((.002,.006,.066),(.229,-.284,.174),.325),
}

def stage_pose(sc,view):
    if view!="use":return
    ash=plain("TMP oat broom-head witness wood",(.334,.220,.123),.489)
    fibre=plain("TMP tampico fiber witness only",(.198,.136,.078),.670)
    demo_head().put("TMP broom-head demonstration",ash)
    demoshaft().put("TMP short masked broom shaft demonstration",ash)
    bristles().put("TMP bristle bundles passed between tooth gaps",fibre)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"fit":fit(sc)}
    if record:
        write_new(out/f"h394-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H394 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    # The dry molded comb bottom is 2.111 mm above its modeling origin.
    table=.00209
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.081,.079,.069),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.201,-.242,.226),54.22,.237,.142,(1,.935,.861)),
        ((.266,.218,.241),66.24,.238,.188,(.903,.953,1)),
        ((.171,-.197,.113),23.15,.209,.172,(1,.957,.912))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.001,-.012,.043) if view=="use" else (.008,-.011,.016))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-.98
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h394-render-",dir=out) as tmpdir:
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
    print("H394 PNG SAVED",dest,flush=True)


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


# END H394 RECIPE
