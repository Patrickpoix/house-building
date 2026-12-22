"""H429 / Reed: fold-flat desk teleprompter with removable fabric light hood.
Original home-desk design, not a model of a commercial product.
Class reference: https://www.elgato.com/ww/en/p/prompter
Foldable beam splitter class: https://desview.com/pages/p8
Geometry and ideal optical-path checks, not measured transmission or filming performance.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|fold|rear [px] [spp]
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

ASSET="H429"
DECK="01 Oiled walnut desktop base"
SEAT="02 Warm clay recessed tablet cradle"
SCREEN="03 Built in black OLED source window"
FRAME="04 Splitter folding frame"
GLASS="05 Transparent tilted beam splitter"
HOOD="06 Removable woven optical shade"
EYE="07 Open rear lens interface"
POST=("08 Left standing pivot block","09 Right standing pivot block")
RING=("10 Left leaf and hinge barrel","11 Right leaf and hinge barrel")
AX=("12 Left metal hinge pin","13 Right metal hinge pin")
FOOT=("14 Front soft desk runner","15 Rear soft desk runner")
LATCH="16 Recessed transport catch seat"
ASH="Walnut desk base with satin pores"
CLAY="Muted adobe powder coat"
BLACK="Warm graphite source substrate"
GASS="Slight smoke teal optical glass"
TEXTILE="Graphite layered hood textile"
IRON="Soft brushed champagne bronze"
SOFT="Dark low reflectance feet"
H0=np.array([0.,47.,35.20])
NORM=np.array([0.,1.,1.])/math.sqrt(2.)
UP=np.array([0.,-1.,1.])/math.sqrt(2.)
BEAM_V=69.5
SZ=27.96
SC=(160.,117.,6.72,-19.0)
TEXT=("TAKE","A BREATH")
FONT={
  "A":("01110","11011","10001","11111","10001","10001","10001"),
  "B":("11110","10001","10001","11110","10001","10001","11110"),
  "E":("11111","10000","10000","11110","10000","10000","11111"),
  "H":("10001","10001","10001","11111","10001","10001","10001"),
  "K":("10001","10010","10100","11000","10100","10010","10001"),
  "R":("11110","10001","10001","11110","10100","10010","10001"),
  "T":("11111","00100","00100","00100","00100","00100","00100")}

def scale(t):
    return 1.e-3*np.asarray(t)

def rr(w,h,r,cx=0.,cy=0.,n=13):
    A=[]
    for j,(i,k) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(j*math.pi/2,(j+1)*math.pi/2,n)
        A.extend(np.c_[cx+i*(w/2-r)+r*np.cos(a),cy+k*(h/2-r)+r*np.sin(a)])
    return np.asarray(A)

def plate(R):
    return np.asarray([np.c_[rr(w,d,r,x,y),np.full(52,z)] for w,d,r,z,x,y in R])

def local(A,z):
    return np.c_[A[:,0],np.zeros(len(A)),np.zeros(len(A))]+A[:,1,None]*UP+z*NORM+H0

def frame_loop(w,d,r,v,w0):
    return local(rr(w,d,r,0.,v),w0)

def frame():
    seq=((194.4,137.7,9.01,-2.01),(200.10,143.2,11.1,-1.29),
         (201.7,144.7,11.9,.21),(201.7,144.7,11.9,3.56),(198.9,141.2,10.48,4.67),
         (185.9,129.2,7.35,4.67),(183.8,127.6,6.56,3.34),(183.8,127.6,6.56,-1.63),
         (185.6,129.2,7.35,-2.01))
    return np.asarray([frame_loop(w,d,r,BEAM_V,z) for w,d,r,z in seq])

def glass():
    return np.asarray([frame_loop(w,d,r,BEAM_V,z) for w,d,r,z in
      ((184.68,128.56,6.89,-1.023),(185.17,128.97,7.05,-.721),
       (185.17,128.97,7.05,1.132),(184.70,128.56,6.90,1.414))])

def source_window():
    w,d,r,c=SC
    return plate(((w-.62,d-.62,r-.27,25.82,0.,c),(w,d,r,26.06,0.,c),
      (w,d,r,27.72,0.,c),(w-.59,d-.59,r-.31,SZ,0.,c)))

def still():
    return plate(((194.1,150.4,12.76,2.38,0.,-22.),(203.1,157.4,15.,3.06,0.,-22.),
       (205.2,158.9,15.85,5.32,0.,-22.),(205.2,158.9,16.0,13.43,0.,-22.),
       (204.4,158.1,15.4,15.77,0.,-22.),(201.3,155.1,14.03,16.85,0.,-22.)))

def seat():
    R=[]
    for w,d,r,z,cy in ((198.1,148.6,13.21,14.49,-21.8),(201.2,151.7,14.02,16.75,-21.8),
        (200.6,150.9,13.97,24.20,-21.5),(197.9,148.1,13.28,26.30,-21.1),
        (167.0,123.35,8.73,27.48,-19.1),(159.33,116.36,6.32,27.30,-19.0),
        (159.22,116.23,6.33,24.31,-19.0),(158.9,115.98,6.14,22.20,-19.0)):
        R.append(np.c_[rr(w,d,r,0.,cy),np.full(52,z)])
    return np.asarray(R)

def frontback(a,b,t):
    return a*(1-t)+b*t

def clearance_shell():
    Fo=frame_loop(198.6,142.1,10.29,BEAM_V,6.69)
    Fi=frame_loop(190.6,133.7,8.52,BEAM_V,6.69)
    C0=(0.,86.2)
    def eye(w,h,r,y):
        P=rr(w,h,r,*C0)
        return np.c_[P[:,0],np.full(len(P),y),P[:,1]]
    Ro=eye(79.84,66.22,18.22,83.1)
    Ri=eye(73.1,59.7,15.91,83.1)
    O=[];I=[]
    for t,b in ((0.,0.),(.086,.4),(.17,1.32),(.224,0.),(.288,-.79),(.349,.84),
                (.408,1.79),(.457,.08),(.514,-.72),(.578,.77),(.635,1.41),(.688,.13),
                (.744,-.68),(.801,.61),(.860,1.01),(.892,.22),(.948,-.39),(1.,0.)):
        p=frontback(Fo,Ro,t);q=frontback(Fi,Ri,t)
        mid=np.mean(p,axis=0);d=p-mid
        d=d/np.linalg.norm(d,axis=1)[:,None]
        O.append(p+d*b);I.append(q+d*b*.60)
    return np.asarray(O+I[::-1])

def ocular():
    D=[]
    for w,h,r,y in ((79.2,65.1,17.78,81.7),(84.2,69.8,18.9,84.04),
      (85.1,70.7,19.33,85.94),(85.1,70.7,19.33,91.48),(81.7,67.51,18.28,93.75),
      (70.36,56.92,16.31,93.75),(67.8,55.14,15.46,91.45),(67.8,55.14,15.46,83.49),
      (70.6,57.69,16.71,81.7)):
        A=rr(w,h,r,0.,86.2)
        D.append(np.c_[A[:,0],np.full(len(A),y),A[:,1]])
    return np.asarray(D)

def post(x):
    return plate(((14.2,23.4,4.04,15.50,x,42.6),(17.8,26.3,4.85,17.14,x,42.6),
      (17.8,26.3,4.85,21.5,x,42.6),(16.43,23.,4.21,30.2,x,45.3),
      (15.9,21.1,4.11,32.73,x,46.1),(14.37,19.2,3.34,35.71,x,46.4)))

def ax_shell(sign,rings):
    T=np.arange(80)*math.tau/80
    return np.asarray([np.c_[np.full(len(T),sign*(95.65+y)),47.+r*np.cos(T),35.2+r*np.sin(T)] for r,y in rings])

def rail(y):
    return plate(((163.5,11.1,3.30,0.,0.,y),(171.,14.40,4.61,.35,0.,y),
      (173.84,15.82,5.31,1.16,0.,y),(173.84,15.82,5.31,2.74,0.,y),
      (165.2,12.44,3.35,3.28,0.,y)))

def catch():
    return plate(((21.4,9.76,2.61,24.7,0.,-94.6),(25.5,11.64,3.14,26.15,0.,-92.9),
    (25.3,11.21,3.13,29.65,0.,-92.28),(21.86,8.6,2.79,31.83,0.,-92.39)))

def arrays(R,closed=False,uv_mode="sweep"):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];U=[]
    plane=lambda pt:(.5+pt[0]/SC[0],(pt[1]-(SC[3]-SC[1]/2))/SC[1])
    for i in range(j if closed else j-1):
        h=(i+1)%j
        for k in range(n):
            m=(k+1)%n;f=(i*n+k,i*n+m,h*n+m,h*n+k);F.append(f)
            if uv_mode=="screen":U.extend(plane(P[t]) for t in f)
            elif uv_mode=="wood":U.extend((.5+P[t,0]/211.,.5+(P[t,1]+22.)/166.) for t in f)
            else:U.extend(((i/j,k/n),(i/j,(k+1)/n),((i+1)/j,(k+1)/n),((i+1)/j,k/n)))
    if not closed:
        C=R[[0,-1]].mean(axis=1);P=np.r_[P,C]
        for i in range(n):
            j1=(i+1)%n
            for f in ((j*n,j1,i),(j*n+1,(j-1)*n+i,(j-1)*n+j1)):
                F.append(f);U.extend(plane(P[t]) for t in f)
    return P,F,U

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def textures(out):
    rng=np.random.default_rng(42919);n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    a=lattice(rng,31);b=lattice(rng,139);d=lattice(rng,577)
    cur=v+.016*np.sin(math.tau*(1.15*u+.20))+.007*np.cos(math.tau*(.56*u+.39*v))
    g=np.sin(math.tau*(37*cur+.25*a+.073*b))
    pits=np.exp(-8.9*abs(np.sin(math.tau*(111*cur+.18*a+.14*b))))*(.61+.39*d)
    C=(1.+.078*g+.068*a+.022*b-.071*pits)[...,None]*np.array([.449,.292,.185],np.float32)
    W=material(out,ASH,C,.534+.021*a+.024*b+.029*pits,.0074*g-.0075*pits+.0017*d,201.)
    mix=np.sin(math.tau*(284*u+.24*b))*np.sin(math.tau*(287*v+.21*d))
    T=(1.+.040*a+.10*mix+.043*d)[...,None]*np.array([.089,.107,.102],np.float32)
    H=material(out,TEXTILE,T,.78+.06*mix+.015*d,.0039*mix+.0018*d,196.)
    return W,H

def mesh(n,R,M,closed=False,uv_mode="sweep",facets=False):
    P,F,U=arrays(R,closed,uv_mode)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source mesh "+n)
    m.materials.append(M);m.uv_layers.new(name="Reed physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in m.polygons:f.material_index=0;f.use_smooth=(not facets and len(f.vertices)==4)
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def materials():
    C=solid(CLAY,(.427,.261,.216),.54,.08)
    B=solid(BLACK,(.027,.052,.049),.37)
    I=solid(IRON,(.546,.425,.291),.369,.71)
    S=solid(SOFT,(.091,.102,.092),.79)
    G=solid(GASS,(.895,.961,.933),.068)
    q=G.node_tree.nodes["Principled BSDF"].inputs
    q["Transmission Weight"].default_value=.976;q["IOR"].default_value=1.46
    return C,B,I,S,G

def assemble(out):
    W,H=textures(out);C,B,I,S,G=materials()
    mesh(DECK,still(),W,False,"wood")
    mesh(SEAT,seat(),C)
    mesh(SCREEN,source_window(),B,False,"screen",True)
    mesh(FRAME,frame(),C,True)
    mesh(GLASS,glass(),G,False,"sweep",True)
    mesh(HOOD,clearance_shell(),H,True)
    mesh(EYE,ocular(),C,True)
    mesh(LATCH,catch(),I)
    for sg,n,m,p in zip((-1.,1.),POST,RING,AX):
        mesh(n,post(sg*95.6),C)
        mesh(m,ax_shell(sg,((4.66,-7.7),(5.12,-7.2),(5.39,-6.49),(5.39,6.21),(5.05,6.97),
          (4.66,7.20),(1.89,7.20),(1.78,6.90),(1.78,-7.43),(1.89,-7.70))),I,True)
        mesh(p,ax_shell(sg,((1.55,-8.20),(1.61,-7.83),(1.61,7.64),(1.56,8.09))),I)
    for n,y in zip(FOOT,(-78.,32.)):mesh(n,rail(y),S)

def expectations():
    return {DECK:ASH,SEAT:CLAY,SCREEN:BLACK,FRAME:CLAY,GLASS:GASS,HOOD:TEXTILE,EYE:CLAY,LATCH:IRON,
         **{n:CLAY for n in POST},**{n:IRON for n in RING+AX},**{n:SOFT for n in FOOT}}

def outdir(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,name,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=name or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Missing material or UV "+o.name)
    q=mats[0].node_tree.nodes.get("Principled BSDF")
    if name==GASS and (q is None or q.inputs["Transmission Weight"].default_value<.75):
        raise ValueError("Optical pane stopped being transmissive in "+fmt)
    if fmt=="blend" and name in (ASH,TEXTILE):
        imgs=[i.image for i in mats[0].node_tree.nodes if i.type=="TEX_IMAGE" and i.image]
        if len(imgs)<3 or not all(i.packed_file and min(i.size)>=2048 for i in imgs):raise ValueError("Missing packed product texture")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not r.is_manifold for r in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    a=sum(not j.is_manifold or not j.is_contiguous for j in b.edges)
    m=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if a or m or v<=0:raise ValueError("Actual piece invalid "+str((o.name,a,m,v)))
    P=np.asarray([tuple(j.co) for j in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def normalized(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)

def cast(T,p,d,l):
    U=normalized(np.asarray(d));q,f,k,h=T.ray_cast(Vector(p)*.001,Vector(U),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def folded(P):
    x,y,z=(P-H0).T
    t=math.sqrt(.5)
    return np.c_[x,t*(y-z),t*(z+y)]+H0

def optics(gates):
    S,G,H,F,E=gates
    f=[];r=[]
    for x in np.linspace(-60.,60.,9):
        for y in np.linspace(-41.,21.,7):
            p=cast(S,(x,y,30.2),(0,0,-1),6.0)
            if p is None or abs(p[2]-SZ)>.024:raise ValueError("Light source face location changed")
            d=np.array([0.,0.,1.]);k=cast(G,p+np.array((0.,0.,.02)),d,136.)
            if k is None or cast(F,p,d,np.linalg.norm(k-p)-.07) is not None:
                raise ValueError("Housing clips source to glass path")
            ref=np.array([0.,-1.,0.])
            if cast(F,k+ref*.06,ref,120.) is not None or cast(H,k+ref*.06,ref,120.) is not None:
                raise ValueError("Front reading path obscured")
            f.append(float(np.linalg.norm(k-p)))
    for u in (-10.5,0.,10.5):
        for z in (77.,86.,95.):
            O=np.array((0.,100.3,86.2));K=np.array((u,-31.,z));d=normalized(K-O)
            a=cast(G,O,d,158.)
            if a is None:raise ValueError("Camera sight did not cross actual splitter")
            for T in (H,F,E):
                if cast(T,O,d,np.linalg.norm(a-O)-.045) is not None:
                    raise ValueError("Rear camera sight is blocked by hood or hinge")
            r.append(float(a[2]))
    return f,r

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expectations()
    if set(O)!=set(E):raise ValueError("Extra photo props or missing parts")
    M={n:inspect(o,E[n],fmt) for n,o in O.items()}
    Q,T=M[GLASS];t=(Q-H0)@NORM
    if not (-1.034<t.min()<-1.011 and 1.397<t.max()<1.427):
        raise ValueError("Physical splitter is not aligned at 45 degrees")
    if not M[FRAME][1].overlap(T) or not M[HOOD][1].overlap(M[EYE][1]):
        raise ValueError("Glass rim or lens hood assembly is separated")
    if not M[DECK][1].overlap(M[SEAT][1]) or not M[SEAT][1].overlap(M[SCREEN][1]):
        raise ValueError("Source is not seated into the frame")
    s=[]
    for r,a in zip(RING,AX):
        u=(M[r][0]-H0)[:,1:];p=(M[a][0]-H0)[:,1:]
        dr=np.min(np.linalg.norm(u,axis=1))-np.max(np.linalg.norm(p,axis=1))
        if not .145<dr<.196 or M[r][1].overlap(M[a][1]):raise ValueError("Hinge axle clearance is lost")
        s.append(float(dr))
    f,r=optics([M[n][1] for n in (SCREEN,GLASS,HOOD,FRAME,EYE)])
    F=np.vstack([folded(M[n][0]) for n in (FRAME,GLASS)])
    z0=M[SEAT][0][:,2].max()
    if not (2.5<float(F[:,2].min()-z0)<7. and -101.8<float(F[:,1].min())<-93.6):
        raise ValueError("Folded glass does not lie clear of the screen over the base")
    report=dict(status="passed",format=fmt,solids=len(M),splitter_deg=45,
      ideal_distances_light_mm=[min(f),max(f)],forward_prompt_rays=len(f),rear_sight_rays=len(r),
      fold_screen_clearance_mm=float(F[:,2].min()-z0),axle_radial_clearance_mm=s,
      scope="Physical silhouette and ideal geometric optics; not calibrated photometry.")
    with (out/("h429-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def glyph_color(n):
    t=(np.arange(n,dtype=np.float32)+.5)/n
    x=(t[None,:]-.5)*SC[0];y=t[:,None]*SC[1]+SC[3]-SC[1]/2
    g=np.zeros((n,n),np.float32)
    for text,base in zip(TEXT,(-29.2,1.05)):
        ui=2.64
        for i,c in enumerate(text):
            if c==" ":continue
            for row,S in enumerate(FONT[c]):
                for col,p in enumerate(S):
                    if p!="1":continue
                    XX=(i*6.+col+.5-(len(text)*6.-1)/2.)*ui
                    YY=(row+.5)*ui+base
                    dist=np.maximum(abs(x-XX),abs(y-YY))
                    g=np.maximum(g,np.clip((ui*.465-dist)*8.,0.,1.))
    rule=np.clip((.53-abs(y-28.0))*8,0,1)*(abs(x)<31.6)
    g=np.maximum(g,rule*.58)
    return g[...,None]*np.array([.57,1.,.786],np.float32)+np.array([.009,.018,.014],np.float32)

def proof(out,sc):
    S=sc.objects[SCREEN];m=solid("Photo only live mirrored OLED script",(.017,.034,.030),.35)
    B=m.node_tree;N=B.nodes.new("ShaderNodeTexImage")
    N.image=save_image("Photo only Take a Breath OLED script",glyph_color(RESOLUTION),False,output=out,pack=True)
    N.extension="EXTEND";K=B.nodes["Principled BSDF"]
    B.links.new(N.outputs["Color"],K.inputs["Emission Color"]);K.inputs["Emission Strength"].default_value=2.38
    S.active_material=m
    # Reflect only on the front face seen by talent; the rear face only transmits.
    M=bpy.data.materials.new("Photo only thin beam splitting coating");M.use_nodes=True
    T=M.node_tree;T.nodes.clear()
    A=T.nodes.new("ShaderNodeBsdfTransparent")
    B=T.nodes.new("ShaderNodeBsdfAnisotropic");B.inputs["Color"].default_value=(.806,.912,.869,1.)
    B.inputs["Roughness"].default_value=.018
    P=T.nodes.new("ShaderNodeMixShader");P.inputs[0].default_value=.33
    T.links.new(A.outputs[0],P.inputs[1]);T.links.new(B.outputs[0],P.inputs[2])
    Q=T.nodes.new("ShaderNodeMixShader");Geo=T.nodes.new("ShaderNodeNewGeometry");O=T.nodes.new("ShaderNodeOutputMaterial")
    T.links.new(Geo.outputs["Backfacing"],Q.inputs[0]);T.links.new(P.outputs[0],Q.inputs[1])
    T.links.new(A.outputs[0],Q.inputs[2]);T.links.new(Q.outputs[0],O.inputs["Surface"])
    sc.objects[GLASS].active_material=M
    sc.cycles.transparent_max_bounces=8

def desk_light(sc,view):
    layouts=(
      ((-.407,-.063,.370),6.16,.154,.127,(1.,.869,.765),(.008,-.029,.043)),
      ((.312,-.293,.188),3.16,.121,.110,(.885,.935,1.),(0.,.013,.072)),
      ((.270,.313,.231),2.82,.094,.176,(1.,.936,.851),(.003,.025,.061)))
    for o,(p,power,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],layouts):
        o.location=p;o.data.energy=power;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,q)
    q=sc.world.node_tree.nodes["Background"].inputs
    q["Color"].default_value=(.102,.117,.129,1.)
    q["Strength"].default_value=.29 if view=="use" else .46
    sc.view_settings.exposure=-.18
    bg=bpy.data.materials.get("Temporary - matte gray")
    if bg:
        bg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.147,.181,.166,1.)

def render(out,fmt,view,w="1920",spp="64"):
    V={"hero":((.203,-.257,.218),(0.,-.003,.061),.396),
       "detail":((-.164,-.216,.164),(-.051,.008,.057),.228),
       "use":((.014,-.427,.111),(0.,-.008,.071),.300),
       "fold":((.147,-.198,.179),(0.,-.021,.019),.329),
       "rear":((.218,.269,.194),(0.,.000,.064),.385)}
    p,t,s=V[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    if view=="fold":
        H=Vector(H0)*.001;R=Matrix.Translation(H)@Matrix.Rotation(math.pi/4,4,"X")@Matrix.Translation(-H)
        for n in (FRAME,GLASS):sc.objects[n].matrix_world=R@sc.objects[n].matrix_world
        for n in (HOOD,EYE):sc.objects[n].hide_render=True
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    desk_light(sc,view)
    if view=="use":proof(out,sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|fold|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
