"""Juniper Peel | H386 original wallpaper-paste scraper with a rounded plastic insert.

Blender 5.2.3; ordinary home decor maintenance prop, no sharp edge.
BLEND and GLB with independent native/GLB import geometric audits.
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

ID="H386"
REFS=("https://www.rustoleum.com/product-catalog/consumer-brands/zinsser/wallpaper-application-and-removal/paper-scraper ; "
      "https://romandecoratingproducts.com/products/wallpaper-removal-scraper")
O={}
INSERT=("Blunt oatmeal polymer insert","Left polymer locating bump","Right polymer locating bump")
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

def yloft(P,N=24):
    return stack(P,lambda p,i:(corner(p[1],p[2],p[3],i,N)[0],p[0],p[4]+corner(p[1],p[2],p[3],i,N)[1]),4*N,False)

def zloft(P,x=0.,y=0.,N=23):
    return stack(P,lambda p,i:(x+corner(p[1],p[2],p[3],i,N)[0],y+corner(p[1],p[2],p[3],i,N)[1],p[0]),4*N,False)

def loftmetal(P,x,y,N=112):
    return stack(P,lambda p,i:(x+p[1]*cos(2*pi*i/N),y+p[1]*sin(2*pi*i/N),p[0]),N,False)

def cassette():
    # First and last stations are separate capped surfaces; inner return is blind.
    P=[(-.0556,.0173,.0045,.0037,.0139),(-.0541,.0206,.0065,.0058,.0146),
       (-.0498,.0240,.0095,.0061,.0153),(-.035,.0333,.0138,.0092,.0173),
       (-.017,.0544,.0139,.0111,.0162),(0.,.0606,.0130,.0107,.0147),
       (.0094,.0613,.0116,.0094,.0131),(.0181,.0594,.0099,.0083,.0117),
       (.0229,.0571,.00765,.0068,.0115),(.0243,.0552,.00525,.00473,.0116),
       (.0233,.05392,.00324,.0025,.01165),(.02145,.05278,.00234,.00192,.01175),
       (.0140,.0506,.00248,.00191,.0121),(.0035,.0463,.00262,.00213,.0125),
       (-.0052,.0431,.00248,.00213,.0128),(-.0117,.0403,.00221,.00181,.0129),
       (-.0127,.0394,.00128,.00102,.0129)]
    return yloft(P,36)

def insert():
    P=[(-.0078,.0394,.0010,.00085,.01285),(-.0067,.0404,.00123,.00104,.0128),
       (-.0005,.044,.00138,.00108,.01265),(.0094,.0481,.00144,.00112,.01230),
       (.0155,.05015,.00142,.00113,.01199),(.0238,.0518,.00134,.00114,.01139),
       (.0328,.0537,.00135,.00112,.00995),(.0450,.0546,.00136,.00099,.00721),
       (.0495,.0538,.00129,.00094,.00612),(.0512,.0528,.00113,.00099,.00578),
       (.0521,.05145,.00081,.000735,.00561)]
    return yloft(P,34)

def knob(x):
    return loftmetal(((.01282,.0014),(.01303,.00201),(.01338,.00226),
                      (.01404,.0021),(.01423,.00162)),x,.006,52)

def handle():
    # A continuous hand aperture, visibly reinforced bridge and flared two ends.
    P=[(0.,-.049,.0238),(0.,-.056,.0365),(0.,-.054,.0502),(0.,-.042,.0605),
       (0.,-.022,.0652),(0.,-.004,.0630),(0.,.011,.0521),(0.,.013,.0376),(0.,.009,.025)]
    a,V=resample(cat(P),.00139);u=a/a[-1]
    w=.013+.004*(1.-(np.sin(pi*u)**2))
    h=.007+.002*E(abs(u-.5)/.5)
    return tubular(a,V,w,h,52)

def wrap():
    P=[(0.,-.0528,.0498),(0.,-.04199,.0602),(0.,-.022,.0652),(0.,-.0041,.06285),(0.,.00901,.05361)]
    a,V=resample(cat(P),.0014);u=a/a[-1]
    R=.76+.24*np.sin(pi*u)**.37
    w=(.01463+.00015*np.cos(60*pi*u))*R
    h=(.00782+.00012*np.cos(60*pi*u))*R
    return tubular(a,V,w,h,46)

def toe(x):
    return zloft(((.00035,.0095,.0043,.0036),(.00069,.0103,.0048,.004),(.0016,.0115,.0054,.0043),
                  (.00335,.0115,.0055,.0042),(.0041,.0097,.0045,.0037)),x,.0094)

def inset(x):
    return loftmetal(((.0252,.0040),(.0260,.00432),(.0277,.00464),(.0288,.00441),
                      (.02905,.00391),(.0292,.00340)),x,-.003,64)

SHAPE=("Back tongue stop left","Back tongue stop right")
KEEP=("Left captured bronze keeper shoe","Right captured bronze keeper shoe")

def shoe(x):
    return zloft(((.01396,.0021,.0018,.00135),(.01431,.00268,.0020,.00162),(.01530,.00277,.00248,.00189),
                  (.01613,.00269,.00239,.00177),(.01658,.00188,.00175,.00131)),x,.006)

def stop(x):
    return zloft(((.0228,.00475,.003,.0025),(.0235,.00535,.0034,.00283),(.0274,.0054,.00343,.00279),
                  (.0287,.00505,.00301,.00251),(.02915,.00448,.00272,.00239)),x,-.043)

@lru_cache(maxsize=1)
def specs():
    return (("Cinnamon cast body with genuine blind cassette bed",cassette(),"clay",2),
            ("Raised shell hand bridge",handle(),"green",2),
            ("Inset closed micro-ridged hand pad",wrap(),"palm",2),
            (INSERT[0],insert(),"poly",2),
            (INSERT[1],knob(-.029),"poly",2),(INSERT[2],knob(.029),"poly",2),
            ("Left broad olive standoff glide",toe(-.0405),"green",2),
            ("Right broad olive standoff glide",toe(.0405),"green",2),
            ("Left honey retaining recess finial",inset(-.0341),"brass",2),
            ("Right honey retaining recess finial",inset(.0341),"brass",2),
            (SHAPE[0],stop(-.0186),"clay",2),(SHAPE[1],stop(.0186),"clay",2),
            (KEEP[0],shoe(-.029),"brass",2),(KEEP[1],shoe(.029),"brass",2))

def materials(out):
    N=768;Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    rng=np.random.default_rng(386)
    f=rng.normal(size=X.shape)
    clay=.006*f+.0026*np.cos(2*pi*(143*X+135*Y))
    palm=.0085*f+.015*np.sin(2*pi*167*Y)*(.4+.6*np.cos(2*pi*93*X)**2)
    fiber=.0035*f+.006*np.cos(2*pi*(237*X + .12*np.sin(6*pi*Y)))
    palette=(("clay","Cinnamon clay molded housing",(.405,.145,.077),.581,.11,clay),
             ("green","Warm slate-juniper reinforced frame",(.114,.180,.119),.612,.1,None),
             ("palm","Near-ochre olive stippled bridge padding",(.179,.194,.102),.753,0.,palm),
             ("poly","Opaque honey-oat milled polymer insert",(.553,.415,.268),.625,0.,fiber),
             ("brass","Small satin brown brass keeper details",(.424,.258,.117),.472,.62,None))
    O.clear()
    for k,n,c,r,m,v in palette:
        a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
        q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
        q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m
        q.inputs["Specular IOR Level"].default_value=.20
        if v is not None:
            c=np.clip(np.asarray(c)[None,None,:]+v[:,:,None]*np.asarray((1.,.82,.66)),0.,1.).astype(np.float32)
            im=image_from_values("H386 "+k,c,out/(k+".png"),"sRGB")
            t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=im;t.interpolation="Linear"
            a.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
        O[k]=a

def assess(T,V):
    R=T["Cinnamon cast body with genuine blind cassette bed"]
    C=T[INSERT[0]]
    floors=[];mouth=0;checks=[];grips=0
    for x in np.linspace(-.036,.036,57):
        for z in (.01241,.01288,.01337):
            k=R.ray_cast((x,.036,z),(0,-1,0),.075)[0]
            if k is None or not -.01276<k[1]<-.01262:raise ValueError(("real cassette blind stop",x,z,k))
            floors.append(float(k[1]))
    for x in np.linspace(-.037,.037,49):
        for y in (.000183,.005671,.01243,.01904,.02209):
            p=R.ray_cast((x,y,.01284),(0,0,1),.016)[0]
            q=C.ray_cast((x,y,.01884),(0,0,-1),.010)[0]
            r=R.ray_cast((x,y,.01284),(0,0,-1),.013)[0]
            s=C.ray_cast((x,y,.00584),(0,0,1),.010)[0]
            if any(v is None for v in (p,q,r,s)):raise ValueError(("keyed slot wall or opposed face absent",x,y))
            a=float(p[2]-q[2]);b=float(s[2]-r[2])
            if not (.00060<a<.00167 and .00037<b<.00144):
                raise ValueError(("clear plastic cartridge channel",x,y,a,b))
            checks.extend((a,b))
    for x in np.linspace(-.0525,.0525,99):
        r=R.ray_cast((x,.042,.01156),(0,-1,0),.018)[0]
        if r is not None:raise ValueError(("open broad mouth selected occlusion",x,r))
        mouth+=1
    for y in np.linspace(-.037,-.0035,21):
        for z in np.linspace(.036,.0512,9):
            O0=(-.029,y,z)
            if any(T[n].ray_cast(O0,(1,0,0),.058)[0] is not None for n in ("Raised shell hand bridge","Inset closed micro-ridged hand pad")):
                raise ValueError(("hand aperture should pass through",y,z))
            grips+=1
    seats=[]
    for x,n,k in zip((-.029,.029),INSERT[1:],KEEP):
        for i in np.linspace(-.00091,.00091,11):
            A=(x+i,.006,.018);p=T[n].ray_cast(A,(0,0,-1),.008)[0]
            q=T[k].ray_cast((x+i,.006,.012),(0,0,1),.007)[0]
            if p is None or q is None or not .00011<p[2]-q[2]<.00036:
                raise ValueError(("opposed dry capture witness",n,k,i,p,q))
            seats.append((p[2]-q[2])*1000.)
    v=V[INSERT[0]]
    front=v[v[:,1]>.0518]
    d=np.ptp(front,axis=0)
    if not (.100<d[0]<.104 and .00158<d[2]<.00168):
        raise ValueError(("blunt rolled edge",d))
    return {"true_blind_cassette_floor_rays":len(floors),"opposed_seat_wall_witnesses":len(checks),
            "dry_throat_air_clearance_mm":[round(min(checks)*1e3,5),round(max(checks)*1e3,5)],
            "open_mouth_width_rays":mouth,"full_hand_aperture_rays":grips,
            "opposed_keeper_contacts":len(seats),
            "fixed_front_rounded_bar_envelope_mm":np.round(d*1e3,6).tolist()}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H386 indexed molded and milled surface UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected isolated paste scraper: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid household scraper piece {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (119.<dm[0]<125. and 112.<dm[1]<122. and 67.<dm[2]<77.):
        raise ValueError(f"unexpected simple paper remover envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated plastic-cassette tool parts or three packed surface maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Dry domestic maintenance prop only with blunt rounded polymer cartridge. No use, damage prevention, compatibility, or construction claims."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original palm wallpaper-paste scraper, warm dry domestic prop, broadly rounded polymer insert in manual molded blind bed. No sharp hardware."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view!="cassette":return
    # Separate purely inside the photograph. No change to saved digital asset.
    m=Matrix.Translation((.014,.071,.019))
    for n in INSERT:
        o=OB[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.00023
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.206,-.225,.216),(.002,-.005,.032),.183,.875,-2.14,.137),
       "edge":((.075,.146,.058),(.008,.032,.016),.144,.78,-2.22,.098),
       "cassette":((.211,.212,.221),(.013,.035,.029),.243,.87,-2.21,.172),
       "palm":((.136,-.173,.104),(0.,-.027,.043),.139,.9,-2.13,.105)}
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
    p.add_argument("--view",choices=("hero","edge","cassette","palm"),default="hero")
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
