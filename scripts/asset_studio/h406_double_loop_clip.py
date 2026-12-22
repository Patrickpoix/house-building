"""H406 / Pli: a 32 mm nickel-bronze plated spring wire Gem paper clip.
Original path and taper, no branding or acquired mesh.
Photo and scale references:
 https://www.durable.de/de_DE/briefklammern-32-mm-verkupfert-pckg.-a-100/120824
 https://bungu.plus.co.jp/product/bind/clip/clippin/clip.html
This is one reusable paper clip, not a clip size/color assortment.
A key models a geometrically checked 0.42 mm paper fit, not spring-force simulation.
CLI from main house-building cwd: -- r01 build | r01 audit blend|glb |
 r01 render blend|glb hero|detail|use [width] [samples].
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from lookdev import load,orient,studio

ASSET="H406"
PART="Pli continuous double-loop spring wire"
MAT="Warm plated satin spring steel"
SHAPE="Loaded on 042 mm paper stack"
R=.458
SHEETS=.420
BOTTOM=2.*R+.019
TOP=BOTTOM+SHEETS
EDGE=8.25
N=36


def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def line(a,b,n):
    return np.linspace(a,b,n)


def arc(center,r,a,b,n):
    q=np.linspace(a,b,n)
    return np.asarray(center)+r*np.c_[np.cos(q),np.sin(q)]


def wire_path(load=False):
    # Follow one continuous piece: long outer lane, outer nose, opposite
    # lane, far transition, the inner tongue and the second radiused end.
    a=line((10.4,3.47),(-12.5,3.47),117)
    b=arc((-12.5,0.),3.47,math.pi/2,3*math.pi/2,74)
    c=line((-12.5,-3.47),(12.15,-3.47),133)
    d=arc((12.15,-.57),2.90,-math.pi/2,math.pi/2,66)
    e=line((12.15,2.33),(-10.9,2.33),129)
    f=arc((-10.9,0.),2.33,math.pi/2,3*math.pi/2,60)
    g=line((-10.9,-2.33),(10.12,-2.33),114)
    path=np.concatenate((a,b[1:],c[1:],d[1:],e[1:],f[1:],g[1:]))
    step=np.concatenate((np.zeros(len(a)+len(b)-1+len(c)-1),
              ease((np.linspace(0.,1.,len(d))[1:]-.06)/.88),
              np.ones(len(e)-1+len(f)-1+len(g)-1)))
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    exit_kick=.115*ease((length-length[-1]+1.28)/1.28)
    pre=TOP+.018 if load else .14
    z=R+pre*step+exit_kick
    # Small rounded cold-cut end edges, not spikes and not artificial damage.
    end=np.minimum(length,length[-1]-length)
    radii=R-.085*(1.-ease(end/.22))
    return np.c_[path,z],radii,length


def wire_rings(load=False):
    p,r,l=wire_path(load)
    d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
    side=np.cross(d,[0.,0.,1.]);side/=np.linalg.norm(side,axis=1)[:,None]
    up=np.cross(d,side)
    t=np.arange(N)*math.tau/N
    co=np.cos(t)[None,:,None];si=np.sin(t)[None,:,None]
    points=p[:,None,:]+r[:,None,None]*(side[:,None,:]*co+up[:,None,:]*si)
    return points,l


def color(label,rgb,rough,metal=0.):
    m=bpy.data.materials.new(label)
    m.diffuse_color=(*rgb,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF").inputs
    bs["Base Color"].default_value=(*rgb,1)
    bs["Metallic"].default_value=metal
    bs["Roughness"].default_value=rough
    return m


def clip_obj():
    p,length=wire_rings(False)
    faces=[tuple(reversed(range(N)))];uv=[(.18+.011*math.cos(i*math.tau/N),.21+.011*math.sin(i*math.tau/N)) for i in reversed(range(N))]
    for j in range(len(p)-1):
        for k in range(N):
            h=(k+1)%N
            faces.append((j*N+k,j*N+h,(j+1)*N+h,(j+1)*N+k))
            uv.extend(((length[j]/length[-1],k/N),(length[j]/length[-1],(k+1)/N),
                       (length[j+1]/length[-1],(k+1)/N),(length[j+1]/length[-1],k/N)))
    faces.append(tuple((len(p)-1)*N+k for k in range(N)))
    uv.extend((.8+.011*math.cos(i*math.tau/N),.21+.011*math.sin(i*math.tau/N)) for i in range(N))
    m=bpy.data.meshes.new(PART)
    m.from_pydata((p.reshape(-1,3)*.001).tolist(),[],faces)
    if m.validate():
        raise ValueError("Invalid topology")
    layer=m.uv_layers.new(name="Wire arc length UV");layer.data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
    m.materials.clear();m.materials.append(color(MAT,(.643,.392,.234),.292,.96))
    for f in m.polygons:
        f.material_index=0;f.use_smooth=len(f.vertices)==4
    nm=bmesh.new();nm.from_mesh(m);bmesh.ops.recalc_face_normals(nm,faces=list(nm.faces));nm.to_mesh(m);nm.free()
    m.update()
    ob=bpy.data.objects.new(PART,m);bpy.context.scene.collection.objects.link(ob)
    # A genuine position morph, on the same continuous mesh topology.
    ob.shape_key_add(name="Basis")
    key=ob.shape_key_add(name=SHAPE)
    loaded,_=wire_rings(True)
    key.data.foreach_set("co",(loaded.reshape(-1,3)*.001).astype(np.float32).ravel())
    key.value=0.
    return ob


def path_for(tag):
    if not re.fullmatch(r"r[0-9]{2}",tag) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from the main house-building project directory")
    return Path.cwd()/"assets"/"Studio"/ASSET/tag


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    clip_obj()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                        export_texcoords=True,export_normals=True,export_morph=True,export_apply=False)


def evaluated(ob,mode):
    bpy.context.view_layer.update()
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh()
    b=bmesh.new();b.from_mesh(me);b.transform(ob.matrix_world)
    ev.to_mesh_clear()
    raw=sum(not e.is_manifold for e in b.edges)
    if mode=="glb" and raw:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold for e in b.edges)
    tiny=sum(f.calc_area()<1e-14 for f in b.faces)
    signed=b.calc_volume(signed=True)*1.e9
    seen=set();num=0
    for f in b.faces:
        if f in seen:continue
        seen.add(f);queue=[f];num+=1
        while queue:
            for e in queue.pop().edges:
                for other in e.link_faces:
                    if other not in seen:seen.add(other);queue.append(other)
    ps=np.array([tuple(v.co) for v in b.verts])*1000.
    T=BVHTree.FromBMesh(b);b.free()
    if bad or tiny or num!=1 or not 55.<signed<89.:
        raise ValueError(f"Broken or nonphysical spring wire: {raw,bad,tiny,num,signed}")
    return T,ps,signed


def hit(tree, p, d, L=.012):
    return tree.ray_cast(Vector(p),Vector(d),L)[0]


def audit(out,mode):
    scene=load(out,ASSET,mode)
    obs={o.name:o for o in scene.objects if o.type=="MESH"}
    if set(obs)!={PART}:raise ValueError("Expected sole double-loop wire")
    ob=obs[PART]
    slots=[s.material for s in ob.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=MAT or not ob.data.uv_layers or \
       {p.material_index for p in ob.data.polygons}!={0}:
        raise ValueError("Missing UV/PBR")
    keys=ob.data.shape_keys
    if keys is None or keys.key_blocks.get(SHAPE) is None:
        raise ValueError("Missing native or exported shape morph")
    key=keys.key_blocks[SHAPE]
    if abs(key.value)>.001:raise ValueError("Saved pose must stay unloaded")
    T,ps,v=evaluated(ob,mode)
    dimensions=np.ptp(ps,axis=0)
    if not 31.78<dimensions[0]<31.95 or not 7.83<dimensions[1]<7.89 or abs(ps[:,2].min())>.004:
        raise ValueError("Clip scale or grounding mismatch "+str(dimensions))
    gauge=[]
    for x in (-9.,-3.,3.,7.):
        for y in (-3.47,3.47):
            p=hit(T,(x*.001,y*.001,.004),(0,0,-1))
            q=hit(T,(x*.001,y*.001,-.003),(0,0,1))
            if p is None or q is None:raise ValueError("Missing wire cross-section")
            gauge.append((p.z-q.z)*1000.)
    if not .909<min(gauge)<=max(gauge)<.920:
        raise ValueError("Wire gauge drift "+str(gauge))
    key.value=1.
    T,ps,v2=evaluated(ob,mode)
    active=ps[(ps[:,0]<EDGE+.00001) & (np.abs(ps[:,1])<20.)]
    obstructs=np.any((active[:,2]>BOTTOM-.003)&(active[:,2]<TOP+.003))
    if obstructs:
        raise ValueError("Loaded wire intersects physical page envelope")
    contact=[]
    for x in (-9.,-5.,-1.,3.,6.):
        for y in (-3.47,3.47):
            q=hit(T,(x*.001,y*.001,BOTTOM*.001),(0,0,-1))
            if q is None:raise ValueError("Lost lower jaw")
            contact.append(BOTTOM-q.z*1000.)
        for y in (-2.33,2.33):
            q=hit(T,(x*.001,y*.001,TOP*.001),(0,0,1))
            if q is None:raise ValueError("Lost upper loop")
            contact.append(q.z*1000.-TOP)
    if not .012<min(contact)<=max(contact)<.025:
        raise ValueError("Incorrect geometric paper contact proxy "+str(contact))
    if abs(v2-v)>2.7:
        raise ValueError("Loaded path inflates wire significantly")
    key.value=0.;bpy.context.view_layer.update()
    row=dict(status="passed",mode=mode,single_closed_mesh=True,material=MAT,dims_unloaded_mm=list(dimensions),
             unloaded_volume_mm3=v,loaded_volume_mm3=v2,wire_gauge_mm=[min(gauge),max(gauge)],
             paper_stack_mm=SHEETS,valid_contacts=len(contact),contact_mm=[min(contact),max(contact)],
             limitation="No exterior force, yield, friction or certified sheet count tested.")
    with (out/(ASSET.lower()+"-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(row,fp,indent=2)
    print(json.dumps(row),flush=True)


def paper_scene():
    # Three separate photo-only papers, nominally 0.14 mm per page.
    for j,rgb in enumerate(((.685,.620,.484),(.717,.652,.516),(.757,.700,.575))):
        hi=EDGE-.15*(j%2)
        lo=-49.-j*.50;depth=51.+j*.44
        bpy.ops.mesh.primitive_cube_add(size=1.,location=((hi+lo)*.0005,-.001+j*.00027,
                        (BOTTOM+.14*(j+.5))*.001))
        o=bpy.context.object;o.name="Photo-only paper layer "+str(j+1)
        o.scale=((hi-lo)*.001,depth*.001,.000140)
        o.data.materials.append(color("Photo-only cotton page "+str(j),rgb,.86))
    ground=bpy.data.materials.get("Temporary - matte gray")
    if ground:
        ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.150,.190,.157,1.)


def render(out,mode,view,w="1920",spp="64"):
    sc=load(out,ASSET,mode)
    cam=studio(sc)
    ground=bpy.data.materials.get("Temporary - matte gray")
    if ground:
        ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.122,.155,.132,1.)
    p,t,s={"hero":((-.049,-.046,.076),(0,0,.00045),.039),
           "detail":((.041,-.034,.038),(.0091,-.001,.0009),.0185),
           "use":((.042,-.039,.051),(-.005,.0,.0016),.045)}[view]
    if view=="use":
        ob=next(o for o in sc.objects if o.name==PART)
        ob.data.shape_keys.key_blocks[SHAPE].value=1.
        paper_scene()
    cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.clip_start=.00045;cam.data.ortho_scale=s
    q=out/(mode+"-"+view+"-"+w+".png")
    if q.exists():raise FileExistsError(q)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(q)
    bpy.ops.render.render(write_still=True)


def main(tag,a,*args):
    out=path_for(tag)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb, or render blend|glb hero|detail|use [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
