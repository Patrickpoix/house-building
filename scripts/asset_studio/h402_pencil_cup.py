"""H402 / Shelfwell: compact upright desk pencil cup with usable high and low bays.

Original ash veneer shell on a recessed iron ballast; molded resilient saddle insert
raises short stubs about 33 mm; the rear bay takes long pencils. No commercial
geometry, mark, or source photo is redistributed. The visible use props are NOT exported.
References:
 https://grovemade.com/product/wood-pen-cup/?initial=72
 https://www.yamazakihome.com/en/products/h10260
No physical stability, material composition or tooling certification; all checks are geometric.
Run from the main house-building directory. -- r01 build | audit blend|glb |
 render blend|glb hero|detail|use [width] [samples].
"""
from pathlib import Path
import json, math, re, sys

sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio
from worsted import plain

ASSET="H402"
SHELL="01 Open sculptural ash shell"
RISER="02 Removable deep-green stepped pencil saddle"
BASE="03 Recessed satin cast-iron ballast"
PAD="04 Grounding cork pad"
N=192
Z_FLOOR=10.70
Z_SHELF=44.80
# exterior and interior own continuous positive-thickness shell. Front rim is low (-Y), back high.
BODY=[
    (2.5,2.1,7.8,0),(37.2,30.1,7.8,0),(41.3,33.0,7.8,0),
    (43.0,34.9,8.09,0),(44.1,35.8,9.05,0),(44.8,36.45,10.68,0),
    (45.1,36.77,12.3,0),(45.5,37.13,18,0),(46.4,37.9,30,0),(47.2,38.8,46,0),
    (47.75,39.3,64,1.5),(47.85,39.4,79,3.1),(47.45,39.0,90,5.5),
    (47.1,38.65,96.1,7.4),(46.9,38.45,98.0,8.4),(46.45,38.05,98.8,8.6),
    (45.8,37.45,99.26,8.6),(45.0,36.7,99.48,8.6),(43.96,35.64,99.45,8.6),
    (42.83,34.57,99.12,8.6),(41.94,33.78,98.47,8.5),(41.54,33.4,97.61,8.4),
    (41.30,33.22,96.32,7.4),(41.19,33.13,92.0,5.7),(41.13,33.08,80,3.1),
    (41.0,33.,60,1.0),(40.8,32.8,41,0),(40.45,32.58,24,0),(40.19,32.36,15.4,0),
    (39.90,32.06,13.4,0),(39.38,31.54,12.0,0),(38.52,30.68,11.15,0),
    (37.38,29.54,10.79,0),(36.25,28.45,Z_FLOOR,0),(2.5,2.1,Z_FLOOR,0),
]
BASE_PROFILE=[(2,1.8,1.32,0),(37.7,30.3,1.32,0),(39.1,31.4,1.55,0),
    (39.71,31.88,2.15,0),(40.0,32.12,3.22,0),(40.73,32.53,5.52,0),
    (41.04,32.81,6.83,0),(40.73,32.52,7.55,0),(40.0,31.9,7.72,0),(2,1.8,7.72,0)]
PAD_PROFILE=[(2,1.7,0,0),(36.3,29.1,0,0),(37.3,30,.17,0),(37.65,30.24,.53,0),
    (37.65,30.24,1.12,0),(37.42,30.02,1.30,0),(2,1.7,1.30,0)]
# Profile of saddle: y, outside half-width, top z (underside is pulled in at every band).
# Raised aft ridge keeps short stubs from disappearing into the lower rear bay.
TOP=[(-28.40,11.7,43.7),(-28.10,15.4,44.4),(-26.9,19.2,44.8),(-24.0,24.4,44.8),
     (-21.0,28.0,44.8),(-16.0,31.4,44.8),(-12.0,33.3,44.8),(-10.0,34.1,45.2),
     (-8.20,35.0,46.50),(-6.75,35.32,49.74),(-5.60,35.30,55.8),
     (-4.40,35.14,60.55),(-3.30,34.8,62.65),(-2.10,34.2,62.68),(-1.55,33.7,61.70)]
SHORT=[(-18.,-21.0,4.1,79.),(0.,-21.,4.1,86.),(18.,-21.,4.1,82.)]
LONG=[(-19.,13.8,4.1,154.),(0.,20.,4.1,151.),(19.,12.,4.1,160.)]
MATS={SHELL:"Clear-oiled pale ash wrapping grain",RISER:"Soft sage mineral-filled pencil saddle",
      BASE:"Satin graphitic cast iron",PAD:"Fine natural cork underside"}


def mm(points):
    return [(a*.001,b*.001,c*.001) for a,b,c in points]


def ring(row, count=N, power=.8):
    x,y,z,s=row
    # Count divisible by four, so shoulder and support dimensions have exact axis samples.
    t=np.arange(count)*math.tau/count
    c,d=np.cos(t),np.sin(t)
    return np.c_[x*np.copysign(np.abs(c)**power,c),y*np.copysign(np.abs(d)**power,d),z+s*d]


def solid(name,points,faces,mat,smooth=True,uv=None):
    m=bpy.data.meshes.new(name)
    m.from_pydata(mm(points),[],faces)
    if m.validate(verbose=True):
        raise ValueError("Invalid topology: "+name)
    m.update()
    ob=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(ob)
    m.materials.clear()
    m.materials.append(mat)
    for f in m.polygons:
        f.material_index=0
        f.use_smooth=smooth and len(f.vertices)==4
    if uv is not None:
        a=np.asarray(uv,dtype=np.float32)
        if a.size!=2*len(m.loops) or not np.isfinite(a).all():
            raise ValueError("Invalid corner UV: "+name)
        m.uv_layers.new(name="Physical material wrap").data.foreach_set("uv",a.ravel())
    b=bmesh.new()
    b.from_mesh(m)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    b.to_mesh(m)
    b.free()
    return ob


def loft(name,profile,mat):
    rings=np.asarray([ring(p) for p in profile])
    widest=rings[int(np.argmax(np.array(profile)[:,0])),:,:2]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.roll(widest,-1,axis=0)-widest,axis=1))]
    uv_v=arc/arc[-1]
    u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(rings,axis=0),axis=2).mean(axis=1))]/arc[-1]
    f=[tuple(reversed(range(N)))]
    uv=[(.50+rings[0,k,0]/200,.50+rings[0,k,1]/200) for k in f[0]]
    for j in range(len(rings)-1):
        for k in range(N):
            n=(k+1)%N
            f.append((j*N+k,j*N+n,(j+1)*N+n,(j+1)*N+k))
            # Seat/treads are mapped in planar coordinates; the visible ash wraps on real arc length.
            if name==SHELL and (j in (0,1,len(rings)-2)):
                uv.extend((.52+rings[a,b,0]/200,.58+rings[a,b,1]/200)
                          for a,b in ((j,k),(j,n),(j+1,n),(j+1,k)))
            else:
                uv.extend(((u[j],uv_v[k]),(u[j],uv_v[k+1]),(u[j+1],uv_v[k+1]),(u[j+1],uv_v[k])))
    f.append(tuple((len(rings)-1)*N+k for k in range(N)))
    uv.extend((.52+rings[-1,k,0]/200,.58+rings[-1,k,1]/200) for k in range(N))
    return solid(name,rings.reshape(-1,3),f,mat,uv=uv)


def saddle(mat):
    verts=[]
    for y,w,z in TOP:
        # Bottom flares less than the rim. This keeps the broad seat entirely on the flat floor.
        y0=-13.9+(y+13.9)*.81
        verts.extend([(-w,y,z),(w,y,z),(-w*.81,y0,10.775),(w*.81,y0,10.775)])
    f=[(0,1,3,2)]
    for j in range(len(TOP)-1):
        i=4*j
        f.extend(((i,i+4,i+5,i+1),(i+2,i+3,i+7,i+6),
                  (i,i+2,i+6,i+4),(i+1,i+5,i+7,i+3)))
    i=4*(len(TOP)-1)
    f.append((i,i+2,i+3,i+1))
    ob=solid(RISER,verts,f,mat,False)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True);bpy.context.view_layer.objects.active=ob
    edge=ob.modifiers.new("Rounded molded shoulder","BEVEL")
    edge.width=.00105;edge.segments=4;edge.limit_method="ANGLE";edge.angle_limit=.18
    bpy.ops.object.modifier_apply(modifier=edge.name)
    # Assign after modifier, guaranteeing no unbound polygons.
    ob.data.materials.clear();ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.material_index=0
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(64), island_margin=.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def finish(out):
    rng=np.random.default_rng(402282)
    n=2048;a=(np.arange(n,dtype=np.float32)+.5)/n
    u,v=a[None,:],a[:,None]
    # rift-sawn ash: long drawn bands with measured-scale ray flecks and a sparse vessel texture.
    curl=v+.0014*np.sin(math.tau*(2*u+4*v))+.00105*np.sin(math.tau*(4*u-2*v)+.24)
    early=np.sin(math.tau*(55*curl+.25*np.sin(math.tau*(3*curl))))
    fine=np.cos(math.tau*(381*curl))
    broad=lattice(rng,12);spark=lattice(rng,211)
    pores=(np.maximum(0,np.cos(math.tau*(613*curl)))**9)*np.clip((spark-.29)*.47,0,1)
    tone=1+.063*early+.031*broad+.016*fine-.105*pores
    ash=material(out,MATS[SHELL],tone[...,None]*np.array([.774,.612,.421],dtype=np.float32),
       .475+.018*broad+.022*early+.029*pores,.014*early+.0034*fine-.026*pores,279.)
    # Soft-touch sage rather than faux dirt: evenly distributed color-calibrated molding granules.
    body=lattice(rng,65);grain=lattice(rng,670)
    fleck=np.clip((grain-.65)*.33,0,1)
    sage=material(out,MATS[RISER],(1+.025*body+.11*fleck)[...,None]*np.array([.346,.389,.304],dtype=np.float32),
      .76+.023*body+.034*fleck,.0038*body+.0102*fleck,112.)
    iron=plain(MATS[BASE],(.119,.101,.082),.47)
    iron.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.82
    cork=plain(MATS[PAD],(.262,.162,.083),.83)
    return ash,sage,iron,cork


def validate_model_material(ob):
    slots=[s.material for s in ob.material_slots]
    if (len(slots)!=1 or slots[0] is None or slots[0].name!=MATS[ob.name] or
        {p.material_index for p in ob.data.polygons}!={0} or not ob.data.uv_layers):
        raise ValueError("Bad UV or incomplete PBR binding: "+ob.name)


def path_for(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from house-building as cwd")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    ash,sage,iron,cork=finish(out)
    for ob in (loft(SHELL,BODY,ash),saddle(sage),loft(BASE,BASE_PROFILE,iron),loft(PAD,PAD_PROFILE,cork)):
        validate_model_material(ob)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=True)
    if any((out/(ASSET+"."+ext)).stat().st_size<1024 for ext in ("blend","glb")):
        raise ValueError("Incomplete export")


def metrics(ob, mode):
    validate_model_material(ob)
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    raw=sum(not e.is_manifold for e in b.edges)
    if mode=="glb" and raw:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold for e in b.edges)
    tiny=sum(f.calc_area()<1.e-14 for f in b.faces)
    vol=b.calc_volume(signed=True)
    X=np.array([tuple(v.co) for v in b.verts])
    comp=0;used=set()
    for f in b.faces:
        if f in used:
            continue
        comp+=1;stack=[f];used.add(f)
        while stack:
            for d in stack.pop().edges:
                for g in d.link_faces:
                    if g not in used:
                        used.add(g);stack.append(g)
    tree=BVHTree.FromBMesh(b); b.free()
    row={"raw_open":raw,"open":bad,"tiny_faces":tiny,"parts":comp,"volume_cm3":vol*1e6,
         "range_mm":[list(X.min(0)*1000),list(X.max(0)*1000)],"material":MATS[ob.name]}
    if bad or tiny or comp!=1 or vol<=0:
        raise ValueError(ob.name+" invalid closed mesh: "+str(row))
    return tree,row


def hit(tree,pos,direction=(0.,0.,-1.),length=.28):
    return tree.ray_cast(Vector(pos),Vector(direction),length)[0]


def audit(out,mode):
    scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in scene.objects if o.type=="MESH"}
    if set(obs)!=set(MATS):
        raise ValueError("Mismatched deliverable parts: "+str(set(obs)))
    members={name:metrics(ob,mode) for name,ob in obs.items()}
    sh,st,ba,pa=[members[k][0] for k in (SHELL,RISER,BASE,PAD)]
    intersections={}
    for a,b in ((SHELL,RISER),(SHELL,BASE),(BASE,PAD)):
        count=len(members[a][0].overlap(members[b][0]))
        intersections[a+" | "+b]=count
        if count:
            raise ValueError("Unexpected solid contact/penetration "+str((a,b,count)))
    support=[]
    pos=[(0,0),(12,9),(-12,9),(12,-9),(-12,-9),(0,-18),(0,18)]
    for x,y in pos:
        xy=(x*.001,y*.001)
        gp=hit(pa,(*xy,-.003),(0,0,1),.01)
        ptop=hit(pa,(*xy,.002))
        bot=hit(ba,(*xy,.000),(0,0,1),.010)
        shellbase=hit(sh,(*xy,.005),(0,0,1),.007)
        casttop=hit(ba,(*xy,.009))
        if any(p is None for p in (gp,ptop,bot,shellbase,casttop)):
            raise ValueError("Missing real grounding or assembled support")
        support.append((gp.z*1000,(bot.z-ptop.z)*1000,(shellbase.z-casttop.z)*1000))
    if any(abs(p[0])>.003 or not .001<p[1]<.07 or not .035<p[2]<.125 for p in support):
        raise ValueError("Unexpected support stack "+str(support))
    saddle_gaps=[]
    for x,y in [(-15,-21),(0,-23),(15,-21),(-17,-12),(0,-9),(17,-12)]:
        xy=(x*.001,y*.001)
        sb=hit(st,(*xy,.01073),(0,0,1),.01)
        floor=hit(sh,(*xy,.01074),(0,0,-1),.006)
        if sb is None or floor is None:
            raise ValueError("Raised saddle not grounded")
        saddle_gaps.append((sb.z-floor.z)*1000)
    if not all(.055<g<.10 for g in saddle_gaps):
        raise ValueError("Raised saddle seat failed "+str(saddle_gaps))
    depths={}
    for bay,entries,expected_z in (("short",SHORT,Z_SHELF),("long",LONG,Z_FLOOR)):
        touches=[]
        for x,y,r,L in entries:
            for inc in [0.]+[1. for _ in range(12)]:
                j=len(touches)%13
                ang=math.tau*(j-1)/12.
                X=(x+r*inc*math.cos(ang))*.001
                Y=(y+r*inc*math.sin(ang))*.001
                hits=[p.z*1000 for tree in (sh,st) if (p:=hit(tree,(X,Y,.233))) is not None]
                if not hits or abs(max(hits)-expected_z)>.32:
                    raise ValueError(f"Pen-sized vertical path in {bay} bay is blocked/missing at {X,Y}: {hits}")
                touches.append(max(hits))
        depths[bay]={"cylinder_paths":len(touches),"floor_range_mm":[min(touches),max(touches)]}
    thickness=[]
    for z in (22.,42.,71.,86.):
        for degree in range(0,360,15):
            a=math.radians(degree);d=np.array((math.cos(a),math.sin(a),0.))
            origin=np.array((0.,0.,z*.001))
            inn=hit(sh,origin,d,.079);out_edge=hit(sh,origin+d*.079,-d,.079)
            if inn is None or out_edge is None:
                raise ValueError("Missing bowl wall at "+str((z,degree)))
            thickness.append(float((out_edge-inn).dot(Vector(d))*1000))
    if min(thickness)<3.8 or max(thickness)>11.0:
        raise ValueError("Questionable shell thickness "+str((min(thickness),max(thickness))))
    iron_cm3=members[BASE][1]["volume_cm3"]
    if not 18.<iron_cm3<35.:
        raise ValueError("Failed ballast geometry size check")
    result=dict(status="passed",mode=mode,parts={key:m[1] for key,m in members.items()},
       stack_support_points=len(support),saddle_support_points=len(saddle_gaps),
       physical_estimate_only={"iron_volume_cm3":iron_cm3,"cast_iron_grams_at_7_1_g_per_cm3":round(7.1*iron_cm3,1)},
       pen_access=depths, split_floor_mm=Z_SHELF-Z_FLOOR, shell_rays=len(thickness),
       shell_thickness_mm=[min(thickness),max(thickness)],tested_pair_mesh_intersections=intersections,
       limitation="Upright envelope and support only. No physical loads, stability or manufacturing test.")
    with (out/("h402-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:
        json.dump(result,fp,indent=2)
    print(json.dumps(result),flush=True)


def prop_pencil(i,x,y,z,L,palette):
    timber=plain("Photo-only exposed pencil cedar",(.74,.54,.31),.71)
    lead=plain("Photo-only graphite",(.073,.068,.061),.53)
    lacquer=plain("Photo-only graphite pencil casing %d"%i,palette,.45)
    pts=[];f=[];m=[]
    n=6;q=[(.42,L-0.18),(.72,L-.99),(1.28,L-2.2),(3.78,L-13.7),(3.80,L-14.1),
           (3.80,1.),(3.66,.18),(2.92,0)]
    for r,h in q:
        pts.extend((x+r*math.cos(k*math.tau/n),y+r*math.sin(k*math.tau/n),z+h) for k in range(n))
    f.append(tuple(range(n)));m.append(2)
    for j in range(len(q)-1):
        for k in range(n):
            l=(k+1)%n
            f.append((j*n+k,(j+1)*n+k,(j+1)*n+l,j*n+l));m.append(2 if j<2 else (1 if j<4 else 0))
    f.append(tuple((len(q)-1)*n+i for i in reversed(range(n))));m.append(0)
    ob=solid("Photo-only pencil %d"%i,pts,f,lacquer,smooth=False)
    # BMesh normal recalculation keeps input face ordering.
    ob.data.materials.append(timber);ob.data.materials.append(lead)
    for f,mi in zip(ob.data.polygons,m):
        f.material_index=mi


def render(out,mode,view,w="1920",spp="64"):
    data={"hero":((.158,-.235,.169),(0.,0.,.053),.188),
          "detail":((.110,-.126,.240),(0.,0.,.058),.120),
          "use":((.195,-.270,.224),(0.,0.,.081),.248)}
    p,t,scale=data[view]
    dest=out/(mode+"-"+view+"-"+w+".png")
    if dest.exists():
        raise FileExistsError(dest)
    scene=load(out,ASSET,mode)
    if view=="use":
        palette=[(.226,.269,.215),(.341,.162,.099),(.445,.349,.212),(.16,.22,.25),(.30,.34,.21),(.36,.21,.15)]
        for i,(x,y,r,L) in enumerate(SHORT+LONG):
            prop_pencil(i,x,y,(Z_SHELF if i<3 else Z_FLOOR)+.03,L,palette[i])
    cam=studio(scene);cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.data.clip_start=.001
    scene.render.resolution_x=int(w);scene.render.resolution_y=int(w)*3//4
    scene.cycles.samples=int(spp)
    scene.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)


def main(rev,action,*args):
    out=path_for(rev)
    if action=="build" and not args:
        return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):
        return audit(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):
        return render(out,*args)
    raise ValueError("Use build, audit blend|glb, or render blend|glb hero|detail|use [width] [samples]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
