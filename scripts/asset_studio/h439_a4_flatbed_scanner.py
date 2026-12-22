"""H439 / Cedarleaf: A4 flatbed desktop document scanner.
Original layout with a hinged soft mat, a clear platen and an independently sliding carriage.
https://epson.com/For-Home/Scanners/Photo-Scanners/Epson-Perfection-V39-II-Color-Photo-and-Document-Flatbed-Scanner/p/B11B268201
https://www.usa.canon.com/support/p/canoscan-lide-400
No electronics, scanning software, optical specifications or image fidelity are promised.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|closed|use|detail [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ID="H439"
BASE="01 Slate-teal lower transparent platen housing"
GLASS="02 Recessed full A4 optical platen"
LID="03 Oat-fiber gently chamfered cover"
LINER="04 Pale floating underside document mat"
ARM=("05 Left stationary hinge barrel","06 Right stationary hinge barrel")
TABS=("07 Left moving hinge leaf","08 Right moving hinge leaf")
PIN=("09 Left through hinge pin","10 Right through hinge pin")
RODS=("11 Left scan rail","12 Right scan rail")
SLEEVE=("13 Left carriage guide sleeve","14 Right carriage guide sleeve")
HEAD="15 Attached traversing scan carriage"
STRIP="16 Narrow optical scan strip"
FLOOR="17 Floating charcoal cavity floor"
BUTTONS=("18 Warm Scan front key","19 Warm PDF front key","20 Neutral status bar")
FOOT=("21 Front soft lower runner","22 Rear soft lower runner")
MIST="Muted cloudy blue-teal powder coat"
WARM="Unbleached flax fabric molded cover"
OAT="Pale warm gray padded document mat"
CLEAR="Mild cool smoke platen glass"
BRASS="Pale satin metal rails and bearings"
CARR="Warm dark scanner carriage polymer"
BACK="Soft dark charcoal floor and feet"
SAND="Warm clay front key caps"
OPTIC="Pale olive glass scanner strip"
HA=(0.,166.4,36.55)
XS=(-100.72,100.72)
RXS=(-108.0,108.0)
RAIL_Z=17.75
PARK=144.0
SWEEP=-299.0
Z_GLASS=30.84
CENTER_Y=-5.3
N=17
MOVE=(HEAD,STRIP,*SLEEVE)
SWING=(LID,LINER,*TABS)
MORPH="Traverse document plane"

class Shape:
    def __init__(self,uv="auto"):
        self.P=[];self.F=[];self.U=[];self.D={};self.uv=uv
    def idx(self,p):
        q=tuple(round(float(v),7) for v in p)
        if q not in self.D:self.D[q]=len(self.P);self.P.append(q)
        return self.D[q]
    def face(self,A):
        self.F.append(tuple(self.idx(v) for v in A))
        if self.uv=="page":self.U.extend((.5+p[0]/210.5,.5+(p[1]-CENTER_Y)/297.5) for p in A)
        else:self.U.extend((.5+p[0]/260.,.5+p[1]/366.) for p in A)
    def bridge(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A);self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def cap(self,A):
        p=np.mean(A,axis=0)
        for i in range(len(A)):self.face((p,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def rr(w,d,r,x=0.,y=0.,n=N):
    Q=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,n)
        Q.extend(np.c_[x+sx*(w/2-r)+r*np.cos(t),y+sy*(d/2-r)+r*np.sin(t)])
    return np.asarray(Q)

def stacks(spec):
    R=[]
    for w,d,r,z,x,y in spec:
        p=rr(w,d,r,x,y);R.append(np.c_[p,np.full(len(p),z)])
    return np.asarray(R)

def body():
    return stacks(((239.3,343.6,15.9,2.53,0.,2.12),(248.4,351.9,19.43,3.92,0.,2.12),
     (253.9,357.6,22.07,7.00,0.,2.12),(255.1,358.8,22.79,12.04,0.,2.12),
     (255.1,358.8,22.79,23.70,0.,2.12),(254.3,357.4,22.03,28.36,0.,2.12),
     (251.4,354.5,20.77,30.89,0.,2.12),(247.50,350.4,19.1,31.43,0.,2.12),
     (217.88,301.94,4.23,31.43,0.,CENTER_Y),(217.32,301.42,4.01,30.69,0.,CENTER_Y),
     (217.32,301.42,4.01,29.96,0.,CENTER_Y),(220.2,304.70,5.03,28.79,0.,CENTER_Y),
     (220.2,304.70,5.03,26.92,0.,CENTER_Y),(226.28,337.91,7.2,24.87,0.,CENTER_Y),
     (226.28,337.91,7.2,8.50,0.,CENTER_Y),(224.22,335.81,6.26,6.06,0.,CENTER_Y)))

def glass():
    return stacks(((219.43,303.48,4.26,27.93,0.,CENTER_Y),(220.45,304.38,4.63,28.31,0.,CENTER_Y),
      (220.45,304.38,4.63,30.59,0.,CENTER_Y),(219.56,303.58,4.30,Z_GLASS,0.,CENTER_Y)))

def lid():
    return stacks(((242.88,338.70,18.95,32.28,0.,-3.68),(248.64,344.04,20.8,33.25,0.,-3.65),
       (251.73,347.58,22.31,35.54,0.,-3.41),(251.73,347.58,22.31,39.63,0.,-3.41),
       (249.16,345.33,21.22,41.95,0.,-3.24),(245.22,340.94,19.55,42.76,0.,-3.19),
       (238.78,335.22,18.56,43.16,0.,-3.20)))

def liner():
    return stacks(((212.50,298.19,6.53,31.20,0.,CENTER_Y),(214.6,300.29,7.33,31.57,0.,CENTER_Y),
       (215.2,300.89,7.63,32.48,0.,CENTER_Y),(214.66,300.41,7.33,33.03,0.,CENTER_Y),
       (211.96,297.69,6.15,33.51,0.,CENTER_Y)))

def cylinder_X(spec,xc):
    T=np.arange(92)*math.tau/92.
    return np.asarray([np.c_[np.full(len(T),xc+x),HA[1]+r*np.cos(T),HA[2]+r*np.sin(T)] for r,x in spec])

def cylinder_Y(spec,x0,z0):
    T=np.arange(80)*math.tau/80.
    return np.asarray([np.c_[x0+r*np.cos(T),np.full(len(T),y),z0+r*np.sin(T)] for r,y in spec])

def hinge_stationary(x0,s):
    # Signed assembly: fixed and mobile leaves use contiguous, non-overlapping axial spans.
    return cylinder_X(((7.44,s*-13.71),(7.95,s*-13.12),(8.25,s*-12.51),(8.25,s*-4.62),
       (7.89,s*-4.05),(7.47,s*-3.54),(5.28,s*-3.54),(5.12,s*-4.20),(5.12,s*-13.15),(5.28,s*-13.71)),x0)

def hinge_moving(x0,s):
    return cylinder_X(((7.38,s*-2.69),(7.91,s*-2.04),(8.23,s*-1.24),(8.23,s*10.21),
       (7.89,s*10.95),(7.42,s*11.61),(5.30,s*11.61),(5.12,s*10.93),(5.12,s*-2.03),(5.30,s*-2.69)),x0)

def shaft(x0,s):
    return cylinder_X(((4.53,s*-14.36),(4.72,s*-14.01),(4.89,s*-13.54),(4.89,s*11.49),
       (4.72,s*12.06),(4.49,s*12.48)),x0)

def rail(x):
    return cylinder_Y(((1.84,-171.53),(2.09,-171.12),(2.23,-170.40),(2.23,161.68),
       (2.09,162.27),(1.84,162.64)),x,RAIL_Z)

def sleeves(x):
    return cylinder_Y(((4.21,PARK-13.45),(4.58,PARK-13.08),(4.92,PARK-12.42),(4.92,PARK+12.37),
         (4.60,PARK+13.14),(4.20,PARK+13.52),(2.65,PARK+13.52),(2.46,PARK+13.11),
         (2.46,PARK-13.04),(2.65,PARK-13.45)),x,RAIL_Z)

def carrier():
    return stacks(((210.13,26.80,4.04,14.85,0.,PARK),(213.58,30.38,4.91,15.29,0.,PARK),
      (216.11,32.33,5.75,16.64,0.,PARK),(216.11,32.33,5.75,20.61,0.,PARK),
      (213.44,30.10,4.98,22.34,0.,PARK),(210.76,26.81,4.21,23.03,0.,PARK)))

def optic():
    return stacks(((207.10,7.44,2.65,22.02,0.,PARK+.48),(208.50,8.65,2.88,22.50,0.,PARK+.48),
      (208.50,8.65,2.88,24.24,0.,PARK+.48),(206.78,7.1,2.51,24.69,0.,PARK+.48)))

def cavity():
    return stacks(((219.2,303.8,6.43,5.42,0.,CENTER_Y),(223.64,308.17,7.31,5.82,0.,CENTER_Y),
        (223.64,308.17,7.31,7.38,0.,CENTER_Y),(220.69,305.62,6.63,7.86,0.,CENTER_Y)))

def button(i):
    x=(54.5,82.7,107.1)[i];y=-167.38;w=(21.85,22.07,14.7)[i];h=(9.03,9.03,4.6)[i]
    return stacks(((w-.57,h-.52,min(4.0,h*.38),30.32,x,y),(w,h,min(4.0,h*.44),30.85,x,y),
       (w,h,min(4.0,h*.44),31.67,x,y),(w-.79,h-.79,min(3.66,h*.38),32.21,x,y)))

def foot(y):
    return stacks(((181.4,13.7,5.91,0.,0.,y),(189.1,15.08,6.54,.39,0.,y),
       (190.82,16.57,7.01,1.03,0.,y),(190.82,16.57,7.01,3.31,0.,y),
       (183.18,14.36,6.19,4.01,0.,y)))

def sweep(A,ring=False,uv="auto"):
    p=Shape(uv)
    for a,b in zip(A[:-1],A[1:]):p.bridge(a,b)
    if ring:p.bridge(A[-1],A[0])
    else:p.cap(A[0]);p.cap(A[-1])
    return p.done()

def surface(out):
    rng=np.random.default_rng(43925);n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    a=lattice(rng,35);b=lattice(rng,165);f=lattice(rng,671)
    C=(1.+.023*a+.024*b+.030*f)[...,None]*np.array([.280,.357,.372],np.float32)
    M=material(out,MIST,C,.556+.028*a+.037*f,.0028*b+.0043*f,256.)
    p=lattice(rng,62);g=lattice(rng,286);f1=lattice(rng,699)
    weave=np.sin(math.tau*(287*u+.24*p))*np.sin(math.tau*(268*v+.22*g))
    B=(1.+.067*weave+.027*p+.021*g+.033*f1)[...,None]*np.array([.637,.552,.418],np.float32)
    W=material(out,WARM,B,.701+.040*weave+.017*p+.022*f1,.0101*weave+.0024*g+.0020*f1,251.)
    return M,W

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source geometry "+n)
    q.materials.append(m);q.uv_layers.new(name="Cedarleaf physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    if n in MOVE:
        o.shape_key_add(name="Basis");k=o.shape_key_add(name=MORPH)
        for a in k.data:a.co.y+=SWEEP*.001
        k.value=0.
    return o

def assemble(out):
    M,W=surface(out)
    I=solid(OAT,(.716,.670,.564),.807);B=solid(BRASS,(.528,.486,.398),.371,.72)
    C=solid(CARR,(.130,.187,.179),.61);D=solid(BACK,(.108,.124,.117),.746)
    S=solid(SAND,(.597,.426,.311),.607);O=solid(OPTIC,(.498,.575,.455),.29)
    G=solid(CLEAR,(.909,.975,.954),.10)
    q=G.node_tree.nodes["Principled BSDF"].inputs
    q["Transmission Weight"].default_value=.969;q["IOR"].default_value=1.46
    mesh(BASE,sweep(body()),M,True);mesh(GLASS,sweep(glass()),G)
    mesh(LID,sweep(lid()),W,True);mesh(LINER,sweep(liner()),I,True)
    for x,s,na,nb,p in zip(XS,(-1.,1.),ARM,TABS,PIN):
        mesh(na,sweep(hinge_stationary(x,s),True),B,True)
        mesh(nb,sweep(hinge_moving(x,s),True),B,True);mesh(p,sweep(shaft(x,s)),B,True)
    for x,n,m in zip(RXS,RODS,SLEEVE):
        mesh(n,sweep(rail(x)),B,True);mesh(m,sweep(sleeves(x),True),B)
    mesh(HEAD,sweep(carrier()),C);mesh(STRIP,sweep(optic()),O)
    mesh(FLOOR,sweep(cavity()),D)
    for i,n in enumerate(BUTTONS):mesh(n,sweep(button(i)),S if i<2 else O)
    for n,y in zip(FOOT,(-128.7,124.3)):mesh(n,sweep(foot(y)),D,True)

def expected():
    return {BASE:MIST,GLASS:CLEAR,LID:WARM,LINER:OAT,
      **{n:BRASS for n in (*ARM,*TABS,*PIN,*RODS,*SLEEVE)},HEAD:CARR,STRIP:OPTIC,FLOOR:BACK,
      BUTTONS[0]:SAND,BUTTONS[1]:SAND,BUTTONS[2]:OPTIC,**{n:BACK for n in FOOT}}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,m,fmt):
    Q=[s.material for s in o.material_slots]
    if len(Q)!=1 or Q[0] is None or Q[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Wrong actual UV or material "+o.name)
    if fmt=="blend" and m in (MIST,WARM):
        X=[p.image for p in Q[0].node_tree.nodes if p.type=="TEX_IMAGE" and p.image]
        if len(X)<3 or not all(j.packed_file and min(j.size)>=2048 for j in X):raise ValueError("Missing packed preview maps")
    if m==CLEAR:
        q=Q[0].node_tree.nodes.get("Principled BSDF")
        if q is None or q.inputs["Transmission Weight"].default_value<.81:raise ValueError("Platen is opaque in actual archive")
    g=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=g.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);g.to_mesh_clear()
    if fmt=="glb" and any(not r.is_manifold for r in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    a=sum(not r.is_manifold or not r.is_contiguous for r in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if a or n or v<=0:raise ValueError("Actual solid invalid "+str((o.name,a,n,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def hit(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def translate(sc,value):
    for n in MOVE:
        o=sc.objects[n]
        k=o.data.shape_keys
        if k is None or k.key_blocks.get(MORPH) is None:raise ValueError("Actual carriage travel missing in archive")
        k.key_blocks[MORPH].value=value
    bpy.context.view_layer.update()

def cover(angle):
    H=Vector(HA)*.001
    return Matrix.Translation(H)@Matrix.Rotation(math.radians(-angle),4,"X")@Matrix.Translation(-H)

def turned(o,ang):
    b=bmesh.new();b.from_mesh(o.data);b.transform(cover(ang)@o.matrix_world)
    T=BVHTree.FromBMesh(b);b.free()
    return T

def trial(M):
    P,T=M[GLASS];K=M[BASE][1]
    probes=[];S=[]
    for x in np.linspace(-104.7,104.7,15):
        for y in np.linspace(CENTER_Y-148.31,CENTER_Y+148.31,17):
            a=hit(T,(x,y,36.),(0.,0.,-1.),12.)
            b=hit(T,(x,y,25.),(0.,0.,1.),12.)
            if a is None or b is None or abs(a[2]-Z_GLASS)>.021 or not 2.88<a[2]-b[2]<2.94:
                raise ValueError("Actual A4 platen is not continuous flat glass")
            if hit(K,(x,y,33.),(0.,0.,-1.),3.11) is not None:
                raise ValueError("Actual lens aperture intrudes into the A4 window")
            probes.append(a[2]-b[2])
    for x in (-97.,0.,97.):
        u=hit(M[LINER][1],(x,-87.,29.8),(0,0,1),6.)
        if u is None or not .33<u[2]-Z_GLASS<.39:raise ValueError("Closed pad is too high or compresses through the glass")
        S.append(u[2]-Z_GLASS)
    return probes,S

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    E=expected();O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(E)!=set(O):raise ValueError("The archive has an incorrect scanner assembly")
    def get(n):return inspect(O[n],E[n],fmt)
    M={n:get(n) for n in O}
    b,s=trial(M)
    for a,q in ((BASE,GLASS),(LID,LINER),(BASE,FLOOR),(HEAD,STRIP),
       *((n,BASE) for n in ARM),*((n,LID) for n in TABS),
       *((n,HEAD) for n in SLEEVE),*((n,BASE) for n in FOOT)):
        if not M[a][1].overlap(M[q][1]):raise ValueError("Unseated assembly "+str((a,q)))
    for x,n,k,p in zip(XS,ARM,TABS,PIN):
        H=M[p][1]
        if M[n][1].overlap(H) or M[k][1].overlap(H):raise ValueError("Closed hinge binds on axle")
        gap=np.min(np.linalg.norm((M[k][0]-HA)[:,1:],axis=1))-np.max(np.linalg.norm((M[p][0]-HA)[:,1:],axis=1))
        if not .205<gap<.265:raise ValueError("Actual hinge clearance lost")
    for a in (12.,31.,53.,68.):
        for n in TABS:
            T=turned(O[n],a)
            if any(T.overlap(M[p][1]) for p in PIN):raise ValueError("The lid hinge binds in motion")
        for n in (LID,LINER):
            T=turned(O[n],a)
            if T.overlap(M[GLASS][1]):raise ValueError("The rotating cover pinches through glass")
    go=[];scan=[]
    for t in np.linspace(0.,1.,9):
        translate(sc,float(t))
        A,T=get(HEAD);V,S=get(STRIP)
        scan.append(float(V[:,1].mean()))
        if abs(A[:,1].mean()-(PARK+t*SWEEP))>.037 or S.overlap(M[GLASS][1]) or T.overlap(M[BASE][1]):
            raise ValueError("Actual carriage motion is shorter, blocked or goes through glass")
        for x,n,q in zip(RXS,SLEEVE,RODS):
            I,J=get(n)
            if not J.overlap(T) or J.overlap(M[q][1]):
                raise ValueError("Guide slips or binds in its actual rail")
            g=np.min(np.hypot(I[:,0]-x,I[:,2]-RAIL_Z))-np.max(np.hypot(M[q][0][:,0]-x,M[q][0][:,2]-RAIL_Z))
            if not .21<g<.25:raise ValueError("Guide radial clearance changed")
            go.append(float(g))
    translate(sc,0.)
    if not (min(scan)<CENTER_Y-148.5 and max(scan)>CENTER_Y+148.5):
        raise ValueError("Actual carriage cannot span both sides of full A4 length")
    R=dict(status="passed",format=fmt,parts=len(M),a4_flat_area_probes=len(b),glass_mm=[min(b),max(b)],
      closed_document_throat_mm=s,actual_carriage_travel_mm=-SWEEP,scanning_center_y_mm=[min(scan),max(scan)],
      guide_radial_mm=[min(go),max(go)],scope="Geometry only, no electronic or scan result verification.")
    with (out/("h439-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(R,f,indent=2)
    print(json.dumps(R),flush=True)

def page(out):
    a=solid("Photo only archival paper with faint reverse showthrough",(.727,.679,.571),.891)
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    h=.016*np.cos(u*1415.+v*1914.)+.019*np.sin(u*814.+v*549.)
    C=(1.+h)[...,None]*np.array([.767,.707,.616],np.float32)
    # Photo material portrays faint reversed content seen through the back, not face-up loading.
    p=np.zeros((n,n),np.float32)
    for j in range(13):
        z=.201+j*.0407
        g=np.clip((.00178-abs(v-z))*450,0,1)
        e=(u>.22)&(u<.762-.025*(j%4))&(np.sin(u*413.+j*.85)+.64*np.sin(u*118.+j*.42)>.05)
        p=np.maximum(p,g*e)
    thumb=(((u-.26)**2/.077**2+(v-.822)**2/.086**2)<1)
    p=np.maximum(p,thumb*.29)
    C=C*(1.-.084*p[...,None])+p[...,None]*np.array([.035,.044,.046],np.float32)
    Q=a.node_tree;I=Q.nodes.new("ShaderNodeTexImage")
    I.image=save_image("Photo only A4 original reverse face",C,False,output=out,pack=True)
    I.extension="EXTEND";Q.links.new(I.outputs["Color"],Q.nodes["Principled BSDF"].inputs["Base Color"])
    mesh("Photo only A4 original lying face down on glass",sweep(stacks(
       ((210.,297.,.89,Z_GLASS+.035,0.,CENTER_Y),(210.,297.,.89,Z_GLASS+.221,0.,CENTER_Y))),False,"page"),a)

def lightset(sc,view):
    A=(
      ((-.604,-.328,.680),26.4,.260,.224,(1.,.890,.776),(0.,0.,.035)),
      ((.434,-.560,.330),13.10,.183,.246,(.888,.936,1.),(.018,-.008,.041)),
      ((.387,.562,.501),17.8,.202,.172,(1.,.936,.855),(.012,.014,.041)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],A):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    V=sc.world.node_tree.nodes["Background"].inputs
    V["Color"].default_value=(.125,.136,.147,1.);V["Strength"].default_value=.36
    sc.view_settings.exposure=-.16
    D=bpy.data.materials.get("Temporary - matte gray")
    if D:D.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.173,.218,.198,1.)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.319,-.523,.402),(0.,.009,.086),.606),
       "closed":((.311,-.470,.425),(0.,.004,.019),.524),
       "use":((.245,-.514,.487),(0.,.032,.111),.746),
       "detail":((.301,-.435,.369),(.059,.037,.064),.340)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,mode)
    if view!="closed":
        q=cover({"hero":37.,"use":60.,"detail":48.}[view])
        for n in SWING:sc.objects[n].matrix_world=q@sc.objects[n].matrix_world
    if view=="hero":translate(sc,.57)
    if view=="detail":translate(sc,.44)
    if view=="use":page(out)
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    lightset(sc,view)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|closed|use|detail [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
