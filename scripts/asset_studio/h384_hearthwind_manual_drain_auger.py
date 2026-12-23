"""H384 'Hearthwind' hand-cranked domestic drain drum auger.

Original manual shell, independent rear crank and wound spring silhouette.
Only a cold dry prop: no motor, drilling adapter, powered operation,
strength, clog type, pipe compatibility, or actual drain instructions.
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

ID="H384"
REFS=("https://www.ridgid.com/us/en/k25-hand-spinner ; "
      "https://drainbrain.com/products/canister-augers/")
Z0=.1049
KP=(.0564,Z0+.0545)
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



def bowl():
    P=((- .1106,.0060),(-.11045,.0216),(-.10919,.03978),(-.10690,.05565),(-.10415,.0642),
       (-.09873,.07621),(-.09115,.08475),(-.08235,.09041),(-.07414,.0940),(-.0664,.09604),
       (-.05767,.09743),(-.04862,.09838),(-.0409,.09884),(-.03426,.09824),(-.02836,.09683),
       (-.02647,.09614),(-.02516,.09521),(-.02512,.09362),(-.02546,.09249),(-.02675,.09104),
       (-.02846,.09046),(-.03763,.09116),(-.04622,.09185),(-.05693,.09083),(-.0654,.08964),
       (-.07455,.08615),(-.08239,.08155),(-.08783,.07621),(-.09283,.06771),(-.09634,.05522),
       (-.09841,.04240),(-.10103,.03061),(-.10204,.01650),(-.10268,.00623))
    def f(p,i):
        x,r=p;t=2*pi*i/196
        w=float(E((r-.035)/.058))*float(1.-E((x+.055)/.025))*.00114
        q=r+w*cos(9*t+.42*x)
        return(x,q*cos(t),Z0+q*sin(t))
    return stack(P,f,196,False)

def lid():
    P=((- .0298,.09451),(-.02931,.09625),(-.02804,.09732),(-.0264,.09785),(-.02323,.09871),
       (-.01981,.09912),(-.01602,.09881),(-.01044,.09706),(-.00449,.09422),
       (.00196,.08971),(.00927,.08221),(.01555,.07286),(.02098,.06211),(.02682,.04824),
       (.03316,.03733),(.03943,.02835),(.04593,.02103),(.05196,.01628),(.05590,.01425),
       (.05772,.01263),(.0585,.01053),(.05849,.00802),(.05786,.00668),(.05690,.00608),
       (.05506,.00593),(.05105,.00595),(.04727,.00620),(.04171,.00737),(.03890,.01397),
       (.03492,.02011),(.02979,.02760),(.02266,.03724),(.01674,.04894),(.01179,.06191),
       (.00720,.07177),(.00116,.08026),(-.00547,.08630),(-.01279,.09010),(-.01993,.09134),(-.02764,.09109))
    def f(p,i):
        x,r=p;t=2*pi*i/204
        q=r+.00125*sin(7*t+.22)*float(E((r-.020)/.049)*E((.041-x)/.065)*E((x+.030)/.023))
        return(x,q*cos(t),Z0+q*sin(t))
    return stack(P,f,204,True)

def brace_band():
    P=((- .03485,.09779),(-.03456,.09889),(-.03392,.1003),(-.03231,.10113),(-.02836,.10115),
       (-.02593,.10084),(-.02437,.10012),(-.02392,.09860),(-.02423,.09750),(-.02572,.09682),
       (-.03157,.09672),(-.03442,.09729))
    return around_x(P,0.,Z0,188,True)

def bowl_rib(j):
    th=j*2*pi/9+.18
    # Low molded crest physically fitted to the rear bowl flank.
    P=[(x,r*cos(th),Z0+r*sin(th)) for x,r in ((-.0905,.0851),(-.0811,.0917),(-.0667,.09738),(-.0514,.09901))]
    return line(P,.00101,.00106,.0015)

def crank_hub():
    P=((- .11862,.0042),(-.11872,.01250),(-.11809,.01842),(-.11649,.02226),(-.11346,.02498),
       (-.11038,.02467),(-.10866,.02385),(-.10654,.02028),(-.10638,.01588),(-.10627,.00558))
    return around_x(P,0.,Z0,158,False)

def crank():
    return line(((-.1153,0.,Z0),(-.1271,.0031,Z0+.0073),(-.1358,.015,Z0+.022),
                 (-.1390,.03314,Z0+.04193),(-.13748,.0502,Z0+.05146),(-.13663,KP[0],KP[1])),
                .00608,.00610,.00148)

def crank_spindle():
    P=((- .18705,.00125),(-.18685,.00443),(-.18620,.00606),(-.18528,.00609),(-.1839,.00456),
       (-.18183,.00418),(-.13971,.00418),(-.13711,.00478),(-.1350,.00610),(-.1331,.00573),(-.1324,.00221))
    return around_x(P,KP[0],KP[1],114,False)

def knob():
    P=((- .17401,.00490),(-.17402,.00662),(-.17392,.00927),(-.17322,.01285),(-.1719,.01503),
       (-.17040,.01615),(-.1672,.01731),(-.1626,.01724),(-.1566,.01603),(-.1512,.01417),
       (-.1452,.01342),(-.1405,.01311),(-.13822,.01265),(-.13717,.01151),(-.13719,.00935),
       (-.13777,.00692),(-.13933,.00504),(-.14224,.00475),(-.17193,.00471),(-.17338,.00482))
    def f(p,i):
        x,r=p;t=2*pi*i/140
        w=float(E((r-.009)/.006)*E((x+.172)/.004)*E((-.140-x)/.005))
        q=r+.00072*w*cos(8*t+.31)
        return(x-.0115,KP[0]+q*cos(t),KP[1]+q*sin(t))
    return stack(P,f,140,True)

def knob_badge():
    P=((- .17389,.0079),(-.17404,.00939),(-.17455,.01002),(-.17540,.00977),(-.17587,.00887),
       (-.17600,.00641),(-.17608,.00401),(-.17610,.00156))
    return around_x([(x-.0115,r) for x,r in P],KP[0],KP[1],104,False)

def stationary_sleeve():
    P=((.04142,.00906),(.04144,.01315),(.04209,.01574),(.04326,.01760),(.04462,.01874),
       (.04733,.01963),(.05183,.01985),(.05661,.01942),(.06142,.01896),(.06728,.01919),
       (.07153,.01856),(.07715,.01702),(.08122,.01564),(.08462,.01339),(.08663,.01059),
       (.08701,.00888),(.08654,.00717),(.08537,.00668),(.08337,.00659),(.0730,.00655),
       (.05692,.00653),(.04817,.00641),(.04310,.00670),(.04204,.00734))
    return around_x(P,0.,Z0,158,True)

def throttle_guide():
    P=((.07121,.00735),(.07123,.00962),(.07167,.01047),(.07329,.01119),(.0792,.01111),
       (.08730,.01090),(.09165,.00933),(.09446,.00749),(.09574,.00606),(.09568,.00495),
       (.09488,.00431),(.09323,.00422),(.08231,.00421),(.07519,.00425),(.07165,.00452),(.07109,.00546))
    return around_x(P,0.,Z0,146,True)

def ferrule():
    P=((.08547,.00927),(.08546,.01015),(.0858,.01082),(.0866,.01105),(.08777,.01094),
       (.08841,.01037),(.08841,.00920),(.08752,.00888),(.0860,.00886))
    return around_x(P,0.,Z0,128,True)

def handle():
    return line(((.0458,0.,.1026),(.0462,0.,.0799),(.0500,0.,.0517),(.05938,0.,.03525),
      (.0731,0.,.03033),(.08691,0.,.03433),(.09542,0.,.04427),(.09662,0.,.05910),
      (.09163,0.,.07824),(.07923,0.,.09921),(.07562,0.,.10249)),.01306,.0102,.00173)

def handle_grip():
    P=((.0462,0.,.0751),(.04963,0.,.05238),(.0597,0.,.03428),(.07276,0.,.02956),(.0862,0.,.03364),(.09434,0.,.04371))
    return line(P,.01377,.01103,.00150)

def brake_badge():
    P=((- .0188,.00428),(-.01875,.00631),(-.01824,.00728),(-.01758,.00824),(-.01636,.00885),
       (-.01459,.00883),(-.01352,.00848),(-.01231,.00755),(-.01168,.00518),(-.01159,.00151))
    return disk(P,(.06107,0.,.142),"Z",N=116,c=False)

@lru_cache(maxsize=1)
def route():
    t=np.linspace(0.,1.,1801)
    u=-6.5*pi*(1.-t)
    r=.0689+.0082*t
    V=np.column_stack((-.08277+.03533*t,r*np.cos(u),Z0+r*np.sin(u)))
    P=(tuple(V[-1]),(-.04466,.07692,Z0+.01165),(-.03764,.07262,Z0+.02418),
       (-.02631,.06259,Z0+.02892),(-.0148,.04674,Z0+.02054),(-.00234,.02751,Z0+.01014),
       (.01194,.01128,Z0+.00225),(.03277,.00148,Z0+.00028),(.04661,.00022,Z0),
       (.06714,.0000,Z0),(.0840,.0000,Z0),(.1051,-.00063,Z0-.0003),
       (.1254,-.00358,Z0-.00211),(.1551,-.01399,Z0-.01233),(.19238,-.02859,Z0-.0291),
       (.22689,-.03777,Z0-.05211),(.25018,-.03608,Z0-.06710),
       (.26991,-.03291,Z0-.07637),(.27722,-.02989,Z0-.07623))
    Q=cat(P,shape=.60,n=48)
    return resample(np.vstack((V[:-1],Q)),.000437)

def cable_core():
    a,V=route()
    q=.00268+.00015*E((V[:,0]-.239)/.014)-.00023*E((V[:,0]-.272)/.006)
    # Smooth dark core continues through both shell portions; one mesh island.
    return tubular(a[::4] if (len(a)-1)%4==0 else np.r_[a[::4],a[-1]],
                   V[::4] if (len(V)-1)%4==0 else np.vstack((V[::4],V[-1])),
                   q[::4] if (len(V)-1)%4==0 else np.r_[q[::4],q[-1]],
                   q[::4] if (len(V)-1)%4==0 else np.r_[q[::4],q[-1]],16)

@lru_cache(maxsize=1)
def winding():
    a,V=route();N,B=frame(V)
    q=2*pi*a/.00302
    # Broader rounded tip shape is sculptural, not a fabricated tool drawing.
    p=.00273+.00127*np.exp(-((V[:,0]-.25601)/.01381)**2)-.00030*E((V[:,0]-.272)/.005)
    S=V+p[:,None]*(N*np.cos(q)[:,None]+B*np.sin(q)[:,None])
    return a,V,S

def wire():
    a,V,S=winding()
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(S,axis=0),axis=1))]
    size=.00068*(1.-.30*E((V[:,0]-.2725)/.0049))
    return tubular(s,S,size,size,11)

def bead():
    a,V=route();p=V[-1];q=V[-1]-V[-2];q=q/np.linalg.norm(q)
    N=np.cross(q,(0.,0.,1.));N/=np.linalg.norm(N);B=np.cross(q,N)
    P=((-.00547,.00120),(-.00544,.00216),(-.00434,.00278),(-.00299,.00307),(-.00125,.00325),
       (.00081,.00317),(.00245,.00258),(.00366,.00184),(.00413,.00108),(.00423,.00061))
    def f(r,i):
        s,r0=r;a=2*pi*i/104
        v=p+s*q+r0*(N*cos(a)+B*sin(a))
        return tuple(v)
    return stack(P,f,104,False)

MOV=("arched green seam forward drum shell","stationary broad olive hand sleeve","dull brass outlet barrier ferrule",
     "dark guide broad through-eye","fixed two-sided cradle handle","small isolated housing grip pads","unwired decorative top cap")
def specs():
    Q=[("actual deep hollow rear coil storage bowl",bowl(),"clay",2),
       ("arched green seam forward drum shell",lid(),"tea",0),
       ("recessed circumference dry walnut joining belt",brace_band(),"dark",0),
       ("stationary broad olive hand sleeve",stationary_sleeve(),"olive",0),
       ("dull brass outlet barrier ferrule",ferrule(),"bronze",0),
       ("dark guide broad through-eye",throttle_guide(),"dark",0),
       ("fixed two-sided cradle handle",handle(),"olive",2),
       ("small isolated housing grip pads",handle_grip(),"dark",2),
       ("unwired decorative top cap",brake_badge(),"bronze",2),
       ("rear manual offset crank nested plate",crank_hub(),"olive",2),
       ("rear manual offset curved crank bridge",crank(),"bronze",2),
       ("rear manual rounded crank through spindle",crank_spindle(),"steel",2),
       ("rear manual freely posed olive hand knob",knob(),"olive",0),
       ("rear manual dull cork-like knob cap",knob_badge(),"clay",2),
       ("through-running spring cable dark center",cable_core(),"steel",2),
       ("true continuous coiled outside spring winding",wire(),"steel",2),
       ("sealed rounded blunt bead at end of spiral",bead(),"bronze",2)]
    for j in range(9):Q.append((f"rear bowl molded shoulder rib {j+1}",bowl_rib(j),"clay",2))
    return Q

def mat(n,c,r,m=0.,img=None,trans=0.,ior=1.45,spec=.24):
    a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    q=a.node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(*c,1.);q.inputs["Roughness"].default_value=r
    q.inputs["Metallic"].default_value=m;q.inputs["Transmission Weight"].default_value=trans
    q.inputs["IOR"].default_value=ior;q.inputs["Specular IOR Level"].default_value=spec
    if img:
        t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear"
        a.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
    return a

def materials(out):
    N=712;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1)
    rng=np.random.default_rng(384)
    g=rng.normal(0.,.00455,(N,N))+.0032*np.sin(2*pi*(y*81+x*7.9))+.0028*np.cos(2*pi*(x*57.+y*3.1))
    w=.0115*np.cos(2*pi*(y*137.5+x*.4*np.sin(7*y)))+.0041*np.sin(2*pi*x*89.1)+.0038*rng.normal(0.,1.,(N,N))
    def tex(k,c,p):
        v=np.clip(np.asarray(c)[None,None,:]+p[:,:,None]*np.asarray((.96,.78,.55)),0.,1.).astype(np.float32)
        return image_from_values("H384 original "+k,v,out/(k+".png"),"sRGB")
    O.clear()
    O.update(clay=mat("Deep rose-cumin drum enamel",(.376,.146,.081),.592,.15,img=tex("clay-shell",(.376,.146,.081),g)),
             tea=mat("Single smoke-tea translucent cover",(.442,.308,.186),.185,trans=.77,ior=1.421,spec=.278),
             olive=mat("Washed old olive matte casting",(.164,.183,.106),.671,.117,img=tex("olive-palm",(.164,.183,.106),g*.93),spec=.193),
             steel=mat("Graphite-to-bronze drawn spring surface",(.285,.262,.227),.456,.668,img=tex("gentle-brush-metal",(.285,.262,.227),w),spec=.256),
             dark=mat("Matte sienna grip accents and belt",(.126,.080,.059),.788,spec=.164),
             bronze=mat("Satin cinnamon antique bronze and brass",(.329,.195,.097),.436,.631,spec=.249))

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H384 hand formed finish UV / spring arc length")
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







def shifted_tree(o,m):
    q=m@o.matrix_world
    return BVHTree.FromPolygons([q@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def around_axis(t):
    return Matrix.Translation((0.,0.,Z0))@Matrix.Rotation(t,4,"X")@Matrix.Translation((0.,0.,-Z0))

def assess(T,V,pose,hit):
    def ray(t,o,d,n=1.):
        v,_,_,k=t.ray_cast(o,d,n)
        return None if v is None else k
    drum=T["actual deep hollow rear coil storage bowl"];cover=T["arched green seam forward drum shell"]
    guide=T["dark guide broad through-eye"];sleeve=T["stationary broad olive hand sleeve"]
    A="true continuous coiled outside spring winding";B="through-running spring cable dark center"
    wire0=T[A];center=T[B]
    for x in (drum,cover,guide,sleeve):
        if x.overlap(wire0) or x.overlap(center):raise ValueError("dry continuous coil collides with its housing")
    if not hit(A,B) or not hit(B,"sealed rounded blunt bead at end of spiral"):
        raise ValueError("spring winding not attached to real inner-core or blunt finish")
    pos,cent,spiral=winding()
    take=cent[cent[:,0]<-.0495]
    phi=np.unwrap(np.arctan2(take[:,2]-Z0,take[:,1]))
    turns=(phi[-1]-phi[0])/(2*pi)
    n=0;R=[]
    for j in np.linspace(24,len(pos)-26,147).astype(int):
        u=spiral[j]-cent[j];u/=np.linalg.norm(u)
        r=ray(wire0,tuple(spiral[j]),tuple(u),.003)
        k=ray(center,tuple(cent[j]),tuple(u),.005)
        if r is None or k is None or not .00055<r<.00077 or not .0024<k<.003052:
            raise ValueError(f"nonphysical wound strand or hidden core {j,r,k}")
        n+=1;R.append(r)
    cold=[];nc=0
    for x in np.linspace(.077,.092,13):
        if x<.084:
            H=(guide,sleeve)
        else:H=(guide,)
        for t in np.linspace(0.,2*pi,24,endpoint=False):
            u=(0.,cos(t),sin(t));o=(x,0.,Z0)
            Rs=[ray(v,o,u,.021) for v in H];Rs=[r for r in Rs if r is not None]
            if not Rs or not .00416<min(Rs)<.00443:raise ValueError(f"missing circular dry guide eye {x,t,Rs}")
            cold.append(min(Rs))
    for x in np.linspace(-.073,-.039,9):
        for t in np.linspace(0.,2*pi,24,endpoint=False):
            u=(0.,cos(t),sin(t));o=(x,0.,Z0);q=ray(drum,o,u,.111)
            if q is None or not .0845<q<.096:
                raise ValueError(f"unfilled enclosed rear drum shape is not physical {x,t,q}")
            nc+=1
    for y in np.linspace(-.012,.012,7):
        for z in Z0+np.linspace(-.00265,.00265,7):
            if abs(y)>.0033:continue
            q=ray(guide,(.106,y,z),(-1.,0.,0.),.039)
            if q is not None:raise ValueError("dry nose is painted shut")
    H=T["fixed two-sided cradle handle"]
    handle=0
    for x in np.linspace(.0620,.0812,13):
        for z in np.linspace(.0536,.0692,11):
            if ray(H,(x,-.036,z),(0.,1.,0.),.071) is not None:
                raise ValueError(f"True cradle grip not open {x,z}")
            handle+=1
    for a,b in (("fixed two-sided cradle handle","stationary broad olive hand sleeve"),
                ("small isolated housing grip pads","fixed two-sided cradle handle"),
                ("rear manual offset curved crank bridge","rear manual offset crank nested plate"),
                ("rear manual rounded crank through spindle","rear manual offset curved crank bridge"),
                ("rear manual dull cork-like knob cap","rear manual freely posed olive hand knob")):
        if not hit(a,b):raise ValueError(f"missing physical geometric join {a,b}")
    KN="rear manual freely posed olive hand knob"
    K=T[KN];arm=T["rear manual offset curved crank bridge"];ax=T["rear manual rounded crank through spindle"]
    if K.overlap(arm):raise ValueError("crank knob intersects offset bridge")
    Q=[]
    for x in np.linspace(-.1723,-.1571,7):
        for t in np.linspace(0.,2*pi,24,endpoint=False):
            o=(x,KP[0],KP[1]);d=(0.,cos(t),sin(t))
            k=ray(K,o,d,.016);p=ray(ax,o,d,.009)
            if k is None or p is None or not .00047<k-p<.00070:raise ValueError(f"independent knob shaped on rear spindle {x,k,p}")
            Q.append(k-p)
    M=0
    for t in np.linspace(0.,2*pi,17)[:-1]:
        p=pose(KN,t);q=pose("rear manual dull cork-like knob cap",t)
        if any(u.overlap(drum) or u.overlap(cover) or u.overlap(H) for u in (p,q)):
            raise ValueError("crank knob collides in a dry housing pose")
        M+=1
    if not 3.05<turns<3.28:raise ValueError("genuine stored cable turns not captured")
    return {"actual_stored_centerline_turns":round(float(turns),5),"two_joined_continuous_coil_objects":2,
            "actual_independent_wound_strand_and_core_samples":n,"wound_wire_radius_mm":[min(R)*1.e3,max(R)*1.e3],
            "contained_hollow_drum_radial_rays":nc,"coaxial_open_guide_radial_samples":len(cold),
            "dry_guide_radius_mm":[min(cold)*1.e3,max(cold)*1.e3],"true_cradle_grip_rays":handle,
            "rear_dry_rotary_states":M,"crank_knob_axis_clearance_samples":len(Q),"rear_knob_dry_radial_clearance_mm":[min(Q)*1.e3,max(Q)*1.e3]}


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
    if set(OB)!=set(target):raise ValueError(f"expected isolated rotary drain drum: {sorted(set(target)^set(OB))}")
    N0=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid drain-drum component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (461.<dm[0]<481. and 194.<dm[1]<212. and 194.<dm[2]<212.):
        raise ValueError(f"unexpected dry spinner envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda k,t:shifted_tree(OB[k],around_axis(t)),lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated drain spool pieces or three packed surface maps missing")
        if sum(a.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.)>.69 for a in d.get("materials",[]))!=1:
            raise ValueError("smoke window optical transport not retained")
        if any(any(a.get("emissiveFactor",())) for a in d.get("materials",[])):
            raise ValueError("unpowered appearance must not emit")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Digital dry shape and whole helix representation only, not an appliance test, pipe fit or clearance guidance, material strength, or operating procedure."}
def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Original manually hand-turned dry drain spool prop. Separate hollow split housing, actual visual storage/spring and rear rounded hand crank. No powered attachment or compatibility claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)







def stage(OB,view):
    if view!="drum":return
    # Exploded view only: no real disassembly/handling procedure represented.
    m=Matrix.Translation((.057,.045,.128))
    for n in MOV:
        o=OB[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.00351
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.078,.055,.044,1.);p.inputs["Roughness"].default_value=.925
    p.inputs["Specular IOR Level"].default_value=.134
    V={"hero":((.275,-.405,.307),(.038,-.007,.102),.552,.87,-2.19,.358),
       "drum":((.306,-.200,.363),(.006,.013,.153),.418,.96,-2.25,.299),
       "crank":((-.339,-.272,.264),(-.121,.021,.131),.268,.95,-2.24,.214),
       "tip":((.369,-.109,.097),(.225,-.032,.049),.159,.87,-2.20,.132)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.147;k.inputs["Color"].default_value=(.247,.201,.162,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.08,-.71,.95);l.data.energy=486*side;l.data.size=.87*s0;l.data.size_y=.45*s0;l.data.color=(1.,.907,.819)
        elif l.location.y>0:
            o=(.72,.99,.97);l.data.energy=373*side;l.data.size=.71*s0;l.data.size_y=.43*s0;l.data.color=(.873,.929,1.)
        else:
            o=(1.18,-.56,.42);l.data.energy=156*side;l.data.size=.81*s0;l.data.size_y=.46*s0;l.data.color=(1.,.929,.840)
        if view=="crank":o=(-o[0],o[1],o[2])
        if view=="tip":o=(o[0]*.92,o[1]*.89,o[2]*.81)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","drum","crank","tip"),default="hero")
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
