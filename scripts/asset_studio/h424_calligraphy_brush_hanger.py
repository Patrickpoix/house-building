"""H424 / Yanhui: arched calligraphy brush drying rack and lift-out drip tray.
Class reference: https://en.shoyu-net.jp/collections/brush-hanger
Original laminated ash silhouette, rounded brass stations and celadon tray.
Brushes are temporary fit/render aids only. BLEND and GLB contain the rack only.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|refill [px] [spp]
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

ASSET="H424"
BASE="01 Quiet ash foundation with tray recess"
UPL="02 Bent ash left tower"
UPR="03 Bent ash right tower"
RAIL="04 Crowned ash top suspension beam"
TRAY="05 Removable celadon drip trough"
PADS=("11 Front left seating foot","12 Front right seating foot","13 Back left seating foot","14 Back right seating foot")
HOOKS=tuple(f"{6+i:02d} Round brass brush hook" for i in range(5))
KEY="Lift porcelain tray 22 mm"
WOOD="Warm natural ash"
GLAZE="Muted celadon drip glaze"
MET="Brushed mellow bronze"
RUB="Graphite soft support"
HOOK_X=(-88.,-44.,0.,44.,88.)
SY=-13.15
SR=1.54
SHIFT=22.0
RACK_PITCH=44.0
BRUSH_SPECS=((0,207.,11.59,37.7),(1,171.,9.07,33.1),(2,245.,14.21,44.7),
             (3,191.,10.1,36.1),(4,223.,12.39,40.2))

def catalog():
    D={BASE:WOOD,UPL:WOOD,UPR:WOOD,RAIL:WOOD,TRAY:GLAZE}
    D.update({n:MET for n in HOOKS});D.update({n:RUB for n in PADS})
    return D

def flat(name,col,r,metal=0.):
    a=bpy.data.materials.new(name);a.diffuse_color=(*col,1);a.use_nodes=True
    N=a.node_tree.nodes["Principled BSDF"].inputs
    N["Base Color"].default_value=(*col,1);N["Roughness"].default_value=r;N["Metallic"].default_value=metal
    return a

def ash(out):
    rng=np.random.default_rng(424313)
    n=RESOLUTION
    z=(np.arange(n,dtype=np.float32)+.5)/n
    u,v=z[None,:],z[:,None]
    d=lattice(rng,21);t=lattice(rng,184);f=lattice(rng,668)
    waves=v+.021*np.sin(math.tau*(1.16*u+.25))+.007*np.sin(math.tau*(2.83*u+.63*v))
    g=np.sin(math.tau*(29*waves+.219*d))
    bands=np.exp(-9*np.abs(np.sin(math.tau*(62*waves+.15*d))))*(.6+.4*t)
    col=(1+.073*g+.055*d+.021*t-.068*bands)[...,None]*np.array([.693,.530,.340],np.float32)
    return material(out,WOOD,col,.56+.029*t+.032*bands,.0079*g-.0092*bands+.0021*f,265.)

def celadon(out):
    r=np.random.default_rng(424449);g=lattice(r,24);p=lattice(r,252);f=lattice(r,634)
    c=(1+.049*g+.028*p-.037*np.maximum(f-1.48,0))[...,None]*np.array([.579,.654,.551],np.float32)
    A=material(out,GLAZE,c,.353+.036*p+.024*g,.0047*p+.0011*f,229.)
    S=A.node_tree.nodes["Principled BSDF"].inputs;S["Coat Weight"].default_value=.19;S["Coat Roughness"].default_value=.29
    return A

def rr(w,d,r,n=17):
    A=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        A.extend(np.c_[sx*(w/2-r)+r*np.cos(a),sy*(d/2-r)+r*np.sin(a)])
    return np.asarray(A)

def loft(pro,xy=(0.,0.)):
    Q=[]
    for w,d,r,z in pro:
        A=rr(w,d,r)+np.array(xy);Q.append(np.c_[A,np.full(len(A),z)])
    return np.asarray(Q)

def platform():
    return loft(((284.35,104.18,15.43,1.31),(288.21,107.68,16.83,1.72),
        (291.54,110.53,17.66,3.46),(293.73,112.19,18.36,5.84),(294.33,112.72,18.59,15.45),
        (293.64,112.14,18.31,16.93),(292.18,110.71,17.98,17.96),(290.23,109.,17.52,18.21)))

def bowl():
    return loft(((217.45,64.20,9.36,12.12),(220.81,67.30,10.45,12.71),
        (223.84,70.08,11.65,13.50),(225.46,71.51,12.14,14.69),
        (226.24,72.29,12.51,17.91),(228.54,74.60,13.36,18.18),(229.77,75.91,14.0,19.26),
        (229.74,75.88,13.98,20.46),(228.55,74.68,13.46,21.18),(224.78,70.87,11.99,21.30),
        (222.90,69.03,11.28,20.77),(221.34,67.51,10.67,19.64),
        (219.93,66.11,10.26,17.64),(218.12,64.29,9.37,16.83),
        (216.27,62.44,8.70,16.68)),(0.,-3.72))

def carve():
    return loft(((220.69,68.14,10.22,12.20),(223.87,71.05,11.33,12.59),
        (225.94,73.26,12.53,13.39),(227.18,74.42,13.12,15.42),(227.93,75.19,13.45,18.67),
        (228.91,76.17,13.94,20.15)),(0.,-3.72))

def crown(x):return 352.15+5.98*(1.-(x/132.)**2)

def legs(sign):
    a=np.linspace(0.,1.,42)
    x=sign*(129.+4.44*np.sin(math.pi*a*.80)-20.14*(a**3.72))
    y=1.8+5.2*a+2.24*np.sin(math.pi*a)
    z=16.36+333.56*a
    P=[]
    for t,X,Y,Z in zip(a,x,y,z):
        w=23.11-4.25*t+.47*math.sin(math.pi*t)
        h=17.9-3.6*t
        if t in (0.,1.):w-=1.22;h-=.93
        R=rr(w,h,min(h/2-.2,6.31-1.8*t),15)
        P.append(np.c_[X+R[:,0],Y+R[:,1],np.full(len(R),Z)])
    return np.asarray(P)

def beam():
    p=[(-134.4,.80),(-133.9,.32),(-132.8,0.)]
    p.extend((float(k),0.) for k in np.linspace(-131.1,131.1,45))
    p.extend(((132.8,0.),(133.9,.32),(134.4,.80)))
    A=[]
    for x,k in p:
        q=rr(19.55-2*k,16.78-2*k,4.37-k,15)
        y=7.46+.46*math.cos(x/134.*math.pi)
        A.append(np.c_[np.full(len(q),x),q[:,0]+y,q[:,1]+crown(x)])
    return np.asarray(A)

def interp(P,n=15):
    R=[]
    for j in range(len(P)-1):
        a,b,c,d=P[max(j-1,0)],P[j],P[j+1],P[min(j+2,len(P)-1)]
        for t in np.arange(n)/n:
            R.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    R.append(P[-1])
    return np.asarray(R)

def route(x):
    dz=crown(x)-crown(0.)
    A=np.asarray(((x,7.4,354.50),(x,6.0,346.26),(x,3.87,339.20),(x,.53,332.14),
        (x,-4.50,325.61),(x,-8.81,321.86),(x,-13.24,320.69),(x,-17.76,322.17),
        (x,-20.34,325.25),(x,-21.09,329.29)))
    A[:,2]+=dz
    return interp(A,13)

def tube(C,r,n=20,tip=True):
    q=np.gradient(C,axis=0);q/=np.linalg.norm(q,axis=1)[:,None]
    axis=(1.,0.,0.) if np.ptp(C[:,0])<1e-8 else (0.,1.,0.)
    east=np.tile(axis,(len(q),1));N=east-(east*q).sum(axis=1)[:,None]*q
    N/=np.linalg.norm(N,axis=1)[:,None]
    B=np.cross(q,N)
    t=np.arange(n)*math.tau/n
    rr=np.full(len(C),r)
    if tip:
        rr[-4:]=np.array([.995,.98,.907,.73])*r
    return C[:,None,:]+rr[:,None,None]*(N[:,None,:]*np.cos(t)[None,:,None]+B[:,None,:]*np.sin(t)[None,:,None])

def rows(R,flow=False,ring=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];UV=[]
    uv=lambda k:(.5+P[k,0]/294.,.5+P[k,1]/114.)
    if not ring:
        F.append(tuple(reversed(range(n))));UV.extend(uv(k) for k in F[-1])
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=2).mean(axis=1))];d/=d[-1]
    if ring:d=np.arange(j+1)/j
    for i in range(j if ring else j-1):
        z=(i+1)%j
        for k in range(n):
            l=(k+1)%n;f=(i*n+k,i*n+l,z*n+l,z*n+k);F.append(f)
            UV.extend(((d[i],k/n),(d[i],(k+1)/n),(d[z if not ring else i+1],(k+1)/n),(d[z if not ring else i+1],k/n)) if flow else (uv(q) for q in f))
    if not ring:
        F.append(tuple((j-1)*n+k for k in range(n)));UV.extend(uv(k) for k in F[-1])
    return P,F,UV

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def mesh(n,R,mat=None,flow=False,ring=False):
    P,F,U=rows(R,flow,ring)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source geometry "+n)
    if mat:
        m.materials.append(mat)
        m.uv_layers.new(name="Yanhui measured UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:f.material_index=0;f.use_smooth=(len(f.vertices)==4)
    recalc(m)
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def cut(o,R,m):
    a=mesh("Temporary cradle void",R)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    q=o.modifiers.new("True lowered drip-tray seat","BOOLEAN");q.solver="EXACT";q.object=a
    bpy.ops.object.modifier_apply(modifier=q.name);bpy.data.objects.remove(a,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(m)
    for x in o.data.polygons:x.material_index=0
    recalc(o.data)

def lift(o):
    P=np.array([tuple(v.co) for v in o.data.vertices])*1000.
    o.shape_key_add(name="Basis")
    a=o.shape_key_add(name=KEY)
    a.data.foreach_set("co",((P+np.array([0.,0.,SHIFT]))*.001).astype(np.float32).ravel());a.value=0.

def assemble(out):
    M=ash(out);G=celadon(out);B=flat(MET,(.493,.419,.278),.333,.71)
    R=flat(RUB,(.080,.072,.066),.74)
    q=mesh(BASE,platform(),M);cut(q,carve(),M)
    mesh(UPL,legs(-1),M,True);mesh(UPR,legs(1),M,True);mesh(RAIL,beam(),M,True)
    a=mesh(TRAY,bowl(),G);lift(a)
    for n,x in zip(HOOKS,HOOK_X):
        mesh(n,tube(route(x),SR),B,True)
    for n,x,y in zip(PADS,(-110,110,-110,110),(-36,-36,36,36)):
        P=loft(((18.8,12.8,3.69,0.),(20.3,14.2,4.41,.18),(20.4,14.3,4.44,.48),
          (20.1,14.04,4.3,1.36),(19.24,13.32,4.03,1.67)),(x,y))
        mesh(n,P,R)

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from main house-building")
    return Path.cwd()/ "assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False,export_morph=True)

def reopen(o,mat,mode):
    s=[t.material for t in o.material_slots]
    if len(s)!=1 or s[0] is None or s[0].name!=mat or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Bad UV or material on "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=e.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not x.is_manifold for x in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not x.is_manifold or not x.is_contiguous for x in b.edges)
    a=sum(q.calc_area()<1e-14 for q in b.faces);v=b.calc_volume(signed=True)
    if f or a or v<=0:raise ValueError("Invalid reopened object "+str((o.name,f,a,v)))
    P=np.array([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,l):
    v,_,_,r=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),l*.001)
    return None if v is None else r*1000.

def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    N={o.name:o for o in sc.objects if o.type=="MESH"};K=catalog()
    if set(N)!=set(K):raise ValueError("Unstaged rack parts lost or added")
    M={n:reopen(o,K[n],mode) for n,o in N.items()}
    D,F,T=[M[n][1] for n in (BASE,RAIL,TRAY)]
    if abs(np.ptp(M[BASE][0][:,0])-294.33)>.03 or max(abs(M[n][0][:,2].min()) for n in PADS)>.015:
        raise ValueError("Wrong real rack size or table plane")
    for n in (UPL,UPR):
        V=M[n][1]
        if not V.overlap(D) or not V.overlap(F):
            raise ValueError("A frame leg has detached from crown or base")
    if not T.overlap(D) or any(T.overlap(M[n][1]) for n in (UPL,UPR)):
        raise ValueError("Drip tray misses base seat or fouls uprights")
    floors=[];clear=[]
    for x in (-92.,-47.,-11.,0.,11.,47.,92.):
        w=ray(D,(x,-3.72,25.),(0,0,-1),21.)
        q=ray(T,(x,-3.72,25.),(0,0,-1),21.)
        if w is None or q is None or abs(w-12.80)>.04 or abs(q-8.32)>.04:
            raise ValueError("True drip trough or seat floor missing")
        floors.append(25.-q)
        a=ray(D,(x,-3.72,16.),(0,1,0),65.);b=ray(T,(x,-3.72,16.),(0,1,0),65.)
        if a is None or b is None or not .85<a-b<1.54:
            raise ValueError("Tray's physical side seats not calibrated "+str((a,b,x)))
        clear.append(a-b)
    stats=[]
    for i,(n,x) in enumerate(zip(HOOKS,HOOK_X)):
        R,H=M[n]
        if not H.overlap(F):raise ValueError("Brush hook lost structural attachment")
        g=ray(H,(x,SY,340.),(0,0,-1),28.)
        if g is None or not 17.0<g<20.7:raise ValueError("Brush loop can't find a real hanging saddle")
        crownZ=340.-g
        # Every independent washable brush is representational and never saved into either model.
        brush_tip=crownZ-11.-BRUSH_SPECS[i][1]
        if brush_tip-max(floors)<45.:raise ValueError("Modeled brush fixture cannot clear tray")
        if ray(H,(x,-26.,crownZ+10.5),(0,1,0),12.) is not None:
            raise ValueError("Hook lip cannot admit a loop vertically")
        stats.append((x,crownZ,brush_tip-max(floors)))
    k=N[TRAY].data.shape_keys
    if k is None or k.key_blocks.get(KEY) is None or abs(k.key_blocks[KEY].value)>1e-5:
        raise ValueError("Drip tray service pose missing")
    k.key_blocks[KEY].value=1.;bpy.context.view_layer.update()
    S,P=reopen(N[TRAY],GLAZE,mode)
    if P.overlap(D) or abs(S[:,2].max()-M[TRAY][0][:,2].max()-SHIFT)>.02:
        raise ValueError("Tray cannot lift vertically out of its real recess")
    report=dict(status="passed",format=mode,parts=len(N),suspension_centers_pitch_mm=RACK_PITCH,
       brush_hook_sites_mm=stats,tray_side_mm=[min(clear),max(clear)],dish_floor_mm=floors,
       service_lift_mm=SHIFT,scope="Geometry and viewing evidence only; not a drying rate or a rated load test.")
    with (out/("h424-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def cyl(x,y,P,n=84):
    a=np.arange(n)*math.tau/n
    return np.asarray([np.c_[x+r*np.cos(a),y+r*np.sin(a),np.full(len(a),z)] for r,z in P])

def dangle():
    colors=((.289,.179,.099),(.516,.355,.192),(.230,.165,.124),(.531,.402,.250),(.239,.209,.169))
    brass=flat("Photo only brush ferrule",(.445,.377,.280),.38,.59)
    cord=flat("Photo only plaited hanging cord",(.328,.275,.198),.74)
    hair=flat("Photo only muted sable tuft",(.206,.164,.126),.69)
    for i,L,w,tuft in BRUSH_SPECS:
        x=HOOK_X[i];Q=route(x)
        z0=float(np.interp(SY,Q[:,1][::-1],Q[:,2][::-1]))
        zTop=z0+SR+.36
        oval=5.53;Z=zTop-oval
        a=np.arange(116)*math.tau/116
        wire=np.c_[x+3.80*np.cos(a),np.full(len(a),SY),Z+oval*np.sin(a)]
        mesh("Photo only real suspension loop "+str(i),tube(wire,.38,16,False),cord,True,True)
        top=Z-oval+.36;end=top-L+tuft
        H=flat("Photo only carved bamboo shaft "+str(i),colors[i],.46)
        P=((w*.34,end),(w*.456,end+1.2),(w*.490,end+7.4),(w*.465,top-21.2),
           (w*.441,top-4.2),(w*.43,top-1.1),(w*.34,top))
        mesh("Photo only fitted dowel brush "+str(i),cyl(x,SY,P),H,True)
        R=((w*.382,end-5.2),(w*.477,end-4.1),(w*.503,end-.4),(w*.472,end+5.8),(w*.42,end+7.2))
        mesh("Photo only tapered ferrule "+str(i),cyl(x,SY,R),brass,True)
        radius=w*.444
        z=end-tuft
        A=((.136,z),(.76,z+3.1),(1.17,z+6.7),(radius*.63,end-tuft*.63),
           (radius*.90,end-tuft*.43),(radius,end-tuft*.25),(radius*.92,end-7.0),(radius*.78,end-3.66))
        mesh("Photo only pointed brush tuft "+str(i),cyl(x,SY,A),hair,True)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.339,-.436,.422),(0.,.013,.178),.742),
       "detail":((.102,-.220,.428),(0.,.004,.336),.254),
       "use":((.301,-.451,.400),(0.,.008,.174),.747),
       "refill":((-.160,-.215,.185),(0.,-.009,.035),.375)}
    p,t,s=V[view];file=out/(mode+"-"+view+"-"+w+".png")
    if file.exists():raise FileExistsError(file)
    sc=load(out,ASSET,mode)
    if view=="use":dangle()
    if view=="refill":
        o=sc.objects.get(TRAY);o.data.shape_keys.key_blocks[KEY].value=1.
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.002
    g=bpy.data.materials.get("Temporary - matte gray")
    if g:g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.293,.322,.274,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=outdir(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|refill [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
