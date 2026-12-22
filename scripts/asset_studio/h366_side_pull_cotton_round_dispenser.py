"""H366 standalone front-pick cotton-round dispenser, 'Linden'.

A top-refill magazine and single-round horizontal outlet, not a cup or
a toilet roll canister. Ceramic body with a real pocketed finger scoop,
narrow open reserve-window, ash cap and removable pilot. All sample dry
cottons are transient scene and mesh QA witnesses only, never exported.
Digital fits only, not a real product, materials or hygiene claim.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H366"
SHELL="continuous glazed collar and wall"
FRONT="recessed dark elastomer footing"
SHELF="deep finger scallop internal shelf"
LID="lift-off pale long grain lid"
PILOT="stepped lid pilot liner"
GASKET="soft uninterrupted lid landing ring"
DISC="staging cotton only"
N=288
C=122
L=84
R=204
I0=3
I1=8
J0=12
J1=24
WIN=8
BASE_Z=.00962
PAD_R=.02665
PAD_T=.00222
PITCH=.00288
O={}
REFS="https://www.beehome.com.tr/userfiles/files/ekatalog.pdf#page=14 ; https://b2b.vilde.pl/product-eng-15808-Cotton-Pad-Holder.html ; https://www.smartasaker.com/en/storage-jar-for-cotton-pads"

def loops(P,fn,n=192,close=True):
    V=[fn(z,r,2*pi*a/n) for z,r in P for a in range(n)];F=[];U=[]
    J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for j in range(n):
                k=(j+1)%n;F.append((i*n+j,i*n+k,c))
                U.append(tuple((.5+.453*cos(2*pi*t/n),.5+.453*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return V,F,U

def d0(x):
    return .5+.5*cos(pi*min(1.,abs(float(x))))

def shell():
    Z=(.0049,.00592,.00657,.00866,.00935,.01021,.01116,.01190,.01266,
       .0198,.0259,.0320,.0410,.0455,.0520,.0590,.0655,.0730,.0820,.0915,.1010,
       .1100,.1157,.1204,.1243,.1302,.1345,.1385,.1410,.1425,.14355,.14405)
    r1=(.0328,.0335,.03422,.03468,.03491,.03508,.03525,.03532,.03543,
        .03570,.03581,.03552,.03482,.03452,.03428,.03414,.03408,.03403,.03401,.03410,.03428,
        .03461,.03479,.03500,.03526,.03548,.03575,.03630,.03680,.03695,.03668,.03607)
    r0=(.03045,.03028,.02992,.02962,.02955,.02948,.02946,.02944,.02942,
        .02934,.02920,.02916,.02918,.02919,.02922,.02928,.02934,.02943,.02952,.02965,.02984,
        .02999,.03002,.03005,.03006,.03010,.03017,.03021,.03023,.03025,.03045,.03102)
    edge={};V=[];F=[];U=[]
    def q(i,j,s):
        t=(j%N-N/2)*2*pi/N;k=min(1.,abs(t)/1.31);e=d0(k);w=d0((i-I1)/3.8)
        # Built-in raised outer eyebrow, preserving the much finer true
        # inner throat. Opening returns have dense polished curvature.
        z=Z[i]+s*(.00525*w*(.64+.36*e) if i>=4 and i<=11 else 0.)
        if i==I0:z-=s*.00204*e
        if i==I0-1:z-=s*.00150*e
        if i==I0-2:z-=s*.00081*e
        # Mild outline relaxation approaching the long gallery's rounded ends.
        a0=(C-N/2)*2*pi/N;a1=t-a0;g=d0(a1/.47)
        if abs(a1)<.45 and J0-2<=i<=J1+2:
            end=d0((i-J0)/3.)+d0((i-J1)/3.)
            t=a0+a1*(1.-.225*end*g)
            if J0-1<=i<=J0+1:z+=.0019*(1.-g)*d0(i-J0)
            if J1-1<=i<=J1+1:z-=.0019*(1.-g)*d0(i-J1)
        r=(1.-s)*r0[i]+s*r1[i] + .00025*sin(3*t+.35)*sin(pi*((z-.0044)/.14))
        return np.array((r*sin(t),-r*cos(t),z))
    nr=len(Z);g=nr*N
    for s0 in (0.,1.):
        for i in range(nr):
            V.extend(tuple(q(i,j,s0)) for j in range(N))
    for i in range(nr-1):
        for j in range(N):
            if (I0<=i<I1 and L<=j<R) or (J0<=i<J1 and C-WIN<=j<C+WIN):
                continue
            j1=(j+1)%N;a=i*N+j;b=i*N+j1;c=(i+1)*N+j1;d=(i+1)*N+j
            u=j/N;v=(j+1)/N;h=i/(nr-1);H=(i+1)/(nr-1)
            F.extend(((a,b,c,d),(d+g,c+g,b+g,a+g)))
            K=((u,h),(v,h),(v,H),(u,H));U.extend((K,K[::-1]))
            for i0,i1 in ((a,b),(b,c),(c,d),(d,a)):
                pair=tuple(sorted((i0,i1)));edge[pair]=edge.get(pair,0)+1
    ee=[a for a,h in edge.items() if h==1];T={}
    # Sweep each rim through the real wall depth. There is no overlay alpha.
    # Preserve endpoint geometry while imparting a small smooth return curl.
    for a,b in ee:
        for k in (a,b):
            if k in T:continue
            i,j=divmod(k,N);u=q(i,j,0.);v=q(i,j,1.);P=[k]
            for t in (.138,.294,.510,.735,.879):
                m=(1.-t)*u+t*v
                zt=sin(pi*t)
                if i==I0 and L<=j<=R:m[2]-=.00020*zt
                if i==I1 and L<=j<=R:m[2]+=.00024*zt
                if i in (J0,J1) and C-WIN<=j<=C+WIN:m[2]+=(.00016 if i==J1 else -.00016)*zt
                P.append(len(V));V.append(tuple(m))
            P.append(k+g);T[k]=P
        for r in range(6):
            F.append((T[a][r],T[b][r],T[b][r+1],T[a][r+1]));U.append(((.11,r/6),(.89,r/6),(.89,(r+1)/6),(.11,(r+1)/6)))
    used=sorted(set(j for f in F for j in f));index={a:b for b,a in enumerate(used)}
    return [V[j] for j in used],[tuple(index[j] for j in f) for f in F],U

def shelf():
    P=((.0048,.0241),(.00504,.0273),(.00549,.0301),(.00640,.03215),(.00734,.03253),
       (.00809,.03245),(.00877,.03142),(.00919,.02948),(.00943,.02756),
       (.00946,.02231),(.00946,.01721),(.00946,.01020),(.00946,.00320))
    def fn(z,a,t):
        # A genuinely receding solid footprint near the opening; the upper
        # support remains almost level elsewhere so one pad rides flat.
        s=abs((t+pi)%(2*pi)-pi);f=d0(s/.92);g=min(1.,max(0.,(z-.00535)/.00406))
        r=a*(1.-(.250+.205*g)*f)
        h=z-.00146*f*g*min(1.,a/.017)
        return (r*sin(t),-r*cos(t),h)
    return loops(P,fn,272,False)

def foot():
    P=((0.,.03372),(0.,.03463),(.00045,.03563),(.00094,.0362),
       (.00179,.03644),(.0025,.03630),(.00315,.03575),(.00391,.03499),
       (.00476,.03414),(.00496,.03245),(.00501,.0150),(.00502,.0085),(.00503,.0037))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),224,False)

def lid():
    P=((.14521,.0035),(.14523,.015),(.14528,.025),(.14535,.0315),(.14546,.03452),
       (.14580,.03604),(.14645,.03695),(.14721,.03710),(.14835,.03688),(.15016,.03625),
       (.15194,.03553),(.15312,.03451),(.15384,.03314),(.15425,.03138),
       (.15448,.02796),(.15450,.02340),(.15449,.01745),(.15444,.01021),(.15440,.00605),(.15442,.00280))
    def fn(z,r,t):
        # Two mild negative opposed thumb flats into the otherwise round side.
        a=.00056*(sin(t+.21)**12)*d0((z-.1485)/.0056)*min(1.,r/.031)
        return ((r-a)*cos(t),(r-a)*sin(t),z)
    V,F,U=loops(P,fn,272,False)
    U=[tuple(((V[a][0]+.038)/.076,(V[a][1]+.038)/.076) for a in f) for f in F]
    return V,F,U

def pilot():
    P=((.13948,.02500),(.1420,.0250),(.1456,.02525),(.14631,.02595),(.14642,.02805),
       (.14621,.02923),(.14566,.02952),(.14415,.02961),(.14172,.02955),(.14002,.02903),(.13942,.02830))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),224)

def gasket():
    P=((.14282,.03193),(.14330,.03163),(.14397,.03188),(.14470,.03222),
      (.14506,.03268),(.14543,.03302),(.14544,.03369),(.14531,.03404),
      (.14488,.03461),(.14421,.03491),(.14357,.03473),(.14299,.03437))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),212)

def parts():
    return [(ID+" "+n,g,k,chi) for n,g,k,chi in (
        (SHELL,shell(),"glaze",-4),(FRONT,foot(),"foot",2),(SHELF,shelf(),"inner",2),
        (LID,lid(),"ash",2),(PILOT,pilot(),"inner",0),(GASKET,gasket(),"foot",0))]

def disc(z=BASE_Z,dy=0.,i=0,N=96):
    P=((.0000,.0042),(.000,.0130),(.00006,.0211),(.00013,.0242),(.00031,.0257),
       (.00062,.02632),(.00094,PAD_R*.997),(.00134,PAD_R),(.00166,.02631),
       (.00188,.02572),(.00207,.02467),(.00216,.02295),(PAD_T,.01920),
       (PAD_T,.0129),(PAD_T,.00410))
    def f(h,r,t):
        rr=r+(.000165*cos(t*42.+i*.09)+.00012*cos(t*9.+i*.53))*d0((h-.0011)/.0016)*min(1.,max(0.,(r-.023)/.0032))
        w=(.000029*cos(62*t+53*r+i*.43)+.000040*sin(31*t-i*.1))*min(1.,r/.016)
        return (rr*cos(t),dy+rr*sin(t),z+h+w)
    return loops(P,f,N,False)

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];v=np.linspace(0.,1.,948,dtype=np.float32)[:,None]
    ra=.515+.023*np.cos(2*pi*(145*u+83*v))+.028*np.sin(2*pi*(223*u-143*v))+.011*np.sin(2*pi*(374*u+289*v))
    ax=9.57*v+.51*np.sin(2*pi*(.28*u+.041))+.28*np.sin(2*pi*(.82*u+.03))+.087*np.sin(2*pi*(2.3*u+.13))
    grain=.49+.15*np.sin(2*pi*ax)+.090*np.cos(2*pi*(2.02*ax+.21))+.079*np.sin(2*pi*(35*v+.24*np.sin(2*pi*.9*u)))+.026*np.sin(2*pi*(197*v+4.3*u))
    raw=np.stack((.476+.151*grain,.306+.132*grain,.177+.113*grain),axis=-1)
    W=image_from_values(ID+" ash face long grain and visible cambial lines",raw,T/"ash-color.png","sRGB")
    G=image_from_values(ID+" close satin glaze microfacet",ra,T/"glaze-rough.png","Non-Color")
    V=image_from_values(ID+" light oiled ash longitudinal pores",.516-.086*grain-.023*np.sin(2*pi*(188*v+2.29*u)),T/"ash-rough.png","Non-Color")
    for k,n,c,r,t,b in (
        ("glaze","satin warm grey eucalyptus glaze",(.115,.214,.167),.52,G,None),
        ("foot","deep olive-bronze low elastomer plinth",(.043,.063,.047),.73,None,None),
        ("ash","honey ash lid true long grain",(.562,.381,.238),.48,V,W),
        ("inner","satin paler stone return and lower guide",(.233,.198,.143),.64,None,None)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=.25
        for im,i in ((t,"Roughness"),(b,"Base Color")):
            if im:
                q=w.nodes.new("ShaderNodeTexImage");q.image=im;w.links.new(q.outputs["Color"],p.inputs[i])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H366 parametric wall and ash face UV")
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

def get(O,k):
    p=[o for n,o in O.items() if k in n]
    if len(p)!=1:raise ValueError(f"missing or duplicate {k}")
    return p[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def disk_tree(z,dy,i=0):
    A,F,J=disc(z,dy,i)
    return BVHTree.FromPolygons(A,F)

def pose_tree(o,dx=0.,dy=0.,dz=0.):
    d=Vector((dx,dy,dz))
    return BVHTree.FromPolygons([o.matrix_world@v.co+d for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def assess(B,disc_at,pilot_at,lid_at):
    def gl(k):return get(B,k)
    S=gl(SHELL);F=gl(FRONT);D=gl(SHELF);L0=gl(LID);P=gl(PILOT);G=gl(GASKET)
    for a,b,n in ((S,F,"base and wall"),(S,D,"interior disc seat"),(F,D,"floor and shelf"),
                  (L0,P,"removable lid pilot"),(L0,G,"wood and resilient landing"),(S,G,"fixed landing face")):
        if not a.overlap(b):raise ValueError(f"floating cosmetic magazine part: {n}")
    padposes=[]
    for y in (0.,-.005,-.010,-.015,-.020,-.025,-.030,-.035,-.040,-.045,-.050,-.055,-.060,-.069,-.078,-.088):
        w=disc_at(BASE_Z,y,0)
        if any(g.overlap(w) for g in (S,F,D,G,L0,P)):raise ValueError(f"single rigid cotton witness blocked at horizontal travel {y}")
        padposes.append(y*1e3)
    blocked=0
    for y in (-.012,-.016,-.020,-.024,-.030,-.036,-.043,-.048,-.053):
        v1=disc_at(BASE_Z+PITCH,y,1)
        blocked+=bool(S.overlap(v1))
    if blocked<8:raise ValueError(f"second round not excluded by the narrow inner throat {blocked}")
    seat=[];W0=disc_at(BASE_Z,0.,0)
    for x in np.linspace(-.016,.016,7):
        for y in np.linspace(.001,.014,7):
            a=D.ray_cast((x,y,.020),(0.,0.,-1.),.018)[0]
            b=W0.ray_cast((x,y,.007),(0.,0.,1.),.012)[0]
            if a is None or b is None or not .000045<b[2]-a[2]<.000305:
                raise ValueError(f"invalid pad floor fit {x,y,a,b}")
            seat.append((b[2]-a[2])*1e3)
    view=0;width=0
    for j in np.linspace(C-6,C+6,13):
        a=(j-N/2)*2*pi/N;v=(sin(a),-cos(a),0.)
        for z in np.linspace(.048,.116,9):
            x0=(.052*v[0],.052*v[1],z)
            if S.ray_cast(x0,(-v[0],-v[1],0.),.030)[0] is not None:raise ValueError(f"checker sees occluded reserve slot {j,z}")
            view+=1
    for x in np.linspace(-.0246,.0246,19):
        for z in (.00965,.01026,.01102,.01165):
            if S.ray_cast((x,-.045,z),(0.,1.,0.),.033)[0] is not None:raise ValueError(f"side wall truncates useful outlet width {x,z}")
            width+=1
    for x in np.linspace(-.010,.010,9):
        for dy in (-.0235,-.025,-.0263):
            h=D.ray_cast((x,dy,.018),(0.,0.,-1.),.014)[0]
            if h is not None and h[2]>.00785:raise ValueError(f"false finger scallop high point {x,dy,h}")
    refills=[]
    for z in (.017,.042,.071,.102,.126,.135,.143,.149,.156,.165,.175):
        if any(t.overlap(disc_at(z,0.,1)) for t in (S,F,D,G)):
            raise ValueError(f"top loaded refill cannot enter true bore {z}")
        refills.append(z*1e3)
    for z in (0.,.0015,.003,.006,.009,.017,.029,.045):
        p,l=pilot_at(z),lid_at(z)
        if S.overlap(p) or S.overlap(l):raise ValueError(f"lid or inner pilot binds at {z}")
    return {"side_extract_pad_positions_mm":padposes,"neighbor_second_pad_blocked_pose_count":blocked,
            "actual_inner_support_points":len(seat),"dry_lower_seat_allowance_mm":[min(seat),max(seat)],
            "unblocked_reserve_window_rays":view,"measured_useful_outlet_width_rays":width,
            "vertical_top_refill_pad_z_positions_mm":refills,"lid_departure_check_positions":8}

def audit(out,fmt):
    sc,OB=load(out,fmt);target={n:c for n,g,k,c in parts()}
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    V=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid independent vanity magazine component {n,chi,target[n]}")
        N0+=len(b.verts);V.extend(tuple(o.matrix_world@v.co) for v in o.data.vertices);b.free()
    dm=np.ptp(V,axis=0)*1e3
    if not (73.2<dm[0]<75.3 and 72.7<dm[1]<75.5 and 153.7<dm[2]<155.5):
        raise ValueError(f"unexpected closed magazine bound {dm}")
    q=assess({n:tree(o) for n,o in OB.items()},disk_tree,
             lambda z:pose_tree(get(OB,PILOT),dz=z),lambda z:pose_tree(get(OB,LID),dz=z))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("glTF independent geometry or self-contained finish maps missing")
    return {"format":fmt,"independent_components":len(OB),"welded_vertices":N0,"closed_magazine_bounds_mm":np.round(dm,6).tolist(),
            **q,"scope":"dry digital rigid witnesses only; neither cotton consumable nor hygiene/production assertions"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Standalone cotton-round magazine with lower side outlet. Exact thin dry compressed numerical cotton witnesses are not exported and do not count as textile assets."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(out,ob,view):
    m=bpy.data.materials.new("H366 witness only warm white pressed nonwoven cotton");m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"];m.diffuse_color=(.69,.605,.485,1.)
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=.86
    p.inputs["Specular IOR Level"].default_value=.175
    p.inputs["Sheen Weight"].default_value=.22
    N0=44 if view=="load" else 31
    if view=="load":
        # Clearly detached lid stack, empty guide above the replenishment column.
        for n in (LID,PILOT,GASKET):
            q=get(ob,n);q.location.x=-.023;q.location.y=.077;q.location.z=-.13942
    for i in range(N0):
        dy=-.044 if i==0 and view=="draw" else 0.
        name=f"{DISC} {i:02}"
        O["witness"]=m;model(name,disc(BASE_Z+i*PITCH,dy,i,144 if dy else 80),"witness",2)
    if view=="load":
        for i in range(5):
            name=f"{DISC} refill  {i:02}"
            model(name,disc(.001+i*PITCH,-.004,63+i,144),"witness",2).location.x=.060

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.087,.059,.042,1.)
    p.inputs["Roughness"].default_value=.903;p.inputs["Specular IOR Level"].default_value=.165
    floor.location.z=-.0002
    stage(out,OB,view)
    V={"hero":((-.079,-.236,.146),(.001,-.004,.078),.190,1.24,-1.61,.114),
       "draw":((-.082,-.158,.070),(-.007,-.029,.021),.109,.80,-1.52,.069),
       "load":((-.140,-.191,.285),(.000,.033,.066),.240,1.11,-1.61,.107),
       "gallery":((-.039,-.172,.089),(-.004,-.023,.081),.093,1.06,-1.69,.064)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.164;k.inputs["Color"].default_value=(.266,.220,.183,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.06,-.65,1.14);l.data.energy=1175*side;l.data.size=1.03*s0;l.data.size_y=.48*s0
            l.data.color=(1.,.888,.781)
        elif l.location.y>0:
            o=(.76,.77,1.07);l.data.energy=870*side;l.data.size=.89*s0;l.data.size_y=.43*s0
            l.data.color=(.884,.935,1.)
        else:
            o=(1.12,-.89,.39);l.data.energy=413*side;l.data.size=1.07*s0;l.data.size_y=.41*s0
            l.data.color=(1.,.918,.835)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","draw","load","gallery"),default="hero")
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
