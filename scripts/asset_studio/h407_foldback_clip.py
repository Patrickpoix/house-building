"""H407 Kagi / 25 mm foldback binder clip.
Official size, finish and folding-handle references, not reproduced models:
 https://rapesco.com/product/25mm-foldback-clips/
 https://bungu.plus.co.jp/product/bind/clip/double_clip/
A closed solid spring-sheet stamping and two actual inserted wire bails. The paired
morph shows a plausible 1.33 mm sheet stack. No spring load, strength or sheet count
claimed. Paper props and staged handles never overwrite the exported asset.
CLI from main house-building: -- r01 build | audit blend|glb |
 render blend|glb hero|detail|use [px] [samples].
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from lookdev import load,orient,studio

ASSET="H407"
BODY="01 Continuous pressed spring sheet"
TOP="02 Captured upper foldback bail"
BOT="03 Captured lower foldback bail"
BODMAT="Powder coated smoked sage spring steel"
WIREMAT="Warm nickel smooth bail wire"
SHAPE="Open for 133 hundredths mm stack"
CR=.935
T=.34
D=.60
PIVY=8.30
PIVZ=1.20
WR=.55
PAPER=1.33
WIDTH=25.
N=36
MATS={BODY:BODMAT,TOP:WIREMAT,BOT:WIREMAT}


def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def bezier(p,q,r,s,n):
    t=np.linspace(0.,1.,n)[:,None]
    a,b,c,d=[np.array(x) for x in [p,q,r,s]]
    return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d


def profile(opened=False):
    delta=D if opened else 0.
    center=np.array((PIVY,-PIVZ-delta))
    angle=np.linspace(-1.12,3.72,101)
    curl=center+CR*np.c_[np.cos(angle),np.sin(angle)]
    lower=bezier((-7.5,-6.82),(-4.94,-6.82),(5.2,-3.67-delta),curl[0],104)
    wing=np.concatenate((lower,curl[1:]))
    upper=wing.copy();upper[:,1]*=-1
    a=np.linspace(0.,math.pi,109)
    back=np.c_[-7.5-2.35*np.sin(a),6.82*np.cos(a)]
    return np.concatenate((upper[::-1],back[1:-1],wing))


def plate_pts(opened=False,LIFT=None):
    p=profile(opened)
    v=np.gradient(p,axis=0);v/=np.linalg.norm(v,axis=1)[:,None]
    n=np.c_[-v[:,1],v[:,0]]
    a=p+n*T*.5;b=p-n*T*.5
    def coords(A,B):
        return np.asarray([[(-WIDTH*.5,*a),(WIDTH*.5,*a),(WIDTH*.5,*b),(-WIDTH*.5,*b)]
                           for a,b in zip(A,B)])
    pts=coords(a,b)
    lift=float(-np.min(pts[:,:,2])) if LIFT is None else LIFT
    pts[:,:,2]+=lift
    return pts,lift


LEFT=[(-10.2,0),(-11.9,0),(-13.20,0),(-13.86,0),(-14.32,.36),(-14.42,1.25),
      (-14.33,2.40),(-13.76,3.85),(-12.55,5.31),(-10.61,7.04),
      (-8.70,9.73),(-6.78,12.2),(-5.42,13.06),(-3.82,13.37),(0,13.45)]


def bail_curve():
    p=np.array(LEFT+[(-x,y) for x,y in reversed(LEFT[:-1])])
    L=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    directions=np.gradient(p,L,axis=0,edge_order=2)
    out=[]
    for i in range(len(p)-1):
        ds=L[i+1]-L[i];p0,p1=p[i],p[i+1]
        s=np.linspace(0.,1.,max(5,int(math.ceil(ds/.22))+1))[:-1,None]
        # Local interpolating spline; end insertions are coaxial and dead straight.
        v0,v1=directions[i],directions[i+1]
        if i<=1 or i>=len(p)-3:v0=np.array([np.sign(p1[0]-p0[0]),0.])
        if i<=1 or i>=len(p)-3:v1=v0
        out.extend((2*s**3-3*s*s+1)*p0+(s**3-2*s*s+s)*ds*v0+
                   (-2*s**3+3*s*s)*p1+(s**3-s*s)*ds*v1)
    return np.asarray([*out,p[-1]])


def bail_pts(side,opened,lift):
    path=bail_curve()
    angle=math.radians(20. if opened else 16.)
    p=np.c_[path[:,0],PIVY+path[:,1]*math.cos(angle),
            lift+side*(PIVZ+(D if opened else 0.)+path[:,1]*math.sin(angle))]
    d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
    ax=np.cross(d,[0.,0.,1.]);ax/=np.linalg.norm(ax,axis=1)[:,None]
    bx=np.cross(d,ax)
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    r=WR-.067*(1.-ease(np.minimum(s,s[-1]-s)/.21))
    t=np.arange(N)*math.tau/N
    return p[:,None,:]+r[:,None,None]*(ax[:,None,:]*np.cos(t)[None,:,None]+bx[:,None,:]*np.sin(t)[None,:,None])


def plain(name,rgb,rough,metal):
    m=bpy.data.materials.new(name)
    m.use_nodes=True;m.diffuse_color=(*rgb,1)
    q=m.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*rgb,1);q["Roughness"].default_value=rough
    q["Metallic"].default_value=metal
    return m


def solid(name,rings,pose,mat):
    nr,n=rings.shape[:2];m=bpy.data.meshes.new(name)
    faces=[tuple(reversed(range(n)))]
    uv=[(.12+.02*math.cos(i*math.tau/n),.12+.02*math.sin(i*math.tau/n)) for i in reversed(range(n))]
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(rings,axis=0),axis=2).mean(axis=1))]
    u=length/length[-1]
    for i in range(nr-1):
        j=i+1
        for k in range(n):
            l=(k+1)%n
            faces.append((i*n+k,i*n+l,j*n+l,j*n+k))
            uv.extend(((u[i],k/n),(u[i],(k+1)/n),(u[j],(k+1)/n),(u[j],k/n)))
    faces.append(tuple((nr-1)*n+j for j in range(n)))
    uv.extend((.86+.02*math.cos(i*math.tau/n),.12+.02*math.sin(i*math.tau/n)) for i in range(n))
    m.from_pydata((rings.reshape(-1,3)*.001).tolist(),[],faces)
    if m.validate():raise ValueError("Invalid molded geometry "+name)
    m.materials.clear();m.materials.append(mat)
    m.uv_layers.new(name="Formed part arc length UV").data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
    for f in m.polygons:
        f.material_index=0
        f.use_smooth=len(f.vertices)==4 and (n>4 or (f.index-1)%n in (0,2))
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free()
    m.update()
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    o.shape_key_add(name="Basis")
    key=o.shape_key_add(name=SHAPE)
    for prop,p in zip(key.data,pose.reshape(-1,3)*.001):
        prop.co=p
    key.value=0.
    return o


def locate(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from the main house-building directory")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    p,lift=plate_pts(False);q,_=plate_pts(True,lift)
    sage=plain(BODMAT,(.216,.272,.209),.407,.19)
    nickel=plain(WIREMAT,(.526,.394,.252),.305,.94)
    solid(BODY,p,q,sage)
    for n,side in ((TOP,1),(BOT,-1)):
        solid(n,bail_pts(side,False,lift),bail_pts(side,True,lift),nickel)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
         export_texcoords=True,export_normals=True,export_morph=True,export_apply=False)


def mesh_data(o,mode):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=MATS[o.name] or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Missing material or UV "+o.name)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);ev.to_mesh_clear()
    if mode=="glb" and any(not ed.is_manifold for ed in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    faults=sum(not ed.is_manifold for ed in b.edges);tiny=sum(f.calc_area()<1.e-14 for f in b.faces)
    V=b.calc_volume(signed=True)*1e9
    seen=set();groups=0
    for f in b.faces:
        if f in seen:continue
        groups+=1;seen.add(f);todo=[f]
        while todo:
            for ed in todo.pop().edges:
                for other in ed.link_faces:
                    if other not in seen:
                        seen.add(other);todo.append(other)
    P=np.array([tuple(v.co) for v in b.verts])*1000.
    tree=BVHTree.FromBMesh(b);b.free()
    if faults or tiny or groups!=1 or V<=0:
        raise ValueError("Closed mesh failed "+str((o.name,faults,tiny,groups,V)))
    return tree,P,V


def hit(T,origin,d,L=.046):
    return T.ray_cast(Vector(origin),Vector(d),L)[0]


def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(obs)!=set(MATS):raise ValueError("Wrong exported asset components")
    keys={}
    for n,o in obs.items():
        s=o.data.shape_keys
        if s is None or s.key_blocks.get(SHAPE) is None:
            raise ValueError("Missing editable spring configuration "+n)
        k=s.key_blocks[SHAPE]
        if abs(k.value)>.001:raise ValueError("The deliverable must save in the default pose")
        keys[n]=k
    profile_stats=[]
    _,lift=plate_pts(False)
    for pose in (0.,1.):
        for k in keys.values():k.value=pose
        bpy.context.view_layer.update()
        parts={n:mesh_data(o,mode) for n,o in obs.items()}
        trees={n:m[0] for n,m in parts.items()}
        body=trees[BODY]
        if any(trees[a].overlap(trees[b]) for a,b in ((BODY,TOP),(BODY,BOT),(TOP,BOT))):
            raise ValueError("Wire/hinge/body interference at morph weight "+str(pose))
        plate=parts[BODY][1]
        if abs(np.ptp(plate[:,0])-WIDTH)>.014 or abs(plate[:,2].min())>.005:
            raise ValueError("Wrong 25 mm body width or support plane")
        gaps=[]
        for x in (-10.6,-8.,-4.,0.,4.,8.,10.6):
            O=(x*.001,PIVY*.001,lift*.001)
            u=hit(body,O,(0,0,1));d=hit(body,O,(0,0,-1))
            if u is None or d is None:raise ValueError("Jaw surface gap ray missed")
            gaps.append((u.z-d.z)*1000.)
        expect=2.*(PIVZ+pose*D-CR-T*.5)
        if any(abs(g-expect)>.013 for g in gaps):
            raise ValueError("Unexpected true jaw gap "+str((gaps,expect)))
        hubg=[]
        for side,n in ((1,TOP),(-1,BOT)):
            z=lift+side*(PIVZ+pose*D)
            for x in (-11.8,-11.1,-10.65,10.65,11.1,11.8):
                for deg in (-51.,-20.,14.,48.):
                    a=math.radians(deg); dr=Vector((0.,math.cos(a),-side*math.sin(a)))
                    O=(x*.001,PIVY*.001,z*.001)
                    shell=hit(body,O,dr,.003);wire=hit(trees[n],O,dr,.003)
                    if shell is None or wire is None:raise ValueError("Missing curl bore or inserted pin")
                    hubg.append((shell-wire).dot(dr)*1000.)
        if not .195<min(hubg)<=max(hubg)<.237:
            raise ValueError("Wrong captive handle ease "+str((min(hubg),max(hubg))))
        if pose:
            # Actual sheet/jaw surfaces must flank, not puncture, the inserted virtual pages.
            for n,(_,P,_) in parts.items():
                s=P[(P[:,1]>3.2)&(P[:,1]<21.2)]
                if np.any(np.abs(s[:,2]-lift)<PAPER*.5-.004):
                    raise ValueError("In-use paper volume intersects "+n)
        profile_stats.append(dict(pose=pose,measured_jaw_mm=[min(gaps),max(gaps)],real_barrel_rays=len(hubg),
          barrel_pin_clearance_mm=[min(hubg),max(hubg)],volumes_mm3={n:p[2] for n,p in parts.items()}))
    for k in keys.values():k.value=0.
    row=dict(status="passed",mode=mode,mesh_parts=3,paper_stack_mm=PAPER,poses=profile_stats,
          limitation="Geometric opened shape only; no clamping, fatigue or real sheet-count test.")
    with (out/("h407-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(row,fp,indent=2)
    print(json.dumps(row),flush=True)


def stage_paper():
    _,lift=plate_pts(False)
    top=lift+PAPER*.5
    for i in range(8):
        thickness=PAPER/8.
        rgb=(.725+i*.004,.663+i*.004,.533+i*.005)
        bpy.ops.mesh.primitive_cube_add(size=1.,location=(.00018*i,.02595+.00017*(i%3),(top-(i+.5)*thickness)*.001))
        p=bpy.context.object
        p.scale=(.064,.0455,thickness*.001)
        p.name="Photo-only note stock layer "+str(i)
        p.data.materials.append(plain("Photo-only page color "+str(i),rgb,.865,0.))


def render(out,mode,view,w="1920",spp="64"):
    sc=load(out,ASSET,mode)
    destinations=out/(mode+"-"+view+"-"+w+".png")
    if destinations.exists():raise FileExistsError(destinations)
    goal={"hero":((.063,-.066,.063),(0,.004,.009),.051),
          "detail":((.049,.020,.035),(.006,.006,.009),.032),
          "use":((.054,-.058,.056),(0,.004,.009),.059)}
    p,t,m=goal[view]
    cam=studio(sc);cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.ortho_scale=m;cam.data.clip_start=.0006
    mat=bpy.data.materials.get("Temporary - matte gray")
    if mat:mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.443,.403,.335,1.)
    if view=="use":
        for o in sc.objects:
            if o.name in MATS:o.data.shape_keys.key_blocks[SHAPE].value=1.
        stage_paper()
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(destinations)
    bpy.ops.render.render(write_still=True)


def main(rev,action,*args):
    out=locate(rev)
    if action=="build" and not args:return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
