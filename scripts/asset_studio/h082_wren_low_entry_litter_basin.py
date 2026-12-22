"""H082 • Wren original low-entry open-top litter basin and removable scatter rim.
Primary real goods demonstrate high back, low entry and clip-off rim. This is an
original illustrative molded product asset, not a health, access or performance
claim. The clean mineral litter in illustrative photos is not in the exports.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded

ID="H082"
REFS=("https://www.savic.be/products/aseo-open-cat-litter-tray-with-high-back",
      "https://modkat.com/products/modkat-tray-starter-kit",
      "https://www.richellusa.com/cat-products/paw-trax-rimmed-cat-litter-pan/")
VIEWS=("hero","use","profile","entry","latch","release","cleaning","underside")
X=237.4;Y=300.28;CORNER=49.3
BASIN="Basin_true_seamless_deep_low_threshold_wall"
GUARD="Guard_detachable_three_high_sides_and_low_front_inward_roll"
FLOOR=11.32;FILL=50.35
REL=21.5
SS=(175.4, -166.6)
LATCH_Y=(-124.3,111.7)
KEEPX0=242.42;KEEPX1=248.84
FLEX_X=249.7;HOOK_X=244.37;ROOTZ=6.62;TOP_HOOK=-14.43
KEEP_HOLE=(-22.08,-13.39)
PAD_NAMES=("Guard_compressible_rear_rim_seat_0","Guard_compressible_rear_rim_seat_1",
 "Guard_compressible_lower_rim_seat_0","Guard_compressible_lower_rim_seat_1",
 "Guard_compressible_front_rim_seat_0","Guard_compressible_front_rim_seat_1")

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","use","profile","entry","latch","release","cleaning","underside"),default="hero")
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
def box(c,n,x0,x1,y0,y1,a,b,r,m):
    return geom(c,n,*blank(rounded(x0,x1,y0,y1,r),flat(a),flat(b)),m)
def fit(x):
    t=max(0.,min(1.,x))
    return t*t*(3-2*t)
def entry(x,y):
    return (1.-fit((abs(x)-98.)/63.5))*fit((-y-Y*.759)/(Y*.241))
def B(x,y):
    rear=fit((y+Y)/(2.*Y));g=entry(x,y)
    return (135.4+38.52*rear)*(1.-g)+(72.86+.48*(x/98.)**2)*g
def H(x,y):
    g=entry(x,y);rear=fit((y+Y)/(2.*Y))
    return (42.1+69.2*rear+11.32*rear*rear)*(1.-g)+9.12*g
def plan():
    X0=X-CORNER;Y0=Y-CORNER;P=[]
    def seg(x,y,u,v,n):
        P.extend((x+(u-x)*k/n,y+(v-y)*k/n) for k in range(n))
    def arc(x,y,a):
        P.extend((x+CORNER*math.cos(math.radians(a+k*90/18)),
                  y+CORNER*math.sin(math.radians(a+k*90/18))) for k in range(18))
    seg(-X0,-Y,X0,-Y,62);arc(X0,-Y0,-90)
    seg(X,-Y0,X,Y0,62);arc(X0,Y0,0)
    seg(X0,Y,-X0,Y,62);arc(-X0,Y0,90)
    seg(-X,Y0,-X,-Y0,62);arc(-X0,-Y0,180)
    return P
def body_data():
    return ((199.58,254.55,0.,5.05),(206.31,261.96,0.,5.05),(213.27,267.45,0.,6.82),
            (219.3,273.46,0.,12.24),(224.18,277.74,0.,24.1),(231.51,289.1,.54,3.92),
            (236.2,300.1,1.,-15.82),(239.94,303.74,1.,-7.05),(241.62,305.42,1.,-3.67),
            (241.46,305.30,1.,-.89),(240.,303.84,1.,.12),(236.93,300.60,1.,.43),
            (230.8,294.76,1.,.11),(229.46,293.18,1.,-2.46),(231.19,294.83,1.,-7.2),
            (232.83,296.82,1.,-15.57),(227.55,285.34,.54,3.76),
            (220.84,273.42,0.,25.82),(214.64,267.77,0.,15.81),(205.94,258.43,0.,FLOOR))
def rim_data():
    return ((245.61,309.22,0.,-10.26),(247.67,311.4,0.,-8.12),(247.96,311.83,0.,-5.81),
            (247.37,311.13,0.,2.71),(244.92,308.56,.42,0.),(242.15,305.58,.86,0.),
            (240.36,304.07,1.,-1.74),(237.9,301.63,1.,0.),(226.82,290.69,1.,-.29),
            (224.20,288.04,1.,-1.88),(224.56,288.31,1.,-4.25),
            (228.41,292.11,.81,0.),(236.27,299.93,.40,0.),(241.23,305.06,0.,3.31),
            (242.37,306.31,0.,-8.18),(243.96,307.82,0.,-10.26))
def shell(c,n,profiles,m,guard=False):
    Q=plan();N=len(Q);V=[];F=[];UV=[]
    K=len(profiles)
    def face(q,u):
        F.append(tuple(q));UV.append(tuple(u))
    for w,h,t,d in profiles:
        for x,y in Q:
            z=(B(x,y)+t*H(x,y)+d) if guard else (t*B(x,y)+d)
            V.append((w*x/X,h*y/Y,z))
    for i in range(K if guard else K-1):
        j=(i+1)%K
        for k in range(N):
            l=(k+1)%N;face((i*N+l,i*N+k,j*N+k,j*N+l),((k/N,i/K),((k+1)/N,i/K),((k+1)/N,(i+1)/K),(k/N,(i+1)/K)))
    if not guard:
        for i,up in ((0,False),(K-1,True)):
            L=len(V);V.append((0.,0.,profiles[i][-1]))
            for k in range(N):
                a=i*N+k;b=i*N+(k+1)%N
                q=(L,a,b) if up else (L,b,a)
                face(q,[(V[j][0]/(2*X)+.5,V[j][1]/(2*Y)+.5) for j in q])
    o=geom(c,n,V,F,UV,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o
def stz(s,y):
    return B(X*s,y)
def latch_name(k,s,word):
    return ("Guard_" if word.startswith(("Flex","Lever")) else "Basin_")+"Clip_"+str(k)+("_L_" if s<0 else "_R_")+word
def keeper(c,n,s,y,z,m):
    # Actual annular frame in vertical y,z. It opens fully through the solid.
    A=rounded(y-17.2,y+17.2,z-28.09,z-8.16,1.58)
    B0=rounded(y-11.68,y+11.68,z+KEEP_HOLE[0],z+KEEP_HOLE[1],1.18)
    N=len(A);F=[];UV=[]
    V=[(s*x,u,v) for x in (KEEPX0,KEEPX1) for P in (A,B0) for u,v in P]
    def face(*q):
        F.append(q);UV.append(tuple((V[j][1]/31.+.5,V[j][2]/23.) for j in q))
    for i in range(N):
        j=(i+1)%N
        face(i,j,N+j,N+i);face(2*N+j,2*N+i,3*N+i,3*N+j)
        face(j,i,2*N+i,2*N+j);face(N+i,N+j,3*N+j,3*N+i)
    return geom(c,n,V,F,UV,m)
FLEX=((244.21,9.2),(250.18,9.2),(252.47,6.8),(252.23,-4.2),(252.31,-10.5),(253.12,-21.1),
      (254.62,-30.5),(253.76,-35.7),(250.27,-36.81),(246.55,-34.16),(248.00,-26.02),(248.69,-22.42),
      (244.37,-20.17),(244.37,-16.73),(245.5,TOP_HOOK),(248.7,TOP_HOOK),(249.09,-7.63),
      (248.95,1.72),(244.21,1.72))
def f_rot(p,a):
    x,z=p;dx=x-FLEX_X;dz=z-ROOTZ;t=math.radians(a)
    return (FLEX_X+dx*math.cos(t)-dz*math.sin(t),ROOTZ+dx*math.sin(t)+dz*math.cos(t))
def clips(c,m):
    clay,sand,dark,accent,liner=m
    for s in (-1,1):
        for k,y in enumerate(LATCH_Y):
            z=stz(s,y)
            keeper(c,latch_name(k,s,"Actual_through_window_keeper"),s,y,z,accent)
            x0,x1=sorted((s*231.8,s*243.16))
            box(c,latch_name(k,s,"Molded_solid_external_buttress"),x0,x1,y-16.73,y+16.73,z-26.51,z-16.96,1.04,clay)
            geom(c,latch_name(k,s,"Flex_real_cantilever_hook"),*blank(FLEX,flat(y-9.65),flat(y+9.65)),dark,
                 lambda x,Z,Y:(s*x,Y,z+Z))
            e,f=sorted((s*251.7,s*253.18))
            for l in range(3):
                box(c,latch_name(k,s,"Lever_stipple_rib_"+str(l)),e,f,y-6.55+l*5.4,y-4.05+l*5.4,z-32.4,z-29.68,.49,accent)


def pads(c,m):
    # Soft pads physically sit on the molded tray rim and support the removable guard.
    P=((0,1,164.1),(1,-1,164.1),(2,1,-172.3),(3,-1,-172.3),(4,-119.79,1),(5,119.79,1))
    for i,s,y in P:
        if i<4:
            x0,x1=sorted((s*230.87,s*245.09));y0,y1=y-6.43,y+6.43
            def base(x,Y):return B(s*X,Y*Y0_RING)+.239
        else:
            x0,x1=s-7.7,s+7.7;y0,y1=293.46,309.07
            def base(x,Y):return B(x,Y0_BACK)+.239
        R=rounded(x0,x1,y0,y1,1.7)
        def hi(x,y):return base(x,y)+6.12
        geom(c,PAD_NAMES[i],*blank(R,base,hi),m)
Y0_RING=Y/300.60;Y0_BACK=Y
def products(c,M):
    clay,sand,dark,accent,soft=M
    ca=collection("01 • Uninterrupted low access litter basin, external keepers and nonscratch feet",c)
    cg=collection("02 • Detachable high back scatter guard with inward return",c)
    cl=collection("03 • Independent guarded cantilever clips and contact detail",c)
    shell(ca,BASIN,body_data(),clay)
    shell(cg,GUARD,rim_data(),sand,True)
    clips(cl,M)
    pads(cg,soft)
    for j in range(9):
        x=-80.8+20.2*j;z=B(x,-Y)+H(x,-Y)
        box(cg,"Guard_front_low_threshold_round_grip_rib_"+str(j),x-3.16,x+3.16,-300.12,-292.38,z-.29,z+.73,1.21,accent)
    for i,(x,y) in enumerate(((-165.2,-211.8),(165.2,-211.8),(-165.2,211.8),(165.2,211.8))):
        box(ca,"Basin_independent_silicone_nonscratch_pedestal_"+str(i),x-23.28,x+23.28,y-18.6,y+18.6,0.,5.33,5.87,soft)
    for i,x in enumerate((-132.2,-51.29,51.29,132.2)):
        box(ca,"Basin_subfloor_molded_rib_"+str(i),x-2.63,x+2.63,-217.2,224.4,2.62,5.31,1.19,clay)
    for i in range(2):
        y=-124.59 if i==0 else 132.41
        box(ca,"Basin_cross_bed_reinforcement_slat_"+str(i),-170.39,170.39,y-2.52,y+2.52,2.93,5.31,1.17,clay)
def pbr(N,k):
    q=np.random.default_rng(829041+k*491);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(q,7,N);b=lattice(q,31,N);c=lattice(q,83,N);d=lattice(q,167,N)
    if k==0:
        T=.068*c+.043*d+.029*b+.012*a
        C=np.asarray((.338,.422,.356))
    elif k==1:
        T=.047*c+.016*d+.038*b+.033*a
        C=np.asarray((.633,.541,.407))
    else:
        T=.051*c+.048*d+.024*b+.017*a
        C=np.asarray((.419,.215,.151))
    yy,xx=np.gradient(T*.18)
    L=np.sqrt(1+(xx*4.51)**2+(yy*4.51)**2)
    norm=np.stack((.5-2.255*xx/L,.5+2.255*yy/L,.5+.5/L),axis=-1)
    rgba=C[None,None,:]*(.976+T[:,:,None])
    return [np.clip(x,0.,1.).astype(np.float32) for x in (rgba,norm)]
def mapped(out,n,p,c,k):
    m,b=mat(n,p,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for a,b0 in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(t)/("H082_"+str(k)+"_"+a+".png");png(f,b0)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H082 Wren "+str(k)+" "+a
            if a=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.63
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"]);T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    clay=mapped(out,"H082 fern-charcoal molded tray with fine matte stipple",.526,(.338,.422,.356),0)
    sand=mapped(out,"H082 warm biscuit satin molded removable border",.551,(.633,.541,.407),1)
    dark=mat("H082 graphite warm blue molded flex locks",.526,(.104,.137,.127),.02)[0]
    accent=mapped(out,"H082 toasted russet contrasting tactile grip",.570,(.419,.215,.151),2)
    soft=mat("H082 dense dark clay protective compression pad",.722,(.123,.099,.079),.015)[0]
    return clay,sand,dark,accent,soft


EXPECTED=51
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H082 Wren • low-entry removable-rim litter basin",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original dedicated low-access litter basin; removable scatter guard, real clip apertures and four floor pads. No photography props exported."
    products(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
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
    D=(0.,0.,-1.);U=(0.,0.,1.)
    def hit(n,p,d,k,v,t=.045,L=88.):
        q=ray(n,p,d,L)
        if q is None:raise ValueError(n+" actual target surface missing")
        close(q[k],v,t,n+" measured physical geometry")
        return q
    for x,y in ((.231,.27),(174.3,-211.44),(-174.55,209.17),(173.31,213.57),(-174.6,-209.83),(-26.45,-168.81)):
        hit(BASIN,(x,y,62.),D,2,FLOOR,.023)
        hit(BASIN,(x,y,-4.3),U,2,5.05,.019,16.5)
    sill=hit(GUARD,(8.14,-297.29,103.52),D,2,B(8.14,-Y)+H(8.14,-Y),.432,32.)[2]
    rear=hit(GUARD,(1.47,298.2,313.79),D,2,B(0.,Y)+H(0.,Y),.566,38.)[2]
    for x in (-93.3,-71.4,-45.2,-14.1,13.9,47.1,71.4,93.5):
        for n in (BASIN,GUARD):
            if ray(n,(x,-354.29,95.13),(0.,1.,0.),186.53) is not None:
                raise ValueError("real walk-in low front path obstructed")
    for x in (-180.,180.9):
        for n,z in ((BASIN,99.23),(GUARD,155.19)):
            if ray(n,(x,-354.29,z),(0.,1.,0.),91.4) is None:
                raise ValueError("physical upward side shoulder missing outside lowered entrance")
    clear=[]
    for z in (93.87,102.62,116.15):
        hits=[ray(GUARD,(0.,-300.21,z),(s,0.,0.),232.) for s in (-1,1)]
        if any(q is None for q in hits):raise ValueError("cannot measure real low access shoulder-to-shoulder")
        clear.append(hits[1][0]-hits[0][0])
    M=[]
    for s in (-1,1):
        for k,y in enumerate(LATCH_Y):
            z=stz(s,y);W=latch_name(k,s,"Actual_through_window_keeper");H0=latch_name(k,s,"Flex_real_cantilever_hook")
            d=(-s,0.,0.)
            if ray(W,(s*263.1,y+.254,z-18.51),d,35.5) is not None:raise ValueError(W+" receiver window not really open")
            hit(W,(s*263.1,y+.14,z-10.63),d,0,s*KEEPX1,.03,35.5)
            hit(W,(s*246.2,y+.17,z-17.91),U,2,z+KEEP_HOLE[1],.026,8.91)
            q=hit(H0,(s*238.32,y+.13,z-18.92),(s,0.,0.),0,s*HOOK_X,.038,23.5)
            nose=hit(H0,(s*246.87,y+.153,z-11.77),D,2,z+TOP_HOOK,.043,9.4)
            M.append((KEEPX1-abs(q[0]),z+KEEP_HOLE[1]-nose[2]))
    seat=[]
    for i,(s,y) in enumerate(((1,164.1),(-1,164.1),(1,-172.3),(-1,-172.3),(-119.79,1),(119.79,1))):
        if i<4:x=s*234.39;B0=B(s*X,y*Y0_RING)
        else:x=s;y=298.47;B0=B(x,Y)
        a=hit(PAD_NAMES[i],(x,y,B0-3.19),U,2,B0+.239,.031,8.33)[2]
        b=ray(BASIN,(x,y,B0+3.17),D,8.23)
        if b is None or abs(a-b[2])>.236:raise ValueError("removeable protective rim seat mechanically unsupported")
        seat.append(a-b[2])
    for i,(x,y) in enumerate(((-165.2,-211.8),(165.2,-211.8),(-165.2,211.8),(165.2,211.8))):
        hit("Basin_independent_silicone_nonscratch_pedestal_"+str(i),(x+.21,y+.24,-4.75),U,2,0.,.02,9.72)
    return {"continuous_non_drain_volume_film_floor_mm":FLOOR,"true_low_front_sill_mm":round(sill,5),
            "high_rear_mm":round(rear,5),"true_opening_width_near_front_plane_mm":[round(v,4) for v in clear],
            "four_hook_windows_radial_reach_mm":round(min(v for v,z in M),5),
            "actual_hook_vertical_free_play_mm":round(min(z for v,z in M),5),
            "six_pad_max_gap_or_compression_mm":round(max(map(abs,seat)),5)}
def release_intervals():
    Q=[f_rot(q,REL) for q in FLEX];K=KEEP_HOLE
    low=[x for x,z in Q if z<-8.16]
    for i,(a,b) in enumerate(Q):
        u,v=Q[(i+1)%len(Q)]
        if (b<-8.16<v) or (v<-8.16<b):low.append(a+(-8.16-b)*(u-a)/(v-b))
    result=min(low)-KEEPX1
    if result<4.1 or min(x for x,Z in Q)<242.:raise ValueError("max outward release cannot clear physical keeper")
    angles=[]
    for a in np.linspace(0.,REL,61):
        # Physical nose stays below the keeper's upper ledge until it is outside the locking plane.
        p=f_rot((245.5,TOP_HOOK),a);q=f_rot((244.37,-16.73),a)
        if p[0]<KEEPX1 and p[1]>KEEP_HOLE[1]+.04 or q[0]<KEEPX1 and q[1]>KEEP_HOLE[1]+.04:
            raise ValueError("release collides with upper capture shoulder")
        angles.append(float(a))
    return {"shield_joint_test_degrees":REL,"after_flex_angular_motion_real_catch_clear_mm":round(result,5),
            "certified_operating_behavior":False,"actual_pose_step_count":len(angles)}
def verify(label):
    sc=bpy.context.scene;O={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in sc.objects):
        raise ValueError("asset-only independent parts: "+str(len(O)))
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
            if (n==GUARD or "through_window_keeper" in n) and E!=0 or n==BASIN and E!=2:
                raise ValueError(n+" actual closed watertight floor or physically open window required")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"mechanical":inspection(lambda n,p,d,L:cast(O[n],p,d,L)),
            "release":release_intervals(),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H082 Wren")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six original packed surfaces missing")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("GLB independent items and six embedded image records required")
    print("H082 QA "+json.dumps(R),flush=True)


def sand_z(x,y):
    return FILL+2.32*math.sin(.013*x+.2)*math.cos(.012*y)-1.72*math.cos(.021*x+.016*y)+4.24*math.exp(-((x+48.)**2+(y-40.)**2)/19734.)
def sand_bed(c,m):
    P=plan();N=len(P);V=[];F=[];U=[]
    def face(q):
        F.append(tuple(q));U.append(tuple((V[j][0]/480+.5,V[j][1]/590+.5) for j in q))
    for k in range(14):
        for x,y in P:
            if k==0:V.append((x*202.14/X,y*252.91/Y,FLOOR+.11))
            else:
                d=k/13.;u=x*213.92/X*d;v=y*267.91/Y*d
                V.append((u,v,sand_z(u,v)))
    for i in range(1,13):
        for k in range(N):
            a=i*N+k;b=i*N+(k+1)%N;face((a,b,b+N,a+N))
    for k in range(N):
        j=(k+1)%N;face((j,k,13*N+k,13*N+j))
    for i,z,up in ((0,FLOOR+.11,False),(1,sand_z(0.,0.),True)):
        t=len(V);V.append((0.,0.,z))
        for k in range(N):
            a=i*N+k;b=i*N+(k+1)%N;face((t,b,a) if up else (t,a,b))
    geom(c,"Photo only continuous layer of clean illustrative litter",V,F,U,m)
def grains(c,m):
    records=[([],[],[]) for _ in m]
    g=np.random.default_rng(82093)
    for j in range(1620):
        x=g.uniform(-208.6,208.6);y=g.uniform(-261.4,261.4)
        if math.hypot(max(0.,abs(x)-164.),max(0.,abs(y)-221.))>42.:continue
        z=sand_z(x,y);k=int(g.integers(0,len(m)));V,F,U=records[k];q=len(V)
        T=g.uniform(0.,math.tau);r=g.uniform(.84,3.37);s=r*g.uniform(.49,.95)
        for k in (0,1):
            for j in range(6):
                a=j*math.tau/6.;R=r*(.97 if k==0 else .84)*g.uniform(.83,1.16)
                b=s*(1.02 if k==0 else .89)*g.uniform(.83,1.13)
                u=R*math.cos(a);v=b*math.sin(a)
                V.append((x+u*math.cos(T)-v*math.sin(T),y+u*math.sin(T)+v*math.cos(T),
                          z-.48 if k==0 else z+g.uniform(.4,1.87)))
        fl=[tuple(range(q+5,q-1,-1)),tuple(range(q+6,q+12))]
        fl += [tuple(q+l for l in (k,(k+1)%6,(k+1)%6+6,k+6)) for k in range(6)]
        F.extend(fl);U.extend([tuple((V[i][0]/470+.5,V[i][1]/560+.5) for i in z0) for z0 in fl])
    for i,(V,F,U) in enumerate(records):
        geom(c,"Photo only grain flecks assortment "+str(i),V,F,U,m[i])
def photo(c,view):
    if view!="use":return
    A=mat("Photo only clean muted bone-gray mineral litter bed",.89,(.362,.343,.294))[0]
    sand_bed(c,A)
    P=[mat("Photo only individual warm mineral grain "+str(i),.84,Q)[0] for i,Q in enumerate(
         ((.514,.472,.396),(.418,.393,.342),(.636,.584,.496),(.436,.398,.335),(.301,.295,.267)))]
    grains(c,P)
def pose(sc,view):
    if view in ("release","cleaning"):
        bpy.context.view_layer.update()
        if view=="release":
            move=Matrix.Translation(Vector((0.,0.,.0452)))
        else:
            R0=Matrix.Rotation(math.radians(-9.15),4,"X")
            low=min((R0@o.matrix_world@v.co).z for o in sc.objects if o.name.startswith("Guard_") for v in o.data.vertices)
            move=Matrix.Translation(Vector((.589,-.061,.00019-low)))@R0
        for o in sc.objects:
            if not o.name.startswith("Guard_"):continue
            n=o.name
            R=Matrix.Identity(4)
            if view=="release" and "Guard_Clip_" in n:
                k=int(n.split("_")[2]);s=-1 if n.split("_")[3]=="L" else 1;y=LATCH_Y[k]
                v=Vector((s*FLEX_X/1000.,y/1000.,(stz(s,y)+ROOTZ)/1000.))
                T=Matrix.Translation(v);R=T@Matrix.Rotation(-s*math.radians(REL),4,"Y")@T.inverted()
            o.matrix_world=move@R@o.matrix_world
    if view=="underside":
        M=Matrix.Translation(Vector((0.,0.,(B(0.,Y)+.43)/1000.)))@Matrix.Rotation(math.pi,4,"X")
        for o in sc.objects:
            if o.name.startswith("Guard_"):o.hide_render=True
            else:o.matrix_world=M@o.matrix_world
CAM={
 "hero":((.549,-.839,.647),(0.,-.007,.124),.900,.88),
 "use":((.308,-.539,.854),(0.,-.008,.103),.898,.97),
 "profile":((.584,-.439,.321),(0.,-.012,.134),.866,.77),
 "entry":((.082,-.53,.274),(0.,-.238,.099),.550,.72),
 "latch":((.438,-.398,.234),(.238,-.126,.121),.217,.84),
 "release":((.392,-.305,.281),(.249,-.126,.162),.250,.88),
 "cleaning":((.942,-1.006,.794),(.294,-.023,.109),1.338,.76),
 "underside":((.446,-.686,.649),(0.,0.,.077),.894,.81)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • clean warm studio",sc.collection);photo(c,a.view)
    floor=mat("Photo only subdued warm midnight moss gray matte floor",.82,(.116,.129,.117))[0]
    box(c,"Photo only continuous matte floor",-2738.,2740.,-2756.,2752.,-42.,-.22,9.4,floor)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,ratio=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.26
    sc.world=bpy.data.worlds.new("Photo only soft warm room shade");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.494,.53,.476,1.);q.inputs["Strength"].default_value=.31
    for n,q,w,ws,hs,col,look in (
        ("Large low warm window reveals matte shell seam",(-.473,-.581,.617),101.6,.398,.451,(1.,.892,.753),(0.,-.027,.109)),
        ("Cool raking light reveals muted contrast and catch",(.535,-.134,.377),49.1,.213,.321,(.81,.910,1.),(.119,-.071,.119)),
        ("Soft rear warm edge defines the tall scatter guard",(-.214,.502,.422),47.4,.271,.212,(1.,.891,.756),(.042,.031,.145)),
        ("Low neutral reflection in real intact basin",(.134,-.196,.705),27.8,.347,.269,(.916,.939,.881),(0.,-.051,.129))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
