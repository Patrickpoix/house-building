"""H084 • Alder Arc, original hard-shell domestic pet carrier concept.
Primary references establish an open steel gate, lateral vents, mechanically
separated shell latches and handle, not copied proportions or certification.
Digital product geometry only. Not airline-approved, animal-fit or load rated.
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

ID="H084"
REFS=("https://www.ferplast.com/products/atlas-10-open",
      "https://backend.trixie.de/de/public/pdf/download/823767/",
      "https://www.ferplast.com/collections/dog-crates-and-carriers/products/clipper-1")
VIEWS=("hero","open","vents","latch","handle","split","rear","interior")
B_X=175.62;B_Y=267.61;BASE=154.81;FLOOR=12.09
DOOR_Y=-276.13;DOOR_X=-125.92;FRONT=-268.74
GATE_LOW=47.89;GATE_HIGH=285.53;GATE_W=124.21
BTX=104.67;BTY=-275.24;PULL=8.41;BT_R=3.68
KEEP=((35.6,43.41),(290.30,300.24))
LOCK=((38.70,138.48),(171.67,295.11))
HANDLE_Z=356.84;HANDLE_Y=0.66
SLOT_SIDE_Y=tuple(-205.9+46.25*k for k in range(10))
SLOT_SIDE_Z=(197.2,247.9)
SLOT_REAR_X=tuple(-117.+39.*i for i in range(7))
SLOT_REAR_Z=(199.5,250.2)
TOGGLE_Y=(-123.11,110.61);TOGGLE_Z=164.7;TOGGLE_X=184.46
LOW="Base_continuous_drafted_tub_with_low_door_sill"
ROOF="Shell_curved_soft_matte_roof_plate"
FRONT_RING="Portal_continuous_front_open_horseshoe_frame"
PANELS=("Shell_left_20_true_vent_louvers","Shell_right_20_true_vent_louvers","Shell_rear_14_true_vent_louvers")

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","open","vents","latch","handle","split","rear","interior"),default="hero")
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

def geom(c,n,v,f,uv,m,f0=None):
    v=[tuple(float(t) for t in (p if f0 is None else f0(*p))) for p in v]
    f,uv=outward(n,v,f,uv)
    # Write the already oriented final coordinates; the shared heuristic
    # recalculation is not used for this carrier's narrow or reflected panels.
    me=bpy.data.meshes.new(n+" / editable")
    me.from_pydata([(x*.001,y*.001,z*.001) for x,y,z in v],[],f);me.update()
    layer=me.uv_layers.new(name="UVMap")
    for p,values in zip(me.polygons,uv,strict=True):
        for j,q in zip(p.loop_indices,values,strict=True):layer.data[j].uv=q
    o=bpy.data.objects.new(n,me);c.objects.link(o);me.materials.append(m)
    return o

def box(c,n,x0,x1,y0,y1,z0,z1,r,m,f0=None):
    # Fifteen-to-85 mm tall tooling can still be just a 2.33 mm XY rib:
    # a requested 4.59 mm corner there overlaps both neighboring quadrants.
    # Keep four nonintersecting radii with deliberately nonzero straight lands.
    r=min(r,.482*(x1-x0),.482*(y1-y0))
    if min(r,z1-z0)<=0.:raise ValueError("invalid carrier block "+n)
    return geom(c,n,*blank(rounded(x0,x1,y0,y1,r),flat(z0),flat(z1)),m,f0)
def tube(c,n,x,y,a,b,ro,ri,m,fn=None,N=56):
    q=annulus(x,y,ro,ri,a,b,n=N) if ri else blank(circle(x,y,ro,N),flat(a),flat(b))
    return geom(c,n,*q,m,fn)
def fit(x):
    t=max(0.,min(1.,x));return t*t*(3.0-2.*t)
def plan(X,Y,R,N=32):
    u=X-R;v=Y-R;P=[]
    def seg(a,b,x,y,n):
        P.extend((a+(x-a)*k/n,b+(y-b)*k/n) for k in range(n))
    def arc(x,y,a):
        P.extend((x+R*math.cos(math.radians(a+k*90./14.)),
                  y+R*math.sin(math.radians(a+k*90./14.))) for k in range(14))
    seg(-u,-Y,u,-Y,N);arc(u,-v,-90);seg(X,-v,X,v,N);arc(u,v,0)
    seg(u,Y,-u,Y,N);arc(-u,v,90);seg(-X,v,-X,-v,N);arc(-u,-v,180)
    return P
def lower_edge(x,y):
    return BASE-111.50*fit((-y-215.)/52.61)*(1.-fit((abs(x)-112.)/38.9))
def lower(c,m):
    Q=plan(B_X,B_Y,38.34,42);N=len(Q);V=[];F=[];U=[]
    profile=((154.94,244.53,0.,5.42),(160.8,250.4,0.,5.42),(166.49,255.88,0.,9.4),
             (171.62,261.43,0.,17.23),(172.52,264.56,.48,3.57),(175.19,267.17,1.,-11.23),
             (181.35,274.76,1.,-4.86),(182.21,275.54,1.,-1.59),(181.33,274.63,1.,.23),
             (174.73,268.81,1.,.39),(171.92,266.0,1.,-3.98),(171.94,263.71,1.,-11.14),
             (168.68,260.05,.48,3.77),(167.61,257.4,0.,17.29),(164.66,253.19,0.,13.94),
             (158.34,246.58,0.,FLOOR))
    def face(q):
        F.append(tuple(q));U.append(tuple((V[i][0]/374.+.5,V[i][1]/558.+.5) for i in q))
    for xx,yy,f,z in profile:
        V.extend((x*xx/B_X,y*yy/B_Y,f*lower_edge(x,y)+z) for x,y in Q)
    for j in range(len(profile)-1):
        for k in range(N):
            l=(k+1)%N
            face((j*N+l,j*N+k,(j+1)*N+k,(j+1)*N+l))
    for j,P in ((0,False),(len(profile)-1,True)):
        i=len(V);V.append((0.,0.,profile[j][-1]))
        for k in range(N):
            a=j*N+k;b=j*N+(k+1)%N;face((i,a,b) if P else (i,b,a))
    o=geom(c,LOW,V,F,U,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o
def s_X(y,z):
    return 178.82+2.37*math.sin((y+252.7)*math.pi/522.)-.000087*y*y-20.94*fit((z-275.)/61.2)
def s_point(s,y,z,t):
    return s*(s_X(y,z)-t*4.18),y,z
def back_point(x,z,t):
    b=1.-.105*fit((z-265.)/69.8)
    return x*b,272.39-3.62*(x/177.)**2-4.45*t-7.61*fit((z-290.)/42.),z
def panel(c,n,lr,m):
    if lr:
        A=(-255.03,-239.025,*tuple((a+b)*.5 for a,b in zip(SLOT_SIDE_Y,SLOT_SIDE_Y[1:])),244.125,267.45)
        B=(151.19,171.85,222.55,273.25,302.4,333.57)
        P=tuple((u,v) for u in SLOT_SIDE_Y for v in SLOT_SIDE_Z)
        F0=lambda y,z,t:s_point(lr,y,z,t)
    else:
        A=(-167.72,-136.5,*tuple((a+b)*.5 for a,b in zip(SLOT_REAR_X,SLOT_REAR_X[1:])),136.5,167.72)
        B=(150.01,174.15,224.85,275.55,304.1,332.4)
        P=tuple((u,v) for u in SLOT_REAR_X for v in SLOT_REAR_Z)
        F0=back_point
    V=[];F=[];UV=[];I={}
    def pt(x,y,t):
        p=tuple(round(q,8) for q in F0(x,y,t))
        if p not in I:I[p]=len(V);V.append(p)
        return I[p]
    def face(q):
        F.append(tuple(q));UV.append(tuple(((V[j][1] if lr else V[j][0])/550+.5,V[j][2]/338) for j in q))
    for i,(a,b) in enumerate(zip(A,A[1:])):
        for k,(z,w) in enumerate(zip(B,B[1:])):
            Q=[(u,v) for u,v in P if a<u<b and z<v<w];B0=((a,z),(b,z),(b,w),(a,w))
            if not Q:
                p=[pt(x,y,0.) for x,y in B0];q=[pt(x,y,1.) for x,y in B0]
                face(p);face(q[::-1]);continue
            if len(Q)!=1:raise ValueError("vent grid cell must contain exactly one open louver")
            u,v=Q[0];rs=[]
            for t in (0.,.116,.81,1.):
                r=[]
                for j in range(28):
                    O=j*math.tau/28.-3*math.pi/4.;cs=math.cos(O);sn=math.sin(O)
                    d=(18.46 if lr else 17.77)*math.copysign(abs(sn)**.61,sn)
                    w0=(10.47 if lr else 9.97)+.54*abs(t-.4)
                    x=u+w0*math.copysign(abs(cs)**.81,cs)+d*(.13 if lr else (.11 if u>0. else -.11))
                    r.append(pt(x,v+d,t))
                rs.append(r)
            for t,r in ((0.,rs[0]),(1.,rs[-1])):
                G=[pt(x,y,t) for x,y in B0]
                for j in range(4):
                    v0=[G[j],G[(j+1)%4],*(r[k%28] for k in range((j+1)*7,j*7-1,-1))]
                    face(v0 if t==0. else v0[::-1])
            for p,q in zip(rs,rs[1:]):
                for j in range(28):
                    k=(j+1)%28;face((p[k],p[j],q[j],q[k]))
    Q=[(a,B[0]) for a in A]+[(A[-1],b) for b in B[1:]]+[(a,B[-1]) for a in A[-2::-1]]+[(A[0],b) for b in B[-2:0:-1]]
    p=[pt(x,y,0.) for x,y in Q];q=[pt(x,y,1.) for x,y in Q]
    for j in range(len(Q)):
        k=(j+1)%len(Q);face((p[k],p[j],q[j],q[k]))
    return geom(c,n,V,F,UV,m)

def frame(c,n,P,Q,a,b,m,fn=None):
    K=len(P);V=[(x,z,y) for y in (a,b) for F0 in (P,Q) for x,z in F0]
    F=[];U=[]
    def face(*p):F.append(p);U.append(tuple((.5+V[k][0]/365.,V[k][1]/411.) for k in p))
    for i in range(K):
        j=(i+1)%K
        face(i,j,K+j,K+i);face(2*K+j,2*K+i,3*K+i,3*K+j)
        face(j,i,2*K+i,2*K+j);face(K+i,K+j,3*K+j,3*K+i)
    return geom(c,n,V,F,U,m,fn)
def arch(c,n,X0,A,B,r,x0,a,b,R,t1,t2,m):
    return frame(c,n,rounded(-X0,X0,A,B,r),rounded(-x0,x0,a,b,R),t1,t2,m,lambda x,z,y:(x,y,z))
def z_roof(x,y):
    return 334.17+12.26*max(0.,1.-(x/163.8)**2)-4.88*fit((abs(y)-200.)/71.)
def upper(c,M):
    clay,linen,dark,metal,copper,soft,matte=M
    for i,S in enumerate((-1,1,0)):panel(c,PANELS[i],S,linen if S else clay)
    P=rounded(-167.93,167.93,-259.13,270.3,28.72)
    def lo(x,y):return z_roof(x,y)-4.51
    geom(c,ROOF,*blank(P,lo,z_roof),linen)
    arch(c,FRONT_RING,177.51,31.2,332.43,27.1,125.6,44.18,291.17,21.67,FRONT,-249.12,linen)
    arch(c,"Portal_independent_dark_rubber_rebate",140.97,38.06,309.41,23.45,124.71,47.11,289.65,20.64,-270.17,-267.81,dark)
    for j,y in enumerate((-229.58,226.85)):
        for S in (-1,1):
            e,f=sorted((S*142.21,S*157.93))
            box(c,"Shell_inner_roof_brace_"+str(j)+"_"+str(S),e,f,y-14.52,y+14.52,320.97,335.33,3.4,clay)
    for j,S in enumerate((-1,1)):
        a,b=sorted((S*175.07,S*181.06))
        box(c,"Shell_low_external_seam_trim_"+str(j),a,b,-233.41,249.82,151.42,158.8,3.09,copper)
def bed(c,M):
    clay,linen,dark,metal,copper,soft,matte=M
    lower(c,clay)
    box(c,"Base_washable_stitched_interior_mat",-141.53,141.53,-213.51,216.59,FLOOR+.02,18.29,20.21,matte)
    for i,(x,y) in enumerate(((-118.77,-203.48),(118.77,-203.48),(-118.77,199.92),(118.77,199.92))):
        box(c,"Base_independent_low_rubber_foot_"+str(i),x-18.48,x+18.48,y-17.19,y+17.19,0.,5.83,4.18,soft)
    for j,y in enumerate((-134.42,0.,134.41)):
        box(c,"Base_molded_under_floor_stiffener_"+str(j),-122.05,122.05,y-2.32,y+2.32,2.72,5.72,1.3,dark)
    for s in (-1,1):
        a,b=sorted((s*146.55,s*160.45))
        box(c,"Base_interior_pad_guide_"+str(s),a,b,-212.9,218.21,FLOOR-.27,16.55,4.5,clay)
def xz(x,z,y):
    return x,y,z
def door_width(z):
    e=min(z-GATE_LOW,GATE_HIGH-z);d=21.36
    return GATE_W-(d-math.sqrt(max(0.,d*d-(d-e)**2))) if e<d else GATE_W
def door(c,M):
    clay,linen,dark,metal,copper,soft,matte=M
    Q=rounded(-GATE_W,GATE_W,GATE_LOW,GATE_HIGH,21.36)
    wire_loop(c,"Door_Outer_continuous_rounded_steel_frame",Q,-274.45,3.34,metal)
    ys0=-275.11;ys1=-272.73
    for j,x in enumerate(np.linspace(-100.36,100.36,9)):
        tube(c,"Door_Vertical_welded_wire_"+str(j),x,ys0,GATE_LOW-.21,GATE_HIGH+.16,2.02,0.,metal,N=28)
    for j,z in enumerate((68.8,106.1,143.55,180.88,218.21,255.59)):
        b=door_width(z)
        tube(c,"Door_Transverse_welded_wire_"+str(j),ys1,z,-b+.22,b-.22,1.87,0.,metal,
             lambda y,Z,x:(x,y,Z),N=28)
    for j,(a,b) in enumerate(((64.29,86.91),(247.88,270.22))):
        tube(c,"Portal_stationary_gate_pivot_bearing_"+str(j),DOOR_X,DOOR_Y,a,b,6.08,3.46,dark)
        box(c,"Portal_stationary_bearing_mount_"+str(j),DOOR_X-9.18,DOOR_X+5.82,-278.14,-265.83,a+1.22,b-1.14,3.33,linen)
    for j,(a,b) in enumerate(((88.06,104.6),(228.92,246.59))):
        tube(c,"Door_Active_hinge_knuckle_"+str(j),DOOR_X,DOOR_Y,a,b,5.58,3.50,metal)
        box(c,"Door_Active_hinge_weld_tab_"+str(j),DOOR_X-.3,DOOR_X+7.85,-279.14,-274.41,a+1.43,b-1.37,1.50,metal)
    tube(c,"Portal_continuous_gate_hinge_axle",DOOR_X,DOOR_Y,62.59,271.9,3.18,0.,copper,N=52)
    for i,(a,b) in enumerate(KEEP):
        tube(c,"Portal_Lock_stationary_true_receiver_"+str(i),BTX,BTY,a,b,10.35,5.12,dark)
        box(c,"Portal_Lock_stationary_receiver_buttress_"+str(i),BTX-10.17,BTX+10.17,-269.22,-260.23,a+.41,b-.34,3.8,linen)
        z=(173. if i else 139.6)
        a,b=LOCK[i]
        tube(c,"Door_Bolt_sliding_rod_"+str(i),BTX,BTY,a,b,BT_R,0.,copper,N=48)
        tube(c,"Door_Lock_fixed_rod_filter_guide_"+str(i),BTX,BTY,z-24.88 if i==0 else z+17.33,
             z-13.22 if i==0 else z+28.16,7.91,4.01,dark,N=52)
        box(c,"Door_Bolt_independent_blunt_squeeze_paddle_"+str(i),BTX-14.83,BTX+13.5,-290.78,-272.1,z-4.89,z+4.89,3.43,copper)
        box(c,"Door_Bolt_independent_contrasting_rib_"+str(i),BTX-8.24,BTX+6.31,-292.05,-288.98,z-2.12,z+2.12,.97,soft)
    box(c,"Door_lock_satin_interior_hub_guide",BTX-15.11,BTX+15.7,-273.17,-270.84,119.2,205.41,4.59,dark)
def handle(c,M):
    clay,linen,dark,metal,copper,soft,matte=M
    def f(y,z,x):return x,y+HANDLE_Y,z+HANDLE_Z
    frame(c,"Handle_swinging_open_arched_bail",
          rounded(-72.42,72.42,2.92,52.96,11.87),rounded(-67.57,67.57,8.76,40.54,10.46),
          -7.82,7.82,dark,f)
    box(c,"Handle_swinging_soft_touch_cushion",-52.38,52.38,41.68,54.82,-9.55,9.55,4.18,soft,f)
    for k in range(5):
        Y=-32.28+16.14*k
        box(c,"Handle_swinging_repeated_grip_insert_"+str(k),Y-2.15,Y+2.15,44.08,52.11,-9.82,9.82,1.18,copper,f)
    def ax(x,z,y):return x,y,z
    for s in (-1,1):
        a,b=sorted((s*74.71,s*83.43))
        tube(c,"Shell_handle_fixed_shoulder_bearing_"+str(s),0.,HANDLE_Z,HANDLE_Y+a,HANDLE_Y+b,9.89,4.18,linen,ax,N=52)
        box(c,"Shell_handle_fixed_bearing_plinth_"+str(s),-18.63,18.63,HANDLE_Y+a-2.33,HANDLE_Y+b+2.33,343.1,HANDLE_Z-4.14,4.69,linen)
        u,v=sorted((s*62.37,s*73.01))
        tube(c,"Handle_swinging_actual_open_axle_ear_"+str(s),0.,HANDLE_Z,HANDLE_Y+u,HANDLE_Y+v,7.7,4.21,dark,ax,N=58)
        p,q=sorted((s*61.89,s*84.82))
        tube(c,"Shell_handle_individual_axle_rivet_"+str(s),0.,HANDLE_Z,HANDLE_Y+p,HANDLE_Y+q,3.75,0.,metal,ax,N=56)

def wire_loop(c,n,Q,y,R,m):
    N=len(Q);K=20;V=[];F=[];U=[]
    for i,(x,z) in enumerate(Q):
        A=Q[i-1];B=Q[(i+1)%N];dx=B[0]-A[0];dz=B[1]-A[1];d=math.hypot(dx,dz)
        for j in range(K):
            t=j*math.tau/K;f=R*math.cos(t)
            V.append((x+f*dz/d,y+R*math.sin(t),z-f*dx/d))
    for i in range(N):
        h=(i+1)%N
        for j in range(K):
            k=(j+1)%K;F.append((i*K+j,i*K+k,h*K+k,h*K+j))
            U.append(((i/N,j/K),(i/N,(j+1)/K),((i+1)/N,(j+1)/K),((i+1)/N,j/K)))
    o=geom(c,n,V,F,U,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
CLIP=((179.52,4.27),(186.32,4.27),(190.31,.03),(192.28,-7.14),(193.41,-18.72),
      (194.56,-31.24),(192.84,-38.5),(189.97,-41.07),(184.67,-39.83),(180.62,-34.18),
      (180.62,-30.2),(183.3,-28.61),(187.07,-28.61),(186.81,-17.96),(184.81,-8.14),(179.52,-6.22))
TOGGLE_OPEN=28.4
K_RX=183.22;K_R=3.65;K_Z=-23.81
def toggle_rot(p,A):
    x,z=p;X=x-TOGGLE_X
    v=math.radians(A)
    return TOGGLE_X+X*math.cos(v)-z*math.sin(v),X*math.sin(v)+z*math.cos(v)
def cname(k,s,n):
    return ("Clamp_active_" if n.startswith(("Swing","Contrast","PinEar")) else "Clamp_fixed_")+str(k)+("_L_" if s<0 else "_R_")+n
def toggles(c,M):
    clay,linen,dark,metal,copper,soft,matte=M
    ax=lambda x,z,y:(x,y,z)
    for s in (-1,1):
        for k,y in enumerate(TOGGLE_Y):
            x0,x1=sorted((s*175.32,s*186.14))
            box(c,cname(k,s,"upper_hinge_plinth"),x0,x1,y-16.33,y+16.33,157.03,171.81,4.15,linen)
            tube(c,cname(k,s,"actual_molded_toggle_hinge_pin"),s*TOGGLE_X,TOGGLE_Z,y-18.61,y+18.61,3.48,0.,metal,ax)
            tube(c,cname(k,s,"lower_through_hook_landing_bar"),s*K_RX,TOGGLE_Z+K_Z,y-16.1,y+16.1,K_R,0.,copper,ax)
            for j,Y0 in enumerate((y-15.18,y+15.18)):
                a,b=sorted((s*172.27,s*190.7))
                box(c,cname(k,s,"lower_landing_bar_seat_"+str(j)),a,b,Y0-3.91,Y0+3.91,132.21,146.31,2.21,clay)
            ux=TOGGLE_X
            geom(c,cname(k,s,"Swing_continuous_blunt_overbar_hook"),*blank(CLIP,flat(y-10.73),flat(y+10.73)),dark,
                 lambda x,z,y:(s*x,y,TOGGLE_Z+z))
            for j,Y0 in enumerate((y-13.88,y+13.88)):
                tube(c,cname(k,s,"PinEar_open_bearing_"+str(j)),s*ux,TOGGLE_Z,Y0-2.78,Y0+2.78,5.8,3.78,dark,ax)
            a,b=sorted((192.04*s,193.63*s))
            box(c,cname(k,s,"Contrast_tactile_outer_press_face"),a,b,y-8.89,y+8.89,143.96,153.06,1.64,copper)
def pbr(N,k):
    a=np.random.default_rng(841661+k*93)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    q=lattice(a,10,N);r=lattice(a,30,N);s=lattice(a,112,N);t=lattice(a,207,N)
    if k==0:
        D=.053*q+.028*r+.059*s+.043*t;C=np.asarray((.438,.285,.220))
    elif k==1:
        D=.034*q+.024*r+.044*s+.025*t;C=np.asarray((.621,.530,.400))
    else:
        D=.051*q+.043*r+.049*s+.025*t+.043*(np.cos(2*math.pi*(110*X+.095*q))+
                                           np.cos(2*math.pi*(126*Y+.123*r)));C=np.asarray((.296,.346,.278))
    dy,dx=np.gradient(D*.225);g=np.sqrt(1.+(dx*5.5)**2+(dy*5.5)**2)
    return [np.clip(x,0.,1.).astype(np.float32) for x in (C[None,None,:]*(.972+D[:,:,None]),
           np.stack((.5-2.75*dx/g,.5+2.75*dy/g,.5+.5/g),axis=-1))]
def mapped(out,n,p,c,k):
    m,b=mat(n,p,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(t)/("H084_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H084 Alder Arc "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            nd.append(T.nodes.new("ShaderNodeTexImage"));nd[-1].image=im
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.64
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"]);T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    clay=mapped(out,"H084 warm earthen rust molded lower polymer",.58,(.438,.285,.220),0)
    linen=mapped(out,"H084 oatmeal almond hard shell fine matte skin",.558,(.621,.530,.400),1)
    dark=mat("H084 shaded pine graphite fittings",.501,(.103,.137,.117),.16)[0]
    metal=mat("H084 softened anti-glare graphite steel bars",.426,(.142,.173,.157),.60)[0]
    copper=mat("H084 satin subdued browned granary copper metal",.435,(.43,.263,.136),.60)[0]
    soft=mat("H084 burnished chestnut nonscratch rubber",.735,(.109,.081,.059),.04)[0]
    matte=mapped(out,"H084 shaded moss woven washable base liner",.821,(.296,.346,.278),2)
    return clay,linen,dark,metal,copper,soft,matte
def product(c,M):
    bed(collection("01 • Continuous draft-molded floor tub and comfortable removable pad",c),M)
    upper(collection("02 • Detachable hard shell with real side and rear ventilation and portal",c),M)
    door(collection("03 • Independently opening metal grille and true two-point bolt",c),M)
    handle(collection("04 • Fold-flat handle supported by two independently real pivot pins",c),M)
    toggles(collection("05 • Four independent molded shell latches with genuine pivots and bars",c),M)

EXPECTED=112
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H084 Alder Arc • ventilated hard-shell pet carrier",sc.collection)
    c["references"]=list(REFS);c["scope"]="Independent hard-shell domestic pet-carrier design with two-point movable front grille, 54 real body vents, four shell latches and hinged carry handle. Not certified for transport or live use."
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









def motion():
    v=(KEEP[0][1]-LOCK[0][0],LOCK[1][1]-KEEP[1][0],LOCK[0][0]+PULL-KEEP[0][1],
       KEEP[1][0]-(LOCK[1][1]-PULL),5.12-BT_R,3.50-3.18)
    if any(q<3.4 for q in v[:4]) or min(v[-2:])<.24:raise ValueError("true released door bolt clearance")
    # 95 sampled angles; every moving outer gate subset stays forward of the front soft rebate.
    P=[(-124.21-3.34,-277.79),(-124.21-3.34,-271.11),(124.21+3.34,-277.79),(124.21+3.34,-271.11),
       (BTX+15.,-270.84),(-125.92,-270.55)]
    g0=[]
    for A in np.linspace(0.,94.,95):
        a=math.radians(A);C=math.cos(a);S=math.sin(a)
        M=max(DOOR_Y-(x-DOOR_X)*S+(y-DOOR_Y)*C for x,y in P)
        g0.append(-270.17-M)
    if min(g0)<.17:raise ValueError("swing passes behind the installed front lip")
    Q=[toggle_rot(p,TOGGLE_OPEN) for p in CLIP]
    P0=[x for x,z in Q if z<K_Z+K_R]
    C=[toggle_rot(p,0) for p in CLIP]
    for i,(a,b) in enumerate(Q):
        u,vv=Q[(i+1)%len(Q)];z=K_Z+K_R
        if min(b,vv)<z<max(b,vv):P0.append(a+(u-a)*(z-b)/(vv-b))
    e=min(P0)-(K_RX+K_R)
    if e<5.3:raise ValueError("four released shell clamps must physically leave fixed lower bar")
    return {"bottom_top_engagement_mm":[round(q,5) for q in v[:2]],
          "bottom_top_withdrawn_clear_mm":[round(q,5) for q in v[2:4]],"swing_forward_plane_min_clear_mm":round(min(g0),5),
          "window_sweep_sample_count":len(g0),"shell_toggle_open_angle":TOGGLE_OPEN,"released_toggle_min_clear_mm":round(e,5)}
def inspection(ray):
    up=(0.,0.,1.);dn=(0.,0.,-1.)
    def hit(n,p,d,L=78.):
        q=ray(n,p,d,L)
        if q is None:raise ValueError(n+" actual measured physical surface missing")
        return q
    side=rear=0
    for i,s in enumerate((-1.,1.)):
        n=PANELS[i]
        for y in SLOT_SIDE_Y:
            for z in SLOT_SIDE_Z:
                if ray(n,(s*198.72,y+.13,z+.09),(-s,0.,0.),72.18) is not None:
                    raise ValueError(n+" real side louver blocked")
                r=hit(n,(s*198.72,y+17.51,z+.63),(-s,0.,0.),72.18)
                close(r[0],s*s_X(y+17.51,z+.63),.72,"adjoining side wall around physical slot")
                side+=1
    for x in SLOT_REAR_X:
        for z in SLOT_REAR_Z:
            C=back_point(x,z,.5)
            if ray(PANELS[2],(C[0]+.19,292.11,z+.07),(0.,-1.,0.),67.88) is not None:
                raise ValueError("true rear louver blocked")
            Q=back_point(x+15.52,z,.5);r=hit(PANELS[2],(Q[0],292.11,z+.23),(0.,-1.,0.),67.88)
            close(r[1],back_point(x+15.52,z,0.)[1],.81,"actual rear louver post")
            rear+=1
    for x,z in ((0.,59.5),(0.,279.49),(91.37,183.3),(-91.37,171.62)):
        for n in (FRONT_RING,"Portal_independent_dark_rubber_rebate"):
            if ray(n,(x,-311.8,z),(0.,1.,0.),92.52) is not None:raise ValueError("true unobstructed front portal")
    for x,z in ((155.1,218.2),(-155.21,213.59),(0.,309.2)):
        close(hit(FRONT_RING,(x,-311.14,z),(0.,1.,0.))[1],FRONT,.041,"actual load-bearing portal surround")
    for x,y in ((.17,.4),(-119.2,-188.72),(121.2,182.71)):
        close(hit(LOW,(x,y,46.4),dn)[2],FLOOR,.041,"actual unbroken base tub floor")
    close(hit(LOW,(.17,-270.2,55.19),dn,29.2)[2],lower_edge(0.,-B_Y)+.329,.23,"real lower entry height")
    tests=0
    for j,x in enumerate(np.linspace(-100.36,100.36,9)):
        n="Door_Vertical_welded_wire_"+str(j)
        q=hit(n,(x+.12,-290.69,121.17),(0.,1.,0.),28.2)
        close(q[1],-277.13,.038,"coated physical vertical bars")
        tests+=1
    for j,z in enumerate((68.8,106.1,143.55,180.88,218.21,255.59)):
        hit("Door_Transverse_welded_wire_"+str(j),(.66,-289.3,z+.22),(0.,1.,0.),28.2)
        tests+=1
    for i,(a,b) in enumerate(KEEP):
        n="Portal_Lock_stationary_true_receiver_"+str(i);L="Door_Bolt_sliding_rod_"+str(i)
        if ray(n,(BTX+.11,BTY+.15,b+3.19),dn,b-a+7.8) is not None:raise ValueError("true lock keeper bore closed")
        p=hit(n,(BTX+7.17,BTY+.15,b+5.72),dn,16.9)
        close(p[2],b,.025,"keeper real supporting annulus")
        p=hit(L,(BTX+.09,BTY+.13,LOCK[i][1]+4.13),dn,12.23)
        close(p[2],LOCK[i][1],.023,"positive end of actual moving lock stem")
    for s in (-1,1):
        a,b=sorted((s*62.37,s*73.01));n="Handle_swinging_actual_open_axle_ear_"+str(s)
        if ray(n,(.03,HANDLE_Y+a-3.42,HANDLE_Z+.11),(0.,1.,0.),b-a+7.38) is not None:
            raise ValueError("real pivot eye around independently separate carrying handle")
    if ray("Handle_swinging_open_arched_bail",(-17.93,.42,HANDLE_Z+22.19),(1.,0.,0.),34.03) is not None:
        raise ValueError("hand opening in the carrying grip is not genuine")
    spaces=[];lap=[]
    for s in (-1,1):
        panel_n=PANELS[0 if s<0 else 1]
        for y in (-156.3,-73.1,3.25,77.14,148.3):
            e0=hit(LOW,(s*198.43,y,152.58),(-s,0.,0.),41.72)
            i0=hit(panel_n,(s*164.27,y,152.58),(s,0.,0.),39.72)
            v=s*(e0[0]-i0[0]);lap.append(v)
            if v<2.15:raise ValueError("actual assembled upper panel lower overlap with tub missing")
        for j,y in enumerate(TOGGLE_Y):
            r=hit(cname(j,s,"lower_through_hook_landing_bar"),(s*K_RX,y+.09,TOGGLE_Z+K_Z+8.23),dn,16.2)
            close(r[2],TOGGLE_Z+K_Z+K_R,.025,"real shell toggle landing bar")
            n=cname(j,s,"Swing_continuous_blunt_overbar_hook")
            p=hit(n,(s*K_RX,y+.1,TOGGLE_Z+K_Z-K_R-.47),dn,9.18)
            gap=TOGGLE_Z+K_Z-K_R-p[2]
            if not .76<gap<1.48:raise ValueError("real lower shell latch does not have positive captured upward freeplay")
            spaces.append(gap)
    return {"left_right_open_air_apertures":side,"rear_open_apertures":rear,"front_actual_metal_bar_count":tests,
            "doorway_open_geometry_without_gate":True,"independent_clear_axle_paths":2,
            "real_tub_and_shell_lap_mm":round(min(lap),4),"actual_captive_shell_hook_gap_mm":round(min(spaces),5)}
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
            if n in PANELS and E!=2-2*(14 if n==PANELS[2] else 20):raise ValueError("all louver bores must actually go through")
            if n in (FRONT_RING,"Handle_swinging_open_arched_bail") and E!=0:raise ValueError("true portal or hand opening gone")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"real_frame":inspection(lambda n,p,d,L:cast(O[n],p,d,L)),"motion":motion(),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H084 Alder Arc")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed original pbr maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("GLB actual parts, six packed images and no camera")
    print("H084 QA "+json.dumps(R),flush=True)





def transform(p,angle,axis):
    T=Matrix.Translation(Vector(tuple(q/1000. for q in p)))
    return T@Matrix.Rotation(math.radians(angle),4,axis)@T.inverted()
def pose(sc,view):
    a={"hero":0.,"open":92.5,"vents":0.,"latch":13.9,"handle":0.,"split":0.,"rear":0.,"interior":86.}.get(view,0.)
    h=86.1 if view=="handle" else 0.
    A=transform((DOOR_X,DOOR_Y,0.),-a,"Z")
    H0=transform((0.,HANDLE_Y,HANDLE_Z),h,"Y")
    U=Matrix.Translation(Vector((.077,.060,.142)))
    D=Matrix.Translation(Vector((-.448,-.048,-.043)))
    for o in sc.objects:
        n=o.name
        if n.startswith("Door_"):
            B=Matrix.Identity(4)
            if a and n.startswith("Door_Bolt_"):
                B=Matrix.Translation(Vector((0.,0.,PULL/1000. if n.endswith("_0") else -PULL/1000.)))
            o.matrix_world=(D if view=="split" else A@B)@o.matrix_world
        else:
            R=Matrix.Identity(4)
            if n.startswith("Handle_"):R=H0
            if view=="split" and n.startswith("Clamp_active_"):
                J=n.split("_");k=int(J[2]);s=-1 if J[3]=="L" else 1
                R=transform((s*TOGGLE_X,TOGGLE_Y[k],TOGGLE_Z),-s*TOGGLE_OPEN,"Y")
            if view=="split" and (n.startswith(("Shell_","Portal_","Handle_","Clamp_active_")) or
                 n.startswith("Clamp_fixed_") and ("upper_hinge" in n or "actual_molded_toggle_hinge_pin" in n)):
                R=U@R
            o.matrix_world=R@o.matrix_world
CAM={
 "hero":((.619,-.858,.64),(0.,-.003,.162),.734,.88),
 "open":((.391,-.998,.529),(-.035,-.088,.169),.869,.84),
 "vents":((.525,-.421,.332),(.164,.01,.218),.373,.82),
 "latch":((.379,-.567,.281),(.094,-.238,.167),.310,.90),
 "handle":((.256,-.403,.627),(.03,.0,.342),.418,.83),
 "split":((.604,-1.029,.861),(-.094,.004,.235),1.287,.92),
 "rear":((.499,.827,.523),(0.,.021,.172),.730,.83),
 "interior":((.227,-.526,.341),(-.058,-.181,.126),.480,.87)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;bpy.context.view_layer.update();pose(sc,a.view)
    c=collection("Photo only • near-window stage with warm shadows",sc.collection)
    floor=mat("Photo only muted warm spruce slate floor",.828,(.116,.134,.117))[0]
    box(c,"Photo only seamless ground",-2390.,2440.,-2370.,2460.,-39.,-.19,12.1,floor)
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
    sc.view_settings.exposure=-1.19 if a.view in ("open","interior") else -1.27
    sc.world=bpy.data.worlds.new("Photo only soft and shaded home ambience");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.507,.528,.473,1.);q.inputs["Strength"].default_value=.325
    for n,q,w,ws,hs,col,look in (
        ("Low warm raking window across molded plane and gate",(-.497,-.495,.626),108.6,.431,.506,(1.,.886,.746),(0.,-.023,.18)),
        ("Thin cool stroke through opposite side apertures",(.518,-.083,.375),45.5,.231,.362,(.823,.912,1.),(.02,.024,.14)),
        ("Warm interior edge light gives local air gaps real contrast",(-.174,.464,.397),47.5,.209,.251,(1.,.901,.747),(0.,.04,.176)),
        ("Soft low fill reads dark grip pivots and grate",(.133,-.317,.498),21.7,.342,.318,(.922,.944,.878),(0.,-.053,.195))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
