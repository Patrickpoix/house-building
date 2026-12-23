"""Chamfer Finch | H393 cabinet pull paired-hole positioning jig.

This replaces the duplicate drain hair tool candidate under the existing
H393 identifier. Inert 3D cabinet-face layout prop, no drill bit or hardware
operation. One guide body, two genuine independently movable sleeve assemblies,
one edge-datum fence with original warm-format relief scales.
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

ID="H393"
REFS=("https://www.kregtool.com/shop/cabinet-solutions/cabinet-drawer-shelf-jigs/cabinet-hardware-jig/KHI-PULL.html ; "
      "https://www.kregtool.com/on/demandware.static/-/Library-Sites-RefArchSharedLibrary/default/dw88d362b7/custom-form/kreg-catalog-volume-35.pdf#page=61")
O={}
X=(-.048,.048)
Y=.008
IDXS=(-1,1)
NAMES=("Left","Right")
FRAME="Open sage spine with full through travel race"
FENCE="Continuous walnut cabinet edge datum shoulder"
POD=(" exposed captive lower boot ring"," free bore core sleeve"," sunburst dark olive top lock head"," tiny soft bronze clash trim")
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

def rect(P,x=0.,y=0.,n=30,c=False):
    def f(p,i):
        z,W,H,r=p;a,b=corner(W,H,r,i,n);return x+a,y+b,z
    return stack(P,f,4*n,c)

def round_(P,x,y,N=86,c=False,inset=0.):
    def f(p,i):
        z,r=p;a=2*pi*i/N
        r=r+inset*cos(18*a)
        return x+r*cos(a),y+r*sin(a),z
    return stack(P,f,N,c)

def core_frame():
    # Closed perimeter, inner profile is continuous all the way through.
    P=((.00694,.1226,.0358,.0077),(.00738,.1254,.0378,.0089),(.0089,.12648,.0384,.0089),
       (.0124,.12631,.0383,.0089),(.01419,.1252,.0371,.00805),(.01553,.1236,.0359,.00739),
       (.01594,.1220,.03458,.00708),(.01579,.1130,.01567,.0057),(.01559,.11159,.01442,.00574),
       (.01469,.10961,.01278,.00534),(.00929,.10929,.01225,.00517),(.00791,.1106,.01354,.00595),
       (.00723,.11230,.01432,.00618))
    return rect(P,n=44,c=True,x=0.,y=Y)

def cast_rail(s):
    y=Y+s*.0208
    return rect(((.01361,.1054,.00399,.0035),(.0142,.1093,.0049,.0046),(.01561,.1116,.00609,.00479),
                 (.01748,.1106,.00566,.00457),(.01822,.1084,.00483,.00426),(.01836,.10656,.00426,.00377)),0.,y,32)

def fence():
    P=((-.0184,.1107,.00598,.0054),(-.01765,.11343,.00798,.0069),(-.01654,.11485,.00870,.00734),
       (-.01379,.11485,.00870,.00735),(.0012,.11485,.0087,.00734),(.00762,.11485,.0087,.00734),
       (.0100,.11372,.00825,.00722),(.01158,.1119,.00777,.00687),(.01219,.10882,.00664,.00599))
    return rect(P,0.,-.0498,40)

def inner_backing():
    P=((-.0164,.1034,.00245,.00211),(-.0154,.1057,.00267,.00237),(-.0131,.1072,.00262,.00244),
       (-.0014,.10634,.00264,.00226),(.00566,.10454,.00231,.00193))
    return rect(P,0.,-.0435,28)

def guide_rail(s):
    x=s*.093
    return rect(((.00676,.0052,.03412,.0043),(.00796,.0064,.0355,.00504),(.0096,.0072,.03644,.00605),
                 (.0168,.00734,.03644,.00613),(.01816,.00721,.03558,.00582),(.01853,.00611,.03412,.00525)),x,-.029,31)

def locking_puck(s):
    x=s*.093;y=-.0089
    return round_(((.01745,.00978),(.0178,.01147),(.0187,.01237),
                   (.02519,.01233),(.02649,.01162),(.02724,.01048)),x,y,112,inset=.00052)

def end_plug(s):
    return rect(((.01169,.00785,.00866,.0058),(.01305,.00958,.01021,.00704),(.0189,.00960,.01014,.00714),
                 (.02177,.00845,.00968,.00687),(.0229,.00726,.00846,.0059)),s*.115,.008,30)

def born_guide(x):
    # Straight uninterrupted central hole, neither the end nor the start is capped.
    P=((.00242,.00366),(.00359,.00320),(.0262,.00320),(.02711,.00368),(.0278,.00475),
       (.02708,.0067),(.02604,.00703),(.02004,.00762),(.01645,.00946),
       (.00712,.00904),(.0032,.00763),(.00242,.00688))
    return round_(P,x,Y,132,True)

def boot(x):
    P=((.00191,.00465),(.00291,.00426),(.00433,.00408),(.00594,.00418),
       (.00672,.00457),(.00687,.01086),(.00576,.01248),(.00401,.01261),
       (.00255,.01170),(.00191,.01050))
    return round_(P,x,Y,112,True)

def thumb(x):
    P=((.0179,.00686),(.01855,.00662),(.02206,.00644),(.02381,.00660),
       (.02627,.00701),(.02673,.01079),(.02568,.01325),(.02403,.01429),
       (.0191,.01429),(.01767,.01375),(.01677,.0124),(.01673,.00927))
    return round_(P,x,Y,126,True,inset=.00059)

def trim(x):
    P=((.02648,.00466),(.02671,.0044),(.02721,.00438),(.02773,.00460),
       (.02773,.00861),(.02748,.00929),(.02657,.00939),(.02628,.00883))
    return round_(P,x,Y,100,True)

def mark(x,h):
    p=((.01797,.00041,h-.00021,.00032),(.01818,.00059,h,.00042),(.01866,.00059,h,.00042),
       (.01878,.00034,h-.00025,.00034))
    return rect(p,x,.03014,13)

def arrow():
    P=[(-.00513,.034,.0185),(0.,.03003,.0185),(.00513,.034,.0185)]
    a,V=resample(cat(P),.00061);w=np.full(len(a),.00084)
    return tubular(a,V,w,w*.47,32)

@lru_cache(maxsize=1)
def specs():
    P=[(FRAME,core_frame(),"olive",0),(FENCE,fence(),"wood",2),
       ("True inset charcoal non-slip face rib",inner_backing(),"dark",2),
       ("Lower sandstone position scale pilot",cast_rail(-1),"bar",2),
       ("Upper sandstone position scale pilot",cast_rail(1),"bar",2),
       ("Raised true center datum arrow",arrow(),"bronze",2)]
    for j,p in enumerate(NAMES):
        x=X[j];s=IDXS[j]
        P.extend(((p+" parallel shoulder adjustment runner",guide_rail(s),"brown",2),
                  (p+" outside end stop tile",end_plug(s),"olive",2),
                  (p+" fence thumb lock puck",locking_puck(s),"bronze",2),
                  (p+POD[0],boot(x),"brown",0),(p+POD[1],born_guide(x),"steel",0),
                  (p+POD[2],thumb(x),"olive",0),(p+POD[3],trim(x),"bronze",0)))
    P.extend((f"True raised alignment demarcation mark {j+20}",mark(j*.0048,.00278 if j%5==0 else .00152),"bronze",2)
             for j in range(-18,19))
    return tuple(P)

def materials(out):
    N=768;Y0,X0=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(393)
    n=rng.normal(size=X0.shape)
    wood=.032*np.sin(2*pi*(Y0*20 + .23*np.sin(6*X0)))+.012*np.cos(2*pi*(Y0*81 + .37*np.cos(7*X0)))+.006*n
    poly=.0067*n+.00275*np.cos(2*pi*(139*X0+176*Y0))
    metal=.013*np.cos(2*pi*(170*X0 + .14*np.sin(8*Y0)))+.0041*n
    Q=(("wood","Satin warm charred walnut datum fence",(.327,.157,.072),.61,.02,wood),
       ("olive","Deep silty green jig spine with satin tablet texture",(.146,.198,.131),.644,.08,poly),
       ("bar","Muted sandstone graduated pilot rail",(.387,.303,.195),.681,.12,None),
       ("brown","Quiet walnut cast slide support and captive boot",(.213,.132,.081),.634,.12,None),
       ("bronze","Burnished honey-brown lockwheel and ticks",(.395,.227,.112),.458,.64,None),
       ("steel","Warm grey satin through-guide tube",(.411,.390,.346),.441,.71,metal),
       ("dark","Dry charcoal suede grip insert",(.106,.081,.061),.801,.0,None))
    O.clear()
    for k,q,c,r,m,v in Q:
        a=bpy.data.materials.new(name=q);a.use_nodes=True;a.diffuse_color=(*c,1.)
        t=a.node_tree.nodes["Principled BSDF"];t.inputs["Base Color"].default_value=(*c,1.)
        t.inputs["Roughness"].default_value=r;t.inputs["Metallic"].default_value=m
        t.inputs["Specular IOR Level"].default_value=.218
        if v is not None:
            C=np.clip(np.asarray(c)[None,None,:]+v[:,:,None]*np.asarray((.91,.71,.53)),0.,1.).astype(np.float32)
            I=image_from_values("H393 "+k,C,out/(k+".png"),"sRGB")
            w=a.node_tree.nodes.new("ShaderNodeTexImage");w.image=I;w.interpolation="Linear"
            a.node_tree.links.new(w.outputs["Color"],t.inputs["Base Color"])
        O[k]=a

def assess(T,V,posed,over):
    F=T[FRAME];B=T[FENCE]
    through=0;positive=0;wall=[];bores=0;gaps=0;almost=0
    for x in np.linspace(-.0978,.0978,67):
        for y in (.0018,.0051,.0074,.008,.0101,.0152):
            if F.ray_cast((x,y,.025),(0,0,-1),.024)[0] is not None:
                raise ValueError(("linear adjustment opening is a true through-race",x,y))
            through+=1
        for y in (-.0114,.0277):
            if F.ray_cast((x,y,.024),(0,0,-1),.026)[0] is None:
                raise ValueError(("rail border unfilled positive control",x,y))
            positive+=1
        for z in (-.010,-.007,-.004,.0021,.00516):
            q=B.ray_cast((x,-.025,z),(0,-1,0),.035)[0]
            if q is None or not -.04111<q[1]<-.04108:
                raise ValueError(("orthogonal cabinet fence witness",x,z,q))
            wall.append(q[1])
    for p,x,s in zip(NAMES,X,IDXS):
        G=T[p+POD[1]]
        for d in np.linspace(0,2*pi,96,endpoint=False):
            fi=(cos(d),sin(d),0.)
            for z in (.0064,.0104,.0162,.0218,.0256):
                q=G.ray_cast((x,Y,z),fi,.012)[3]
                if q is None or not .00318<q<.00323:raise ValueError(("uninterrupted actual sleeve wall",p,d,z,q))
                bores+=1
        for zz in np.linspace(0.,2*pi,57,endpoint=False):
            O=(x+.00231*cos(zz),Y+.00231*sin(zz),.036)
            if any(T[p+k].ray_cast(O,(0,0,-1),.038)[0] is not None for k in POD):
                raise ValueError(("guide pin axis not open through all visible pieces",p,zz))
            almost+=1
        for d in np.linspace(-.011,.029,15):
            for k in POD:
                if F.overlap(posed(p+k,s*d)):raise ValueError(("independently positioned return blocks obstructed",p,k,d))
            gaps+=1
        for a,b in ((p+POD[0],p+POD[1]),(p+POD[1],p+POD[2]),(p+POD[1],p+POD[3]),
                    (p+" parallel shoulder adjustment runner",FRAME),(p+" parallel shoulder adjustment runner",p+" fence thumb lock puck"),
                    (p+" parallel shoulder adjustment runner",FENCE),(p+" outside end stop tile",FRAME)):
            if not over(a,b):raise ValueError(("visible guide piece must remain retained",a,b))
    for a,b in ((FENCE,"True inset charcoal non-slip face rib"),(FRAME,"Lower sandstone position scale pilot"),
                (FRAME,"Upper sandstone position scale pilot")):
        if not over(a,b):raise ValueError(("positive seating",a,b))
    return {"true_linear_slot_rays":through,"positive_slot_wall_samples":positive,"square_edge_datum_witnesses":len(wall),
            "true_axial_sleeve_wall_rays":bores,"open_guide_through_stack_rays":almost,
            "independent_dry_slide_positions":gaps,"fixture_datum_plane_flatness_mm":round(np.ptp(wall)*1e3,8),
            "static_nominal_sleeve_center_separation_mm":round((X[1]-X[0])*1000.,5)}

def located(o,d):
    r=Matrix.Translation((d,0.,0.))@o.matrix_world
    return BVHTree.FromPolygons([r@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H393 axial jig and true edge datum UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected isolated cabinet pull positioning jig: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid cabinet template component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (251.<dm[0]<256. and 109.<dm[1]<123. and 42.<dm[2]<48.):
        raise ValueError(f"unexpected double-sleeve cabinet template envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda n,d:located(OB[n],d),lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated jig cases or original maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Original domestic fitting jig shape, no drill, actual mounting compatibility, strength or operating instructions."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original cabinet pull hole placement jig with two independent crosswise sleeve assemblies and a flat orthogonal fence; static geometric display only."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view=="range":
        for s,p in zip(IDXS,NAMES):
            T=Matrix.Translation((s*.027,0.,0.))
            for k in POD:
                o=OB[p+k];o.matrix_world=T@o.matrix_world
    elif view=="bench":
        c=(.385,.274,.162)
        a=bpy.data.materials.new("Photo-only warm ash solid edge witness");a.use_nodes=True
        a.diffuse_color=(*c,1.);q=a.node_tree.nodes["Principled BSDF"]
        q.inputs["Base Color"].default_value=(*c,1.);q.inputs["Roughness"].default_value=.705
        O["sample"]=a
        P=((-.0149,.146,.0685,.00332),(-.0138,.147,.0692,.0041),(.00016,.147,.0692,.0041),
           (.00156,.1464,.06854,.0033))
        model("Photo only cabinet panel with no pre-drilled holes",rect(P,0.,.02808,22),"sample",None)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.01875
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.252,-.239,.237),(.005,-.013,.008),.325,.824,-2.18,.214),
       "range":((.032,-.107,.309),(.000,.002,.009),.300,.719,-2.26,.184),
       "bench":((.201,.169,.223),(.020,-.008,.009),.322,.822,-2.22,.201),
       "bore":((.101,-.101,.130),(.043,.006,.013),.122,.860,-2.18,.094)}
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
        if view=="bore":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","range","bench","bore"),default="hero")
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
