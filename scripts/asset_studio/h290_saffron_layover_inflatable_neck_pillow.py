"""H290 | 'Saffron Layover': inflatable travel neck pillow.
Original two-tone continuous horseshoe with a thin nape, fuller lobes,
a modeled hollow bladder and open fill throat, separate bore seat and
editable tethered cap. Geometric digital asset, not an ergonomic, air
retention, material, load or production specification.
First-party product-type references (no copied dimensions or branding):
https://seatosummit.com/products/aeros-premium-traveller-pillow
https://cabeau.com/products/air-tne
https://eaglecreek.com/products/exhale-neck-pillow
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

ASSET="H290"
ROLES=("Bladder","Seat","Cap","Hinge")
MATS=("H290 burned-apricot brushed microknit","H290 dark thyme lower cloth",
      "H290 baked-clay laminated selvage","H290 deep-cinnamon inner bladder",
      "H290 heather-plum polymer valve","H290 ivory glazed-soft cap")
N=120
K=96
TI,TJ=20,24
IA,IB,JA,JB=15,25,19,29
INNER=1.64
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
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None];t=math.tau
    cloud=.55*np.sin(t*(5*x+3*y))+.25*np.cos(t*(12*x-7*y))
    knit=np.sin(t*192*x)*np.sin(t*161*y)+.44*np.cos(t*172*x)*np.sin(t*171*y)
    silk=.46*np.cos(t*(261.5*y+7.4*x))+.31*np.sin(t*(291.7*x-6.8*y))
    peb=.56*np.sin(t*(184*x+257*y))+.31*np.cos(t*(305*x-127*y))
    bases=((.405,.149,.087),(.114,.192,.152),(.165,.052,.036),
           (.187,.072,.052),(.057,.041,.063),(.504,.357,.217))
    rough=(.647,.674,.524,.468,.388,.412)
    grain=(knit,knit,silk,peb,peb,peb)
    contrast=(.134,.126,.109,.072,.056,.065)
    height=(.009,.0095,.006,.0033,.0037,.0039)
    mats=[]
    for i,q in enumerate(bases):
        g=grain[i]
        H=np.array(q,dtype=np.float32)*(1.+(.085*cloud+contrast[i]*g)[...,None])
        m=material(out,MATS[i],H,rough[i]+.049*g+.027*cloud,height[i]*(g+.16*cloud),57.)
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value=(.055,.055,.10,.13,.19,.17)[i]
        if i<2:
            sh.inputs["Sheen Weight"].default_value=.18
            sh.inputs["Sheen Roughness"].default_value=.61
        mats.append(m)
    return mats

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set();self.labels=[];self.paint=0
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
            self.f.append(f);self.labels.append(self.paint)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring));self.labels.append(self.paint)
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        for mat in (M if isinstance(M,tuple) else (M,)):me.materials.append(mat)
        if isinstance(M,tuple):
            for p,i in zip(me.polygons,self.labels):p.material_index=i
        uv=me.uv_layers.new(name="H290 continuous panels and indexed fiber direction")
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
            b.normal_update()
            check(b.calc_volume(signed=True)>0,role+" requires outward product winding")
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def lat(i,j,wall):
    u=i/N;ph=math.tau*j/K
    th=math.radians(-54.+288.*u)
    c,s=math.cos(th),math.sin(th)
    w=max(0.,s)
    if i in (0,N):
        pad=-wall if i==N else wall
        tx,ty=-s,1.03*c
        return ((102.+1.7*s)*c+pad*tx,101.5*s+pad*ty,32.75+2.5*s)
    a=math.sqrt(1.-max(0.,1.-min(u,1.-u)/.145)**2)
    r=40.7-5.9*w*w+1.32*math.sin(3.2*th)+.62*math.sin(7.*th)
    dz=35.25-14.12*w*w+1.25*math.cos(3.*th)-.48*math.sin(8.*th)
    h=a*dz
    ripple=.60*math.sin(9.*th+2.7*ph)+.35*math.cos(16.*th-3.5*ph)
    lip=1.6*math.exp(-((math.sin(ph))/.172)**2)
    z=5.95+h+(1.-a)*(26.8+2.5*s)
    if wall:
        th+=wall*.0141*(1.-2*u)*((1.-a)**2)
        c,s=math.cos(th),math.sin(th)
    dd=(a*(r+lip+.65*ripple)-wall)*math.cos(ph)
    zz=(h-wall)*math.sin(ph)
    return ((102.+1.7*s+dd)*c,(101.5+dd)*s,z+zz+a*.49*ripple*math.sin(ph)**2)

CX,CY,CZ=lat(TI,TJ,0.)
ZOUT=CZ-.72
ZIN=ZOUT-2.96

def theta(v):
    return math.atan2(v[1]-CY,v[0]-CX)

def cut_edges():
    P=[(i,JA) for i in range(IA,IB)]
    P.extend((IB,j) for j in range(JA,JB))
    P.extend((i,JB) for i in range(IB,IA,-1))
    P.extend((IA,j) for j in range(JB,JA,-1))
    return P

def skin():
    M=Mesh()
    edge=cut_edges()
    ang=[theta(lat(i,j,0.)) for i,j in edge]
    A=[]
    for wall in (0.,INNER):
        G={}
        for i in range(N+1):
            if i in (0,N):
                G.update({(i,j): len(M.v) for j in range(K)})
                M.v.append(lat(i,0,wall))
                continue
            for j in range(K):
                if IA<i<IB and JA<j<JB:continue
                G[i,j]=len(M.v);M.v.append(lat(i,j,wall))
        for i in range(N):
            for j in range(K):
                if IA<=i<IB and JA<=j<JB:continue
                k=(j+1)%K
                # The (u, phi) tangent product is the outward wall normal.
                F=((G[i,j],G[i+1,j],G[i+1,k],G[i,k]) if i not in (0,N-1) else
                   (G[i,j],G[i+1,j],G[i+1,k]) if i==0 else (G[i,j],G[i+1,j],G[i,k]))
                if wall:F=F[::-1]
                M.f.append(F)
                if wall:M.labels.append(3)
                else:M.labels.append(2 if j in (K-1,0,K//2-1,K//2) else 0 if j<K//2 else 1)
        A.append([G[p] for p in edge])
    # Surround the fill port with 40 matched, angle-preserving boundary samples.
    # Outer perimeter -> taper -> actual tiny bore inset -> inner surface.
    # Each skin is physically connected at the lip; not two intersecting shells.
    R=[A[0]]
    for z,r in ((ZOUT+.38,10.41),(ZOUT,9.44),(ZOUT-1.52,9.31),(ZIN,9.64)):
        R.append(M.loop([(CX+r*math.cos(t),CY+r*math.sin(t),z) for t in ang]))
    R.append(A[1])
    M.paint=3
    for i,(a,b) in enumerate(zip(R,R[1:])):
        M.paint=2 if i<2 else 3
        M.join(a,b)
    return M

def disk(z,r,n=96):
    if not r:return [(CX,CY,z)]
    return [(CX+r*math.cos(t),CY+r*math.sin(t),z) for t in (math.tau*i/n for i in range(n))]

def collar():
    m=Mesh()
    R=((-2.17,7.68),(-2.19,9.14),(-1.70,9.55),(-.45,9.59),
       (.35,11.43),(.90,12.14),(2.94,12.14),(3.61,11.72),(4.06,10.9),
       (4.06,8.48),(3.56,7.76),(2.74,7.52),(-1.19,7.52),(-2.02,7.58))
    m.add([disk(ZOUT+z,r) for z,r in R],True)
    return m

def lid():
    m=Mesh()
    R=((.28,0.),(.28,5.78),(.53,6.65),(1.31,7.18),(3.20,7.24),
       (3.82,7.72),(4.06,10.91),(4.36,11.70),(5.19,12.06),
       (6.77,12.06),(7.58,11.65),(7.96,10.96),(8.04,9.32),
       (7.63,7.70),(7.55,6.76),(7.70,3.08),(7.87,0.))
    m.add([disk(ZOUT+z,r) for z,r in R])
    return m

def pivot(v,angle=math.radians(-138)):
    x,y,z=v;a,b=y-CY-14.75,z-ZOUT-4.32
    c,s=math.cos(angle),math.sin(angle)
    return x,CY+14.75+a*c-b*s,ZOUT+4.32+a*s+b*c

def leash(opened=False):
    m=Mesh()
    p0=(CX,CY+10.6,ZOUT+1.83)
    p3=(CX,CY+11.35,ZOUT+6.24)
    if opened:p3=pivot(p3)
    p1=(CX,CY+(15.8 if opened else 17.9),ZOUT+(1.71 if opened else .81))
    p2=(CX,CY+(18.25 if opened else 15.7),ZOUT+(4.56 if opened else 7.42))
    def at(t):
        u=1.-t
        return tuple(u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(p0,p1,p2,p3))
    R=[]
    for i in range(33):
        t=i/32.;p=at(t)
        a,b=at(max(0.,t-.004)),at(min(1.,t+.004))
        dy=b[1]-a[1];dz=b[2]-a[2];l=math.hypot(dy,dz)
        if i in (0,32):R.append([p]);continue
        f=min(1.,(min(i,32-i)/4.)**.5)
        R.append([(p[0]+2.82*f*math.cos(t),p[1]+.82*f*dz/l*math.sin(t),
                   p[2]-.82*f*dy/l*math.sin(t)) for t in (k*math.tau/48 for k in range(48))])
    m.add(R)
    return m

def uv(x,z,s=1.):
    return .5+x*5.1*s,.5+z*4.3*s

def wrap_uv(i,x,y,z,p,me):
    s=1.08 if p.material_index<3 else .92
    return uv((x+.21*y),y+.67*z,s)

def product(root,out):
    mat=pbr(root,out)
    o=skin().put("Bladder | continuous hollow apricot and thyme travel wrap",tuple(mat[:4]),wrap_uv)
    o["Construction"]="Connected outer shell, inner air chamber, surface trim and physically open port"
    collar().put("Seat | welded adapter with open central bore",mat[4])
    lid().put("Cap | editable low profile plug with rounded skirt",mat[5])
    leash().put("Hinge | flexible neck and cap tether",mat[4])

def gauge():
    # Neutral demonstration form from an arbitrary 93 mm geometric envelope.
    # It is not a fit for any person and never saved/exported.
    m=Mesh()
    R=((5.5,0.,0.),(5.5,38.8,29.7),(7.1,44.7,38.3),(10.9,46.2,39.3),
       (19.3,46.5,39.9),(43.8,46.5,39.9),(56.6,44.8,38.81),
       (65.,41.9,36.7),(68.2,34.6,30.4),(69.1,0.,0.))
    m.add([[(0.,-2.,z)] if not rx else
           [(rx*math.cos(t),-2.+ry*math.sin(t),z) for t in (math.tau*i/96 for i in range(96))]
           for z,rx,ry in R])
    return m

P0=(.001*CX,.001*CY,.001*ZOUT)
SHOTS={
 "hero":((.001,.013,.033),(.292,-.530,.679),.381),
 "detail":((P0[0]-.010,P0[1]+.001,P0[2]-.003),(.148,-.294,.505),.118),
 "open":((P0[0]-.007,P0[1]+.013,P0[2]-.001),(.151,-.201,.492),.121),
 "use":((.002,.013,.034),(-.248,-.578,.649),.384),
 "back":((.003,.015,.035),(-.239,.421,.303),.399),
}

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
          export_extras=True,export_morph=False,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H290 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==18 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K microknit, polymer and liner materials")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==6 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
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
    a={}
    for k in ROLES:a[k]=surface(part(sc,k))
    S={k:v[1] for k,v in a.items()}
    A,B,C,D=(a[k][0] for k in ROLES)
    for k,t in S.items():
        check(t["bodies"]==1 and t["euler"]==(0 if k=="Seat" else 2),k+" wrong topology")
    lo,hi=S["Bladder"]["lo_mm"],S["Bladder"]["hi_mm"]
    check(287.<hi[0]-lo[0]<291. and 226.<hi[1]-lo[1]<231.,"Travel-scale outline")
    def dz(tree,x,y,z,down=True):
        return hit(tree,x,y,z,(0.,0.,-1. if down else 1.))
    lower,upper,air=[],[],[]
    for i in (7,12,31,40,49,60,71,80,88,96,107,113):
        # Measure near the same center of each section at equatorial XY.
        x,y,_=lat(i,TJ,0.)
        top=110.-dz(A,x,y,110.)
        bottom=dz(A,x,y,0.,False)
        mz=(top+bottom)/2.
        roof=mz+dz(A,x,y,mz,False);floor=mz-dz(A,x,y,mz)
        lower.append(floor-bottom);upper.append(top-roof);air.append(roof-floor)
    check(.87<min(lower+upper)<max(lower+upper)<2.78 and min(air)>35.0,"Continuous double wall and enclosed air chamber")
    neck=110.-dz(A,0.,102.,110.)-dz(A,0.,102.,0.,False)
    wings=[110.-dz(A,x,y,110.)-dz(A,x,y,0.,False) for x,y in ((121.,0.),(-121.,0.),(98.,-64.),(-98.,-64.))]
    check(40.<neck<44. and min(wings)>52.,"Nape genuinely shallower than lateral support")
    throat=[]
    for y in (-85.,-75.,-65.,-55.,-35.,-15.,.0,25.):
        for z in (25.,31.,36.,48.):
            throat.append(hit(A,0.,y,z,(1.,0.,0.))+hit(A,0.,y,z,(-1.,0.,0.)))
    check(102.<min(throat) and max(throat)<146.,"Open neck channel, not a circular stuffed cushion")
    # In different directions measure a genuine receiving seat and an unobstructed
    # air route continuing through both levels to the lower chamber wall.
    rings=[];clearance=[];airpath=[]
    for i in range(12):
        t=math.tau*(i+.337)/12;u,v=math.cos(t),math.sin(t)
        for r in (0.,3.6,6.9,7.28):
            x,y=CX+r*u,CY+r*v
            check(clear(B,(x,y,ZOUT+15.),(0.,0.,-1.),28.),"Seat must expose an open lumen")
            q=dz(A,x,y,ZOUT+15.)
            check(80.<q<90.,"Fill throat must communicate down to lower inner wall")
            airpath.append(q)
            check(dz(C,x,y,ZOUT+15.)<9.,"Closed cap must span real fill throat")
        p=(CX,CY,ZOUT+2.14)
        r=hit(B,*p,(u,v,0.));plug=hit(C,*p,(u,v,0.))
        check(7.495<r<7.53 and 7.16<plug<7.26 and .25<r-plug<.35,"Unforced fit of plug inside bore")
        rings.append(2*r);clearance.append(r-plug)
    # Welded insert remains placed in the integrated boundary of the shell,
    # and the tether is physically anchored to both pieces, not floating.
    seat_gap=[];weld=[]
    for i in range(12):
        t=math.tau*(i+.033)/12
        x,y=CX+10.9*math.cos(t),CY+10.9*math.sin(t)
        seat_gap.append(dz(A,x,y,ZOUT+17.)-dz(B,x,y,ZOUT+17.))
        u,v=math.cos(t),math.sin(t)
        a=hit(A,CX,CY,ZOUT-.46,(u,v,0.))
        b=13.-hit(B,CX+13.*u,CY+13.*v,ZOUT-.46,(-u,-v,0.))
        weld.append(b-a)
    check(2.<min(seat_gap)<max(seat_gap)<6.,"Seat retains visible collar and penetrates the fitted socket lip")
    check(.13<min(weld)<max(weld)<.42,"Collar exterior seats into bladder at the mounting cross section")
    for x,y,z,t in ((CX,CY+10.6,ZOUT+1.83,B),(CX,CY+11.35,ZOUT+6.24,C)):
        check(hit(t,x,y,z,(1.,0.,0.))>1., "Mounted end of flexible tether")
    return dict(parts=S,wrap_mm=[hi[i]-lo[i] for i in range(3)],neck_open_mm=[min(throat),max(throat)],
         nape_height_mm=neck,wing_height_mm=wings,min_air_depth_mm=min(air),
         shell_mm=[min(lower+upper),max(lower+upper)],fill_diameter_mm=[min(rings),max(rings)],
         plug_radial_clearance_mm=[min(clearance),max(clearance)],open_airpath_mm=[min(airpath),max(airpath)],
         seat_proud_mm=[min(seat_gap),max(seat_gap)],mounting_radial_overlap_mm=[min(weld),max(weld)])

def stage_pose(sc,view):
    if view=="open":
        c=part(sc,"Cap")
        h=part(sc,"Hinge")
        m=h.data.materials[0]
        h.hide_render=True
        v=Vector((P0[0],P0[1]+.01475,P0[2]+.00432))
        c.matrix_world=Matrix.Translation(v)@Matrix.Rotation(math.radians(-138),4,"X")@Matrix.Translation(-v)@c.matrix_world
        leash(True).put("TMP flexed original tether with open lid",m)
    elif view=="use":
        gauge().put("TMP neutral neck-clearance gauge only",plain("Temporary oat-gray sizing form",(.352,.323,.286),.62))

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"fit":fit(sc)}
    if record:
        write_new(out/f"h290-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H290 QA",json.dumps(q),flush=True)
    return sc,q


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=.005488
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary muted slate and warm walnut counter",(.109,.135,.146),.837))
    world=bpy.data.worlds.new("Temporary soft window studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.432,-.509,.727),152.16,.438,.351,(1,.901,.813)),
        ((.425,.369,.711),167.21,.318,.411,(.879,.956,1)),
        ((.314,-.369,.293),36.12,.256,.238,(1,.940,.866))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector(SHOTS[view][0])-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-.96
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h290-render-",dir=out) as tmpdir:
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
    print("H290 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","open","use","back"),nargs="?",default="hero")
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


# END H290 RECIPE
