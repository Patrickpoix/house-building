"""H415 / Carmi: hinged desktop ink pad, felt cartridge and reusable case.
Scale and class reference: Trodat Classic 9051M, 90 x 50 mm stamping field,
https://www.trodat.net/int/en/shop/product/Products-International/Stamp-Pads/HANDSTAMP-PADS/9051M
Original shell geometry; slip fit hinges, real tray/cassette, open and shut.
BLEND and GLB retain lid and service channels; geometry only, no ink chemistry.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|closed|refill [px] [spp]
"""
import sys,math,re,json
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

ASSET="H415"
BASE="01 Smoky taupe drawn metal case"
LID="02 Almond enamel hollow cover"
CASSETTE="03 Lift-out ink reservoir cassette"
PAD="04 Deep mulberry woven felt"
LIP="05 Thumb tab and cover edge"
COLOR="06 Oxblood ink color insert"
PIN="07 Ground brass hinge pin"
MID="08 Cover hinge knuckle"
JOIN="09 Cover hinge link"
OPEN_KEY="Close cover to nested fit"
SERVICE="Lift ink cassette for replacement"
ALPHA=math.radians(-103.)
HY=35.96
HZ=8.63
OUTER=2.46
SHAFT=1.128
INNER=1.27
M_BASE="Mocha satin powder steel"
M_LID="Soft almond porcelain enamel"
M_PAD="Mulberry soaked stamp felt"
M_CART="Smoky aubergine reservoir tray"
M_HINGE="Warm tumbled hinge brass"
M_FOOT="Ground charcoal rubber"
M_DOT="Opaque oxide red insert"

def fixed(i):
    label=("left","right")[i]
    return f"{10+2*i:02d} Case knuckle {label}",f"{11+2*i:02d} Case hinge link {label}"

def foot(i):return f"{19+i:02d} Level seating cushion"

def expected():
    a={BASE:(M_BASE,None),LID:(M_LID,OPEN_KEY),CASSETTE:(M_CART,SERVICE),PAD:(M_PAD,SERVICE),
       LIP:(M_LID,OPEN_KEY),COLOR:(M_DOT,OPEN_KEY),PIN:(M_HINGE,None),
       MID:(M_HINGE,OPEN_KEY),JOIN:(M_LID,OPEN_KEY)}
    for i in range(2):a[fixed(i)[0]]=(M_HINGE,None);a[fixed(i)[1]]=(M_BASE,None)
    a.update({foot(i):(M_FOOT,None) for i in range(4)})
    return a

def plain(name,col,r,metal=0.):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    s=m.node_tree.nodes["Principled BSDF"].inputs
    s["Base Color"].default_value=(*col,1);s["Roughness"].default_value=r;s["Metallic"].default_value=metal
    return m

def felt(out):
    rng=np.random.default_rng(41527);n=RESOLUTION
    t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    short=lattice(rng,593);nap=lattice(rng,231);mottle=lattice(rng,23);twist=lattice(rng,73)
    fiber=np.sin(math.tau*(110*u+287*v+.073*nap))
    weave=np.sin(math.tau*(239*u-221*v+.103*short))
    dark=np.exp(-9*np.abs(.47*weave+.53*fiber))
    # Felt darkens around an ordinary used patch but retains clearly contrasted capillary grain.
    used=np.exp(-3.27*((u-.45)**2+(v-.56)**2))
    ground=1.+.091*mottle+.041*twist+.065*nap+.016*fiber+.016*weave-.050*dark-.046*used
    base=ground[...,None]*np.array([.221,.102,.123],np.float32)
    return material(out,M_PAD,base,.749+.045*nap+.030*mottle-.098*used,
                    .0109*nap+.0028*short+.0017*weave+.0018*fiber,93.3)

def rounded(w,d,r,n=17):
    P=[]
    for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(k*math.pi/2,(k+1)*math.pi/2,n)
        P.extend(np.c_[sx*(w/2-r)+r*np.cos(a),sy*(d/2-r)+r*np.sin(a)])
    return np.array(P)

def lot(profiles,xy=(0,0)):
    A=[]
    for w,d,r,z in profiles:
        p=rounded(w,d,r)+np.asarray(xy)
        A.append(np.c_[p,np.full(len(p),z)])
    return np.asarray(A)

def plate(w,d,r,xy,z,t,k):
    return lot([(w-2*a,d-2*a,r-a,z+h) for a,h in ((k,0),(.36*k,.18*k),(0,k),(0,t-k),(.36*k,t-.18*k),(k,t))],xy)

def pedestal():
    return lot(((99.4,59.0,8.9,1.05),(103.1,61.66,9.89,1.32),(105.6,63.14,10.6,2.05),
      (106.68,64.,11.02,3.01),(106.74,64.05,11.04,5.83),(106.39,63.79,10.91,6.68),
      (104.82,62.12,10.05,7.02),(103.25,60.37,9.39,7.03),(103.05,60.20,9.30,7.22),
      (103.05,60.20,9.30,7.99),(101.96,59.06,8.84,8.17),(99.52,57.67,7.48,8.17),
      (98.16,56.87,7.14,7.78),(97.53,56.37,6.90,7.13),(97.52,56.34,6.90,3.37),
      (96.84,55.77,6.50,2.77),(95.71,54.61,6.00,2.49),(94.9,53.80,5.65,2.42)))

def cover():
    return lot(((96.78,54.98,7.6,10.77),(102.7,59.78,9.0,10.74),(103.98,61.12,9.59,10.42),
      (104.15,61.34,9.70,9.36),(104.14,61.32,9.67,7.65),(104.25,61.51,9.69,7.36),
      (105.11,62.44,10.12,7.29),(106.66,64.05,10.87,7.42),(107.07,64.53,11.07,7.88),
      (107.07,64.56,11.04,9.69),(106.74,64.24,10.97,10.55),(105.31,63.15,10.41,11.34),
      (102.82,61.24,9.56,12.04),(100.73,59.81,8.87,12.21)))

def cassette():
    return lot(((94.68,53.45,5.74,2.37),(95.62,54.48,6.22,2.63),(96.20,55.10,6.54,3.12),
      (96.28,55.18,6.60,6.90),(95.71,54.64,6.31,7.61),(94.57,53.73,5.85,7.68),
      (93.66,52.94,5.37,7.49),(92.83,52.16,5.03,7.17),(92.57,51.91,4.91,6.85),
      (92.33,51.66,4.74,4.07),(91.51,50.90,4.36,3.70),(90.77,50.39,4.13,3.54)))

def pad():
    return lot(((90.28,49.77,3.89,3.45),(91.26,50.68,4.13,3.71),(91.73,51.09,4.30,4.14),
      (91.91,51.22,4.34,6.63),(91.66,51.06,4.25,6.95),(91.20,50.67,4.15,7.30),
      (90.53,50.08,4.02,7.43)))

def turn(P,theta=ALPHA):
    R=np.asarray(P).copy();c,s=math.cos(theta),math.sin(theta)
    y=R[...,1].copy()-HY;z=R[...,2].copy()-HZ
    R[...,1]=HY+c*y-s*z;R[...,2]=HZ+s*y+c*z
    return R

def sleeve(lo,hi):
    a=np.arange(100)*math.tau/100
    q=[]
    for x,r in ((lo+.11,OUTER-.23),(lo+.18,OUTER-.07),(lo+.32,OUTER),(hi-.32,OUTER),
                (hi-.18,OUTER-.07),(hi-.11,OUTER-.23),(hi-.11,INNER+.105),
                (hi-.35,INNER),(lo+.35,INNER),(lo+.11,INNER+.105)):
        q.append(np.c_[np.full(len(a),x),HY+r*np.cos(a),HZ+r*np.sin(a)])
    return np.asarray(q)

def pin():
    a=np.arange(100)*math.tau/100
    p=((-43.16,.79),(-43.04,1.58),(-42.72,1.69),(-42.46,1.51),(-42.34,SHAFT),
       (42.34,SHAFT),(42.46,1.51),(42.72,1.69),(43.04,1.58),(43.16,.79))
    return np.asarray([np.c_[np.full(len(a),x),HY+r*np.cos(a),HZ+r*np.sin(a)] for x,r in p])

def mesh_parts(rows,ring):
    M,n=rows.shape[:2];P=rows.reshape(-1,3);F=[];UV=[]
    cap=lambda j:(.5+P[j,0]/93.3,.5+P[j,1]/52.4)
    if not ring:
        F.append(tuple(reversed(range(n))));UV.extend(cap(j) for j in F[-1])
    for m in range(M if ring else M-1):
        i=(m+1)%M
        for j in range(n):
            k=(j+1)%n
            v=(m*n+j,m*n+k,i*n+k,i*n+j)
            F.append(v);UV.extend(((m/M,j/n),(m/M,(j+1)/n),((m+1)/M,(j+1)/n),((m+1)/M,j/n)))
    if not ring:
        F.append(tuple((M-1)*n+j for j in range(n)));UV.extend(cap(j) for j in F[-1])
    return P,F,UV

def obj(name,r,mat,ring=False,alternate=None,k=None):
    P,F,U=mesh_parts(r,ring)
    me=bpy.data.meshes.new(name);me.from_pydata((P*.001).tolist(),[],F)
    if me.validate():raise ValueError("Bad source mesh "+name)
    me.materials.append(mat)
    me.uv_layers.new(name="Carmi measured UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in me.polygons:f.use_smooth=len(f.vertices)==4
    b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(me);b.free();me.update()
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if alternate is not None:
        o.shape_key_add(name="Basis")
        a=o.shape_key_add(name=k)
        a.data.foreach_set("co",(np.asarray(alternate)*.001).astype(np.float32).ravel());a.value=0.
    return o

def assemble(out):
    B=plain(M_BASE,(.350,.278,.246),.49,.28);L=plain(M_LID,(.667,.562,.423),.40,.18)
    F=felt(out);C=plain(M_CART,(.148,.087,.111),.51);H=plain(M_HINGE,(.490,.377,.232),.32,.72)
    D=plain(M_DOT,(.349,.097,.123),.58);G=plain(M_FOOT,(.065,.05,.057),.74)
    def moving(n,R,m,ring=False):obj(n,turn(R),m,ring,R,OPEN_KEY)
    def service(n,R,m):obj(n,R,m,False,R+np.array([0.,0.,9.2]),SERVICE)
    obj(BASE,pedestal(),B)
    moving(LID,cover(),L)
    service(CASSETTE,cassette(),C);service(PAD,pad(),F)
    moving(LIP,plate(21.2,6.6,3.03,(0.,-31.82),8.18,2.93,.59),L)
    moving(COLOR,plate(10.4,2.91,1.22,(0.,-33.10),10.98,.34,.10),D)
    obj(PIN,pin(),H)
    moving(MID,sleeve(-17.20,17.20),H,True)
    moving(JOIN,plate(26.5,5.32,1.64,(0.,32.16),8.75,1.75,.36),L)
    for i,(lo,hi,x) in enumerate(((-42.23,-18.32,-30.45),(18.32,42.23,30.45))):
        n,j=fixed(i)
        obj(n,sleeve(lo,hi),H,True)
        obj(j,plate(16.75,5.52,1.75,(x,32.07),5.81,1.37,.33),B)
    for i,(x,y) in enumerate(((-38,-20),(38,-20),(-38,20),(38,20))):
        obj(foot(i),plate(10.15,7.92,3.65,(x,y),0.,1.31,.36),G)

def get_dir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main house-building")
    return Path.cwd()/ "assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_morph=True,export_normals=True,export_texcoords=True,export_apply=False)

def check(o,mode,name):
    sl=[s.material for s in o.material_slots]
    if len(sl)!=1 or sl[0] is None or sl[0].name!=name or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Invalid UV/material "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh();B=bmesh.new();B.from_mesh(me);B.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not x.is_manifold for x in B.edges):bmesh.ops.remove_doubles(B,verts=list(B.verts),dist=8e-9)
    f=sum(not x.is_manifold or not x.is_contiguous for x in B.edges)
    a=sum(x.calc_area()<1e-14 for x in B.faces);vol=B.calc_volume(signed=True)
    if f or a or vol<=0:raise ValueError("Broken reopened piece "+str((o.name,f,a,vol)))
    P=np.asarray([tuple(v.co) for v in B.verts])*1000.
    T=BVHTree.FromBMesh(B);B.free()
    return P,T

def ray(T,p,d,l):
    pos,_,_,dst=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),l*.001)
    return None if pos is None else float(dst)*1000

def verify(out,mode):
    s=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    E=expected()
    if set(O)!=set(E):raise ValueError("Unexpected editable parts "+str(set(O)^set(E)))
    EVAL=lambda n:check(O[n],mode,E[n][0])
    P={n:EVAL(n) for n in O}
    keys={}
    for n,o in O.items():
        k=E[n][1]
        if k:
            s=o.data.shape_keys
            if s is None or s.key_blocks.get(k) is None or abs(s.key_blocks[k].value)>1e-5:raise ValueError("Lost default pose "+n)
            keys[n]=s.key_blocks[k]
    p,b=P[BASE];soft,ink=P[PAD];support,tray=P[CASSETTE]
    if not 106.6<np.ptp(p[:,0])<106.9 or max(abs(P[foot(j)][0][:,2].min()) for j in range(4))>.014:raise ValueError("Bad shell scale or footing")
    if not b.overlap(tray) or not tray.overlap(ink):
        raise ValueError("Felt cartridge is not seated into compatible recesses")
    field=[]
    for x in (-43.,-22.,0.,22.,43.):
        for y in (-23.,0.,23.):
            r=ray(ink,(x,y,10.),(0,0,-1),4.)
            if r is None or abs(r-(10.-7.43))>.03:raise ValueError("Working ink plane obstructed "+str((x,y,r)))
            field.append(10.-r)
    gaps=[]
    for x,n in ((-31,fixed(0)[0]),(31,fixed(1)[0]),(0.,MID)):
        t=P[n][1];pin=P[PIN][1]
        if t.overlap(pin):raise ValueError("Pin cuts through annular barrel geometry")
        for f in np.linspace(.018,math.tau+.018,32,endpoint=False):
            D=(0.,math.cos(f),math.sin(f))
            a=ray(t,(x,HY,HZ),D,4.);bri=ray(pin,(x,HY,HZ),D,4.)
            if a is None or bri is None or not .129<a-bri<.158:raise ValueError("Hinge barrel fit is wrong")
            gaps.append(a-bri)
    for i in range(2):
        n,j=fixed(i)
        if not P[j][1].overlap(P[n][1]) or not P[j][1].overlap(b):
            raise ValueError("A fixed hinge link is not structurally attached")
    if not P[MID][1].overlap(P[JOIN][1]) or not P[JOIN][1].overlap(P[LID][1]):
        raise ValueError("Moving hinge is not attached to cover")
    for n,k in keys.items():
        if E[n][1]==OPEN_KEY:k.value=1
    bpy.context.view_layer.update()
    l,t=EVAL(LID);Lclosed=EVAL(MID)[1]
    if b.overlap(t) or ink.overlap(t) or Lclosed.overlap(P[PIN][1]) or any(
            t.overlap(P[n][1]) for i in range(2) for n in fixed(i)):
        raise ValueError("Closed lid fouls base, felt, hinge mounts or pin")
    shell_clear=[]
    for f in np.linspace(.013,math.tau+.013,28,endpoint=False):
        v=(math.cos(f),math.sin(f),0.)
        a=ray(t,(0.,0.,7.83),v,65.);r=ray(b,(0.,0.,7.83),v,65.)
        if a is None or r is None:raise ValueError("Closed skirt missing")
        # From the axis, the first base intersection is the INSIDE lip. Find its exterior via a reverse ray.
        m=ray(b,(v[0]*65,v[1]*65,7.83),(-v[0],-v[1],0.),65.)
        if m is None or not .30<a-(65.-m)<1.24:raise ValueError("Closed cover skirt interference")
        shell_clear.append(a-(65.-m))
    space=ray(t,(0,0,8.),(0,0,1),9.)
    if space is None or not 2.50<space<2.90:raise ValueError("Wrong closed cover head space")
    for n,k in keys.items():k.value=(1. if E[n][1]==SERVICE else 0.)
    bpy.context.view_layer.update()
    B,T=EVAL(CASSETTE);Q,F=EVAL(PAD)
    dz=Q[:,2].max()-soft[:,2].max()
    if b.overlap(T) or b.overlap(F) or not T.overlap(F) or abs(dz-9.2)>.026:
        raise ValueError("Lifted service cassette detached incorrectly")
    report=dict(status="passed",format=mode,total_parts=len(O),editable_pose_channels=len(keys),
        max_base_width_mm=float(np.ptp(p[:,0])),nominal_ink_plane_mm=[90,50],valid_surface_probes=len(field),
        min_axle_radial_gap_mm=min(gaps),lid_rim_clearance_mm=[min(shell_clear),max(shell_clear)],
        closed_ink_ceiling_gap_mm=space+8.-max(field),cartridge_service_delta_mm=float(dz),
        scope="Geometric fit only; no ink dosing, humidity, evaporation or seal rating.")
    with (out/("h415-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((-.162,-.210,.173),(0.,.016,.035),.178),
       "detail":((.088,-.143,.137),(.013,.006,.023),.110),
       "closed":((-.159,-.185,.144),(0.,0.,.007),.148),
       "refill":((.130,-.175,.148),(0.,.006,.036),.166)}
    p,t,s=V[view];file=out/(mode+"-"+view+"-"+w+".png")
    if file.exists():raise FileExistsError(file)
    sc=load(out,ASSET,mode)
    if view in ("closed","refill"):
        name=OPEN_KEY if view=="closed" else SERVICE
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(name)
                if k:k.value=1.
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    gray=bpy.data.materials.get("Temporary - matte gray")
    if gray:gray.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.317,.337,.291,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=get_dir(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|closed|refill [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
