"""H141 - "Ember Vent": original shallow frying-pan splatter screen.
A single continuous, punched stainless membrane with genuine concentric vent
channels, a two-seat round rim, and a cherry handhold with open hanging eye.
Illustrative temporary pan, not included. No logos, no performance claims.
Official reference for the small perforations:
https://www.oxo.com/oxo-gg-splatter-screen.html
Independent official reference for pan-top oil shielding and steam venting:
https://www.lecreuset.com/round-splatter-guard/53045032001005.html
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H141"
N=384
RAD=(7.45,12.24,17.38,22.83,28.62,34.68,41.02,47.47,54.04,60.72,67.54,74.46,81.46,88.64,95.85,103.14,110.47,117.86,125.22)
DIV=(12,12,24,24,48,48,48,48,48,96,96,96,96,96,96,96,96,96)
SEATS=((128.9,2.82),(137.3,4.38))
ROLES=("Panel","Bezel","Neck","Grip","Pins")
MATS=("H141 fine brushed 18-8 steel","H141 toasted cherry longitudinal grain","H141 blush bronze rivet")
BODY_COUNT={"Pins":2}
E={"Panel":2-2*sum(DIV),"Bezel":0,"Grip":0,"Pins":4}
RIM=((127.08,7.46),(127.34,7.93),(127.98,8.45),(128.79,8.73),(129.50,8.751),
     (131.32,8.91),(135.41,9.21),(140.12,9.58),(143.94,9.24),(145.03,8.58),
     (145.37,7.76),(145.39,6.39),(145.22,4.20),(144.71,2.82),(144.00,2.12),
     (142.40,2.12),(141.92,2.38),(141.61,2.99),(141.43,3.76),(141.10,4.14),
     (140.46,4.38),(134.80,4.38),(134.26,4.05),(133.92,3.49),(133.70,3.10),
     (133.10,2.82),(128.38,2.82),(127.92,3.08),(127.64,3.54),(127.61,4.42),
     (127.45,5.18),(127.21,5.80),(127.08,6.52))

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
    slow=.58*np.cos(t*(3*x+2.67*y))+.28*np.sin(t*(2*x+11.8*y))
    b=.57*np.sin(t*(2.1*x+467*y+.13*slow))+.29*np.cos(t*(.82*x+638*y+.36*slow))
    grain=.53*np.sin(t*(1.0*x+154*y))+.27*np.cos(t*(8*x+169*y))
    steel=material(out,MATS[0],np.array((.43,.435,.424),dtype=np.float32)*
                   (1+(.023*slow+.046*b+.024*grain)[...,None]),.338+.038*b+.022*grain,
                   .0047*(.60*b+.18*grain),204.)
    ss=steel.node_tree.nodes["Principled BSDF"]
    ss.inputs["Metallic"].default_value=.83
    sense=.53*np.sin(t*(2*x+27*y+.641*slow))+.33*np.cos(t*(4*x+37*y-.14*slow))
    fine=.62*np.sin(t*(2*x+188*y+.34*sense))+.25*np.cos(t*(5*x+275*y))
    vessels=(.5+.5*np.cos(t*(2*x+195*y+.46*sense)))**15
    c=material(out,MATS[1],np.array((.366,.151,.066),dtype=np.float32)*
               (1+(.16*slow+.16*sense+.066*fine-.164*vessels)[...,None]),
               .454+.041*sense+.052*vessels,.015*(.47*sense+.45*fine-.27*vessels),58.)
    c.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.144
    bronze=plain(MATS[2],(.441,.214,.097),.38)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.71
    return steel,c,bronze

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
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Brushed screen and cherry charts")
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





def sp(x,p):
    return math.copysign(abs(x)**p,x)

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def dome(r):
    return 9.16+6.99*max(0.,1.-(r/130.)**2)**2+.073*math.sin(.16*r)*min(1.,r/14.)

def sector(i,j):
    n=DIV[i]
    step=N//n
    # Half-step offsets of alternating annuli read as a soft radial chevron.
    offset=step//2 if i%2 else 0
    a=j*step+offset
    theta=(a+step*.5)*math.tau/N
    rc=.5*(RAD[i]+RAD[i+1])
    dr=(RAD[i+1]-RAD[i])
    arc=rc*math.tau/n
    wave=.93+.07*math.sin(j*.37+i*1.68)**2
    width_r=min(.345*dr,1.61)*wave
    width_t=min(.337*arc,1.52)*wave
    return a,step,rc,theta,width_r,width_t

def mesh_panel(m):
    M=Mesh()
    cache={}
    def edge(i,t,s,sub=0):
        k=i,t%N,s,sub
        if k not in cache:
            r=RAD[i] if i<len(RAD) else 129.4
            if sub:
                r+=(RAD[i+1]-RAD[i])*sub/8.
            x,y=polar(r,(t%N)*math.tau/N)
            cache[k]=M.loop([(x,y,dome(r)+s*.645)])[0]
        return cache[k]
    for i,n in enumerate(DIV):
        for j in range(n):
            a,k,rc,t,rr,rt=sector(i,j)
            corners=([(i,h,0) for h in range(a+k,a-1,-1)]+[(i,a,q) for q in range(1,8)]+
                     [(i+1,h,0) for h in range(a,a+k+1)]+[(i,a+k,q) for q in range(7,0,-1)])
            upper=[edge(l,h,1.,q) for l,h,q in corners]
            lower=[edge(l,h,-1.,q) for l,h,q in corners]
            cx,cy=polar(rc,t)
            u,v=math.cos(t),math.sin(t)
            holes=[]
            for expansion,side in ((1.11,.645),(1.,.467),(1.,-.467),(1.11,-.645)):
                mouth=[]
                for q in upper:
                    x0,y0,_=M.v[q]
                    dx,dy=x0-cx,y0-cy
                    tangent=-dx*v+dy*u
                    radial=dx*u+dy*v
                    denom=math.hypot(radial/rr,tangent/rt)/expansion
                    x,y=cx+dx/denom,cy+dy/denom
                    mouth.append((x,y,dome(math.hypot(x,y))+side))
                holes.append(M.loop(mouth))
            M.join(upper,holes[0])
            for q,w in zip(holes,holes[1:]):
                M.join(q,w)
            M.join(holes[-1],lower)
    top_center=M.loop([(0.,0.,dome(0)+.645)])
    bot_center=M.loop([(0.,0.,dome(0)-.645)])
    M.join([edge(0,k,1.) for k in range(N)],top_center)
    M.join(bot_center,[edge(0,k,-1.) for k in range(N)])
    rim=len(RAD)
    outer=[edge(rim,k,1.) for k in range(N)]
    under=[edge(rim,k,-1.) for k in range(N)]
    M.join(outer,[edge(rim-1,k,1.) for k in range(N)])
    M.join([edge(rim-1,k,-1.) for k in range(N)],under)
    M.join(under,outer)
    return M.put("Panel | single perforated shallow sprung steel sheet",m)

def rim(m):
    M=Mesh()
    M.add([[(r*math.cos(t*math.tau/N),r*math.sin(t*math.tau/N),z) for t in range(N)] for r,z in RIM],close=True)
    return M.put("Bezel | two real stepped pan seating circles and rolled edge",m)

def loft_x(profiles,n=64):
    M=Mesh()
    M.add([[(x,w*sp(math.cos(t*math.tau/n),p),z+h*sp(math.sin(t*math.tau/n),p))
            for t in range(n)] for x,w,z,h,p in profiles])
    return M

def neck(m):
    M=loft_x(((140.2,5.96,6.86,2.24,.81),(143.8,7.62,7.42,3.02,.73),
              (147.72,8.93,8.46,3.19,.72),(152.82,8.83,10.51,3.08,.66),
              (160.96,6.62,13.72,2.72,.66),(170.22,6.09,17.09,2.44,.68),
              (179.40,6.14,18.24,2.28,.68),(186.20,6.04,18.70,2.03,.67)))
    return M.put("Neck | satin overhanging steel tang",m)

def grip(m):
    M=Mesh()
    n=144
    outer=[]
    inside=[]
    for j in range(n):
        a=j*math.tau/n
        dx,dy=math.cos(a),math.sin(a)
        lo,hi=0.,122.
        for _ in range(29):
            q=.5*(lo+hi)
            x,y=242.4+dx*q,dy*q
            shoulder=1.-.16*math.exp(-((x-176.)/15.2)**2)
            if abs((x-211.9)/46.9)**3.12+abs(y/(13.6*shoulder))**2.68<1.:
                lo=q
            else:
                hi=q
        outer.append((242.4+lo*dx,lo*dy))
        h=1./math.hypot(dx/8.12,dy/5.13)
        inside.append((242.4+h*dx,h*dy))
    def floor(x,y):
        return 18.58+.071*(x-174)-.59*math.cos(y*.08)
    def crest(x,y):
        return 31.24+.047*(x-184)-.91*(y/13.6)**2+.63*math.exp(-((x-207.)/18.)**2)
    seq=((.023,0.),(.008,.037),(0.,.145),(0.,.624),(.007,.845),(.026,.951),
         (.060,1.),(.20,1.),(.56,.983),(.81,.963),(.951,.932),(.979,.883),
         (1.,.776),(1.,.248),(.981,.117),(.949,.065),(.78,.046),(.43,.038),(.17,.025))
    R=[]
    for fraction,t in seq:
        q=[]
        for (ox,oy),(ix,iy) in zip(outer,inside):
            x=ox+(ix-ox)*fraction
            y=oy+(iy-oy)*fraction
            z=floor(x,y)+t*(crest(x,y)-floor(x,y))
            q.append((x,y,z))
        R.append(q)
    M.add(R,close=True)
    def uv(k,x,y,z,p,mesh):
        i,j=divmod(k,n)
        return .14+(x-.161)*8.8,.52+y*27.+z*1.8
    return M.put("Grip | waxed cherry drop handle with real hanging eye",m,uv)

def pins(m):
    M=Mesh()
    for x,z,r in ((171.10,14.71,3.06),(182.11,15.52,2.61)):
        # The first is visible from beneath the neck and the second joins
        # neck to grip; the head is small rather than decorative jewellery.
        q=[]
        for rr,d in ((r*.69,z-.52),(r*.91,z-.36),(r,z),(r,z+.38),
                     (r*.67,z+.68),(r*.57,z+1.36),(r*.54,z+4.92)):
            q.append([(x+rr*math.cos(k*math.tau/56),rr*math.sin(k*math.tau/56),d) for k in range(56)])
        M.add(q)
    return M.put("Pins | two flush blush bronze rivet heads",m)

def product(root,out):
    steel,cherry,bronze=pbr(root,out)
    mesh_panel(steel)
    rim(steel)
    neck(steel)
    grip(cherry)
    pins(bronze)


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
    print("H141 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed brushed steel and cherry 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked steel and cherry PBR")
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
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(403.94<dims[0]<404.42 and 290.72<dims[1]<290.85 and 31.9<dims[2]<32.86 and abs(lo[2]-2.12)<.017 and
          all(q["bodies"]==BODY_COUNT.get(k,1) and q["euler"]==E.get(k,2) for k,q in V.items()),
          f"Shallow pan-top cover, with every punched opening and two clean seating lips {dims,lo,hi}")
    P=T["Panel"]
    throat_r=[]
    throat_t=[]
    raised=[]
    cleared=0
    for i,n in enumerate(DIV):
        for j in range(n):
            a,k,rc,t,rr,rt=sector(i,j)
            x,y=polar(rc,t)
            if not clear(P,(x,y,-1.),(0,0,1),26.):
                raise RuntimeError(f"Obstructed steam channel at ring {i+1}, vent {j+1}")
            cleared+=1
            if j%max(2,n//4)==0:
                u,v=math.cos(t),math.sin(t)
                for dx,dy in ((u,v),(-u,-v),(-v,u),(v,-u)):
                    measure=hit(P,x,y,dome(rc),(dx,dy,0))
                    expected=rr if abs(u*dx+v*dy)>.5 else rt
                    check(.952*expected<measure<1.055*expected,
                          f"Actual throat does not agree with punch geometry {(i,j,measure,expected)}")
                    (throat_r if abs(u*dx+v*dy)>.5 else throat_t).append(2*measure)
                for p in (-1.,1.):
                    q=rc+p*(rr*1.14+.17)
                    xx,yy=polar(q,t)
                    z=28.-hit(P,xx,yy,28.,(0,0,-1))
                    d=-1.+hit(P,xx,yy,-1.,(0,0,1))
                    raised.append(z-d)
    check(cleared==sum(DIV) and min(raised)>1.249 and max(raised)<1.334,
          f"Real through steam channels separated by fully formed webs {min(raised),max(raised)}")
    ring=T["Bezel"]
    settle=[]
    for r,z0 in SEATS:
        dz=[]
        for k in range(64):
            x,y=polar(r,(k+.27)*math.tau/64)
            dz.append(1.+hit(ring,x,y,1.,(0,0,1)))
        check(max(abs(t-z0) for t in dz)<.026,"True stable annular pan seating lane")
        settle.append(round(sum(dz)/len(dz),4))
    bite=[]
    for k in range(36):
        x,y=polar(129.18,(k+.11)*math.tau/36)
        below=-1.+hit(P,x,y,-1.,(0,0,1))
        above=24.-hit(ring,x,y,24.,(0,0,-1))
        bite.append(above-below)
    check(.065<min(bite) and max(bite)<.22,"Integral continuous clamp lip with no daylight at panel edge")
    N=T["Neck"]; W=T["Grip"]; X=T["Pins"]
    overlap=[]
    for x,y in ((173.8,0),(177.7,2.4),(181.2,-2.3),(185.33,0.)):
        bottom=-1.+hit(W,x,y,-1.,(0,0,1))
        top=43.-hit(N,x,y,43.,(0,0,-1))
        overlap.append(top-bottom)
    check(.54<min(overlap) and max(overlap)<2.55,
          f"Cherry and steel tang overlap measured at four locations {overlap}")
    rod=[]
    for x in (171.10,182.11):
        bolt=40.-hit(X,x,0.,40.,(0,0,-1))
        bottom=0.+hit(N,x,0.,0.,(0,0,1))
        rod.append(bolt-bottom)
    check(min(rod)>3.09 and max(rod)<5.52,"Both individual heavy pin shanks seat in the solid tang")
    loop=[]
    for k in range(24):
        t=(k+.41)*math.tau/24
        x=242.4+6.98*math.cos(t);y=4.45*math.sin(t)
        check(clear(W,(x,y,2.),(0,0,1),46.),"Vertical hanging eye unobstructed through handle")
        dx,dy=math.cos(t),math.sin(t)
        loop.append(hit(W,242.4,0.,27.1,(dx,dy,0)))
    check(5.10<min(loop)<5.24 and 8.00<max(loop)<8.16,"Elliptical hanging eye with real inner wall")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(open_steam_channels=cleared,annulus_rows=len(DIV),
                           measured_radial_throats_mm=[round(min(throat_r),4),round(max(throat_r),4)],
                           measured_tangent_throats_mm=[round(min(throat_t),4),round(max(throat_t),4)],
                           perforated_web_thickness_mm=[round(min(raised),4),round(max(raised),4)],
                           discrete_pan_seats_diameter_mm=[2*r for r,_ in SEATS],stepped_z_mm=settle,
                           full_seat_ray_count=128,rolled_lip_capture_overlap_mm=[round(min(bite),4),round(max(bite),4)],
                           wood_and_tang_engagement_mm=[round(min(overlap),4),round(max(overlap),4)],
                           nominal_hanging_eye_mm=[16.24,10.26]),
                limitations="Geometric product study; no empirical grease, steam, load or thermal test.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h141-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H141 QA",json.dumps(q),flush=True)
    return sc,q



def stage_pan():
    inside=plain("Temporary use witness | grey olive vitrified skillet interior",(.060,.065,.052),.39)
    outside=plain("Temporary use witness | dusky rose fired enamel",(.231,.089,.056),.44)
    inside.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.13
    outside.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    # One annular food-safe-looking pot profile purely as a geometric witness;
    # model and images confer no thermal or safety certifications.
    side=((0.,.03),(58.,.03),(102.1,.03),(111.6,.50),(115.0,2.3),
          (117.8,5.2),(120.2,10.7),(126.1,22.4),(131.4,34.8),
          (135.15,43.47),(136.19,46.61),(136.84,47.35),(137.24,47.5),
          (138.20,47.50),(138.59,46.92),(138.39,45.88),(137.22,42.8),
          (132.86,34.1),(126.87,21.9),(121.19,11.3),(117.21,7.78),
          (112.89,6.32),(104.42,5.42),(80.24,5.13),(33.75,5.13),(0.,5.13))
    S=Mesh()
    S.add([[(0.,0.,z)] if r==0. else [(*polar(r,j*math.tau/256),z) for j in range(256)] for r,z in side])
    ob=S.put("Set rose-enamel pan | temporary",outside)
    ob.data.materials.append(inside)
    for p in ob.data.polygons:
        if min(p.vertices)>=1+256*12:
            p.material_index=1
    p=loft_x(((126.2,8.4,31.17,3.62,.71),(132.72,12.2,31.5,5.29,.69),
              (146.99,13.89,32.7,5.69,.63),(177.65,12.06,37.2,5.45,.64),
              (209.03,10.25,41.93,4.43,.68),(219.02,5.10,42.29,2.36,.80)))
    arm=p.put("Set shaded enamel pan handle | temporary",outside)
    arm.rotation_euler.z=math.radians(-106.0)

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        stage_pan()
        for k in ROLES:
            part(scene,k).location.z+=.04312

    table=-.00007 if view=="use" else .00205
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary smoky mushroom studio paper",(.094,.073,.057),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.202,-.188,.277),36,.392,.254,(1,.945,.881)),
        ((.209,.196,.186),25,.319,.165,(.912,.952,1)),
        ((.124,-.194,.075),5.6,.196,.108,(1,.93,.846))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.052,.001,.012),(.110,-.341,.411),.517),
        "detail": ((-.092,-.097,.008),(.052,-.119,.114),.091),
        "use": ((.044,-.029,.034),(.136,-.346,.282),.539),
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
        orient=orient @ Quaternion((0,0,1),math.radians(6.0))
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
    scene.view_settings.exposure=-1.12
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h141-render-",dir=out) as tmpdir:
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
    print("H141 PNG SAVED",dest,flush=True)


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



# END H141 RECIPE
