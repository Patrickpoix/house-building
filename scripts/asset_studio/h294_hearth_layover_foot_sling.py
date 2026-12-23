"""Hearth Layover | H294 travel foot sling (standalone fabric accessory).

Two contoured padded foot beds, a flexible lower bridge and independently
returned suspension straps, both with true two-slot ladders. This is an
original digital shape, not advice about installation, fit or human support.
The bench and a plain wooden edge shown in one photograph are not exported.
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

ID="H294"
REFS=("https://everlastingcomfort.com/products/airplane-footrest ; "
      "https://everlastingcomfort.com/products/everlasting-comfort-airplane-foot-hammock-adjustable-footrest-for-travel-flights-desk-use")
O={}
SIDES=(-1,1)
PAD=(" padded crescent-shaped foot cradle"," tactile heel and toe facing skin"," continuous woven cushion piping",
     " under-cushion cross strap"," running double-foot support webbing"," woven upper two-slot ladder",
     " hanging woven return tail"," matched geometric bar tack witnesses")
BRIDGE="15 Lower flexible separator and under-foot joining bridge"
CX=.0805
BX=.1090
BY=-.076
BZ=.343

def corner(W,H,r,i,N):
    r=min(r,W*.94,H*.94)
    q=(i//N)%4
    X,Y=(W,H) if q%2==0 else (H,W)
    b=Y-r;c=r*pi*.5
    f=(i%N)/N*(b+c+X-r)
    if f<b:x,y=X,f
    elif f<b+c:
        a=(f-b)/r
        x,y=X-r+r*cos(a),Y-r+r*sin(a)
    else:x,y=X-r-(f-b-c),Y
    return ((x,y),(-y,x),(-x,-y),(y,-x))[q]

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

def cat(P,n=20):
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

def tube(P,axis,w,h,closed=False,N=30):
    P=np.asarray(P,dtype=float)
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0) if closed else np.gradient(P,axis=0)
    T/=np.linalg.norm(T,axis=1)[:,None]
    a=np.cross(T,np.asarray(axis,dtype=float));a/=np.linalg.norm(a,axis=1)[:,None]
    b=np.cross(T,a)
    # The exponent gives the straps a flattened rectangular textile profile.
    def point(j,i):
        u=2*pi*i/N;u,v=cos(u),sin(u)
        return tuple(P[j]+w*np.sign(u)*abs(u)**.69*a[j]+h*np.sign(v)*abs(v)**.78*b[j])
    return stack(range(len(P)),point,N,closed)

def floorcurve(u,v):
    return .0610+.014*(u/.078)**2+.038*(v/.116)**2+.0038*(v/.116)-.0014*cos(29*u+17*v)

def pan(s,skin=False,N=64):
    # The surface is tessellated across the actual concave sitting area;
    # no large triangle fan flattening a curved/rockered cushion top.
    W,H,R=.0740,.1170,.0238
    rings=((.026,.00110),(.105,.00110),(.28,.00102),(.51,.00092),(.71,.00089),(.88,.00083),(.976,.00061),
           (.987,.00016),(.976,-.00123),(.88,-.00129),(.62,-.00132),(.31,-.00133),(.08,-.00135)) if skin else (
           (.026,-.00102),(.105,-.00102),(.28,-.00098),(.51,-.00092),(.71,-.00097),(.88,-.00111),
           (.977,-.00263),(1.000,-.00602),(1.012,-.01115),(1.005,-.01845),(.977,-.02250),(.91,-.02419),
           (.73,-.02516),(.52,-.02487),(.31,-.02429),(.08,-.02380))
    def sculpt(p,j):
        a,b=corner(W,H,R,j,N);u,v=a*p[0],b*p[0]
        x=s*(CX+u)+.0062*v/H
        return x,v,floorcurve(u,v)+p[1]
    return stack(rings,sculpt,4*N,False)

def welt(s):
    P=[];N=42
    for j in range(4*N):
        u,v=corner(.0747,.1177,.02398,j,N)
        P.append((s*(CX+u)+.0062*v/.117,v,floorcurve(u,v)-.0072))
    # The normal reference is always tilted towards the raised surface.
    return tube(P,(0.,0.,1.),.0029,.0027,True,14)

def anchor(s):
    P=[(s*.1080,-.109,.068),(s*.1060,-.0870,.059),(s*.1026,-.045,.0448),
       (s*.1040,.001,.0382),(s*.1061,.043,.0450),(s*.1069,.077,.066),
       (s*.1090,.105,.084)]
    return tube(cat(P,20),(1,0,0),.00221,.0152,False,28)

def main_path(s,shift=0.):
    # Web approaches the ladder from its back; the middle segment visibly
    # wraps around the central cross piece without running through the solid.
    x=s*BX
    knots=((s*.105,-.107,.071),(s*.128,-.104,.127),(s*.138,-.091,.205),(s*.125,-.072,.260),
           (x,-.0635,.306),(x,-.062,BZ-.017+shift),(x,-.0665,BZ-.012+shift),
           (x,-.0857,BZ-.0119+shift),(x,-.0867,BZ+shift),
           (x,-.0857,BZ+.0119+shift),(x,-.0665,BZ+.012+shift),
           (x,-.062,BZ+.017+shift),(s*.103,-.060,.385+shift*.45),
           (s*.105,-.055,.426),(s*.106,-.038,.467),(s*.106,-.006,.484),(s*.109,.025,.478),
           (s*.115,.053,.455),(s*.124,.072,.419),(s*.140,.086,.347),(s*.145,.099,.267),
           (s*.140,.110,.189),(s*.127,.110,.132),(s*.108,.102,.083))
    return cat(knots,13)

def slope(s,shift=0.):
    return tube(main_path(s,shift),(1,0,0),.00168,.0127,False,30)

def buckle(s,dz=0.):
    # A continuous slab with polygonal rounded corner guides and two actual
    # holes. Both skins are joined just to their sole true boundary loops.
    x=s*BX;z=BZ+dz
    X=np.array((-.0225,-.0200,-.0165,-.011,0.,.011,.0165,.0200,.0225))
    Z=np.array((-.0230,-.0205,-.0170,-.0074,-.0042,0.,.0042,.0074,.0170,.0205,.0230))
    nx=len(X);M=nx*len(Z)
    V=[]
    for ly in (1,-1):
        for j,v in enumerate(Z):
            for i,u in enumerate(X):
                if j in (0,len(Z)-1) and i in (0,len(X)-1):
                    u-=np.sign(u)*.0030;v-=np.sign(v)*.0030
                if i in (0,nx-1) and j in (1,len(Z)-2):u-=np.sign(u)*.0012
                k=1 if i in (0,nx-1) or j in (0,len(Z)-1) else 0
                V.append((x+u,BY+ly*(.00435-.0007*k),z+v))
    F=[];U=[];E={}
    for j,v in enumerate(Z[:-1]):
        for i,u in enumerate(X[:-1]):
            if 2<=i<=5 and j in (2,3,6,7):continue
            I=(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i)
            W=tuple(((X[k%nx]-X[0])/.045,(Z[k//nx]-Z[0])/.046) for k in I)
            F.extend((I,tuple(k+M for k in I[::-1])));U.extend((W,W[::-1]))
            for a,b in zip(I,I[1:]+I[:1]):
                q=(min(a,b),max(a,b))
                if q in E:E[q]=None
                else:E[q]=(a,b)
    for e in E.values():
        if e is None:continue
        a,b=e;F.append((b,a,a+M,b+M));U.append(((.2,.2),(.6,.2),(.6,.7),(.2,.7)))
    # Remove unreferenced lattice interior vertices of the two open slots.
    I=sorted({a for b in F for a in b});J={j:i for i,j in enumerate(I)}
    return [V[j] for j in I],[tuple(J[j] for j in p) for p in F],U

def tail(s,shift=0.):
    p=((s*BX,-.0856,BZ+.0135+shift),(s*BX,-.092,BZ+.004+shift),
       (s*(BX+.001),-.095,BZ-.017+shift),
       (s*(BX+.004),-.093,BZ-.049+shift),(s*(BX+.007),-.084,BZ-.072+shift))
    return tube(cat(p,20),(1,0,0),.00128,.01195,False,30)

def bridge():
    p=((-0.048,-.004,.0390),(-.029,-.007,.0342),(-.018,-.008,.0369),
       (0.,-.005,.0345),(.018,-.008,.0369),(.029,-.007,.0342),(.048,-.004,.0390))
    return tube(cat(p,23),(0,1,0),.00284,.0468,False,34)

def tacks(s):
    A=[];F=[];U=[]
    for y in (-.095,-.088,.087,.094):
        for i in range(8):
            x=s*.108+.0029*(i-3.5)
            z=.065 if y<0 else .082
            P=[(x+.0016*t,y+.0016*t,z+.0012*(1.-t*t)) for t in np.linspace(-1,1,10)]
            a,b,c=tube(P,(0,0,1),.00059,.00051,False,10)
            q=len(A);A.extend(a);F.extend(tuple(q+j for j in x) for x in b);U.extend(c)
    return A,F,U

def nm(s,k):
    return ("Left" if s<0 else "Right")+PAD[k]

@lru_cache(maxsize=1)
def specs():
    P=[(BRIDGE,bridge(),"rim",2)]
    for s in SIDES:
        A=(pan(s),pan(s,True),welt(s),anchor(s),slope(s),buckle(s),tail(s),tacks(s))
        M=("lower","upper","rim","web","web","lock","web","thread")
        K=(2,2,0,2,2,-2,2,64)
        P.extend((nm(s,j),g,m,k) for j,(g,m,k) in enumerate(zip(A,M,K)))
    return tuple(P)

def materials(out):
    N=896;v,u=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(294)
    n=rng.normal(size=u.shape)*.0044
    weave=.016*np.sin(2*pi*(126*u+.45*np.sin(2*pi*94*v)))+.0099*np.cos(2*pi*(92*v+.69*np.cos(2*pi*131*u)))+n
    rib=.018*np.cos(2*pi*49*v)*(.83+.17*np.sin(12*u))
    upper=np.zeros((N,N,3),dtype=np.float32)+np.asarray((.424,.300,.186),dtype=np.float32)
    stripe=(np.abs(u-.26)<.006)|(np.abs(u-.510)<.006)|(np.abs(u-.755)<.006)
    upper[stripe]=(.318,.208,.128)
    upper=np.clip(upper+(weave+rib)[:,:,None]*np.asarray((1.16,.94,.75)),0.,1.).astype(np.float32)
    warm=np.clip(np.asarray((.190,.243,.213))[None,None,:]+(weave+rib)[:,:,None]*np.asarray((.84,.94,.88)),0.,1.).astype(np.float32)
    rough=np.clip(.754+weave*5.8,.48,.93).astype(np.float32)
    I=(image_from_values("H294 fog caramel broken-twill surface",upper,out/"caramel-twill.png","sRGB"),
       image_from_values("H294 original muted juniper webbing",warm,out/"juniper-web.png","sRGB"),
       image_from_values("H294 original yarn roughness",rough,out/"woven-roughness.png","Non-Color"))
    Q=(("lower","Smoke olive cushion side",(.143,.172,.134),.802,0.),
       ("upper","Roasted oat heel-saddle cloth",(.424,.300,.186),.765,0.),
       ("rim","Dark olive welting along paired sill cups",(.098,.131,.102),.794,0.),
       ("web","Juniper tightly woven hanging web",(.190,.243,.213),.778,0.),
       ("lock","Muted warm bronze ladder guide",(.282,.179,.096),.474,.51),
       ("thread","Warm saddle stamped return stitch",(.318,.207,.110),.781,0.))
    O.clear()
    for k,name,c,r,m in Q:
        q=bpy.data.materials.new(name=name);q.use_nodes=True;q.diffuse_color=(*c,1.)
        a=q.node_tree.nodes["Principled BSDF"];a.inputs["Base Color"].default_value=(*c,1.)
        a.inputs["Roughness"].default_value=r;a.inputs["Metallic"].default_value=m
        a.inputs["Specular IOR Level"].default_value=.206
        if k in ("upper","web"):
            for j,i in zip(("Base Color","Roughness"),(0 if k=="upper" else 1,2)):
                w=q.node_tree.nodes.new("ShaderNodeTexImage");w.image=I[i];w.interpolation="Linear"
                q.node_tree.links.new(w.outputs["Color"],a.inputs[j])
        O[k]=q

def hit(T,p,d,L):
    return T.ray_cast(p,d,L)[3]

def assess(T,over,fake):
    strips=0;cover=0;paths=0;open_count=0;locks=0;high=[]
    for s in SIDES:
        B=T[nm(s,5)];W=T[nm(s,4)];P=T[nm(s,1)]
        x=s*BX
        for u in np.linspace(-.051,.051,17):
            for v in np.linspace(-.085,.085,19):
                q=(s*(CX+u)+.0062*v/.117,v,.152)
                t=hit(P,q,(0,0,-1),.124)
                if t is None or abs(.152-t-floorcurve(u,v))>.00175:raise ValueError(("missing concave layered top",s,u,v,t))
                cover+=1
                if abs(u)<1e-8 and abs(v)>.077:high.append(.152-t)
        h=hit(P,(s*CX,0.,.156),(0,0,-1),.12)
        if h is None or min(high)<.156-h+.011:raise ValueError(("shallow mid-foot cradle witness",h,high))
        for a in np.linspace(-.0138,.0138,23):
            for d in np.r_[np.linspace(-.0158,-.006,7),np.linspace(.006,.0158,7)]:
                if hit(B,(x+a,BY-.019,BZ+d),(0,1,0),.037) is not None:
                    raise ValueError(("ladder requires true separate through guide slots",s,a,d))
                open_count+=1
            if hit(B,(x+a,BY-.019,BZ),(0,1,0),.037) is None:raise ValueError("middle separating bridge absent")
            locks+=1
        for shift in (-.016,0.,.016):
            K=fake(s,5,shift) if shift else B
            Q=fake(s,4,shift) if shift else W
            # First actual crossings sit in two clear windows; on each side
            # the same strap is present, unlike two detached cosmetic strips.
            for d in (-.0119,.0119):
                for a in np.linspace(-.0103,.0103,17):
                    z=BZ+shift+d;p=(x+a,BY-.030,z)
                    t=hit(Q,p,(0,1,0),.061)
                    q=hit(K,p,(0,1,0),.061)
                    if t is None or q is not None:raise ValueError(("incomplete smooth geometric route",s,shift,d,a,t,q))
                    paths+=1
            c=(x,BY-.030,BZ+shift)
            z=hit(Q,c,(0,1,0),.063)
            if z is None or not .016<z<.024:raise ValueError(("outside bridge wrap incomplete",s,shift,z))
            if shift==0 and over(nm(s,5),nm(s,4)):raise ValueError(("web occupies solid ladder",s))
            # Dry synthetic coordinates only. The arch is open front-to-back,
            # and cloth rails on either side remain independently continuous.
            for zz in np.linspace(.237,.451,7):
                for yy in np.linspace(-.025,.038,7):
                    if hit(Q,(s*.065,yy,zz),(s,0,0),.118) is not None:raise ValueError(("solid added across the suspended arch",s,shift,yy,zz))
                    strips+=1
        for i,j in ((0,1),(0,2),(0,3),(3,4),(4,6),(3,7)):
            if not over(nm(s,i),nm(s,j)):raise ValueError(("unattached textile layers or strap return",s,i,j))
        if not over(nm(s,0),BRIDGE):raise ValueError(("pad detached from lower separator",s))
    return {"two_contoured_cushion_skin_probes":cover,"real_open_ladder_probe_rays":open_count,
            "positive_ladder_bridge_samples":locks,"visible_through_two_open_guide_slots_at_three_display_positions":paths,
            "open_hanging_arch_probes":strips,"lower_cushions_separate_with_under_bridge":True}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H294 closed cushion and continuous strap UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected only travel foot sling geometry {sorted(set(target)^set(OB))}")
    count=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid foot sling component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        count+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (312.<dm[0]<329. and 235.<dm[1]<250. and 435.<dm[2]<475.):
        raise ValueError(f"outside twin-foot cushion sling envelope {dm}")
    T={n:tree(o) for n,o in OB.items()}
    def f(s,k,dz):
        g=buckle(s,dz) if k==5 else slope(s,dz)
        return BVHTree.FromPolygons(g[0],g[1])
    Q=assess(T,lambda a,b:bool(T[a].overlap(T[b])),f)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if (m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target)
                or not 3<=len(d.get("images",[]))<=4 or any("bufferView" not in j for j in d["images"])):
            raise ValueError("isolated straps and original packed yarn textures missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("passive cloth prop")
    return {"format":fmt,"isolated_mesh_groups":len(OB),"welded_vertices":count,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Original static twin-foot travel sling shape; no fit, support, health, use or installation certification."}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original portable suspended dual foot sling with two contoured pads and adjustable-return dry geometry. No commercial device or real installation claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def solid(P,N=26):
    return stack(P,lambda p,i:(lambda a,b:(a,b,p[0]))(*corner(p[1],p[2],p[3],i,N)),4*N,False)

def mockbench():
    C=(.262,.179,.117)
    a=bpy.data.materials.new("Photography-only toasted ash bench-edge section");a.use_nodes=True
    a.diffuse_color=(*C,1.);p=a.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*C,1.);p.inputs["Roughness"].default_value=.729;O["witness"]=a
    P=solid(((.438,.180,.033,.010),(.440,.185,.036,.011),(.464,.185,.036,.011),(.467,.180,.033,.010)))
    model("Photo-only wood edge not a seat or load-test structure",([(x,y+.007,z) for x,y,z in P[0]],P[1],P[2]),"witness",None)

def stage(OB,view):
    if view=="context":mockbench()
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.004
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.102,.073,.057,1.);p.inputs["Roughness"].default_value=.931
    p.inputs["Specular IOR Level"].default_value=.145
    V={"hero":((.564,-.971,.658),(.001,-.003,.264),.554,1.059,-2.00,.381),
       "cradle":((.255,-.408,.393),(.000,-.003,.096),.399,.727,-2.06,.230),
       "context":((.702,.904,.520),(.009,.007,.256),.598,1.036,-2.03,.389),
       "web":((.231,-.431,.475),(.109,-.072,.341),.209,.883,-1.96,.162)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"];k.inputs["Strength"].default_value=.125
    k.inputs["Color"].default_value=(.241,.208,.175,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.09,-.74,.86);l.data.energy=528*side;l.data.size=.75*s0;l.data.size_y=.56*s0;l.data.color=(1.,.918,.847)
        elif l.location.y>0:
            o=(.81,.88,.72);l.data.energy=391*side;l.data.size=.72*s0;l.data.size_y=.49*s0;l.data.color=(.904,.959,1.)
        else:
            o=(1.03,-.52,.56);l.data.energy=158*side;l.data.size=.65*s0;l.data.size_y=.45*s0;l.data.color=(1.,.934,.864)
        if view=="web":o=(o[0],o[1]*1.2,o[2]*.61)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","cradle","context","web"),default="hero")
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
