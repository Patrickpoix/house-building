"""H379 'Morrow Reed', open-loop rattan carpet beater.

Three genuinely continuous curved reeds with alternating front/back visits,
blind ash tail seat, lapped olive binding, and a usable-looking hanging eye.
Static household prop only; rug swatch is optional illustration, not evidence
for textile performance, wear, load, or impact behavior.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,hypot
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H379"
REFS=("https://www.redecker.de/en/carpet-beater-349400 ; "
      "https://www.hrliving.fi/media/Iris_Hantverk_Catalog.pdf#page=35")
BASE=.0190
O={}

MIDDLE=((- .0064,-.091),(-.0064,-.040),(-.0088,.013),(-.0195,.050),(-.042,.085),(-.063,.116),
        (-.073,.156),(-.0705,.193),(-.061,.227),(-.038,.265),(-.0045,.2854),(.019,.280),
        (.0465,.253),(.0695,.214),(.076,.174),(.0696,.136),(.053,.098),(.027,.061),
        (.0118,.026),(.0065,-.013),(.0065,-.051),(.0065,-.091))
LEFT=((- .0125,-.091),(-.0125,-.040),(-.0163,-.009),(-.0285,.030),(-.052,.060),(-.0912,.089),
      (-.1168,.1255),(-.1289,.167),(-.1228,.2023),(-.105,.2235),(-.0836,.2302),(-.0639,.2178),
      (-.048,.1912),(-.0415,.1637),(-.0479,.140),(-.0569,.113),(-.054,.088),
      (-.0338,.061),(-.0118,.038),(-.0045,.010),(-.00347,-.032),(-.00347,-.091))
RIGHT=tuple((-x*(.989 if y>.042 else 1.),y*(.978 if y>.042 else 1.)-(.0018 if y>.060 else 0.)) for x,y in LEFT)
KEYS=("middle","left","right")
RPATH=(MIDDLE,LEFT,RIGHT)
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

def cross2(x,y):
    return x[...,0]*y[...,1]-x[...,1]*y[...,0]

def events(P):
    arr=[]
    for i in range(len(P)):
        for j in range(i+1,len(P)):
            a,A=P[i];b,B=P[j]
            u=np.diff(A,axis=0);v=np.diff(B,axis=0)
            d=B[None,:-1,:]-A[:-1,None,:]
            q=cross2(u[:,None,:],v[None,:,:])
            t=np.divide(cross2(d,v[None,:,:]),q,out=np.full_like(q,-1.),where=np.abs(q)>1e-12)
            s=np.divide(cross2(d,u[:,None,:]),q,out=np.full_like(q,-1.),where=np.abs(q)>1e-12)
            for m,n in zip(*np.nonzero((t>=0.)&(t<1.)&(s>=0.)&(s<1.))):
                p=A[m]+t[m,n]*u[m]
                if p[1]<.010:continue
                r=float(a[m]+t[m,n]*(a[m+1]-a[m]));z=float(b[n]+s[m,n]*(b[n+1]-b[n]))
                sn=float(abs(q[m,n])/(np.linalg.norm(u[m])*np.linalg.norm(v[n])))
                arr.append((i,j,r,z,tuple(float(k) for k in p),sn))
    return sorted(arr,key=lambda d:(d[0],d[2],d[1],d[3]))

@lru_cache(maxsize=1)
def lay():
    P=tuple(resample(cat(a)) for a in RPATH)
    ev=events(P)
    if not 4<=len(ev)<=8:raise ValueError(f"malformed reed crossing plan: {ev}")
    S={}
    for i in range(len(P)):
        L=sorted((e[2] if i==e[0] else e[3],j,i==e[0]) for j,e in enumerate(ev) if i in e[:2])
        for (_,a,p),(_,b,q) in zip(L,L[1:]):
            # Each strip alternates over and under every ordered visit.
            f=-1 if p==q else 1
            S.setdefault(a,[]).append((b,f));S.setdefault(b,[]).append((a,f))
    sign={}
    for k in range(len(ev)):
        if k in sign:continue
        sign[k]=1;Q=[k]
        while Q:
            a=Q.pop()
            for b,r in S.get(a,[]):
                d=sign[a]*r
                if b in sign:
                    if sign[b]!=d:raise ValueError("non-alternating planar pattern")
                else:sign[b]=d;Q.append(b)
    J=[]
    for i,(a,V) in enumerate(P):
        s=V[:,1]
        b=BASE-.0011*(V[:,0]/.132)**2+.0031*np.sin(.84*pi*np.maximum(0.,s)/.30)+.00035*np.sin(29*s+2.1*i)
        # Socket-end locations change gradually into the centered head plane.
        tail=(1.-E((s+.026)/.055))
        b+=(.00398 if i==0 else 0.)*tail
        # Returning end of each side reed takes a separate lower pocket lane.
        if i>0:
            phase=E((a/a[-1]-.52)/.46)
            b-=.00493*phase*tail
        for k,(m,n,r,z,pt,sn) in enumerate(ev):
            if i not in (m,n):continue
            w=min(.035,.0100/max(.28,sn)+.0034)
            d=np.abs(a-(r if i==m else z));f=(1.-E((d-.73*w)/(.63*w+.0115)))
            b+=(.00286 if i==m else -.00286)*sign[k]*f
        J.append((a,np.column_stack((V,b))))
    return tuple(J),tuple((a,b,r,z,p,s,sign[k]) for k,(a,b,r,z,p,s) in enumerate(ev))
def loops(P,fn,n=96,close=True):
    V=[fn(z,r,2*pi*a/n) for z,r in P for a in range(n)];F=[];U=[]
    J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for j in range(n):
                k=(j+1)%n;F.append((i*n+j,i*n+k,c))
                U.append(tuple((.5+.453*cos(2*pi*t/n),.5+.453*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return V,F,U



def section(a,V,width,depth,tw=0.,power=3.1,N=28):
    T=np.gradient(V,axis=0)
    T=T/np.linalg.norm(T,axis=1)[:,None]
    P=np.column_stack((-T[:,1],T[:,0],T[:,2]*0.))
    P/=np.linalg.norm(P,axis=1)[:,None]
    Q=np.cross(T,P)
    angle=(0.18*np.sin(a*13.+tw)+.115*np.cos(a*24.+tw*.44))[:,None]
    A=P*np.cos(angle)+Q*np.sin(angle);B=Q*np.cos(angle)-P*np.sin(angle)
    t=np.linspace(0.,2*pi,N,endpoint=False)
    # Flattened rounded reed with real narrow longitudinal ridges under a low sheen.
    c=np.sign(np.cos(t))*abs(np.cos(t))**(2/power)
    s=np.sign(np.sin(t))*abs(np.sin(t))**(2/power)
    taper=1.+.019*np.cos(a*87.+tw)+.012*np.cos(a*126.-tw*.6)
    ridge=1.+.013*np.cos(7*t[None,:]+1.4*np.sin(a[:,None]*17.+tw))+.009*np.sin(11*t[None,:]-a[:,None]*16.)
    V0=(V[:,None,:]+ridge[:,:,None]*taper[:,None,None]*
        (c[None,:,None]*A[:,None,:]*np.asarray(width)[:,None,None]/2
         +s[None,:,None]*B[:,None,:]*np.asarray(depth)[:,None,None]/2))
    VV=[tuple(p) for p in V0.reshape(-1,3)];F=[];U=[]
    den=max(a[-1],1e-6)
    for k in range(len(a)-1):
        for j in range(N):
            b=(j+1)%N
            F.append((k*N+j,k*N+b,(k+1)*N+b,(k+1)*N+j))
            U.append(((j/N,float(a[k]/den)),((j+1)/N,float(a[k]/den)),
                      ((j+1)/N,float(a[k+1]/den)),(j/N,float(a[k+1]/den))))
    for k in (0,len(a)-1):
        c0=len(VV);VV.append(tuple(V[k]))
        for j in range(N):
            b=(j+1)%N;F.append((k*N+j,k*N+b,c0))
            U.append(((.5+.46*cos(2*pi*j/N),.5+.46*sin(2*pi*j/N)),
                      (.5+.46*cos(2*pi*b/N),.5+.46*sin(2*pi*b/N)),(.5,.5)))
    return VV,F,U

def reed(i):
    a=lay()[0][i][0];V=lay()[0][i][1];s=V[:,1]
    u=.00370+.00169*E((s+.003)/.060)+.00436*E((s-.020)/.113)
    d=.00295+.00091*E((s+.021)/.098)+.00023*np.sin(7*a+i*.82)
    w=(.98,.935,1.064)[i]
    return section(a,V,u*w,d,.79*i,power=3.25,N=28)

def ash():
    P=((- .392,.0018),(-.39196,.0059),(-.39140,.0082),(-.3893,.0106),(-.3860,.01215),
       (-.3813,.01345),(-.375,.01461),(-.365,.01549),(-.349,.01589),(-.335,.01523),
       (-.321,.01427),(-.299,.01292),(-.275,.01258),(-.245,.01291),(-.210,.01307),
       (-.171,.01293),(-.134,.01297),(-.107,.01451),(-.089,.01631),(-.067,.01836),
       (-.049,.01959),(-.031,.01932),(-.0235,.01892),(-.01956,.01811),(-.01893,.01708),
       (-.01992,.01656),(-.022,.01634),(-.032,.01631),(-.0562,.01630),(-.0790,.01628),
       (-.0949,.01625),(-.1014,.01602),(-.1062,.01449),(-.1092,.01221),(-.1105,.00940),
       (-.1108,.00535),(-.1109,.00185))
    def f(y,r,t):
        w=E((r-.0075)/.0066)
        x=r*(1.037+.020*w*cos(4*t+.21*y)*E((-.059-y)/.20))*cos(t)
        z=BASE+r*(.828+.026*w*sin(4*t))*sin(t)+.0011*E((-.081-y)/.22)+.00016*cos(35*y)
        return(x,y,z)
    return loops(P,f,164,False)

def ferrule():
    P=((- .0628,.01784),(-.0627,.01825),(-.06223,.01869),(-.06176,.01903),(-.06083,.01924),
       (-.0578,.01941),(-.0524,.01977),(-.045,.02014),(-.0353,.02005),(-.0290,.01995),
       (-.0230,.01987),(-.0204,.01991),(-.01910,.02010),(-.01761,.01993),(-.01668,.01953),
       (-.01631,.01909),(-.01620,.01813),(-.01629,.01743),(-.01674,.01695),(-.01754,.01666),
       (-.0211,.01662),(-.0358,.01665),(-.0523,.01656),(-.0601,.01701),(-.06209,.01737))
    return loops(P,lambda y,r,t:(1.035*r*cos(t),y,BASE+.832*r*sin(t)),144,True)

def heel():
    P=((- .395,.0062),(-.39486,.0108),(-.39463,.01231),(-.39355,.01352),(-.39273,.01431),
       (-.39093,.01484),(-.38844,.01494),(-.38674,.01464),(-.38638,.01381),(-.38649,.01138),
       (-.38791,.00964),(-.38958,.0086),(-.39246,.00715),(-.39439,.00614))
    return loops(P,lambda y,r,t:(r*cos(t)*1.026,y,BASE+.84*r*sin(t)+.00106),118,True)

def binding():
    R=[]
    N=641;n=13.16
    for t in np.linspace(0.,1.,N):
        f=2*pi*n*t+.42
        r=.01942+.00072*sin(pi*t*.82)
        R.append((1.038*r*cos(f),-.0571+.03571*t,BASE+.835*r*sin(f)))
    Q=np.asarray(R); a=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]
    # Split-fiber lace bends around the oval ferrule, width falls along Y.
    W=[];F=[];U=[];K=28
    for i,(x,y,z) in enumerate(Q):
        t=i/(N-1);u=2*pi*n*t+.42
        w=.00265*(.55+.45*float(E(t/.034)*E((1.-t)/.038)))
        r=.00091*(.55+.45*float(E(t/.026)*E((1.-t)/.038)))
        for j in range(K):
            c=2*pi*j/K
            xj=x+r*cos(u)*cos(c)*(1.+.027*sin(6*c+15*t))
            zj=z+r*sin(u)*cos(c)*(1.+.025*sin(6*c+15*t))
            yj=y+.5*w*sin(c)
            W.append((xj,yj,zj))
    for i in range(N-1):
        for j in range(K):
            b=(j+1)%K;F.append((i*K+j,i*K+b,(i+1)*K+b,(i+1)*K+j))
            U.append(((j/K,float(a[i]/a[-1])),((j+1)/K,float(a[i]/a[-1])),
                      ((j+1)/K,float(a[i+1]/a[-1])),(j/K,float(a[i+1]/a[-1]))))
    for i in (0,N-1):
        x=len(W);W.append(tuple(Q[i]))
        for j in range(K):
            F.append((i*K+j,i*K+(j+1)%K,x))
            U.append(tuple((.5+.47*cos(2*pi*z/K),.5+.47*sin(2*pi*z/K)) for z in (j,(j+1)%K))+((.5,.5),))
    return W,F,U

def lanyard():
    P=((-.0031,-.386),( -.0041,-.397),(-.0089,-.414),(-.0079,-.434),(.0012,-.445),(.0094,-.441),
       (.0138,-.428),(.0105,-.410),(.0059,-.399),(.0037,-.387))
    a,V=resample(cat(P),.00095);t=a/a[-1]
    b=BASE+.0028*np.sin(pi*t)-.0012*np.cos(6*t)+.0005*np.cos(21*t)
    return section(a,np.column_stack((V,b)),.0049+.0017*np.sin(pi*t),
                   .0024+.00035*np.sin(pi*t),.34,power=2.8,N=24)

def buried_seat():
    # Dry visual witness of a buried bedding core. Not a recipe for a compound.
    P=((- .096,.0033),(-.09595,.01025),(-.09545,.01365),(-.0944,.01595),
       (-.09321,.01652),(-.0844,.01659),(-.077,.01650),(-.0737,.01622),
       (-.0729,.01511),(-.0725,.01261),(-.0724,.00794),(-.0724,.0031))
    return loops(P,lambda y,r,a:(1.045*r*cos(a),y,BASE+.829*r*sin(a)),116,False)

def specs():
    Q=[("palm ash reach handle with deep blind reed seat",ash(),"ash",2),
       ("thin patinated olive-bronze throat ferrule",ferrule(),"bronze",0),
       ("jute olive continuous rolled binding",binding(),"weft",2),
       ("turned oval heel attachment band",heel(),"bronze",0),
       ("open independent leather storage loop",lanyard(),"skin",2),
       ("buried resilient potting witness",buried_seat(),"skin",2)]
    for i,k in enumerate(KEYS):
        Q.append((k+" continuous naturally woven cane reed",reed(i),"cane"+str(i),2))
    return Q

def mat(n,c,r,m=0.,img=None,norm=None,spec=.24):
    a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
    q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m;q.inputs["Specular IOR Level"].default_value=spec
    N=a.node_tree.nodes;L=a.node_tree.links
    if img is not None:
        t=N.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear";L.new(t.outputs["Color"],q.inputs["Base Color"])
    if norm is not None:
        t=N.new("ShaderNodeTexImage");t.image=norm;t.interpolation="Linear"
        b=N.new("ShaderNodeNormalMap");b.inputs["Strength"].default_value=.44
        L.new(t.outputs["Color"],b.inputs["Color"]);L.new(b.outputs["Normal"],q.inputs["Normal"])
    return a

def materials(out):
    N=1248;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1); rng=np.random.default_rng(379)
    G=x+.00320*np.sin(21*y+2.1*x)+.00205*np.cos(43*y+13*x)+.00072*np.sin(80*y+28*x)
    C=(.019*np.cos(2*pi*(83*G+.11*np.sin(8*y)))+.021*np.sin(2*pi*(47*G+.12*np.cos(7*y)))
       +.015*np.cos(2*pi*(21*G+.09*np.cos(16*y)))+.009*np.sin(2*pi*157*G)+.0048*rng.normal(size=(N,N)))
    # Staggered faint vascular dashes, never repeated rings across all reeds.
    U=np.sin(2*pi*(52*G+.044*np.cos(31*y)))
    V=np.sin(2*pi*(18*y+.68*np.sin(2*pi*37*G)))
    C-=.0212*np.maximum(0.,U)**4*np.maximum(0.,V)**8
    dx=np.gradient(C.astype(np.float32),axis=1)*4.7;dy=np.gradient(C.astype(np.float32),axis=0)*2.2
    nx,ny=-dx,-dy;k=np.sqrt(nx*nx+ny*ny+1.)
    T=np.stack((.5+.5*nx/k,.5+.5*ny/k,.5+.5/k),axis=-1).astype(np.float32)
    norm=image_from_values("H379 low amplitude longitudinal reed texture",T,out/"reed-tangent-normal.png","Non-Color")
    tone=((.464,.263,.127),(.434,.218,.089),(.531,.311,.146))
    O.clear()
    for i,clr in enumerate(tone):
        H=np.roll(C,(i*86,i*56),axis=(0,1))
        A=np.clip(np.asarray(clr)[None,None,:]+H[:,:,None]*np.asarray((1.09,.83,.47)),0.,1.).astype(np.float32)
        O["cane"+str(i)]=mat(("Amber center reed","Slightly smoked left reed","Golden right return")[i],clr,.572+i*.042,
                             img=image_from_values("H379 arclength rattan sheath "+str(i),A,out/f"reed-color-{i}.png","sRGB"),
                             norm=norm,spec=.216)
    N=896;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    e=x+.0078*np.sin(13*y+6*x)+.0021*np.sin(41*y+37*x)
    f=.023*np.cos(2*pi*(23*e+.051*np.cos(23*y)))+.016*np.sin(2*pi*(65*e+.17*y))+.006*np.sin(2*pi*101*e)+.004*rng.normal(size=(N,N))
    clr=(.339,.201,.096)
    B=np.clip(np.asarray(clr)[None,None,:]+f[:,:,None]*np.asarray((1.,.79,.52)),0.,1.).astype(np.float32)
    O["ash"]=mat("Steamed honey ash lightly oiled",clr,.491,img=image_from_values("H379 ash grain",B,out/"ash-grain.png","sRGB"),spec=.212)
    N=384;y,x=np.mgrid[0:N,0:N].astype(np.float32)/N
    w=.6*np.sin(2*pi*(56*x+.09*np.sin(2*pi*37*y)))+.4*np.sin(2*pi*(46*y+.12*np.sin(2*pi*34*x)))
    clr=(.154,.160,.086)
    L=np.clip(np.asarray(clr)[None,None,:]+w[:,:,None]*np.asarray((.046,.047,.025)),0.,1.).astype(np.float32)
    O["weft"]=mat("Washed olive linen lashing",clr,.824,img=image_from_values("H379 ribbed flax",L,out/"olive-flax.png","sRGB"),spec=.145)
    O["bronze"]=mat("Soft honeyed bronze rim",(.248,.151,.077),.438,.65,spec=.23)
    O["skin"]=mat("Russet leather hanger and muted hidden embed",(.214,.105,.052),.761,spec=.178)

# Illustration only: one folded wool coupon, not contained in the GLB/BLEND.
def quilt():
    # Closed alternating thickness around the rolled fold; staged to the side.
    N=184;k=112;W=np.linspace(-1.,1.,k);V=[];F=[];U=[]
    for s in (0.,1.):
        for t in np.linspace(0.,1.,N):
            y=-.172+.423*t
            for u in W:
                x=.251+.112*u*(.95+.05*sin(pi*t))
                z=.005+(.0102+.004*E((u+1.)/.25))*exp_patch(t)
                z+=.0017*cos(2*pi*(.42*u)+.17)*sin(pi*t)**2+.00126*np.sin(x*47.+y*36.)*t
                V.append((x,y,z+s*(.0062-.0014*abs(u)**5)))
    K=N*k
    for j in range(N-1):
        for i in range(k-1):
            a=j*k+i;F.extend(((a+k,a+k+1,a+1,a),(a+K,a+1+K,a+k+1+K,a+k+K)))
    P=tuple(range(k))+tuple(r*k+k-1 for r in range(1,N))+tuple((N-1)*k+i for i in range(k-2,-1,-1))+tuple(r*k for r in range(N-2,0,-1))
    for a,b in zip(P,P[1:]+P[:1]):F.append((a,b,b+K,a+K))
    for f in F:U.append(tuple(((V[i][0]-.14)/.222,(V[i][1]+.172)/.423) for i in f))
    return V,F,U

def exp_patch(t):return float(np.exp(-((t-.89)/.068)**2)+.51*np.exp(-((t-.815)/.095)**2))
def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H379 arclength reed fibers and textile UV")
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
    names=[k+" continuous naturally woven cane reed" for k in KEYS]
    def ray(t,o,d,n):
        v,_,_,k=t.ray_cast(o,d,n)
        return None if v is None else k
    def band(H,x,y):
        a=ray(H,(x,y,-.017),(0.,0.,1.),.073)
        b=ray(H,(x,y,.056),(0.,0.,-1.),.073)
        if a is None or b is None:return None
        return (-.017+a,.056-b)
    for i in range(len(names)):
        for j in range(i+1,len(names)):
            if hit(names[i],names[j]):raise ValueError(f"intersecting interlaced reeds {i,j}")
    layout,items=lay();cross=[];count=0;allg=[]
    for i,j,r,s,p,sn,sign in items:
        H,L=(T[names[i]],T[names[j]]) if sign>0 else (T[names[j]],T[names[i]])
        x,y=p;vals=[]
        for xx in x+np.linspace(-.0016,.0016,7):
            for yy in y+np.linspace(-.0016,.0016,7):
                a=band(H,xx,yy);b=band(L,xx,yy)
                if a is None or b is None:continue
                v=a[0]-b[1]
                if not .00061<v<.0041:raise ValueError(f"visible woven crossing gap {i,j,xx,yy,v}")
                vals.append(v)
        if len(vals)<40:raise ValueError(f"projection does not demonstrably cross {i,j,p,len(vals)}")
        a=band(H,x,y);b=band(L,x,y)
        cross.append((round(x*1e3,3),round(y*1e3,3),KEYS[i] if sign>0 else KEYS[j],round(1e3*(a[0]-b[1]),5)))
        count+=len(vals);allg.extend(vals)
    open_=0
    for x,y in ((-.090,.164),(0.,.183),(.090,.156)):
        for xx in x+np.linspace(-.008,.008,7):
            for yy in y+np.linspace(-.009,.009,7):
                if any(band(T[n],xx,yy) is not None for n in names):raise ValueError(f"blocked woven opening {xx,yy}")
                open_+=1
    ash_=T["palm ash reach handle with deep blind reed seat"]
    pot=T["buried resilient potting witness"]
    joins=0
    for (a,V0),n in zip(layout,names):
        for u in (V0[0],V0[-1]):
            for z in u[2]+np.linspace(-.0010,.0010,5):
                for x in u[0]+np.linspace(-.0010,.0010,5):
                    o=(x,-.010,z);d=(0.,-1.,0.)
                    q=ray(ash_,o,d,.14);w=ray(pot,o,d,.13)
                    if q is None or w is None or not .091<q<.107 or not .060<w<.091:
                        raise ValueError(f"deep socket and bedding geometry {x,z,q,w}")
                    joins+=1
        if not hit(n,"buried resilient potting witness"):raise ValueError(f"root uncaptured {n}")
    for a,b in (("palm ash reach handle with deep blind reed seat","buried resilient potting witness"),
                ("palm ash reach handle with deep blind reed seat","thin patinated olive-bronze throat ferrule"),
                ("jute olive continuous rolled binding","thin patinated olive-bronze throat ferrule"),
                ("palm ash reach handle with deep blind reed seat","turned oval heel attachment band")):
        if not hit(a,b):raise ValueError(f"separated intentional assembly {a,b}")
    p=T["open independent leather storage loop"];hc=0
    for x in np.linspace(-.001,.007,7):
        for y in np.linspace(-.436,-.416,7):
            r=band(p,x,y)
            if r is not None:raise ValueError("hanger aperture absent")
            hc+=1
    return {"actual_alternating_weave_crossings":len(cross),"crossings_xy_mm_above_strip_clear_gap_mm":cross,
            "paired_overlap_ray_samples":count,"reed_to_reed_vertical_clear_gaps_mm":[1e3*min(allg),1e3*max(allg)],
            "open_lobe_rays":open_,"blind_socket_bedding_passes":joins,"independent_captured_cane_tails":6,
            "true_leather_hanging_open_rays":hc}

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
    if set(OB)!=set(target):raise ValueError(f"expected isolated carpet beater: {sorted(set(target)^set(OB))}")
    N0=0;D={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid carpet-beater component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        D[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(D.values())),axis=0)*1e3
    if not (252.<dm[0]<282. and 720.<dm[1]<756. and 33.<dm[2]<38.):
        raise ValueError(f"unexpected product bounds {dm}")
    T={n:tree(o) for n,o in OB.items()};Z=assess(T,D,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=6 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("assembled beater pieces or six embedded finish images not retained")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Z,
            "scope":"dry shape, mesh crossing, joining and display only. Not a claim about material fitness, impact, resistance or cleaning outcomes."}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Housekeeping textile beater with actual crossed cane, unrelated to a pile duster or brush. Stillhouse prop only, not a material strength or effectiveness claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)



def stage(OB,view):
    a=-.037 if view in ("hero","context") else 0.
    R=Matrix.Rotation(a,4,"X")
    H=min((R@o.matrix_world@v.co).z for o in OB.values() for v in o.data.vertices)
    M=Matrix.Translation((0.,0.,.00067-H))@R
    for o in OB.values():o.matrix_world=M@o.matrix_world
    if view=="context":
        O["stage_plum"]=mat("Creamed aubergine wool floor coupon, stage only",(.125,.058,.066),.887,spec=.14)
        p=O["stage_plum"].node_tree.nodes["Principled BSDF"]
        p.inputs["Sheen Weight"].default_value=.261
        model("H379 stage only folded dark wool coupon",quilt(),"stage_plum",2)
    bpy.context.view_layer.update()
    return M

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=0.
    M=stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.072,.052,.040,1.);p.inputs["Roughness"].default_value=.899
    p.inputs["Specular IOR Level"].default_value=.134
    V={"hero":((.342,-.430,.964),(.000,-.080,.021),.911,1.26,-2.24,.666),
       "weave":((.223,.043,.373),(.001,.160,.022),.354,.94,-2.25,.316),
       "socket":((.119,-.124,.226),(.000,-.033,.020),.221,.96,-2.25,.204),
       "context":((.330,-.469,.931),(.100,-.078,.020),1.054,1.21,-2.19,.681)}
    P,A,S,R,E,s0=V[view];PT=M@Vector(A);A=tuple(PT)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.158;k.inputs["Color"].default_value=(.233,.194,.161,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-.96,-.64,.92);l.data.energy=495*side;l.data.size=.81*s0;l.data.size_y=.38*s0;l.data.color=(1.,.910,.814)
        elif l.location.y>0:
            o=(.80,1.00,.83);l.data.energy=358*side;l.data.size=.76*s0;l.data.size_y=.43*s0;l.data.color=(.892,.938,1.)
        else:
            o=(1.11,-.29,.44);l.data.energy=132*side;l.data.size=.62*s0;l.data.size_y=.39*s0;l.data.color=(1.,.929,.835)
        if view=="weave":o=(o[0]*.90,o[1]*.72,o[2]*.71)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","weave","socket","context"),default="hero")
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
