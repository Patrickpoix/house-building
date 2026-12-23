"""Juniper Rail | H392 original magnetic-alignment seam guide block.

Dry sewing notion: flat underside magnet representations, a genuinely
straight cloth fence and a small open removal tab with checked empty arcs.
No field strength, operating instructions, machine compatibility or fit claim.
"""
from pathlib import Path
from math import sin,cos,pi
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H392"
REFS=("https://prymamericas.com/products/dritzmagseamguide ; "
      "https://www7.janome.co.jp/global/wp-content/uploads/bulletin/JTM-1134-Magnetic-seam-guide.pdf")
O={}
BODY="Sage hard shell with real hollow underside recess"
EDGE="Continuous rectangular straight rounded cloth fence"
ARM="Rose bronze continuous thumb lift eye with open window"
PADS=("Leading","Trailing")
MY=(-.0118,.0118)
MX=.00325
EX=-.01238
def E(t):
    t=np.clip(t,0.,1.)
    return t*t*t*(t*(t*6-15)+10)

def cat(P,shape=.5,n=52):
    Q=[np.asarray(v,dtype=float) for v in P];Q=[2*Q[0]-Q[1],*Q,2*Q[-1]-Q[-2]]
    R=[]
    for i in range(len(Q)-3):
        A,B,C,D=Q[i:i+4]
        v=(0.,np.linalg.norm(B-A)**shape,np.linalg.norm(C-B)**shape,np.linalg.norm(D-C)**shape)
        t0,t1,t2,t3=np.cumsum(v)
        t=np.linspace(t1,t2,n,endpoint=False)[:,None]
        A1=(t1-t)/(t1-t0)*A+(t-t0)/(t1-t0)*B
        A2=(t2-t)/(t2-t1)*B+(t-t1)/(t2-t1)*C
        A3=(t3-t)/(t3-t2)*C+(t-t2)/(t3-t2)*D
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2
        B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3
        R.extend((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    R.append(Q[-2])
    return np.asarray(R)

def resample(P,step=.00118):
    q=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    r=np.linspace(0.,q[-1],1+int(q[-1]/step))
    V=np.stack([np.interp(r,q,p) for p in P.T],axis=1)
    return r,V


def corner(W,H,r,i,N=28):
    r=min(r,W*.94,H*.94)
    q=(i//N)%4;a=pi*.5*(q+(i%N)/(N-1))
    return ((W-r)*(1 if q in (0,3) else -1)+r*cos(a),(H-r)*(1 if q in (0,1) else -1)+r*sin(a))

def stack(P,fn,ring=112,c=True):
    V=[fn(p,j) for p in P for j in range(ring)];F=[];U=[]
    J=len(P)
    for i in range(J if c else J-1):
        a=(i+1)%J
        for j in range(ring):
            k=(j+1)%ring;F.append((i*ring+j,i*ring+k,a*ring+k,a*ring+j))
            U.append(((j/ring,i/J),((j+1)/ring,i/J),((j+1)/ring,(i+1)/J),(j/ring,(i+1)/J)))
    if not c:
        for i in (0,J-1):
            f=len(V);V.append(tuple(np.mean(V[i*ring:(i+1)*ring],axis=0)))
            for j in range(ring):
                k=(j+1)%ring;F.append((i*ring+j,i*ring+k,f))
                U.append(tuple((.5+.45*cos(2*pi*t/ring),.5+.45*sin(2*pi*t/ring)) for t in (j,k))+((.5,.5),))
    return V,F,U

def around_x(P,y,z,N=140,c=True):
    return stack(P,lambda p,i:(p[0],y+p[1]*cos(2*pi*i/N),z+p[1]*sin(2*pi*i/N)),N,c)

def frame(V):
    T=np.gradient(V,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    b=np.cross(T[0],(0.,0.,1.))
    if np.linalg.norm(b)<.15:b=np.eye(3)[np.argmin(np.abs(T[0]))]
    b-=T[0]*np.dot(b,T[0]);b/=np.linalg.norm(b)
    N=[]
    for t in T:
        b=b-t*np.dot(b,t);b/=np.linalg.norm(b);N.append(b.copy())
    N=np.asarray(N);return N,np.cross(T,N)

def tubular(a,V,W,H,N=44,inner=None):
    X,Y=frame(V);u=np.linspace(0.,2*pi,N,endpoint=False)
    def r(wa,ha):
        return (V[:,None,:]+X[:,None,:]*np.asarray(wa)[:,None,None]*np.cos(u[None,:,None])+
                Y[:,None,:]*np.asarray(ha)[:,None,None]*np.sin(u[None,:,None])).reshape(-1,3)
    J=len(V);K=J*N;Z=r(W,H)
    if inner is not None:Z=np.vstack((Z,r(inner,inner)))
    verts=[tuple(v) for v in Z];F=[];UV=[]
    for layer in range(1 if inner is None else 2):
        for i in range(J-1):
            for j in range(N):
                k=(j+1)%N;f=(i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j)
                F.append(tuple(layer*K+t for t in f[::1 if layer==0 else -1]))
                u0=((j/N,i/(J-1)),((j+1)/N,i/(J-1)),((j+1)/N,(i+1)/(J-1)),(j/N,(i+1)/(J-1)))
                UV.append(u0[::1 if layer==0 else -1])
    for i in (0,J-1):
        if inner is None:
            w=len(verts);verts.append(tuple(V[i]))
        for j in range(N):
            k=(j+1)%N
            if inner is None:
                F.append((i*N+j,i*N+k,w));p=(.5,.5)
            else:
                F.append((i*N+j,i*N+k,K+i*N+k,K+i*N+j));p1=(.18,.44);p2=(.19,.46)
            UV.append(((.5+.45*cos(2*pi*j/N),.5+.45*sin(2*pi*j/N)),(.5+.45*cos(2*pi*k/N),.5+.45*sin(2*pi*k/N)))+
                      ((p,) if inner is None else (p1,p2)))
    return verts,F,UV

def line(P,w,h=None,step=.0025):
    a,V=resample(cat(P),step)
    return tubular(a,V,np.full(len(a),w),np.full(len(a),h if h is not None else w),36)

def zloft(P,N=25,x=0.,y=0.):
    def f(p,i):
        z,W,H,r=p;a,b=corner(W,H,r,i,N);return (x+a,y+b,z)
    return stack(P,f,4*N,False)

def body():
    P=((.00067,.0112,.0247,.00385),(.0011,.0121,.02573,.00465),(.0022,.01282,.02612,.00493),
       (.0048,.01297,.02598,.00515),(.00669,.01263,.0252,.00485),(.00898,.01169,.02489,.00476),
       (.01039,.0099,.02275,.0044),(.01092,.00812,.0208,.0039),
       (.01097,.00689,.01911,.00353))
    # Annular deck opening, reversed out of underside toward a slightly
    # raised inner ceiling; sole hardware stays visually distinct.
    Q=((.00072,.0104,.0227,.00315),(.00067,.01074,.02378,.00327),*P,
       (.01096,.00492,.01785,.00363),(.01073,.00212,.0144,.00143),(.00968,.00165,.0101,.00097))
    # To avoid a hidden attachment change in the high deck, draw a plain
    # blind undercut in the actual base profile, no volumetric magnet field.
    S=[(.00472,.00848,.0208,.0032),(.00454,.00925,.0220,.0033),(.00386,.00995,.02279,.00342),
       (.00148,.01029,.02300,.0039),(.00094,.01043,.02312,.00417),*Q[1:-1]]
    return zloft(S,29,.0059,0.)

def fence():
    P=((.00045,.00121,.02369,.00087),(.00070,.00154,.02430,.00111),
       (.00148,.00194,.02450,.00123),(.0064,.00194,.02455,.00124),
       (.00728,.00173,.02428,.00108),(.00802,.00138,.02330,.00094),
       (.00815,.00102,.02263,.0008))
    return zloft(P,38,EX)

def web():
    P=((.0016,.00195,.02210,.00138),(.0024,.00288,.02315,.00219),
       (.00645,.00286,.02344,.00231),(.00754,.00184,.0225,.00152))
    return zloft(P,22,-.00932,0.)

def cup(y):
    P=[(.00052,.00698),(.00115,.00681),(.00388,.00681),(.00448,.0065),
       (.00508,.00597),(.00528,.0057),(.00566,.00679),(.00528,.00745),
       (.00461,.00789),(.00232,.00830),(.00091,.00807),(.00053,.00770)]
    return stack(P,lambda p,i:(MX+p[1]*cos(2*pi*i/104),y+p[1]*sin(2*pi*i/104),p[0]),104,True)

def insert(y):
    P=((.00027,.00585),(.00041,.00633),(.00066,.00660),(.00268,.00659),
       (.00349,.00642),(.00412,.00644),(.00468,.00536))
    return stack(P,lambda p,i:(MX+p[1]*cos(2*pi*i/96),y+p[1]*sin(2*pi*i/96),p[0]),96,False)

def back_glue(y):
    P=((.00454,.00459),(.00472,.00554),(.00517,.00636),(.00556,.0063),(.00577,.00576))
    return stack(P,lambda p,i:(MX+p[1]*cos(2*pi*i/96),y+p[1]*sin(2*pi*i/96),p[0]),96,False)

def heel_catch():
    P=[(.0021,.0188,.0079),(.0030,.0228,.0096),(.008,.0240,.01004),(.0123,.0225,.0095)]
    a,V=resample(cat(P),.00064);u=a/a[-1]
    R=.00135+.00071*np.sin(pi*u)**.58
    return tubular(a,V,R,R*.67,38)

def loop():
    # Single closed-surface arch with genuinely open underside finger space.
    P=[(-.0015,.0223,.00832),(-.0029,.0278,.0109),(-.0010,.033,.0134),
       (.0033,.0358,.0156),(.0090,.0353,.0156),(.0131,.0322,.0135),
       (.0141,.0269,.0109),(.0122,.0223,.0083)]
    a,V=resample(cat(P),.00049);u=a/a[-1]
    r=.00148+.00024*np.sin(pi*u)
    return tubular(a,V,r,r*.84,40)

def heel_foot(s):
    x=.0055+s*.00686
    return zloft(((.00703,.00218,.00283,.00189),(.00796,.00281,.0034,.00225),
                  (.00916,.00299,.00356,.00232),(.01028,.00274,.00329,.00209)),19,x,.02221)

def inlay(j):
    y=j*.0059
    P=[(.0018,y-.0012,.010918),(.0054,y-.00005,.010974),(.0094,y+.00045,.010963)]
    a,V=resample(cat(P),.00043)
    return tubular(a,V,np.linspace(.00033,.00025,len(a)),np.full(len(a),.000165),24)

@lru_cache(maxsize=1)
def specs():
    Q=[(BODY,body(),"sage",2),(EDGE,fence(),"steel",2),("Contiguous contoured cloth fence carrier web",web(),"steel",2),
       (ARM,loop(),"bronze",2),("Rose bronze relief under the lifting loop",heel_catch(),"bronze",2),
       ("Left small encapsulated removal-eye anchor",heel_foot(-1),"sage",2),
       ("Right small encapsulated removal-eye anchor",heel_foot(1),"sage",2)]
    for i,p in enumerate(PADS):
        Q.extend(((p+" visible warm metal socket wall",cup(MY[i]),"steel",0),
                  (p+" magnet form matte face",insert(MY[i]),"dark",2),
                  (p+" inner cup inset",back_glue(MY[i]),"bronze",2)))
    for i in (-1,0,1):Q.append((f"Surface maker inlay petal {i+2}",inlay(i),"bronze",2))
    return tuple(Q)

def materials(out):
    N=640;Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    rng=np.random.default_rng(392);g=rng.normal(size=X.shape)
    pat=.0049*g+.004*np.sin(2*pi*(111*X+178*Y))
    steel=.016*np.sin(2*pi*(163*X+.35*np.sin(6*Y)))+.0065*g
    mesh=.0084*g+.0021*np.cos(2*pi*(193*Y+17*X))
    Q=(("sage","Warm light sage cast covering",(.251,.286,.174),.585,.12,pat),
       ("steel","Satin warm pewter cloth datum metal",(.334,.296,.230),.456,.66,steel),
       ("bronze","Copper wood-tone grip anchors",(.374,.203,.101),.493,.59,None),
       ("dark","Muted graphite flush ferrite form",(.132,.102,.075),.745,.16,mesh))
    O.clear()
    for k,n,c,r,m,v in Q:
        a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
        q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.215
        if v is not None:
            C=np.clip(np.asarray(c)[None,None,:]+v[:,:,None]*np.asarray((.96,.81,.62)),0.,1.).astype(np.float32)
            im=image_from_values("H392 "+k,C,out/(k+".png"),"sRGB")
            s=a.node_tree.nodes.new("ShaderNodeTexImage");s.image=im;s.interpolation="Linear"
            a.node_tree.links.new(s.outputs["Color"],q.inputs["Base Color"])
        O[k]=a

def assess(Q,V,touch):
    edge=Q[EDGE];deck=Q[BODY]
    F=[];Zr=[];hidden=[];grip=0;seat=0
    for y in np.linspace(-.02051,.02051,77):
        for z in np.linspace(.00163,.00625,11):
            q=edge.ray_cast((-.028,y,z),(1,0,0),.035)[0]
            if q is None or not -.01434<q[0]<-.01428:
                raise ValueError(("constant straight fabric-side datum plane",y,z,q))
            F.append(float(q[0]))
    for x0 in np.linspace(.0001,.0077,11):
        for y in np.linspace(-.01803,.01803,23):
            z=deck.ray_cast((x0,y,-.008),(0,0,1),.026)[0]
            if z is None or not .00465<z[2]<.00481:
                raise ValueError(("real blind underside pocket ceiling not painted",x0,y,z))
            hidden.append(z[2])
    for j,p in enumerate(PADS):
        y=MY[j]
        disk=Q[p+" magnet form matte face"];socket=Q[p+" visible warm metal socket wall"]
        for t in np.linspace(0,2*pi,47,endpoint=False):
            u=cos(t);v=sin(t);p0=(MX+u*.0048,y+v*.0048,-.008)
            r=disk.ray_cast(p0,(0,0,1),.012)[0]
            if r is None or not .000255<r[2]<.000350:raise ValueError(("exposed lower magnet form contact plane",j,t,r))
            Zr.append(float(r[2]))
            for z in (.00139,.00293):
                a=socket.ray_cast((MX,y,z),(u,v,0.),.0094)[3]
                b=disk.ray_cast((MX,y,z),(u,v,0.),.0094)[3]
                if a is None or b is None or not .00019<a-b<.00043:
                    raise ValueError(("annular inset magnet cup outside separate matte disk",p,t,z,a,b))
                seat+=1
        if touch(p+" magnet form matte face",p+" visible warm metal socket wall"):
            raise ValueError(("cup wall must stay independently clear of magnet form",p))
    D0=Q[ARM]
    for x in np.linspace(.0021,.0089,17):
        for y in np.linspace(.02645,.0308,13):
            if D0.ray_cast((x,y,.003),(0,0,1),.022)[0] is not None:
                raise ValueError(("lift opening cannot be sealed by solid brass",x,y))
            grip+=1
    for a,b in ((BODY,"Contiguous contoured cloth fence carrier web"),(EDGE,"Contiguous contoured cloth fence carrier web"),
                (BODY,"Left small encapsulated removal-eye anchor"),(BODY,"Right small encapsulated removal-eye anchor"),
                (ARM,"Left small encapsulated removal-eye anchor"),(ARM,"Right small encapsulated removal-eye anchor"),
                (PADS[0]+" inner cup inset",PADS[0]+" magnet form matte face"),
                (PADS[1]+" inner cup inset",PADS[1]+" magnet form matte face"),
                (PADS[0]+" visible warm metal socket wall",PADS[0]+" inner cup inset"),
                (PADS[1]+" visible warm metal socket wall",PADS[1]+" inner cup inset")):
        if not touch(a,b):raise ValueError(("independent details not captured",a,b))
    return {"parallel_straight_edge_datum_rays":len(F),"facet_flatness_witness_mm":round(np.ptp(F)*1e3,8),
            "true_cap_ceiling_witnesses":len(hidden),"two_flush_magnet_surfaces_witnesses":len(Zr),
            "circular_mag_insert_housing_geometry_rays":seat,"independent_open_lift_tab_rays":grip}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H392 curved enclosing plate and straight datum surface UV")
    d.materials.append(O[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for a,uv in zip(p.loop_indices,U[j]):L.data[a].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def audit_mesh(o,fmt):
    b=bmesh.new()
    b.from_mesh(o.data)
    if fmt!="glb":
        return b
    # glTF splits display normals and UVs into vertex records. Blender's
    # importer only rejoins position+normal. Check canonical geometric
    # connectivity position-exactly without altering the rendered mesh/UVs.
    representative={};mapping={};ix={}
    for v in b.verts:
        p=tuple(v.co)
        if not all(np.isfinite(p)):
            raise ValueError(f"non-finite GLB position in {o.name}")
        q=representative.get(p)
        if q is None:
            representative[p]=v
            ix[v]=len(representative)-1
        else:
            mapping[v]=q
            ix[v]=ix[q]
    faces=set();edge={}
    for face in b.faces:
        f=tuple(ix[v] for v in face.verts)
        key=tuple(sorted(f))
        if len(set(f))!=len(f) or key in faces:
            raise ValueError(f"collapsed or duplicated geometric GLB face in {o.name}")
        faces.add(key)
        for a,c in zip(f,f[1:]+f[:1]):
            h=(min(a,c),max(a,c))
            n,w=edge.get(h,(0,0))
            edge[h]=(n+1,w+(1 if a<c else -1))
    if any(v!=(2,0) for v in edge.values()):
        raise ValueError(f"geometric GLB seam not closed or inconsistently wound in {o.name}")
    if mapping:
        bmesh.ops.weld_verts(b,targetmap=mapping)
        if len(b.verts)!=len(representative) or len(b.faces)!=len(faces) or len(b.edges)!=len(edge):
            raise ValueError(f"exact GLB adjacency restoration changed geometry in {o.name}")
    return b

def audit(out,fmt):
    _,OB=load(out,fmt);target={n:k for n,g,m,k in specs()}
    if set(OB)!=set(target):raise ValueError(f"expected standalone magnetic seam guide: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid seam guide component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (31.<dm[0]<36. and 59.<dm[1]<66. and 15.<dm[2]<19.):
        raise ValueError(f"unexpected freestanding sewing notion envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated seam-guide components or original maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Original static sewing notion, dry geometry only; no actual magnetic force, compatibility, sewing or use."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original magnet-shaped guide block appearance, a true tactile cloth edge and isolated flush components. Digital geometry only; machine not included."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view=="base":
        R=Matrix.Translation((0.,0.,.038))@Matrix.Rotation(2.04,4,"X")
        for o in OB.values():o.matrix_world=R@o.matrix_world
    elif view=="edge":
        # Small inert metal coupon and swatch, not an accepted sewing machine
        # part, no needle, mounting hardware, or equipment interaction.
        for k,c,rr,m in (("photo-coupon",(.256,.236,.191),.548,.60),("photo-cloth",(.382,.205,.124),.836,.0),
                        ("photo-seam",(.391,.330,.228),.801,.0)):
            a=bpy.data.materials.new(k);a.use_nodes=True;a.diffuse_color=(*c,1.)
            q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
            q.inputs["Metallic"].default_value=m;q.inputs["Roughness"].default_value=rr;O[k]=a
        model("Photo only machined steel flat throat swatch",
              zloft(((-.0032,.0476,.0408,.0068),(-.0027,.0486,.0412,.0071),
                     (-.0014,.0490,.0415,.0073),(.00002,.04855,.0413,.0071)),20,-.017,-.00243),"photo-coupon",None)
        model("Photo only finished edge cinnamon linen swatch",
              zloft(((.000099,.0216,.0298,.00042),(.00052,.02215,.0303,.00048),
                     (.00288,.0223,.0305,.0005),(.00320,.02192,.03004,.00041)),18,-.03692,0.),"photo-cloth",None)
        for j,y in enumerate(np.arange(-.021,.023,.00122)):
            a=np.linspace(y-.00039,y+.00039,7)
            V=np.stack((np.full_like(a,-.0214),a,.00312+.00021*np.sin(np.linspace(0.,pi,7))),axis=1)
            W=np.full_like(a,.000086)
            model(f"Photo only fine seam witness {j+1}",tubular(a,V,W,W,12),"photo-seam",None)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.0020
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.075,-.081,.086),(.002,.003,.006),.087,.877,-2.15,.061),
       "base":((.062,.072,.096),(.004,-.006,.033),.094,.892,-2.18,.063),
       "edge":((-.022,-.096,.072),(-.017,.000,.004),.096,.87,-2.26,.067),
       "lift":((.066,.064,.052),(.006,.023,.011),.054,.884,-2.14,.042)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"];k.inputs["Strength"].default_value=.13
    k.inputs["Color"].default_value=(.241,.203,.169,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.1,-.72,.92);l.data.energy=484*side;l.data.size=.79*s0;l.data.size_y=.41*s0;l.data.color=(1.,.914,.832)
        elif l.location.y>0:
            o=(.75,.96,.80);l.data.energy=381*side;l.data.size=.72*s0;l.data.size_y=.43*s0;l.data.color=(.876,.940,1.)
        else:
            o=(1.13,-.43,.45);l.data.energy=158*side;l.data.size=.73*s0;l.data.size_y=.47*s0;l.data.color=(1.,.937,.867)
        if view=="edge":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","base","edge","lift"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    q=a.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
