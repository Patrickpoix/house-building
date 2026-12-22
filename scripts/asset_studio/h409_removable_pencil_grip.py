"""H409 / Koma: independently removable triangular pencil grip with three finger saddles.
Original shape; manufacturer product photo studied for use, not copied:
 https://www.tpgcreations.com/collections/all-products/products/the-pencil-grip-original
 https://prod.stabilo.com/us/stories/easy-start/
True molded through-bore checked against a 7 mm across-flats hex pencil.
Accessory only; demonstration pencil is never exported. Geometry proof only,
not a claim of comfort, grip force or medical benefit.
CLI: -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use [px] [spp].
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

ASSET="H409"
PART="Koma removable three-saddle grip"
MAT="Clay tone molded matte TPE"
N=180
HEX_AF=7.00
A=np.arange(N)*math.tau/N
C=np.cos(A)
S=np.sin(A)
SADDLES=np.array([.52,2.62,4.71])


def ease(p):
    x=np.clip(p,0.,1.)
    return x*x*(3.-2.*x)


def hex_ray(a):
    p=(a% (math.pi/3))-math.pi/6.
    return (HEX_AF*.5)/np.cos(p)


def radial_base(a,x):
    u=(x+19.65)/39.30
    # Three gentle sweeps meet at the belly; broad shape is asymmetrically shorter at the nib.
    base=5.64+2.72*np.sin(math.pi*ease(u)) + .70*np.exp(-((x-7.)/8.4)**2)
    tri=.64*np.cos(3*(a-.01))*(.31+.69*np.sin(math.pi*ease(u)))
    neck=.25*np.exp(-((x+16.8)/1.05)**2)+.20*np.exp(-((x-17.7)/1.11)**2)
    return base+tri+neck


def out_radius(a,x):
    r=radial_base(a,x)
    for center,mid,width,d in zip(SADDLES,[-7.8,-6.7,-5.0],[.295,.277,.327],[1.49,1.38,.92]):
        # Slightly helical finger bowls are original freeform geometry, not engraved logos.
        bend=.102*np.tanh((x-mid)/8.0)
        delta=np.angle(np.exp(1j*(a-center-bend)))
        dip=np.exp(-(delta/width)**2-((x-mid)/7.16)**4)
        r=r-d*dip
    # Four molded raised rings at the rear between the grip bowls and the insertion flare.
    for c in (10.8,12.0,13.2,14.4):
        r=r+.092*np.exp(-((x-c)/.29)**2)*(.53+.47*np.maximum(0.,np.cos(a-.16))**2)
    return r


def bore_radius(a,x):
    # Shape follows a soft hex at the main shaft: preserve each sharp pencil point corner.
    ref=hex_ray(a)
    lip=.51*ease((abs(x)-15.2)/4.7)+.14*ease((x-13.2)/5.6)
    return .95*ref+.05*3.78+.157+lip


def profile():
    # Outline is one continuous closed-thickness spine with genuine mouths, not a boolean illusion.
    ax=np.unique(np.concatenate((np.linspace(-19.65,19.65,161),
           np.array([10.7,10.8,10.92,11.8,12.,12.1,13.02,13.20,13.38,14.21,14.4,14.56]))))
    rows=[]
    for x in ax:
        r=out_radius(A,x)
        rows.append(np.c_[np.full(N,x),r*C,r*S])
    for x,blend in ((19.79,.12),(19.91,.27),(20.,.47),(20.,.63),(19.92,.81),(19.79,.94)):
        r=(1-blend)*out_radius(A,19.65)+blend*bore_radius(A,19.65)
        rows.append(np.c_[np.full(N,x),r*C,r*S])
    for x in np.linspace(19.65,-19.65,93):
        r=bore_radius(A,x)
        rows.append(np.c_[np.full(N,x),r*C,r*S])
    for x,blend in ((-19.79,.06),(-19.92,.19),(-20.,.37),(-20.,.55),(-19.91,.73),(-19.79,.88)):
        r=blend*out_radius(A,-19.65)+(1-blend)*bore_radius(A,-19.65)
        rows.append(np.c_[np.full(N,x),r*C,r*S])
    Q=np.asarray(rows);lift=-float(Q[:,:,2].min());Q[:,:,2]+=lift
    return Q,lift


def finish(out):
    rng=np.random.default_rng(40937)
    q=lattice(rng,735);s=lattice(rng,401);m=lattice(rng,64)
    grain=np.maximum(0.,q-.21)*.72
    tint=(1+.016*m+.018*s+.026*grain)
    height=.0040*grain+.0018*s+.0025*m
    return material(out,MAT,tint[...,None]*np.array([.609,.374,.278],dtype=np.float32),
        .623+.016*m+.028*grain,height,54.)


def make(out):
    R,lift=profile()
    vv=(R.reshape(-1,3)*.001).tolist()
    fs=[];UV=[]
    I=len(R)
    path=np.r_[0.,np.cumsum(np.linalg.norm(np.roll(R,-1,axis=0)-R,axis=2).mean(axis=1))]
    # arc-length UV constant is in mm; wrap seam is under broad middle-finger cradle.
    for j in range(I):
        k=(j+1)%I
        for i in range(N):
            n=(i+1)%N
            fs.append((j*N+i,j*N+n,k*N+n,k*N+i))
            UV.extend(((path[j]/56.,i/N),(path[j]/56.,(i+1)/N),
                       (path[j+1]/56.,(i+1)/N),(path[j+1]/56.,i/N)))
    m=bpy.data.meshes.new(PART)
    m.from_pydata(vv,[],fs)
    if m.validate():raise ValueError("Bad sleeve topology")
    m.materials.clear();m.materials.append(finish(out))
    m.uv_layers.new(name="Sleeve continuous development").data.foreach_set("uv",np.asarray(UV,np.float32).ravel())
    for f in m.polygons:f.material_index=0;f.use_smooth=True
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free()
    m.update()
    ob=bpy.data.objects.new(PART,m);bpy.context.scene.collection.objects.link(ob)


def revpath(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from main house-building as cwd")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    make(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False)


def hit(T,o,d,length=.123):
    return T.ray_cast(Vector(o),Vector(d),length)[0]


def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(obs)!={PART}:raise ValueError("Expected only the pencil grip, not its prop")
    o=obs[PART];materials=[s.material for s in o.material_slots]
    if not o.data.uv_layers or len(materials)!=1 or materials[0] is None or materials[0].name!=MAT or \
       {f.material_index for f in o.data.polygons}!={0}:
        raise ValueError("Invalid final UV or PBR binding")
    b=bmesh.new();b.from_mesh(o.data);b.transform(o.matrix_world)
    raw=sum(not e.is_manifold for e in b.edges)
    if mode=="glb" and raw:bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    bad=sum(not e.is_manifold for e in b.edges);tiny=sum(f.calc_area()<1.e-14 for f in b.faces)
    V=b.calc_volume(signed=True)*1e6
    P=np.array([tuple(v.co) for v in b.verts])*1000.
    tree=BVHTree.FromBMesh(b);b.free()
    if bad or tiny or not 3.8<V<7.8 or abs(np.min(P[:,2]))>.006 or abs(np.ptp(P[:,0])-40.)>.014:
        raise ValueError("Wrong sleeve scale or topology "+str((bad,tiny,V)))
    _,lift=profile()
    op=[]
    for r in (0.,.72,1.):
        for ang in np.arange(36)*math.tau/36:
            px=float(hex_ray(ang))*r
            for sign in (-1.,1.):
                a=(-sign*.023,px*math.cos(ang)*.001,(lift+px*math.sin(ang))*.001)
                op.append(hit(tree,a,(sign,0.,0.)) is None)
    if not all(op):raise ValueError("The pencil cannot pass the actual through-bore")
    fits=[];wall=[]
    for x in (-18.5,-15.,-11.,-4.,0.,6.,12.,16.,19.0):
        for a in np.arange(72)*math.tau/72:
            o=Vector((x*.001,0.,lift*.001));d=Vector((0,math.cos(a),math.sin(a)))
            inner=hit(tree,o,d,.018)
            outer=hit(tree,o+d*.018,-d,.018)
            if inner is None or outer is None:raise ValueError("Missing bore wall")
            fits.append((inner-o).dot(d)*1000.-float(hex_ray(a)))
            wall.append((outer-inner).dot(d)*1000.)
    if not .112<min(fits)<.22 or max(fits)>.80 or min(wall)<.66:
        raise ValueError("Wrong shaft allowance or wall thickness "+str((min(fits),max(fits),min(wall))))
    dips=[]
    for a,x in zip(SADDLES,[-7.8,-6.7,-5.0]):
        q=Vector((x*.001,0.,lift*.001));v=[]
        for k in (a,a-.42,a+.42):
            d=Vector((0,math.cos(k),math.sin(k)))
            p=hit(tree,q+d*.020,-d,.020)
            if p is None:raise ValueError("Lost grip concavity")
            v.append((p-q).dot(d)*1000.)
        dips.append((v[1]+v[2])*.5-v[0])
    if min(dips)<.38 or max(dips)>1.8:
        raise ValueError("Missing three tactile finger saddles "+str(dips))
    report=dict(status="passed",mode=mode,parts=1,outer_dims_mm=list(np.ptp(P,axis=0)),closed_TPE_cm3=V,
       hex_shaft_flats_mm=HEX_AF,unobstructed_axial_paths=sum(op),shaft_radial_margin_mm=[min(fits),max(fits)],
       wall_thickness_mm=[min(wall),max(wall)],measured_finger_saddle_depth_mm=dips,
       limitation="Actual geometry, not ergonomic fit certification, friction or real hand pressure.")
    with (out/("h409-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(report,fp,indent=2)
    print(json.dumps(report),flush=True)


def plain(n,rgb,rough):
    m=bpy.data.materials.new(n);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF").inputs
    p["Base Color"].default_value=(*rgb,1);p["Roughness"].default_value=rough
    return m


def staged_pencil():
    _,z=profile()
    n=6;theta=np.arange(n)*math.tau/n
    core=(HEX_AF/2)/math.cos(math.pi/6.)
    # The photo-only pencil uses the same across-flats profile audited in the hole.
    prof=[(-55.5,.20),(-55.,.50),(-53.35,1.01),(-43.9,core),(69.7,core),(70.0,core-.13)]
    P=np.concatenate([np.c_[np.full(n,x),r*np.cos(theta),z+r*np.sin(theta)] for x,r in prof])
    f=[tuple(reversed(range(n)))];idx=[2]
    for j in range(len(prof)-1):
        for i in range(n):
            k=(i+1)%n
            f.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
            idx.append(2 if j<2 else (1 if j==2 else 0))
    f.append(tuple((len(prof)-1)*n+i for i in range(n)));idx.append(0)
    m=bpy.data.meshes.new("Photo-only hex HB demonstrator")
    m.from_pydata((P*.001).tolist(),[],f);m.update()
    for name,rgb,rough in [("Photo-only smoke sage casing",(.228,.295,.237),.515),("Photo-only exposed cedar",(.690,.465,.266),.72),
                            ("Photo-only soft graphite point",(.083,.074,.067),.62)]:
        m.materials.append(plain(name,rgb,rough))
    for q,j in zip(m.polygons,idx):q.material_index=j
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free()
    o=bpy.data.objects.new("Photo-only temporary pencil",m);bpy.context.scene.collection.objects.link(o)


def render(out,mode,view,w="1920",spp="64"):
    sc=load(out,ASSET,mode)
    p,t,s={"hero":((-.109,-.077,.118),(0,0,.008),.059),
           "detail":((-.057,-.052,.070),(-.004,0,.008),.043),
           "use":((-.129,-.116,.171),(.003,0,.008),.121)}[view]
    if view=="use":staged_pencil()
    cam=studio(sc);cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.0005
    gr=bpy.data.materials.get("Temporary - matte gray")
    if gr:gr.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.126,.165,.130,1.)
    q=out/(mode+"-"+view+"-"+w+".png")
    if q.exists():raise FileExistsError(q)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(q)
    bpy.ops.render.render(write_still=True)


def main(rev,a,*args):
    out=revpath(rev)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb, or render blend|glb hero|detail|use [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
