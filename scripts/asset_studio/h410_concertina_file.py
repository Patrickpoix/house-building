"""H410 / Ori: standing A4 concertina organizer, six actual open pockets.
First-party use and function photo references:
 https://www.muji.com/jp/ja/store/cmdty/detail/4550584924804
 https://www.leitz.com/en-ax/products/presentation--organisation/expanding-files--boxes/leitz-style-expanding-concertina-file/
Original warm polypropylene and bookcloth styling. One expandable fixture,
not a ring binder. Flexible parts have synchronized compressed morphs; it is
geometric paper-envelope verification, not structural durability or capacity.
CLI from main house-building: -- r01 build | r01 audit blend|glb |
 r01 render blend|glb hero|detail|use|small [width] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from lookdev import load,orient,studio

ASSET="H410"
L="01 Sand sage front cover"
R="07 Sand sage rear cover"
LEFT="08 Left concertina gusset"
RIGHT="09 Right concertina gusset"
FLOOR="10 Continuous pleated floor"
COVER="Sage mineral satin cover"
DIV="Warm ivory matte polypropylene dividers"
PLEAT="Flax shadow concertina polypropylene"
FLOORMAT="Mushroom microfiber floor"
KEY="Compress to 54 mm mouth"
PITCH=6
B=33.6
OPEN=140.
TIGHT=54.
FULL=225.
EDGE=161.2


def name(i):
    return L if i==0 else R if i==6 else "%02d Integral index tab divider %d"%(i+1,i)


def expected():
    ret={name(i):COVER if i in (0,6) else DIV for i in range(7)}
    ret.update({LEFT:PLEAT,RIGHT:PLEAT,FLOOR:FLOORMAT})
    return ret


def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def depth(z,compressed):
    v=(np.asarray(z)-4.5)/(FULL-4.5)
    return B+((TIGHT if compressed else OPEN)-B)*v


def Y(t,z,compressed):
    return (t/6.-.5)*depth(z,compressed)


def tab_height(x,i):
    x=np.asarray(x)
    if i==0:
        return 229.-15.*np.exp(-(x/49.)**4)-8.*ease((abs(x)-152.)/13.)
    if i==6:
        return 240.-9.*ease((abs(x)-151.)/14.)
    center=-105.+52.*(i-1)
    return 219.-5.*ease((abs(x)-154.)/9.)+12.*ease((29.-abs(x-center))/7.)


def panel_rings(i,compressed):
    at=165. if i in (0,6) else EDGE+.26
    Z0=0. if i in (0,6) else 4.58
    half=1.05 if i in (0,6) else .36
    xs=np.linspace(-at,at,181)
    out=[]
    for x in xs:
        top=float(tab_height(x,i))
        y0=Y(i,Z0,compressed)
        y1=Y(i,top,compressed)
        zz=.28 if i in (0,6) else .09
        # Industrial molded edge break, small compared to PP plate thickness.
        r=.29 if i in (0,6) else .095
        if i in (0,6):y0=float(Y(i,4.5,compressed))
        out.append([(x,y0-half+r,Z0),(x,y0+half-r,Z0),(x,y0+half,Z0+zz),
                    (x,y1+half,top-zz),(x,y1+half-r,top),(x,y1-half+r,top),
                    (x,y1-half,top-zz),(x,y0-half,Z0+zz)])
    return np.array(out)


def folds_xy(compressed):
    out=[]
    for i in range(6):
        # Radius-limited pleat, true zigzag in the cross section. Did not fill compartments.
        q=np.linspace(0.,1.,43)
        f=np.sqrt(np.cos(math.tau*q)**2+.021)
        V=(1.-np.cos(math.tau*q))*.5
        V=.96*V+.04*(1.-f)
        d=7.10 if compressed else 4.84
        out.extend((i+q[:(-1 if i<5 else None)],EDGE-d*V[:(-1 if i<5 else None)]))
    # two arrays per segment
    return np.concatenate(out[::2]),np.concatenate(out[1::2])


def pleat_rings(side,compressed):
    a,V=folds_xy(compressed)
    rows=[]
    for q,x in zip(a,V):
        d1=Y(q,4.2,compressed)
        d2=Y(q,194.0,compressed)
        rows.append([(side*(x-.27),d1,4.2),(side*(x+.27),d1,4.2),
                     (side*(x+.27),d2,194.0),(side*(x-.27),d2,194.0)])
    return np.asarray(rows)


def floor_rings(compressed):
    out=[]
    for k in np.linspace(0,6,193):
        h=4.45+2.16*math.sin(math.pi*k)**2
        y=Y(k,5.1,compressed)
        # Bottom of each divider has sprung feet buried into the floor seam.
        out.append([(-EDGE,y,h),(EDGE,y,h),(EDGE,y,h+.34),(-EDGE,y,h+.34)])
    return np.array(out)


def plastic(n,rgb,rough,metal=0.):
    m=bpy.data.materials.new(n);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    bs=m.node_tree.nodes.get("Principled BSDF").inputs
    bs["Base Color"].default_value=(*rgb,1);bs["Roughness"].default_value=rough
    bs["Metallic"].default_value=metal
    return m


def part(n,opened,small,m):
    points=np.asarray(opened);length=len(points);N=points.shape[1]
    F=[tuple(reversed(range(N)))];uv=[(.12+.03*math.cos(i*math.tau/N),.24+.03*math.sin(i*math.tau/N))
         for i in reversed(range(N))]
    t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=2).mean(axis=1))]
    t=t/t[-1]
    for i in range(length-1):
        for j in range(N):
            h=(j+1)%N
            F.append((i*N+j,i*N+h,(i+1)*N+h,(i+1)*N+j))
            uv.extend(((t[i],j/N),(t[i],(j+1)/N),(t[i+1],(j+1)/N),(t[i+1],j/N)))
    F.append(tuple((length-1)*N+j for j in range(N)))
    uv.extend((.87+.03*math.cos(i*math.tau/N),.24+.03*math.sin(i*math.tau/N)) for i in range(N))
    me=bpy.data.meshes.new(n);me.from_pydata((points.reshape(-1,3)*.001).tolist(),[],F)
    if me.validate():raise ValueError("Invalid partition surface "+n)
    me.materials.clear();me.materials.append(m)
    me.uv_layers.new(name="Concertina solid material UV").data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
    for f in me.polygons:
        f.material_index=0
        f.use_smooth=False
    b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(me);b.free()
    me.update()
    o=bpy.data.objects.new(n,me);bpy.context.scene.collection.objects.link(o)
    o.shape_key_add(name="Basis")
    k=o.shape_key_add(name=KEY)
    for p,q in zip(k.data,small.reshape(-1,3)*.001):p.co=q
    k.value=0.


def assemble():
    covers=plastic(COVER,(.301,.379,.295),.469)
    div=plastic(DIV,(.710,.646,.499),.702)
    pleat=plastic(PLEAT,(.472,.389,.259),.678)
    felt=plastic(FLOORMAT,(.313,.267,.211),.824)
    for i in range(7):
        part(name(i),panel_rings(i,False),panel_rings(i,True),covers if i in (0,6) else div)
    for sign,n in ((-1,LEFT),(1,RIGHT)):
        part(n,pleat_rings(sign,False),pleat_rings(sign,True),pleat)
    part(FLOOR,floor_rings(False),floor_rings(True),felt)


def revpath(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from the main house-building directory")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    assemble()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                             export_texcoords=True,export_normals=True,export_morph=True,export_apply=False)


def mesh_info(o,mode,mat):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=mat or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Bad PBR binding or UV "+o.name)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);ev.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold for e in b.edges)
    tiny=sum(f.calc_area()<1.e-14 for f in b.faces)
    v=b.calc_volume(signed=True)
    P=np.array([tuple(t.co) for t in b.verts])*1000.
    tree=BVHTree.FromBMesh(b);b.free()
    if bad or tiny or v<=0:
        raise ValueError("Broken partition solid "+str((o.name,bad,tiny,v)))
    return tree,P


def hit(T,p,d,L=.30):
    return T.ray_cast(Vector(p),Vector(d),L)[0]


def verify(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    exp=expected()
    if set(obs)!=set(exp):
        raise ValueError("Expected two covers, five tabbed dividers, two pleats and one floor")
    keys={}
    for n,o in obs.items():
        s=o.data.shape_keys;k=s.key_blocks.get(KEY) if s else None
        if k is None or abs(k.value)>.0001:
            raise ValueError("Missing compressed profile or wrong default pose")
        keys[n]=k
    stats={}
    for shape in (False,True):
        for k in keys.values():k.value=float(shape)
        bpy.context.view_layer.update()
        P={n:mesh_info(o,mode,exp[n]) for n,o in obs.items()}
        face=[P[name(i)][0] for i in range(7)]
        gusset=[P[LEFT][0],P[RIGHT][0]]
        floor=P[FLOOR][0]
        left=P[L][1]
        if abs(np.ptp(left[:,0])-330.)>.01 or abs(left[:,2].min())>.008:
            raise ValueError("Wrong cover envelope or floor origin")
        if any(a.overlap(b) for i,a in enumerate(face) for b in face[:i]):
            raise ValueError("Adjacent dividers collide")
        for j in range(1,6):
            if not all(g.overlap(face[j]) for g in gusset):
                raise ValueError("A divider is not seated in both bonded pleats "+str(j))
        gaps=[]
        for j in range(6):
            path=[]
            for z in (9.,21.,60.,119.,177.,205.):
                mid=float(Y(j+.5,z,shape))
                for x in (-148.5,-74.25,0.,74.25,148.5):
                    p=(x*.001,mid*.001,z*.001)
                    a=hit(face[j],p,(0.,-1.,0.))
                    b=hit(face[j+1],p,(0.,1.,0.))
                    if a is None or b is None:
                        raise ValueError("Missing real pocket divider at "+str((j,x,z)))
                    fit=(b.y-a.y)*1000
                    if fit<=3.2:
                        raise ValueError("Empty pocket collapsed too far for an A4 sheet")
                    path.append(fit)
            for x in (-148.5,0.,148.5):
                y=float(Y(j+.5,5.1,shape))
                s=hit(floor,(x*.001,y*.001,.0087),(0,0,-1),.005)
                if s is None or not 6.62<s.z*1000<7.13:
                    raise ValueError("Pocket lacks a real load floor")
            gaps.append([float(min(path)),float(max(path))])
        for z in (22.,82.,151.,186.):
            for j in range(6):
                O=(0.,float(Y(j+.5,z,shape))*.001,z*.001)
                a=hit(gusset[0],O,(-1.,0.,0.))
                b=hit(gusset[1],O,(1.,0.,0.))
                if a is None or b is None or (b.x-a.x)*1000<303.0:
                    raise ValueError("Pleat intrudes into a 297 mm wide document")
        stats["compressed" if shape else "open"]=dict(real_slot_pockets=len(gaps),
             slot_width_mm=gaps,floor_support_probes=18,side_clearance_pairs=24)
    for k in keys.values():k.value=0.
    row={"status":"passed","mode":mode,"mouth_positions":stats,"A4_width_mm":297.,
         "limitation":"Geometric compartments and spacing; no mfg, strength, closure, or page-count claim."}
    with (out/("h410-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(row,fp,indent=2)
    print(json.dumps(row),flush=True)


def cards():
    for j,extra in ((0,8.),(2,21.),(3,13.),(5,10.)):
        z0=7.06+extra
        zv=z0+210.*.5
        p=np.array((0.,float(Y(j+.5,zv,False)),zv))*.001
        slope=float(Y(j+.5,94.,False)-Y(j+.5,14.,False))/80.
        bpy.ops.mesh.primitive_cube_add(size=1.,location=tuple(p))
        o=bpy.context.object;o.name="Photo-only sorted A4 sheet %d"%(j+1)
        o.scale=(.297,.00045,.210/math.cos(math.atan(slope)))
        o.rotation_euler.x=-math.atan(slope)
        tone=[(.752,.705,.608),(.793,.746,.651),(.689,.687,.541),(.781,.729,.586)][j%4]
        o.data.materials.append(plastic("Photo-only note stock %d"%(j+1),tone,.88))


def render(out,mode,view,w="1920",spp="64"):
    sc=load(out,ASSET,mode)
    p,t,s={"hero":((.387,-.470,.381),(0,0,.113),.426),
           "detail":((.250,-.245,.329),(.049,0,.174),.262),
           "use":((.321,-.385,.357),(0,0,.122),.418),
           "small":((.342,-.395,.318),(0.,0.,.109),.392)}[view]
    if view=="small":
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(KEY)
                if k:k.value=1.
    if view=="use":cards()
    cam=studio(sc);cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.clip_start=.002;cam.data.ortho_scale=s
    g=bpy.data.materials.get("Temporary - matte gray")
    if g:g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.420,.355,.270,1.)
    q=out/(mode+"-"+view+"-"+w+".png")
    if q.exists():raise FileExistsError(q)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(q)
    bpy.ops.render.render(write_still=True)


def main(rev,a,*args):
    out=revpath(rev)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb, or render blend|glb hero|detail|use|small [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
