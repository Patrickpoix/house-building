"""H096 • Hillbend, original children's wooden balance rocker board.
One continuous concave playing board made of seven actually distinct mating
curved plies, softly eased physical exposed edges, full curved wool contact
felt, and two quietly textured thin cork faces. Floor photographs are merely
unloaded geometric rocking and contact studies, not strength tests or advice
on how to make, use, size, or certify children's equipment.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H096"
REFS=("https://www.wobbel.eu/en/wobbel-original.html",
      "https://kinderfeets.com/products/kinderboard",
      "https://www.wobbel.eu/en/our-stories/our-quality/")
VIEWS=("hero","profile","tiltleft","tiltright","contact","ply","sole","top")
EXPECTED=15
R0=612.8;A0=.6825;BEVEL=3.24;WOOD0=2.35
PLY=(2.21,2.61,2.76,2.82,2.76,2.61,2.21)
B=np.r_[WOOD0,WOOD0+np.cumsum(PLY)]
WOOD1=float(B[-1]);JNAME="Deck_continuous_real_curved_laminated_ash_ply_"
FELT="Ground_single_conformal_real_deep_sage_wool_contact_felt"
PAD="Deck_independent_recessed_formed_cork_grip_"
MARK="Deck_inset_actual_curved_small_sunline_glyph_"
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","profile","tiltleft","tiltright","contact","ply","sole","top"),default="hero")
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


def edge_relief(d):
    s=max(0.,min(BEVEL,d-WOOD0,WOOD1-d))
    return BEVEL-math.sqrt(max(0.,BEVEL*BEVEL-(BEVEL-s)**2))
def width(u):
    return 148.42-13.85*math.cos(math.pi*.53*u)**2+1.12*math.sin(math.pi*u)
def board_uv(x,y,d,ins=0.):
    s=x*math.sqrt(1.-.201*y*y);v=y*math.sqrt(1.-.201*x*x)
    T=s*(A0-ins/R0);Y=v*(width(s)-ins);R=R0-d
    return (R*math.sin(T),Y,R0-R*math.cos(T))
def vertex_theta(t,y,d):
    r=R0-d
    return (r*math.sin(t),y,R0-r*math.cos(t))
def slab(c,n,surface,edges,m,NU=83,NV=27):
    A=np.linspace(-1.,1.,NU);B0=np.linspace(-1.,1.,NV)
    V=[surface(float(u),float(v),d) for d in (edges[0],edges[-1]) for v in B0 for u in A]
    F=[];U=[];N=NU*NV
    for j in range(NV-1):
        for i in range(NU-1):
            a=j*NU+i;b=a+NU
            f=(a,a+1,b+1,b)
            for q in (0,N):
                F.append(tuple(k+q for k in f))
                U.append(tuple((.5+V[k+q][0]/866.,.5+V[k+q][1]/333.) for k in f))
    P=[(u,-1.) for u in A[:-1]]+[(1.,v) for v in B0[:-1]]+[(u,1.) for u in A[:0:-1]]+[(-1.,v) for v in B0[:0:-1]]
    S=list(range(NU-1))+[i*NU+NU-1 for i in range(NV-1)]+\
      [NU*(NV-1)+i for i in range(NU-1,0,-1)]+[j*NU for j in range(NV-1,0,-1)]
    L=[S]
    for d in edges[1:-1]:
        L.append(list(range(len(V),len(V)+len(P))))
        V.extend(surface(float(u),float(v),d) for u,v in P)
    L.append([N+q for q in S])
    for j,(a,b) in enumerate(zip(L,L[1:])):
        for i in range(len(P)):
            k=(i+1)%len(P);f=(a[i],a[k],b[k],b[i]);F.append(f)
            q=j/(len(L)-1.);w=(j+1.)/(len(L)-1.)
            U.append(((i/len(P),q),((i+1)/len(P),q),((i+1)/len(P),w),(i/len(P),w)))
    return mesh(c,n,V,F,m,U,smooth=True)
def plies(c,M):
    birch,smoked,honey,felt,cork,mark=M
    mats=(smoked,honey,smoked,birch,honey,smoked,birch)
    for i,(a,b) in enumerate(zip(B,B[1:])):
        f=lambda u,v,d:board_uv(u,v,float(d),edge_relief(float(d)))
        n=JNAME+str(i+1)
        slab(c,n,f,np.linspace(a,b,6 if i in (0,1,5,6) else 3),mats[i])
    f=lambda u,v,d:board_uv(u,v,d,7.14+.87*max(0.,1.-d/1.07)**2)
    slab(c,FELT,f,(0.,.384,.781,1.07,2.448),felt,NU=105,NV=31)
def grip_location(s,u,v,d):
    U=u*math.sqrt(1.-.27*v*v);V=v*math.sqrt(1.-.29*u*u)
    th=s*.3517+.1054*U
    y=V*(93.21+.81*u)+s*1.32*U
    return vertex_theta(th,y,d)
def grips(c,M):
    birch,smoked,honey,felt,cork,mark=M
    for s in (-1,1):
        def topo(u,v,d):
            k=(d-(WOOD1-.121))/1.301
            D=d+k*(.11*math.cos(math.tau*3.*u+.43*v)+.086*math.cos(math.tau*4.*v))
            return grip_location(s,u*(.997+.003*k),v*(.997+.003*k),D)
        slab(c,PAD+str(s),topo,(WOOD1-.121,WOOD1+.22,WOOD1+.61,WOOD1+1.18),cork,NU=39,NV=25)
    for i in range(5):
        Q=[]
        for t in np.linspace(-1.,1.,35):
            u=(.0168+.0031*i)*t;y=54.13+3.86*i+(5.41-i*.59)*math.sin(math.pi*t*.5)
            Q.append(vertex_theta(u,y,WOOD1+.073))
        V,F=tube_v(Q,.268,10)
        mesh(c,MARK+str(i),V,F,mark,smooth=True)
def product(c,M):
    plies(collection("01 • Seven physically mated curved wood plies and single soft outer contact",c),M)
    grips(collection("02 • Two independent genuine low relief tactile deck fields",c),M)

def pbr(N,k):
    rng=np.random.default_rng(966217+k*17436);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,9,N);b=lattice(rng,34,N);c=lattice(rng,116,N);d=lattice(rng,217,N)
    if k==0:
        t=math.tau*(46.*Y+.267*a+.081*b+.510*np.sin(math.tau*(.999*X+1.49*Y)))
        C=(.620,.436,.258);S=.076*a+.057*b+.026*c+.022*d-.201*np.maximum(0.,np.cos(t))**8
    elif k==1:
        t=math.tau*(57.*Y+.214*a+.045*b+.295*np.sin(math.tau*(1.84*X+3.63*Y)))
        C=(.422,.278,.177);S=.045*a+.069*b+.023*c+.029*d-.159*np.maximum(0.,np.sin(t))**7
    elif k==2:
        t=math.tau*(101.*X+.142*b+.07*a);h=math.tau*(103.*Y+.123*b+.087*a)
        C=(.276,.355,.262);S=.069*a+.044*b+.058*c+.043*d+.048*np.cos(t)*np.cos(h)
    else:
        C=(.475,.362,.226);S=.081*a+.076*b+.072*c+.046*d-.163*np.maximum(0.,c-.46)**2
    H=S*(.236 if k>=2 else .163);dy,dx=np.gradient(H)
    z=np.sqrt(1.+(dx*5.61)**2+(dy*5.61)**2)
    rgb=np.asarray(C)[None,None,:]*(.966+S[:,:,None])
    nm=np.stack((.5-2.805*dx/z,.5+2.805*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H096_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H096 Hillbend "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.435
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m

def materials(out):
    birch=mapped(out,"H096 oiled warm natural ash full-width continuous surface",.515,(.620,.436,.258),0)
    smoked=mapped(out,"H096 saturated smoked ash alternate core plies",.541,(.422,.278,.177),1)
    honey=mat("H096 warm light honey alternate physical ply",.524,(.500,.350,.204),.008)[0]
    felt=mapped(out,"H096 deep quiet sage wool floor protector bonded underside",.846,(.276,.355,.262),2)
    cork=mapped(out,"H096 fine smooth warm taupe all-over tactile cork pad",.743,(.475,.362,.226),3)
    mark=mat("H096 soft antique warm copper reading mark",.531,(.408,.252,.121),.49)[0]
    return birch,smoked,honey,felt,cork,mark
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H096 Hillbend • continuous curved balance board",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original unloaded rocker board with seven actual mated wood plies, one continuous curved felt contact band and two low cork grip fields. Dry geometry only; no load or safety validation."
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








def radial(V):
    V=np.asarray(V)
    return np.hypot(V[:,0],V[:,2]-R0)
def contact_coords(V,t):
    V=np.asarray(V);y=V[:,2]-R0
    a=math.cos(t);b=math.sin(t)
    return np.column_stack((V[:,0]*a+y*b+R0*t,V[:,1],R0-V[:,0]*b+y*a))
def contact_min(A,t):
    q=contact_coords(A,t);i=int(q[:,2].argmin())
    return q[i,2],q[i,0]-R0*t
def proof(W,ray):
    def r(n,p,d,L):
        q=ray(n,p,d,L)
        return np.asarray(q) if q is not None else None
    W0=W[FELT]
    Y=[];n=JNAME+"7"
    for i,(a,b) in enumerate(zip(B,B[1:])):
        n=JNAME+str(i+1)
        A=W[n];P=radial(A)
        m0=R0-float(P.max());m1=R0-float(P.min())
        if abs(m0-a)>.001 or abs(m1-b)>.001:
            raise ValueError("actual radial ply thickness lost "+n+" "+str((m0,m1)))
        x=61.13;y=49.76
        low=r(n,(x,y,-8.31),(0.,0.,1.),72.);high=r(n,(x,y,54.67),(0.,0.,-1.),65.)
        if low is None or high is None or not (b-a)<high[2]-low[2]<(b-a)+.054:
            raise ValueError("actual finite wood material missing in curved face lattice")
        Y.append((round(float(m1-m0),6),round(float(high[2]-low[2]),6)))
        if i<6:
            X=W[JNAME+str(i+2)]
            S=A[np.abs(P-(R0-b))<.001];R=X[np.abs(radial(X)-(R0-b))<.001]
            T=set(map(tuple,S.round(4)));U=set(map(tuple,R.round(4)))
            if len(T)<2100 or len(T&U)<.995*len(T):
                raise ValueError("curved laminated interface not actually mated in the product "+n)
    A=radial(W0)
    r0=float(R0-A.max());r1=float(R0-A.min())
    if abs(r0)>.001 or not 2.446<r1<2.45 or not .095<r1-WOOD0<.101:
        raise ValueError("wool landing layer not continuous and actually connected to the rocker")
    C=[]
    for s in (-1,1):
        A0=W[PAD+str(s)];Z=radial(A0)
        lo=R0-float(Z.max());hi=R0-float(Z.min())
        if not .118<WOOD1-lo<.124 or not 1.22<hi-WOOD1<1.38:
            raise ValueError("large thin cork face must not levitate above wood")
        # A point near the centre sees both actual separate deck and actual
        # fitted tactile grip faces on the same cylindrical vertical.
        q=vertex_theta(s*.353,.04,WOOD1);p=(q[0],q[1],q[2]+12.)
        if r(PAD+str(s),p,(0.,0.,-1.),24.) is None or r(JNAME+"7",p,(0.,0.,-1.),24.) is None:
            raise ValueError("separate grip and continuous deck geometric witness missing")
        C.append(float(hi-WOOD1))
    X=np.concatenate(list(W.values()));all_c=[];G=[]
    for t in np.linspace(-math.radians(23.6),math.radians(23.6),57):
        gap,x=contact_min(W0,float(t))
        g=np.min(contact_coords(X,float(t))[:,2])
        if not (-.0004<=g<=.035 and abs(x)<5.75 and abs(g-gap)<.0003):
            raise ValueError("ground tangent must stay on continuous wool, not at separated ends")
        all_c.append(float(gap));G.append(float(abs(x)))
    # Physical edge recess: center ply boundary is wider than the outer edge
    # at the outermost top face, where the curved arris eases the material.
    A=W[JNAME+"7"]
    end=A[np.abs(radial(A)-(R0-WOOD1))<.00043];B0=W[JNAME+"4"]
    d=float(np.max(abs(B0[:,1]))-np.max(abs(end[:,1])))
    if not 2.75<d<3.47:raise ValueError("real edge arris radius not visible in geometry")
    return {"seven_actual_radial_wood_ply_thickness_mm":[u[0] for u in Y],
            "registered_vertical_ray_section_thickness_mm":[u[1] for u in Y],
            "real_full_surface_mated_interfaces":6,
            "continuous_bent_contact_felt_mm":round(r1-r0,6),"wool_bond_physical_overlap_mm":round(r1-WOOD0,6),
            "physical_arris_edge_recede_mm":round(d,6),
            "two_independent_cork_fields_peak_thickness_mm":[round(z,6) for z in C],
            "unloaded_rock_tangent_ground_poses_sampled":57,
            "max_actual_polygon_floor_gap_mm":round(max(all_c),6),
            "max_actual_polygon_tangent_lateral_shift_residual_mm":round(max(G),6),
            "shape_only_not_strength_or_product_safety_validation":True}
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
            if E!=2:raise ValueError("one fully closed physically curved surface per layer/field or inlay "+n)
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"actual_lamination_and_continuous_rocker_tangent":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H096 Hillbend")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H096 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.596,-.734,.539),(.009,-.009,.078),.974,.79),
 "profile":((.028,-.837,.227),(0.,-.009,.073),.907,.72),
 "tiltleft":((.586,-.691,.438),(0.,-.005,.096),.973,.79),
 "tiltright":((.586,-.691,.438),(0.,-.005,.096),.973,.79),
 "contact":((.337,-.406,.105),(.242,-.112,.026),.281,.88),
 "ply":((-.447,-.357,.237),(-.285,-.119,.105),.271,.87),
 "sole":((.483,-.612,.551),(.009,.001,.105),.956,.78),
 "top":((.257,-.354,.725),(.003,.003,.082),.948,.76)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def tilt(view):
    return math.radians({"tiltleft":-18.0,"tiltright":18.0,"contact":21.36}.get(view,0.))
def pose(sc,view):
    O=[o for o in sc.objects if o.type=="MESH"]
    phi=tilt(view)
    if view=="sole":
        A=Matrix.Rotation(math.pi,4,"X")
    elif phi:
        A=tr(R0*phi,0.,R0)@Matrix.Rotation(phi,4,"Y")@tr(0.,0.,-R0)
    else:return
    minz=min((A@o.matrix_world@v.co).z for o in O for v in o.data.vertices)
    if view!="sole" and not -1e-6<minz<.00004:raise ValueError("rock photographic pose should touch the actual continuous felt")
    for o in O:o.matrix_world=tr(0.,0.,-1000.*minz)@A@o.matrix_world
def photo(c,v):
    d=mat("Photo only quiet dark warm slate floor in reading room",.899,(.140,.153,.118))[0]
    q=mat("Photo only recessed warm dusk charcoal backdrop",.895,(.191,.215,.178))[0]
    r=mat("Photo only fine dull sienna marker contact reference",.839,(.411,.250,.141))[0]
    bx(c,"Photo only continuous muted warm floor",-2080.,2120.,-2050.,2110.,-25.7,-.079,65.1,d)
    if v!="contact":
        bx(c,"Photo only warm low ambient room wall",-1650.,1650.,562.,623.,-.27,1220.,42.,q)
    if v=="contact":
        x=R0*tilt(v)
        for i in range(-2,3):
            z=1.28 if i==0 else 1.0
            rz(c,"Photo only near parallel small dry tangent reference "+str(i),x+11.9*i,-163.54,
               -.088,.135,z,0.,r,N=26)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • softly shaded floor and curved contact reference",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.19
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.333
    for n,P,w,W,H,c,K in (
        ("narrow warm window follows actual exposed laminations",(-.458,-.466,.548),94.1,.307,.407,(1.,.901,.773),(-.014,-.006,.071)),
        ("quiet garden-edge highlight on physical felt curve",(.461,-.123,.396),53.5,.236,.258,(.825,.931,1.),(.105,.012,.067)),
        ("simulated faint warm reflected room edge rather than white surround",(.073,.462,.489),60.3,.328,.393,(1.,.932,.808),(-.012,-.009,.071)),
        ("matte foreground stage fill beneath the arc",(-.066,-.417,.163),11.7,.218,.261,(.949,.912,.812),(-.007,-.052,.051))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
