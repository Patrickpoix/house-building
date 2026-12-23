"""H092 • Fenlight, original low-iron glass aquarium.
Five separately editable real glass panes, filled 45-degree miter bond lines,
concave interior and base silicone coves, two removable glass lids, cable
clearance and distinct support clips. Render-only decorative water and
scenery are explicitly not part of either asset export. Digital modeling,
not a water-testing, capacity, structural or livestock suitability claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H092"
REFS=("https://ultumnaturesystems.com/rimless-glass-tanks/",
      "https://ultumnaturesystems.com/prism/",
      "https://fluvalaquatics.com/uk/shop/product/visi-white")
VIEWS=("hero","empty","open","waterline","miter","cable","base","lid")
EXPECTED=58
X=216.0;Y=128.75;T=6.15;GAP=.356
Z0=6.14;Z1=13.29;P0=13.81;TOP=285.84
LID0=278.69;LID1=282.84
LX=208.06;FY0=-118.94;FY1=54.19;RY0=57.14;RY1=118.63
CX=145.77;CW=13.98;CD=20.60
WL=242.72
BOTTOM="Pane_low_iron_independent_tempered_floor_glass"
FRONT="Pane_low_iron_front_dual_45_degree_miters"
BACK="Pane_low_iron_back_dual_45_degree_miters"
LEFT="Pane_low_iron_left_dual_45_degree_miters"
RIGHT="Pane_low_iron_right_dual_45_degree_miters"
LIDF="Lid_front_own_4mm_low_iron_grasp_panel"
LIDR="Lid_rear_low_iron_open_cable_notch_panel"
FOOT="Mat_continuous_separate_dark_olive_leveling_pad"
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","empty","open","waterline","miter","cable","base","lid"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep asset in local Studio")
    return a

def outward(n,V,F,U):
    # Establish one coherent orientation per closed component, then use its
    # signed tetrahedral sum after the world-axis/reflection mapping.
    # Reverse corresponding UV loops as well; there is no normal-only fix.
    edges={};adj=[[] for _ in F]
    for i,q in enumerate(F):
        for a,b in zip(q,q[1:]+q[:1]):
            if a==b:raise ValueError("collapsed face edge "+n)
            e=(min(a,b),max(a,b))
            edges.setdefault(e,[]).append((i,a<b))
    for p in edges.values():
        if len(p)!=2:raise ValueError("nonmanifold generator edge "+n)
        (i,a),(j,b)=p
        adj[i].append((j,a==b));adj[j].append((i,a==b))
    A=np.asarray(V,dtype=np.float64);flags={}
    for i in range(len(F)):
        if i in flags:continue
        flags[i]=False;queue=[i]
        for j in queue:
            for k,swap in adj[j]:
                wanted=bool(flags[j]^swap)
                if k not in flags:flags[k]=wanted;queue.append(k)
                elif flags[k]!=wanted:raise ValueError("nonorientable generator "+n)
        start=A[F[i][0]];vol0=[]
        for j in queue:
            p=A[list(F[j])]-start
            a,b=np.cross(p[1:-1],p[2:]),p[0]
            vol0.append(float(np.sum(a@b))*(-1. if flags[j] else 1.))
        vol=math.fsum(vol0)
        if abs(vol)<1.e-6:raise ValueError("zero oriented generator volume "+n)
        if vol<0.:
            for j in queue:flags[j]=not flags[j]
    return ([tuple(q[::-1] if flags[i] else q) for i,q in enumerate(F)],
            [tuple(q[::-1] if flags[i] else q) for i,q in enumerate(U)])

def faces_to_uv(V,F,s=113.):
    out=[]
    for q in F:
        a=np.asarray([V[k] for k in q]);b=np.sum(np.cross(a,np.roll(a,-1,axis=0)),axis=0)
        # Seam-free face islands; choose a physical-size projection with nonzero area.
        if abs(b[2])>=max(abs(b[0]),abs(b[1])):i,j=0,1
        elif abs(b[1])>abs(b[0]):i,j=0,2
        else:i,j=1,2
        out.append(tuple((.5+float(a0[i])/s,.5+float(a0[j])/s) for a0 in a))
    return out
def mesh(c,n,V,F,m,uv=None,smooth=False,flags=None):
    # Native build stores explicitly positively oriented faces even on
    # separate connected needles and on the thinnest portal and guide parts.
    U=faces_to_uv(V,F) if uv is None else uv
    Q,U=outward(n,V,F,U)
    me=bpy.data.meshes.new(n+" / mm authored editable")
    me.from_pydata([tuple(float(t)*.001 for t in p) for p in V],[],Q);me.update()
    for mm in (m if flags is not None else (m,)):me.materials.append(mm)
    L=me.uv_layers.new(name="UVMap")
    for p,W in zip(me.polygons,U,strict=True):
        for i,w in zip(p.loop_indices,W,strict=True):L.data[i].uv=w
        p.use_smooth=bool(smooth and len(p.vertices)==4)
        if flags is not None:p.material_index=int(flags[p.index])
    o=bpy.data.objects.new(n,me);c.objects.link(o)
    return o
def ins(c,n,data,m,fn=None):
    V,F,U=data
    return mesh(c,n,V if fn is None else [fn(*p) for p in V],F,m,U)
def bx(c,n,x0,x1,y0,y1,a,b,r,m):
    r=min(.482*(x1-x0),.482*(y1-y0),r)
    return ins(c,n,blank(rounded(x0,x1,y0,y1,r),flat(a),flat(b)),m)
def rz(c,n,x,y,a,b,r,d,m,N=48):
    return ins(c,n,annulus(x,y,r,d,a,b,n=N) if d else blank(circle(x,y,r,N),flat(a),flat(b)),m)
def norm(V):return V/np.maximum(1.e-12,np.linalg.norm(V,axis=-1,keepdims=True))

def tube_v(P,R,N=12):
    P=np.asarray(P,dtype=np.float64);R=np.broadcast_to(R,(len(P),));K=len(P)
    D=norm(np.vstack((P[1]-P[0],P[2:]-P[:-2],P[-1]-P[-2])))
    # Parallel transport keeps the circular bristles and spring wire clear
    # through their continuous bends without roll discontinuities.
    a=np.array((1.,0.,0.)) if abs(D[0,0])<.9 else np.array((0.,1.,0.))
    T=[]
    for d in D:
        a=norm(a-(a@d)*d);b=np.cross(d,a);T.append((a,b))
    t=np.arange(N)*math.tau/N;Q=np.asarray(T)
    V=(P[:,None,:]+R[:,None,None]*(np.cos(t)[None,:,None]*Q[:,0:1,:]+np.sin(t)[None,:,None]*Q[:,1:2,:])).reshape((-1,3))
    F=[]
    for i in range(K-1):
        for a in range(N):
            b=(a+1)%N
            F.append((i*N+a,i*N+b,(i+1)*N+b,(i+1)*N+a))
    F += [tuple(range(N-1,-1,-1)),tuple((K-1)*N+i for i in range(N))]
    return V.tolist(),F

def grads(P):
    Q=np.asarray(P,dtype=np.float64)
    D=norm(np.vstack((Q[1]-Q[0],Q[2:]-Q[:-2],Q[-1]-Q[-2])))
    t=np.array((0.,1.,0.)) if abs(D[0,1])<.91 else np.array((1.,0.,0.))
    U=[];V=[]
    for a in D:
        t=norm(t-(a@t)*a);U.append(t);V.append(np.cross(a,t))
    return Q,D,np.asarray(U),np.asarray(V)
def spline(P,N=14):
    Q=np.asarray(P,dtype=float);R=[]
    S=np.diff(Q,axis=0);L=np.linalg.norm(S,axis=1);A=np.r_[L[0],L];B=np.r_[L,L[-1]]
    T=norm(np.vstack((S[0],Q[2:]-Q[:-2],S[-1])))*np.minimum(A,B)[:,None]
    for i,(a,b) in enumerate(zip(Q,Q[1:])):
        for t in np.linspace(0.,1.,N,endpoint=False):
            z=3*t*t-2*t*t*t;u=t**3-2*t*t+t;v=t**3-t*t
            R.append((1.-z)*a+z*b+u*T[i]+v*T[i+1])
    R.append(Q[-1])
    return np.asarray(R)

def offset(P,d):
    P=np.asarray(P,dtype=float)
    sign=math.copysign(1.,np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1)))
    V=norm(np.roll(P,-1,axis=0)-P)
    W=sign*np.column_stack((-V[:,1],V[:,0]));U=np.roll(W,1,axis=0)
    f=d/np.maximum(1.e-9,1.+np.einsum("ij,ij->i",U,W))
    return P+(U+W)*f[:,None]
def arris(P,s=.25):
    Q=np.asarray(P);W=[]
    for i,p in enumerate(Q):
        L=Q[i-1]-p;R=Q[(i+1)%len(Q)]-p
        for d in (L,R):
            q=np.linalg.norm(d);W.append(tuple(p+d*min(q*.23,s)/q))
    return W
def glass(c,n,P,lo,hi,g,e,a=.36,v=.24):
    # Face offsets and safe small facets are physical polygon arrises.
    N=len(P)*2;V=[];F=[];M=[]
    for z,d in ((lo,a),(lo+a,0.),(hi-a,0.),(hi,a)):
        for x,y in arris(offset(P,d),v):
            V.append((x,y,z))
    for j in range(3):
        for i in range(N):
            k=(i+1)%N
            F.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
            M.append(int(j in (0,2) or i%2==0))
    F.extend((tuple(range(N-1,-1,-1)),tuple(3*N+i for i in range(N))));M.extend((0,0))
    return mesh(c,n,V,F,(g,e),smooth=False,flags=M)
def panels(c,M):
    g,e,seal,bronze,wood,foam,char,ivory=M
    P=((-X,-Y),(X,-Y),(X,Y),(-X,Y));glass(c,BOTTOM,P,Z0,Z1,g,e,.46,.44)
    y=((-X+GAP,-Y),(X-GAP,-Y),(X-T-GAP,-Y+T),(-X+T+GAP,-Y+T))
    for s,n in ((1,FRONT),(-1,BACK)):
        glass(c,n,[(a,s*b) for a,b in y],P0,TOP,g,e,.46,.37)
    x=((X,-Y+GAP),(X,Y-GAP),(X-T,Y-T-GAP),(X-T,-Y+T+GAP))
    for s,n in ((1,RIGHT),(-1,LEFT)):
        glass(c,n,[(s*a,b) for a,b in x],P0,TOP,g,e,.46,.37)
def corner_name(s,t,k):
    return "Seal_"+str(s)+"_"+str(t)+"_"+k
def rectangle(x,y):
    return ((-x,-y),(x,-y),(x,y),(-x,y))
def path_section(c,n,P,Q,m,fn=None):
    return ins(c,n,blank(P,flat(Q[0]),flat(Q[1])),m,fn)
def film(c,M):
    g,e,seal,bronze,wood,foam,char,ivory=M
    for s in (-1,1):
        for t in (-1,1):
            def plane(a,b):
                return (s*(X-a+b/math.sqrt(2.)),t*(Y-a-b/math.sqrt(2.)))
            P=[plane(u,v) for u,v in ((.43,-.426),(T+.32,-.426),(T+.32,.426),(.43,.426))]
            path_section(c,corner_name(s,t,"continuous_actual_45_miter_bond"),P,(13.11,284.81),seal)
            q=[(-.155,-.155),(-.165,2.67)]
            for a in np.linspace(.096,math.pi*.5-.061,20):
                q.append((2.64*(1.-math.cos(a)),2.64*(1.-math.sin(a))))
            q.append((2.69,-.172))
            P=[(s*(X-T-a),t*(Y-T-b)) for a,b in q]
            path_section(c,corner_name(s,t,"concave_visible_internal_corner_cove"),P,(13.1,284.24),seal)
    outer=rectangle(X-.14,Y-.14);inner=rectangle(X-T+.17,Y-T+.17)
    V=[(a,b,z) for z in (13.14,14.21) for q in (outer,inner) for a,b in q];F=[]
    for i in range(4):
        j=(i+1)%4
        F.extend(((i,j,8+j,8+i),(4+i,12+i,12+j,4+j),(i,4+i,4+j,j),(8+i,8+j,12+j,12+i)))
    mesh(c,"Seal_continuous_base_bond_loop_under_all_four_panes",V,F,seal,smooth=False)
    P=[(-.271,12.96),(-.271,17.46)]
    for t in np.linspace(.084,math.pi*.5-.07,28):
        P.append((3.86*(1.-math.cos(t)),13.32+4.01*(1.-math.sin(t))))
    P.extend(((3.88,13.12),(3.65,12.98)))
    for s in (-1,1):
        path_section(c,"Seal_separate_continuous_Y_inner_floor_cove_"+str(s),P,(-X+T-.19,X-T+.19),seal,
                     lambda a,b,x:(x,s*(Y-T-a),b))
        path_section(c,"Seal_separate_continuous_X_inner_floor_cove_"+str(s),P,(-Y+T-.17,Y-T+.17),seal,
                     lambda a,b,y:(s*(X-T-a),y,b))

def clip_cfg():
    for s in (-1,1):
        for y in (-79.85,18.62,94.56):
            k=str(s)+"_Side_"+str(round(y))
            yield k,lambda a,z,b,s=s,y=y:(s*(X-a),y+b,z)
        for x in (-107.14,110.67):
            k=str(s)+"_Long_"+str(round(x))
            yield k,lambda a,z,b,s=s,x=x:(x+b,s*(Y-a),z)
def clips(c,M):
    g,e,seal,bronze,wood,foam,char,ivory=M
    P=((-2.48,277.1),(-2.68,286.18),(-1.66,288.29),(.13,288.75),(7.03,288.75),(8.8,287.12),
       (9.46,278.06),(18.21,278.06),(19.52,277.06),(19.47,276.25),(18.15,275.69),(8.02,275.69),
       (7.39,277.13),(7.26,286.31),(-.34,286.31),(-.46,276.9))
    for q,f in clip_cfg():
        P2=arris(P,.248)
        path_section(c,"Support_actual_hard_over_rim_U_clip_"+q,P2,(-8.72,8.72),bronze,f)
        R=rounded(9.31,18.15,-7.32,7.32,1.19)
        path_section(c,"Support_actual_lid_isolation_seat_"+q,R,(278.02,278.69),foam,
                     lambda x,y,z,f=f:f(x,z,y))
        R=rounded(.29,5.87,-6.68,6.68,1.03)
        path_section(c,"Support_real_under_clip_rim_cushion_"+q,R,(285.81,286.31),seal,
                     lambda x,y,z,f=f:f(x,z,y))
def notched():
    x0=CX-CW;x1=CX+CW;y=RY1-CD;D=4.07
    P=[(-LX,RY0),(LX,RY0),(LX,RY1),(x1,RY1)]
    for a in np.linspace(0.,-math.pi*.5,14):
        P.append((x1-D+D*math.cos(a),y+D+D*math.sin(a)))
    for a in np.linspace(-math.pi*.5,-math.pi,14):
        P.append((x0+D+D*math.cos(a),y+D+D*math.sin(a)))
    return P+[(x0,RY1),(-LX,RY1)]
def wood_loop(c,M):
    g,e,seal,bronze,wood,foam,char,ivory=M
    P=rounded(-39.55,39.55,285.12,306.41,7.51);Q=rounded(-28.23,28.23,289.08,300.81,4.61)
    y=-63.77;V=[];F=[];U=[];N=len(P)
    for d,A in ((-4.93,P),(-4.93,Q),(4.93,Q),(4.93,P)):
        V.extend((x,y+d,z) for x,z in A)
    for j in range(4):
        a=j*N;b=(j+1)%4*N
        for i in range(N):
            q=(i+1)%N;f=(a+i,a+q,b+q,b+i)
            F.append(f);U.append(tuple((.5+V[k][0]/87.,.5+(V[k][2]-293.)/33.) for k in f))
    mesh(c,"Lid_front_wooden_full_through_grasp_bridge",V,F,wood,U,smooth=False)
    for x,j in ((-28.87,"L"),(28.87,"R")):
        bx(c,"Lid_front_integral_grasp_warm_bronze_stub_"+j,x-5.59,x+5.59,y-4.61,y+4.61,283.21,285.89,2.31,bronze)
        bx(c,"Lid_front_independent_grasp_anti_ring_gasket_"+j,x-6.21,x+6.21,y-5.71,y+5.71,282.62,283.26,2.69,foam)
    bx(c,"Lid_rear_low_satin_copper_press_lift_tab",-27.10,27.10,92.75,111.21,282.69,285.72,4.37,bronze)
def lids(c,M):
    g,e,seal,bronze,wood,foam,char,ivory=M
    F=((-LX,FY0),(LX,FY0),(LX,FY1),(-LX,FY1))
    glass(c,LIDF,F,LID0,LID1,g,e,.34,.71)
    glass(c,LIDR,notched(),LID0,LID1,g,e,.34,.57)
    wood_loop(c,M)
def support(c,M):
    g,e,seal,bronze,wood,foam,char,ivory=M
    bx(c,FOOT,-X-.25,X+.25,-Y-.27,Y+.27,0.,Z0+.05,3.31,foam)
    bx(c,"Mat_low_visible_biscuit_corner_signature_tag",-196.4,-144.55,-Y-1.37,-Y+.22,2.24,3.85,.658,ivory)
def product(c,M):
    panels(collection("01 • Five distinct pane solids with real polished arrises",c),M)
    film(collection("02 • Continuous miter adhesive, discrete coherent inner and lower coves",c),M)
    lids(collection("03 • Independent low-profile divided cover with open cable notch",c),M)
    clips(collection("04 • Over-rim clips and separately editable insulating pads",c),M)
    support(collection("05 • Warm dark leveling pad",c),M)

def pbr(N,k):
    rng=np.random.default_rng(920983+k*34123);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,38,N);c=lattice(rng,118,N);d=lattice(rng,196,N)
    if k==0:
        f=math.tau*(61.*Y+.266*a+.064*b+.321*np.sin(math.tau*(1.91*X+2.*Y)))
        G=.073*a+.044*b+.028*c+.028*d-.179*np.maximum(0.,np.cos(f))**8
        C=(.563,.352,.212)
    elif k==1:
        G=.053*a+.047*b+.079*c+.046*d;C=(.259,.319,.262)
    else:
        G=.063*a+.068*b+.043*c+.021*d;C=(.584,.470,.341)
    h=G*.211;dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.963+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H092_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H092 Fenlight "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.435
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m

def transmissive(label,b,rough,T,ior):
    m,q=mat(label,rough,b)
    q.inputs["Transmission Weight"].default_value=T
    q.inputs["IOR"].default_value=ior
    return m
def materials(out):
    g=transmissive("H092 low iron full thickness clear panes",(.964,.992,.979),.036,.992,1.472)
    e=transmissive("H092 polished mineral edge with subtle light sage refraction",(.713,.935,.821),.028,.984,1.476)
    seal=transmissive("H092 warm grey fully shaped seam silicone",(.509,.620,.543),.245,.721,1.437)
    bronze=mat("H092 mellow dark pewter–bronze clip with satin lift grip",.446,(.381,.283,.168),.562)[0]
    wood=mapped(out,"H092 oiled warm smoked elm independent raised grasp frame",.52,(.563,.352,.212),0)
    foam=mapped(out,"H092 dark quiet sage low-profile leveling material",.834,(.259,.319,.262),1)
    char=mat("H092 shaded warm coated neutral tone",.696,(.165,.154,.115),.09)[0]
    ivory=mapped(out,"H092 warm unbleached cotton corner badge",.775,(.584,.470,.341),2)
    return g,e,seal,bronze,wood,foam,char,ivory
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H092 Fenlight • low-iron mitered aquarium",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original five-pane tank, solid molded seam elements, independent split lid and true cable clearance. Decorative water, plants, rocks and cable are photo props only."
    product(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=65.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None













def has_bounds(W,n,lo,hi):
    a=W[n];q=a.min(axis=0);r=a.max(axis=0)
    return bool(np.all(q<=np.array(lo)+.025) and np.all(r>=np.array(hi)-.025))
def evidence(W,ray):
    def R(n,p,d,L):
        q=ray(n,p,d,L)
        return np.asarray(q) if q is not None else None
    widths=[]
    x_points=((FRONT,1,-1.,Y),(BACK,1,1.,Y),(LEFT,0,-1.,X),(RIGHT,0,1.,X))
    for n,i,s,u in x_points:
        h=np.array((23.57,15.16,101.43));v=np.zeros(3)
        k=h.copy();h[i]=s*(u+16.6);k[i]=s*(u-T-14.4);v[i]=s
        a=R(n,tuple(h),tuple(-v),26.);b=R(n,tuple(k),tuple(v),27.)
        if a is None or b is None or abs(abs(a[i]-b[i])-T)>.011:
            raise ValueError("real low iron wall thickness changed "+n)
        widths.append(float(abs(a[i]-b[i])))
    A=R(BOTTOM,(.38,.51,21.7),(0.,0.,-1.),24.)
    B=R(BOTTOM,(.38,.51,-3.61),(0.,0.,1.),24.)
    if A is None or B is None or abs(A[2]-B[2]-7.15)>.01:raise ValueError("real independent glass base lost")
    miter=[];overlap=[]
    for s in (-1,1):
        for t in (-1,1):
            n=LEFT if s<0 else RIGHT;m=FRONT if t<0 else BACK
            c=corner_name(s,t,"continuous_actual_45_miter_bond")
            i=corner_name(s,t,"concave_visible_internal_corner_cove")
            for z in (19.4,37.11,102.66,197.27,264.97):
                d=np.array((s,-t,0.))/math.sqrt(2.)
                for w in (.92,2.88,4.32,5.71):
                    p=np.array((s*(X-w),t*(Y-w),z))
                    a=R(n,tuple(p),tuple(d),2.4);b=R(m,tuple(p),tuple(-d),2.4)
                    A0=R(c,tuple(p),tuple(d),1.5);B0=R(c,tuple(p),tuple(-d),1.5)
                    if any(q is None for q in (a,b,A0,B0)):
                        raise ValueError("four true miter joints need real continuous transparent adhesive")
                    g=float(np.linalg.norm(a-b));k=float(np.linalg.norm(A0-B0))
                    if not .493<g<.518 or not .839<k<.864 or k-g<.31:
                        raise ValueError("actual miter kerf and overlapping continuous bond width")
                    miter.append(g);overlap.append(k-g)
                p=(s*(X-T-6.74),t*(Y-T-6.74),z)
                if R(i,p,tuple(norm(np.array((s,t,0.)))),14.) is None:
                    raise ValueError("concave cove not actually present above base")
    floor=[]
    for s in (-1,1):
        for i in (0,1):
            n=(FRONT,BACK)[int(s>0)] if i else (LEFT,RIGHT)[int(s>0)]
            p=np.array((19.32,22.13,22.1));p[i]=s*((X,Y)[i]-T*.54)
            H=R(n,(float(p[0]),float(p[1]),3.7),(0.,0.,1.),18.1)
            L=R(BOTTOM,tuple(p),(0.,0.,-1.),16.2)
            q=R("Seal_continuous_base_bond_loop_under_all_four_panes",tuple(p),(0.,0.,-1.),15.9)
            if H is None or L is None or q is None or not (.5<H[2]-L[2]<.54 and q[2]-H[2]>.33):
                raise ValueError("actual continuous bottom bed missing under glass "+str(n))
            floor.append(float(H[2]-L[2]))
    gap=[]
    for key,f in clip_cfg():
        n="Support_actual_hard_over_rim_U_clip_"+key;m="Support_actual_lid_isolation_seat_"+key
        if R(n,f(3.1,286.12,0.),(0.,0.,-1.),13.) is not None:
            raise ValueError("literal over-rim neck aperture obstructed")
        a=f(13.34,292.,.13);b=R(m,a,(0.,0.,-1.),19.)
        aa=(a[0],a[1],274.1);I=LIDF if aa[1]<FY1 else LIDR
        c=R(I,aa,(0.,0.,1.),13.)
        if b is None or c is None or abs(b[2]-c[2])>.032:
            raise ValueError("lid actual isolated contact seat not supported "+key)
        gap.append(float(abs(c[2]-b[2])))
    for x in (-165.33,-42.1,76.41,158.13):
        for q in (0.,.055,-.063):
            y=(FY1+RY0)*.5+q
            if R(LIDF,(x,y,298.),(0.,0.,-1.),23.) is not None or R(LIDR,(x,y,298.),(0.,0.,-1.),23.) is not None:
                raise ValueError("real air seam between covers must not be closed")
    k=RY1-7.31
    for t in np.arange(42)*math.tau/42.:
        x=CX+3.19*math.cos(t);y=k+3.19*math.sin(t)
        if R(LIDR,(x,y,295.),(0.,0.,-1.),21.) is not None:
            raise ValueError("cable witness hits rear glass notch rim")
    for x,y in ((CX,k-15.14),(CX+CW+2.96,k),(CX-CW-3.17,k)):
        if R(LIDR,(x,y,295.),(0.,0.,-1.),21.) is None:
            raise ValueError("the cable notch must open only locally at the rear edge")
    if not has_bounds(W,FOOT,(-X,-Y,0.),(X,Y,Z0)):
        raise ValueError("independent full load-spreading pad not present")
    return {"four_actual_wall_thicknesses_mm":[round(v,6) for v in widths],
            "actual_separate_base_thickness_mm":round(float(A[2]-B[2]),5),
            "actual_continuous_miter_joint_samples":len(miter),"diagonal_joint_gap_mm":round(min(miter),6),
            "additional_overlap_through_bond_film_mm":round(min(overlap),6),
            "continuous_base_geometry_joint_gap_mm":round(min(floor),5),
            "independent_isolated_lid_seat_mounts":len(gap),"largest_measured_seat_air_mm":round(max(gap),5),
            "actual_split_cover_open_gap_mm":round(RY0-FY1,5),
            "open_rear_cable_notch_outside_measurements_mm":[2*CW,CD],
            "physical_6p38mm_cable_witness_projected_rays":42,"dry_geometry_only_no_leak_or_pressure_test":True}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("asset-only independent meshes "+str(len(O)))
    S=[];W={}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, minface={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if n in (BOTTOM,FRONT,BACK,LEFT,RIGHT,LIDF,LIDR) and (E!=2 or len(o.data.materials)!=2):
                raise ValueError("expected every pane to have distinct arris material and closed volume")
            if n in ("Seal_continuous_base_bond_loop_under_all_four_panes","Lid_front_wooden_full_through_grasp_bridge") and E!=0:
                raise ValueError("unwanted face across distinct base and grasp openings")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"actual_assembly":evidence(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H092 Fenlight")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed PBR images")
        vals={m.name:float(m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value)
              for m in bpy.data.materials if m.name.startswith("H092 ") and m.use_nodes}
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("six embedded images and actual asset-only meshes")
        vals={m.get("name",""):m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.)
              for m in g.get("materials",())}
    for key,v in (("low iron full thickness",.992),("polished mineral edge",.984),("fully shaped seam silicone",.721)):
        y=[n for k,n in vals.items() if key in k]
        if len(y)!=1 or abs(y[0]-v)>.004:raise ValueError("independent through optical layer lost "+key)
    print("H092 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((-.699,-.699,.481),(.0,.003,.148),.614,.91),
 "empty":((.576,-.729,.485),(.0,.002,.151),.608,.90),
 "open":((-.723,-.648,.520),(.009,-.021,.177),.633,.94),
 "waterline":((.494,-.429,.406),(.071,-.026,.233),.422,.94),
 "miter":((.562,-.488,.323),(.191,-.111,.141),.301,1.11),
 "cable":((.485,.473,.510),(.137,.101,.281),.236,.91),
 "base":((-.552,-.582,.247),(-.037,-.042,.038),.518,.89),
 "lid":((-.419,-.451,.654),(.013,-.014,.284),.569,.88)}
def MT(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def pose(sc,v):
    if v!="open":return
    A=MT(0.,-40.62,76.71)@MT(0.,-.5*(abs(FY0)-FY1),LID0)@Matrix.Rotation(math.radians(-19.5),4,"X")@MT(0.,.5*(abs(FY0)-FY1),-LID0)
    for o in sc.objects:
        if o.type=="MESH" and o.name.startswith("Lid_front_"):
            o.matrix_world=A@o.matrix_world
def water(c,m):
    V=[];F=[];N=144
    P=rounded(-X+T+.31,X-T-.31,-Y+T+.31,Y-T-.31,3.91)
    N=len(P)
    for j,(s,z) in enumerate(((.999,13.39),(1.,WL-1.55),(.999,WL+.29),(.994,WL+.44),(.978,WL-.24),(.86,WL-.38))):
        for x,y in P:
            w=(.23*math.sin(.019*x+.011*y)+.193*math.sin(.021*y-.013*x)) if j>=2 else 0.
            V.append((s*x,s*y,z+w))
    for j in range(5):
        for i in range(N):
            k=(i+1)%N;F.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    u=len(V);V.append((0.,0.,13.39));v=len(V);V.append((0.,0.,WL-.31))
    for i in range(N):
        j=(i+1)%N;F.extend(((u,j,i),(v,5*N+i,5*N+j)))
    return mesh(c,"Photo only physically contained crystal water and distinct tiny rolled meniscus",V,F,m,smooth=False)
def ground(x,y):
    return 21.4+19.3*math.exp(-((x+83.)/123.)**2-((y-13.)/96.5)**2)+\
           13.6*math.exp(-((x-131.)/90.)**2-((y-52.)/92.)**2)+2.12*math.sin(.039*x-.017*y)+1.21*math.cos(.068*x+.102*y)
def bed(c,m):
    NX,NY=63,41;P=[(x,y) for y in np.linspace(-120.87,120.87,NY)
                      for x in np.linspace(-208.31,208.31,NX)]
    V=[(x,y,ground(x,y)) for x,y in P];F=[]
    for y in range(NY-1):
        for x in range(NX-1):
            i=y*NX+x;F.append((i,i+1,i+1+NX,i+NX))
    B=list(range(NX-1))+[y*NX+NX-1 for y in range(NY-1)]+\
      [(NY-1)*NX+x for x in range(NX-1,0,-1)]+[y*NX for y in range(NY-1,0,-1)]
    Q=len(V);V.extend((P[i][0],P[i][1],13.57) for i in B);F.append(tuple(range(Q,Q+len(B))))
    for j,i in enumerate(B):
        k=(j+1)%len(B);F.append((i,B[k],Q+k,Q+j))
    return mesh(c,"Photo only open source styled variegated sloped sand gravel basin",V,F,m,smooth=False)
def rock(c,n,p,r,m,seed,spin=0.,long=False):
    rng=np.random.default_rng(seed);N=28;J=17;V=[];F=[]
    noise=rng.uniform(.96,1.04,(J+1,N))
    phase=rng.uniform(0.,math.tau)
    for i in range(J+1):
        a=i*math.pi/J
        for j in range(N if 0<i<J else 1):
            b=math.tau*j/N
            v=(1.+.086*math.cos(3*b+phase)+.069*math.sin(5*b-a)*math.sin(a)*math.sin(a))*noise[i,j] if 0<i<J else 1.
            x,y,z=r[0]*v*math.sin(a)*math.cos(b),r[1]*v*math.sin(a)*math.sin(b),r[2]*math.cos(a)
            if long:x+=z*.43
            V.append((p[0]+x*math.cos(spin)-y*math.sin(spin),p[1]+x*math.sin(spin)+y*math.cos(spin),p[2]+z*(.78+.22*v)))
    for j in range(N):
        k=(j+1)%N;e=1+(J-2)*N;F.extend(((0,1+j,1+k),(len(V)-1,e+k,e+j)))
    for i in range(J-2):
        for j in range(N):
            k=(j+1)%N;s=1+i*N;b=s+N
            F.append((s+j,b+j,b+k,s+k))
    return mesh(c,n,V,F,m,smooth=False)
def leaves(c,n,P,h,r,w,m,i):
    angle=i*2.39996322973
    d=np.array((math.cos(angle),math.sin(angle),0.));u=np.array((-d[1],d[0],0.))
    p=np.asarray(P,dtype=float)
    V=[];F=[];N=12;K=26;A=[]
    for j in range(K+1):
        x=j/K;a=d*r*x*x
        q=p+a+np.array((0.,0.,h*(1.34*x-.34*x*x)))+u*4.66*math.sin(math.pi*x)
        W=w*max(0.,math.sin(math.pi*x))**.67*(.71+.29*x)
        H=.75+.25*math.sin(math.pi*x)
        B=[]
        for k in range(N if 0<j<K else 1):
            t=k*math.tau/N
            B.append(len(V));V.append(tuple(q+u*W*math.sin(t)+d*H*math.cos(t)))
        A.append(B)
    for a,b in zip(A,A[1:]):
        for i in range(N):
            k=(i+1)%N
            if len(a)==1:F.append((a[0],b[k],b[i]))
            elif len(b)==1:F.append((a[i],a[k],b[0]))
            else:F.append((a[i],a[k],b[k],b[i]))
    return mesh(c,n,V,F,m,smooth=True)
def water_stage(c):
    w=transmissive("Photo only contained clear water optical volume",(.933,.974,.925),.022,.996,1.333)
    water(c,w)
    sand=mat("Photo only dark warm dune sediment",.879,(.262,.223,.158))[0];bed(c,sand)
    dark=mat("Photo only weathered umber slate primary stones",.721,(.185,.196,.158))[0]
    gold=mat("Photo only hazel pale smooth water stones",.715,(.335,.300,.241))[0]
    olive=mat("Photo only crushed sage minor gravel",.795,(.247,.282,.198))[0]
    gems=(dark,gold,olive)
    for j,(x,y,z,r,a) in enumerate(((-79.,28.,90.,(48.,34.,55.),.31),(-119.,44.,55.,(34.,28.,37.),.41),
        (-49.,51.,62.,(37.,25.5,42.9),.51),(-89.,-3.,39.,(29.3,22.4,22.),.27),(-145.,6.,37.,(29.2,21.1,18.2),-.42),
        (59.,-7.,32.,(29.,25.,15.3),.32),(113.,23.,37.,(30.,18.2,22.),-.4),(81.,-39.,26.,(22.2,21.,11.4),.11))):
        rock(c,"Photo only independently created river slate "+str(j),(x,y,z),r,gems[0 if j in (0,2,4) else 1],927116+j,a,True)
    rng=np.random.default_rng(278924)
    for j in range(46):
        x=rng.uniform(-191.,188.);y=rng.uniform(-106.,101.);r=rng.uniform(2.44,6.98)
        rock(c,"Photo only fine pebbled geology sample "+str(j),(x,y,ground(x,y)+.79*r),
             (r*1.15,r*.82,r*.70),gems[j%3],j+927,spin=.46*j)
    C=(mat("Photo only dense quiet olive ribbon leaves",.538,(.185,.308,.159))[0],
       mat("Photo only ochre green warm modeled margins",.568,(.358,.432,.192))[0],
       mat("Photo only deeply shaded aquatic moss matte silhouette",.642,(.137,.224,.105))[0])
    for g,(x,y,h,l,w) in enumerate(((-127.,56.,121.,40.,6.8),(-70.,65.,138.5,29.,8.7),(-22.,76.,109.,34.,7.2),
            (88.,54.,99.,34.,7.8),(132.,60.,83.,35.,6.5),(40.,33.,70.2,29.3,5.21))):
        for i in range(7 if g!=1 else 9):
            p=(x+2.87*math.cos(i),y+2.53*math.sin(i),ground(x,y)-1.43)
            leaves(c,"Photo only individual decorative ribbon blade "+str(g)+"_"+str(i),
                   p,h*(.44+.56*(i+1.)/8.),l*(.62+.40*math.cos(i)),w*(.78+.18*math.sin(i)),C[(i+g)%3],i)
def cable(c):
    m=mat("Photo only unpowered solid muted black cable-shaped sizing witness",.629,(.129,.154,.133),.024)[0]
    Q=spline(((CX,112.59,263.14),(CX,112.57,275.31),(CX,112.6,285.7),(CX+.37,115.96,297.39),
              (CX+2.79,124.45,307.99),(CX+6.28,137.11,313.83),(CX+8.12,154.67,313.47),
              (CX+9.11,174.22,305.9)),11)
    V,F=tube_v(Q,2.86,18)
    return mesh(c,"Photo only independent 5p72mm routing cable witness",V,F,m,smooth=True)

def photo(c,view):
    cool=mat("Photo only sage-umber satin reading alcove table",.861,(.127,.151,.127))[0]
    back=mat("Photo only warm taupe shaded plaster room wall",.905,(.265,.223,.183))[0]
    bx(c,"Photo only broad continuous tabletop plane",-2350.,2380.,-2280.,2440.,-28.,-.13,72.4,cool)
    bx(c,"Photo only distant shadowed backdrop wall behind transparent pane",-1240.,1240.,339.,402.,-4.,1160.,26.6,back)
    if view in ("hero","waterline"):water_stage(c)
    if view=="cable":cable(c)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • room surface, contained water and non bundled demonstration props",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=18;sc.cycles.transmission_bounces=14;sc.cycles.glossy_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.13
    sc.world=bpy.data.worlds.new("Photo only warm atelier diffuse air");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.515,.496,.453,1.);q.inputs["Strength"].default_value=.39
    p,t,z,r=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    for n,P,w,W,H,c,K in (
         ("quiet afternoon front window separated clear optical face",(-.452,-.512,.613),88.,.302,.498,(1.,.916,.796),(-.040,-.023,.159)),
         ("narrow cool right glass edge shape",(.527,-.019,.507),63.,.106,.445,(.829,.935,1.),(.124,.013,.182)),
         ("warm second reflection catches the clip, lifted lid and water",(.028,.498,.576),81.,.283,.392,(1.,.905,.789),(.020,.016,.163)),
         ("restrained fill for warm scenery bottom through the pane",(-.164,-.447,.204),11.6,.231,.238,(.934,.971,.900),(0.,.009,.104))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
