"""H383 'Clove Reach', detachable rigid vacuum crevice nozzle.

Genuine continuous round-to-slit space with two side openings, a soft
rim and an independent socket collar. Scope is dry visual geometry;
no motor or cleaning flow, interchangeability, or fit to branded tools.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H383"
REFS=("https://www.mieleusa.com/product/11607350/long-crevice-nozzle-sfd-10 ; "
      "https://www.dyson.com/support/journey/spare-details.913612-01")
O={}
N=120
TAIL=-.1246
TIP=.1264
A0=.0799
A1=.0937
AA=5.*2*pi/N
B0=.0868
GAP=.0359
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

def xy(P,cx=0.,cy=0.,c=False):
    def f(p,i):
        z,W,H,R=p;a,b=corner(W,H,R,i);return(a+cx,b+cy,z)
    return stack(P,f,c=c)

def xz(P,cx=0.,c=True):
    def f(p,i):
        y,W,H,R,Z=p;a,b=corner(W,H,R,i);return(a+cx,y,Z+b)
    return stack(P,f,c=c)

def disk(P,center,axis="Z",N=84,c=False):
    def f(p,i):
        s,r=p;u=r*cos(2*pi*i/N);v=r*sin(2*pi*i/N);x,y,z=center
        return (x+u,y+v,z+s) if axis=="Z" else (x+u,y+s,z+v)
    return stack(P,f,N,c)

def pill(x,y,z,W,D,H,R,b=.0017):
    P=((-H/2,W-b,D-b,R-b*.6),(-H/2+.2*b,W-.54*b,D-.54*b,R),
       (-H/2+.57*b,W-.14*b,D-.14*b,R),(-H/2+b,W,D,R),
       (H/2-b,W,D,R),(H/2-.57*b,W-.14*b,D-.14*b,R),
       (H/2-.2*b,W-.54*b,D-.54*b,R),(H/2,W-b,D-b,R-b*.6))
    return xy([(z+t,w,h,r) for t,w,h,r in P],x,y,False)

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


# x, transverse half-width, half-thickness, center height, and soft
# circle-to-rounded rectangle blend. Meter dimensions strictly visual.
A=np.asarray(((TAIL,.01951,.01951,.0238,1.),(-.1243,.01992,.01992,.0238,1.),
 (-.1234,.0202,.0202,.0238,1.),(-.11905,.02033,.02033,.0238,1.),(-.1079,.02078,.02072,.02379,.998),
 (-.0979,.02089,.02058,.02364,.987),(-.08453,.02042,.01984,.0233,.975),
 (-.07183,.01949,.01749,.02244,.939),(-.0606,.01875,.01541,.02172,.863),
 (-.04895,.01834,.01334,.02083,.804),(-.03244,.01748,.01127,.01967,.767),
 (-.01631,.01677,.00952,.01848,.703),(.000,.01612,.00784,.01749,.665),
 (.0154,.01568,.00666,.01657,.657),(.03217,.01552,.00586,.01594,.656),
 (.05039,.01546,.00523,.01548,.653),(.07090,.01538,.00495,.01505,.650),
 (.09070,.01532,.00477,.01481,.650),(.1088,.01533,.00475,.01471,.649),
 (.1199,.01537,.00480,.01466,.649),(.12523,.01526,.00468,.01462,.650),(TIP,.01496,.00438,.01459,.656)))
I=np.asarray(((TAIL,.01678,.01678,.0238,1.),(-.1240,.01649,.01649,.0238,1.),
 (-.1211,.01641,.01641,.0238,1.),(-.1105,.01639,.01639,.0238,1.),(-.1025,.01636,.01635,.02376,.999),
 (-.0941,.01632,.01629,.02361,.995),(-.0884,.01629,.01622,.02346,.989),
 (-.0852,.01615,.01608,.02339,.984),(-.0824,.01562,.01551,.02323,.963),
 (-.0761,.01528,.01479,.02277,.933),(-.0624,.01499,.01245,.02200,.872),
 (-.0484,.01472,.01079,.02096,.802),(-.0332,.01438,.00869,.01991,.763),
 (-.0167,.01403,.00724,.01864,.704),(.000,.01361,.00585,.01753,.664),
 (.0150,.01348,.00497,.01664,.655),(.03230,.01339,.00433,.01597,.651),
 (.0500,.01338,.00389,.01551,.648),(.07042,.01336,.00366,.01506,.646),
 (.08904,.01333,.00348,.01484,.643),(.1076,.01329,.00342,.01474,.643),
 (.1197,.01333,.00340,.01468,.641),(.1254,.01349,.00353,.01463,.649),(TIP,.01370,.00366,.01459,.656)))
EX=(TAIL,-.1243,-.1234,-.124,-.1211,-.0852,-.0824,A0,A1,.0789,.0812,.08223,.0845,.0872,.0898,.0923,.0949,.1199,.1254,.12523,TIP)
GRID=sorted(set(EX+tuple(float(x) for x in np.linspace(TAIL,TIP,136))+
                tuple(float(x) for x in A[:,0])+tuple(float(x) for x in I[:,0])))

def hermite(p,x):
    X=p[:,0];V=p[:,1:];S=np.diff(V,axis=0)/np.diff(X)[:,None];D=np.zeros_like(V)
    D[0]=S[0];D[-1]=S[-1]
    ok=(S[:-1]*S[1:])>0
    den=S[:-1]+S[1:]
    D[1:-1]=np.divide(2*S[:-1]*S[1:],den,out=np.zeros_like(den),where=ok)
    k=max(0,min(len(X)-2,int(np.searchsorted(X,x,side="right"))-1));w=X[k+1]-X[k];t=(x-X[k])/w
    return (2*t**3-3*t*t+1)*V[k]+(t**3-2*t*t+t)*w*D[k]+(-2*t**3+3*t*t)*V[k+1]+(t**3-t*t)*w*D[k+1]

@lru_cache(maxsize=1024)
def dimensions(x,i):
    return hermite((A,I)[i],x)

def side_nearest(u):
    s=int(round(u/pi));return s*pi,u-s*pi

def shaped(x,a,i):
    root,d=side_nearest(a)
    if abs(d)<AA+.165 and A0-.0045<x<A1+.0045:
        q=max(0.,min(1.,(x-A0)/(A1-A0)))
        goal=.194+.144*sqrt(max(0.,1.-max(0.,abs(q-.5)-.27)**2/.23**2))
        e=float(E((x-A0+.0045)/.0045)*E((A1+.0045-x)/.0045))
        a=root+d+d*(goal/AA-1.)*e*(1.-float(E((abs(d)-AA)/.165)))
    u=cos(a);v=sin(a)
    W,H,z,n=dimensions(x,i)
    wave=(.000071*cos(6*a+.14))*float(E((x+.063)/.046)*E((.123-x)/.012))
    Y=(W+wave)*np.sign(u)*abs(u)**n
    Z=(H+wave*.7)*np.sign(v)*abs(v)**n
    rake=.00491*float(E((x-.108)/.0184))*((Z/(H+1e-9)) if i==0 else (Z/(A[-1,2]+1e-9)))
    return(float(x+rake),float(Y),float(z+Z))

def main_shell():
    V=[]; F=[]; UV=[]; edges={};R=len(GRID);M=R*N
    for i in (0,1):
        for x in GRID:
            for j in range(N):
                V.append(shaped(x,j*2*pi/N,i))
    for k,(x,y) in enumerate(zip(GRID,GRID[1:])):
        for j in range(N):
            q=(j+1)%N;_,d=side_nearest((j+.5)*2*pi/N)
            if A0<=x<A1 and abs(d)<AA:continue
            a=k*N+j;b=k*N+q;c=(k+1)*N+q;d=(k+1)*N+j
            ff=(a,b,c,d);uv=((j/N,(x-TAIL)/(TIP-TAIL)),((j+1)/N,(x-TAIL)/(TIP-TAIL)),
                              ((j+1)/N,(y-TAIL)/(TIP-TAIL)),(j/N,(y-TAIL)/(TIP-TAIL)))
            F.extend((ff,tuple(k+M for k in ff[::-1])));UV.extend((uv,uv[::-1]))
            for i,j0 in zip(ff,ff[1:]+ff[:1]):
                if (j0,i) in edges:del edges[j0,i]
                else:edges[i,j0]=1
    layer={}
    def L(i,k):
        key=(i,k)
        if key in layer:return layer[key]
        P=np.asarray(V[i]);Q=np.asarray(V[i+M]);t=(.333333,.666666)[k]
        R0=(1.-t)*P+t*Q
        row=i//N;X=GRID[row]
        if row==0:R0[0]-=.00023
        elif row==len(GRID)-1:R0[0]+=.00036
        else:
            ang=2*pi*(i%N)/N
            u=side_nearest(ang)[1]/AA
            if abs(u)<1.01:R0[2]-=.00012*np.sign(u)
        j0=len(V);V.append(tuple(R0));layer[key]=j0;return j0
    for a,b in edges:
        R0=[a,L(a,0),L(a,1),a+M];R1=[b,L(b,0),L(b,1),b+M]
        for k in range(3):
            F.append((R1[k],R0[k],R0[k+1],R1[k+1]))
            UV.append(((.14,.16+k*.2),(.83,.16+k*.2),(.83,.36+k*.2),(.14,.36+k*.2)))
    used=sorted({i for f in F for i in f});remap={i:j for j,i in enumerate(used)}
    return [V[i] for i in used],[tuple(remap[i] for i in f) for f in F],UV

def collar():
    P=((- .11242,.02015),(-.11230,.02079),(-.11168,.02144),(-.11057,.02198),
       (-.10924,.02220),(-.10644,.02225),(-.10314,.02226),(-.09983,.02226),
       (-.09663,.02191),(-.09521,.02125),(-.09493,.02083),(-.09511,.02031),
       (-.09690,.02026),(-.10855,.02009),(-.11175,.02009))
    return around_x(P,0.,.02376,152,True)

def key_band():
    P=((- .1087,.02203),(-.1085,.02224),(-.1081,.0225),(-.1074,.02269),
       (-.10601,.02269),(-.10556,.02252),(-.10541,.02226),(-.10552,.02198))
    return around_x(P,0.,.02376,142,True)

def soft_toe():
    P=((.1171,0.,-.00050),(.1171,0.,.00013),(.11811,0.,.00045),(.11910,0.,.00061),
       (.1220,0.,.00067),(.1247,0.,.00063),(.12604,0.,.00056),(.1263,0.,.00001),
       (.12618,0.,-.00041),(.12595,0.,-.00061),(.12430,0.,-.00056),(.12122,0.,-.00049))
    def f(p,i):
        x,l,b=p;a=2*pi*i/120;xx,y,z=shaped(x,a,0)
        return(xx,y+b*cos(a),z+b*sin(a))
    return stack(P,f,120,True)

def runner(s):
    P=[]
    for t in np.linspace(0.,1.,45):
        x=-.052+.044*t
        a=.69+.177*t+.050*sin(pi*t)
        if s<0:a=pi-a
        x,y,z=shaped(x,a,0)
        P.append((x,y+cos(a)*.00014,z+sin(a)*.00014))
    return line(P,.00067,.00052,.00105)

def specs():
    return [("one solid molded enclosing wall round-to-slot and paired reliefs",main_shell(),"olive",-4),
            ("warm satin attachment collar, open continuous grip",collar(),"clove",0),
            ("fine brass radius registration ring",key_band(),"brass",0),
            ("soft co-molded terminal clean edge brow",soft_toe(),"rubber",0),
            ("molded left tactile thumb crease",runner(-1),"deep",2),
            ("molded right tactile thumb crease",runner(1),"deep",2)]

def mat(n,c,r,m=0.,img=None,spec=.24):
    a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    p=a.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.)
    p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
    p.inputs["Specular IOR Level"].default_value=spec
    if img is not None:
        q=a.node_tree.nodes.new("ShaderNodeTexImage");q.image=img;q.interpolation="Linear"
        a.node_tree.links.new(q.outputs["Color"],p.inputs["Base Color"])
    return a

def materials(out):
    N=640;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(383)
    p=rng.normal(0.,.0049,(N,N))+.0032*np.cos(2*pi*(y*54.0+x*.8))+.0016*np.sin(2*pi*(x*101.8-y*11.4))
    q=rng.normal(0.,.0042,(N,N))+.0060*np.sin(2*pi*(y*49.0+.23*np.cos(x*7.3)))+.0038*np.cos(2*pi*(x*56.0+y*2.1))
    def tex(n,c,T):
        A=np.clip(np.asarray(c)[None,None,:]+T[:,:,None]*np.asarray((.96,.78,.48)),0.,1.).astype(np.float32)
        return image_from_values("H383 original "+n,A,out/(n+".png"),"sRGB")
    O.clear()
    O.update(olive=mat("Clove tincture light olive rigid housing",(.231,.253,.140),.579,.075,tex("dusty-olive-micromold",(.231,.253,.140),p)),
             clove=mat("Dry clay attachment release warm grain",(.375,.144,.080),.615,.14,tex("burnt-ochre-grip",(.375,.144,.080),q)),
             brass=mat("Fine antique champagne metal registration",(.301,.190,.096),.509,.61),
             rubber=mat("Suede-like softened dusty cocoa toe",(.139,.089,.056),.796,img=tex("matte-cocoa-toe",(.139,.089,.056),p*1.36),spec=.147),
             deep=mat("Deep moss raised tactile lines",(.109,.122,.069),.698,spec=.172))
def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H383 axial crevice bore and satin zone UV")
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







def assess(T,V,hit):
    name="one solid molded enclosing wall round-to-slot and paired reliefs"
    B=T[name];toe=T["soft co-molded terminal clean edge brow"];C=T["warm satin attachment collar, open continuous grip"]
    def ray(m,o,d,a=1.):
        v,_,_,k=m.ray_cast(o,d,a)
        return None if v is None else k
    open_=0;wall=0;vent=0;G=[];mount=0;mouth=[]
    for y in np.linspace(-.0098,.0098,19):
        for z in np.linspace(.01300,.01620,11):
            for m in (B,toe,C):
                if ray(m,(.142,y,z),(-1.,0.,0.),.295) is not None:
                    raise ValueError(f"through slit closed by skin, collar or soft tip {y,z}")
            open_+=1
        if ray(B,(.142,y,.01884),(-1.,0.,0.),.030) is None:
            raise ValueError(f"positive thin tip wall witness lost {y}")
        wall+=1
    for x in np.linspace(.08215,.09115,16):
        for z in np.linspace(.01428,.01538,9):
            for s in (-1,1):
                if ray(B,(x,.0235*s,z),(0.,-s,0.),.047) is not None:
                    raise ValueError(f"paired side relief bore blocked {x,z,s}")
                vent+=1
    for x in (.0715,.0753,.0963,.1010):
        for z in (.01438,.01488,.01538):
            if any(ray(B,(x,.024*s,z),(0.,-s,0.),.050) is None for s in (-1,1)):
                raise ValueError("vent positive wall control is absent")
            wall+=2
    r0=.01593  # inert round witness only; not a commercially compatible interface
    for x in np.linspace(-.1224,-.0897,17):
        W,H,z,n=dimensions(float(x),1)
        for a in np.linspace(0.,2*pi,32,endpoint=False):
            p=(x,0.,z);d=(0.,cos(a),sin(a))
            v=ray(B,p,d,.022)
            if v is None or not .00030<v-r0<.00074:
                raise ValueError(f"geometric round section not consistently open {x,a,v}")
            G.append(v-r0)
    for y in np.linspace(.01568,.01591,8):
        for a in np.linspace(-.16,.16,7):
            p=(-.133,y,.02365+a*.008)
            q=ray(B,p,(1.,0.,0.),.078)
            if q is None or not -.0851<-.133+q<-.0682:raise ValueError(f"female socket visual stop missing {p,q}")
            mount+=1
    for t in (-.123,-.083,-.045,.000,.047,.068,.101,.1177):
        W,H,z,n=dimensions(t,1)
        xx=ray(B,(t,0.,z),(0.,1.,0.),.027);zz=ray(B,(t,0.,z),(0.,0.,1.),.023)
        if xx is None or zz is None or abs(xx-W)>5e-4 or abs(zz-H)>4.e-4:
            raise ValueError(f"internal shape-section transitions lost {t,xx,zz,W,H}")
        mouth.append((round(t*1.e3,3),round(xx*2.e3,4),round(zz*2.e3,4)))
    for a,b in ((name,"warm satin attachment collar, open continuous grip"),
                ("warm satin attachment collar, open continuous grip","fine brass radius registration ring"),
                (name,"soft co-molded terminal clean edge brow"),(name,"molded left tactile thumb crease"),
                (name,"molded right tactile thumb crease")):
        if not hit(a,b):raise ValueError(f"floating geometric fit interface {a,b}")
    R=np.vstack(list(V.values()));R=R[(R[:,0]>.0434)&(R[:,0]<.167)]
    D=GAP/2-float(np.max(abs(R[:,1])))
    if not .00171<D<.00280:raise ValueError("stage-only crevice witness no longer clears at sides")
    return {"whole_round_to_crevice_axial_rays":open_,"two_real_lateral_vents_rays":vent,"material_positive_ray_controls":wall,
            "socket_round_gauge_samples":len(G),"dry_generic_gauge_radial_clearance_mm":[1.e3*min(G),1.e3*max(G)],
            "socket_stop_rays":mount,"throat_sections_x_width_height_mm":mouth,
            "stage_only_narrow_furniture_side_clearance_mm":D*1.e3}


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
    if set(OB)!=set(target):raise ValueError(f"expected only standalone crevice nozzle groups: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid crevice nozzle component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (251.<dm[0]<267. and 44.<dm[1]<48. and 44.<dm[2]<48.):
        raise ValueError(f"unexpected nozzle envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("standalone geometry or three packed finish bitmaps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("unpowered appearance must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Dry geometry only; no connection fit, airflow, vacuum hardware or cleaning performance."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original standalone vacuum crevice accessory; actual open narrow throat and paired reliefs. Empty static dry presentation, no connection compatibility or performance claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)







def stage(OB,view):
    if view!="gap":return
    O["floor_piece"]=mat("Stage-only darker walnut threshold witness",(.119,.066,.038),.845,spec=.144)
    O["seat_piece"]=mat("Stage-only upholstered edge witness, warm ash",(.328,.221,.135),.854,spec=.145)
    model("H383 stage only flat walnut side to open channel",pill(.108,-.0520,.00933,.0646,.0520-GAP/2,.01866,.0064,.00145),"floor_piece",2)
    model("H383 stage only cloth edge to open channel",pill(.108,.0544,.0220,.0646,.0544-GAP/2,.041,.0067,.00152),"seat_piece",2)
    o=O["seat_piece"]
    o.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=.24
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.00085
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.073,.051,.039,1.);p.inputs["Roughness"].default_value=.902
    p.inputs["Specular IOR Level"].default_value=.135
    V={"hero":((.186,-.231,.133),(.0007,.000,.0192),.300,.82,-2.15,.192),
       "slot":((.208,-.070,.065),(.1019,.0001,.0153),.104,.86,-2.19,.107),
       "socket":((-.217,-.067,.093),(-.0988,.0008,.022),.127,.92,-2.19,.117),
       "gap":((.248,-.192,.162),(.0577,.0009,.0246),.314,.93,-2.20,.184)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.151;k.inputs["Color"].default_value=(.247,.206,.172,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-.97,-.74,1.01);l.data.energy=501*side;l.data.size=.89*s0;l.data.size_y=.45*s0;l.data.color=(1.,.903,.808)
        elif l.location.y>0:
            o=(.79,1.02,.88);l.data.energy=377*side;l.data.size=.70*s0;l.data.size_y=.46*s0;l.data.color=(.881,.932,1.)
        else:
            o=(1.16,-.55,.43);l.data.energy=152*side;l.data.size=.92*s0;l.data.size_y=.43*s0;l.data.color=(1.,.933,.84)
        if view=="slot":o=(o[0]*1.05,o[1]*.85,o[2]*.69)
        if view=="socket":o=(-o[0],o[1],o[2])
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","slot","socket","gap"),default="hero")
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
