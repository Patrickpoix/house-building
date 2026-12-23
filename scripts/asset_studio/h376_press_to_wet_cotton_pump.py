"""H376 'Tay', refillable top-press cotton-pad wetting station.

A separate cosmetic liquid delivery architecture: no projected spout, no
dry cotton magazine. A shallow entire pad receptor slides down its seated
guide, with actual free holes into a captured receiver cavity. All liquids,
materials performance, hygiene, dosage, engineering and use are untested.
A rigid posed dry disk is a temporary photo/gauge only, never exported.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H376"
BODY="true open-neck smoked refill vessel"
FOOT="quiet charcoal floor capture ring"
COLLAR="lower fixed warm metal neck collar"
BUSH="fixed hollow pump travel guide"
PIPE="fixed open pickup tube"
DISH="dished entire moving pad contact plate"
CUP="movable captured open-bottom shallow collection underside"
STEM="movable coaxial open transfer stem"
LID="soft almond shield over dry press plate"
JOIN="lid center moving hinge leaf"
PIN="true transverse dry hinge pin"
EAR="fixed aft split hinge bracket"
BRIDGE="rear formed supporting junction"
HY=.02916
HZ=.09957
RD=.02515
D0=.09572
O={}
REFS="https://www.muji.us/products/pump-head-for-cotton-f6s1 ; https://mendapump.com/PDF/MENDA-Printed-Product-Catalog-2017-V01.pdf#page=2"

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

def rz(P,N=164,c=True,xy=(0.,0.)):
    return loops(P,lambda z,r,a:(xy[0]+r*cos(a),xy[1]+r*sin(a),z),N,c)

def rx(P,N=124,c=True):
    return loops(P,lambda x,r,a:(x,HY+r*cos(a),HZ+r*sin(a)),N,c)

def E(v):
    v=max(0.,min(1.,float(v)));return v*v*(3.-2.*v)

def body():
    P=((.0027,.0032),(.00270,.0137),(.00275,.0224),(.00305,.02712),(.00391,.02976),
       (.00512,.03163),(.00683,.03312),(.00974,.03434),(.0136,.03487),
       (.0184,.03509),(.0251,.03483),(.0333,.03446),(.0416,.03407),(.0496,.03323),
       (.0561,.03149),(.0613,.02893),(.06512,.02546),(.06772,.02161),
       (.06966,.01843),(.07232,.01742),(.07468,.01732),(.07707,.01732),(.07863,.01720),
       (.07944,.01689),(.07977,.01629),(.07983,.01561),(.07962,.01508),(.07916,.01492),
       (.07703,.01488),(.07301,.01488),(.07059,.0152),(.06859,.01677),(.06557,.02048),
       (.06104,.02434),(.05618,.02744),(.04991,.02929),(.04312,.03041),(.03510,.03115),
       (.02502,.03189),(.01583,.03216),(.01009,.03138),(.00711,.02939),
       (.00583,.02554),(.00513,.02033),(.00483,.01324),(.00481,.00655),(.00481,.00267))
    def f(z,r,t):
        h=E((r-.0174)/.0175)*(1.-E((z-.062)/.012))
        q=r+h*(.00125*cos(4*t+.15)+.00052*sin(2*t)*sin(pi*z/.075))
        return(q*cos(t),q*sin(t)*(.972+.028*(1.-h)),z)
    return loops(P,f,208,False)

def foot():
    P=((0.,.02278),(0.,.02795),(.00017,.02919),(.00065,.03005),(.00138,.03060),
       (.00229,.03075),(.00301,.03044),(.00360,.02987),(.00407,.02899),(.00420,.02792),
       (.00422,.02528),(.00391,.02317),(.00317,.02213),(.00221,.02197),(.00084,.02220))
    return rz(P,196,True)

def collar():
    P=((.07181,.01596),(.07307,.01595),(.07645,.01595),(.07852,.01547),(.07953,.01466),
       (.08036,.01365),(.08110,.01278),(.08175,.01271),(.08246,.01345),(.08279,.01842),
       (.08282,.02214),(.08259,.02379),(.08222,.02471),(.08113,.02535),(.08006,.02554),
       (.07881,.02536),(.07732,.02481),(.07545,.02378),(.07365,.02257),(.07244,.02146),
       (.07197,.01969),(.07187,.01792))
    return rz(P,208)

def bush():
    P=((.05234,.00545),(.05554,.00542),(.06018,.00542),(.06730,.00542),(.07448,.00543),
       (.07977,.00544),(.08220,.00552),(.08301,.00612),(.08314,.00712),
       (.08283,.00822),(.08214,.00919),(.08127,.01056),(.08025,.01475),(.07939,.01577),
       (.07895,.01532),(.07872,.01138),(.07840,.00871),(.07511,.00840),(.07116,.00839),
       (.06740,.00826),(.06149,.00817),(.05542,.00788),(.05339,.00712),(.05254,.00649))
    return rz(P,170)

def pipe():
    P=((.01306,.00130),(.01523,.00128),(.02333,.00126),(.03294,.00126),(.04306,.00129),
       (.04933,.00134),(.05420,.00141),(.05580,.00153),(.05643,.00169),(.05643,.00204),
       (.05577,.00213),(.05247,.00218),(.04744,.00218),(.04116,.00217),(.03149,.00215),
       (.02409,.00215),(.01825,.00210),(.01418,.00198),(.01314,.00174))
    # Fixed transparent inert siphon profile, no flow simulated.
    def q(z,r,a):
        t=max(0.,(z-.013)/.044)
        return(.00885*(1.-t)**2+r*cos(a),-.0051*(1.-t)**2+r*sin(a),z)
    return loops(P,q,100)

def seat_pipe():
    P=((.05279,.00163),(.05415,.00161),(.05672,.00175),(.05772,.00213),(.05774,.00371),
       (.05749,.00568),(.05702,.00612),(.05613,.00616),(.05445,.00593),(.05276,.00571),
       (.05203,.00429),(.05205,.00319),(.05228,.00240))
    return rz(P,146)

H=(-1.,-.984,-.952,-.907,-.842,-.753,-.632,-.532,-.451,-.374,-.344,-.280,-.229,-.188,-.135,-.082,
   -.026,.026,.082,.135,.188,.229,.280,.344,.374,.451,.532,.632,.753,.842,.907,.952,.984,1.)
PORTS=((-.312,.164),(.312,.164),(-.312,-.164),(.312,-.164),(0.,.312),(0.,-.312),(0.,0.))
CUT={(H.index(a),H.index(b)) for a,b in ((-.344,.135),(.280,.135),(-.344,-.188),(.280,-.188),(-.026,.280),(-.026,-.344),(-.026,-.026))}

def xy(u,v):
    return (RD*u*sqrt(1.-.5*v*v),RD*v*sqrt(1.-.5*u*u))

def top_z(x,y):
    q=sqrt(x*x+y*y)/RD
    return D0+ .003289*q**4+.000029*cos(5*pi*q)

def dish():
    V=[];F=[];U=[];n=len(H);K=n*n
    for side in (0,1):
        for v in H:
            for u in H:
                x,y=xy(u,v)
                V.append((x,y,top_z(x,y)-.00316*(1-side)))
    M={}
    for j in range(n-1):
        for i in range(n-1):
            if (i,j) in CUT:continue
            a=j*n+i;b=a+1;c=a+n+1;d=a+n
            uv=((i/n,j/n),((i+1)/n,j/n),((i+1)/n,(j+1)/n),(i/n,(j+1)/n))
            F.extend(((a,b,c,d),(d+K,c+K,b+K,a+K)));U.extend((uv,uv[::-1]))
            for p,q in ((a,b),(b,c),(c,d),(d,a)):
                e=tuple(sorted((p,q)));M[e]=M.get(e,0)+1
    for (a,b),q in M.items():
        if q==1:F.append((a,a+K,b+K,b));U.append(((.14,.12),(.14,.78),(.84,.78),(.84,.12)))
    keep=sorted(set(i for f in F for i in f));J={v:i for i,v in enumerate(keep)}
    return [V[i] for i in keep],[tuple(J[j] for j in f) for f in F],U

def cup():
    P=((.08541,.00313),(.08578,.00310),(.08630,.00318),(.08681,.00380),(.08712,.0059),
       (.08746,.00834),(.08757,.01387),(.08774,.01708),(.08804,.01889),
       (.08874,.01985),(.08918,.02019),(.08913,.02061),(.08862,.02085),(.08799,.02065),
       (.08730,.01995),(.08652,.01848),(.08578,.01517),(.08518,.01187),(.08446,.00833),
       (.08424,.00538),(.08457,.00365))
    return rz([(z+.004+.00110*E((r-.017)/.0034)*E((z-.0877)/.0010),r) for z,r in P],180)

def stem():
    P=((.0602,.00171),(.06176,.00170),(.06588,.00170),(.07195,.00171),(.07808,.00172),
       (.08271,.00172),(.08434,.00175),(.08528,.00194),(.08582,.00236),(.08609,.00276),
       (.08619,.00336),(.08594,.00382),(.08543,.00402),(.08446,.00408),(.08242,.00404),
       (.07867,.00401),(.07214,.004005),(.06654,.00401),(.06192,.00398),(.06062,.00366),(.06018,.00271))
    return rz([(z+.004*E((z-.0753)/.009)+.00375*(1.-E((z-.06014)/.0088)),r) for z,r in P],150)

def lid():
    P=((.09705,.00199),(.09705,.0066),(.09708,.0121),(.09708,.0182),(.09707,.023),
       (.09716,.0261),(.09741,.02794),(.09804,.0288),(.09913,.02902),(.1002,.02883),
       (.10144,.02809),(.10238,.02703),(.10325,.02544),(.10387,.02371),(.10431,.0205),
       (.10456,.0158),(.10472,.01075),(.10474,.0056),(.10473,.0024))
    def f(z,r,u):
        y=r*sin(u);q=.86*y if y>=0 else y
        return(r*cos(u),q,z+.004+.00044*(r/.029)**2*cos(2*u+.34))
    return loops(P,f,204,False)

def sleeve(x,z,w):
    P=((x,.00172),(x+.00110,.00170),(z-.00080,.00170),(z,.00173),
       (z+.00016,.00224),(z+.00008,w*.95),(z-.00042,w),(x+.00043,w),(x-.00003,w*.965),(x-.00018,.00257))
    return rx(P,146)

def pin():
    P=((- .01530,.00111),(-.01530,.00148),(-.01506,.00164),(-.01476,.00165),(-.01437,.00157),
       (-.01265,.00152),(-.0064,.00152),(.0042,.00152),(.01284,.00152),(.0143,.00158),
       (.01472,.00166),(.01507,.00163),(.01530,.00138),(.01530,.0010))
    return rx(P,140,False)

def backstop(s):
    P=((.07720,.0035),(.07845,.00466),(.08078,.00520),(.08376,.00529),(.08666,.00471),
       (.08823,.00443),(.09051,.00432),(.09335,.00423),(.09378,.00406),(.09430,.00338))
    return loops(P,lambda z,r,a:(s*.01061+.98*r*cos(a),.02647+r*sin(a)+.00130*E((z-.079)/.017)+.00505*E((z-.081)/.0123),z+.00336*E((z-.078)/.017)),144,False)

def bridge():
    P=((.09690,.00325),(.09720,.00525),(.09780,.00642),(.09867,.00664),(.09976,.00638),
       (.10056,.00572),(.10127,.00412),(.10152,.00250))
    return loops(P,lambda z,r,a:(.79*r*cos(a),.02193+.850*r*sin(a),z+.004),142,False)

def disk(z=0.,gauge=False):
    P=((.0000,.0048),(.000,.0118),(.00008,.01862),(.00015,.02098),(.00030,.02183),
       (.00057,.02209),(.00083,.02227),(.00112,.02226),(.00142,.02201),
       (.00162,.02141),(.00177,.01935),(.00185,.01563),(.00184,.0083),(.00185,.0035))
    def f(h,r,a):
        x=r*cos(a);y=r*sin(a);w=top_z(x,y)+.00027
        return(x,y,w+h+z+.000028*cos(21*a)*r/RD)
    return loops(P,f,144,False)

def spec():
    A=((BODY,2),(FOOT,0),(COLLAR,0),(BUSH,0),(PIPE,0),("fixed pickup retaining socket",0),
       (DISH,-12),(CUP,0),(STEM,0),(LID,2),(JOIN,0),(PIN,2),(BRIDGE,2))
    out={ID+" "+k:v for k,v in A}
    for s,k in ((-1.,"left"),(1.,"right")):
        out[ID+f" {k} {EAR}"]=0
        out[ID+f" {k} rear anchor shoulder"]=2
    return out
HINGE_MOVING=(LID,JOIN,BRIDGE)
PRESS_MOVING=(DISH,CUP,STEM)
def parts():
    A=((BODY,body,"glass",2),(FOOT,foot,"foot",0),(COLLAR,collar,"metal",0),(BUSH,bush,"inner",0),
       (PIPE,pipe,"inner",0),("fixed pickup retaining socket",seat_pipe,"metal",0),
       (DISH,dish,"dish", -12),(CUP,cup,"inner",0),(STEM,stem,"inner",0),(LID,lid,"clay",2),
       (JOIN,lambda:sleeve(-.0050,.0050,.00362),"metal",0),(PIN,pin,"metal",2),(BRIDGE,bridge,"clay",2))
    for n,g,k,d in A:yield ID+" "+n,g(),k,d
    for s,k in ((-1.,"left"),(1.,"right")):
        yield ID+f" {k} {EAR}",sleeve(-.01344,-.00612,.00382) if s<0 else sleeve(.00612,.01344,.00382),"metal",0
        yield ID+f" {k} rear anchor shoulder",backstop(s),"clay",2

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1376,dtype=np.float32)[None,:];v=np.linspace(0.,1.,716,dtype=np.float32)[:,None]
    r=.542+.033*np.cos(2*pi*(94*u+174*v))+.028*np.sin(2*pi*(232*u-151*v))+.023*np.cos(2*pi*(178*u+296*v))
    q=.412+.046*np.cos(2*pi*(4.23*u+188*v))+.041*np.sin(2*pi*(23.2*u-221*v))
    A=image_from_values(ID+" satin mold surface micro facets",r,T/"touch-satin-rough.png","Non-Color")
    B=image_from_values(ID+" linear warm brushed alloy streaks",q,T/"collar-brushed-rough.png","Non-Color")
    for k,n,c,ro,me,x,trans in (
        ("glass","smoky warm brown amber empty reservoir",(.271,.146,.076),.266,.003,None,.62),
        ("foot","warm espresso elastomer counter foot",(.070,.052,.039),.73,.009,None,0.),
        ("metal","warmed champagne brushed finish collar",(.413,.286,.179),.42,.746,B,0.),
        ("inner","burnished taupe recessed hollow parts",(.146,.102,.074),.59,.027,A,0.),
        ("dish","oat satin broad cotton-pad touch plate",(.388,.294,.184),.562,.028,A,0.),
        ("clay","fine smoke-cinnamon soft matte lid and rear struts",(.308,.137,.091),.63,.023,A,0.)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=ro;p.inputs["Metallic"].default_value=me
        p.inputs["Specular IOR Level"].default_value=.255;p.inputs["Transmission Weight"].default_value=trans
        if k=="glass":p.inputs["IOR"].default_value=1.472
        if x:
            j=w.nodes.new("ShaderNodeTexImage");j.image=x;w.links.new(j.outputs["Color"],p.inputs["Roughness"])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H376 press dish and bottle surface return UV")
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

def rot(x,a=0.,z=0.):
    return Matrix.Translation((0.,HY,HZ+z))@Matrix.Rotation(a,4,"X")@Matrix.Translation((0.,-HY,-HZ))@x

def pose(o,a=0.,z=0.):
    m=rot(o.matrix_world,a,z)
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def gauge(z=0.):
    V,F,U=disk(z)
    return BVHTree.FromPolygons(V,F)

def assess(A,move,Dry):
    B=get(A,BODY);K=get(A,COLLAR);G=get(A,BUSH);P=get(A,PIPE);J=get(A,"fixed pickup retaining")
    T=get(A,DISH);R=get(A,CUP);S=get(A,STEM);H=get(A,PIN);C=get(A,LID);C0=get(A,JOIN);N=get(A,BRIDGE)
    for a,b,n in ((B,K,"collar and bottle neck"),(B,get(A,FOOT),"real ground foot"),(K,G,"fixed hollow guide anchored at collar"),
         (G,J,"pickup seat inside guide"),(P,J,"fixed tubular uptake at its seat"),(S,R,"moving hollow intake in receiver"),
         (R,T,"moving dish seat and real shallow underside cavity"),(N,C,"closure leaf under shield"),(N,C0,"moving center hinge joined to closure")):
        if not a.overlap(b):raise ValueError(f"unattached guided pressure plate part {n}")
    F=[]
    for k in ("left","right"):
        a=get(A,k+" "+EAR);b=get(A,k+" rear anchor shoulder")
        if not b.overlap(K) or not a.overlap(b):raise ValueError(f"fixed ear does not connect to physical collar below {k}")
        F.extend((a,b))
    for a in (*F,C0):
        if H.overlap(a):raise ValueError("true through-pin should sit with dry sleeve clearance, not in solid material")
    rr=[]
    for x in (-.01317,-.01082,-.00730,-.00407,-.00108,0.,.00108,.00408,.00741,.01071,.01302):
        Q=(F[0] if x<-.0058 else (F[2] if x>.0058 else C0))
        for a in np.linspace(0.,2*pi,21,endpoint=False):
            p0=(x,HY,HZ);d=(0.,cos(a),sin(a))
            p=H.ray_cast(p0,d,.004)[0];q=Q.ray_cast(p0,d,.004)[0]
            if p is None or q is None:raise ValueError("false sleeve around axis")
            g=((q[1]-p[1])**2+(q[2]-p[2])**2)**.5*1e3
            if not .113<g<.26:raise ValueError(f"dry hinge witness clearance untrue {x,a,g}")
            rr.append(g)
    pos=[]
    for deg in (0.,-7.,-14.,-24.,-36.,-49.,-64.,-82.,-98.,-115.):
        ang=deg*pi/180
        for n in HINGE_MOVING:
            a=move(n,ang,0.)
            if any(a.overlap(o) for o in (B,K,T,R,*F,H)):
                raise ValueError(f"inert lid/leaf collides during dry lid pose {n,deg}")
        pos.append(deg)
    presses=[]
    for y in (0.,-.00045,-.00105,-.00159,-.00218,-.00271,-.00326,-.00382,-.00419,-.00454):
        for n in PRESS_MOVING:
            a=move(n,0.,y)
            if any(a.overlap(x) for x in (B,K,G,P,J,*F)):
                raise ValueError(f"entire pad tray is not physically free to translate in the dry pose {n,y}")
        presses.append(y*1e3)
    probes=0;path=[]
    for u,v in PORTS:
        for du in np.linspace(-.018,.018,5):
            for dv in np.linspace(-.017,.017,5):
                x,y=xy(u+du,v+dv)
                p=(x,y,.107)
                if T.ray_cast(p,(0.,0.,-1.),.018)[0] is not None:raise ValueError(f"supposed tray ports are sealed off {u,v,du,dv}")
                k0=(x,y,.09216);dx=(x*x+y*y)**.5
                if dx<.000004:pass
                else:
                    a=R.ray_cast((0.,0.,.09216),(x/dx,y/dx,0.),dx)[0]
                    if a is not None:raise ValueError("covered holes do not communicate with the unitary geometric collection well")
                probes+=1
                path.append(dx*1e3)
    dry=[];W0=Dry(0.)
    for x in np.linspace(-.013,.013,9):
        for y in np.linspace(-.013,.013,9):
            v=T.ray_cast((x,y,.107),(0.,0.,-1.),.015)[0]
            q=W0.ray_cast((x,y,.091),(0.,0.,1.),.015)[0]
            if v is None:continue
            if q is None or not .00015<q[2]-v[2]<.00065:raise ValueError(f"actual flat material gauge does not sit above the broad contoured top plate {x,y,v,q}")
            dry.append((q[2]-v[2])*1e3)
    return {"opening_lid_actual_hinge_dry_pose_degrees":pos,"hinge_through_sleeve_gauge_points":len(rr),
            "actual_hinge_pin_clearance_mm":[min(rr),max(rr)],"entire_press_tray_dry_negative_Z_positions_mm":presses,
            "true_contact_dish_ports":len(PORTS),"actual_open_port_to_dry_plenum_probe_count":probes,
            "actual_underplate_radial_witness_extent_mm":max(path),"flat_pad_nominal_footprint_points":len(dry),
            "dry_pad_receptor_allowance_mm":[min(dry),max(dry)]}

def audit(out,fmt):
    sc,OB=load(out,fmt);target=spec()
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid closed pad press station component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)))
    dm=np.ptp(A,axis=0)*1e3
    if not (71.<dm[0]<75. and 68.<dm[1]<73. and 106.<dm[2]<110.):
        raise ValueError(f"unexpected closed stationary pump station envelope {dm}")
    q=assess({n:tree(o) for n,o in OB.items()},lambda n,a,z:pose(get(OB,n),a,z),gauge)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<2 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent pump station parts or portable finish textures missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"closed_empty_device_bounds_mm":np.round(dm,6).tolist(),
            **q,"scope":"dry computed fit of 3-D appearance only; no liquid, valves, dose, lid safety, hygiene or human use claim"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Standalone top-pad wetting station with dished whole moving actuator/real holes, not forward pump spout. Dry geometric dressing only, no liquid/safety test."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view!="sealed":
        for n in HINGE_MOVING:
            a=get(OB,n);a.matrix_world=rot(a.matrix_world,-1.78,0.)
    if view=="press":
        for n in PRESS_MOVING:
            q=get(OB,n);q.location.z=-.00404
        f=bpy.data.materials.new("H376 photo witness only neutral fine cotton display coupon")
        f.use_nodes=True;f.diffuse_color=(.465,.355,.238,1.)
        p=f.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=.81;p.inputs["Specular IOR Level"].default_value=.14;p.inputs["Sheen Weight"].default_value=.19
        O["dry_pad"]=f
        model("H376 studio only rigid dry receiver disk",disk(-.00404),"dry_pad",2)
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    stage(OB,view)
    floor.location.z=-.00018
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.089,.059,.042,1.);p.inputs["Roughness"].default_value=.896
    p.inputs["Specular IOR Level"].default_value=.169
    V={"hero":((.104,-.155,.170),(.001,.003,.078),.198,1.12,-2.44,.107),
       "ports":((-.053,-.092,.184),(.000,-.0006,.101),.100,.85,-2.28,.072),
       "press":((.089,-.141,.153),(.001,.002,.079),.208,.91,-2.42,.105),
       "sealed":((.085,-.144,.145),(.001,.000,.051),.146,1.05,-2.49,.095)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.146;k.inputs["Color"].default_value=(.243,.203,.168,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.05,-.61,.88);l.data.energy=574*side;l.data.size=.92*s0;l.data.size_y=.41*s0;l.data.color=(1.,.899,.835)
        elif l.location.y>0:
            o=(.73,.95,.93);l.data.energy=360*side;l.data.size=.83*s0;l.data.size_y=.39*s0;l.data.color=(.882,.931,1.)
        else:
            o=(1.14,-.84,.44);l.data.energy=149*side;l.data.size=.95*s0;l.data.size_y=.35*s0;l.data.color=(1.,.931,.848)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","ports","press","sealed"),default="hero")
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
