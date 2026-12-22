"""H348 indexed tilt wall cradle for a handheld shower hose/handle.

Reference photographs: hansgrohe Porter Vario 28328000 (separate cradle)
and Moen 155694/CLA701 (adjustable cradle family). Original exposed scale,
open tapered liner and indexed face-clutch field. Model only: no supply
plumbing, water/child safety, universal compatibility, retention/load or
real-world use instructions. The spray handle, hose and wall are stage props.
"""
from pathlib import Path
from math import sin,cos,pi,hypot,sqrt
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H348"
M={}
CY=-.0448
CZ=.0068
SY=-.0850
NZ=108
ANGLE=.758
SWEEP=(-20.,-10.,0.,10.,20.)
STEPS=(-20.,-16.3,-11.1,-6.4,0.,6.4,11.1,16.3,20.)
TAP=((-.057,.0073),(-.039,.00675),(-.020,.0086),(-.009,.0090),
    (.001,.0094),(.014,.0122),(.028,.01455),(.044,.01515),(.065,.0158),(.091,.0166),
    (.103,.01715),(.118,.0182))
CRADLE=((- .006,.0167),(-.0033,.0198),(.0030,.02045),(.0130,.02138),(.0237,.0231),(.0317,.0242),
        (.0341,.02355),(.0357,.02226),(.03547,.01834),(.0335,.01686),(.0290,.01594),(.0145,.01353),
        (.0024,.01117),(-.0038,.01011),(-.0057,.01143))
LINER=((- .0048,.01125),(-.0034,.01136),(.0024,.01178),(.0148,.01409),(.0289,.01648),(.0332,.01742),
       (.0348,.0184),(.03503,.01765),(.0342,.01666),(.0310,.01526),(.0214,.01375),(.0100,.01156),
       (.0004,.00982),(-.00375,.00940),(-.00465,.00982))

def span(n,cyclic=True):
    return [(i,(i+1)%n) for i in range(n if cyclic else n-1)]

def S(t):
    t=max(0.,min(1.,float(t)));return t*t*(3.-2.*t)

def wave(a):
    return (.5+.5*cos(36*a))**1.27

def closed(plotted,rows=True,caps=False):
    # Input is a list of rows of sampled cross-sections. Profile rows are
    # periodic for a collar, nonperiodic for a lengthwise sweep or disk.
    R=len(plotted);N=len(plotted[0]);v=[tuple(q) for w in plotted for q in w];f=[];uv=[]
    for i,k in span(R,rows):
        for a,b in span(N):
            f.append((i*N+a,i*N+b,k*N+b,k*N+a))
            uv.append(((i/R,a/N),(i/R,(a+1)/N),((i+1)/R,(a+1)/N),((i+1)/R,a/N)))
    if caps:
        for i in (0,R-1):
            j=len(v);v.append(tuple(np.asarray(plotted[i]).mean(0)))
            for a,b in span(N):
                f.append((i*N+a,i*N+b,j))
                uv.append(((.5+.45*cos(2*pi*a/N),.5+.45*sin(2*pi*a/N)),(.5+.45*cos(2*pi*b/N),.5+.45*sin(2*pi*b/N)),(.5,.5)))
    return v,f,uv,[0]*len(f)

def plate():
    P=((- .00115,.003),(-.00112,.0265),(-.00155,.0301),(-.0026,.0323),
       (-.0051,.0329),(-.0097,.0304),(-.0139,.0276),(-.0176,.0232),
       (-.0194,.0191),(-.0191,.0122))
    A=[]
    for y,r in P:
        A.append([(r*cos(a)*(1.-.046*cos(4*a)),y,r*1.165*sin(a)*(1.-.026*cos(4*a)))
            for a in np.linspace(0.,2*pi,NZ,endpoint=False)])
    return closed(A,False,True)

def backing():
    p=((- .00031,.0236),(-.00031,.0275),(-.00050,.02991),(-.00176,.03085),
       (-.00296,.0309),(-.00365,.0298),(-.0036,.0228),(-.00298,.01983),(-.00067,.0203))
    A=[]
    for y,r in p:
        A.append([(r*cos(a)*(1.-.046*cos(4*a)),y,r*1.165*sin(a)*(1.-.026*cos(4*a)))
             for a in np.linspace(0.,2*pi,NZ,endpoint=False)])
    return closed(A)

def pivot_lathe(P,fn=None,n=NZ,solid=False):
    v=[]
    for x,r in P:
        q=[(x,CY+r*cos(a),CZ+r*sin(a)) if fn is None else fn(x,r,a) for a in np.linspace(0,2*pi,n,endpoint=False)]
        v.append(q)
    return closed(v,not solid,solid)

def cheek(s):
    def fn(x,r,a):
        n=S((r-.0072)/.0072)
        k=max(0.,cos(a))
        return s*x,CY+r*cos(a)+.01946*k**3*n,CZ+r*sin(a)*(.97+.11*n)
    p=((.0139,.00538),(.0227,.00538),(.0237,.00589),(.0253,.0067),(.02565,.0107),
       (.0249,.0134),(.02287,.01471),(.0185,.01499),(.0145,.01463),(.0134,.01255),
       (.01331,.00614))
    return pivot_lathe(p,fn)

def hub():
    return pivot_lathe(((-.0118,.00541),(.0118,.00541),(.01201,.00599),
           (.01205,.0081),(.0118,.01052),(.0098,.0122),(.0077,.0133),(-.0083,.0133),
           (-.0104,.01204),(-.0118,.01059),(-.012,.00702)))

def axle():
    return pivot_lathe(((-.0296,.00637),(-.02923,.00777),(-.02785,.00810),(-.02665,.00759),
       (-.02598,.00500),(-.02265,.00488),(.0267,.00485),(.03084,.00485),(.03336,.00605),
       (.0354,.00609),(.03657,.0055)),solid=True)

def lug():
    A=[]
    for y,r,z,shape in ((-.0536,.0051,.0099,1.07),(-.0549,.0089,.0104,.99),(-.0573,.01096,.0104,.83),
                         (-.0622,.01192,.0108,.75),(-.0677,.01213,.0112,.78),(-.0712,.0116,.0114,.81),
                         (-.0728,.00801,.0116,.80)):
        A.append([(r*cos(a),y,z+r*shape*sin(a)) for a in np.linspace(0.,2*pi,82,endpoint=False)])
    return closed(A,False,True)

def cradle(p,offset=0.):
    # Pair the outer and inner axial profiles at each height to close two
    # actual integral jaw edges. Angular mesh still contains a free mouth.
    n=111
    top=max(z for z,_ in p);bottom=min(z for z,_ in p)
    A=[[] for _ in p];R=len(p)
    for i,(z,r) in enumerate(p):
        edge=ANGLE+.055*S((z-.022)/.012)-.070*S((.005-z)/.012)+offset
        for a in np.linspace(-pi/2+edge,1.5*pi-edge,n):
            A[i].append((r*cos(a),SY+r*sin(a),z))
    v=[q for a in A for q in a];f=[];uv=[]
    for i,k in span(R):
        for j,l in span(n,False):
            f.append((i*n+j,i*n+l,k*n+l,k*n+j))
            uv.append(((i/R,j/(n-1)),(i/R,l/(n-1)),((i+1)/R,l/(n-1)),((i+1)/R,j/(n-1))))
    # Use deterministic robust ear clipping of a simple planar-ish meridional
    # profile. Jaw vertex rays are almost coplanar and ordered by (z,r).
    Q=[(z,r) for z,r in p]
    def ac(a,b,c):
        b1=np.subtract(b,a);c1=np.subtract(c,a);return float(b1[0]*c1[1]-b1[1]*c1[0])
    area=sum(Q[j][0]*Q[k][1]-Q[k][0]*Q[j][1] for j,k in span(R))
    step=1. if area>0 else -1.
    u=list(range(R));ts=[]
    while len(u)>3:
        for j,i in enumerate(u):
            a,b,c=u[j-1],i,u[(j+1)%len(u)]
            if step*ac(Q[a],Q[b],Q[c])<1.e-11:continue
            if any(min(step*ac(Q[m],Q[l],Q[k]) for m,l in ((a,b),(b,c),(c,a)))>=-1.e-13 for k in u if k not in (a,b,c)):continue
            u.pop(j);ts.append((a,b,c));break
        else:raise ValueError("could not close true rounded split jaw end")
    ts.append(tuple(u))
    for j in (0,n-1):
        for t in ts:
            f.append(tuple(i*n+j for i in t))
            uv.append(tuple((.1+(p[i][0]-bottom)/(top-bottom)*.8,.1+(p[i][1]-.008)/.022) for i in t))
    return v,f,uv,[0]*len(f)

def fixed_ring():
    p=((.0229,.00769),(.02276,.01187),(.02368,.01304),(.0251,.01442),(.02624,.01455),
       (.0273,.01387),(.0274,.01328),(.0274,.01032),(.0274,.00842),(.02602,.00770))
    def k(x,r,a):
        g=S((x-.0265)/.00083)*S((r-.00817)/.00202)*S((.0141-r)/.0013)
        return x+.00134*g*wave(a),CY+r*cos(a),CZ+r*sin(a)
    return pivot_lathe(p,k,288)

def rotor():
    p=((.02788,.00877),(.02778,.01034),(.02778,.01314),(.02786,.01395),
       (.02876,.01435),(.0300,.01399),(.03168,.01232),(.03263,.01127),
       (.03266,.00620),(.0316,.00571),(.02877,.00642),(.02794,.00759))
    def k(x,r,a):
        g=(1.-S((x-.02786)/.00135))*S((r-.00817)/.00202)*S((.0141-r)/.0013)
        return x+.00134*g*wave(a),CY+r*cos(a),CZ+r*sin(a)
    return pivot_lathe(p,k,288)

def wheel():
    p=((.03122,.00483),(.0313,.00971),(.0318,.01351),(.0337,.01671),(.0361,.01887),
       (.0396,.01911),(.04186,.01843),(.04356,.01738),(.04418,.01466),(.04423,.01196),
       (.04361,.01006),(.04325,.00928),(.04275,.00614))
    def f(x,r,a):
        m=.00095*max(0.,cos(26*a+.10))**2.3*S((r-.01588)/.0027)*S((x-.0329)/.0031)*S((.04418-x)/.0032)
        return x,CY+(r+m)*cos(a),CZ+(r+m)*sin(a)
    return pivot_lathe(p,f,156,True)

def inlay():
    return pivot_lathe(((.04255,.00607),(.04309,.00897),(.04364,.00922),(.04446,.00916),
       (.0449,.00884),(.0452,.00725),(.04523,.00443)),n=96,solid=True)

def nozzle():
    A=[]
    for z,r in TAP:
        A.append([(r*cos(a),SY+r*sin(a),z) for a in np.linspace(0.,2*pi,96,endpoint=False)])
    return closed(A,False,True)

def demo_head(face=False):
    P=((-.008,.0291),(-.0067,.0357),(-.0038,.0401),(.0006,.0411),(.0038,.03983),
       (.006,.0351),(.0087,.0212),(.0097,.0061)) if not face else (
       (-.0099,.0105),(-.00965,.0311),(-.00906,.0360),(-.00797,.03715),(-.00644,.03684),(-.00562,.0348),(-.0051,.0277))
    A=[]
    for y,r in P:
        A.append([(r*cos(a)*.915,SY+y-.013,.154+r*sin(a)*1.077) for a in np.linspace(0.,2*pi,112,endpoint=False)])
    return closed(A,False,True)

def hose():
    points=np.array(((0.,SY,-.047),(0.,SY,-.099),(.022,SY-.016,-.164),(.048,SY+.012,-.239)))
    A=[]
    for t in np.linspace(0.,1.,132):
        u=1.-t;p=u**3*points[0]+3*u*u*t*points[1]+3*u*t*t*points[2]+t**3*points[3]
        T=3*u*u*(points[1]-points[0])+6*u*t*(points[2]-points[1])+3*t*t*(points[3]-points[2]);T/=np.linalg.norm(T)
        X=np.cross((0.,1.,0.),T);X/=np.linalg.norm(X);B=np.cross(T,X)
        r=.00613+.00046*cos(t*2*pi*62)
        A.append([tuple(p+r*(X*cos(a)+B*sin(a))) for a in np.linspace(0,2*pi,60,endpoint=False)])
    return closed(A,False,True)

def parts():
    return [(ID+" almond wall escutcheon",plate(),("honey",)),
            (ID+" concealed shadow back seal",backing(),("seal",)),
            (ID+" left fixed clevis cheek bore",cheek(-1.),("bronze",)),
            (ID+" right fixed clevis cheek bore",cheek(1.),("bronze",)),
            (ID+" independent tilting hub sleeve",hub(),("bronze",)),
            (ID+" real transverse pivot pin",axle(),("bronze",)),
            (ID+" tapered cradle rear yoke",lug(),("honey",)),
            (ID+" tapered C jaw hose pass",cradle(CRADLE),("honey",)),
            (ID+" dark olive contoured socket liner",cradle(LINER,.038),("seal",)),
            (ID+" stationary thirty six detent ring",fixed_ring(),("bronze",)),
            (ID+" travelling index rotor ring",rotor(),("bronze",)),
            (ID+" ribbed walnut turning wheel",wheel(),("walnut",)),
            (ID+" baked clay circular face insert",inlay(),("insert",))]

def demonstration():
    return [("Staging only generic hand shower handle",nozzle(),("temp",)),
            ("Staging only rounded handset head",demo_head(),("temp",)),
            ("Staging only frosted rose front",demo_head(True),("temp_d",)),
            ("Staging only flexible hanging hose",hose(),("temp_h",))]

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.34
    M[k]=t;return t

def materials(out):
    shade("honey","warm sand champagne coating",(.426,.269,.149),.391,.71)
    shade("bronze","dark pewter and copper functional details",(.224,.146,.095),.49,.67)
    shade("seal","dark thyme resilient contour",(.108,.165,.111),.69,.01)
    shade("walnut","molded walnut ribbed hard knob",(.185,.083,.052),.645,.01)
    shade("insert","baked persimmon clay marker",(.419,.175,.106),.58,.02)
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1280,dtype=np.float32)[None,:];v=u.T
    a=.427+.043*np.sin(2*pi*(5.1*u+423*v))+.023*np.cos(2*pi*(9.0*u+285*v))
    b=.676+.049*np.sin(2*pi*(214*u+320*v))*np.cos(2*pi*(228*u-256*v))+.024*np.sin(2*pi*(346*u-354*v))
    g=image_from_values(ID+" satin copper directional roughness",a,T/"bronze-warm-brush.png","Non-Color")
    k=image_from_values(ID+" subdued grip roughness",b,T/"walnut-and-thyme-matte.png","Non-Color")
    for q in M:
        a=M[q].node_tree
        n=a.nodes.new("ShaderNodeTexImage");n.image=g if q in ("honey","bronze") else k
        a.links.new(n.outputs["Color"],a.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,keys):
    v,f,uv,K=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Satin pivot axis and molded lip profile")
    for k in keys:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,q in zip(p.loop_indices,uv[j]):L.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def raw(g,W=None):
    v,f,_,_0=g
    if W is not None:v=[W@Vector(q) for q in v]
    return BVHTree.FromPolygons(v,f)

def pitch(angle,shift=0.):
    return Matrix.Translation((shift,CY,CZ))@Matrix.Rotation(angle*pi/180.,4,"X")@Matrix.Translation((0.,-CY,-CZ))

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update();sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=13:raise ValueError("missing independent bracket geometry or temporary hose was exported")
    vertices=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError("closed solid component invalid "+n)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        determined=0 if any(a in n for a in ("shadow","clevis","sleeve","detent","rotor")) else 2
        if chi!=determined or not o.data.uv_layers.active:raise ValueError(f"bore, free-opening contour, or UV invalid {n,chi,determined}")
        vertices+=len(b.verts);b.free()
    V=np.array([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(V,axis=0)*1e3
    if not (74.<dm[0]<80. and 98.<dm[1]<108. and 68.<dm[2]<80. and -.00034<V[:,1].max()<-.00028):
        raise ValueError(f"unexpected wall bracket nominal dimensions {dm}")
    Q=lambda s:next(o for n,o in O.items() if s in n)
    b=tree(Q("escutcheon"));g=tree(Q("shadow"))
    l=tree(Q("left fixed"));r=tree(Q("right fixed"));H=tree(Q("hub sleeve"))
    P=tree(Q("pivot pin"));J=tree(Q("rear yoke"));C=tree(Q("C jaw"));L=tree(Q("socket liner"))
    F=tree(Q("detent ring"));G=tree(Q("rotor ring"));W=tree(Q("turning wheel"));I=tree(Q("face insert"))
    if not all(x.overlap(y) for x,y in ((b,g),(b,l),(b,r),(J,H),(J,C),(C,L),(F,r),(G,W),(W,I))):
        raise ValueError(f"expected nested independent assembly interfaces absent: {[bool(x.overlap(y)) for x,y in ((b,g),(b,l),(b,r),(J,H),(J,C),(C,L),(F,r),(G,W),(W,I))]}")
    if any(P.overlap(o) for o in (l,r,H)) or F.overlap(G):
        raise ValueError("pivot pin must have modeled running clearance; indexed faces must not strike")
    fixed=(b,g,l,r)
    moving=[Q("hub sleeve"),Q("rear yoke"),Q("C jaw"),Q("socket liner")]
    rotor_name=Q("rotor ring")
    for step in STEPS:
        T=pitch(step)
        if any(tree(o,T@o.matrix_world).overlap(a) for o in moving for a in fixed):
            raise ValueError(f"the angular bracket collides with housing before the digitized pose {step}")
        t=pitch(step,.00365);B=tree(rotor_name,t@rotor_name.matrix_world)
        if B.overlap(F) or B.overlap(r):raise ValueError("released dial has no clear travel")
    for angle in SWEEP:
        t=pitch(angle);G0=tree(rotor_name,t@rotor_name.matrix_world)
        if G0.overlap(F) or G0.overlap(r):raise ValueError("locked pair only fits on the correct indexed tilt gaps")
    wall=0
    for a in np.linspace(0.,2*pi,36,endpoint=False):
        rr=.025
        x=rr*cos(a)*(1.-.046*cos(4*a));z=rr*1.165*sin(a)*(1.-.026*cos(4*a))
        q=g.ray_cast((x,.0011,z),(0.,-1.,0.),.008)[0]
        if q is None or not -.00034<q[1]<-.00028:raise ValueError("wall backing ring not co-planar")
        wall+=1
    ramps=[]
    for i in range(36):
        u=i*2*pi/36
        p=[]
        for a in (u,u+pi/36):
            r=.01083;y=CY+r*cos(a);z=CZ+r*sin(a)
            x=F.ray_cast((.043,y,z),(-1,0,0),.026)[0]
            q=G.ray_cast((.0259,y,z),(1,0,0),.009)[0]
            if x is None or q is None or not .00027<q[0]-x[0]<.00060:
                raise ValueError(f"the reflected notches do not leave an actual indexed slot {i,a,x,q}")
            p.append(x[0])
        d=p[0]-p[1]
        if not .00122<d<.00142:raise ValueError("decorative flat ring substituted for true axial teeth")
        ramps.append(d*1e3)
    open0=0;front=0;gaps=[]
    for x in (-.0062,-.0034,0.,.0034,.0062):
        for y in (-.0055,-.0028,0.,.0028,.0055):
            if any(a.ray_cast((x,SY+y,-.036),(0.,0.,1.),.083)[0] is not None for a in (C,L)):
                raise ValueError("tapered dock passage blocked")
            open0+=1
    for z in (-.001,.004,.013,.025,.0305):
        for x in (-.0045,-.0019,0.,.0019,.0045):
            if any(a.ray_cast((x,SY-.034,z),(0.,1.,0.),.030)[0] is not None for a in (C,L)):
                raise ValueError("front slot isn't a true side opening at hose entry")
            front+=1
    for dx in (0.,.016,.035,.055):
        D=raw(nozzle(),Matrix.Translation((0.,0.,dx)))
        if C.overlap(D) or L.overlap(D):raise ValueError(f"a demo handset taper intersects sculpture in the lift path {dx}")
    D=raw(nozzle())
    for z in (-.0030,.004,.013,.023,.031):
        for a in np.linspace(-.63*pi,.77*pi,15):
            if sin(a)<-.498:continue
            y=cos(a);u=sin(a);d=(y,u,0.);O0=(0.,SY,z)
            q=L.ray_cast(O0,d,.025)[0];p=D.ray_cast(O0,d,.025)[0]
            if q is None or p is None:raise ValueError("nominal taper face or genuine liner wall incomplete")
            v=(q[0]-p[0])*y+(q[1]-p[1])*u
            if not .00009<v<.0066:raise ValueError(f"unbelievable demonstration handset taper fit {z,a,v}")
            gaps.append(v*1e3)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            a,b,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("invalid hardware GLB")
            d=json.loads(f.read(l))
        imgs=d.get("images",[])
        if len(imgs)!=2 or any("bufferView" not in im for im in imgs):raise ValueError("portable two finish maps absent")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),closed_components=len(O),welded_vertices=vertices,
        real_open_dock_core_rays=open0,true_front_hose_slot_rays=front,noninterfering_digital_unlocked_tilts=len(STEPS),
        indexed_digital_locked_preview_positions=len(SWEEP),real_two_sided_index_teeth=len(ramps),wall_backing_plane_witnesses=wall,
        actual_axial_index_relief_mm=[round(min(ramps),4),round(max(ramps),4)],virtual_handset_insertion_checked=4,
        nominal_handle_clearance_ray_count=len(gaps),digital_hose_seat_gap_mm=[round(min(gaps),4),round(max(gaps),4)],
        no_real_wall_or_load_or_water_validation=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Standalone original indexed tilting holder for the end of a handheld shower handle/hose. Geometric scene demonstration only; no integrated valve, spray pressure, locking strength or real drywall attachment claims."
    O[0]["reference"]="hansgrohe Porter Vario and Moen 155694/CLA701 manufacturer photographs for typology only. Original C jaw, clutch ring, lining, housing and finishes."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def cube(n,p,d,m,b=0.):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=p);o=bpy.context.object;o.name="Staging-only "+n;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);o.hide_select=True
    if b:
        q=o.modifiers.new("Quiet glaze bevel","BEVEL");q.width=b;q.segments=3
    return o

def stage():
    shade("temp","staging only generic shower brushed pewter",(.232,.204,.173),.50,.51)
    shade("temp_d","staging only pale ginger plate",(.246,.167,.120),.59,.04)
    shade("temp_h","staging only rain hose dusk",(.085,.086,.071),.65,.19)
    for p in demonstration():mesh(*p)
    m=shade("temp wall","staging only cooked stone grout",(.133,.111,.089),.92,.0)
    cube("dry wall behind the cradle",(0.,.011,.011),(.80,.022,.71),m)
    ts=[shade("plate"+str(j),"staging only warm clay tile",a,.64+j*.021,.0)
        for j,a in enumerate(((.281,.234,.188),(.247,.201,.159),(.207,.177,.141),(.266,.208,.170)))]
    for j in range(-4,5):
        for k in range(-5,6):
            cube("tiles at wall",(k*.073+.034*(j%2),.003,j*.089+.034),(.0718,.006,.0878),ts[(j+3*k+j*k)%4],.00055)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    q=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.089,.071,.059,1.);q.inputs["Roughness"].default_value=.923
    q.inputs["Specular IOR Level"].default_value=.206
    floor.location.z=-.053
    if view=="fitted":
        floor.location.z=-.303;stage()
    elif view=="detent":
        # Pure illustrative offset to see both complementary wave faces.
        for k,o in O.items():
            if "rotor ring" in k:o.location+=Vector((.026,-.013,.019))
            elif "turning wheel" in k or "face insert" in k:o.location+=Vector((.039,-.016,.045))
    else:
        m=shade("hero wall","staging only burnt taupe background",(.109,.082,.069),.953,.0)
        cube("portrait backdrop",(0.,.019,0.),(.38,.038,.36),m)
    V={"hero":((.160,-.225,.150),(.004,-.049,.003),.155,.85),
       "detent":((.151,-.229,.110),(.025,-.057,.021),.170,.80),
       "fitted":((.237,-.380,.163),(.003,-.058,.064),.315,.92)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.55,"detent":-1.77,"fitted":-1.66}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.15;w.inputs["Color"].default_value=(.237,.207,.175,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.125,-.176,.173);o.data.energy=15.1 if view!="fitted" else 24.3
            o.data.size=.152;o.data.size_y=.091;o.data.color=(1.,.916,.833)
        elif o.location.y>0:
            o.location=(.154,-.091,.167);o.data.energy=10.9 if view!="fitted" else 16.7
            o.data.size=.114;o.data.size_y=.053;o.data.color=(.891,.944,1.)
        else:
            o.location=(.135,-.165,.072);o.data.energy=4.6
            o.data.size=.111;o.data.size_y=.065
        orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detent","fitted"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
