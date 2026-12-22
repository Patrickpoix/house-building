"""H081 • Serein, original freestanding replaceable sisal cat scratching post.
Research benchmarks concern the dedicated pet function, real wound sisal,
covered fiber ends, wide low base and a replaceable post, not copied styling.
This digital model is not a tested animal product or a stability rating.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded

ID="H081"
REFS=("https://www.scratchycats.com/spare-parts/regular-scratch-pole",
      "https://www.scratchycats.com/cat-scratching-posts/original-giant-cat-scratching-post",
      "https://www.trixie.de/en/cat/cat-trees-cat-furniture/scratching-mats-scratching-posts/scratching-post-1001435877-1001450601")
VIEWS=("hero","profile","weave","base","anchoring","core","exploded","room")
A0=-.809;TURN=104.25;PITCH=6.871
Z0=71.34;Z1=Z0+TURN*PITCH;A1=A0+math.tau*TURN
ROOT_IN=37.24;ROOT_OUT=37.00;B_WEIGHT=198.26;B_REBATE=198.87
ROOT_TOP=43.85;BASE_H=51.37;APEX=819.64
RI=41.79;RMAX=3.32;RDELTA=3.21
STEPS=88;CROSS=20
GAP=.479
SIDE=(A0-.101,A1+.108)
ROPE="Sisal_one_connected_104_turn_twisted_rope"
CORE="Sleeve_actual_replaceable_hollow_fiber_tube"
CAP="Top_rounded_quartersawn_ash_cap"
ROOT="Base_center_removable_blind_hub_bushing"
B_SHELL="Base_ash_frame_with_hollow_ballast_rebate"
B_PLATE="Base_separate_low_captive_cast_iron_ballast"
NOTCHES=("Sleeve_bottom_clamp_collared_open_rope_throat","Sleeve_top_clamp_collared_open_rope_throat")
FOOT_N=5

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","profile","weave","base","anchoring","core","exploded","room"),default="hero")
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

def geom(c,n,v,f,uv,m):
    return solid(n,v,f,uv,m,c,(0.,0.))
def block(c,n,x0,x1,y0,y1,z0,z1,r,m):
    return geom(c,n,*blank(rounded(x0,x1,y0,y1,r),flat(z0),flat(z1)),m)
def plan(r,a,kind):
    C=math.cos(a);S=math.sin(a)
    if kind=="pebble":
        t=max(0.,min(1.,(r-105.)/96.))
        return (r*C*(1.+t*.035*math.sin(3.*a))+t*5.3*S*S,
                .907*r*S*(1.+t*.027*math.cos(2.*a))+.093*(1.-t)*r*S)
    return r*C,r*S
def lathe(c,n,p,m,N=128,center=0.,gap=0.,kind="round",offset=(0.,0.),smooth=False):
    v=[];f=[];UV=[];d={}
    M=N+1 if gap else N;L=len(p)
    def j(a,z):
        w=tuple(round(float(t),9) for t in a)
        if w not in d:d[w]=len(v);v.append(w)
        return d[w]
    def face(t,uv):
        q=[];u=[]
        for a,z in zip(t,uv):
            if a not in q:q.append(a);u.append(z)
        if len(q)>2:f.append(tuple(q));UV.append(tuple(u))
    ring=[]
    for i in range(M):
        a=center+gap*.5+(math.tau-gap)*i/N
        ring.append([j((x+offset[0],y+offset[1],z),z) for r,z in p for x,y in (plan(r,a,kind),)])
    for i in range(N):
        k=(i+1)%M
        for s in range(L):
            t=(s+1)%L
            face((ring[i][s],ring[k][s],ring[k][t],ring[i][t]),
                 ((i/N,s/L),((i+1)/N,s/L),((i+1)/N,(s+1)/L),(i/N,(s+1)/L)))
    if gap:
        for i,j0 in ((0,False),(N,True)):
            t=list(range(L)) if j0 else list(range(L-1,-1,-1))
            xx=max(r for r,z in p);zz=p[-1][1];face(tuple(ring[i][q] for q in t),[(p[q][0]/xx,(p[q][1]-zz)*.061) for q in t])
    o=geom(c,n,v,f,UV,m)
    if smooth:
        for q in o.data.polygons:
            # Only mark curved side faces smooth; keep installed bearing faces flat.
            Q=[v[i] for i in q.vertices]
            q.use_smooth=bool(max(u[2] for u in Q)-min(u[2] for u in Q)>.18)
    return o
def tube_r(z):
    t=max(0.,min(1.,(z-Z0)/(Z1-Z0)))
    return 55.69-5.63*t+1.31*math.sin(math.pi*t)**2+.34*math.sin(2*math.pi*t)
def pole_z(t):
    return Z0+PITCH*t
def rz(t):
    z=pole_z(t);return (tube_r(z)+RDELTA,z)
def pcoord(a,r,z):
    return (r*math.cos(a),r*math.sin(a),z)
def route():
    raw=[]
    for i in range(22):
        u=i/22.;w=(1.-u)**2;z=Z0-15.43*w
        raw.append(pcoord(A0-.216*(1.-u),tube_r(z)+RDELTA-22.8*w,z))
    Q=int(STEPS*TURN)
    for k in range(Q+1):
        t=TURN*k/Q;r,z=rz(t)
        raw.append(pcoord(A0+math.tau*t,r,z))
    for i in range(1,23):
        u=i/22.;w=u*u;z=Z1+17.03*w
        raw.append(pcoord(A1+.231*u,tube_r(z)+RDELTA-19.7*w,z))
    return np.asarray(raw,dtype=np.float64)
def rope_mesh():
    P=route();T=np.empty_like(P);T[1:-1]=P[2:]-P[:-2];T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
    T/=np.linalg.norm(T,axis=1)[:,None]
    side=P.copy();side[:,2]=0.;side/=np.linalg.norm(side,axis=1)[:,None]
    side-=((side*T).sum(axis=1))[:,None]*T;side/=np.linalg.norm(side,axis=1)[:,None]
    B=np.cross(T,side)
    L=np.r_[0.,np.linalg.norm(P[1:]-P[:-1],axis=1).cumsum()]
    thetas=np.arange(CROSS)*math.tau/CROSS
    phase=math.tau*L[:,None]/23.74
    R=3.108+.153*np.sin(3.*thetas[None,:]-phase)+.037*np.sin(9.*thetas[None,:]-phase*3.82)
    D=R[:,:,None]*(side[:,None,:]*np.cos(thetas)[None,:,None]+B[:,None,:]*np.sin(thetas)[None,:,None])
    coords=(P[:,None,:]+D).reshape((-1,3)).tolist()
    F=[];uv=[]
    for i in range(len(P)-1):
        a=i*CROSS;b=(i+1)*CROSS
        u0=L[i]/83.;u1=L[i+1]/83.
        for j in range(CROSS):
            k=(j+1)%CROSS;F.append((a+j,a+k,b+k,b+j));uv.append(((u0,j/CROSS),(u0,(j+1)/CROSS),(u1,(j+1)/CROSS),(u1,j/CROSS)))
    F.extend((tuple(range(CROSS-1,-1,-1)),tuple(range(len(coords)-CROSS,len(coords)))))
    uv.extend((tuple((.5-.5*math.cos(t),.5+.5*math.sin(t)) for t in thetas[::-1]),tuple((.5+.5*math.cos(t),.5+.5*math.sin(t)) for t in thetas)))
    return coords,F,uv
def rope(c,m):
    o=geom(c,ROPE,*rope_mesh(),m)
    for p in o.data.polygons:p.use_smooth=(len(p.vertices)==4)
    o["turns"]=TURN;o["strand_definition"]="continuous twisted three-lobe rope surface with protected tucked ends"
    return o

def base(c,M):
    ash,coal,liner,soft,bronze,rope0,core0=M
    lathe(c,B_SHELL,((ROOT_IN,ROOT_TOP),(194.64,ROOT_TOP),(223.25,43.10),(231.56,39.52),(233.15,33.64),
          (233.35,19.01),(228.20,13.08),(220.49,11.15),(202.17,11.15),(B_REBATE,13.21),
          (B_REBATE,16.01),(ROOT_IN,16.01)),ash,160,kind="pebble",smooth=True)
    lathe(c,B_PLATE,((37.32,15.62),(196.79,15.62),(B_WEIGHT,14.97),(B_WEIGHT,8.49),(196.97,6.21),
          (37.32,6.21)),coal,160,kind="pebble")
    lathe(c,ROOT,((16.58,45.15),(44.75,45.15),(45.28,43.91),(ROOT_OUT,43.18),(ROOT_OUT,9.48),(35.89,8.13),
          (16.58,8.13)),coal,144,smooth=True)
    lathe(c,"Base_center_true_through_fastener_steel_spindle",((0.,9.11),(13.68,9.11),(15.13,11.03),
          (15.13,24.73),(16.28,24.73),(16.28,101.85),(14.45,103.01),(0.,103.01)),bronze,120,smooth=True)
    lathe(c,"Base_upper_independent_terracotta_rubber_gasket",((16.34,47.18),(46.46,47.18),
          (47.19,46.42),(47.19,44.91),(16.34,44.91)),soft,128,smooth=True)
    lathe(c,"Base_dark_flared_sleeve_seating_spreader",((16.42,BASE_H),(48.91,BASE_H),(52.61,50.42),
          (53.76,47.88),(52.27,46.93),(16.42,46.93)),liner,128,smooth=True)
    for i in range(FOOT_N):
        q=-.49+math.tau*i/FOOT_N
        x,y=plan(174.78,q,"pebble")
        lathe(c,"Base_low_nonscratch_cork_rubber_pad_"+str(i),((0.,0.),(16.49,0.),(17.68,.8),(17.71,5.58),
              (16.78,6.33),(0.,6.33)),soft,60,offset=(x,y),smooth=True)
    for i in range(3):
        q=-1.57+math.tau*i/3.
        x,y=plan(72.6,q,"round")
        # Countersunk screw is kept below the outer floor pad plane.
        lathe(c,"Base_small_independent_ballast_screw_"+str(i),((0.,5.88),(5.01,5.88),(5.16,6.21),
              (4.66,7.52),(2.97,8.06),(2.95,14.18),(0.,14.18)),bronze,44,offset=(x,y))
    # Upper underside contact surfaces primarily look like a dark inlaid ellipse, not tall furniture legs.
    lathe(c,"Base_accent_dark_terracotta_recess_ring",((54.38,44.02),(64.43,44.02),(65.32,43.71),
          (65.17,43.39),(54.38,43.39)),liner,144,smooth=True)
def sleeve(c,M):
    ash,coal,liner,soft,bronze,rope0,core0=M
    ring=[(tube_r(z),z) for z in np.linspace(Z0-.07,Z1+.29,47)]
    ring.extend([(RI,Z1+.29),(RI,Z0-.07)])
    lathe(c,CORE,ring,core0,144,smooth=True)
    ring0=((36.15,51.27),(53.1,51.27),(58.91,54.13),(58.97,64.71),(57.68,67.42),
           (50.35,67.98),(43.25,66.94),(36.15,63.41))
    ring1=((35.1,791.68),(47.39,791.68),(52.84,792.99),(55.73,796.39),(55.73,804.28),
           (53.9,807.23),(49.87,808.14),(35.1,807.07))
    lathe(c,NOTCHES[0],ring0,liner,128,center=SIDE[0],gap=GAP,smooth=True)
    lathe(c,NOTCHES[1],ring1,liner,128,center=SIDE[1],gap=GAP,smooth=True)
    lathe(c,"Sleeve_lower_round_bushing_through_fit",((16.46,71.65),(40.93,71.65),(41.54,70.81),
          (41.54,59.91),(40.65,57.98),(16.46,57.98)),coal,112,smooth=True)
    lathe(c,"Sleeve_upper_inner_receiver_ring",((14.25,804.01),(34.77,804.01),(35.26,800.96),
          (35.26,782.14),(34.32,781.38),(14.25,781.38)),coal,112,smooth=True)
    lathe(c,"Sleeve_inner_low_spacer_ring",((17.68,104.13),(41.59,104.13),(41.59,97.4),(17.68,97.4)),soft,112,smooth=True)
    lathe(c,"Sleeve_inner_upper_spacer_ring",((17.68,775.44),(41.59,775.44),(41.59,767.27),(17.68,767.27)),soft,112,smooth=True)
    lathe(c,"Sleeve_light_hollow_inner_structural_tube",((16.49,781.65),(17.51,781.65),(17.51,68.71),
          (16.49,68.71)),coal,120,smooth=True)
    for j,(A,Z) in enumerate(((A0-.192,56.4),(A1+.153,804.2))):
        a=math.cos(A);b=math.sin(A);x=a*(36.22 if j==0 else 33.97);y=b*(36.22 if j==0 else 33.97)
        lathe(c,"Sleeve_tucked_rope_clamp_pin_"+str(j),((0.,Z-3.48),(2.75,Z-3.48),(3.41,Z-2.68),
              (3.41,Z+2.07),(2.48,Z+3.38),(0.,Z+3.38)),bronze,44,offset=(x,y),smooth=True)
    rope(c,rope0)
def top(c,M):
    ash,coal,liner,soft,bronze,rope0,core0=M
    lathe(c,CAP,((0.,APEX),(38.52,APEX),(50.43,818.35),(54.71,814.45),(56.46,809.67),
          (55.13,806.91),(54.51,806.91),(54.17,809.05),(50.36,810.35),(15.24,810.35),(15.24,804.61),(0.,804.61)),ash,144,smooth=True)
    lathe(c,"Top_hidden_steel_captive_cap_receiver",((8.14,809.11),(14.16,809.11),(14.16,792.47),
          (8.14,792.47)),bronze,96,smooth=True)
    lathe(c,"Top_under_cap_terracotta_retainer_seat",((14.32,806.52),(34.88,806.52),(34.88,805.02),
          (14.32,805.02)),soft,112,smooth=True)
    for i, (r1,r2,z) in enumerate(((6.23,7.17,819.61),(12.65,13.15,819.59))):
        lathe(c,"Top_separate_flush_moss_concentric_inlay_"+str(i),((r1,z+.13),(r2,z+.13),
              (r2,z-.07),(r1,z-.07)),liner,116)
def pbr(N,i):
    a=np.random.default_rng(811393+i*419)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    q=lattice(a,9,N);r=lattice(a,43,N);s=lattice(a,124,N);t=lattice(a,241,N)
    if i==0:
        P=43.*X+.91*q+.21*r+.16*np.sin(2*np.pi*Y)
        d=.088*np.sin(2*np.pi*P)+.043*np.sin(4*np.pi*P)+.051*s+.024*t
        base=np.asarray((.627,.461,.316))
    elif i==1:
        P=47.*Y-5.0*X+.166*q+.272*r
        d=.129*np.sin(2*np.pi*P)+.052*np.cos(4*np.pi*P)+.045*s+.037*t
        base=np.asarray((.652,.496,.323))
    else:
        d=.035*q+.026*r+.064*s+.033*t;base=np.asarray((.365,.269,.187))
    G=d*.26;dy,dx=np.gradient(G);norm=np.sqrt(1.+(dx*5.5)**2+(dy*5.5)**2)
    normal=np.stack((.5-2.75*dx/norm,.5+2.75*dy/norm,.5+.5/norm),axis=-1)
    rgb=base[None,None,:]*(.99+d[:,:,None])
    return [np.clip(v,0.,1.).astype(np.float32) for v in (rgb,normal)]
def mapped(out,n,p,c,i):
    m,b=mat(n,p,c);T0=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for k,a in zip(("BaseColor","Normal"),pbr(1024,i)):
            f=Path(t)/("H081_"+str(i)+"_"+k+".png");png(f,a)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H081 Serein "+str(i)+" "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T0.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T0.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T0.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.63
    T0.links.new(nd[1].outputs["Color"],q.inputs["Color"]);T0.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    ash=mapped(out,"H081 warm dry-finished quarter ash base",.465,(.627,.461,.316),0)
    coal=mat("H081 cast slate-charcoal enclosed ballast",.552,(.119,.137,.126),.29)[0]
    liner=mat("H081 deep muted clay-green matte retainer",.573,(.204,.275,.221),.15)[0]
    soft=mat("H081 nonscratch warm brown soft gasket",.72,(.134,.092,.066),.04)[0]
    bronze=mat("H081 low-reflection dark bronze mounting hardware",.441,(.42,.285,.162),.66)[0]
    fiber=mapped(out,"H081 raw toasted straw cable-laid sisal",.744,(.652,.496,.323),1)
    core=mapped(out,"H081 dark recycled pressed core paper fiber",.693,(.365,.269,.187),2)
    return ash,coal,liner,soft,bronze,fiber,core
def product(c,M):
    base(collection("01 • Broad low weighted layered ash foundation with five soft feet",c),M)
    sleeve(collection("02 • Replaceable hollow working sleeve with real protected continuous sisal",c),M)
    top(collection("03 • Rounded removable ash slip cover and hidden receiver",c),M)



EXPECTED=31
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H081 Serein • replaceable real wound sisal post",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original editable static cat scratching post; replaceable sisal on protected ends and real low broad weighted base. Not a manufactured performance rating."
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








def inspect_geometry(ray):
    down=(0.,0.,-1.);up=(0.,0.,1.)
    def axial(n,p,d,z,t=.023,L=44.):
        w=ray(n,p,d,L)
        if w is None:raise ValueError(n+" actual vertical surface absent")
        close(w[2],z,t,n+" physical vertical fit")
        return w
    def radial(n,A,z,maxd=62.,r=88.):
        q=ray(n,pcoord(A,r,z),(-math.cos(A),-math.sin(A),0.),maxd)
        return None if q is None else math.hypot(*q[:2])
    thick=[];valley=[]
    for t in np.linspace(5.192,TURN-6.168,28):
        z=pole_z(t);A=A0+math.tau*t
        b=radial(ROPE,A,z)
        if b is None or not 5.72<b-tube_r(z)<6.78:
            raise ValueError("actual outer wound fiber absent at "+str(t))
        a=radial(CORE,A,z)
        if a is None:raise ValueError("actual support tube missing")
        close(a,tube_r(z),.051,"tube beneath cable-laid fiber")
        z0=z+.5*PITCH;j=radial(ROPE,A,z0)
        if j is not None and j-tube_r(z0)>.18:
            raise ValueError("blocked pitch valley or adjacent turn intersection")
        thick.append(b-a);valley.append(t)
    if ray(CORE,(.13,.11,Z1+8.69),down,Z1-Z0+17.33) is not None:
        raise ValueError("removable sleeve has no genuine full open core")
    for i,(z,a,r) in enumerate(((59.82,SIDE[0],58.94),(800.1,SIDE[1],55.73))):
        n=NOTCHES[i]
        if radial(n,a,z) is not None:
            raise ValueError("fiber ends do not pass through a genuine sheltered rope aperture")
        C=radial(n,a+.609,z)
        if C is None:raise ValueError("machined rope throat no longer has collar wall")
        close(C,r,.054,"actual collar against open throat")
    P=route()
    for r in (P[4],P[-5]):
        a=math.atan2(r[1],r[0]);R=math.hypot(*r[:2]);x=radial(ROPE,a,r[2],16.3,R+10.38)
        if x is None or not R+.21<x<R+6.62:raise ValueError("one tucked end absent on actual mesh")
    axial(B_SHELL,(174.61,.21,49.82),down,ROOT_TOP)
    axial(B_SHELL,(209.19,.27,2.29),up,11.15)
    axial(B_PLATE,(171.63,.16,-4.89),up,6.21)
    axial(B_PLATE,(171.63,.16,19.54),down,15.62)
    axial(CAP,(.42,.26,825.1),down,APEX)
    for i in range(FOOT_N):
        a=-.49+math.tau*i/FOOT_N;x,y=plan(174.78,a,"pebble")
        axial("Base_low_nonscratch_cork_rubber_pad_"+str(i),(x+.26,y+.17,-4.83),up,0.)
    return {"wrap_turns":TURN,"true_rope_thickness_outside_core_mm":list(map(lambda x:round(x,5),(min(thick),max(thick)))),
            "open_pitch_sections_and_sheltered_tucked_ends":[len(valley),2],"hollow_removable_core":True}
def layout():
    q=[plan(174.78,-.49+math.tau*i/FOOT_N,"pebble") for i in range(FOOT_N)]
    v=[]
    for i,(x,y) in enumerate(q):
        s,t=q[(i+1)%len(q)];v.append(abs(x*t-y*s)/math.hypot(s-x,t-y))
    # Certified geometric center projection only, not a load, strength or anti-tip certification.
    a=np.linspace(0.,math.pi,321)
    A=np.hypot(PITCH*(1.-a/(2.*math.pi)),2.*(tube_r(Z1)+RDELTA)*np.sin(a*.5))
    body_gap=float(min(A)-2.*(3.108+.153+.037))
    if min(v)<117. or B_REBATE-B_WEIGHT<.54 or ROOT_IN-ROOT_OUT<.20 or body_gap<.18:
        raise ValueError("modeled geometry or centered support footprint drifted")
    return {"bounded_clean_clearance_between_wound_turns_mm":round(body_gap,5),
            "foundation_foot_pad_polygon_contains_pole":True,"pole_to_nearest_foot_polygon_side_mm":round(min(v),5),
            "ballast_radial_fit_mm":round(B_REBATE-B_WEIGHT,5),"hub_radial_fit_mm":round(ROOT_IN-ROOT_OUT,5),
            "overall_height_mm":APEX,"no_loaded_stability_rating":True}
def verify(label):
    sc=bpy.context.scene;O={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in sc.objects):
        raise ValueError("asset-only independent parts: "+str(len(O)))
    V=[]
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
            if n in (CORE,B_SHELL,B_PLATE) and len(b.verts)-len(b.edges)+len(b.faces)!=0:
                raise ValueError(n+" true circular through cavity not intact")
            if n==ROPE and len(b.verts)-len(b.edges)+len(b.faces)!=2:
                raise ValueError("one physically closed continuous rope required")
            V.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":V,"real_geometry":inspect_geometry(lambda n,p,d,L:cast(O[n],p,d,L)),
            "layout":layout(),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H081 Serein")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six original packed material images expected")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary container expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("GLB pack must remain asset-only with six embedded original images")
    print("H081 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.656,-1.37,.934),(0.,0.,.393),.958,1.26),
 "profile":((.18,-1.50,.612),(0.,0.,.397),.947,1.22),
 "weave":((.22,-.29,.519),(.007,-.052,.452),.118,1.03),
 "base":((.515,-.72,.405),(0.,-.014,.061),.598,.82),
 "anchoring":((.204,.174,.855),(.032,.031,.797),.179,.97),
 "core":((.72,-1.38,.959),(.168,.003,.403),1.126,1.17),
 "exploded":((.656,-1.472,1.072),(.056,.002,.431),1.11,1.25),
 "room":((.783,-1.58,1.113),(.06,.019,.409),1.167,1.1)}
def pose(sc,view):
    if view=="anchoring":
        for o in sc.objects:
            if o.name.startswith("Top_"):o.location=(.075,-.004,.055)
    if view=="core":
        for o in sc.objects:
            if o.name.startswith(("Sleeve_", "Sisal_")) and o.name!="Sleeve_light_hollow_inner_structural_tube":
                o.location=(.312,.011,.057)
            if o.name.startswith("Top_"):o.location=(.312,.011,.119)
    if view=="exploded":
        for o in sc.objects:
            n=o.name
            if n.startswith("Top_"):o.location=(-.18,.019,.055)
            elif n==NOTCHES[1]:o.location=(.175,.029,.021)
            elif n==NOTCHES[0]:o.location=(-.162,.038,.111)
            elif n==ROPE:o.location=(.194,.030,.059)
            elif n==B_PLATE:o.location=(-.137,-.077,.069)
def room(c):
    pi=mat("Photo only cordovan smoked plaster",.814,(.149,.127,.109))[0]
    oak=mat("Photo only dark honey wood floor riser",.684,(.272,.183,.121))[0]
    wall=mat("Photo only warm gray wall",.876,(.174,.167,.147))[0]
    block(c,"Photo only full-height muted plaster wall",-1950.,2230.,379.,427.,-.08,2050.,4.2,wall)
    block(c,"Photo only low recessed warm wood baseboard",-1960.,2236.,358.,380.,3.31,83.51,3.85,oak)
    block(c,"Photo only dark left architectural shadow panel",-1940.,-423.,333.,381.,112.1,2070.,4.4,pi)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • low-contrast warm home backdrop",sc.collection)
    if a.view=="room":room(c)
    floor=mat("Photo only smoky warm pine-gray table or floor",.833,(.113,.135,.119))[0]
    block(c,"Photo only seamless continuous floor",-2750.,2750.,-2620.,2679.,-45.,-.24,12.3,floor)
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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.12 if a.view in ("weave","anchoring") else -1.15
    sc.world=bpy.data.worlds.new("Photo only soft shaded contemporary room");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.513,.532,.488,1.);q.inputs["Strength"].default_value=.33
    for n,q,w,ws,hs,col,look in (
        ("Texture-raking tall warm indirect window",(-.597,-.48,.86),121.3,.286,.653,(1.,.885,.746),(0.,-.012,.38)),
        ("Soft cool rim and separate side of wooden foundation",(.635,-.229,.71),83.7,.376,.587,(.815,.908,1.),(.048,-.018,.371)),
        ("Quiet copper warmth along rear of real wrap",(-.207,.445,.714),48.5,.275,.492,(1.,.884,.759),(0.,-.025,.437)),
        ("Pale focused rim and fixture fill",(.107,-.258,.388),12.8,.244,.229,(.948,.919,.842),(0.,-.02,.143))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
