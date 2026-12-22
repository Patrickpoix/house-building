"""H354 independent stick-on pair of terminal lid impact cushions.

OEM type evidence: Roper Rhodes SP17583 separates lid cushions from ring
pads, and Kohler separately identifies rotary soft-close hinges. Original
soft two-stage cup, through side vents, inner seat and thin backer. This is
not a rotary hinge, does not slow the whole lid arc, and does not make claims
about noise reduction, adhesive force, spring performance, universal fit,
loads, actual installation or safety. A115 is retained unchanged.
"""
from pathlib import Path
from functools import lru_cache
from math import sin,cos,pi
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H354"
N=160
M={}
RX=.00752
RY=.01635
XH=.1176
YH=-.2381
ZATT=.451953
PY=.160
PZ=.490
EYE=.000189
A115_SEAT="坐便器_独立座圈"
A115_LID="坐便器_铰接上盖"
A115_JOINT="坐便器_盖板缓降转轴"
A115_BASE="坐便器_连体陶瓷壳与盆腔"
PAIRS=((0.,.146),(-.12,.315),(-.25,.515),(-.43,.800),(-.64,1.),(-.93,1.))
VENT=(14,66,117)
PITCH=2*pi/N

def qstep(x):
    x=max(0.,min(1.,float(x)));return x*x*(3.-2.*x)

def around(n,k=True):
    return [(i,(i+1)%n) for i in range(n if k else n-1)]

def sb(s):
    return s*.0128,s*.0045

def oval(r,z,a):
    return r*RX*np.sign(cos(a))*abs(cos(a))**.78,r*RY*np.sign(sin(a))*abs(sin(a))**.82,z

def capsule(zs,N0=N,fn=None,solid=False):
    V=[];F=[];U=[]
    for z,r in zs:
        for i in range(N0):
            a=2*pi*i/N0
            V.append(oval(r,z,a) if fn is None else fn(r,z,a))
    n=len(zs)
    for j,k in around(n,not solid):
        for a,b in around(N0):
            F.append((j*N0+a,j*N0+b,k*N0+b,k*N0+a))
            U.append(((j/n,a/N0),(j/n,(a+1)/N0),((j+1)/n,(a+1)/N0),((j+1)/n,a/N0)))
    if solid:
        for q in (0,n-1):
            z=len(V);V.append(tuple(np.mean(V[q*N0:(q+1)*N0],axis=0)))
            for a,b in around(N0):
                F.append((q*N0+a,q*N0+b,z))
                U.append(((.5+.48*cos(a*2*pi/N0),.5+.48*sin(a*2*pi/N0)),(.5+.48*cos(b*2*pi/N0),.5+.48*sin(b*2*pi/N0)),(.5,.5)))
    return V,F,U,[0]*len(F)

def bumper():
    o=((.000147,.89),(.00028,.947),(.00044,.987),(.00066,.999),(.00105,.992),
       (.00158,.975),(.00218,.929),(.00285,.846),(.00326,.808),(.00367,.718),
       (.00403,.614),(.00444,.447),(.00456,.272),(.00458,.090))
    p=((.000154,.791),(.00024,.803),(.00044,.814),(.00066,.827),(.00105,.834),
       (.00158,.806),(.00218,.75),(.00285,.682),(.00312,.619),(.00339,.518),
       (.00364,.406),(.00377,.343),(.00388,.219),(.00392,.083))
    M=len(o);B=N*M;V=[];F=[];UV=[]
    for s,A in enumerate((o,p)):
        for h,(z,r) in enumerate(A):
            for j in range(N):
                a=j*PITCH
                v=next((q for q in VENT if q-4<=j<=q+4),None)
                if 4<=h<=7 and v is not None:
                    if 4<h<7 and v-4<j<v+4:V.append(None);continue
                    ww=(j-v)/4;tt=(h-5.5)/1.5
                    m=max(abs(ww),abs(tt));n0=(abs(ww)**4+abs(tt)**4)**.25
                    f=m/max(n0,1.e-8)
                    a=(v+ww*f*4)*PITCH
                    z0=.001915+.00083*tt*f;dz=z0-z
                else:z0=z;dz=0.
                shape=.0118*qstep((z-.0024)/.0018)*max(0.,cos(13*a+.53))**2 if s==0 else 0.
                # The upper molded lobes make the cup direction readable. The
                # lower oval footprint remains flat against the backer.
                V.append(oval(r+shape+(dz / .012 if v is not None and 4<=h<=7 else 0.),z0,a))
    def face(p):
        F.append(tuple(p))
        UV.append(tuple((.5+V[i][0]/.016,.5+V[i][1]/.034) for i in p))
    for o0 in (0,B):
        for h,k in around(M,False):
            for j,q in around(N):
                if 4<=h<7 and any(a-4<=j<a+4 for a in VENT):continue
                face((o0+h*N+j,o0+h*N+q,o0+k*N+q,o0+k*N+j))
    for j,k in around(N):face((j,k,B+k,B+j))
    for a in (0,B):
        b=a+(M-1)*N;f=len(V);V.append((0.,0.,V[b][2]))
        for j,k in around(N):face((b+j,b+k,f))
    for a in VENT:
        Q=[(h,a-4) for h in range(4,7)]+[(7,j) for j in range(a-4,a+4)]+[(h,a+4) for h in range(7,4,-1)]+[(4,j) for j in range(a+4,a-4,-1)]
        for i,j in around(len(Q)):
            q,k=Q[i];d,e=Q[j];a0=q*N+k;b=d*N+e
            face((a0,b,B+b,B+a0))
    ix={k:i for i,k in enumerate(j for j,t in enumerate(V) if t is not None)}
    V=[q for q in V if q is not None];F=[tuple(ix[i] for i in p) for p in F]
    return V,F,UV,[0]*len(F)

def backup():
    P=((.000128,.548),(.000172,.585),(.000233,.594),(.000531,.578),
       (.00085,.549),(.00131,.522),(.00170,.487),(.00217,.459),(.00268,.437),
       (.00299,.397),(.00309,.344),(.003071,.313),(.00294,.284),(.00263,.279),
       (.00196,.309),(.00104,.384),(.00046,.434),(.000181,.445))
    return capsule(P,solid=False,N0=124)

def base():
    return capsule(((.000012,.116),(.000012,.633),(.000012,.917),(.000024,.978),
           (.000071,.999),(.000151,1.0),(.000221,.976),(.000219,.798),(.000221,.528),
           (.000221,.175)),N0=152,solid=True)

def dot():
    P=((.00453,.085),(.00450,.159),(.00448,.231),(.00452,.258),(.00463,.257),
       (.00470,.244),(.00477,.221),(.004802,.181),(.00482,.121),(.00483,.059))
    def fn(r,z,a):
        x,y,z=oval(r,z,a);return x*.89,y*.762,z
    return capsule(P,N0=120,fn=fn,solid=True)

def parts():
    out=[]
    for s,k in ((-1.,"left"),(1.,"right")):
        x,y=sb(s)
        for n,g,j in (("vented soft dome",bumper(),"sage"),("secondary inner cup",backup(),"copper"),
                     ("thin adhesive carrier",base(),"ochre"),("frosted contact dot",dot(),"copper")):
            V,F,U,M0=g
            out.append((ID+" "+k+" "+n,([(a+x,b+y,c) for a,b,c in V],F,U,M0),(j,)))
    return out

def crushed(p,fac):
    x,y,z=p
    return x,y,z if z<=EYE else EYE+(z-EYE)*fac

def seatpose(s,deg):
    x,y=sb(s)
    T=Matrix.Translation((s*XH,YH,ZATT))@Matrix.Rotation(pi,4,"Y")@Matrix.Translation((-x,-y,0.))
    return axis(deg)@T

def axis(deg):
    return Matrix.Translation((0.,PY,PZ))@Matrix.Rotation(deg*pi/180.,4,"X")@Matrix.Translation((0.,-PY,-PZ))

def fixture_path(out):return out.parents[2]/"A115"/"A115.glb"

@lru_cache(maxsize=3)
def exact_fixture(path):
    with path.open("rb") as f:
        a,b,n,z,k=struct.unpack("<4sIIII",f.read(20))
        if a!=b"glTF" or b!=2 or n!=path.stat().st_size:raise ValueError("actual project A115 GLB invalid")
        d=json.loads(f.read(z));k,z=struct.unpack("<II",f.read(8));U=f.read(k)
        if z!=0x004e4942:raise ValueError("missing actual stable reference buffer")
    N0=d["nodes"];parents={j:i for i,n in enumerate(N0) for j in n.get("children",[])}
    def read(i):
        n=d["accessors"][i];k=d["bufferViews"][n["bufferView"]]
        dt={5126:"<f4",5125:"<u4",5123:"<u2",5121:"<u1"}[n["componentType"]];q={"SCALAR":1,"VEC3":3}[n["type"]]
        if k.get("byteStride",q*np.dtype(dt).itemsize)!=q*np.dtype(dt).itemsize:raise ValueError("actual mesh data appears reencoded")
        return np.frombuffer(U,dtype=dt,count=q*n["count"],offset=k.get("byteOffset",0)+n.get("byteOffset",0)).reshape(-1,q)
    def part(i):
        n=N0[i];j=i;a=np.zeros(3)
        while j is not None:
            k=N0[j]
            if any(p in k for p in ("rotation","scale","matrix")):raise ValueError("actual A115 reference basis changed")
            a+=k.get("translation",(0.,0.,0.));j=parents.get(j)
        V=[];F=[]
        for n in d["meshes"][n["mesh"]]["primitives"]:
            v=(read(n["attributes"]["POSITION"])+a)[:,[0,2,1]].copy();v[:,1]*=-1
            q=len(V);V.extend(tuple(p) for p in v)
            F.extend(tuple(q+int(j) for j in f) for f in read(n["indices"]).reshape(-1,3))
        return V,F
    D={n["name"]:part(i) for i,n in enumerate(N0)
       if "mesh" in n and (n["name"] in (A115_LID,A115_SEAT,A115_BASE) or "座圈受压脚垫" in n["name"])}
    if len(D)!=7:raise ValueError("original lid/seat and 4 bearing seat feet must remain equivalent")
    if any(not (.4159<min(x[2] for x in g[0])<max(x[2] for x in g[0])<.421) for n,g in D.items() if "脚垫" in n):
        raise ValueError("original under-seat pads no longer act on ceramic-only plane")
    return D

def shade(k,n,c,r,m):
    x=bpy.data.materials.new(ID+" "+n);x.use_nodes=True;x.diffuse_color=(*c,1.)
    p=x.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=x.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.309
    M[k]=x;return x

def materials(out):
    shade("sage","soft smoked sage elastomer dome",(.178,.247,.164),.665,.0)
    shade("copper","caramel pale copper matte contact inserts",(.366,.181,.108),.565,.022)
    shade("ochre","tawny sand adhere-carrier film",(.285,.213,.144),.622,.005)
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1024,dtype=np.float32)[None,:];v=u.T
    a=.661+.062*np.cos(2*pi*(281*u+137*v))*np.sin(2*pi*(219*u-261*v))+.017*np.sin(2*pi*(361*u+311*v))
    b=.586+.049*np.cos(2*pi*(247*u+131*v))*np.sin(2*pi*(239*u-317*v))+.028*np.sin(2*pi*(11*u+443*v))
    A=image_from_values(ID+" minute powder of exterior green silicone",a,T/"sage-cup-matte-roughness.png","Non-Color")
    B=image_from_values(ID+" muted low gloss contact detail",b,T/"ocher-lid-micro-satin.png","Non-Color")
    for k,v in M.items():
        n=v.node_tree;r=n.nodes.new("ShaderNodeTexImage");r.image=A if k=="sage" else B
        n.links.new(r.outputs["Color"],n.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,keys):
    v,f,uv,m=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Cast bellows detail and separate contact film")
    for k in keys:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.material_index=m[j];p.use_smooth=len(p.vertices)==4
        for i,u in zip(p.loop_indices,uv[j]):L.data[i].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None,f=1.):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@Vector(crushed(tuple(v.co),f)) for v in o.data.vertices],
                                 [tuple(p.vertices) for p in o.data.polygons])

def raw(g,W=None):
    V,F=g
    if W is not None:V=[W@Vector(p) for p in V]
    return BVHTree.FromPolygons(V,F,all_triangles=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update();sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=8:raise ValueError("actual pair has eight editable components, no original fixture parts")
    n0=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-16 for f in b.faces):
            raise ValueError("invalid mounted cushion source topology "+n)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        goal=-4 if "vented" in n else 0 if "secondary" in n else 2
        if chi!=goal or not o.data.uv_layers.active:raise ValueError(f"true domed vent/cup or UV texture topology missing {n,chi,goal}")
        n0+=len(b.verts);b.free()
    xyz=np.asarray([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(xyz,axis=0)*1e3
    if not (40.3<dm[0]<42.0 and 40.9<dm[1]<43. and 4.77<dm[2]<4.86):
        raise ValueError(f"unexpected paired matte terminal bumper dimensions {dm}")
    Z=exact_fixture(fixture_path(out))
    seat=raw(Z[A115_SEAT]);ceramic=raw(Z[A115_BASE]);lid=raw(Z[A115_LID])
    nominal_gap=[];closure_gap=[];vent=0;inner=0;web=[]
    get=lambda k,t:next(o for n,o in O.items() if (k+" "+t) in n)
    for s,k in ((-1.,"left"),(1.,"right")):
        P=tree(get(k,"vented"));B0=tree(get(k,"secondary"));C=tree(get(k,"thin adhesive"));F0=tree(get(k,"frosted"))
        if not(P.overlap(C) and B0.overlap(C) and P.overlap(F0)) or P.overlap(B0):
            raise ValueError(f"carrier, cup, vented pad and cap must retain distinct contacts {k}")
        x,y=sb(s)
        for a in VENT:
            t=a*PITCH
            q=oval(.76,.001915,t);p=oval(1.12,.001915,t)
            d=np.subtract(q,p);d/=np.linalg.norm(d)
            g=oval(.871,.001915,t);l=np.subtract(g,p)
            for dt in (-.000085,0.,.000085):
                if P.ray_cast((x+p[0],y+p[1],p[2]+dt),d,np.linalg.norm(l)+.0012)[0] is not None:
                    raise ValueError(f"the true side vent in standalone cup is blocked {a,dt}")
                vent+=1
            hi=oval(1.12,.00314,t)
            w=P.ray_cast((x+hi[0],y+hi[1],hi[2]),d,.010)[0]
            if w is None:raise ValueError("vent is not bounded by molded cup wall")
            web.append(w)
        for a in np.linspace(0,2*pi,16,endpoint=False):
            q=oval(.65,.0,a)
            p=P.ray_cast((x+q[0],y+q[1],-.00097),(0.,0.,1.),.0058)[0]
            if p is None or not .0011<p[2]<.0042:raise ValueError("soft dome lost its genuinely hollow cavity")
            inner+=1
        for dx in (-.006,-.003,0.,.003,.006):
            for dy in (-.0107,-.0063,0.,.0063,.0107):
                q=(s*XH+dx,YH+dy,.493)
                A=seat.ray_cast(q,(0.,0.,-1.),.071)[0]
                B=lid.ray_cast((q[0],q[1],.436),(0.,0.,1.),.043)[0]
                if A is None or B is None or not .00095<B[2]-A[2]<.00108:
                    raise ValueError("actual A115 lid landing datum differs from the measured simple flat 1mm gap")
                nominal_gap.append((B[2]-A[2])*1e3)
    for theta,f in PAIRS:
        L=raw(Z[A115_LID],axis(theta))
        for n,o in O.items():
            side=-1. if "left" in n else 1.
            W=seatpose(side,theta)@o.matrix_world;D=tree(o,W,f)
            if any(D.overlap(t) for t in (L,seat,ceramic)):
                raise ValueError(f"terminal cushion CAD presentation clips original unmodified cover, ring or bowl {n,theta,f}")
        for s,k in ((-1.,"left"),(1.,"right")):
            C=get(k,"frosted");W=seatpose(s,theta)@C.matrix_world
            V=np.array([tuple(W@Vector(crushed(tuple(v.co),f))) for v in C.data.vertices])
            z=float(V[:,2].min())
            x,y=V[V[:,2].argmin(),:2]
            q=seat.ray_cast((x,y,.491),(0.,0.,-1.),.057)[0]
            if q is None or not .000028<z-q[2]<.0057:raise ValueError(f"terminal profile cannot clear the original landing plane {theta,s,z,q}")
            closure_gap.append((z-q[2])*1e3)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f0:
            a,b,n,k,z=struct.unpack("<4sIIII",f0.read(20))
            if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("invalid H354 GLB")
            d=json.loads(f0.read(k))
        imgs=d.get("images",[])
        if len(imgs)!=2 or any("bufferView" not in a for a in imgs):raise ValueError("portable finishing maps not packed")
    return dict(format=fmt,world_pair_dimensions_mm=dm.round(4).tolist(),closed_parts=len(O),welded_vertices=n0,
        physical_through_vents=6,true_vent_ray_checks=vent,actual_solid_vent_edge_witnesses=len(web),
        actual_under_dome_cavity_rays=inner,terminal_geometric_pose_checks=len(PAIRS),
        original_A115_parts=7,original_A115_seat_under_ring_load_pads=4,original_1mm_lid_gap_samples=len(nominal_gap),
        old_gap_mm=[round(min(nominal_gap),5),round(max(nominal_gap),5)],
        staged_closed_nearest_lid_cushion_to_unchanged_old_ring_mm=round(min(closure_gap),5),
        audio_or_loss_force_or_real_adhesion_not_tested=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Standalone terminal contact cushioning pair, not a rotary hinge cartridge. Geometric stages only, no acoustic test, measured cushioning, adhesive retention, hardware safety or fit universality."
    O[0]["refs"]="Roper Rhodes SP17583 independent lid cushions and Kohler separately identified rotary damping function. Original digital compound two-stage domes and adhesives."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(d),flush=True)

def contextual(out,sc,O):
    old=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(fixture_path(out)),merge_vertices=True)
    geo=[o for o in sc.objects if o not in old];h=[o for o in geo if A115_JOINT in o.name]
    if len(h)!=1:raise ValueError("actual A115 lid pivot artifact missing")
    w=h[0]
    w.matrix_world=w.matrix_world@Matrix.Rotation(-17*pi/180.,4,"X")
    for o in geo:
        if "静态清水面" in o.name:bpy.data.objects.remove(o,do_unlink=True)
        else:o.name="Temporary dry A115 "+o.name
    for n,o in O.items():
        s=-1 if "left" in n else 1
        o.matrix_world=seatpose(s,-17.)@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    q=out/f"{fmt}-{view}-{px}.png"
    if q.exists():raise FileExistsError(q)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.098,.074,.060,1.);p.inputs["Roughness"].default_value=.91
    p.inputs["Specular IOR Level"].default_value=.21
    floor.location.z=0.
    if view=="section":
        for n,o in O.items():
            if "right vented" in n:o.location+=Vector((.016,.013,.009))
            if "right frosted" in n:o.location+=Vector((.014,.013,.014))
            if "left" in n:o.location+=Vector((-.003,-.005,.00034))
    elif view=="installed":
        floor.location.z=-.003;contextual(out,sc,O)
    V={"hero":((.034,-.052,.040),(0.,0.,.002),.065,.79),
       "section":((.046,-.045,.049),(.005,.004,.007),.085,.76),
       "installed":((.189,-.484,.529),(.0,-.210,.542),.370,.78)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.68,"section":-1.74,"installed":-1.93}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.18
    w.inputs["Color"].default_value=(.248,.215,.188,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if view=="installed":
            if o.location.x<0:
                o.location=(-.245,-.322,.699);o.data.energy=25.8;o.data.size=.143;o.data.size_y=.101
            elif o.location.y>0:
                o.location=(.235,-.267,.518);o.data.energy=16.6;o.data.size=.132;o.data.size_y=.065
            else:
                o.location=(.194,-.422,.502);o.data.energy=8.2;o.data.size=.131;o.data.size_y=.089
        else:
            if o.location.x<0:
                o.location=(-.043,-.054,.063);o.data.energy=1.12;o.data.size=.066;o.data.size_y=.029
            elif o.location.y>0:
                o.location=(.048,.035,.060);o.data.energy=.83;o.data.size=.053;o.data.size_y=.024
            else:
                o.location=(.055,-.039,.026);o.data.energy=.43;o.data.size=.040;o.data.size_y=.019
        orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(q);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","section","installed"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:p.error("invalid revision or render quality")
    p0=a.project.resolve()
    if not (p0/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=p0/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
