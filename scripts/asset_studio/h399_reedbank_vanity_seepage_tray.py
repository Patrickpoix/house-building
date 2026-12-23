"""H399 / Reedbank. Original under-vanity seepage catch liner.

An uninterrupted rounded cabinet-floor basin gently converges toward an
in-place removable front observation cup, while a continuous outer lip stays
intact when the cup is lifted. The cabinet, trap, and still-water fragments
are strictly photographic witnesses. Dry shape/fit only: no leak protection,
flow, water-capacity, drainage, plumbing or load claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H399"
REFS=("https://www.weathertech.com/sinkmat.html",
      "https://www.xtrememats.com/pages/under-sink-cabinet-mat-features",
      "https://rev-a-shelf.com/media/wysiwyg/pdf/267_FullAccess_2018_Lores.pdf#page=17")
VIEWS=("hero","cabinet","collector","inspect","slope","wetproof","sole","corner")
BODY="01 Continuous bowed cabinet catch body with no crossing seam"
CUP="02 Front removable sealed shallow observation cup"
GRIP="03 Continuous concave upward curved cup lift grip"
SKID=("04 Left dark full length bonded underlay skid","05 Right dark full length bonded underlay skid")
PARTS={BODY,CUP,GRIP,*SKID}
EXPECTED=5
CX=0.;CY=-169.4;HW=274.8;HD=229.6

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
    # Orient the independent molded parts and keep the actual curved lip
    # and front removable cup as fully closed editing surfaces.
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




def ease(t):
    t=max(0.,min(1.,float(t)));return t*t*(3.-2.*t)
def floor_z(x,y):
    # Actual lightly curved grades: from back and both sides toward a local
    # front observation recess, below any cupboards or valves in the exports.
    u=max(0.,min(1.,(y+220.)/440.))
    V=8.02+5.82*u+.91*(x/255.)**2
    return V-2.82*math.exp(-((x-0.)/108.)**2-((y+171.)/43.)**2)
def outsole(x,y):
    return 2.20+.22*math.cos(math.pi*min(1.,abs(y)/221.))**2+.18*math.exp(-((abs(x)-220.)/57.)**2)
def lip(x,y):
    s=ease((-y-124.)/91.)
    a=ease((207.-abs(x))/68.)
    b=ease((y-118.)/106.)
    return 28.93+7.24*b-8.62*s*a
def inlet(x,y):return ease((y-CY-12.)/9.8)*ease((32.-abs(x))/15.)
def rim_cup(x,y):
    q=inlet(x,y)
    return (1.-q)*17.35+q*(floor_z(x,y)+.805)
def cup_floor(x,y):
    return floor_z(x,y)+1.91-1.42*inlet(x,y)
def outline(w,d,r):
    W=[]
    for j,(x,y) in enumerate(((w-r,d-r),(-w+r,d-r),(-w+r,-d+r),(w-r,-d+r))):
        n=[(-w+r,d-r),(-w+r,-d+r),(w-r,-d+r),(w-r,d-r)][j]
        a=j*math.pi*.5
        for k in np.linspace(a,a+math.pi*.5,15):
            W.append((x+r*math.cos(k),y+r*math.sin(k)))
        q=a+math.pi*.5
        B=np.array(W[-1]);P=np.array(n)+r*np.array((math.cos(q),math.sin(q)))
        W.extend(tuple(B+t*(P-B)) for t in np.linspace(0.,1.,20)[1:-1])
    return np.asarray(W)
def loft_capped(c,n,P,m,cup=False):
    A=np.asarray(P,dtype=float);J,K,_=A.shape;V=A.reshape(-1,3).tolist();F=[];U=[]
    scale=171. if cup else 507.
    for j in range(J-1):
        for i in range(K):
            k=(i+1)%K
            f=(j*K+i,j*K+k,(j+1)*K+k,(j+1)*K+i)
            F.append(f)
            U.append(tuple((.5+V[a][0]/scale+.018*j/J,.5+V[a][1]/scale+V[a][2]/scale*.63) for a in f))
    # Tiny final loops have a real center fan with non-degenerate physical
    # cap triangles; not a nonplanar cap n-gon collapsed on GLB triangulation.
    for j in (0,J-1):
        k=len(V);a=A[j].mean(axis=0);V.append(tuple(a))
        for i in range(K):
            f=(k,j*K+i,j*K+(i+1)%K);F.append(f)
            U.append(tuple((.5+V[v][0]/scale,.5+V[v][1]/scale) for v in f))
    return mesh(c,n,V,F,m,U,smooth=True)
def body(c,m):
    def row(w,d,r,f):
        U=outline(w,d,r)
        return [(float(x),float(y),float(f(float(x),float(y)))) for x,y in U]
    A=[]
    for q in np.linspace(.018,1.,31):
        A.append(row(252.3*q,205.4*q,20.2*q,outsole))
    for w,d,r,f in (
        (256.4,209.3,21.3,lambda x,y:outsole(x,y)+.29),
        (264.7,217.8,23.4,lambda x,y:outsole(x,y)+1.53),
        (268.9,221.5,25.1,lambda x,y:outsole(x,y)+3.41),
        (271.5,226.4,27.4,lambda x,y:lip(x,y)*.64),
        (273.82,228.56,29.04,lambda x,y:lip(x,y)-1.30),
        (274.80,229.60,29.91,lambda x,y:lip(x,y)-.53),
        (274.36,229.16,29.51,lambda x,y:lip(x,y)+.12),
        (271.51,226.23,27.02,lambda x,y:lip(x,y)+.44),
        (268.89,223.73,24.70,lambda x,y:lip(x,y)-.48),
        (267.86,222.91,24.12,lambda x,y:lip(x,y)-1.74),
        (265.18,219.93,23.13,lambda x,y:floor_z(x,y)+4.65),
        (261.15,215.14,22.28,lambda x,y:floor_z(x,y)+1.34),
        (253.22,207.49,22.04,lambda x,y:floor_z(x,y)+.23),
        (246.25,201.16,21.62,floor_z)):
        A.append(row(w,d,r,f))
    for q in np.linspace(.985,.018,61):
        A.append(row(246.25*q,201.16*q,21.62*q,floor_z))
    return loft_capped(c,BODY,A,m)
def scoop(c,m):
    def row(w,d,r,f):
        U=outline(w,d,r)+np.array((CX,CY))
        return [(float(x),float(y),float(f(float(x),float(y)))) for x,y in U]
    A=[]
    for q in np.linspace(.027,1.,18):
        A.append(row(65.4*q,23.31*q,8.28*q,lambda x,y:floor_z(x,y)+.35-.20*inlet(x,y)))
    for w,d,r,f in (
        (70.53,25.28,10.81,lambda x,y:floor_z(x,y)+.65-.32*inlet(x,y)),
        (74.08,26.35,11.96,lambda x,y:floor_z(x,y)+1.62-1.20*inlet(x,y)),
        (75.41,27.99,12.98,lambda x,y:rim_cup(x,y)-.74+.63*inlet(x,y)),
        (75.38,27.96,12.95,lambda x,y:rim_cup(x,y)+.04),
        (74.40,27.14,12.17,lambda x,y:rim_cup(x,y)+.31),
        (72.08,24.91,10.62,lambda x,y:rim_cup(x,y)-.61+.53*inlet(x,y)),
        (70.99,23.76,9.51,lambda x,y:floor_z(x,y)+2.48-1.89*inlet(x,y)),
        (68.50,22.39,8.42,cup_floor)):
        A.append(row(w,d,r,f))
    for q in np.linspace(.980,.023,24):
        A.append(row(68.50*q,22.39*q,8.42*q,cup_floor))
    return loft_capped(c,CUP,A,m,True)
def bb(c,n,x,y,z,r,m):
    V,F,U=blank(rounded(*x,*y,r),flat(z[0]),flat(z[1]))
    return mesh(c,n,V,F,m,U)
def curve(P,N=14):
    A=np.array(P,dtype=float);B=[]
    for i,(a,b) in enumerate(zip(A,A[1:])):
        u=.5*(b-A[max(0,i-1)]);v=.5*(A[min(len(A)-1,i+2)]-a)
        for t in np.linspace(0.,1.,N,endpoint=False):
            p=t*t*(3.-2.*t);B.append((1.-p)*a+p*b+(t*t*t-2.*t*t+t)*u+(t*t*t-t*t)*v)
    return np.array(B+[A[-1]])
def unit(v):
    a=np.asarray(v,dtype=float);return a/max(1.e-15,float(np.linalg.norm(a)))
def tube(c,n,Q,r,m,N=22):
    W=np.asarray(Q,dtype=float)
    D=[unit(W[1]-W[0])]+[unit(b-a) for a,b in zip(W[:-2],W[2:])]+[unit(W[-1]-W[-2])]
    A=np.array((0.,0.,1.)) if abs(D[0][2])<.93 else np.array((1.,0.,0.));P=[]
    for d,v in zip(D,W,strict=True):
        A=unit(A-float(A@d)*d);B=np.cross(d,A)
        P.append([tuple(v+r*(A*math.cos(t)+B*math.sin(t))) for t in np.arange(N)*math.tau/N])
    return loft_capped(c,n,P,m,True)
def product(c,M):
    g,o,d,p=M
    body(c,g);scoop(c,o)
    tube(c,GRIP,curve(((-27.,-197.08,12.62),(-26.2,-203.65,15.08),(-17.39,-210.74,17.71),
                      (0.,-213.14,18.25),(17.39,-210.74,17.71),(26.2,-203.65,15.08),(27.,-197.08,12.62))),3.15,p)
    for j,s in enumerate((-1.,1.)):
        x=s*210.52
        bb(c,SKID[j],(x-13.80,x+13.80),(-159.50,161.7),(0.,2.78),10.20,d)


def pbr(N,k):
    rng=np.random.default_rng(355189+k*83471);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,9,N);b=lattice(rng,29,N);c=lattice(rng,111,N);d=lattice(rng,218,N)
    if k==0:
        G=.050*a+.046*b+.054*c+.064*d-.062*np.maximum(0.,c-.225)
        C=(.448,.507,.411);h=.149*G
    elif k==1:
        G=.055*a+.052*b+.077*c+.042*d;C=(.640,.416,.298);h=.156*G
    elif k==2:
        G=.031*a+.054*b+.067*c+.069*d;C=(.230,.279,.226);h=.203*G
    else:
        z=np.cos(math.tau*(83.*Y+.15*a+.087*b+.037*c))
        G=.062*a+.055*b+.055*c+.039*d-.173*np.maximum(0.,z)**8
        C=(.622,.494,.333);h=.176*G
    dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.964+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H399_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H399 Reedbank "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.492
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m



def materials(out):
    a=mapped(out,"H399 sage thyme subtly textured continuous polymer basin",.708,(.448,.507,.411),0)
    b=mapped(out,"H399 muted terracotta soft satin front catcher",.739,(.640,.416,.298),1)
    c=mapped(out,"H399 quiet charcoal olive continuous nonmarking support strip",.887,(.230,.279,.226),2)
    d=mapped(out,"H399 warm biscuit pick-up grip",.614,(.622,.494,.333),3)
    return a,b,c,d

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H399 Reedbank • under-vanity cabinet seepage catch",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original independent continuous cabinet tray and front lift-out observation cup. The cabinetry, plumbing and water indications are photographic only. No capacity, force, installation, leak or protection claim."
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

def hit(ray,n,p,d,L=40.):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("missing actual surface "+n+" from "+str(p))
    return np.asarray(q)
def close(n,a,b,e):
    if abs(a-b)>e:raise ValueError(f"{n}: {a:.8f}, expected {b:.8f} ± {e:.8f} mm")
def proof(W,ray):
    T=[];M=[]
    YS=(-185.7,-159.0,-112.7,-51.7,20.7,80.37,142.01,177.87)
    for x in (-211.3,-142.5,-65.48,0.58,62.26,145.6,210.9):
        z=[]
        for y in YS:
            p=hit(ray,BODY,(x,y,41.),(0.,0.,-1.),50.)
            b=hit(ray,BODY,(x,y,-4.),(0.,0.,1.),13.)
            close("true shaped catch floor",p[2],floor_z(x,y),.132)
            close("actual shallow shape underside",b[2],outsole(x,y),.026)
            if p[2]-b[2]<2.94:raise ValueError("caught-liquid floor must be continuous, not paper thin")
            T.append(float(p[2]-b[2]));z.append(p[2])
        if min(np.diff(z[2:])/np.diff(YS[2:]))<.0109:
            raise ValueError("rear half must slope into the actual anterior catch region")
        M.append(float(z[-1]-z[0]))
    A=[];C=[]
    for t in np.linspace(.074,math.tau+.074,28,endpoint=False):
        d=(float(math.cos(t)),float(math.sin(t)),0.);z=18.74
        p=(0.,0.,z);P=np.asarray(p);D=np.asarray(d)
        a=hit(ray,BODY,P,D,365.)
        b=hit(ray,BODY,P+D*402.,-D,220.)
        width=float(np.linalg.norm(b-P)-np.linalg.norm(a-P))
        if not 2.99<width<15.8:raise ValueError("perimeter segment does not bound the intact basin")
        A.append(width)
        h=hit(ray,BODY,a+(0.,0.,26.),(0.,0.,-1.),42.)
        if not 12.65<h[2]<38.13:raise ValueError("unexpected lip profile")
        C.append(h[2])
    falls=[];th=[]
    for x in (-31.7,-13.3,0.,15.3,34.4):
        for y in (-184.1,-169.0,-153.7):
            a=hit(ray,BODY,(x,y,34.),(0.,0.,-1.),38.)
            b=hit(ray,CUP,(x,y,1.),(0.,0.,1.),11.)
            c=hit(ray,CUP,(x,y,25.),(0.,0.,-1.),26.)
            if not .115<b[2]-a[2]<.43 or not .23<c[2]-b[2]<1.68:
                raise ValueError("actual removable cup cannot intersect the liner or have zero floor thickness")
            falls.append(float(b[2]-a[2]));th.append(float(c[2]-b[2]))
    close("actual inlet-to-cup floor drops within liner",hit(ray,CUP,(0.,CY,21.),(0.,0.,-1.),19.)[2],cup_floor(0.,CY),.050)
    for x in (-12.5,0.,13.4):
        if ray(CUP,(x,-126.0,8.97),(0.,-1.,0.),49.) is not None or ray(BODY,(x,-126.0,8.97),(0.,-1.,0.),49.) is not None:
            raise ValueError("front observation intake corridor physically obstructed")
    for x in (-49.2,49.2):
        if ray(CUP,(x,-126.,8.97),(0.,-1.,0.),47.) is None:
            raise ValueError("retained cup sides do not preserve a separate low inlet")
    spine=[]
    for x in (-42.56,0.72,55.3):
        for y in (-216.41,-204.61,-161.47,132.4):
            a=hit(ray,BODY,(x,y,40.0),(0.,0.,-1.),48.)
            spine.append(float(a[2]))
    if min(spine)<4.5:raise ValueError("removing the cup must leave intact primary containment")
    R=lambda S:[round(min(S),6),round(max(S),6)]
    V=np.concatenate(list(W.values()))
    return {"real_outer_dimensions_mm":list(np.ptp(V,axis=0).round(5)),
            "actual_floor_sample_56_thickness_mm":R(T),"actual_rear_to_front_drop_mm":R(M),
            "all_round_closed_lip_probes":len(A),"actual_measured_outer_lip_wall_mm":R(A),
            "actual_basin_independent_of_removable_insert":True,
            "removable_cup_dry_seating_gap_mm":R(falls),"real_cup_wall_base_thickness_mm":R(th),
            "unobstructed_low_front_geometric_inlet_channels":3,
            "dry_geometry_only_no_hydraulic_or_plumbing_claim":True}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=PARTS or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("only the independent cabinet catch, cup, grip and underlays")
    W={};A=[]
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers or E!=2:
                raise ValueError(f"{n}: open={e}, volume={v}, minface={area}, Euler={E}, UV={len(o.data.uv_layers)}")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            A.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":A,"actual_intact_main_basin_and_front_witness":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H399 Reedbank")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H399 QA "+json.dumps(R),flush=True)





CAM={
 "hero":((.630,-.765,.764),(.003,-.012,.015),.818,.794),
 "cabinet":((.382,-1.085,.506),(0.,-.015,.149),.883,.827),
 "collector":((.275,-.487,.355),(.000,-.169,.019),.347,.835),
 "inspect":((.302,-.466,.351),(.000,-.154,.027),.420,.845),
 "slope":((.255,-.678,.696),(-.002,-.017,.016),.737,.818),
 "wetproof":((.275,-.487,.355),(.000,-.169,.019),.347,.835),
 "sole":((.600,-.764,.712),(0.,.000,.014),.816,.786),
 "corner":((.433,-.379,.296),(.190,-.151,.021),.321,.856)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if v=="inspect":
        for n in (CUP,GRIP):O[n].matrix_world=tr(0.,-38.2,34.8)@O[n].matrix_world
    if v=="sole":
        M=Matrix.Rotation(math.pi,4,"X")
        z=min((M@o.matrix_world@p.co).z for o in O.values() for p in o.data.vertices)
        for o in O.values():o.matrix_world=tr(0.,0.,-1000.*z)@M@o.matrix_world
def water(c,n,x,y,xr,yr,m,lower,top):
    # This geometric live-view witness is not a fluid or sealing simulation.
    # The self-contained surface rides just above the modeled local slope.
    J=[]
    for j,(s,d) in enumerate(((.19,0.),(.62,0.),(.92,0.),(1.,.11),(.978,.23),(.87,.32),(.27,.32))):
        V=[]
        for a in np.linspace(0.,math.tau,105,endpoint=False):
            f=1.+.034*math.sin(3.*a+.8)+.023*math.cos(5.*a-.41)
            u=x+s*xr*f*math.cos(a);v=y+s*yr*f*math.sin(a)
            z=lower(u,v)+.018 if j<=2 else (top-.09 if j==3 else top)
            if j>2 and z<=lower(u,v)+.020:raise ValueError('photo water witness surface not above the actual floor')
            V.append((u,v,z))
        J.append(V)
    return loft_capped(c,n,J,m,True)
def photo(c,v):
    a=mat("Photo only darker muted limewash cabinet level floor",.928,(.161,.186,.163))[0]
    b=mat("Photo only dry oak-quiet interior back",.891,(.266,.199,.136))[0]
    w=mat("Photo only warm alder cabinet witness",.882,(.304,.209,.140))[0]
    c0=mat("Photo only muted ceramic sink underside",.545,(.579,.498,.374))[0]
    d=mat("Photo only dry generic plumbing witness",.516,(.308,.357,.299),.18)[0]
    bb(c,"Photo only muted broad olive sweep",(-1800.,1970.),(-1970.,1730.),(-38.,-.085),37.,a)
    bb(c,"Photo only remote warmed sage wall",(-1780.,1800.),(681.,741.),(-.30,1500.),28.,b)
    if v=="cabinet":
        bb(c,"Photo only open vanity floor between the cabinet walls",(-295.5,295.5),(-246.,249.),(-22.4,-.081),3.1,w)
        for j in (-1,1):
            x=298.4*j;x0=x-9.55;x1=x+9.55
            bb(c,"Photo only vanity side "+str(j),(x0,x1),(-237.6,247.6),(-24.,388.1),3.7,w)
        bb(c,"Photo only vanity back wall with no floor plumbing",(-289.2,289.2),(232.6,250.9),(-24.2,376.),3.7,b)
        bb(c,"Photo only countertop underside",(-316.,316.),(-258.,254.),(368.7,390.7),7.1,c0)
        bb(c,"Photo only basin bottom under countertop",(-192.,192.),(-136.,151.),(286.2,369.2),48.81,c0)
        curve0=curve(((12.,47.5,291.3),(12.,48.0,209.),(12.,66.2,156.7),(12.,109.8,147.6),
                      (12.,145.61,186.1),(12.,191.5,200.3),(12.,236.9,201.11)))
        tube(c,"Photo only generic dry drain return pipe above witness",curve0,14.37,d,N=28)
    if v=="wetproof":
        g,B=mat("Photo only isolated transparent still-water exhibit",.182,(.437,.687,.629))
        B.inputs["Transmission Weight"].default_value=.865;B.inputs["IOR"].default_value=1.333
        water(c,"Photo only small puddle suspended on the physical inspection cup",0.,CY-7.5,26.3,8.9,g,cup_floor,8.605)
        water(c,"Photo only separate shallow source bead on the slope",-1.6,-118.7,16.0,7.9,g,floor_z,9.236)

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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.03
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("soft long warm window skims the whole molded gradient",(-.436,-.748,.662),181.5,.434,.598,(1.,.896,.763),(-.015,-.043,.045)),
        ("tight cool rectangular light reads actual raised dam",(.428,-.064,.414),88.4,.427,.394,(.824,.920,1.),(-.003,-.011,.030)),
        ("gentle warmth through real cabinet canopy in the deep back",(-.084,.535,.617),110.1,.531,.513,(1.,.939,.791),(.018,.001,.036)),
        ("narrow neutral low bounce keeps inserted cup readable",(.111,-.504,.152),27.8,.264,.372,(.957,.928,.844),(.018,-.088,.039))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
