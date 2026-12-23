"""H380 'Serein Dock' portable household carpet extraction cleaner.

Inert shell assembly, independent empty two-tank removable architecture,
physically open recovery slit and dry nozzle sections. No power system,
water, fluids, efficacy, sealing, real mechanical or safety claims.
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

ID="H380"
REFS=("https://www.kaercher.com/gb/en/home-and-garden/products/se-3-compact-spot-cleaner-home-p10815340 ; "
      "https://www.bissell.com/en-us/product/little-green-portable-carpet-upholstery-cleaner-1400B.html")
TAGS=("fresh","return")
CX=(-.1012,.1075)
TY=(.0090,.0090)
TX=(.0514,.0564)
DY=(.0717,.0711)
TOP=(.2104,.2265)
N0=.111
O={}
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

def base():
    P=((.007,.1321,.0825,.0363),(.00802,.1438,.0896,.0390),(.0094,.15121,.09618,.0404),
       (.0121,.15608,.1010,.0424),(.01764,.16195,.10613,.0433),(.0265,.16551,.1109,.04602),
       (.0400,.16478,.10948,.0461),(.0471,.16330,.10793,.0450),(.0527,.16053,.1060,.0433),
       (.0599,.1574,.1029,.04215),(.0654,.1555,.1022,.0410),(.0680,.1546,.1013,.0401),
       (.0705,.1528,.0996,.0396),(.07143,.1489,.0979,.0391),(.07152,.1350,.0836,.0344))
    return xy(P,cy=.0009,c=False)

def shoulder():
    P=((.0356,.1638,.1091,.0459),(.0365,.1651,.1099,.04598),(.0376,.1660,.1102,.0455),
       (.0395,.16572,.10987,.04555),(.0418,.16528,.10903,.04557),(.0448,.16451,.1085,.04579),
       (.04545,.1637,.10792,.04597),(.04495,.1622,.10682,.0453),(.0375,.1621,.10622,.0443))
    return xy(P,cy=.0009,c=True)

def core():
    P=((.0657,.03881,.09365,.0261),(.0689,.03911,.0937,.0265),(.0745,.03928,.09381,.0278),
       (.0969,.03835,.09108,.0288),(.1325,.03676,.08949,.0310),(.1631,.03615,.0869,.0329),
       (.1991,.03512,.0828,.0330),(.2197,.03383,.07955,.03095),(.22523,.03237,.0770,.0280),
       (.22945,.03036,.06930,.0255),(.23165,.02718,.0625,.0222),(.23243,.02404,.05511,.02123),
       (.23245,.02125,.04744,.01844))
    return xy(P,cy=-.0008,c=False)

def saddle(i):
    x=CX[i];y=TY[i];w=TX[i];d=DY[i]
    return xy(((.07091,w-.0121,d-.013,.017),(.07091,w+.00095,d+.00170,.024),
               (.0724,w+.00478,d+.00416,.026),(.0745,w+.00583,d+.00569,.0253),
               (.08199,w+.00560,d+.00537,.02512),(.08310,w+.00487,d+.00453,.0246),
               (.08368,w+.00379,d+.00384,.0242),(.08318,w+.00276,d+.00285,.0227),
               (.08131,w+.00193,d+.00215,.0220),(.07471,w+.00091,d+.0010,.0216),
               (.07360,w-.00412,d-.0046,.0209),(.07348,w-.0115,d-.0129,.0178)),x,y,False)

def tank(i):
    x=CX[i];y=TY[i];w=TX[i];d=DY[i];z=TOP[i]
    P=((.0771,w-.0125,d-.0122,.019),(.07746,w-.0095,d-.0094,.0192),(.0783,w-.0065,d-.0071,.0201),
       (.08016,w-.0038,d-.0043,.0221),(.08459,w-.00135,d-.0021,.0243),
       (.0902,w-.00056,d-.00107,.0259),(.10844,w,d,.0268),(.13410,w-.00026,d-.00052,.0264),
       (.15809,w-.00105,d-.00135,.0261),(z-.038,w-.00348,d-.00404,.0269),
       (z-.024,w-.00505,d-.00614,.0255),(z-.0152,w-.00760,d-.0080,.0244),
       (z-.00835,w-.00960,d-.0104,.0223),(z-.00415,w-.01156,d-.01181,.0214),
       (z-.00215,w-.01222,d-.01260,.0220),(z-.00071,w-.01204,d-.01246,.0220),
       (z+.00012,w-.01220,d-.01251,.0218),(z+.00062,w-.01319,d-.01365,.0209),
       (z+.00060,w-.01497,d-.01495,.0191),(z-.00034,w-.01521,d-.01583,.0197),
       (z-.00196,w-.01540,d-.01606,.0188),(z-.0052,w-.01524,d-.01596,.0184),
       (z-.01356,w-.01208,d-.01278,.0208),(z-.0250,w-.00929,d-.00919,.0221),
       (z-.03939,w-.00750,d-.00736,.0229),(.1552,w-.00488,d-.0051,.0232),
       (.1327,w-.00434,d-.00448,.0228),(.1082,w-.00409,d-.00392,.0234),
       (.09191,w-.00431,d-.00468,.02305),(.08725,w-.00615,d-.00644,.0218),
       (.08414,w-.0090,d-.0099,.0208),(.08254,w-.01297,d-.0140,.0197),(.08217,w-.019,d-.0222,.0184))
    return xy(P,x,y,False)

def tank_cap(i):
    w=TX[i];d=DY[i];z=TOP[i]
    P=((- .0081,w-.0185,d-.01888,.0186),(-.00809,w-.0154,d-.01640,.0198),(-.00659,w-.0150,d-.01567,.0195),
       (-.0030,w-.0146,d-.01474,.0207),(.0020,w-.01393,d-.01452,.0209),(.0035,w-.01293,d-.01310,.0219),
       (.0028,w-.01079,d-.01142,.0229),(.0011,w-.01028,d-.01051,.0222),(-.00092,w-.01033,d-.01055,.0227),
       (-.00125,w-.01024,d-.01071,.0229),(.00486,w-.01005,d-.01001,.0232),(.00810,w-.01063,d-.01061,.0228),
       (.01087,w-.01234,d-.01256,.0221),(.01204,w-.01392,d-.01413,.0211),(.01275,w-.01873,d-.01705,.0200))
    return xy([(z+t,a,b,c) for t,a,b,c in P],CX[i],TY[i],False)

def rim_marker(i):
    x=CX[i];y=TY[i];w=TX[i];d=DY[i];z=TOP[i]
    P=((- .0022,w-.0108,d-.01116,.0227),(-.0013,w-.01033,d-.01072,.0225),
       (-.00010,w-.01027,d-.01070,.0227),(.00008,w-.01082,d-.01122,.0227),
       (-.00038,w-.01107,d-.01133,.0226),(-.00174,w-.01124,d-.01140,.0226))
    return xy([(z+a,b,c,e) for a,b,c,e in P],x,y,True)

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

def carry():
    return line(((0.,-.0569,.2210),(0.,-.0529,.2500),(0.,-.0407,.2780),(0.,-.0210,.2890),
                 (0.,.0140,.2907),(0.,.0410,.2792),(0.,.05385,.2506),(0.,.059,.2213)),.0158,.0126)

def grip():
    # Short contrast overmold sits on the upper bar, opens below the saddle.
    P=((0.,-.0290,.2869),(0.,-.0144,.2903),(0.,.00639,.2911),(0.,.025,.2871))
    return line(P,.01665,.01328,.00155)

def power():
    return disk(((-.0014,.0089),(-.0012,.01132),(-.00045,.01248),(.0009,.01291),
                 (.00289,.01284),(.00386,.01192),(.00448,.00902),(.0046,.00380)),
                 (0.,-.028,.2327),N=94)

def icon():
    # A top button glyph with actual discrete crest and chord, no circuit.
    Q=[];F=[];U=[]
    for P in (tuple((.0045*cos(t),-.028+.0045*sin(t),.23732) for t in np.linspace(.69*pi,2.31*pi,38)),
              ((0.,-.0277,.23731),(0.,-.0227,.23731))):
        v,f,u=line(P,.00037,.00041,.0003);k=len(Q);Q.extend(v);F.extend(tuple(j+k for j in h) for h in f);U.extend(u)
    return Q,F,U

def pad(x,y):
    return pill(x,y,.0057,.0268,.01754,.0114,.011,.00185)

def badge(i,j):
    z=(.1451,.1531,.1611)[j];x=CX[i]+(-.0014 if i==0 else .0004);s=(.015,.012,.017)[j]
    y=TY[i]-DY[i]+.00024
    P=((y-.00163,s,.00109,.00090,z),(y-.0014,s+.00035,.00143,.00106,z),
       (y+.00038,s+.00032,.00149,.00108,z),(y+.00049,s,.00112,.00093,z))
    return xz(P,x,False)

def deck_pad(i,k):
    x=CX[i]+(-.025 if k<2 else .025)
    y=TY[i]+(-.039 if k%2==0 else .039)
    return pill(x,y,.0759,.01042,.00789,.00322,.00423,.00103)

def front_port():
    P=((- .142,.0121),(-.1422,.01393),(-.1416,.0151),(-.1393,.01725),(-.1370,.01786),
       (-.1295,.01831),(-.1234,.0206),(-.1216,.02152),(-.1194,.0222),(-.1173,.0229),
       (-.109,.02290),(-.10309,.02223),(-.1016,.02073),(-.10148,.01706),(-.1036,.01334),
       (-.1112,.01250),(-.1235,.01234),(-.1362,.0121))
    return disk(P,(0.,0.,.065),"Y",N=128,c=True)

def port_ring():
    P=((- .119,.02188),(-.11867,.02287),(-.1182,.02328),(-.1160,.02337),(-.1156,.02309),
       (-.11529,.02219),(-.11618,.02189),(-.11803,.02183))
    return disk(P,(0.,0.,.065),"Y",N=116,c=True)

def front_grille():
    P=((- .0987,.0279,.0239,.0127,.1131),(-.0978,.0291,.02555,.0132,.1131),
       (-.0937,.02912,.02561,.01296,.1131),(-.0917,.02749,.02439,.01181,.1131))
    return xz(P,0.,False)

def fin(j):
    z=.096+j*.00655
    return pill(0.,-.09888,z,.0214,.0020,.00233,.00161,.00078)

HOSE=((0.,-.1320,.065),(0.,-.1430,.065),(-.015,-.159,.058),(-.054,-.1665,.043),
      (-.104,-.1649,.030),(-.1610,-.1642,.0242),(-.207,-.177,.0206),(-.2324,-.2053,.0205),
      (-.2278,-.2451,.0206),(-.1913,-.2706,.0213),(-.143,-.2735,.0217),(-.087,-.2509,.0261),
      (-.037,-.218,.032),(.0146,-.181,.032),(.0581,-.1704,.0319),(.0927,-.183,.0334),
      (.1081,-.205,.0389),(.111,-.221,.0434),(.111,-.233,.0442))
@lru_cache(maxsize=1)
def route():
    return resample(cat(HOSE),.00089)

def hose():
    a,V=route()
    p=(.5+.5*np.cos(2*pi*a/.00626))**2.8
    u=E(a/.027)*E((a[-1]-a)/.024)
    outer=.01595+u*(.00253*p-.00052)
    return tubular(a,V,outer,outer*.990,48,np.full(len(a),.01253))

def feed():
    a,V=route();N,B=frame(V)
    R=V+N*.00646+B*.0026
    u=np.full(len(a),.00196)
    return tubular(a,R,u,u*.991,26)

def handle_wand():
    P=((- .2205,.0169,.0153,.0122,.0443),(-.2223,.0183,.0162,.0127,.0449),(-.22605,.01920,.01675,.0131,.04525),
       (-.2352,.01991,.0174,.0142,.0473),(-.2429,.0211,.0185,.0146,.04955),(-.253,.0214,.0185,.01475,.0510),
       (-.270,.0208,.0182,.0143,.0511),(-.286,.01988,.01773,.01354,.0491),(-.302,.01970,.01646,.01402,.0438),
       (-.31046,.02056,.01475,.0141,.0385),(-.3140,.01957,.01386,.0130,.0368),(-.31402,.01770,.01267,.0108,.0368),
       (-.31281,.01617,.01195,.0100,.0377),(-.3025,.01441,.01149,.0101,.0435),(-.2858,.01381,.01165,.01069,.04904),
       (-.2672,.01339,.0115,.01001,.0510),(-.2494,.01303,.01219,.01072,.0487),(-.232,.01306,.01227,.0116,.0450),
       (-.2233,.0137,.01225,.01101,.0443),(-.22053,.01427,.01251,.01104,.04431))
    return xz(P,N0,True)

def bumper_wand():
    P=((- .2321,.0184,.01650,.0127,.0461),(-.23184,.01952,.01765,.0136,.0461),
       (-.23161,.02022,.01811,.0136,.0461),(-.2294,.02012,.01808,.01373,.0456),
       (-.2289,.01995,.01786,.01351,.0456),(-.2287,.01882,.01688,.01312,.0456))
    return xz(P,N0,True)

def trigger():
    return line(((N0,-.2534,.03566),(N0,-.2546,.02631),(N0,-.2622,.0220),(N0,-.2722,.02571),
                 (N0,-.2791,.03090)),.0072,.0035,.0015)

def hood():
    # Ten cross sections, open 113 mm mouth and smaller true rear throat.
    P=((- .38205,.0580,.00909,.00720,.01608),(-.3836,.0575,.00924,.00722,.01620),
       (-.3840,.0572,.00877,.00708,.01629),(-.38398,.0562,.00738,.00602,.0163),
       (-.38282,.0552,.00640,.00561,.0163),(-.3760,.0540,.00661,.00587,.0172),
       (-.3651,.0501,.00723,.00642,.01858),(-.353,.04322,.00817,.00757,.02115),
       (-.3370,.03319,.00999,.00876,.02595),(-.3239,.02496,.01120,.00941,.03092),
       (-.31311,.01867,.01128,.0098,.03589),(-.3077,.01636,.01094,.0091,.03741),
       (-.30425,.01638,.01104,.0094,.0388),(-.30268,.01709,.01148,.01010,.03996),
       (-.3022,.01868,.01187,.0107,.0401),(-.3029,.02037,.01276,.0119,.0394),
       (-.30620,.02115,.01368,.01243,.03768),(-.31129,.02255,.01447,.01321,.03595),
       (-.32136,.02825,.01456,.01316,.03161),(-.33460,.03597,.01318,.01244,.02700),
       (-.34944,.04487,.01182,.01099,.02229),(-.3628,.05292,.01056,.00965,.01924),
       (-.37389,.0563,.00970,.0086,.01694),(-.3798,.05731,.00948,.00801,.01648))
    return xz(P,N0,True)

def squeegee():
    return line(((N0-.0528,-.3781,.0100),(N0-.0481,-.3816,.00909),(N0-.036,-.3817,.00866),
                 (N0,-.3817,.0085),(N0+.036,-.3817,.00866),(N0+.0481,-.3816,.00909),
                 (N0+.0528,-.3781,.0100)),.00219,.00175,.00148)

def distributor():
    return line(((N0-.035,-.353,.0091),(N0-.020,-.3499,.0097),(N0,-.3486,.01034),
      (N0+.020,-.3499,.0097),(N0+.035,-.353,.0091)),.00275,.00224,.0010)

def jet(j):
    x=N0+j*.021;Y=-.3525-.0009*abs(j)
    P=((- .0028,.00208),(-.00277,.00112),(-.00237,.00088),(0.,.00089),
       (.00168,.00110),(.00185,.00187),(.00156,.00255),(-.0012,.00267),(-.00255,.00239))
    return disk(P,(x,Y,.00941),"Y",N=74,c=True)

def tuft(z):
    v=[];f=[];u=[]
    for j in range(16):
        x=N0-.0358+j*.00476
        for k in range(7):
            a=k*.9;B=.00105*cos(a);C=.00092*sin(a)
            P=(((0.,.000275),(.00068,.00025),(.0022,.00022),(.0044,.00019),(.0051,.00013)))
            F=stack(P,lambda p,i:(x+B+.15*p[0]*cos(a)+p[1]*cos(2*pi*i/10),
                  -.3424+C+.20*p[0]*sin(a)+p[1]*sin(2*pi*i/10),.0106-p[0]),10,False)
            t=len(v);v.extend(F[0]);f.extend(tuple(q+t for q in p) for p in F[1]);u.extend(F[2])
    return v,f,u

def specs():
    Q=[("basalt rounded solid base shell",base(),"basalt",2),
       ("rosewood colored heel perimeter bumper",shoulder(),"cinnamon",0),
       ("warm oat central spine molded shell",core(),"oat",2),
       ("true opening forged design carry handle",carry(),"oat",2),
       ("muted moss carry overmold",grip(),"moss",2),
       ("inactive top button",power(),"basalt",2),
       ("inlaid inactive button print",icon(),"sand",4),
       ("front port socket eye",front_port(),"basalt",0),
       ("front port colored saddle gasket",port_ring(),"cinnamon",0),
       ("avocado gray recessed front face",front_grille(),"basalt",2),
       ("corrugated through-bore combined working hose",hose(),"moss",0),
       ("separate hidden supple dry feed line",feed(),"cinnamon",2),
       ("portable grip open throat",handle_wand(),"basalt",0),
       ("grip joint supple exterior collar",bumper_wand(),"moss",0),
       ("inert warm trigger sample",trigger(),"cinnamon",2),
       ("ice-clear flared open extraction channel",hood(),"clear",0),
       ("narrow forward toe contact",squeegee(),"basalt",2),
       ("separate dry nozzle insertion rail",distributor(),"cinnamon",2),
       ("soft small tufts beside hose mouth",tuft(0),"bristle",224)]
    Q.extend((f"flush small shadow grille fin {j+1}",fin(j),"oat",2) for j in range(6))
    Q.extend((f"pressure-free slit supply port {j+2}",jet(j),"bronze",0) for j in (-1,0,1))
    for j,(x,y) in enumerate(((-.119,-.068),(.119,-.068),(-.119,.075),(.119,.075)),1):
        Q.append((f"separate quiet floor pad {j}",pad(x,y),"basalt",2))
    for i,k in enumerate(TAGS):
        Q.extend(((k+" fixed open shallow landing cradle",saddle(i),"oat",2),
                  (k+" isolated hollow lift-off vessel",tank(i),k,2),
                  (k+" independent stepped top cap",tank_cap(i),"moss" if i==0 else "cinnamon",2),
                  (k+" discreet elastomer cap seam",rim_marker(i),"basalt",0)))
        for j in range(4):Q.append((k+f" compliant floor guide cushion {j+1}",deck_pad(i,j),"basalt",2))
        for j in range(3):Q.append((k+f" low contrast exterior witness mark {j+1}",badge(i,j),"sand" if i==1 else "moss",2))
    return Q

def mat(n,c,r,m=0.,img=None,trans=0.,ior=1.46,spec=.261):
    a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
    q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m;q.inputs["Specular IOR Level"].default_value=spec
    q.inputs["Transmission Weight"].default_value=trans;q.inputs["IOR"].default_value=ior
    if img is not None:
        N=a.node_tree.nodes;L=a.node_tree.links
        t=N.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear";L.new(t.outputs["Color"],q.inputs["Base Color"])
    return a

def materials(out):
    O.clear()
    N=640;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(380)
    g=rng.normal(0.,.0042,(N,N))+.0034*np.sin(2*pi*(x*96.3+y*1.4))+.0019*np.sin(2*pi*(y*119.+x*5.1))
    def tex(k,c,K):
        A=np.clip(np.asarray(c)[None,None,:]+K[:,:,None]*np.asarray((.95,.71,.46)),0.,1.).astype(np.float32)
        return image_from_values("H380 original "+k,A,out/(k+".png"),"sRGB")
    O.update(oat=mat("Toast oat satin appliance spine",(.435,.334,.223),.552,img=tex("toast-oat",(.435,.334,.223),g)),
             moss=mat("Dusty olive rubber hose and overgrips",(.126,.147,.084),.745,img=tex("quiet-olive",(.126,.147,.084),g*1.47),spec=.179),
             basalt=mat("Warm charcoal elastomer and handle",(.074,.055,.047),.716,spec=.189),
             cinnamon=mat("Baked clay identity band and trigger",(.322,.120,.066),.586,img=tex("baked-clay",(.322,.120,.066),g*1.16)),
             sand=mat("Small neutral oat markings",(.59,.423,.259),.708,spec=.183),
             fresh=mat("Cool tea translucent fresh chamber",(.421,.622,.517),.154,trans=.762,ior=1.426,spec=.302),
             **{"return":mat("Smoky terracotta translucent return chamber",(.623,.432,.316),.161,trans=.724,ior=1.426,spec=.298)},
             clear=mat("Iced clear nozzle window, actual thickness",(.752,.832,.796),.147,trans=.916,ior=1.443,spec=.287),
             bronze=mat("Neutral bronze port insert",(.281,.178,.104),.546,.48),
             bristle=mat("Short matte cinnamon fiber bunches",(.172,.076,.044),.804,spec=.156))

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H380 molded shell and flexible hose UV")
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




def tree_shift(o,d):
    m=Matrix.Translation(d)@o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons])

def assess(T,pose,over):
    def ray(t,o,d,n=1.):
        v,_,_,k=t.ray_cast(o,d,n)
        return None if v is None else k
    bowls=0;states=0;controls=0
    core=T["warm oat central spine molded shell"]
    h=T["true opening forged design carry handle"]
    for y in np.linspace(-.025,.025,15):
        for z in np.linspace(.242,.264,7):
            if any(ray(o,(-.050,y,z),(1.,0.,0.),.100) is not None for o in (h,core)):
                raise ValueError(f"whole carry aperture closed {y,z}")
            controls+=1
        if ray(core,(-.055,y,.214),(1.,0.,0.),.11) is None:raise ValueError("carry gap lacks positive shell control")
    cr0=[T[k+" fixed open shallow landing cradle"] for k in TAGS]
    for i,k in enumerate(TAGS):
        n=k+" isolated hollow lift-off vessel";t=T[n];x=CX[i];y=TY[i]
        for u in np.linspace(-.021,.021,13):
            for v in np.linspace(-.037,.037,13):
                dz=ray(t,(x+u,y+v,TOP[i]+.021),(0.,0.,-1.),.22)
                if dz is None or not .0821<TOP[i]+.021-dz<.086:
                    raise ValueError(f"solid or obstructed separate tank cavity {k,u,v,dz}")
                bowls+=1
        for z in np.linspace(0.,.110,13):
            a=pose(n,(0.,0.,z))
            for c in (*cr0,core,T[TAGS[1-i]+" isolated hollow lift-off vessel"]):
                if a.overlap(c):raise ValueError(f"independently lifted vessel shell collision {k,z}")
            states+=1
    T0=T["ice-clear flared open extraction channel"];bu=[];ce=[]
    for x in N0+np.linspace(-.044,.044,23):
        for z in np.linspace(.0138,.018,7):
            if ray(T0,(x,-.394,z),(0.,1.,0.),.0145) is not None:
                raise ValueError(f"wide extraction slit not truly open {x,z}")
            bu.append((x,z))
        if ray(T0,(x,-.394,.0243),(0.,1.,0.),.016) is None:
            raise ValueError(f"no positive upper lip check {x}")
    for y,z,w in ((-.3755,.01723,.052),(-.3625,.0189,.048),(-.351,.0218,.040),(-.339,.0253,.031),
                  (-.327,.0300,.025),(-.318,.0338,.020),(-.3078,.0375,.016)):
        q=ray(T0,(N0,y,z),(1.,0.,0.),.070);r=ray(T0,(N0,y,z),(-1.,0.,0.),.070)
        if q is None or r is None or abs(q-r)>.000032 or not w-.0035<q<w+.0036:
            raise ValueError(f"nonphysical transparent throat relative mouth {y,z,q,r}")
        ce.append(q)
    T1=T["corrugated through-bore combined working hose"]
    feed_=T["separate hidden supple dry feed line"]
    a,V=route();X,Y=frame(V);D=[]
    for j in np.linspace(24,len(a)-25,37).astype(int):
        x=V[j]
        for d in np.linspace(0.,2*pi,16,endpoint=False):
            v=X[j]*cos(d)+Y[j]*sin(d)
            q=ray(T1,tuple(x),tuple(v),.023)
            if q is None or not .01212<q<.01294:raise ValueError(f"hollow flexible hose bore lost {j,d,q}")
            D.append(q)
    if T1.overlap(feed_) or T1.overlap(T["basalt rounded solid base shell"]):
        raise ValueError("annular hose dry line intersects wall or body")
    ports=0
    for j in (-1,0,1):
        x=N0+j*.021;t=T[f"pressure-free slit supply port {j+2}"]
        for XX in x+np.linspace(-.00045,.00045,7):
            if ray(t,(XX,-.360,.00941),(0.,1.,0.),.019) is not None:
                raise ValueError("separate open stylized supply port plugged")
            ports+=1
    for a,b in (("true opening forged design carry handle","warm oat central spine molded shell"),
                ("ice-clear flared open extraction channel","portable grip open throat"),
                ("ice-clear flared open extraction channel","narrow forward toe contact")):
        if not over(a,b):raise ValueError(f"unassembled static joints {a,b}")
    return {"separate_empty_tank_basin_rays":bowls,"nonintersecting_tank_lift_states":states,"carry_free_grip_paths":controls,
            "nozzle_truly_open_slot_rays":len(bu),"tapering_throat_halfwidth_mm":[round(float(x)*1000.,3) for x in ce],
            "closed_hose_radial_samples":len(D),"hose_inside_radius_bounds_mm":[1e3*min(D),1e3*max(D)],
            "separate_dry_supply_passages":ports,"captured_assembly_joints":3}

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
    if set(OB)!=set(target):raise ValueError(f"expected isolated extractor body and tools: {sorted(set(target)^set(OB))}")
    N0=0;D=[]
    for n,o in OB.items():
        b=audit_mesh(o,fmt)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        nonmanifold=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        baduv=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or nonmanifold or not np.isfinite(area) or area<1e-15 or baduv:
            raise ValueError(f"invalid extractor component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={nonmanifold}, min_face_area={area}, bad_uv={baduv}")
        N0+=len(b.verts);b.free()
        u=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);D.extend((u.min(0),u.max(0)))
    dm=np.ptp(D,axis=0)*1e3
    if not (408.<dm[0]<437. and 480.<dm[1]<509. and 292.<dm[2]<318.):
        raise ValueError(f"unexpected product bounds {dm}")
    T={n:tree(o) for n,o in OB.items()};Z=assess(T,lambda k,d:tree_shift(OB[k],d),lambda a,b:bool(T[a].overlap(T[b])))
    glass=3
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        glass=sum(a.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0)>.65 for a in d.get("materials",[]))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]) or glass!=3:
            raise ValueError(f"packaged shell pieces / color textures / true transparent materials missing {glass}")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),
            "true_transmission_materials":glass,**Z,
            "scope":"dry CAD shape and separate geometric cavities, no actual cleaning, water, strength, removal procedure or electrical operation."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original dual hollow vessel wet extractor visual, not a dry dust cup vacuum. Inert shape only; empty and unpowered, no cleaning or electrical claims."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)




def stage(OB,view):
    if view!="tanks":return
    for i,k in enumerate(TAGS):
        kx=-1 if i==0 else 1
        d=(.014*kx,0.,.058-.013*i)
        for n,o in OB.items():
            if not n.startswith(k+" "):continue
            if " fixed " in n or " guide " in n:continue
            q=d
            if "top cap" in n or "cap seam" in n:q=(d[0]+.018*kx,d[1]+.033,d[2]+.057)
            o.matrix_world=Matrix.Translation(q)@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.00026
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.092,.067,.054,1.);p.inputs["Roughness"].default_value=.928
    p.inputs["Specular IOR Level"].default_value=.139
    V={"hero":((.568,-.775,.598),(-.031,-.111,.119),.659,1.05,-2.27,.461),
       "nozzle":((.308,-.543,.159),(.110,-.343,.031),.217,.83,-2.25,.166),
       "tanks":((.351,-.534,.638),(.000,-.004,.194),.482,1.07,-2.29,.360),
       "side":((-.558,-.108,.426),(-.012,-.134,.127),.678,.96,-2.28,.468)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.157;k.inputs["Color"].default_value=(.239,.199,.164,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-.97,-.72,.99);l.data.energy=493*side;l.data.size=.92*s0;l.data.size_y=.45*s0;l.data.color=(1.,.907,.818)
        elif l.location.y>0:
            o=(.74,.94,.90);l.data.energy=347*side;l.data.size=.74*s0;l.data.size_y=.38*s0;l.data.color=(.871,.929,1.)
        else:
            o=(1.10,-.66,.46);l.data.energy=142*side;l.data.size=.97*s0;l.data.size_y=.38*s0;l.data.color=(1.,.927,.841)
        if view=="nozzle":o=(o[0]*.86,o[1]*1.08,o[2]*.79)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","nozzle","tanks","side"),default="hero")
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
