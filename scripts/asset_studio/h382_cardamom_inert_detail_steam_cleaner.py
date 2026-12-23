"""H382 'Cardamom', residential hard-surface detail steamer exterior.

Unpowered, cool stage prop only. There is no working fluid path, boiler,
heater, pressure or thermal model. The single top recess and the round
detail brush are closed behind the visible surfaces.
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

ID="H382"
REFS=("https://www.kaercher.com/gb/en/home-and-garden/steam-cleaners/sc-2-easyfix-p15126040 ; "
      "https://dupray.com/en-gb/products/neat-steam-cleaner/")
CX=-.0330
CY=.0423
HX=.047
HW=.0228
WY=.039
GZ=.0446
GY=-.1426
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


def body():
    P=((.0219,.0734,.0638,.03438,0.,.0062),(.02334,.0823,.07105,.04217,0.,.0061),
       (.02672,.08574,.07542,.0446,0.,.0050),(.0322,.08747,.0814,.04525,0.,.0042),
       (.04136,.08890,.08613,.04721,0.,.0031),(.04672,.08923,.0877,.04716,0.,.0029),(.0521,.1028,.08930,.05091,0.,.0020),
       (.06632,.10882,.09183,.05741,0.,.0010),(.08099,.11119,.09192,.05923,0.,.0006),
       (.0990,.11244,.09150,.06135,0.,.0004),(.11686,.11099,.08987,.0623,0.,.0005),
       (.13779,.10625,.08685,.06175,-.0008,.0015),(.15198,.10081,.07967,.05931,-.0017,.0038),
       (.16370,.09038,.07062,.05452,-.0031,.0060),(.17417,.07578,.05721,.04805,-.0066,.00975),
       (.18127,.05804,.04151,.03642,-.0142,.0201),(.18580,.04281,.03238,.02897,-.0237,.0348),
       (.18898,.02815,.02716,.02490,CX,CY),(.19133,.02614,.02545,.02385,CX,CY),
       (.19282,.02471,.02406,.02245,CX,CY),(.19319,.02228,.02201,.02016,CX,CY),
       (.19296,.02106,.02100,.0193,CX,CY),(.1919,.02051,.02048,.01913,CX,CY),
       (.18847,.02008,.02001,.01876,CX,CY),(.18460,.01989,.01982,.0186,CX,CY),
       (.17712,.01974,.01960,.01809,CX,CY),(.1662,.01921,.01908,.01769,CX,CY),
       (.15921,.01816,.01816,.01654,CX,CY),(.15651,.01518,.01513,.01357,CX,CY),
       (.15460,.01011,.01011,.00919,CX,CY),(.15460,.00447,.00446,.00400,CX,CY))
    def f(p,i):
        z,w,h,r,x,y=p;u,v=corner(w,h,r,i)
        return(x+u,y+v,z+.00102*sin(8*u)*cos(10*v)*(1.-float(E((z-.168)/.018))))
    return stack(P,f,112,False)

def skirt():
    P=((.04066,.0942,.0842,.04778),(.03963,.09609,.08528,.0481),(.0396,.09858,.08740,.0492),
       (.04118,.10131,.08953,.05019),(.04516,.10347,.09111,.05103),(.04902,.10512,.09205,.0520),
       (.05390,.10623,.09279,.0526),(.05663,.10594,.09273,.0528),(.05812,.10489,.09161,.0536),
       (.05822,.10315,.09015,.0540),(.05680,.10214,.08937,.0539),(.04911,.10033,.08798,.0513),
       (.04460,.09601,.08372,.04930),(.04111,.09389,.08273,.04842))
    return xy([(z+.00707,w,h,r) for z,w,h,r in P],cy=.0022,c=True)

def neck_ring():
    P=((.19026,.02006),(.1902,.02186),(.18958,.02320),(.18977,.02701),(.19036,.02856),
       (.19150,.02891),(.1929,.02867),(.19418,.02797),(.19465,.02702),(.19490,.02199),
       (.19482,.02118),(.19405,.02032),(.19260,.01989),(.19079,.01991))
    return disk(P,(CX,CY,0.),N=160,c=True)

def cap():
    P=((.18187,.01173),(.18194,.01688),(.18278,.01875),(.18451,.01917),(.18770,.01939),
       (.19140,.01940),(.19308,.02131),(.19400,.02383),(.19523,.02642),(.19648,.02845),
       (.19839,.02937),(.20111,.02950),(.20637,.02949),(.20995,.02914),(.21232,.02802),
       (.21444,.02622),(.2159,.02318),(.21693,.01895),(.21758,.01280),(.21779,.00408))
    def f(p,i):
        z,r=p;a=2*pi*i/180
        u=float(E((r-.021)/.0083)*E((z-.194)/.007)*E((.215-z)/.007))
        rr=r+.00142*u*cos(8*a+.2)+.00038*u*cos(16*a+.45)
        return(CX+rr*cos(a),CY+rr*sin(a),z)
    return stack(P,f,180,False)

def cap_disk():
    P=((.21691,.00741),(.21723,.01120),(.21760,.01336),(.21839,.01391),(.21885,.01305),
       (.21901,.00912),(.21919,.00433),(.21919,.00198))
    return disk(P,(CX,CY,0.),N=120,c=False)

def handle_arch():
    points=((HX,-.053,.1514),(HX,-.055,.1824),(HX,-.046,.2132),(HX,-.029,.2308),
            (HX,-.0016,.2368),(HX,.0269,.2332),(HX,.0504,.2194),(HX,.0611,.1919),
            (HX,.056,.15491))
    return line(points,.0154,.0137,.0019)

def handle_patch():
    P=((HX,-.029,.2308),(HX,-.017,.2347),(HX,.0009,.2361),(HX,.020,.2344),(HX,.032,.23148))
    return line(P,.01662,.01481,.0014)

def foot(x):
    return pill(.062*x,-.044,.0132,.0224,.0193,.0264,.0123,.00242)

def tyre(x):
    P=((.0911,.0177),(.09162,.01996),(.09239,.02168),(.09352,.0225),(.09477,HW),(.09777,HW),
       (.10174,HW),(.1045,.02252),(.10516,.02179),(.10581,.02028),(.10605,.0182),
       (.10584,.01706),(.10424,.01651),(.09344,.01651),(.0913,.01687))
    return around_x([(x*s,r) for s,r in P],WY,HW,128,True)

def hub(x):
    P=((.08908,.00221),(.08926,.01073),(.08980,.01429),(.09145,.01630),(.09381,.01799),
       (.09818,.01817),(.10246,.0178),(.10549,.01631),(.10652,.0144),(.1078,.01095),
       (.10810,.00812),(.10819,.00437),(.10781,.00213))
    return around_x([(x*s,r) for s,r in P],WY,HW,118,False)

def short_support(s):
    P=((.0740,.00111),(.0745,.00650),(.0754,.00742),(.08115,.00761),(.08702,.00749),
       (.08875,.00670),(.09081,.00455),(.10015,.00384),(.10273,.00269),(.10301,.00137))
    return around_x([(s*x,r) for x,r in P],WY,HW,106,False)

def wheel_rivet(x):
    P=((.10780,.0022),(.10821,.0047),(.10852,.00547),(.10943,.00561),(.11025,.00528),(.11080,.00395),(.11096,.00181))
    return around_x([(x*s,r) for s,r in P],WY,HW,88,False)

def socket():
    P=((.1050,.02624),(.1081,.02531),(.11224,.02317),(.1150,.02138),(.1173,.01989),
       (.1208,.01823),(.1268,.01741),(.1321,.01669),(.1367,.01551),(.13771,.01420),
       (.13746,.01298),(.13481,.01287),(.12638,.01267),(.11520,.01245),(.10689,.01228),
       (.10515,.01288),(.10316,.01555),(.10329,.01959),(.10367,.02283))
    return around_x(P,.027,.1072,144,True)

def socket_bronze():
    P=((.11418,.01826),(.11395,.02097),(.11451,.02159),(.11562,.02184),(.11665,.02183),
       (.11752,.02112),(.11735,.01972),(.11622,.01882),(.11513,.01847))
    return around_x(P,.027,.1072,136,True)

def belly():
    P=((-.0885,.03497,.01899,.01712,.1078),(-.0904,.03688,.02069,.01683,.10775),
       (-.09213,.03689,.02076,.01613,.1077),(-.09463,.03529,.01945,.01568,.10768),
       (-.09591,.03432,.01851,.01512,.10761))
    return xz(P,0.,False)

def light(k):
    return disk(((-.09669,.00160),(-.0968,.00299),(-.0967,.00401),(-.0964,.00424),
       (-.09528,.00425),(-.0943,.00388),(-.0938,.00320),(-.0937,.00145)),(.0138*k,0.,.1121),"Y",N=54)

def icon_wave(i):
    x=(i-1)*.00636
    P=[(x+.00107*sin(1.62*pi*t+.42*i),-.09581,.09810+.0104*t) for t in np.linspace(0.,1.,30)]
    return line(P,.000390,.000413,.00082)

HOSE=((.1270,.02701,.10715),(.1393,.0271,.1063),(.1609,.0460,.0965),
      (.1668,.0798,.0756),(.1542,.1129,.0532),(.1158,.1356,.0364),(.0552,.1442,.0254),
      (-.0119,.1454,.0226),(-.082,.1292,.0199),(-.1419,.1027,.0181),(-.1741,.0575,.01786),
      (-.1681,.0012,.0174),(-.1401,-.0549,.0170),(-.0921,-.1022,.0173),(-.0374,-.1318,.0218),
      (.0101,-.1424,.0372),(.0312,-.14258,.0435),(.0466,-.14258,.04461))
@lru_cache(maxsize=1)
def radial_route():
    return resample(cat(HOSE),.00136)

def hose():
    a,V=radial_route()
    r=.0125+(.00128*(.5+.5*np.cos(2*pi*a/.00822))**3-.00031)*E(a/.022)*E((a[-1]-a)/.026)
    return tubular(a,V,r,r*.977,44,np.full(len(a),.00864))

def wand():
    P=((.03709,.0092,.0430),(.03718,.0132,.0432),(.03795,.01512,.0434),(.03962,.01621,.0437),
       (.04368,.01621,.04402),(.0482,.01674,.04409),(.0546,.01837,.04452),(.0622,.01989,.0453),
       (.0756,.02168,.04667),(.0954,.02107,.0477),(.11581,.01933,.0481),(.13040,.01701,.04727),
       (.1453,.01629,.04673),(.1581,.01634,.04576),(.1654,.01631,.04489),(.17063,.01552,.04452),
       (.17414,.01441,.04413),(.17513,.01263,.04390),(.17481,.00988,.04407),(.17375,.00932,.04429),
       (.1697,.00926,.04474),(.1638,.00912,.04536),(.15947,.00811,.04592),(.15741,.00591,.04624),(.15711,.00225,.04629))
    def f(p,i):
        x,r,z=p;a=2*pi*i/144
        d=1.+.033*cos(4*a+.25)*float(E((r-.009)/.008))
        return(x,GY+.968*r*cos(a)*d,z+r*sin(a)*d)
    return stack(P,f,144,False)

def hose_end():
    P=((.03541,.01087),(.03538,.01202),(.03584,.01375),(.03700,.01448),(.0396,.01497),
       (.0416,.01541),(.0432,.01601),(.04473,.01606),(.04513,.01555),(.04491,.01388),
       (.04387,.01229),(.03958,.01132),(.03627,.01089))
    return around_x(P,GY,GZ,116,True)

def control_guard():
    P=((.0714,GY,.0366),(.0714,GY,.0234),(.0832,GY,.0105),(.1019,GY,.0091),
       (.1187,GY,.01188),(.1311,GY,.02213),(.1321,GY,.0368))
    return line(P,.0060,.00475,.0012)

def dummy_paddle():
    P=((.08401,GY,.0334),(.09229,GY,.02799),(.10207,GY,.02479),(.11219,GY,.02742))
    return line(P,.00572,.00381,.00108)

def thumb_bar(j):
    t=j/9
    return line(((.0715+.053*t,GY-.00453,.06411+.0026*sin(t*pi)),
                 (.0717+.053*t,GY-.00131,.06694+.0015*sin(t*pi)),
                 (.0718+.053*t,GY+.002,.06697+.0013*sin(t*pi)),
                 (.0718+.053*t,GY+.0051,.06441+.0021*sin(t*pi))),.00077,.00064,.0007)

def wand_collar():
    P=((.16173,.01526),(.16182,.01692),(.16249,.01783),(.16472,.01823),(.16690,.01801),(.16839,.0174),
       (.16903,.0153),(.16794,.01348),(.16553,.01312),(.16222,.01413))
    return around_x(P,GY,GZ,128,True)

NO=(.1652,GY,.0438)
NX=.9000
NZ=-sqrt(1.-NX*NX)
def brush_point(s,x,z):
    return(NO[0]+s*NX-z*NZ,NO[1]+x,NO[2]+s*NZ+z*NX)

def brush_base():
    P=((- .01132,.00161),(-.01130,.00438),(-.01056,.00796),(-.00924,.00875),(-.0044,.00886),
       (.00031,.00941),(.00342,.01166),(.00516,.01510),(.00781,.01925),(.01090,.02193),
       (.01338,.02314),(.01554,.02361),(.01834,.02354),(.02021,.02284),(.02115,.02133),
       (.0218,.01939),(.0219,.01728),(.02186,.01619),(.02077,.01376),(.0197,.01088),
       (.01973,.00916),(.01958,.00862),(.0182,.00748),(.01791,.00491),(.01794,.00211))
    return stack(P,lambda p,i:brush_point(p[0],p[1]*cos(2*pi*i/158),p[1]*sin(2*pi*i/158)),158,False)

def brush_trim():
    P=((.01581,.02295),(.01556,.02364),(.01582,.02416),(.01680,.02440),(.01856,.02418),
       (.01967,.02360),(.01996,.02296),(.01936,.02246),(.01781,.02246),(.01604,.02263))
    return stack(P,lambda p,i:brush_point(p[0],p[1]*cos(2*pi*i/136),p[1]*sin(2*pi*i/136)),136,True)

def brush_centertile():
    P=((.0189,.00337),(.01902,.00532),(.01957,.00650),(.02011,.00688),(.02075,.00654),(.02088,.00472),(.02092,.00103))
    return stack(P,lambda p,i:brush_point(p[0],p[1]*cos(2*pi*i/110),p[1]*sin(2*pi*i/110)),110,False)

TUFTS=(24,19,16)
def fibers():
    V=[];F=[];U=[]
    for i,n in enumerate(TUFTS):
        for j in range(n):
            a=2*pi*j/n+(.17*i);r=(.01918,.01548,.01237)[i]
            for k in range(16):
                phi=2*pi*k/16+.38*(j%3)
                sx=.00108*cos(phi);sz=.00108*sin(phi)
                s0=.02065-.00042*i
                l=(.01292,.01173,.01193)[i]-.00065*cos(i+14*j+k*.83)
                P=((0.,.000261),(.11,.000253),(.32,.000215),(.62,.000200),(.88,.000167),(1.,.000125))
                def f(p,c):
                    t,w=p;b=2*pi*c/8
                    X=(r+.00132*t*t+.00078*cos(phi)*t)*cos(a)+sx+w*cos(b)
                    Z=(r+.00122*t*t+.00105*sin(phi)*t)*sin(a)+sz+w*sin(b)
                    return brush_point(s0+l*t,X,Z)
                v,f_,u=stack(P,f,8,False);n0=len(V);V.extend(v);F.extend(tuple(x+n0 for x in e) for e in f_);U.extend(u)
    return V,F,U

def specs():
    Q=[("single blind-fill sculpted almond capsule shell",body(),"cream",2),
       ("burnt brick floating capsule base skirt",skirt(),"clay",0),
       ("worn bronze trim to cool decorative top recess",neck_ring(),"bronze",0),
       ("plain backed broad removable decorative cap",cap(),"olive",2),
       ("thin oiled cork crown button",cap_disk(),"cork",2),
       ("domed almond true carry opening arch",handle_arch(),"cream",2),
       ("soft olive handle overmold",handle_patch(),"olive",2),
       ("independent right outward braided hose collar",socket(),"olive",0),
       ("stacked antique bronze collar reveal",socket_bronze(),"bronze",0),
       ("matte inset blank body marker plate",belly(),"olive",2),
       ("open annular woven cloth effect external hose",hose(),"weft",0),
       ("wand true blind nozzle socket and intact closure",wand(),"olive",2),
       ("hollow exterior rear wand cuff",hose_end(),"clay",0),
       ("rounded low wand trigger shell guard",control_guard(),"olive",2),
       ("inactive terracotta handle paddle",dummy_paddle(),"clay",2),
       ("Cocoa colored round stub brush accessory",brush_base(),"olive",2),
       ("caramel colored brush collar guide trim",brush_trim(),"clay",0),
       ("central domed inert blank brush face",brush_centertile(),"bronze",2),
       ("soft tactile detail filaments",fibers(),"soft",32*sum(TUFTS)),
       ("warm neck accent at wand nose",wand_collar(),"bronze",0)]
    for s,k in ((-1,"left"),(1,"right")):
        Q.extend(((k+" corpus foot contact pad",foot(s),"basalt",2),
                  (k+" matte wheel annular rim",tyre(s),"basalt",0),
                  (k+" earth tone small closed wheel hub",hub(s),"clay",2),
                  (k+" bronze outer wheel rivet",wheel_rivet(s),"bronze",2),
                  (k+" discrete short fixed wheel stub",short_support(s),"olive",2),
                  (k+" inactive cue light",light(s),"sand",2)))
    for j in range(3):Q.append((f"{j+1} raised inert motif stroke",icon_wave(j),"sand",2))
    for j in range(10):Q.append((f"{j+1:02} tactile raised staff ridge",thumb_bar(j),"basalt",2))
    return Q

def mat(n,c,r,m=0.,img=None,spec=.24):
    a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    p=a.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=spec
    if img is not None:
        N=a.node_tree.nodes;L=a.node_tree.links
        t=N.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear";L.new(t.outputs["Color"],p.inputs["Base Color"])
    return a

def materials(out):
    O.clear()
    N=640;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(382)
    g=rng.normal(0.,.0046,(N,N))+.0036*np.sin(2*pi*(x*75.3+y*1.7))+.0019*np.sin(2*pi*(y*97.+x*2.1))
    def tex(k,c,K,w=(.97,.78,.49)):
        A=np.clip(np.asarray(c)[None,None,:]+K[:,:,None]*np.asarray(w),0.,1.).astype(np.float32)
        return image_from_values("H382 original "+k,A,out/(k+".png"),"sRGB")
    t=2*pi*(x*49.+13*y);l=2*pi*(x*49.-13*y)
    b=(.48*np.sin(t+.54*np.sin(l))+.41*np.sin(l+.43*np.sin(t))+.22*np.cos(t+l))*.0235
    b+=.0036*rng.normal(0.,1.,(N,N))
    co=.014*rng.normal(size=(N,N))
    for j in range(660):
        a,c=rng.integers(0,N,2);w=rng.integers(1,8);h=rng.integers(1,6)
        co[max(0,a-w):min(N,a+w+1),max(0,c-h):min(N,c+h+1)]+=rng.uniform(-.084,.072)
    O.update(cream=mat("Warm toasted almond appliance enamel",(.431,.341,.229),.577,.14,tex("almond-shell",(.431,.341,.229),g)),
             clay=mat("Deep sun-dried terracotta trim",(.383,.140,.076),.619,.09,tex("brick-trim",(.383,.140,.076),g*.92)),
             olive=mat("Dark chamomile-olive soft tooling",(.114,.142,.088),.661,spec=.174),
             weft=mat("True dark woven wine-brown hose",(.152,.071,.061),.833,img=tex("diagonal-wine-herringbone",(.152,.071,.061),b,(1.,.74,.57)),spec=.16),
             cork=mat("Oiled cinnamon flecked cork disk",(.335,.184,.092),.714,img=tex("cola-cork",(.335,.184,.092),co),spec=.179),
             bronze=mat("Dark honeyed brass border rings",(.273,.164,.075),.425,.69),
             basalt=mat("Warm gray outsole and tactile ribs",(.080,.064,.053),.789,spec=.154),
             soft=mat("Tawny ginger flexible detail filaments",(.335,.189,.094),.840,spec=.15),
             sand=mat("Unlit cream visualization marks",(.54,.405,.237),.72,spec=.157))

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H382 capsule enamel and formed upholstery UV")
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

def assess(T,V,raise_,hit):
    def ray(t,o,d,n=1.):
        v,_,_,k=t.ray_cast(o,d,n)
        return None if v is None else k
    body="single blind-fill sculpted almond capsule shell";B=T[body];CAP="plain backed broad removable decorative cap"
    h=T["domed almond true carry opening arch"];Q=[];Q0=[]
    for x in CX+np.linspace(-.0084,.0084,11):
        for y in CY+np.linspace(-.0084,.0084,11):
            r=ray(B,(x,y,.253),(0.,0.,-1.),.145)
            if r is None or not .1533<.253-r<.161:
                raise ValueError(f"top form is solid or bottomless (must have blind shaping) {x,y,r}")
            Q.append(r)
    for t in np.linspace(0.,2*pi,32,endpoint=False):
        x=CX+.0234*cos(t);y=CY+.0234*sin(t)
        r=ray(B,(x,y,.238),(0.,0.,-1.),.085)
        if r is None or not .189<.238-r<.194:raise ValueError(f"lost decorative mouth surround {x,y,r}")
        Q0.append(r)
    RR=T["worn bronze trim to cool decorative top recess"]
    capmoves=0
    for t in np.linspace(.010,.066,15):
        R=raise_(CAP,(0.,0.,t))
        if R.overlap(B) or R.overlap(RR) or R.overlap(h):raise ValueError("detached cap photo parts collide")
        capmoves+=1
    H=[]
    for y in np.linspace(-.027,.029,17):
        for z in np.linspace(.192,.215,9):
            if any(ray(t,(.024,y,z),(1.,0.,0.),.060) is not None for t in (h,B)):
                raise ValueError(f"contiguous arch loop visually obstructed {y,z}")
            H.append((y,z))
    A=T["open annular woven cloth effect external hose"]
    A0="independent right outward braided hose collar"
    a,P=radial_route();N,F=frame(P)
    S=[]
    for j in np.linspace(22,len(a)-23,31).astype(int):
        o=P[j]
        for t in np.linspace(0.,2*pi,20,endpoint=False):
            d=N[j]*cos(t)+F[j]*sin(t)
            r=ray(A,tuple(o),tuple(d),.018)
            if r is None or not .00848<r<.00879:
                raise ValueError(f"annular external dry hose shell lost {j,r}")
            S.append(r)
    if A.overlap(B) or not hit("open annular woven cloth effect external hose",A0):
        raise ValueError("coil crosses body or fails decorative collar mount")
    W=T["wand true blind nozzle socket and intact closure"];N0=0
    # This recess is deliberately blind; do not suggest a practical steam path.
    for y in GY+np.linspace(-.0038,.0038,9):
        for z in .0447+np.linspace(-.0018,.0037,7):
            r=ray(W,(.192,y,z),(-1.,0.,0.),.080)
            if r is None or not .1569<.192-r<.1619:raise ValueError(f"wand must remain visibly but blindly recessed {y,z,r}")
            N0+=1
    holder="Cocoa colored round stub brush accessory"
    if not hit("wand true blind nozzle socket and intact closure",holder) or not hit("soft tactile detail filaments",holder):
        raise ValueError("ungrouped wet-detail brush silhouettes")
    if not hit(body,"domed almond true carry opening arch"):
        raise ValueError("arch stand isolated from decorative canister")
    G=[]
    for k in ("left","right"):
        for n in (" corpus foot contact pad"," matte wheel annular rim"):
            z=float(np.min(V[k+n][:,2]))
            if abs(z)>2.e-6:raise ValueError(f"floor placement is not grounded {k+n,z}")
            G.append(z)
        if hit(k+" matte wheel annular rim",body) or hit(k+" matte wheel annular rim","burnt brick floating capsule base skirt") or not hit(k+" discrete short fixed wheel stub",body):
            raise ValueError(f"wheel housing intersects or risks floating shell {k}")
    return {"blind_mouth_floor_rays":len(Q),"decorative_rim_rays":len(Q0),"detached_cap_noncontact_poses":capmoves,
            "true_handle_aperture_rays":len(H),"annular_external_hose_samples":len(S),"hose_dry_inner_radius_bounds_mm":[1e3*min(S),1e3*max(S)],
            "intentionally_blind_wand_section_paths":N0,"co_planar_contact_components":len(G),"individual_soft_contact_filaments":16*sum(TUFTS)}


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
    if set(OB)!=set(target):raise ValueError(f"expected isolated inert canister object: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid inert canister component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (382.<dm[0]<407. and 312.<dm[1]<342. and 233.<dm[2]<264.):
        raise ValueError(f"unexpected appliance bounds {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda k,d:tree_shift(OB[k],d),lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=4 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated appliance pieces or woven/porcelain/trim/cork bitmaps missing")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("unpowered appearance must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"cold inert appearance. No internal functioning boiler, connected fluid passage, steam, electricity, pressure, temperature, real use or sanitation."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original cool inert residential detail steam cleaner exterior. Decorative blind recess and short hose wand set it apart; no boiler, heating, pressure or operation."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)






def stage(OB,view):
    if view!="cap":return
    m=Matrix.Translation((-.0345,.0142,.0675))
    for n in ("plain backed broad removable decorative cap","thin oiled cork crown button"):
        o=OB[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.00024
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.085,.058,.046,1.);p.inputs["Roughness"].default_value=.914
    p.inputs["Specular IOR Level"].default_value=.138
    V={"hero":((.402,-.490,.435),(.000,-.008,.100),.534,1.03,-2.21,.375),
       "tip":((.311,-.229,.129),(.1709,-.1437,.0391),.146,.92,-2.22,.111),
       "cap":((.241,-.198,.371),(.0028,.011,.180),.352,.95,-2.29,.241),
       "rear":((-.397,.506,.399),(.000,-.007,.101),.544,1.02,-2.23,.382)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.154;k.inputs["Color"].default_value=(.241,.201,.162,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-.98,-.74,.98);l.data.energy=483*side;l.data.size=.86*s0;l.data.size_y=.47*s0;l.data.color=(1.,.907,.813)
        elif l.location.y>0:
            o=(.74,1.00,.91);l.data.energy=354*side;l.data.size=.70*s0;l.data.size_y=.47*s0;l.data.color=(.875,.934,1.)
        else:
            o=(1.12,-.60,.45);l.data.energy=140*side;l.data.size=.83*s0;l.data.size_y=.43*s0;l.data.color=(1.,.933,.837)
        if view=="tip":o=(o[0],o[1]*1.09,o[2]*.85)
        if view=="rear":o=(o[0],-o[1],o[2])
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","tip","cap","rear"),default="hero")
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
