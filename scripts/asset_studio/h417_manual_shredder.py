"""H417 / Tova: manual A6 desk paper shredder with lift-off head.
Class/form reference: Ohm Electric hand model HS-118B; Muji A6 113 mm entry
https://www.ohm-electric.co.jp/pdf/catalog/20170119_shredder_catalog.pdf#page=7
https://www.muji.com/public/media/jp/doc/item/01_4549738915430_00001.pdf
Original sand console and translucent sage waste bin, opposite paired rollers,
counter-turn crank, actual protected feed/discharge path. Desktop visualization
only; no shredding behavior, paper capacity, safety rating or secure disposal claim.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|service [px] [spp]
"""
import math,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H417"
BIN="01 Smoked sage translucent waste bin"
CAP="02 Sand molded slotted head shell"
PAN="03 Lower head cradle with discharge aperture"
ARM="04 Champagne side crank lever"
HANDLE="05 Leather brown turning grip"
B1="06 Front continuous roller shaft"
B2="07 Rear continuous hand-driven shaft"
S1="08 Front axial stack of round profiles"
S2="09 Rear staggered axial stack of round profiles"
GUIDEF="10 Feed guide front lip"
GUIDER="11 Feed guide rear lip"
COG1="12 Driven gear"
COG2="13 Input gear"
DECALS="14 Feed direction insert"
FOOTS=("15 Front left soft foot","16 Front right soft foot","17 Rear left soft foot","18 Rear right soft foot")
BUSHES=tuple(f"{20+i:02d} Steel guide bearing" for i in range(4))
MOUNTS=("24 Left bearing cradle mount","25 Right bearing cradle mount")
LIFT="Lift complete head 37 mm"
TURN="Rotate crank one quarter"
PLASTIC="Warm eggshell molding"
BINMAT="Sage smoked transparent copolyester"
FRAME="Dense charcoal olive cradle"
METAL="Soft brushed bronze"
SPINDLE="Satin tool gray"
KNOB="Brown cork rubber"
SOFT="Charcoal desk feet"
MARK="Warm oxide marking"
CY=8.51
RY=(-CY,CY)
CZ=116.18
PITCH=6.16
CUTR=9.20
THICK=1.72
CORE=4.04
FEED_Y=-.82
SLOT_W=114.10
SLOT_D=2.75
DRIVE_RADIUS=40.85
PHI=-math.radians(136)
GRIP_CENTER=(CY+DRIVE_RADIUS*math.cos(PHI),CZ+DRIVE_RADIUS*math.sin(PHI))
SHIFT=np.array([0.,0.,37.])

def expects():
    R={BIN:BINMAT,CAP:PLASTIC,PAN:FRAME,ARM:METAL,HANDLE:KNOB,
       B1:SPINDLE,B2:SPINDLE,S1:SPINDLE,S2:SPINDLE,GUIDEF:FRAME,GUIDER:FRAME,
       COG1:METAL,COG2:METAL,DECALS:MARK}
    R.update({k:SOFT for k in FOOTS});R.update({k:METAL for k in BUSHES});R.update({k:FRAME for k in MOUNTS})
    return R

def plain(name,c,r,metal=0.):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    n=m.node_tree.nodes["Principled BSDF"].inputs
    n["Base Color"].default_value=(*c,1);n["Roughness"].default_value=r;n["Metallic"].default_value=metal
    return m

def almond(out):
    rng=np.random.default_rng(41754)
    t=lattice(rng,35);f=lattice(rng,191);g=lattice(rng,581)
    C=(1+.046*t+.028*f+.008*g)[...,None]*np.array([.665,.596,.469],np.float32)
    return material(out,PLASTIC,C,.50+.044*f+.012*t,.0058*f+.0016*g,171.)

def squircle(w,d,r,n=19):
    P=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        z=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        P.extend(np.c_[u*(w/2-r)+r*np.cos(z),v*(d/2-r)+r*np.sin(z)])
    return np.asarray(P)

def xy_rows(Q,XY=(0.,0.)):
    Z=[]
    for w,d,r,z in Q:
        a=squircle(w,d,r)+np.array(XY)
        Z.append(np.c_[a,np.full(len(a),z)])
    return np.asarray(Z)

def box(w,d,r,XY,z,t,k=.62):
    return xy_rows(tuple((w-2*p,d-2*p,r-p,z+q) for p,q in ((k,0),(.33*k,.16*k),(0.,k),(0.,t-k),(.33*k,t-.16*k),(k,t))),XY)

def bin_rows():
    return xy_rows(((145.4,84.5,12.9,1.14),(150.0,87.8,13.7,1.59),(153.2,89.7,14.2,2.68),
       (154.07,90.18,14.31,4.13),(163.39,97.52,15.2,93.9),(165.10,99.03,15.50,98.38),
       (165.0,98.98,15.48,99.94),(162.9,97.12,14.77,100.35),(162.80,97.04,14.75,102.20),
       (161.95,96.31,14.32,103.18),(159.94,94.32,13.30,103.19),(159.45,93.82,13.1,102.62),
       (159.27,93.74,13.09,99.40),(151.35,86.56,12.48,7.30),(149.68,85.03,11.81,5.28),
       (147.27,82.93,10.86,4.36),(145.40,81.12,9.91,4.16)))

def hood_rows():
    return xy_rows(((149.4,85.3,10.0,126.26),(154.1,90.0,11.37,125.94),
       (158.31,93.47,12.68,124.40),(160.52,95.46,13.91,119.1),(163.2,97.55,14.48,108.4),
       (164.22,98.18,14.91,104.6),(164.45,98.44,15.06,102.02),(165.25,99.30,15.52,101.71),
       (167.81,101.43,16.52,101.71),(170.17,103.52,17.36,102.98),(171.29,104.8,17.68,106.42),
       (171.56,105.1,17.9,122.91),(170.61,104.56,17.67,130.29),(168.86,103.09,17.02,134.61),
       (165.37,100.9,16.1,138.54),(160.19,96.31,14.59,140.85),(154.92,91.77,13.14,141.74)))

def xround(profile,y,z,n=100,rot=0.,teeth=0):
    base=np.arange(n)*math.tau/n
    a=base+rot;Y=np.cos(a);Z=np.sin(a)
    rough=(.5+.5*np.cos(teeth*base))**1.90 if teeth else 0.
    P=[]
    for piece in profile:
        x,r=piece[:2]
        b=r+(piece[2] if len(piece)>2 else 0.)*rough
        P.append(np.c_[np.full(n,x),y+b*Y,z+b*Z])
    return np.array(P)

def ring(x0,x1,y,z,inner,outer,n=88):
    pr=((x0+.17,outer-.37),(x0+.29,outer-.10),(x0+.60,outer),
        (x1-.60,outer),(x1-.29,outer-.10),(x1-.17,outer-.37),
        (x1-.17,inner+.11),(x1-.46,inner),(x0+.46,inner),(x0+.17,inner+.11))
    return xround(pr,y,z,n)

def roller(i):
    Y=RY[i]
    xs=(-53.90+i*PITCH*.5)+PITCH*np.arange(18)
    # Representational rounded profiles are intentionally not manufacturing cutter drawings.
    for j,x in enumerate(xs):
        t=THICK/2
        yield xround(((x-t,8.5),(x-t+.13,8.89,.06),(x-t+.30,CUTR,.11),
                      (x+t-.30,CUTR,.11),(x+t-.13,8.89,.06),(x+t,8.5)),Y,CZ,90,
                     .13*j+.17*i,11)

def crank_rows():
    Y0,Z0=GRIP_CENTER
    B=np.array([Y0-CY,Z0-CZ]);B/=np.linalg.norm(B)
    N=np.array([-B[1],B[0]])
    P=[]
    for xx,w,d,l in ((86.18,14.14,54.43,1.20),(86.58,15.20,55.48,0.5),(87.23,15.62,55.99,0),
                       (91.17,15.62,55.99,0),(91.91,15.20,55.48,.5),(92.49,14.14,54.43,1.2)):
        A=squircle(d,w, min(w/2-.1,5.7-l))
        R=(A[:,0]+DRIVE_RADIUS/2)[:,None]*B+A[:,1,None]*N
        P.append(np.c_[np.full(len(R),xx),CY+R[:,0],CZ+R[:,1]])
    return np.asarray(P)

def spin(P,Y,a):
    P=np.asarray(P).copy();c,s=math.cos(a),math.sin(a)
    y=P[...,1].copy()-Y;z=P[...,2].copy()-CZ
    P[...,1]=Y+c*y-s*z;P[...,2]=CZ+s*y+c*z
    return P

def data(R,ring=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];U=[]
    cap=lambda k:(.5+P[k,0]/178.,.5+P[k,1]/110.)
    if not ring:
        F.append(tuple(reversed(range(n))));U.extend(cap(k) for k in F[-1])
    for i in range(j if ring else j-1):
        v=(i+1)%j
        for k in range(n):
            h=(k+1)%n;F.append((i*n+k,i*n+h,v*n+h,v*n+k))
            U.extend(((i/j,k/n),(i/j,(k+1)/n),((i+1)/j,(k+1)/n),((i+1)/j,k/n)))
    if not ring:
        F.append(tuple((j-1)*n+k for k in range(n)));U.extend(cap(k) for k in F[-1])
    return P,F,U

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def obj(name,R,mat=None,ring=False):
    PP=[];F=[];U=[]
    for a in R:
        c,q,r=data(a,ring)
        F.extend(tuple(len(PP)+v for v in f) for f in q);PP.extend(c.tolist());U.extend(r)
    m=bpy.data.meshes.new(name);m.from_pydata((np.array(PP)*.001).tolist(),[],F)
    if m.validate():raise ValueError("Bad source geometry "+name)
    if mat:
        m.materials.append(mat);m.uv_layers.new(name="Tova measured UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    return o

def cut(o,rows,mat):
    c=obj("Temporary cutter free volume",[rows])
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new("Actual open slot","BOOLEAN");m.solver="EXACT";m.object=c
    bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(c,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for f in o.data.polygons:f.material_index=0
    recalc(o.data)

def addkey(o,key,P):
    if not o.data.shape_keys:o.shape_key_add(name="Basis")
    m=o.shape_key_add(name=key)
    m.data.foreach_set("co",(np.asarray(P)*.001).astype(np.float32).ravel());m.value=0.

def shape(o,fn):
    P=np.asarray([tuple(v.co) for v in o.data.vertices])*1000.
    addkey(o,LIFT,P+SHIFT)
    if fn is not None:addkey(o,TURN,fn(P))

def build_scene(out):
    A=almond(out);G=plain(FRAME,(.144,.181,.141),.51)
    S=plain(SPINDLE,(.420,.426,.405),.33,.77)
    M=plain(METAL,(.495,.391,.239),.34,.65);K=plain(KNOB,(.240,.136,.097),.67)
    T=plain(SOFT,(.073,.070,.064),.73);D=plain(MARK,(.445,.155,.096),.49)
    B=plain(BINMAT,(.437,.542,.470),.225)
    b=B.node_tree.nodes["Principled BSDF"].inputs
    b["Transmission Weight"].default_value=.93;b["IOR"].default_value=1.46
    obj(BIN,[bin_rows()],B)
    head=obj(CAP,[hood_rows()],A)
    cut(head,box(122.,13.48,4.11,(0.,FEED_Y),139.45,6.0,.88),A)
    cut(head,box(SLOT_W,SLOT_D,.94,(0.,FEED_Y),121.63,24.5,.30),A)
    cut(head,xround(((78.0,4.76),(88.0,4.76)),CY,CZ,100),A)
    shape(head,None)
    cradle=obj(PAN,[box(158.0,89.62,12.28,(0.,.46),101.39,6.44,1.03)],G)
    cut(cradle,box(122.26,34.7,3.08,(0.,.43),97.8,15.0,.50),G)
    shape(cradle,None)
    for n,x,y in zip(BUSHES,(-67.,67.,-67.,67.),(RY[0],RY[0],RY[1],RY[1])):
        o=obj(n,[ring(x-4.10,x+4.10,y,CZ,4.32,7.21)],M,True)
        shape(o,None)
    for n,x in zip(MOUNTS,(-70.4,70.4)):
        f=obj(n,[box(15.5,35.65,3.65,(x,0.),106.41,4.87,.72)],G);shape(f,None)
    for i,(shaft,scroll,gear) in enumerate(((B1,S1,COG1),(B2,S2,COG2))):
        y=RY[i];a=math.pi/2*(1 if i else -1)
        px0=-72.02;px1=88.03 if i else 73.18
        o=obj(shaft,[xround(((px0,3.75),(px0+.24,CORE),(px1-.24,CORE),(px1,3.75)),y,CZ)],S)
        shape(o,lambda P,y=y,a=a:spin(P,y,a))
        o=obj(scroll,list(roller(i)),S);shape(o,lambda P,y=y,a=a:spin(P,y,a))
        pro=((57.48,7.31,.43),(57.71,7.39,1.66),(58.12,7.39,1.66),(61.03,7.39,1.66),
             (61.43,7.39,1.66),(61.69,7.31,.43))
        q=xround(pro,y,CZ,168,rot=(0 if i else math.pi/14),teeth=14)
        # The gear sleeve is under the cap and models placement only.
        o=obj(gear,[q],M);shape(o,lambda P,y=y,a=a:spin(P,y,a))
    for n,c in ((GUIDEF,-4.31),(GUIDER,2.68)):
        R=xy_rows(((114.48,5.47,1.9,127.26),(115.46,5.66,2.0,128.0),
                   (116.19,5.60,1.97,132.4),(115.59,5.36,1.89,136.67)),(0.,c))
        o=obj(n,[R],G);shape(o,None)
    a=obj(ARM,[crank_rows()],M);shape(a,lambda P:spin(P,CY,math.pi/2))
    y,z=GRIP_CENTER
    r=xround(((91.41,5.72),(92.92,7.10),(95.96,7.84),(104.12,8.22),
               (112.0,7.81),(116.54,7.03),(118.06,5.83),(118.79,4.25)),y,z)
    a=obj(HANDLE,[r],K);shape(a,lambda P:spin(P,CY,math.pi/2))
    for n,(x,y) in zip(FOOTS,((-55.,-32.),(55.,-32.),(-55.,32.),(55.,32.))):
        obj(n,[box(14.1,10.8,3.88,(x,y),0.,1.53,.42)],T)
    arrows=[]
    for x in (-36.,0.,36.):
        arrows.append(box(9.02,1.12,.54,(x,-13.24),141.67,.19,.063))
        arrows.append(box(2.21,2.03,.94,(x,-15.17),141.67,.19,.063))
    a=obj(DECALS,arrows,D);shape(a,None)

def where(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from house-building main")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";build_scene(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def geom(o,mat,mode):
    a=[s.material for s in o.material_slots]
    if len(a)!=1 or a[0] is None or a[0].name!=mat or not o.data.uv_layers or \
        {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Material/UV import mismatch "+o.name)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);ev.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    a=sum(p.calc_area()<1.e-14 for p in b.faces);V=b.calc_volume(signed=True)
    if f or a or V<=0:raise ValueError("Invalid reopened solid "+str((o.name,f,a,V)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,O,D,l):
    hit,_,_,x=T.ray_cast(Vector(O)*.001,Vector(D).normalized(),l*.001)
    return None if hit is None else x*1000.

def verify(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expects()
    if set(O)!=set(E):raise ValueError("Unexpected reopened parts "+str(set(O)^set(E)))
    G={n:geom(o,E[n],mode) for n,o in O.items()}
    if not 164.94<np.ptp(G[BIN][0][:,0])<165.16 or max(abs(min(G[n][0][:,2])) for n in FOOTS)>.01:raise ValueError("Wrong calibrated width or feet")
    mats=O[BIN].data.materials[0].node_tree.nodes
    glass=next((n for n in mats if n.type=="BSDF_PRINCIPLED"),None)
    if glass is None or glass.inputs["Transmission Weight"].default_value<.74:raise ValueError("Translucent bin PBR layer was lost")
    H=G[CAP][1];P=G[PAN][1];B=G[BIN][1]
    if B.overlap(H):raise ValueError("Lift-off skirt interferes with actual bin")
    for x in (-55.8,-52.5,-37.,-19.,0.,19.,37.,52.5,55.8):
        if ray(H,(x,FEED_Y,145),(0,0,-1),23.) is not None or ray(P,(x,FEED_Y,111),(0,0,-1),16.) is not None:
            raise ValueError("Actual A6 feed/discharge cut is obstructed "+str(x))
        h=ray(B,(x,FEED_Y,102),(0,0,-1),101.)
        if h is None or not 97.80<h<97.88:raise ValueError("Waste box not hollow through working path")
    width=[]
    for x in np.linspace(-53,53,17):
        l=ray(H,(x,FEED_Y,134),(0,-1,0),8.);r=ray(H,(x,FEED_Y,134),(0,1,0),8.)
        if l is None or r is None or not 2.70<l+r<2.80:raise ValueError("Actual feed slot width off design")
        width.append(l+r)
    for i,n in enumerate(MOUNTS):
        mount=G[n][1]
        if not mount.overlap(P) or not all(mount.overlap(G[BUSHES[j]][1]) for j in (i,i+2)):
            raise ValueError("Reopened bearings not registered to head cradle")
    D=G[B2][1]
    if ray(H,(77.,CY,CZ),(1,0,0),12) is not None or D.overlap(H):
        raise ValueError("Actual output axle cannot run through side housing")
    rot={B1,B2,S1,S2,COG1,COG2,ARM,HANDLE}
    lift=set(O)-{BIN,*FOOTS}
    if set(rot)-lift:raise ValueError("Expected complete driven head")
    for n,o in O.items():
        k=o.data.shape_keys
        if n in lift and (k is None or k.key_blocks.get(LIFT) is None or abs(k.key_blocks[LIFT].value)>1e-6):
            raise ValueError("Lift-off head channels disconnected")
        if n in rot and (k is None or k.key_blocks.get(TURN) is None or abs(k.key_blocks[TURN].value)>1e-6):
            raise ValueError("Crank movement channel missing")
    result=[]
    for turn in (0.,1.):
        for n in rot:O[n].data.shape_keys.key_blocks[TURN].value=turn
        bpy.context.view_layer.update()
        M={n:geom(O[n],E[n],mode) for n in rot}
        if M[S1][1].overlap(M[S2][1]) or M[S1][1].overlap(M[B2][1]) or M[S2][1].overlap(M[B1][1]):
            raise ValueError("Paired staggered rollers interfere")
        if not M[ARM][1].overlap(M[HANDLE][1]) or not M[ARM][1].overlap(M[B2][1]):
            raise ValueError("Loose manual motion or crank")
        AA=M[HANDLE][0][:,1:3].mean(axis=0)-np.array([CY,CZ])
        if abs(np.linalg.norm(AA)-DRIVE_RADIUS)>.16:raise ValueError("Crank grip lost its correct sweep")
        result.append(AA.tolist())
    for n in rot:O[n].data.shape_keys.key_blocks[TURN].value=0.
    for n in lift:O[n].data.shape_keys.key_blocks[LIFT].value=1.
    bpy.context.view_layer.update()
    LL={n:geom(O[n],E[n],mode) for n in (CAP,PAN,ARM,S1,S2)}
    gap=LL[PAN][0][:,2].min()-G[BIN][0][:,2].max()
    if any(abs(LL[n][0][:,2].max()-G[n][0][:,2].max()-37.)>.023 for n in LL) or not 34.99<gap<35.65:
        raise ValueError("Working discharge and service lift poorly aligned")
    report=dict(status="passed",format=mode,parts=len(O),feed_nominal_width_mm=SLOT_W,nominal_a6_sheet_mm=[105,148],
                protected_entry_transverse_mm=[min(width),max(width)],independent_rotating_groups=len(rot),
                crank_vectors_yz_mm=result,service_gap_mm=gap,geometric_only=True)
    with (out/("h417-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def garnish(sheet):
    rng=np.random.default_rng(417117);styles=[plain(f"Photo only receipt paper {i}",c,.88) for i,c in
        enumerate(((.811,.800,.742),(.646,.685,.630),(.819,.752,.581)))]
    for i in range(31):
        z=float(rng.uniform(5,18));a=float(rng.uniform(-math.pi,math.pi));w=float(rng.uniform(2.8,5.2));l=float(rng.uniform(13,61))
        Y=np.array([math.cos(a),math.sin(a)]);X=np.array([-Y[1],Y[0]])
        lim=np.array([62.,34.])-abs(Y)*l/2-w*.65*abs(X)
        x,y=lim*rng.uniform(-1,1,2)
        t=np.linspace(0,1,20);v=(t-.5)*l;Q=[]
        for j,k in enumerate(t):
            c=np.array([x,y])+v[j]*Y+w*.45*np.sin(k*math.tau)*X
            h=z+2.6*np.sin(k*math.pi)+.8*np.cos(k*math.tau)
            Q.append(np.c_[np.array([c-w*.5*X,c+w*.5*X,c+w*.5*X,c-w*.5*X]),np.array([h,h,h+.19,h+.19])])
        obj("Photo only disconnected paper ribbon "+str(i),[np.asarray(Q)],styles[i%3])
    if sheet:
        p=np.linspace(0,1,30);A=[]
        for t in p:
            y=FEED_Y+38*t**1.85;z=132.8+74*t
            A.append(np.array([[-52.50,y-.106,z],[52.50,y-.106,z],[52.50,y+.106,z],[-52.50,y+.106,z]]))
        obj("Photo only partly fed blank A6 sheet",[np.asarray(A)],styles[0])

def render(out,mode,view,w="1920",spp="64"):
    C={"hero":((.287,-.331,.318),(.014,-.006,.066),.306),
       "detail":((.172,-.187,.218),(.037,-.008,.125),.170),
       "use":((.281,-.318,.344),(.012,.003,.095),.318),
       "service":((.244,-.332,.342),(.014,-.001,.093),.332)}
    p,t,s=C[view];path=out/(mode+"-"+view+"-"+w+".png")
    if path.exists():raise FileExistsError(path)
    sc=load(out,ASSET,mode)
    if view in ("use","service"):garnish(view=="use")
    if view=="service":
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(LIFT)
                if k:k.value=1.
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.003
    mat=bpy.data.materials.get("Temporary - matte gray")
    if mat:mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.303,.287,.262,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=where(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|service [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
