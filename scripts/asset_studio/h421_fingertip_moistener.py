"""H421 / Nocci: ceramic fingertip moistener with a water wick for sorting paper.
Functional reference to a cup-and-sponge design only:
https://westcottbrand.ca/products/westcottr-cup-moistener-with-sponge
Original cream celadon dish and lid, removable sponge and perforated ink-free
water cartridge. Geometry only; no claims of water uptake or hygroscopic rate.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|closed|refill [px] [spp]
"""
import math,re,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice,cell_edges
from lookdev import load,orient,studio

ID="H421"
BOWL="01 Glazed celadon water reservoir"
LID="02 Hollow glazed cover"
GRIP="03 Warm cork lift tab"
CAR="04 Removable perforated wick support"
FOAM="05 Amber open cell fingertip pad"
WATER="06 Clear water insert"
FOOT="07 Soft stone desk ring foot"
CLIP="08 Warm curry refill tab"
WICK="09 Cellulose capillary bridge"
MC="Pale celadon glazed stoneware"
MG="Rounded warm cork"
MW="Clear still reservoir water"
MH="Millet silicone wick cradle"
MF="Amber mottled open-cell sponge"
MB="Curry molded refill tab"
MD="Muted charcoal foot ring"
MZ="Absorbent pale cotton wick"
CLOSE="Seat lid over working sponge"
LIFT="Lift complete sponge insert for rinsing"
DROP=np.array([72.6,5.5,-23.18])
PULL=np.array([0.,0.,12.40])
HOLES=((-8.4,-3.7),(7.06,-6.39),(-6.28,7.01),(8.19,5.31),(1.37,1.27))
FLOOR=4.55

def parts():
    return {BOWL:(MC,None),LID:(MC,CLOSE),GRIP:(MG,CLOSE),CAR:(MH,LIFT),FOAM:(MF,LIFT),
            WATER:(MW,None),FOOT:(MD,None),CLIP:(MB,LIFT),WICK:(MZ,LIFT)}

def flat(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def glaze(out):
    rng=np.random.default_rng(4213);g=lattice(rng,41);p=lattice(rng,234);f=lattice(rng,682)
    color=(1.+.041*g+.034*p-.031*np.maximum(f-1.7,0))[...,None]*np.array([.568,.632,.504],np.float32)
    m=material(out,MC,color,.36+.036*p+.023*g,.0047*p+.0013*f,74.3)
    q=m.node_tree.nodes["Principled BSDF"].inputs
    q["Coat Weight"].default_value=.22;q["Coat Roughness"].default_value=.25
    return m

def foam_texture(out):
    rng=np.random.default_rng(421277);edges=cell_edges(rng)
    ridges=np.exp(-(edges/.047)**1.39)
    m=lattice(rng,37);j=lattice(rng,305);q=lattice(rng,626)
    throat=(1-ridges)*np.clip(.67+.14*m+.13*j,0,1)
    wet=np.clip(.54+.24*m,0,1)
    tone=(1+.079*m+.029*q)*(.94-.49*throat-.10*wet+.085*ridges)
    C=tone[...,None]*np.array([.738,.491,.218],np.float32)
    mat=material(out,MF,C,.777+.054*j-.075*wet-.036*throat,
        .017*ridges-.028*throat+.0048*q,43.1)
    nd=mat.node_tree.nodes["Principled BSDF"].inputs
    nd["Subsurface Weight"].default_value=.10
    nd["Subsurface Radius"].default_value=(.77,.53,.21)
    return mat

def polar(rows,center=(0.,0.),n=132):
    a=np.arange(n)*math.tau/n
    s,c=np.sin(a),np.cos(a)
    return np.asarray([np.c_[center[0]+r*c,center[1]+r*s,np.full(n,z)] for r,z in rows])

def bowl():
    return polar(((27.6,1.25),(29.47,1.52),(31.69,2.68),(33.52,4.69),(34.74,7.31),
      (35.56,11.03),(35.93,15.48),(35.88,19.52),(35.59,21.56),(35.1,22.24),(34.31,22.57),
      (34.08,23.09),(34.05,24.83),(33.61,25.28),(32.14,25.28),(31.68,24.87),
      (31.49,23.46),(31.21,17.76),(30.76,11.28),(30.14,7.09),(29.21,5.34),(28.30,4.77),
      (26.84,FLOOR)),n=160)

def cover():
    return polar(((30.72,31.01),(32.56,30.73),(33.90,30.08),(34.47,29.34),(34.60,26.35),
      (34.64,24.40),(34.75,23.54),(35.12,23.18),(35.90,23.23),(36.42,23.58),(36.58,24.10),
      (36.49,26.01),(36.0,28.37),(35.35,30.16),(33.82,32.05),(31.90,33.52),(28.81,34.54),
      (24.19,35.02),(19.64,35.13),(11.25,35.23),(6.71,35.24)),n=160)

def foam():
    a=np.arange(168)*math.tau/168;x,y=np.cos(a),np.sin(a)
    o=.073*np.cos(11*a+.45)+.085*np.sin(9*a)+.033*np.cos(21*a)
    R=[]
    for r,z,s in ((19.70,18.02,0.),(20.62,18.37,.03),(21.02,19.22,.05),(21.11,23.48,.08),
       (20.99,25.49,.098),(20.61,26.42,.105),(19.85,27.08,.098),(18.73,27.39,.10),
       (15.62,27.91,.105),(11.73,28.18,.11),(7.21,28.30,.095),(3.72,28.31,.08),(1.5,28.29,.05)):
        R.append(np.c_[x*(r+o),y*(r+o),z+s*np.cos(5*a+.87)+.019*np.sin(13*a)])
    return np.asarray(R)

def support():
    # Outer seat, tubular inside wall, and a shallow positive bottom web.
    return polar(((20.65,17.18),(21.71,17.30),(22.67,17.82),(24.07,18.75),(27.55,19.67),
      (30.38,19.90),(31.53,20.46),(31.94,21.25),(32.0,22.41),(31.75,23.01),
      (31.16,23.25),(24.11,23.24),(23.29,22.98),(22.45,21.74),(21.98,20.32),
      (21.78,19.20),(21.54,18.56),(20.86,18.29),(20.18,18.23)),n=152)

def arrays(R,ring=False,pad=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];U=[]
    cap=lambda p:(.5+p[0]/43.1,.5+p[1]/43.1) if pad else (.5+p[0]/74.3,.5+p[1]/74.3)
    if not ring:
        F.append(tuple(reversed(range(n))));U.extend(cap(P[i]) for i in F[-1])
    for i in range(j if ring else j-1):
        k=(i+1)%j
        for v in range(n):
            l=(v+1)%n
            f=(i*n+v,i*n+l,k*n+l,k*n+v);F.append(f)
            U.extend((cap(P[t]) for t in f) if pad and i>=5 else
                      ((i/j,v/n),(i/j,(v+1)/n),((i+1)/j,(v+1)/n),((i+1)/j,v/n)))
    if not ring:
        F.append(tuple((j-1)*n+t for t in range(n)));U.extend(cap(P[i]) for i in F[-1])
    return P,F,U

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def mesh(n,R,mat=None,ring=False):
    P,F,U=arrays(R,ring,n==FOAM)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Bad source "+n)
    if mat:
        m.materials.append(mat)
        m.uv_layers.new(name="Nocci physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:f.material_index=0;f.use_smooth=(len(f.vertices)==4)
    recalc(m)
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def cut(o,R,mat):
    c=mesh("Temporary water port void",R)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new("Real full-depth capillary port","BOOLEAN");m.object=c;m.solver="EXACT"
    bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(c,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for p in o.data.polygons:p.material_index=0
    recalc(o.data)

def pose(o,key,delta):
    P=np.array([tuple(v.co) for v in o.data.vertices])*1000.
    o.shape_key_add(name="Basis")
    k=o.shape_key_add(name=key)
    k.data.foreach_set("co",((P+np.array(delta))*.001).astype(np.float32).ravel());k.value=0.

def assemble(out):
    C=glaze(out);S=foam_texture(out)
    F=flat(MH,(.597,.488,.317),.66);D=flat(MD,(.115,.100,.093),.76)
    G=flat(MG,(.504,.369,.216),.62);B=flat(MB,(.609,.326,.138),.58);Z=flat(MZ,(.613,.495,.316),.82)
    L=flat(MW,(.950,.977,.980),.08)
    N=L.node_tree.nodes["Principled BSDF"].inputs;N["Transmission Weight"].default_value=.96;N["IOR"].default_value=1.333
    mesh(BOWL,bowl(),C)
    o=mesh(LID,cover()+DROP,C);pose(o,CLOSE,-DROP)
    stem=polar(((5.41,34.93),(6.56,35.32),(7.32,35.89),(7.68,36.77),(7.72,38.35),
          (7.36,39.33),(6.5,40.23),(5.34,40.65),(3.0,40.83),(1.35,40.84)),(-4.15,1.0))
    o=mesh(GRIP,stem+DROP,G);pose(o,CLOSE,-DROP)
    o=mesh(FOAM,foam(),S);pose(o,LIFT,PULL)
    o=mesh(CAR,support(),F)
    for i,(x,y) in enumerate(HOLES):
        r=1.40+.065*i
        cut(o,polar(((r,16.41),(r,20.37)),(x,y),62),F)
    pose(o,LIFT,PULL)
    tab=polar(((3.48,22.77),(4.04,23.13),(4.21,23.61),(4.24,24.58),
            (4.10,25.26),(3.68,25.58),(2.71,25.66)),(22.43,-8.28),96)
    o=mesh(CLIP,tab,B);pose(o,LIFT,PULL)
    o=mesh(WICK,polar(((1.01,8.32),(1.32,8.60),(1.42,9.08),(1.43,18.91),(1.32,19.11),(1.03,19.30)),HOLES[-1],80),Z);pose(o,LIFT,PULL)
    mesh(WATER,polar(((27.01,4.51),(28.39,4.82),(29.04,5.75),
           (29.34,7.36),(29.43,8.55),(29.47,9.07),(29.33,9.16),(28.76,9.18))),L)
    mesh(FOOT,polar(((26.28,0.),(28.31,.002),(28.96,.19),(29.15,.56),
         (28.75,1.27),(27.5,1.68),(26.4,1.65),(25.66,1.31),(25.26,.58),(25.55,.19))),D,True)

def target(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from house-building main")
    return Path.cwd()/ "assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def measured(ob,name,mode):
    m=[x.material for x in ob.material_slots]
    if len(m)!=1 or m[0] is None or m[0].name!=name or not ob.data.uv_layers or \
       {f.material_index for f in ob.data.polygons}!={0}:raise ValueError("Missing material or UV "+ob.name)
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(ob.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not k.is_manifold for k in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not q.is_manifold or not q.is_contiguous for q in b.edges)
    a=sum(f.calc_area()<1e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if f or a or v<=0:raise ValueError("Invalid reopened solid "+str((ob.name,f,a,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,lim):
    v,_,_,r=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),lim*.001)
    return None if v is None else r*1000.

def verify(out,mode):
    sc=load(out,ID,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=parts()
    if set(O)!=set(E):raise ValueError("Reopened part set changed")
    D={n:measured(O[n],m,mode) for n,(m,_) in E.items()}
    data={}
    for n,(m,tag) in E.items():
        if tag:
            k=O[n].data.shape_keys
            if k is None or k.key_blocks.get(tag) is None or abs(k.key_blocks[tag].value)>1e-5:
                raise ValueError("An editable position is missing "+n)
            data[n]=k.key_blocks[tag]
    cup=D[BOWL][1];pad=D[FOAM][1];wav=D[WATER][1];rack=D[CAR][1]
    if not 71.70<np.ptp(D[BOWL][0][:,0])<72.0 or abs(min(D[FOOT][0][:,2]))>.009:
        raise ValueError("Wrong vessel scale or grounded foot")
    if not rack.overlap(cup) or not rack.overlap(pad) or not rack.overlap(D[CLIP][1]):
        raise ValueError("Foam support is not registered to its matching seats")
    if abs(min(D[LID][0][:,2]))>.009 or D[LID][1].overlap(cup):raise ValueError("Parked lid doesn't land independently")
    for x,y in HOLES:
        if ray(rack,(x,y,19.5),(0,0,-1),3.1) is not None:
            raise ValueError("A water recovery port is not actually open")
    at=ray(rack,(3.84,-2.23,19.5),(0,0,-1),3.1)
    if at is None or not 1.24<at<1.30:raise ValueError("Wick support real land missing")
    w=ray(wav,(0.,0.,11.2),(0,0,-1),8.);t=ray(cup,(0.,0.,11.2),(0,0,-1),8.)
    if w is None or t is None or not 4.55<t-w<4.71:
        raise ValueError("Actual water reserve or interior vessel depth missing")
    if not wav.overlap(cup):raise ValueError("Pool is visually floating")
    wick=D[WICK][1]
    if wick.overlap(rack) or not wick.overlap(wav) or not wick.overlap(pad):
        raise ValueError("Capillary bridge cannot span water to sponge through perforation")
    h=[]
    for x,y in ((0,0),(15,0),(-15,0),(0,15),(0,-15),(10,10),(-10,-10)):
        v=ray(pad,(x,y,33.),(0,0,-1),8)
        if v is None or not 4.55<v<5.60:raise ValueError("Finger area missing")
        h.append(33.-v)
    for n,k in data.items():
        if E[n][1]==CLOSE:k.value=1.
    bpy.context.view_layer.update()
    M=measured(O[LID],MC,mode)
    if M[1].overlap(cup) or M[1].overlap(pad):raise ValueError("Closed cover collides with reservoir or sponge")
    q=ray(M[1],(0.,0.,29.15),(0,0,1),5.)
    if q is None or not 2.48<(29.15+q)-max(h)<2.92:
        raise ValueError("Closed lid lacks sponge headspace")
    rrr=[]
    for a in np.linspace(.012,math.tau+.012,28,endpoint=False):
        v=(math.cos(a),math.sin(a),0.)
        l=ray(M[1],(0,0,24.36),v,40.);c=ray(cup,(41*v[0],41*v[1],24.36),(-v[0],-v[1],0),40.)
        if l is None or c is None or not .49<l-(41.-c)<.69:
            raise ValueError("Closed cover rim not calibrated")
        rrr.append(l-(41.-c))
    for n,k in data.items():k.value=1. if E[n][1]==LIFT else 0.
    bpy.context.view_layer.update()
    C=measured(O[CAR],MH,mode);S=measured(O[FOAM],MF,mode)
    fwick=measured(O[WICK],MZ,mode)[1]
    if C[1].overlap(cup) or not C[1].overlap(S[1]) or fwick.overlap(wav) or not fwick.overlap(S[1]) or abs(max(S[0][:,2])-max(D[FOAM][0][:,2])-12.4)>.021:
        raise ValueError("Sponge lift doesn't stay engaged with cradle")
    report=dict(status="passed",format=mode,parts=len(O),checked_feeding_ports=len(HOLES),edit_channels=len(data),
        bowl_inner_water_depth_mm=t-w,capillary_bridge_connected=True,finger_contact_sections=len(h),lid_radial_mm=[min(rrr),max(rrr)],
        lid_real_clearance_mm=(29.15+q)-max(h),cartridge_release_mm=12.4,scope="Geometric water reservoir and sponge fit only.")
    with (out/("h421-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.123,-.165,.142),(.031,.002,.014),.164),
       "detail":((-.037,-.114,.111),(.002,.002,.019),.081),
       "closed":((.084,-.118,.093),(0.,0.,.017),.098),
       "refill":((.100,-.165,.125),(.026,0.,.024),.156)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,mode)
    if view in ("closed","refill"):
        key=CLOSE if view=="closed" else LIFT
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(key)
                if k:k.value=1.
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.359,.289,.236,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=target(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|closed|refill [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
