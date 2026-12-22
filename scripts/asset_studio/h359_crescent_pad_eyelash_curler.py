"""H359 original dry display eyelash curler with a genuine crescent press.

Shiseido Eyelash Curler and Shu Uemura iconic product photos evidence the
type (paired handles, raised broad smooth arch, changeable silicone seat).
Original juniper & terracotta grips, satin frames, true slider and slotted
crank. Digital geometry only; no contact with a person, ratings or efficacy.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,struct,sys
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H359"
PH=.300
Y0=.0045
Z0=.048
PY=-.0208
PZ=.0010
YP=Y0+PY
ZP=Z0+PZ
YS=YP+.00068
XL=.0196
YG=.0039
ZG=.0769
ZTOP=.0998
R=.0376
ARC=.486
RS=.000945
YM=-.0101
N=128
M={}

def s_(t):
    q=max(0.,min(1.,t));return q*q*(3.-2.*q)

def dz(t):
    a=-PH*t
    return PY*sin(a)+PZ*cos(a)-PZ

ZPAD=ZTOP-dz(1.)-.000098

def archpos(a,y,z):
    return (R+y)*sin(a),YM+R-(R+y)*cos(a),z+.00062*cos(a/ARC*pi*.5)

def pack(V,F):
    U=[]
    for f in F:
        xx=[V[i][0] for i in f];yy=[V[i][1] for i in f];zz=[V[i][2] for i in f]
        k=[max(xx)-min(xx),max(yy)-min(yy),max(zz)-min(zz)]
        # Increase chart legibility on all narrow rails and faces.
        lo=int(np.argmin(k))
        axes=((1,2),(0,2),(0,1))[lo]
        U.append(tuple((.5+V[i][axes[0]]/.119,
                        (.03+V[i][2]/.123 if axes[1]==2 else .5+V[i][axes[1]]/.080)) for i in f))
    return V,F,U

def crossring(P,jfunc,n=N,wrap=False,end=True):
    V=[jfunc(z,r,2*pi*i/n) for z,r in P for i in range(n)]
    F=[]
    for j in range(len(P) if wrap else len(P)-1):
        k=(j+1)%len(P)
        for a in range(n):
            b=(a+1)%n
            F.append((j*n+a,j*n+b,k*n+b,k*n+a))
    if not wrap and end:
        for j in (0,len(P)-1):
            c=len(V);V.append(tuple(np.mean(V[j*n:(j+1)*n],axis=0)))
            for a in range(n):
                F.append((j*n+a,j*n+(a+1)%n,c))
    return pack(V,F)

def ears(P):
    # Ear clipping for the true concave U channel's end caps (not a fan).
    A=[tuple(p) for p in P];verts=list(range(len(A)));T=[]
    def det(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    sign=1. if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(A,A[1:]+A[:1]))>0 else -1.
    while len(verts)>3:
        for i in range(len(verts)):
            v0,v1,v2=verts[i-1],verts[i],verts[(i+1)%len(verts)]
            a,b,c=A[v0],A[v1],A[v2]
            if sign*det(a,b,c)<1.e-13:continue
            if any(min(sign*det(a,b,A[k]),sign*det(b,c,A[k]),sign*det(c,a,A[k]))>-1.e-14 for k in verts if k not in (v0,v1,v2)):
                continue
            T.append((v0,v1,v2));del verts[i];break
        else:raise ValueError("profile is not simple")
    T.append(tuple(verts));return T

def prismatic(prof,pos,sample=N):
    m=len(prof);V=[]
    for k in range(sample+1):
        a=2*k/sample-1.
        for u,v in prof:V.append(pos(a,u,v))
    F=[]
    for k in range(sample):
        for i in range(m):
            j=(i+1)%m
            F.append((k*m+i,k*m+j,(k+1)*m+j,(k+1)*m+i))
    cap=ears(prof)
    for k in (0,sample):
        F.extend(tuple(k*m+i for i in q) for q in cap)
    return pack(V,F)

def arch():
    # Subtle smooth lower rolling, not a cutting blade.
    p=((- .00118,.00031),(-.00099,.00009),(-.00072,.000015),(-.00037,0.),
       (.00041,0.),(.00079,.00006),(.00107,.00018),(.00122,.00040),
       (.00131,.00121),(.00131,.00317),(.00122,.00369),(.00088,.00410),
       (.00050,.00425),(-.00038,.00425),(-.00082,.00414),(-.00109,.00392),
       (-.00120,.00360),(-.00126,.00294),(-.00126,.00104))
    return prismatic(p,lambda t,y,z:archpos(t*ARC,y*(.92+.08*s_(1.-abs(t))),ZTOP+z),sample=176)

def tray():
    # Actual open-width U, deliberately concave only at the top.
    p=((- .00192,-.00351),(-.00222,-.00333),(-.00233,-.00305),(-.00235,-.00210),
       (-.00231,-.00142),(-.00224,-.00130),(-.00197,-.00125),(-.00177,-.00135),
       (-.00165,-.00163),(-.00161,-.00229),(-.00147,-.00263),(-.00120,-.00275),
       (.00117,-.00275),(.00142,-.00261),(.00154,-.00227),(.00161,-.00157),
       (.00172,-.00136),(.00192,-.00127),(.00212,-.00125),(.00225,-.00136),
       (.00232,-.00161),(.00235,-.00236),(.00231,-.00307),(.00217,-.00333),
       (.00187,-.00351))
    return prismatic(p,lambda t,y,z:archpos(t*(ARC-.0042),y,ZPAD+z),sample=176)

def pad():
    p=((- .00124,-.00287),(-.00152,-.00275),(-.00165,-.00252),(-.00167,-.00193),
       (-.00176,-.00161),(-.00198,-.00126),(-.00197,-.00102),(-.00186,-.00079),
       (-.00162,-.00051),(-.00124,-.00025),(-.00086,-.00008),(-.00048,-.000006),
       (-.00025,0.),(.00026,0.),(.00049,-.000006),(.00086,-.000065),
       (.00119,-.00019),(.00161,-.00049),(.00185,-.00077),(.00196,-.00102),
       (.00196,-.00125),(.00173,-.00161),(.00164,-.00189),(.00163,-.00252),
       (.00149,-.00277),(.00123,-.00287))
    def fn(u,y,z):
        # Integral rounded pad tips; full useful working region remains constant.
        g=s_( (abs(u)-.897)/.104 )
        return archpos(u*(ARC-.0225),y*(1.-.23*g),ZPAD+z-.00034*g)
    return prismatic(p,fn,sample=176)

def path(P,r,n=48,m=6):
    P=np.asarray(P,dtype=float);Q=[];rr=[]
    r=np.asarray(r if not np.isscalar(r) else [r]*len(P),dtype=float)
    for j in range(len(P)-1):
        p=P[j];d=P[j+1]-p
        u=(P[min(len(P)-1,j+2)]-p)*.5
        t=(P[j+1]-P[max(0,j-1)])*.5
        # Unequal consecutive section lengths, tangent limited for the guide and trunnion.
        L=np.linalg.norm(d)*.94
        if np.linalg.norm(t)>L:t=t*L/np.linalg.norm(t)
        if np.linalg.norm(u)>L:u=u*L/np.linalg.norm(u)
        for k in range(m):
            a=k/m;a2=a*a;a3=a*a*a
            Q.append((2*a3-3*a2+1)*p+(a3-2*a2+a)*t+(-2*a3+3*a2)*P[j+1]+(a3-a2)*u)
            rr.append((1.-a)*r[j]+a*r[j+1])
    Q.append(P[-1]);rr.append(r[-1]);Q=np.asarray(Q)
    V=[];F=[];ref=np.asarray((.0,1.,.0))
    for i,p in enumerate(Q):
        tangent=Q[min(i+1,len(Q)-1)]-Q[max(0,i-1)];tangent/=np.linalg.norm(tangent)
        x=np.cross(tangent,ref)
        if np.linalg.norm(x)<1.e-6:x=np.cross(tangent,[1.,0.,0.])
        x/=np.linalg.norm(x);y=np.cross(tangent,x)
        V.extend(tuple(p+rr[i]*(cos(2*pi*a/n)*x+sin(2*pi*a/n)*y)) for a in range(n))
    for j in range(len(Q)-1):
        for a in range(n):
            b=(a+1)%n;F.append((j*n+a,(j+1)*n+a,(j+1)*n+b,j*n+b))
    for j in (0,len(Q)-1):
        c=len(V);V.append(tuple(Q[j]))
        for a in range(n):
            F.append((j*n+a,j*n+(a+1)%n,c))
    return pack(V,F)

def guide(s):
    A=np.asarray(archpos(s*(ARC-.0155),0.,ZTOP+.00205))
    return path((A,(s*.0186,-.0032,.0995),(s*.01917,.00113,.0946),
        (s*XL,YG,.0892),(s*XL,YG,.0855),(s*XL,YG,.0838),
        (s*XL,YG,.0800),(s*XL,YG,.0750),(s*XL,YG,.0712),
        (s*XL,YG,.0683),(s*.0188,.0038,.0637),(s*.0154,.0036,.0578),
        (s*.0101,.0048,.0545),((-.00552,.00755,.04935) if s<0 else (.0082,.00644,.0522))),
        (.00121,.001239,.001161,RS,RS,RS,RS,RS,RS,RS,.00111,.00127,.00131,.00120),m=7)

def collar(s):
    p=((ZG-.00269,.001073),(ZG-.00202,.001073),(ZG+.00209,.001073),
       (ZG+.00271,.001076),(ZG+.00298,.00121),(ZG+.00304,.00148),
       (ZG+.00288,.00172),(ZG+.00246,.00186),(ZG+.00199,.00191),
       (ZG-.00195,.00191),(ZG-.00248,.00186),(ZG-.00285,.00174),(ZG-.00299,.00144))
    return crossring(p,lambda z,r,a:(s*XL+r*cos(a),YG+r*sin(a),z),n=128,wrap=True)

def wing(s):
    A=archpos(s*(ARC-.031),0.,ZPAD-.00318)
    return path((A,(s*.01787,-.00347,ZPAD-.00425),(s*.01806,-.00172,.08535),
                 (s*.01790,.00012,.08145),(s*.01781,.00212,.07854),
                 (s*.017835,.00384,ZG+.0010)),(.00084,.00089,.00091,.00079,.00068,.00064),m=9)

def drive():
    return path(((0.,YS,ZP+.00191),(0.,YS-.00041,.0544),(0.,-.01450,.0641),
                 (0.,-.0137,.0709),(0.,-.01259,.0768),(0.,-.0119,.0827),
                 (0.,-.01025,.08665),(0.,-.01009,ZPAD-.00261)),
                 (.00124,.00112,.00102,.00092,.00088,.00086,.00088,.00096),m=7)

def slot():
    # Capsule in the Y direction, extruded in X: real through-bore and lug.
    p=((- .00167,.00000),(-.00158,-.00012),(-.00134,-.00022),
       (.00134,-.00022),(.00158,-.00012),(.00167,.00000),
       (.00171,.00019),(.00171,.00053),(.00163,.00074),(.00145,.00087),
       (-.00145,.00087),(-.00163,.00074),(-.00171,.00053),(-.00171,.00019))
    # Profile second coordinate controls round bore radius and extension,
    # but has a separate broadened shoulder farther from the center.
    def fn(x,r,a):
        h=.00156+.91*r
        b=.00116+.25*r
        return x,YS+cos(a)*h+(b if cos(a)>0 else -b)*min(1.,abs(cos(a))*70.),ZP+h*sin(a)
    return crossring(p,fn,n=172,wrap=True)

def hub(s):
    XB=s*.00475
    p=((-.00137,.001454),(-.00097,.001454),(.00097,.001454),(.00138,.001458),(.00157,.00156),
       (.00163,.00184),(.00157,.00254),(.00137,.00311),(.00108,.00336),(.00071,.00342),
       (-.00071,.00342),(-.00115,.00328),(-.00145,.00304),(-.00161,.00269),(-.00163,.00178))
    return crossring(p,lambda x,r,a:(XB+x,Y0+r*cos(a),Z0+r*sin(a)),n=128,wrap=True)

def axis(y,z,L=.00716,head=.00250,shaft=.001264):
    p=((-L-.0007,head*.61),(-L-.00062,head*.84),(-L-.00040,head*.96),(-L-.00010,head),
       (-L+.00006,head),(-L+.00023,head*.94),(-L+.00029,shaft),(-L+.00045,shaft),
       (L-.00045,shaft),(L-.00029,shaft),(L-.00023,head*.94),(L-.00006,head),
       (L+.00010,head),(L+.00040,head*.96),(L+.00062,head*.84),(L+.0007,head*.61))
    return crossring(p,lambda x,r,a:(x,y+r*cos(a),z+r*sin(a)),n=96)

def fixed_neck():
    return path(((-.00488,.00593,.04527),(-.00610,.0029,.04146),(-.0082,-.00291,.03504),
                 (-.01022,-.00720,.03112),(-.01131,-.01086,.02863),(-.01324,-.01245,.02647)),
                (.00116,.00124,.00127,.00136,.00139,.00142),m=10)

def moving_neck():
    return path(((.00650,YP+.00028,ZP+.00013),(.00660,-.01206,.04908),
                 (.00624,-.00625,.04992),(.00540,-.0003,.05061),(.00470,.00298,.05094),
                 (.00501,.00155,.04780),(.00565,.00237,.04296),(.00814,.0058,.03508),(.01118,.0096,.03020),
                 (.01353,.01142,.02641)),
                (.00126,.00126,.00136,.00140,.00115,.00112,.00141,.00144,.00147,.00143),m=10)

def loopring(s,skin=False):
    X=.0142*s;Y=-.0136 if s<0 else .0132;Z=.01415
    N=184;J=48
    V=[];F=[]
    for i in range(N):
        a=i*2*pi/N
        w=(1.+.048*cos(2*a)-.031*sin(a))
        b=.01045*w
        h=.01280*w
        x=X+b*cos(a);z=Z+h*sin(a)
        # Padded inner arch is offset inward, with two genuine finger apertures.
        bx=.87*cos(a);bz=.81*sin(a)
        if skin:
            x-=.00107*bx;z-=.00107*bz
        yy=Y+(z-Z)*(.109 if s<0 else -.186)
        for j in range(J):
            b=j*2*pi/J
            wear=1.+(.049*cos(13*a)**6 if skin else 0.)
            r=(.00125 if skin else .001636)*(1.+.087*sin(a))*wear
            V.append((x+bx*r*cos(b),yy+r*sin(b),z+bz*r*cos(b)))
    for i in range(N):
        k=(i+1)%N
        for j in range(J):
            l=(j+1)%J;F.append((i*J+j,i*J+l,k*J+l,k*J+j))
    return pack(V,F)

def parts():
    return [("H359 stationary broad crescent",arch(),"steel",2,"static"),
        ("H359 rising open U cradle",tray(),"bronze",2,"slide"),("H359 removable rose pad",pad(),"pad",2,"slide"),
        ("H359 left precision guide",guide(-1.),"steel",2,"static"),("H359 right precision guide",guide(1.),"steel",2,"static"),
        ("H359 left true sliding bushing",collar(-1.),"bronze",0,"slide"),("H359 right true sliding bushing",collar(1.),"bronze",0,"slide"),
        ("H359 left support wing",wing(-1.),"bronze",2,"slide"),("H359 right support wing",wing(1.),"bronze",2,"slide"),
        ("H359 bowed carriage pusher",drive(),"steel",2,"slide"),("H359 actual slotted drive eye",slot(),"bronze",0,"slide"),
        ("H359 fixed hinge sleeve",hub(-1.),"steel",0,"static"),("H359 moving hinge sleeve",hub(1.),"steel",0,"rotate"),
        ("H359 main stainless hinge pin",axis(Y0,Z0),"bronze",2,"static"),
        ("H359 actuating through pin",axis(YP,ZP,L=.0054,head=.00182,shaft=.000987),"steel",2,"rotate"),
        ("H359 fixed low handle neck",fixed_neck(),"bronze",2,"static"),
        ("H359 moving bell crank handle",moving_neck(),"bronze",2,"rotate"),
        ("H359 fixed open metal finger loop",loopring(-1.),"bronze",0,"static"),
        ("H359 moving open metal finger loop",loopring(1.),"bronze",0,"rotate"),
        ("H359 fixed juniper finger insert",loopring(-1.,True),"moss",0,"static"),
        ("H359 moving cinnamon finger insert",loopring(1.,True),"clay",0,"rotate")]

def materials(out):
    t=out/"textures";t.mkdir()
    u=np.linspace(0.,1.,1280,dtype=np.float32)[None,:];v=np.linspace(0.,1.,384,dtype=np.float32)[:,None]
    A=.390+.040*np.sin(2*pi*(u*.75+v*171))+.052*np.cos(2*pi*(u*1.02-v*133))+.013*np.cos(2*pi*(71*u+96*v))
    B=.495+.045*np.cos(2*pi*(3*u+153*v))+.034*np.sin(2*pi*(122*u-119*v))
    a=image_from_values(ID+" continuous draw marks",A,t/"warm-metal-rough.png","Non-Color")
    b=image_from_values(ID+" gently frosted rose",B,t/"form-silicone-rough.png","Non-Color")
    for k,n,c,r,m,image in [("steel","warm clear stainless",(.488,.430,.360),.39,.885,a),
                           ("bronze","muted old champagne alloy",(.343,.237,.137),.43,.79,a),
                           ("pad","frosted muted rose cushion",(.325,.114,.095),.56,.023,b),
                           ("moss","juniper grip inlay",(.118,.211,.161),.682,.029,None),
                           ("clay","cinnamon grip inlay",(.297,.119,.068),.672,.029,None)]:
        mat=bpy.data.materials.new(ID+" "+n);mat.use_nodes=True;mat.diffuse_color=(*c,1.)
        w=mat.node_tree;p=w.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=mat.diffuse_color;p.inputs["Specular IOR Level"].default_value=.272
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        if image is not None:
            q=w.nodes.new("ShaderNodeTexImage");q.image=image;w.links.new(q.outputs["Color"],p.inputs["Roughness"])
        M[k]=mat

def mesh(n,g,material,chi,tag):
    V,F,U=g
    d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    l=d.uv_layers.new(name="H359 satin and molded UV")
    d.materials.append(M[material])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for i,q in zip(p.loop_indices,U[j]):l.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);o["motion_role"]=tag;o["local_chi"]=chi;return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update();s=bpy.context.scene;return s,{o.name:o for o in s.objects if o.type=="MESH"}

def role(o):
    n=o.name
    q=("slide" if any(k in n for k in ("rising open U","removable rose","sliding bushing","support wing","carriage pusher","slotted drive eye"))
       else "rotate" if any(k in n for k in ("moving hinge sleeve","actuating through pin","moving bell crank","moving open metal","moving cinnamon"))
       else "static")
    if o.get("motion_role",q)!=q:raise ValueError("portable motion role conflicts "+n)
    return q

def pose(a,mode):
    if mode=="static":return Matrix.Identity(4)
    if mode=="slide":return Matrix.Translation((0.,0.,dz(a)))
    P=Vector((0.,Y0,Z0))
    return Matrix.Translation(P)@Matrix.Rotation(-PH*a,4,"X")@Matrix.Translation(-P)

def tree(o,a):
    W=pose(a,role(o))@o.matrix_world
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def get(O,k):
    q=[o for n,o in O.items() if k in n]
    if len(q)!=1:raise ValueError(f"missing or redundant motion component {k}")
    return q[0]

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=21:raise ValueError("wrong number of genuinely independent parts")
    V=[];Weld=0
    for n,o in O.items():
        role(o);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces);expected=0 if any(k in n for k in ("sliding bushing","slotted drive eye","hinge sleeve","finger loop","finger insert")) else 2
        if o.get("local_chi",expected)!=expected:raise ValueError("portable loop topology conflicts "+n)
        v=b.calc_volume(signed=True)
        if chi!=expected or v<=0 or any(not e.is_manifold for e in b.edges) or any(p.calc_area()<1.e-15 for p in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"bad motion part {n,chi,expected,v}")
        V.extend(tuple(o.matrix_world@v.co) for v in o.data.vertices);Weld+=len(b.verts);b.free()
    dm=np.ptp(V,axis=0)*1e3
    if not (49<dm[0]<61 and 25<dm[1]<43 and 102<dm[2]<108):raise ValueError(f"unexpected size {dm}")
    outp=[];sweep=0;handle=[]
    for a in (0.,.125,.25,.375,.5,.625,.75,.875,1.):
        S={k:tree(o,a) for k,o in O.items()}
        k=lambda what:S[get(O,what).name]
        U=k("stationary broad crescent");L=k("rising open U cradle");P=k("removable rose pad")
        if not L.overlap(P) or U.overlap(P) or U.overlap(L):raise ValueError(f"press face clash or separate pad came loose {a}")
        G=k("actual slotted drive eye");pin=k("actuating through pin");D=k("bowed carriage pusher")
        if G.overlap(pin) or not G.overlap(D) or not D.overlap(L) or not pin.overlap(k("moving bell crank handle")):
            raise ValueError(f"moving pin should stay free inside connected slot {a}")
        O0=k("main stainless hinge pin")
        if O0.overlap(k("fixed hinge sleeve")) or O0.overlap(k("moving hinge sleeve")):
            raise ValueError(f"main shoulder contacts bushing wall {a}")
        for t in ("left","right"):
            Q=k(t+" true sliding bushing");R0=k(t+" precision guide");W0=k(t+" support wing")
            if Q.overlap(R0) or W0.overlap(R0) or not Q.overlap(W0) or not W0.overlap(L) or not R0.overlap(U):
                raise ValueError(f"guide, wear ring or support wing binding or not connected {t,a}")
        for q in ("open metal finger loop","finger insert"):
            if q=="finger insert":f0=k("fixed juniper finger insert");f1=k("moving cinnamon finger insert")
            else:f0=k("fixed "+q);f1=k("moving "+q)
            if f0.overlap(f1):raise ValueError(f"two open handles overlap {a,q}")
        g=[]
        for t in np.linspace(-.372,.372,23):
            for r in (-.00024,0.,.00024):
                x,y,_=archpos(t,r,0.)
                p=U.ray_cast((x,y,.084),(0.,0.,1.),.021)[0]
                q=P.ray_cast((x,y,.103),(0.,0.,-1.),.018)[0]
                if p is None or q is None or not p[2]>q[2]:
                    raise ValueError(f"companion crescent pad pressure mesh lacking {a,t,r,p,q}")
                d=(p[2]-q[2])*1e3;g.append(d)
                if (a==0. and not 6.11<d<6.32) or (a==1. and not .067<d<.145):
                    raise ValueError(f"curved working air gap invalid {a,d}")
                sweep+=2
        o_p=pose(a,"rotate")@Vector((0.,YP,ZP))
        for w in np.linspace(0.,2*pi,24,endpoint=False):
            y=o_p[1]+.001016*cos(w);z=o_p[2]+.001016*sin(w)
            if G.ray_cast((-.0028,y,z),(1.,0.,0.),.0056)[0] is not None:
                raise ValueError(f"guide eye through-port has pinched shut {a,w}")
        outp.append([a,dz(a)*1e3,min(g),max(g)])
        p=pose(a,"rotate")@Vector((.0142,.0132,.01415))
        handle.append((p[1]+.0136)*1e3)
    if any(a<=b for a,b in zip(handle,handle[1:])):raise ValueError("handle separation fails to close correctly")
    for p,n in [(get(O,"fixed open metal finger loop"),"fixed"),(get(O,"moving open metal finger loop"),"moving")]:
        T=tree(p,0.);sig=-1. if n=="fixed" else 1.
        for x in (-.004,0.,.004):
            for z in (-.004,0.,.004):
                if T.ray_cast((.0142*sig+x,-.032,.01415+z),(0.,1.,0.),.064)[0] is not None:
                    raise ValueError("blocked actual loop aperture")
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            magic,ver,n,sz,kind=struct.unpack("<4sIIII",f.read(20));J=json.loads(f.read(sz))
        if magic!=b"glTF" or ver!=2 or kind!=0x4e4f534a or len(J.get("meshes",[]))!=21 or len(J.get("images",[]))<2:
            raise ValueError("missing portable PBR geometry")
        if any("bufferView" not in m for m in J["images"]):raise ValueError("unpacked glTF material")
    return {"format":fmt,"parts":len(O),"welded_vertices":Weld,"bounds_mm":np.round(dm,5).tolist(),
            "actual_arch_surface_rays":sweep,"actual_pin_slot_clearance_rays":216,"finger_aperture_rays":18,
            "states_fraction_lift_min_gap_max_gap_mm":outp,
            "ring_handle_front_back_approach_mm":handle,
            "scope":"dry geometric movement; not an efficacy, fit, safety or material behavior claim"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1.
    materials(out);p=[mesh(*a) for a in parts()]
    p[0]["scope"]="Original decorative consumer styling prop: wrist grips, ring linkage and non-cutting removable crescent cradle."
    p[0]["refs"]="https://www.shiseido.com/eyelash-curler-0729238500969.html ; https://www.shuuemura-usa.com/p/iconic-eyelash-curler/10366556/"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=p[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(A),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.121,.089,.063,1.)
    m.inputs["Roughness"].default_value=.90;m.inputs["Specular IOR Level"].default_value=.173
    a=1. if view=="closed" else 0.
    for o in O.values():o.matrix_world=pose(a,role(o))@o.matrix_world
    bpy.context.view_layer.update()
    floor.location.z=min((o.matrix_world@q.co)[2] for o in O.values() for q in o.data.vertices)-.00031
    V={"hero":((.106,-.164,.116),(.0010,-.001,.0520),.134,1.14,-1.50),
       "jaw":((.054,-.073,.133),(.0004,-.004,.0905),.066,.80,-1.67),
       "closed":((.052,-.085,.116),(.0026,-.0056,.0908),.061,.78,-1.65)}
    P,A,S,R,E=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.186
    w.inputs["Color"].default_value=(.244,.199,.160,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            u=(-.104,-.093,.122) if view=="hero" else (-.038,-.037,.032)
            o.data.energy=13.5 if view=="hero" else 2.13
            o.data.size=.095 if view=="hero" else .039;o.data.size_y=.038 if view=="hero" else .016
            o.data.color=(1.,.887,.787)
        elif o.location.y>0:
            u=(.086,.102,.088) if view=="hero" else (.038,.044,.031)
            o.data.energy=8.4 if view=="hero" else 1.23
            o.data.size=.081 if view=="hero" else .033;o.data.size_y=.035 if view=="hero" else .012
            o.data.color=(.867,.936,1.)
        else:
            u=(.093,-.106,.047) if view=="hero" else (.042,-.037,.020)
            o.data.energy=4.36 if view=="hero" else .88
            o.data.size=.074 if view=="hero" else .027;o.data.size_y=.032 if view=="hero" else .015
        o.location=tuple(f+g for f,g in zip(A,u));orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","jaw","closed"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
