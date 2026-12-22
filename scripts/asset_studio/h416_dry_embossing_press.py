"""H416 / Loma: desktop dry paper embossing press.
Class diameter and entry opening reference: Trodat Ideal Seal 970041, 40 mm.
https://www.trodat.net/int/en/products/b2c/c1/at-work/c2/trodat-seal-presses
Original decorative six-petal floral rosette, never any legal or official seal.
Opposing complementary dies deform modeled cardstock geometrically. No ink,
capacity, force or durability claim; the proof card is staging only.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|pressed [px] [spp]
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

ASSET="H416"
FOOTING="01 Heavy dark fern footplate"
BODY="02 Sculpted open throat cast frame"
LEVER="03 Clay cambered pressing lever"
LOW="04 Lower positive rosette die"
HIGH="05 Upper complementary rosette die"
RAM="06 Guided cylindrical plunger"
CAM="07 Machined pressure follower"
AXLE="08 Continuous lever pin"
PADS=("09 Fixed left rubber seat","10 Fixed right rubber seat","11 Rear left rubber seat","12 Rear right rubber seat")
PIVOTS=("13 Left lever journal","14 Right lever journal")
MSTEEL="Forest green baked casting"
MARM="Chestnut powder over formed steel"
MDIE="Champagne satin die bronze"
MRAM="Nickel plated compression rod"
MRUBBER="Warm charcoal rubber"
DOC="Paper thickness geometric nominal"
K="Squeeze lever to emboss"
OXY=-29.60
DIE=20.55
PAGE=.218
CY=26.32
CZ=58.55
CAM_Z=62.18
PHEAD=CAM_Z-.154
ANG=math.radians(8.1)
STROKE=-(OXY-CY)*math.tan(ANG)-(CAM_Z-CZ)*(1/math.cos(ANG)-1)
GU=5.12
PR=4.93
XR=1.96
AB=2.135

def predict():
    M={FOOTING:MSTEEL,BODY:MSTEEL,LEVER:MARM,LOW:MDIE,HIGH:MDIE,RAM:MRAM,CAM:MRAM,AXLE:MDIE}
    M.update({n:MRUBBER for n in PADS});M.update({n:MARM for n in PIVOTS})
    return M

def plain(name,col,r,mt=0.):
    a=bpy.data.materials.new(name);a.use_nodes=True;a.diffuse_color=(*col,1)
    N=a.node_tree.nodes["Principled BSDF"].inputs
    N["Base Color"].default_value=(*col,1);N["Roughness"].default_value=r;N["Metallic"].default_value=mt
    return a

def finish(out):
    rng=np.random.default_rng(416324)
    t=lattice(rng,33);m=lattice(rng,198);f=lattice(rng,628)
    C=(1+.042*t+.026*m+.010*f)[...,None]*np.array([.522,.255,.161],np.float32)
    return material(out,MARM,C,.57+.028*m+.019*t,.0084*m+.0021*f,133.)

def rr(w,l,r,n=18):
    A=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        p=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        A.extend(np.c_[sx*(w/2-r)+r*np.cos(p),sy*(l/2-r)+r*np.sin(p)])
    return np.asarray(A)

def block(pro,xy=(0.,0.)):
    R=[]
    for w,d,r,z in pro:
        Q=rr(w,d,r)+np.array(xy)
        R.append(np.c_[Q,np.full(len(Q),z)])
    return np.asarray(R)

def pad_box(w,d,r,center,z,h,b=.8):
    return block(((w-2*b,d-2*b,r-b,z),(w,d,r,z+b),(w,d,r,z+h-b),(w-2*b,d-2*b,r-b,z+h)),center)

def cat(P,n=5):
    res=[]
    for i in range(len(P)):
        a,b,c,d=[P[(i+k)%len(P)] for k in (-1,0,1,2)]
        for t in np.arange(n)/n:
            res.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return np.asarray(res)

def frame_rows():
    pts=np.array([(-55.8,7.04),(-57.42,9.44),(-53.8,12.80),(-47.0,15.40),(-35.5,16.82),
      (-21.0,16.42),(-7.0,16.3),(11.6,17.6),(22.4,20.8),(28.4,27.0),(30.04,33.6),
      (28.9,39.42),(25.55,42.90),(18.36,45.05),(7.87,44.79),(-5.12,42.93),
      (-18.7,41.8),(-29.41,42.26),(-38.62,42.74),(-43.41,44.33),(-44.19,48.21),
      (-40.27,51.22),(-31.33,52.12),(-17.13,54.52),(-6.58,57.18),(4.68,60.19),
      (16.46,63.00),(26.96,63.64),(37.14,63.23),(46.07,60.13),(51.99,54.6),
      (55.09,47.4),(56.58,39.12),(55.50,31.29),(52.60,24.89),(48.15,19.37),
      (44.81,15.28),(43.76,11.46),(38.63,8.13),(31.13,6.35),(11.30,5.96),
      (-18.78,6.20),(-41.85,6.41),(-51.72,6.25)])
    Q=cat(pts)
    tangent=np.roll(Q,-1,axis=0)-np.roll(Q,1,axis=0)
    N=np.c_[tangent[:,1],-tangent[:,0]];N/=np.linalg.norm(N,axis=1)[:,None]
    # The right-hand normal points into the clockwise outline.
    R=[]
    for x,o in ((-25.43,.98),(-25.13,.37),(-24.70,.102),(-24.02,0.),
                (24.02,0.),(24.70,.102),(25.13,.37),(25.43,.98)):
        p=Q+o*N
        R.append(np.c_[np.full(len(p),x),p])
    return np.asarray(R)

def cylinder(c,pro,n=128):
    a=np.arange(n)*math.tau/n
    return np.asarray([np.c_[c[0]+r*np.cos(a),c[1]+r*np.sin(a),np.full(n,z)] for r,z in pro])

def xpos(r,X):
    return np.asarray(r)[...,[2,0,1]]+np.array([0.,CY,CZ]) if X else np.asarray(r)[...,[2,0,1]]

def turn(P):
    Q=np.asarray(P).copy();c,s=math.cos(ANG),math.sin(ANG)
    y=Q[...,1].copy()-CY;z=Q[...,2].copy()-CZ
    Q[...,1]=CY+c*y-s*z;Q[...,2]=CZ+s*y+c*z
    return Q

def down(P):return np.asarray(P)-np.array([0.,0.,STROKE])

def lever_rows():
    O=[]
    for i,(d,z) in enumerate(((2.1,0.),(.85,.31),(.20,1.26),(0.,2.33),(.34,6.27),
              (.85,8.17),(1.80,9.02),(2.94,9.25))):
        Q=rr(58.20-2*d,115.5-2*d,14.3-d,20)
        x,y=Q.T;y=y-12.90
        p=np.clip((y+66)/98.,0.,1.);x=x*(.50+.50*p*p*(3-2*p))
        surface=66.65+.061*(CY-y)+.59*(1-(x/31)**2)+z+i/7*.32
        O.append(np.c_[x,y,surface])
    return np.asarray(O)

def pivot_rows(x):
    a=np.arange(104)*math.tau/104;Y=np.cos(a);Z=np.sin(a)
    R=[]
    for p,r,s,f in ((-1.32,6.48,7.39,.80),(-1.14,6.93,8.05,.80),(-.85,7.17,8.37,.80),
                   (.85,7.17,8.37,.80),(1.14,6.93,8.05,.80),(1.32,6.48,7.39,.80),
                   (1.32,AB+.11,AB+.11,0.),(.99,AB,AB,0.),(-.99,AB,AB,0.),(-1.32,AB+.11,AB+.11,0.)):
        R.append(np.c_[np.full(len(a),x+p),CY+r*Y,CZ+f+s*Z])
    return np.asarray(R)

def design(r,t):
    petal=8.95+2.15*np.cos(6*t)+.33*np.cos(12*t)
    inner=.385*np.exp(-((r-petal)/.48)**2)
    stamen=.255*np.exp(-((r-3.21)/.45)**2)
    ripple=.186*np.exp(-((r-(12.35+.69*np.cos(6*t)))/.40)**2)*np.clip(.5+.60*np.cos(6*t+.51),0,1)
    border=.276*np.exp(-((r-16.47)/.34)**2)+.157*np.exp(-((r-18.91)/.285)**2)
    seeds=.198*np.exp(-((r-14.43)/.44)**2)*np.maximum(np.cos(12*t),0)**12
    return inner+stamen+ripple+border+seeds

def die_rows(up):
    a=np.arange(168)*math.tau/168
    R=[]
    scale=np.linspace(.21,19.58,92)
    if up:
        for r in scale:
            z=DIE+PAGE+STROKE+design(r,a)
            R.append(np.c_[r*np.cos(a),OXY+r*np.sin(a),z])
        for r,dz in ((19.87,.08),(20.04,.34),(20.04,4.14),(19.82,4.48),(19.27,4.75),
            (17.24,4.95),(12.81,5.06),(9.28,5.06)):
            R.append(np.c_[r*np.cos(a),OXY+r*np.sin(a),np.full(len(a),DIE+PAGE+STROKE+dz)])
    else:
        for r,z in ((17.0,14.72),(18.86,15.18),(19.72,15.74),(19.98,16.52),
                   (20.04,19.52),(19.92,20.08),(19.79,20.40)):
            R.append(np.c_[r*np.cos(a),OXY+r*np.sin(a),np.full(len(a),z)])
        for r in scale[::-1]:
            z=DIE+design(r,a)
            R.append(np.c_[r*np.cos(a),OXY+r*np.sin(a),z])
    return np.asarray(R)

def arrays(R,ring=False,center=False,split=0):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];UV=[]
    cap=lambda i:(.5+P[i,0]/132.,.5+P[i,1]/145.)
    if not ring:
        F.append(tuple(reversed(range(n))));UV.extend(cap(i) for i in F[-1])
    for i in range(j if ring else j-1):
        v=(i+1)%j
        for m in range(n):
            k=(m+1)%n
            face=(i*n+m,i*n+k,v*n+k,v*n+m)
            tex=((i/j,m/n),(i/j,(m+1)/n),((i+1)/j,(m+1)/n),((i+1)/j,m/n))
            # Opposite traverse directions require opposite index diagonals
            # to give the paired die profiles the SAME physical triangles.
            pieces=((0,1,2),(0,2,3)) if split==1 else ((0,1,3),(1,2,3)) if split==-1 else ((0,1,2,3),)
            for q in pieces:
                F.append(tuple(face[h] for h in q));UV.extend(tex[h] for h in q)
    if not ring:
        F.append(tuple((j-1)*n+m for m in range(n)));UV.extend(cap(i) for i in F[-1])
    if center:
        q=np.r_[P,R[[0,-1]].mean(axis=1)]
        F=F[1:-1];UV=UV[n:-n]
        for i in range(n):
            t=(i+1)%n
            for f in ((j*n,t,i),(j*n+1,(j-1)*n+i,(j-1)*n+t)):
                F.append(f);UV.extend((.5+q[k,0]/132.,.5+q[k,1]/145.) for k in f)
        P=q
    return P,F,UV

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def mesh(n,R,mat=None,ring=False,alt=None):
    smooth=(n!=BODY)
    split=1 if n==HIGH else -1 if n==LOW else 0
    P,F,U=arrays(R,ring,n==LEVER,split)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source "+n)
    if mat:
        m.materials.append(mat)
        m.uv_layers.new(name="Loma true surface UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for p in m.polygons:p.material_index=0;p.use_smooth=smooth and (len(p.vertices)==4 or n in (LEVER,LOW,HIGH) and len(p.vertices)==3)
    recalc(m)
    ob=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(ob)
    if alt is not None:
        A=arrays(alt,ring,n==LEVER,split)[0]
        ob.shape_key_add(name="Basis");k=ob.shape_key_add(name=K)
        k.data.foreach_set("co",(A*.001).astype(np.float32).ravel());k.value=0.
    return ob

def bore(o,R,mat):
    a=mesh("Temporary machined clearance",R)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    b=o.modifiers.new("Through bore","BOOLEAN");b.object=a;b.solver="EXACT"
    bpy.ops.object.modifier_apply(modifier=b.name);bpy.data.objects.remove(a,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for f in o.data.polygons:f.material_index=0
    recalc(o.data)

def assemble(out):
    G=plain(MSTEEL,(.180,.232,.172),.50,.38)
    B=plain(MDIE,(.537,.427,.272),.338,.71)
    S=plain(MRAM,(.444,.434,.405),.308,.80)
    T=plain(MRUBBER,(.066,.059,.058),.72)
    A=finish(out)
    mesh(FOOTING,block(((68.5,132.0,10.,1.14),(71.3,134.6,11.1,1.55),(72.5,135.8,11.5,2.88),
         (72.5,135.8,11.5,4.88),(71.8,135.06,11.21,6.15),(69.4,132.1,10.1,7.35)),(0.,.91)),G)
    o=mesh(BODY,frame_rows(),G)
    bore(o,cylinder((0.,OXY),((GU,36.9),(GU,57.7)),128),G)
    bore(o,xpos(cylinder((0.,0.),((AB,-26.8),(AB,26.8)),110),True),G)
    b=lever_rows();mesh(LEVER,b,A,alt=turn(b))
    for n,x in zip(PIVOTS,(-27.74,27.74)):
        a=pivot_rows(x);mesh(n,a,A,True,turn(a))
    for n,up in ((LOW,False),(HIGH,True)):
        LL=die_rows(up)
        mesh(n,LL,B,alt=down(LL) if up else None)
    d=DIE+PAGE+STROKE
    a=cylinder((0.,OXY),((6.41,d+3.79),(6.55,d+4.89),(5.84,d+5.72),(PR,d+6.62),
           (PR,61.36),(4.74,61.78),(4.45,PHEAD)))
    mesh(RAM,a,S,alt=down(a))
    a=cylinder((0.,OXY),((4.9,CAM_Z),(5.39,CAM_Z+.18),(5.66,CAM_Z+.64),
                         (5.71,70.40),(5.57,71.83)))
    mesh(CAM,a,S,alt=turn(a))
    q=cylinder((0,0),((1.55,-31.00),(2.53,-30.86),(2.82,-30.60),(2.69,-30.29),
         (XR,-30.15),(XR,30.15),(2.69,30.29),(2.82,30.60),(2.53,30.86),(1.55,31.00)))
    mesh(AXLE,xpos(q,True),B)
    for n,(x,y) in zip(PADS,((-26,-56),(26,-56),(-26,56),(26,56))):
        mesh(n,pad_box(11.38,9.17,3.75,(x,y),0.,1.48,.46),T)
    bpy.context.scene[DOC]=PAGE

def destination(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from house-building main")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def geom(ob,want,mode):
    s=[i.material for i in ob.material_slots]
    if len(s)!=1 or s[0] is None or s[0].name!=want or not ob.data.uv_layers or \
       {i.material_index for i in ob.data.polygons}!={0}:raise ValueError("Bad material or UV "+ob.name)
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=e.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(ob.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not x.is_manifold for x in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not x.is_manifold or not x.is_contiguous for x in b.edges)
    tiny=sum(x.calc_area()<1e-14 for x in b.faces);v=b.calc_volume(signed=True)
    if f or tiny or v<=0:raise ValueError("Bad reopened geometry "+str((ob.name,f,tiny,v)))
    P=np.asarray([tuple(x.co) for x in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,O,D,l):
    p,_,_,x=T.ray_cast(Vector(O)*.001,Vector(D).normalized(),l*.001)
    return None if p is None else x*1000.

def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=predict()
    if set(O)!=set(E):raise ValueError("Part set changed "+str(set(O)^set(E)))
    P={n:geom(o,E[n],mode) for n,o in O.items()}
    M={}
    for n in (LEVER,HIGH,RAM,CAM,*PIVOTS):
        k=O[n].data.shape_keys
        if k is None or k.key_blocks.get(K) is None or abs(k.key_blocks[K].value)>1e-5:raise ValueError("Default pose not open "+n)
        M[n]=k.key_blocks[K]
    if max(abs(min(P[n][0][:,2])) for n in PADS)>.01 or not 72.40<np.ptp(P[FOOTING][0][:,0])<72.60:
        raise ValueError("Missing real foot contact or wrong world scale")
    body=P[BODY][1];low=P[LOW][1];axle=P[AXLE][1]
    if not low.overlap(body) or not body.overlap(P[FOOTING][1]) or body.overlap(axle):
        raise ValueError("Incompatible frame, rest die plate or hinge shaft")
    if ray(body,(0.,OXY,36.),(0,0,1),24) is not None:
        raise ValueError("Guided plunger hole does not actually open")
    reports=[]
    for pose in (0.,.5,1.):
        for k in M.values():k.value=pose
        bpy.context.view_layer.update()
        T={n:geom(O[n],E[n],mode)[1] for n in M}
        if T[HIGH].overlap(low) or T[RAM].overlap(body) or T[LEVER].overlap(body):
            raise ValueError("Body, travel spindle or complementary die interference "+str(pose))
        if not T[CAM].overlap(T[LEVER]) or not T[RAM].overlap(T[HIGH]):
            raise ValueError("Uncoupled arm follower or die plunger")
        for n in PIVOTS:
            if axle.overlap(T[n]) or not T[LEVER].overlap(T[n]):raise ValueError("Lever lost a true pivot seat")
        heights=[];gap_set=[]
        for a in np.linspace(.012,math.tau+.012,30,endpoint=False):
            petal=8.95+2.15*math.cos(6*a)+.33*math.cos(12*a)
            for r in (1.3,3.22,5.64,8.75,9.5,10.60,12.50,14.41,16.47,18.91,petal):
                x=r*math.cos(a);y=OXY+r*math.sin(a)
                L=ray(low,(x,y,23.),(0,0,-1),7.)
                H=ray(T[HIGH],(x,y,18.),(0,0,1),16.)
                if L is None or H is None:raise ValueError("A physical die fails to cover a rosette area")
                h=23.-L;gap=H+18.-h
                if not abs(gap-(PAGE+STROKE*(1-pose)))<.021:
                    raise ValueError("Male and female relief not complementary "+str((pose,x,y,gap)))
                heights.append(h-DIE);gap_set.append(gap)
        if max(heights)-min(heights)<.322:raise ValueError("Relief physically too shallow")
        g=[]
        for a in np.linspace(.01,math.tau+.01,24,endpoint=False):
            c,s=math.cos(a),math.sin(a)
            r=ray(body,(0,OXY,46.8),(c,s,0),7.0);d=ray(T[RAM],(0,OXY,46.8),(c,s,0),7.0)
            if r is None or d is None or not .163<r-d<.22:
                raise ValueError("Wrong actual shaft clearance "+str((pose,r,d)))
            g.append(r-d)
        h=ray(T[CAM],(0,OXY,42),(0,0,1),23.)
        t=ray(T[RAM],(0,OXY,69),(0,0,-1),22.)
        if h is None or t is None or not .095<h+t-27.<.172:
            raise ValueError("Cam doesn't follow actual ram "+str((pose,h,t)))
        reports.append(dict(pressed=pose,die_probe_count=len(gap_set),working_paper_gap_mm=[min(gap_set),max(gap_set)],
                     max_relief_mm=max(heights),radial_spindle_clearance_mm=[min(g),max(g)],cam_freeplay_mm=h+t-27.))
    report=dict(status="passed",format=mode,parts=len(P),passes=reports,stroke_mm=STROKE,nominal_stamp_diameter_mm=40.,
                scope="Geometric paired dies only; not physical emboss force, true stock behavior or manufacturing.")
    with (out/("h416-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def proof():
    M=plain("Photo only dry deckled paper",(.796,.714,.560),.79)
    a=np.arange(168)*math.tau/168;c=np.cos(a);s=np.sin(a)
    R=[]
    for layer in (0,1):
        for p in np.linspace(.01,1.,92)[::(1 if layer else -1)]:
            rad=1/((np.abs(c)/30.)**10+(np.abs(s)/25.)**10)**.1
            r=p*rad
            z=(.34+1.15*design(r,a) if layer else .074+0*r)
            R.append(np.c_[r*c+63.,r*s-48.,z])
    # Reorder outer bottom, then bottom center cap is the first ring of a separate small fan.
    R=R[91::-1]+R[92:][::-1]
    mesh("Photo only floral relief proof",np.asarray(R),M)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((-.188,-.231,.203),(0.,-.015,.038),.215),
       "detail":((.070,-.189,.082),(.001,-.025,.029),.125),
       "use":((-.162,-.232,.233),(.022,-.021,.032),.247),
       "pressed":((-.116,-.195,.070),(0.,-.028,.034),.151)}
    p,t,s=V[view];img=out/(mode+"-"+view+"-"+w+".png")
    if img.exists():raise FileExistsError(img)
    sc=load(out,ASSET,mode)
    if view=="use":proof()
    if view=="pressed":
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(K)
                if k:k.value=1.
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.002
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.311,.298,.255,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(img);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=destination(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|pressed [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
