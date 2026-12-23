"""H095 • Mossback, an original pull-along wooden tortoise.
Two true rolling axles, separate wheels and traction bands, rear eccentric
cam, true guided plunger and pivoted tail, plus a continuously attached short
braided pull lead with a flat grip. Digital product modeling and kinematic
photography only, not toy construction or child-safety validation.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H095"
REFS=("https://www.plantoys.com/collections/award-winning-products/products/dancing-alligator",
      "https://www.haba-play.com/en-de/p/pull-toy-fire-engine--1304317",
      "https://www.briojapan.com/ja-JP/products/toddler-baby-toys/push-pull-toys/dachshund-63033200")
VIEWS=("hero","pull","profile","tailup","taildown","mechanism","sole","cord")
EXPECTED=102
WR=27.05;R_X=-65.36;F_X=63.04;AX=3.26
E=3.48;CR=12.64;T_X=-95.20;T_Z=63.20;SKID0=61.03
ECCENTRIC="Rear_roll_true_offset_cam_disc_with_real_axle_hole"
PLUNGER="Follower_translate_steel_shaft_true_through_guide"
GUIDE="Follower_fixed_true_coaxial_center_guide"
FLOOR=0.0
STEM="Pull_cord_actual_continuous_braided_chestnut_core"
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","pull","profile","tailup","taildown","mechanism","sole","cord"),default="hero")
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


def yspin(c,n,x,z,P,m,N=88):
    V=[];F=[];A=[]
    for y,r in P:
        q=[]
        for j in range(N if r>0. else 1):
            t=math.tau*j/N;q.append(len(V))
            V.append((x+r*math.cos(t),y,z+r*math.sin(t)))
        A.append(q)
    B=list(zip(A,A[1:]))
    if len(A[0])>1 and len(A[-1])>1:B.append((A[-1],A[0]))
    for a,b in B:
        for j in range(N):
            k=(j+1)%N
            if len(a)==1:F.append((a[0],b[k],b[j]))
            elif len(b)==1:F.append((a[j],a[k],b[0]))
            else:F.append((a[j],a[k],b[k],b[j]))
    return mesh(c,n,V,F,m,smooth=True)
def axial(c,n,x,z,a,b,r,u,m,K=58):
    Q=annulus(x,z,r,u,a,b,n=K) if u else blank(circle(x,z,r,K),flat(a),flat(b))
    return ins(c,n,Q,m,lambda x,z,y:(x,y,z))
def xaxial(c,n,y,z,a,b,r,u,m,K=58):
    Q=annulus(y,z,r,u,a,b,n=K) if u else blank(circle(y,z,r,K),flat(a),flat(b))
    return ins(c,n,Q,m,lambda y,z,x:(x,y,z))
def el(c,n,loc,sc,m,lean=0.):
    x,y,z=loc;A,B,C=sc;N=62;K=36;V=[];F=[];R=[]
    for k in range(K+1):
        w=k*math.pi/K;P=[]
        for j in range(N if 0<k<K else 1):
            t=math.tau*j/N;u=A*math.sin(w)*math.cos(t);v=B*math.sin(w)*math.sin(t)
            P.append(len(V));V.append((x+u+lean*C*math.cos(w),y+v,z+C*math.cos(w)))
        R.append(P)
    for a,b in zip(R,R[1:]):
        for j in range(N):
            k=(j+1)%N
            if len(a)==1:F.append((a[0],b[k],b[j]))
            elif len(b)==1:F.append((a[j],a[k],b[0]))
            else:F.append((a[j],a[k],b[k],b[j]))
    return mesh(c,n,V,F,m,smooth=True)
def phase_vec(phi):
    f=math.radians(phi)
    return (R_X+E*math.cos(f),WR-E*math.sin(f))
def offset_y(phi):
    return -E*math.sin(math.radians(phi))
def tail_rot(phi):
    want=SKID0+offset_y(phi);a,b=-.25,.25;X=R_X-T_X
    for _ in range(41):
        t=(a+b)*.5
        actual=T_Z-X*math.tan(t)+(SKID0-T_Z)/math.cos(t)
        if actual>want:a=t
        else:b=t
    return .5*(a+b)

def wheels(c,M):
    wood,moss,clay,oat,metal,soft,ink,thread=M
    for v,x in (("Front",F_X),("Rear",R_X)):
        axial(c,v+"_roll_true_continuous_steel_axle",x,WR,-65.78,65.78,AX,0.,metal,80)
        for s in (-1,1):
            k=str(s);a=lambda z:sorted(s*t for t in z)
            u,w=a((26.38,38.46))
            axial(c,v+"_fixed_integral_bearing_actual_bore_"+k,x,WR,u,w,9.28,3.74,wood,70)
            u,w=a((38.5,42.15))
            axial(c,v+"_fixed_quiet_inner_shim_"+k,x,WR,u,w,7.48,3.79,soft,58)
            C=[(42.71,3.31),(42.71,21.76),(43.3,23.59),(44.36,24.42),(63.04,24.42),(64.13,23.14),
               (64.43,22.41),(64.42,3.31),(61.16,3.31),(45.5,3.31)]
            yspin(c,v+"_roll_contoured_smoked_ash_wheel_core_"+k,x,WR,[(s*y,r) for y,r in C],wood,94)
            C=[(44.26,24.27),(44.31,25.64),(45.44,26.62),(46.36,27.05),(60.63,27.05),(62.11,26.52),
               (63.15,25.54),(63.29,24.21),(61.53,23.98),(46.56,23.98)]
            yspin(c,v+"_roll_independent_cinnamon_quiet_round_tyres_"+k,x,WR,[(s*y,r) for y,r in C],clay,132)
            u,w=a((64.17,64.97))
            axial(c,v+"_roll_independent_moss_wood_hub_cap_"+k,x,WR,u,w,16.29,4.33,moss,78)
            u,w=a((64.89,66.05))
            axial(c,v+"_roll_independent_raised_bronze_cap_"+k,x,WR,u,w,5.95,0.,metal,62)
            for i in range(6):
                t=math.tau*(i+.058)/6.
                u,z=x+11.68*math.cos(t),WR+11.68*math.sin(t)
                aa,bb=a((64.91,65.41))
                axial(c,v+"_roll_actual_small_round_olive_wheel_inlay_"+k+"_"+str(i),u,z,aa,bb,1.74,0.,oat,26)
def cam_drive(c,M):
    wood,moss,clay,oat,metal,soft,ink,thread=M
    V=[];F=[];N=124
    P=((R_X,3.31,-6.32),(R_X+E,CR-.49,-6.32),(R_X+E,CR,-5.72),
       (R_X+E,CR,5.72),(R_X+E,CR-.49,6.32),(R_X,3.31,6.32))
    for x,r,y in P:
        for j in range(N):
            t=j*math.tau/N;V.append((x+r*math.cos(t),y,WR+r*math.sin(t)))
    for j in range(len(P)):
        k=(j+1)%len(P)
        for i in range(N):
            q=(i+1)%N;F.append((j*N+i,j*N+q,k*N+q,k*N+i))
    mesh(c,ECCENTRIC,V,F,metal,smooth=True)
    axial(c,"Rear_roll_same_axis_inboard_thrust_spacer",R_X,WR,6.24,7.7,5.52,3.31,metal,62)
    rz(c,GUIDE,R_X,0.,45.16,53.39,7.94,4.25,metal,66)
    bx(c,"Follower_fixed_left_guide_bridge_to_deck_side_rail",R_X-7.49,R_X+7.49,-31.89,-5.14,45.18,50.30,2.31,wood)
    bx(c,"Follower_fixed_right_guide_bridge_to_deck_side_rail",R_X-7.49,R_X+7.49,5.14,31.89,45.18,50.30,2.31,wood)
    z0=WR+CR
    rz(c,"Follower_translate_wide_lower_flat_eccentric_contact",R_X,0.,z0,z0+2.01,8.32,0.,soft,83)
    rz(c,PLUNGER,R_X,0.,z0+1.89,SKID0-.29,3.81,0.,metal,66)
    rz(c,"Follower_translate_axial_upper_flat_tortoise_skid_lift",R_X,0.,SKID0-1.6,SKID0,5.72,0.,soft,79)
    for s in (-1,1):
        a,b=sorted((s*12.13,s*19.76))
        axial(c,"Tail_fixed_real_hinge_inboard_ear_"+str(s),T_X,T_Z,a,b,7.42,3.47,wood,63)
        aa,bb=sorted((s*15.91,s*33.32))
        bx(c,"Tail_fixed_rounded_outer_hinge_support_"+str(s),T_X-6.69,T_X+13.83,aa,bb,T_Z-6.39,T_Z+5.98,4.89,wood)
    axial(c,"Tail_actual_fold_hollow_central_hinge_eye",T_X,T_Z,-11.64,11.64,6.76,3.46,wood,65)
    axial(c,"Tail_fixed_captive_full_through_pivot_pin",T_X,T_Z,-22.03,22.03,3.04,0.,metal,69)
    bx(c,"Tail_actual_fold_copper_flat_exact_level_underside_skid",R_X-7.73,R_X+7.49,-8.48,8.48,SKID0,SKID0+1.92,2.55,metal)
    P=((-145.31,78.48),(-144.78,81.56),(-140.95,84.39),(-134.79,86.03),(-128.07,84.89),
       (-117.01,78.99),(-106.33,71.04),(-94.56,67.88),(-79.11,69.17),(-66.13,68.92),
       (-58.89,67.07),(-58.31,64.36),(-62.69,62.61),(-75.72,62.73),(-91.62,58.08),
       (-101.87,59.12),(-110.6,62.47),(-123.91,69.63),(-135.09,74.42),(-142.11,75.26))
    ins(c,"Tail_actual_fold_friendly_carved_bluish_moss_flexible_rocker",blank(P,flat(-9.62),flat(9.62)),moss,
        lambda x,z,y:(x,y,z))
    for s in (-1,1):
        y0,y1=sorted((s*9.46,s*10.11))
        P=((-139.88,79.62),(-134.74,82.69),(-126.61,81.22),(-113.89,75.21),
           (-104.73,70.02),(-108.64,67.39),(-122.97,72.14),(-134.25,76.16))
        ins(c,"Tail_actual_fold_independent_wood_cinnamon_lamination_"+str(s),blank(P,flat(y0),flat(y1)),clay,lambda x,z,y:(x,y,z))
def torso(c,M):
    wood,moss,clay,oat,metal,soft,ink,thread=M
    for s in (-1,1):
        a,b=sorted((s*21.63,s*41.15));n=str(s)
        bx(c,"Body_round_quiet_light_ash_side_structural_suspension_beam_"+n,-89.90,98.82,a,b,32.06,51.22,7.61,wood)
        bx(c,"Body_independent_lower_narrow_sage_shoulder_inlay_"+n,-42.22,55.3,a-.16,b+.21,45.29,50.11,2.43,moss)
    bx(c,"Body_cross_forward_independent_solid_chassis_bulkhead",-17.85,103.37,-43.93,43.93,50.89,62.33,16.83,wood)
    el(c,"Body_smooth_front_pale_oiled_elm_neck_and_low_jowl",(103.95,0.,58.42),(27.51,28.38,23.63),wood,.292)
    el(c,"Body_warm_stylized_tortoise_head_with_blunt_nose",(113.31,0.,85.67),(25.48,27.09,20.31),moss,.132)
    el(c,"Body_short_round_biscuit_muzzle",(131.53,0.,81.13),(9.14,19.11,11.14),oat,-.138)
    for s in (-1,1):
        el(c,"Body_nonphotographic_blunt_engraved_espresso_eye_"+str(s),(121.34,s*23.72,91.72),(2.97,2.04,3.17),ink)
        el(c,"Body_large_solid_blush_cheek_inlay_"+str(s),(118.3,s*22.88,83.99),(6.88,2.74,3.44),clay,-.108)

SH_X=80.95;SH_Y=50.62;SH_Z=64.87;SH_H=69.27;SH_C=-1.52
def shell_top(x,y):
    v=((x-SH_C)/SH_X)**2+(y/SH_Y)**2
    return SH_Z+SH_H*math.sqrt(max(0.,1.-v))
def shell(c,M):
    wood,moss,clay,oat,metal,soft,ink,thread=M
    V=[];A=[];F=[];U=[];N=123
    Q=[(a,SH_X,SH_Y,SH_H,SH_Z) for a in np.linspace(0.,math.pi*.5,33)]+\
      [(a,SH_X-3.02,SH_Y-2.87,SH_H-2.98,SH_Z+.82) for a in np.linspace(math.pi*.5,0.,33)]
    for a,W,R,L,z0 in Q:
        B=[]
        for t in range(N if abs(math.cos(a))>1.e-9 else 1):
            t=t*math.tau/N;B.append(len(V));V.append((SH_C+W*math.cos(t)*math.cos(a),
                R*math.sin(t)*math.cos(a),z0+L*math.sin(a)))
        A.append(B)
    for j,(a,b) in enumerate(zip(A,A[1:]+A[:1])):
        if len(a)==len(b)==1:continue
        for i in range(N):
            k=(i+1)%N
            if len(a)==1:f=(a[0],b[k],b[i])
            elif len(b)==1:f=(a[i],a[k],b[0])
            else:f=(a[i],a[k],b[k],b[i])
            F.append(f);U.append(tuple((.5+V[t][0]/179.,.5+V[t][1]/127.) for t in f))
    mesh(c,"Shell_continuous_true_thin_walled_sage_tortoise_protective_dome",V,F,moss,U,smooth=True)
    V=[];F=[];U=[];N=123;K=16
    for j in range(N):
        t=math.tau*j/N
        for k in range(K):
            q=math.tau*k/K;R=1.+.0134*math.cos(q)
            V.append((SH_C+(SH_X-.55)*R*math.cos(t),(SH_Y-.41)*R*math.sin(t),SH_Z+1.29+1.12*math.sin(q)))
    for j in range(N):
        k=(j+1)%N
        for a in range(K):
            b=(a+1)%K;F.append((j*K+a,j*K+b,k*K+b,k*K+a))
    mesh(c,"Shell_actual_pale_low_contrasting_edge_seam_rim",V,F,oat,smooth=True)
    for s in (-1,1):
        for j,x in enumerate((-54.91,49.66)):
            bx(c,"Shell_separate_small_body_bedding_seat_"+str(s)+"_"+str(j),x-5.34,x+5.34,s*39.31-4.23,s*39.31+4.23,49.26,79.92,2.52,wood)
    for j,(x0,y0,rx,ry,rot,m) in enumerate(((0.,0.,23.,17.,0.,wood),(-32.,-18.,16.03,11.12,-.24,soft),
            (-32.,18.,16.03,11.12,.24,soft),(32.,-17.,16.87,11.5,.29,soft),(32.,17.,16.87,11.5,-.29,soft),
            (1.34,-28.01,16.8,8.8,-.13,wood),(1.34,28.01,16.8,8.8,.13,wood))):
        A=[];F=[];N=68
        Q=[]
        for i in range(N):
            t=i*math.tau/N;a=rx*math.copysign(abs(math.cos(t))**.71,math.cos(t));b=ry*math.copysign(abs(math.sin(t))**.81,math.sin(t))
            Q.append((x0+a*math.cos(rot)-b*math.sin(rot),y0+a*math.sin(rot)+b*math.cos(rot)))
        for d in (-.32,.65):
            A.extend((x,y,shell_top(x,y)+d) for x,y in Q)
        i0=len(A);A.extend(((x0,y0,shell_top(x0,y0)-.32),(x0,y0,shell_top(x0,y0)+1.30)))
        for i in range(N):
            k=(i+1)%N;F.extend(((i,k,N+k,N+i),(i0,k,i),(i0+1,i+N,k+N)))
        mesh(c,"Shell_original_integrated_separate_burnt_ash_scute_"+str(j),A,F,m,smooth=True)
def lead_curve():
    return spline(((134.61,0.,46.82),(146.30,-.32,45.90),(171.12,-1.84,39.62),
                   (218.18,-4.92,26.38),(260.11,-15.56,15.28),(305.73,-24.13,10.40),
                   (334.32,-24.47,10.17)),21)
def cord(c,M):
    wood,moss,clay,oat,metal,soft,ink,thread=M
    xaxial(c,"Body_true_forward_open_rope_anchor_bronze_throat",0.,46.82,129.17,136.71,6.62,2.67,metal,65)
    xaxial(c,"Body_tow_anchored_quiet_independent_fixed_back_shoulder",0.,46.82,126.04,129.91,7.22,2.68,wood,64)
    P=lead_curve();Q,D,A,B=grads(P);V,F=tube_v(Q,1.81,18);mesh(c,STEM,V,F,ink,smooth=True)
    S=np.r_[0.,np.linalg.norm(np.diff(Q,axis=0),axis=1).cumsum()]
    for j,m in enumerate((oat,thread,clay)):
        t=math.tau*(S/6.34+j/3.)
        V,F=tube_v(Q+1.663*(A*np.cos(t)[:,None]+B*np.sin(t)[:,None]),.308,9)
        mesh(c,"Pull_independent_braided_surface_twist_"+str(j),V,F,m,smooth=True)
    x,y,z=Q[-1]
    bx(c,"Pull_independent_broad_single_piece_flat_ash_grip",x-1.17,x+31.64,y-9.42,y+9.42,z-3.36,z+3.36,6.38,wood)
    bx(c,"Pull_flat_medallion_inlaid_quiet_cinnamon_thumb_patch",x+5.19,x+25.82,y-6.72,y+6.72,z+3.18,z+4.21,4.11,clay)
    bx(c,"Pull_low_satin_closed_nose_braided_end_cep",x-4.17,x+.52,y-2.42,y+2.42,z-2.58,z+2.58,1.63,thread)
def product(c,M):
    wheels(collection("01 • Independent real two-axle quiet rolling elements",c),M)
    cam_drive(collection("02 • Direct eccentric tail-wag cam and real through-bore follower",c),M)
    torso(collection("03 • Friendly stylized tortoise lower carriage and face",c),M)
    shell(collection("04 • True open shell dome with contrasting wood scute inserts",c),M)
    cord(collection("05 • One attached woven pull lead with a low solid grasp",c),M)

def pbr(N,k):
    rng=np.random.default_rng(95312+k*22121);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,8,N);b=lattice(rng,41,N);c=lattice(rng,107,N);d=lattice(rng,187,N)
    if k==0:
        q=math.tau*(52.*Y+.29*a+.072*b+.318*np.sin(math.tau*(3.*X+1.17*Y)))
        C=(.612,.406,.217);G=.063*a+.057*b+.035*c+.029*d-.211*np.maximum(0.,np.sin(q))**7
    elif k==1:
        C=(.309,.426,.335);G=.052*a+.059*b+.047*c+.027*d
    elif k==2:
        C=(.602,.354,.226);G=.058*a+.044*b+.053*c+.039*d
    else:
        C=(.646,.528,.358);G=.05*a+.05*b+.036*c+.012*d+.031*np.sin(math.tau*(133*Y+.12*b))
    H=G*.207;dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.26)**2+(dy*5.26)**2)
    rgb=np.asarray(C)[None,None,:]*(.969+G[:,:,None])
    nm=np.stack((.5-2.63*dx/z,.5+2.63*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H095_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H095 Mossback "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.435
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m

def materials(out):
    wood=mapped(out,"H095 oiled light golden ash carcass and natural wheel rims",.503,(.612,.406,.217),0)
    moss=mapped(out,"H095 olive pine softly painted wood shell and hub cap",.624,(.309,.426,.335),1)
    clay=mapped(out,"H095 cinnamon low-luster soft rolling rim and cheek",.732,(.602,.354,.226),2)
    oat=mapped(out,"H095 warm biscuit inlay dot and woven cord ply",.69,(.646,.528,.358),3)
    metal=mat("H095 warm copper oxide mechanical axle and cam",.424,(.422,.292,.182),.68)[0]
    soft=mat("H095 matte low friction dark umber bushing and shell insert",.732,(.200,.224,.156),.06)[0]
    ink=mat("H095 espresso opaque stylized eye and braided ground lead",.708,(.224,.144,.088),.026)[0]
    thread=mat("H095 oat warm flax binding and tactile collar",.762,(.462,.365,.255),.043)[0]
    return wood,moss,clay,oat,metal,soft,ink,thread
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H095 Mossback • wooden rolling pull toy",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original wooden tortoise with two genuine rolling axles, rotating cam and bobbing tail, real short lead and true bearings. Geometric modeling, no toy testing or deployment instructions."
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








def around(p,x,z,t):
    a,y,b=p;u=a-x;v=b-z
    return (x+math.cos(t)*u+math.sin(t)*v,y,z-math.sin(t)*u+math.cos(t)*v)
def directional(p,t):
    x,y,z=p
    return (math.cos(t)*x+math.sin(t)*z,y,-math.sin(t)*x+math.cos(t)*z)
def proof(W,ray):
    def r(n,p,d,L):
        Q=ray(n,p,d,L);return np.asarray(Q) if Q is not None else None
    Ax=[];W0=[];tw=[]
    for label,x in (("Front",F_X),("Rear",R_X)):
        for s in (-1,1):
            a=label+"_fixed_integral_bearing_actual_bore_"+str(s);b=label+"_roll_true_continuous_steel_axle"
            u=r(a,(x,s*33.1,WR),(0.,0.,1.),9.9);v=r(b,(x,s*33.1,WR),(0.,0.,1.),9.9)
            if u is None or v is None or not .44<u[2]-v[2]<.51:raise ValueError("actual bore must surround real rotating independent axle")
            if r(a,(x,s*33.18-12.41,WR),(0.,1.,0.),25.83) is not None:
                raise ValueError("literal drilled through bearing opening must stay open")
            Ax.append(float(u[2]-v[2]))
            n=label+"_roll_independent_cinnamon_quiet_round_tyres_"+str(s)
            P=W[n];z=float(P[:,2].min())
            if abs(z)>1.e-4 or abs(P[:,2].max()-2.*WR)>1.e-4:raise ValueError("matching actual physical rolling circle and contact")
            W0.append(z)
    a=r(GUIDE,(R_X,0.,49.12),(0.,1.,0.),10.)
    b=r(PLUNGER,(R_X,0.,49.12),(0.,1.,0.),10.)
    if a is None or b is None or not .405<a[1]-b[1]<.46:raise ValueError("actual plunger cannot physically run in guide")
    p=R_X;y=0.
    a=r("Follower_translate_wide_lower_flat_eccentric_contact",(p,y,35.13),(0.,0.,1.),10.)
    b=r("Follower_translate_axial_upper_flat_tortoise_skid_lift",(p,y,68.29),(0.,0.,-1.),12.)
    if a is None or b is None or abs(a[2]-WR-CR)>.014 or abs(b[2]-SKID0)>.014:
        raise ValueError("actual flat lower eccentric contact and tail lift pad not seated")
    Z=[];V=[];U=[]
    for f in np.linspace(0.,360.,53):
        F=float(f);d=math.radians(F);x,zz=phase_vec(F)
        o=around((x,0.,68.88),R_X,WR,-d);u=directional((0.,0.,-1.),-d)
        p0=r(ECCENTRIC,o,u,43.)
        if p0 is None:raise ValueError("real eccentric lost touch along entire verified phase")
        z=around(p0,R_X,WR,d)[2]
        w=z-(a[2]+offset_y(F))
        if abs(w)>.012:raise ValueError("mechanism phase: actual cam/slide mating "+str((f,w)))
        q=tail_rot(F)
        o=around((R_X,0.,51.2),T_X,T_Z,-q);u=directional((0.,0.,1.),-q)
        k=r("Tail_actual_fold_copper_flat_exact_level_underside_skid",o,u,18.)
        if k is None:raise ValueError("tail rocker real broad foot no longer touches follower")
        X=around(k,T_X,T_Z,q)
        d0=X[2]-(b[2]+offset_y(F))
        if abs(d0)>.007:raise ValueError("calculated motion does not match actual tail contact "+str((F,d0)))
        Z.append(float(z));V.append(math.degrees(q));U.append(float(d0))
    T=[]
    for s in (-1,1):
        n="Tail_fixed_real_hinge_inboard_ear_"+str(s)
        u=r(n,(T_X,s*15.4,T_Z),(0.,0.,1.),8.3)
        a0=r("Tail_fixed_captive_full_through_pivot_pin",(T_X,s*15.4,T_Z),(0.,0.,1.),9.1)
        if u is None or a0 is None or not .40<u[2]-a0[2]<.46:raise ValueError("tail has no real captive hinged pivot")
        T.append(float(u[2]-a0[2]))
    if r("Body_true_forward_open_rope_anchor_bronze_throat",(125.,0.,46.82),(1.,0.,0.),16.) is not None:
        raise ValueError("actual tow lead bore is filled")
    q=r(STEM,(139.,-5.37,46.58),(0.,1.,0.),10.)
    if q is None:raise ValueError("braided lead not actually attached through forward anchor")
    return {"four_true_axle_bore_radial_gaps_mm":[round(v,6) for v in Ax],
            "four_exact_coplanar_grounded_rolling_rims":len(W0),
            "physical_front_and_rear_axles_diameter_mm":AX*2.,
            "actual_cam_eccentric_single_axis_sampled_phases":53,"actual_cam_plunger_vertical_swing_mm":round(max(Z)-min(Z),6),
            "actual_tail_rocker_rotation_span_deg":[round(min(V),6),round(max(V),6)],
            "largest_tail_skid_contact_residual_mm":round(max(abs(k) for k in U),8),
            "true_tail_pivot_bore_clearance_mm":round(min(T),6),"actual_open_pull_cord_anchor":True,
            "actual_braided_centerline_mm":round(float(np.linalg.norm(np.diff(lead_curve(),axis=0),axis=1).sum()),6),
            "geometric_comparison_no_toy_safety_validation":True}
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
            if (n in (ECCENTRIC,GUIDE,"Tail_actual_fold_hollow_central_hinge_eye","Body_true_forward_open_rope_anchor_bronze_throat")
                or "bearing_actual_bore" in n or "quiet_round_tyres" in n) and E!=0:
                raise ValueError("actual bearing or cam through opening lost "+n)
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"actual_physical_geometric_motion":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H095 Mossback")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H095 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.497,-.471,.339),(.088,-.007,.054),.542,.86),
 "pull":((.523,-.433,.287),(.087,-.006,.069),.532,.83),
 "profile":((.066,-.628,.167),(.109,-.006,.065),.595,.74),
 "tailup":((-.225,-.298,.183),(-.077,-.018,.067),.251,.88),
 "taildown":((-.225,-.298,.183),(-.077,-.018,.067),.251,.88),
 "mechanism":((-.262,-.234,.160),(-.071,-.013,.058),.211,.90),
 "sole":((.140,-.309,-.219),(.012,.004,.046),.381,.84),
 "cord":((.376,-.191,.189),(.206,-.014,.042),.297,.89)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def phase(v):return {"pull":38.1,"tailup":90.,"taildown":-90.,"mechanism":-53.62}.get(v,0.)
def pose(sc,v):
    f=phase(v);q=math.radians(f)
    for o in sc.objects:
        if o.type!="MESH":continue
        n=o.name
        if n.startswith(("Rear_roll_","Front_roll_")):
            x=R_X if n.startswith("Rear") else F_X
            M=tr(x,0.,WR)@Matrix.Rotation(q,4,"Y")@tr(-x,0.,-WR)
            o.matrix_world=M@o.matrix_world
        if n.startswith("Follower_translate_"):
            o.matrix_world=tr(0.,0.,offset_y(f))@o.matrix_world
        if n.startswith("Tail_actual_fold_"):
            M=tr(T_X,0.,T_Z)@Matrix.Rotation(tail_rot(f),4,"Y")@tr(-T_X,0.,-T_Z)
            o.matrix_world=M@o.matrix_world
        if v=="pull" and n.startswith("Pull_"):
            M=tr(134.61,0.,46.82)@Matrix.Rotation(math.radians(-14.82),4,"Y")@tr(-134.61,0.,-46.82)
            o.matrix_world=M@o.matrix_world
        if v=="mechanism" and (n.startswith("Shell_") or n.startswith("Rear_roll_") and n.endswith("_-1")
                               or n.startswith("Rear_roll_actual_small_round_olive_wheel_inlay_-1_")
                               or n.startswith("Body_round_quiet_light_ash_side_structural_suspension_beam_-1")
                               or n.startswith("Body_independent_lower_narrow_sage_shoulder_inlay_-1")):
            o.hide_render=True
def photo(c,v):
    dark=mat("Photo only warm unglazed charcoal moss floor",.864,(.119,.146,.121))[0]
    wall=mat("Photo only distant forest taupe shaded softly",.903,(.199,.198,.168))[0]
    a,b=(243.,265.) if v=="sole" else (-29.,-.154)
    bx(c,"Photo only large quiet wood-grey background plane",-1210.,1270.,-1340.,1250.,a,b,28.6,dark)
    if v not in ("mechanism","sole"):
        bx(c,"Photo only soft room background plane without a visible cutoff",-1290.,1380.,449.,522.,-.12,711.,41.8,wall)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm charcoal room and dry toy form witness",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.24
    sc.world=bpy.data.worlds.new("Photo only soft warm home daylight")
    sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.537,.511,.457,1.);q.inputs["Strength"].default_value=.35
    lights=((-.142,-.342,.449),(.443,-.069,.355),(.079,.335,.338),(.170,-.242,.147))
    target=((-.079,-.015,.064),(.135,-.007,.095),(.063,.014,.059),(-.041,.004,.046))
    if a.view=="sole":
        lights=tuple((x,y,-z) for x,y,z in lights)
        target=tuple((x,y,.044) for x,y,z in target)
    for i,(n,w,W,H,c) in enumerate((
        ("downside warm morning side window revealing curved shell and tail",66.8,.255,.324,(1.,.919,.808)),
        ("clean cool outline on short braided lead and copper axle",39.4,.148,.276,(.829,.948,1.)),
        ("subdued warm rear reflectance on feet and shell contrasts",26.1,.189,.231,(1.,.904,.777)),
        ("small neutral soft fill close to circle and real eccentric",11.3,.143,.201,(.971,.904,.842)))):
        bpy.ops.object.light_add(type="AREA",location=lights[i]);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,target[i])
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
