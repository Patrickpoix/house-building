"""H365 tabletop gravity-cup cosmetic airbrush, 'Miette'.

An original biscuit/smoky-eucalyptus vanity kit with a champagne cup and a
small metal nib. Mesh evidence only: open well, crown and independently
bored nib; soft tether from the slim wand to a tabletop base; real cradle.
Not a working device model; no electrical, pressure, atomization, materials
or face-application claims. Manufacturer photographs were form evidence only.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,atan2
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H365"
Y=-.057
Z=.046
CX=-.030
YB=.015
XH=.019
XB=.045
BASE="smoky eucalyptus countertop shell"
BELT="shadow seam wrap"
FOOT="underside ground foot"
BODY="soft touch wand grip"
BOWL="scalloped open makeup well"
RIM="fluted removable rim collar"
BAND="sage shade grip flange"
NOSE="recessed tapered protective air crown"
JET="independent visibly bored micro nib"
HOSE="open-lumen warm stone tether"
EXT="station face inlet trim"
WAND="wand warm bronze hose collar"
TRAY="standalone biscuit cradle footplate"
SLOT="through-open grille skin"
O={}

def loops(P,fn,n=192,close=True):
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

def box_z(x,y,P,n=144):
    def fn(z,L,a):
        A,B,e=L;c=cos(a);s=sin(a)
        r=(abs(c/A)**e+abs(s/B)**e)**(-1./e)
        return(x+r*c,y+r*s,z)
    return loops(P,fn,n,False)

def rx(P,cy=Y,cz=Z,n=144,close=True):
    return loops(P,lambda x,r,a:(x,cy+r*cos(a),cz+r*sin(a)),n,close)

def rz(P,x,y,n=128,close=True):
    return loops(P,lambda z,r,a:(x+r*cos(a),y+r*sin(a),z),n,close)

def ry(P,x,z,n=104,close=True):
    return loops(P,lambda y,r,a:(x+r*cos(a),y,z+r*sin(a)),n,close)

def bezel():
    P=((.0396,.012),(.04088,.01204),(.04143,.01225),(.04179,.01256),(.04196,.0131),
       (.04196,.0157),(.0418,.01613),(.04136,.01641),(.04071,.01656),(.0396,.01645),(.0394,.0140))
    return rz(P,-.032,.020)

def rim():
    P=((.07405,.0098),(.07417,.0100),(.07460,.01003),(.07593,.01031),(.07642,.01051),
       (.07648,.01091),(.07621,.01130),(.07578,.01152),(.07534,.01155),(.07472,.01143),
       (.07434,.01117),(.07410,.01076))
    def fn(z,r,a):
        r+=.00020*(.5+.5*cos(a*26.))**5*max(0.,min(1.,(r-.01040)/.00073))
        return(CX+r*cos(a),Y+r*sin(a),z)
    return loops(P,fn,416)

def cup():
    P=((.05220,.00082),(.05292,.00082),(.05424,.00093),(.05545,.00154),(.05640,.00255),
       (.05731,.00418),(.05875,.00597),(.06048,.00718),(.06276,.00812),(.06574,.00885),
       (.06874,.00919),(.07214,.00957),(.07483,.00991),(.07597,.01034),(.07665,.01042),
       (.07707,.01016),(.07719,.00977),(.07713,.00943),(.07681,.00913),(.07596,.00908),
       (.07388,.00877),(.07127,.00853),(.06838,.00821),(.06583,.00782),(.06304,.00726),
       (.06097,.00648),(.05916,.00532),(.05775,.00380),(.05675,.00236),(.05615,.00156),
       (.05565,.00102),(.05519,.00082))
    return rz(P,CX,Y,216)

def skin():
    # Extrude one planar sheet around seven through apertures. Stitch only
    # true boundary edges, including the negative spaces around each slot.
    L=np.asarray([-.025,-.021,-.0174,-.0161,-.0125,-.0112,-.0076,-.0063,-.0027,-.0014,
                  .0022,.0035,.0071,.0084,.0120,.0133,.017,.0225])+.026
    H=(.0091,.0132,.0255,.0296); y0=.05378;y1=.0562
    V=[(x,y,z) for y in (y0,y1) for z in H for x in L]
    N=len(L);J=N*len(H);F=[];U=[];ee={}
    for j in range(3):
        for k in range(N-1):
            if j==1 and k in range(2,15,2):continue
            a=j*N+k;q=(a,a+1,a+N+1,a+N);F.append(q);F.append(tuple(qq+J for qq in q[::-1]))
            for u,v in zip(q,q[1:]+q[:1]):
                e=tuple(sorted((u,v)));ee[e]=ee.get(e,0)+1
    for (u,v),n in ee.items():
        if n==1:F.append((u,u+J,v+J,v))
    D=sorted(set(q for f in F for q in f));i={a:b for b,a in enumerate(D)}
    for f in F:
        U.append(tuple(((V[q][0]-L[0])/(L[-1]-L[0]),min(.999,(V[q][2]-H[0])/(H[-1]-H[0])+.001*(V[q][1]==y1))) for q in f))
    return [V[q] for q in D],[tuple(i[a] for a in f) for f in F],U

NODES=((XH,Y,.0309),(XH,Y,.0228),(.021,-.059,.0128),(.030,-.066,.00515),
       (.048,-.080,.00325),(.070,-.090,.00320),(.090,-.093,.00320),
       (.104,-.084,.00312),(.112,-.067,.00317),(.109,-.046,.00338),(.098,-.034,.0052),
       (.082,-.032,.01266),(.064,-.036,.02040),(.053,-.043,.0220),
       (.047,-.042,.0219),(XB,-.036,.0219),(XB,-.029,.0219))

def hose_path():
    q=np.asarray(NODES);A=[]
    for i in range(len(q)-1):
        u,v=q[i:i+2];g=.5*(v-q[max(0,i-1)]);h=.5*(q[min(i+2,len(q)-1)]-u)
        for t in np.linspace(0.,1.,12,endpoint=False):
            d=t*t;k=d*t
            A.append((2*k-3*d+1)*u+(k-2*d+t)*g+(3*d-2*k)*v+(k-d)*h)
    A.append(q[-1])
    return np.asarray(A)

def hose():
    p=hose_path();n=112;J=len(p);T=np.asarray([p[min(i+1,J-1)]-p[max(i-1,0)] for i in range(J)])
    T/=np.linalg.norm(T,axis=1)[:,None];A=np.array((0.,1.,0.));P=[]
    for i,t in enumerate(T):
        n0=A-np.dot(A,t)*t;n0/=np.linalg.norm(n0);P.append((n0,np.cross(t,n0)));A=n0
    V=[];F=[];U=[]
    rows=[(i,.00272 if i in (0,J-1) else .00283) for i in range(J)]+[(i,.00168) for i in range(J-1,-1,-1)]
    for i,r in rows:
        a,b=P[i]
        for j in range(n):
            t=j*2*pi/n;V.append(tuple(p[i]+r*(a*cos(t)+b*sin(t))))
    K=len(rows)
    for i in range(K):
        l=(i+1)%K
        for j in range(n):
            k=(j+1)%n;F.append((i*n+j,i*n+k,l*n+k,l*n+j))
            U.append(((j/n,i/K),((j+1)/n,i/K),((j+1)/n,(i+1)/K),(j/n,(i+1)/K)))
    return V,F,U

SADDLE_X=(-.0368,.042)
SADDLE_RAD=(.00824,.00752)
def saddle(x,r):
    # An open molded arc, not a flattened prop intersecting the pen.
    C=((x-.0059,r+.0009),(x-.0059,r+.00283),(x-.0056,r+.00351),(x-.0050,r+.00385),
       (x+.0050,r+.00385),(x+.0056,r+.00351),(x+.0059,r+.00283),(x+.0059,r+.0009),
       (x+.00558,r+.00036),(x+.00487,r+.00017),(x-.00487,r+.00017),(x-.00558,r+.00036))
    a=np.linspace(199*pi/180,341*pi/180,97);V=[];F=[];U=[]
    G=len(C);N=len(a)
    for t in a:
        V.extend((u,Y+d*cos(t),Z+d*sin(t)) for u,d in C)
    for j in range(N-1):
        for i in range(G):
            v=(i+1)%G;F.append((j*G+i,j*G+v,(j+1)*G+v,(j+1)*G+i))
            U.append(((i/G,j/N),((i+1)/G,j/N),((i+1)/G,(j+1)/N),(i/G,(j+1)/N)))
    for q in (0,N-1):
        s=len(V);V.append(tuple(np.mean(V[q*G:(q+1)*G],axis=0)))
        for i in range(G):
            F.append((q*G+i,q*G+(i+1)%G,s));U.append(((i/G,.1),((i+1)/G,.1),(.5,.5)))
    return V,F,U

def parts():
    D=[]
    def f(n,g,k,chi=2):
        D.append((ID+" "+n,g,k,chi))
    f(BASE,box_z(0.,YB,((.0040,(.066,.032,2.95)),(.0053,(.069,.0373,2.78)),
         (.0072,(.0715,.0390,2.75)),(.0111,(.0728,.0400,2.71)),(.0165,(.0730,.0403,2.66)),
         (.025,(.0727,.0401,2.61)),(.031,(.0704,.0393,2.59)),(.035,(.0677,.0375,2.59)),
         (.0382,(.063,.0349,2.60)),(.0403,(.056,.0306,2.63)),(.0411,(.047,.0254,2.68)),
         (.04155,(.034,.019,2.63)),(.04181,(.014,.009,2.54)),(.04188,(.006,.0035,2.4))),232),"sage")
    f(BELT,box_z(0.,YB,((.00310,(.061,.031,2.80)),(.00404,(.0662,.0345,2.70)),
          (.00555,(.06907,.0379,2.73)),(.00610,(.07065,.0388,2.74)),
          (.00662,(.07012,.0388,2.76)),(.00701,(.0668,.035,2.75)),
          (.00735,(.045,.027,2.65))),232),"truffle")
    for i,(x,y) in enumerate(((-.045,-.006),(.045,-.006),(-.044,.035),(.044,.035)),1):
        f(f"{FOOT} {i:02}",box_z(x,y,((0.,(.003,.0027,2.4)),(.00023,(.0056,.0048,2.45)),
            (.00105,(.0069,.0059,2.49)),(.00256,(.0070,.00594,2.47)),
            (.00406,(.0065,.0054,2.35)),(.00452,(.0048,.004,2.4)))), "rubber")
    f("inset septet grille dark back",box_z(.025,.0527,((.0088,(.0225,.0016,2.15)),
        (.0111,(.0235,.0035,2.27)),(.0274,(.02345,.0035,2.27)),
        (.02965,(.0225,.0016,2.16)))),"rubber")
    f(SLOT,skin(),"oat",-12)
    f("low profile dial brass knurled shoulder",bezel(),"bronze",0)
    Q=((.0404,.0117),(.0413,.01238),(.04245,.01166),(.04332,.0114),
       (.04391,.01092),(.0445,.01024),(.04480,.00845),(.04493,.00450))
    f("low profile cocoa rotary control",rz(Q,-.032,.020,224,False),"truffle")
    f("porcelain dial pointer inlay",box_z(-.0285,.016,((.04460,(.0022,.00040,2.40)),(.04496,(.0023,.00046,2.55)),
           (.04522,(.0020,.00038,2.31))),88),"oat")
    for i,a in enumerate(np.linspace(210*pi/180,345*pi/180,5),1):
        x=-.032+.0192*cos(a);y=.020+.0192*sin(a)
        z=(.04094,.04122,.04149,.04169,.04182)[i-1]
        f(f"small extruded dashboard witness {i:02}",rz(((z-.00020,.00034),(z+.00003,.00060),
                 (z+.00030,.00064),(z+.00050,.00046)),x,y,40,False),"oat")
    f("separate soft clay standby key",box_z(.028,.008,((.0408,(.0080,.0051,2.72)),(.0419,(.0089,.0061,2.75)),
        (.0431,(.0088,.00596,2.70)),(.04415,(.0081,.0054,2.63)),(.04475,(.0052,.00345,2.47))),144),"clay")
    f(EXT,ry(((-.0332,.00260),(-.029,.00258),(-.0250,.0030),(-.0209,.00309),(-.0169,.0030),
           (-.0165,.0042),(-.0174,.0053),(-.0202,.00632),(-.0237,.00649),(-.0265,.00629),(-.0291,.00554),
           (-.02991,.00440),(-.0318,.00355)),XB,.02190),"bronze",0)
    f(TRAY,box_z(-.003,Y,((0.,(.048,.011,2.70)),(.00017,(.052,.014,2.71)),(.0018,(.055,.0156,2.75)),
        (.0039,(.0545,.0154,2.72)),(.0053,(.0532,.0145,2.66)),(.00615,(.050,.013,2.64)),(.00635,(.045,.009,2.52))),178),"oat")
    for i,(x,r) in enumerate(zip(SADDLE_X,SADDLE_RAD),1):
        f(f"biscuit tapered stand bar {i:02}",box_z(x,Y,((.0041,(.0056,.0084,2.7)),
          (.0065,(.0064,.0086,2.72)),(.012,(.0044,.0049,2.52)),(.021,(.0038,.0043,2.50)),
          (.030,(.0039,.0040,2.58)),(.0349,(.0046,.0042,2.62)),(.0361,(.00431,.0038,2.60)))), "oat")
        f(f"open padded wand saddle {i:02}",saddle(x,r),"rubber")
    f(BODY,rx(((-.058,.0026),(-.058,.0054),(-.0567,.0065),(-.0545,.00731),(-.0505,.00772),
            (-.046,.00775),(-.039,.00784),(-.029,.00845),(-.016,.00923),(.002,.00916),
            (.019,.00848),(.033,.00771),(.043,.00748),(.053,.00688),(.061,.00536),(.068,.00396),
            (.0714,.00258),(.0724,.00138)),n=184,close=False),"sage")
    f(BAND,rx(((-.0546,.00695),(-.051,.00742),(-.048,.00765),(-.0458,.00771),
         (-.0446,.00781),(-.04444,.00828),(-.04503,.00863),(-.0470,.00877),
         (-.0509,.00857),(-.0538,.00813),(-.0555,.00767),(-.0557,.00734)),n=192),"bronze",0)
    f("rounded muted metal heel seam sleeve",rx(((.0540,.00631),(.0572,.00582),(.061,.00516),(.0645,.00444),
         (.0661,.00400),(.0665,.0043),(.0661,.00480),(.0649,.00533),(.0616,.00596),
         (.0578,.00657),(.0549,.00686),(.0536,.00670)),n=144),"bronze",0)
    f(NOSE,rx(((-.08380,.00120),(-.08402,.00139),(-.08395,.00162),(-.08310,.00218),
         (-.0811,.00299),(-.0780,.00377),(-.0734,.00493),(-.0678,.00617),(-.0630,.00664),
         (-.0589,.00716),(-.055,.00734),(-.0547,.00703),(-.0550,.00668),(-.0562,.00628),
         (-.0600,.00532),(-.0647,.0044),(-.0707,.00350),(-.0763,.00265),
         (-.0804,.00170),(-.0826,.00123)),n=208),"bronze",0)
    f(JET,rx(((-.08304,.000218),(-.08220,.000218),(-.0817,.000270),(-.0804,.000315),(-.079,.00043),
          (-.0778,.00067),(-.0757,.00068),(-.07570,.00125),(-.07744,.00125),(-.0793,.00085),
          (-.0804,.00057),(-.0818,.000393),(-.08277,.000361),(-.08302,.000316)),n=144),"jet",0)
    f("dark jet centering body with open barrel",rx(((-.0760,.00052),(-.0747,.00052),(-.0700,.00049),
        (-.066,.00048),(-.0628,.00046),(-.0626,.0020),(-.064,.0030),(-.0695,.0034),
        (-.0739,.00325),(-.0755,.00270)),n=140),"truffle",0)
    f(BOWL,cup(),"bronze",0)
    f(RIM,rim(),"clay",0)
    f("matte cosmetic control collar",rz(((.0540,.00225),(.0556,.0023),(.0564,.00258),(.05675,.00298),
       (.05630,.00373),(.05567,.00412),(.0546,.00422),(.0538,.00392)),-.005,Y),"truffle",0)
    f("tactile pill stylus lever",box_z(-.005,Y,((.0559,(.0025,.0023,2.31)),(.0571,(.0039,.00282,2.68)),
        (.0585,(.0049,.00385,2.86)),(.0597,(.0055,.0042,2.88)),(.06042,(.0053,.0039,2.72)),
        (.0610,(.00455,.00320,2.54)),(.06115,(.0020,.0014,2.30))),144),"clay")
    f(WAND,rz(((.02875,.00250),(.0307,.00248),(.0334,.00264),(.0361,.00276),(.0387,.00279),
         (.0404,.00288),(.04068,.00326),(.0401,.00434),(.03899,.00468),(.03725,.00470),
         (.0354,.00390),(.0348,.00362),(.0321,.00344),(.03012,.0032),(.02901,.00299)),XH,Y),"bronze",0)
    f(HOSE,hose(),"truffle",0)
    return D


def materials(out):
    O.clear()
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1440,dtype=np.float32)[None,:];v=np.linspace(0.,1.,672,dtype=np.float32)[:,None]
    a=.548+.021*np.cos(2*pi*(173*u+62*v))+.018*np.sin(2*pi*(251*u-179*v))+.020*np.sin(2*pi*(125*u+118*v))
    b=.376+.044*np.cos(2*pi*(3.*u+188*v))+.029*np.cos(2*pi*(20*u+253*v))
    A=image_from_values(ID+" ceramic-touch microfiber scatter",a,T/"satin-polymer-rough.png","Non-Color")
    B=image_from_values(ID+" champagne fine circumferential machining",b,T/"drawn-champagne-rough.png","Non-Color")
    for k,n,c,r,m,t,s in (
        ("sage","deep eucalyptus ceramic-touch molding",(.105,.204,.159),.55,.035,A,.235),
        ("oat","warm biscuit cradle and eye marks",(.355,.253,.164),.56,.025,A,.24),
        ("bronze","gently directional champagne anodized alloy",(.456,.287,.155),.37,.796,B,.28),
        ("jet","polished warm stainless micro hardware",(.36,.276,.205),.315,.82,None,.25),
        ("truffle","matte cacao tube and seams",(.128,.073,.056),.65,.008,None,.208),
        ("rubber","espresso silicone-dark grip surfaces",(.039,.030,.026),.71,.005,None,.185),
        ("clay","warm brick finger references",(.395,.139,.097),.51,.018,A,.287)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=s
        if t:
            q=w.nodes.new("ShaderNodeTexImage");q.image=t;w.links.new(q.outputs["Color"],p.inputs["Roughness"])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H365 linked face UV")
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

def get(O,k):
    p=[o for n,o in O.items() if k in n]
    if len(p)!=1:raise ValueError(f"missing or duplicate {k}")
    return p[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def assess(B):
    def pair(a,b):
        if not get(B,a).overlap(get(B,b)):raise ValueError(f"attachment not seated {a,b}")
    for a,b in ((BASE,BELT),(BASE,EXT),(BASE,"inset septet"),("inset septet",SLOT),
                (BODY,WAND),(HOSE,WAND),(HOSE,EXT),(BODY,BOWL),(BOWL,RIM),(BODY,NOSE),
                (NOSE,"dark jet centering"),("dark jet centering",JET),(BASE,"standby key"),
                (BASE,"knurled shoulder"),("knurled shoulder","cocoa rotary control"),
                ("cocoa rotary control","pointer inlay"),(BODY,"matte cosmetic control collar"),
                ("matte cosmetic control collar","tactile pill")):
        pair(a,b)
    for i in range(1,5):pair(BELT,f"{FOOT} {i:02}")
    for i in range(1,6):pair(BASE,f"dashboard witness {i:02}")
    clear=[]
    for i,x0 in enumerate(SADDLE_X,1):
        n=f"open padded wand saddle {i:02}";k=f"biscuit tapered stand bar {i:02}"
        pair(n,k);pair(TRAY,k)
        if get(B,n).overlap(get(B,BODY)):raise ValueError(f"wand intersecting seated pad {i}")
        C=get(B,n);D=get(B,BODY)
        for x in np.linspace(x0-.0035,x0+.0035,7):
            for dy in (-.0036,-.0018,0.,.0018,.0036):
                p0=(x,Y+dy,.025);b=C.ray_cast(p0,(0.,0.,1.),.034)[0]
                c=C.ray_cast((x,Y+dy,.0450),(0.,0.,-1.),.017)[0]
                d=D.ray_cast((x,Y+dy,.026),(0.,0.,1.),.033)[0]
                if b is None or c is None or d is None:raise ValueError(f"cradle missed measured section {x,dy}")
                a=(d[2]-c[2])*1e3
                if not .035<a<1.1:raise ValueError(f"seating gap outside visual tolerance {a,x,dy,i}")
                clear.append(a)
    W=get(B,BOWL);C=get(B,RIM);deeps=[];drains=0
    for a in np.linspace(0.,2*pi,32,endpoint=False):
        for rr in (.003,.0055,.0075):
            x=CX+rr*cos(a);y=Y+rr*sin(a);p0=(x,y,.081)
            if C.ray_cast(p0,(0.,0.,-1.),.033)[0] is not None:raise ValueError("decorative collar blocks cup")
            q=W.ray_cast(p0,(0.,0.,-1.),.035)[0]
            if q is None or not .057<q[2]<.0673:raise ValueError(f"false depth or retained lid {a,rr,q}")
            deeps.append((.07719-q[2])*1e3)
        for q0 in (.00018,.00046,.00069):
            p0=(CX+q0*cos(a),Y+q0*sin(a),.080)
            if W.ray_cast(p0,(0.,0.,-1.),.031)[0] is not None:raise ValueError("cup does not have actual small feed throat")
            drains+=1
    axes=0;annulus=0;shoulder=0
    C=get(B,NOSE);J=get(B,JET);M=get(B,"dark jet centering")
    for a in np.linspace(0.,2*pi,52,endpoint=False):
        for r in (.000035,.000108,.000165):
            if any(g.ray_cast((-.086,Y+r*cos(a),Z+r*sin(a)),(1.,0.,0.),.0235)[0] is not None for g in (C,J,M)):
                raise ValueError("occluded crown, nib or carrier longitudinal bore")
            axes+=1
        for r in (.00051,.00075,.00102):
            if any(g.ray_cast((-.085,Y+r*cos(a),Z+r*sin(a)),(1.,0.,0.),.00262)[0] is not None for g in (C,J,M)):
                raise ValueError("nib does not stand inside the recessed crown air gap")
            annulus+=1
        for r in (.000247,.000294):
            if J.ray_cast((-.085,Y+r*cos(a),Z+r*sin(a)),(1.,0.,0.),.00274)[0] is None:
                raise ValueError("micro nib aperture edge is not a real wall")
            shoulder+=1
    grille=0;G=get(B,SLOT)
    mids=(.00925,.01415,.01905,.02395,.02885,.03375,.03865)
    for x in mids:
        for dx in (-.00039,0.,.00039):
            for z in (.0148,.0170,.0192,.0218,.0240):
                if G.ray_cast((x+dx,.058,z),(0.,-1.,0.),.0063)[0] is not None:raise ValueError("cosmetic rear grille modeled as painted slots")
                grille+=1
    return {"nozzle_independent_axial_bore_rays":axes,"nozzle_recessed_annular_clearance_rays":annulus,
            "nib_open_wall_hit_rays":shoulder,"open_cup_well_depth_samples":len(deeps),
            "open_cup_well_depth_mm":[min(deeps),max(deeps)],"cup_throat_rays":drains,
            "paired_cradle_seat_witness_samples":len(clear),"wand_pad_separation_mm":[min(clear),max(clear)],
            "through_open_rear_grille_skin_samples":grille}

def audit(out,fmt):
    sc,OB=load(out,fmt);target={n:c for n,g,k,c in parts()}
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    V=[];N=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid independent cosmetic device component {n,chi,target[n]}")
        N+=len(b.verts);V.extend(tuple(o.matrix_world@v.co) for v in o.data.vertices);b.free()
    dm=np.ptp(V,axis=0)*1e3
    if not (195.<dm[0]<203. and 147.<dm[1]<157. and 76.7<dm[2]<77.7):
        raise ValueError(f"unexpected whole system outer bound {dm}")
    q=assess({n:tree(o) for n,o in OB.items()})
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<2 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("glTF geometry or self-contained finish maps missing")
    return {"format":fmt,"independent_components":len(OB),"welded_vertices":N,"portrayed_kit_bounds_mm":np.round(dm,6).tolist(),
            **q,"scope":"digital cosmetic device depiction only; no liquid flow, pressure or operating performance tested"}

REFS="https://temptu.com/pages/compare-airbrush-guns-sp40 ; https://www.temptu.co.jp/esp/shop?pid=ABE-GUM-TSP40 ; https://www.luminesscosmetics.com/legend-airbrush-device-only/LC-400RGT-A.html"

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Tabletop gravity-cup cosmetic airbrush prop, no device or rated functional implementation."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.096,.069,.056,1.)
    p.inputs["Roughness"].default_value=.894;p.inputs["Specular IOR Level"].default_value=.162
    floor.location.z=-.0002
    V={"hero":((-.180,-.257,.211),(.018,-.027,.020),.267,.81,-1.63,.147),
       "fill":((-.060,-.104,.241),(-.026,-.057,.064),.078,.80,-1.52,.077),
       "nozzle":((-.151,-.098,.078),(-.073,-.057,.048),.041,.83,-1.32,.049),
       "stand":((.147,-.202,.106),(.003,-.042,.033),.166,.79,-1.59,.109)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.175;k.inputs["Color"].default_value=(.269,.225,.185,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.06,-.65,1.14);l.data.energy=1240*side;l.data.size=1.02*s0;l.data.size_y=.46*s0
            l.data.color=(1.,.900,.805)
        elif l.location.y>0:
            o=(.56,.98,1.05);l.data.energy=880*side;l.data.size=.96*s0;l.data.size_y=.48*s0
            l.data.color=(.871,.923,1.)
        else:
            o=(-.96,-.5,.29) if view=="nozzle" else (1.22,-.92,.36)
            l.data.energy=419*side;l.data.size=1.09*s0;l.data.size_y=.39*s0
            l.data.color=(1.,.931,.846)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","fill","nozzle","stand"),default="hero")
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
