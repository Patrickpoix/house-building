"""H369 'Wren': a two-finger carried nail-polish-bottle holder.

The displaced cosmetic pencil sharpener duplicates accepted H401. This is
instead one original above-hand bottle-carrying accessory: twin open oval
cuffs, a spotted elastomer lattice, cradle floor and independent corner
liners. Dry bottle/finger shapes are temporary rigid geometry witnesses,
never exported. No human wear, load, spill or usability testing.
"""
from pathlib import Path
from math import sin,cos,pi
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H369"
BASE="pressed oval bottle cradle and cuff bridge"
CAGE="continuous open-lattice bottle carrier"
ZB=.02827
N=256
W=13
O={}
REFS="https://tweexy.com/products/tweexy-wearable-nail-polish-holder-ring ; https://www.essie.com/nail-polish/enamel/pinks/mademoiselle"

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

def oval_cuff(s):
    return (-.01255,.0124,.00837,.00905) if s<0 else (.01255,.01274,.00895,.00952)

def cut_ring(C,fn,start,end,n=156,smooth=False):
    G=len(C);V=[];F=[];U=[]
    for i,u in enumerate(np.linspace(0.,1.,n)):
        t=(1.-u)*start+u*end
        for p,q in C:
            V.append(fn(p,q,t,u))
    for i in range(n-1):
        for j in range(G):
            a=(j+1)%G;F.append((i*G+j,i*G+a,(i+1)*G+a,(i+1)*G+j))
            U.append(((j/G,i/n),((j+1)/G,i/n),((j+1)/G,(i+1)/n),(j/G,(i+1)/n)))
    for i in (0,n-1):
        k=len(V);V.append(tuple(np.mean(V[i*G:(i+1)*G],axis=0)))
        for j in range(G):
            F.append((i*G+j,i*G+(j+1)%G,k));U.append(((j/G,.12),((j+1)/G,.12),(.5,.45)))
    return V,F,U

def cuff(s):
    P=((- .00615,.00068),(-.00568,.00019),(-.00473,0.),(-.00369,-.00013),
       (.00372,-.00013),(.00472,0.),(.00569,.00026),(.00610,.00069),
       (.00625,.00126),(.00607,.00205),(.00568,.00280),(.00503,.00329),
       (.00394,.00355),(.00219,.00361),(-.00232,.00361),(-.00401,.00356),
       (-.00510,.00323),(-.00573,.00271),(-.00612,.00202))
    x0,z0,a,b=oval_cuff(s)
    def f(y,r,t,u):
        w=sin(pi*u)**.51;h=(.00004+.00049*w)*(sin(t+.57)**4)
        shoulder=.00050*(1.-w)**3
        c=cos(t);d=sin(t)
        return (x0+(a+r+h*.28-shoulder)*c,y*(.95+.11*w)+.00038*s*d,
                 z0+(b+r+h*.72-shoulder)*d+.00017*sin(2*t+s*.92))
    return cut_ring(P,f,-53*pi/180,233*pi/180,206)

def base():
    P=((.02232,.26),(.02236,.49),(.02240,.70),(.02255,.91),(.02286,.985),
        (.02412,1.0),(.02557,.997),(.02691,.984),(.02768,.955),(.02796,.910),
        (.02805,.805),(.02805,.652),(.02805,.442),(.02805,.248),(.02805,.097))
    def q(z,r,a):
        x=.02125*r*cos(a);y=.01792*r*sin(a)
        nz=.00035*sin(2*a+.34)*r*r*max(0.,(.0257-z)/.007)
        return(x,y,z+nz)
    return loops(P,q,224,False)

def cage_point(z,r,t):
    d=.00045*cos(4*t+.19)+.00019*sin(2*t)
    b=(z-.026)/.021
    q=r+d*(.48+.52*sin(pi*b)**2)
    return (q*cos(t),q*sin(t),z)

def cage():
    Z=(.02590,.02672,.02817,.02933,.03048,.03272,.03549,.03734,.03952,.04176,
       .04286,.04412,.04516,.04612,.04672,.04718)
    I=(.01554,.01545,.01532,.01533,.01538,.01537,.01534,.01535,.01538,.01540,
       .01543,.01553,.01568,.01587,.01621,.01666)
    E=(.01790,.01843,.01876,.01887,.01890,.01865,.01848,.01853,.01864,.01886,
       .01896,.01921,.01943,.01953,.01925,.01878)
    J=len(Z);A=J*N;V=[];F=[];U=[];edge={}
    def q(i,j,v):
        t=(j%N)*2*pi/N
        h=abs(((t+pi/4)%(pi/2))-pi/4)
        # Bell out into both stands at the ends of each physical window.
        c=(1.-min(1.,h/.5))*.7
        d=.82 if i in (4,9) else (.55 if i in (5,8) else .19)
        u0=t-(((t+pi/4)%(pi/2))-pi/4)*.19*d*c
        z=Z[i]
        if i==4:z-=.00042*v*c
        if i==9:z+=.00032*v*c
        return cage_point(z,(1-v)*I[i]+v*E[i],float(u0))
    for v in (0.,1.):
        for i in range(J):
            V.extend(tuple(q(i,j,v)) for j in range(N))
    for i in range(J-1):
        for j in range(N):
            d=((j+32)%64)-32
            if 4<=i<9 and -W<=d<W:continue
            k=(j+1)%N;a=i*N+j;b=i*N+k;c=(i+1)*N+k;d=(i+1)*N+j
            U0=((j/N,i/J),((j+1)/N,i/J),((j+1)/N,(i+1)/J),(j/N,(i+1)/J))
            F.extend(((a,b,c,d),(d+A,c+A,b+A,a+A)));U.extend((U0,U0[::-1]))
            for x,y in ((a,b),(b,c),(c,d),(d,a)):
                h=tuple(sorted((x,y)));edge[h]=edge.get(h,0)+1
    B={}
    for a,b in [k for k,v in edge.items() if v==1]:
        for k in (a,b):
            if k in B:continue
            i,j=divmod(k,N);Q=[k]
            for u in (.18,.42,.68,.86):
                Q.append(len(V));V.append(tuple(q(i,j,u)))
            Q.append(k+A);B[k]=Q
        for u in range(5):
            F.append((B[a][u],B[b][u],B[b][u+1],B[a][u+1]));U.append(((.11,u/5),(.91,u/5),(.91,(u+1)/5),(.11,(u+1)/5)))
    K=sorted(set(j for f in F for j in f));I0={a:b for b,a in enumerate(K)}
    return [V[k] for k in K],[tuple(I0[j] for j in f) for f in F],U

def liner(a):
    P=((.02926,.01557),(.02979,.01630),(.03183,.01665),(.03842,.01673),
       (.04168,.01646),(.04321,.01603),(.04378,.01542),(.04339,.01453),
       (.04274,.01389),(.04180,.01333),(.04044,.01291),(.0386,.01268),
       (.03643,.01264),(.03468,.01276),(.03252,.01301),(.03105,.01358),(.03020,.01426))
    def f(z,r,t,u):
        d=.00038*abs(2*u-1)**4
        zc=z+.00023*cos(2*pi*u)*sin(pi*(z-.029)/.016)
        return((r+d)*cos(t),(r+d)*sin(t),zc)
    return cut_ring(P,f,a-.198,a+.198,99)

def parts():
    yield ID+" "+BASE,base(),"sage",2
    yield ID+" "+CAGE,cage(),"clay",-8
    for s,k in ((-1.,"left"),(1.,"right")):
        yield ID+" "+k+" open molded finger cuff",cuff(s),"sage",2
    for i,a in enumerate(np.linspace(pi/4,7*pi/4,4),1):
        yield ID+f" inside dry-fit bead liner {i:02}",liner(a),"dark",2

def bottle():
    P=((0.,.004),(0.,.007),(0.,.00931),(.0001,.01040),(.00040,.01152),(.00102,.01216),(.00195,.01236),
       (.00408,.01242),(.0095,.01240),(.0143,.01233),(.0187,.01227),(.02236,.01203),(.02509,.01153),
       (.02783,.01013),(.02943,.00807),(.03028,.00544),(.03065,.00463),(.03379,.00468),(.0343,.00437))
    return loops(P,lambda z,r,t:(r*cos(t)*(1.+.005*cos(4*t)),r*sin(t)*(1.+.005*cos(4*t)),z),144,False)

def cap():
    P=((.0331,.00504),(.0331,.00636),(.03395,.00679),(.03788,.00685),(.04058,.00670),(.05216,.00626),
       (.05630,.00593),(.0577,.00540),(.05817,.00433),(.05826,.00265))
    return loops(P,lambda z,r,t:((r+.00013*cos(28*t))*cos(t),(r+.00013*cos(28*t))*sin(t),z),196,False)

def finger(s,dy=0.):
    x,z,A,B=oval_cuff(s)
    P=((- .0280,.514),(-.02740,.732),(-.0258,.892),(-.0237,.964),(-.0208,1.0),(-.0120,1.),
       (.012,1.),(.0199,1.),(.02290,.976),(.02452,.908),(.02605,.742),(.02690,.510))
    return loops(P,lambda y,r,t:(x+(A-.00091)*r*cos(t),y+dy,z+(B-.00094)*r*sin(t)),116,False)

def spec():
    return {(ID+" "+BASE):2,(ID+" "+CAGE):-8,
            **{ID+" "+k+" open molded finger cuff":2 for k in ("left","right")},
            **{ID+f" inside dry-fit bead liner {i:02}":2 for i in range(1,5)}}

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1140,dtype=np.float32)[None,:];v=np.linspace(0.,1.,640,dtype=np.float32)[:,None]
    a=.679+.030*np.sin(2*pi*(113*u+189*v))+.025*np.cos(2*pi*(175*u-152*v))+.016*np.sin(2*pi*(261*u+218*v))
    b=.57+.041*np.cos(2*pi*(127*u+33*v))+.032*np.sin(2*pi*(291*u+26*v))
    A=image_from_values(ID+" quiet compression-molded silicone satin",a,T/"frosted-sage-rough.png","Non-Color")
    B=image_from_values(ID+" softly textured pottery-red outer carrier",b,T/"burnished-clay-rough.png","Non-Color")
    for k,n,c,r,t in (
        ("sage","soft grey sage molded saddle and cuffs",(.117,.225,.168),.67,A),
        ("clay","burnt rose autumn cage carrier",(.363,.150,.098),.59,B),
        ("dark","low-sheen espresso compliant inner bead",(.078,.058,.047),.75,A)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=.241
        q=w.nodes.new("ShaderNodeTexImage");q.image=t;w.links.new(q.outputs["Color"],p.inputs["Roughness"])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H369 molded saddle and cage return UV")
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

def witness_tree(g,dx=0.,dy=0.,dz=0.):
    V,F,_=g
    return BVHTree.FromPolygons([(x+dx,y+dy,z+dz) for x,y,z in V],F)

def assess(B,bot,fin):
    P=get(B,BASE);C=get(B,CAGE)
    if not P.overlap(C):raise ValueError("upper cradle shell unseated")
    fingers=[];bottom=[];clear=[];vent=0
    F=[]
    for s,k in ((-1.,"left"),(1.,"right")):
        H=get(B,k+" open molded finger cuff")
        if not P.overlap(H):raise ValueError(f"floating above-hand cuff {k}")
        F.append(H)
        for y in (-.038,-.030,-.022,-.014,-.006,.0,.008,.018,.028,.039):
            W=fin(s,y)
            if H.overlap(W) or P.overlap(W) or C.overlap(W):raise ValueError(f"rigid oval sizing witness binds {k,y}")
        c,z,a,b=oval_cuff(s)
        G=fin(s,0.);Q=0;D0=[]
        for t in np.linspace(-41*pi/180,221*pi/180,35):
            for y in (-.004,-.002,0.,.002,.004):
                v=(cos(t),0.,sin(t));p=(c,y,z)
                a=H.ray_cast(p,v,.015)[0];b=G.ray_cast(p,v,.013)[0]
                if a is None or b is None:raise ValueError(f"not a real curved oval guide {k,t,y}")
                d=(np.linalg.norm(np.asarray(a)-p)-np.linalg.norm(np.asarray(b)-p))*1e3
                if not .45<d<1.68:raise ValueError(f"rigid open cuff local allowance invalid {k,t,y,d}")
                D0.append(float(d));Q+=1
        for y in (-.0035,-.00174,.0,.0018,.0034):
            for x in np.linspace(c-.0022,c+.0022,7):
                if H.ray_cast((x,y,z-.015),(0.,0.,1.),.015)[0] is not None:
                    raise ValueError(f"falsely plugged open lower split cuff {k,x,y}")
        fingers.append({"side":k,"axial_gauge_path_positions":10,"tested_true_oval_bore_points":Q,
                        "dry_cuff_clearance_mm":[min(D0),max(D0)],"open_split_channel_rays":35})
    if F[0].overlap(F[1]):raise ValueError("different fingers' open cuffs cross")
    L=[]
    for i,a in enumerate(np.linspace(pi/4,7*pi/4,4),1):
        n=get(B,f"inside dry-fit bead liner {i:02}")
        if not C.overlap(n):raise ValueError(f"floating inward liner {i}")
        L.append(n)
        G=bot(ZB)
        for v in (-.096,-.048,.0,.048,.096):
            for z in (.0349,.03563,.03644,.03719,.03799,.03845,.03930):
                t=a+v;x0=(0.,0.,z);r=(cos(t),sin(t),0.)
                p=n.ray_cast(x0,r,.030)[0];q=G.ray_cast(x0,r,.030)[0]
                if p is None or q is None:raise ValueError(f"no physical inner grip liner at nominal bottle {i,t,z}")
                d=(np.linalg.norm(np.asarray(p)-x0)-np.linalg.norm(np.asarray(q)-x0))*1e3
                if not .085<d<.62:raise ValueError(f"sample dry fit too loose or intersecting {i,t,z,d}")
                clear.append(float(d))
    positions=(0.,.002,.005,.009,.014,.019,.027,.035,.044,.053)
    for dz in positions:
        Q=bot(ZB+dz)
        if any(X.overlap(Q) for X in (P,C,*L)):raise ValueError(f"rigid bottle placement fails straight vertical target {dz}")
    Q=bot(ZB)
    for x in np.linspace(-.005,.005,7):
        for y in np.linspace(-.005,.005,7):
            p=P.ray_cast((x,y,.038),(0.,0.,-1.),.018)[0]
            w=Q.ray_cast((x,y,.025),(0.,0.,1.),.014)[0]
            if p is None or w is None or not .00012<w[2]-p[2]<.00034:raise ValueError("dry bottle should stand directly above the actual bridge seat")
            bottom.append((w[2]-p[2])*1e3)
    for a in np.linspace(0.,3*pi/2,4):
        for da in np.linspace(-.18,.18,9):
            r=(cos(a+da),sin(a+da),0.)
            for z in np.linspace(.032,.040,9):
                p=(.037*r[0],.037*r[1],z)
                if C.ray_cast(p,(-r[0],-r[1],0.),.029)[0] is not None:raise ValueError("display window is not a true through opening")
                vent+=1
    return {"nominal_two_inert_oval_finger_gauges":fingers,"upright_bottle_gauge_checked_lift_positions_mm":[z*1e3 for z in positions],
            "dry_bottle_four_inner_bead_points":len(clear),"dry_bottle_radial_bead_gap_mm":[min(clear),max(clear)],
            "actual_bottle_heel_seat_points":len(bottom),"dry_heel_support_gap_mm":[min(bottom),max(bottom)],
            "four_open_lattice_windows_rays":vent}

def audit(out,fmt):
    sc,OB=load(out,fmt);target=spec()
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid independent bottle helper geometry {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)))
    dm=np.ptp(A,axis=0)*1e3
    if not (46.8<dm[0]<50.5 and 37.4<dm[1]<41.4 and 44.0<dm[2]<47.5):
        raise ValueError(f"unexpected original dry empty holder bounds {dm}")
    result=assess({n:tree(o) for n,o in OB.items()},
                  lambda z:witness_tree(bottle(),dz=z),lambda s,y:witness_tree(finger(s,y)))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<2 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("glTF original holder components or portable finish textures missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"closed_empty_holder_bounds_mm":np.round(dm,6).tolist(),
            **result,"scope":"rigid dry staging gauges only; no actual fingers, force, ergonomics, spill, load or safety assertions"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Independently designed dual-finger carried nail-polish-bottle holder; inert dry gauge witnesses only. No actual wear, safety, grip/force or usability traits certified."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def witness():
    for k,c,r,sp in (
        ("w_bottle",(.162,.051,.069),.25,.38),
        ("w_cap",(.401,.311,.199),.45,.251),
        ("w_oval",(.235,.150,.091),.79,.21)):
        f=bpy.data.materials.new("H369 INERT GAUGE ONLY "+k);f.use_nodes=True;f.diffuse_color=(*c,1.)
        p=f.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=sp
        O[k]=f
    for n,g,m in (("Refill gauge bottle silhouette",bottle(),"w_bottle"),("Closed abstract gauge cap",cap(),"w_cap")):
        o=model("H369 stage only "+n,g,m,2);o.location.z=ZB

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    if view in ("hero","fit"):witness()
    if view=="fit":
        for s,k in ((-1.,"left"),(1.,"right")):
            model("H369 stage only inert oval gauge "+k,finger(s), "w_oval",2)
    z=min(float((o.matrix_world@v.co)[2]) for o in OB.values() for v in o.data.vertices)
    stage_floor=z-.00015
    if view=="fit":stage_floor=min(stage_floor,.0031)
    floor.location.z=stage_floor
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.083,.062,.044,1.);p.inputs["Roughness"].default_value=.892
    p.inputs["Specular IOR Level"].default_value=.174
    V={"hero":((.094,-.136,.125),(.000,.000,.043),.100,1.04,-1.76,.079),
       "beads":((.049,-.079,.117),(.000,.000,.0353),.068,.88,-1.59,.054),
       "fit":((-.109,-.166,.112),(.000,.000,.041),.123,.94,-1.56,.086),
       "cuffs":((.021,-.093,.047),(.000,.000,.0148),.072,.83,-1.55,.055)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.167;k.inputs["Color"].default_value=(.261,.222,.181,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.05,-.69,.91) if view!="cuffs" else (-1.16,-.75,.42)
            l.data.energy=1265*side;l.data.size=.96*s0;l.data.size_y=.38*s0;l.data.color=(1.,.887,.807)
        elif l.location.y>0:
            o=(.61,.96,.98);l.data.energy=1070*side;l.data.size=.83*s0;l.data.size_y=.42*s0;l.data.color=(.876,.936,1.)
        else:
            o=(1.18,-.86,.48);l.data.energy=361*side;l.data.size=.93*s0;l.data.size_y=.32*s0;l.data.color=(1.,.936,.866)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","beads","fit","cuffs"),default="hero")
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
