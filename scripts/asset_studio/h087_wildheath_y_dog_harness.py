"""H087 • Wildheath, original Y-front dog body harness.
The product has a padded dorsal bridge, a distinct Y front, fitted underside
bridge, independently adjustable shoulder/girth, and real release clips.
Digital visual concept only. No pet-fit, loading or escape prevention claim.
The abstract fitting form and complementary snap are photo stage only.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h004_house_number import circle,annulus

ID="H087"
REFS=("https://ruffwear.com/products/front-range-everyday-dog-harness",
      "https://www.blue-9.com/products/bhb",
      "https://www.blue-9.com/pages/balance-harness-fitting")
VIEWS=("hero","fit","front","back","buckle","release","adjust","clip")
BACK="Back_padded_dorsal_spine_bridge"
STERNUM="Front_sculpted_padded_sternum_and_belly_bridge"
RING_D="Back_attached_closed_leash_D_ring"
RING_F="Front_independent_closed_leash_D_ring"
F_R=3.19
CLIP_CY=49.07;CLIP_CZ=160.88;CLIP_CX=104.87
WITHDRAW=40.8;PINCH=4.19
INNER_V=15.72;INNER_W=4.03
WINDOW=(8.46,21.73)
BAND_W=23.1
GIRTH_Y=49.07
TORSO_SLICES=((-139.0,37.,109.,175.),(-127.0,51.,93.,195.),(-108.,63.,82.,210.),
              (-78.,75.,66.,220.),(-47.,88.,57.,224.),(0.,92.,46.,226.),
              (48.,93.,44.,225.),(91.,88.,50.,219.),(124.,73.,62.,205.))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","fit","front","back","buckle","release","adjust","clip"),default="hero")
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
def polyblock(c,n,P,a,b,m,fn=None):
    return geom(c,n,*blank(P,flat(a),flat(b)),m,fn)
def box(c,n,x0,x1,y0,y1,a,b,r,m,fn=None):
    return polyblock(c,n,rounded(x0,x1,y0,y1,r),a,b,m,fn)
def fit(x):
    t=max(0.,min(1.,x));return t*t*(3.-2.*t)
def norm(V):
    d=np.linalg.norm(V,axis=-1,keepdims=True)
    return V/np.maximum(1.e-12,d)
def spline(P,N=10):
    Q=np.asarray(P,dtype=float);R=[]
    S=np.diff(Q,axis=0);L=np.linalg.norm(S,axis=1)
    A=np.r_[L[0],L];B=np.r_[L,L[-1]]
    T=norm(np.vstack((S[0],Q[2:]-Q[:-2],S[-1])))*np.minimum(A,B)[:,None]
    for i,(a,b) in enumerate(zip(Q,Q[1:])):
        for t in np.linspace(0.,1.,N,endpoint=False):
            z=3*t*t-2*t*t*t;u=t**3-2*t*t+t;v=t**3-t*t
            R.append((1.-z)*a+z*b+u*T[i]+v*T[i+1])
    R.append(Q[-1])
    return np.asarray(R)
def outer_vector(Q):
    return norm(np.stack((Q[:,0]/97.,(Q[:,1]+13.)/172.,(Q[:,2]-138.)/95.),axis=-1))
def frames(P,D=None,closed=False):
    Q=np.asarray(P,dtype=float)
    if closed:V=np.roll(Q,-1,axis=0)-np.roll(Q,1,axis=0)
    else:V=np.vstack((Q[1]-Q[0],Q[2:]-Q[:-2],Q[-1]-Q[-2]))
    T=norm(V);H=outer_vector(Q) if D is None else norm(np.tile(D,(len(Q),1))) if np.ndim(D)==1 else norm(np.asarray(D))
    H=norm(H-(H*T).sum(axis=1)[:,None]*T)
    S=norm(np.cross(H,T));N=norm(np.cross(T,S))
    return Q,T,S,N
CROSS=((-1.,-.5),(-.92,-.84),(-.78,-1.),(.78,-1.),(.92,-.84),(1.,-.5),
       (1.,.5),(.92,.84),(.78,1.),(-.78,1.),(-.92,.84),(-1.,.5))
def band(c,n,P,w,d,m,D=None,closed=False):
    Q,T,S,N=frames(P,D,closed);K=len(Q);L=len(CROSS)
    w=np.broadcast_to(np.asarray(w,dtype=float),(K,));d=np.broadcast_to(np.asarray(d,dtype=float),(K,))
    C=np.asarray(CROSS)
    V=(Q[:,None,:]+S[:,None,:]*C[None,:,0:1]*w[:,None,None]*.5+
                   N[:,None,:]*C[None,:,1:2]*d[:,None,None]*.5).reshape((-1,3)).tolist()
    F=[];UV=[]
    p=np.r_[0.,np.linalg.norm(np.diff(Q,axis=0),axis=1).cumsum(),0.]
    p[-1]=p[-2]+np.linalg.norm(Q[0]-Q[-1])
    for i in range(K if closed else K-1):
        k=(i+1)%K
        for j in range(L):
            h=(j+1)%L
            F.append((i*L+j,i*L+h,k*L+h,k*L+j))
            UV.append(((p[i]/77.9,j/L),(p[i]/77.9,(j+1)/L),(p[i+1]/77.9,(j+1)/L),(p[i+1]/77.9,j/L)))
    if not closed:
        for i in (0,K-1):
            q=tuple(i*L+j for j in range(L));q=q[::-1] if i==0 else q
            F.append(q);UV.append(tuple((C[j%L][0]*.5+.5,C[j%L][1]*.5+.5) for j in q))
    o=geom(c,n,V,F,UV,m)
    for p0 in o.data.polygons:p0.use_smooth=bool(len(p0.vertices)==4)
    return o
def wrap_normals(Q,side):
    V=np.vstack((Q[1]-Q[0],Q[2:]-Q[:-2],Q[-1]-Q[-2]))
    return norm(np.cross(norm(V),np.asarray(side)))
def profile(q,stops):
    return np.interp(np.linspace(0.,1.,len(q)),[w[0] for w in stops],[w[1] for w in stops])
def fid(s):
    p=np.array((s*CLIP_CX,CLIP_CY,CLIP_CZ))
    A=norm(np.array((s*.209,.047,-.977)))
    b=np.array((s*.966,.06,.221));W=norm(b-np.dot(A,b)*A);B=norm(np.cross(W,A))
    return p,A,B,W
def fx(s):
    p,a,b,c=fid(s)
    return lambda x,y,z:tuple(float(t) for t in (p+x*a+y*b+z*c))
def local_basis(Q,i):
    P,T,S,N=frames(Q)
    return lambda x,y,z:tuple(float(t) for t in (P[i]+x*T[i]+y*S[i]+z*N[i]))
def back_path():
    return spline([(0.,-83.3,231.8),(0.,-70.,236.26),(0.,-38.71,238.14),(0.,4.87,238.5),
                   (0.,47.9,237.11),(0.,70.4,230.98),(0.,81.1,225.8)],10)
def belly_path():
    return spline([(0.,-160.7,132.91),(0.,-159.1,118.08),(0.,-150.47,98.43),(0.,-134.4,77.26),
                   (0.,-111.24,61.64),(0.,-83.88,49.37),(0.,-50.7,41.44),(0.,-19.94,36.02),
                   (0.,13.5,35.61),(0.,43.48,37.15),(0.,57.28,39.96)],10)
def shoulder(s):
    return spline([(s*18.93,-77.18,232.71),(s*33.67,-81.99,232.69),(s*52.14,-88.69,223.04),
                   (s*67.59,-97.75,210.38),(s*80.19,-109.24,191.84),(s*76.09,-123.42,166.11),
                   (s*65.47,-137.19,145.82),(s*46.67,-150.44,130.98),(s*23.7,-158.75,123.26),
                   (s*11.83,-160.17,123.98)],9)
def upper_girth(s):
    f=fx(s)
    return spline([(s*22.23,45.11,234.97),(s*42.66,46.16,230.69),(s*66.38,48.42,217.66),
                   (s*84.17,48.42,200.31),(s*94.41,48.27,188.9),f(-27.16,0.,-.81),f(-23.7,0.,-.94)],9)
def lower_girth(s):
    f=fx(s)
    return spline([f(40.37,0.,-.78),f(45.56,0.,-.91),(s*110.14,47.88,108.81),
                   (s*101.24,44.41,86.46),(s*85.09,41.33,70.54),(s*67.34,37.17,56.2),
                   (s*43.19,35.3,46.44),(s*23.17,38.31,39.51),(s*11.69,42.28,39.02)],9)


def frame(c,n,O,I,a,b,m,f=None):
    N=len(O);V=[(x,y,z) for z in (a,b) for P in (O,I) for x,y in P];F=[];UV=[]
    def face(*q):F.append(q);UV.append(tuple((.5+V[k][0]/60.,.5+V[k][1]/42.) for k in q))
    for i in range(N):
        j=(i+1)%N
        face(i,j,N+j,N+i);face(2*N+j,2*N+i,3*N+i,3*N+j)
        face(j,i,2*N+i,2*N+j);face(N+i,N+j,3*N+j,3*N+i)
    return geom(c,n,V,F,UV,m,f)
def clipname(s,n):
    return ("Right_" if s==1 else "Left_")+n
def receiver(c,n,m,f):
    U=(0.,4.46,WINDOW[0],WINDOW[1],26.61,30.48)
    V=(-18.48,-16.91,-INNER_V,INNER_V,16.91,18.48)
    W=(-5.69,-INNER_W,-2.78,2.78,INNER_W,5.69)
    S=set()
    for i in range(len(U)-1):
        for j in range(len(V)-1):
            for k in range(len(W)-1):
                side=j!=2;edge=k in (0,len(W)-2);win=i==2 and k==2
                if edge or side and not win:S.add((i,j,k))
    P=[];Q=[];UV=[];D={}
    def p(i,j,k):
        u=U[i];v=V[j];w=W[k]
        t=fit((abs(v)-17.3)/1.18)*fit((abs(w)-4.9)/.79)
        R=(u,v-math.copysign(.42*t,v),w-math.copysign(.33*t,w))
        if R not in D:D[R]=len(P);P.append(R)
        return D[R]
    def face(a):
        F=tuple(p(*r) for r in a);Q.append(F);UV.append(tuple((P[i][0]/34.,P[i][1]/40.+.5) for i in F))
    for i,j,k in sorted(S):
        if (i-1,j,k) not in S:face(((i,j,k),(i,j,k+1),(i,j+1,k+1),(i,j+1,k)))
        if (i+1,j,k) not in S:face(((i+1,j,k),(i+1,j+1,k),(i+1,j+1,k+1),(i+1,j,k+1)))
        if (i,j-1,k) not in S:face(((i,j,k),(i+1,j,k),(i+1,j,k+1),(i,j,k+1)))
        if (i,j+1,k) not in S:face(((i,j+1,k),(i,j+1,k+1),(i+1,j+1,k+1),(i+1,j+1,k)))
        if (i,j,k-1) not in S:face(((i,j,k),(i,j+1,k),(i+1,j+1,k),(i+1,j,k)))
        if (i,j,k+1) not in S:face(((i,j,k+1),(i+1,j,k+1),(i+1,j+1,k+1),(i,j+1,k+1)))
    return geom(c,n,P,Q,UV,m,f)
ARM=((-9.,6.5),(-9.,12.1),(-3.,12.8),(5.1,14.2),(8.7,14.4),(11.4,16.2),(13.2,18.45),
     (18.6,18.20),(20.3,16.),(23.11,13.36),(22.94,11.43),(18.11,10.4),(14.82,10.14),
     (9.2,9.8),(2.21,8.6),(-4.2,7.0))
def pinch(u,v,a):
    return math.copysign(abs(v)-a*fit((u+7.1)/23.2),v)
def buckles(c,M):
    moss,liner,ochre,soft,bronze,dark,thread=M
    for s in (-1,1):
        f=fx(s);N=lambda n:clipname(s,n)
        receiver(c,N("Receiver_through_axial_tunnel_and_side_windows"),dark,f)
        frame(c,N("Receiver_fixed_true_web_return_eye"),rounded(29.27,46.19,-17.55,17.55,2.76),
              rounded(33.14,42.26,-12.8,12.8,1.67),-2.39,2.84,dark,f)
        frame(c,N("Plug_body_true_through_eye"),rounded(-28.12,-8.32,-15.52,15.52,2.63),
              rounded(-24.28,-12.38,-12.87,12.87,1.49),-2.83,2.75,ochre,f)
        polyblock(c,N("Plug_central_real_tapered_guide_leaf"),[(-12.5,-3.16),(18.41,-3.01),(22.58,-1.31),
                 (22.58,1.31),(18.62,2.97),(-12.5,3.16)],-1.71,1.71,dark,f)
        for u in (-1,1):
            polyblock(c,N("Plug_spring_release_arm_"+str(u)),[(x,y*u) for x,y in ARM],-1.95,1.95,ochre,f)
            a,b=sorted((u*17.52,u*19.18))
            box(c,N("Plug_independent_finger_rib_"+str(u)),14.39,17.67,a,b,-1.19,1.19,.56,soft,f)
        P=[f(x,0.,z) for x,z in ((-39.43,-2.31),(-31.04,-2.42),(-27.41,-3.79),(-24.83,-4.57),
             (-22.44,-2.9),(-20.79,.61),(-21.58,3.42),(-25.73,4.67),(-32.62,3.75),(-39.82,2.62))]
        _,_,S0,W=fid(s)
        P=spline(P,7)
        band(c,N("Plug_woven_fold_through_male_web_eye"),P,BAND_W,2.11,moss,wrap_normals(P,S0))
        P=[f(x,0.,z) for x,z in ((55.81,-2.18),(48.41,-2.14),(44.14,-3.83),(39.11,-4.36),
             (37.43,-2.44),(36.91,.58),(39.16,3.33),(44.61,4.31),(50.38,3.57),(55.91,2.57))]
        P=spline(P,7)
        band(c,N("Receiver_woven_fold_through_female_web_eye"),P,BAND_W,2.11,moss,wrap_normals(P,S0))
def stitches(c,n,Q,w,h,m,nrm=None,spacing=4.25):
    P,T,S,N=frames(Q,nrm);L=np.r_[0.,np.linalg.norm(np.diff(P,axis=0),axis=1).cumsum()]
    A=[];F=[];UV=[]
    for s in (-1.,1.):
        for d in np.arange(2.31,L[-1]-2.43,spacing):
            i=max(0,min(len(P)-2,int(np.searchsorted(L,d)-1)));t=(d-L[i])/(L[i+1]-L[i])
            def at(B):return (1.-t)*B[i]+t*B[i+1]
            D=norm(at(T));E=norm(at(S));G=norm(at(N))
            X=at(P)+s*E*((1-t)*w[i]+t*w[i+1]-3.52)*.5+G*((1-t)*h[i]+t*h[i+1])*.5
            V,F0,U=blank(rounded(-1.42,1.42,-.335,.335,.124),flat(-.082),flat(.295))
            j=len(A);A.extend(tuple(float(p) for p in (X+x*D+y*E+z*G)) for x,y,z in V)
            F.extend(tuple(j+k for k in f) for f in F0);UV.extend(U)
    geom(c,n,A,F,UV,m)
def ring(c,n,P,r,m):
    Q,T,S,N=frames(P,closed=True)
    M=36;K=len(Q);C=np.arange(M)*math.tau/M
    V=(Q[:,None,:]+S[:,None,:]*np.cos(C)[None,:,None]*r+N[:,None,:]*np.sin(C)[None,:,None]*r).reshape((-1,3)).tolist()
    F=[];UV=[]
    for i in range(K):
        a=(i+1)%K
        for j in range(M):
            k=(j+1)%M;F.append((i*M+j,i*M+k,a*M+k,a*M+j))
            UV.append(((i/K,j/M),(i/K,(j+1)/M),((i+1)/K,(j+1)/M),((i+1)/K,j/M)))
    o=geom(c,n,V,F,UV,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def dorsal_coords():
    R=rounded(-23.2,23.2,-11.69,17.93,8.92)
    return [(x,-16.46+y*.889,249.08+y*.444) for x,y in R]
def front_coords():
    R=rounded(-16.91,16.91,-11.43,12.93,6.31)
    return [(x,-166.84-z*.138,129.48+z) for x,z in R]
def reinforcement(c,M):
    moss,liner,ochre,soft,bronze,dark,thread=M
    ring(c,RING_D,dorsal_coords(),F_R,bronze);ring(c,RING_F,front_coords(),2.89,bronze)
    P=spline([(0.,-40.33,242.18),(0.,-33.01,242.37),(0.,-28.87,244.02),(0.,-28.4,247.21),
              (0.,-21.63,248.94),(0.,-19.37,246.07),(0.,-20.66,243.17),(0.,-31.11,241.54)],9)
    band(c,"Back_stitched_genuine_metal_anchor_eye_return",P,25.26,2.48,moss,wrap_normals(P,(1.,0.,0.)))
    P=spline([(0.,-161.41,111.02),(0.,-166.41,114.54),(0.,-171.12,117.91),(0.,-168.44,122.92),
              (0.,-163.29,125.41),(0.,-159.29,123.7),(0.,-160.94,118.16)],9)
    band(c,"Front_double_folded_true_chest_D_ring_anchor",P,22.4,2.37,moss,wrap_normals(P,(1.,0.,0.)))


def textile(c,M):
    moss,liner,ochre,soft,bronze,dark,thread=M
    P=back_path();W=profile(P,((0.,36.),(.15,68.),(.37,99.),(.71,86.),(.92,62.),(1.,42.)))
    D=profile(P,((0.,5.2),(.32,8.57),(.72,7.85),(1.,4.67)))
    band(c,BACK,P,W,D,ochre,(0.,0.,1.))
    P1=P.copy();P1[:,2]-=2.98;band(c,"Back_separate_soft_dorsal_woven_inner_lining",P1,W*.962,D*.52,liner,(0.,0.,1.))
    stitches(c,"Back_quality_embroidered_actual_edge_crowns",P,W,D,thread,(0.,0.,1.),3.84)
    Q=belly_path();WW=profile(Q,((0.,27.6),(.116,51.5),(.245,69.74),(.43,65.12),(.61,55.1),(.85,54.33),(1.,64.33)))
    ZZ=profile(Q,((0.,4.73),(.26,8.69),(.47,7.32),(.82,5.61),(1.,4.8)))
    band(c,STERNUM,Q,WW,ZZ,ochre)
    V=Q-outer_vector(Q)*2.45
    band(c,"Front_differently_mapped_soft_airmesh_inner_lining",V,WW*.95,ZZ*.57,liner)
    stitches(c,"Front_actual_paired_Y_piping_stitch_crowns",Q,WW,ZZ,thread,None,3.74)
    for s in (-1,1):
        tag=lambda k:clipname(s,k)
        P=shoulder(s)
        band(c,tag("Shoulder_main_continuous_Y_adjustable_woven_web"),P,BAND_W,2.68,moss)
        A=P[27:-19]+outer_vector(P[27:-19])*1.16
        W=profile(A,((0.,22.88),(.32,30.62),(.72,28.49),(1.,23.75)))
        D=profile(A,((0.,2.71),(.32,4.56),(.75,4.91),(1.,2.74)))
        band(c,tag("Shoulder_padded_outer_and_sealed_edges"),A,W,D,soft)
        stitches(c,tag("Shoulder_real_double_row_stitch_crowns"),A,W,D,thread,None,4.16)
        B=upper_girth(s);C=lower_girth(s)
        band(c,tag("Plug_attached_upper_girth_strap_main"),B,BAND_W,2.72,moss)
        band(c,tag("Receiver_attached_lower_girth_strap_main"),C,BAND_W,2.72,moss)
        A=C[26:-10]+outer_vector(C[26:-10])*1.17
        W=profile(A,((0.,21.63),(.34,35.18),(.78,33.19),(1.,24.28)))
        D=profile(A,((0.,2.78),(.44,6.35),(.82,5.22),(1.,3.09)))
        band(c,tag("Lower_girth_comfort_pad_separate"),A,W,D,liner)
        stitches(c,tag("Lower_girth_actual_elastic_piping_stitch_crowns"),A,W,D,thread,None,4.23)
def adjust_locations():
    for s in (-1,1):
        yield (s,0,shoulder(s),19)
        yield (s,1,upper_girth(s),13)
def adjusters(c,M):
    moss,liner,ochre,soft,bronze,dark,thread=M
    for s,j,P,i in adjust_locations():
        b=clipname(s,"Adjust"+str(j));f=local_basis(P,i);_,_,_,N=frames(P)
        frame(c,b+"_two_real_slotted_polymer_side_rails",rounded(-18.73,18.73,-15.87,15.87,3.18),
              rounded(-14.38,14.38,-12.42,12.42,2.06),2.92,7.42,dark,f)
        box(c,b+"_separate_reinforced_center_bridge",-1.62,1.62,-12.71,12.71,2.8,7.43,.64,bronze,f)
        Q=[f(x,0.,z) for x,z in ((-21.11,-.98),(-15.06,-.22),(-10.56,3.08),(-7.58,5.29),
                                (-4.07,8.34),(0.,8.98),(4.08,8.34),(7.94,5.83),(10.59,3.32),
                                (14.82,.82),(20.83,.36))]
        band(c,b+"_actual_threaded_over_under_loose_tail",spline(Q,7),BAND_W-1.41,1.93,moss,N[i])
def pbr(N,k):
    a=np.random.default_rng(874119+k*771)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    q=lattice(a,9,N);r=lattice(a,31,N);s=lattice(a,98,N);t=lattice(a,193,N)
    if k==0:
        L=2*math.pi*(112.*X+1.11*np.abs(np.mod(13.*Y+.17*q,1.)-.5)+.048*r)
        D=.054*np.cos(L)+.041*np.cos(2*np.pi*(129*Y+.081*r))+.043*r+.031*s+.023*t
        C=np.asarray((.294,.389,.313))
    elif k==1:
        L=2*math.pi*(70.*X+.164*q);M=2*math.pi*(93*Y+.138*r+.026*q)
        D=.076*np.cos(L)+.076*np.cos(M)+.028*np.cos(L+M)+.023*r+.029*t
        C=np.asarray((.488,.408,.277))
    else:
        D=.049*q+.043*r+.061*s+.029*t+.027*np.cos(2*np.pi*(163*Y+.093*r))
        C=np.asarray((.561,.303,.204))
    H=D*.246;dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.63)**2+(dy*5.63)**2)
    rgb=C[None,None,:]*(.973+D[:,:,None])
    nm=np.stack((.5-2.815*dx/z,.5+2.815*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H087_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H087 Wildheath "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.59
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    moss=mapped(out,"H087 muted heath green nylon warp and stitched tape",.714,(.294,.389,.313),0)
    liner=mapped(out,"H087 shaded oatmeal-wicker three dimensional lining",.815,(.488,.408,.277),1)
    ochre=mapped(out,"H087 quiet burnt saddle ribstop exterior with fabric grain",.735,(.561,.303,.204),2)
    soft=mat("H087 dark moss elastic padded binding",.719,(.147,.199,.151),.018)[0]
    bronze=mat("H087 warm graphite bronze forged round leash rings",.426,(.397,.259,.145),.66)[0]
    dark=mat("H087 muted pine graphite formed quick release cage",.564,(.115,.157,.127),.084)[0]
    thread=mat("H087 desaturated fine gold workwear topstitch",.651,(.536,.384,.219),.029)[0]
    return moss,liner,ochre,soft,bronze,dark,thread
def product(c,M):
    textile(collection("01 • Shaped Y front and two padded load-spreading body paths",c),M)
    buckles(collection("02 • Left and right independently detachable true quick release joints",c),M)
    adjusters(collection("03 • Four true ladder lock guideways and threaded adjustable returns",c),M)
    reinforcement(collection("04 • Two separate real leash eyes with physical web anchor folds",c),M)

EXPECTED=56
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H087 Wildheath • adjustable Y-front dog body harness",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original cushioned two-clip Y harness with four real sliders and two leash attachment eyes. No animal stand or leash props exported."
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
    def R(n,f,p,d,L=40.):
        O=f(*p);q=f(p[0]+d[0],p[1]+d[1],p[2]+d[2]);v=tuple(b-a for a,b in zip(O,q))
        q=ray(n,O,v,L)
        if q is None:return None
        return tuple(float(t) for t in q)
    def measured(n,f,p,d,L=40.):
        q=R(n,f,p,d,L)
        if q is None:raise ValueError(n+" actual planned geometry missing")
        return q
    M=[];angle=[]
    for s in (-1,1):
        f=fx(s);p,A,B,W=fid(s);N=lambda n:clipname(s,n)
        n=N("Receiver_through_axial_tunnel_and_side_windows")
        if R(n,f,(-2.9,.13,.17),(1,0,0),36.) is not None:
            raise ValueError(n+" real buckle insertion throat blocked")
        for E in (-1,1):
            if R(n,f,(14.12,E*28.11,.07),(0,-E,0),16.91) is not None:
                raise ValueError(n+" real quick release window blocked")
            q=measured(n,f,(5.41,E*27.35,.12),(0,-E,0),19.)
            v=np.dot(np.asarray(q)-p,B);close(abs(v),18.48,.028,"outer side of physical socket next to window")
            n0=N("Plug_spring_release_arm_"+str(E))
            q=measured(n0,f,(15.51,E*24.42,.13),(0,-E,0),12.89)
            h=abs(np.dot(np.asarray(q)-p,B))
            if not 18.14<h<18.5:raise ValueError("actual press-to-release prong not positioned in window")
            M.append(h-INNER_V)
        for n,x in ((N("Plug_body_true_through_eye"),-17.891),(N("Receiver_fixed_true_web_return_eye"),37.93)):
            if R(n,f,(x,.14,9.14),(0,0,-1),20.) is not None:raise ValueError("true physically threaded buckle strap eye blocked")
        for j in np.linspace(0.,WITHDRAW,43):
            Q=[abs(pinch(x,v,PINCH)) for x,v in ARM if 0.<=x-j<=30.48]
            if j<18.0:Q+=[abs(pinch(x,19.18,PINCH)) for x in (14.39,17.67) if x>=j]
            if Q and max(Q)>INNER_V-.52:
                raise ValueError("actuated lugs still hit prong wall during physical pullout")
            if Q:angle.append(INNER_V-max(Q))
    glides=[]
    for s,j,P,i in adjust_locations():
        f=local_basis(P,i);n=clipname(s,"Adjust"+str(j))
        for x in (-7.72,7.72):
            if R(n+"_two_real_slotted_polymer_side_rails",f,(x,.08,13.26),(0,0,-1),18.9) is not None:
                raise ValueError(n+" real ladder glider slot blocked")
            measured(n+"_actual_threaded_over_under_loose_tail",f,(x,.13,17.11),(0,0,-1),20.48)
        b=measured(n+"_separate_reinforced_center_bridge",f,(.02,.14,13.21),(0,0,-1),17.49)
        a=measured(n+"_actual_threaded_over_under_loose_tail",f,(.02,.14,7.53),(0,0,1),8.22)
        _,_,_,N0=frames(P);D=float(np.dot(np.asarray(a)-np.asarray(b),N0[i]))
        if D<.43:raise ValueError("real doubled web tail interpenetrates center bar")
        glides.append(D)
    if ray(RING_D,(.13,-16.46,269.18),(0,0,-1),40.93) is not None or ray(RING_F,(.19,-197.13,129.49),(0,1,0),57.43) is not None:
        raise ValueError("actual either-chest-or-back leash connector eye is blocked")
    for i in range(24):
        t=math.tau*i/24.
        if ray(RING_D,(2.62*math.cos(t),-15.83+2.62*math.sin(t),277.3),(0,0,-1),55.61) is not None:
            raise ValueError("model leash witness wire does not physically pass dorsal attachment ring")
    p=shoulder(1);q=upper_girth(1);r=lower_girth(1)
    L=lambda P:float(np.linalg.norm(np.diff(P,axis=0),axis=1).sum())
    return {"true_y_front_two_paths_mm_each":round(L(p),4),"swept_two_straps_upper_lower_route_mm":round(2*(L(q)+L(r)),4),
          "true_independent_neck_mid_body_adjusters":len(glides),"minimum_inserted_web_clearance_mm":round(min(glides),5),
          "closed_latch_wings_visible_beyond_socket_wall_mm":round(min(M),5),
          "retracted_arm_clearance_all_sampled_u_mm":round(min(angle),5),"release_axial_movement_samples":43,
          "independent_front_and_back_eyes":True,"modeled_leash_pin_diameter_mm":5.24,"no_live_fit_or_strength_claim":True}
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
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if n in (RING_D,RING_F) and E!=0:raise ValueError(n+" truly open leash attachment eye required")
            if "Receiver_through_axial_tunnel" in n and E!=-4:raise ValueError(n+" two trigger openings and central throat required")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"real_clip_route_and_attachments":inspection(lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H087 Wildheath")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed original PBR maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("six embedded images and actual asset-only parts")
    print("H087 QA "+json.dumps(R),flush=True)



def standard_clip_release(sc):
    s=1;p,a,b,c=fid(s);N=lambda n:clipname(s,n)
    bpy.context.view_layer.update()
    for o in sc.objects:
        name=o.name
        if not name.startswith("Right_"):continue
        extent=("Plug_" in name or "Adjust1" in name)
        if not extent:continue
        inv=o.matrix_world.inverted()
        armed="spring_release_arm" in name or "independent_finger_rib" in name
        for v in o.data.vertices:
            Q=np.asarray(tuple(o.matrix_world@v.co))*1000.;x=Q-p
            u,t,w=(float(np.dot(x,k)) for k in (a,b,c))
            if armed:t=pinch(u,t,PINCH)
            weight=fit((u+96.)/72.3) if "upper_girth_strap_main" in name or "Adjust1" in name else 1.
            u-=WITHDRAW*weight
            q=p+a*u+b*t+c*w
            v.co=inv@Vector(tuple(float(k)/1000. for k in q))
        o.data.update()
def pose(sc,view):
    if view=="release":standard_clip_release(sc)
def section_y(y):
    if not TORSO_SLICES[0][0]<=y<=TORSO_SLICES[-1][0]:return None
    for (y0,*a),(y1,*b) in zip(TORSO_SLICES,TORSO_SLICES[1:]):
        if y0<=y<=y1:
            t=fit((y-y0)/(y1-y0))
            return tuple(x*(1.-t)+z*t for x,z in zip(a,b))
    raise ValueError("valid form section")
def torso(c,M):
    V=[];F=[];U=[];K=92;Y=np.linspace(TORSO_SLICES[0][0],TORSO_SLICES[-1][0],61);L=len(Y)
    for y in Y:
        a,lo,hi=section_y(y);r=(hi-lo)*.5;z=(hi+lo)*.5
        for j in range(K):
            q=j*math.tau/K;V.append((a*math.cos(q),y,z+r*math.sin(q)))
    def face(q):
        F.append(tuple(q));U.append(tuple((V[k][0]/197.+.5,(V[k][2])/259.) for k in q))
    for i in range(L-1):
        for j in range(K):
            k=(j+1)%K;h=i*K
            face((h+j,h+k,h+K+k,h+K+j))
    for i in (0,L-1):
        a,lo,hi=section_y(Y[i]);q=len(V);V.append((0.,Y[i],(hi+lo)*.5))
        for j in range(K):
            k=(j+1)%K;z=i*K;face((q,z+j,z+k) if i==0 else (q,z+k,z+j))
    o=geom(c,"Photo only opaque abstract canine padded display torso",V,F,U,M)
    for q in o.data.polygons:q.use_smooth=bool(len(q.vertices)==4)
    for i,(x,y,H) in enumerate(((-54.41,-66.8,93.5),(54.41,-66.8,93.5),(-46.25,99.51,97.08),(46.25,99.51,97.08))):
        box(c,"Photo only low flat mannequin forequarter or support "+str(i),x-15.17,x+15.17,y-20.17,y+21.19,0.,H,13.61,M)
    box(c,"Photo only warm charcoal mounting plate",-84.58,84.58,-106.65,138.8,-3.42,.01,10.42,M)
def clip_photo(c):
    meta=mat("Photo only dark warm satin test snap eye",.382,(.386,.325,.249),.62)[0]
    soft=mat("Photo only oat webbing sample connected to a demonstration eye",.716,(.477,.378,.251))[0]
    Q=[(0.,-1.7+17.73*math.cos(t),266.49+17.73*math.sin(t)) for t in np.arange(90)*math.tau/90.]
    ring(c,"Photo only real linked 5.24 mm reference loop wire",Q,2.62,meta)
    P=spline([(0.,2.28,282.18),(0.,7.71,285.18),(0.,11.62,282.65),(0.,17.08,277.84),
             (0.,28.4,270.07),(0.,49.95,264.13),(0.,68.7,261.84)],9)
    band(c,"Photo only clipped short reference webbing not a second leash asset",P,20.62,2.52,soft,(0.,0.,1.))
CAM={
 "hero":((.375,-.525,.387),(0.,-.019,.140),.417,.90),
 "fit":((.436,-.586,.372),(0.,-.022,.127),.449,1.02),
 "front":((.061,-.641,.288),(0.,-.068,.136),.306,1.02),
 "back":((-.064,.331,.544),(0.,.012,.152),.383,.88),
 "buckle":((.379,-.111,.263),(.103,.049,.157),.167,.91),
 "release":((.379,-.111,.274),(.091,.050,.174),.182,.94),
 "adjust":((.29,-.279,.401),(.060,-.088,.213),.177,.88),
 "clip":((.237,-.211,.408),(.001,-.013,.246),.171,.86)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • shaded home textiles tabletop and fitting proof",sc.collection)
    if a.view=="fit":torso(c,mat("Photo only graphite umber abstract fitting form",.834,(.144,.167,.148))[0])
    if a.view=="clip":clip_photo(c)
    # Leave open abstract harness legs and both loops legible against the warm matte stage.
    zfloor=-3.65 if a.view=="fit" else 31.96
    floor=mat("Photo only dark muted warm clay charcoal tabletop",.83,(.103,.124,.107))[0]
    box(c,"Photo only unbroken studio ground",-2230.,2250.,-2182.,2210.,-26.,zfloor,10.4,floor)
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
    sc.view_settings.exposure=-1.18
    sc.world=bpy.data.worlds.new("Photo only warm low natural light");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.477,.519,.471,1.);q.inputs["Strength"].default_value=.31
    for n,q,w,ws,hs,col,look in (
        ("Low warm soft window illuminates contrasting ribstop panels",(-.255,-.351,.421),53.1,.236,.285,(1.,.881,.738),(0.,-.026,.138)),
        ("Cool narrow contour illuminates side windows in the clip",(.274,-.023,.293),24.3,.096,.189,(.815,.919,1.),(.054,.039,.176)),
        ("Muted amber rear separates D ring and collar from liner",(-.131,.293,.364),23.8,.175,.214,(1.,.906,.783),(0.,.004,.203)),
        ("Least fill across open armhole and wrapped girth",(.078,-.207,.529),11.4,.278,.239,(.935,.946,.881),(0.,-.038,.168))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
