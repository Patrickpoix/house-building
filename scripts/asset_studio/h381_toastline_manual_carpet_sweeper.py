"""H381 'Toastline', mechanical carpet sweeper.

Wheel-to-cross-brush contact geometry, four independent treaded wheels, two
hinged debris cups and a separate long hinged handle. An inert dry visual
model, not an electric vacuum, and not a cleaning or engineering proof.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,hypot,atan2
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H381"
REFS=("https://www.ewbank.co.uk/products/evo3-manual-carpet-sweeper ; "
      "https://www.bissell.com/s/bissell_ca/product/easysweep%C2%AE-compact-manual-sweeper-2484C.html")
O={}
CW=.0262
BW=.03540
DW=.04970
DR=.024245
OPEN=23*pi/180.
PY=.00840
PZ=.10840
RX=.127
PL=.1047
PCH=.0176
SIDE=(-1,1)
def E(t):
    t=np.clip(t,0.,1.)
    return t*t*t*(t*(t*6-15)+10)

def cat(P,shape=.5,n=44):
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

def hood():
    P=((.01588,.1464,.1041,.0390),(.0166,.1480,.10582,.03835),(.01807,.1490,.10710,.03907),
       (.0217,.15152,.10861,.04011),(.02782,.15489,.11094,.04238),(.0396,.15558,.11168,.04343),
       (.0528,.1532,.1101,.0429),(.06323,.1492,.10732,.04215),(.07244,.1439,.10198,.04102),
       (.08068,.1342,.09315,.0389),(.08467,.1269,.08664,.03563),(.08743,.11192,.07620,.0334),
       (.08789,.0945,.06720,.0272),(.08812,.0714,.05238,.0258),
       (.08801,.0380,.03100,.0183),(.08798,.00933,.00683,.0051))
    Q=((.08424,.0056,.00449,.00325),(.08427,.02144,.01726,.0121),(.08426,.0570,.03989,.0232),
       (.08380,.0786,.055,.0263),(.08362,.1017,.0701,.03228),(.08166,.11829,.08314,.03474),
       (.07862,.12965,.08952,.0363),(.07202,.13963,.09912,.0387),(.06354,.1458,.10481,.0400),
       (.0514,.14931,.10767,.0409),(.04001,.15173,.10887,.0405),(.0292,.15184,.10877,.03948),
       (.02209,.14869,.10641,.03824),(.0180,.14612,.10319,.03770),(.01593,.14548,.10272,.03766))
    def f(P,j):
        z,w,d,r=P;x,y=corner(w,d,r,j)
        return(x,y,z+.00112*(y/.111)**3+.00038*cos(16*x)*sin(11*y))
    # Close roof with independently capped center of the outer and inner dome.
    return stack(P[::-1]+Q[::-1],f,112,False)

def lower_band():
    P=((.02211,.149,.1052,.0381),(.0212,.15147,.1081,.0400),(.02187,.15301,.1094,.04013),
       (.02353,.15492,.11080,.04147),(.02756,.15638,.11245,.04208),(.03507,.15664,.11324,.04289),
       (.03658,.15615,.11319,.04247),(.03763,.15486,.11195,.04208),(.03800,.1537,.11069,.0422),
       (.03536,.1532,.10963,.0421),(.02965,.15278,.10921,.04110),(.0253,.15112,.10764,.03934))
    return xy(P,c=True)

def roof_inlay():
    P=((.08589,.0734,.0405,.0251),(.08625,.07485,.0415,.0257),(.08715,.07592,.0423,.0259),
       (.08827,.0763,.0428,.0261),(.08894,.07542,.04195,.02545),(.08956,.07382,.04098,.0254),
       (.08964,.0692,.03838,.02415))
    return xy(P,0.,-.051,False)

def bridge(x,y,z,w=.018,d=.010,h=.019):
    return pill(x,y,z,w,d,h,.006,.0016)

def tread(s,k):
    y=k*DW;P=((.1185,.0206),(.11844,.02300),(.1187,.02482),(.11925,.02568),(.1205,CW),
       (.1222,CW),(.1250,CW),(.1294,CW),(.1322,CW),(.1340,CW),(.13535,.02583),(.13658,.02493),
       (.13708,.02350),(.13724,.02142),(.13688,.02028),(.13361,.0198),(.12596,.01980),
       (.12051,.0198),(.11869,.02011))
    return around_x([(s*x,r) for x,r in P],y,CW,152,True)

def hub(s,k):
    y=k*DW
    P=((.1168,.0041),(.1168,.00962),(.11703,.01500),(.11830,.01940),(.1194,.02126),
       (.1235,.02170),(.13174,.02178),(.13658,.02145),(.13754,.02045),(.1383,.01930),
       (.1391,.0160),(.13946,.01270),(.13939,.0094),(.13879,.0070),(.13842,.00404),
       (.13796,.00347),(.13640,.00341),(.1216,.00341),(.1182,.00349))
    return around_x([(s*x,r) for x,r in P],y,CW,136,True)

def wheel_pin(s,k):
    y=k*DW
    P=((.10585,.00111),(.1061,.00222),(.1071,.00305),(.11776,.00306),(.1318,.00304),
       (.13858,.00303),(.13923,.00326),(.13965,.00423),(.14036,.00501),(.14085,.00489),
       (.14121,.00461),(.14138,.00344),(.14143,.00138))
    return around_x([(s*x,r) for x,r in P],y,CW,112,False)

def transfer(s):
    P=((.1128,.0186),(.11359,.02080),(.1150,.02289),(.1172,.02396),(.1183,DR),
       (.1210,DR),(.1260,DR),(.1312,DR),(.13385,DR),(.13569,.02397),(.1371,.0220),
       (.13732,.01931),(.13725,.0140),(.13593,.0088),(.13438,.00608),(.13269,.00547),
       (.1195,.00547),(.1159,.00555),(.11336,.00591),(.11232,.00837),(.11227,.01175))
    return around_x([(s*x,r) for x,r in P],0.,BW,180,True)

def cross_spindle():
    P=((- .14172,.0018),(-.14143,.00388),(-.14091,.00521),(-.13965,.0060),(-.13852,.00585),
       (-.13763,.00509),(-.11341,.00508),(-.11182,.00788),(-.10908,.00805),(-.10506,.00613),
       (-.093,.00565),(.093,.00565),(.10506,.00613),(.10908,.00805),(.11182,.00788),
       (.11341,.00508),(.13763,.00509),(.13852,.00585),(.13965,.0060),(.14091,.00521),
       (.14143,.00388),(.14172,.0018))
    return around_x(P,0.,BW,160,False)

def brush_center():
    P=((- .109,.0070),(-.10868,.00895),(-.10786,.01062),(-.10627,.0117),(-.1012,.01194),
       (-.088,.01181),(-.070,.01163),(-.045,.01161),(-.010,.01152),(.033,.01152),
       (.062,.01176),(.093,.01190),(.1038,.01175),(.10759,.00984),(.1085,.00856),
       (.10867,.00643),(.10667,.00575),(.10345,.00562),(-.10293,.00562),(-.10719,.00594))
    return around_x(P,0.,BW,162,True)

def bristles():
    B=[([],[],[]) for _ in range(2)]
    for r in range(5):
        for j in range(33):
            x=-.1005+j*.00628+.00036*sin(r*3.18+j)
            phase=2*pi*r/5+1.64*(x/.106)+.09
            V,F,U=B[(r+j//4)%2]
            for k in range(14):
                ni=k%7;sgn=1 if k<7 else -1
                shift=.00042*ni*sgn
                turn=(ni-3)*.0135+.0065*sgn
                def f(t,i):
                    s,r0=t;R=.01085+s*(.02315+.00058*sin(7*x+r+j*1.34+k))
                    a=phase+turn+.116*s+.025*sgn*s*s
                    ys=R*cos(a);zs=R*sin(a)
                    X=x+shift+.0052*s*s*sgn
                    if BW+zs<.00075:
                        zs=.00075-BW+.00044*(.5+.5*sin(k*.93+j*.46))
                    q=2*pi*i/7;b=r0*sin(q)
                    return(X+r0*cos(q),ys-b*sin(a),BW+zs+b*cos(a))
                P=((0.,.000298),(.12,.000281),(.46,.000243),(.73,.000212),(.93,.000175),(1.,.000127))
                v,h,u=stack(P,f,7,False);N=len(V);V.extend(v);F.extend(tuple(j+N for j in q) for q in h);U.extend(u)
    return B

def pan(s):
    cy=s*.0768
    P=((.01131,.0863,.0221,.0093),(.01164,.0929,.0256,.01045),(.01221,.09814,.02802,.01092),
       (.01339,.10201,.03041,.01133),(.01619,.10422,.03195,.01162),(.02116,.10542,.03270,.01192),
       (.02510,.10618,.03318,.01251),(.02706,.10609,.03345,.01224),(.02833,.10543,.03341,.0118),
       (.02889,.10442,.03314,.01152),(.02894,.1035,.03241,.01114),(.02866,.10271,.03144,.01048),
       (.02685,.10237,.03054,.01038),(.02153,.10188,.02972,.01037),(.01740,.10007,.02814,.01002),
       (.01559,.09628,.02563,.00959),(.01462,.09121,.02268,.00873))
    def f(P,j):
        z,w,d,r=P;x,y=corner(w,d,r,j)
        q=s*y/.034
        return(x,cy+y-s*.00750*E(q/.92),z+.00615*q*E((z-.0113)/.018)+.0004*cos(36*x))
    return stack(P,f,112,False)

def pan_axle(s):
    P=((- .0997,.00102),(-.0994,.0029),(-.09901,.00330),(-.0986,.0025),(-.0964,.00192),
       (-.008,.00188),(.008,.00188),(.0964,.00192),(.0986,.0025),(.09901,.00330),(.0994,.0029),(.0997,.00102))
    return around_x(P,s*PL,PCH,100,False)

def pan_eye(s,i,attach):
    u=(-.084,.084)[i];r=.00437 if attach else .00511
    A=u+(-.0023 if attach else -.0119);B=u+(.0023 if attach else -.00331)
    P=((A,.00257),(A+.00069,.00227),(B-.00069,.00227),(B,.00257),(B,r-.00034),
       (B-.00056,r),(A+.00058,r),(A,r-.00038))
    return around_x(P,s*PL,PCH,108,True)

def pan_leaf(s,i):
    return bridge((-.0839,.0839)[i],s*.10426,.0268,.0080,.0055,.0192)

def pan_tab(s):
    return bridge(0.,s*.0798,.0154,.0169,.0102,.0168)

def side_stay(s,k):
    return bridge(s*.1098,k*DW,.0516,.0078,.00955,.0574)

def stay_bore(s,k):
    A=(.1046,.1069,.10752,.11094,.11303,.11582,.11691);n=.0074
    P=((A[0],.0039),(A[1],.0036),(A[2],.00356),(A[3],.00355),(A[4],.00357),
       (A[5],.0036),(A[6],.00385),(A[6],n-.0006),(A[5],n),(A[1],n),(A[0],n-.0007))
    return around_x([(s*x,r) for x,r in P],k*DW,CW,106,True)

def center_stay(s):
    return bridge(s*.1095,0.,.055,.0081,.0141,.047)

def center_ring(s):
    P=((.1035,.00556),(.105,.00537),(.11203,.00535),(.1143,.00555),(.1143,.00863),
       (.11355,.00904),(.10462,.00908),(.1034,.00868))
    return around_x([(s*x,r) for x,r in P],0.,BW,112,True)

def fixed_handle_eye(s):
    P=((.01337,.00547),(.01405,.00512),(.01970,.00508),(.02573,.00508),(.02887,.00520),
       (.02926,.00598),(.02927,.01092),(.02859,.01161),(.02670,.01201),(.01537,.01203),
       (.01381,.01162),(.01352,.01120))
    return around_x([(s*x,r) for x,r in P],PY,PZ,132,True)

def fixed_handle_base(s):
    return bridge(s*.0221,.0104,.09091,.0103,.0185,.0249)

def handle_bore_slider():
    P=((- .01235,.00552),(-.01177,.00534),(-.0091,.00531),(.0091,.00531),(.01177,.00534),
       (.01235,.00552),(.01235,.00976),(.0116,.01087),(.0093,.01140),(-.0093,.01140),
       (-.0116,.01087),(-.01235,.00976))
    return around_x(P,PY,PZ,126,True)

def handle_pin():
    P=((- .03288,.0022),(-.03265,.00408),(-.03228,.00556),(-.03173,.00609),(-.03119,.00631),
       (-.03065,.00577),(-.03013,.00481),(-.02938,.00466),(.02938,.00466),(.03013,.00481),
       (.03065,.00577),(.03119,.00631),(.03173,.00609),(.03228,.00556),(.03265,.00408),(.03288,.0022))
    return around_x(P,PY,PZ,146,False)

def handle_lathe(P,c=True,N=120):
    def f(p,i):
        a=2*pi*i/N;l,r=p
        return(r*cos(a),PY+l*sin(OPEN)+r*sin(a)*cos(OPEN),PZ+l*cos(OPEN)-r*sin(a)*sin(OPEN))
    return stack(P,f,N,c)

def staff_lo():
    P=((.0105,.0085),(.0118,.00925),(.0200,.01005),(.03292,.01016),(.0461,.0100),
       (.0564,.00949),(.0754,.00926),(.0993,.00902),(.3542,.0088),(.4058,.00878),
       (.4223,.00864),(.42330,.00793),(.4221,.00756),(.4157,.00756),(.3622,.00781),
       (.084,.00815),(.05134,.00832),(.03163,.00781),(.0151,.00766))
    return handle_lathe(P,True)

def connector():
    P=((.3911,.00855),(.39193,.00885),(.3932,.00963),(.39477,.01007),(.41837,.01011),
       (.43338,.01006),(.44351,.00988),(.44408,.00924),(.44327,.00815),
       (.43974,.00776),(.40776,.00773),(.39275,.00809),(.39150,.00834))
    return handle_lathe(P,True)

def staff_hi():
    P=((.4086,.00798),(.40921,.00854),(.41124,.00858),(.43297,.00864),(.44778,.00870),
       (.47091,.00848),(.69174,.00843),(.86008,.00843),(.8952,.0085),(.9601,.00830),
       (.96308,.00777),(.96287,.00725),(.95660,.00715),(.9067,.00716),(.8329,.00742),
       (.4396,.00738),(.4107,.00715),(.40888,.00730))
    return handle_lathe(P,True)

def top_grip():
    P=((.86756,.00837),(.86756,.00916),(.86850,.01020),(.87074,.01140),(.87529,.01214),
       (.88823,.01261),(.91844,.01247),(.9538,.01185),(.9692,.01105),(.98806,.01074),
       (.99693,.01132),(1.0032,.01186),(1.0062,.01143),(1.0087,.0105),(1.00991,.00817),
       (1.0101,.00312),(1.00978,.00101))
    return handle_lathe(P,False)

def grip_seam():
    P=((.8853,.01213),(.8856,.01256),(.8862,.01301),(.88938,.01300),(.89017,.01258),
       (.89059,.01211),(.88991,.01189),(.88651,.01191))
    return handle_lathe(P,True)

def specs():
    Q=[("smooth olive main open-bottom metal bonnet",hood(),"sage",2),
       ("continuous amber cork-rubber perimeter trim",lower_band(),"band",0),
       ("warm porcelain molded heel inset",roof_inlay(),"ceram",2),
       ("manual central working cross spindle",cross_spindle(),"brass",2),
       ("cross brush hard cylindrical carder cartridge",brush_center(),"bronze",0),
       ("articulating handle collar eye",handle_bore_slider(),"sage",0),
       ("retained stationary long handle pivot pin",handle_pin(),"brass",2),
       ("articulating lower long staff",staff_lo(),"creammetal",0),
       ("articulating midstaff narrow lock sleeve",connector(),"brass",0),
       ("articulating upper long staff",staff_hi(),"creammetal",0),
       ("articulating warm natural cork palm grip",top_grip(),"cork",2),
       ("articulating discreet wear line on palm grip",grip_seam(),"band",0)]
    for k,G in enumerate(bristles()):
        Q.append(("spiraling independent fiber tufts "+str(k+1),G,"bark" if k else "tan",2*(len(G[0])//44)))
    for s in SIDE:
        k="near" if s==-1 else "far"
        Q.extend(((k+" fixed handle mount eye",fixed_handle_eye(s),"brass",0),
                  (k+" fixed handle mount riser",fixed_handle_base(s),"sage",2),
                  (k+" coaxial brush transfer friction wheel",transfer(s),"band",0),
                  (k+" transverse roll interior fixed anchor",center_stay(s),"sage",2),
                  (k+" transverse roll true bearing",center_ring(s),"brass",0),
                  (k+" independent hinged empty dust pocket",pan(s),"ceram",2),
                  (k+" stationary dust pocket hinge shaft",pan_axle(s),"brass",2),
                  (k+" moveable dust pocket low thumb tab",pan_tab(s),"band",2)))
        for i in (0,1):
            l=k+f" pocket joint {i+1} "
            Q.extend(((l+"static outside eye",pan_eye(s,i,False),"sage",0),
                      (l+"moving pan eye",pan_eye(s,i,True),"brass",0),
                      (l+"moving pan support leaf",pan_leaf(s,i),"ceram",2)))
        for j in SIDE:
            l=k+(" leading " if j==-1 else " trailing ")
            Q.extend(((l+"rubber ground tread",tread(s,j),"band",0),(l+"hub keyed through eye",hub(s,j),"ceram",0),
                      (l+"captured head spindle",wheel_pin(s,j),"brass",2),(l+"static inner housing tab",side_stay(s,j),"sage",2),
                      (l+"independent round axle holder",stay_bore(s,j),"bronze",0)))
    return Q

def mat(n,c,r,m=0.,img=None,spec=.24):
    a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    q=a.node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(*c,1.);q.inputs["Roughness"].default_value=r
    q.inputs["Metallic"].default_value=m;q.inputs["Specular IOR Level"].default_value=spec
    if img is not None:
        N=a.node_tree.nodes;L=a.node_tree.links
        t=N.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear";L.new(t.outputs["Color"],q.inputs["Base Color"])
    return a

def materials(out):
    O.clear()
    N=640;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(381)
    g=rng.normal(0.,.0038,(N,N))+.0033*np.sin(2*pi*(x*53.8+y*.8))+.0019*np.sin(2*pi*(y*81.+x*3.1))
    def tex(k,c,K):
        A=np.clip(np.asarray(c)[None,None,:]+K[:,:,None]*np.asarray((.97,.78,.49)),0.,1.).astype(np.float32)
        return image_from_values("H381 original "+k,A,out/(k+".png"),"sRGB")
    corkg=.020*rng.normal(size=(N,N))
    # Particle-field flecks in cork, irregular rather than woodgrain.
    for _ in range(1080):
        a,b=rng.integers(0,N,2);w=rng.integers(1,8);h=rng.integers(1,5)
        corkg[max(0,a-w):min(N,a+w+1),max(0,b-h):min(N,b+h+1)]+=rng.uniform(-.10,.077)
    O.update(sage=mat("Soft toasted moss enamel",(.210,.239,.134),.521,.24,tex("moss-enamel",(.210,.239,.134),g),spec=.244),
             ceram=mat("Spun oat-cream enamel on pockets",(.472,.363,.233),.575,.14,tex("oat-enamel",(.472,.363,.233),g*.91)),
             band=mat("Ochre umber elastomer belt",(.249,.127,.070),.762,spec=.154),
             cork=mat("Warm dotted cork grip",(.367,.213,.106),.791,img=tex("cork-fleck",(.367,.213,.106),corkg*.69),spec=.151),
             bronze=mat("Dark underframe satin steel",(.117,.091,.057),.488,.51),
             brass=mat("Neutrally aged brass bushings",(.246,.145,.056),.443,.64),
             creammetal=mat("Muted warm brushed extension tube",(.342,.303,.238),.472,.58),
             bark=mat("Pale tan low-shine working fiber",(.431,.274,.137),.853,spec=.133),
             tan=mat("Deep cocoa matte working fiber",(.208,.129,.077),.838,spec=.133))

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H381 enamel / cork / fibers UV")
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





def pivot(a,y,z):
    return Matrix.Translation((0.,y,z))@Matrix.Rotation(a,4,"X")@Matrix.Translation((0.,-y,-z))

def posed_tree(o,a,y,z):
    m=pivot(a,y,z)@o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons])

def assess(T,V,move,over):
    def ray(t,o,d,n=1.):
        v,_,_,k=t.ray_cast(o,d,n)
        return None if v is None else k
    gaps=[];witness=0;floor=0;poses=0;pan_open=0;holes=0;handle=0
    body=T["smooth olive main open-bottom metal bonnet"]
    brush=T["cross brush hard cylindrical carder cartridge"]
    for s,k in zip(SIDE,("near","far")):
        dname=k+" coaxial brush transfer friction wheel";D=T[dname]
        if ray(D,(-.190,0.,BW),(1.,0.,0.),.386) is not None:
            raise ValueError("brush drive chamfer not a through hub")
        for j,c in zip(SIDE,("leading","trailing")):
            n=k+" "+c+" ";w=n+"rubber ground tread";tr=T[w]
            pin=T[n+"captured head spindle"];h=T[n+"hub keyed through eye"]
            y=j*DW;d=sqrt(y*y+(CW-BW)**2);v=(0.,-y/d,(BW-CW)/d)
            for x in np.linspace(.1218,.1308,17)*s:
                p=(x,y+v[1]*(CW+.003),CW+v[2]*(CW+.003))
                q=(x,-v[1]*(DR+.003),BW-v[2]*(DR+.003))
                a=ray(tr,p,tuple(-e for e in v),.013);b=ray(D,q,v,.013)
                if a is None or b is None:raise ValueError("wheel-to-roll annular band absent")
                g=d-CW-DR+a+b-.006
                if not .000076<g<.000138:raise ValueError(f"friction drive witness not geometric {s,j,x,g}")
                gaps.append(g)
            if tr.overlap(D) or tr.overlap(T[n+"static inner housing tab"]):
                raise ValueError(f"drive wheel intersects material {s,j}")
            if abs(float(V[w][:,2].min()))>3e-6:raise ValueError("matching co-planar ground wheels lost")
            for x in np.linspace(.1223,.1322,9)*s:
                u=ray(tr,(x,y,-.021),(0.,0.,1.),.035)
                if u is None or not .020997<u<.021005:raise ValueError("ground contact witness missing")
                floor+=1
            for x in np.linspace(.1210,.1350,6)*s:
                for t in np.linspace(0.,2*pi,16,endpoint=False):
                    o=(x,y,CW);d=(0.,cos(t),sin(t))
                    a=ray(h,o,d,.009);b=ray(pin,o,d,.009)
                    if a is None or b is None or not .00031<a-b<.00043:
                        raise ValueError("wheel hub axial clearance missing")
                    witness+=1
        pn=k+" independent hinged empty dust pocket"
        for a in np.linspace(0.,1.05,17):
            A=move(pn,s*a,s*PL,PCH)
            if A.overlap(body) or A.overlap(brush) or A.overlap(D):
                raise ValueError(f"pan motion collides with shell, drive or brush {k,a}")
            poses+=1
        for x in np.linspace(-.077,.077,15):
            for y in s*(.0764+np.linspace(-.012,.012,11)):
                g=ray(T[pn],(x,y,.055),(0.,0.,-1.),.050)
                if g is None or not .0133<.055-g<.0195:
                    raise ValueError(f"solid pan/false shallow debris pocket {k,x,y,g}")
                pan_open+=1
        for j,z in ((1,-.084),(2,.084)):
            p=k+f" pocket joint {j} "
            if not over(p+"moving pan support leaf",pn) or not over(p+"moving pan support leaf",p+"moving pan eye"):
                raise ValueError(f"uncaptured pan axis leaf {p}")
            t=T[p+"moving pan eye"];h=T[k+" stationary dust pocket hinge shaft"]
            for x in z+np.linspace(-.00125,.00125,7):
                for a in np.linspace(0.,2*pi,16,endpoint=False):
                    o=(x,s*PL,PCH);d=(0.,cos(a),sin(a))
                    u=ray(t,o,d,.009);w=ray(h,o,d,.009)
                    if u is None or w is None or not .00033<u-w<.00052:
                        raise ValueError("hinged dust cup axial clearance")
                    holes+=1
    fixed=[T[k+" fixed handle mount eye"] for k in ("near","far")]
    for a in np.linspace(OPEN,1.545,15):
        for n in ("articulating handle collar eye","articulating lower long staff"):
            x=move(n,OPEN-a,PY,PZ)
            if x.overlap(body) or any(x.overlap(g) for g in fixed):raise ValueError(f"skeletal handle pivot collision {n,a}")
        handle+=1
    for n in ("spiraling independent fiber tufts 1","spiraling independent fiber tufts 2"):
        vv=V[n];r=np.linalg.norm(vv[:,1:]-(0.,BW),axis=1)
        if not .0102<r.min()<.0111 or not .0335<r.max()<.0362 or np.ptp(vv[:,0])<.194 or not over(n,"cross brush hard cylindrical carder cartridge"):
            raise ValueError("floating or shrunk crossing fibers")
    open_bottom=0
    for x in np.linspace(-.088,.088,23):
        for y in np.linspace(-.013,.013,7):
            d=ray(body,(x,y,-.012),(0.,0.,1.),.095)
            if d is not None and d<.080:raise ValueError("mandrel underside painted/fake")
            open_bottom+=1
    return {"ground_wheel_contact_rays":floor,"mechanical_wheel_to_brush_band_samples":len(gaps),
            "dry_geometric_drive_preview_gaps_mm":[1.e3*min(gaps),1.e3*max(gaps)],
            "pressed_hub_radial_samples":witness,"paired_debris_hinge_states":poses,"true_recessed_dust_pocket_rays":pan_open,
            "debris_pan_axle_bore_samples":holes,"independently_articulated_dry_handle_states":handle,
            "open_bottom_cartridge_access_rays":open_bottom,"individual_transverse_brush_filaments":2310}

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
    if set(OB)!=set(target):raise ValueError(f"expected isolated manual sweep assembly: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid manual sweeper component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        N0+=len(b.verts);b.free();V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    B=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (304.<B[0]<324. and 512.<B[1]<541. and 1019.<B[2]<1061.):
        raise ValueError(f"unexpected openly mounted manual sweep bounds {B}")
    T={n:tree(o) for n,o in OB.items()}
    Q=assess(T,V,lambda k,a,y,z:posed_tree(OB[k],a,y,z),lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated formed shapes or original portable maps missing")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(B,6).tolist(),**Q,
            "scope":"dry digital part poses, cavities and fit only; no cleaning, strength, efficacy, speed, pressure or actual drive claims"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original handheld wheel-actuated carpet sweeper, mechanically distinct from dry-suction or wet extraction appliances. Geometric model only, no performance claims."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)





def pan_stage_names(s):
    k="near" if s==-1 else "far"
    return k+" "

def stage(OB,view):
    if view not in ("drive","dump"):return
    h=pivot(OPEN-1.545,PY,PZ)
    for n,o in OB.items():
        if n.startswith("articulating "):o.matrix_world=h@o.matrix_world
    if view=="dump":
        for s in SIDE:
            k=pan_stage_names(s);r=pivot(s*(.97 if s==-1 else .67),s*PL,PCH)
            for n,o in OB.items():
                if n.startswith(k) and ("hinged empty dust pocket" in n or "moveable dust pocket" in n or "moving pan " in n):
                    o.matrix_world=r@o.matrix_world
    m=Matrix.Translation((0.,0.,.138))@Matrix.Rotation(pi,4,"Y")
    for o in OB.values():o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.00027
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.079,.057,.043,1.);p.inputs["Roughness"].default_value=.913
    p.inputs["Specular IOR Level"].default_value=.135
    V={"hero":((.624,-.820,.718),(0.,.151,.494),1.313,1.36,-2.20,.584),
       "drive":((.291,-.309,.427),(.000,.006,.111),.457,.93,-2.24,.341),
       "dump":((-.286,-.319,.423),(.000,.010,.124),.466,1.02,-2.26,.345),
       "top":((.298,-.324,.320),(.001,-.008,.072),.441,.87,-2.24,.320)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.151;k.inputs["Color"].default_value=(.229,.190,.153,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.03,-.78,1.011);l.data.energy=504*side;l.data.size=.88*s0;l.data.size_y=.44*s0;l.data.color=(1.,.903,.816)
        elif l.location.y>0:
            o=(.74,.98,.921);l.data.energy=357*side;l.data.size=.76*s0;l.data.size_y=.43*s0;l.data.color=(.877,.929,1.)
        else:
            o=(1.19,-.51,.437);l.data.energy=139*side;l.data.size=.85*s0;l.data.size_y=.46*s0;l.data.color=(1.,.937,.844)
        if view=="drive":o=(o[0],o[1],o[2]*.75)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","drive","dump","top"),default="hero")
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
