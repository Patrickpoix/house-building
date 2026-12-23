"""H091 • Mallowstone, an original variable-aperture rolling pet treat ball.
Two true hollow shells, real bayonet neck, keyed external rotary skirting and
axially sandwiched three-bore metering disk. Grains in the photography are
separate geometric reference props, not export contents. Not a capacity,
feeding recommendation, safety or performance claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H091"
REFS=("https://www.trixie.de/en/dog/toys/intelligence-activity-toys/snack-ball-1001435579-1001452961",
      "https://www.petmate.com/products/ourpets-3-iq-treat-ball",
      "https://www.petsafe.com/gb/p/busy-buddy-twist-n-treat/BB-TNT-L-11/")
VIEWS=("hero","roll","small","wide","refill","gate","latch","base")
EXPECTED=77
CZ=55.89;R=53.21
UPPER="Upper_smoke_amber_true_hollow_rolling_dome"
LOWER="Lower_sage_overmold_true_hollow_hemisphere"
GATE="Dial_true_three_calibrated_axial_metering_bores"
TOP="Upper_crown_stationary_outlet_guard_plate"
BOTTOM="Upper_crown_stationary_underside_true_feed_port"
AXLE="Upper_crown_fixed_ungrooved_center_stem"
NECK="Upper_actual_smoke_bayonet_sleeve"
BC=(12.08,-math.pi*.5)
OUT_R=(2.84,4.29,6.03)
OUT_POS=(0.,-12.08)
SEAT=-120.
TRAVEL=-31.5
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","roll","small","wide","refill","gate","latch","base"),default="hero")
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
def mesh(c,n,V,F,m,uv=None,smooth=False):
    # Native build stores explicitly positively oriented faces even on
    # separate connected needles and on the thinnest portal and guide parts.
    U=faces_to_uv(V,F) if uv is None else uv
    Q,U=outward(n,V,F,U)
    me=bpy.data.meshes.new(n+" / mm authored editable")
    me.from_pydata([tuple(float(t)*.001 for t in p) for p in V],[],Q);me.update()
    L=me.uv_layers.new(name="UVMap")
    for p,W in zip(me.polygons,U,strict=True):
        for i,w in zip(p.loop_indices,W,strict=True):L.data[i].uv=w
        p.use_smooth=bool(smooth and len(p.vertices)==4)
    o=bpy.data.objects.new(n,me);c.objects.link(o);me.materials.append(m)
    return o
def ins(c,n,data,m,fn=None):
    V,F,U=data
    return mesh(c,n,V if fn is None else [fn(*p) for p in V],F,m,U)
def bx(c,n,x0,x1,y0,y1,a,b,r,m):
    r=min(.482*(x1-x0),.482*(y1-y0),r)
    return ins(c,n,blank(rounded(x0,x1,y0,y1,r),flat(a),flat(b)),m)
def rz(c,n,x,y,a,b,r,d,m,N=48):
    return ins(c,n,annulus(x,y,r,d,a,b,n=N) if d else blank(circle(x,y,r,N),flat(a),flat(b)),m)

def angle(a):
    return math.radians(a)
def ar(a,b,N):
    return np.linspace(angle(a),angle(b),N,endpoint=False)
def xyz(r,t,z):return (float(r*math.cos(t)),float(r*math.sin(t)),float(z))
def spin(c,n,Q,m,N=140):
    V=[];F=[];U=[];A=[]
    for r,z in Q:
        q=[]
        for t in range(N if r>0. else 1):
            f=t*math.tau/N;q.append(len(V));V.append(xyz(r,f,z))
        A.append(q)
    pairs=list(zip(A,A[1:]))
    if len(A[0])>1 and len(A[-1])>1:pairs.append((A[-1],A[0]))
    for i,(a,b) in enumerate(pairs):
        for j in range(N):
            k=(j+1)%N
            if len(a)==1:f=(a[0],b[k],b[j])
            elif len(b)==1:f=(a[j],a[k],b[0])
            else:f=(a[j],a[k],b[k],b[j])
            F.append(f)
            if len(f)==3:U.append(tuple((.5+V[z][0]/114.,.5+V[z][1]/114.) for z in f))
            else:U.append(((j/N,i/(len(pairs)-1.)),((j+1)/N,i/(len(pairs)-1.)),
                           ((j+1)/N,(i+1)/(len(pairs)-1.)),(j/N,(i+1)/(len(pairs)-1.))))
    return mesh(c,n,V,F,m,U,smooth=True)
def slab_sector(c,n,P,a,b,m,N=38):
    lo,hi,r0,r1=P
    q=ar(lo,hi,N).tolist()+[angle(hi)]
    V=[xyz(r,t,z) for z in (a,b) for t in q for r in (r0,r1)]
    N=len(q);S=N*2;F=[]
    for i in range(N-1):
        j=2*i
        F.extend(((j,j+2,j+3,j+1),(S+j,S+j+1,S+j+3,S+j+2),
                  (j+1,j+3,S+j+3,S+j+1),(j,S+j,S+j+2,j+2)))
    F.extend(((0,1,S+1,S),(S-2,2*S-2,2*S-1,S-1)))
    return mesh(c,n,V,F,m,smooth=False)
def shape(r,z):
    return math.sqrt(max(0.,r*r-(z-CZ)**2))
def upper_shell(c,m):
    # Fixed crown trim is open only at the north pole; true lower open seam.
    A=[(shape(R,z),z) for z in np.linspace(CZ+.88,CZ+44.94,37)]
    B=[(shape(R-2.75,z),z) for z in np.linspace(CZ+43.10,CZ+.89,36)]
    Q=A+[(27.94,101.04),(26.61,101.26),(25.96,100.98),(25.55,99.6),
         (25.25,99.05)]+B+[(50.67,56.69),(51.39,56.66),(52.76,56.69)]
    return spin(c,UPPER,Q,m,180)
def lower_shell(c,m):
    A=[(shape(R,z),z) for z in np.linspace(56.0,4.84,48)]
    B=[(shape(R-3.14,z),z) for z in np.linspace(7.65,55.84,44)]
    Q=[(0.,3.13),(6.82,3.13),(11.51,3.81)]+A[::-1]+[(53.11,56.12),(52.78,56.44),
       (51.26,56.35),(50.45,55.52)]+B[::-1]+[(7.02,6.79),(0.,6.69)]
    return spin(c,LOWER,Q,m,180)
def rough_tread(c,n,s,m):
    # Treads carry silicone color but sit into the shell physically.
    Z=(8.12,9.6,13.16,19.17,26.65,35.17,42.45,49.06,50.19);W=(.25,4.2,7.35,9.6,10.1,9.9,8.3,4.18,.28)
    V=[];F=[];Q=18
    for z,w in zip(Z,W):
        A=angle(s+.85*math.sin((z-23.)/23.))
        for i in range(Q):
            q=i*math.tau/Q;d=shape(R,z)+.49+1.29*math.sin(q)
            V.append(xyz(d,A+angle(w*math.cos(q)),z))
    for j in range(len(Z)-1):
        p=(j+1)*Q;k=j*Q
        for i in range(Q):
            b=(i+1)%Q; F.append((k+i,k+b,p+b,p+i))
    F.extend((tuple(range(Q-1,-1,-1)),tuple((len(Z)-1)*Q+i for i in range(Q))))
    return mesh(c,n,V,F,m,smooth=True)

def plate(c,n,rad,hub,lo,hi,holes,m,phase=0.):
    V=[];F=[];A={};edge={}
    def v(x,y,z):
        q=(round(float(x),8),round(float(y),8),round(float(z),8))
        if q not in A:A[q]=len(V);V.append(q)
        return A[q]
    def connect(a,b):
        for i in range(len(a)):
            j=(i+1)%len(a);F.append((a[i],a[j],b[j],b[i]))
    for s,d in enumerate(holes):
        t0=-90.+120.*s;a=t0-60.;b=t0+60.
        P=[xyz(rad,t,0.)[:2] for t in ar(a,b,42)]+[xyz(r,angle(b),0.)[:2] for r in np.linspace(rad,hub,18,endpoint=False)]+\
          [xyz(hub,t,0.)[:2] for t in ar(b,a,42)]+[xyz(r,angle(a),0.)[:2] for r in np.linspace(hub,rad,18,endpoint=False)]
        Qx,Qy=xyz(BC[0],angle(t0),0.)[:2]
        def pos(P,z):
            u,w=P;t=angle(phase)
            return v(u*math.cos(t)-w*math.sin(t),u*math.sin(t)+w*math.cos(t),z)
        T=[pos(a,lo) for a in P];B=[pos(a,hi) for a in P]
        for i,(u,w) in enumerate(P):
            if abs(math.hypot(u,w)-rad)<1.e-7 or abs(math.hypot(u,w)-hub)<1.e-7:
                edge[(u,w)] = T[i],B[i]
        if d:
            C=[(Qx+d*math.cos(math.atan2(y-Qy,x-Qx)),Qy+d*math.sin(math.atan2(y-Qy,x-Qx))) for x,y in P]
            D=[pos(q,lo) for q in C];E=[pos(q,hi) for q in C]
            connect(T,D);connect(D,E);connect(E,B)
        else:
            u=pos((Qx,Qy),lo);w=pos((Qx,Qy),hi)
            for j in range(len(P)):
                q=(j+1)%len(P);F.extend(((T[j],T[q],u),(B[q],B[j],w)))
    # The two physical radial walls are through edges, no overlapping disks.
    for rr in (rad,hub):
        P=sorted({(T,B) for (x,y),(T,B) in edge.items() if abs(math.hypot(x,y)-rr)<1.e-7},
                 key=lambda p:math.atan2(V[p[0]][1],V[p[0]][0]))
        if len(P)!=126:raise ValueError("actual plate circular weld boundary not joined")
        connect([a for a,b in P],[b for a,b in P])
    return mesh(c,n,V,F,m,smooth=False)
def crown(c,M):
    sage,amber,clay,oat,smoked,brass,soft=M
    spin(c,"Upper_crown_fixed_amber_well_lip_true_center",
         ((24.07,97.56),(25.74,98.34),(25.62,99.84),(25.18,100.38),(24.93,100.71),(23.71,100.43),
          (22.04,100.15),(21.23,100.06),(21.4,98.21)),smoked)
    plate(c,BOTTOM,22.71,2.66,98.81,100.69,(6.59,0.,0.),smoked)
    plate(c,TOP,20.27,2.23,103.63,105.94,(6.53,0.,0.),oat)
    plate(c,GATE,21.06,2.59,101.26,103.15,OUT_R,clay,SEAT)
    rz(c,AXLE,0.,0.,98.19,106.12,2.19,0.,brass,60)
    rz(c,"Upper_crown_independent_axial_head_countersunk",0.,0.,105.92,106.99,3.76,0.,brass,66)
    # Three supports outside the moving disk's orbit; the gate does not rely
    # on impossible thin bridge faces crossing the chosen outlet.
    for j in range(3):
        a=28.+120.*j;t=angle(a)
        x,y,_=xyz(19.18,t,0.)
        rz(c,"Upper_crown_stationary_overarm_support_"+str(j),x,y,103.33,105.40,1.34,0.,smoked,30)
        slab_sector(c,"Upper_crown_fixed_overarm_clip_"+str(j),(a-4.46,a+4.46,18.38,20.63),104.96,105.91,smoked,N=16)
    spin(c,"Dial_active_outer_quiet_matte_knurled_adjuster_ring",
         ((21.22,102.02),(23.29,101.77),(24.91,102.19),(25.24,103.63),(25.28,106.07),(24.91,107.27),
          (24.22,107.99),(22.34,107.88),(21.46,107.41),(21.47,105.62),(21.74,104.56),(21.28,102.83)),clay)
    for j in range(3):
        t=angle(-29.+120.*j+SEAT)
        a,b,_=xyz(20.94,t,0.)
        slab_sector(c,"Dial_active_spider_drives_metering_disc_"+str(j),
                   (-29.+120.*j+SEAT-4.5,-29.+120.*j+SEAT+4.5,19.91,23.96),101.38,102.31,clay,N=16)
    for n in range(30):
        a=12.*n
        slab_sector(c,"Dial_active_soft_low_raised_index_ridge_"+str(n),
                    (a-1.82,a+1.82,24.93,25.36),103.71,106.24,soft,N=6)
    for j in range(3):
        t=-90.+j*120.+SEAT
        for i in range(j+1):
            q=angle(t+(i-(j*.5))*4.9)
            x,y,_=xyz(22.86,q,0.)
            rz(c,"Dial_active_raised_size_indicator_dot_"+str(j)+"_"+str(i),x,y,107.68,108.22,.60,0.,oat,N=24)
    slab_sector(c,"Upper_crown_fixed_setting_pointer_inlay",(-92.43,-87.57,19.05,20.11),105.81,106.19,brass,N=13)
def bayonet(c,M):
    sage,amber,clay,oat,smoked,brass,soft=M
    spin(c,NECK,((47.14,49.33),(48.15,49.16),(48.62,49.95),(48.66,54.6),(49.03,55.17),(50.13,55.77),
                 (51.3,55.94),(51.2,56.94),(48.77,56.89),(47.59,55.88),(47.14,54.79)),smoked,150)
    for j in range(3):
        a=-12.0+j*120.
        slab_sector(c,"Upper_bayonet_real_male_capture_lug_"+str(j),(a-4.3,a+4.3,48.10,49.62),51.26,52.29,smoked,N=19)
        slab_sector(c,"Lower_bayonet_real_female_undercut_keeper_"+str(j),(a-18.3,a+12.71,48.88,50.54),52.86,53.73,sage,N=28)
        slab_sector(c,"Lower_bayonet_positive_rotation_end_stop_"+str(j),(a+4.79,a+8.59,49.05,50.56),51.17,53.49,clay,N=16)
    spin(c,"Lower_bayonet_separate_quiet_shell_seat_gasket",
         ((50.78,54.59),(51.54,54.39),(52.11,54.76),(52.26,55.62),(51.93,56.04),(51.14,55.94),(50.88,55.29)),soft,168)
def housing(c,M):
    sage,amber,clay,oat,smoked,brass,soft=M
    lower_shell(c,sage);upper_shell(c,amber)
    for j in range(6):rough_tread(c,"Lower_independent_cinnamon_soft_touch_roll_tread_"+str(j),60.*j+8.47,clay)
    spin(c,"Lower_soft_rolled_flat_foot_biscuit_halo",
         ((5.73,3.08),(6.96,2.78),(9.82,2.74),(11.44,3.09),(11.58,3.70),(10.51,3.89),(7.81,3.82),(6.24,3.62)),soft,130)
    spin(c,"Lower_equatorial_matte_warm_copper_body_seam",
         ((51.9,53.64),(52.83,53.57),(53.35,53.96),(53.41,54.97),(53.14,55.49),(52.78,55.43),(52.32,54.9)),brass,162)
    for j in range(3):
        a=60.+j*120.
        slab_sector(c,"Lower_cavity_rounded_short_grain_lifter_"+str(j),(a-3.97,a+3.97,35.53,40.92),24.48,27.03,sage,N=18)
def product(c,M):
    housing(collection("01 • Dusty sage, cinnamon roll ribs and amber through shell",c),M)
    bayonet(collection("02 • True refill bayonet and padded shell seat",c),M)
    crown(collection("03 • Actual independent three-position metering crown",c),M)
def pbr(N,k):
    rng=np.random.default_rng(90342+k*13843);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,10,N);b=lattice(rng,45,N);c=lattice(rng,133,N);d=lattice(rng,209,N)
    P=math.tau*((149.+25*k)*X+.041*b+.034*a)
    W=math.tau*((153.-9*k)*Y+.035*b+.021*a)
    S=np.cos(P)*(.65+.35*np.cos(W))+.81*np.cos(W)
    G=.021*S+.041*a+.043*b+.029*c+.027*d
    C=((.280,.387,.315),(.597,.348,.235),(.595,.501,.366))[k]
    H=G*.191;dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.17)**2+(dy*5.17)**2)
    rgb=np.asarray(C)[None,None,:]*(.963+G[:,:,None])
    nm=np.stack((.5-2.585*dx/z,.5+2.585*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H091_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H091 Mallowstone "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.435
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    sage=mapped(out,"H091 matte dusk sage molded quiet rolling hemisphere",.648,(.280,.387,.315),0)
    amber,q=mat("H091 translucent honey amber thick solid wall",.224,(.687,.443,.233))
    q.inputs["Transmission Weight"].default_value=.83
    q.inputs["IOR"].default_value=1.486
    clay=mapped(out,"H091 warm muted cinnamon gum roll grip and control",.727,(.597,.348,.235),1)
    oat=mapped(out,"H091 biscuit warm fine cloudy metering guard",.551,(.595,.501,.366),2)
    smoked=mat("H091 low sheen graphite amber crown and keeper shell",.574,(.162,.222,.173),.031)[0]
    brass=mat("H091 muted copper satin detail and spindle",.479,(.421,.267,.136),.66)[0]
    soft=mat("H091 soft quiet almond smoke molded elastomer detents",.728,(.286,.262,.189),.009)[0]
    return sage,amber,clay,oat,smoked,brass,soft
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H091 Mallowstone • variable aperture rolling treat ball",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original amber and sage rolling captive ball, three-size selector plate and real refill bayonet. No demonstration grains exported."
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












def rot2(x,y,a):
    return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
def evidence(W,ray):
    def r(n,p,v,L=30.):
        q=ray(n,p,v,L)
        return np.asarray(q) if q is not None else None
    W0=W[GATE];disk_low,disk_high=W0[:,2].min(),W0[:,2].max()
    c0=disk_low-W[BOTTOM][:,2].max();c1=W[TOP][:,2].min()-disk_high
    if not .54<c0<.60 or not .455<c1<.51:
        raise ValueError("actual rotary plate is detached or clips a fixed face")
    A=W[AXLE];con=np.linalg.norm(A[:,:2],axis=1).max()
    g0=np.linalg.norm(W0[:,:2],axis=1).min()-con
    if not .34<g0<.45:raise ValueError("real small coaxially captured dial axle seat lost")
    M=[];checks=[]
    for s,req in enumerate(OUT_R):
        d=angle(-120.*s-SEAT);F=[]
        for a in np.arange(12)*math.tau/12:
            u,v=math.cos(a),math.sin(a)
            l,h=0.,7.03
            for _ in range(19):
                x=(l+h)*.5;p=(OUT_POS[0]+x*u,OUT_POS[1]+x*v)
                o=rot2(*p,-d)
                hit=r(GATE,(*o,97.23),(0.,0.,1.),13.2)
                if hit is None:l=x
                else:h=x
            F.append((l+h)*.5)
            for n in (TOP,BOTTOM):
                if r(n,(OUT_POS[0]+(req+.09)*u,OUT_POS[1]+(req+.09)*v,96.7),(0.,0.,1.),13.4) is not None:
                    raise ValueError("stationary feed port constrains true selectable clearance")
        if not min(F)>.978*req or not max(F)<1.002*req or min(F)<2.8:
            raise ValueError("real selected port size calibration wrong: "+str(F))
        M.append(round(float(2.*min(F)),6))
        res=[]
        for D in (4.96,7.93,11.6):
            pred=D<2*min(F)-.20
            got=all(r(GATE,(*rot2(OUT_POS[0]+D*.5*math.cos(x),OUT_POS[1]+D*.5*math.sin(x),-d),97.23),
                   (0.,0.,1.),13.) is None for x in np.arange(24)*math.tau/24)
            if pred!=got:raise ValueError("circular grain witness disagrees with actual gate")
            res.append(got)
        checks.append(res)
    S=[]
    for j in range(3):
        q=-12.+120.*j;t=angle(q)
        x,y,_=xyz(49.36,t,0.);m0="Upper_bayonet_real_male_capture_lug_"+str(j)
        k="Lower_bayonet_real_female_undercut_keeper_"+str(j)
        U=r(m0,(x,y,57.),(0.,0.,-1.),9.);V=r(k,(x,y,57.),(0.,0.,-1.),9.)
        if U is None or V is None:raise ValueError("native refill lid does not capture three real lugs")
        h=W[k][:,2].min()-U[2];S.append(float(h))
        if not .542<h<.597:raise ValueError("actual lug-running gap too tight or outside keeper slot")
        o=r(LOWER,(0.,0.,51.85),(math.cos(t),math.sin(t),0.),57.)
        if o is None or not .185<np.linalg.norm(o[:2])-np.linalg.norm(W[m0][:,:2],axis=1).max()<.4:
            raise ValueError("bayonet lug crosses hollow lower wall while turning")
        for z in np.linspace(-3.95,3.95,13):
            p=xyz(49.36,angle(q+TRAVEL+z),57.)
            if any(r("Lower_bayonet_real_female_undercut_keeper_"+str(i),p,(0.,0.,-1.),9.) is not None for i in range(3)):
                raise ValueError("turned refill lug still trapped in keeper")
        p=xyz(49.43,angle(q+6.44),56.)
        if r("Lower_bayonet_positive_rotation_end_stop_"+str(j),p,(0.,0.,-1.),6.) is None:
            raise ValueError("true positive rotation stops missing")
    gap=W[UPPER][:,2].min()-W[LOWER][:,2].max()
    if not .19<gap<.28:raise ValueError("upper and lower refill seam solids must not pass through one another")
    return {"three_measured_through_material_slot_diameters_mm":M,
            "circular_sample_pellet_mm":[4.96,7.93,11.6],"projected_pass_matrix_by_dial_size":checks,
            "independent_axial_rotor_clearance_mm":[round(float(c0),6),round(float(c1),6)],
            "actual_axle_radial_clearance_mm":round(float(g0),6),
            "three_native_bayonet_capture_clearances_mm":[round(x,6) for x in S],
            "true_release_angle_degrees":TRAVEL,"real_hollow_shell_seam_gap_mm":round(float(gap),6)}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("asset only independent meshes: "+str(len(O)))
    R=[];W={}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True);area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, minface={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if n in (GATE,TOP,BOTTOM,UPPER,LOWER,NECK) and E!={GATE:-6,TOP:-2,BOTTOM:-2,UPPER:0,LOWER:2,NECK:0}[n]:
                raise ValueError("true selective and refill pathways lost "+n+" "+str(E))
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"motion_and_measured_gates":evidence(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H091 Mallowstone")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed original PBR maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("six embedded images and actual asset-only parts")
        vals=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in g.get("materials",()) if "honey amber" in m.get("name","")]
        if len(vals)!=1 or not .82<vals[0]<.84:raise ValueError("amber solid optical material lost in GLB")
    print("H091 QA "+json.dumps(R),flush=True)

ROLL=math.radians(120.0)
CAM={
 "hero":((.184,-.233,.233),(.0,.0,.056),.161,.98),
 "roll":((.139,-.217,.120),(.014,-.031,.049),.186,.88),
 "small":((.044,-.145,.213),(.0,-.007,.104),.076,.94),
 "wide":((.044,-.145,.213),(.0,-.007,.104),.076,.94),
 "refill":((.223,-.221,.248),(.054,.0,.069),.265,.95),
 "gate":((.088,-.111,.217),(.002,.0,.102),.082,.94),
 "latch":((.119,-.168,.186),(.008,-.018,.066),.142,.91),
 "base":((.126,-.173,-.104),(.002,.001,.040),.179,.98)}
def RZ(t):
    return Matrix.Rotation(angle(t),4,"Z")
def translate(x,y,z):
    return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def grade(v):
    return {"small":0,"wide":2,"roll":2,"gate":2}.get(v,1)
def roll_xyz(p):
    x,y,z=p;a=math.cos(ROLL);b=math.sin(ROLL)
    return (x,a*y-b*(z-CZ),CZ+b*y+a*(z-CZ))
def pose(sc,v):
    for o in sc.objects:
        if o.type!="MESH":continue
        n=o.name;M=Matrix.Identity(4)
        if n.startswith("Dial_"):M=RZ(-120.*grade(v)-SEAT)
        if v in ("refill","latch") and n.startswith(("Dial_","Upper_")):
            q=(108.,3.56,22.5) if v=="refill" else (8.2,1.43,16.81)
            M=translate(*q)@RZ(TRAVEL)@M
        if v=="roll":M=translate(0.,0.,CZ)@Matrix.Rotation(ROLL,4,"X")@translate(0.,0.,-CZ)@M
        if v=="gate" and n in (TOP,"Upper_crown_independent_axial_head_countersunk","Upper_crown_fixed_setting_pointer_inlay"):
            o.hide_render=True
        o.matrix_world=M@o.matrix_world
def nugget(c,n,p,Rx,m,rng):
    N=18;J=12;V=[];F=[];P=np.asarray(p,dtype=float)
    A=rng.uniform(0.,math.tau);B=rng.uniform(.78,1.17);C=rng.uniform(.68,.92)
    for k in range(J+1):
        w=k*math.pi/J
        for j in range(N if 0<k<J else 1):
            t=math.tau*j/N
            f=1.+.081*math.sin(4*t+1.4*w+A)*math.sin(w)
            Q=np.array((B*Rx*f*math.sin(w)*math.cos(t),Rx*f*math.sin(w)*math.sin(t),C*Rx*math.cos(w)))
            V.append(tuple(P+Q))
    for j in range(N):
        h=(j+1)%N;F.append((0,1+j,1+h));e=1+(J-2)*N;F.append((len(V)-1,e+h,e+j))
    for k in range(J-2):
        for j in range(N):
            h=(j+1)%N;f=1+k*N;g=f+N
            F.append((f+j,g+j,g+h,f+h))
    return mesh(c,n,V,F,m,smooth=True)
def pieces(c,v,z):
    rng=np.random.default_rng(914617)
    shade=(mat("Photo only warm baked cinnamon tiny sample chips",.842,(.390,.190,.084))[0],
           mat("Photo only warm honey even geometric sample grains",.82,(.429,.271,.123))[0])
    if v=="roll":
        B=[]
        for h in (109.6,117.06):
            B.append((*roll_xyz((0.,OUT_POS[1],h)),2.76))
        for i in range(9):
            x=1.36+float(rng.uniform(-1.,1.))*12.42;y=-62.5-i*6.31+rng.uniform(-4.21,4.21)
            R=rng.uniform(2.23,3.03);B.append((x,y,z+R*.886,R))
    elif v=="refill":
        B=[]
        for i in range(15):
            u=rng.uniform(-math.pi,math.pi);r=rng.uniform(5.,34.);R=rng.uniform(2.19,3.01)
            x=r*math.cos(u);y=r*math.sin(u)
            Z=CZ-math.sqrt((53.21-3.14)**2-r*r)+R*.91
            B.append((x,y,Z,R))
    else:return
    for i,(x,y,z0,R) in enumerate(B):
        nugget(c,"Photo only separate geometric sample biscuit "+str(i),(x,y,z0),R,shade[i%2],rng)
def photo(sc,c,v):
    d=mat("Photo only understated moss charcoal tabletop warm still life",.894,(.118,.139,.108))[0]
    W=min((o.matrix_world@p.co).z for o in sc.objects if o.type=="MESH" and not o.hide_render for p in o.data.vertices)
    f=float(W)*1000.-.12
    pieces(c,v,f)
    a,b=(170.,184.) if v=="base" else (f-21.,f)
    bx(c,"Photo only continuous charcoal warm photographic sweep",-1110.,1120.,-1250.,1260.,a,b,33.71,d)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(sc,collection("Photo only • warm desktop and real pellet aperture witness",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.24
    sc.world=bpy.data.worlds.new("Photo only shaded warm diffuse room ceiling");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.526,.488,.436,1.);q.inputs["Strength"].default_value=.345
    p,t,z,r=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    L=((- .172,-.165,.218),(.154,.031,.173),(.031,.201,.207),(.019,-.153,.179))
    K=((- .020,-.014,.044),(.015,-.006,.077),(.025,.001,.071),(.018,-.021,.045))
    if a.view=="base":
        L=tuple((x,y,-z) for x,y,z in L);K=tuple((x,y,.023) for x,y,z in K)
    for i,(n,P,W,H,col) in enumerate((
        ("slant pale broad window on warm smoke-molded surface",21.8,.152,.201,(1.,.896,.774)),
        ("small cool rim on physical handling indents",12.6,.069,.113,(.814,.920,1.)),
        ("amber separating soft collar from black interior",13.4,.125,.147,(1.,.921,.804)),
        ("muted warm secondary fill on metering and refill detent",5.45,.176,.197,(.962,.939,.864)))):
        bpy.ops.object.light_add(type="AREA",location=L[i]);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=P;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=col;aim(o,K[i])
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
