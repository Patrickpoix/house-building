"""Peel Finch | H390 long reach household litter grabber, soft blunt jaws.

Original manual dry display prop with real geometric hinge eyes and a paired
short linkage between the shared yoke and cushioned jaws. No force, safety,
lifting capability, fit, use, or hardware construction claims.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H390"
REFS=("https://usa.ungerglobal.com/product/niftynabber/ ; "
      "https://www.ungerglobal.com/au/products/litter-picking-and-reaching-aids/niftynabber-trigger-grip")
O={}
Z0=.0321
YP=.368
XP=.021
LINK_Z=.0453
LINK_LENGTH=.0403
FORK="Stationary ochre front yoke carrier"
TUBE="Continuous real hollow anodized long reach rail"
ROD="Long visible dry moving bar"
YOKE="Visible twin-link sliding crosshead"
TAIL="Orbit loop rear dry palm frame"
S=("Left","Right")
SS=(-1,1)
A=(" hinged finger shell"," actual jaw pivot eye"," inner cushion tongue"," jaw soft blunt scooped pad"," offset crank tail"," moving upper jaw crank pin")
LINK=(" lower double-bored narrow draw link"," inner draw link head"," outer draw link head")

def E(t):
    t=np.clip(t,0.,1.)
    return t*t*t*(t*(t*6-15)+10)

def cat(P,shape=.5,n=52):
    Q=[np.asarray(v,dtype=float) for v in P];Q=[2*Q[0]-Q[1],*Q,2*Q[-1]-Q[-2]]
    R=[]
    for i in range(len(Q)-3):
        A,B,C,D=Q[i:i+4]
        v=(0.,np.linalg.norm(B-A)**shape,np.linalg.norm(C-B)**shape,np.linalg.norm(D-C)**shape)
        t0,t1,t2,t3=np.cumsum(v)
        t=np.linspace(t1,t2,n,endpoint=False)[:,None]
        A1=(t1-t)/(t1-t0)*A+(t-t0)/(t1-t0)*B
        A2=(t2-t)/(t2-t1)*B+(t-t1)/(t2-t1)*C
        A3=(t3-t)/(t3-t2)*C+(t-t2)/(t3-t2)*D
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2
        B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3
        R.extend((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    R.append(Q[-2])
    return np.asarray(R)

def resample(P,step=.00118):
    q=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    r=np.linspace(0.,q[-1],1+int(q[-1]/step))
    V=np.stack([np.interp(r,q,p) for p in P.T],axis=1)
    return r,V


def corner(W,H,r,i,N=28):
    r=min(r,W*.94,H*.94)
    q=(i//N)%4;a=pi*.5*(q+(i%N)/(N-1))
    return ((W-r)*(1 if q in (0,3) else -1)+r*cos(a),(H-r)*(1 if q in (0,1) else -1)+r*sin(a))

def stack(P,fn,ring=112,c=True):
    V=[fn(p,j) for p in P for j in range(ring)];F=[];U=[]
    J=len(P)
    for i in range(J if c else J-1):
        a=(i+1)%J
        for j in range(ring):
            k=(j+1)%ring;F.append((i*ring+j,i*ring+k,a*ring+k,a*ring+j))
            U.append(((j/ring,i/J),((j+1)/ring,i/J),((j+1)/ring,(i+1)/J),(j/ring,(i+1)/J)))
    if not c:
        for i in (0,J-1):
            f=len(V);V.append(tuple(np.mean(V[i*ring:(i+1)*ring],axis=0)))
            for j in range(ring):
                k=(j+1)%ring;F.append((i*ring+j,i*ring+k,f))
                U.append(tuple((.5+.45*cos(2*pi*t/ring),.5+.45*sin(2*pi*t/ring)) for t in (j,k))+((.5,.5),))
    return V,F,U

def around_x(P,y,z,N=140,c=True):
    return stack(P,lambda p,i:(p[0],y+p[1]*cos(2*pi*i/N),z+p[1]*sin(2*pi*i/N)),N,c)

def frame(V):
    T=np.gradient(V,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    b=np.cross(T[0],(0.,0.,1.))
    if np.linalg.norm(b)<.15:b=np.eye(3)[np.argmin(np.abs(T[0]))]
    b-=T[0]*np.dot(b,T[0]);b/=np.linalg.norm(b)
    N=[]
    for t in T:
        b=b-t*np.dot(b,t);b/=np.linalg.norm(b);N.append(b.copy())
    N=np.asarray(N);return N,np.cross(T,N)

def tubular(a,V,W,H,N=44,inner=None):
    X,Y=frame(V);u=np.linspace(0.,2*pi,N,endpoint=False)
    def r(wa,ha):
        return (V[:,None,:]+X[:,None,:]*np.asarray(wa)[:,None,None]*np.cos(u[None,:,None])+
                Y[:,None,:]*np.asarray(ha)[:,None,None]*np.sin(u[None,:,None])).reshape(-1,3)
    J=len(V);K=J*N;Z=r(W,H)
    if inner is not None:Z=np.vstack((Z,r(inner,inner)))
    verts=[tuple(v) for v in Z];F=[];UV=[]
    for layer in range(1 if inner is None else 2):
        for i in range(J-1):
            for j in range(N):
                k=(j+1)%N;f=(i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j)
                F.append(tuple(layer*K+t for t in f[::1 if layer==0 else -1]))
                u0=((j/N,i/(J-1)),((j+1)/N,i/(J-1)),((j+1)/N,(i+1)/(J-1)),(j/N,(i+1)/(J-1)))
                UV.append(u0[::1 if layer==0 else -1])
    for i in (0,J-1):
        if inner is None:
            w=len(verts);verts.append(tuple(V[i]))
        for j in range(N):
            k=(j+1)%N
            if inner is None:
                F.append((i*N+j,i*N+k,w));p=(.5,.5)
            else:
                F.append((i*N+j,i*N+k,K+i*N+k,K+i*N+j));p1=(.18,.44);p2=(.19,.46)
            UV.append(((.5+.45*cos(2*pi*j/N),.5+.45*sin(2*pi*j/N)),(.5+.45*cos(2*pi*k/N),.5+.45*sin(2*pi*k/N)))+
                      ((p,) if inner is None else (p1,p2)))
    return verts,F,UV

def line(P,w,h=None,step=.0025):
    a,V=resample(cat(P),step)
    return tubular(a,V,np.full(len(a),w),np.full(len(a),h if h is not None else w),36)

def axial_z(P,x,y,N=84,closed=False):
    return stack(P,lambda p,i:(x+p[1]*cos(2*pi*i/N),y+p[1]*sin(2*pi*i/N),p[0]),N,closed)

def section(P,N=92,closed=False):
    return stack(P,lambda p,i:(p[1]*cos(2*pi*i/N),p[0],Z0+p[2]*sin(2*pi*i/N)),N,closed)

def grip():
    P=[(0.,-.352,Z0),(0.,-.389,Z0+.0014),(0.,-.435,Z0+.0061),(0.,-.461,Z0+.0226),
       (0.,-.459,Z0+.0534),(0.,-.433,Z0+.0785),(0.,-.396,Z0+.0800),(0.,-.368,Z0+.0655),
       (0.,-.356,Z0+.0420),(0.,-.346,Z0+.0142)]
    a,V=resample(cat(P),.00164);u=a/a[-1]
    w=.0122+.0030*np.sin(pi*u)**2
    h=.0072+.0026*np.sin(pi*u)**2
    return tubular(a,V,w,h,54)

def grip_pad():
    P=[(0.,-.460,Z0+.0380),(0.,-.452,Z0+.0619),(0.,-.432,Z0+.0790),
       (0.,-.400,Z0+.0809),(0.,-.378,Z0+.0715)]
    a,V=resample(cat(P),.00118);u=a/a[-1]
    v=.77+.23*np.sin(pi*u)**.38
    return tubular(a,V,v*(.0163+.00025*np.cos(66*pi*u)),v*(.01068+.00029*np.cos(66*pi*u)),54)

def tail_cap():
    return section(((-.366,.0116,.0084),(-.3622,.0141,.0101),(-.3495,.0149,.0103),
                    (-.3419,.0149,.0103),(-.3391,.0119,.0087)),92)

def lever():
    P=[(0.,-.355,Z0+.0088),(0.,-.371,Z0+.0151),(0.,-.386,Z0+.0196),(0.,-.405,Z0+.0204),
       (0.,-.424,Z0+.0217),(0.,-.433,Z0+.0290)]
    a,V=resample(cat(P),.00132);u=a/a[-1];v=1.-.22*E((u-.72)/.28)
    return tubular(a,V,v*(.00945+.00078*sin(.4)),v*(.0049+.0007*np.sin(pi*u)),50)

def rail():
    return section(((-.346,.00713,.00495),(-.345,.00665,.00448),(.323,.00665,.00448),(.3247,.0071,.005),
                    (.3247,.0092,.0066),(.3224,.0107,.0079),(-.3444,.0107,.0079),(-.346,.00974,.00705)),110,True)

def dryrod():
    return section(((-.349,.00288,.00218),(-.346,.00319,.00259),(.3383,.00319,.00259),
                    (.3396,.00284,.00239)),66)

def seam_band(y):
    return section(((y-.004,.01006,.00768),(y-.0029,.01002,.00760),(y+.0029,.01002,.0076),
                    (y+.00442,.01008,.0077),(y+.00442,.0110,.00845),(y+.0025,.0118,.0091),
                    (y-.0020,.0118,.0091),(y-.004,.0111,.00851)),92,True)

def front():
    return section(((.309,.0088,.0061),(.313,.0136,.0083),(.322,.01675,.00882),(.332,.0188,.00915),
                    (.342,.0182,.00882),(.348,.0151,.00750),(.351,.01078,.00592)),96)

def branch(s,upper):
    z0=Z0+(.00999 if upper else -.00999)
    P=[(0.,.329,z0),(s*.0101,.3407,z0),(s*.0175,.3511,z0),(s*.0202,.3625,z0),(s*.021,.3675,z0)]
    a,V=resample(cat(P),.00103);u=a/a[-1]
    return tubular(a,V,.0051+.00191*E(u),.00285+.00018*E(u),42)

def foot_eye(s,upper):
    zs=Z0+(.0100 if upper else -.0100)
    P=((zs-.0033,.00464),(zs-.0027,.00429),(zs+.0028,.00429),(zs+.0033,.00464),
       (zs+.0033,.00823),(zs+.0023,.00932),(zs-.0024,.00934),(zs-.0033,.00841))
    return axial_z(P,s*XP,YP,82,True)

def pin(x,y,z,r,h):
    return axial_z(((z-h,r*.81),(z-h+.00072,r),(z+h-.00065,r),(z+h,r*.78)),x,y,72)

def ring(x,y,z,r,outer,th):
    return axial_z(((z-th,r+.00030),(z-th+.00046,r),(z+th-.00046,r),(z+th,r+.00030),
                    (z+th,outer-.00044),(z+th-.00075,outer),(z-th+.00073,outer),(z-th,outer-.00043)),x,y,76,True)

def arm(s):
    P=[(s*.0239,.3741,Z0),(s*.0328,.3868,Z0+.00073),(s*.0486,.4057,Z0+.00199),
       (s*.0547,.4264,Z0+.00183),(s*.0460,.4437,Z0-.00005),(s*.0380,.4484,Z0-.0009)]
    a,V=resample(cat(P),.00110);u=a/a[-1]
    return tubular(a,V,.0064-.0024*E(u),.0058-.0016*E(u),48)

def grip_pad_front(s,pad):
    P=[(s*.0591,.4202,Z0-.00091),(s*.0574,.4329,Z0+.00026),(s*.0495,.4437,Z0+.00004),
       (s*.0383,.4503,Z0-.00084),(s*.0338,.4483,Z0-.00148)]
    if not pad:
        P=[(x+s*.0026,y-.00181,z-.00033) for x,y,z in P]
    a,V=resample(cat(P),.00091);u=a/a[-1]
    c=.7+.3*np.sin(pi*u)**.58
    return tubular(a,V,c*(.0069 if pad else .00342),c*(.0066 if pad else .0044),48)

def joint(s,a=0.):
    qx=-s*.0107;qy=-.0104
    u=s*a
    return s*XP+qx*cos(u)-qy*sin(u),YP+qx*sin(u)+qy*cos(u)

def slide_y(a=0.):
    x,y=joint(1,a)
    return y-sqrt(LINK_LENGTH**2-x*x)

def tail_jaw(s):
    x,y=joint(s)
    P=[(s*XP,YP,Z0+.0028),(s*(XP-.0064),YP-.0052,Z0+.00346),(x,y,Z0+.00456)]
    a,V=resample(cat(P),.00068);u=a/a[-1]
    return tubular(a,V,.0034+.0011*E(u),.00388+.00013*E(u),40)

def cross():
    y=slide_y()
    P=[(0.,y+.0053,LINK_Z),(0.,y-.0038,LINK_Z),(0.,y-.0127,LINK_Z-.00411),(0.,y-.0287,Z0+.0016)]
    a,V=resample(cat(P),.00123);u=a/a[-1]
    return tubular(a,V,.00455+.00072*np.sin(pi*u),.0028+.0006*np.sin(pi*u),46)

def link(s):
    x,y=joint(s);Y1=slide_y()
    P0=np.asarray((0.,Y1,LINK_Z));P1=np.asarray((x,y,LINK_Z))
    D=(P1-P0)/LINK_LENGTH
    V=np.asarray([P0+D*.0042,P0+D*.012,P0+D*.023,P1-D*.00423])
    V[:,2]+=s*np.asarray((.00244,.00248,.0014,.00013))
    a,V=resample(cat(V),.000905);u=a/a[-1]
    return tubular(a,V,.00238+.00062*E(u),.00112+.00042*E(u),40)

def section_ornament(u):
    z=Z0+.012
    return axial_z(((z-.008,.0029),(z-.005,.0032),(z-.0018,.00265)),0.,u,53)

@lru_cache(maxsize=1)
def specs():
    Q=[(TAIL,grip(),"olive",2),("Matte broad grip overmold",grip_pad(),"dark",2),
       ("Closed tail rail capture collar",tail_cap(),"olive",2),("Soft recessed inner palm lever",lever(),"clay",2),
       (TUBE,rail(),"metal",0),(ROD,dryrod(),"bronze",2),(FORK,front(),"clay",2),
       ("Subtle center oval radius trace",section_ornament(.335),"bronze",2),(YOKE,cross(),"olive",2),
       ("Central shared link pin",pin(0.,slide_y(),LINK_Z,.00210,.0057),"bronze",2)]
    for k,y in enumerate((-.317,.287)):
        Q.append((f"Anodized seam end sleeve {k+1}",seam_band(y),"olive",0))
    for s,p in zip(SS,S):
        x,y=joint(s)
        Q.extend(((p+" fixed upper cheek stem",branch(s,True),"clay",2),
                  (p+" fixed lower cheek stem",branch(s,False),"clay",2),
                  (p+" fixed upper through-eye",foot_eye(s,True),"clay",0),
                  (p+" fixed lower through-eye",foot_eye(s,False),"clay",0),
                  (p+" large retained axle",pin(s*XP,YP,Z0,.00409,.0160),"bronze",2),
                  (p+A[0],arm(s),"olive",2),(p+A[1],ring(s*XP,YP,Z0,.00429,.00981,.00602),"olive",0),
                  (p+A[2],grip_pad_front(s,False),"dark",2),(p+A[3],grip_pad_front(s,True),"clay",2),
                  (p+A[4],tail_jaw(s),"olive",2),(p+A[5],pin(x,y,LINK_Z-.0063,.0021,.0092),"bronze",2),
                  (p+LINK[0],link(s),"metal",2),
                  (p+LINK[1],ring(0.,slide_y(),LINK_Z+s*.00243,.00230,.00513,.00104),"metal",0),
                  (p+LINK[2],ring(x,y,LINK_Z,.00230,.00491,.00148),"metal",0)))
    return tuple(Q)

def materials(out):
    N=768;Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(390)
    n=rng.normal(size=X.shape)
    cast=.0051*n+.0032*np.sin(2*pi*(X*95+Y*165))
    bar=.0102*np.cos(2*pi*(183*X+.52*np.sin(6*Y)))+.0069*n
    rubber=.0083*n+.0048*np.cos(2*pi*(X*138+Y*181))
    P=(("olive","Warm gray eucalypt molded main body",(.121,.166,.097),.642,.10,cast),
       ("dark","Deep russet tactile soft jaw tongues",(.109,.077,.053),.794,0.,rubber),
       ("clay","Baked clay warm charcoal and ochre fittings",(.409,.140,.080),.692,.02,None),
       ("metal","Anodized sandy light bronze shaft",(.410,.337,.246),.496,.70,bar),
       ("bronze","Satin vintage honey pivot heads",(.342,.202,.107),.432,.66,None))
    O.clear()
    for k,name,c,r,m,v in P:
        a=bpy.data.materials.new(name=name);a.use_nodes=True;a.diffuse_color=(*c,1.)
        n=a.node_tree.nodes["Principled BSDF"];n.inputs["Base Color"].default_value=(*c,1.)
        n.inputs["Roughness"].default_value=r;n.inputs["Metallic"].default_value=m
        n.inputs["Specular IOR Level"].default_value=.202
        if v is not None:
            c=np.clip(np.asarray(c)[None,None,:]+v[:,:,None]*np.asarray((.99,.78,.56)),0.,1.).astype(np.float32)
            im=image_from_values("H390 "+k,c,out/(k+".png"),"sRGB")
            t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=im;t.interpolation="Linear"
            a.node_tree.links.new(t.outputs["Color"],n.inputs["Base Color"])
        O[k]=a

def assess(M,V,pose,touch):
    R=M[TUBE];D=M[ROD];n=0;h=0;w=0;status=[];notch=0
    for t in np.linspace(0.,2*pi,73,endpoint=False)+.002:
        d=(cos(t),0.,sin(t))
        for y in np.linspace(-.313,.287,9):
            a=R.ray_cast((0.,y,Z0),d,.025)[3]
            b=D.ray_cast((0.,y,Z0),d,.015)[3]
            if a is None or b is None or not .00180<a-b<.00350:
                raise ValueError(("real through shaft with separately nested drawbar",t,y,a,b))
            n+=1
    for s,p in zip(SS,S):
        X=s*XP
        for t in np.linspace(0.,2*pi,97,endpoint=False):
            d=(cos(t),sin(t),0.)
            for z in (Z0-.0101,Z0-.003,Z0+.001,Z0+.0117):
                q=M[p+(" fixed lower through-eye" if z<Z0-.0061 else " fixed upper through-eye" if z>Z0+.0061 else A[1])]
                a=q.ray_cast((X,YP,z),d,.013)[3]
                b=M[p+" large retained axle"].ray_cast((X,YP,z),d,.013)[3]
                if a is None or b is None or not .00018<a-b<.00022:raise ValueError(("pivot collar through bore apart from solid pin",p,z,t,a,b))
                w+=1
    for n0 in (TAIL,"Matte broad grip overmold"):
        t=M[n0]
        for y in np.linspace(-.427,-.390,14):
            for z in np.linspace(Z0+.032,Z0+.0633,13):
                if t.ray_cast((-.031,y,z),(1,0,0),.062)[0] is not None:
                    raise ValueError(("true palm-loop section should transmit ray",n0,y,z))
                h+=1
    P0=[]
    for a in np.linspace(0.,.308,25):
        Y1=slide_y(a)
        for s in SS:
            x,y=joint(s,a)
            if not abs(np.hypot(x,y-Y1)-LINK_LENGTH)<1.e-9:
                raise ValueError(("two links must share one sliding center",s,a))
            notch+=1
        u,v=(pose(p+A[3],a) for p in S)
        if u.overlap(v):raise ValueError(("rounded jaw pads cannot pass through each other",a))
        c0=[pose(p+A[0],a) for p in S]
        if c0[0].overlap(c0[1]):raise ValueError(("paired finger shells cross",a))
        x1=(pose(p+A[3],a,True) for p in S)
        L,R0=x1;gap=R0[:,0].min()-L[:,0].max()
        P0.append(float(gap))
        if gap<.003 or len(P0)>1 and gap>=P0[-2]-1.e-6:
            raise ValueError(("closed-position aperture and taper",a,gap))
    if M[S[0]+LINK[0]].overlap(M[S[1]+LINK[0]]) or M[S[0]+LINK[1]].overlap(M[S[1]+LINK[1]]):
        raise ValueError("adjacent dry linkage levels must remain separate at the common carrier")
    for p in S:
        for a,b in ((p+A[0],p+A[1]),(p+A[2],p+A[0]),(p+A[2],p+A[3]),(p+A[4],p+A[1]),
                    (p+" fixed upper cheek stem",p+" fixed upper through-eye"),(p+" fixed lower cheek stem",p+" fixed lower through-eye"),
                    (p+LINK[0],p+LINK[1]),(p+LINK[0],p+LINK[2]),(p+A[4],p+A[5])):
            if not touch(a,b):raise ValueError(("unseated ring or jaw laminate",a,b))
    for a,b in ((TAIL,"Matte broad grip overmold"),(TAIL,"Closed tail rail capture collar"),(FORK,TUBE),
                (YOKE,"Central shared link pin")):
        if not touch(a,b):raise ValueError(("unseated inner dry linkage assembly",a,b))
    return {"separate_rod_wall_clearance_rays":n,"true_pivot_open_bore_radial_rays":w,"dry_encased_palm_opening_rays":h,
            "same_length_paired_link_pose_witnesses":notch,"rounded_opposed_non_interpenetrating_jaw_poses":len(P0),
            "open_and_nearclosed_dry_cushion_gap_mm":[round(P0[0]*1e3,6),round(P0[-1]*1e3,6)]}

def arm_geometry_pose(o,angle,verts=False):
    s=-1 if o.name.startswith(S[0]) else 1
    T=Matrix.Translation((s*XP,YP,0.))
    M=T@Matrix.Rotation(s*angle,4,"Z")@Matrix.Translation((-s*XP,-YP,0.))@o.matrix_world
    xyz=[M@v.co for v in o.data.vertices]
    if verts:return np.asarray([tuple(x) for x in xyz])
    return BVHTree.FromPolygons(xyz,[tuple(p.vertices) for p in o.data.polygons])

def photo_angles(OB,a):
    Y1=slide_y(a);Y0=slide_y()
    for s,p in zip(SS,S):
        T=Matrix.Translation((s*XP,YP,0.))
        R=T@Matrix.Rotation(s*a,4,"Z")@Matrix.Translation((-s*XP,-YP,0.))
        for n in A:
            target=OB[p+n];target.matrix_world=R@target.matrix_world
        x0,y0=joint(s);x1,y1=joint(s,a)
        angle=np.arctan2(y1-Y1,x1)-np.arctan2(y0-Y0,x0)
        R=Matrix.Translation((0.,Y1,0.))@Matrix.Rotation(angle,4,"Z")@Matrix.Translation((0.,-Y0,0.))
        for n in LINK:
            target=OB[p+n];target.matrix_world=R@target.matrix_world
    T=Matrix.Translation((0.,Y1-Y0,0.))
    for n in (YOKE,ROD,"Central shared link pin"):
        o=OB[n];o.matrix_world=T@o.matrix_world
    bpy.context.view_layer.update()

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H390 warm molded shaft and hardware UV")
    d.materials.append(O[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for a,uv in zip(p.loop_indices,U[j]):L.data[a].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def audit_mesh(o,fmt):
    b=bmesh.new()
    b.from_mesh(o.data)
    if fmt!="glb":
        return b
    # glTF splits display normals and UVs into vertex records. Blender's
    # importer only rejoins position+normal. Check canonical geometric
    # connectivity position-exactly without altering the rendered mesh/UVs.
    representative={};mapping={};ix={}
    for v in b.verts:
        p=tuple(v.co)
        if not all(np.isfinite(p)):
            raise ValueError(f"non-finite GLB position in {o.name}")
        q=representative.get(p)
        if q is None:
            representative[p]=v
            ix[v]=len(representative)-1
        else:
            mapping[v]=q
            ix[v]=ix[q]
    faces=set();edge={}
    for face in b.faces:
        f=tuple(ix[v] for v in face.verts)
        key=tuple(sorted(f))
        if len(set(f))!=len(f) or key in faces:
            raise ValueError(f"collapsed or duplicated geometric GLB face in {o.name}")
        faces.add(key)
        for a,c in zip(f,f[1:]+f[:1]):
            h=(min(a,c),max(a,c))
            n,w=edge.get(h,(0,0))
            edge[h]=(n+1,w+(1 if a<c else -1))
    if any(v!=(2,0) for v in edge.values()):
        raise ValueError(f"geometric GLB seam not closed or inconsistently wound in {o.name}")
    if mapping:
        bmesh.ops.weld_verts(b,targetmap=mapping)
        if len(b.verts)!=len(representative) or len(b.faces)!=len(faces) or len(b.edges)!=len(edge):
            raise ValueError(f"exact GLB adjacency restoration changed geometry in {o.name}")
    return b

def audit(out,fmt):
    _,OB=load(out,fmt);target={n:k for n,g,m,k in specs()}
    if set(OB)!=set(target):raise ValueError(f"expected isolated long-reach grabber: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid litter-grabber component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (120.<dm[0]<139. and 900.<dm[1]<944. and 93.<dm[2]<116.):
        raise ValueError(f"unexpected household long grabber envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda n,t,as_vertices=False:arm_geometry_pose(OB[n],t,as_vertices),lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated dry grabber components or packed surface maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Dry domestic long-reach handling geometry; no actual strength, load capacity, efficacy or safe behavior claim."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original long-reach household litter grabber dry visible pivots, blunt cushioned arms and shared link geometry. Digital shape only."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view!="paper":return
    photo_angles(OB,.153)
    c=(.415,.348,.293)
    mat=bpy.data.materials.new("Photo only folded light kraft paper")
    mat.use_nodes=True;mat.diffuse_color=(*c,1.)
    q=mat.node_tree.nodes["Principled BSDF"];q.inputs["Roughness"].default_value=.932
    q.inputs["Base Color"].default_value=(*c,1.);O["paper"]=mat
    profile=[(z,r) for z,r in ((.0163,.0082),(.0188,.0154),(.0254,.0196),(.0332,.0206),(.041,.0178),
                           (.048,.0098),(.0492,.0043))]
    def f(p,i):
        z,r=p;a=2*pi*i/72
        s=r*(1.+.113*cos(5*a+z*376)+.119*sin(7*a-z*512))
        return (s*cos(a),.446+s*sin(a),z+.00141*cos(3*a))
    model("Photo only recycled folded paper scale witness",stack(profile,f,72,False),"paper",None)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.012
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.797,-.421,.570),(.003,-.015,.046),1.025,.664,-2.16,.485),
       "jaws":((.215,.477,.261),(.000,.375,.034),.246,.849,-2.24,.171),
       "paper":((.186,.436,.243),(.001,.392,.031),.215,.850,-2.16,.150),
       "palm":((.195,-.431,.204),(0.,-.400,.072),.176,.850,-2.22,.126)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"];k.inputs["Strength"].default_value=.13
    k.inputs["Color"].default_value=(.241,.203,.169,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.1,-.72,.92);l.data.energy=484*side;l.data.size=.79*s0;l.data.size_y=.41*s0;l.data.color=(1.,.914,.832)
        elif l.location.y>0:
            o=(.75,.96,.80);l.data.energy=381*side;l.data.size=.72*s0;l.data.size_y=.43*s0;l.data.color=(.876,.940,1.)
        else:
            o=(1.13,-.43,.45);l.data.energy=158*side;l.data.size=.73*s0;l.data.size_y=.47*s0;l.data.color=(1.,.937,.867)
        if view=="paper":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","jaws","paper","palm"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    q=a.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
