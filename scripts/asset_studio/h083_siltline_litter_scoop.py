"""H083 • Siltline, an original purpose-built litter-sifting scraper.
The real products document a broad rectangular scooping lip plus elongated
open sorting slots. Warm recycled-matte shell and oat terracotta palm grip,
original proportions, and an actual hanging eye. No litter or basin exports.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h004_house_number import circle,annulus
import h082_wren_low_entry_litter_basin as WREN

ID="H083"
REFS=("https://modkat.com/products/modkat-slotted-scoop","https://www.petmate.com/products/petmate-metal-litter-scoop",
      "https://www.catit.com/products/litter-boxes-accessories/pixi-cat-litter-scoop/")
VIEWS=("hero","slots","scrape","sift","use","hanging","profile","underside")
HEAD="Head_open_rectangular_shovel_with_18_cut_through_slots"
GRIP="Grip_continuous_oat_clay_overmold_with_real_hanging_eye"
NECK="Spine_bent_reinforced_blunt_structural_tang"
G_EYE=196.36
H_X=(-72.,-68.,-62.,-56.,-48.,-32.,-16.,0.,16.,32.,48.,56.,62.,68.,72.)
H_Y=(-88.5,-83.37,-77.68,-70.52,-37.48,-4.44,28.60,34.17,40.73,45.5,49.91)
G_X=(-16.,-13.5,-10.85,10.85,13.5,16.)
G_Y=(84.63,89.89,96.22,132.97,174.46,183.82,208.72,214.51)
SLOTS=tuple((-40.+16.*i,-54.+33.04*j) for j in range(3) for i in range(6))
B_LOW=.62;PEG_R=3.86
LIP_Y=-88.5
SCRAPE_T=.24
PEG_Y=-12.6;PEG_Z=315.4

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","slots","scrape","sift","use","hanging","profile","underside"),default="hero")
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

def geom(c,n,v,f,uv,m,fn=None):
    return solid(n,v if fn is None else [fn(*p) for p in v],f,uv,m,c,(0.,0.))
def box(c,n,x0,x1,y0,y1,a,b,r,m,fn=None):
    return geom(c,n,*blank(rounded(x0,x1,y0,y1,r),flat(a),flat(b)),m,fn)
def fit(x):
    t=max(0.,min(1.,x));return t*t*(3.-2.*t)
def h_xy(x,y):
    w=62.18+9.39*fit((y+88.5)/50.)-19.69*fit((y-22.47)/27.44)
    z=x/72.;a=abs(z)
    f=fit((-y-79.44)/9.06);b=fit((y-42.21)/7.70)
    t=(.5+.5*math.cos(2.*math.pi*x/12.42))*(1.-fit((abs(x)-63.)/8.))
    return (w*z,y+f*(5.54*fit((a-.82)/.18)-1.32*t)-b*(6.71*fit((a-.72)/.28)))
def h_b(x,y):
    side=27.08*fit((abs(x)-47.2)/24.8)*fit((y+87.5)/64.3)
    rear=23.73*fit((y-28.3)/21.62)*(1.-.27*fit((abs(x)-38.2)/33.8))
    return B_LOW+5.29*fit((y+84.)/126.)+1.82*(x/72.)**2*fit((y+84.)/57.)+side+rear
def h_t(x,y):
    return 1.24+1.71*fit((y+87.1)/15.1)+1.99*fit((abs(x)-48.1)/22.)*fit((y+86.)/67.)+2.17*fit((y-31.)/16.2)
def hg(x,y,d):
    X,Y=h_xy(x,y);return (X,Y,h_b(x,y)+d*h_t(x,y))
def grip_w(y):
    return 9.76+6.24*fit((y-84.63)/30.13)-2.08*fit((y-187.)/27.51)
def g_z(y):
    t=fit((y-84.63)/129.88)
    return 43.7+22.68*t+3.48*math.sin(math.pi*t)
def gripg(x,y,d):
    t=x/16.;f=abs(t)
    y0=y+fit((92.-y)/7.37)*5.52*f**4-fit((y-203.27)/11.24)*5.92*f**4
    Z=g_z(y);m=(7.82-2.17*f**2)*(1.-.071*fit((y-193.)/21.5))
    return (t*grip_w(y),y0,Z+(2*d-1)*m)
def aperture(is_grip,k,x,y,d):
    A=k*math.tau/36.-3*math.pi/4.;c=math.cos(A);s=math.sin(A)
    m=(6.58+.38*abs(d-.52)) if is_grip else (3.34+.44*abs(d-.46))
    a=(8.74+.49*abs(d-.52)) if is_grip else (12.43+.65*abs(d-.46))
    u=m*math.copysign(abs(c)**.79,c)
    v=a*math.copysign(abs(s)**.62,s)
    a0=0. if is_grip else ((-.081 if x<0. else .081) if y<-20. else (-.057 if x>0. else .057))
    return (x+u+v*a0,y+v)
def sheet(is_grip):
    X,Y=(G_X,G_Y) if is_grip else (H_X,H_Y)
    H=((0.,G_EYE),) if is_grip else SLOTS
    func=gripg if is_grip else hg
    V=[];F=[];UV=[];W={}
    def node(x,y,t):
        Q=tuple(round(v,8) for v in func(x,y,t))
        if Q not in W:W[Q]=len(V);V.append(Q)
        return W[Q]
    def face(q):
        F.append(tuple(q));p=[V[k] for k in q]
        UV.append(tuple((x/(36. if is_grip else 152.)+.5,(y-Y[0])/(Y[-1]-Y[0])) for x,y,z in p))
    def section(a,b):
        return [a+(b-a)*k/9. for k in range(9)] if not is_grip else [a]
    for i,(a,b) in enumerate(zip(X,X[1:])):
        for j,(c,d) in enumerate(zip(Y,Y[1:])):
            Q=[(x,y) for x,y in H if a<x<b and c<y<d]
            v=[(a,c),(b,c),(b,d),(a,d)]
            if not Q:
                p=([(x,c) for x in section(a,b)]+[(b,c),(b,d),(a,d)]) if j==0 else v
                for t in (0.,1.):
                    w=[node(x,y,t) for x,y in p];face(w if t else w[::-1])
                continue
            if len(Q)!=1:raise ValueError("only one aperture per structural cell")
            x,y=Q[0]
            S=[]
            for t in (0.,.22,.49,.78,1.):
                S.append([node(*aperture(is_grip,k,x,y,t),t) for k in range(36)])
            for t,S0 in ((0.,S[0]),(1.,S[-1])):
                O=[node(x,y,t) for x,y in v]
                for k in range(4):
                    z=[O[k],O[(k+1)%4],*(S0[j%36] for j in range((k+1)*9,k*9-1,-1))]
                    face(z if t else z[::-1])
            for A,B in zip(S,S[1:]):
                for k in range(36):
                    j=(k+1)%36;face((A[k],A[j],B[j],B[k]))
    front=[(x,Y[0]) for a,b in zip(X,X[1:]) for x in section(a,b)]+[(X[-1],Y[0])]
    P=front+[(X[-1],y) for y in Y[1:]]+[(x,Y[-1]) for x in X[-2::-1]]+[(X[0],y) for y in Y[-2:0:-1]]
    A=[node(x,y,0.) for x,y in P];B=[node(x,y,1.) for x,y in P]
    for k in range(len(P)):
        j=(k+1)%len(P);face((A[k],A[j],B[j],B[k]))
    return V,F,UV


def spine(c,n,m):
    P=((28.22,27.91,10.07,4.13),(34.74,28.21,11.016,5.53),(43.42,30.27,12.24,6.45),
       (53.44,33.2,11.75,6.3),(69.22,38.83,9.53,5.22),(86.69,44.84,9.19,4.83),(103.42,49.72,8.82,4.68),
       (132.63,54.82,8.28,4.61),(159.15,59.96,8.04,4.28),(175.42,62.14,7.28,3.29),(178.52,62.56,6.41,2.98))
    return spindle(c,n,P,m)
def spindle(c,n,P,m):
    S=40;V=[];F=[];U=[]
    for y,z,A,B in P:
        for j in range(S):
            A0=j*math.tau/S;V.append((A*math.cos(A0),y,z+B*math.sin(A0)))
    def face(q,uv):F.append(tuple(q));U.append(tuple(uv))
    for i in range(len(P)-1):
        for k in range(S):
            j=(k+1)%S
            face((i*S+j,i*S+k,(i+1)*S+k,(i+1)*S+j),((k/S,i/10.),((k+1)/S,i/10.),((k+1)/S,(i+1)/10.),(k/S,(i+1)/10.)))
    for k in (0,len(P)-1):
        z=len(V);V.append((0.,P[k][0],P[k][1]))
        for j in range(S):
            p=k*S+j;q=k*S+(j+1)%S
            w=(z,q,p) if k==0 else (z,p,q)
            face(w,[(V[i][0]*.038+.5,(V[i][2]-P[k][1])*.045+.5) for i in w])
    o=geom(c,n,V,F,U,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o
def product(c,M):
    moss,terr,bronze,dark=M
    C=collection("01 • Continuous molded shallow scraper plate with sifting channels",c)
    S=collection("02 • Sole independent overmold through eye and tactile rib strip",c)
    head=geom(C,HEAD,*sheet(False),moss)
    grip=geom(S,GRIP,*sheet(True),terr)
    for o in (head,grip):
        for p in o.data.polygons:p.use_smooth=True
    spine(C,NECK,dark)
    spindle(S,"Grip_separate_low_raised_copper_collar",((88.12,45.931,10.06,5.54),(88.88,46.1,10.98,6.0),
           (90.44,46.443,10.84,6.15),(91.82,46.59,10.32,5.67)),bronze)
    spindle(S,"Grip_separate_terracotta_end_frame_microband",((174.66,62.34,12.25,6.13),(175.28,62.53,13.41,6.70),
           (177.11,62.69,13.22,6.67),(177.54,62.72,12.54,6.18)),bronze)
    for i in range(9):
        y=106.31+i*6.57
        # Real separate low elastomer tactile bands follow the concave thumb landing.
        def a(x,Y):
            t=x/grip_w(Y)
            return gripg(t*16.,Y,1.)[2]-.103
        def b(x,Y):return a(x,Y)+.474
        geom(S,"Grip_soft_raised_thumb_land_"+str(i),
             *blank(rounded(-6.91,6.91,y-1.33,y+1.33,.76),a,b),dark)
def pbr(N,k):
    a=np.random.default_rng(83973+k*422)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    q=lattice(a,11,N);r=lattice(a,32,N);s=lattice(a,92,N);t=lattice(a,192,N)
    if k==0:
        D=.041*q+.032*r+.069*s+.026*t
        C=np.asarray((.271,.358,.299))
    else:
        D=.057*np.sin(2*math.pi*(107*Y+.235*q+.192*r))+.039*r+.040*s+.026*t
        C=np.asarray((.583,.311,.218))
    Y0,X0=np.gradient(D*.225);z=np.sqrt(1+(X0*5.96)**2+(Y0*5.96)**2)
    normal=np.stack((.5-2.98*X0/z,.5+2.98*Y0/z,.5+.5/z),axis=-1)
    rgb=C[None,None,:]*(.974+D[:,:,None])
    return [np.clip(v,0.,1.).astype(np.float32) for v in (rgb,normal)]
def mapped(out,n,p,c,k):
    m,b=mat(n,p,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(t)/("H083_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H083 Siltline "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.59
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    moss=mapped(out,"H083 charcoal fern molded scoop with matte fiber grain",.492,(.271,.358,.299),0)
    terr=mapped(out,"H083 warm clay-oat non-slip fine-grain grip",.668,(.583,.311,.218),1)
    bronze=mat("H083 warm bronze quiet edge trim",.432,(.433,.258,.131),.51)[0]
    dark=mat("H083 smoked moss shaded rib and reinforced neck",.594,(.128,.162,.131),.09)[0]
    return moss,terr,bronze,dark


EXPECTED=14
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H083 Siltline • purpose-built cat litter scoop",sc.collection)
    c["references"]=list(REFS);c["scope"]="Independent low wide litter scraper with eighteen size-selective true slot openings and a soft hanging grip. Photo basin and synthetic witness particles are not exported."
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









def inspection(ray):
    up=(0.,0.,1.);dn=(0.,0.,-1.)
    def hit(n,p,d,L=28.):
        q=ray(n,p,d,L)
        if q is None:raise ValueError(n+" actual texture-independent surface missing")
        return q
    widths=[];large=[];small=[]
    for x,y in SLOTS:
        u,v,z=hg(x,y,.50)
        if ray(HEAD,(u,v,z+9.7),dn,23.) is not None:
            raise ValueError("one of the eighteen real sorting slots is a fake face mark")
        L=hit(HEAD,(u,v,z),(-1.,0.,0.),9.)
        R=hit(HEAD,(u,v,z),(1.,0.,0.),9.)
        W=R[0]-L[0];widths.append(W)
        if not 5.82<W<7.14:raise ValueError("incorrect actual selection slot width")
        for k in range(12):
            a=math.tau*k/12.
            if ray(HEAD,(u+1.63*math.cos(a),v+1.63*math.sin(a),z+9.8),dn,24.) is not None:
                raise ValueError("a 3.26 mm geometric grain cannot pass a measured opening")
            small.append((u,v))
        for g in (-5.44,5.44):
            p=hit(HEAD,(u+g,v,z+9.8),dn,24.);large.append(p[0])
        A=hg(x+8.,y-16.52,1.);B=hg(x+8.,y+16.52,1.)
        P=tuple((a+b)*.5 for a,b in zip(A,B))
        h=hit(HEAD,(P[0]-.037,P[1],z+12.1),dn,22.)
        close(h[2],P[2],.078,"true intervening rib between perforations")
    comb=[]
    for k in range(-4,5):
        u=h_xy(12.42*k,LIP_Y)[0]
        a=hit(HEAD,(u,-89.03,-3.2),up,7.7)[2]
        close(a,B_LOW,.016,"flat in-plane scraper leading land")
        comb.append(a)
    for k in range(-4,4):
        u=h_xy(12.42*(k+.5),LIP_Y)[0]
        if ray(HEAD,(u,-89.10,6.4),dn,9.2) is not None:
            raise ValueError("true shallow leading tooth separation filled in")
    y=45.87
    a=hit(HEAD,(.17,y,52.02),dn,40.)[2]
    b=hit(NECK,(.17,y,20.1),up,30.)[2]
    TANG=a-b
    if TANG<.48:raise ValueError("reinforced tang does not engage head")
    z=g_z(G_EYE)
    for n in (NECK,GRIP):
        if ray(n,(0.,G_EYE,z+32.),dn,65.) is not None:raise ValueError("real hanging eye obstructed")
    for k in range(32):
        a=math.tau*k/32.
        if ray(GRIP,(PEG_R*math.cos(a),G_EYE+4.68+PEG_R*math.sin(a),z+32.),dn,65.) is not None:
            raise ValueError("photographed wall peg does not pass actual eye")
    return {"true_sorting_openings":len(widths),"narrowest_and_widest_neck_measured_mm":[round(min(widths),5),round(max(widths),5)],
            "fine_size_pass_rays":len(small),"oversize_measured_retaining_faces":len(large),"actual_coplanar_nine_comb_lands":True,
            "comb_low_surface_mm":B_LOW,"tang_engagement_projected_mm":round(TANG,5),
            "actual_peg_radius_mm":PEG_R,"no_functional_or_compatibility_rating":True}
def verify(label):
    sc=bpy.context.scene;O={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in sc.objects):
        raise ValueError("asset-only 14 independent pieces required: "+str(len(O)))
    R=[]
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-7)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, min_face={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if (n==HEAD and E!=2-len(SLOTS)*2) or (n==GRIP and E!=0):
                raise ValueError(n+" actual perforation Euler witness failed")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    D=inspection(lambda n,p,d,L:cast(O[n],p,d,L))
    return {"format":label,"pieces":R,"geometry":D,"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H083 Siltline")]
        if len(I)!=4 or any(not q.packed_file for q in I):raise ValueError("four actual packed original maps missing")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("GLB binary v2 expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=4 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("GLB independent model-only objects plus four embedded images expected")
    print("H083 QA "+json.dumps(R),flush=True)

def ellipsoid(c,n,x,y,z,R,m,scale=(1.,1.,1.)):
    V=[(x,y,z-R*scale[2]),(x,y,z+R*scale[2])];F=[];U=[];N=24;M=12
    for j in range(1,M):
        o=math.pi*(j/M-.5)
        for k in range(N):
            t=k*math.tau/N;V.append((x+R*scale[0]*math.cos(o)*math.cos(t),y+R*scale[1]*math.cos(o)*math.sin(t),z+R*scale[2]*math.sin(o)))
    def face(*q):
        F.append(q);U.append(tuple(((V[i][0]-x)/(2*R)+.5,(V[i][1]-y)/(2*R)+.5) for i in q))
    for k in range(N):
        j=(k+1)%N
        face(0,2+k,2+j)
        for u in range(M-2):
            a=2+u*N+k;b=2+u*N+j;face(a,b,b+N,a+N)
        a=2+(M-2)*N
        face(1,a+j,a+k)
    o=geom(c,n,V,F,U,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def use_R():
    return Matrix.Translation(Vector((.043,-.058,(WREN.FLOOR+SCRAPE_T-B_LOW)/1000.)))@Matrix.Rotation(math.radians(-8.2),4,"Z")
def pose(sc,view):
    L=tuple(sc.objects)
    if view=="sift":
        M=Matrix.Translation(Vector((0.,0.,.04361)))
    elif view=="use":
        M=use_R()
    elif view=="scrape":
        # An actual flat blade witness: use a shallow presentation plate at this precise height.
        M=Matrix.Translation(Vector((0.,0.,-.00024)))
    elif view=="hanging":
        dy=(PEG_Y+g_z(G_EYE))/1000.;dz=(PEG_Z-G_EYE-4.68)/1000.
        M=Matrix.Translation(Vector((0.,dy,dz)))@Matrix.Rotation(math.pi/2,4,"X")
    elif view=="underside":
        mx=max((o.matrix_world@v.co).z for o in L for v in o.data.vertices)
        M=Matrix.Translation(Vector((0.,0.,mx+.00011)))@Matrix.Rotation(math.pi,4,"Y")
    else:
        return
    for o in L:o.matrix_world=M@o.matrix_world
def photo(c,sc,view):
    CL=mat("Photo only warm fern gray matte practice basin polymer",.543,(.327,.403,.335))[0]
    GR=mat("Photo only clean loose mineral geometric example",.83,(.607,.569,.465))[0]
    DR=mat("Photo only matched baked ochre geometric example",.81,(.539,.353,.206))[0]
    if view=="scrape":
        box(c,"Photo only smooth scraping contact plane",-91.,91.,-115.1,-59.2,-2.,B_LOW-.00024*1000.-.02,3.,CL)
    if view=="use":
        WREN.shell(c,"Photo only H082 empty authentic litter basin",WREN.body_data(),CL)
        o=sc.objects[HEAD];bpy.context.view_layer.update()
        for k in range(-4,5):
            x=h_xy(12.42*k,LIP_Y)[0]
            # The assembled bowl truly receives the moving flat edge, no props attached to model.
            a=o.matrix_world@Vector((x/1000.,-.08903,B_LOW/1000.))
            q=cast(sc.objects["Photo only H082 empty authentic litter basin"],(a.x*1000.,a.y*1000.,18.2),(0.,0.,-1.),12.4)
            if q is None or abs(a.z*1000.-q[2]-SCRAPE_T)>.035:
                raise ValueError("real low scoop edge no longer matches actual photo basin floor")
        g=np.random.default_rng(830851)
        for j in range(93):
            x=g.uniform(-86.,137.);y=g.uniform(-196.,-155.);z=1.28
            ellipsoid(c,"Photo only loose pellet basin "+str(j),x,y,WREN.FLOOR+z,z*g.uniform(.74,1.13),GR,
                      (g.uniform(.81,1.5),g.uniform(.81,1.52),g.uniform(.68,1.18)))
    if view=="sift":
        for i,(x,y) in enumerate((SLOTS[1],SLOTS[4],SLOTS[8],SLOTS[10],SLOTS[13],SLOTS[16])):
            X,Y,Z=hg(x,y,1.)
            ellipsoid(c,"Photo only large retained test-size bead "+str(i),X,Y,Z+43.61+5.48,6.31,DR,(1.06,.97,1.))
            for j in range(3):
                ellipsoid(c,"Photo only fine sized falling grain "+str(i)+" "+str(j),X+.56*j,Y-.49*j,Z+43.61-7.8-8.7*j,1.56,GR)
        for j,(x,y) in enumerate(((3.2,-54.1),(-39.85,12.4),(25.6,-20.81),(40.8,-52.32))):
            ellipsoid(c,"Photo only already sorted grain in foreground "+str(j),x,y,1.59,1.59,GR,(1.,1.16,1.))
    if view=="hanging":
        wood=mat("Photo only walnut wall skin",.72,(.242,.181,.125))[0]
        peg=mat("Photo only warm brushed cylindrical store peg",.504,(.407,.301,.173),.44)[0]
        box(c,"Photo only continuous vertical dry storage wall",-276.3,276.3,0.,458.9,7.26,28.51,3.,wood,lambda x,z,y:(x,y,z))
        geom(c,"Photo only true cylindrical support within hanging eye",
             *blank(circle(0.,PEG_Z,PEG_R,64),flat(-49.72),flat(8.61)),peg,lambda x,z,y:(x,y,z))
        geom(c,"Photo only pegged fastener safe round end",
             *blank(circle(0.,PEG_Z,5.78,64),flat(-51.02),flat(-49.32)),peg,lambda x,z,y:(x,y,z))
CAM={
 "hero":((.232,-.278,.232),(0.,.054,.034),.363,.86),
 "slots":((.105,-.157,.244),(0.,-.029,.019),.200,.89),
 "scrape":((.11,-.215,.072),(.0,-.075,.011),.182,.69),
 "sift":((.153,-.101,.156),(0.,-.019,.041),.208,.86),
 "use":((.320,-.479,.488),(.006,-.087,.063),.469,.88),
 "hanging":((.179,-.299,.226),(0.,-.002,.166),.351,1.06),
 "profile":((.259,-.077,.091),(0.,.061,.034),.389,.69),
 "underside":((.164,-.272,.234),(0.,.055,.038),.367,.68)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • soft warm staged function",sc.collection);photo(c,sc,a.view)
    floor=mat("Photo only deep warm gray-green matte floor",.819,(.112,.133,.119))[0]
    box(c,"Photo only seamless continuous floor",-1596.,1596.,-1630.,1654.,-42.,-.19,8.7,floor)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,ratio=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.19
    sc.world=bpy.data.worlds.new("Photo only muted gentle room fill");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.483,.526,.482,1.);q.inputs["Strength"].default_value=.34
    rise=.13 if a.view=="hanging" else 0.
    for n,q,w,ws,hs,col,look in (
        ("Crisp low warm raking window",(-.271,-.293,.298),37.7,.187,.211,(1.,.886,.761),(0.,-.025,.029)),
        ("Narrow cool shape separation",(.244,-.113,.193),18.6,.103,.163,(.811,.904,1.),(.031,-.048,.029)),
        ("Gentle rear warm rim across ergonomic grip",(-.141,.238,.229),26.1,.101,.141,(1.,.874,.741),(0.,.066,.061)),
        ("Muted wall and dark aperture fixture fill",(.091,-.171,.441),18.3,.219,.198,(.941,.928,.856),(0.,.039,.045))):
        bpy.ops.object.light_add(type="AREA",location=(q[0],q[1],q[2]+rise));o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,(look[0],look[1],look[2]+rise))
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
