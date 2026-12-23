"""Warm Sill, H395 original domestic window-cleaning robot appearance.

Static digital housing with a real blind base recess, wiping ring, capped
tread forms and separate decorative tether. No electronics, real suction,
drive system, fall arrest, safety or working hardware simulation.
"""
from pathlib import Path
from math import sin,cos,pi
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H395"
REFS=("https://www.ecovacs.com/global/winbot-window-cleaning-robot/winbot-w1-pro ; "
      "https://hobot.us/collections/frontpage/products/hobot-2s-window-cleaning-robot-with-dual-ultrasonic-water-spray")
O={}
BASE="Cinnamon olive base with actual blind circular cavity"
HEAD="Crowned warm porcelain double-curved enclosure"
MAT="Independent continuous ash-sage terry wiping annulus"
FOLD="Woven double folded perimeter stitch tape"
TETHER="Loose warm tobacco braided-looking display tether"
ANCHOR="Closed chassis-molded tether eye with bare opening"
TREADS=("Left exterior fixed decorative transport tread","Right exterior fixed decorative transport tread")
PATCHES=("Near left soft edge bumper","Near right soft edge bumper","Far left soft edge bumper","Far right soft edge bumper")
STRANDS=1830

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

def xy(P,N=36,c=False):
    def f(p,i):
        z,a,b,r=p;x,y=corner(a,b,r,i,N);return x,y,z
    return stack(P,f,4*N,c)

def circle(P,x=0.,y=0.,N=114,c=False):
    return stack(P,lambda p,i:(x+p[1]*cos(2*pi*i/N),y+p[1]*sin(2*pi*i/N),p[0]),N,c)

def shell():
    return xy(((.0300,.1139,.1081,.0191),(.0332,.1246,.1195,.0238),(.0392,.1338,.1278,.0257),
               (.0492,.1345,.1287,.0267),(.0589,.1303,.1245,.0258),(.067,.1211,.115,.0239),
               (.07155,.1087,.1023,.0211),(.0728,.086,.085,.0198),(.0737,.0589,.0569,.0174)))

def base():
    P=((.0400,.111,.106,.021),(.033,.125,.119,.024),(.0268,.131,.125,.0249),(.0187,.127,.122,.0240),
       (.0139,.114,.111,.0233),(.0133,.095,.089,.021),(.0136,.073,.073,.034),
       (.01315,.0564,.0564,.0529),(.0124,.0513,.0513,.0513),(.0124,.0469,.0469,.0469),
       (.01336,.0452,.0452,.0452),(.0215,.0440,.0440,.0440),(.0275,.0408,.0408,.0408),
       (.0282,.0370,.0370,.0370),(.0284,.024,.024,.024))
    def c(p,j):
        z,W,H,r=p
        if abs(W-r)<1.e-9:
            t=2*pi*j/144;return W*cos(t),W*sin(t),z
        x,y=corner(W,H,r,j,36);return x,y,z
    return stack(P,c,144,False)

def bezel():
    return xy(((.034,.1227,.1181,.022),(.03485,.1229,.1183,.0231),(.03545,.1303,.1239,.0244),
              (.0361,.1321,.12567,.0246),(.0411,.1318,.1258,.0245),(.0421,.1302,.1249,.0242),
              (.04151,.1251,.1191,.0233),(.0402,.1236,.1184,.0233)),36,True)

def handle():
    P=[(0.,-.054,.068),(0.,-.052,.0803),(0.,-.041,.0930),(0.,-.019,.099),
       (0.,.007,.1000),(0.,.030,.0975),(0.,.047,.0895),(0.,.054,.0779),(0.,.055,.068)]
    a,V=resample(cat(P),.00182);u=a/a[-1]
    W=.0129+.00154*(1.-np.sin(pi*u));H=.00685+.00142*np.sin(pi*u)
    return tubular(a,V,W,H,60)

def top_grip():
    P=[(0.,-.0327,.0955),(0.,-.0196,.0994),(0.,-.002,.1001),(0.,.0192,.0994),(0.,.038,.0943)]
    a,V=resample(cat(P),.00143);u=a/a[-1];w=.73+.27*np.sin(pi*u)**.47
    return tubular(a,V,w*.01415,w*.00878,50)

def grip_feet(s):
    P=((.06877,.017,.01521,.00675),(.0708,.01955,.01761,.0082),(.0741,.01938,.01748,.00815),
       (.07733,.0173,.0160,.0076),(.07820,.0153,.01442,.00683))
    return stack(P,lambda p,i:(corner(p[1],p[2],p[3],i,21)[0],s*.0531+corner(p[1],p[2],p[3],i,21)[1],p[0]),84,False)

def film():
    return xy(((.00745,.1174,.1114,.0180),(.00813,.1243,.1183,.0212),(.00931,.1260,.1208,.0239),
               (.01235,.1267,.1212,.0241),(.01429,.1253,.1199,.0221),(.01544,.1215,.1161,.0209),
               (.01633,.1157,.1108,.0191),(.01644,.1108,.1073,.0170),
               (.01607,.1017,.0954,.0172),(.01504,.0994,.0924,.0219),
               (.01273,.0996,.0922,.0223),(.00963,.1013,.0940,.0214),(.00806,.1048,.0980,.0191)),42,True)

def folded_edge():
    return xy(((.00890,.1228,.1179,.02133),(.00833,.1246,.1187,.02188),(.00857,.12654,.1206,.02308),
               (.00955,.12781,.12192,.0241),(.01063,.12749,.12170,.02398),(.01162,.1262,.12053,.0236),
               (.01124,.12481,.11918,.0222)),40,True)

def suction_ring():
    P=((.00894,.0424),(.00924,.0413),(.0103,.04153),(.0110,.04230),(.01223,.04487),(.01386,.0454),
       (.01550,.0468),(.01616,.04873),(.01520,.05052),(.01371,.05129),(.0119,.04930),(.0104,.0464),
       (.00943,.0447))
    return circle(P,N=152,c=True)

def guard():
    P=((.02246,.03059),(.0229,.0297),(.02401,.0297),(.02643,.03146),
       (.0268,.0362),(.0254,.03755),(.0236,.0376),(.0224,.03624))
    return circle(P,N=118,c=True)

def rear_decor(n):
    return circle(((.0698,.0047),(.07059,.00584),(.07291,.00602),(.0742,.00543),
                   (.07563,.00446),(.07581,.00330)),n,.0744,N=68)

def cap(y):
    return circle(((.0259,.0043),(.0264,.00505),(.02732,.0050),(.0281,.0043)),0.,y,N=48)

def tread(s):
    N=36
    P=((-.0101,.0654,.0090,.0079),(-.0095,.0676,.0106,.0092),(.0094,.0676,.0106,.0092),
       (.0102,.0657,.0090,.0078),(.0102,.0592,.00505,.00465),(.0095,.05919,.00456,.00439),
       (-.0095,.05919,.00456,.00439),(-.0101,.05919,.0050,.0046))
    def f(p,i):
        x,w,h,r=p;y,z=corner(w,h,r,i,N);return s*.082+x,y,.020+z
    return stack(P,f,4*N,True)

def track_hub(s,y):
    def f(p,i):
        x,r=p;return s*.082+x,y+r*cos(2*pi*i/76),.020+r*sin(2*pi*i/76)
    P=((-.0084,.0029),(-.0090,.0041),(-.0070,.0051),(.0068,.0051),(.0087,.00423),(.0093,.0036))
    return stack(P,f,76,False)

def chevs(s):
    VV=[];FF=[];UU=[]
    for j in range(17):
        y=(j-8)*.00705;x=s*.082
        P=[(x-.0085,y-.0005,.00981),(x-.0049,y+.00072,.00956),(x-.0018,y+.00122,.00935),
           (x+.003,y+.00081,.00952),(x+.00856,y-.00062,.00985)]
        a,V=resample(cat(P),.00073)
        v,f,u=tubular(a,V,np.full(len(a),.00117),np.full(len(a),.0010),18)
        h=len(VV);VV.extend(v);FF.extend(tuple(h+i for i in q) for q in f);UU.extend(u)
    return VV,FF,UU

def cornerfoot(x,y):
    return circle(((.009,.00643),(.00912,.0074),(.0115,.00803),(.0138,.0102),
                   (.0165,.01034),(.0184,.0089)),x,y,N=76)

def body_anchor():
    # Crown aligned to the visible molded eye only: no fall-load or testing.
    x=.089;y=.1305
    P=((.04707,.0041),(.04761,.00345),(.0507,.00345),(.0515,.00415),
       (.0515,.00755),(.05083,.00837),(.04802,.00835),(.04707,.00769))
    return circle(P,x,y,100,True)

def anchor_shoe():
    P=[(.0699,.103,.0472),(.0771,.1215,.0482),(.0899,.1320,.0489),(.1021,.1378,.04928),
       (.1055,.1431,.04943)]
    a,V=resample(cat(P),.00112);u=a/a[-1]
    return tubular(a,V,.0058+.00029*np.sin(pi*u),.0038+.0003*np.sin(pi*u),44)

def strap_path():
    P=[(.089,.1305,.0504),(.094,.143,.0524),(.107,.154,.0568),(.142,.156,.0437),
       (.196,.160,.0261),(.247,.169,.01489),(.307,.158,.0119),(.325,.126,.0108),
       (.306,.090,.0104),(.277,.087,.00945),(.247,.111,.01002),(.268,.151,.012),
       (.313,.187,.01004),(.350,.204,.0112),(.369,.231,.0133)]
    return resample(cat(P),.00097)

def tether():
    a,V=strap_path();W=.00259+.00017*np.cos(2*pi*a/.00254)
    return tubular(a,V,W,W*.91,24)

def strands(j):
    a,V=strap_path();N,H=frame(V);t=a*2*pi/.0081+j*pi/2
    W=np.full(len(a),.00027)
    P=V+N*(.00253*np.cos(t))[:,None]+H*(.00231*np.sin(t))[:,None]
    return tubular(a,P,W,W*.86,9)

def loop_end():
    P=[(.367,.228,.0135),(.378,.232,.0166),(.389,.240,.0174),(.397,.258,.0167),
       (.391,.274,.0147),(.377,.277,.0138),(.365,.267,.0123),(.358,.246,.01301),(.3743,.227,.0133)]
    a,V=resample(cat(P),.00093);u=a/a[-1]
    return tubular(a,V,.00285+.00007*np.cos(4*pi*u),.00219+.00014*np.sin(pi*u),40)

def terminal():
    P=[(.362,.220,.01275),(.367,.227,.01339),(.373,.232,.0150)]
    a,V=resample(cat(P),.0007);u=a/a[-1]
    return tubular(a,V,.00452+.00021*E(u),.00334+.00024*E(u),42)

def tuft_ecru():
    rng=np.random.default_rng(395)
    V=[];F=[];U=[]
    for j in range(STRANDS):
        a=2*pi*(j/STRANDS + .0009*rng.random());i=int(a*168/(2*pi))%168
        x,y=corner(.1208,.1158,.02182,i,42)
        xx,yy=corner(.1114,.1049,.01866,i,42)
        k=rng.uniform(.022,.947);x=x+(xx-x)*k+rng.uniform(-.0021,.0021)
        y=y+(yy-y)*k+rng.uniform(-.0025,.0025)
        t=np.linspace(0,1,7);p0=.00919+rng.uniform(-.00046,.0008)
        dx=rng.uniform(-.00102,.00102)
        seq=np.stack((x+dx*t,y+.00077*np.sin(2*pi*t),p0-.0022*np.sin(pi*.82*t)**1.38),axis=-1)
        H=(.000129+.00008*rng.random())*(1.-.7*t*t)
        v,f,u=tubular(t,seq,H,H*.88,6)
        h=len(V);V.extend(v);F.extend(tuple(q+h for q in p) for p in f);U.extend(u)
    return V,F,U

@lru_cache(maxsize=1)
def specs():
    P=[(BASE,base(),"brown",2),(HEAD,shell(),"ivory",2),("Perimeter dry sealed rose-metal splitline",bezel(),"clay",0),
       ("Raised true open porcelain carry bridge",handle(),"ivory",2),("Warm soft tobacco bridge inlay",top_grip(),"brown",2),
       ("Forward bridge shoulder",grip_feet(-1),"clay",2),("Rear bridge shoulder",grip_feet(1),"clay",2),
       (MAT,film(),"cloth",0),(FOLD,folded_edge(),"thread",0),
       ("Individually modeled loose terry fiber fold crowns",tuft_ecru(),"cloth",2*STRANDS),
       ("True annular near contact recess lip",suction_ring(),"dark",0),
       ("Closed inactive guard ring in dry blind well",guard(),"clay",0),
       ("Central blank inner well boss",cap(0.),"ivory",2),
       ("Warm dormant upper button cap left",rear_decor(-.0109),"clay",2),
       ("Warm dormant upper button cap right",rear_decor(.0109),"clay",2),
       (ANCHOR,body_anchor(),"bronze",0),("Molded demonstration tether eye bridge",anchor_shoe(),"brown",2),
       (TETHER,tether(),"leather",2),("Decorative terminal sleeve-joined open loop form",loop_end(),"leather",2),
       ("Molded catchfree decorative terminal sleeve",terminal(),"brown",2)]
    for j in range(4):P.append((PATCHES[j],cornerfoot((.103 if j%2 else -.103),(.0914 if j>1 else -.0914)),"dark",2))
    for j,s in enumerate((-1,1)):
        P.extend(((TREADS[j],tread(s),"dark",0),(f"Collapsed decorative tread crossband {j+1}",chevs(s),"thread",34)))
        for k,y in enumerate((-.0586,.0586)):
            P.append((f"Inert inner idler silhouette {j+1}-{k+1}",track_hub(s,y),"bronze",2))
    P.extend((f"Tobacco stitched tether accent track {j+1}",strands(j),"thread",2) for j in range(4))
    return tuple(P)

def materials(out):
    N=832;Y,X=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(395)
    n=rng.normal(size=X.shape)
    chalk=.0042*n+.00265*np.cos(2*pi*(X*158+Y*183))
    weave=.021*np.cos(2*pi*X*184)*np.cos(2*pi*(Y*137+.09*np.sin(8*X)))+.0086*n
    braid=.012*n+.013*np.sin(2*pi*(X*122+Y*139))+.006*sin(2.1)
    Q=(("ivory","Soft satin molded almond upper shell",(.533,.416,.285),.584,.09,chalk),
       ("brown","Warm umber low-gloss protective molded parts",(.162,.105,.070),.737,.035,None),
       ("clay","Baked rosewood band and tactile form",(.399,.138,.086),.577,.12,None),
       ("dark","Graphite olive blank friction track",(.106,.098,.076),.784,.0,None),
       ("cloth","Dense dark sage stitched microfiber cloth",(.209,.252,.163),.855,.0,weave),
       ("thread","Woven deep gray cherry piping and treads",(.240,.165,.110),.839,.0,None),
       ("bronze","Deep honey decorative slide-and-eye metal",(.357,.216,.121),.471,.61,None),
       ("leather","Quiet salmon-brick fiber body rope",(.318,.142,.082),.803,.0,braid))
    O.clear()
    for k,qname,c,r,m,w in Q:
        a=bpy.data.materials.new(name=qname);a.use_nodes=True;a.diffuse_color=(*c,1.)
        n=a.node_tree.nodes["Principled BSDF"];n.inputs["Base Color"].default_value=(*c,1.)
        n.inputs["Roughness"].default_value=r;n.inputs["Metallic"].default_value=m
        n.inputs["Specular IOR Level"].default_value=.19
        if w is not None:
            C=np.clip(np.asarray(c)[None,None,:]+w[:,:,None]*np.asarray((1.,.81,.57)),0.,1.).astype(np.float32)
            im=image_from_values("H395 "+k,C,out/(k+".png"),"sRGB")
            q=a.node_tree.nodes.new("ShaderNodeTexImage");q.image=im;q.interpolation="Linear"
            a.node_tree.links.new(q.outputs["Color"],n.inputs["Base Color"])
        O[k]=a

def assess(T,V,over):
    b=T[BASE];f=T[MAT];g=T["Raised true open porcelain carry bridge"]
    w=T["True annular near contact recess lip"];u=T[ANCHOR]
    bh=[];free=0;lip=0;pads=0;anchor=0;tr=0
    for x in np.linspace(-.021,.021,21):
        for y in np.linspace(-.021,.021,17):
            p=b.ray_cast((x,y,.004),(0,0,1),.031)[0]
            if p is None or not .02780<p[2]<.02843:
                raise ValueError(("actual inert blind recess ceiling",x,y,p))
            bh.append(float(p[2]))
    for t in np.linspace(0.,2*pi,83,endpoint=False):
        d=(cos(t),sin(t),0.)
        a=w.ray_cast((0.,0.,.00968),d,.062)[3]
        if a is None or not .04130<a<.04238:raise ValueError(("continuous open circle around closed back",t,a))
        lip+=1
    for x in (-.1106,+.1106):
        for y in np.linspace(-.082,.082,21):
            q=f.ray_cast((x,y,.0037),(0,0,1),.032)[0]
            if q is None or not .00738<q[2]<.00836:raise ValueError(("matching cleaning pad perimeter in vertical geometry",x,y,q))
            pads+=1
    for s,k in zip((-1,1),TREADS):
        for y in np.linspace(-.047,.047,41):
            p=T[k].ray_cast((s*.082,y,.004),(0,0,1),.021)[0]
            if p is None or not .00924<p[2]<.0096:raise ValueError(("separate elongated transport tread body",s,y,p))
            tr+=1
    for y in np.linspace(-.039,.039,19):
        for z in np.linspace(.0757,.0843,13):
            v=g.ray_cast((-.043,y,z),(1,0,0),.086)[0]
            if v is not None:raise ValueError(("carry opening must remain real",y,z,v))
            free+=1
    for x in np.linspace(.08755,.09045,17):
        for y in np.linspace(.12910,.13197,13):
            if u.ray_cast((x,y,.038),(0,0,1),.022)[0] is not None:
                raise ValueError(("dress-only tether eye actual open hole",x,y))
            anchor+=1
    for a,b in ((BASE,HEAD),(BASE,MAT),(MAT,FOLD),
                (HEAD,"Forward bridge shoulder"),(HEAD,"Rear bridge shoulder"),
                ("Raised true open porcelain carry bridge","Forward bridge shoulder"),
                ("Raised true open porcelain carry bridge","Rear bridge shoulder"),
                ("Raised true open porcelain carry bridge","Warm soft tobacco bridge inlay"),
                (MAT,"Individually modeled loose terry fiber fold crowns"),
                ("Molded demonstration tether eye bridge",ANCHOR),
                ("Molded demonstration tether eye bridge",HEAD),
                (TETHER,"Molded catchfree decorative terminal sleeve"),
                ("Decorative terminal sleeve-joined open loop form","Molded catchfree decorative terminal sleeve")):
        if not over(a,b):raise ValueError(("under-specified contact in digital appearance",a,b))
    p=V[TETHER]
    if np.ptp(p[:,0])<.278 or np.ptp(p[:,1])<.136 or p[:,2].min()<.004:
        raise ValueError("relaxed independent visual tether lost")
    return {"true_inert_cavity_floor_samples":len(bh),"rounded_unpowered_annulus_samples":lip,
            "separately_exposed_wiping_ring_samples":pads,"steady_unpowered_tread_geometry_samples":tr,
            "through_body_handle_aperture_witnesses":free,"independent_visible_tether_eye_opening_rays":anchor,
            "groomed_closed_terry_loop_groups":STRANDS,"scope_note":"No suction, cleaning, transport, adhesion or fall arrest functionality assessed."}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H395 continuous molded shell, terry, and display rope UV")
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
    if set(OB)!=set(target):raise ValueError(f"expected isolated inert window robot plus its decorative tether: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid static glass appliance morphology {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (520.<dm[0]<549. and 389.<dm[1]<422. and 97.<dm[2]<110.):
        raise ValueError(f"unexpected inert pane-cleaner flex-tether envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated decorative glass cleaner or original maps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("inert tool must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Dry, inert pane-cleaning appliance appearance; no drive, aspiration, contact performance, suitability or fall arrest claim."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original sill-window cleaner digital shape; true blind cavity and independent cloth ring. Inactive shell and slack decorative tether only, no fall-arrest or functional components."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view in ("sole","pile"):
        R=Matrix.Translation((0.,0.,.158))@Matrix.Rotation(2.59,4,"X")
        for o in OB.values():o.matrix_world=R@o.matrix_world
        bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.0247 if view in ('sole','pile') else .0036
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.094,.067,.053,1.);p.inputs["Roughness"].default_value=.937
    p.inputs["Specular IOR Level"].default_value=.131
    V={"hero":((.447,-.486,.481),(.116,.070,.055),.746,.812,-2.23,.354),
       "sole":((-.284,.412,.468),(.005,.002,.135),.382,.896,-2.30,.240),
       "tether":((.212,.313,.146),(.139,.118,.049),.190,.835,-2.22,.137),
       "pile":((-.315,-.276,.318),(-.088,-.084,.208),.181,.844,-2.28,.124)}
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
        if view=="pile":o=(o[0],o[1]*1.18,o[2]*.64)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","sole","tether","pile"),default="hero")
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
