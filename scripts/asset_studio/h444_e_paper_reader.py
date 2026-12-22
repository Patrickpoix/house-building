"""H444 / Reed 7, original 7-inch e-paper reader with a one-hand control rail.
Visual and mechanical asset only. No functional screen electronics or device interoperability claim.
Class/scale: https://ereader.kobo.com/en-ww/products/kobo-libra-colour
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|turn|back|port [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from lookdev import load,orient,studio


def lattice(U,V,nx,ny,seed):
    """Deterministic periodic rectangular noise sampled on an existing UV grid."""
    u=np.asarray(U[0],np.float32)*nx;v=np.asarray(V[:,0],np.float32)*ny
    x=np.floor(u).astype(np.int32);y=np.floor(v).astype(np.int32)
    a=(u-x).astype(np.float32);b=(v-y).astype(np.float32)
    a=a*a*(3.-2.*a);b=b*b*(3.-2.*b)
    n=np.random.default_rng(seed).standard_normal((ny,nx),dtype=np.float32)
    row=n[:,x%nx]*(1.-a)+n[:,(x+1)%nx]*a
    return row[y%ny]*(1.-b[:,None])+row[(y+1)%ny]*b[:,None]

ASSET="H444"
REAR="01 Rounded midnight teal rear chassis"
BAND="02 Deep edge ribbon with charge-bay gap"
FRAME="03 Recessed graphite screen frame"
GRIP="04 Clay soft hand rail surround"
DISPLAY="05 Readable matte e-paper panel"
PADDLES=("06 Upper page back paddle","07 Lower page forward paddle")
STEMS=("08 Upper soft return seat","09 Lower soft return seat")
PORT="10 Rearward charge socket metal throat"
CHARGE="11 Charging port dock surround"
TONGUE="12 Undercut dielectric tongue"
HEEL="13 Herringbone rear grip"
BASE="Muted dusk teal case enamel"
RIBBON="Muted solder bronze edge ribbon"
GRAPH="Warm graphite screen surround"
CLAY="Baked red umber hand rail"
EPAPER="Reflective paper screen original page"
TOP="Soft warm sandstone turn key"
SUN="Warm autumn orange turn key"
SEAT="Night sage flexible return seat"
STEEL="Warm brushed nickel socket"
PORTMAT="Graphite connector surround"
POLY="Dark spruce connector insulator"
KNIT="Herringbone olive rear cushion"
OWN={REAR:BASE,BAND:RIBBON,FRAME:GRAPH,GRIP:CLAY,DISPLAY:EPAPER,
      PADDLES[0]:TOP,PADDLES[1]:SUN,STEMS[0]:SEAT,STEMS[1]:SEAT,
      PORT:STEEL,CHARGE:PORTMAT,TONGUE:POLY,HEEL:KNIT}
BX=61.16
BY=(-20.51,20.51)
BW=24.78
BH=41.02
FY=-83.55
PX=-5.72
PZ=4.93
PRESS=.67

class Stitch:
    def __init__(self,typ="front"):self.P=[];self.F=[];self.U=[];self.I={};self.typ=typ
    def face(self,*pp):
        ni=[]
        for p in pp:
            a=tuple(round(float(t),8) for t in p)
            if a not in self.I:self.I[a]=len(self.P);self.P.append(a)
            ni.append(self.I[a]);x,y,z=a
            if self.typ=="screen":u,v=(x+10.23)/107.34+.5,y/143.11+.5
            elif self.typ=="knit":u,v=(x-45.)/53.+.5,y/148.+.5
            elif self.typ=="key":u,v=(x-BX)/14.32+.5,(y-(-20.51 if y<0 else 20.51))/24.85+.5
            elif self.typ=="port":u,v=.5+(x-PX)/32.7,z/11.
            else:u,v=.5+x/151.,.5+y/170.2
            self.U.append((u,v))
        self.F.append(tuple(ni))
    def join(self,A,B,loop=True):
        for i in range(len(A) if loop else len(A)-1):
            j=(i+1)%len(A)
            self.face(A[i],A[j],B[j]);self.face(A[i],B[j],B[i])
    def cap(self,A,flip):
        q=np.mean(A,axis=0)
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face(q,A[j] if flip else A[i],A[i] if flip else A[j])
    def obj(self):return np.asarray(self.P),self.F,self.U

def rr(w,h,r):
    Y=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,15)
        Y.extend(np.c_[sx*(w/2-r)+r*np.cos(t),sy*(h/2-r)+r*np.sin(t)])
    return np.asarray(Y)

def xy(A,z,x=0,y=0):
    return np.c_[A[:,0]+x,A[:,1]+y,np.broadcast_to(z,len(A))]

def xz(A,y,x=PX,z=PZ):
    return np.c_[A[:,0]+x,np.full(len(A),y),A[:,1]+z]

def loft(R,wall=False,typ="front"):
    b=Stitch(typ)
    for a,z in zip(R[:-1],R[1:]):b.join(a,z)
    if wall:b.join(R[-1],R[0])
    else:b.cap(R[0],True);b.cap(R[-1],False)
    return b.obj()

def shell():
    return loft([xy(rr(w,h,r),z,x) for w,h,r,z,x in (
      (138.58,158.83,9.1,.62,1.10),(141.48,162.76,9.87,.76,1.12),
      (145.45,166.88,10.27,1.52,1.28),(146.91,168.10,10.72,2.39,1.31),
      (146.89,168.07,10.65,3.47,1.29),(146.06,167.30,10.14,3.75,1.19))])

def path(w,h,r,x):
    A=rr(w,h,r)+[x,0.]
    y=-h/2
    return np.r_[[[PX+15.42,y]],A[45:],A[:45],[[PX-15.42,y]]]

def edge():
    b=Stitch()
    R=[xy(path(w,h,r,x),z) for w,h,r,x,z in (
      (146.57,167.81,10.62,1.27,3.33),(147.32,168.36,10.58,1.27,3.71),
      (147.35,168.31,10.53,1.28,6.17),(146.33,167.38,10.07,1.20,6.49),
      (142.44,162.32,9.18,1.11,6.35),(142.48,162.77,9.25,1.12,3.43))]
    for a,z in zip(R,np.roll(R,-1,axis=0)):b.join(a,z,False)
    b.cap([a[0] for a in R],True);b.cap([a[-1] for a in R],False)
    return b.obj()

def frame():
    return loft([xy(rr(w,h,r),z,x) for w,h,r,z,x in (
      (123.95,165.94,8.65,5.84,-9.06),(124.28,166.41,8.72,6.30,-9.19),
      (124.27,166.36,8.72,7.28,-9.20),(122.62,164.71,8.18,7.99,-9.22),
      (109.68,145.90,4.42,8.00,-10.23),(107.59,143.49,3.14,7.61,-10.23),
      (107.38,143.26,3.02,6.26,-10.23),(108.02,143.95,3.35,5.86,-10.23))],True)

def screen():
    return loft([xy(rr(w,h,r),z,-10.23) for w,h,r,z in (
       (108.63,144.50,3.82,6.36),(108.67,144.51,3.82,7.25),
       (107.58,143.43,3.04,7.56),(107.34,143.11,3.00,7.737))],False,"screen")

def angles(W,H,n=80):
    A=list(np.arange(n)*math.tau/n)
    A.extend(math.atan2(y,x)%math.tau for x in (-W/2,W/2) for y in (-H/2,H/2))
    A=np.asarray(sorted({round(float(u),12) for u in A}))
    return np.c_[np.cos(A),np.sin(A)]

def rect(A,w,h):
    return A/(np.max(abs(A)/[w/2,h/2],axis=1)[:,None])

def oval(A,w,h,p=3.23):
    return A/(np.sum(abs(A/[w/2,h/2])**p,axis=1)**(1/p))[:,None]

AU=angles(BW,BH)
AP=angles(32.48,4.23)
def zrail(x):
    q=(x-BX)/12.39
    return 8.68+.46*(1.-.92*q*q)+.19*q

def rail():
    b=Stitch();Q=rect(AU,BW,BH)
    u=oval(AU,14.61,25.13)
    tol=1.e-6
    b0=6.07
    for y in BY:
        T=xy(Q,zrail(Q[:,0]+BX),BX,y);B=xy(Q,b0,BX,y)
        H=xy(u,zrail(u[:,0]+BX)-.06,BX,y)
        I=xy(u*.985,zrail(u[:,0]*.985+BX)-.21,BX,y)
        L=xy(u*.985,b0,BX,y)
        b.join(T,H);b.join(H,I);b.join(I,L);b.join(L,B)
        for i in range(len(Q)):
            j=(i+1)%len(Q)
            if (abs(Q[i,0]-Q[j,0])<tol and abs(abs(Q[i,0])-BW/2)<tol):
                b.face(T[i],B[i],B[j]);b.face(T[i],B[j],T[j])
    for sg,y in ((-1.,BY[0]),(1.,BY[1])):
        A=Q[np.abs(Q[:,1]-sg*BH/2)<tol]
        a=np.unique(np.round(np.sort(A[:,0]),8));yy=y+sg*BH/2
        profiles=((yy,1.,0.,0.),(sg*71.9,1.,-.18,0.),(sg*78.2,.964,-.64,-1.2),
                  (sg*81.49,.864,-1.04,-2.12),(sg*82.63,.721,-1.29,-2.85))
        R=[];S=[]
        for ya,t,d,k in profiles:
            P=np.c_[a*t+k,np.full(len(a),ya)]
            R.append(xy(P,zrail(P[:,0]+BX)+d,BX));S.append(xy(P,b0,BX))
        for k in range(len(R)-1):
            b.join(R[k],R[k+1],False);b.join(S[k+1],S[k],False)
            for i in (0,-1):
                b.face(R[k][i],S[k][i],S[k+1][i]);b.face(R[k][i],S[k+1][i],R[k+1][i])
        b.join(R[-1],S[-1],False)
    return b.obj()

def paddle(y):
    R=[]
    for w,h,z in ((13.37,23.31,6.58),(13.62,23.79,6.77),(13.70,23.83,8.88),
                  (13.54,23.67,9.63),(12.92,23.02,9.87),(12.45,22.51,9.94)):
        A=oval(AU,w,h)
        R.append(xy(A,z+.010*A[:,0]-.0014*A[:,1]*A[:,1],BX,y))
    return loft(R,False,"key")

def seat(y):
    return loft([xy(rr(w,h,r),z,BX,y) for w,h,r,z in (
       (11.17,22.35,2.12,3.42),(11.83,22.9,2.42,3.65),(11.31,22.37,2.30,5.59),
       (9.92,20.76,2.15,6.92),(8.79,19.32,2.05,7.32))])

def dock():
    a=rect(AP,32.48,4.23)
    c=oval(AP,10.22,3.05,4.48)
    return loft([xz(a,FY+.122),xz(a,FY+1.448),xz(c,FY+1.448),xz(c,FY+.122)],True,"port")

# The outside meridian travels monotonically inward; the bore returns towards the lip.
# Shared extreme planes are radial end annuli, never re-entrant overlaps.
PORT_SECTION=((10.37,3.27,-.294),(10.74,3.36,-.135),(10.51,3.27,.163),
              (10.43,3.18,.830),(10.42,3.12,4.680),(10.28,3.04,5.560),
              (9.03,2.48,5.560),(8.78,2.395,4.940),(8.80,2.425,.630),
              (9.06,2.530,-.127),(9.26,2.670,-.294))

def mouth():
    q=[xz(oval(AP,w,h,4.43),FY+t) for w,h,t in reversed(PORT_SECTION)]
    return loft(q,True,"port")

def tongue():
    Q=[]
    for w,h,b,z in ((6.42,.561,1.71,PZ+.055),(6.77,.651,2.03,PZ+.055),(6.83,.672,5.74,PZ+.050),
                    (6.88,1.78,6.44,4.22),(7.12,1.82,7.04,4.17)):
        Q.append(xz(oval(AP,w,h,3.79),FY+b,z=z))
    return loft(Q,False,"port")

def heel():
    return loft([xy(rr(w,h,r),z,48.4) for w,h,r,z in (
        (38.62,139.22,9.09,0.),(40.82,140.47,9.38,.13),(41.17,141.17,9.54,.705),
        (40.20,140.86,9.14,1.09))],False,"knit")

def parts():
    return {REAR:shell(),BAND:edge(),FRAME:frame(),GRIP:rail(),DISPLAY:screen(),
            **{n:paddle(y) for n,y in zip(PADDLES,BY[::-1])},
            **{n:seat(y) for n,y in zip(STEMS,BY[::-1])},
            PORT:mouth(),CHARGE:dock(),TONGUE:tongue(),HEEL:heel()}

FONT={
"A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 10001 11110 10001 10001 11110",
"C":"01111 10000 10000 10000 10000 10000 01111","D":"11110 10001 10001 10001 10001 10001 11110",
"E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
"G":"01110 10001 10000 10111 10001 10001 01111","H":"10001 10001 10001 11111 10001 10001 10001",
"I":"111 010 010 010 010 010 111","J":"00111 00010 00010 00010 10010 10010 01100",
"K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111",
"M":"10001 11011 10101 10101 10001 10001 10001","N":"10001 11001 10101 10011 10001 10001 10001",
"O":"01110 10001 10001 10001 10001 10001 01110","P":"11110 10001 10001 11110 10000 10000 10000",
"Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001",
"S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100",
"U":"10001 10001 10001 10001 10001 10001 01110","V":"10001 10001 10001 10001 10001 01010 00100",
"W":"10001 10001 10001 10101 10101 11011 10001","X":"10001 10001 01010 00100 01010 10001 10001",
"Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
"0":"01110 10001 10001 10001 10001 10001 01110","1":"010 110 010 010 010 010 111",
"2":"01110 10001 00001 00110 01000 10000 11111","3":"11110 00001 00001 01110 00001 00001 11110",
"/":"00001 00001 00010 00100 01000 10000 10000","-":"000 000 000 111 000 000 000",
".":"0 0 0 0 0 0 1",",":"00 00 00 00 00 01 10",":":"0 1 0 0 1 0 0",
"a":"00000 00000 01110 00001 01111 10001 01111","b":"10000 10000 11110 10001 10001 10001 11110",
"c":"00000 00000 01110 10000 10000 10000 01110","d":"00001 00001 01111 10001 10001 10001 01111",
"e":"00000 00000 01110 10001 11111 10000 01111","f":"0011 0100 1110 0100 0100 0100 0100",
"g":"00000 01111 10001 10001 01111 00001 01110","h":"10000 10000 11110 10001 10001 10001 10001",
"i":"1 0 1 1 1 1 1","j":"01 00 01 01 01 01 10","k":"1000 1000 1001 1010 1100 1010 1001",
"l":"10 10 10 10 10 10 01","m":"0000000 0000000 1101100 1010010 1010010 1010010 1010010",
"n":"00000 00000 11110 10001 10001 10001 10001","o":"00000 00000 01110 10001 10001 10001 01110",
"p":"00000 11110 10001 10001 11110 10000 10000","q":"00000 01111 10001 10001 01111 00001 00001",
"r":"0000 0000 1011 1100 1000 1000 1000","s":"00000 00000 01111 10000 01110 00001 11110",
"t":"0100 0100 1111 0100 0100 0100 0011","u":"00000 00000 10001 10001 10001 10001 01111",
"v":"00000 00000 10001 10001 10001 01010 00100","w":"0000000 0000000 1000001 1001001 1001001 0101010 0010100",
"x":"00000 00000 10001 01010 00100 01010 10001","y":"00000 10001 10001 10001 01111 00001 01110",
"z":"00000 00000 11111 00010 00100 01000 11111"}
GLYPHS={x:q.split() for x,q in FONT.items()}

def design_page(U,V,index):
    ink=np.array((.072,.089,.075),np.float32)
    soft=np.array((.122,.196,.158),np.float32)
    moss=np.array((.222,.333,.258),np.float32)
    umber=np.array((.336,.225,.116),np.float32)
    oat=np.array((.653,.615,.481),np.float32)
    back=np.array((.752,.714,.592),np.float32)
    a=lattice(U,V,203,214,814);b=lattice(U,V,43,27,317)
    C=back[None,None,:]*(.99+.047*a+.022*b)[...,None]
    def plot(K,i):
        C[:]=C*(1-K[...,None])+K[...,None]*i
    def box(x,y,w,h,col):
        ix=np.flatnonzero((U[0]>x-.001)&(U[0]<x+w+.001))
        iy=np.flatnonzero((V[:,0]>y-.001)&(V[:,0]<y+h+.001))
        if not len(ix) or not len(iy):return
        j=slice(iy[0],iy[-1]+1);k=slice(ix[0],ix[-1]+1)
        u,v=U[j,k],V[j,k]
        A=np.clip(np.minimum.reduce([u-x,x+w-u,v-y,y+h-v])*1830.+.58,0.,1.)
        C[j,k]=C[j,k]*(1-A[...,None])+A[...,None]*col
    def text(s,x,y,d,col,t=1.):
        for letter in s:
            if letter==" ":x+=d*3.45;continue
            rows=GLYPHS[letter]
            for j,r in enumerate(rows):
                for k,v in enumerate(r):
                    if v=="1":box(x+k*d,y+(6-j)*d*.75,d*.84,d*.69,col)
            x+=(len(rows[0])+t)*d
        if x>.94:raise ValueError("Page text exceeds safe area: "+s)
    text("FIELD EDITIONS / 03",.095,.915,.0045,soft,1.20)
    box(.095,.899,.800,.0024,moss)
    if index==1:
        text("THE QUIET",.092,.805,.0156,ink,1.18)
        text("HOURS",.092,.729,.0156,ink,1.18)
    else:
        text("THE WEST",.092,.805,.0156,ink,1.18)
        text("WINDOW",.092,.729,.0156,ink,1.18)
    text("a short walk home",.097,.682,.00465,umber,1.1)
    a0,a1,b0,b1=.098,.901,.345,.640
    border=(U>a0)&(U<a1)&(V>b0)&(V<b1)
    s=(U-a0)/(a1-a0);u=(V-b0)/(b1-b0)
    if index==1:
        mask=(s-.66)**2+((u-.73)*.498)**2<.078**2
        plot((mask&border).astype(float)*.91,umber)
        for k in range(5):
            w=.29+.095*k+.113*np.sin((s*1.25+.12*k)*math.pi)+.053*np.cos((s*3.10+k*.71)*math.pi)
            w=(w+.11*np.sin((s+1.2)*math.pi))*(1.-.098*k)
            Q=(u<.69-w+.118*k)&border
            plot(Q.astype(float)*(.58+.19*(k%2)),moss if k%2 else soft)
        for k in range(19):
            x=.041+.051*k;h=.17+.151*math.sin(k*5.7)**2
            t=((abs(s-x-.16*(u-.08))<.0025)&(u<h))&border
            plot(t.astype(float)*.88,ink)
            for j in range(1,5):
                y=h-.024*j
                t=(abs(u-y-(s-x-.16*y)*(1.8 if j%2 else -1.45))<.004)&(abs(s-x-.16*y)<.021)&border
                plot(t.astype(float)*.68,ink)
    else:
        plot(border.astype(float)*.60,soft)
        for a,b,d,e,c in ((.19,.81,.105,.901,ink),(.228,.77,.156,.870,oat),(.264,.737,.179,.834,moss),
                          (.282,.719,.198,.807,soft),(.300,.704,.220,.788,oat),(.478,.515,.213,.805,soft),
                          (.285,.720,.508,.560,soft)):
            plot((border&(s>a)&(s<b)&(u>d)&(u<e)).astype(float),c)
        plot((((s-.636)**2+((u-.696)*.52)**2<.047**2)&border).astype(float),umber)
        plot(((u<.341+.061*np.sin(s*15.))&border&(s>.3)&(s<.704)&(u>.21)).astype(float),moss)
    # Slightly restrained ink grain in the illustration alone, as on a paperlike display.
    plot((border&((np.sin(1720*U+560*V)*np.cos(410*U-990*V))>.78)).astype(float)*.20,oat)
    boxes=("At the end of the lane, the mist","lifted before it vanished. Ferns",
           "held the first light. I set the","book down and listened to rain.") if index==1 else (
           "At home the west window was open.","The last gold lay beside a cup.",
           "I turned one page, then another.","Outside, the road grew quiet.")
    for i,t in enumerate(boxes):text(t,.099,.274-.044*i,.00445,ink,1.18)
    box(.095,.079,.800,.0022,moss)
    text("CHAPTER "+("01" if index==1 else "02"),.094,.045,.00385,soft)
    text(("12" if index==1 else "13"),.855,.045,.0040,umber)
    return C

def solid(n,c,r,m=0):
    t=bpy.data.materials.new(n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    q=t.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1.);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return t

def grid():
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    return np.meshgrid(u,u)

def finish(out):
    U,V=grid()
    A=lattice(U,V,111,125,457);B=lattice(U,V,319,278,817);C=lattice(U,V,33,29,212)
    skew=np.where((np.floor(V*46).astype(int)%2)==0,1.,-1.)
    textile=np.cos(math.tau*(U*61+skew*V*32.))*np.cos(math.tau*V*61.)
    D={}
    for key,color,r,tex in (
      (BASE,(.079,.188,.202),.58,.06*A+.028*B),
      (GRAPH,(.070,.101,.105),.64,.035*A+.031*B),
      (CLAY,(.258,.104,.069),.63,.086*A+.044*B),
      (KNIT,(.113,.196,.169),.73,.19*textile+.061*A),
      (TOP,(.521,.389,.205),.65,.076*A+.026*B),
      (SUN,(.388,.159,.069),.63,.063*A+.037*B)):
        F=np.array(color)[None,None,:]*(1.+tex+.017*C)[...,None]
        if key in (TOP,SUN):
            k=(1 if key==TOP else -1)
            mark=np.clip((.042-abs(V-(.50+k*(.171-abs(U-.50)*.90))))*28.,0.,.92)*(abs(U-.5)<.184)
            F=F*(1.-mark[...,None])+(np.array((.077,.120,.111))[None,None,:])*mark[...,None]
        D[key]=material(out,key,F,r+.038*A+.030*B,.0019*B+(.0081*textile if key==KNIT else .0008*A),104.)
    D[EPAPER]=material(out,EPAPER,design_page(U,V,1),.778+.022*A+.013*B,.00072*A+.00043*B,94.)
    for n,c,r,m in ((RIBBON,(.367,.236,.131),.415,.67),(SEAT,(.104,.141,.096),.77,0.),
        (STEEL,(.512,.470,.382),.338,.72),(PORTMAT,(.087,.105,.104),.61,.10),
        (POLY,(.107,.167,.157),.575,0.)):
        D[n]=solid(n,c,r,m)
    return D

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(m);q.uv_layers.new(name="Reed authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/ "assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    M=finish(out)
    for n,data in parts().items():
        o=mesh(n,data,M[OWN[n]],n in (REAR,BAND,HEEL))
        if n in PADDLES:
            o.shape_key_add(name="Basis")
            p=o.shape_key_add(name="Press inward")
            for v in p.data:v.co.z-=PRESS*.001
            p.value=0.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False,export_morph=True)

def inspect(o,m,fmt):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=m or not o.data.uv_layers or {f.material_index for f in o.data.polygons}!={0}:
        raise ValueError("Material or UV absent "+o.name)
    if fmt=="blend" and m in (BASE,GRAPH,CLAY,KNIT,TOP,SUN,EPAPER):
        im=[n.image for n in slots[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(im)<3 or not all(i.packed_file and min(i.size)>=2048 for i in im):raise ValueError("Missing packed PBR payload")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q)
    b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    degenerate=sum(f.calc_area()<1.e-14 for f in b.faces)
    volume=b.calc_volume(signed=True)
    if bad or degenerate or volume<=0.:
        raise ValueError(f"Invalid geometric solid {o.name}: invalid_edges={bad}, degenerate_faces={degenerate}, signed_mm3={volume*1.e9:.9f}")
    A=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return A,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M,ACTION):
    d,V=M[DISPLAY];G,F=M[FRAME];H,J=M[GRIP];B,R=M[REAR];E,W=M[BAND]
    if not 107.2<np.ptp(d[:,0])<108.8 or not 142.98<np.ptp(d[:,1])<144.6 or not 146.9<np.ptp(E[:,0])<147.5:
        raise ValueError("Incorrect pocket reader geometry")
    if not F.overlap(V) or not F.overlap(W) or not W.overlap(R) or not J.overlap(W) or not M[HEEL][1].overlap(R):
        raise ValueError("Unseated reader shell")
    n=0;heights=[]
    for x in np.linspace(-58.,39.,13):
        for y in np.linspace(-67.,67.,15):
            p=(x,y,12.)
            q=cast(V,p,(0,0,-1),8.)
            if q is None or not 7.725<q[2]<7.750 or cast(F,p,(0,0,-1),5.) is not None:
                raise ValueError("Raised sidewall masks active e-paper")
            n+=1;heights.append(q[2])
    travel=[]
    for name,stem,y in zip(PADDLES,STEMS,BY[::-1]):
        z,T=M[name];M1,U=ACTION[name]
        h=float(z[:,2].max()-M1[:,2].max())
        if not .666<h<.674 or T.overlap(J) or U.overlap(J):
            raise ValueError("Page paddle cannot travel freely "+name)
        K=M[stem][1]
        if not K.overlap(R) or not K.overlap(T) or not K.overlap(U):
            raise ValueError("No actual return seating")
        if cast(J,(BX,y,12.),(0,0,-1),6.5) is not None or cast(T,(BX,y,12.),(0,0,-1),6.5) is None:
            raise ValueError("Page key is not in a true through pocket")
        travel.append(h)
    H=M[CHARGE][1];C=M[PORT][1];K=M[TONGUE][1]
    if not H.overlap(C) or not H.overlap(W) or not H.overlap(R) or not K.overlap(R):
        raise ValueError("External connection trim unseated")
    p=0
    for x in (-3.4,-2.1,0.,2.1,3.4):
        for z in (-.69,.78):
            if any(cast(T,(PX+x,FY-2.,PZ+z),(0,1,0),6.4) is not None for T in (H,C,K,R,W)):
                raise ValueError("Blocked illustrative charge cavity")
            p+=1
    q=cast(K,(PX,FY-2.,PZ+.055),(0,1,0),7.)
    if q is None or not 1.70<q[1]-FY<1.73:raise ValueError("Connector tongue not in actual cavity")
    return n,travel,p

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected stage assets in deliverable")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    P={}
    for n in PADDLES:
        o=O[n]
        if not o.data.shape_keys or not o.data.shape_keys.key_blocks.get("Press inward"):
            raise ValueError("Missing roundtrip page turn action")
        k=o.data.shape_keys.key_blocks["Press inward"]
        if abs(k.value)>1.e-8:raise ValueError("Paddle must be parked")
        k.value=1.;bpy.context.view_layer.update();P[n]=inspect(o,OWN[n],fmt)
        k.value=0.;bpy.context.view_layer.update()
    a,b,c=mechanics(M,P)
    report=dict(status="passed",format=fmt,components=len(O),unobstructed_display_probes=a,
                charge_aperture_probes=c,page_paddle_travel_mm=b,nominal_screen_diagonal_inches=7.04,
                scope="Ink appearance and independent mechanical controls only; no real electronics.")
    with (out/("h444-audit-"+fmt+".json")).open("x",encoding="utf-8") as o:json.dump(report,o,indent=2)
    print(json.dumps(report),flush=True)

def alt_page(sc):
    u=(np.arange(1900,dtype=np.float32)+.5)/1900
    U,V=np.meshgrid(u,u)
    C=design_page(U,V,2)
    A=np.ones((*C.shape[:2],4),np.float32);A[:,:,:3]=C
    im=bpy.data.images.new("Photo only Reed next page art",width=1900,height=1900,alpha=False)
    im.pixels.foreach_set(A.ravel());im.colorspace_settings.name="Linear Rec.709";im.update()
    node=sc.objects[DISPLAY].data.materials[0].node_tree
    p=next(n for n in node.nodes if n.type=="BSDF_PRINCIPLED")
    n=node.nodes.new("ShaderNodeTexImage");n.image=im;n.interpolation="Linear"
    node.links.new(n.outputs["Color"],p.inputs["Base Color"])
    sc.objects[PADDLES[1]].data.shape_keys.key_blocks["Press inward"].value=1.

VIEWS={
  "hero":((.081298,-.112026,.309650),(.001298,-.000026,.004650),.286),
  "turn":((-.055829,-.085162,.276195),(.001171,-.000162,.005195),.280),
  "back":((.108734,-.106013,.314446),(-.001266,-.000013,.005446),.292),
  "port":((-.018,-.196,.028),(-.007,-.081,.005),.069),
}
def lights(sc):
    L=(
     ((-.222,-.134,.340),6.2,.132,.118,(1.,.916,.784),(0.,0.,.005)),
     ((.231,-.109,.198),4.05,.105,.113,(.893,.965,1.),(.020,-.011,.004)),
     ((.107,.185,.198),3.9,.125,.100,(1.,.875,.728),(0.,.014,.007)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=sc.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.117,.128,.117,1.)
    B["Strength"].default_value=.37;sc.view_settings.exposure=-.18
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.224,.203,.158,1.)

def render(out,fmt,view,w="1920",spp="72"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    if view=="turn":alt_page(sc)
    if view=="back":
        X=Matrix.Translation((0.,0.,.00998))@Matrix.Rotation(math.pi,4,"Y")
        for o in sc.objects:
            if o.name in OWN:o.matrix_world=X@o.matrix_world
    cam=studio(sc);lights(sc)
    p,t,ss=VIEWS[view];cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.sensor_fit="HORIZONTAL";cam.data.ortho_scale=ss;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*(3 if view=="port" else 9)//(4 if view=="port" else 8);sc.render.resolution_percentage=100
    sc.cycles.samples=int(spp);sc.render.image_settings.file_format="PNG";sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
