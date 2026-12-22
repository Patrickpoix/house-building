"""H352 handheld bathroom rinse sprayer, fixed holster and separate hose.

OEM type references: Brondell CleanSpa and GROHE Sena trigger spray. Original
satin compact housing and digitized thumb lever. Outlet geometric bores
only; no operating pressure, plumbing instructions, backflow, hygiene
claims, or validated water path/retention. Existing A115 is optional visual
context and never exported or modified. No person, fluids or demonstrations.
"""
from pathlib import Path
from math import cos,sin,pi,hypot,atan2,exp
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H352"
M={}
CY=.0225
CZ=.1052
NY=-.0520
NZ=.1444
AX=.2265
AY=.034
BASE=.0118
HOSE0=-.0098
HOSE1=-.0252
WALL=.0541

def ease(t):
    p=max(0.,min(1.,float(t)));return p*p*(3.-2.*p)

def seq(n,q=True):
    return [(i,(i+1)%n) for i in range(n if q else n-1)]

def bezier(P,n):
    P=np.asarray(P,dtype=float)
    for t in np.linspace(0,1,n):
        a=1-t
        v=a**3*P[0]+3*a*a*t*P[1]+3*a*t*t*P[2]+t**3*P[3]
        q=(P[1]-P[0])*3*a*a+(P[2]-P[1])*6*a*t+(P[3]-P[2])*3*t*t
        yield v,q/np.linalg.norm(q)

def surface(P,solid=False,wrap=True):
    V=[tuple(q) for p in P for q in p];F=[];UV=[]
    R=len(P);N=len(P[0])
    for a,b in seq(R,not solid and wrap):
        for i,j in seq(N):
            F.append((a*N+i,a*N+j,b*N+j,b*N+i))
            UV.append(((a/R,i/N),(a/R,(i+1)/N),((a+1)/R,(i+1)/N),((a+1)/R,i/N)))
    if solid:
        for z in (0,R-1):
            p=len(V);V.append(tuple(np.asarray(P[z]).mean(axis=0)))
            for i,j in seq(N):
                F.append((z*N+i,z*N+j,p))
                UV.append(((.5+.46*cos(2*pi*i/N),.5+.46*sin(2*pi*i/N)),(.5+.46*cos(2*pi*j/N),.5+.46*sin(2*pi*j/N)),(.5,.5)))
    return V,F,UV,[0]*len(F)

def hollow(path,radfn,N,hint=(1.,0.,0.)):
    P=[];R=len(path)
    for k in (0,1):
        for i,(u,T) in enumerate(path):
            q=np.array(hint);q-=T*np.dot(q,T)
            if np.linalg.norm(q)<.11:q=np.array((0.,1.,0.));q-=T*np.dot(q,T)
            q/=np.linalg.norm(q);Z=np.cross(T,q)
            A=[]
            for j in range(N):
                t=2*pi*j/N;x,z=radfn(i,u,t,k)
                A.append(tuple(u+x*q*cos(t)+z*Z*sin(t)))
            P.append(A)
    V=[];F=[];UV=[];V.extend(q for a in P for q in a)
    for s in (0,R*N):
        for i,j in seq(R,False):
            for p,q in seq(N):
                a,b,c,d=s+i*N+p,s+i*N+q,s+j*N+q,s+j*N+p
                F.append((a,b,c,d));UV.append(((i/(R-1),p/N),(i/(R-1),(p+1)/N),(j/(R-1),(p+1)/N),(j/(R-1),p/N)))
    for i in (0,R-1):
        for p,q in seq(N):
            a,b=i*N+p,i*N+q;F.append((a,b,b+R*N,a+R*N))
            UV.append(((0.,p/N),(0.,(p+1)/N),(.025,(p+1)/N),(.025,p/N)))
    return V,F,UV,[0]*len(F)

def body():
    curves=(
        (((0.,0.,BASE),(0.,.0001,.041),(0.,-.0005,.084),(0.,-.0018,.1058)),64),
        (((0.,-.0018,.1058),(0.,-.0032,.1292),(0.,-.0136,.1446),(0.,-.029,.1444)),46),
        (((0.,-.029,.1444),(0.,-.037,.1444),(0.,-.045,.1444),(0.,NY,.1444)),29))
    t=[]
    for P,n in curves:t.extend(list(bezier(P,n))[0 if not t else 1:])
    def R(j,x,a,inside):
        _,y,z=x
        if inside:
            m=.00775+(.00585*ease((z-.021)/.100))+.00082*ease((-.026-y)/.021)
            return m,m*.993
        if z<.021:r=.01229+.00112*ease((z-BASE)/.011)
        else:r=.01329+.00213*ease((z-.027)/.041)+.00225*ease((z-.091)/.046)+.0015*ease((-.026-y)/.024)
        b=(ease((z-.038)/.014)*ease((.104-z)/.013))
        scallop=.00028*b*(.48+.52*abs(cos(a))**9)*cos(2*pi*(z-.042)/.0165)
        return r+scallop,(r+scallop)*(1.+.075*b)
    return hollow(t,R,116)

def disk():
    NN=168
    R=(.00093,.0023,.00317,.0036,.00428,.00496,.00564,.00632,.00683,.0081,
       .00862,.00938,.01014,.01090,.01166,.01228,.0136,.0147,.0162,.01755,.01823)
    sets=[]
    for n,step,hw,a,b in ((6,28,7,3,7),(12,14,5,10,14)):
        for j in range(n):
            q=step//2+j*step
            sets.append((a,b,q-hw,q+hw,q,(a+b)//2))
    V=[];F=[];UV=[];nr=len(R);S=NN*nr
    a0=-.05070;a1=-.05418
    for which in (0,1):
        for i,r in enumerate(R):
            for j in range(NN):
                t=j*2*pi/NN
                u=next((k for k in sets if k[0]<=i<=k[1] and k[2]<=j<=k[3]),None)
                if u:
                    a,b,c,d,e,h=u
                    if a<i<b and c<j<d:V.append(None);continue
                    v=(i-h)/((b-a)*.5);w=(j-e)/((d-c)*.5)
                    theta=atan2(w,v);q=e*2*pi/NN
                    x=R[h]*cos(q);z=R[h]*sin(q)
                    rr=.00081+(.000042 if which else 0.)
                    x+=rr*(cos(theta)*cos(q)-sin(theta)*sin(q))
                    z+=rr*(cos(theta)*sin(q)+sin(theta)*cos(q))
                else:x=r*cos(t);z=r*sin(t)
                y=a0 if which==0 else a1
                y+=(.00018 if which==1 else -.00020)*ease((r-.01755)/.00074)
                V.append((x,y,NZ+z))
    def f(w):
        F.append(tuple(w));UV.append(tuple((V[a][0]/.040+.5,(V[a][2]-NZ)/.041+.5) for a in w))
    for t in (0,S):
        for i,k in seq(nr,False):
            for j,l in seq(NN):
                if any(a<=i<b and c<=j<d for a,b,c,d,e,h in sets):continue
                f((t+i*NN+j,t+i*NN+l,t+k*NN+l,t+k*NN+j))
    for i in (0,nr-1):
        for j,k in seq(NN):
            w=i*NN+j;z=i*NN+k;f((w,z,z+S,w+S))
    for a,b,c,d,e,h in sets:
        u=[(i,c) for i in range(a,b)]+[(b,j) for j in range(c,d)]+[(i,d) for i in range(b,a,-1)]+[(a,j) for j in range(d,c,-1)]
        for j,k in seq(len(u)):
            a,b=u[j];c,d=u[k];w=a*NN+b;z=c*NN+d
            f((w,z,z+S,w+S))
    mp={i:j for j,i in enumerate(k for k,q in enumerate(V) if q is not None)}
    V=[q for q in V if q is not None];F=[tuple(mp[i] for i in f) for f in F]
    return V,F,UV,[0]*len(F)

def lathe(P,axis="z",n=100,cap=False,a=(0.,0.),wave=False):
    Q=[]
    for y,r in P:
        G=[]
        for t in np.linspace(0,2*pi,n,endpoint=False):
            s=r
            if wave:s+=.00037*ease((r-.009)/.004)*max(0.,cos(12*t))**2
            x,z=s*cos(t),s*sin(t)
            if axis=="z":G.append((a[0]+x,a[1]+z,y))
            elif axis=="y":G.append((a[0]+x,y,a[1]+z))
            else:G.append((y,a[0]+x,a[1]+z))
        Q.append(G)
    return surface(Q,cap)

def nose():
    P=((- .0438,.01415),(-.0444,.01764),(-.0473,.01915),(-.05120,.01968),(-.05482,.01939),
       (-.05568,.01855),(-.05564,.01690),(-.05487,.01631),(-.05379,.01629),(-.05194,.01654),
       (-.0502,.01729),(-.0493,.01650),(-.04762,.01431))
    return lathe(P,axis="y",n=140,a=(0.,NZ))

def positioner(s):
    p=((.00841,.00373),(.01432,.00373),(.01470,.00471),(.01495,.00652),
       (.01392,.00746),(.00951,.00776),(.00814,.00632),(.00808,.00482))
    Q=[]
    for x,r in p:
        A=[]
        for a in np.linspace(0,2*pi,86,endpoint=False):
            y=CY+r*cos(a)-.00976*max(0.,-cos(a))**3*ease((r-.0049)/.0024)
            A.append((s*x,y,CZ+r*sin(a)))
        Q.append(A)
    return surface(Q)

def pivot():
    return lathe(((-.0172,.00397),(-.01642,.0047),(-.01584,.00461),(-.01525,.00337),(-.0142,.00326),
       (.0146,.00326),(.01531,.00344),(.01617,.00431),(.01718,.00444),(.01789,.00367)),
       axis="x",n=100,cap=True,a=(CY,CZ))

def lever_hub():
    p=((- .00693,.00356),(.00695,.00356),(.0072,.00423),(.00723,.00618),(.00665,.00673),
       (-.00663,.00673),(-.00701,.00646),(-.00715,.00464))
    return lathe(p,axis="x",n=108,a=(CY,CZ))

def lever():
    P=((.1092,.02299,.00427,.00428,0.),(.1113,.02461,.00642,.00483,0.),
        (.1141,.02660,.00743,.00467,0.),(.1181,.02938,.00805,.00420,0.),
        (.1240,.03166,.00864,.00350,0.),(.1314,.03312,.00871,.00344,.0006),
        (.1399,.03313,.00884,.00353,.00098),(.1461,.03098,.00906,.00374,.0006),
        (.1500,.02878,.00867,.00333,0.),(.1509,.02795,.0061,.00221,0.))
    Z=[]
    for z,y,x0,y0,r in P:
        row=[]
        for a in np.linspace(0,2*pi,90,endpoint=False):
            x=x0*np.sign(cos(a))*abs(cos(a))**.74
            yt=y+y0*np.sign(sin(a))*abs(sin(a))**.89-r*max(0.,sin(a))*cos(a)**2
            row.append((x,yt,z))
        Z.append(row)
    return surface(Z,True)

def dock_clamp():
    p=((.0386,.01930),(.0398,.02031),(.043,.02271),(.0484,.0230),(.0541,.02313),
       (.0586,.0222),(.0601,.02061),(.0607,.01933),(.05942,.01900),(.0563,.01879),
       (.0482,.01866),(.04265,.01838),(.0393,.01867))
    V=[];F=[];UV=[]
    N=125
    for z,r in p:
        for a in np.linspace(-pi/2+.678,1.5*pi-.678,N):
            V.append((r*cos(a),.00120+r*sin(a),z))
    for i,j in seq(len(p)):
        for a,b in seq(N,False):
            F.append((i*N+a,i*N+b,j*N+b,j*N+a));UV.append(((i/len(p),a/N),(i/len(p),(a+1)/N),((i+1)/len(p),(a+1)/N),((i+1)/len(p),a/N)))
    # The jaw profile is reliably convex in the tiny meridional end
    # plane, but triangulate with a simple bounded ear walk, not a fill fan.
    def cross(o,u,v):
        a,b=u[0]-o[0],u[1]-o[1];c,d=v[0]-o[0],v[1]-o[1]
        return a*d-b*c
    P=sum(p[a][0]*p[b][1]-p[b][0]*p[a][1] for a,b in seq(len(p)))
    sign=1 if P>0 else -1
    Q=list(range(len(p)));idx=[]
    while len(Q)>3:
        for i,b in enumerate(Q):
            a=Q[i-1];c=Q[(i+1)%len(Q)]
            if sign*cross(p[a],p[b],p[c])<1.e-13:continue
            st=((a,b),(b,c),(c,a))
            if any(min(sign*cross(p[w],p[t],p[z]) for w,t in st)>=-1.e-13 for z in Q if z not in (a,b,c)):continue
            idx.append((a,b,c));Q.pop(i);break
        else:raise ValueError("unclosed shape for dock slot")
    idx.append(tuple(Q))
    for q in (0,N-1):
        for a in idx:
            F.append(tuple(i*N+q for i in a))
            UV.append(tuple((.17+(p[i][0]-.038)*28.,.23+(p[i][1]-.017)*87.) for i in a))
    return V,F,UV,[0]*len(F)

def wall_dock():
    return lathe(((.05380,.0058),(.0538,.0178),(.0524,.0209),(.0505,.0228),(.0453,.0231),
       (.0393,.02163),(.0344,.0188),(.0304,.0141),(.0265,.0127),(.0230,.01178),(.0195,.0086)),
       axis="y",cap=True,n=112,a=(0.,.0483))

def collar(at=0):
    if at==0:
        a=(0.,0.);z=0.0
    else:
        a=(AX,AY);z=.0146
    p=((-.0172,.0065),(-.01705,.00756),(-.01402,.00903),(-.01048,.00993),
       (-.00400,.01061),(.00188,.01127),(.00531,.01114),(.01125,.01138),(.01492,.01099),
       (.0150,.00884),(.01201,.00752),(.00698,.00735),(.0000,.00663),(-.0102,.00565),
       (-.01549,.00549),(-.0172,.00581))
    return lathe([(x-z,r) for x,r in p],a=a,wave=True)

def seal():
    return lathe(((.01169,.00722),(.01078,.00786),(.01060,.00842),(.01114,.0100),(.01213,.0105),
        (.01363,.0105),(.01470,.01015),(.01502,.00925),(.01476,.00801),(.01361,.00728)))

def terminal():
    # Independent visible capping elbow only. Geometry doesn't specify valves.
    P=((.0540,.004),(.0540,.0129),(.0523,.0162),(.0498,.0170),(.0453,.01682),
       (.0401,.01411),(.0345,.01349),(.0286,.01278),(.0223,.00976),(.0210,.00825))
    return lathe(P,axis="y",cap=True,n=102,a=(AX,-.0079))

def hose_path():
    points=(
        ((0.,0.,HOSE0),(0.,0.,-.057),(-.019,.005,-.201),(.004,.016,-.286)),
        ((.004,.016,-.286),(.020,.025,-.345),(.076,.028,-.382),(.130,.029,-.373)),
        ((.130,.029,-.373),(.202,.031,-.361),(.243,.035,-.307),(.242,.035,-.231)),
        ((.242,.035,-.231),(.241,.035,-.157),(AX,AY,-.077),(AX,AY,HOSE1)))
    a=[]
    for P in points:a.extend(list(bezier(P,241))[0 if not a else 1:])
    return a

def hose():
    A=hose_path();v=np.array([p for p,t in A]);d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))]
    def amp(i,u,a,k):
        if k:return .00472,.00472
        q=ease(d[i]/.020)*ease((d[-1]-d[i])/.022)
        r=.00622+q*(.00063*cos(2*pi*d[i]/.00641-a)+.00017*cos(4*pi*d[i]/.00641-2*a))
        return r,r
    return hollow(A,amp,56,(0.,1.,0.))

def parts():
    return [(ID+" single hollow bent rinse housing",body(),("sage",)),
            (ID+" gold rolled nose ring",nose(),("bronze",)),
            (ID+" brass nineteen bore spray plate",disk(),("brass",)),
            (ID+" left thumb hinge cheek",positioner(-1.),("brass",)),
            (ID+" right thumb hinge cheek",positioner(1.),("brass",)),
            (ID+" thumb pivot pin",pivot(),("brass",)),
            (ID+" moving lever axle ring",lever_hub(),("brass",)),
            (ID+" moving thumb lever face",lever(),("soft",)),
            (ID+" fixed U wall holster",dock_clamp(),("brass",)),
            (ID+" fixed plum wall plate",wall_dock(),("soft",)),
            (ID+" hand end coupling cuff",collar(),("bronze",)),
            (ID+" hand end nested gasket",seal(),("rubber",)),
            (ID+" wall end hose coupling cuff",collar(1),("bronze",)),
            (ID+" wall end dummy plate body",terminal(),("soft",)),
            (ID+" open lumened helicoidal flexible hose",hose(),("hose",))]

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.323
    M[k]=t;return t

def materials(out):
    shade("sage","smoked forest green body",(.172,.238,.156),.482,.21)
    shade("bronze","warm oyster brown connector",(.307,.190,.104),.462,.71)
    shade("brass","light toasted champagne bronze",(.442,.304,.165),.419,.73)
    shade("soft","burnt copper red warm control",(.324,.113,.069),.615,.022)
    shade("rubber","oak charcoal gasket matte",(.078,.064,.053),.71,.0)
    shade("hose","oiled dark pewter flex",(.133,.117,.094),.53,.64)
    T=out/"textures";T.mkdir()
    a=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];b=a.T
    v=.452+.039*np.sin(2*pi*(2.82*a+437*b))+.023*np.cos(2*pi*(7.3*a+251*b))
    w=.610+.053*np.sin(2*pi*(251*a+327*b))*np.cos(2*pi*(191*a-272*b))+.014*np.sin(2*pi*(375*a+311*b))
    q=image_from_values(ID+" satin folded casing direction",v,T/"bronze-oyster-satin.png","Non-Color")
    r=image_from_values(ID+" soft hand and wall fine surface",w,T/"smoked-leaf-grain.png","Non-Color")
    for k in M:
        a=M[k].node_tree;m=a.nodes.new("ShaderNodeTexImage")
        m.image=q if k in ("bronze","brass","hose") else r
        a.links.new(m.outputs["Color"],a.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,keys):
    v,f,U,K=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Axial body curve and wrapped coupling finish")
    for k in keys:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,u in zip(p.loop_indices,U[j]):L.data[i].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def angle(a):
    return Matrix.Translation((0.,CY,CZ))@Matrix.Rotation(a*pi/180,4,"X")@Matrix.Translation((0.,-CY,-CZ))

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    return bpy.context.scene,{o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=15:raise ValueError("unexpected assembly component count in independent spray prop")
    vv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError("editable closed spray geometry invalid "+n)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        goal=-36 if "nineteen bore" in n else 0 if any(t in n for t in ("hollow","nose ring","cheek","axle ring","cuff","gasket","lumened")) else 2
        if chi!=goal or not o.data.uv_layers.active:raise ValueError(f"lost actual holes or UV {n,chi,goal}")
        vv+=len(b.verts);b.free()
    v=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(v,axis=0)*1e3
    if not (266.<dm[0]<282. and 100.<dm[1]<118. and 528.<dm[2]<557. and .0536<v[:,1].max()<.0543):
        raise ValueError(f"unexpected sprayer group bounds {dm}")
    G=lambda s:next(o for n,o in O.items() if s in n)
    X={n:tree(o) for n,o in O.items()};T=lambda s:X[G(s).name]
    F=T("bent rinse");B=T("nose ring");D=T("bore spray")
    C=T("fixed U");R=T("plum wall");P=T("pivot pin")
    L=T("left thumb");J=T("right thumb");W=T("lever axle");A=T("lever face")
    H=T("flexible hose");K=T("hand end coupling");K1=T("wall end hose");E=T("nested gasket");Q=T("dummy plate")
    joins=((F,B),(D,B),(F,L),(F,J),(W,A),(C,R),(K,E),(E,F),(H,K),(K1,H),(K1,Q))
    a=[bool(u.overlap(v)) for u,v in joins]
    if not all(a):raise ValueError(f"one intended digital component interface missing {a}")
    if any(m.overlap(n) for m,n in ((P,L),(P,J),(P,W),(A,F),(F,C),(H,C))):
        raise ValueError(f"nominal pin bearing, pivot trigger, hose or wall holster unexpectedly clips {tuple(bool(m.overlap(n)) for m,n in ((P,L),(P,J),(P,W),(A,F),(F,C),(H,C)))}")
    rod=0;openholes=[]
    for x,z,r in [(0.,NZ,.00055)]+[(j*cos(a),NZ+j*sin(a),.00048) for j,k in ((.00496,6),(.01014,12))
                                  for a in [(i+.5)*2*pi/k for i in range(k)]]:
        R0=0
        for a in np.linspace(0.,2*pi,10,endpoint=False):
            p=(x+r*cos(a),-.065,z+r*sin(a))
            if any(M0.ray_cast(p,(0.,1.,0.),.0193)[0] is not None for M0 in (F,B,D)):
                raise ValueError("incomplete physical outlet hole or reflecting cap occludes nozzle passage")
            openholes.append(p);R0+=1
        if R0!=10:raise ValueError("incomplete outlet aperture mesh")
    hard=[]
    for a in np.linspace(0,2*pi,27,endpoint=False):
        y=.01285*cos(a);z=NZ+.01285*sin(a)
        p=D.ray_cast((y,-.065,z),(0.,1.,0.),.016)[0]
        q=D.ray_cast((y,-.041,z),(0.,-1.,0.),.013)[0]
        if p is None or q is None or not .0032<q[1]-p[1]<.0038:
            raise ValueError("physical web between holes should not disappear into alpha material")
        hard.append((q[1]-p[1])*1e3)
    for t in (0.,4.,8.,12.,16.):
        W0=angle(t)
        for k in ("moving lever axle","moving thumb lever"):
            o=G(k);T0=tree(o,W0@o.matrix_world)
            if any(T0.overlap(q) for q in (F,L,J,P)):raise ValueError(f"thumb geometry hits body bearing at pose {k,t}")
    for d in (0.,.0047,.010,.019,.034):
        for key in ("bent rinse","hand end coupling","hand end nested"):
            o=G(key);W0=Matrix.Translation((0.,0.,d))@o.matrix_world
            if tree(o,W0).overlap(C):raise ValueError(f"fixed holster blocks physical removal geometry {key,d}")
    for a in np.linspace(0,2*pi,20,endpoint=False):
        for dx,dy,h,axis in ((0.,0.,HOSE0+.00012,-1.),(AX,AY,HOSE1+.00012,-1.)):
            x=dx+.00315*cos(a);y=dy+.00315*sin(a)
            if H.ray_cast((x,y,h),(0,0,axis),.014)[0] is not None:
                raise ValueError("flexible hose rectangular profile was sealed with a surface")
            rod+=1
    wt=[]
    for x in (.2165,.2215,.2265,.2315,.2365):
        for z in (-.0120,-.0079,-.0038):
            p=Q.ray_cast((x,.059,z),(0.,-1.,0.),.015)[0]
            if p is None or not .05394<p[1]<.05405:raise ValueError("wall plate modeling contact lost")
            wt.append(p)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            m,v,n,z,k=struct.unpack("<4sIIII",f.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("invalid glTF binary export")
            d=json.loads(f.read(z))
        x=d.get("images",[])
        if len(x)!=2 or any("bufferView" not in i for i in x):raise ValueError("two finish maps missing in exported GLB")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),closed_parts=len(O),welded_vertices=vv,
        nineteen_open_nozzle_ports=len(openholes)//10,real_nozzle_air_rays=len(openholes),
        actual_solid_web_depth_minmax_mm=[round(min(hard),4),round(max(hard),4)],
        moving_trigger_presentation_states=5,fixed_slot_upright_removal_checks=5,two_open_hose_end_rays=rod,
        coplanar_wall_samples=len(wt),water_pressure_or_plumbing_not_tested=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Independent compact handheld rinse spray with thumb trigger, fixed cradle and hollow hose. Digital geometry only; no pressure, installation, load, health or actual plumbing validation."
    O[0]["references"]="Brondell CleanSpa and GROHE Sena type photographs only; unique external shape, internal nozzle hole field, thumb lever, holster, and hose treatment."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def block(n,loc,dim,mat,r):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=loc);o=bpy.context.object;o.name="Temporary "+n;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);o.hide_select=True
    if r:
        q=o.modifiers.new("tiny realistic tile glaze edge","BEVEL");q.width=r;q.segments=3
    return o

def context(out,sc):
    p=out.parents[2]/"A115"/"A115.glb"
    a=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    s=[o for o in sc.objects if o not in a];S=set(s)
    if not any("连体陶瓷壳" in o.name for o in s):raise ValueError("existing unchanged A115 ceramic not found")
    W=Matrix.Translation((-.372,-.298,-.396))
    for o in s:
        if o.parent not in S:o.matrix_world=W@o.matrix_world
        o.name="Temporary "+o.name
    bpy.context.view_layer.update()
    q=shade("basewall","scene warm blush grout",(.145,.107,.079),.89,.0)
    k=shade("surface","scene sandy muted clay tile",(.220,.179,.140),.69,.01)
    block("dry tile mortar",(-.17,.077,-.052),(1.48,.038,1.081),q,0.)
    for i in range(-5,6):
        for j in range(-4,5):
            block("neutral tile",(i*.109+.033*(j%2),.0631,j*.128+.038),(.106,.018,.125),k,.0007)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    f=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    p=f.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.083,.064,.055,1.);p.inputs["Roughness"].default_value=.93
    p.inputs["Specular IOR Level"].default_value=.21
    f.location.z=-.397
    if view=="fitted":context(out,sc)
    else:
        m=shade("scene", "staging dark warm sandstone wall",(.100,.079,.060),.90,.0)
        block("calm portrait background",(.088,.0714,-.119),(.958,.0348,.951),m,0.)
    V={"hero":((.471,-.819,.303),(.101,.007,-.107),.695,.93),
       "detail":((.220,-.274,.248),(.001,-.023,.127),.182,.82),
       "fitted":((.525,-1.071,.357),(-.103,-.098,-.058),.842,.93)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.57,"detail":-1.77,"fitted":-1.75}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.172
    w.inputs["Color"].default_value=(.248,.216,.189,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.273,-.319,.233) if view!="detail" else (-.140,-.210,.296)
            o.data.energy=49. if view!="detail" else 14.3
            o.data.size=.323 if view!="detail" else .139
            o.data.size_y=.156 if view!="detail" else .059
            o.data.color=(1.,.911,.805)
        elif o.location.y>0:
            o.location=(.358,-.119,.192) if view!="detail" else (.143,-.032,.270)
            o.data.energy=37. if view!="detail" else 10.7
            o.data.size=.289 if view!="detail" else .116
            o.data.size_y=.087 if view!="detail" else .061
            o.data.color=(.873,.944,1.)
        else:
            o.location=(.331,-.358,-.185) if view!="detail" else (.164,-.216,.114)
            o.data.energy=19. if view!="detail" else 4.4
            o.data.size=.228 if view!="detail" else .126
            o.data.size_y=.112 if view!="detail" else .059
        orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","fitted"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
