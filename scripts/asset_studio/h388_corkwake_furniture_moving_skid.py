"""Corkwake | H388 independent temporary furniture-moving skid.

One removable soft-support carpet-slider prop, not an installed furniture
foot. Digital geometry only; no real load, fit, traction or use claim.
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

ID="H388"
REFS=("https://ezmoves.com/products/ezmoves-pro-for-soft-surfaces6-3-4-x-11-1-2-4-set ; "
      "https://www.shepherdhardware.com/product/3-inch-reusable-slide-glide-furniture-mover-pads-black-4-pack")
O={}
SHELL="Continuous true dished and double swept polymer shoe"
SEAT="Independent shallow mottled foam cradle"
WEAR="Broad central walking contact skid insert"
LOOP="Soft terracotta open pickup eye"
BIND=("Left heel tab tapered throat","Right heel tab tapered throat")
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

def shape(z,W,H,S,i,N):
    a=2*pi*i/N;u=cos(a);v=sin(a)
    x=W*np.sign(u)*abs(u)**.66*(1.+.029*v*v)
    y=H*np.sign(v)*abs(v)**.79*(1.-.052*u*u+.019*cos(2*a))
    z=z+S*abs(u)**5*(1.-.09*v*v)
    return x,y,z

def body(P,N=176,cy=0.,cx=0.,cz=0.):
    return stack(P,lambda p,i:(shape(*p,i,N)[0]+cx,shape(*p,i,N)[1]+cy,shape(*p,i,N)[2]+cz),N,False)

def shoe():
    return body(((.00030,.027,.015,.00007),(.00057,.0465,.0260,.00025),
                 (.00142,.0594,.0326,.0025),(.00390,.0718,.0406,.0063),
                 (.00650,.0770,.0443,.0097),(.00910,.0778,.0453,.0095),
                 (.01190,.07605,.0447,.0085),(.01375,.0739,.0419,.0079),
                 (.01421,.0706,.0381,.0072),(.01337,.0677,.03626,.0064),
                 (.0117,.066,.0343,.0052),(.00913,.0621,.0304,.00366),
                 (.00767,.054,.0268,.00152),(.00713,.037,.0185,.00038),
                 (.00701,.0245,.0127,.00012)))

def foam():
    return body(((.00755,.025,.01248,.00014),(.0078,.03537,.01732,.00026),
                 (.00837,.05244,.02565,.00125),(.00931,.06043,.02919,.0031),
                 (.01158,.06467,.03285,.00469),(.01319,.06665,.03427,.0053),
                 (.01448,.06588,.03353,.00513),(.01568,.06325,.03216,.00467),
                 (.0160,.05721,.02927,.0039),(.01566,.04622,.0239,.00211),
                 (.01496,.0291,.01581,.00068),(.01468,.0121,.00723,.00017)),192,cz=-.00109)

def underside():
    return body(((.00004,.025,.014,.00001),(.000123,.0381,.0212,.00009),
                 (.00046,.04975,.0272,.00043),(.00101,.0548,.0293,.00086),(.00158,.0542,.02885,.00098),
                 (.00235,.04992,.02613,.00057),(.00241,.0345,.01805,.00010),(.00240,.0213,.01104,.00003)),168)

def tab():
    P=[(.0678,-.0183,.0175),(.07345,-.0182,.0183),(.0822,-.0167,.0207),
       (.0918,-.0123,.0231),(.0965,-.0046,.0238),(.0965,.0055,.024),
       (.0923,.0119,.0234),(.08232,.017,.0217),(.0732,.0188,.0189),(.0676,.0192,.0177)]
    a,V=resample(cat(P),.00078);u=a/a[-1];W=.00325+.00065*np.sin(pi*u)**.87
    H=.00192+.00026*np.sin(pi*u)
    return tubular(a,V,W,H,44)

def stops(side):
    x=.06960;y=side*.0189
    G=((.0164,.00636,.00331,.0022),(.0176,.00685,.0038,.00230),(.0191,.00672,.00379,.00239),
       (.0203,.00623,.00352,.00220),(.0214,.00571,.00312,.00199),(.0223,.0052,.00275,.00179))
    def f(t,i):
        z,W,H,R=t;a,b=corner(W,H,R,i,21)
        return (x+a,y+b,z+a*.23)
    return stack(G,f,84,False)

def tread(j):
    y=j*.00640
    P=[(-.0359,y-.0008,.01547),(-.0228,y-.00125,.01522),(-.0111,y,.01482),
       (.0022,y+.00163,.01464),(.0201,y+.00074,.0150),(.0363,y-.00011,.0156)]
    a,V=resample(cat(P),.00102);V[:,2]-=.00109;u=a/a[-1]
    return tubular(a,V,.00050+np.sin(pi*u)*.0001,.00052+np.sin(pi*u)*.00026,18)

@lru_cache(maxsize=1)
def specs():
    Q=[(SHELL,shoe(),"linen",2),(SEAT,foam(),"green",2),(WEAR,underside(),"dark",2),(LOOP,tab(),"clay",2),
       (BIND[0],stops(-1),"linen",2),(BIND[1],stops(1),"linen",2)]
    Q.extend((f"Soft cushion shallow oblique traction bead {j+4}",tread(j),"toast",2) for j in range(-3,4))
    return tuple(Q)

def palette():
    return (("linen","Soft ivory sand low gloss skid shell",(.422,.319,.216),.503,.08),
            ("green","Warm olive fine molded foam supported seat",(.159,.183,.102),.823,.0),
            ("dark","Silky dark walnut molded runner underside",(.119,.084,.056),.543,.0),
            ("clay","Clay-red flexible pickup strap",(.404,.144,.074),.727,.0),
            ("toast","Bare toasted olive grain traction weave",(.208,.212,.121),.861,.0))

def materials(out):
    N=768;Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    rng=np.random.default_rng(388);F=rng.normal(size=X.shape)
    fleck=.0053*F+.007*np.sin(2*pi*(X*118+Y*147))
    pores=.016*F+.005*np.cos(2*pi*(X*152+Y*37))+.023*(rng.random(X.shape)>.95)
    silk=.0061*F+.0048*np.sin(2*pi*(X*168+Y*13))
    O.clear()
    for k,n,c,r,m in palette():
        a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
        q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.21
        d={"linen":fleck,"green":pores,"dark":silk}.get(k)
        if d is not None:
            b=np.clip(np.asarray(c)[None,None,:]+d[:,:,None]*np.asarray((.96,.79,.56)),0.,1.).astype(np.float32)
            im=image_from_values("H388 "+k,b,out/(k+".png"),"sRGB")
            t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=im;t.interpolation="Linear"
            a.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
        O[k]=a

def assess(T,V,touch):
    S=T[SHELL];F=T[SEAT];C=T[WEAR]
    cups=[];bases=[];angles=[];eye=0
    for x in np.linspace(-.031,.031,19):
        for y in np.linspace(-.014,.014,15):
            p=S.ray_cast((x,y,.025),(0,0,-1),.04)[3]
            q=F.ray_cast((x,y,.025),(0,0,-1),.030)[3]
            z=C.ray_cast((x,y,-.003),(0,0,1),.020)[3]
            if p is None or q is None or z is None or not .0056<p-q<.0094 or not .00300<z<.00385:
                raise ValueError(("broad temporary support has distinct base within the shell",x,y,p,q,z))
            cups.append(p-q);bases.append(z)
    for j in (-1,1):
        for x in np.linspace(.058,.0701,25):
            for y in np.linspace(-.0093,.0093,9):
                # Go from underside so foam cannot mask heel lift on shoe.
                o=S.ray_cast((j*x,y,-.002),(0,0,1),.025)[0]
                if o is None or not .00194<o[2]<.0126:raise ValueError(("continuous upswept nose",j,x,y,o))
                angles.append(o[2])
    for x in np.linspace(.078,.087,13):
        for y in np.linspace(-.006,.007,11):
            t=T[LOOP].ray_cast((x,y,.032),(0,0,-1),.022)[0]
            if t is not None:raise ValueError(("temporary pick-up open eye occluded",x,y,t))
            eye+=1
    for a,b in ((SHELL,WEAR),(SHELL,SEAT),(SHELL,BIND[0]),(SHELL,BIND[1]),(LOOP,BIND[0]),(LOOP,BIND[1])):
        if not touch(a,b):raise ValueError(("unexpected separated assembly surfaces",a,b))
    f=V[SEAT]
    if np.ptp(f[:,0])<.131 or np.ptp(f[:,1])<.067:raise ValueError("must be a separate wide cradle, not fixed heel cap")
    return {"broad_extra_cradle_support_rays":len(cups),"matching_contiguous_outer_sole_rays":len(bases),
            "true_positive_two_ends_nose_lift_witness":len(angles),"dry_open_pickup_eyehole_rays":eye,
            "rise_visual_shell_range_mm":[round(min(angles)*1e3,5),round(max(angles)*1e3,5)],
            "upper_cushion_height_above_shell_mm":[round(min(cups)*1e3,5),round(max(cups)*1e3,5)]}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H388 cupped perimeter and tactile face UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected isolated moving skid shell: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid broad furniture-moving skid piece {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (170.<dm[0]<184. and 86.<dm[1]<97. and 24.<dm[2]<30.):
        raise ValueError(f"unexpected loose carpet skid envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated moving skid parts or three packed surface maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Temporary loose digital furniture skid only; no weight rating, traction, suitability, or instruction."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original loose furniture-moving skid with broad double-curved underside, recessed foam seat and detachable-use silhouette; not a fitted furniture foot."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def scenery():
    A=[("photo only light ash sawn leg",(.345,.222,.121),.58),("photo only terracotta linen sample",(.171,.103,.081),.845)]
    for k,c,r in A:
        a=bpy.data.materials.new(k);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Roughness"].default_value=r;q.inputs["Base Color"].default_value=(*c,1.);O[k]=a
    def prism(P,x,y,N=25):
        def c(p,i):
            z,W,H,R=p;a,b=corner(W,H,R,i,N);return (x+a,y+b,z)
        return stack(P,c,4*N,False)
    P=((.01428,.0135,.01275,.0036),(.0172,.0147,.0137,.0038),
       (.0337,.01485,.0139,.0037),(.0675,.01655,.0146,.0040),(.1009,.0170,.0152,.0048),
       (.1213,.01855,.01602,.00515),(.1225,.017,.01493,.00468))
    model("photo wood display leg, no furniture exported",prism(P,-.018,.002),A[0][0],None)
    Q=((-.006,.1549,.112,.0123),(-.0044,.156,.1127,.0128),
       (-.0021,.1585,.1133,.0124),(.000019,.1571,.1131,.01235),(.00007,.1558,.1125,.01235))
    model("photo dry linen backdrop sample",prism(Q,0.,0.),A[1][0],None)

def stage(OB,view):
    if view=="sole":
        M=Matrix.Translation((0.,0.,.096))@Matrix.Rotation(2.19,4,"Y")
        for o in OB.values():o.matrix_world=M@o.matrix_world
    elif view=="context":
        scenery()
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.000015
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.174,-.207,.173),(.009,0.,.014),.218,.85,-2.16,.134),
       "sole":((-.145,-.206,.198),(-.005,.004,.089),.239,.87,-2.23,.117),
       "context":((.162,-.208,.114),(.010,.0004,.040),.232,.82,-2.20,.147)}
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
        if view=="sole":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","sole","context"),default="hero")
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
