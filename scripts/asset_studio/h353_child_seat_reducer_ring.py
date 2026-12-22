"""H353 removable child-size toilet-seat reducer, an original unoccupied prop.

IKEA TOSSIG and OXO Tot Sit Right official images are type references only.
This digital reducer sits on one exact existing A115 adult seat for staging.
No universal fit, training advice, child-use recommendation, capacity, slip,
safety or medical claim. A115 and its materials are never edited or exported.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,exp
from functools import lru_cache
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H353"
M={}
N=224
Y0=-.098
Z0=.451
OLD_SEAT="坐便器_独立座圈"
OLD_CERAMIC="坐便器_连体陶瓷壳与盆腔"
LID_PIVOT="坐便器_盖板缓降转轴"
# World A115 radial aperture for the actual selected stage datum. These
# modeling control points are checked independently against its GLB triangles.
A=(.1358,.1377,.1408,.1467,.1548,.1659,.1777,.1915,.2028,.2077,.2028,.1915,.1777,.1659,.1548,.1467,.1408,.1377,
   .1358,.1358,.1367,.1397,.1426,.1459,.1486,.1517,.1529,.1537,.1529,.1517,.1486,.1459,.1426,.1397,.1367,.1358)
PADS=(.43,2.71159,3.7736,5.65118)

def smooth(p):
    a=max(0.,min(1.,float(p)));return a*a*(3.-2.*a)

def around(n,c=True):
    return [(a,(a+1)%n) for a in range(n if c else n-1)]

def adult(a):
    u=(a%(2*pi))*len(A)/(2*pi);i=int(u);t=u-i
    f,g,h,k=(A[(i+j)%len(A)] for j in (-1,0,1,2))
    return float(.5*((2*g)+(-f+h)*t+(2*f-5*g+4*h-k)*t*t+(-f+3*g-3*h+k)*t*t*t))

def throat(a):
    y=sin(a);r=.113 if y>=0 else .094
    return 1./sqrt((cos(a)/.086)**2+(y/r)**2)

def shoulder(a):
    q=max(0.,-sin(a));s=max(0.,sin(a))
    return adult(a)+.0251+.0069*q**3-.0043*s**6

def front(a):
    return smooth(((-sin(a))-.63)/.37)**1.61

def arch(a):
    s=sin(a)
    return .0029*(1.-abs(s))+.0016*max(0.,s)

def xyz(a,r,z):
    return r*cos(a),r*sin(a),z

def ring(P,fn,N0=N,planar=False):
    V=[tuple(fn(r,z,a)) for z,r in P for a in np.linspace(0,2*pi,N0,endpoint=False)]
    F=[];UV=[]
    for i,j in around(len(P)):
        for a,b in around(N0):
            F.append((i*N0+a,i*N0+b,j*N0+b,j*N0+a))
            if planar:UV.append(tuple((.5+V[q][0]/.430,.5+V[q][1]/.488) for q in F[-1]))
            else:UV.append(((i/len(P),a/N0),(i/len(P),(a+1)/N0),((i+1)/len(P),(a+1)/N0),((i+1)/len(P),a/N0)))
    return V,F,UV,[0]*len(F)

def cast_seat():
    p=((.0065,.074),(.00428,.122),(.0047,.282),(.00506,.579),(.00525,.798),
        (.00610,.909),(.00761,.968),(.01129,1.00),(.01554,.995),(.01908,.957),
        (.02102,.918),(.02220,.836),(.02254,.739),(.02218,.623),(.02143,.524),
        (.02041,.399),(.01936,.276),(.01885,.145),(.01812,.052),(.01571,.019),(.00983,.027))
    def fn(t,z,a):
        x=throat(a)+.0042
        r=x+(shoulder(a)-x)*t
        d=arch(a)*smooth((z-.007)/.013)
        return xyz(a,r,z+d)
    return ring(p,fn,planar=True)

def lining():
    p=((.01502,.022),(.01623,.043),(.01598,.071),(.01672,.105),(.01875,.138),(.02003,.171),
       (.02118,.193),(.02189,.180),(.02256,.157),(.02259,.127),(.02229,.097),(.02140,.072),
       (.02005,.050),(.01797,.027),(.01504,.016),(.01315,.018))
    def fn(t,z,a):
        inner=throat(a)
        span=shoulder(a)-inner
        z+=front(a)*.0283*smooth((z-.0144)/.0081)*(1.-.44*smooth((t-.081)/.105))
        z+=arch(a)*smooth((z-.010)/.015)
        return xyz(a,inner+span*t,z)
    return ring(p,fn,planar=True)

def skirt():
    P=((.00739,.0056),(.00701,.0067),(.00362,.00824),(-.0037,.0092),(-.0124,.0097),
       (-.01682,.0096),(-.01944,.0105),(-.02045,.01129),(-.02080,.01351),
       (-.01994,.01481),(-.0169,.01519),(-.01113,.01512),(-.00316,.01391),
       (.00324,.01180),(.00657,.00948))
    def fn(t,z,a):
        d=adult(a)-t-.00135*max(0.,sin(a))**4
        return xyz(a,d,z)
    return ring(P,fn)

def side_path(side):
    points=(((.142,-.0539,.014),(.166,-.0564,.0148),(.181,-.0533,.0155),(.186,-.0391,.0164)),
            ((.186,-.0391,.0164),(.199,-.025,.0168),(.197,.0023,.0172),(.193,.0158,.0170)),
            ((.193,.0158,.0170),(.191,.0318,.0170),(.177,.0434,.0163),(.151,.0447,.0150)))
    out=[]
    for B in points:
        q=np.asarray(B)
        for t in np.linspace(0,1,39)[0 if not out else 1:]:
            u=1.-t;p=u**3*q[0]+3*u*u*t*q[1]+3*u*t*t*q[2]+t**3*q[3]
            out.append(p*np.asarray((side,1.,1.)))
    return out

def tube(Q,R,n=64,flat=1.):
    V=[];F=[];UV=[]
    Q=np.asarray(Q,dtype=float);nn=len(Q)
    for i,p in enumerate(Q):
        d=Q[min(i+1,nn-1)]-Q[max(i-1,0)]
        d/=np.linalg.norm(d);u=np.cross(d,(0.,0.,1.));u/=np.linalg.norm(u);v=np.cross(d,u)
        r=R[i] if isinstance(R,list) else R
        for j in range(n):
            a=2*pi*j/n
            V.append(tuple(p+r*(cos(a)*u+flat*sin(a)*v)))
    for a,b in around(nn,False):
        for i,j in around(n):
            F.append((a*n+i,a*n+j,b*n+j,b*n+i))
            UV.append(((a/(nn-1),i/n),(a/(nn-1),(i+1)/n),(b/(nn-1),(i+1)/n),(b/(nn-1),i/n)))
    for a in (0,nn-1):
        u=len(V);V.append(tuple(Q[a]))
        for i,j in around(n):
            F.append((a*n+i,a*n+j,u))
            UV.append(((.5+.47*cos(i*2*pi/n),.5+.47*sin(i*2*pi/n)),(.5+.47*cos(j*2*pi/n),.5+.47*sin(j*2*pi/n)),(.5,.5)))
    return V,F,UV,[0]*len(F)

def grip(s):
    Q=side_path(s)
    R=[.0074+.00205*smooth(i/25)*smooth((len(Q)-1-i)/25) for i in range(len(Q))]
    return tube(Q,R,n=64,flat=.70)

def insert_location(a):
    r=adult(a)+.01772
    return np.array((r*cos(a),r*sin(a),0.))

def pad(a):
    V=[];F=[];UV=[];n=104
    c=insert_location(a);x=c[0];y=c[1]
    t=(-sin(a),cos(a));R=(cos(a),sin(a))
    p=((.00147,.0052,.0024),(.00124,.0121,.00436),(.00124,.0132,.0057),
       (.00151,.0139,.00655),(.00248,.0144,.00708),(.00476,.0149,.00735),
       (.00611,.01417,.00692),(.00712,.01276,.00621),(.00781,.0086,.00412))
    for z,r,w in p:
        for i,q in enumerate(np.linspace(0.,2*pi,n,endpoint=False)):
            d=(r*cos(q),w*sin(q))
            V.append((x+t[0]*d[0]+R[0]*d[1],y+t[1]*d[0]+R[1]*d[1],z))
    for i,j in around(len(p),False):
        for a,b in around(n):
            F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            UV.append(((a/n,i/len(p)),((a+1)/n,i/len(p)),((a+1)/n,j/len(p)),(a/n,j/len(p))))
    for d in (0,len(p)-1):
        l=len(V);V.append((x,y,p[d][0]))
        for a,b in around(n):
            F.append((d*n+a,d*n+b,l))
            UV.append(((.5+.47*cos(a*2*pi/n),.5+.47*sin(a*2*pi/n)),(.5+.47*cos(b*2*pi/n),.5+.47*sin(b*2*pi/n)),(.5,.5)))
    return V,F,UV,[0]*len(F)

def parts():
    P=[(ID+" continuous inset oat seat shell",cast_seat(),("oat",)),
       (ID+" olive inner contact face and front shield",lining(),("sage",)),
       (ID+" true reduced locator skirt",skirt(),("sage2",)),
       (ID+" left oven-clay open carry loop",grip(-1.),("clay",)),
       (ID+" right oven-clay open carry loop",grip(1.),("clay",))]
    for j,a in enumerate(PADS):
        P.append((ID+f" calibrated floor-side adult ring pad {j+1}",pad(a),("sage2",)))
    return P

def path115(out):
    return out.parents[2]/"A115"/"A115.glb"

@lru_cache(maxsize=3)
def fixture(p):
    with p.open("rb") as f:
        magic,v,n,k,_=struct.unpack("<4sIIII",f.read(20))
        if magic!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("existing A115 not a valid geometry reference")
        d=json.loads(f.read(k));k,typ=struct.unpack("<II",f.read(8));B=f.read(k)
        if typ!=0x004e4942:raise ValueError("original fixture binary chunk absent")
    N0=d["nodes"];parents={j:i for i,n in enumerate(N0) for j in n.get("children",[])}
    def a(i):
        q=d["accessors"][i];v=d["bufferViews"][q["bufferView"]]
        dt={5126:"<f4",5125:"<u4",5123:"<u2",5121:"<u1"}[q["componentType"]]
        n={"VEC3":3,"SCALAR":1}[q["type"]]
        if v.get("byteStride",np.dtype(dt).itemsize*n)!=np.dtype(dt).itemsize*n:raise ValueError("unexpected A115 source vertex stride")
        return np.frombuffer(B,dtype=dt,count=q["count"]*n,offset=v.get("byteOffset",0)+q.get("byteOffset",0)).reshape(-1,n)
    out=[]
    for name in (OLD_SEAT,OLD_CERAMIC):
        k=next(i for i,no in enumerate(N0) if no.get("name")==name)
        q=N0[k];s=k;t=np.zeros(3)
        while s is not None:
            u=N0[s]
            if any(k in u for k in ("rotation","matrix","scale")):raise ValueError("actual A115 ring world basis altered")
            t+=u.get("translation",(0.,0.,0.));s=parents.get(s)
        V=[];F=[]
        for j in d["meshes"][q["mesh"]]["primitives"]:
            p=(a(j["attributes"]["POSITION"]).astype("f8")+t)[:,[0,2,1]];p[:,1]*=-1
            z=len(V);V.extend(tuple(k) for k in p)
            F.extend(tuple(z+int(k) for k in f) for f in a(j["indices"]).reshape(-1,3))
        out.append((V,F))
    return out

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.318
    M[k]=t;return t

def materials(out):
    shade("oat","oat almond satin recyclable-plastic appearance",(.455,.341,.234),.557,.025)
    shade("sage","warm dried sage face",(.166,.223,.150),.632,.014)
    shade("sage2","deep peat low-gloss underside",(.088,.124,.092),.693,.0)
    shade("clay","roasted paprika lift loops",(.365,.136,.083),.640,.014)
    T=out/"textures";T.mkdir()
    u=np.linspace(0,1,1536,dtype=np.float32)[None,:];v=u.T
    q=.585+.037*np.sin(2*pi*(213*u+335*v))*np.cos(2*pi*(271*u-203*v))+.015*np.cos(2*pi*(498*u+241*v))
    r=.665+.069*np.sin(2*pi*(290*u+187*v))*np.cos(2*pi*(211*u-381*v))+.033*np.sin(2*pi*(311*u+229*v))
    a=image_from_values(ID+" soft oat molded shell roughness",q,T/"almond-cast-finish.png","Non-Color")
    b=image_from_values(ID+" pliant matte contact surfaces",r,T/"sage-and-clay-roughness.png","Non-Color")
    for k in M:
        n=M[k].node_tree;m=n.nodes.new("ShaderNodeTexImage");m.image=a if k=="oat" else b
        n.links.new(m.outputs["Color"],n.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,k):
    V,F,UV,K=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="Seat foliage and overmold surface coordinates")
    for q in k:d.materials.append(M[q])
    for j,p in enumerate(d.polygons):
        p.material_index=K[j];p.use_smooth=len(p.vertices)==4
        for i,c in zip(p.loop_indices,UV[j]):L.data[i].uv=c
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def raw(g):
    v,f=g
    return BVHTree.FromPolygons(v,f,all_triangles=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update();sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=9:raise ValueError("reducer/liner/locator/loops/pads are the only standalone exported pieces")
    nv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError("invalid original seat part:"+n)
        e=len(b.verts)-len(b.edges)+len(b.faces)
        goal=0 if any(n0 in n for n0 in ("seat shell","front shield","locator")) else 2
        if e!=goal or not o.data.uv_layers.active:raise ValueError(f"lost real aperture or component UV {n,e,goal}")
        nv+=len(b.verts);b.free()
    v=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(v,axis=0)*1e3
    if not (389.<dm[0]<423. and 405.<dm[1]<435. and 62.<dm[2]<80.):
        raise ValueError(f"unexpected dry reference dimensions {dm}")
    Q=lambda t:next(o for n,o in O.items() if t in n)
    D={n:tree(o) for n,o in O.items()}
    T=lambda t:D[Q(t).name]
    shell=T("seat shell");lining=T("front shield");loc=T("locator skirt")
    joins=[shell.overlap(x) for x in D.values() if x is not shell]
    if not all(joins):raise ValueError(f"seat ring or one of the separately modeled edges floating {joins}")
    A0,B0=fixture(path115(out));A=raw(A0);B=raw(B0)
    for lift in (.0,.006,.013,.023,.038,.056):
        W=Matrix.Translation((0.,Y0,Z0+lift))
        for n,o in O.items():
            t=tree(o,W@o.matrix_world)
            if t.overlap(A) or t.overlap(B):
                raise ValueError(f"actual existing adult seat or ceramic strikes standalone reducer {n,lift}")
    samples=[]
    for a in PADS:
        cx,cy,_=insert_location(a)
        z0=Z0-.004
        i=min(range(len(PADS)),key=lambda i:abs(PADS[i]-a))
        G=T("ring pad "+str(i+1))
        for da,dr in ((-.006,0.),(.006,0.),(-.004,.002),(.004,.002),(0.,-.002),(0.,0.)):
            x=cx-sin(a)*da+cos(a)*dr;y=cy+cos(a)*da+sin(a)*dr
            p=A.ray_cast((x,y+Y0,Z0+.035),(0.,0.,-1.),.075)[0]
            so=G.ray_cast((x,y,-.004),(0.,0.,1.),.014)[0]
            if p is None or so is None:raise ValueError("digital rubber seat pad lacks actual adult seat landing ring beneath")
            g=so[2]+Z0-p[2]
            if not .00095<g<.0038:raise ValueError(f"adult seat and new receiver pad gap {g}")
            samples.append(g*1000)
    oldopen=[];width=[];contact=[]
    for i,t in enumerate(np.linspace(0.,2*pi,36,endpoint=False)):
        u=(cos(t),sin(t),0.)
        x=throat(t)-.006;v=(x*u[0],x*u[1],.058)
        if any(k.ray_cast(v,(0.,0.,-1.),.086)[0] is not None for k in (shell,lining,loc)):
            raise ValueError(f"child ring aperture really is blocked angle {i}")
        oldopen.append(v)
        side=throat(t)+.0102
        k=(side*u[0],side*u[1],.062)
        if lining.ray_cast(k,(0.,0.,-1.),.069)[0] is None:
            raise ValueError("soft insert no longer overlaps the selected adult opening")
        p=(k[0],k[1]+Y0,Z0+.047)
        if A.ray_cast(p,(0.,0.,-1.),.052)[0] is not None:
            raise ValueError("the added soft lip must really reduce the old adult aperture")
        contact.append(k)
        y=-.00685 if i%2 else -.0154
        z=A.ray_cast((0.,Y0,Z0+y),u,.249)[0]
        q=loc.ray_cast((0.,0.,y),u,.249)[0]
        if z is None or q is None:
            raise ValueError("actual below-rim matching insert has no true bore wall")
        # Measure new material envelope rather than first inner patch.
        o=loc.ray_cast((.275*u[0],.275*u[1],y),(-u[0],-u[1],0.),.24)[0]
        if o is None:raise ValueError("inset below-rim side guide lost")
        dif=(z[0]-o[0])*u[0]+((z[1]-Y0)-o[1])*u[1]
        if not .0045<dif<.020:raise ValueError(f"actual A115 inset radial clearance {t,dif}")
        width.append(dif*1e3)
    def projected_radius(a,old):
        direction=(cos(a),sin(a))
        def hit(r):
            x=r*direction[0];y=r*direction[1]
            if old:return A.ray_cast((x,y+Y0,.499),(0.,0.,-1.),.085)[0] is not None
            return any(o.ray_cast((x,y,.066),(0.,0.,-1.),.076)[0] is not None for o in (shell,lining))
        lo=.035
        for hi in np.linspace(.050,.245,66):
            if not hit(hi):lo=hi;continue
            for j in range(15):
                ci=(hi+lo)*.5
                if hit(ci):hi=ci
                else:lo=ci
            return hi
        raise ValueError("through opening not bounded by the measured seat")
    dim_old=[]
    dim_new=[]
    for a in (0.,pi/2):
        x=sum(projected_radius(t,True) for t in (a,a+pi))*1000
        y=sum(projected_radius(t,False) for t in (a,a+pi))*1000
        if not 150.<y<225. or not 65.<x-y<160.:
            raise ValueError(f"aperture dimensions not actually reduced {x,y}")
        dim_old.append(round(x,3));dim_new.append(round(y,3))
    shields=[]
    for a in (4.42,4.58,4.7124,4.83,4.99):
        r=throat(a)+.0095
        p=lining.ray_cast((r*cos(a),r*sin(a),.072),(0.,0.,-1.),.060)[0]
        if p is None or not .039<p[2]<.059:raise ValueError("raised front inner relief disappears")
        shields.append(p[2]*1000)
    handles=0
    for s in (-1.,1.):
        rhs=T(("right" if s>0 else "left")+" oven-clay")
        for u in (.167,.173,.178):
            for y in (-.019,-.006,.007):
                if any(k.ray_cast((s*u,y,.038),(0.,0.,-1.),.047)[0] is not None for k in (rhs,shell)):
                    raise ValueError(f"true transfer loop airspace obstructed {s,u,y}")
                handles+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            a,b,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("invalid exact GLB")
            doc=json.loads(f.read(l))
        u=doc.get("images",[])
        if len(u)!=2 or any("bufferView" not in a for a in u):raise ValueError("standalone two finish maps unavailable")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),closed_parts=len(O),welded_vertices=nv,
        actual_original_A115_adult_seat_vertices=len(A0[0]),actual_original_A115_ceramic_vertices=len(B0[0]),
        old_open_adult_aperture_reduced_witness_rays=len(contact),actual_clear_new_opening_witnesses=len(oldopen),
        original_A115_vertical_aperture_mm=dim_old,reducer_vertical_aperture_mm=dim_new,
        actual_A115_locator_inside_gap_mm=[round(min(width),4),round(max(width),4)],four_soft_pad_plane_probes=len(samples),
        real_A115_pad_to_ring_display_clearance_mm=[round(min(samples),4),round(max(samples),4)],
        clear_vertical_removal_states=6,actual_open_carry_loop_rays=handles,
        front_inner_arch_height_bounds_mm=[round(min(shields),3),round(max(shields),3)],
        no_infant_use_safety_or_actual_fit_claims=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Independent digital reducer, reduced hole and A115 shown only as exact geometric context. No infant/child depicted. No working retention, wet surface, use, capacity, installation or universal-fit claims."
    O[0]["reference"]="IKEA TOSSIG / OXO Tot Sit Right product photography establishes product type only. Original U-style tactile loops, continuous apron, color and front relief."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(d),flush=True)

def insert(out,sc,O):
    b=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(path115(out)),merge_vertices=True)
    S=[o for o in sc.objects if o not in b]
    p=[o for o in S if LID_PIVOT in o.name]
    if len(p)!=1 or sum(OLD_SEAT in o.name for o in S)!=1:raise ValueError("exact A115 adult seat or lid hinge absent")
    q=p[0]
    T=Matrix.Rotation(-80*pi/180,4,"X")
    q.matrix_world=q.matrix_world@T
    for o in S:
        if "静态清水面" in o.name:bpy.data.objects.remove(o,do_unlink=True)
        else:o.name="Dry staging only "+o.name
    W=Matrix.Translation((0.,Y0,Z0))
    for o in O.values():o.matrix_world=W@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    f=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    w=f.data.materials[0].node_tree.nodes["Principled BSDF"]
    w.inputs["Base Color"].default_value=(.096,.078,.066,1.);w.inputs["Roughness"].default_value=.922
    w.inputs["Specular IOR Level"].default_value=.22
    f.location.z=-.02120
    if view=="underside":
        W=Matrix.Rotation(pi,4,"Y")
        for o in O.values():o.matrix_world=W@o.matrix_world
        f.location.z=-.061
    elif view=="nested":
        f.location.z=-.00020;insert(out,sc,O)
    V={"hero":((.411,-.487,.420),(0.,-.003,.001),.575,.87),
       "underside":((-.307,-.270,.455),(0.,.001,-.006),.572,.86),
       "nested":((.486,-.728,.926),(0.,-.063,.492),.706,.82)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.55,"underside":-1.65,"nested":-1.80}[view]
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Strength"].default_value=.191;bg.inputs["Color"].default_value=(.259,.222,.183,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            off=(-.290,-.297,.440) if view!="nested" else (-.401,-.515,.440)
            o.data.energy=87. if view!="nested" else 112.
            o.data.size=.367;o.data.size_y=.172;o.data.color=(1.,.916,.809)
        elif o.location.y>0:
            off=(.325,.186,.350)
            o.data.energy=48.6 if view!="nested" else 62.
            o.data.size=.298;o.data.size_y=.152;o.data.color=(.871,.947,1.)
        else:
            off=(.328,-.372,.204);o.data.energy=21.2
            o.data.size=.246;o.data.size_y=.133
        o.location=tuple(v+k for v,k in zip(A,off));orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","underside","nested"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:p.error("invalid revision or render quality")
    q=a.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
