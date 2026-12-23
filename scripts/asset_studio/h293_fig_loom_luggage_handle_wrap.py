"""H293 / Fig Loom. Original detachable padded travel-handle wrap.

Pressure-spreading three-layer soft cuff with real lapped hook-and-loop
strip and separate folded binding. Existing suitcase handle, bag shoulder
and open-width demonstration copies are photography only. No fit, load,
comfort, grip, washability or property-protection rating is claimed.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H293"
REFS=("https://www.travelonbags.com/shop/travel-accessories/luggage-tags/set-of-2-handle-wraps/12340.html",
      "https://thejetrest.com/products/padded-luggage-handles",
      "https://www.jinsheu.com/en/product/6032.html")
VIEWS=("hero","installed","open","tapes","lap","lining","edge","side")
R0=8.38;D=5.72;PER=4.*D+math.tau*R0
LEN=PER+21.87;HW=56.40;RISE=4.66
Z0=16.78762532202747  # Measured lowest real binding stitch rests at zero.
OUT="01 Warm ochre woven outer spanning removal cuff"
CORE="02 Independent soft closed-cell cushion core"
IN="03 Quiet mulberry slip-resistant inner fabric"
BIND="04 Continuous rounded folded edge binding"
HOOK="05 Actual detachable closure woven hook backing"
LOOP="06 Actual detachable closure woven soft loop backing"
HOOKS="07 Rows of independent closed reentrant hook fibers"
LOOPS="08 Rows of independent closed raised loop fibers"
STITCH="09 Waxed warm neutral binding return stitches"
TAB="10 Open-edge small woven peel tab"
PARTS={OUT,CORE,IN,BIND,HOOK,LOOP,HOOKS,LOOPS,STITCH,TAB}
EXPECTED=len(PARTS)
HCOUNT=48;LCOUNT=40;SCOUNT=88

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=VIEWS,default="hero")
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
    # Orient both sides of the curved padded piece and its independent
    # sewn or molded fibers as closed native editing components.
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




def ease(v):
    v=min(1.,max(0.,float(v)));return v*v*(3.-2.*v)
def around(s):
    b=float(s)%PER;A=math.pi*R0
    if b<D:return b,-R0,0.,-1.
    if b<D+A:
        t=-math.pi*.5+(b-D)/R0
        return D+R0*math.cos(t),R0*math.sin(t),math.cos(t),math.sin(t)
    if b<3.*D+A:return D-(b-D-A),R0,0.,1.
    if b<3.*D+2.*A:
        t=math.pi*.5+(b-3.*D-A)/R0
        return -D+R0*math.cos(t),R0*math.sin(t),math.cos(t),math.sin(t)
    return -D+b-3.*D-2.*A,-R0,0.,-1.
def rise(s):return RISE*ease((s-PER+8.61)/8.20)
def map0(x,s,h,flat0=False):
    if flat0:return (x,s-.5*LEN,h)
    y,z,a,b=around(s)
    k=h+rise(s)
    return (x,y+a*k,Z0+z+b*k)
def edgerow(x0,x1,s0,s1,r):
    L=rounded(x0,x1,s0,s1,r)
    return np.asarray(L,dtype=float)
def thick_base(c,n,lo,hi,m,u0,u1,a,b,corner,flat0,NX=19,NY=81):
    W=[];F=[];UV=[]
    for j,h in enumerate((lo,hi)):
        for i,s in enumerate(np.linspace(u0,u1,NY)):
            dd=min(s-u0,u1-s)
            da=corner-math.sqrt(max(.000001,corner**2-max(0.,corner-dd)**2))
            for k,x in enumerate(np.linspace(a+da,b-da,NX)):
                W.append(map0(float(x),float(s),h,flat0))
    N=NX*NY
    for b0 in (0,N):
        for i in range(NY-1):
            for j in range(NX-1):
                k=b0+i*NX+j;F.append((k,k+1,k+1+NX,k+NX))
                UV.append(((j/(NX-1),i/(NY-1)),((j+1)/(NX-1),i/(NY-1)),
                           ((j+1)/(NX-1),(i+1)/(NY-1)),(j/(NX-1),(i+1)/(NY-1))))
    B=list(range(NX))+[i*NX+NX-1 for i in range(1,NY)]+list(range(N-2,N-NX-1,-1))+list(range(N-2*NX,0,-NX))
    for a0,b0 in zip(B,B[1:]+B[:1]):
        f=(a0,b0,b0+N,a0+N);F.append(f);UV.extend(faces_to_uv(W,[f]))
    return mesh(c,n,W,F,m,UV,smooth=True)
def nrm(v):
    a=np.asarray(v,dtype=float);return a/max(1.e-14,float(np.linalg.norm(a)))
def pipe(P,r,N=12,closed=False):
    P=np.asarray(P,dtype=float);K=len(P);W=[];F=[]
    if closed:D=[nrm(b-a) for a,b in zip(np.roll(P,1,axis=0),np.roll(P,-1,axis=0))]
    else:D=[nrm(P[1]-P[0])]+[nrm(b-a) for a,b in zip(P[:-2],P[2:])]+[nrm(P[-1]-P[-2])]
    q=np.array((0.,0.,1.)) if abs(D[0][2])<.85 else np.array((1.,0.,0.))
    for p,d in zip(P,D,strict=True):
        q=nrm(q-(d@q)*d);w=np.cross(d,q)
        W.extend(tuple(p+r*(q*math.cos(t)+w*math.sin(t))) for t in np.arange(N)*math.tau/N)
    for j in range(K if closed else K-1):
        k=(j+1)%K
        for i in range(N):
            a=(i+1)%N;F.append((j*N+i,j*N+a,k*N+a,k*N+i))
    if not closed:
        for j in (0,K-1):
            a=len(W);W.append(tuple(P[j]))
            for i in range(N):F.append((a,j*N+i,j*N+(i+1)%N))
    return W,F
def edge_poly():
    P=edgerow(-HW+.77,HW-.77,.47,LEN-.48,4.15)
    Q=[]
    for a,b in zip(P,np.roll(P,-1,axis=0)):
        L=float(np.linalg.norm(b-a));n=max(2,math.ceil(L/2.41))
        Q.extend(a+(b-a)*t for t in np.linspace(0.,1.,n,endpoint=False))
    return np.asarray(Q)
def merged(c,n,operations,m):
    V=[];F=[]
    for P,r,K in operations:
        W,U=pipe(P,r,K)
        k=len(V);V.extend(W);F.extend(tuple(i+k for i in f) for f in U)
    return mesh(c,n,V,F,m,smooth=True)
def binding(c,m,n,flat0):
    P=edge_poly();Q=[map0(x,s,1.93,flat0) for x,s in P]
    V,F=pipe(Q,1.62,18,True)
    return mesh(c,n,V,F,m,smooth=True)
def fibers(c,M,flat0,pfx):
    fiber_mat,thread_mat=M
    H=[];L=[];S=[]
    for j,x in enumerate(np.linspace(-40.14,40.14,8)):
        for k,s in enumerate(np.linspace(4.89,16.01,6)):
            k1=s+.05*math.sin((j+1)*2.7+k)
            P=[map0(x,k1,3.91,flat0),map0(x+.08,k1+.014,4.31,flat0),
               map0(x+.15,k1+.174,4.66,flat0),map0(x+.20,k1+.376,4.75,flat0),
               map0(x+.25,k1+.500,4.596,flat0)]
            H.append((P,.107,10))
    for j,x in enumerate(np.linspace(-39.72,39.72,8)):
        for s in np.linspace(5.29,15.71,5):
            s1=PER+s
            P=[map0(x-.42,s1,.17,flat0),map0(x-.28,s1+.03,-.042,flat0),
               map0(x+.09,s1+.071,-.097,flat0),map0(x+.40,s1+.084,.17,flat0)]
            L.append((P,.090,10))
    Q=edge_poly();D=np.linalg.norm(np.roll(Q,-1,axis=0)-Q,axis=1)
    A=np.r_[0.,np.cumsum(D)]
    for fraction in np.linspace(.002,.991,SCOUNT):
        s=fraction*A[-1];j=int(np.searchsorted(A,s)-1);q=Q[j];d=Q[(j+1)%len(Q)]-q
        P=q+((s-A[j])/D[j])*d;d=nrm(d);O=[]
        for z in (-1.,-.44,.44,1.):
            k=P+d*float(z);O.append(map0(k[0],k[1],3.42+.22*(1.-z*z),flat0))
        S.append((O,.151,10))
    return (merged(c,pfx+HOOKS,H,fiber_mat),merged(c,pfx+LOOPS,L,fiber_mat),
            merged(c,pfx+STITCH,S,thread_mat))
def product(c,M,flat0=False,pfx=""):
    a,b,d,g=M;m={}
    for n,v,lo,hi in ((OUT,a,3.08,3.55),(CORE,b,.72,3.13),(IN,d,.31,.77)):
        m[n]=thick_base(c,pfx+n,lo,hi,v,0.,LEN,-HW,HW,5.01,flat0)
    m[BIND]=binding(c,g,pfx+BIND,flat0)
    m[HOOK]=thick_base(c,pfx+HOOK,3.49,3.97,d,3.31,17.80,-47.8,47.8,3.15,flat0,NX=13,NY=16)
    m[LOOP]=thick_base(c,pfx+LOOP,.13,.62,d,PER+3.31,PER+17.80,-47.8,47.8,3.15,flat0,NX=13,NY=16)
    m[TAB]=thick_base(c,pfx+TAB,3.28,3.97,g,LEN-5.22,LEN+7.56,-12.4,12.4,3.06,flat0,NX=13,NY=17)
    for n,o in zip((HOOKS,LOOPS,STITCH),fibers(c,(d,g),flat0,pfx),strict=True):m[n]=o
    return m
def bb(c,n,x,y,z,r,m):
    V,F,U=blank(rounded(*x,*y,r),flat(z[0]),flat(z[1]))
    return mesh(c,n,V,F,m,U)


def pbr(N,k):
    rng=np.random.default_rng(488213+93011*k);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,32,N);c=lattice(rng,106,N);d=lattice(rng,219,N)
    u=((X*96).astype(int)+(Y*79).astype(int))%2
    x=np.cos(math.tau*(96.*X+.042*b+.019*c))
    y=np.cos(math.tau*(79.*Y+.034*b+.019*d))
    weave=np.where(u,np.maximum(.0,x)**6,np.maximum(.0,y)**6)
    if k==0:
        G=.079*a+.056*b+.061*c+.058*d-.185*weave;C=(.647,.428,.295);h=.179*G
    elif k==1:
        D=np.maximum(0.,.58*c+.53*d-.38)
        G=.056*a+.050*b+.073*c+.057*d-.149*D**1.19;C=(.625,.454,.314);h=.132*G
    elif k==2:
        G=.054*a+.063*b+.078*c+.053*d-.131*weave;C=(.357,.331,.258);h=.142*G
    else:
        q=np.sin(math.tau*(88.*Y+.257*X+.085*b))
        G=.066*a+.053*b+.048*c+.036*d-.164*np.maximum(0.,q)**7;C=(.715,.550,.354);h=.158*G
    dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.959+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(j,0.,1.).astype(np.float32) for j in (rgb,nm)]

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H293_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H293 Fig Loom "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.502
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m



def materials(out):
    a=mapped(out,"H293 original new warm fig woven exterior",.853,(.647,.428,.295),0)
    b=mapped(out,"H293 warm biscuit closed cell expanded padding",.901,(.625,.454,.314),1)
    d=mapped(out,"H293 shaded earthy inside grippy woven liner and closure live pile",.876,(.357,.331,.258),2)
    g=mapped(out,"H293 cotton binding sand thread and ochre pull",.834,(.715,.550,.354),3)
    return a,b,d,g

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H293 Fig Loom • detachable luggage handle wrapping",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original detachable padded cuff with real mating hook-loop surfaces, actual layered cushion and binding. Existing handle and bag body and flat reveal copies are not shipped. No load, wash or comfort promise."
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

def hit(ray,n,p,d,L):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("actual wrap surface not hit "+n+" at "+str(p))
    return np.asarray(q)
def near(n,a,b,e):
    if abs(a-b)>e:raise ValueError(f"{n} {a:.8f}, expected {b:.8f} ±{e:.8f} mm")
def proof(W,ray):
    gap=[];foam=[];lap=[];roof=[]
    for x in (-36.41,-19.02,.317,16.44,37.80):
        for s in (24.58,29.77,34.40,39.14,45.28,49.97,54.24,60.64):
            y,z,a,b=around(s);d=np.array((0.,a,b))
            p=np.array((x,y,Z0+z))
            A=hit(ray,IN,p,d,9.);B=hit(ray,CORE,p,d,9.)
            C=hit(ray,CORE,p+8.*d,-d,12.);D0=hit(ray,OUT,p+8.*d,-d,12.)
            q=float(np.dot(A-p,d));d0=float(np.dot(C-B,d));d1=float(np.dot(D0-p,d))
            if not .286<q<.355 or not 2.35<d0<2.46 or not 3.49<d1<3.60:
                raise ValueError("real soft inward seat and centered cushion thickness not distinct")
            gap.append(q);foam.append(d0);roof.append(d1)
    for x in (-35.31,-16.4,.27,19.82,39.18):
        for s in (5.26,8.69,12.51,15.88):
            y,z,a,b=around(s);d=np.array((0.,a,b));p=np.array((x,y,Z0+z))
            lo=hit(ray,HOOK,p+4.39*d,-d,3.);hi=hit(ray,LOOP,p+4.39*d,d,3.)
            L=float(np.dot(hi-lo,d))
            if not .774<L<.925:raise ValueError("physical overlapping tapes must be facing not touching backing")
            lap.append(L)
    inter=[]
    for j,x in enumerate(np.linspace(-34.0,34.0,7)):
        for p in (6.52,9.33,12.41,14.83):
            y,z,a,b=around(p);base=np.array((0.,y,Z0+z));d=np.array((0.,a,b));t=np.array((0.,-b,a))
            def query(n):
                A=W[n]-base;Z=A@t
                Q=W[n][(abs(A[:,0]-x)<6.42)&(abs(Z)<2.42)]
                # Compute signed distance to the actual stadium profile:
                # projection on the central ray aliases curvature across
                # neighboring hook/loop rows at the curved end of the grip.
                return np.hypot(np.maximum(0.,abs(Q[:,1])-D),Q[:,2]-Z0)-R0
            a1=query(HOOKS);b1=query(LOOPS)
            if not len(a1) or not len(b1):raise ValueError("missing actual onlying lapped fiber cells")
            fixed=float(max(a1)-min(b1))
            if not .055<fixed<.47:raise ValueError("hook and loop fiber height must nest without deformed overlap of backings")
            inter.append(fixed)
    for k in np.linspace(.145,math.tau-.173,21):
        a=(float(5.02*math.cos(k)),float(Z0+5.18*math.sin(k)))
        if any(ray(n,(-68.,*a),(1.,0.,0.),136.) is not None for n in PARTS):
            raise ValueError("actual continuous open passage for the pre-existing handle")
    P=np.concatenate(list(W.values()),axis=0)
    near("actual standalone resting datum",float(P[:,2].min()),0.,.00009)
    near("full directional span of the separate wrap",float(np.ptp(W[OUT][:,0])),2*HW,.002)
    R=lambda b:[round(min(b),6),round(max(b),6)]
    return {"profile_is_separate_removable_grip_not_a_handle":True,"wrapped_total_xyz_mm":[round(k,6) for k in np.ptp(P,axis=0)],
            "nominal_unwrapped_cutting_size_mm":[2*HW,round(LEN,6)],
            "actual_handle_passage_axial_probes":21,"real_liner_to_nonshipping_gauge_gap_mm":R(gap),
            "actual_distinct_soft_cushion_thickness_mm":R(foam),"actual_outer_face_offset_mm":R(roof),
            "real_lapped_closure_backing_clearance_mm":R(lap),"hook_loop_fiber_geometric_engagement_mm_range":R(inter),
            "separate_material_layers":3,"actual_hook_loop_and_seam_counts":[HCOUNT,LCOUNT,SCOUNT],
            "not_a_force_or_comfort_certification":True}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=PARTS or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("only the exact independent folded grip parts")
    W={};S=[]
    G={BIND:0,HOOKS:2*HCOUNT,LOOPS:2*LCOUNT,STITCH:2*SCOUNT}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            a=min((f.calc_area() for f in b.faces),default=0.)
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if e or v<=0. or a<1.e-14 or not o.data.uv_layers or E!=G.get(n,2):
                raise ValueError(f"{n}: open={e}, volume={v}, area={a}, Euler={E}/{G.get(n,2)}, UV={len(o.data.uv_layers)}")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"actual_cushion_and_fiber_lap":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)), "passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H293 Fig Loom")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H293 QA "+json.dumps(R),flush=True)





CAM={
 "hero":((.170,-.213,.140),(.004,.003,.017),.177,.782),
 "installed":((.232,-.234,.206),(.003,.002,.063),.222,.815),
 "open":((.113,-.172,.256),(0.,.003,.006),.194,.842),
 "tapes":((.084,-.187,.286),(0.,.009,.008),.322,.796),
 "lap":((.175,-.211,.128),(0.,-.001,.020),.168,.782),
 "lining":((.137,-.161,.247),(.000,.003,.008),.201,.844),
 "edge":((.131,-.092,.091),(.038,-.002,.024),.098,.846),
 "side":((.218,-.067,.088),(.020,-.002,.017),.134,.829)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
ALT={"open","tapes","lining"}
LIFT=53.1
def sit(O,axis=None):
    T=Matrix.Rotation(math.pi,4,axis) if axis else Matrix.Rotation(0.,4,"X")
    z=min((T@o.matrix_world@v.co).z for o in O for v in o.data.vertices)
    for o in O:o.matrix_world=tr(0.,0.,-1000.*z)@T@o.matrix_world
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if v in ALT:
        for o in O.values():o.hide_render=True
    elif v=="installed":
        for o in O.values():o.matrix_world=tr(0.,0.,LIFT)@o.matrix_world
    else:sit(list(O.values()),"X" if v=="lap" else None)
def gauge(c,p):
    F=[];V=[];U=[];K=112
    X=(-78.46,-76.1,-73.1,-70.2,70.2,73.1,75.4,77.41)
    R=(.815,.955,1.,1.,1.,1.,.961,.823)
    for x,r in zip(X,R,strict=True):
        for s in np.arange(K)*PER/K:
            y,z,_,_=around(s)
            V.append((x,y*r,Z0+z*r+LIFT))
    for j in range(len(X)-1):
        for i in range(K):
            k=(i+1)%K;F.append((j*K+i,j*K+k,(j+1)*K+k,(j+1)*K+i))
            U.append(tuple(((v%K)/K,(X[v//K]+80.)/160.) for v in F[-1]))
    for j in (0,len(X)-1):
        k=len(V);V.append((X[j],0.,Z0+LIFT))
        for i in range(K):
            F.append((k,j*K+i,j*K+(i+1)%K));U.extend(faces_to_uv(V,F[-1:]))
    return mesh(c,"Photo only defined unbranded raised carrying handle gauge",V,F,p,U,smooth=True)
def photo(c,v):
    p=mat("Photo only quiet desaturated cedar green dry shelf",.90,(.161,.181,.143))[0]
    w=mat("Photo only subdued warm gray textile wall",.918,(.218,.206,.163))[0]
    bb(c,"Photo only subdued floor intentionally cooler than linen",(-1240.,1210.),(-1450.,1540.),(-24.,-.074),41.2,p)
    bb(c,"Photo only distant dark quiet studio background for bright seam",(-1030.,1050.),(360.,413.),(-.27,1022.),21.9,w)
    if v in ALT:
        O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
        M=[O[n].data.materials[0] for n in (OUT,CORE,IN,BIND)]
        K=product(c,M,True,"Photo only unfastened physical demonstration ")
        sit(list(K.values()),"X" if v=="lining" else None)
        if v=="tapes":
            V=product(c,M,True,"Photo only opposite face hook loop proof ")
            sit(list(V.values()),"X")
            for o in V.values():o.matrix_world=tr(63.7,0.,0.)@o.matrix_world
            for o in K.values():o.matrix_world=tr(-63.7,0.,0.)@o.matrix_world
    if v=="installed":
        w0=mat("Photo only graphite carry handle polymer gauge",.655,(.185,.204,.174))[0]
        h=mat("Photo only warm olive plain suitcase exterior",.547,(.319,.366,.274))[0]
        a=mat("Photo only dark metallic captive fixture button",.501,(.254,.278,.234),.292)[0]
        gauge(c,w0)
        for j,s in enumerate((-1.,1.)):
            x=s*74.2
            bb(c,"Photo only bag handle standoff "+str(j),(x-7.2,x+7.2),(-8.55,8.55),(26.,70.84),6.,a)
            bb(c,"Photo only suitcase carry anchor "+str(j),(x-13.8,x+13.8),(-14.17,14.17),(20.2,27.80),7.33,w0)
        bb(c,"Photo only plain cropped upper suitcase shell",(-111.6,111.6),(-65.1,68.6),(1.60,22.8),17.5,h)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm muted room and geometric contact only",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.13
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("quiet window across the real exterior cloth and seam",(-.168,-.280,.325),42.1,.199,.237,(1.,.885,.744),(-.006,-.018,.044)),
        ("subtle cool narrow line through the existing handle opening",(.235,-.084,.155),21.1,.108,.176,(.838,.927,1.),(.026,-.004,.047)),
        ("warm back separation behind the softly bonded piping",(.044,.299,.303),28.3,.216,.263,(1.,.951,.806),(-.011,.014,.034)),
        ("low neutral fill on the real closure tapes",(-.078,-.213,.078),5.3,.143,.167,(.961,.935,.849),(.002,-.005,.045))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
