"""H377 'Ochre Step' folding two-sided domestic cleaning notice.

Two actual paired handles, panel legs, interleaving bored knuckles on steel
pins and paired folded webbing catches. Original notice art and finishes,
digital prop only; no occupational safety, slip, load or product claims.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,hypot
import argparse,json,re,sys,struct
from functools import lru_cache
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H377"
PIV0=.565
PIV=.550
OPEN=15.4*pi/180.
CLOSED=.16*pi/180.
FACES=("near","far")
REFS=("https://www.rubbermaidcommercial.com/safety/safety-signs/caution-wet-floor-floor-signs/?sku=FG611277YEL ; "
      "https://www.jspsafety.com/products/Site-Traffic-Management/Worksite-Solutions/Worksite-Signage/HBd110-500-200_Caution-Wet-Floor-Safety-Sign-A-Frame-Yellow")
O={}
DARK=(.041,.026,.022)
PLAQUE=(.080,.042,.025)
INK=(.720,.625,.434)
SHAPE=(.410,.164,.058)
CUTOFF=(.464,.512)
HOLD=.488
STRAP_X=.112
STRAP_Y=-.0106
STRAP_Z=.265-PIV0
SPAN=( (-.118,-.092),(.055,.085) )
PINS=((- .122,-.051),(.051,.122))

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

def rotpt(p,a):
    x,y,z=p;return(x,y*cos(a)-z*sin(a),y*sin(a)+z*cos(a))

def posed(p,side,a,b=0.):
    x,y,z=rotpt(p,-a)
    k=1 if side=="near" else -1
    return(k*x,k*y,z+PIV+b)

def make(g,side,a=OPEN):
    V,F,U=g;return [posed(p,side,a) for p in V],F,U

def linear(a,b,t):return a+(b-a)*t

def tapered_box(cx,cy,cz,w,d,h,r,bevel=.001,n=12):
    # Closed rounded plan, with explicit soft lip fillets in Z.
    def f(z,v,a):
        k=round(a/(2*pi)*4*n)% (4*n); q=k//n; t=(k%n)/(n-1)
        t=pi*.5*(q+t)
        rr=max(.0001,r-v);xx=w/2-r;yy=d/2-r
        return(cx+(xx if q in (0,3) else -xx)+rr*cos(t),
               cy+(yy if q<2 else -yy)+rr*sin(t),cz+z)
    h0=h/2
    Q=((-h0,bevel),(-h0+bevel*.18,bevel*.52),(-h0+bevel*.54,bevel*.16),(-h0+bevel,0.),
       (h0-bevel,0.),(h0-bevel*.54,bevel*.16),(h0-bevel*.18,bevel*.52),(h0,bevel))
    return loops(Q,f,4*n,False)

def extrude(v2,f2,depth_y,y0,bevel,uv):
    # CCW front cells in X,Z. Walk the real boundary and bevel both faces.
    ed={}
    for f in f2:
        for a,b in zip(f,f[1:]+f[:1]):
            if (b,a) in ed: del ed[b,a]
            else:ed[a,b]=1
    P={a:b for a,b in ed}; R={b:a for a,b in ed}
    if len(P)!=len(ed) or len(R)!=len(ed):raise ValueError("branched face boundary")
    def normal(a,b):
        dx=v2[b][0]-v2[a][0];dz=v2[b][1]-v2[a][1];s=hypot(dx,dz)
        return np.asarray((-dz/s,dx/s))
    nn={}
    for a,b in P.items():
        n=normal(R[a],a);m=normal(a,b);nn[a]=(n+m)/(1+float(n@m))
    V=[];F=[];U=[];index={}
    layers=((0.,bevel),(.198*bevel,.547*bevel),(.539*bevel,.154*bevel),(bevel,0.),
            (depth_y-bevel,0.),(depth_y-.539*bevel,.154*bevel),(depth_y-.198*bevel,.547*bevel),(depth_y,bevel))
    for j,(y,inset) in enumerate(layers):
        for i,(x,z) in enumerate(v2):
            if not (j==0 or j==len(layers)-1 or i in P):continue
            if i in nn:x,z=np.asarray((x,z))+nn[i]*inset
            index[j,i]=len(V);V.append((float(x),y0+y,float(z)-PIV0))
    for j,F0 in ((0,f2),(len(layers)-1,[f[::-1] for f in f2])):
        for f in F0:
            F.append(tuple(index[j,i] for i in f))
            U.append(tuple(uv(*v2[i]) for i in f))
    for (a,b) in ed:
        for j in range(len(layers)-1):
            F.append((index[j,b],index[j,a],index[j+1,a],index[j+1,b]))
            U.append((uv(*v2[b]),uv(*v2[a]),uv(*v2[a]),uv(*v2[b])))
    used=sorted({k for f in F for k in f})
    R={a:i for i,a in enumerate(used)}
    return [V[i] for i in used],[tuple(R[i] for i in f) for f in F],U

UZ=(-1.,-.987,-.946,-.889,-.83,-.746,-.676,-.58,-.5,-.41,-.331,-.25,-.145,0.,
     .145,.25,.331,.41,.5,.58,.676,.746,.83,.889,.946,.987,1.)
ZZ=(.012,.014,.018,.028,.047,.070,.115,.175,.240,.306,.379,.423,.446,.459,.464,.4652,
     .4686,.474,.4795,.489,.4992,.5035,.508,.5108,.512,.516,.525,.533,.540,.546,.550,.5516)
def cut_half(z):
    # Four short reamed arcs in grip, long top/bottom flats.
    u=abs(z-HOLD);r=.015
    return .049+r*sqrt(max(0.,1.-max(0.,u-.009)**2/r**2))

def panel():
    n=len(UZ);V=[];F=[]
    for z in ZZ:
        w=.1285+.01825*(1.-z/.552)
        if z>.523:
            t=(z-.523)/.0298
            w-=.0335*(1.-sqrt(max(0.,1.-t*t)))
        if z<.020:w-=.0065*(1.-sqrt(max(0.,1.-((.020-z)/.0115)**2)))
        h=(cut_half(z) if CUTOFF[0]<=z<=CUTOFF[1] else .049)/w
        for u in UZ:
            s=abs(u);x=w*(h*s/.5 if s<=.5 else h+(s-.5)*(1.-h)/.5)*(-1 if u<0 else 1)
            # Toe relief is an integral, open bottom cut, not a painted area.
            t=min(1.,abs(x)/.1005); arch=.028*(1.-(3*t*t-2*t*t*t))*max(0.,1.-(z-.012)/.138)**2
            V.append((x,z+arch))
    for j in range(len(ZZ)-1):
        for i in range(n-1):
            if CUTOFF[0]<=ZZ[j]<CUTOFF[1] and -.5<=UZ[i]<.5:continue
            a=j*n+i;F.append((a,a+1,a+n+1,a+n))
    return extrude(V,F,.013,-.0236,.00155,lambda x,z:(x/.316+.5,z/.565))

PL_W=.226
PL_H=.352
PL_Z=.257
def plaque():
    # Scaffold for a flush enamel-like applied sign: brim, fine inlaid face.
    r=.018
    R=[]
    for q in range(4):
        for j in range(15):
            t=.5*pi*(q+j/14)
            R.append(((1 if q in (0,3) else -1)*(PL_W/2-r)+r*cos(t),
                      PL_Z+(1 if q<2 else -1)*(PL_H/2-r)+r*sin(t)))
    N=len(R);R.append((0.,PL_Z));F=[(k,(k+1)%N,N) for k in range(N)]
    return extrude(R,F,.0039,-.02562,.00086,lambda x,z:(x/PL_W+.5,(z-PL_Z)/PL_H+.5))

def foot(i):
    # Shape the sole in actual open coordinates: four true flat contact faces.
    xc=.115*i; _,yc,zc=posed((xc,-.019,.018-PIV0),"near",OPEN)
    g=tapered_box(xc,yc,.0146,.057,.0378,.0292,.0078,.0021)
    return [rotpt((x,y,z-PIV),OPEN) for x,y,z in g[0]],g[1],g[2]

def sleeve(a,b):
    t=.00132;r=.00954;h=.00458
    P=((a,h+.00073),(a+t*.42,h+.00024),(a+t,h),(b-t,h),(b-t*.42,h+.00024),
       (b,h+.00073),(b,r-.001),(b-t*.32,r-.00034),(b-t,r),(a+t,r),
       (a+t*.32,r-.00034),(a,r-.001))
    return loops(P,lambda x,r,t:(x,r*cos(t),r*sin(t)),88,True)

def spindle(a,b):
    P=((a-.0017,.0022),(a-.0016,.0055),(a-.0009,.0072),(a+.00003,.00745),(a+.00037,.0043),
       (a+.00113,.00382),(b-.00113,.00382),(b-.00037,.0043),(b-.00003,.00745),
       (b+.0009,.0072),(b+.0016,.0055),(b+.0017,.0022))
    g=loops(P,lambda x,r,t:(x,r*cos(t),PIV+r*sin(t)),108,False)
    return g

def beam(a,b):
    x=(a+b)*.5;w=b-a-.004;r=.0047
    G=tapered_box(x,-.0128,-.0122,w,.0163,.028,.0045,.001)
    return G

def hardware(x,z,y=-.008):
    p=((.00015,.0034),(.00074,.0037),(.00131,.00351),(.00199,.0029),(.00220,.0006))
    return loops(p,lambda s,r,t:(x+r*cos(t),y+s,z+r*sin(t)),44,False)

def cloth_anchor(x):
    return tapered_box(x,-.0104,STRAP_Z,.023,.0072,.032,.0031,.00086)

@lru_cache(maxsize=16)
def web_geometry(x,a):
    p=np.asarray(posed((x,STRAP_Y,STRAP_Z),"near",a))
    q=np.asarray(posed((-x,STRAP_Y,STRAP_Z),"far",a))
    # Closed-state flexible specimen folds downward, held to the same arclength.
    o=np.asarray(posed((x,STRAP_Y,STRAP_Z),"near",OPEN))
    target=2*abs(o[1])+.0012
    u=np.linspace(0.,1.,192)
    def yv(s): return float(np.sum(np.hypot(np.diff((q[1]-p[1])*u),np.diff(s*np.sin(pi*u)))))
    lo,hi=0.,.180
    for _ in range(24):
        m=(lo+hi)*.5
        if yv(m)>target:hi=m
        else:lo=m
    sag=(lo+hi)*.5
    return tuple(p),tuple(q),sag

def web_span(x,a,t):
    p,q,sag=web_geometry(x,a)
    return (x,p[1]+t*(q[1]-p[1]),p[2]-sag*sin(pi*t)),sag

def ribbon(x,a):
    V=[];F=[];U=[];N=96;K=32
    for i in range(N+1):
        t=i/N;p,s=web_span(x,a,t)
        a0,b0,_=web_geometry(x,a)
        y=b0[1]-a0[1]; z=-s*pi*cos(pi*t);d=hypot(y,z)
        for j in range(K):
            u=2*pi*j/K
            v=.01065*cos(u);w=.00082*sin(u)
            V.append((x+v,p[1]-w*z/d,p[2]+w*y/d+.0008*cos(2*pi*t)*(v/.01065)**2))
    for i in range(N):
        for j in range(K):
            k=(j+1)%K;F.append((i*K+j,(i+1)*K+j,(i+1)*K+k,i*K+k))
            U.append(((j/K,i/N),(j/K,(i+1)/N),((j+1)/K,(i+1)/N),((j+1)/K,i/N)))
    F.extend((tuple(range(K)),tuple(range(N*K,(N+1)*K))[::-1]))
    for _ in (0,1):U.append(tuple((.5+.4*cos(2*pi*i/K),.5+.4*sin(2*pi*i/K)) for i in range(K)))
    return V,F,U

def specs():
    Q=[]
    for s in FACES:
        tag=s+" "
        Q.extend(((tag+"continuous pierced shell",make(panel(),s),"amber",0),
                  (tag+"ochre and ink English notice cartouche",make(plaque(),s),"print",2)))
        for j,x in enumerate((-.115,.115)):
            Q.extend(((tag+f"soft toe {j+1}",make(foot(-1 if j==0 else 1),s),"rubber",2),
                      (tag+f"interior ribbon keeper {j+1}",make(cloth_anchor((-1 if j==0 else 1)*STRAP_X),s),"rubber",2),
                      (tag+f"interior keeper fastener {j+1}",make(hardware((-1 if j==0 else 1)*STRAP_X,STRAP_Z+.009,-.0072),s),"steel",2)))
        for j,(a,b) in enumerate(SPAN,1):
            Q.extend(((tag+f"bored interleave barrel {j}",make(sleeve(a,b),s),"amber",0),
                      (tag+f"resin knuckle leaf {j}",make(beam(a,b),s),"amber",2)))
    for j,(a,b) in enumerate(PINS,1):
        Q.append((f"independent transverse spindle {j}",spindle(a,b),"steel",2))
    for j,x in enumerate((-STRAP_X,STRAP_X),1):
        Q.append((f"foldable cotton web limiter {j}",ribbon(x,OPEN),"web",2))
    return Q
# Original monoline authoring, not built-in font, manufacturer's artwork, or a claim.
GLYPH={
 "C":(((.84,.91),(.65,.99),(.34,.99),(.12,.79),(.10,.22),(.33,.015),(.64,.015),(.84,.11)),),
 "A":(((.08,.02),(.43,.98),(.57,.98),(.92,.02)),((.24,.41),(.76,.41))),
 "U":(((.12,.98),(.12,.21),(.28,.03),(.69,.03),(.86,.20),(.86,.98)),),
 "T":(((.08,.98),(.92,.98)),((.5,.98),(.5,.03))),
 "I":(((.23,.98),(.77,.98)),((.50,.98),(.50,.03)),((.23,.03),(.77,.03))),
 "O":(((.31,.99),(.69,.99),(.89,.78),(.89,.23),(.69,.018),(.31,.018),(.11,.23),(.11,.78),(.31,.99)),),
 "N":(((.13,.03),(.13,.98),(.87,.03),(.87,.98)),),
 "W":(((.055,.98),(.23,.03),(.37,.03),(.50,.61),(.64,.03),(.77,.03),(.945,.98)),),
 "E":(((.87,.98),(.15,.98),(.15,.03),(.87,.03)),((.15,.53),(.78,.53))),
 "F":(((.15,.03),(.15,.98),(.87,.98)),((.15,.53),(.75,.53))),
 "L":(((.15,.98),(.15,.03),(.87,.03)),),
 "R":(((.14,.03),(.14,.98),(.67,.98),(.87,.83),(.87,.64),(.68,.52),(.14,.52)),((.56,.52),(.89,.03))),
 "M":(((.07,.03),(.07,.98),(.51,.50),(.93,.98),(.93,.03)),),
 "P":(((.14,.03),(.14,.98),(.67,.98),(.87,.83),(.87,.64),(.68,.52),(.14,.52)),),
 "S":(((.87,.92),(.67,.99),(.32,.99),(.14,.85),(.14,.68),(.30,.55),(.69,.43),(.86,.30),(.86,.15),(.69,.024),(.30,.024),(.13,.13)),),
}
def plate_art(N=1536):
    y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    grain=np.random.default_rng(377).normal(0,.00145,(N,N)).astype(np.float32)
    grain+=.00065*sin(1.)*np.sin(x*286.)*np.cos(y*406.)
    C=np.ones((N,N,4),dtype=np.float32);C[:,:,:3]=np.asarray(PLAQUE)[None,None,:]+grain[:,:,None]
    def tint(d,r,c):
        w=np.clip(.5+(r-d)*N*.86,0.,1.)[:,:,None]
        C[:,:,:3]=C[:,:,:3]*(1-w)+np.asarray(c)[None,None,:]*w
    def line(a,b,r,c):
        pad=(r+2./N)
        ix=slice(max(0,int((min(a[0],b[0])-pad)*N)),min(N,int((max(a[0],b[0])+pad)*N)+1))
        iy=slice(max(0,int((min(a[1],b[1])-pad)*N)),min(N,int((max(a[1],b[1])+pad)*N)+1))
        X=x[iy,ix];Y=y[iy,ix];dx,dy=b[0]-a[0],b[1]-a[1]
        t=np.clip(((X-a[0])*dx+1.558**2*(Y-a[1])*dy)/(dx*dx+1.558**2*dy*dy),0.,1.)
        D=np.hypot(X-a[0]-t*dx,(Y-a[1]-t*dy)*1.558)
        W=np.clip(.5+(r-D)*N*.86,0.,1.)[:,:,None]
        C[iy,ix,:3]=C[iy,ix,:3]*(1-W)+np.asarray(c)[None,None,:]*W
    def path(P,r,c):
        for a,b in zip(P,P[1:]):line(a,b,r,c)
    def text_(txt,center,base,w,h,r,color):
        step=w/len(txt);l=center-w/2
        for j,g in enumerate(txt):
            if g==" ":continue
            for p in GLYPH[g]:
                path(tuple((l+step*(j+.12+.76*a),base+h*b) for a,b in p),r,color)
    ivory=INK; glazed=(.708,.270,.078); bread=(.591,.327,.125)
    # Thin rounded ochre perimeter over a matte aubergine field.
    d=np.hypot(np.maximum(np.abs(x-.5)-.408,0),1.558*np.maximum(np.abs(y-.5)-.438,0))
    tint(abs(d-.049),.003,glazed)
    path(((.282,.683),(.707,.683),(.748,.698),(.750,.716),(.540,.900),(.509,.921),(.479,.911),(.256,.723),(.251,.702),(.282,.683)),.0100,ivory)
    # Drop and pooled marks indicate a wet freshly cleaned surface, not a standard mark.
    path(((.507,.856),(.473,.819),(.460,.791),(.462,.773),(.478,.759),(.505,.755),(.531,.760),(.548,.775),(.551,.793),(.536,.821),(.507,.856)),.0084,glazed)
    path(((.363,.721),(.403,.730),(.450,.722),(.497,.715),(.546,.724),(.590,.731),(.637,.722)),.0060,bread)
    text_("CAUTION",.5,.602,.645,.038,.0047,glazed)
    text_("WET",.5,.442,.630,.111,.0105,ivory)
    text_("FLOOR",.5,.273,.791,.113,.0104,ivory)
    line((.174,.211),(.826,.211),.0025,glazed)
    text_("MOP IN USE",.5,.102,.566,.035,.0035,ivory)
    return C

def materials(out):
    N=768;y,x=np.mgrid[0:N,0:N].astype(np.float32)/N; rng=np.random.default_rng(38)
    grain=rng.normal(0.,.006,(N,N))+.006*np.sin(x*123.+.9*np.cos(y*80.))+.007*np.cos(y*32.+1.4*np.sin(x*25.))
    G=np.ones((N,N,4),dtype=np.float32);G[:,:,:3]=np.asarray(SHAPE)[None,None,:]+grain[:,:,None]*np.asarray((1.,.45,.22))
    M=256;y,x=np.mgrid[0:M,0:M].astype(np.float32)/M
    web=np.ones((M,M,4),dtype=np.float32)
    tw=(.50+.50*np.sin(x*2*pi*42.+(pi/3)*np.sin(y*2*pi*37.)))*(.52+.48*np.cos(y*2*pi*31.))
    web[:,:,:3]=np.asarray((.115,.048,.022))[None,None,:]+tw[:,:,None]*np.asarray((.093,.044,.020))
    def mk(n,c,rough,metal=0.,img=None,sheen=0.,spec=.25):
        m=bpy.data.materials.new(name=n);m.use_nodes=True;m.diffuse_color=(*c,1.)
        q=m.node_tree.nodes["Principled BSDF"]
        q.inputs["Base Color"].default_value=(*c,1.);q.inputs["Metallic"].default_value=metal
        q.inputs["Roughness"].default_value=rough;q.inputs["Sheen Weight"].default_value=sheen
        q.inputs["Specular IOR Level"].default_value=spec
        if img:
            t=m.node_tree.nodes.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear"
            m.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
        return m
    O.clear()
    O.update(amber=mk("Pigmented toasted-ochre fine matte resin",SHAPE,.566,img=image_from_values("H377 ochre flake color",G[:,:,:3],out/"ochre.png","sRGB")),
             print=mk("Deep walnut sign field, warm ivory original wet-floor lithography",PLAQUE,.692,img=image_from_values("H377 warm dual sign original typography",plate_art()[:,:,:3],out/"sign-art.png","sRGB"),spec=.197),
             rubber=mk("Charcoal-chestnut molded toe and web seat",DARK,.812,spec=.148),
             steel=mk("Muted bronze satin axle heads",(.244,.139,.071),.405,.691,spec=.29),
             web=mk("Double-faced cocoa cotton twill limiter",(.168,.071,.036),.836,img=image_from_values("H377 cotton web",web[:,:,:3],out/"cotton-twill.png","sRGB"),sheen=.227,spec=.185))

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H377 signed shell and cartouche UV")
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

def axis_transform(a,side):
    k=1 if side=="near" else -1
    return Matrix.Translation((0.,0.,PIV))@Matrix.Rotation(k*(OPEN-a),4,"X")@Matrix.Translation((0.,0.,-PIV))

def vertex_cloud(o):
    return np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])

def posed_tree(o,a,side):
    m=axis_transform(a,side)@o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons])

def assess(T,pose,V,B):
    def ray(t,o,d,n=1.):
        v,_,_,k=t.ray_cast(o,d,n)
        return None if v is None else k
    Q=[]
    for a in np.linspace(CLOSED,OPEN,21):
        e={s:pose(s+" continuous pierced shell",a,s) for s in FACES}
        if e["near"].overlap(e["far"]):raise ValueError(f"paired panels collide at {a}")
        zz=posed((0.,-.018,HOLD-PIV0),"near",a)[2]
        for x in np.linspace(-.042,.042,13):
            for z in zz+np.linspace(-.012,.012,7):
                for s in FACES:
                    if ray(e[s],(x,-.20,z),(0.,1.,0.),.4) is not None:
                        raise ValueError(f"unobstructed carry aperture ray lost at {a,x,z}")
                Q.append((a,x,z))
            if any(ray(e[s],(x,-.20,zz-.050),(0.,1.,0.),.4) is None for s in FACES):
                raise ValueError("positive control finds no shell below the carry hole")
    pin_gap=[]
    for s in FACES:
        for i,(a,b) in enumerate(SPAN,1):
            name=s+f" bored interleave barrel {i}"
            pin=T["independent transverse spindle "+str(i if s=="near" else 3-i)]
            sleeve=T[name]
            for x0 in np.linspace(a+.003,b-.003,5):
                x=x0 if s=="near" else -x0
                for th in np.linspace(0.,2*pi,32,endpoint=False):
                    d=(0.,cos(th),sin(th));o=(x,0.,PIV)
                    rp=ray(pin,o,d,.018);rs=ray(sleeve,o,d,.018)
                    if rp is None or rs is None or not .00068<=rs-rp<=.00088:raise ValueError(f"through-pin bore occupied {s,x,rp,rs}")
                    pin_gap.append(rs-rp)
            if ray(sleeve,(-.30,0.,PIV),(1.,0.,0.),.60) is not None:
                raise ValueError("through barrel blind")
    contact=[]
    for s in FACES:
        for i,k in enumerate((-1,1),1):
            n=s+f" soft toe {i}"
            A=V[n]
            if abs(float(A[:,2].min()))>2e-6:raise ValueError(f"toe ground contact {n}")
            vx,y,z=posed((k*.115,-.019,.018-PIV0),s,OPEN)
            for xx in vx+np.linspace(-.019,.019,7):
                for yy in y+np.linspace(-.009,.009,5):
                    r=ray(T[n],(xx,yy,-.018),(0.,0.,1.),.025)
                    if r is None or not .017997<r<.018003:raise ValueError(f"toe ray not on planar contact {n}")
                    contact.append(r)
    arch=0
    for s in FACES:
        d=-1. if s=="near" else 1.
        for xx in np.linspace(-.040,.040,13):
            for z in (.010,.017,.024,.031,.035):
                if ray(T[s+" continuous pierced shell"],(xx,d*.33,z),(0.,-d,0.),.332) is not None:
                    raise ValueError(f"molded relief between soles is blocked {s,xx,z}")
                arch+=1
    pair=0; lengths=[]
    for i,x in enumerate((-STRAP_X,STRAP_X),1):
        Vw=V[f"foldable cotton web limiter {i}"]
        ctr=[]
        for t in np.linspace(0.,1.,97):
            q,s=web_span(x,OPEN,t);ctr.append(q)
            x0,y,z=q
            if all(ray(T[f"foldable cotton web limiter {i}"],(x0-d*.021,y,z),(d,0.,0.),.042) is None for d in (-1.,1.)):
                # Earliest and latest ends are verified separately because lip
                # normals of the cloth cap are parallel to some ray directions.
                if .015<t<.985:raise ValueError(f"strap center path absent {i,t}")
        stage=np.asarray(ctr);L=float(np.linalg.norm(np.diff(stage,axis=0),axis=1).sum());lengths.append(L)
        E=np.asarray([web_span(x,CLOSED,t)[0] for t in np.linspace(0.,1.,97)])
        lc=float(np.linalg.norm(np.diff(E,axis=0),axis=1).sum())
        if abs(lc-L)>.00011 or L<.15 or L>.20 or E[:,2].min()<.14:raise ValueError(f"strap neither consistent length nor arranged {L,lc}")
        for s,j in (("near",0),("far",-1)):
            k=0 if ((s=="near")==(x<0)) else 1
            key=s+" interior ribbon keeper "+str(k+1)
            A=V[key];C=stage[j]
            if np.min(A-C,axis=0).max()>0. or np.max(A-C,axis=0).min()<0.:
                raise ValueError(f"strap end not captured by housing {i,s}")
            if not np.all(np.isfinite(Vw)):raise ValueError("strap nonfinite")
            pair+=1
    near=V["near continuous pierced shell"];far=V["far continuous pierced shell"]
    if near[:,1].max()>0.007 or far[:,1].min()<-0.007:raise ValueError("unexpected panel orientation")
    return {"sampled_symmetric_fold_states":21,"paired_free_grip_lanes":len(Q),"both_panel_control_rays":21*13*2,
            "true_bore_clearance_samples":len(pin_gap),"shaft_to_bore_radial_clearance_mm":[round(1e3*min(pin_gap),6),round(1e3*max(pin_gap),6)],
            "sole_contact_rays":len(contact),"bottom_arch_rays":arch,"captured_limiter_ends":pair,"limiter_length_mm":[round(1e3*z,5) for z in lengths],
            "open_depth_mm":round(1e3*B[0],5),"folded_depth_mm":round(1e3*B[1],5)}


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
    _,OB=load(out,fmt)
    target={n:k for n,g,m,k in specs()}
    if set(OB)!=set(target):raise ValueError(f"expected exported notice parts: {sorted(set(target)^set(OB))}")
    V={};N0=0;depth=[]
    for n,o in OB.items():
        b=audit_mesh(o,fmt)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-14 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid notice component {n,chi,target[n]}")
        N0+=len(b.verts);b.free();V[n]=vertex_cloud(o)
        if n.startswith(FACES):
            side=n.split()[0];R=axis_transform(CLOSED,side)@o.matrix_world
            depth.extend((R@v.co).y for v in o.data.vertices)
    dim=1e3*np.ptp(np.vstack(list(V.values())),axis=0)
    B=(dim[1]*.001,max(depth)-min(depth))
    if not (275.<dim[0]<306. and 351.<dim[1]<377. and 552.<dim[2]<571. and .068<B[1]<.089):
        raise ValueError(f"unexpected open/folded geometric bounds {dim,B}")
    q=assess({n:tree(o) for n,o in OB.items()},
             lambda n,a,s:posed_tree(OB[n],a,s),V,B)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent notice pieces or portable shape / typography / twill not retained")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"open_device_bounds_mm":np.round(dim,6).tolist(),**q,
            "scope":"digital shape & dry pose only, not real stability slip hazard legal ratings or code advice"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Independent cleaning notice prop; double-sided original wet-floor artwork, true carry aperture and dry folded placement. No legal/safety/real product use claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view!="carry":return 0.
    lowest=0.
    for n,o in OB.items():
        if n.startswith(FACES):
            s=n.split()[0]
            m=axis_transform(CLOSED,s)@o.matrix_world;o.matrix_world=m
            if "soft toe" in n:
                lowest=min(lowest,min((m@v.co).z for v in o.data.vertices))
    for i,x in enumerate((-STRAP_X,STRAP_X),1):
        n=f"foldable cotton web limiter {i}";o=OB[n];O["web"]=o.data.materials[0]
        bpy.data.objects.remove(o,do_unlink=True)
        OB[n]=model(n,ribbon(x,CLOSED),"web",2)
    for o in OB.values():o.matrix_world=Matrix.Translation((0.,0.,-lowest))@o.matrix_world
    bpy.context.view_layer.update()
    return -lowest

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    raise_=stage(OB,view)
    floor.location.z=-.00033
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.088,.061,.049,1.);p.inputs["Roughness"].default_value=.919
    p.inputs["Specular IOR Level"].default_value=.137
    V={"hero":((.990,-1.50,.902),(.001,.000,.282),.779,1.17,-2.15,.59),
       "hinge":((.290,-.630,.604),(.000,-.028,.492),.384,.86,-2.29,.44),
       "carry":((.484,-.717,.692),(.000,.000,.283),.738,1.20,-2.29,.52),
       "reverse":((1.082,1.446,.789),(.001,.001,.286),.779,1.16,-2.19,.57)}
    P,A,S,R,E,s0=V[view]
    P=(P[0],P[1],P[2]+raise_);A=(A[0],A[1],A[2]+raise_)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.145;k.inputs["Color"].default_value=(.223,.180,.148,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.09,-.71,.92);l.data.energy=515*side;l.data.size=.86*s0;l.data.size_y=.48*s0;l.data.color=(1.,.901,.796)
        elif l.location.y>0:
            o=(.65,1.05,.95);l.data.energy=345*side;l.data.size=.69*s0;l.data.size_y=.52*s0;l.data.color=(.892,.938,1.)
        else:
            o=(1.03,-.92,.49);l.data.energy=137*side;l.data.size=.91*s0;l.data.size_y=.44*s0;l.data.color=(1.,.920,.835)
        if view=="reverse":o=(o[0],-o[1],o[2])
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","hinge","carry","reverse"),default="hero")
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
