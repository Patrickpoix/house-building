"""Birch Sill | H285 isolated freestanding flat-brim holding stand.

An original ash horseshoe silhouette acts on the brim plane only. It is
raised on four supports, with an always open center and a pivoting upper
felt-lined flange. The demonstration hat is photography only.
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

ID="H285"
REFS=("https://strattonhats.com/products/accessories/brim-press/ ; "
      "https://superiorhats.com/product/flange-stand-professional-brim-shaping-support/ ; "
      "https://madinbrooklyn.com/products/flat-brim-block-flange-hat-blocks-mold")
O={}
BASE="01 Smooth open ash lower flange with flat elevated brim datum"
FACE="02 Low smoke-green wool lower facing annulus"
UP="03 Sage upper brim-keeper with unobstructed crown slot"
TOP="04 Warm sand lower face of the pivoting upper flange"
AXLE="05 Captured through-hinge steel rod"
HANDLE="06 Hollow lift lip attached to upper frame"
HY=.159
HZ=.132
SIDES=(-1,1)
MOVING=(UP,TOP,HANDLE,"Left shorter moving collar","Right shorter moving collar",
        "Left short moving collar bridge","Right short moving collar bridge")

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

def cat(P,n=22):
    Q=[np.asarray(v,dtype=float) for v in P];Q=[2*Q[0]-Q[1],*Q,2*Q[-1]-Q[-2]]
    R=[]
    for i in range(len(Q)-3):
        A,B,C,D=Q[i:i+4]
        v=(0.,np.linalg.norm(B-A)**.5,np.linalg.norm(C-B)**.5,np.linalg.norm(D-C)**.5)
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

def tube(P,axis,w,h,closed=False,N=34):
    P=np.asarray(P,dtype=float)
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0) if closed else np.gradient(P,axis=0)
    T/=np.linalg.norm(T,axis=1)[:,None]
    a=np.cross(T,np.asarray(axis,dtype=float));a/=np.linalg.norm(a,axis=1)[:,None]
    b=np.cross(T,a)
    def point(j,i):
        u=2*pi*i/N;u,v=cos(u),sin(u);return tuple(P[j]+w*np.sign(u)*abs(u)**.76*a[j]+h*np.sign(v)*abs(v)**.73*b[j])
    return stack(range(len(P)),point,N,closed)

def plate(P,shape=.15,N=184):
    def f(p,i):
        a=i*2*pi/N
        z,x,y,R=p
        u,v=cos(a),sin(a)
        v1=v*(1.+.035*u*u)-R*.017*np.exp(-((u)/.31)**2)*(v<0)
        y0=shape*(1.-u*u)
        return x*u*(1.+.039*v),y*(v1-.004*u*u)+.0025*y0,z
    return stack(P,f,N,True)

def under():
    P=((.072,.169,.150,.72),(.074,.177,.159,.80),(.078,.183,.164,.85),(.086,.182,.163,.88),
       (.090,.178,.160,.9),(.092,.172,.155,.83),(.092,.120,.101,.090),(.0915,.113,.096,.11),
       (.088,.111,.094,.14),(.0789,.112,.095,.13),(.075,.116,.098,.11),(.073,.121,.102,.1))
    return plate(P)

def lowerface():
    P=((.09132,.173,.155,.71),(.0922,.174,.156,.77),(.09307,.173,.154,.69),
       (.09343,.170,.151,.65),(.09343,.121,.103,.10),(.09307,.118,.100,.11),(.09136,.118,.100,.11))
    return plate(P,N=176)

def upper():
    P=((.0992,.158,.150,.60),(.101,.164,.155,.64),(.106,.164,.155,.69),
       (.1103,.159,.151,.65),(.113,.154,.146,.66),(.113,.129,.116,.20),(.1121,.123,.110,.18),
       (.1091,.121,.108,.16),(.1014,.121,.108,.14),(.0992,.124,.111,.17))
    return plate(P)

def upperskin():
    P=((.09628,.155,.146,.57),(.09628,.126,.113,.14),(.09661,.123,.109,.15),(.0987,.122,.108,.15),
       (.1002,.124,.110,.15),(.1003,.157,.149,.55),(.0991,.160,.151,.58),(.0974,.159,.150,.55))
    return plate(P)

def around(P,N=102,c=True):
    return stack(P,lambda p,j:(p[0],HY+p[1]*cos(2*pi*j/N),HZ+p[1]*sin(2*pi*j/N)),N,c)

def hinge(s,moving):
    if moving:center=s*.0260;half=.0162
    else:center=s*.0685;half=.0172
    a,b=center-half,center+half
    P=((a,.00720),(a+.0009,.00687),(b-.0009,.00687),(b,.00720),(b,.01043),(b-.00171,.01305),
       (b-.00341,.01347),(a+.00341,.01347),(a+.00171,.01305),(a,.01043))
    return around(P)

def rod():
    P=((-0.103,.00490),(-.1025,.00591),(-.101,.00652),(.101,.00652),(.1025,.00591),(.103,.00490))
    return around(P,N=108,c=False)

def knob(s):
    x=s*.0969
    P=[(x+s*A,R) for A,R in ((-.0055,.0051),(-.0043,.0081),(-.0026,.0091),(.004,.0091),(.0058,.0079),(.0063,.0052))]
    return around(P,N=96,c=False)

def hingeleg(s,moving):
    if moving:
        a=s*.026
        P=((a,.133,.108),(a,.149,.111),(a,.158,.117),(a,.161,.123))
    else:
        a=s*.069
        P=((a,.133,.080),(a,.143,.092),(a,.153,.104),(a,.158,.119),(a,.159,.124))
    return tube(cat(P,20),(1,0,0),.0067 if moving else .0082,.0109 if moving else .0125,False,30)

def foot(s,t):
    P=((s*.128,t*.104,.0065),(s*.128,t*.105,.013),(s*.128,t*.108,.0241),
       (s*.125,t*.109,.0463),(s*.122,t*.110,.0655),(s*.123,t*.111,.0821))
    return tube(cat(P,22),(0,1,0),.0144,.0102,False,38)

def pad(s,t):
    x=s*.128;y=t*.104
    P=((0.,.0114,.0096),(.00105,.0145,.0112),(.00533,.0146,.0114),
       (.00690,.0129,.0099),(.00791,.0116,.0093))
    return stack(P,lambda p,j:(x+p[1]*cos(2*pi*j/84),y+p[2]*sin(2*pi*j/84),p[0]),84,False)

def handle():
    p=[(-.045,-.137,.106),(-.045,-.156,.110),(-.036,-.178,.113),
       (.0,-.186,.114),(.036,-.178,.113),(.045,-.156,.110),(.045,-.137,.106)]
    return tube(cat(p,25),(0,0,1),.00421,.00412,False,38)

@lru_cache(maxsize=1)
def specs():
    G=[(BASE,under(),"wood",0),(FACE,lowerface(),"felt",0),(UP,upper(),"sage",0),
       (TOP,upperskin(),"wool",0),(AXLE,rod(),"met",2),(HANDLE,handle(),"met",2)]
    for s,j in zip(SIDES,("Left","Right")):
        for m,k in ((False,"long fixed"),(True,"shorter moving")):
            G.append((j+" "+k+" collar",hinge(s,m),"met",0))
            G.append((j+(" short moving collar bridge" if m else " tall stationary cheek"),hingeleg(s,m),"sage",2))
        G.append((j+" warm steel spindle cover button",knob(s),"met",2))
        for t,where in zip(SIDES,("front","rear")):
            G.append((j+" "+where+" splayed ash leg",foot(s,t),"wood",2))
            G.append((j+" "+where+" settled rubber foot tile",pad(s,t),"rub",2))
    return tuple(G)

def materials(out):
    N=896;v,u=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(285)
    grain=.027*np.sin(2*pi*(75*v+.24*np.sin(13*u)+.15*np.cos(29*u)))+.015*np.cos(2*pi*(138*v+.17*np.cos(8*u)))+rng.normal(size=u.shape)*.005
    knit=.012*np.cos(2*pi*(138*u+.24*np.sin(2*pi*84*v)))+.0103*np.sin(2*pi*(84*v+.22*np.cos(2*pi*140*u)))
    Q=(("wood","Toasted ash raised lower form",(.373,.228,.132),.633,.0,grain),
       ("sage","Deep sage satin fabricated upper frame",(.157,.226,.181),.622,.04,None),
       ("met","Burnished pale bronze hinge and lifting lip",(.355,.237,.141),.483,.57,None),
       ("felt","Dark pale-sage felt contact overlay",(.183,.211,.173),.794,.0,knit),
       ("wool","Oat biscuit soft contact liner",(.445,.367,.252),.802,.0,knit),
       ("rub","Warm charcoal grip feet",(.079,.075,.061),.88,.0,None))
    O.clear()
    for k,n,c,r,m,vv in Q:
        q=bpy.data.materials.new(name=n);q.use_nodes=True;q.diffuse_color=(*c,1)
        a=q.node_tree.nodes["Principled BSDF"];a.inputs["Base Color"].default_value=(*c,1)
        a.inputs["Roughness"].default_value=r;a.inputs["Metallic"].default_value=m
        a.inputs["Specular IOR Level"].default_value=.199
        if vv is not None:
            tex=np.clip(np.asarray(c)[None,None,:]+vv[:,:,None]*np.asarray((1.,.88,.72)),0.,1.).astype(np.float32)
            I=image_from_values("H285 original "+k,tex,out/(k+"-finish.png"),"sRGB")
            j=q.node_tree.nodes.new("ShaderNodeTexImage");j.image=I;j.interpolation="Linear"
            q.node_tree.links.new(j.outputs["Color"],a.inputs["Base Color"])
        O[k]=q

def hit(T,p,d,L):
    return T.ray_cast(p,d,L)[3]

def assess(T,V,over,pose):
    lower=[];upper=[];open_count=0;pivot=0;path=0;around_crown=0;feet=0;lift=0
    for a in np.linspace(0,2*pi,99,endpoint=False):
        u,v=cos(a),sin(a)
        for x,y in ((.137,.124),(.147,.134),(.151,.139)):
            xy=(x*u*(1.+.039*v),y*v)
            t=hit(T[FACE],(*xy,.150),(0,0,-1),.078)
            q=hit(T[TOP],(*xy,.085),(0,0,1),.014)
            if t is None or q is None:raise ValueError(("flat opposing brim-plane witness missing",a,t,q))
            lower.append(.150-t);upper.append(.085+q)
    low=float(np.ptp(lower));high=float(np.ptp(upper))
    if max(low,high)>1.8e-5 or not .00271<float(np.median(upper)-np.median(lower))<.00299:
        raise ValueError(("parallel open brim sandwich",low,high,np.median(lower),np.median(upper)))
    for x in np.linspace(-.095,.095,25):
        for y in np.linspace(-.079,.079,23):
            if (x/.103)**2+(y/.093)**2>1.:continue
            if any(hit(T[j],(x,y,.226),(0,0,-1),.230) is not None for j in (BASE,FACE,UP,TOP,HANDLE)):
                raise ValueError(("center void is not open for the crown",x,y))
            around_crown+=1
    for x in np.linspace(-.018,.018,19):
        for y in (-.168,-.172):
            if any(hit(T[j],(x,y,.145),(0,0,-1),.076) is not None for j in (UP,HANDLE,TOP)):
                raise ValueError(("finger arch must be continuous and open",x,y))
            lift+=1
    for s,l in zip(SIDES,("Left","Right")):
        for k,xc in (("long fixed",.0685),("shorter moving",.0260)):
            n=l+" "+k+" collar";p=T[n]
            for z in np.linspace(-.0045,.0045,11):
                for y in np.linspace(-.0045,.0045,11):
                    if y*y+z*z>.0062**2:continue
                    v=hit(p,(s*xc-.024,HY+y,HZ+z),(1,0,0),.049)
                    if v is not None:raise ValueError(("center must be a true open hinge bore",n,y,z))
                    open_count+=1
            for a in np.linspace(0,2*pi,54,endpoint=False):
                z=hit(p,(s*xc,HY,HZ),(0,cos(a),sin(a)),.019)
                if z is None or not .00685<z<.00691:raise ValueError(("hollow transverse bore",n,a,z))
                pivot+=1
            if over(n,AXLE):raise ValueError(("spindle occupies solid hinge wall",n))
        for pair in ((l+" long fixed collar",l+" tall stationary cheek"),
                     (l+" shorter moving collar",l+" short moving collar bridge"),
                     (l+" tall stationary cheek",BASE),(l+" short moving collar bridge",UP),
                     (AXLE,l+" warm steel spindle cover button")):
            if not over(*pair):raise ValueError(("detached supporting hinge",pair))
        for t,where in zip(SIDES,("front","rear")):
            n=l+" "+where+" settled rubber foot tile";leg=l+" "+where+" splayed ash leg"
            for x in np.linspace(-.008,.008,9):
                for y in np.linspace(-.005,.005,7):
                    d=hit(T[n],(s*.128+x,t*.104+y,-.021),(0,0,1),.041)
                    if d is None or abs(d-.021)>1e-7:raise ValueError(("missing four equal settled feet",l,where,x,y,d))
                    feet+=1
            if not over(n,leg) or not over(leg,BASE):raise ValueError(("unsupported raised brim",n))
    for a,b in ((BASE,FACE),(UP,TOP),(UP,HANDLE)):
        if not over(a,b):raise ValueError(("incomplete load-path sculpture",a,b))
    for deg in np.linspace(0.,40.,9):
        P=pose(UP,np.deg2rad(deg));Q=pose(TOP,np.deg2rad(deg))
        if T[BASE].overlap(P) or T[FACE].overlap(P) or T[FACE].overlap(Q):
            raise ValueError(("swung upper band intersects the actual lower datum",deg))
        for n in ("Left shorter moving collar","Right shorter moving collar"):
            M=pose(n,np.deg2rad(deg))
            if T[AXLE].overlap(M):raise ValueError(("swung hinge collar entered shaft",deg,n))
        path+=1
    return {"true_parallel_brim_datum_paired_probes":len(lower),"parallel_datum_gap_mm":round(float(np.median(upper)-np.median(lower))*1000,7),
            "open_center_hat_crown_rays":around_crown,"open_lift_lip_rays":lift,"open_transverse_bores":open_count,
            "radial_spindle_clearance_samples":pivot,"four_equal_elevation_base_probes":feet,"dry_hinge_display_poses":path}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H285 real turned-flange grain and pivot UV")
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





def pivot_matrix(angle):
    return Matrix.Translation((0.,HY,HZ))@Matrix.Rotation(-angle,4,'X')@Matrix.Translation((0.,-HY,-HZ))

def audit(out,fmt):
    _,OB=load(out,fmt);target={n:k for n,g,m,k in specs()}
    if set(OB)!=set(target):raise ValueError(f"expected only isolated brim former {sorted(set(target)^set(OB))}")
    count=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid tabletop brim frame component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        count+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (362.<dm[0]<377. and 350.<dm[1]<366. and 141.<dm[2]<152.):
        raise ValueError(f"outside rotational suspended brim frame {dm}")
    T={n:tree(o) for n,o in OB.items()}
    def posed(n,d):
        o=OB[n];K=pivot_matrix(d)@o.matrix_world
        return BVHTree.FromPolygons([K@q.co for q in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons])
    Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])),posed)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if (m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target)
                or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"])):
            raise ValueError("isolated frame and original wood/felt textures missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("brim frame is passive")
    return {"format":fmt,"isolated_part_meshes":len(OB),"welded_vertices":count,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Original tabletop brim-only support display geometry, no real fitting, procedure or force claim."}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original freestanding raised flat-brim holder, real free crown aperture, paired felt liners and dry pivot geometry. No storage compatibility or support/shape guarantee."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view=="open":
        K=pivot_matrix(pi*.185)
        for n in MOVING:
            o=OB[n];o.matrix_world=K@o.matrix_world
    elif view=="fit":
        for name,C in (("mock-hat",(.139,.197,.268)),("mock-band",(.090,.116,.163))):
            a=bpy.data.materials.new("Photography only "+name);a.use_nodes=True;a.diffuse_color=(*C,1.)
            p=a.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(*C,1.)
            p.inputs["Roughness"].default_value=.797;O[name]=a
        P=((.09378,.173,.155,.73),(.09401,.179,.160,.78),(.09565,.179,.160,.78),
           (.09602,.173,.154,.73),(.09602,.100,.087,.031),(.09378,.100,.087,.03))
        model("Photo-only separate dark felt brim witness",plate(P,N=160),"mock-hat",None)
        P=((.0942,.106,.093),(.096,.108,.093),(.104,.108,.093),(.134,.107,.091),(.163,.103,.088),
           (.183,.094,.082),(.194,.077,.067),(.196,.063,.056))
        def f(p,i):
            a=i*2*pi/154;z,x,y=p
            return (x*cos(a),y*sin(a),z-.008*np.exp(-((cos(a))/.54)**2)*((z-.0942)/.102)**4)
        model("Photo-only crown passes freely inside; not an exported hat",stack(P,f,154,False),"mock-hat",None)
        P=((.112,.108,.093,.06),(.1117,.106,.091,.06),(.131,.105,.090,.06),(.132,.108,.093,.06))
        model("Photo-only muted band of plain felt silhouette",plate(P,N=150),"mock-band",None)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.001
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.112,.082,.066,1.);p.inputs["Roughness"].default_value=.909
    p.inputs["Specular IOR Level"].default_value=.157
    V={"hero":((.474,-.528,.370),(.003,-.007,.074),.508,.829,-2.11,.278),
       "open":((.412,-.529,.423),(.003,-.014,.144),.508,.904,-2.08,.290),
       "fit":((.399,-.461,.279),(.000,-.014,.100),.504,.847,-2.08,.277),
       "under":((.291,-.515,.132),(.011,-.007,.063),.483,.760,-2.03,.219)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"];k.inputs["Strength"].default_value=.133
    k.inputs["Color"].default_value=(.250,.217,.178,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.24,-.68,.89);l.data.energy=512*side;l.data.size=.74*s0;l.data.size_y=.58*s0;l.data.color=(1.,.917,.839)
        elif l.location.y>0:
            o=(.84,.95,.67);l.data.energy=397*side;l.data.size=.77*s0;l.data.size_y=.52*s0;l.data.color=(.893,.943,1.)
        else:
            o=(1.13,-.42,.48);l.data.energy=189*side;l.data.size=.66*s0;l.data.size_y=.49*s0;l.data.color=(1.,.941,.870)
        if view=="under":o=(o[0],o[1]*1.16,o[2]*.61)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","open","fit","under"),default="hero")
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
