"""Flueleaf | H389 original narrow radiator-fin dry dusting brush.

A very flat, long, gently bent hand-dusting strip on a coated flexible-looking
shaft; materially separate from the room duster and circular kitchen brush.
No heating, airflow, operating or compatibility claims.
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

ID="H389"
REFS=("https://www.redecker.de/en/radiator-brush-510161 ; "
      "https://andreejardin.com/products/brosse-radiateur ; "
      "https://www.leifheit.com/en-en/dusters/16246/radiator-cleaner-duster-flat/41216")
O={}
G="Dished oiled cherry flat-palm grip with blind shaft socket"
C="Flexibility silhouette coated continuous flat steel core"
TAPE="Woven sewn slim two-face carrier ribbon"
FIB=("Two directional oat feather bristle fields","Sparse cappuccino knitted strands")
NCO=(3040,936)
Z=.01693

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

def curve(y):
    y=np.asarray(y)
    v=(y+.318)/.798
    x=.048*E((y+.165)/.557)-.0123*E((y+.004)/.092)+.0084*E((y-.197)/.19)
    z=Z+np.where(y>.105,0.,.00129*sin(pi*.464)*np.sin(pi*np.clip(v/.51,0,1))**2)
    return np.stack((x,y,z),axis=-1)

def gold(P,N=76,x=0.,z=Z):
    return stack(P,lambda p,i:(x+p[1]*cos(2*pi*i/N),p[0],z+p[2]*sin(2*pi*i/N)),N,False)

def wood():
    P=((-.4526,.01152,.00942),(-.4502,.0154,.01225),(-.4430,.01793,.01439),
       (-.429,.0180,.01444),(-.4056,.01734,.01382),(-.383,.01645,.01302),
       (-.360,.01619,.01238),(-.3419,.01498,.01072),(-.3271,.01348,.00847),
       (-.32065,.01132,.00734),(-.31825,.00754,.0057),(-.31805,.00415,.00360),
       (-.31901,.00344,.00289),(-.3307,.00324,.00265),(-.34748,.0031,.00255),(-.3485,.00257,.00208))
    return gold(P,136)

def ferrule():
    P=((-.3272,.00853,.00649),(-.32342,.00862,.00641),(-.3178,.00804,.00561),(-.3130,.00668,.00470),
       (-.3116,.00459,.00326),(-.3123,.00337,.0026),(-.3191,.003195,.00237),(-.32445,.00331,.00281))
    return stack(P,lambda p,i:(p[1]*cos(2*pi*i/100),p[0],Z+p[2]*sin(2*pi*i/100)),100,True)

def spine():
    y=np.linspace(-.339,.480,600)
    V=curve(y);u=E((y+.307)/.112)
    W=.00296-.00099*u+.00028*E((y-.072)/.249)
    H=.00218-.00109*u+.00023*E((y-.113)/.225)
    return tubular(y,V,W,H,56)

def accent(i):
    y=np.linspace(-.3106,.127,498);C0=curve(y)
    x0,z0=frame(C0)
    t=2*pi*((y+.3106)/.02141)+pi*i
    R=.00191+.00039*(1.-E((y+.3106)/.167))
    q=C0+x0*(R*np.cos(t))[:,None]+z0*(R*.487*np.sin(t))[:,None]
    H=.000372+.000063*np.sin(np.linspace(0,pi,len(y)))
    return tubular(y,q,H,H*.86,12)

def tape():
    y=np.linspace(.0995,.4768,215);u=(y-y[0])/(y[-1]-y[0])
    va=np.full(len(y),.00106);w=(.0036+.00019*np.sin(112*pi*u))*E((u+.044)/.146)*E((1.046-u)/.205)+.00102
    return tubular(y,curve(y),w,va,48)

def seam(s):
    y=np.linspace(.109,.464,235);u=np.linspace(0,1,len(y));P=curve(y);e,d=frame(P)
    w=.0039*(1.-.58*E((u-.84)/.16))*E((u+.076)/.19)
    P=P+e*(s*w)[:,None]+d*(.00017*np.sin(58*pi*u))[:,None]
    A=.00035+.000052*np.sin(96*pi*u)
    return tubular(y,P,A,A*.91,14)

def tip():
    y=np.linspace(.466,.4894,42);u=np.linspace(0,1,len(y));p=curve(y)
    w=(.00235+.00043*np.sin(pi*u))*(1.-.66*E((u-.59)/.41))
    a=(.00128+.00023*np.sin(pi*u))*(1.-.65*E((u-.48)/.52))
    return tubular(y,p,w,a,44)

def hook():
    P=[(-.0087,-.4492,Z),(-.0162,-.4613,Z+.00026),(-.0138,-.4764,Z-.00027),(-.0052,-.4864,Z-.00071),
       (.0052,-.487,Z-.00052),(.013,-.4765,Z),(.0150,-.461,Z+.00036),(.00845,-.4488,Z)]
    a,V=resample(cat(P),.00102);r=.00216+.000057*np.sin(151*a)
    return tubular(a,V,r,r*.73,46)

def hookshoe(s):
    return gold(((-.4540,.00204,.00156),(-.4524,.00264,.00218),(-.4496,.00376,.00277),
                 (-.4475,.00383,.00284),(-.446,.003,.00221)),54,x=s*.0092)

def fins(j):
    rng=np.random.default_rng(38921+j*13);VV=[];FF=[];UU=[]
    for i in range(NCO[j]):
        k=i%2;sg=-1 if k==0 else 1
        w=(i//2+.32+rng.uniform(-.20,.2))/(NCO[j]/2.)
        y=.1071+w*.360
        p=curve(y)
        cz=rng.uniform(-.00073,.00073)
        b=.00278+rng.uniform(-.0007,.00061)
        L=(.0143+.00347*sin(pi*w)+rng.uniform(-.00345,.0020))*E((w+.08)/.187)*E((1.107-w)/.211)
        nt=.0038+rng.uniform(-.0026,.0075);sr=rng.uniform(-.0011,.0011)
        t=np.linspace(0,1,8)
        xx=p[0]+sg*(b+L*t-.0012*t*t);yy=y+nt*t-.00149*np.sin(pi*t)
        zz=Z+cz+sr*t+.00024*np.sin(pi*t)*sin(i*.9313)
        v,f,u=tubular(t,np.stack((xx,yy,zz),axis=1),(.000102+.000066*rng.random())*(1.-.65*t*t),
                      (.000103+.000051*rng.random())*(1.-.65*t*t),6)
        z=len(VV);VV.extend(v);FF.extend(tuple(z+a for a in e) for e in f);UU.extend(u)
    return VV,FF,UU

@lru_cache(maxsize=1)
def specs():
    return ((G,wood(),"wood",2),("Old honey handle socket collar",ferrule(),"bronze",0),(C,spine(),"green",2),
            ("Left coated wire visible coil half",accent(0),"bronze",2),("Right coated wire visible coil half",accent(1),"bronze",2),
            (TAPE,tape(),"tape",2),("Far closed binder seam",seam(-1),"thread",2),("Near closed binder seam",seam(1),"thread",2),
            ("Rounded compliant blunt low profile tip",tip(),"green",2),("Warm cinnamon open hanging loop",hook(),"leather",2),
            ("Left small grip strap fixing",hookshoe(-1),"bronze",2),("Right small grip strap fixing",hookshoe(1),"bronze",2),
            (FIB[0],fins(0),"oat",2*NCO[0]),(FIB[1],fins(1),"thread",2*NCO[1]))

def materials(out):
    N=768;Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(389)
    R=rng.normal(size=X.shape)
    wood=.019*np.sin(2*pi*(X*38+.38*np.sin(Y*7.4)+.18*np.sin(Y*29)))+.012*np.cos(2*pi*(X*91+.25*np.sin(Y*11)))+.005*R
    w=.017*np.sin(2*pi*X*197)*np.cos(2*pi*Y*166)+.008*R
    t=.0066*R+.005*np.sin(2*pi*(X*158+Y*209))
    parts=(("wood","Oiled toasted cherry with fine straight grain",(.461,.227,.102),.53,0.,wood),
           ("bronze","Quiet brushed amber bronze wire and ferrule",(.373,.246,.134),.468,.68,None),
           ("green","Warm grey-green coated leaf shaft",(.168,.196,.115),.659,.07,t),
           ("tape","Muted cocoa tape ground",(.220,.139,.091),.839,0.,w),
           ("oat","Muted straw oat feather fibers",(.464,.357,.247),.902,0.,None),
           ("thread","Sparse toasted cinnamon fiber contrast",(.324,.205,.123),.849,0.,None),
           ("leather","Clay-brown loop embossed tone",(.391,.127,.067),.779,0.,None))
    O.clear()
    for k,n,c,r,m,v in parts:
        a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
        q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.19
        if v is not None:
            a0=np.clip(np.asarray(c)[None,None,:]+v[:,:,None]*np.asarray((1.,.78,.58)),0.,1.).astype(np.float32)
            im=image_from_values("H389 "+k,a0,out/(k+".png"),"sRGB")
            t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=im;t.interpolation="Linear"
            a.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
        O[k]=a

def assess(M,V,over):
    U=M[G];core=M[C];strip=M[TAPE]
    roofs=0;socket=0;entry=[];depth=[];leaf=[]
    for x in np.linspace(-.0018,.0018,23):
        for z in np.linspace(Z-.00119,Z+.00119,11):
            r=U.ray_cast((x,-.303,z),(0,-1,0),.051)[0]
            if r is None or not -.34855<r[1]<-.34844:raise ValueError(("blind shaft socket floor genuinely absent",x,z,r))
            socket+=1
    for y in np.linspace(.135,.425,81):
        x,Y,z=curve(y)
        b=strip.ray_cast((x,y,Z+.0045),(0,0,-1),.008)[0]
        e=core.ray_cast((x,y,Z-.0045),(0,0,1),.008)[0]
        if b is None or e is None:raise ValueError(("paired upper textile and lower core layer missing",y))
        entry.append((b[2]-e[2])*1e3);depth.append(y)
    h=V["Warm cinnamon open hanging loop"];l=h.min(0);q=h.max(0)
    for x in np.linspace(-.006,.006,13):
        for y in np.linspace(-.477,-.4606,19):
            if M["Warm cinnamon open hanging loop"].ray_cast((x,y,Z-.009),(0,0,1),.019)[0] is not None:
                raise ValueError(("blocked hanger",x,y))
            roofs+=1
    for j,n in enumerate(FIB):
        P=V[n];r=P-np.stack((curve(P[:,1])[:,0],P[:,1],np.full(len(P),Z)),axis=1)
        d=np.ptp(P[:,2]);u=r[:,0]
        if not (len(P)>=NCO[j]*39 and .00366<d<.00409 and min(u)<-.016 and max(u)>.016 and np.ptp(P[:,1])>.350):
            raise ValueError(("flattened distinct opposed tuft design lost",n,d,float(min(u)),float(max(u))))
        for k,y in enumerate(np.linspace(.147,.423,35)):
            Q=r[abs(P[:,1]-y)<.0066]
            if not (max(Q[:,0])>.00921 and min(Q[:,0])<-.00921):
                raise ValueError(("planar working field discontinuity",k,n,y))
            leaf.append((min(Q[:,0]),max(Q[:,0])))
    cap=V["Rounded compliant blunt low profile tip"]
    if max(cap[:,1])<.486 or np.ptp(cap[:,2])>.0040:raise ValueError("low profile front toe lost")
    for a,b in ((G,"Old honey handle socket collar"),(C,TAPE),(C,"Rounded compliant blunt low profile tip"),
                (G,"Left small grip strap fixing"),(G,"Right small grip strap fixing"),
                ("Warm cinnamon open hanging loop","Right small grip strap fixing"),
                (FIB[0],TAPE),(FIB[1],TAPE)):
        if not over(a,b):raise ValueError(("floating or mismatched visible junction",a,b))
    return {"true_blind_wood_socket_floor_rays":socket,"running_planar_brush_core_layer_rays":len(entry),
            "first_and_last_ribbon_witness_thickness_mm":[round(min(entry),6),round(max(entry),6)],
            "two_sided_fine_brush_field_witnesses":len(leaf),"fully_open_hanging_loop_rays":roofs,
            "geometry_hair_components":sum(NCO),"max_natural_flattened_brush_thickness_mm":round(1e3*max(np.ptp(V[n][:,2]) for n in FIB),5)}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H389 open tucked fiber and axial grain UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected isolated radiator fin brush: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid curved radiator brush component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (77.<dm[0]<99. and 970.<dm[1]<991. and 27.<dm[2]<36.):
        raise ValueError(f"unexpected radiator brush envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated radiator brush components or packed surface maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Flat planar radiator-brush digital shape only; no heater operation, compatibility, efficacy or use claim."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original curved thin fin-dusting prop with actual flat layered fiber field and closed narrow stem; no operating, cleaning, fit or safety claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(view):
    if view!="fins":return
    # Two cold inert fin coupons, only for dry contextual photography; no
    # radiator model is exported or modified. Open slot near the tip.
    q=bpy.data.materials.new("Photo-only warm chalk fin paint")
    q.use_nodes=True;q.diffuse_color=(.407,.346,.263,1.)
    a=q.node_tree.nodes["Principled BSDF"]
    a.inputs["Base Color"].default_value=(.407,.346,.263,1.)
    a.inputs["Roughness"].default_value=.655;a.inputs["Metallic"].default_value=.25
    O["stage"]=q
    for k,X0 in enumerate((-.038,.024,.086)):
        for s in (-1,1):
            z=Z+s*.00516
            Q=((z-.00294,.0308,.0208,.0044),(z-.00246,.0321,.02146,.00458),
               (z+.00237,.0321,.02146,.00458),(z+.00294,.0308,.0208,.00444))
            def f(p,i):
                a,b=corner(p[1],p[2],p[3],i,18);return (X0+a,.432+b,p[0])
            model(f"Photo-only sample fin segment {k+1} {s}",stack(Q,f,72,False),"stage",None)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.00145
    stage(view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.823,-.472,.589),(.015,-.002,.019),1.073,.60,-2.15,.498),
       "bristles":((.203,.409,.166),(.038,.292,.016),.216,.806,-2.24,.150),
       "fins":((.229,.291,.139),(.040,.389,.017),.238,.818,-2.29,.178),
       "heel":((.188,-.446,.167),(0.,-.417,.016),.201,.793,-2.15,.127)}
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
        if view=="bristles":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","bristles","fins","heel"),default="hero")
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
