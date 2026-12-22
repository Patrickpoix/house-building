"""H086 • Creekline, original home dog-walking leash.
Full route of durable flat woven tape, padded human wrist loop and a distinct
short traffic loop, true captive-axis swivel and translational thumb bolt.
Manufacturer photos establish function only; no strength or pet-fit rating.
Harness plate for the connection picture is scene footage only (not exported).
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h004_house_number import circle,annulus
from h009_city_stroller import pipe

ID="H086"
REFS=("https://ruffwear.com/products/front-range-lightweight-dog-leash",
      "https://ruffwear.com/products/roamer-lock-leash",
      "https://ruffwear.com/products/front-range-short-leash")
VIEWS=("hero","clip","opened","swivel","loop","attach","weave","back")
Y0=-104.22;Z0=7.78;X0=338.42
BAR_X=299.95;STRAP=22.30;WEB_T=2.59;R=52.11
X_LEFT=-162.94;X_RIGHT=201.38;X_HAND=-82.71;Z_STRAP=4.11;X_WEB_END=284.72
WEB="Web_continuous_full_length_herringbone_main_tape"
WRIST="Hand_continuous_closed_personal_wrist_loop"
TRAFFIC="Traffic_closed_close_control_auxiliary_hand_loop"
EYE="Terminal_real_closed_webbing_eye_with_crossbar"
FOLD="Terminal_actual_folded_round_crossbar_return_tape"
HEAD="Clip_rotating_open_curved_smooth_hook"
GATE="Clip_moving_translating_straight_thumb_bolt"
SLEEVE="Clip_rotating_true_axial_gate_guide_sleeve"
AXLE="Swivel_captive_rotor_stem_with_true_retainer_head"
BODY="Swivel_fixed_machined_stepped_bearing_shell"
TRACK="Clip_rotating_open_long_guide_track"
SPRING="Clip_rotating_true_closed_gate_compression_spring"
TRAVEL=11.61;NOSE=36.52
MOUTH=39.43;J_Y=8.15;W_R=2.47
H_Y=104.22;H_X=-153.65

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","clip","opened","swivel","loop","attach","weave","back"),default="hero")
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
def xybox(c,n,x0,x1,y0,y1,z0,z1,r,m,fn=None):
    return geom(c,n,*blank(rounded(x0,x1,y0,y1,r),flat(z0),flat(z1)),m,fn)
def ctr(c,n,x,y,a,b,ro,ri,m,fn=None,N=56):
    P=annulus(x,y,ro,ri,a,b,n=N) if ri else blank(circle(x,y,ro,N),flat(a),flat(b))
    return geom(c,n,*P,m,fn)
def fit(x):
    t=max(0.,min(1.,x));return t*t*(3.-2.*t)
def xyz(u,v,w):return (X0+float(u),Y0+float(v),Z0+float(w))
def sleeve_axis(y,z,u):return xyz(u,y,z)
def arr_route():
    Q=[]
    def line(a,b,n):
        for k in range(n):
            K=k/n;Q.append(tuple(i+(j-i)*K for i,j in zip(a,b)))
    line((X_WEB_END,Y0),(X_LEFT,Y0),109)
    for k in range(69):
        t=-math.pi*.5-math.pi*k/69.
        Q.append((X_LEFT+R*math.cos(t),-R+R*math.sin(t)))
    line((X_LEFT,0.),(X_RIGHT,0.),89)
    for k in range(69):
        t=-math.pi*.5+math.pi*k/69.
        Q.append((X_RIGHT+R*math.cos(t),R+R*math.sin(t)))
    line((X_RIGHT,2*R),(X_HAND,2*R),75);Q.append((X_HAND,2*R))
    return np.asarray([(x,y,Z_STRAP+.201*math.sin(i*.024)*fit(min(i,len(Q)-i)/32.)) for i,(x,y) in enumerate(Q)],dtype=float)
def loop_path(x,y,z,a,b,N=144):
    return np.asarray([(x+a*math.cos(t),y+b*math.sin(t),z+.7*math.sin(t)**2) for t in np.arange(N)*math.tau/N],dtype=float)
def loop_wrist():
    return loop_path(H_X,H_Y,5.92,69.17,43.15,164)
def loop_traffic():
    return loop_path(172.84,-145.12,4.95,54.87,31.56,138)
def end_path():
    Q=[]
    for i in range(18):
        t=i/18.;Q.append((262.+(BAR_X-262.)*t,Y0,Z0-3.79))
    for i in range(33):
        a=math.pi*i/32.
        Q.append((BAR_X+3.79*math.sin(a),Y0,Z0-3.79*math.cos(a)))
    for i in range(1,19):
        t=i/18.;Q.append((BAR_X+(262.6-BAR_X)*t,Y0,Z0+3.79-.32*t))
    return np.asarray(Q,dtype=float)
def widths(thin,half):
    q=min(1.08,thin*.28)
    W=half;D=thin*.5
    return ((-W+q,-D),(W-q,-D),(W-.31*q,-D+.31*q),(W,-D+q),(W,D-q),(W-.31*q,D-.31*q),
            (W-q,D),(-W+q,D),(-W+.31*q,D-.31*q),(-W,D-q),(-W,-D+q),(-W+.31*q,-D+.31*q))
def band(c,n,P,w,d,m,closed=False,guide=None):
    P=np.asarray(P,dtype=float);K=len(P)
    if closed:T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0)
    else:
        T=np.empty_like(P);T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2];T[1:-1]=P[2:]-P[:-2]
    T/=np.linalg.norm(T,axis=1)[:,None]
    S=np.tile(guide,(K,1)) if guide is not None else np.stack((-T[:,1],T[:,0],T[:,0]*0.),axis=-1)
    S-=((S*T).sum(axis=1))[:,None]*T;S/=np.linalg.norm(S,axis=1)[:,None]
    D0=np.cross(T,S);D0/=np.linalg.norm(D0,axis=1)[:,None]
    R0=np.asarray(widths(d,w/2.));N=len(R0)
    V=P[:,None,:]+S[:,None,:]*R0[None,:,0:1]+D0[:,None,:]*R0[None,:,1:2]
    V=V.reshape((-1,3)).tolist();F=[];UV=[]
    L=np.r_[0.,np.linalg.norm(np.diff(P,axis=0),axis=1).cumsum(),0.]
    L[-1]=L[-2]+np.linalg.norm(P[0]-P[-1])
    for i in range(K if closed else K-1):
        h=(i+1)%K
        for j in range(N):
            k=(j+1)%N
            F.append((i*N+j,i*N+k,h*N+k,h*N+j))
            UV.append(((L[i]/79.,j/N),(L[i]/79.,(j+1)/N),(L[i+1]/79.,(j+1)/N),(L[i+1]/79.,j/N)))
    if not closed:
        for i in (0,K-1):
            Q=tuple(i*N+j for j in range(N))
            if i==0:Q=Q[::-1]
            F.append(Q);UV.append(tuple((R0[j%N,0]/w+.5,R0[j%N,1]/d+.5) for j in Q))
    o=geom(c,n,V,F,UV,m)
    for q in o.data.polygons:q.use_smooth=bool(len(q.vertices)==4)
    return o
def wrist_pad():
    return np.asarray([(H_X+69.17*math.cos(t),H_Y+43.15*math.sin(t),5.88+.7*math.sin(t)**2)
                       for t in np.linspace(2.07,4.26,74)],dtype=float)


def axis_shell(c,n,P,m,N=96,gap=0.,center=0.):
    V=[];F=[];UV=[];D={}
    def point(i,r,x):
        a=center+gap*.5+i*(math.tau-gap)/N;p=tuple(round(q,8) for q in xyz(x,r*math.cos(a),r*math.sin(a)))
        if p not in D:D[p]=len(V);V.append(p)
        return D[p]
    K=len(P);S=N+1 if gap else N;Q=[[point(i,r,x) for r,x in P] for i in range(S)]
    for i in range(N):
        h=(i+1)%S
        for j in range(K):
            k=(j+1)%K;v=(Q[i][j],Q[h][j],Q[h][k],Q[i][k])
            f=[];tp=[]
            for x,uv in zip(v,((i/N,j/K),((i+1)/N,j/K),((i+1)/N,(j+1)/K),(i/N,(j+1)/K))):
                if x not in f:f.append(x);tp.append(uv)
            if len(f)>2:F.append(tuple(f));UV.append(tuple(tp))
    if gap:
        for i in (0,S-1):
            idx=list(range(K)) if i==0 else list(range(K-1,-1,-1))
            F.append(tuple(Q[i][j] for j in idx));UV.append(tuple((P[j][1]/24.,P[j][0]/9.) for j in idx))
    o=geom(c,n,V,F,UV,m)
    for p in o.data.polygons:p.use_smooth=bool(len(p.vertices)==4)
    return o
def frame(c,n,outer,inner,a,b,m,fn):
    O=rounded(*outer);I=rounded(*inner);V=[(x,y,z) for z in (a,b) for P in (O,I) for x,y in P]
    N=len(O);F=[];U=[]
    def face(*q):F.append(q);U.append(tuple((V[j][0]/47.,V[j][1]/20.) for j in q))
    for i in range(N):
        j=(i+1)%N
        face(i,j,N+j,N+i);face(2*N+j,2*N+i,3*N+i,3*N+j)
        face(j,i,2*N+i,2*N+j);face(N+i,N+j,3*N+j,3*N+i)
    return geom(c,n,V,F,U,m,fn)
def thread_patch(c,n,C,lines,m):
    V=[];F=[];U=[]
    for x,y,L,d,t,z in lines:
        v0=rounded(x-L/2.,x+L/2.,y-d/2.,y+d/2.,min(d*.34,L*.19))
        v,f,u=blank(v0,flat(z),flat(z+.382))
        s=len(V);S=math.sin(t);Q=math.cos(t)
        V.extend((C[0]+x+(a-x)*Q-(b-y)*S,C[1]+y+(a-x)*S+(b-y)*Q,c0) for a,b,c0 in v)
        F.extend(tuple(i+s for i in p) for p in f);U.extend(u)
    return geom(c,n,V,F,U,m)
def threads(c,M):
    moss,pad,accent,steel,bronze,soft,thread=M
    W=[]
    for z,y in ((12.19,-8.92),(12.19,8.92)):
        for i in range(12):W.append((i*2.55-14.11,y,1.8,.748,.0,z))
    for i in range(6):
        W.append((-12.0+4.8*i,-7.7+3.08*i,2.17,.72,.5,12.19))
    thread_patch(c,"Terminal_independent_box_bar_reinforced_stitches",(279.45,Y0),W,thread)
    Q=[(2.7*i-14.8,y,1.86,.634,.0,z) for y,z in ((-8.78,8.06),(8.78,8.06)) for i in range(12)]
    thread_patch(c,"Hand_perimeter_actual_copper_return_stitching",(X_HAND+1.23,H_Y),Q,accent)
    Q=[(2.08*i-9.75,y,1.68,.63,0.,8.39) for y in (-4.43,4.43) for i in range(10)]
    thread_patch(c,"Traffic_actual_boxbar_crosswise_reinforcement",(171.49,-109.17),Q,thread)
def textile(c,M):
    moss,pad,accent,steel,bronze,soft,thread=M
    band(c,WEB,arr_route(),STRAP,WEB_T,moss)
    band(c,WRIST,loop_wrist(),24.65,2.97,moss,True)
    band(c,TRAFFIC,loop_traffic(),16.78,2.34,moss,True)
    band(c,"Hand_contoured_heavy_soft_padded_wrist_sleeve",wrist_pad(),28.94,6.52,pad)
    band(c,FOLD,end_path(),STRAP,2.48,moss,False,(0.,1.,0.))
    xybox(c,"Hand_broad_understitch_synthetic_return_keeper",X_HAND-14.93,X_HAND+19.65,H_Y-11.06,H_Y+10.98,4.66,8.23,2.89,soft)
    xybox(c,"Traffic_low_stitched_return_anchor_patch",154.39,187.68,-116.48,-103.25,5.79,8.58,2.23,soft)
    xybox(c,"Terminal_reinforced_paired_return_heel_overlay",263.31,291.44,Y0-11.06,Y0+11.06,10.62,12.22,3.17,soft)
    threads(c,M)
def hardware(c,M):
    moss,pad,accent,steel,bronze,soft,thread=M
    O=rounded(299.95,324.35,Y0-16.22,Y0+16.22,6.78)
    # Rounded eye actually closed. Tube projection is constant-bore, not two ends nearly touching.
    N0=28;V=[];F=[];UV=[]
    for i,(x,y) in enumerate(O):
        a,b=O[i-1];d,e=O[(i+1)%len(O)];X=d-a;Y=e-b;L=math.hypot(X,Y)
        for j in range(N0):
            t=j*math.tau/N0
            V.append((x+Y/L*2.31*math.cos(t),y-X/L*2.31*math.cos(t),Z0+2.31*math.sin(t)))
    for i in range(len(O)):
        q=(i+1)%len(O)
        for j in range(N0):
            k=(j+1)%N0;F.append((i*N0+j,i*N0+k,q*N0+k,q*N0+j))
            UV.append(((i/len(O),j/N0),(i/len(O),(j+1)/N0),((i+1)/len(O),(j+1)/N0),((i+1)/len(O),j/N0)))
    geom(c,EYE,V,F,UV,bronze)
    axis_shell(c,BODY,((5.31,-11.4),(6.55,-11.4),(7.32,-10.1),(7.37,-.63),(6.78,.95),
          (3.65,.95),(3.65,-6.75),(5.31,-6.75)),bronze)
    axis_shell(c,"Swivel_fixed_captured_socket_rear_ear_connector",((4.27,-12.74),(6.10,-12.74),
          (6.57,-11.48),(5.43,-10.70),(4.27,-10.7)),bronze)
    axis_shell(c,AXLE,((0.,-10.91),(4.75,-10.91),(4.99,-10.0),(4.99,-7.33),
          (3.21,-7.33),(3.21,1.53),(5.56,1.53),(6.14,3.14),(6.05,9.63),(4.74,10.52),(0.,10.52)),steel,108)
    axis_shell(c,"Clip_rotating_shallow_low_friction_thrust_washer",((3.29,1.031),(6.29,1.031),
          (6.29,1.541),(3.29,1.541)),soft,88)
    L=((39.43,7.89),(41.34,6.79),(43.57,4.06),(45.39,.41),(44.3,-3.54),(41.16,-7.16),
       (36.01,-9.8),(28.18,-10.53),(20.57,-10.47),(13.01,-8.66),(9.31,-6.03),(7.96,-1.78),
       (8.82,2.38),(11.31,5.42),(14.77,7.47),(17.34,8.16))
    pipe(c,HEAD,[xyz(u,v,0.) for u,v in L],W_R,bronze,True,(0.,0.,1.))
    bore_sector(c,SLEEVE,((3.18,1.49),(3.92,1.49),(4.27,3.03),(4.27,19.55),(3.99,21.68),
          (2.04,21.68),(2.04,20.83),(3.18,20.68)),M[-2])
    ctr(c,GATE,J_Y,0.,12.66,NOSE,1.73,0.,steel,sleeve_axis)
    ctr(c,"Clip_moving_mushroom_nose_low_button_stem",23.26,J_Y,1.32,7.38,1.44,0.,steel,xyz,N=42)
    xybox(c,"Clip_moving_soft_thumb_paddle",19.87,26.96,J_Y-2.45,J_Y+2.45,7.22,9.18,1.82,accent,xyz)
    frame(c,TRACK,(8.83,25.89,J_Y-3.26,J_Y+3.26,1.66),(9.83,24.91,J_Y-1.95,J_Y+1.95,1.15),
          3.57,4.91,bronze,xyz)
    ctr(c,"Clip_rotating_inner_spring_low_stop_ring",J_Y,.04,1.55,2.17,3.14,2.15,bronze,sleeve_axis,N=58)
    ctr(c,"Clip_moving_internal_spring_drive_thrust_collar",J_Y,.0,20.31,20.61,3.025,1.69,steel,sleeve_axis,N=58)
    P=[xyz(2.36+17.66*t,J_Y+2.62*math.cos(math.tau*6.36*t),2.62*math.sin(math.tau*6.36*t))
       for t in np.linspace(0.,1.,125)]
    pipe(c,SPRING,P,.316,steel,False,(0.,0.,1.))
def bore_sector(c,n,P,m):
    # An actual long cut-open top guide slot, not a transparent painted stripe.
    S=112;gap=1.73;C=math.pi/2.;K=len(P)
    V=[xyz(x,J_Y+r*math.cos(a),r*math.sin(a)) for i in range(S+1) for a in (C+gap*.5+i*(math.tau-gap)/S,) for r,x in P]
    F=[];UV=[]
    def face(q):
        F.append(tuple(q));UV.append(tuple((V[k][0]/31.,V[k][2]/12.) for k in q))
    for i in range(S):
        for j in range(K):
            k=(j+1)%K;a=i*K;b=(i+1)*K
            face((a+j,b+j,b+k,a+k))
    face(tuple(range(K-1,-1,-1)));face(tuple(range(S*K,(S+1)*K)))
    return geom(c,n,V,F,UV,m)


def pbr(N,k):
    a=np.random.default_rng(861409+k*611)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    q=lattice(a,11,N);r=lattice(a,37,N);s=lattice(a,92,N);t=lattice(a,212,N)
    if k==0:
        wav=math.tau*(62*X+.78*np.abs(np.mod(12.*Y+.069*q,1.)-.5)+.034*r)
        Vp=math.tau*(171.*Y-.22*np.sin(28.*X)+.039*q)
        D=.051*np.cos(wav)+.057*np.cos(Vp)+.041*s+.034*t
        col=np.asarray((.307,.409,.329))
        banded=.36*np.exp(-(np.mod(Y-.477+.5,1.)-.5)**2/.000084)
        banded+=.19*np.exp(-(np.mod(Y-.651+.5,1.)-.5)**2/.000029)
        col=col[None,None,:]+np.asarray((.24,.101,.015))[None,None,:]*banded[:,:,None]
    else:
        D=.096*q+.055*r+.039*s+.033*t+.029*np.cos(math.tau*(89*X+.079*q))
        col=np.asarray((.557,.341,.218))[None,None,:]
    H=D*.233;dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.7)**2+(dy*5.7)**2)
    rgb=col*(.974+D[:,:,None]);normal=np.stack((.5-2.85*dx/z,.5+2.85*dy/z,.5+.5/z),axis=-1)
    return [np.clip(w,0.,1.).astype(np.float32) for w in (rgb,normal)]
def mapped(out,n,r,base,k):
    m,b=mat(n,r,base);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for c,w in zip(("BaseColor","Normal"),pbr(1024,k)):
            path=Path(t)/("H086_"+str(k)+"_"+c+".png");png(path,w)
            im=bpy.data.images.load(str(path),check_existing=False);im.name="H086 Creekline "+str(k)+" "+c
            if c=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+path.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.59
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"]);T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    moss=mapped(out,"H086 shaded pine herringbone web with quiet clay edge yarn",.718,(.307,.409,.329),0)
    pad=mapped(out,"H086 warm saddle woven padded grip overwrap",.714,(.557,.341,.218),1)
    accent=mat("H086 ochre low contrast raised tracer fibers",.617,(.558,.356,.173),.03)[0]
    steel=mat("H086 muted grey-green stainless moving bolt",.423,(.293,.355,.330),.65)[0]
    bronze=mat("H086 muted oxide bronzed curved hook and eye",.413,(.39,.249,.148),.63)[0]
    soft=mat("H086 graphite moss textured sleeve and stitched reinforcement",.58,(.113,.148,.112),.04)[0]
    thread=mat("H086 warm bone oat burr-free sewing thread",.693,(.534,.409,.268),0.)[0]
    return moss,pad,accent,steel,bronze,soft,thread
def product(c,M):
    textile(collection("01 • Full-length reinforced leash, soft wrist loop and close traffic loop",c),M)
    hardware(collection("02 • Captured-axis swiveling hook and true translational thumb bolt",c),M)
EXPECTED=25
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H086 Creekline • webbed dog lead and rotating trigger snap",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original fixed-length animal walking lead with captured rotational clip and separate sliding plunger. No visual harness props or functional safety claims are shipped."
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
    U=(0.,0.,1.);D=(0.,0.,-1.)
    def hit(n,p,d,L=42.):
        q=ray(n,p,d,L)
        if q is None:raise ValueError(n+" target real geometry missing")
        return q
    for n,x,y,w in ((WRIST,H_X,H_Y,30.06),(TRAFFIC,172.84,-145.12,20.2)):
        for xx,yy in ((0.,0.),(.31,w),(.25,-w)):
            if ray(n,(x+xx,y+yy,20.4),D,30.81) is not None:
                raise ValueError(n+" genuine wrist or traffic opening blocked")
        hit(n,(x,y+w+11.34,18.71),D,22.7)
    p=hit(GATE,xyz(42.28,J_Y-.04,.15),(-1.,0.,0.),15.64)
    close(p[0]-X0,NOSE,.027,"real thumb plunger tip")
    q=hit(HEAD,xyz(34.2,J_Y-.04,.15),(1.,0.,0.),11.62)
    gap=q[0]-p[0]
    if not .12<gap<4.88 or gap+TRAVEL<11.8:
        raise ValueError("bolt/hook real closed retained and open release gaps")
    if ray(SLEEVE,xyz(-.62,J_Y+.03,.12),(1.,0.,0.),30.3) is not None:
        raise ValueError("actual sliding gate axial guide bore blocked")
    if ray(SLEEVE,xyz(13.05,J_Y+.02,9.26),D,7.67) is not None:
        raise ValueError("physical top slot no longer clear for thumb stem")
    for f in np.linspace(0.,TRAVEL,49):
        x=23.26-f
        for u,v in ((.0,.0),(-1.37,.1),(1.37,-.1),(.09,-1.37),(-.09,1.37)):
            if ray(TRACK,xyz(x+u,J_Y+v,11.0),D,7.01) is not None:
                raise ValueError("thumb-stem long guide hole physically obstructs slide")
            if x+u<21.69 and ray(SLEEVE,xyz(x+u,J_Y+v,8.51),D,6.92) is not None:
                raise ValueError("top slot cannot accommodate thumb stem on working travel")
    if ray(BODY,xyz(-14.71,.09,.11),(1.,0.,0.),28.6) is not None:
        raise ValueError("captured swivel socket must be genuinely open axial bore")
    b=hit(BODY,xyz(-2.49,.0,.07),(0.,1.,0.),10.4)
    close(b[1]-Y0,3.65,.022,"actual narrow wheel bearing surrounds independent axle")
    c=hit(AXLE,xyz(-2.49,7.45,.08),(0.,-1.,0.),12.6)
    close(c[1]-Y0,3.21,.022,"actual spinning captured shaft inside front bearing")
    d=hit(AXLE,xyz(-9.68,7.45,.08),(0.,-1.,0.),12.6)
    close(d[1]-Y0,4.99,.023,"actual large rear retaining head")
    sz=hit(EYE,(BAR_X+.07,Y0+.21,15.23),D,21.84)[2]
    q=hit(FOLD,(BAR_X+.07,Y0+.21,Z0+.09),U,12.9)
    if not .12<q[2]-sz<.37:raise ValueError("physical folded tape does not really fit its transverse eye bar")
    fold_clear=round(q[2]-sz,5)
    if ray(EYE,(310.48,Y0+.12,20.94),D,24.5) is not None:
        raise ValueError("actual web strap transverse eye blocked")
    # Real harness D-ring back crossbar can reside entirely inside, in the unstaged clip geometry.
    for j in range(28):
        a=j*math.tau/28.
        if ray(HEAD,xyz(26.39+2.61*math.cos(a),-1.82+2.61*math.sin(a),16.31),D,35.6) is not None:
            raise ValueError("actual 5.22 mm harness witness crossbar obstructed")
    P=arr_route()
    leng=float(np.linalg.norm(np.diff(P,axis=0),axis=1).sum())
    kin={"textile_path_main_mm":round(leng,5),"captured_gate_closed_gap_mm":round(gap,5),
        "open_gate_measured_gap_mm":round(gap+TRAVEL,5),"true_swivel_radial_clearance_mm":round(b[1]-c[1],5),
        "rotor_head_captive_step_mm":round(d[1]-b[1],5),"true_web_return_radial_free_play_mm":fold_clear,"thumb_movement_samples":49,"harness_witness_diameter_mm":5.22}
    if not 1420.<leng<1430. or min(b[1]-c[1],d[1]-b[1])<.40:raise ValueError("intended physical use dimensions drifted")
    return kin
def verify(label):
    sc=bpy.context.scene;O={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in sc.objects):
        raise ValueError("actual authored product-only assemblies: "+str(len(O)))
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
            if n in (WRIST,TRAFFIC,EYE,BODY,TRACK) and len(b.verts)-len(b.edges)+len(b.faces)!=0:
                raise ValueError(n+" closed true through-loop required")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"real_motion_and_attach":inspection(lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H086 Creekline")]
        if len(I)!=4 or any(not q.packed_file for q in I):raise ValueError("four internally packed original material images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=4 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("four original images expected with assembled product only")
    print("H086 QA "+json.dumps(R),flush=True)

def pose(sc,view):
    if view=="back":
        Z=max((o.matrix_world@v.co).z for o in sc.objects for v in o.data.vertices)
        M=Matrix.Translation(Vector((0.,0.,Z+.00025)))@Matrix.Rotation(math.pi,4,"X")
        for o in sc.objects:o.matrix_world=M@o.matrix_world
        return
    if view in ("attach","swivel"):
        T=Matrix.Translation(Vector((0.,Y0/1000.,Z0/1000.)))
        R=T@Matrix.Rotation(math.radians(46.5 if view=="swivel" else 0.),4,"X")@T.inverted()
        L=Matrix.Translation(Vector((0.,0.,.0116 if view=="attach" else .00887)))
        for o in sc.objects:
            spin=o.name.startswith("Clip_") or o.name==AXLE
            o.matrix_world=L@(R if spin else Matrix.Identity(4))@o.matrix_world
    if view=="opened":
        for o in sc.objects:
            if o.name.startswith("Clip_moving_"):o.location.x-=TRAVEL/1000.
            if o.name==SPRING:
                X=(X0+2.36)/1000.;r=(17.66-TRAVEL)/17.66
                for v in o.data.vertices:v.co.x=X+(v.co.x-X)*r
                o.data.update()
def witness_ring(c,n,P,y,rr,m):
    K=len(P);N=28;V=[];F=[];U=[]
    for i,(x,z) in enumerate(P):
        a,b=P[i-1];e,f=P[(i+1)%K]
        dx=e-a;dz=f-b;L=math.hypot(dx,dz)
        for j in range(N):
            t=j*math.tau/N
            V.append((x+rr*dz/L*math.cos(t),y+rr*math.sin(t),z-rr*dx/L*math.cos(t)))
    for i in range(K):
        k=(i+1)%K
        for j in range(N):
            l=(j+1)%N;F.append((i*N+j,i*N+l,k*N+l,k*N+j))
            U.append(((i/K,j/N),(i/K,(j+1)/N),((i+1)/K,(j+1)/N),((i+1)/K,j/N)))
    o=geom(c,n,V,F,U,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def photo(c,view):
    if view=="attach":
        steel=mat("Photo only warm coated harness reference eye",.402,(.397,.382,.327),.55)[0]
        fabric=mat("Photo only soft partial rust harness fitting swatch",.731,(.285,.138,.102))[0]
        pad=mat("Photo only quiet burnt umber grounding cushion",.786,(.286,.245,.191))[0]
        x= X0+26.39;Z=11.6;y=Y0-1.82
        R0=rounded(x,x+37.31,Z-5.08,Z+21.35,6.09)
        witness_ring(c,"Photo only actual independent partial harness D ring linkage",R0,y,2.61,steel)
        xybox(c,"Photo only partial stitched harness swatch",x+28.8,x+83.21,y-21.28,y+21.28,3.26,9.62,5.28,fabric)
        xybox(c,"Photo only partial cushion swatch grounding with collar curve",x+37.1,x+81.54,y-26.73,y+26.73,.12,5.06,6.33,pad)
        for s in (-1.,1.):
            y0=y+s*12.17
            P=np.asarray([(x+29.17,y0,23.64),(x+35.6,y0,24.58),(x+38.68,y0,20.41),
                 (x+42.76,y0,14.88),(x+52.56,y0,8.99),(x+62.41,y0,8.62)],dtype=float)
            band(c,"Photo only folded sewn demonstration harness tab "+str(s),P,13.72,2.47,fabric,guide=(0.,1.,0.))
    if view=="swivel":
        dark=mat("Photo only warm muted wood calibration shelf",.636,(.291,.219,.162))[0]
        xybox(c,"Photo only calm bench support under leash before swivel",274.63,310.6,Y0-15.13,Y0+15.13,.06,11.46,4.79,dark)
CAM={
 "hero":((.225,-.516,.661),(.068,-.014,.012),.752,.69),
 "clip":((.468,-.294,.162),(.349,-.102,.014),.140,.87),
 "opened":((.426,-.282,.158),(.364,-.098,.016),.113,.97),
 "swivel":((.483,-.231,.124),(.339,-.105,.017),.154,.88),
 "loop":((-.277,.035,.188),(-.149,.109,.012),.212,.78),
 "attach":((.517,-.306,.218),(.393,-.102,.018),.181,.85),
 "weave":((.196,-.300,.132),(.187,-.141,.010),.163,.77),
 "back":((.233,-.492,.679),(.069,.004,.008),.760,.69)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;bpy.context.view_layer.update();pose(sc,a.view)
    bpy.context.view_layer.update()
    z0=-.21
    if a.view not in ("attach","swivel"):
        z0=min((o.matrix_world@v.co).z for o in sc.objects if o.type=="MESH" for v in o.data.vertices)*1000.-.23
    c=collection("Photo only • warm matte textile bench",sc.collection);photo(c,a.view)
    floor=mat("Photo only smoky warm grained studio backdrop",.837,(.119,.132,.112))[0]
    xybox(c,"Photo only uninterrupted warm matte bench",-2050.,2080.,-2050.,2090.,-32.,z0,8.2,floor)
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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.25
    sc.world=bpy.data.worlds.new("Photo only soft warm room shade");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.502,.529,.478,1.);q.inputs["Strength"].default_value=.34
    for n,q,w,ws,hs,col,look in (
        ("Low warm window reveals true herringbone web",(-.186,-.401,.374),55.7,.252,.367,(1.,.873,.714),(.023,-.034,.009)),
        ("Small cool edge catches the moving horn and strap",(.497,-.149,.234),31.8,.128,.203,(.815,.907,1.),(.303,-.074,.013)),
        ("Rear muted copper color separates wrist from the background",(-.091,.239,.297),21.2,.134,.211,(1.,.907,.786),(-.148,.092,.016)),
        ("Low open-gate front fill",(.338,-.274,.446),10.8,.288,.241,(.933,.933,.873),(.253,-.085,.012))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
