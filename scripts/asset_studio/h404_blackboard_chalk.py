"""H404: 'Mado', a set of new blackboard chalk pieces (one category, three colors).
Scale reference (standard chalk ~63 x 11 mm):
 https://rikagaku.co.jp/products/sea-shell-chalk-regular6
Grip-coating photo reference:
 https://hagoromochalk.jp/view/item/000000000026
Original geometry, created chalk-grain recipe; no logos or borrowed textures.
Geometry and visually checked materials only, not physical dust/writing performance.
CLI: -- r02 build | r02 audit blend|glb | r02 render blend|glb hero|detail|use [width] [spp]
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
from worsted import plain

ASSET="H404"
# camera_finish uses this label in PNG filenames; keep it Windows-safe.
MAT="Blackboard chalk with coated grip"
N=160
ITEMS=[("01 Blackboard chalk - porcelain",(-1.0,-16.8,5.0)),
       ("02 Blackboard chalk - pale ochre",(.3,0.,-2.0)),
       ("03 Blackboard chalk - sage dust",(3.45,17.35,-10.0))]
SECTION=[(-31.50,4.42),(-31.49,4.59),(-31.41,4.78),(-31.24,4.95),(-31.00,5.09),
    (-30.63,5.18),(-29.98,5.23),(-27.0,5.28),(-22.,5.34),(-18.,5.38),
    (-13.9,5.40),(-11.2,5.42),(-11.0,5.455),(-10.6,5.477),(-10.1,5.489),
    (-7.,5.51),(0.,5.55),(10.,5.58),(20.,5.61),(25.,5.61),(28.,5.59),
    (29.44,5.56),(30.13,5.49),(30.73,5.34),(31.15,5.08),(31.40,4.76),
    (31.49,4.48),(31.50,4.20)]


def profile():
    a=np.arange(N)*math.tau/N
    rr=1.-.032*np.maximum(0.,np.cos(3*a+.33))**5
    # Smooth extruded press flats and a minute, asymmetric-but-molded corner roll.
    y=rr*np.sin(a)
    z=rr*np.cos(a)
    z=np.maximum(z,-.960)
    return np.asarray([np.c_[np.full(N,x),y*r,z*r] for x,r in SECTION])


def transform(i, rows):
    name,(x,y,angle)=ITEMS[i]
    c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
    P=rows.copy()
    P[:,:,0]=rows[:,:,0]*c-rows[:,:,1]*s+x
    P[:,:,1]=rows[:,:,0]*s+rows[:,:,1]*c+y
    P[:,:,2]-=float(P[:,:,2].min())
    return P


def finish(out):
    rng=np.random.default_rng(404518)
    n=2048;u=(np.arange(n,dtype=np.float32)+.5)[None,:]/n
    pore=np.clip((lattice(rng,570)-.49)*.73,0,1)
    granular=lattice(rng,237);body=lattice(rng,67)
    v=(np.arange(n,dtype=np.float32)+.5)[:,None]/n
    mode=np.clip((3*v).astype(int),0,2)
    palette=np.array([(.864,.817,.719),(.761,.568,.306),(.557,.655,.464)],np.float32)
    # Soft dip boundary aligns with the fraction x=-11 mm, not with the open working tip.
    film=np.clip((u-.3195)/.012,0,1)*np.clip((.982-u)/.022,0,1)
    film=film*film*(3.-2*film)
    powder_scale=(1.-.47*film)
    cr=.035*granular+.012*body-.041*pore
    grade=(1.+cr*powder_scale-.036*film)[...,None]*palette[mode]
    rough=.805-.239*film+.028*granular+.032*pore
    h=powder_scale*(.008*granular-.012*pore)+.0031*body
    return material(out,MAT,grade,rough,h,62.)


def create_piece(i,mat):
    name,_=ITEMS[i]; P=transform(i,profile())
    f=[];uv=[]
    # Unique uncoated atlas cap basins, no UV tangents collapse at center or edges.
    bands=1./3.
    y0=i*bands+.024;y1=(i+1)*bands-.024
    for j in range(len(P)-1):
        u0=(SECTION[j][0]+31.5)/63.;u1=(SECTION[j+1][0]+31.5)/63.
        for k in range(N):
            h=(k+1)%N
            v0=y0+(y1-y0)*k/N; v1=y0+(y1-y0)*(k+1)/N
            f.append((j*N+k,j*N+h,(j+1)*N+h,(j+1)*N+k))
            uv.extend(((u0,v0),(u0,v1),(u1,v1),(u1,v0)))
    for j in (0,len(P)-1):
        f.append(tuple(j*N+k for k in range(N)))
        uv.extend((.12+.008*y,y0+(y1-y0)*.5+.0036*z) for _,y,z in profile()[j])
    m=bpy.data.meshes.new(name)
    m.from_pydata((P.reshape(-1,3)*.001).tolist(),[],f)
    if m.validate():
        raise ValueError("Bad chalk topology")
    m.materials.clear();m.materials.append(mat)
    m.uv_layers.new(name="Cylindrical print-free material atlas").data.foreach_set("uv",np.array(uv,np.float32).ravel())
    for f in m.polygons:
        f.material_index=0;f.use_smooth=len(f.vertices)==4
    q=bmesh.new();q.from_mesh(m);bmesh.ops.recalc_face_normals(q,faces=list(q.faces));q.to_mesh(m);q.free()
    m.update()
    ob=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(ob)
    return ob


def path_for(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or int(rev[1:]) < 2 or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use r02 or later from house-building; preserve the attempted r01")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    mat=finish(out)
    for i in range(len(ITEMS)):
        create_piece(i,mat)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=True)


def inspect(ob,mode,i):
    slots=[s.material for s in ob.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=MAT or not ob.data.uv_layers or \
       {p.material_index for p in ob.data.polygons}!={0}:
        raise ValueError("Chalk coatings did not re-open correctly")
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    raw=sum(not e.is_manifold for e in b.edges)
    if mode=="glb" and raw:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    faults=sum(not e.is_manifold for e in b.edges);tiny=sum(f.calc_area()<1e-14 for f in b.faces)
    vol=b.calc_volume(signed=True)
    xyz=np.array([tuple(v.co) for v in b.verts])*1000.
    T=BVHTree.FromBMesh(b);b.free()
    if faults or tiny or not 4.9<vol*1e6<6.55 or abs(xyz[:,2].min())>.004:
        raise ValueError("Chalk mesh scale/closure/ground issue "+str((raw,faults,tiny,vol,xyz[:,2].min())))
    _,(x,y,a)=ITEMS[i]
    u=Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0.))
    v=Vector((-u.y,u.x,0.))
    p=Vector((.001*x,.001*y,.001*(-profile()[:,:,2].min())))
    # Reopened axial end-face targets and real taper probes, against world triangles.
    endpoints=[]
    for sign in (-1,1):
        for d in (-.0017,0.,.0017):
            zpos=p+v*d
            surface,_,_,_=T.ray_cast(zpos+sign*.036*u,-sign*u,.02)
            if surface is None or abs((surface-p).dot(u)*sign*1000-31.5)>.015:
                raise ValueError("Missing molded working end")
            endpoints.append(round((surface-p).dot(u)*1000,4))
    radii=[]
    for x in (-26.,0.,25.):
        vals=[]
        for deg in range(0,360,15):
            angle=math.radians(deg)
            dr=v*math.sin(angle)+Vector((0,0,math.cos(angle)))
            q=p+u*(x*.001)
            hit,_,_,_=T.ray_cast(q,dr,.010)
            if hit is None:raise ValueError("Cambered section has gap")
            vals.append((hit-q).length*1000)
        radii.append([min(vals),max(vals)])
    if not (radii[0][1]+.18<radii[-1][1] and 5.1<radii[-1][0]<=radii[-1][1]<5.73):
        raise ValueError("Expected shallow chalk taper and pressed grip flats "+str(radii))
    ps=xyz[:,:2].dot(np.array([u.x,u.y]))
    span=float(ps.max()-ps.min())
    if abs(span-63.)>.015:
        raise ValueError("Scale drift from 63 mm")
    return T,dict(name=ob.name,actual_length_mm=span,volume_cm3=vol*1.e6,no_manifold_edges=faults,
                  zero_area_faces=tiny,ground_mm=float(xyz[:,2].min()),axis_cap_hits_mm=endpoints,
                  actual_working_mid_grip_radii_mm=radii)


def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(obs)!={n for n,_ in ITEMS}:
        raise ValueError("Expected three chalk sticks, not props or staging")
    ret=[inspect(obs[n],mode,i) for i,(n,_) in enumerate(ITEMS)]
    pairs=[len(T.overlap(U)) for i,(T,_) in enumerate(ret) for U,_ in ret[:i]]
    if any(pairs):
        raise ValueError("Chalk pieces intersect")
    receipt=dict(status="passed",mode=mode,category_count=1,sticks=[r for _,r in ret],intersecting_pairs=pairs,
                 limitation="Real reopened geometry and material bindings, not real writing or dust tested.")
    with (out/("h404-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(receipt,fp,indent=2)
    print(json.dumps(receipt),flush=True)


def scene_board(sc):
    # Photo-only dark slate panel, to immediately read as blackboard chalk.
    bpy.ops.mesh.primitive_plane_add(size=.25,location=(0,0,.00005))
    board=bpy.context.object
    board.name="Photo-only warm charcoal writing board"
    board.data.materials.append(plain("Photo-only warm charcoal slate",(.071,.079,.068),.83))
    for o in (ob for ob in sc.objects if ob.name in {n for n,_ in ITEMS}):
        o.location.z+=.00005
    # A quiet original freeform swatch at the front edge; this is not measured residue.
    w=plain("Photo-only deposited warm chalk",(.566,.516,.418),.96)
    for j in range(7):
        m=bpy.data.curves.new("Photo-only chalk stroke",type="CURVE");m.dimensions="3D"
        m.bevel_depth=.000045+.0000035*j;m.bevel_resolution=2
        l=m.splines.new("POLY");l.points.add(19)
        for k,p in enumerate(l.points):
            t=k/19;x=-.030+t*.043
            p.co=(x,-.038+.005*math.sin(2.3*t)+.00014*j+.000075*math.sin(k*.61+j),.000089,1.)
        obj=bpy.data.objects.new("Photo-only chalk transfer example",m);sc.collection.objects.link(obj);obj.data.materials.append(w)


def render(out,mode,view,width="1920",spp="64"):
    p,t,s={"hero":((-.11,-.095,.14),(0,0,.004),.108),
           "detail":((-.105,-.048,.054),(-.025,-.004,.005),.057),
           "use":((-.115,-.130,.157),(0,-.008,.004),.128)}[view]
    sc=load(out,ASSET,mode)
    dest=out/(mode+"-"+view+"-"+width+".png")
    if dest.exists():raise FileExistsError(dest)
    cam=studio(sc);cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.clip_start=.0006;cam.data.ortho_scale=s
    if view in ("hero","use"):scene_board(sc)
    sc.render.resolution_x=int(width);sc.render.resolution_y=int(width)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)


def main(rev,action,*args):
    out=path_for(rev)
    if action=="build" and not args:return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb, or render blend|glb hero|detail|use [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
