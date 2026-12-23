"""H378 'Linden Key', two-ended window screen spline setting roller.

Two very different blunt working profiles, running on independent pinned
axes. Channel, dry cord and mesh are camera-only workbench witnesses.
Original digital object, not a cutter, workshop spec or compatibility claim.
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

ID="H378"
REFS=("https://www.phifer.com/product/screen-rollers-and-spline/ ; "
      "https://www.phifer.com/screening/diy/installation/ ; "
      "https://www.primelineparts.com/screen-rolling-tool-wood-handle-with-steel-wheels-1-per-pkg/")
X0={-1:-.1052,1:.1072}
Z0=.01896
SHIFT=.01404
ZC=.01521
RC=.00201
O={}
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


def rot_y(P,s,N=160,c=True):
    return loops(P,lambda y,r,t:(X0[s]+r*cos(t),y,Z0+r*sin(t)),N,c)

def grip():
    P=((- .072,.0011),(-.0721,.0044),(-.0732,.00642),(-.0763,.00654),(-.081,.00655),
       (-.0855,.00656),(-.0862,.00685),(-.0865,.00762),(-.08642,.00911),(-.08582,.01037),
       (-.0848,.01118),(-.0819,.01184),(-.0757,.01230),(-.0692,.01318),(-.061,.01410),
       (-.0512,.01535),(-.039,.01572),(-.0283,.01556),(-.0163,.01477),(-.003,.01412),
       (.0129,.01400),(.028,.01445),(.0433,.01483),(.0550,.01401),(.065,.01305),(.073,.0123),
       (.0804,.01177),(.0841,.01119),(.08557,.01042),(.08619,.00906),(.08616,.00795),
       (.08591,.00719),(.08522,.00672),(.081,.00655),(.0763,.00655),(.0725,.00654),
       (.0714,.0061),(.07115,.00445),(.07114,.0011))
    def f(x,r,t):
        w=max(0.,min(1.,(r-.007)/.006))
        c=w*(.021*cos(4*t+2.8*x)+.018*sin(2*t+18*x))+.004*cos(3*t+30*x)
        return(x,r*(1+c)*cos(t)*1.033,Z0+r*(1+c)*sin(t)*.875+(0.00038*sin(53*x))*w)
    return loops(P,f,164,False)

def ferrule(s):
    P=((.08182,.00975),(.0827,.00981),(.0853,.00986),(.08609,.00976),(.08659,.00917),
       (.08715,.00742),(.08834,.00621),(.08845,.00603),(.08583,.00591),(.08323,.00606),
       (.08211,.00678),(.08175,.00780),(.08156,.00905))
    return loops(P,lambda x,r,t:(s*x,1.041*r*cos(t),Z0+.943*r*sin(t)),124,True)

def ferrule_band(s):
    P=((.08421,.00934),(.08428,.00959),(.08436,.00992),(.08456,.01003),(.08478,.01001),
       (.08496,.00987),(.08501,.00948),(.08492,.00931))
    return loops(P,lambda x,r,t:(s*x,1.041*r*cos(t),Z0+.943*r*sin(t)),124,True)

def tang(s):
    # One bounded stem spans the wood socket and bronze cheek bases.
    P=((.07303,.0019),(.07319,.0041),(.07370,.00529),(.07460,.00592),(.07666,.00612),
       (.08123,.00612),(.08512,.00606),(.08813,.00594),(.09186,.00584),(.09544,.00542),
       (.09775,.00517),(.09893,.0044),(.09921,.00321),(.09922,.0018))
    return loops(P,lambda x,r,t:(s*x,r*cos(t),Z0+.98*r*sin(t)),112,False)

G0=.01547
C0=.01752
GMAX=.01783

def groove_half():
    r=.00226
    def R(u):return G0+r-sqrt(r*r-u*u)
    return [(u,R(u)) for u in (.00019,.00037,.00057,.00078,.00098,.00115,.00127,.00140,.00154,.00167,.00178,.00189,.00197,.00205,.00211,.00216,.00220)]+[
       (.00225,.017333),(.00234,.017496),(.00247,.017643),(.00265,.017744),(.00286,.017807),
       (.00311,GMAX),(.00335,.017825),(.00356,.017788),(.00381,.017682),(.00402,.017505),
       (.00417,.017220),(.00424,.016860),(.004264,.01648)]

def convex_half():
    return [(.00020,.017509),(.00037,.017485),(.00055,.017443),(.00075,.017379),
      (.00095,.017276),(.00112,.017168),(.00129,.017011),(.00146,.016815),(.00160,.016591),
      (.00172,.016351),(.00182,.016088),(.00189,.015769),(.001925,.015469)]

def wheel(s):
    G=groove_half() if s==1 else convex_half()
    r=G0 if s==1 else C0
    H=[(-u,t) for u,t in G[::-1]]+[(0.,r)]+G
    edge=G[-1][0];r0=G[-1][1]
    # slightly projecting central journal, true continuous bore on both wheels.
    P=H+[(edge+.000067,r0-.00034),(edge+.000090,.01320),(.00376,.01265),(.00310,.01204),
       (.00291,.01115),(.00264,.00952),(.00264,.00670),(.00354,.00589),
       (.00439,.00568),(.00452,.00543),(.00456,.00335),(.00441,.00312),(.00393,.003052),
       (-.00393,.003052),(-.00441,.00312),(-.00456,.00335),(-.00452,.00543),(-.00439,.00568),
       (-.00354,.00589),(-.00264,.00670),(-.00264,.00952),(-.00291,.01115),(-.00310,.01204),
       (-.00376,.01265),(-edge-.000090,.01320),(-edge-.000067,r0-.00034)]
    if s==-1:
        P=H+[(.001964,.01492),(.00199,.01385),(.00189,.01307),(.00178,.01239),(.00160,.01164),
        (.00160,.00718),(.00254,.00624),(.00398,.00588),(.00441,.00554),(.00456,.00531),
        (.00456,.00335),(.00441,.00312),(.00393,.003052),(-.00393,.003052),(-.00441,.00312),
        (-.00456,.00335),(-.00456,.00531),(-.00441,.00554),(-.00398,.00588),(-.00254,.00624),
        (-.00160,.00718),(-.00160,.01164),(-.00178,.01239),(-.00189,.01307),(-.00199,.01385),
        (-.001964,.01492)]
    return rot_y(P,s,220,True)

def cheek(s,k):
    # An eccentric oval around a concentric real axle bore. Formed inner tails
    # deepen toward the ferrule, leaving the wheel clear through full rotation.
    P=((.00625,0.),(.00605,.11),(.00591,.28),(.00586,.52),(.00591,.76),(.00602,.95),
       (.00622,1.),(.00658,1.),(.00810,1.),(.00842,.985),(.00868,.919),(.00884,.82),(.00889,.69),
       (.00890,0.),(.00883,-.12),(.00866,-.23),(.00841,-.28),(.00668,-.28),(.00638,-.14))
    def f(y,v,t):
        # support extends toward center and deeper web; eye stays centered.
        h=.00356
        x=h*cos(t);z=h*sin(t)
        if v>=0.:
            x=(1.-v)*x+v*(-s*.00845+.01443*cos(t))
            z=(1.-v)*z+v*(.00759+.00071*(-s*cos(t)))*sin(t)
        else:
            x*=1.-.10*v;z*=1.-.10*v
        return(X0[s]+x,k*(y+.00267*(s*x/.023)**3),Z0+z)
    return loops(P,f,164,True)

def pin(s):
    P=((- .01079,.00146),(-.01070,.00336),(-.01039,.00406),(-.01006,.00451),
       (-.00972,.00462),(-.00949,.00441),(-.00939,.00364),(-.00928,.00286),
       (-.00821,.002766),(-.0056,.002766),(-.002,.002766),(.002,.002766),
       (.0056,.002766),(.00821,.002766),(.00928,.00286),(.00939,.00364),
       (.00949,.00441),(.00972,.00462),(.01006,.00451),(.01039,.00406),
       (.01070,.00336),(.01079,.00146))
    return rot_y(P,s,148,False)

def washer(s,k):
    P=[(k*y,r) for y,r in ((.00475,.00340),(.00482,.00323),(.00587,.00323),
       (.00603,.00337),(.00606,.00499),(.00591,.00525),(.00567,.00536),
       (.00504,.00532),(.00479,.00512),(.00475,.00479))]
    return rot_y(P,s,108,True)

def web(s,k):
    X=X0[s]; # Small intentional bridging ears from cheek tails to embedded tenon.
    P=((.0892,.0015),(.0896,.0029),(.0917,.00383),(.0943,.00404),(.0975,.00391),
       (.09905,.00324),(.09958,.00246),(.09962,.00093))
    def f(x,r,t):
        wc=.00486+.00042*cos((x-.09)*226.)
        return(s*x,k*wc+r*.647*cos(t),Z0+r*.716*sin(t))
    return loops(P,f,82,False)

def tag(s):
    return "concave" if s==1 else "convex"

def specs():
    Q=[("sculpted oiled maple grip with twin blind socket",grip(),"maple",2)]
    for s in (-1,1):
        p=tag(s)+" "
        Q.extend(((p+"closed bronze ferrule",ferrule(s),"bronze",0),(p+"thin inlaid band",ferrule_band(s),"patina" if s==1 else "bronze",0),
                  (p+"discrete embedded tang",tang(s),"olive",2),(p+"wheel with working profile and bore",wheel(s),"blued" if s==1 else "silver",0),
                  (p+"independent through axle with peened head",pin(s),"bronze",2)))
        for k,d in ((-1,"near"),(1,"far")):
            Q.extend(((p+d+" bored forged cheek",cheek(s,k),"olive",0),
                      (p+d+" phased thrust washer",washer(s,k),"bronze",0),
                      (p+d+" cast socket web",web(s,k),"olive",2)))
    return Q

def materials(out):
    N=896;y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N-1); rng=np.random.default_rng(378)
    # x is radial UV, y follows the length of the maple blank.
    t=x+.006*np.sin(9*y+.9*x)+.004*np.cos(19*y+22*x)+.0018*np.sin(52*y-15*x)
    T=.028*np.sin(2*pi*(28*t+.052*y))+.015*np.sin(2*pi*(47*t+.18*np.sin(6*y)+.10*x))
    T+=.021*np.cos(2*pi*(11*t+ .11*np.sin(5*y)))+.007*np.cos(2*pi*91*t)
    T+=.0045*rng.normal(size=(N,N))+.007*np.sin(2*pi*6*x+10*y)
    A=np.clip(np.asarray((.414,.217,.104))[None,None,:]+T[:,:,None]*np.asarray((1.08,.80,.43)),0.,1.).astype(np.float32)
    K=512;y,x=np.mgrid[0:K,0:K].astype(np.float32)/(K-1)
    g=np.random.default_rng(178).normal(0.,.006,(K,K))+.011*np.sin(2*pi*(y*82.0+.6*np.cos(x*12.3)))+.006*np.cos(2*pi*(y*115.0+.3*np.cos(x*26.0)))
    B=np.clip(np.asarray((.307,.324,.317))[None,None,:]+g[:,:,None]*np.asarray((.95,1.0,.95)),0.,1.).astype(np.float32)
    J=np.clip(np.asarray((.154,.200,.194))[None,None,:]+g[:,:,None]*np.asarray((.71,.82,.77)),0.,1.).astype(np.float32)
    O.clear()
    O.update(maple=mat("Fumed honey maple, longitudinal sealed grain",(.414,.217,.104),.465,img=image_from_values("H378 longitudinal maple 896",A,out/"maple.png","sRGB"),spec=.237),
             bronze=mat("Bead-brushed antique bronze",(.286,.166,.073),.423,.63),
             olive=mat("Warm pine oxide satin metal",(.117,.145,.077),.580,.37),
             patina=mat("Dark persimmon index ring",(.30,.082,.030),.526,.19),
             silver=mat("Light burnished convex tool steel",(.307,.324,.317),.385,.71,img=image_from_values("H378 convex directional steel 512",B,out/"steel-convex.png","sRGB")),
             blued=mat("Blue-brown tempered concave wheel",(.154,.200,.194),.387,.67,img=image_from_values("H378 concave directional steel 512",J,out/"steel-concave.png","sRGB")))

def mat(n,c,r,m=0.,img=None,spec=.26):
    a=bpy.data.materials.new(name=n);a.use_nodes=True;a.diffuse_color=(*c,1.)
    q=a.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(*c,1.)
    q.inputs["Roughness"].default_value=r;q.inputs["Metallic"].default_value=m;q.inputs["Specular IOR Level"].default_value=spec
    if img is not None:
        t=a.node_tree.nodes.new("ShaderNodeTexImage");t.image=img;t.interpolation="Linear"
        a.node_tree.links.new(t.outputs["Color"],q.inputs["Base Color"])
    return a

# The following parts live only in the temporary photo scene.
# Coordinates are simplified dry snap frame, not model of a sold frame size.
CROSS=((- .0170,.00368),(.0140,.00368),(.01462,.00408),(.01480,.00472),(.01480,.01247),
       (.01453,.01318),(.01374,.01360),(.00405,.01360),(.00318,.01353),(.00285,.01324),
       (.00277,.01238),(.00224,.01183),(.00167,.01170),(-.00167,.01170),(-.00224,.01183),
       (-.00277,.01238),(-.00285,.01324),(-.00318,.01353),(-.00405,.01360),(-.01639,.01360),
       (-.01715,.01321),(-.01747,.01246),(-.01747,.00472),(-.01732,.00404))
F0=.036
F1=.174
def polygon_ears(P):
    def L(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    F=list(range(len(P)));R=[]
    while len(F)>3:
        for k,b in enumerate(F):
            a=F[k-1];c=F[(k+1)%len(F)]
            if L(P[a],P[b],P[c])<=1e-11:continue
            if any(L(P[a],P[b],P[w])>=0. and L(P[b],P[c],P[w])>=0. and L(P[c],P[a],P[w])>=0. for w in F if w not in (a,b,c)):
                continue
            R.append((a,b,c));F.pop(k);break
        else:raise ValueError("stage frame polygon has no ear")
    return R+[tuple(F)]

def channel():
    N=len(CROSS);V=[(x,y,z) for x in (F0,F1) for y,z in CROSS];F=[]
    for k in range(N):
        j=(k+1)%N;F.append((k,j,j+N,k+N))
    E=polygon_ears(CROSS)
    F.extend(e[::-1] for e in E);F.extend(tuple(i+N for i in e) for e in E)
    return V,F,[tuple((.5+.48*V[i][1]/.0175,.05+(.9*(V[i][2]-.0036)/.0101)) for i in f) for f in F]

C1=.159
C2=.044
def cord():
    P=tuple((x,r) for x,r in ((C2,.00154),(C2+.00036,.00193),(C2+.0010,RC),(.072,RC),(.123,RC),
                            (C1-.00083,RC),(C1-.00030,.00195),(C1,.00155)))
    return loops(P,lambda x,r,a:(x,r*cos(a)*(1.+.012*cos(16*a+60*x)),ZC+r*sin(a)*(1.+.012*cos(16*a+60*x))),100,False)

def WZ(y):
    # continuous mesh dip into channel, clear of the peened pressure wheel.
    t=min(1.,abs(y)/.0040)
    return .0130+.00075*t*t*(3.-2.*t)

def screen_grid():
    V=[];F=[];U=[]
    def add(g):
        N=len(V);v,f,u=g;V.extend(v);F.extend(tuple(i+N for i in q) for q in f);U.extend(u)
    r=.000109
    for i,x in enumerate(np.linspace(.044,.156,70)):
        P=tuple((y,r) for y in np.linspace(-.0344,.00552,37))
        add(loops(P,lambda y,r,a:(x+r*cos(a),y,WZ(y)+.000086*cos((y+.0338)*2*pi/.0034+(i%2)*pi)+r*sin(a)),8,False))
    for i,y in enumerate(np.linspace(-.0338,.0050,24)):
        P=tuple((x,r) for x in np.linspace(.0436,.1564,139))
        add(loops(P,lambda x,r,a:(x,y+r*cos(a),WZ(y)-.000085*cos((x-.044)*2*pi/(.112/69*2)+(i%2)*pi)+r*sin(a)),8,False))
    return V,F,U

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H378 maple and stepped rim UV")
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


def axis_transform(s,a):
    C=(X0[s],0.,Z0)
    return Matrix.Translation(C)@Matrix.Rotation(a,4,"Y")@Matrix.Translation(tuple(-x for x in C))

def wheel_pose(o,s,a):
    m=axis_transform(s,a)@o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons])

def sample_triangle(g):
    return BVHTree.FromPolygons(g[0],g[1])

def assess(T,pose,D,field,cord_,frame_):
    def ray(t,o,d,n=1.):
        v,_,_,k=t.ray_cast(o,d,n)
        return None if v is None else k
    W=[];C=[];P={};NS=0;pad=[];checks=0
    for s in (-1,1):
        p=tag(s)+" ";x=X0[s]
        w=T[p+"wheel with working profile and bore"];a=T[p+"independent through axle with peened head"]
        if ray(w,(x,-.016,Z0),(0.,1.,0.),.032) is not None:
            raise ValueError("wheel journal not actually pierced")
        for y in np.linspace(-.00367,.00367,7):
            for th in np.linspace(0.,2*pi,32,endpoint=False):
                f=(cos(th),0.,sin(th));p0=(x,y,Z0)
                u=ray(w,p0,f,.014);v=ray(a,p0,f,.014)
                if u is None or v is None or not .00024<u-v<.00034:
                    raise ValueError(f"wheel axle dry clearance {s,y,u,v}")
                W.append(u-v)
        parts=[T[p+d+" "+n] for d in ("near","far") for n in ("bored forged cheek","phased thrust washer")]
        for q,sg in ((0,-1),(2,1)):
            ch=parts[q]
            if ray(ch,(x,sg*.015,Z0),(0.,-sg,0.),.011) is not None:
                raise ValueError("closed-end cheek bearing")
            for y in (.00648,.00715,.00812):
                for th in np.linspace(0.,2*pi,24,endpoint=False):
                    f=(cos(th),0.,sin(th));p0=(x,y*sg,Z0)
                    u=ray(ch,p0,f,.012);v=ray(a,p0,f,.012)
                    if u is None or v is None or not .00070<u-v<.00099:
                        raise ValueError(f"cheek eye radial clearance {s,q,y,u,v}")
                    C.append(u-v)
        for k in range(16):
            g=pose(s,2*pi*k/16)
            if any(g.overlap(z) for z in parts):
                raise ValueError(f"roller collides with cheek or washer {s,k}")
            NS+=1
        for y in (0.,.0009,.00153,.00175):
            q=ray(w,(x,y,Z0-.025),(0.,0.,1.),.025)
            if q is None:raise ValueError("working profile missing")
            P[s,y]=.025-q
        a0,b0=P[s,0.],P[s,.00153]
        if not (.00055 < b0-a0 < .00072 if s==1 else -.00092 < b0-a0 < -.00070):
            raise ValueError(f"wrong wheel circumference arc curvature {s,a0,b0}")
        h=ray(w,(x,.00317,Z0-.027),(0.,0.,1.),.026)
        if s==1 and (h is None or .027-h-a0<.00230):raise ValueError("absent full recessed concave sash")
        # Verify the static cheek-to-web-to-tang chain outside the moving wheel.
        for n in ("near","far"):
            d=p+n
            if not D(d+" bored forged cheek",d+" cast socket web") or not D(d+" cast socket web",p+"discrete embedded tang"):
                raise ValueError(f"unconnected forged load path {d}")
            checks+=2
    if len(W)!=448 or len(C)!=288:raise ValueError("radial sampling count")
    for x in X0[1]+np.linspace(-.0018,.0018,9):
        for y in np.linspace(-.00121,.00121,9):
            o=(x,y,ZC)
            u=ray(field,o,(0.,0.,1.),.025);v=ray(cord_,o,(0.,0.,1.),.025)
            if u is None or v is None or not .00020<u-v<.00063:
                raise ValueError(f"photo-only cord section not aligned {x,y,u,v}")
            pad.append(u-v)
    for x in np.linspace(F0+.006,F1-.007,13):
        for y in (-.008,0.,.008):
            q=ray(frame_,(x,y,.020),(0.,0.,-1.),.013)
            target=.020-(.01170 if y==0. else .01360)
            if q is None or abs(q-target)>.00003:
                raise ValueError("stage-only rail is painted flat, not a channel")
    return {"independent_pin_wheel_states":NS,"wheel_radial_clearance_samples":len(W),"wheel_radial_gap_mm":[1e3*min(W),1e3*max(W)],
            "cheek_bore_samples":len(C),"cheek_pin_gap_mm":[1e3*min(C),1e3*max(C)],"joined_support_witnesses":checks,
            "concave_center_versus_shoulder_mm":1e3*(P[1,.00153]-P[1,0.]),
            "convex_center_versus_side_mm":1e3*(P[-1,0.]-P[-1,.00153]),
            "stage_only_spline_section_samples":len(pad),"stage_dry_gap_mm":[1e3*min(pad),1e3*max(pad)],"stage_true_channel_tests":39}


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
    if set(OB)!=set(target):raise ValueError(f"expected clean isolated roller assembly: {sorted(set(target)^set(OB))}")
    N0=0;D=[]
    for n,o in OB.items():
        b=audit_mesh(o,fmt)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid roller component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        u=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);D.extend((u.min(0),u.max(0)))
    B=np.ptp(D,axis=0)*1e3
    if not (245.<B[0]<251. and 30.<B[1]<36. and 34.<B[2]<37.):
        raise ValueError(f"unexpected tool bounds {B}")
    T={n:tree(o) for n,o in OB.items()};o=OB["concave wheel with working profile and bore"]
    M=Matrix.Translation((0.,0.,SHIFT))@o.matrix_world
    Q=BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons])
    Z=assess(T,lambda s,a:wheel_pose(OB[tag(s)+" wheel with working profile and bore"],s,a),
             lambda a,b:bool(T[a].overlap(T[b])),Q,sample_triangle(cord()),sample_triangle(channel()))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))!=3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("isolated tool hardware or 3 finish bitmaps missing")
    return {"format":fmt,"closed_manifold_groups":len(OB),"welded_vertices":N0,"tool_bounds_mm":np.round(B,6).tolist(),**Z,
            "scope":"digital volume and dry geometric samples only; no installation, product durability or compatibility claims"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Independent blunt dual-profile spline setting hand tool; photo dry channel witness is not part of asset; no real use compatibility or fabrication."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)


def stage(OB,view):
    if view!="channel":return
    m=Matrix.Translation((0.,0.,SHIFT))
    for o in OB.values():o.matrix_world=m@o.matrix_world
    O["stage_frame"]=mat("Stage only taupe satin screen cutaway",(.245,.201,.143),.59,.22,spec=.197)
    O["stage_cord"]=mat("Stage only dry cord aubergine",(.134,.063,.038),.77,spec=.167)
    O["stage_net"]=mat("Stage only woven charcoal coupon",(.061,.063,.049),.82,spec=.155)
    model("H378 stage only clearly sectioned frame rail",channel(),"stage_frame",2)
    model("H378 stage only dry cord",cord(),"stage_cord",2)
    model("H378 stage only dry mesh coupon",screen_grid(),"stage_net",2)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=.0010 if view!="channel" else .00350
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.071,.053,.044,1.);p.inputs["Roughness"].default_value=.905
    p.inputs["Specular IOR Level"].default_value=.14
    V={"hero":((.123,-.285,.180),(.000,.000,.019),.304,.78,-2.11,.188),
       "groove":((.196,-.063,.066),(.103,.000,.020),.100,.96,-2.18,.099),
       "channel":((.223,-.104,.091),(.107,-.0003,.023),.141,.83,-2.20,.137),
       "preform":((-.186,-.065,.072),(-.105,.000,.0189),.105,.92,-2.22,.097)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.158;k.inputs["Color"].default_value=(.273,.224,.177,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.11,-.74,1.03);l.data.energy=523*side;l.data.size=.94*s0;l.data.size_y=.43*s0;l.data.color=(1.,.902,.813)
        elif l.location.y>0:
            o=(.73,1.05,.93);l.data.energy=373*side;l.data.size=.83*s0;l.data.size_y=.54*s0;l.data.color=(.895,.939,1.)
        else:
            o=(1.32,-.49,.40);l.data.energy=145*side;l.data.size=.56*s0;l.data.size_y=.37*s0;l.data.color=(1.,.928,.837)
        if view=="preform":o=(-o[0],o[1],o[2])
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","groove","channel","preform"),default="hero")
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
