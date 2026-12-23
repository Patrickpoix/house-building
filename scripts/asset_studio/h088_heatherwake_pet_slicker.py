"""H088 • Heatherwake, an original self-stripping pet slicker brush.
Dense rounded steel hook pins are fixed; a separately supported clay-colored
perforated plate sweeps upwards from short roots past the pins' curved tips.
Thumb cup, shaft, return spring, and two side guides are editable.
This is a digital styling/mechanism model, not a grooming or safety claim.
Loose fiber is a clearly separate studio-only witness, never a product export.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H088"
REFS=("https://www.furminator.com/products/brush/brushes-and-rakes/large-soft-slicker-brush",
      "https://wahlusa.com/shop/dual-level-slicker-brush-858500",
      "https://wahlusa.com/how-to/pet-grooming-guides/dog-care/brushing")
VIEWS=("hero","working","released","pins","side","button","exploded","sweep")
SHAFT="Retraction_moving_axial_thumb_shaft"
PLATE="Retraction_moving_true_96_slot_stripping_plate"
PIN_BED="Brush_fixed_pin_bed_and_damped_carrier"
HOUSING="Housing_open_pocket_rear_thumb_aperture"
CUP="Retraction_moving_telescoping_thumb_cup"
COIL="Retraction_dynamic_5_turn_return_coil"
GUIDE_X=45.85;A_Y=-30.08;STROKE=14.65
PL_Z0=10.25;PL_Z1=12.91
NX=12;NY=8;DX=6.70;DY=6.30
SLOT_SHIFT=-.73;SLOT_RX=1.19;SLOT_RY=1.99
MOVE="Retraction_moving_"
EXPECTED=56
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","working","released","pins","side","button","exploded","sweep"),default="hero")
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

def geom(c,n,v,f,uv,m,fn=None):
    return solid(n,v if fn is None else [fn(*p) for p in v],f,uv,m,c,(0.,0.))
def polyblock(c,n,P,a,b,m,fn=None):
    return geom(c,n,*blank(P,flat(a),flat(b)),m,fn)
def box(c,n,x0,x1,y0,y1,a,b,r,m,fn=None):
    return polyblock(c,n,rounded(x0,x1,y0,y1,r),a,b,m,fn)

def norm(V):return V/np.maximum(1.e-12,np.linalg.norm(V,axis=-1,keepdims=True))
def ring_def(X,Y,R,u,v,y0=0.):
    # radial intersect a rounded rectangular silhouette, around an interior
    # source y0 to keep the off-center rear thumb port a real open ring.
    d=math.hypot(u,v);u,v=u/d,v/d;lo,hi=0.,2.2*max(X,Y)
    for _ in range(36):
        t=(lo+hi)*.5;x=abs(u*t)-X+R;y=abs(y0+v*t)-Y+R
        if math.hypot(max(x,0.),max(y,0.))+min(max(x,y),0.)>R:hi=t
        else:lo=t
    return u*lo,y0+v*lo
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
def loft(c,n,Z,m,N=96,smooth=True):
    V=[p for row in Z for p in row];F=[]
    for i in range(len(Z)):
        j=(i+1)%len(Z)
        for k in range(N):
            q=(k+1)%N
            F.append((i*N+k,i*N+q,j*N+q,j*N+k))
    return mesh(c,n,V,F,m,smooth=smooth)
def housing(c,body,band):
    P=((8.68,0.,0.,-11.62),(45.2,38.87,10.66,-11.62),(51.22,39.23,12.35,-9.52),
       (53.38,39.04,13.17,-5.74),(53.4,39.16,13.28,6.85),(52.9,38.71,12.94,9.36),
       (51.84,37.67,12.23,9.49),(51.41,38.19,11.95,6.24),(50.22,38.21,11.78,-6.06),
       (44.22,38.30,10.08,-8.21),(8.68,0.,0.,-8.21))
    N=144;Z=[]
    for a,b,r,z in P:
        row=[]
        for j in range(N):
            t=math.tau*j/N;u,v=math.cos(t),math.sin(t)
            if b: x,y=ring_def(a,b,r,u,v,A_Y)
            else: x,y=a*u,A_Y+a*v
            row.append((x,y,z))
        Z.append(row)
    loft(c,HOUSING,Z,body,N,False)
    off=-3.72;NN=144
    A=((53.29,39.05,13.24,off-1.01),(53.58,39.33,13.43,off-.62),(53.58,39.33,13.43,off+.61),
       (53.29,39.05,13.24,off+1.01),(53.12,38.87,13.04,off+.84),(53.12,38.87,13.04,off-.83))
    loft(c,"Housing_fine_copper_perimeter_seam_band",
         [[(*ring_def(x,y,r,math.cos(t),math.sin(t)),z) for t in np.arange(NN)*math.tau/NN]
          for x,y,r,z in A],band,NN,False)
def stations():
    return [(i,j,(i+.5-NX*.5)*DX,(j+.5-NY*.5)*DY) for j in range(NY) for i in range(NX)]
def rect_border(x,y):
    return [(x+a*DX*.5,y+b*DY*.5) for a,b in
            ((-1.,-1.),(-.5,-1.),(0.,-1.),(.5,-1.),(1.,-1.),(1.,-.5),(1.,0.),(1.,.5),
             (1.,1.),(.5,1.),(0.,1.),(-.5,1.),(-1.,1.),(-1.,.5),(-1.,0.),(-1.,-.5))]
def stripper(c,m):
    V=[];F=[];A={};world={}
    def vtx(x,y,z):
        q=tuple(round(float(t),8) for t in (x,y,z))
        if q not in A:A[q]=len(V);V.append(q)
        return A[q]
    def bridge(a,b):
        for k in range(len(a)):
            q=(k+1)%len(a);F.append((a[k],a[q],b[q],b[k]))
    for j,i,x,y in stations():
        P=rect_border(x,y)
        Q0=[vtx(a,b,PL_Z0) for a,b in P];Q1=[vtx(a,b,PL_Z1) for a,b in P]
        for (a,b),i0,i1 in zip(P,Q0,Q1):
            if abs(abs(a)-NX*DX*.5)<1.e-6 or abs(abs(b)-NY*DY*.5)<1.e-6:
                world[(round(a,8),round(b,8))]=(i0,i1)
        L=[Q0];good=[]
        for a,b in P:
            d=math.atan2((b-y-SLOT_SHIFT)/SLOT_RY,(a-x)/SLOT_RX)
            good.append((math.cos(d),math.sin(d)))
        for s,z in ((1.15,PL_Z0),(1.,PL_Z0+.36),(1.,PL_Z1-.44),(1.17,PL_Z1)):
            L.append([vtx(x+s*SLOT_RX*a,y+SLOT_SHIFT+s*SLOT_RY*b,z) for a,b in good])
        L.append(Q1)
        for a,b in zip(L,L[1:]):bridge(a,b)
    R=sorted(world,key=lambda p:math.atan2(p[1],p[0]))
    L=[[world[p][0] for p in R]]
    for a,b,r,z in ((50.18,36.17,11.22,PL_Z0),(51.2,36.87,11.56,PL_Z0+.61),
                    (51.29,36.89,11.67,PL_Z1-.59),(50.17,36.14,10.97,PL_Z1)):
        L.append([vtx(*ring_def(a,b,r,*p),z) for p in R])
    L.append([world[p][1] for p in R])
    for a,b in zip(L,L[1:]):bridge(a,b)
    return mesh(c,PLATE,V,F,m,smooth=False)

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
def needles(i,j,x,y):
    ztop=25.61+(-.46 if (i+j)%2==0 else .22)+.2*math.cos(.42*i+.37*j)
    s=1.+.042*math.sin(i*.88+j*.45)
    Q=[(x,y,7.70),(x,y,9.65),(x,y,12.4),(x,y,15.3),(x,y,17.25)]
    R=[.337,.345,.331,.326,.322]
    for k in range(1,15):
        d=k/14.
        Q.append((x+.142*math.sin(j*.58)*(d**2),y-1.61*s*(d**1.88),17.25+(ztop-17.25)*d))
        R.append(.318-.039*d if d<.76 else .279+.099*math.sin((d-.76)*math.pi/.30))
    u=norm(np.asarray(Q[-1])-Q[-2])
    for d,r in ((.134,.297),(.251,.207),(.342,.089),(.362,.025)):
        Q.append(tuple(np.asarray(Q[18])+u*d));R.append(r)
    return tube_v(Q,R,14)
def pin_field(c,steel,support):
    bx(c,PIN_BED,-40.75,40.75,-25.6,25.6,3.94,8.31,4.62,support)
    for j in range(NY):
        V=[];F=[]
        for i,J,x,y in stations():
            if J!=j:continue
            Q,G=needles(i,j,x,y);n=len(V);V.extend(Q);F.extend(tuple(i+n for i in f) for f in G)
        mesh(c,"Brush_nine_dozen_continuous_fixed_pin_bank_"+str(j),V,F,steel,smooth=True)
    # Four inset pin-carrier islands and shallow channel support ribs.
    for s in (-1,1):
        bx(c,"Brush_internal_steel_frame_bridge_"+str(s),s*33.4-9.54,s*33.4+9.54,-22.13,22.13,-3.82,4.13,3.62,support)
        bx(c,"Brush_fixed_side_guide_web_"+str(s),s*41.5-2.29,s*41.5+2.29,-6.05,6.05,4.36,6.91,2.63,support)
    bx(c,"Brush_fixed_thumb_guide_molded_bridge",-8.1,8.1,-27.38,-22.08,-4.51,2.95,2.65,support)
def spring_path(s=0.):
    L=-26.33+s;U=-6.72;P=[]
    for u in np.linspace(0.,1.,221):
        t=math.tau*(5.*u+.12);r=4.71+.079*math.sin(math.pi*u)
        P.append((r*math.cos(t),A_Y+r*math.sin(t),L+(U-L)*u))
    return P
def mechanism(c,M):
    sage,wood,clay,metal,copper,soft,steel=M
    rz(c,"Retraction_fixed_thumb_true_bore",0.,A_Y,-6.43,3.54,4.18,2.72,sage)
    rz(c,"Retraction_fixed_spring_relief_seat_hollow",0.,A_Y,-6.42,-5.98,5.46,3.06,metal)
    rz(c,SHAFT,0.,A_Y,-27.12,10.75,2.44,0.,metal)
    rz(c,"Retraction_moving_thumb_cup_floor_copper",0.,A_Y,-28.54,-26.65,7.56,0.,copper,72)
    rz(c,CUP,0.,A_Y,-27.01,-8.09,7.82,6.34,copper,72)
    rz(c,"Retraction_moving_soft_press_face_with_rounded_lip",0.,A_Y,-29.25,-28.13,6.57,0.,soft,72)
    for j in range(3):
        x=-2.87+2.87*j
        bx(c,"Retraction_moving_tactile_thumb_ridge_"+str(j),x-.57,x+.57,A_Y-3.05,A_Y+3.05,-29.62,-29.12,.41,clay)
    V,F=tube_v(spring_path(),.319,14);mesh(c,COIL,V,F,steel,smooth=True)
    for s in (-1,1):
        X=s*GUIDE_X;k=str(s)
        rz(c,"Retraction_fixed_side_true_bore_"+k,X,0.,6.69,9.46,3.19,1.96,metal)
        rz(c,"Retraction_moving_side_shaft_"+k,X,0.,-8.75,10.72,1.68,0.,metal)
        rz(c,"Retraction_moving_side_stop_collar_"+k,X,0.,-8.78,-8.21,2.41,0.,copper)
        rz(c,"Retraction_moving_side_insert_boss_"+k,X,0.,9.74,10.66,2.77,0.,copper)
def handle(c,M):
    sage,wood,clay,metal,copper,soft,steel=M
    N=80;V=[];F=[]
    cfg=((-128.12,.8,3.10,1.41),(-127.69,7.92,3.75,4.92),(-125.73,11.54,4.42,6.18),
         (-121.1,13.21,4.92,6.8),(-115.03,14.41,4.96,7.23),(-106.33,14.94,4.88,7.49),
         (-93.39,14.76,4.64,7.22),(-79.34,13.58,4.18,6.83),(-66.61,12.3,3.40,5.85),
         (-56.65,10.32,1.87,4.46),(-51.38,9.79,.38,4.23),(-47.25,10.4,-.71,4.50),
         (-42.95,11.59,-1.65,4.24),(-38.51,10.02,-2.17,3.04))
    for y,a,z,b in cfg:
        for k in range(N):
            t=math.tau*k/N;u,v=math.cos(t),math.sin(t)
            V.append((a*math.copysign(abs(u)**.79,u),y,z+b*math.copysign(abs(v)**.82,v)))
    for j in range(len(cfg)-1):
        for i in range(N):
            k=(i+1)%N;F.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    F.extend((tuple(range(N)),tuple((len(cfg)-1)*N+j for j in range(N))))
    mesh(c,"Grip_continuous_smoked_elm_full_palm_core",V,F,wood,smooth=True)
    # Split upper and lower grips reveal the oiled wood with perimeter breaks.
    for sign in (-1,1):
        Q=rounded(-9.75,9.75,-118.62,-63.27,8.65)
        def z(q,d):
            x,y=q;v=max(0.,1.-(x/16.1)**2)
            return 4.3+sign*(5.67*v+1.55*math.sin(math.pi*(y+119.)/58.))+d
        ins(c,"Grip_separate_moss_elastomer_palm_patch_"+str(sign),
            blank(Q,lambda x,y:z((x,y),-.58),lambda x,y:z((x,y),.55)),soft)
        for j in range(7):
            y=-108.76+j*5.41;xmax=5.74+1.13*math.sin(math.pi*j/7.)
            PP=rounded(-xmax,xmax,y-.66,y+.66,.56)
            dd=sign*.64
            ins(c,"Grip_raised_finger_control_rib_"+str(sign)+"_"+str(j),
                blank(PP,lambda x,y:z((x,y),dd-.36),lambda x,y:z((x,y),dd+.32)),sage)
    bx(c,"Grip_tenoned_copper_neck_saddle",-9.78,9.78,-46.31,-43.66,-4.67,4.21,2.44,copper)
    bx(c,"Grip_fixed_deep_neck_spine",-12.23,12.23,-40.61,-38.37,-5.12,2.62,2.22,sage)
    # Solid brass heel eye, recessed in an oak cheek, not a mapped black spot.
    rz(c,"Grip_true_brass_captured_hanging_eye",0.,-134.,.63,5.22,6.38,3.36,copper,72)
    bx(c,"Grip_heel_ring_tenon",-6.08,6.08,-129.98,-123.41,.71,5.12,2.44,metal)

def pbr(N,k):
    rng=np.random.default_rng(148908+k*3481);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,8,N);b=lattice(rng,43,N);c=lattice(rng,118,N);d=lattice(rng,207,N)
    if k==0: # steady matte sage molded polymer
        L=.068*a+.027*b+.088*c+.031*d;C=(.239,.340,.271)
    elif k==1: # consecutive, fine generally longitudinal smoked-elm pores
        G=math.tau*(91.*X+.336*a+.071*b+.44*np.sin(math.tau*(Y+1.18*X)))
        P=np.maximum(0.,np.sin(G))**7
        L=.073*a+.066*b+.034*c-.189*P-.027*d
        C=(.576,.339,.199)
    else:
        L=.046*a+.068*b+.057*c-.035*d+.024*np.sin(math.tau*(97*X+.119*b))
        C=(.566,.320,.216)
    H=L*(.12 if k==0 else .212);dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.71)**2+(dy*5.71)**2)
    rgb=np.asarray(C)[None,None,:]*(.956+L[:,:,None])
    nm=np.stack((.5-2.855*dx/z,.5+2.855*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H088_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H088 Heatherwake "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.59
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    return (mapped(out,"H088 pine sage quiet lightly textured molded case",.696,(.239,.340,.271),0),
            mapped(out,"H088 warm oiled smoked elm long pore solid wood",.509,(.576,.339,.199),1),
            mapped(out,"H088 warm cinnamon clay low sheen formed stripping plate",.623,(.566,.320,.216),2),
            mat("H088 warm graphite passivated guide steel",.398,(.219,.208,.171),.64)[0],
            mat("H088 old copper contrasting collar and press frame",.497,(.428,.248,.141),.61)[0],
            mat("H088 forgiving umber pine fine matte thumb and palm grip",.758,(.148,.198,.149),.022)[0],
            mat("H088 softly polished neutral stainless hook pins and coil",.336,(.485,.488,.461),.74)[0])
def product(c,M):
    sage,wood,clay,metal,copper,soft,steel=M
    housing(collection("01 • Pine sage drafted inner head and rolled copper joint",c),sage,copper)
    pin_field(collection("02 • 96 individually differentiable sparse curved steel pins",c),steel,soft)
    stripper(collection("03 • Precisely perforated clay moving stripper",c),clay)
    mechanism(collection("04 • Return spring, thumb slide, two retained guides",c),M)
    handle(collection("05 • Smoked elm handle, soft grip and open heel",c),M)
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H088 Heatherwake • self-stripping pet slicker brush",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original fixed bent pin field, independently sliding apertured plate, spring/thumb hardware and physically open heel eye. No loose-fiber photography prop exported."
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










def pin_name(j):return "Brush_nine_dozen_continuous_fixed_pin_bank_"+str(j)
def degrees(v):return np.arctan2(v[:,1],v[:,0])
def measurements(V,ray):
    C=V[PLATE];t=C[np.abs(C[:,2]-(PL_Z0+.36))<.00009,:2];L=[];top=[]
    for i,j,x,y in stations():
        f=V[pin_name(j)];keep=np.abs(f[:,0]-x)<DX*.45
        f=f[keep];top.append(float(f[:,2].max()))
        # Actual geometry from native file, not authored slot radii. The
        # narrowest sixteen-sided face section is recovered and used directly.
        a=np.array((x,y+SLOT_SHIFT));Q=t-a
        Q=np.unique(Q[(abs(Q[:,0])<1.97)&(abs(Q[:,1])<2.67)].round(6),axis=0)
        if len(Q)!=16:raise ValueError("96 physical 16-sided bore sections")
        Q=Q[np.argsort(degrees(Q))];E=np.roll(Q,-1,axis=0)-Q
        d=f[:,None,:2]-a-Q[None,:,:]
        gap=(E[None,:,0]*d[:,:,1]-E[None,:,1]*d[:,:,0])/np.linalg.norm(E,axis=1)
        u=f[:,2];K=(u>=PL_Z0)&(u<=PL_Z1+STROKE)
        L.append(float(np.min(gap[K])))
        q=ray(PLATE,(x+.017,y+SLOT_SHIFT+.04,46.),(0.,0.,-1.),41.)
        if q is not None:raise ValueError("aperture face is covered "+str((i,j)))
        if i<11 and j in (0,3,7):
            q=ray(PLATE,(x+DX*.498,y+.18,34.7),(0.,0.,-1.),28.)
            if q is None or abs(q[2]-PL_Z1)>.008:raise ValueError("actual undercut does not retain slot land")
    if min(L)<.19 or not (11.6<min(top)-PL_Z1<14.5) or not (1.0<PL_Z1+STROKE-max(top)<2.13):
        raise ValueError("actual pin sweeps, exposure or flush stripping "+str((min(L),min(top),max(top))))
    for x,y,k in ((0.,A_Y,"Retraction_fixed_thumb_true_bore"),(-GUIDE_X,0.,"Retraction_fixed_side_true_bore_-1"),(GUIDE_X,0.,"Retraction_fixed_side_true_bore_1")):
        if ray(k,(x+.026,y+.029,15.),(0.,0.,-1.),35.) is not None:raise ValueError("true guide bore not open")
    if ray(HOUSING,(.095,A_Y+.091,-35.),(0.,0.,1.),47.) is not None:
        raise ValueError("thumb cup should have a continuous rear path")
    if ray("Grip_true_brass_captured_hanging_eye",(.04,-133.86,9.),(0.,0.,-1.),14.) is not None:
        raise ValueError("actual heel hanging bore blocked")
    if ray("Grip_heel_ring_tenon",(.04,-133.86,9.),(0.,0.,-1.),14.) is not None:
        raise ValueError("heel tenon accidentally overlaps hanging bore")
    runner=[]
    for s in (-1,1):
        p0=V["Retraction_moving_side_stop_collar_"+str(s)][:,2].max()
        g=V["Retraction_fixed_side_true_bore_"+str(s)][:,2]
        A=V["Retraction_moving_side_shaft_"+str(s)][:,2]
        for u in np.linspace(0.,STROKE,41):
            p=g.min()-p0-u
            cap=min(g.max(),A.max()+u)-max(g.min(),A.min()+u)
            if p<.19 or cap<2.7:raise ValueError("side collar/guides lost clearance")
            runner.append(p)
    free=float(PL_Z1+STROKE-max(top))
    cup=V[CUP];z=(cup[:,2].min()+cup[:,2].max())*.5
    r=np.linalg.norm(cup[:,:2]-np.array((0.,A_Y)),axis=1);assert r.min()>6.32 and r.max()<7.83
    if V["Retraction_moving_soft_press_face_with_rounded_lip"][:,2].min()+STROKE>-13.4:
        raise ValueError("pressed thumb surface not accessible")
    for j in range(48):
        t=math.tau*(j+.131)/48.;x=7.91*math.cos(t);y=A_Y+7.91*math.sin(t)
        if ray(HOUSING,(x,y,-31.29),(0.,0.,1.),38.) is not None:
            raise ValueError("thumb skirt intersects housing along full compression at azimuth "+str(j))
    dist=[]
    for d in np.linspace(0.,STROKE,41):
        P=spring_path(d)
        assert len(P)==221
        pitch=min(P[k+44][2]-P[k][2] for k in range(177))
        if pitch<.91:raise ValueError("spring turn spacing")
        dist.append(pitch-2*.319)
    return {"physical_continuous_open_pin_slots":96,"steel_curved_pin_count":96,
            "minimum_pin_clear_through_actual_slot_polygon_mm":round(min(L),5),
            "true_projected_pin_exposure_range_mm":[round(min(top)-PL_Z1,5),round(max(top)-PL_Z1,5)],
            "pin_tips_below_fully_pressed_stripping_face_mm":round(free,5),
            "stripping_plate_axial_stroke_mm":STROKE,"direct_sweep_and_spring_checks":41,
            "minimum_actual_collar_gap_mm":round(float(min(runner)),5),
            "minimum_rest_to_pressed_coil_turn_spacing_less_diameter_mm":round(min(dist),6),
            "through_thumb_zone_clear_azimuth_rays":48,"open_hanging_eye":True}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("expected editable asset-only meshes: "+str(len(O)))
    R=[];W={}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            ar=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or ar<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, min face={ar}, UV={len(o.data.uv_layers)}")
            Z=len(b.verts)-len(b.edges)+len(b.faces)
            if n==PLATE and Z!=2-2*96:raise ValueError("all 96 independent slots must go through twin faces")
            if n in (HOUSING,"Grip_true_brass_captured_hanging_eye",CUP) and Z!=0:
                raise ValueError("rear thumb passage/hanging eye or skirt filled")
            if n.startswith("Brush_nine_dozen_") and Z!=2*NX:raise ValueError("real separate curved pins")
            W[n]=np.array([tuple(1000.*float(t) for t in p.co) for p in b.verts])
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"geometry":measurements(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H088 Heatherwake")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed original PBR maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("six embedded images and actual asset-only parts")
    print("H088 QA "+json.dumps(R),flush=True)

def stage_travel(view):
    return {"released":STROKE,"sweep":9.42}.get(view,0.)
def pose(sc,view):
    d=stage_travel(view)
    for o in sc.objects:
        if o.type!="MESH":continue
        n=o.name
        if n.startswith(MOVE) and d:o.location.z+=d*.001
        if n==COIL and d:
            L=-26.33;U=-6.72
            for v in o.data.vertices:
                z=v.co.z*1000.
                v.co.z=(z+d*(U-z)/(U-L))*.001
            o.data.update()
        if view=="exploded":
            if n==PLATE:o.location.z+=.063
            elif n.startswith("Brush_"):o.location.z+=.031
            elif n.startswith(MOVE):
                o.location.z+=.048 if "side" in n or n==SHAFT else -.025
            elif n==COIL:o.location.x-=.021;o.location.z-=.015
def fibers(c,d,m):
    rng=np.random.default_rng(882849)
    V=[];F=[]
    for j in range(148):
        t=rng.uniform(0.,math.tau);fa=rng.uniform(.0,1.)**.61
        x=math.cos(t)*26.7*fa+4.8;y=math.sin(t)*14.13*fa-1.05
        a,b=rng.uniform(2.8,6.7),rng.uniform(4.7,8.1);k=rng.uniform(1.72,2.84)
        p0=rng.uniform(0.,math.tau);u=np.linspace(-1.,1.,16)
        Q=[(x+a*s+.91*math.sin(s*2.18+p0),y+b*.33*math.sin(k*s+p0)+1.19*s,
            PL_Z1+d+.24+rng.uniform(.05,.14)+(.67+1.84*(1.-fa))*(.3+.7*math.cos(s*1.54))+
            .81*math.sin(p0+s*2.24)**2) for s in u]
        P,G=tube_v(Q,.058 if j%5 else .083,6);n=len(V);V.extend(P);F.extend(tuple(u+n for u in f) for f in G)
    mesh(c,"Photo only loose sample fibers gathered into an abstract wisp",V,F,m,smooth=True)
CAM={
 "hero":((.183,-.224,.177),(0.,-.044,.003),.228,1.02),
 "working":((-.144,.195,.201),(0.,-.04,.007),.215,.99),
 "released":((.152,-.103,.172),(0.,-.037,.013),.219,.95),
 "pins":((.134,-.114,.095),(.006,.003,.018),.099,1.0),
 "side":((.298,-.12,.041),(0.,-.047,.001),.215,.72),
 "button":((.098,-.146,-.104),(.004,-.045,-.012),.112,1.03),
 "exploded":((.182,-.172,.137),(0.,-.036,.021),.251,1.02),
 "sweep":((.128,-.155,.095),(.003,-.005,.022),.117,1.01)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    c=collection("Photo only • dark warm still life, real mechanical operation",sc.collection)
    if a.view in ("released","sweep"):
        fibers(c,stage_travel(a.view),mat("Photo only soft oatmeal colored individual reference fibers",.762,(.728,.593,.408))[0])
    d0=mat("Photo only muted yarrow brown graphite workshop surface",.85,(.112,.126,.112))[0]
    a0,b0=(93.,103.) if a.view=="button" else (-117.,-110.) if a.view=="exploded" else (-51.,-47.)
    bx(c,"Photo only uninterrupted warm tabletop sweep",-1410.,1410.,-1450.,1450.,a0,b0,17.6,d0)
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
    sc.view_settings.exposure=-1.31
    sc.world=bpy.data.worlds.new("Photo only warm low natural light");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.512,.497,.451,1.);q.inputs["Strength"].default_value=.37
    L=((-.174,-.113,.246),(.178,-.044,.156),(.088,.165,.148),(-.056,.077,.293))
    T=((0.,-.041,.008),(.026,-.013,.016),(0.,-.031,.008),(0.,-.061,.012))
    if a.view=="button":
        L=tuple((x,y,-z) for x,y,z in L);T=tuple((x,y,-z) for x,y,z in T)
    for i,(n,w,ws,hs,col) in enumerate((
          ("warm narrow side window separates glossy curves from cinnamon surface",25.1,.116,.216,(1.,.913,.800)),
          ("soft cool side raking edge guides pin rim and walnut spine",16.3,.074,.172,(.816,.935,1.)),
          ("sleek opposing rear lighting on separate elbow and grip",12.6,.133,.168,(1.,.894,.761)),
          ("neutral high fill preserving dark terracotta contrast",5.8,.207,.216,(.879,.913,.923)))):
        bpy.ops.object.light_add(type="AREA",location=L[i]);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,T[i])
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
