"""H411 / Apric: tabletop two-hole office paper punch.
Geometry-size reference only: Leitz NeXXt Metal Office Hole Punch,
https://www.leitz.com/en-gb/products/stapling--punching/desktop-hole-punches/leitz-nexxt-metal-office-hole-punch2/
Original warm paprika die-cast shell, ash-charcoal chip pan, and amber guide.
Two actual through-dies, separate travel pins/springs, axle and guide. Geometric
motion only, not a capacity/durability/force claim or commercial specification.
CLI: -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|pressed [width] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H411"
CAP="01 Paprika cambered lever"
DECK="02 Die plate with open punch dies"
PAN="03 Hollow charcoal chip catcher"
BRIDGE="04 Through-bored upper guide bridge"
AXLE="05 Continuous hinge axle"
BAR="06 Amber sliding paper ruler"
STOP="07 Sliding paper side stop"
BACK="08 Paper depth fence"
Y=-12.
XS=(-40.,40.)
PY=29.
PZ=28.
ANGLE=math.radians(8.)
DIE_TOP=13.70
DIE_R=2.88
GUIDE_R=2.87
GUIDE_TOP=25.55
CAM_Z=35.06
PIN_TOP=34.90
PIN_SEAT=34.40
PIN_LOW=19.03
PIN_R=2.75
STROKE=-(Y-PY)*math.tan(ANGLE)-(CAM_Z-PZ)*(1/math.cos(ANGLE)-1)
PRESS="Press lever to full punch"
EXTEND="Extend paper edge guide to A5"
MAT_CAP="Paprika powder enamel"
MAT_DECK="Bead blasted tea satin steel"
MAT_PAN="Warm charcoal chip pan"
MAT_FRAME="Graphite cast aluminum"
MAT_PIN="Nickel steel pins"
MAT_SPRING="Bronze return wire"
MAT_BAR="Satin honey ABS"
MAT_MARK="Warm cream size ticks"
MAT_FOOT="Smoke rubber contact pads"

def side_names(i):
    label=("left","right")[i]
    return tuple(f"{10+i*5+k:02d} {kind} {label}" for k,kind in
            enumerate(("Hinge tower","Pivot cheek","Punch pin","Manual lever cam","Return coil")))

def tick(i):
    return f"{30+i:02d} Molded guide tick"

def foot(i):
    return f"{36+i:02d} Rubber seating foot"

def expected():
    R={CAP:(MAT_CAP,PRESS),DECK:(MAT_DECK,None),PAN:(MAT_PAN,None),BRIDGE:(MAT_FRAME,None),
       AXLE:(MAT_PIN,None),BAR:(MAT_BAR,EXTEND),STOP:(MAT_BAR,EXTEND),BACK:(MAT_FRAME,None)}
    for i in range(2):
        R.update(dict(zip(side_names(i),((MAT_FRAME,None),(MAT_CAP,PRESS),(MAT_PIN,PRESS),
                                         (MAT_FRAME,PRESS),(MAT_SPRING,PRESS)))))
    R.update({tick(i):(MAT_MARK,EXTEND) for i in range(5)})
    R.update({foot(i):(MAT_FOOT,None) for i in range(4)})
    return R

def plain(name,c,r,m=0.):
    a=bpy.data.materials.new(name);a.use_nodes=True;a.diffuse_color=(*c,1)
    N=a.node_tree.nodes["Principled BSDF"].inputs
    for k,v in (("Base Color",(*c,1)),("Roughness",r),("Metallic",m)):N[k].default_value=v
    return a

def powder(out):
    rng=np.random.default_rng(411228)
    low=lattice(rng,35);grain=lattice(rng,244);fine=lattice(rng,701)
    tone=1+.038*low+.024*grain+.008*fine
    rgb=tone[...,None]*np.array([.652,.287,.185],np.float32)
    mat=material(out,MAT_CAP,rgb,.56+.033*grain+.015*low,.008*grain+.0018*fine,122.)
    bs=mat.node_tree.nodes["Principled BSDF"].inputs
    bs["Coat Weight"].default_value=.14
    bs["Coat Roughness"].default_value=.44
    return mat

def rounded(w,d,r,n=15):
    P=[]
    for i in range(4):
        a=np.arange(n)*math.pi/(2*(n-1))+i*math.pi/2
        sx,sy=((1,1),(-1,1),(-1,-1),(1,-1))[i]
        P.extend(np.c_[sx*(w/2-r)+r*np.cos(a),sy*(d/2-r)+r*np.sin(a)])
    return np.asarray(P)

def plate_rows(w,d,r,loc,z,depth,bevel=.55):
    cx,cy=loc
    inset=(bevel,bevel*.36,0.,0.,bevel*.27,bevel)
    rise=(0,bevel*.18,bevel,depth-bevel,depth-bevel*.17,depth)
    R=[]
    for p,h in zip(inset,rise):
        A=rounded(w-2*p,d-2*p,max(r-p,.05))
        R.append(np.c_[A[:,0]+cx,A[:,1]+cy,np.full(len(A),z+h)])
    return np.asarray(R)

def cap_rows():
    R=[]
    for j,(delta,dz) in enumerate(((2.10,0.),(.98,.30),(.29,1.03),(0.,2.09),
                                 (.10,6.40),(.60,9.06),(1.51,10.51),(3.00,11.15))):
        a=rounded(105.-2*delta,85.-2*delta,13.-delta,22)
        x,y=a.T;y=y+.4
        crown=.61*(1.-(x/55.)**2)+.39*np.clip((36.-y)/65,0.,1.)
        yy=y+.9*np.sin(x*math.pi/105.)**2
        z=36.05-.085*yy+crown*(1.+.71*j/7)+dz
        R.append(np.c_[x,yy,z])
    return np.asarray(R)

def pan_rows():
    rows=[]
    for w,d,r,z in ((100,73,8.6,1.50),(104.5,77,10,1.78),(107,79.5,10.8,2.39),
                    (108.2,81,11.3,3.58),(108.5,81.1,11.4,7.55),(108.4,80.95,11.4,9.30),
                    (107.92,80.45,11.2,9.71),(104.62,77.22,9.25,9.73),
                    (104.24,76.92,9.07,10.02),(103.31,75.99,8.69,10.02),
                    (102.9,75.6,8.45,9.50),(102.32,75.02,8.32,8.89),
                    (102.,74.6,8.26,4.66),(101.3,73.9,7.97,3.94),
                    (99.95,72.65,7.45,3.68),(98.65,71.25,7.01,3.56)):
        a=rounded(w,d,r,17)
        rows.append(np.c_[a[:,0],a[:,1]-.6,np.full(len(a),z)])
    return np.asarray(rows)

def circle_rows(profile,cx,cy,n=100):
    a=np.arange(n)*(math.tau/n);c=np.cos(a);s=np.sin(a)
    return np.asarray([np.c_[cx+r*c,cy+r*s,np.full(n,z)] for r,z in profile])

def along_x(rows):
    return np.asarray(rows)[...,[2,0,1]]

def turned(points):
    c,s=math.cos(ANGLE),math.sin(ANGLE);a=np.asarray(points).copy()
    yy=a[...,1].copy()-PY;zz=a[...,2].copy()-PZ
    a[...,1]=PY+c*yy-s*zz;a[...,2]=PZ+s*yy+c*zz
    return a

def ext(points):
    return np.asarray(points)+np.array([-21.60,0.,0.])

def pin_rows(x,state):
    return circle_rows(((2.73,PIN_LOW),(PIN_R,PIN_LOW+.16),(PIN_R,33.92),(2.79,34.22),
             (3.56,PIN_SEAT),(4.05,34.47),(4.16,34.60),(4.07,34.78),(3.88,PIN_TOP)),x,Y)-np.array([0.,0.,STROKE*state])

def cam_rows(x):
    return circle_rows(((4.5,CAM_Z),(5.10,CAM_Z+.18),(5.36,CAM_Z+.48),(5.58,37.58),(5.31,38.15)),x,Y)

def coil_rows(x,state):
    t=np.linspace(0,1,264)
    a=t*(math.tau*4.05)+math.pi/4
    z0=GUIDE_TOP+.239
    z1=PIN_SEAT-STROKE*state-.235
    c=np.c_[x+3.47*np.cos(a),Y+3.47*np.sin(a),z0+(z1-z0)*t]
    n=np.c_[np.cos(a),np.sin(a),np.zeros_like(a)]
    tangent=np.gradient(c,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    b=np.cross(tangent,n)
    phi=np.arange(16)*(math.tau/16)
    radius=.216*np.minimum(1.,.72+11*np.minimum(t,1-t))
    return c[:,None,:]+radius[:,None,None]*(np.cos(phi)[None,:,None]*n[:,None,:]+
                                            np.sin(phi)[None,:,None]*b[:,None,:])

def faces_uv(rows):
    j,n=rows.shape[:2]
    f=[tuple(reversed(range(n)))];uv=[]
    planar=lambda p:(.5+p[0]/120.,.5+p[1]/120.)
    uv.extend(planar(rows[0,i]) for i in reversed(range(n)))
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(rows,axis=0),axis=2).mean(axis=1))]
    u/=u[-1]
    for i in range(j-1):
        for k in range(n):
            m=(k+1)%n
            f.append((i*n+k,i*n+m,(i+1)*n+m,(i+1)*n+k))
            uv.extend(((u[i],k/n),(u[i],(k+1)/n),(u[i+1],(k+1)/n),(u[i+1],k/n)))
    f.append(tuple((j-1)*n+k for k in range(n)))
    uv.extend(planar(rows[-1,k]) for k in range(n))
    return f,uv

def object_mesh(name,rows,mat,other=None,key=PRESS):
    r=np.asarray(rows,dtype=float)
    f,uv=faces_uv(r)
    # The top and bottom of the cap are domed; a fan introduces an explicit
    # center into each otherwise nonplanar n-gon. The input station ordering stays fixed.
    if name==CAP:
        j,n=r.shape[:2];p=r.reshape(-1,3)
        centers=r[[0,-1]].mean(axis=1);centers[:,2]+=(.18,.54)
        p=np.r_[p,centers]
        U=uv[n:-n];F=f[1:-1]
        for i in range(n):
            k=(i+1)%n
            for section,offs,orient_faces in ((0,0,(k,i)),(1,(j-1)*n,(i,k))):
                ids=(j*n+section,offs+orient_faces[0],offs+orient_faces[1]);F.append(ids)
                U.extend((.5+p[ii,0]/120.,.5+p[ii,1]/120.) for ii in ids)
        f,uv=F,U
        if other is not None: other=turned(p)
    else:
        p=r.reshape(-1,3)
    m=bpy.data.meshes.new(name)
    m.from_pydata((p*.001).tolist(),[],f)
    if m.validate():raise ValueError("Bad source topology "+name)
    if mat:
        m.materials.append(mat)
        m.uv_layers.new(name="Apric measured UV").data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
        for fa in m.polygons:fa.use_smooth=(len(fa.vertices)==4 or name==CAP)
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    if other is not None:
        o.shape_key_add(name="Basis");k=o.shape_key_add(name=key)
        source=np.asarray(other).reshape(-1,3)
        if len(source)!=len(m.vertices):raise ValueError("Invalid morph vertex count")
        k.data.foreach_set("co",(source*.001).astype(np.float32).ravel());k.value=0
    return o

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free()
    m.update()

def cut(o,rows,mat):
    k=object_mesh("Temporary removable void volume",rows,None)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    md=o.modifiers.new("Machined through opening","BOOLEAN")
    md.solver="EXACT";md.operation="DIFFERENCE";md.object=k
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(k,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for p in o.data.polygons:p.material_index=0
    recalc(o.data)

def round_void(r,low,high,cx,cy):
    return circle_rows(((r,low),(r,high)),cx,cy,96)

def tower_rows(x):
    R=[]
    for w,d,r,z,cy in ((6.5,20.5,1.3,13.57,25.2),(7.3,20.9,1.8,13.89,25.7),
                         (7.3,22.1,1.85,24.1,26.5),(7.3,20.4,1.83,29.7,27.0),
                         (6.9,18.5,1.73,33.92,28.1),(6.45,16.2,1.55,34.32,29.1)):
        a=rounded(w,d,r)
        R.append(np.c_[x+a[:,0],cy+a[:,1],np.full(len(a),z)])
    return np.asarray(R)

def cheek_rows(x):
    R=[]
    a=np.arange(100)*math.tau/100
    for d,pos in ((5.62,-1.83),(6.03,-1.57),(6.28,-1.2),(6.28,1.2),(6.03,1.57),(5.62,1.83),
                 (2.34,1.83),(2.30,1.52),(2.30,-1.52),(2.34,-1.83)):
        if d>4.:
            R.append(np.c_[np.full(len(a),x+pos),PY+d*np.cos(a),PZ+(d+.92)*np.sin(a)+.65])
        else:
            R.append(np.c_[np.full(len(a),x+pos),PY+d*np.cos(a),PZ+d*np.sin(a)])
    return np.asarray(R)

def hollow_mesh(name,rows,mat,op):
    # Seam-free true annulus. Route UV in the parametric ring topology.
    p=np.asarray(rows);j,n=p.shape[:2]
    f=[];uv=[]
    for i in range(j):
        h=(i+1)%j
        for k in range(n):
            l=(k+1)%n
            f.append((i*n+k,i*n+l,h*n+l,h*n+k))
            uv.extend(((i/j,k/n),(i/j,(k+1)/n),((i+1)/j,(k+1)/n),((i+1)/j,k/n)))
    m=bpy.data.meshes.new(name);m.from_pydata((p.reshape(-1,3)*.001).tolist(),[],f)
    if m.validate():raise ValueError("Invalid pivot cheek")
    m.uv_layers.new(name="Annular casting UV").data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
    m.materials.append(mat)
    for fa in m.polygons:fa.use_smooth=True
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    o.shape_key_add(name="Basis")
    k=o.shape_key_add(name=PRESS)
    k.data.foreach_set("co",(op*.001).astype(np.float32).ravel())
    k.value=0.
    return o

def assemble(out):
    C=powder(out)
    D=plain(MAT_DECK,(.330,.300,.266),.39,.74)
    T=plain(MAT_PAN,(.073,.059,.053),.63)
    F=plain(MAT_FRAME,(.130,.118,.106),.46,.48)
    I=plain(MAT_PIN,(.470,.443,.387),.265,.82)
    S=plain(MAT_SPRING,(.322,.220,.143),.31,.76)
    B=plain(MAT_BAR,(.440,.256,.085),.49)
    E=plain(MAT_MARK,(.747,.617,.403),.60)
    U=plain(MAT_FOOT,(.073,.060,.054),.77)
    a=cap_rows();object_mesh(CAP,a,C,turned(a))
    object_mesh(PAN,pan_rows(),T)
    d=object_mesh(DECK,plate_rows(108.5,81.,11.35,(0.,-.6),9.80,DIE_TOP-9.80,.54),D)
    g=object_mesh(BRIDGE,plate_rows(103.8,42.,6.,(0.,.15),20.91,GUIDE_TOP-20.91,.61),F)
    for x in XS:
        cut(d,round_void(DIE_R,8.7,15.0,x,Y),D)
        cut(g,round_void(GUIDE_R,19.2,27.0,x,Y),F)
    cut(d,plate_rows(35.8,8.23,.62,(-37.55,-27.),12.22,3.84,.21),D)
    ar=along_x(circle_rows(((2.11,-52.24),(2.66,-51.92),(2.79,-51.60),(2.69,-51.33),(2.15,-51.18),
                           (2.15,51.18),(2.69,51.33),(2.79,51.60),(2.66,51.92),(2.11,52.24)),PY,PZ))
    object_mesh(AXLE,ar,I)
    r=plate_rows(31.8,7.53,.65,(-41.3,-27.),12.37,1.28,.20)
    object_mesh(BAR,r,B,ext(r),EXTEND)
    r=plate_rows(3.82,7.56,1.22,(-54.61,-27.0),13.38,4.84,.43)
    object_mesh(STOP,r,B,ext(r),EXTEND)
    object_mesh(BACK,plate_rows(66.0,3.6,.61,(0.,2.26),13.59,3.16,.30),F)
    for i in range(5):
        r=plate_rows(.36,1.42 if i==0 else .73,.14,(-49.8+2.8*i,-29.44),13.585,.086,.021)
        object_mesh(tick(i),r,E,ext(r),EXTEND)
    for i,(x,y) in enumerate(((-41,-30),(41,-30),(-41,29),(41,29))):
        object_mesh(foot(i),plate_rows(13.5,9.1,3.4,(x,y),0.,1.86,.36),U)
    for i,x in enumerate(XS):
        t,e,p,c,s=side_names(i)
        side=1 if x>0 else -1
        z=side*42.45
        o=object_mesh(t,tower_rows(z),F)
        cut(o,along_x(round_void(2.31,z-5.,z+5.,PY,PZ)),F)
        e0=cheek_rows(side*48.70)
        hollow_mesh(e,e0,C,turned(e0))
        object_mesh(p,pin_rows(x,0),I,pin_rows(x,1))
        c0=cam_rows(x)
        object_mesh(c,c0,F,turned(c0))
        object_mesh(s,coil_rows(x,0),S,coil_rows(x,1))

def destination(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from house-building main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev

def build(out):
    if out.name=="r01":raise ValueError("r01 is preserved with its recorded cheek default; use r02 or newer")
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def inspect(o,mode,want):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=want or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Missing UV/PBR "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=e.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);e.to_mesh_clear()
    raw=sum(not x.is_manifold for x in b.edges)
    if mode=="glb" and raw:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    faults=sum(not x.is_manifold or not x.is_contiguous for x in b.edges)
    tiny=sum(f.calc_area()<1.e-14 for f in b.faces)
    v=b.calc_volume(signed=True)
    if faults or tiny or v<=0:raise ValueError("Broken reopened solid "+str((o.name,raw,faults,tiny,v)))
    P=np.array([tuple(x.co) for x in b.verts])*1000.
    tree=BVHTree.FromBMesh(b);b.free()
    return tree,P

def hit(tree,p,d,limit=150.):
    h,_,_,r=tree.ray_cast(Vector(p)*.001,Vector(d),limit*.001)
    return None if h is None else float(r)*1000.

def measure_radius(tree,x,y,z,ux,uy):
    r=hit(tree,(x,y,z),(ux,uy,0.),12.)
    if r is None:raise ValueError("Missing radial section at "+str((x,y,z,ux,uy)))
    return r

def verify(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    req=expected()
    if set(O)!=set(req):raise ValueError("Unexpected part set "+str(set(O)^set(req)))
    mk={}
    for n,o in O.items():
        key=req[n][1]
        if key:
            if o.data.shape_keys is None:raise ValueError("Lost pose "+n)
            k=o.data.shape_keys.key_blocks.get(key)
            if k is None or abs(k.value)>1e-5:raise ValueError("Bad default pose "+n)
            mk[n]=(key,k)
    base={n:inspect(o,mode,req[n][0]) for n,o in O.items()}
    if not 108.4<np.ptp(base[DECK][1][:,0])<108.6 or min(base[foot(0)][1][:,2])<-.01:
        raise ValueError("Wrong scale or floor contact")
    if max(abs(base[foot(i)][1][:,2].min()) for i in range(4))>.009:
        raise ValueError("Foot not planted")
    tdie=base[DECK][0];tbridge=base[BRIDGE][0];tpan=base[PAN][0]
    if not tdie.overlap(tpan):raise ValueError("The hidden pan seating lip does not register under the die deck")
    throat=[];depth_fence=[];pan_floors=[]
    for x in (-47,-33,0,33,47):
        floor=hit(tdie,(x,-17,17),(0,0,-1))
        roof=hit(tbridge,(x,-17,17),(0,0,1))
        if floor is None or roof is None or abs(floor-3.30)>.04 or not 3.80<roof<4.35:
            raise ValueError("Paper throat blocked "+str((x,floor,roof)))
        throat.append(floor+roof)
    for x in (-22,0,22):
        r=hit(base[BACK][0],(x,-1.,14.30),(0,1,0),3.)
        if r is None or not 1.41<r<1.60:raise ValueError("Depth fence missing "+str((x,r)))
        depth_fence.append(r-1.)
    for x in XS:
        if hit(tdie,(x,Y,15),(0,0,-1),10) is not None or hit(tbridge,(x,Y,26),(0,0,-1),7) is not None:
            raise ValueError("A die or guide did not reopen as a through hole")
        p=hit(tpan,(x,Y,9.2),(0,0,-1),8)
        if p is None or not 5.0<p<6.0:raise ValueError("Actual slug discharge path or pan floor missing")
        pan_floors.append(9.2-p)
    stop0=base[STOP][1][:,0].max()
    for k,key in mk.values():
        if k==EXTEND:key.value=1.
    bpy.context.view_layer.update()
    stop1=inspect(O[STOP],mode,MAT_BAR)[1][:,0].max()
    if not (-52.74<stop0<-52.54 and -74.34<stop1<-74.13):
        raise ValueError("Paper stop not on real A6 / A5 guide position "+str((stop0,stop1)))
    for k,key in mk.values():
        if k==EXTEND:key.value=0.
    states=[]
    for pose in (0.,.5,1.):
        for kind,key in mk.values():
            if kind==PRESS:key.value=pose
        bpy.context.view_layer.update()
        zs=[];die_m=[];guide_m=[];camm=[];coil_gap=[]
        lever,lever_pts=inspect(O[CAP],mode,MAT_CAP)
        for i,x in enumerate(XS):
            tower,pivot,spindle,cam,coil=side_names(i)
            TP,PP=inspect(O[spindle],mode,MAT_PIN)
            TC,CP=inspect(O[cam],mode,MAT_FRAME)
            TS,SP=inspect(O[coil],mode,MAT_SPRING)
            PV,_=inspect(O[pivot],mode,MAT_CAP)
            if TP.overlap(tbridge) or TP.overlap(tdie) or TS.overlap(tbridge) or TS.overlap(TP) or PV.overlap(base[AXLE][0]):
                raise ValueError("Interference in reopened mechanism "+str((x,pose)))
            lo=float(PP[:,2].min())
            zs.append(lo)
            pin_top=hit(TP,(x,Y,45),(0,0,-1))
            cam_bottom=hit(TC,(x,Y,19),(0,0,1))
            if pin_top is None or cam_bottom is None:raise ValueError("Missing real cam or pin section")
            gap=cam_bottom+pin_top-26.
            if not .11<gap<.19:raise ValueError("Cam float not aligned "+str((x,pose,gap)))
            camm.append(gap)
            if not lever.overlap(TC):raise ValueError("Cam is not joined to lever")
            radial=np.linalg.norm(SP[:,:2]-np.array([x,Y]),axis=1)
            if not 3.19<float(radial.min())<3.35 or not 3.60<float(radial.max())<3.76:
                raise ValueError("Return coil surrounding the wrong axis")
            margins=(float(SP[:,2].min()-GUIDE_TOP),float(PIN_SEAT-STROKE*pose-SP[:,2].max()))
            if not all(.011<r<.105 for r in margins):raise ValueError("Return spring is not seated "+str(margins))
            coil_gap.extend(margins)
            for phi in np.linspace(.013,math.tau+.013,24,endpoint=False):
                u,v=math.cos(phi),math.sin(phi)
                for z in (21.1,23.6,25.2):
                    R=measure_radius(tbridge,x,Y,z,u,v)
                    r=measure_radius(TP,x,Y,z,u,v)
                    if not .09<R-r<.16:raise ValueError("Working guide clearance "+str((R,r,x,z,pose)))
                    guide_m.append(R-r)
                if pose==1:
                    R=measure_radius(tdie,x,Y,13.55,u,v)
                    r=measure_radius(TP,x,Y,13.55,u,v)
                    if not .09<R-r<.17:raise ValueError("Working die clearance "+str((R,r,x,pose)))
                    die_m.append(R-r)
            if abs(lo-(PIN_LOW-pose*STROKE))>.025:raise ValueError("Pin travel mismatches lever")
        states.append(dict(press=pose,punch_low_z_mm=zs,min_guide_radial_mm=min(guide_m),
                           min_closed_die_radial_mm=min(die_m) if die_m else None,
                           cam_float_mm=camm,return_coil_seats_mm=coil_gap))
    capture=[DIE_TOP-z for z in states[-1]["punch_low_z_mm"]]
    if not all(.23<d<.50 for d in capture):raise ValueError("Die engagement not geometrically useful")
    report=dict(status="passed",format=mode,parts=len(O),pose_channels=len(mk),
        nominal_hole_centers_mm=80.,throat_mm=throat,paper_edge_depth_mm=[12+d for d in depth_fence],
        paper_side_stop_mm=[stop0,stop1],paper_face_up=True,
        chip_catcher_floor_mm=pan_floors,states=states,closed_penetration_mm=capture,
        limit="Geometric model only. No punching force, sheet capacity, or fatigue specification.")
    with (out/("h411-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(report,fp,indent=2)
    print(json.dumps(report),flush=True)

def page(name,mat,z,off=(0.,0.),angle=0.,punched=False):
    x,y=off
    o=object_mesh(name,plate_rows(105.,148.,.80,(0.,-74.),z,.218,.04),mat)
    if punched:
        for h in XS:cut(o,round_void(2.74,z-1.,z+1.,h,Y),mat)
    c,s=math.cos(angle),math.sin(angle)
    for v in o.data.vertices:
        a,b=v.co.x,v.co.y
        v.co.x=c*a-s*b+x*.001;v.co.y=s*a+c*b+y*.001
    o.data.update()

def render(out,mode,view,w="1920",spp="64"):
    cfg={"hero":((-.185,-.213,.163),(0.,-.003,.020),.173),
         "detail":((-.150,-.224,.079),(-.004,-.014,.021),.133),
         "use":((-.237,-.283,.267),(.027,-.045,.017),.289),
         "pressed":((.052,-.175,.039),(.011,-.019,.022),.123)}
    p,t,s=cfg[view]
    file=out/(mode+"-"+view+"-"+w+".png")
    if file.exists():raise FileExistsError(file)
    sc=load(out,ASSET,mode);cam=studio(sc)
    cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.001
    gray=bpy.data.materials.get("Temporary - matte gray")
    if gray:
        gray.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.258,.311,.275,1.)
    if view=="use":
        a=plain("Photo only vellum cream paper",(.845,.789,.675),.87)
        page("Photo only loaded A6 sheet",a,13.728)
        page("Photo only punched A6 sample",a,.055,(108.,45.),math.radians(-20),True)
    if view=="pressed":
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(PRESS)
                if k:k.value=1.
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(file)
    bpy.ops.render.render(write_still=True)

def main(rev,action,*args):
    out=destination(rev)
    if action=="build" and not args:return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|pressed [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
